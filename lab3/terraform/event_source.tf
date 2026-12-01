resource "aws_lambda_event_source_mapping" "processor_sqs" {
  event_source_arn = aws_sqs_queue.sensors.arn
  function_name    = aws_lambda_function.processor.arn
  batch_size       = 10

  scaling_config {
    maximum_concurrency = 5
  }

  function_response_types = [
    "ReportBatchItemFailures"
  ]

  enabled = true
}