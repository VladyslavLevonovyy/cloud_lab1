resource "aws_sqs_queue" "sensors_dlq" {
  name                      = "lab3-sensor-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}

resource "aws_sqs_queue" "sensors" {
  name                       = "lab3-sensor-queue"
  visibility_timeout_seconds = 180
  message_retention_seconds  = 345600
  sqs_managed_sse_enabled    = true

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.sensors_dlq.arn
    maxReceiveCount     = 3
  })
}