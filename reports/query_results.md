# SQL query results

All 10 queries from `sql/queries.sql`, run on `data/db/bluestock_mf.db` by `scripts/run_queries.py`. Long results show the first 12 rows.

## Q1. Top 5 schemes by AUM

| scheme_name | fund_house | sub_category | aum_crore | share_of_40_schemes_pct |
| --- | --- | --- | --- | --- |
| Mirae Asset Emerging Bluechip Fund - Regular - Growth | Mirae Asset MF | Large & Mid Cap | 49,046 | 4.7 |
| Kotak Emerging Equity Fund - Regular - Growth | Kotak Mahindra MF | Mid Cap | 47,469 | 4.5 |
| Nippon India Small Cap Fund - Regular - Growth | Nippon India MF | Small Cap | 43,630 | 4.2 |
| DSP Top 100 Equity Fund - Regular - Growth | DSP Mutual Fund | Large Cap | 41,828 | 4 |
| UTI Mid Cap Fund - Regular - Growth | UTI Mutual Fund | Mid Cap | 41,728 | 4 |

## Q2. Average NAV per month for each scheme (2,120 rows, first 12 shown)

| scheme_name | month | avg_nav | trading_days |
| --- | --- | --- | --- |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-01 | 310.27 | 21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-02 | 311.17 | 20 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-03 | 305.81 | 23 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-04 | 307.37 | 21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-05 | 306.4 | 22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-06 | 315.39 | 22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-07 | 325.49 | 21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-08 | 329.82 | 23 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-09 | 320.1 | 22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-10 | 310.28 | 21 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-11 | 329.82 | 22 |
| ABSL Frontline Equity Fund - Regular - Growth | 2022-12 | 341.26 | 22 |

## Q3. Industry SIP inflow and year-on-year growth, calculated in SQL (latest first) (48 rows, first 12 shown)

| month | sip_inflow_crore | same_month_last_year | yoy_growth_pct |
| --- | --- | --- | --- |
| 2025-12 | 31,002 | 26,459 | 17.17 |
| 2025-11 | 30,200 | 25,320 | 19.27 |
| 2025-10 | 29,529 | 25,323 | 16.61 |
| 2025-09 | 29,361 | 24,509 | 19.8 |
| 2025-08 | 28,265 | 23,547 | 20.04 |
| 2025-07 | 28,464 | 23,332 | 22 |
| 2025-06 | 27,274 | 21,262 | 28.28 |
| 2025-05 | 26,688 | 21,262 | 25.52 |
| 2025-04 | 26,632 | 20,371 | 30.73 |
| 2025-03 | 25,926 | 20,371 | 27.27 |
| 2025-02 | 25,999 | 19,187 | 35.5 |
| 2025-01 | 26,400 | 18,838 | 40.14 |

## Q4. Transactions by state

| state | transactions | investors | gross_amount_crore | net_flow_crore | avg_ticket_inr |
| --- | --- | --- | --- | --- | --- |
| Punjab | 2,965 | 441 | 31.58 | 9.27 | 106,503 |
| Madhya Pradesh | 2,931 | 441 | 30.83 | 10.07 | 105,190 |
| Tamil Nadu | 2,806 | 425 | 31.52 | 7.71 | 112,323 |
| Gujarat | 2,780 | 433 | 29.84 | 10.03 | 107,323 |
| West Bengal | 2,748 | 422 | 29.72 | 6 | 108,145 |
| Haryana | 2,736 | 400 | 27.96 | 8.34 | 102,206 |
| Telangana | 2,718 | 410 | 29.02 | 9.57 | 106,777 |
| Uttar Pradesh | 2,695 | 422 | 28.54 | 8.09 | 105,888 |
| Delhi | 2,677 | 421 | 28.96 | 9.4 | 108,193 |
| Karnataka | 2,621 | 387 | 27.38 | 7.05 | 104,446 |
| Rajasthan | 2,577 | 413 | 29.86 | 8.54 | 115,889 |
| Maharashtra | 2,524 | 385 | 26.95 | 9.18 | 106,780 |

## Q5. Schemes with an expense ratio below 1% (14 rows, first 12 shown)

| scheme_name | fund_house | plan | sub_category | expense_ratio_pct |
| --- | --- | --- | --- | --- |
| Nippon India Gilt Securities Fund - Regular - Growth | Nippon India MF | Regular | Gilt | 0.55 |
| HDFC Short Term Debt Fund - Regular - Growth | HDFC Mutual Fund | Regular | Short Duration | 0.56 |
| Kotak Liquid Fund - Regular - Growth | Kotak Mahindra MF | Regular | Liquid | 0.6 |
| SBI Bluechip Fund - Direct Plan - Growth | SBI Mutual Fund | Direct | Large Cap | 0.66 |
| SBI Small Cap Fund - Direct Plan - Growth | SBI Mutual Fund | Direct | Small Cap | 0.72 |
| Nippon India Large Cap Fund - Direct - Growth | Nippon India MF | Direct | Large Cap | 0.72 |
| ICICI Pru Liquid Fund - Regular - Growth | ICICI Prudential MF | Regular | Liquid | 0.74 |
| Axis Bluechip Fund - Direct - Growth | Axis Mutual Fund | Direct | Large Cap | 0.75 |
| SBI Magnum Gilt Fund - Regular Plan - Growth | SBI Mutual Fund | Regular | Gilt | 0.77 |
| HDFC Mid-Cap Opportunities Fund - Direct - Growth | HDFC Mutual Fund | Direct | Mid Cap | 0.78 |
| ABSL Liquid Fund - Regular - Growth | Aditya Birla Sun Life MF | Regular | Liquid | 0.79 |
| ICICI Pru Bluechip Fund - Direct - Growth | ICICI Prudential MF | Direct | Large Cap | 0.8 |

