resource "aws_apigatewayv2_integration" "receiver" {
  api_id                 = aws_apigatewayv2_api.main.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.receiver.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "sensors_post" {
  api_id             = aws_apigatewayv2_api.main.id
  route_key          = "POST /sensors"
  target             = "integrations/${aws_apigatewayv2_integration.receiver.id}"
  authorization_type = "CUSTOM"
  authorizer_id      = aws_apigatewayv2_authorizer.main.id
}

resource "aws_lambda_permission" "receiver_api" {
  statement_id  = "AllowApiGatewayReceiver"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.receiver.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.main.execution_arn}/*/*"
}

resource "aws_apigatewayv2_integration" "history" {
  api_id                 = aws_apigatewayv2_api.main.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.history.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "history_get" {
  api_id             = aws_apigatewayv2_api.main.id
  route_key          = "GET /sensors/{sensor_id}/history"
  target             = "integrations/${aws_apigatewayv2_integration.history.id}"
  authorization_type = "CUSTOM"
  authorizer_id      = aws_apigatewayv2_authorizer.main.id
}

resource "aws_lambda_permission" "history_api" {
  statement_id  = "AllowApiGatewayHistory"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.history.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.main.execution_arn}/*/*"
}
