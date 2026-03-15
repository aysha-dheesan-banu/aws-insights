# System Design — Autonomous Data Insight Generator

## 1. Goals and Non-Goals

**Goals**
- Fully automated, zero-touch data analysis pipeline
- Incremental processing (no reprocessing of old data)
- Human-readable insight generation
- Production-ready monitoring and alerting

**Non-Goals**
- Real-time streaming (batch-oriented by design)
- ML model training (rule-based insights only)
- Multi-tenant isolation

---

## 2. Architecture Decisions

### 2.1 AWS Glue with Job Bookmarks
Glue job bookmarks track the last processed S3 object key. On each run, only files
added after the previous run are read. This avoids reprocessing and keeps costs low.

### 2.2 PySpark for Cleaning and Insights
PySpark scales horizontally across Glue workers. The same cleaning and insight code
runs locally (Spark local mode) for development and on Glue for production — no
code changes needed.

### 2.3 Parquet + Partitioning
Curated data is written as Parquet partitioned by `region` and `processing_date`.
Athena reads only the relevant partitions, reducing scan costs by up to 90% for
region- or date-filtered queries.

### 2.4 IQR-Based Anomaly Detection
The interquartile range method (Q3 + 3×IQR) is chosen over z-score because:
- It is robust to non-normal distributions (revenue is typically right-skewed)
- No assumption of normality
- Single-pass computation via `approxQuantile` (efficient on large datasets)

### 2.5 Narrator Pattern
The insight engine returns structured dicts. The narrator converts them to sentences.
This separation means the same insights can be rendered as HTML, JSON, email, or Slack
messages without changing the engine.

---

## 3. Data Flow

```
[CSV Upload to S3]
        │
        ▼
[Glue Job Triggered]  ← EventBridge rule on S3 PutObject
        │
        ├─ [Bookmark check] → skip already-processed files
        │
        ├─ [Cleaning]
        │     normalize → deduplicate → fill nulls → validate
        │
        ├─ [Insight Engine]
        │     top_products → region_trends → sales_growth → anomalies
        │
        ├─ [Narrator] → list of sentences
        │
        ├─ [Report Generator] → HTML + JSON → S3 reports bucket
        │
        ├─ [Parquet Writer] → S3 curated bucket (partitioned)
        │
        └─ [CloudWatch] → custom metrics emitted
```

---

## 4. Storage Schema

### Raw Layer (`s3://adig-raw-data/raw/sales/`)
- Format: CSV
- Retention: 90 days (lifecycle rule)
- No schema enforcement

### Curated Layer (`s3://adig-curated-data/curated/sales/`)
- Format: Parquet (Snappy compressed)
- Partitioned by: `region=*/processing_date=*`
- Schema enforced by Glue Data Catalog

### Reports Layer (`s3://adig-reports/reports/`)
- Format: HTML + JSON
- Named: `report_<batch_id>.html`

---

## 5. Insight Engine Logic

| Insight | Method | Output |
|---|---|---|
| Top Products | GroupBy + SUM + ORDER | Top N by revenue |
| Region Trends | Window LAG + % change | WoW % per region |
| Sales Growth | Monthly aggregation | MoM % change |
| Anomalies | IQR × 3 bounds | List of outlier transactions |
| Summary Stats | Multi-agg | Count, sum, avg, min, max |

---

## 6. Monitoring Strategy

| Metric | Alarm Threshold | Action |
|---|---|---|
| JobFailure | ≥ 1 | SNS → email alert |
| AnomaliesDetected | > 50 | SNS → email alert |
| JobDurationSeconds | > 1800s | SNS → email alert |
| RecordsProcessed | — | Dashboard only |
| TotalRevenue | — | Dashboard only |

---

## 7. Cost Estimate (AWS)

| Service | Usage | Estimated Monthly Cost |
|---|---|---|
| AWS Glue | 2 DPUs × 30 runs × 10 min | ~$4.40 |
| Amazon S3 | 10 GB storage + requests | ~$0.30 |
| Amazon Athena | 100 queries × 10 MB scanned | ~$0.05 |
| CloudWatch | 5 custom metrics + dashboard | ~$3.50 |
| **Total** | | **~$8.25/month** |

---

## 8. Scalability

- Increase Glue `NumberOfWorkers` for larger datasets (linear scale-out)
- Add more partitions (e.g., `category`) for finer Athena pruning
- Replace CSV with Parquet in the raw layer for faster ingestion
- Add SQS queue between S3 events and Glue for burst handling
