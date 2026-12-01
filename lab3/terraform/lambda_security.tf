
resource "aws_security_group" "lambda" {
  name        = "lab3-lambda-sg"
  description = "Security group for Lab 3 Lambda functions"
  vpc_id      = data.aws_vpc.existing.id

  tags = {
    Name = "lab3-lambda-sg"
  }
}


resource "aws_vpc_security_group_egress_rule" "lambda_to_rds" {
  security_group_id            = aws_security_group.lambda.id
  referenced_security_group_id = data.aws_security_group.rds.id
  from_port                    = 3306
  to_port                      = 3306
  ip_protocol                  = "tcp"
  description                  = "Lambda to MySQL RDS"
}


resource "aws_vpc_security_group_egress_rule" "lambda_to_endpoints" {
  security_group_id            = aws_security_group.lambda.id
  referenced_security_group_id = data.aws_security_group.endpoints.id
  from_port                    = 443
  to_port                      = 443
  ip_protocol                  = "tcp"
  description                  = "Lambda to VPC endpoints"
}


resource "aws_vpc_security_group_ingress_rule" "rds_from_lambda" {
  security_group_id            = data.aws_security_group.rds.id
  referenced_security_group_id = aws_security_group.lambda.id
  from_port                    = 3306
  to_port                      = 3306
  ip_protocol                  = "tcp"
  description                  = "MySQL access from Lab 3 Lambda"
}


resource "aws_vpc_security_group_ingress_rule" "endpoints_from_lambda" {
  security_group_id            = data.aws_security_group.endpoints.id
  referenced_security_group_id = aws_security_group.lambda.id
  from_port                    = 443
  to_port                      = 443
  ip_protocol                  = "tcp"
  description                  = "HTTPS access from Lab 3 Lambda"
}

resource "aws_vpc_security_group_egress_rule" "lambda_to_dynamodb" {
  security_group_id = aws_security_group.lambda.id
  prefix_list_id    = data.aws_prefix_list.dynamodb.id
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
  description       = "Lambda to DynamoDB"
}