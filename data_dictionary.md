# Data dictionary

Every table and column in `data/db/bluestock_mf.db`. The same columns appear in the cleaned CSVs in `data/processed`.

**Units.** Rs. crore = Rs. 1,00,00,000. Rs. lakh crore = Rs. 1,00,000 crore. Percentages are stored as numbers, so 12.5 means 12.5%.

**Keys.** PK is the primary key. FK links to another table. Fact tables join to `dim_fund` on `amfi_code` and to `dim_date` on `date`.

**Source.** Raw files were supplied by Bluestock for this project. NAV, investor and performance data are partly or fully simulated.

| Table | Rows | Holds |
| --- | --- | --- |
| [`dim_fund`](#dim_fund) | 40 | One row per scheme |
| [`dim_date`](#dim_date) | 1,612 | One row per calendar day from 1 Jan 2022 to 31 May 2026, built by the ETL |
| [`fact_nav`](#fact_nav) | 46,000 | Daily NAV for each of the 40 schemes, every weekday from 3 Jan 2022 to 29 May 2026 |
| [`fact_benchmark`](#fact_benchmark) | 8,050 | Daily closing values of 7 benchmark indices |
| [`fact_transactions`](#fact_transactions) | 32,778 | One row per investor transaction, Jan 2024 to May 2025 |
| [`fact_performance`](#fact_performance) | 40 | Return and risk figures for each scheme as published in the source file |
| [`fact_portfolio`](#fact_portfolio) | 322 | Top stock holdings of each equity scheme on 31 Dec 2025 |
| [`fact_aum`](#fact_aum) | 90 | Assets under management of the 10 largest fund houses on 9 reporting dates, Mar 2022 to Dec 2025 |
| [`fact_sip_industry`](#fact_sip_industry) | 48 | Industry-wide monthly SIP figures, Jan 2022 to Dec 2025 |
| [`fact_category_inflows`](#fact_category_inflows) | 144 | Net inflows by fund category for each month of FY2024-25 |
| [`fact_folio_count`](#fact_folio_count) | 21 | Industry investor accounts (folios) by asset class, Jan 2022 to Dec 2025 |

## dim_fund

One row per scheme. Regular and Direct plans of the same fund are separate schemes with different AMFI codes.

Source: `01_fund_master.csv`. Rows: 40.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `amfi_code` | TEXT | PK | 6-digit AMFI scheme code, unique to one fund and plan |
| `fund_name` | TEXT |  | Scheme name without the plan, shared by the Regular and Direct versions (added in cleaning) |
| `scheme_name` | TEXT |  | Full scheme name |
| `fund_house` | TEXT |  | Asset management company (AMC) |
| `category` | TEXT |  | Equity, Debt or Hybrid |
| `sub_category` | TEXT |  | SEBI sub-category, e.g. Large Cap, Liquid |
| `plan` | TEXT |  | Regular (sold through distributors) or Direct (bought from the AMC, lower cost) |
| `launch_date` | TEXT |  | Date the scheme started |
| `benchmark` | TEXT |  | Official benchmark index named by the fund |
| `benchmark_index` | TEXT |  | Matching series in fact_benchmark (added in cleaning) |
| `benchmark_is_proxy` | INTEGER |  | 1 if benchmark_index is only the closest available series, not the official one |
| `expense_ratio_pct` | REAL |  | Total expense ratio, % of assets charged per year |
| `exit_load_pct` | REAL |  | Fee in % for redeeming within the exit load period |
| `min_sip_amount` | INTEGER |  | Smallest monthly SIP allowed, Rs. |
| `min_lumpsum_amount` | INTEGER |  | Smallest one-time investment allowed, Rs. |
| `fund_manager` | TEXT |  | Named fund manager |
| `risk_category` | TEXT |  | SEBI riskometer level, Low to Very High |
| `sebi_category_code` | TEXT |  | Short SEBI category code, e.g. EQ-LC |

## dim_date

One row per calendar day from 1 Jan 2022 to 31 May 2026, built by the ETL. Fact tables link to it on date.

Source: `Generated in etl_pipeline.py`. Rows: 1,612.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `date_id` | INTEGER | PK | Date as a number, YYYYMMDD |
| `date` | TEXT |  | Date as YYYY-MM-DD text, the join key for fact tables |
| `year` | INTEGER |  | Calendar year |
| `quarter` | INTEGER |  | Calendar quarter, 1 to 4 |
| `month` | INTEGER |  | Month number, 1 to 12 |
| `month_name` | TEXT |  | Short month name |
| `day` | INTEGER |  | Day of the month |
| `day_name` | TEXT |  | Short weekday name |
| `is_weekday` | INTEGER |  | 1 for Monday to Friday |
| `financial_year` | TEXT |  | Indian financial year, April to March, e.g. FY2024-25 |

## fact_nav

Daily NAV for each of the 40 schemes, every weekday from 3 Jan 2022 to 29 May 2026.

Source: `02_nav_history.csv`. Rows: 46,000.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `amfi_code` | TEXT | PK, FK to dim_fund.amfi_code | Scheme, links to dim_fund |
| `nav_date` | TEXT | PK, FK to dim_date.date | Trading day, links to dim_date |
| `nav` | REAL |  | Net asset value per unit, Rs. |
| `daily_return_pct` | REAL |  | % change from the previous trading day; blank on the first day |
| `is_filled` | INTEGER |  | 1 if the NAV was missing and carried forward from the previous day |
| `is_large_move` | INTEGER |  | 1 if the NAV moved more than 5% in a day |

## fact_benchmark

Daily closing values of 7 benchmark indices.

Source: `10_benchmark_indices.csv`. Rows: 8,050.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `index_name` | TEXT | PK | Index code, matches dim_fund.benchmark_index |
| `date` | TEXT | PK, FK to dim_date.date | Trading day, links to dim_date |
| `close_value` | REAL |  | Closing index value |
| `daily_return_pct` | REAL |  | % change from the previous trading day |
| `is_filled` | INTEGER |  | 1 if the value was missing and carried forward |
| `is_large_move` | INTEGER |  | 1 if the index moved more than 5% in a day |

## fact_transactions

One row per investor transaction, Jan 2024 to May 2025. Investor data is simulated.

Source: `08_investor_transactions.csv`. Rows: 32,778.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `tx_id` | TEXT | PK | Unique transaction ID (added in cleaning) |
| `investor_id` | TEXT |  | Anonymous investor ID |
| `transaction_date` | TEXT | FK to dim_date.date | Date of the transaction, links to dim_date |
| `amfi_code` | TEXT | FK to dim_fund.amfi_code | Scheme, links to dim_fund |
| `transaction_type` | TEXT |  | SIP, Lumpsum or Redemption |
| `amount_inr` | INTEGER |  | Amount, Rs., always positive |
| `net_flow_inr` | INTEGER |  | Amount with redemptions negative, for net flow totals (added in cleaning) |
| `state` | TEXT |  | Investor state |
| `city` | TEXT |  | Investor city |
| `city_tier` | TEXT |  | T30 (top 30 cities) or B30 (beyond the top 30) |
| `age_group` | TEXT |  | Investor age band |
| `gender` | TEXT |  | Investor gender |
| `annual_income_lakh` | REAL |  | Investor annual income, Rs. lakh |
| `payment_mode` | TEXT |  | How the payment was made |
| `kyc_status` | TEXT |  | Verified or Pending at the time of the transaction; inconsistent per investor, see cleaning report |
| `flag_below_min_sip` | INTEGER |  | 1 for a SIP below the fund minimum of Rs. 500 |

## fact_performance

Return and risk figures for each scheme as published in the source file. They don't match the NAV history, so don't use them for returns or ratios. The metrics calculated from NAV are in `reports/metrics`.

Source: `07_scheme_performance.csv`. Rows: 40.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `amfi_code` | TEXT | PK, FK to dim_fund.amfi_code | Scheme, links to dim_fund |
| `scheme_name` | TEXT |  | Full scheme name |
| `fund_house` | TEXT |  | Asset management company |
| `sub_category` | TEXT |  | SEBI sub-category (named category in the source file) |
| `plan` | TEXT |  | Regular or Direct |
| `return_1yr_pct` | REAL |  | 1-year return, % |
| `return_3yr_pct` | REAL |  | 3-year annualised return (CAGR), % |
| `return_5yr_pct` | REAL |  | 5-year annualised return (CAGR), % |
| `benchmark_3yr_pct` | REAL |  | Benchmark 3-year annualised return, % |
| `alpha` | REAL |  | 3-year return minus benchmark 3-year return, % points |
| `beta` | REAL |  | Sensitivity to the benchmark; 1 moves in line with it |
| `sharpe_ratio` | REAL |  | Return above the risk-free rate per unit of volatility |
| `sortino_ratio` | REAL |  | Like Sharpe, but counting only downside volatility |
| `std_dev_ann_pct` | REAL |  | Annualised standard deviation of returns (volatility), % |
| `max_drawdown_pct` | REAL |  | Largest fall from a peak, %, zero or negative |
| `aum_crore` | INTEGER |  | Scheme assets under management, Rs. crore |
| `expense_ratio_pct` | REAL |  | Total expense ratio, % per year |
| `morningstar_rating` | INTEGER |  | Star rating, 1 to 5 |
| `risk_grade` | TEXT |  | SEBI riskometer level |
| `flag_negative_sharpe` | INTEGER |  | 1 if the Sharpe ratio is below zero |
| `flag_expense_out_of_range` | INTEGER |  | 1 if the expense ratio is outside 0.1% to 2.5% |

## fact_portfolio

Top stock holdings of each equity scheme on 31 Dec 2025. Debt schemes have none.

Source: `09_portfolio_holdings.csv`. Rows: 322.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `amfi_code` | TEXT | PK, FK to dim_fund.amfi_code | Scheme, links to dim_fund |
| `stock_symbol` | TEXT | PK | NSE symbol |
| `stock_name` | TEXT |  | Company name |
| `sector` | TEXT |  | Sector of the company |
| `weight_pct` | REAL |  | Share of the listed holdings, %; adds up to 100 per scheme |
| `market_value_cr` | REAL |  | Value of the holding, Rs. crore |
| `current_price_inr` | REAL |  | Share price, Rs.; unreliable, differs across schemes for the same stock |
| `portfolio_date` | TEXT | FK to dim_date.date | Date of the holdings snapshot, links to dim_date |

## fact_aum

Assets under management of the 10 largest fund houses on 9 reporting dates, Mar 2022 to Dec 2025.

Source: `03_aum_by_fund_house.csv`. Rows: 90.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `date` | TEXT | PK, FK to dim_date.date | Reporting date, links to dim_date |
| `fund_house` | TEXT | PK | Asset management company |
| `aum_lakh_crore` | REAL |  | AUM, Rs. lakh crore |
| `aum_crore` | INTEGER |  | Same AUM, Rs. crore |
| `num_schemes` | INTEGER |  | Number of schemes the fund house runs |

## fact_sip_industry

Industry-wide monthly SIP figures, Jan 2022 to Dec 2025.

Source: `04_monthly_sip_inflows.csv`. Rows: 48.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `month` | TEXT | PK | Month as YYYY-MM |
| `month_date` | TEXT | FK to dim_date.date | First day of the month, links to dim_date |
| `sip_inflow_crore` | INTEGER |  | Money invested through SIPs that month, Rs. crore |
| `active_sip_accounts_crore` | REAL |  | SIP accounts running, crore |
| `new_sip_accounts_lakh` | REAL |  | SIP accounts opened that month, lakh |
| `sip_aum_lakh_crore` | REAL |  | Assets built up through SIPs, Rs. lakh crore |
| `yoy_growth_pct` | REAL |  | Change in inflow vs the same month a year before, %; blank for 2022 |
| `flag_repeated_inflow` | INTEGER |  | 1 if the inflow is exactly the same as the month before |
| `flag_new_accounts_spike` | INTEGER |  | 1 if new accounts are over 3 times the usual level |

## fact_category_inflows

Net inflows by fund category for each month of FY2024-25.

Source: `05_category_inflows.csv`. Rows: 144.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `month` | TEXT | PK | Month as YYYY-MM |
| `category` | TEXT | PK | Fund category, e.g. Small Cap, Liquid |
| `net_inflow_crore` | REAL |  | Money in minus money out, Rs. crore |
| `month_date` | TEXT | FK to dim_date.date | First day of the month, links to dim_date |
| `financial_year` | TEXT |  | Financial year of the month |

## fact_folio_count

Industry investor accounts (folios) by asset class, Jan 2022 to Dec 2025.

Source: `06_industry_folio_count.csv`. Rows: 21.

| Column | Type | Key | Description |
| --- | --- | --- | --- |
| `month` | TEXT | PK | Month as YYYY-MM |
| `total_folios_crore` | REAL |  | All folios, crore |
| `equity_folios_crore` | REAL |  | Equity fund folios, crore |
| `debt_folios_crore` | REAL |  | Debt fund folios, crore |
| `hybrid_folios_crore` | REAL |  | Hybrid fund folios, crore |
| `others_folios_crore` | REAL |  | Other folios (index funds, ETFs and so on), crore |
| `month_date` | TEXT | FK to dim_date.date | First day of the month, links to dim_date |
