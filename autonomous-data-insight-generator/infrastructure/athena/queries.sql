-- ============================================================
-- ADIG — Amazon Athena SQL Queries
-- Database: adig_db  |  Table: sales (curated Parquet)
-- ============================================================

-- 1. Total revenue and units by product (all time)
SELECT
    product,
    SUM(revenue)    AS total_revenue,
    SUM(units_sold) AS total_units,
    ROUND(AVG(unit_price), 2) AS avg_price
FROM adig_db.sales
GROUP BY product
ORDER BY total_revenue DESC;


-- 2. Week-over-week revenue change per region
WITH weekly AS (
    SELECT
        region,
        DATE_TRUNC('week', CAST(sale_date AS DATE)) AS week_start,
        SUM(revenue) AS weekly_revenue
    FROM adig_db.sales
    GROUP BY region, DATE_TRUNC('week', CAST(sale_date AS DATE))
),
lagged AS (
    SELECT *,
        LAG(weekly_revenue) OVER (PARTITION BY region ORDER BY week_start) AS prev_revenue
    FROM weekly
)
SELECT
    region,
    week_start,
    weekly_revenue,
    prev_revenue,
    ROUND((weekly_revenue - prev_revenue) / NULLIF(prev_revenue, 0) * 100, 2) AS pct_change
FROM lagged
ORDER BY region, week_start;


-- 3. Top 5 products by revenue in the last 30 days
SELECT
    product,
    SUM(revenue) AS revenue_30d
FROM adig_db.sales
WHERE CAST(sale_date AS DATE) >= CURRENT_DATE - INTERVAL '30' DAY
GROUP BY product
ORDER BY revenue_30d DESC
LIMIT 5;


-- 4. Anomaly detection — transactions > 3 IQR above Q3
WITH stats AS (
    SELECT
        APPROX_PERCENTILE(revenue, 0.25) AS q1,
        APPROX_PERCENTILE(revenue, 0.75) AS q3
    FROM adig_db.sales
),
bounds AS (
    SELECT q1, q3, (q3 - q1) * 3 AS iqr_3x,
           q3 + (q3 - q1) * 3 AS upper_bound
    FROM stats
)
SELECT s.sale_id, s.sale_date, s.product, s.region, s.revenue,
       b.upper_bound
FROM adig_db.sales s
CROSS JOIN bounds b
WHERE s.revenue > b.upper_bound
ORDER BY s.revenue DESC;


-- 5. Monthly revenue trend
SELECT
    YEAR(CAST(sale_date AS DATE))  AS yr,
    MONTH(CAST(sale_date AS DATE)) AS mo,
    SUM(revenue)                   AS monthly_revenue,
    COUNT(*)                       AS transactions
FROM adig_db.sales
GROUP BY YEAR(CAST(sale_date AS DATE)), MONTH(CAST(sale_date AS DATE))
ORDER BY yr, mo;


-- 6. Customer segment breakdown
SELECT
    customer_segment,
    COUNT(*)         AS transactions,
    SUM(revenue)     AS total_revenue,
    AVG(units_sold)  AS avg_units
FROM adig_db.sales
GROUP BY customer_segment
ORDER BY total_revenue DESC;


-- 7. Sales rep performance
SELECT
    sales_rep,
    COUNT(*)     AS deals,
    SUM(revenue) AS total_revenue,
    MAX(revenue) AS best_deal
FROM adig_db.sales
GROUP BY sales_rep
ORDER BY total_revenue DESC
LIMIT 10;


-- 8. Partition pruning example — query only South region, Jan 2024
SELECT *
FROM adig_db.sales
WHERE region = 'South'
  AND processing_date BETWEEN DATE '2024-01-01' AND DATE '2024-01-31'
LIMIT 100;
