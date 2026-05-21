# fintech-agent

An autonomous FinTech customer intelligence agent. Given a natural language query about a customer (or group of customers), it autonomously decides which tools to call, chains the results, and produces an actionable recommendation with explicit reasoning.

**The key point:** there is no hardcoded pipeline. The agent receives the query, reasons about what information it needs, calls tools in whatever order makes sense, and synthesises a final answer. That's what makes it agentic.

---

## Architecture

```
  User / Script
      │
      ▼
 Bedrock Agent  ◄──── Claude 3.5 Sonnet (reasoning loop)
      │
      │  dynamically selects tools, calls in sequence
      ▼
 Lambda: FinTechTools  (single dispatcher, five handler modules)
      │
      ├── get_customer_profile       → segment, products, LTV
      ├── get_recent_transactions    → last N trades / payments
      ├── get_churn_risk             → risk score + contributing factors
      ├── get_support_tickets        → open tickets, priority flags
      └── get_available_promotions  → eligible offers by segment
                │
                ▼
          Mock JSON data  (swap for DynamoDB — see Production Enhancements)
```

Bedrock Agents runs the ReAct loop natively: the model reasons → calls a tool → observes
the result → reasons again → calls another tool → … → produces a final answer. Full trace
visibility is available via CloudWatch.

---

## Example queries

```bash
make query Q="What should we offer customer C-1234 to prevent churn?"
make query Q="Give me a full picture of customer C-5678 including risk and recent activity"
make query Q="Which of our premium customers haven't traded in 30 days?"
```

The third query causes the agent to iterate through all known customer IDs, check segments,
inspect transaction histories, and compile a filtered list — all autonomously, from a single
natural language prompt.

---

## Stack

| Layer | Technology |
|---|---|
| Agent orchestration | AWS Bedrock Agents |
| Foundation model | Claude 3.5 Sonnet v2 (configurable) |
| Tool execution | AWS Lambda — Python 3.12 |
| Infrastructure | Terraform ≥ 1.5 |
| Local alternative | LangChain + Bedrock (no deploy needed) |

---

## Prerequisites

- AWS CLI configured (`aws configure`)
- Terraform ≥ 1.5 installed
- Python 3.12 (for tests and scripts)
- Claude 3.5 Sonnet enabled in Bedrock model access for your target region (`us-east-1` default)

To enable model access: AWS Console → Bedrock → Model access → Enable Anthropic Claude 3.5 Sonnet.

---

## Quick start

### 1. Deploy

```bash
make deploy
```

This runs `terraform init && terraform apply`, then writes agent IDs to `.agent_config`
so the query script picks them up automatically.

> **Note:** Bedrock Agents sometimes requires two `terraform apply` passes on first
> deployment — once to create the resources, once after the agent reaches a preparable
> state. If queries fail after the first apply, run `terraform apply` again from `terraform/`.

### 2. Query

```bash
make query Q="What should we offer customer C-1234 to prevent churn?"
```

With reasoning trace:

```bash
make query-verbose Q="Give me a full picture of customer C-5678"
```

### 3. Run tests (no AWS needed)

```bash
pip install -r requirements-dev.txt
make test
```

### 4. Destroy

```bash
make destroy
```

---

## Project structure

```
fintech-agent/
├── lambda/
│   └── tools/
│       ├── handler.py                  # Lambda entrypoint — dispatches Bedrock action group calls
│       ├── tools/
│       │   ├── customer_profile.py
│       │   ├── recent_transactions.py
│       │   ├── churn_risk.py
│       │   ├── support_tickets.py
│       │   └── available_promotions.py
│       └── mock_data/                  # JSON fixtures — 14 mock customers
│           ├── customers.json
│           ├── transactions.json
│           ├── churn_scores.json
│           ├── support_tickets.json
│           └── promotions.json
├── terraform/
│   ├── versions.tf                     # Provider pins
│   ├── variables.tf
│   ├── main.tf                         # Provider + account data sources
│   ├── iam.tf                          # Lambda exec role + Bedrock agent role
│   ├── lambda.tf                       # Lambda function, CloudWatch logs, permissions
│   ├── bedrock.tf                      # Bedrock agent, action group, alias
│   └── outputs.tf
├── scripts/
│   ├── query_agent.py                  # Invoke via Bedrock Agents (boto3)
│   └── query_agent_langchain.py        # Alternative: LangChain tool-calling agent
├── tests/
│   └── test_tools_local.py             # Unit tests — no AWS required
├── Makefile
└── requirements-dev.txt
```

