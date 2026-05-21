output "agent_id" {
  description = "Bedrock Agent ID — needed for invoke calls."
  value       = aws_bedrockagent_agent.main.id
}

output "agent_alias_id" {
  description = "Bedrock Agent alias ID — pass to invoke_agent API calls."
  value       = aws_bedrockagent_agent_alias.live.agent_alias_id
}

output "agent_alias_arn" {
  description = "Full ARN of the agent alias."
  value       = aws_bedrockagent_agent_alias.live.agent_alias_arn
}

output "tools_lambda_arn" {
  description = "ARN of the tools dispatcher Lambda."
  value       = aws_lambda_function.tools.arn
}

output "tools_lambda_name" {
  description = "Name of the tools dispatcher Lambda (for direct test invocations)."
  value       = aws_lambda_function.tools.function_name
}

output "aws_region" {
  description = "Deployed region."
  value       = var.aws_region
}
