"""
Automated Insight Engine — detects trends, top performers, and anomalies.
Returns structured insight dicts consumed by the report generator.
Anomaly detection delegates to anomaly_detector (Z-score + IQR dual method).
"""
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.window import Window
import logging

from src.insights.anomaly_detector import from_spark as detect_anomalies_advanced

logger = logging.getLogger(__name__)


# ── Top Products ──────────────────────────────────────────────────────────────

def top_products(df: DataFrame, n: int = 5) -> list[dict]:
    rows = (df.groupBy("product")
              .agg(F.sum("revenue").alias("total_revenue"),
                   F.sum("units_sold").alias("total_units"))
              .orderBy(F.desc("total_revenue"))
              .limit(n)
              .collect())
    return [{"product": r.product, "revenue": round(r.total_revenue, 2),
             "units": int(r.total_units)} for r in rows]


# ── Region Trends ─────────────────────────────────────────────────────────────

def region_trends(df: DataFrame) -> list[dict]:
    """Week-over-week revenue change per region."""
    weekly = (df.withColumn("week", F.weekofyear("sale_date"))
                .groupBy("region", "week")
                .agg(F.sum("revenue").alias("weekly_revenue")))

    w = Window.partitionBy("region").orderBy("week")
    weekly = weekly.withColumn("prev_revenue", F.lag("weekly_revenue").over(w)) \
                   .withColumn("pct_change",
                               F.round((F.col("weekly_revenue") - F.col("prev_revenue"))
                                       / F.col("prev_revenue") * 100, 2))

    latest_week = weekly.agg(F.max("week")).collect()[0][0]
    rows = weekly.filter(F.col("week") == latest_week).collect()

    return [{"region": r.region, "week": r.week,
             "revenue": round(r.weekly_revenue, 2),
             "pct_change": float(r.pct_change) if r.pct_change else 0.0}
            for r in rows]


# ── Sales Growth ──────────────────────────────────────────────────────────────

def sales_growth(df: DataFrame) -> dict:
    """Month-over-month total revenue growth."""
    monthly = (df.withColumn("month", F.month("sale_date"))
                 .groupBy("month")
                 .agg(F.sum("revenue").alias("monthly_revenue"))
                 .orderBy("month"))

    rows = monthly.collect()
    if len(rows) < 2:
        return {"growth_pct": 0.0, "current_month": None, "previous_month": None}

    curr, prev = rows[-1], rows[-2]
    growth = round((curr.monthly_revenue - prev.monthly_revenue) / prev.monthly_revenue * 100, 2)
    return {"growth_pct": growth,
            "current_month": curr.month,
            "previous_month": prev.month,
            "current_revenue": round(curr.monthly_revenue, 2),
            "previous_revenue": round(prev.monthly_revenue, 2)}


# ── Anomaly Detection (Z-score + IQR dual method) ────────────────────────────

def detect_anomalies(df: DataFrame, col: str = "revenue") -> dict:
    """Delegates to the dual-method anomaly detector (Z-score + IQR)."""
    return detect_anomalies_advanced(df, col=col)


# ── Summary Statistics ────────────────────────────────────────────────────────

def summary_stats(df: DataFrame) -> dict:
    agg = df.agg(
        F.count("*").alias("total_records"),
        F.sum("revenue").alias("total_revenue"),
        F.avg("revenue").alias("avg_revenue"),
        F.max("revenue").alias("max_revenue"),
        F.min("revenue").alias("min_revenue"),
        F.sum("units_sold").alias("total_units"),
        F.countDistinct("product").alias("unique_products"),
        F.countDistinct("region").alias("unique_regions"),
    ).collect()[0]

    return {k: round(v, 2) if isinstance(v, float) else v
            for k, v in agg.asDict().items()}


# ── Orchestrator ──────────────────────────────────────────────────────────────

def run_all(df: DataFrame) -> dict:
    logger.info("Running insight engine…")
    return {
        "summary":          summary_stats(df),
        "top_products":     top_products(df),
        "region_trends":    region_trends(df),
        "sales_growth":     sales_growth(df),
        "anomaly_detection": detect_anomalies(df),
        # keep legacy key so narrator + report_generator don't break
        "anomalies": detect_anomalies(df).get("anomalies", []),
    }
