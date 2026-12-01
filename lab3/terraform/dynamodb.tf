resource "aws_dynamodb_table" "raw_measurements" {
  name         = "lab3-raw-measurements"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "message_id"

  attribute {
    name = "message_id"
    type = "S"
  }
}

data "aws_prefix_list" "dynamodb" {
  name = "com.amazonaws.eu-north-1.dynamodb"
}

resource "aws_vpc_endpoint" "dynamodb" {
  vpc_id            = data.aws_vpc.existing.id
  service_name      = "com.amazonaws.eu-north-1.dynamodb"
  vpc_endpoint_type = "Gateway"

  route_table_ids = [
    "rtb-0b0299a06eed86036"
  ]
}

resource "aws_dynamodb_table" "raw_measurements_v2" {
  name         = "lab3-raw-measurements-v2"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "sensor_id"
  range_key    = "measured_at"

  attribute {
    name = "sensor_id"
    type = "S"
  }

  attribute {
    name = "measured_at"
    type = "S"
  }
}