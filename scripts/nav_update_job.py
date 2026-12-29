"""Daily NAV update, run by Windows Task Scheduler every weekday at 8 PM.

    python scripts/nav_update_job.py

Downloads the latest NAVs from mfapi.in, cleans them into
data/processed/live_nav.csv and rebuilds the database. Each run is written to
logs/nav_update.log. Use schedule_nav_update.bat to set up the task.
"""

import sys
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime

import pandas as pd

import etl_pipeline
import live_nav_fetch
from live_nav_fetch import PROJECT_ROOT, RAW_DIR, SCHEMES

LOG_PATH = PROJECT_ROOT / "logs" / "nav_update.log"
OUT_PATH = PROJECT_ROOT / "data" / "processed" / "live_nav.csv"


def combine():
    """Join the downloaded files. Rows without a real NAV are dropped."""
    files = [RAW_DIR / f"live_nav_{code}.csv" for code in SCHEMES]
    nav = pd.concat([pd.read_csv(f, dtype={"amfi_code": str}) for f in files if f.is_file()])
    nav = nav[nav["nav"] > 0].drop_duplicates(["amfi_code", "date"])
    return nav.sort_values(["amfi_code", "date"])[["amfi_code", "scheme_name", "date", "nav"]]


def update():
    """Download the NAVs, save them and rebuild the database."""
    rows_before = len(pd.read_csv(OUT_PATH)) if OUT_PATH.is_file() else 0
    failed = live_nav_fetch.main()
    nav = combine()
    nav.to_csv(OUT_PATH, index=False, lineterminator="\n")
    print(f"live_nav.csv: {len(nav):,} rows, {len(nav) - rows_before:,} new, latest {nav['date'].max()}")
    return etl_pipeline.main() or failed


def main():
    """Run the update and write what happened to the log."""
    LOG_PATH.parent.mkdir(exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as log, redirect_stdout(log), redirect_stderr(log):
        print(f"\n=== {datetime.now():%a %d %b %Y %H:%M} ===")
        try:
            code = update()
        except Exception as err:  # nobody is watching at 8 PM, so the log has to say what broke
            print(f"ERROR: {type(err).__name__}: {err}")
            code = 1
        print("Finished" if code == 0 else "Finished with errors")
    return code


if __name__ == "__main__":
    sys.exit(main())
