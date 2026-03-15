# Autonomous Data Insight Generator (ADIG)

An end-to-end, serverless data pipeline that automatically ingests sales datasets,
cleans them, detects trends and anomalies, and generates human-readable insight
reports — with zero manual intervention.

---

## Architecture Overview

```
S3 Raw Bucket
     │  (CSV upload triggers EventBridge)
     ▼
AWS Glue ETL Job  ←── Job Bookmarks (incremental)
     │
     ├── Data Cleaning Engine (PySpark)
     │       • normalize columns
     │       • drop duplicates
     │       • fill nulls
     │       • validate numerics
     │
     ├── Insight Engine (PySpark)
     │       • top products
     │       • region WoW trends
     │       • MoM growth
     │       • IQR anomaly detection
     │
     ├── Narrator → human-readable sentences
     │
     ├── Report Generator → HTML + JSON
     │
     └── S3 Curated Bucket (Parquet, partitioned)
              │
              ▼
         Amazon Athena  (SQL analytics)
              │
         CloudWatch  (metrics + alarms + dashboard)
```

---

## Quick Start (Local)

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate sample dataset
```bash
cd data
python generate_sample_data.py
```

### 3. Run the full pipeline locally
```bash
python -m src.pipeline_runner --csv data/sales_data.csv
```

### 4. Open the report
```
output/reports/report_<batch_id>.html
```

---

## AWS Deployment

### Prerequisites
- AWS CLI configured (`aws configure`)
- Python 3.10+
- Permissions: S3, Glue, Athena, CloudWatch, IAM

### Step 1 — Create S3 buckets and IAM role
```bash
python infrastructure/s3/setup_buckets.py
```

### Step 2 — Upload Glue scripts
```bash
# Zip the src package
cd autonomous-data-insight-generator
zip -r src.zip src/

# Upload scripts
aws s3 cp src/glue_job.py  s3://adig-scripts/
aws s3 cp src.zip          s3://adig-scripts/
```

### Step 3 — Create Glue job and crawler
```bash
# Edit infrastructure/glue/setup_glue.py — replace ACCOUNT_ID
python infrastructure/glue/setup_glue.py
```

### Step 4 — Set up CloudWatch monitoring
```bash
# Edit infrastructure/cloudwatch/setup_monitoring.py — replace ACCOUNT_ID and SNS ARN
python infrastructure/cloudwatch/setup_monitoring.py
```

### Step 5 — Upload a dataset and trigger the pipeline
```bash
python -m src.ingestion.s3_uploader --bucket adig-raw-data --dir data/
```

### Step 6 — Run the Glue job
```bash
aws glue start-job-run --job-name adig-insight-pipeline
```

### Step 7 — Query with Athena
Open the AWS Athena console and run queries from `infrastructure/athena/queries.sql`.

---

## Project Structure

```
autonomous-data-insight-generator/
├── data/
│   └── generate_sample_data.py     # Creates sales_data.csv
├── src/
│   ├── ingestion/
│   │   └── s3_uploader.py
│   ├── cleaning/
│   │   └── data_cleaner.py
│   ├── insights/
│   │   ├── insight_engine.py
│   │   └── narrator.py
│   ├── reporting/
│   │   ├── report_generator.py
│   │   └── visualizer.py
│   ├── monitoring/
│   │   └── cloudwatch_monitor.py
│   ├── glue_job.py                 # AWS Glue entry point
│   └── pipeline_runner.py          # Local runner
├── infrastructure/
│   ├── s3/setup_buckets.py
│   ├── glue/setup_glue.py
│   ├── athena/queries.sql
│   └── cloudwatch/setup_monitoring.py
├── tests/
│   └── test_pipeline.py
├── docs/
│   ├── design.md
│   ├── validation.md
│   └── blog.md
├── output/                         # Generated locally (gitignored)
│   ├── charts/
│   └── reports/
├── requirements.txt
└── README.md
```

---

## Running Tests
```bash
pytest tests/ -v
```

---

## Environment Variables (optional overrides)
| Variable | Default | Description |
|---|---|---|
| `AWS_REGION` | `us-east-1` | AWS region |
| `ADIG_RAW_BUCKET` | `adig-raw-data` | Raw S3 bucket |
| `ADIG_CURATED_BUCKET` | `adig-curated-data` | Curated S3 bucket |
| `ADIG_REPORT_BUCKET` | `adig-reports` | Reports S3 bucket |

---

## Key Design Decisions
- **Job bookmarks** ensure only new files are processed on each Glue run (no reprocessing).
- **IQR × 3** anomaly detection is robust to skewed revenue distributions.
- **Parquet + partitioning** by `region` and `processing_date` enables Athena partition pruning.
- **CloudWatch custom namespace** keeps ADIG metrics isolated from other services.
