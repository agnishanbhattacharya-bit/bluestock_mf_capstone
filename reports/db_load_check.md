# Database load check

Created by `scripts/etl_pipeline.py`. Database: `data/db/bluestock_mf.db`, built in 10.9 seconds.

| Table | Rows expected | Rows in database | Match |
| --- | --- | --- | --- |
| dim_date | 1,612 | 1,612 | yes |
| dim_fund | 40 | 40 | yes |
| fact_nav | 46,000 | 46,000 | yes |
| fact_benchmark | 8,050 | 8,050 | yes |
| fact_transactions | 32,778 | 32,778 | yes |
| fact_performance | 40 | 40 | yes |
| fact_portfolio | 322 | 322 | yes |
| fact_aum | 90 | 90 | yes |
| fact_sip_industry | 48 | 48 | yes |
| fact_category_inflows | 144 | 144 | yes |
| fact_folio_count | 21 | 21 | yes |

Total rows: 89,145.

Foreign keys are switched on while loading, and `PRAGMA foreign_key_check` finds no rows pointing to a missing fund or date. `PRAGMA integrity_check` returns ok.
