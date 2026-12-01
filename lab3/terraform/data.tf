
data "aws_vpc" "existing" {
  id = "vpc-0df3861f43ca20aa3"
}


data "aws_subnet" "private_a" {
  id = "subnet-0fd95ed44ab84d9fc"
}

data "aws_subnet" "private_b" {
  id = "subnet-00b56794c6c9faf9e"
}


data "aws_security_group" "rds" {
  id = "sg-09eb6dec51be8549c"
}


data "aws_security_group" "endpoints" {
  id = "sg-00e5f8237d0a2c299"
}
