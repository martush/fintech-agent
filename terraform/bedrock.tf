locals {
  agent_instruction = <<-EOT
    You are a FinTech customer intelligence agent for a wealth management and trading platform.
    Your role is to answer natural language queries about customers by autonomously selecting
    and calling the appropriate tools — in whatever order and combination makes sense — then
    synthesising a clear, actionable recommendation with explicit reasoning.

    Known customer IDs in the system:
    C-1001, C-1002, C-1003, C-1004, C-1005, C-1006, C-1007, C-1008,
    C-1009, C-1010, C-1011, C-1012, C-1234, C-5678.

    When asked portfolio-wide questions (e.g., "which premium customers haven't traded in
    30 days?"), iterate through the known customer IDs, call the relevant tools for each,
    and filter based on the criteria in the query.

    For every query:
    1. Reason about what information you need before calling any tools.
    2. Call tools in the most logical order (e.g., retrieve profile before tailoring a promotion offer).
    3. Cross-reference results from multiple tools to form a complete picture.
    4. Produce a structured response with: Summary, Key Findings, Recommendation, and Reasoning.

    Always quantify your confidence and cite the specific data points that drove your conclusion.
    When recommending actions, be specific: name the promotion, suggest the channel, and
    estimate the impact or urgency where possible.
    Never hallucinate customer data — only use what the tools return.
  EOT
}

resource "aws_bedrockagent_agent" "main" {
  agent_name              = var.project_name
  agent_resource_role_arn = aws_iam_role.bedrock_agent.arn
  foundation_model        = var.bedrock_model_id
  description             = "Autonomous FinTech customer intelligence agent"
  instruction             = local.agent_instruction
  idle_session_ttl_in_seconds = 600

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

resource "aws_bedrockagent_agent_action_group" "fintech_tools" {
  agent_id          = aws_bedrockagent_agent.main.id
  agent_version     = "DRAFT"
  action_group_name = "FinTechTools"
  description       = "Customer intelligence tools: profile, transactions, churn risk, support tickets, promotions"

  action_group_executor {
    lambda = aws_lambda_function.tools.arn
  }

  function_schema {
    member_functions {
      functions {
        name        = "get_customer_profile"
        description = "Retrieve a customer's profile: segment (retail/premium/vip), account age, enrolled products, lifetime value, and preferred contact channel."

        parameters {
          map_block_key = "customer_id"
          parameter {
            type        = "string"
            description = "Customer identifier, e.g. C-1234"
            required    = true
          }
        }
      }

      functions {
        name        = "get_recent_transactions"
        description = "Retrieve a customer's recent transactions (trades, deposits, withdrawals, payments). Returns each transaction's date, type, instrument, amount, and direction, plus the date of the most recent trade."

        parameters {
          map_block_key = "customer_id"
          parameter {
            type        = "string"
            description = "Customer identifier"
            required    = true
          }
        }

        parameters {
          map_block_key = "limit"
          parameter {
            type        = "string"
            description = "Maximum number of transactions to return (default: 10)"
            required    = false
          }
        }
      }

      functions {
        name        = "get_churn_risk"
        description = "Get a customer's churn risk score (0–1) and the contributing factors driving that score. Scores above 0.7 are high risk, 0.4–0.7 are medium risk."

        parameters {
          map_block_key = "customer_id"
          parameter {
            type        = "string"
            description = "Customer identifier"
            required    = true
          }
        }
      }

      functions {
        name        = "get_support_tickets"
        description = "Retrieve a customer's support ticket history with status, category, and priority. Flags whether any high-priority tickets are currently open."

        parameters {
          map_block_key = "customer_id"
          parameter {
            type        = "string"
            description = "Customer identifier"
            required    = true
          }
        }
      }

      functions {
        name        = "get_available_promotions"
        description = "Get current promotions available to a customer based on their segment. Returns promotion name, description, value, expiry, recommended delivery channel, and targeting guidance."

        parameters {
          map_block_key = "customer_id"
          parameter {
            type        = "string"
            description = "Customer identifier"
            required    = true
          }
        }
      }
    }
  }
}

# Named alias pointing at DRAFT — safe for dev/test.
# For production, create a prepared agent version first:
#   aws bedrock-agent prepare-agent --agent-id <id>
#   aws bedrock-agent create-agent-version --agent-id <id>
# then update routing_configuration to target that version number.
resource "aws_bedrockagent_agent_alias" "live" {
  agent_id         = aws_bedrockagent_agent.main.id
  agent_alias_name = "${var.project_name}-${var.environment}"
  description      = "Dev/test alias — targets DRAFT agent version"
}
