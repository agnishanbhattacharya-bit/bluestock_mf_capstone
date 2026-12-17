# Data quality summary

Created by `scripts/data_ingestion.py`. Run the script again to refresh it.

## Files

| file | rows | columns | blank_cells | repeated_rows | repeated_keys |
| --- | --- | --- | --- | --- | --- |
| 01_fund_master.csv | 40 | 15 | 0 | 0 | 0 |
| 02_nav_history.csv | 46,000 | 3 | 0 | 0 | 0 |
| 03_aum_by_fund_house.csv | 90 | 5 | 0 | 0 | 0 |
| 04_monthly_sip_inflows.csv | 48 | 6 | 12 | 0 | 0 |
| 05_category_inflows.csv | 144 | 3 | 0 | 0 | 0 |
| 06_industry_folio_count.csv | 21 | 6 | 0 | 0 | 0 |
| 07_scheme_performance.csv | 40 | 19 | 0 | 0 | 0 |
| 08_investor_transactions.csv | 32,778 | 13 | 0 | 0 | n/a |
| 09_portfolio_holdings.csv | 322 | 8 | 0 | 0 | 0 |
| 10_benchmark_indices.csv | 8,050 | 3 | 0 | 0 | 0 |

Repeated keys is n/a for transactions because that file has no ID column.

## Scheme codes

All scheme codes match.

- In fund_master but not in nav_history: none
- In nav_history but not in fund_master: none
- In scheme_performance but not in fund_master: none
- In investor_transactions but not in fund_master: none
- In portfolio_holdings but not in fund_master: none

## Things to know before using the data

- NAV history runs from 03 Jan 2022 to 29 May 2026 (4.4 years), so a 5-year CAGR cannot be calculated from it.
- NAV dates have 0 missing weekdays and 0 weekend rows.
- yoy_growth_pct is blank for 12 months. These are the first 12 months, which have no earlier year to compare with.
- New SIP accounts jump to 46 lakh in 2025-04, against a usual 9.2 lakh. Possible data error.
- KYC status changes between transactions for 1,974 of 5,000 investors.
- 6 schemes have no portfolio holdings. Their category: Debt.
