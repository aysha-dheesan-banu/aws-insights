"""
Insight Narrator — converts structured insight dicts into human-readable sentences.
"""
from datetime import datetime


MONTH_NAMES = {1:"January",2:"February",3:"March",4:"April",5:"May",6:"June",
               7:"July",8:"August",9:"September",10:"October",11:"November",12:"December"}


def _direction(pct: float) -> str:
    return "increased" if pct >= 0 else "decreased"


def narrate(insights: dict) -> list[str]:
    sentences = []
    s = insights.get("summary", {})
    g = insights.get("sales_growth", {})
    top = insights.get("top_products", [])
    regions = insights.get("region_trends", [])
    anomalies = insights.get("anomalies", [])

    # Summary
    sentences.append(
        f"The dataset contains {s.get('total_records', 0):,} records covering "
        f"{s.get('unique_products', 0)} products across {s.get('unique_regions', 0)} regions, "
        f"with total revenue of ${s.get('total_revenue', 0):,.2f}."
    )

    # Growth
    if g.get("growth_pct") is not None:
        curr_m = MONTH_NAMES.get(g.get("current_month"), "current month")
        prev_m = MONTH_NAMES.get(g.get("previous_month"), "previous month")
        direction = _direction(g["growth_pct"])
        sentences.append(
            f"Overall sales {direction} by {abs(g['growth_pct']):.1f}% in {curr_m} "
            f"compared to {prev_m} (${g.get('previous_revenue', 0):,.2f} → "
            f"${g.get('current_revenue', 0):,.2f})."
        )

    # Top product
    if top:
        best = top[0]
        sentences.append(
            f"'{best['product']}' is the top-performing product with "
            f"${best['revenue']:,.2f} in revenue and {best['units']:,} units sold."
        )

    # Region trends
    for r in sorted(regions, key=lambda x: abs(x["pct_change"]), reverse=True)[:3]:
        if r["pct_change"] != 0:
            direction = _direction(r["pct_change"])
            sentences.append(
                f"Sales in the {r['region']} region {direction} by "
                f"{abs(r['pct_change']):.1f}% compared to the previous week."
            )

    # Anomalies
    if anomalies:
        sentences.append(
            f"⚠ {len(anomalies)} anomalous transactions detected. "
            f"Example: sale '{anomalies[0]['sale_id']}' in {anomalies[0]['region']} "
            f"recorded unusually high revenue of ${anomalies[0]['revenue']:,.2f}."
        )
    else:
        sentences.append("No significant revenue anomalies detected in this batch.")

    return sentences
