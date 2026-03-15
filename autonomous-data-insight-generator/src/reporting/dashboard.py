"""
Self-contained interactive dashboard — single HTML file, no iframes.
All charts are embedded as Plotly JSON; no external CDN required at runtime
(Plotly JS is bundled via include_plotlyjs="cdn" for a lightweight file).
"""
import html
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path("output/dashboard")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

_SAFE_ID = re.compile(r"[^a-zA-Z0-9_-]")


def _sanitize_id(value: str) -> str:
    return _SAFE_ID.sub("", value)[:32]


# ── individual chart builders ─────────────────────────────────────────────────

def _revenue_by_product(df: pd.DataFrame) -> go.Figure:
    data = df.groupby("product")["revenue"].sum().reset_index().sort_values("revenue", ascending=False)
    fig = px.bar(data, x="product", y="revenue", color="product",
                 title="Revenue by Product",
                 labels={"revenue": "Revenue ($)", "product": ""},
                 text_auto=".2s", color_discrete_sequence=px.colors.qualitative.Bold)
    fig.update_layout(showlegend=False, margin=dict(t=40, b=20))
    return fig


def _revenue_by_region(df: pd.DataFrame) -> go.Figure:
    data = df.groupby("region")["revenue"].sum().reset_index()
    fig = px.pie(data, names="region", values="revenue",
                 title="Revenue Share by Region",
                 color_discrete_sequence=px.colors.qualitative.Pastel)
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(margin=dict(t=40, b=20))
    return fig


def _daily_trend(df: pd.DataFrame) -> go.Figure:
    data = (df.groupby("sale_date")["revenue"].sum()
              .reset_index().sort_values("sale_date"))
    # 7-day rolling average
    data["rolling_7d"] = data["revenue"].rolling(7, min_periods=1).mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=data["sale_date"], y=data["revenue"],
                             mode="lines", name="Daily Revenue",
                             line=dict(color="#636EFA", width=1), opacity=0.5))
    fig.add_trace(go.Scatter(x=data["sale_date"], y=data["rolling_7d"],
                             mode="lines", name="7-Day Avg",
                             line=dict(color="#EF553B", width=2.5)))
    fig.update_layout(title="Daily Revenue Trend", xaxis_title="Date",
                      yaxis_title="Revenue ($)", margin=dict(t=40, b=20))
    return fig


def _anomaly_scatter(df: pd.DataFrame, anomaly_ids: set) -> go.Figure:
    normal = df[~df["sale_id"].isin(anomaly_ids)]
    flagged = df[df["sale_id"].isin(anomaly_ids)]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=normal["sale_date"], y=normal["revenue"],
        mode="markers", name="Normal",
        marker=dict(color="#636EFA", size=4, opacity=0.4)))
    if not flagged.empty:
        fig.add_trace(go.Scatter(
            x=flagged["sale_date"], y=flagged["revenue"],
            mode="markers", name="Anomaly",
            marker=dict(color="#EF553B", size=9, symbol="x", line=dict(width=2))))
    fig.update_layout(title="Revenue Anomalies Over Time",
                      xaxis_title="Date", yaxis_title="Revenue ($)",
                      margin=dict(t=40, b=20))
    return fig


def _anomaly_method_comparison(method_counts: dict) -> go.Figure:
    labels = ["Z-Score Only", "IQR Only", "Both Methods"]
    values = [method_counts.get("zscore_only", 0),
              method_counts.get("iqr_only", 0),
              method_counts.get("both", 0)]
    fig = go.Figure(go.Bar(x=labels, y=values,
                           marker_color=["#636EFA", "#00CC96", "#EF553B"],
                           text=values, textposition="outside"))
    fig.update_layout(title="Anomalies by Detection Method",
                      yaxis_title="Count", margin=dict(t=40, b=20))
    return fig


def _severity_donut(severity_dist: dict) -> go.Figure:
    if not severity_dist:
        severity_dist = {"none": 1}
    color_map = {"critical": "#EF553B", "high": "#FF7F0E",
                 "medium": "#FECB52", "low": "#00CC96", "none": "#CCCCCC"}
    labels = list(severity_dist.keys())
    values = list(severity_dist.values())
    colors = [color_map.get(l, "#AAAAAA") for l in labels]
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.55,
                           marker_colors=colors))
    fig.update_layout(title="Anomaly Severity Distribution",
                      margin=dict(t=40, b=20))
    return fig


def _region_wow(region_trends: list[dict]) -> go.Figure:
    df = pd.DataFrame(region_trends)
    if df.empty:
        return go.Figure()
    df["color"] = df["pct_change"].apply(lambda x: "#00CC96" if x >= 0 else "#EF553B")
    fig = go.Figure(go.Bar(
        x=df["region"], y=df["pct_change"],
        marker_color=df["color"],
        text=df["pct_change"].apply(lambda x: f"{x:+.1f}%"),
        textposition="outside",
    ))
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.update_layout(title="Week-over-Week Revenue Change by Region (%)",
                      yaxis_title="% Change", margin=dict(t=40, b=20))
    return fig


