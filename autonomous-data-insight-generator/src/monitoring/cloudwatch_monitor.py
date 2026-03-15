"""
CloudWatch monitoring utilities — emit custom metrics and structured log events.
"""
import boto3
import logging
import time
import functools
from datetime import datetime

logger = logging.getLogger(__name__)
cw = boto3.client("cloudwatch", region_name="us-east-1")

NAMESPACE = "AutonomousInsightGenerator"


def put_metric(name: str, value: float, unit: str = "Count", dimensions: dict | None = None):
    dims = [{"Name": k, "Value": v} for k, v in (dimensions or {}).items()]
    try:
        cw.put_metric_data(
            Namespace=NAMESPACE,
            MetricData=[{"MetricName": name, "Value": value,
                         "Unit": unit, "Dimensions": dims,
                         "Timestamp": datetime.utcnow()}]
        )
    except Exception as e:
        logger.warning("CloudWatch metric failed: %s", e)


def track_job(job_name: str):
    """Decorator — emits Duration, Success/Failure metrics for any function."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            start = time.time()
            dims = {"JobName": job_name}
            try:
                result = fn(*args, **kwargs)
                put_metric("JobSuccess", 1, dimensions=dims)
                return result
            except Exception as exc:
                put_metric("JobFailure", 1, dimensions=dims)
                logger.error("Job %s failed: %s", job_name, exc)
                raise
            finally:
                put_metric("JobDurationSeconds", time.time() - start,
                           unit="Seconds", dimensions=dims)
        return wrapper
    return decorator


def emit_pipeline_metrics(insights: dict):
    s = insights.get("summary", {})
    put_metric("RecordsProcessed", s.get("total_records", 0))
    put_metric("TotalRevenue",     s.get("total_revenue", 0), unit="None")
    put_metric("AnomaliesDetected", len(insights.get("anomalies", [])))
    logger.info("Pipeline metrics emitted to CloudWatch namespace: %s", NAMESPACE)
