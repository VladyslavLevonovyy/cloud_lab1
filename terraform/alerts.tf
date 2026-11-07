
resource "aws_sns_topic" "alerts" {
  name = "levonovyi-gym-alerts"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = "vladmaruk259@gmail.com"
}

resource "aws_cloudwatch_metric_alarm" "max_tasks" {
  alarm_name        = "levonovyi-gym-max-tasks"
  alarm_description = "ECS service reached 3 tasks"

  namespace   = "ECS/ContainerInsights"
  metric_name = "DesiredTaskCount"

  dimensions = {
    ClusterName = aws_ecs_cluster.main.name
    ServiceName = aws_ecs_service.api.name
  }

  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 2
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 3

  treat_missing_data = "notBreaching"

  alarm_actions = [aws_sns_topic.alerts.arn]
  ok_actions    = [aws_sns_topic.alerts.arn]
}
