# Bluestock Mutual Fund Analytics

Capstone project: an ETL pipeline, SQLite database, analysis notebooks and Power BI dashboard for 40 Indian mutual fund schemes.

Status: Day 1 of 7, data ingestion.

## Setup

Needs Python 3.11 or 3.12.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```
python scripts/data_ingestion.py
python scripts/live_nav_fetch.py
```

The first loads all 10 datasets and writes `reports/data_quality_summary.md`. The second downloads live NAV data from mfapi.in, so it needs an internet connection.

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
| `reports` | Reports, charts and the presentation |

## Data note

NAV values and investor transactions are partly or fully simulated, as stated in the project brief. Results are for learning and are not investment advice.
