"""Run the whole project: cleaning, database, metrics, tests, notebooks and reports.

    python run_pipeline.py           everything, about 2 minutes
    python run_pipeline.py --quick   leaves out the notebooks

Stops at the first step that fails. Needs no internet connection. The live
NAVs have their own script, scripts/nav_update_job.py.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

SCRIPTS_BEFORE = [
    ("Check the raw files", "data_ingestion.py"),
    ("Clean the data and build the database", "etl_pipeline.py"),
    ("Run the SQL queries", "run_queries.py"),
    ("Calculate returns, ratios and the scorecard", "compute_metrics.py"),
    ("Calculate VaR, cohorts, SIP gaps and sector concentration", "advanced_metrics.py"),
]
SCRIPTS_AFTER = [
    ("Save the tables for Power BI", "export_powerbi.py"),
    ("Write the weekly report", "weekly_report.py"),
]


def build_steps(quick=False):
    """List of (title, command) in the order they have to run."""
    python = sys.executable
    steps = [(title, [python, f"scripts/{name}"]) for title, name in SCRIPTS_BEFORE]
    steps.append(("Test the main formulas", [python, "-m", "unittest", "discover", "tests"]))
    if not quick:
        for path in sorted((PROJECT_ROOT / "notebooks").glob("*.ipynb")):
            steps.append((f"Run notebook {path.stem}",
                          [python, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                           "--log-level", "ERROR", f"notebooks/{path.name}"]))
    return steps + [(title, [python, f"scripts/{name}"]) for title, name in SCRIPTS_AFTER]


def main():
    """Run every step and show how long each one took."""
    parser = argparse.ArgumentParser(description="Run the whole project.")
    parser.add_argument("--quick", action="store_true", help="leave out the notebooks")
    steps = build_steps(parser.parse_args().quick)

    start = time.perf_counter()
    for number, (title, command) in enumerate(steps, 1):
        print(f"[{number} of {len(steps)}] {title}...", end=" ", flush=True)
        began = time.perf_counter()
        result = subprocess.run(command, cwd=PROJECT_ROOT, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
        if result.returncode != 0:
            print("FAILED\n")
            print((result.stderr or result.stdout).strip())
            return 1
        print(f"done in {time.perf_counter() - began:.0f}s")

    print(f"\nAll {len(steps)} steps finished in {time.perf_counter() - start:.0f} seconds.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