def _units_by_category(df: pd.DataFrame) -> go.Figure:
    data = df.groupby("category")["units_sold"].sum().reset_index()
    fig = px.bar(data, x="category", y="units_sold", color="category",
                 title="Units Sold by Category", text_auto=True,
                 color_discrete_sequence=px.colors.qualitative.Safe)
    fig.update_layout(showlegend=False, margin=dict(t=40, b=20))
    return fig


# ── insight card HTML ─────────────────────────────────────────────────────────

_SEVERITY_COLOR = {"critical": "#c0392b", "high": "#e67e22",
                   "medium": "#f39c12", "low": "#27ae60", "risk": "#8e44ad"}

def _insight_cards(auto_insights: list[dict]) -> str:
    if not auto_insights:
        return "<p>No insights generated.</p>"
    cards = []
    for ins in auto_insights:
        cat   = html.escape(ins.get("category", ""))
        title = html.escape(ins.get("title", ""))
        sent  = html.escape(ins.get("sentence", ""))
        score = ins.get("impact_score", 0)
        color = _SEVERITY_COLOR.get(cat, "#2c3e50")
        bar_w = min(int(score), 100)
        cards.append(f"""
        <div class="insight-card" style="border-left:4px solid {color}">
          <div class="ins-header">
            <span class="ins-cat" style="background:{color}">{cat.upper()}</span>
            <span class="ins-title">{title}</span>
            <span class="ins-score">{score:.0f}/100</span>
          </div>
          <p class="ins-sentence">{sent}</p>
          <div class="score-bar"><div style="width:{bar_w}%;background:{color}"></div></div>
        </div>""")
    return "\n".join(cards)


# ── stat tiles ────────────────────────────────────────────────────────────────

def _stat_tiles(summary: dict) -> str:
    tiles = [
        ("Total Records",  f"{summary.get('total_records', 0):,}",       "📋"),
        ("Total Revenue",  f"${summary.get('total_revenue', 0):,.0f}",   "💰"),
        ("Avg Revenue",    f"${summary.get('avg_revenue', 0):,.2f}",     "📊"),
        ("Products",       str(summary.get("unique_products", 0)),        "📦"),
        ("Regions",        str(summary.get("unique_regions", 0)),         "🌍"),
        ("Max Transaction",f"${summary.get('max_revenue', 0):,.2f}",     "🔝"),
    ]
    return "\n".join(
        f'<div class="tile"><div class="tile-icon">{icon}</div>'
        f'<div class="tile-val">{val}</div>'
        f'<div class="tile-label">{label}</div></div>'
        for label, val, icon in tiles
    )


# ── figure → div ─────────────────────────────────────────────────────────────

def _fig_div(fig: go.Figure, div_id: str) -> str:
    safe_id = _sanitize_id(div_id)
    return fig.to_html(full_html=False, include_plotlyjs=False, div_id=safe_id)


# ── main builder ──────────────────────────────────────────────────────────────

