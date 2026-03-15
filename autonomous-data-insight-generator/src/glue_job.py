"""
AWS Glue ETL Job — entry point executed by Glue with job bookmarks enabled.
Reads raw S3 CSV → cleans → writes curated Parquet → runs insight engine.
"""
import sys
import json
import logging
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.context import SparkContext

# local modules (uploaded as --extra-py-files to Glue)
from src.cleaning.data_cleaner import clean
from src.insights.insight_engine import run_all
from src.insights.narrator import narrate
from src.reporting.report_generator import save_json_report, upload_report_to_s3
from src.monitoring.cloudwatch_monitor import emit_pipeline_metrics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

args = getResolvedOptions(sys.argv, [
    "JOB_NAME", "RAW_BUCKET", "CURATED_BUCKET", "REPORT_BUCKET", "DATABASE_NAME"
])

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args["JOB_NAME"], args)

RAW_PATH     = f"s3://{args['RAW_BUCKET']}/raw/sales/"
CURATED_PATH = f"s3://{args['CURATED_BUCKET']}/curated/sales/"

# ── 1. Ingest (bookmark ensures only new files are read) ──────────────────────
logger.info("Reading raw data from %s", RAW_PATH)
raw_dyf = glueContext.create_dynamic_frame.from_options(
    connection_type="s3",
    connection_options={"paths": [RAW_PATH], "recurse": True},
    format="csv",
    format_options={"withHeader": True, "separator": ","},
    transformation_ctx="raw_source"          # bookmark key
)
df = raw_dyf.toDF()
logger.info("Raw rows ingested: %d", df.count())

# ── 2. Clean ──────────────────────────────────────────────────────────────────
df_clean = clean(df)

# ── 3. Write curated Parquet (partitioned by region + processing_date) ────────
(df_clean.write
         .mode("append")
         .partitionBy("region", "processing_date")
         .parquet(CURATED_PATH))
logger.info("Curated data written to %s", CURATED_PATH)

# ── 4. Run insight engine ─────────────────────────────────────────────────────
insights  = run_all(df_clean)
sentences = narrate(insights)

for s in sentences:
    logger.info("INSIGHT: %s", s)

# ── 5. Save JSON report & upload ──────────────────────────────────────────────
import uuid
batch_id = str(uuid.uuid4())[:8]
report_path = save_json_report(insights, sentences, batch_id)
upload_report_to_s3(report_path, args["REPORT_BUCKET"])

# ── 6. Emit CloudWatch metrics ────────────────────────────────────────────────
emit_pipeline_metrics(insights)

job.commit()
logger.info("Glue job completed successfully. Batch: %s", batch_id)
