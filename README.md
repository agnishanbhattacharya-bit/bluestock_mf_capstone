# Bluestock Mutual Fund Analytics

Capstone project: an ETL pipeline, SQLite database, analysis notebooks and Power BI dashboard for 40 Indian mutual fund schemes.

Status: data ingestion, cleaning, the SQLite database and the performance analysis are done. Exploratory analysis is next.

## Setup

Needs Python 3.11 or 3.12.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```
python scripts/etl_pipeline.py
python scripts/run_queries.py
python scripts/compute_metrics.py
```

1. `etl_pipeline.py` runs the full ETL: it cleans the 10 raw datasets, saves them to `data/processed`, rebuilds `data/db/bluestock_mf.db` from `sql/schema.sql` and checks that every row loaded. The checks are saved in `reports/db_load_check.md`, and every cleaning step in `reports/cleaning_report.md`.
2. `run_queries.py` runs the 10 queries in `sql/queries.sql` and saves the results to `reports/query_results.md`.
3. `compute_metrics.py` calculates CAGR, Sharpe, Sortino, alpha, beta, maximum drawdown and the fund scorecard from the NAV history. Tables go to `reports/metrics` and the benchmark chart to `reports/charts`.

Other scripts:

- `data_ingestion.py` loads the raw files and writes a first data quality summary.
- `live_nav_fetch.py` downloads live NAV data from mfapi.in (needs an internet connection).

## Database

A star schema with 2 dimension tables (`dim_fund`, `dim_date`) and 9 fact tables, about 89,000 rows in all. Every table and column is described in `data_dictionary.md`.

The `.db` file is not stored in GitHub. Run `etl_pipeline.py` to build it, which takes a few seconds.

## Folders

| Folder | Holds |
| --- | --- |
| `data/raw` | The 10 original CSV files and the live NAV downloads |
| `data/processed` | Cleaned CSV files |
| `data/db` | The SQLite database (not in GitHub) |
| `notebooks` | Analysis notebooks, numbered in order |
| `scripts` | Python scripts |
| `sql` | Database schema and queries |
| `dashboard` | Power BI file |
| `reports` | Metric tables, charts, reports and the presentation |

## Data note

NAV values and investor transactions are partly or fully simulated, as stated in the project brief. The NAV and index series are not related to each other: Nifty 50 and Nifty 100 have almost no correlation, and neither do the Regular and Direct plans of one fund. Beta comes out near zero for every fund, so the rankings only describe this dataset. Nothing here is investment advice.
