# Bluestock Mutual Fund Analytics

Capstone project for Bluestock Fintech by Agnishan Bhattacharya (intern ID BFDA183744).

It takes ten mutual fund datasets, cleans them, loads them into a SQLite database and analyses 40 Indian schemes from ten fund houses: returns, risk, investors and industry trends. The results are in a Power BI dashboard, a web app, a report and a presentation.

| Start here | |
| --- | --- |
| Report | [Final_Report.pdf](reports/Final_Report.pdf) |
| Presentation | [Bluestock_MF_Presentation.pptx](reports/Bluestock_MF_Presentation.pptx) |
| Dashboard | [Power BI file](dashboard/bluestock_mf_dashboard.pbix), or [Dashboard.pdf](dashboard/Dashboard.pdf) without Power BI |
| Web app | https://bluestockcapstone.streamlit.app |

The web app goes to sleep when nobody has used it for a while. If you see a sleep page, press the button on it and wait about 30 seconds.

![First page of the Power BI dashboard: industry totals and AUM by fund house](dashboard/page_1_industry_overview.png)

## Main results

- Monthly SIP inflow grew 2.7 times in four years, to Rs. 31,002 crore in December 2025.
- SBI is the largest of the ten fund houses with Rs. 12.5 lakh crore. Mirae Asset grew fastest, by 176% since March 2022.
- SIPs are 60% of investor transactions but only 6% of the money.
- Mirae Asset Large Cap has the highest score, 84 out of 100, but the order isn't reliable. When the history is redrawn 2,000 times, it comes first in 12% of them and its rank runs from 1 to 20.
- A Regular plan costs 0.73 percentage points a year more than the Direct plan of the same fund, about Rs. 3.5 lakh over 20 years on a Rs. 5,000 monthly SIP. Some costs in the data look too high, so check them against AMFI first.
- The NAV data is partly simulated, so the rankings describe this dataset only. See the data note at the end.

## Setup

Needs Python 3.11, 3.12 or 3.13.

```
python -m venv .venv

.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (Mac or Linux)

pip install -r requirements.txt
```

## Run

```
python run_pipeline.py
```

This runs the whole project in order: data checks, ETL, SQL queries, metrics, formula tests, all seven notebooks, the Power BI tables and the weekly report. It takes about two minutes and needs no internet connection. Add `--quick` to leave out the notebooks.

Each step can also be run by itself:

| Script | What it does |
| --- | --- |
| `data_ingestion.py` | Loads the raw files and writes a first data quality summary |
| `etl_pipeline.py` | Cleans the 10 datasets, rebuilds the database and checks that every row loaded |
| `run_queries.py` | Runs the 10 queries in `sql/queries.sql` |
| `compute_metrics.py` | CAGR, Sharpe, Sortino, alpha, beta, information ratio, maximum drawdown and the scorecard |
| `advanced_metrics.py` | VaR, CVaR, cohorts, SIP continuity, sector concentration and rolling Sharpe |
| `export_powerbi.py` | Saves the tables for the dashboard to `dashboard/data` |

Other scripts:

- `recommender.py` suggests three funds for a risk appetite: `python scripts/recommender.py Moderate`.
- `live_nav_fetch.py` downloads live NAV data from mfapi.in (needs an internet connection).

## Tests

```
python -m unittest discover tests
```

These check CAGR, Sharpe, drawdown, alpha, beta, VaR and the score on small examples worked out by hand. They take a few seconds.

## Daily NAV update

`scripts/nav_update_job.py` downloads the latest NAVs, saves them to `data/processed/live_nav.csv` and rebuilds the database. On Windows, double-click `scripts/schedule_nav_update.bat` once to run it every weekday at 8 PM. Each run is logged in `logs/nav_update.log`.

On Linux or Mac, the same schedule in cron is:

```
0 20 * * 1-5 cd /path/to/project && .venv/bin/python scripts/nav_update_job.py
```

The live NAVs are kept apart from the NAV history used in the analysis, because five of the six codes in the brief belong to other funds. They are not loaded into the database, so the NAV history still ends on 29 May 2026.

## Weekly email report

`python scripts/weekly_report.py` saves a weekly summary as an HTML page in `reports/weekly`: how the funds and indices moved, the best and weakest funds, unusually bad days and the latest live NAVs. Add `--date 2026-03-13` for an earlier week. The fund and index tables use the NAV history, which ends on 29 May 2026, so only the live NAVs change from week to week.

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
| `04_performance_analytics` | Returns, Sharpe, alpha, beta, drawdown, scorecard and how certain the ranking is |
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

`dashboard/bluestock_mf_dashboard.pbix` opens in Power BI Desktop, which is free. It has four pages and a drill-through page for a single fund: right-click a fund in the scorecard table. `dashboard/Dashboard.pdf` shows the four pages without Power BI.

## Database

A star schema with 2 dimension tables (`dim_fund`, `dim_date`) and 9 fact tables, about 89,000 rows in all. Every table and column is described in `data_dictionary.md`.

The `.db` file is not stored in GitHub. Run `python scripts/etl_pipeline.py` to build it, which takes a few seconds.

## Folders

| Folder | Holds |
| --- | --- |
| `data/raw` | The 10 original CSV files and the live NAV downloads |
| `data/processed` | Cleaned CSV files |
| `data/db` | The SQLite database (not in GitHub) |
| `notebooks` | Analysis notebooks, numbered in order |
| `scripts` | Python scripts |
| `tests` | Checks for the main formulas |
| `sql` | Database schema and queries |
| `dashboard` | Power BI file, its data tables and the list of measures |
| `app` | Streamlit web app |
| `reports` | Final report, presentation, metric tables and charts |

## Data note

NAV values and investor transactions are partly or fully simulated, as stated in the project brief. The NAV and index series are not related to each other: Nifty 50 and Nifty 100 have almost no correlation, and neither do the Regular and Direct plans of one fund. Beta comes out near zero for every fund, so the rankings only describe this dataset. Nothing here is investment advice.
