"""
Pandas-only pipeline runner — no PySpark or AWS required.
Produces the same output/reports/report_<batch_id>.json that the
Flask API and React frontend consume.

Run:  python run_pipeline_pandas.py
      python run_pipeline_pandas.py --csv data/sales_data.csv
"""
import uuid
import json
import re
import logging
import argparse
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import numpy as np

# Import the HTML report generator
from src.reporting.report_generator import generate_html_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

REPORTS_DIR = Path("output/reports")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

_SAFE_ID = re.compile(r"[^a-zA-Z0-9_-]")

REQUIRED_COLUMNS = [
    "sale_id", "sale_date", "product", "category", "region",
    "units_sold", "unit_price", "revenue"
]


def ensure_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Heuristically map columns to the expected schema and fill missing ones."""
    cols = list(df.columns)
    mapping = {}

    # Heuristic rules (normalized names)
    rules = {
        "revenue":    ["salary", "revenue", "price", "amount", "total", "cost"],
        "product":    ["product", "item", "job_title", "title", "name", "service"],
        "category":   ["category", "education_level", "type", "group", "department"],
        "region":     ["region", "location", "city", "country", "state", "branch"],
        "sale_date":  ["sale_date", "date", "timestamp", "time", "created_at"],
        "units_sold": ["units_sold", "units", "quantity", "qty", "count"],
        "unit_price": ["unit_price", "price_per_unit", "rate"],
        "sale_id":    ["sale_id", "id", "transaction_id", "uid"]
    }

    # 1. Try to find matches based on rules
    for target, candidates in rules.items():
        for cand in candidates:
            if cand in cols:
                mapping[target] = cand
                cols.remove(cand)
                break
    
    # 2. Fallback for revenue: highest-valued numeric column
    if "revenue" not in mapping:
        nums = df.select_dtypes(include=[np.number]).columns
        if not nums.empty:
            best = df[nums].mean().idxmax()
            mapping["revenue"] = best

    # 3. Construct mapped dataframe
    from typing import Any
    new_cols: dict[str, Any] = {}
    
    # Process revenue first so unit_price can depend on it
    if "revenue" in mapping:
        new_cols["revenue"] = df[mapping["revenue"]]
        logger.info("Mapped: %s -> revenue", mapping["revenue"])
    else:
        new_cols["revenue"] = 0.0
        logger.info("Default used for: revenue")

    for target in REQUIRED_COLUMNS:
        if target == "revenue": continue
        
        if target in mapping:
            new_cols[target] = df[mapping[target]]
            logger.info("Mapped: %s -> %s", mapping[target], target)
        else:
            if   target == "sale_id":    new_cols[target] = [str(uuid.uuid4()).split("-", 1)[0] for _ in range(len(df))]
            elif target == "sale_date":  new_cols[target] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            elif target == "units_sold": new_cols[target] = 1
            elif target == "region":     new_cols[target] = "Global"
            elif target == "category":   new_cols[target] = "General"
            elif target == "product":    new_cols[target] = "Item"
            elif target == "unit_price": 
                # unit_price is revenue / units_sold if not provided
                new_cols[target] = new_cols["revenue"]
            logger.info("Default used for: %s", target)

    new_df = pd.DataFrame(new_cols, index=df.index)

    # 4. Attach original columns that weren't mapped (for data explorer)
    for c in df.columns:
        if c not in mapping.values() and c not in new_df.columns:
            new_df[c] = df[c]

    return new_df


# ── 1. Cleaning ───────────────────────────────────────────────────────────────

def clean(df: pd.DataFrame) -> pd.DataFrame:
    # df.columns normalization moved to run() for early validation
    before = len(df)
    df = df.drop_duplicates()
    logger.info("Duplicates removed: %d → %d rows", before, len(df))

    df = df.copy()   # avoid SettingWithCopyWarning on all subsequent assignments

    # fill nulls
    num_cols = df.select_dtypes(include="number").columns.tolist()
    str_cols = df.select_dtypes(include="object").columns.tolist()
    df[num_cols] = df[num_cols].fillna(0)
    df[str_cols] = df[str_cols].fillna("Unknown")

    # validate numerics — zero out negatives
    for col in ["revenue", "units_sold", "unit_price"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
            df.loc[df[col] < 0, col] = 0

    df["processed_at"]    = datetime.now(timezone.utc).isoformat()
    df["processing_date"] = datetime.now(timezone.utc).date().isoformat()
    logger.info("Cleaning complete. Rows: %d", len(df))
    return df


# ── 2. Summary stats ──────────────────────────────────────────────────────────

def summary_stats(df: pd.DataFrame) -> dict:
    s = df["revenue"].sum()
    a = df["revenue"].mean()
    mx = df["revenue"].max()
    mn = df["revenue"].min()
    return {
        "total_records":   int(len(df)),
        "total_revenue":   float(np.round(s, 2)),
        "avg_revenue":     float(np.round(a, 2)),
        "max_revenue":     float(np.round(mx, 2)),
        "min_revenue":     float(np.round(mn, 2)),
        "total_units":     int(df["units_sold"].sum()),
        "unique_products": int(df["product"].nunique()),
        "unique_regions":  int(df["region"].nunique()),
    }


# ── 3. Top products ───────────────────────────────────────────────────────────

def top_products(df: pd.DataFrame, n: int = 5) -> list[dict]:
    grp = (df.groupby("product")
             .agg(revenue=("revenue", "sum"), units=("units_sold", "sum"))
             .sort_values("revenue", ascending=False)
             .head(n)
             .reset_index())
    return [{"product": r.product,
             "revenue": float(np.round(r.revenue, 2)),
             "units":   int(r.units)} for r in grp.itertuples()]


# ── 4. Region trends (WoW) ────────────────────────────────────────────────────

def region_trends(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    df["sale_date"] = pd.to_datetime(df["sale_date"], errors="coerce")
    df["week"] = df["sale_date"].dt.isocalendar().week.astype(int)

    weekly = (df.groupby(["region", "week"])["revenue"]
                .sum()
                .reset_index()
                .sort_values(["region", "week"]))

    weekly["prev"] = weekly.groupby("region")["revenue"].shift(1)
    weekly["pct_change"] = np.round(((weekly["revenue"] - weekly["prev"]) / weekly["prev"] * 100).fillna(0), 2)

    latest = weekly["week"].max()
    rows = weekly[weekly["week"] == latest].fillna(0)
    return [{"region": r.region, "week": int(r.week),
             "revenue": float(np.round(r.revenue, 2)),
             "pct_change": float(np.round(r.pct_change, 2))}
            for r in rows.itertuples()]


# ── 5. Sales growth (MoM) ─────────────────────────────────────────────────────

def sales_growth(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["sale_date"] = pd.to_datetime(df["sale_date"], errors="coerce")
    df["month"] = df["sale_date"].dt.month

    monthly = (df.groupby("month")["revenue"]
                 .sum()
                 .reset_index()
                 .sort_values("month"))

    if len(monthly) < 2:
        return {"growth_pct": 0.0, "current_month": None, "previous_month": None}

    curr = monthly.iloc[-1]
    prev = monthly.iloc[-2]
    growth = float(np.round((curr.revenue - prev.revenue) / prev.revenue * 100, 2)) if prev.revenue else 0.0
    return {
        "growth_pct":       growth,
        "current_month":    int(curr.month),
        "previous_month":   int(prev.month),
        "current_revenue":  float(np.round(curr.revenue, 2)),
        "previous_revenue": float(np.round(prev.revenue, 2)),
    }


# ── 6. Anomaly detection (Z-score + IQR) ─────────────────────────────────────

def detect_anomalies(df: pd.DataFrame, col: str = "revenue") -> dict:
    series = df[col].dropna()
    mu, sigma = float(series.mean()), float(series.std())
    q1, q3    = float(series.quantile(0.25)), float(series.quantile(0.75))
    iqr       = q3 - q1

    z_lo,  z_hi  = mu - 3 * sigma,    mu + 3 * sigma
    iq_lo, iq_hi = q1 - 1.5 * iqr,   q3 + 1.5 * iqr

    def _sev(z):
        az = abs(z)
        if az >= 5: return "critical"
        if az >= 4: return "high"
        if az >= 3: return "medium"
        return "low"

    records = []
    for _, row in df.iterrows():
        val = row.get(col)
        if pd.isna(val): continue
        z      = (val - mu) / sigma if sigma else 0.0
        by_z   = val < z_lo  or val > z_hi
        by_iqr = val < iq_lo or val > iq_hi
        if by_z or by_iqr:
            records.append({
                "sale_id":           str(row.get("sale_id", "")),
                "date":              str(row.get("sale_date", "")),
                "product":           str(row.get("product", "")),
                "region":            str(row.get("region", "")),
                col:                 float(np.round(val, 2)),
                "z_score":           float(np.round(z, 3)),
                "severity":          _sev(z),
                "flagged_by_zscore": bool(by_z),
                "flagged_by_iqr":    bool(by_iqr),
                "flagged_by_both":   bool(by_z and by_iqr),
            })

    adf      = pd.DataFrame(records) if records else pd.DataFrame()
    by_prod  = adf.groupby("product").size().to_dict()  if not adf.empty else {}
    by_reg   = adf.groupby("region").size().to_dict()   if not adf.empty else {}
    sev_dist = adf.groupby("severity").size().to_dict() if not adf.empty else {}

    return {
        "anomalies": records,
        "total":     len(records),
        "bounds": {
            "zscore": {"lower": float(np.round(z_lo, 2)),  "upper": float(np.round(z_hi, 2)),  "threshold": 3.0},
            "iqr":    {"lower": float(np.round(iq_lo, 2)), "upper": float(np.round(iq_hi, 2)), "multiplier": 1.5},
            "mean":   float(np.round(mu, 2)),
            "std_dev": float(np.round(sigma, 2)),
        },
        "method_counts": {
            "zscore_only": sum(1 for r in records if r["flagged_by_zscore"] and not r["flagged_by_iqr"]),
            "iqr_only":    sum(1 for r in records if r["flagged_by_iqr"]    and not r["flagged_by_zscore"]),
            "both":        sum(1 for r in records if r["flagged_by_both"]),
        },
        "by_product":    by_prod,
        "by_region":     by_reg,
        "severity_dist": sev_dist,
    }


# ── 7. Auto insights ──────────────────────────────────────────────────────────

def auto_insights(insights: dict) -> list[dict]:
    results = []
    g   = insights.get("sales_growth", {})
    top = insights.get("top_products", [])
    ad  = insights.get("anomaly_detection", {})
    s   = insights.get("summary", {})

    # growth
    pct = g.get("growth_pct", 0)
    if pct:
        direction = "grew" if pct > 0 else "declined"
        results.append({"category": "growth",
                         "title": f"MoM Sales {'Growth' if pct > 0 else 'Decline'}",
                         "sentence": f"Revenue {direction} by {abs(pct):.1f}% in month {g.get('current_month')} vs {g.get('previous_month')} (${g.get('previous_revenue',0):,.0f} → ${g.get('current_revenue',0):,.0f}).",
                         "impact_score": min(abs(pct), 100)})

    # top product
    if top:
        b = top[0]
        results.append({"category": "product",
                         "title": "Top Revenue Product",
                         "sentence": f"'{b['product']}' leads with ${b['revenue']:,.0f} revenue and {b['units']:,} units sold.",
                         "impact_score": 85})

    # lowest product
    if len(top) >= 2:
        w = top[-1]
        gap = round((top[0]["revenue"] - w["revenue"]) / top[0]["revenue"] * 100, 1)
        results.append({"category": "product",
                         "title": "Lowest Performing Product",
                         "sentence": f"'{w['product']}' generated ${w['revenue']:,.0f} — {gap}% below the leader.",
                         "impact_score": 40})

    # region spikes
    for r in insights.get("region_trends", []):
        p = r.get("pct_change", 0)
        if abs(p) >= 20:
            word = "surged" if p > 0 else "dropped"
            results.append({"category": "region",
                             "title": f"Region {'Spike' if p > 0 else 'Drop'}",
                             "sentence": f"The {r['region']} region {word} by {abs(p):.1f}% WoW (${r['revenue']:,.0f} this week).",
                             "impact_score": min(abs(p), 100)})

    # anomaly summary
    total = ad.get("total", 0)
    sev   = ad.get("severity_dist", {})
    mc    = ad.get("method_counts", {})
    if total == 0:
        results.append({"category": "anomaly", "title": "No Anomalies",
                         "sentence": "No revenue anomalies detected in this batch.",
                         "impact_score": 10})
    else:
        crit = sev.get("critical", 0)
        high = sev.get("high", 0)
        score = min(total * 2 + crit * 20 + high * 10, 100)
        results.append({"category": "anomaly",
                         "title": "Revenue Anomalies Detected",
                         "sentence": f"{total} anomalous transactions ({crit} critical, {high} high). {mc.get('both',0)} flagged by both methods.",
                         "impact_score": score})

        crits = [a for a in ad.get("anomalies", []) if a.get("severity") == "critical"]
        if crits:
            worst = max(crits, key=lambda x: x["revenue"])
            results.append({"category": "anomaly",
                             "title": "Critical Anomaly",
                             "sentence": f"⚠ Sale '{worst['sale_id']}' in {worst['region']} recorded ${worst['revenue']:,.0f} (Z-score: {worst['z_score']:.1f}). Review immediately.",
                             "impact_score": 100})

    # concentration risk
    if top and s.get("total_revenue"):
        share = round(top[0]["revenue"] / s["total_revenue"] * 100, 1)
        if share >= 30:
            results.append({"category": "risk",
                             "title": "High Revenue Concentration",
                             "sentence": f"'{top[0]['product']}' accounts for {share}% of total revenue — concentration risk.",
                             "impact_score": 70})

    results.sort(key=lambda x: x["impact_score"], reverse=True)
    return results


# ── 8. Narrator ───────────────────────────────────────────────────────────────

MONTHS = {1:"January",2:"February",3:"March",4:"April",5:"May",6:"June",
          7:"July",8:"August",9:"September",10:"October",11:"November",12:"December"}

def narrate(insights: dict) -> list[str]:
    s   = insights.get("summary", {})
    g   = insights.get("sales_growth", {})
    top = insights.get("top_products", [])
    ad  = insights.get("anomaly_detection", {})
    sentences = []

    sentences.append(
        f"The dataset contains {s.get('total_records',0):,} records covering "
        f"{s.get('unique_products',0)} products across {s.get('unique_regions',0)} regions, "
        f"with total revenue of ${s.get('total_revenue',0):,.2f}."
    )
    pct = g.get("growth_pct", 0)
    if pct:
        curr_m = MONTHS.get(g.get("current_month"), "current month")
        prev_m = MONTHS.get(g.get("previous_month"), "previous month")
        direction = "increased" if pct >= 0 else "decreased"
        sentences.append(
            f"Overall sales {direction} by {abs(pct):.1f}% in {curr_m} "
            f"compared to {prev_m} (${g.get('previous_revenue',0):,.2f} → ${g.get('current_revenue',0):,.2f})."
        )
    if top:
        b = top[0]
        sentences.append(f"'{b['product']}' is the top-performing product with ${b['revenue']:,.2f} revenue and {b['units']:,} units sold.")

    raw_trends = insights.get("region_trends")
    if not isinstance(raw_trends, list):
        raw_trends = []
    
    # Sort and then manually take first 3 to avoid slice-on-unknown-list-type errors
    sorted_trends = sorted(raw_trends, key=lambda x: abs(x.get("pct_change", 0)), reverse=True)
    top_n_trends = []
    for i in range(min(3, len(sorted_trends))):
        top_n_trends.append(sorted_trends[i])
    for r in top_n_trends:
        p_change = r.get("pct_change", 0)
        if p_change:
            d = "increased" if p_change >= 0 else "decreased"
            sentences.append(f"Sales in the {r.get('region', 'Unknown')} region {d} by {abs(p_change):.1f}% compared to the previous week.")

    total = ad.get("total", 0)
    if total > 0:
        anoms = ad.get("anomalies", [])
        if anoms:
            a0 = anoms[0]
            sentences.append(f"⚠ {total} anomalous transactions detected. Example: sale '{a0.get('sale_id','')}' in {a0.get('region','')} recorded ${a0.get('revenue',0):,.2f}.")
    else:
        sentences.append("No significant revenue anomalies detected in this batch.")

    return sentences


# ── 9. Orchestrator ───────────────────────────────────────────────────────────

def run(csv_path: str = "data/sales_data.csv", user_email: str = "") -> str:
    logger.info("Loading: %s", csv_path)
    df = pd.read_csv(csv_path)
    logger.info("Raw rows: %d", len(df))

    # normalize column names
    df.columns = [re.sub(r"[^a-z0-9]+", "_", c.strip().lower()) for c in df.columns]
    df = ensure_schema(df)

    df = clean(df)

    insights = {
        "summary":          summary_stats(df),
        "top_products":     top_products(df),
        "region_trends":    region_trends(df),
        "sales_growth":     sales_growth(df),
        "anomaly_detection": detect_anomalies(df),
        "anomalies":        detect_anomalies(df).get("anomalies", []),
    }

    ai        = auto_insights(insights)
    sentences = narrate(insights)
    insights["auto_insights"] = ai

    batch_id = str(uuid.uuid4()).split("-", 1)[0]
    safe_id  = _SAFE_ID.sub("", batch_id)

    payload = {
        "batch_id":     safe_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "user_email":   user_email,
        "insights":     insights,
        "narrative":    sentences,
        "sample_rows":  df.head(500).fillna("").to_dict(orient="records"),
    }

    out = REPORTS_DIR / f"report_{safe_id}.json"
    out.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    
    # Also generate HTML report to fix 404 error in UI
    try:
        generate_html_report(insights, sentences, safe_id)
        logger.info("HTML report generated: report_%s.html", safe_id)
    except Exception as e:
        logger.error("Failed to generate HTML report: %s", e)

    logger.info("=" * 55)
    logger.info("INSIGHTS:")
    for ins in ai:
        logger.info("  [%s | %s/100] %s", ins["category"].upper(), ins["impact_score"], ins["sentence"])
    logger.info("=" * 55)
    logger.info("Report saved → %s", out)
    ad_report = insights.get("anomaly_detection")
    if isinstance(ad_report, dict):
        logger.info("Anomalies detected: %d", ad_report.get("total", 0))
    return str(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/sales_data.csv")
    args = parser.parse_args()
    run(args.csv)
