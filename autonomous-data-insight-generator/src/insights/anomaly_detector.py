"""
Dual-method anomaly detector: Z-score + IQR with severity scoring.
Operates on a pandas DataFrame for speed in local mode;
accepts a PySpark DF and converts internally when needed.
"""
import math
import logging
import pandas as pd

logger = logging.getLogger(__name__)

# ── helpers ───────────────────────────────────────────────────────────────────

def _zscore_bounds(series: pd.Series, threshold: float = 3.0) -> tuple[float, float]:
    mu, sigma = series.mean(), series.std()
    return mu - threshold * sigma, mu + threshold * sigma


def _iqr_bounds(series: pd.Series, multiplier: float = 1.5) -> tuple[float, float]:
    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    return q1 - multiplier * iqr, q3 + multiplier * iqr


def _severity(z: float) -> str:
    az = abs(z)
    if az >= 5:  return "critical"
    if az >= 4:  return "high"
    if az >= 3:  return "medium"
    return "low"


# ── core detection ────────────────────────────────────────────────────────────

def detect(df: pd.DataFrame,
           col: str = "revenue",
           zscore_threshold: float = 3.0,
           iqr_multiplier: float = 1.5) -> dict:
    """
    Returns a dict with:
      - anomalies      : list of flagged rows (union of both methods)
      - bounds         : z-score and IQR bounds used
      - method_counts  : how many each method flagged
      - by_product     : anomaly count per product
      - by_region      : anomaly count per region
      - severity_dist  : count per severity level
    """
    series = df[col].dropna()
    mu, sigma = series.mean(), series.std()

    z_lo, z_hi   = _zscore_bounds(series, zscore_threshold)
    iq_lo, iq_hi = _iqr_bounds(series, iqr_multiplier)

    # flag each row
    records = []
    for _, row in df.iterrows():
        val = row.get(col)
        if pd.isna(val):
            continue
        z = (val - mu) / sigma if sigma else 0.0
        by_z   = val < z_lo  or val > z_hi
        by_iqr = val < iq_lo or val > iq_hi

        if by_z or by_iqr:
            records.append({
                "sale_id":   row.get("sale_id", ""),
                "date":      str(row.get("sale_date", "")),
                "product":   row.get("product", ""),
                "region":    row.get("region", ""),
                col:         round(float(val), 2),
                "z_score":   round(z, 3),
                "severity":  _severity(z),
                "flagged_by_zscore": by_z,
                "flagged_by_iqr":    by_iqr,
                "flagged_by_both":   by_z and by_iqr,
            })

    # aggregations
    adf = pd.DataFrame(records) if records else pd.DataFrame()

    by_product = (adf.groupby("product").size().to_dict()
                  if not adf.empty else {})
    by_region  = (adf.groupby("region").size().to_dict()
                  if not adf.empty else {})
    sev_dist   = (adf.groupby("severity").size().to_dict()
                  if not adf.empty else {})

    result = {
        "anomalies": records,
        "total":     len(records),
        "bounds": {
            "zscore":  {"lower": round(z_lo, 2),  "upper": round(z_hi, 2),
                        "threshold": zscore_threshold},
            "iqr":     {"lower": round(iq_lo, 2), "upper": round(iq_hi, 2),
                        "multiplier": iqr_multiplier},
            "mean":    round(mu, 2),
            "std_dev": round(sigma, 2),
        },
        "method_counts": {
            "zscore_only": sum(1 for r in records if r["flagged_by_zscore"] and not r["flagged_by_iqr"]),
            "iqr_only":    sum(1 for r in records if r["flagged_by_iqr"]    and not r["flagged_by_zscore"]),
            "both":        sum(1 for r in records if r["flagged_by_both"]),
        },
        "by_product":   by_product,
        "by_region":    by_region,
        "severity_dist": sev_dist,
    }

    logger.info(
        "Anomaly detection complete — total: %d | z-score only: %d | IQR only: %d | both: %d",
        result["total"],
        result["method_counts"]["zscore_only"],
        result["method_counts"]["iqr_only"],
        result["method_counts"]["both"],
    )
    return result


def from_spark(spark_df, col: str = "revenue", **kwargs) -> dict:
    """Convenience wrapper: converts PySpark DF → pandas then runs detect()."""
    return detect(spark_df.toPandas(), col=col, **kwargs)
