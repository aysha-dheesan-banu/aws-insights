# Validation Guide — Autonomous Data Insight Generator

## 1. Local Pipeline Validation

### Step 1 — Generate dataset
```bash
cd data && python generate_sample_data.py
```
Expected output:
```
Dataset created: 1020 rows, ['sale_id', 'sale_date', 'product', ...]
```

### Step 2 — Run pipeline
```bash
python -m src.pipeline_runner --csv data/sales_data.csv
```
Expected log lines:
```
INFO  Raw rows: 1020
INFO  Duplicates removed: 1020 → 1000 rows
INFO  Cleaning complete. Final row count: 1000
INFO  Running insight engine…
INFO  INSIGHT: The dataset contains 1,000 records...
INFO  INSIGHT: Overall sales increased by X.X%...
INFO  HTML report: output/reports/report_XXXXXXXX.html
```

### Step 3 — Run unit tests
```bash
pytest tests/ -v
```
All 7 tests should pass.

---

## 2. Cleaning Validation Checklist

| Check | How to Verify |
|---|---|
| No duplicate rows | `df.count() == df.dropDuplicates().count()` |
| No null revenue | `df.filter(col('revenue').isNull()).count() == 0` |
| No negative revenue | `df.filter(col('revenue') < 0).count() == 0` |
| Column names lowercase | All columns match `[a-z0-9_]+` |
| `processed_at` column exists | `'processed_at' in df.columns` |

---

## 3. Insight Validation

### Top Products
- Verify the top product has the highest `SUM(revenue)` in the raw data.
- Cross-check with Athena query #1 in `infrastructure/athena/queries.sql`.

### Region Trends
- Verify `pct_change` formula: `(current - previous) / previous * 100`
- A region with no previous week data should show `pct_change = 0.0`.

### Anomaly Detection
- Manually compute Q1, Q3, IQR from the dataset.
- Confirm all flagged transactions have `revenue > Q3 + 3 * IQR`.
- Typical anomaly count for the sample dataset: 20–40 records.

### Narrator
- Each sentence must be grammatically correct.
- Percentages must match the underlying insight dict values.

---

## 4. AWS Glue Validation

### Verify job bookmark is working
1. Run the Glue job once — note records processed.
2. Upload the same CSV again — records processed should be 0 (bookmark skips it).
3. Upload a new CSV — only new records should be processed.

### Verify Parquet output
```bash
aws s3 ls s3://adig-curated-data/curated/sales/ --recursive
```
Expected: folders like `region=North/processing_date=2024-01-15/part-*.parquet`

### Verify Glue Data Catalog
```bash
aws glue get-table --database-name adig_db --name sales
```

---

## 5. Athena Validation

Run query #1 from `infrastructure/athena/queries.sql`.
Compare results to the HTML report's "Top Products" table — they must match.

Run query #4 (anomaly detection).
Compare to the "Anomalies" section of the HTML report — same records should appear.

---

## 6. CloudWatch Validation

After a successful Glue run:
1. Open CloudWatch → Metrics → Custom Namespaces → `AutonomousInsightGenerator`
2. Verify these metrics have data points:
   - `RecordsProcessed`
   - `JobSuccess`
   - `JobDurationSeconds`
   - `TotalRevenue`
   - `AnomaliesDetected`
3. Open the `adig-pipeline-dashboard` dashboard — all 5 widgets should show data.

---

## 7. Report Validation

Open `output/reports/report_<batch_id>.html` in a browser:
- [ ] Key metrics grid shows correct values
- [ ] All 4 insight sentences are present
- [ ] Top Products table has 5 rows
- [ ] Region Trends table has 5 rows
- [ ] Anomalies table is populated (or shows "No anomalies")
- [ ] All 4 chart iframes load correctly

---

## 8. Known Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| IQR anomaly detection is univariate | Misses multivariate anomalies | Add Isolation Forest in v2 |
| Glue job bookmark is file-level | Can't detect new rows in existing files | Use append-only file naming |
| Charts require kaleido for PNG export | PNG export may fail silently | HTML charts always work |
| Local Spark uses all CPU cores | Slow on low-spec machines | Use `local[2]` to limit cores |
