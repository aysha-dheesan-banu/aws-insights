#!/usr/bin/env python3
"""
Creates CloudWatch alarms and a dashboard for the ADIG pipeline.
"""
import boto3
import json

cw     = boto3.client("cloudwatch", region_name="us-east-1")
PREFIX = "adig"
SNS_ARN = "arn:aws:sns:us-east-1:ACCOUNT_ID:adig-alerts"   # replace ACCOUNT_ID


ALARMS = [
    {
        "AlarmName": f"{PREFIX}-job-failure",
        "AlarmDescription": "Glue job failed",
        "Namespace": "AutonomousInsightGenerator",
        "MetricName": "JobFailure",
        "Dimensions": [{"Name": "JobName", "Value": f"{PREFIX}-insight-pipeline"}],
        "Statistic": "Sum", "Period": 300, "EvaluationPeriods": 1,
        "Threshold": 1, "ComparisonOperator": "GreaterThanOrEqualToThreshold",
        "AlarmActions": [SNS_ARN], "TreatMissingData": "notBreaching",
    },
    {
        "AlarmName": f"{PREFIX}-high-anomalies",
        "AlarmDescription": "Unusually high anomaly count",
        "Namespace": "AutonomousInsightGenerator",
        "MetricName": "AnomaliesDetected",
        "Statistic": "Sum", "Period": 3600, "EvaluationPeriods": 1,
        "Threshold": 50, "ComparisonOperator": "GreaterThanThreshold",
        "AlarmActions": [SNS_ARN], "TreatMissingData": "notBreaching",
    },
    {
        "AlarmName": f"{PREFIX}-job-duration",
        "AlarmDescription": "Glue job taking too long",
        "Namespace": "AutonomousInsightGenerator",
        "MetricName": "JobDurationSeconds",
        "Dimensions": [{"Name": "JobName", "Value": f"{PREFIX}-insight-pipeline"}],
        "Statistic": "Average", "Period": 300, "EvaluationPeriods": 1,
        "Threshold": 1800, "ComparisonOperator": "GreaterThanThreshold",
        "AlarmActions": [SNS_ARN], "TreatMissingData": "notBreaching",
    },
]

DASHBOARD = {
    "widgets": [
        {"type": "metric", "x": 0, "y": 0, "width": 8, "height": 6,
         "properties": {"title": "Records Processed", "view": "timeSeries",
                        "metrics": [["AutonomousInsightGenerator", "RecordsProcessed"]],
                        "period": 3600, "stat": "Sum"}},
        {"type": "metric", "x": 8, "y": 0, "width": 8, "height": 6,
         "properties": {"title": "Job Success vs Failure", "view": "timeSeries",
                        "metrics": [
                            ["AutonomousInsightGenerator", "JobSuccess"],
                            ["AutonomousInsightGenerator", "JobFailure"]
                        ], "period": 3600, "stat": "Sum"}},
        {"type": "metric", "x": 16, "y": 0, "width": 8, "height": 6,
         "properties": {"title": "Anomalies Detected", "view": "timeSeries",
                        "metrics": [["AutonomousInsightGenerator", "AnomaliesDetected"]],
                        "period": 3600, "stat": "Sum"}},
        {"type": "metric", "x": 0, "y": 6, "width": 12, "height": 6,
         "properties": {"title": "Job Duration (seconds)", "view": "timeSeries",
                        "metrics": [["AutonomousInsightGenerator", "JobDurationSeconds"]],
                        "period": 300, "stat": "Average"}},
        {"type": "metric", "x": 12, "y": 6, "width": 12, "height": 6,
         "properties": {"title": "Total Revenue Processed", "view": "timeSeries",
                        "metrics": [["AutonomousInsightGenerator", "TotalRevenue"]],
                        "period": 3600, "stat": "Sum"}},
    ]
}


def setup():
    print("\n── Creating CloudWatch Alarms ──")
    for alarm in ALARMS:
        cw.put_metric_alarm(**alarm)
        print(f"  ✓ Alarm: {alarm['AlarmName']}")

    print("\n── Creating CloudWatch Dashboard ──")
    cw.put_dashboard(
        DashboardName=f"{PREFIX}-pipeline-dashboard",
        DashboardBody=json.dumps(DASHBOARD)
    )
    print(f"  ✓ Dashboard: {PREFIX}-pipeline-dashboard")
    print("\n── CloudWatch Setup Complete ──")


if __name__ == "__main__":
    setup()
