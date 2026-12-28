# Bluestock Mutual Fund Analytics

Capstone project: an ETL pipeline, SQLite database, analysis notebooks and Power BI dashboard for 40 Indian mutual fund schemes.

Status: the data pipeline, database, analysis, simulations, web app and Power BI dashboard are done. The final report and presentation are in progress.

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
python scripts/advanced_metrics.py
python scripts/export_powerbi.py
```

1. `etl_pipeline.py` runs the full ETL: it cleans the 10 raw datasets, saves them to `data/processed`, rebuilds `data/db/bluestock_mf.db` from `sql/schema.sql` and checks that every row loaded. The checks are saved in `reports/db_load_check.md`, and every cleaning step in `reports/cleaning_report.md`.
2. `run_queries.py` runs the 10 queries in `sql/queries.sql` and saves the results to `reports/query_results.md`.
3. `compute_metrics.py` calculates CAGR, Sharpe, Sortino, alpha, beta, maximum drawdown and the fund scorecard from the NAV history. Tables go to `reports/metrics` and the benchmark chart to `reports/charts`.
4. `advanced_metrics.py` calculates VaR, CVaR, investor cohorts, SIP continuity and sector concentration, and draws the rolling Sharpe chart.
5. `export_powerbi.py` saves the tables for the dashboard to `dashboard/data`.

Other scripts:

- `data_ingestion.py` loads the raw files and writes a first data quality summary.
- `recommender.py` suggests three funds for a risk appetite: `python scripts/recommender.py Moderate`.
- `live_nav_fetch.py` downloads live NAV data from mfapi.in (needs an internet connection).

## Daily NAV update

`scripts/nav_update_job.py` downloads the latest NAVs, saves them to `data/processed/live_nav.csv` and rebuilds the database. On Windows, double-click `scripts/schedule_nav_update.bat` once to run it every weekday at 8 PM. Each run is logged in `logs/nav_update.log`.

On Linux or Mac, the same schedule in cron is:

```
0 20 * * 1-5 cd /path/to/project && .venv/bin/python scripts/nav_update_job.py
```

The live NAVs are kept apart from the NAV history used in the analysis, because five of the six codes in the brief belong to other funds.

## Weekly email report

`python scripts/weekly_report.py` saves a weekly summary as an HTML page in `reports/weekly`: how the funds and indices moved, the best and weakest funds, unusually bad days and the latest live NAVs. Add `--date 2026-03-13` for an earlier week.

To email it as well, create a file called `.env` in the project folder and add `--send` to the command:

```
EMAIL_USER=you@gmail.com
EMAIL_PASSWORD=your Gmail app password
EMAIL_TO=person@example.com
```

`.env` is never uploaded to GitHub. `scripts/schedule_weekly_report.bat` sends the report every Friday at 8:30 PM on Windows.

## Notebooks

| Notebook | Covers |
| --- | --- |
| `01_data_ingestion` | First look at the 10 files |
| `02_data_cleaning` | Checks and fixes for each file |
| `02_sql_analysis` | The 10 SQL queries with charts |
| `03_eda_analysis` | 20 charts and 10 findings |
| `04_performance_analytics` | Returns, Sharpe, alpha, beta, drawdown, scorecard |
| `05_advanced_analytics` | VaR, rolling Sharpe, cohorts, SIP continuity, recommender, sector HHI |
| `06_portfolio_simulations` | Monte Carlo projection and efficient frontier |

GitHub doesn't show the Plotly charts in notebook 03. Each one has a static copy below it.

## Web app

Live at https://bluestockcapstone.streamlit.app

To run it on your own computer:

```
streamlit run app/streamlit_app.py
```

It has four tabs: industry trends, fund comparison, investors and the fund recommender. It reads the CSV files, so it doesn't need the database.

## Dashboard

`dashboard/bluestock_mf_dashboard.pbix` opens in Power BI Desktop. It has four pages and a drill-through page for a single fund: right-click a fund in the scorecard table. `dashboard/Dashboard.pdf` shows the four pages without Power BI.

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
| `dashboard` | Power BI file, its data tables and the list of measures |
| `app` | Streamlit web app |
| `reports` | Metric tables, charts, reports and the presentation |

## Data note

NAV values and investor transactions are partly or fully simulated, as stated in the project brief. The NAV and index series are not related to each other: Nifty 50 and Nifty 100 have almost no correlation, and neither do the Regular and Direct plans of one fund. Beta comes out near zero for every fund, so the rankings only describe this dataset. Nothing here is investment advice.
