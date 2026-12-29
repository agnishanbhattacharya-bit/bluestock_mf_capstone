"""Run every query in sql/queries.sql and save the results.

Run from anywhere, after etl_pipeline.py:
    python scripts/run_queries.py

Writes reports/query_results.md with the first rows of each result.
"""

import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
QUERIES_PATH = PROJECT_ROOT / "sql" / "queries.sql"
RESULTS_PATH = PROJECT_ROOT / "reports" / "query_results.md"
ROWS_SHOWN = 12


def read_queries(path: Path = QUERIES_PATH) -> list[tuple[str, str]]:
    """Split queries.sql into (title, sql) pairs at each '-- Q<n>.' line."""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^-- (Q\d+\..*)$", text, flags=re.MULTILINE)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def run_all(db_path: Path = DB_PATH) -> list[tuple[str, str, pd.DataFrame]]:
    """Run every query and return its title, SQL and result."""
    if not db_path.is_file():
        raise FileNotFoundError(f"{db_path} not found. Run scripts/etl_pipeline.py first.")
    with sqlite3.connect(db_path) as conn:
        return [(title, sql, pd.read_sql_query(sql, conn)) for title, sql in read_queries()]


def to_markdown(df: pd.DataFrame) -> str:
    """Turn a result into a Markdown table."""
    def cell(v):
        if pd.isna(v):
            return ""
        if isinstance(v, float):
            return f"{v:,.2f}".rstrip("0").rstrip(".")
        return f"{v:,}" if isinstance(v, int) else str(v)
    lines = ["| " + " | ".join(df.columns) + " |", "|" + " --- |" * df.shape[1]]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def main() -> int:
    """Run the queries and save the results as Markdown."""
    try:
        results = run_all()
    except (FileNotFoundError, sqlite3.Error, pd.errors.DatabaseError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1

    lines = ["# SQL query results", "",
             f"All {len(results)} queries from `sql/queries.sql`, run on `data/db/bluestock_mf.db` "
             f"by `scripts/run_queries.py`. Long results show the first {ROWS_SHOWN} rows."]
    for title, _, df in results:
        note = f" ({len(df):,} rows, first {ROWS_SHOWN} shown)" if len(df) > ROWS_SHOWN else ""
        lines += ["", f"## {title}{note}", "", to_markdown(df.head(ROWS_SHOWN))]
        print(f"{title:<75} {len(df):>5,} rows")
    RESULTS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nSaved reports/query_results.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
