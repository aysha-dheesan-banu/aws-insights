"""
Local pipeline runner — runs the full pipeline without AWS Glue.
Uses pandas + local Spark for development and portfolio demos.
"""
import uuid
import logging
import pandas as pd
from pyspark.sql import SparkSession

from src.cleaning.data_cleaner import clean
from src.insights.insight_engine import run_all
from src.insights.narrator import narrate
from src.insights.auto_insights import generate_as_dicts
from src.reporting.report_generator import generate_html_report, save_json_report
from src.reporting.visualizer import generate_all_charts
from src.reporting.dashboard import build as build_dashboard

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def run_local(csv_path: str = "data/sales_data.csv"):
    spark = (SparkSession.builder
             .appName("AutonomousInsightGenerator-Local")
             .master("local[*]")
             .getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    logger.info("Loading dataset: %s", csv_path)
    df = spark.read.csv(csv_path, header=True, inferSchema=True)
    logger.info("Raw rows: %d", df.count())

    df_clean = clean(df)

    # ── insight engine (includes dual-method anomaly detection) ────────────────
    insights = run_all(df_clean)

    # ── rule-based auto insights (ranked by impact score) ───────────────────
    auto_insights = generate_as_dicts(insights)

    # ── legacy narrator sentences (for HTML report) ───────────────────────
    sentences = narrate(insights)

    logger.info("\n" + "="*60)
    logger.info("AUTO-INSIGHTS (ranked by impact):")
    for ins in auto_insights:
        logger.info("  [%s | score=%.0f] %s",
                    ins["category"].upper(), ins["impact_score"], ins["sentence"])
    logger.info("="*60)

    # ── charts + reports ───────────────────────────────────────────────
    df_pandas = pd.read_csv(csv_path)
    batch_id  = str(uuid.uuid4())[:8]

    charts        = generate_all_charts(insights, df_pandas)
    dashboard_path = build_dashboard(df_pandas, insights, auto_insights, batch_id)
    html_path     = generate_html_report(insights, sentences, batch_id)
    json_path     = save_json_report(
        insights,
        sentences,
        batch_id,
        auto_insights=auto_insights,
        sample_rows=df_pandas.head(500).fillna("").to_dict(orient="records"),
    )

    logger.info("Dashboard:   %s", dashboard_path)
    logger.info("HTML report: %s", html_path)
    logger.info("JSON report: %s", json_path)

    spark.stop()
    return insights, auto_insights


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/sales_data.csv")
    args = parser.parse_args()
    run_local(args.csv)
