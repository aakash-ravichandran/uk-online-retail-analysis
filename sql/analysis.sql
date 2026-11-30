-- UK Online Retail II - Business Analysis in SQL (SQLite)
-- Table: sales (cleaned) - one row per invoice line
-- Columns: invoice, stock_code, description, quantity, invoice_date,
--          price, customer_id, country, revenue
-- Note: December 2011 only has data up to 9 Dec, so it is excluded from monthly trends.

-- Q1. Headline KPIs: total revenue, orders, customers, average order value
-- name: q01_kpis
SELECT
    ROUND(SUM(revenue), 0)                                AS total_revenue,
    COUNT(DISTINCT invoice)                               AS total_orders,
    COUNT(DISTINCT customer_id)                           AS total_customers,
    ROUND(SUM(revenue) * 1.0 / COUNT(DISTINCT invoice), 2) AS avg_order_value
FROM sales;

-- Q2. Monthly revenue trend (complete months only)
-- name: q02_monthly_revenue
SELECT
    strftime('%Y-%m', invoice_date)  AS month,
    ROUND(SUM(revenue), 0)           AS revenue,
    COUNT(DISTINCT invoice)          AS orders,
    COUNT(DISTINCT customer_id)      AS active_customers
FROM sales
WHERE invoice_date < '2011-12-01'
GROUP BY month
ORDER BY month;

-- Q3. Year-on-year growth for the same 12-month windows (Dec-Nov)
-- name: q03_yoy_growth
WITH yearly AS (
    SELECT
        CASE WHEN invoice_date < '2010-12-01' THEN 'Dec09-Nov10'
             ELSE 'Dec10-Nov11' END AS period,
        SUM(revenue) AS revenue,
        COUNT(DISTINCT customer_id) AS customers
    FROM sales
    WHERE invoice_date < '2011-12-01'
    GROUP BY period
)
SELECT
    period,
    ROUND(revenue, 0) AS revenue,
    customers,
    ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY period))
          / LAG(revenue) OVER (ORDER BY period), 1) AS revenue_growth_pct
FROM yearly;

-- Q4. Top 10 products by revenue
-- Real products have stock codes starting with a digit; codes such as
-- 'M' (manual adjustment), 'POST' (postage), 'DOT', 'C2' are fees, not products.
-- name: q04_top_products
SELECT
    stock_code,
    MAX(description)        AS description,
    SUM(quantity)           AS units_sold,
    ROUND(SUM(revenue), 0)  AS revenue
FROM sales
WHERE stock_code GLOB '[0-9]*'
GROUP BY stock_code
ORDER BY revenue DESC
LIMIT 10;

-- Q5. Revenue by country (top 10) and share of total
-- name: q05_country_revenue
SELECT
    country,
    COUNT(DISTINCT customer_id) AS customers,
    ROUND(SUM(revenue), 0)      AS revenue,
    ROUND(100.0 * SUM(revenue) / (SELECT SUM(revenue) FROM sales), 1) AS revenue_share_pct
FROM sales
GROUP BY country
ORDER BY revenue DESC
LIMIT 10;

-- Q6. Repeat customers: share of customers who ordered more than once
-- name: q06_repeat_rate
WITH orders_per_customer AS (
    SELECT customer_id, COUNT(DISTINCT invoice) AS orders
    FROM sales
    GROUP BY customer_id
)
SELECT
    COUNT(*)                                             AS customers,
    SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END)          AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_rate_pct
FROM orders_per_customer;

-- Q7. Pareto check: what share of revenue comes from the top 20% of customers?
-- name: q07_pareto
WITH customer_rev AS (
    SELECT customer_id, SUM(revenue) AS revenue
    FROM sales
    GROUP BY customer_id
),
ranked AS (
    SELECT revenue, NTILE(5) OVER (ORDER BY revenue DESC) AS quintile
    FROM customer_rev
)
SELECT
    quintile,
    COUNT(*)                AS customers,
    ROUND(SUM(revenue), 0)  AS revenue,
    ROUND(100.0 * SUM(revenue) / (SELECT SUM(revenue) FROM customer_rev), 1) AS revenue_share_pct
FROM ranked
GROUP BY quintile
ORDER BY quintile;

-- Q8. RFM customer segments (Recency, Frequency, Monetary)
-- Reference date = day after the last invoice in the data
-- name: q08_rfm_segments
WITH ref AS (SELECT DATE(MAX(invoice_date), '+1 day') AS ref_date FROM sales),
rfm AS (
    SELECT
        customer_id,
        CAST(julianday((SELECT ref_date FROM ref)) - julianday(MAX(invoice_date)) AS INT) AS recency_days,
        COUNT(DISTINCT invoice) AS frequency,
        SUM(revenue)            AS monetary
    FROM sales
    GROUP BY customer_id
),
scored AS (
    SELECT *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,  -- 4 = most recent
        NTILE(4) OVER (ORDER BY frequency ASC)     AS f_score,  -- 4 = most frequent
        NTILE(4) OVER (ORDER BY monetary ASC)      AS m_score   -- 4 = highest spend
    FROM rfm
),
segmented AS (
    SELECT *,
        CASE
            WHEN r_score = 4 AND f_score >= 3            THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3           THEN 'Loyal'
            WHEN r_score >= 3 AND f_score <= 2           THEN 'New / Promising'
            WHEN r_score = 2                             THEN 'Needs Attention'
            WHEN r_score = 1 AND f_score >= 3            THEN 'At Risk (was valuable)'
            ELSE 'Lost / Dormant'
        END AS segment
    FROM scored
)
SELECT
    segment,
    COUNT(*)                         AS customers,
    ROUND(AVG(recency_days), 0)      AS avg_recency_days,
    ROUND(AVG(frequency), 1)         AS avg_orders,
    ROUND(SUM(monetary), 0)          AS revenue,
    ROUND(100.0 * SUM(monetary) / (SELECT SUM(monetary) FROM rfm), 1) AS revenue_share_pct
FROM segmented
GROUP BY segment
ORDER BY revenue DESC;

-- Q9. Cancellations: how much revenue was cancelled, by country (from raw data)
-- name: q09_cancellations
SELECT
    country,
    COUNT(DISTINCT invoice)                 AS cancelled_invoices,
    ROUND(-SUM(quantity * price), 0)        AS cancelled_value
FROM sales_raw
WHERE invoice LIKE 'C%'
GROUP BY country
ORDER BY cancelled_value DESC
LIMIT 10;

-- Q10. Busiest days and hours (helps staffing and campaign timing)
-- name: q10_day_hour
SELECT
    CASE strftime('%w', invoice_date)
        WHEN '0' THEN '7-Sun' WHEN '1' THEN '1-Mon' WHEN '2' THEN '2-Tue'
        WHEN '3' THEN '3-Wed' WHEN '4' THEN '4-Thu' WHEN '5' THEN '5-Fri'
        WHEN '6' THEN '6-Sat' END              AS weekday,
    CAST(strftime('%H', invoice_date) AS INT)   AS hour,
    COUNT(DISTINCT invoice)                     AS orders,
    ROUND(SUM(revenue), 0)                      AS revenue
FROM sales
GROUP BY weekday, hour
ORDER BY weekday, hour;
