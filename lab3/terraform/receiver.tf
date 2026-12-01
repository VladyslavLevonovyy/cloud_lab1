resource "aws_lambda_function" "receiver" {
  function_name    = "lab3-sensor-receiver"
  role             = aws_iam_role.receiver.arn
  runtime          = "python3.12"
  handler          = "lambda_function.lambda_handler"
  filename         = "${path.module}/../functions/receiver/receiver.zip"
  source_code_hash = filebase64sha256("${path.module}/../functions/receiver/receiver.zip")
  timeout          = 10
  memory_size      = 128

  environment {
    variables = {
      SQS_QUEUE_URL = aws_sqs_queue.sensors.url
    }
  }
}
