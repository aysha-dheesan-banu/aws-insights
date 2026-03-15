"""
Rule-based automatic insight engine.
Each rule is a function that receives the full insights dict and returns
zero or more Insight objects ranked by impact_score (0–100).
The orchestrator fires all rules and returns them sorted by score.
"""
from __future__ import annotations
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Insight:
    category:     str          # e.g. "growth", "anomaly", "product", "region"
    title:        str
    sentence:     str
    impact_score: float        # 0–100; higher = more important
    data:         dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"category": self.category, "title": self.title,
                "sentence": self.sentence, "impact_score": self.impact_score,
                "data": self.data}


# ── individual rules ──────────────────────────────────────────────────────────

def _rule_sales_growth(ins: dict) -> list[Insight]:
    g = ins.get("sales_growth", {})
    pct = g.get("growth_pct", 0.0)
    if pct == 0:
        return []
    direction = "grew" if pct > 0 else "declined"
    score = min(abs(pct), 100)
    return [Insight(
        category="growth",
        title=f"Month-over-Month Sales {'Growth' if pct > 0 else 'Decline'}",
        sentence=(f"Revenue {direction} by {abs(pct):.1f}% in month "
                  f"{g.get('current_month')} vs month {g.get('previous_month')} "
                  f"(${g.get('previous_revenue', 0):,.0f} → "
                  f"${g.get('current_revenue', 0):,.0f})."),
        impact_score=score,
        data=g,
    )]


def _rule_top_product(ins: dict) -> list[Insight]:
    top = ins.get("top_products", [])
    if not top:
        return []
    best = top[0]
    return [Insight(
        category="product",
        title="Top Revenue Product",
        sentence=(f"'{best['product']}' leads all products with "
                  f"${best['revenue']:,.0f} in revenue and "
                  f"{best['units']:,} units sold."),
        impact_score=85,
        data=best,
    )]


def _rule_underperforming_product(ins: dict) -> list[Insight]:
    top = ins.get("top_products", [])
    if len(top) < 2:
        return []
    worst = top[-1]
    best  = top[0]
    gap_pct = round((best["revenue"] - worst["revenue"]) / best["revenue"] * 100, 1)
    return [Insight(
        category="product",
        title="Lowest Performing Product",
        sentence=(f"'{worst['product']}' is the lowest performer among top products, "
                  f"generating ${worst['revenue']:,.0f} — "
                  f"{gap_pct}% below the leader."),
        impact_score=40,
        data=worst,
    )]


def _rule_region_spike(ins: dict) -> list[Insight]:
    results = []
    for r in ins.get("region_trends", []):
        pct = r.get("pct_change", 0.0)
        if abs(pct) >= 20:
            direction = "surged" if pct > 0 else "dropped"
            score = min(abs(pct), 100)
            results.append(Insight(
                category="region",
                title=f"Significant Region {'Spike' if pct > 0 else 'Drop'}",
                sentence=(f"The {r['region']} region {direction} by "
                          f"{abs(pct):.1f}% week-over-week "
                          f"(${r['revenue']:,.0f} this week)."),
                impact_score=score,
                data=r,
            ))
    return results


def _rule_anomaly_summary(ins: dict) -> list[Insight]:
    ad = ins.get("anomaly_detection", {})
    total = ad.get("total", 0)
    if total == 0:
        return [Insight(
            category="anomaly",
            title="No Anomalies Detected",
            sentence="No revenue anomalies were detected in this batch.",
            impact_score=10,
        )]

    sev  = ad.get("severity_dist", {})
    crit = sev.get("critical", 0)
    high = sev.get("high", 0)
    mc   = ad.get("method_counts", {})
    score = min(total * 2 + crit * 20 + high * 10, 100)

    return [Insight(
        category="anomaly",
        title="Revenue Anomalies Detected",
        sentence=(f"{total} anomalous transactions detected "
                  f"({crit} critical, {high} high severity). "
                  f"{mc.get('both', 0)} flagged by both Z-score and IQR methods."),
        impact_score=score,
        data=ad,
    )]


def _rule_critical_anomaly(ins: dict) -> list[Insight]:
    ad = ins.get("anomaly_detection", {})
    crits = [a for a in ad.get("anomalies", []) if a.get("severity") == "critical"]
    if not crits:
        return []
    worst = max(crits, key=lambda x: x["revenue"])
    return [Insight(
        category="anomaly",
        title="Critical Revenue Anomaly",
        sentence=(f"⚠ Critical anomaly: sale '{worst['sale_id']}' in "
                  f"{worst['region']} recorded ${worst['revenue']:,.0f} "
                  f"(Z-score: {worst['z_score']:.1f}). Immediate review recommended."),
        impact_score=100,
        data=worst,
    )]


def _rule_revenue_concentration(ins: dict) -> list[Insight]:
    top  = ins.get("top_products", [])
    summ = ins.get("summary", {})
    if not top or not summ.get("total_revenue"):
        return []
    top1_share = round(top[0]["revenue"] / summ["total_revenue"] * 100, 1)
    if top1_share >= 30:
        return [Insight(
            category="risk",
            title="High Revenue Concentration",
            sentence=(f"'{top[0]['product']}' accounts for {top1_share}% of total revenue. "
                      f"High concentration risk — consider diversifying product mix."),
            impact_score=70,
            data={"product": top[0]["product"], "share_pct": top1_share},
        )]
    return []


# ── orchestrator ──────────────────────────────────────────────────────────────

_RULES = [
    _rule_sales_growth,
    _rule_top_product,
    _rule_underperforming_product,
    _rule_region_spike,
    _rule_anomaly_summary,
    _rule_critical_anomaly,
    _rule_revenue_concentration,
]


def generate(insights: dict) -> list[Insight]:
    """Fire all rules, return insights sorted by impact_score descending."""
    results: list[Insight] = []
    for rule in _RULES:
        try:
            results.extend(rule(insights))
        except Exception as exc:                          # noqa: BLE001
            logger.warning("Rule %s failed: %s", rule.__name__, exc)

    results.sort(key=lambda x: x.impact_score, reverse=True)
    logger.info("Auto-insights generated: %d", len(results))
    return results


def generate_as_dicts(insights: dict) -> list[dict]:
    return [i.to_dict() for i in generate(insights)]
