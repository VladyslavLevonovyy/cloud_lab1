
resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "levonovyi-gym-dashboard"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6

        properties = {
          title  = "ECS - Running and Desired Tasks"
          region = "eu-north-1"
          period = 60
          stat   = "Average"
          view   = "timeSeries"

          metrics = [
            [
              "ECS/ContainerInsights",
              "RunningTaskCount",
              "ServiceName",
              aws_ecs_service.api.name,
              "ClusterName",
              aws_ecs_cluster.main.name
            ],
            [
              "ECS/ContainerInsights",
              "DesiredTaskCount",
              "ServiceName",
              aws_ecs_service.api.name,
              "ClusterName",
              aws_ecs_cluster.main.name
            ]
          ]
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6

        properties = {
          title  = "ECS - CPU Utilization"
          region = "eu-north-1"
          period = 60
          stat   = "Average"
          view   = "timeSeries"

          metrics = [
            [
              "AWS/ECS",
              "CPUUtilization",
              "ClusterName",
              aws_ecs_cluster.main.name,
              "ServiceName",
              aws_ecs_service.api.name
            ]
          ]
        }
      },
      {
        type   = "metric"
        x      = 0
        y      = 6
        width  = 12
        height = 6

        properties = {
          title  = "ALB - Requests per Minute"
          region = "eu-north-1"
          period = 60
          stat   = "Sum"
          view   = "timeSeries"

          metrics = [
            [
              "AWS/ApplicationELB",
              "RequestCount",
              "LoadBalancer",
              aws_lb.main.arn_suffix
            ]
          ]
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 6
        width  = 12
        height = 6

        properties = {
          title  = "ALB - Response Time p95"
          region = "eu-north-1"
          period = 60
          stat   = "p95"
          view   = "timeSeries"

          metrics = [
            [
              "AWS/ApplicationELB",
              "TargetResponseTime",
              "LoadBalancer",
              aws_lb.main.arn_suffix
            ]
          ]
        }
      },
      {
        type   = "metric"
        x      = 0
        y      = 12
        width  = 12
        height = 6

        properties = {
          title  = "ALB - HTTP 5xx Errors"
          region = "eu-north-1"
          period = 60
          stat   = "Sum"
          view   = "timeSeries"

          metrics = [
            [
              "AWS/ApplicationELB",
              "HTTPCode_Target_5XX_Count",
              "LoadBalancer",
              aws_lb.main.arn_suffix
            ]
          ]
        }
      }
    ]
  })
}
