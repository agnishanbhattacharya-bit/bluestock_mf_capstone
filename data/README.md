# Data

| Folder | Holds |
| --- | --- |
| `raw` | The 10 CSV files supplied for the project, unchanged, and the live NAV downloads (`live_nav_*.csv`) |
| `processed` | Cleaned copies made by `scripts/etl_pipeline.py`, and `live_nav.csv` |
| `db` | `bluestock_mf.db`, built by the same script. Not stored in GitHub. |

Columns are described in `data_dictionary.md` in the main folder. `reports/cleaning_report.md` lists every change made to the raw files.
