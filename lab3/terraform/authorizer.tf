resource "aws_lambda_function" "authorizer" {
  function_name    = "lab3-api-authorizer"
  role             = aws_iam_role.authorizer.arn
  runtime          = "python3.12"
  handler          = "lambda_function.lambda_handler"
  filename         = "${path.module}/../functions/authorizer/authorizer.zip"
  source_code_hash = filebase64sha256("${path.module}/../functions/authorizer/authorizer.zip")
  timeout          = 5
  memory_size      = 128

  environment {
    variables = {
      API_KEY = var.api_key
    }
  }
}
