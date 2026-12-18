# Data cleaning report

Created by `scripts/data_cleaning.py`. Problem rows are flagged in the cleaned files rather than deleted, so later steps can decide what to do with them.

| Dataset | Cleaned file | Rows | Columns |
| --- | --- | --- | --- |
| 01 Fund master | `clean_fund_master.csv` | 40 | 18 |
| 02 NAV history | `clean_nav.csv` | 46,000 | 6 |
| 03 AUM by fund house | `clean_aum.csv` | 90 | 5 |
| 04 Monthly SIP inflows | `clean_sip_inflows.csv` | 48 | 9 |
| 05 Category inflows | `clean_category_inflows.csv` | 144 | 5 |
| 06 Industry folio count | `clean_folio_count.csv` | 21 | 7 |
| 07 Scheme performance | `clean_performance.csv` | 40 | 21 |
| 08 Investor transactions | `clean_transactions.csv` | 32,778 | 16 |
| 09 Portfolio holdings | `clean_holdings.csv` | 322 | 8 |
| 10 Benchmark indices | `clean_benchmarks.csv` | 8,050 | 6 |

## 01 Fund master

- All expense ratios are within 0.1% to 2.5%.
- Linked each scheme to a series in the benchmark file. 3 schemes use a stand-in because their own index is not in the data: CRISIL Short Term Bond Index, NIFTY Large Midcap 250 TRI, NIFTY Midcap 50 TRI.
- Added `fund_name` (scheme name without the plan), so Regular and Direct versions of the same fund can be compared.

## 02 NAV history

- Reindexed to all weekdays: no missing weekdays, so nothing needed filling.
- Flagged 9 days where a fund's NAV moved more than 5% (`is_large_move`). Kept, as they are possible.
- Rows: 46,000 in, 46,000 out.

## 03 AUM by fund house

- All fund house names match the fund master.
- `aum_crore` equals `aum_lakh_crore` x 1,00,000 on every row.
- Reporting dates are uneven, half-yearly then quarterly: Mar 2022, Sep 2022, Mar 2023, Sep 2023, Mar 2024, Sep 2024, Dec 2024, Mar 2025, Dec 2025. Charts should use real dates, not evenly spaced labels.

## 04 Monthly SIP inflows

- Recalculated YoY growth: it matches the file to two decimal places (largest gap 0.005). The first 12 months stay blank, as there is no year before to compare with.
- Inflow is exactly the same as the month before in 2023-05, 2024-04, 2024-06. Possibly copied forward; flagged in `flag_repeated_inflow`.
- New SIP accounts are 46 lakh in 2025-04 against a usual 9.2 lakh. Likely an error, flagged.
- SIP AUM jumps from 9.7 to 13.0 lakh crore in 2025-01 (+34% in one month), while active accounts fall from 8.5 to 8.22 crore. Probably a change in how AUM was counted.

## 05 Category inflows

- 12 categories x 12 months, 0 gaps.
- All months fall in FY2024-25; added `financial_year`.
- No category has a net outflow in any month.

## 06 Industry folio count

- Equity + debt + hybrid + others equals the total to within 0.01 crore (rounding).
- Months are uneven (mostly quarterly, monthly in late 2025).

## 07 Scheme performance

- Every return and risk column is numeric.
- Negative Sharpe ratios: 0. Expense ratios outside 0.1% to 2.5%: 0.
- Alpha equals 3-year return minus benchmark return on every row (largest gap 0.00), as the data dictionary says.
- Sharpe ratio does not match (3yr return - 6.5%) / std dev for 40 of 40 schemes. The liquid funds show a Sharpe of 5 to 8, which is not possible with returns below 6.5%. These figures get recalculated from NAV in the performance analysis.
- `expense_ratio_pct` matches the fund master on every row.
- `risk_grade` matches the fund master on every row.
- `plan` matches the fund master on every row.
- Renamed `category` to `sub_category`, since it holds Large Cap, Mid Cap and so on, not Equity or Debt.

## 08 Investor transactions

- Transaction types standardised to SIP, Lumpsum and Redemption.
- Every amount is above zero.
- `kyc_status` only holds Pending, Verified.
- `city_tier` only holds B30, T30.
- `age_group` only holds 18-25, 26-35, 36-45, 46-55, 56+.
- 4 cases of one investor making two transactions in the same fund on the same day. They are different types (for example a lumpsum and a redemption), so they are kept.
- 880 SIP payments are below the fund's minimum SIP of Rs. 500. Flagged in `flag_below_min_sip`.
- KYC status changes between transactions for 1,974 of 5,000 investors, and 375 go from Verified back to Pending, which should not happen. KYC is treated as a per-transaction field and not used to describe investors.
- Added `tx_id` as a unique key and `net_flow_inr` (redemptions negative).
- Rows: 32,778 in, 32,778 out.

## 09 Portfolio holdings

- Weights add up to 99.98% to 100.02% per fund. These are top holdings scaled to 100%, not full portfolios.
- Every equity scheme has holdings; the 6 debt schemes have none.
- The same stock has a different `current_price_inr` in different funds, up to 31 times apart (median 13 times). The price column is unreliable and is not used.
- Each stock symbol has one name and one sector everywhere.

## 10 Benchmark indices

- Reindexed to all weekdays: no missing weekdays, so nothing needed filling.
- Flagged 0 days where an index moved more than 5% (`is_large_move`). Kept, as they are possible.
- 7 indices, 8,050 rows.