## Q6. Fund house AUM at the latest date, with market share and rank

| fund_house | aum_lakh_crore | share_of_10_houses_pct | rank |
| --- | --- | --- | --- |
| SBI Mutual Fund | 12.5 | 19.9 | 1 |
| ICICI Prudential MF | 10.74 | 17.1 | 2 |
| HDFC Mutual Fund | 9.3 | 14.8 | 3 |
| Nippon India MF | 7 | 11.2 | 4 |
| Kotak Mahindra MF | 5.8 | 9.2 | 5 |
| Aditya Birla Sun Life MF | 4.6 | 7.3 | 6 |
| UTI Mutual Fund | 4.1 | 6.5 | 7 |
| Axis Mutual Fund | 3.5 | 5.6 | 8 |
| Mirae Asset MF | 2.9 | 4.6 | 9 |
| DSP Mutual Fund | 2.3 | 3.7 | 10 |

## Q7. Regular vs Direct plan: expense ratio gap for funds offered in both

| fund_name | regular_pct | direct_pct | extra_cost_pct | extra_cost_per_lakh_per_year_inr |
| --- | --- | --- | --- | --- |
| Axis Bluechip Fund | 1.64 | 0.75 | 0.89 | 890 |
| SBI Bluechip Fund | 1.54 | 0.66 | 0.88 | 880 |
| Nippon India Large Cap Fund | 1.51 | 0.72 | 0.79 | 790 |
| SBI Small Cap Fund | 1.43 | 0.72 | 0.71 | 710 |
| HDFC Top 100 Fund | 1.55 | 0.92 | 0.63 | 630 |
| ICICI Pru Bluechip Fund | 1.42 | 0.8 | 0.62 | 620 |
| HDFC Mid-Cap Opportunities Fund | 1.38 | 0.78 | 0.6 | 600 |

## Q8. Trailing 1-year return of each scheme vs its benchmark, from daily prices (40 rows, first 12 shown)

| scheme_name | benchmark_index | fund_1yr_pct | benchmark_1yr_pct | difference_pct |
| --- | --- | --- | --- | --- |
| SBI Small Cap Fund - Regular Plan - Growth | BSE_SMALLCAP | 82.78 | 39.42 | 43.35 |
| DSP Small Cap Fund - Regular - Growth | BSE_SMALLCAP | 65.14 | 39.42 | 25.72 |
| SBI Bluechip Fund - Regular Plan - Growth | NIFTY100 | 60.44 | 23.27 | 37.16 |
| HDFC Mid-Cap Opportunities Fund - Regular - Growth | NIFTY_MIDCAP150 | 53.23 | 5.99 | 47.25 |
| ABSL Frontline Equity Fund - Regular - Growth | NIFTY100 | 47.92 | 23.27 | 24.65 |
| ICICI Pru Value Discovery Fund - Regular - Growth | NIFTY500 | 41.82 | 36.12 | 5.7 |
| Mirae Asset Tax Saver Fund - Regular - Growth | NIFTY500 | 39.75 | 36.12 | 3.63 |
| Nippon India Large Cap Fund - Regular - Growth | NIFTY100 | 33.98 | 23.27 | 10.71 |
| ICICI Pru Midcap Fund - Regular - Growth | NIFTY_MIDCAP150 | 29.6 | 5.99 | 23.62 |
| HDFC Top 100 Fund - Direct Plan - Growth | NIFTY100 | 28.68 | 23.27 | 5.4 |
| Kotak Flexicap Fund - Regular - Growth | NIFTY500 | 26.66 | 36.12 | -9.46 |
| Nippon India Large Cap Fund - Direct - Growth | NIFTY100 | 25.54 | 23.27 | 2.27 |

## Q9. Most widely held stocks across equity schemes

| stock_symbol | stock_name | sector | schemes_holding | avg_weight_pct | max_weight_pct |
| --- | --- | --- | --- | --- | --- |
| BHARTIARTL | Bharti Airtel Ltd | Telecom | 15 | 9.71 | 30.44 |
| GRASIM | Grasim Industries Ltd | Diversified | 14 | 12.09 | 28.25 |
| NTPC | NTPC Ltd | Utilities | 13 | 11.93 | 28.95 |
| HCLTECH | HCL Technologies Ltd | IT | 13 | 11.32 | 18.22 |
| ICICIBANK | ICICI Bank Ltd | Banking | 13 | 9.39 | 18.56 |
| RELIANCE | Reliance Industries Ltd | Energy | 13 | 9.07 | 16.5 |
| AXISBANK | Axis Bank Ltd | Banking | 12 | 12.56 | 20.73 |
| TATAMOTOR | Tata Motors Ltd | Automobile | 12 | 9.56 | 19.5 |
| ULTRACEMCO | UltraTech Cement Ltd | Cement | 12 | 8.75 | 18.4 |
| ADANIPORT | Adani Ports & SEZ Ltd | Infrastructure | 12 | 8.47 | 19.26 |

## Q10. How each age group invests: SIP share and average ticket size

| age_group | investors | transactions | sip_share_pct | avg_sip_inr | avg_lumpsum_inr | redemption_share_pct |
| --- | --- | --- | --- | --- | --- | --- |
| 18-25 | 753 | 4,916 | 60 | 10,953 | 255,328 | 15.5 |
| 26-35 | 2,033 | 13,463 | 59.9 | 10,987 | 255,719 | 15.1 |
| 36-45 | 1,237 | 8,146 | 60.5 | 10,886 | 252,479 | 15.3 |
| 46-55 | 589 | 3,779 | 60.9 | 11,137 | 258,081 | 14.7 |
| 56+ | 388 | 2,474 | 59.7 | 11,575 | 246,768 | 15.3 |
