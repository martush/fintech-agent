variable "aws_region" {
  description = "AWS region. Bedrock Agents availability varies by region — us-east-1 and us-west-2 are safest."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Prefix applied to all resource names."
  type        = string
  default     = "fintech-agent"
}

variable "environment" {
  description = "Deployment environment tag."
  type        = string
  default     = "dev"
}

variable "bedrock_model_id" {
  description = "Bedrock foundation model for the agent. Must be enabled in your account/region."
  type        = string
  default     = "anthropic.claude-3-5-sonnet-20241022-v2:0"
}

variable "lambda_timeout" {
  description = "Lambda timeout in seconds. Bedrock may call tools multiple times per query."
  type        = number
  default     = 30
}

variable "lambda_memory_mb" {
  description = "Lambda memory in MB."
  type        = number
  default     = 256
}

variable "app_version" {
  description = "Application version tag (e.g. v1.2.0). Injected into Lambda as APP_VERSION env var."
  type        = string
  default     = "dev"
}
