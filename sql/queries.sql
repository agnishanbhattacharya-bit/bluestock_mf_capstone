-- Bluestock Mutual Fund Analytics: 10 analytical queries
-- Database: data/db/bluestock_mf.db (built by scripts/etl_pipeline.py)
-- Each query starts with a "-- Q<n>." line so scripts/run_queries.py can split them.
-- Results are saved in reports/query_results.md.


-- Q1. Top 5 schemes by AUM
SELECT f.scheme_name,
       f.fund_house,
       f.sub_category,
       p.aum_crore,
       ROUND(p.aum_crore * 100.0 / (SELECT SUM(aum_crore) FROM fact_performance), 1) AS share_of_40_schemes_pct
FROM fact_performance p
JOIN dim_fund f ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;


-- Q2. Average NAV per month for each scheme
SELECT f.scheme_name,
       substr(n.nav_date, 1, 7)  AS month,
       ROUND(AVG(n.nav), 2)      AS avg_nav,
       COUNT(*)                  AS trading_days
FROM fact_nav n
JOIN dim_fund f ON f.amfi_code = n.amfi_code
GROUP BY f.scheme_name, month
ORDER BY f.scheme_name, month;


-- Q3. Industry SIP inflow and year-on-year growth, calculated in SQL (latest first)
SELECT month,
       sip_inflow_crore,
       LAG(sip_inflow_crore, 12) OVER (ORDER BY month) AS same_month_last_year,
       ROUND((sip_inflow_crore * 1.0 / LAG(sip_inflow_crore, 12) OVER (ORDER BY month) - 1) * 100, 2)
           AS yoy_growth_pct
FROM fact_sip_industry
ORDER BY month DESC;


-- Q4. Transactions by state
SELECT state,
       COUNT(*)                                 AS transactions,
       COUNT(DISTINCT investor_id)              AS investors,
       ROUND(SUM(amount_inr) / 1e7, 2)          AS gross_amount_crore,
       ROUND(SUM(net_flow_inr) / 1e7, 2)        AS net_flow_crore,
       ROUND(AVG(amount_inr), 0)                AS avg_ticket_inr
FROM fact_transactions
GROUP BY state
ORDER BY transactions DESC;


-- Q5. Schemes with an expense ratio below 1%
SELECT scheme_name,
       fund_house,
       plan,
       sub_category,
       expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1
ORDER BY expense_ratio_pct;


-- Q6. Fund house AUM at the latest date, with market share and rank
SELECT fund_house,
       aum_lakh_crore,
       ROUND(aum_lakh_crore * 100.0 / SUM(aum_lakh_crore) OVER (), 1) AS share_of_10_houses_pct,
       RANK() OVER (ORDER BY aum_lakh_crore DESC)                     AS rank
FROM fact_aum
WHERE date = (SELECT MAX(date) FROM fact_aum)
ORDER BY rank;


-- Q7. Regular vs Direct plan: expense ratio gap for funds offered in both
SELECT r.fund_name,
       r.expense_ratio_pct                                   AS regular_pct,
       d.expense_ratio_pct                                   AS direct_pct,
       ROUND(r.expense_ratio_pct - d.expense_ratio_pct, 2)   AS extra_cost_pct,
       ROUND((r.expense_ratio_pct - d.expense_ratio_pct) * 1000, 0) AS extra_cost_per_lakh_per_year_inr
FROM dim_fund r
JOIN dim_fund d ON d.fund_name = r.fund_name AND d.plan = 'Direct'
WHERE r.plan = 'Regular'
ORDER BY extra_cost_pct DESC;


-- Q8. Trailing 1-year return of each scheme vs its benchmark, from daily prices
WITH latest AS (
    SELECT MAX(nav_date) AS end_date, date(MAX(nav_date), '-1 year') AS start_target FROM fact_nav
),
fund_ends AS (
    SELECT n.amfi_code,
           MAX(CASE WHEN n.nav_date = l.end_date THEN n.nav END)                     AS nav_end,
           (SELECT n2.nav FROM fact_nav n2
             WHERE n2.amfi_code = n.amfi_code AND n2.nav_date <= l.start_target
             ORDER BY n2.nav_date DESC LIMIT 1)                                     AS nav_start
    FROM fact_nav n CROSS JOIN latest l
    GROUP BY n.amfi_code
),
bench_ends AS (
    SELECT b.index_name,
           MAX(CASE WHEN b.date = l.end_date THEN b.close_value END)                 AS bench_end,
           (SELECT b2.close_value FROM fact_benchmark b2
             WHERE b2.index_name = b.index_name AND b2.date <= l.start_target
             ORDER BY b2.date DESC LIMIT 1)                                         AS bench_start
    FROM fact_benchmark b CROSS JOIN latest l
    GROUP BY b.index_name
)
SELECT f.scheme_name,
       f.benchmark_index,
       ROUND((fe.nav_end / fe.nav_start - 1) * 100, 2)                 AS fund_1yr_pct,
       ROUND((be.bench_end / be.bench_start - 1) * 100, 2)             AS benchmark_1yr_pct,
       ROUND(((fe.nav_end / fe.nav_start) - (be.bench_end / be.bench_start)) * 100, 2)
                                                                        AS difference_pct
FROM fund_ends fe
JOIN dim_fund f    ON f.amfi_code = fe.amfi_code
JOIN bench_ends be ON be.index_name = f.benchmark_index
ORDER BY fund_1yr_pct DESC;


-- Q9. Most widely held stocks across equity schemes
SELECT stock_symbol,
       stock_name,
       sector,
       COUNT(*)                  AS schemes_holding,
       ROUND(AVG(weight_pct), 2) AS avg_weight_pct,
       ROUND(MAX(weight_pct), 2) AS max_weight_pct
FROM fact_portfolio
GROUP BY stock_symbol, stock_name, sector
ORDER BY schemes_holding DESC, avg_weight_pct DESC
LIMIT 10;


-- Q10. How each age group invests: SIP share and average ticket size
SELECT age_group,
       COUNT(DISTINCT investor_id)                                         AS investors,
       COUNT(*)                                                            AS transactions,
       ROUND(100.0 * SUM(transaction_type = 'SIP') / COUNT(*), 1)          AS sip_share_pct,
       ROUND(AVG(CASE WHEN transaction_type = 'SIP' THEN amount_inr END), 0)     AS avg_sip_inr,
       ROUND(AVG(CASE WHEN transaction_type = 'Lumpsum' THEN amount_inr END), 0) AS avg_lumpsum_inr,
       ROUND(100.0 * SUM(transaction_type = 'Redemption') / COUNT(*), 1)   AS redemption_share_pct
FROM fact_transactions
GROUP BY age_group
ORDER BY age_group;
