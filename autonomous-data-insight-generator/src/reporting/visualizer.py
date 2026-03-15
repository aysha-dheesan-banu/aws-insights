"""
Visualization module — generates Plotly charts saved as HTML + PNG.
"""
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from pathlib import Path


OUTPUT_DIR = Path("output/charts")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _save(fig: go.Figure, name: str):
    path = OUTPUT_DIR / name
    fig.write_html(str(path.with_suffix(".html")))
    try:
        fig.write_image(str(path.with_suffix(".png")), width=1000, height=500)
    except ImportError:
        logger.debug("kaleido not installed — PNG export skipped for %s", name)
    return str(path)


def plot_top_products(top_products: list[dict]) -> str:
    df = pd.DataFrame(top_products)
    fig = px.bar(df, x="product", y="revenue", color="product",
                 title="Top Products by Revenue",
                 labels={"revenue": "Total Revenue ($)", "product": "Product"},
                 text_auto=".2s")
    fig.update_layout(showlegend=False)
    return _save(fig, "top_products")


def plot_region_trends(region_trends: list[dict]) -> str:
    df = pd.DataFrame(region_trends)
    fig = px.bar(df, x="region", y="pct_change", color="pct_change",
                 color_continuous_scale=["red", "yellow", "green"],
                 title="Week-over-Week Revenue Change by Region (%)",
                 labels={"pct_change": "% Change", "region": "Region"},
                 text_auto=".1f")
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    return _save(fig, "region_trends")


def plot_anomalies(anomalies: list[dict], all_revenue: list[float]) -> str:
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=all_revenue, name="All Transactions",
                               nbinsx=50, opacity=0.7))
    if anomalies:
        fig.add_trace(go.Scatter(
            x=[a["revenue"] for a in anomalies],
            y=[5] * len(anomalies),
            mode="markers", marker=dict(color="red", size=10, symbol="x"),
            name="Anomalies"
        ))
    fig.update_layout(title="Revenue Distribution with Anomalies",
                      xaxis_title="Revenue ($)", yaxis_title="Count")
    return _save(fig, "anomalies")


def plot_summary_dashboard(insights: dict, df_pandas: pd.DataFrame) -> str:
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=("Revenue by Product", "Revenue by Region",
                        "Daily Revenue Trend", "Units Sold by Category")
    )

    # Product revenue
    prod = df_pandas.groupby("product")["revenue"].sum().reset_index()
    fig.add_trace(go.Bar(x=prod["product"], y=prod["revenue"], name="Product"), row=1, col=1)

    # Region revenue
    reg = df_pandas.groupby("region")["revenue"].sum().reset_index()
    fig.add_trace(go.Bar(x=reg["region"], y=reg["revenue"], name="Region"), row=1, col=2)

    # Daily trend
    daily = df_pandas.groupby("sale_date")["revenue"].sum().reset_index().sort_values("sale_date")
    fig.add_trace(go.Scatter(x=daily["sale_date"], y=daily["revenue"],
                             mode="lines", name="Daily"), row=2, col=1)

    # Units by category
    cat = df_pandas.groupby("category")["units_sold"].sum().reset_index()
    fig.add_trace(go.Bar(x=cat["category"], y=cat["units_sold"], name="Category"), row=2, col=2)

    fig.update_layout(height=700, title_text="Sales Dashboard", showlegend=False)
    return _save(fig, "dashboard")


def generate_all_charts(insights: dict, df_pandas: pd.DataFrame) -> dict[str, str]:
    return {
        "top_products": plot_top_products(insights["top_products"]),
        "region_trends": plot_region_trends(insights["region_trends"]),
        "anomalies": plot_anomalies(insights["anomalies"],
                                    df_pandas["revenue"].dropna().tolist()),
        "dashboard": plot_summary_dashboard(insights, df_pandas),
    }
