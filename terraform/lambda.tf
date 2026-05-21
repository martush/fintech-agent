locals {
  lambda_src_dir  = "${path.module}/../lambda/tools"
  lambda_zip_path = "${path.module}/../build/tools_lambda.zip"
}

resource "aws_cloudwatch_log_group" "tools" {
  name              = "/aws/lambda/${var.project_name}-tools"
  retention_in_days = 14
}

data "archive_file" "tools_lambda" {
  type        = "zip"
  source_dir  = local.lambda_src_dir
  output_path = local.lambda_zip_path
}

resource "aws_lambda_function" "tools" {
  filename         = data.archive_file.tools_lambda.output_path
  source_code_hash = data.archive_file.tools_lambda.output_base64sha256

  function_name = "${var.project_name}-tools"
  role          = aws_iam_role.lambda_exec.arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = var.lambda_timeout
  memory_size   = var.lambda_memory_mb

  environment {
    variables = {
      ENVIRONMENT = var.environment
      APP_VERSION = var.app_version
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.tools,
    aws_iam_role_policy_attachment.lambda_basic,
  ]
}

# Allow Bedrock Agents to invoke this Lambda.
# source_account scope avoids a circular dependency with the agent ARN.
resource "aws_lambda_permission" "bedrock_invoke" {
  statement_id   = "AllowBedrockAgentInvoke"
  action         = "lambda:InvokeFunction"
  function_name  = aws_lambda_function.tools.function_name
  principal      = "bedrock.amazonaws.com"
  source_account = data.aws_caller_identity.current.account_id
}
