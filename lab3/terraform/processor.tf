
resource "aws_lambda_function" "processor" {
  function_name    = "lab3-sensor-processor"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "lambda_function.lambda_handler"
  filename         = "${path.module}/../functions/processor/processor.zip"
  source_code_hash = filebase64sha256("${path.module}/../functions/processor/processor.zip")
  timeout          = 30
  memory_size      = 256

  environment {
    variables = {
      DB_SECRET_ARN  = "arn:aws:secretsmanager:eu-north-1:002493918733:secret:rds!db-28cb4787-485b-436e-848a-4b78dbe2b897-dChrww"
      DB_NAME        = "gym_db"
      DB_HOST        = "levonovyi-gym-mysql.ctgq2iakekax.eu-north-1.rds.amazonaws.com"
      RAW_TABLE_NAME = aws_dynamodb_table.raw_measurements_v2.name
    }
  }

  vpc_config {
    subnet_ids = [
      data.aws_subnet.private_a.id,
      data.aws_subnet.private_b.id
    ]

    security_group_ids = [
      aws_security_group.lambda.id
    ]
  }
}