---

## Tools reference

| Tool | Parameters | Returns |
|---|---|---|
| `get_customer_profile` | `customer_id` | Segment, account age, products, LTV, preferred channel |
| `get_recent_transactions` | `customer_id`, `limit` | Last N transactions; last trade date |
| `get_churn_risk` | `customer_id` | Score (0–1), risk level, contributing factors |
| `get_support_tickets` | `customer_id` | Ticket list, open count, high-priority flag |
| `get_available_promotions` | `customer_id` | Eligible offers with targeting guidance |

The Lambda dispatcher (`handler.py`) receives Bedrock's action group invocation format,
routes to the correct module, and wraps the response in the format Bedrock expects. Each
tool module is independently testable without AWS.

---

## Mock customers

14 customers across three segments:

| Segment | Count | IDs |
|---|---|---|
| retail | 8 | C-1001, C-1002, C-1004, C-1007, C-1009, C-1012, + 2 |
| premium | 5 | C-1003, C-1005, C-1008, C-1011, C-1234 |
| vip | 3 | C-1006, C-1010, C-5678 |

**Key demo customers:**
- **C-1234** — Premium, churn score 0.82, last trade 45 days ago, open high-priority fee
  dispute ticket. Designed for the churn-prevention query.
- **C-5678** — VIP, churn score 0.08, active weekly trader, annual strategy review
  in progress. Designed for the full-picture query.
- **C-1008, C-1011** — Premium, last traded 38–63 days ago. Along with C-1234, these
  surface in the "premium customers with no trades in 30 days" query.

---

## LangChain alternative

`scripts/query_agent_langchain.py` implements the same agent using LangChain's
tool-calling agent + Bedrock as the LLM backend. It runs entirely locally — no Lambda or
Terraform required. The same mock data and tool logic is reused; only the orchestration
layer differs.

```bash
pip install langchain langchain-aws
make query-langchain Q="What should we offer customer C-1234 to prevent churn?"
```

**When to use each approach:**

| | Bedrock Agents | LangChain |
|---|---|---|
| Orchestration | AWS-managed, serverless | Local / custom |
| Observability | CloudWatch traces built-in | Verbose logging via callbacks |
| Latency | Higher (network hops) | Lower (in-process) |
| Cost | Bedrock Agents + Lambda pricing | LLM API cost only |
| Best for | Production, AWS-native | Rapid prototyping, framework flexibility |

---

## Terraform configuration

Key variables (`terraform/variables.tf`):

| Variable | Default | Notes |
|---|---|---|
| `aws_region` | `us-east-1` | Bedrock Agents: us-east-1, us-west-2, eu-west-1 |
| `bedrock_model_id` | `anthropic.claude-3-5-sonnet-20241022-v2:0` | Any Claude 3+ with Agents support |
| `environment` | `dev` | Appended to resource names and alias |
| `lambda_timeout` | `30` | Increase if the agent chains many tools per query |

Override with a `terraform.tfvars` file (gitignored):

```hcl
aws_region       = "eu-west-1"
bedrock_model_id = "anthropic.claude-3-haiku-20240307-v1:0"
environment      = "staging"
```

---

## Production enhancements

**Data layer — DynamoDB**
Replace the JSON files with DynamoDB. Each tool module has a single `_load()` function —
swap it for a `dynamodb.get_item()` call. No other code changes needed.

```python
# Before (mock)
def _load():
    with open(_DATA_PATH) as f:
        return json.load(f)

# After (DynamoDB)
def _load(customer_id):
    table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return table.get_item(Key={"pk": customer_id})["Item"]
```

**Scaling**
Split the single dispatcher Lambda into one Lambda per tool for independent concurrency
limits, IAM scopes, and deployment lifecycles.

**Observability**
Enable Bedrock Agent CloudWatch tracing to see the full ReAct reasoning chain — every
rationale step, tool invocation, and observation.

**API**
Add API Gateway → Lambda wrapper → Bedrock Agent for an HTTP endpoint. The wrapper calls
`invoke_agent` and streams the response back to the caller.

**Knowledge base**
Add a Bedrock Knowledge Base (S3 + OpenSearch Serverless) containing product documentation,
T&Cs, and regulatory guidelines. The agent can RAG-query this alongside the structured tool
calls.

**Multi-agent**
For complex queries, replace the single agent with a supervisor agent that delegates to
specialised sub-agents (risk agent, trading agent, customer service agent) using Bedrock's
multi-agent collaboration feature.
