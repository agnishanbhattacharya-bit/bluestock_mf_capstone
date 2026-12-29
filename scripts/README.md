# Scripts

Python scripts for the pipeline. `python run_pipeline.py` in the main folder runs them in the right order.

| File | What it does |
| --- | --- |
| `data_ingestion.py` | First check of the 10 raw files |
| `data_cleaning.py` | Cleaning rules for each dataset, used by the ETL script |
| `etl_pipeline.py` | Cleans the data and builds the database |
| `run_queries.py` | Runs the 10 SQL queries |
| `compute_metrics.py` | Returns, risk ratios and the scorecard |
| `advanced_metrics.py` | VaR, cohorts, SIP gaps and sector concentration |
| `export_powerbi.py` | Tables for the dashboard |
| `recommender.py` | Three funds for a risk appetite |
| `weekly_report.py` | Weekly summary as an HTML email |
| `live_nav_fetch.py` | Downloads NAVs from mfapi.in |
| `nav_update_job.py` | Daily NAV download and database rebuild |
| `schedule_nav_update.bat` | Sets up the daily download on Windows |
| `schedule_weekly_report.bat` | Sets up the weekly email on Windows |