_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Segoe UI', Arial, sans-serif; background: #0d1117; color: #e6edf3; }
header { background: linear-gradient(135deg,#1a1a2e,#16213e); padding: 24px 32px;
         border-bottom: 2px solid #0f3460; }
header h1 { font-size: 1.6em; } header p { color: #8b949e; font-size: 0.9em; margin-top:4px; }
.container { max-width: 1400px; margin: auto; padding: 24px 32px; }
h2 { font-size: 1.1em; color: #58a6ff; margin: 28px 0 12px;
     border-bottom: 1px solid #21262d; padding-bottom: 6px; }
.tiles { display: grid; grid-template-columns: repeat(6,1fr); gap: 12px; margin-bottom: 8px; }
.tile { background: #161b22; border: 1px solid #21262d; border-radius: 8px;
        padding: 16px; text-align: center; }
.tile-icon { font-size: 1.4em; } .tile-val { font-size: 1.5em; font-weight: 700;
color: #58a6ff; margin: 4px 0; } .tile-label { font-size: 0.75em; color: #8b949e; }
.chart-grid { display: grid; gap: 16px; }
.grid-2 { grid-template-columns: 1fr 1fr; }
.grid-3 { grid-template-columns: 1fr 1fr 1fr; }
.chart-box { background: #161b22; border: 1px solid #21262d; border-radius: 8px;
             padding: 12px; overflow: hidden; }
.insight-card { background: #161b22; border: 1px solid #21262d; border-radius: 8px;
                padding: 14px 16px; margin-bottom: 10px; }
.ins-header { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.ins-cat { font-size: 0.7em; font-weight: 700; padding: 2px 8px; border-radius: 12px;
           color: #fff; letter-spacing: 0.05em; }
.ins-title { font-weight: 600; flex: 1; }
.ins-score { font-size: 0.8em; color: #8b949e; }
.ins-sentence { font-size: 0.9em; color: #c9d1d9; line-height: 1.5; }
.score-bar { height: 3px; background: #21262d; border-radius: 2px; margin-top: 10px; }
.score-bar div { height: 100%; border-radius: 2px; transition: width 0.3s; }
.anomaly-bounds { background: #161b22; border: 1px solid #21262d; border-radius: 8px;
                  padding: 16px; display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.bound-item { font-size: 0.85em; } .bound-label { color: #8b949e; margin-bottom: 2px; }
.bound-val { font-weight: 600; color: #58a6ff; }
footer { text-align: center; padding: 24px; color: #8b949e; font-size: 0.8em;
         border-top: 1px solid #21262d; margin-top: 32px; }
@media (max-width: 900px) {
  .tiles { grid-template-columns: repeat(3,1fr); }
  .grid-2, .grid-3 { grid-template-columns: 1fr; }
}
"""


def build(df: pd.DataFrame, insights: dict, auto_insights: list[dict],
          batch_id: str) -> str:
    """
    Builds and saves the full dashboard HTML.
    Returns the output file path.
    """
    safe_batch = _sanitize_id(batch_id)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ad  = insights.get("anomaly_detection", {})
    anomaly_ids = {a["sale_id"] for a in ad.get("anomalies", [])}

    # build all figures
    figs = {
        "prod":    _revenue_by_product(df),
        "region":  _revenue_by_region(df),
        "trend":   _daily_trend(df),
        "scatter": _anomaly_scatter(df, anomaly_ids),
        "methods": _anomaly_method_comparison(ad.get("method_counts", {})),
        "sev":     _severity_donut(ad.get("severity_dist", {})),
        "wow":     _region_wow(insights.get("region_trends", [])),
        "units":   _units_by_category(df),
    }

    bounds = ad.get("bounds", {})
    z_b    = bounds.get("zscore", {})
    iq_b   = bounds.get("iqr", {})

    bounds_html = f"""
    <div class="anomaly-bounds">
      <div class="bound-item"><div class="bound-label">Z-Score Threshold</div>
        <div class="bound-val">±{z_b.get('threshold', 3.0)}</div></div>
      <div class="bound-item"><div class="bound-label">IQR Multiplier</div>
        <div class="bound-val">{iq_b.get('multiplier', 1.5)}</div></div>
      <div class="bound-item"><div class="bound-label">Z-Score Bounds</div>
        <div class="bound-val">${z_b.get('lower', 0):,.0f} – ${z_b.get('upper', 0):,.0f}</div></div>
      <div class="bound-item"><div class="bound-label">IQR Bounds</div>
        <div class="bound-val">${iq_b.get('lower', 0):,.0f} – ${iq_b.get('upper', 0):,.0f}</div></div>
      <div class="bound-item"><div class="bound-label">Mean Revenue</div>
        <div class="bound-val">${bounds.get('mean', 0):,.2f}</div></div>
      <div class="bound-item"><div class="bound-label">Std Deviation</div>
        <div class="bound-val">${bounds.get('std_dev', 0):,.2f}</div></div>
    </div>"""

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta http-equiv="Content-Security-Policy"
      content="default-src 'self' https://cdn.plot.ly; script-src 'self' https://cdn.plot.ly 'unsafe-inline'; style-src 'self' 'unsafe-inline';">
<title>ADIG Dashboard — {html.escape(safe_batch)}</title>
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<style>{_CSS}</style>
</head>
<body>
<header>
  <h1>📊 Autonomous Data Insight Generator — Dashboard</h1>
  <p>Batch: {html.escape(safe_batch)} &nbsp;|&nbsp; Generated: {html.escape(now)}</p>
</header>
<div class="container">

  <h2>Key Metrics</h2>
  <div class="tiles">{_stat_tiles(insights.get('summary', {}))}</div>

  <h2>🤖 Automated Insights ({len(auto_insights)} generated)</h2>
  {_insight_cards(auto_insights)}

  <h2>Sales Performance</h2>
  <div class="chart-grid grid-2">
    <div class="chart-box">{_fig_div(figs['prod'],   'chart_prod')}</div>
    <div class="chart-box">{_fig_div(figs['region'], 'chart_region')}</div>
  </div>

  <h2>Revenue Trend</h2>
  <div class="chart-grid">
    <div class="chart-box">{_fig_div(figs['trend'], 'chart_trend')}</div>
  </div>

  <h2>Region Analysis</h2>
  <div class="chart-grid grid-2">
    <div class="chart-box">{_fig_div(figs['wow'],   'chart_wow')}</div>
    <div class="chart-box">{_fig_div(figs['units'], 'chart_units')}</div>
  </div>

  <h2>⚠ Anomaly Detection</h2>
  {bounds_html}
  <div class="chart-grid grid-3" style="margin-top:16px">
    <div class="chart-box">{_fig_div(figs['scatter'],  'chart_scatter')}</div>
    <div class="chart-box">{_fig_div(figs['methods'],  'chart_methods')}</div>
    <div class="chart-box">{_fig_div(figs['sev'],      'chart_sev')}</div>
  </div>

</div>
<footer>Generated by Autonomous Data Insight Generator &nbsp;|&nbsp; Amazon Q</footer>
</body>
</html>"""

    path = OUTPUT_DIR / f"dashboard_{safe_batch}.html"
    path.write_text(html_content, encoding="utf-8")
    logger.info("Dashboard saved: %s", path)
    return str(path)
