"""Full ETL pipeline: raw CSVs -> cleaned CSVs -> SQLite database.

Run from anywhere:
    python scripts/etl_pipeline.py

1. Extract and transform: runs every cleaning step in data_cleaning.py and saves
   the cleaned CSVs to data/processed.
2. Load: rebuilds data/db/bluestock_mf.db from sql/schema.sql, adds a date
   table, and loads every cleaned dataset with SQLAlchemy.
3. Check: compares row counts with the cleaned files and looks for broken
   links between tables. Results go to reports/db_load_check.md.

Safe to run again: the database is rebuilt from scratch each time.
Exits with code 1 if any step or check fails.
"""

import sys
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, event, text

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_cleaning import CleaningError, clean_all, save  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
CHECK_PATH = PROJECT_ROOT / "reports" / "db_load_check.md"

# cleaned dataset -> table. Dimensions first, so the facts can point to them.
TABLES = [
    ("dates", "dim_date"),
    ("fund_master", "dim_fund"),
    ("nav", "fact_nav"),
    ("benchmarks", "fact_benchmark"),
    ("transactions", "fact_transactions"),
    ("performance", "fact_performance"),
    ("holdings", "fact_portfolio"),
    ("aum", "fact_aum"),
    ("sip", "fact_sip_industry"),
    ("category", "fact_category_inflows"),
    ("folios", "fact_folio_count"),
]


class LoadError(Exception):
    """Raised when the database does not match the cleaned data."""


def get_engine(path: Path = DB_PATH):
    """Database connection with foreign keys switched on."""
    engine = create_engine(f"sqlite:///{path.as_posix()}")

    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")

    return engine


def build_dim_date(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per calendar day, from the first to the last month in the data."""
    date_cols = {"nav": "nav_date", "benchmarks": "date", "transactions": "transaction_date",
                 "holdings": "portfolio_date", "aum": "date", "sip": "month_date",
                 "category": "month_date", "folios": "month_date"}
    dates = pd.concat([pd.to_datetime(tables[k][c]) for k, c in date_cols.items()])
    start = dates.min().to_period("M").start_time
    end = dates.max().to_period("M").end_time.normalize()
    d = pd.Series(pd.date_range(start, end, freq="D"))

    fy_start = d.dt.year.where(d.dt.month >= 4, d.dt.year - 1)
    return pd.DataFrame({
        "date_id": d.dt.strftime("%Y%m%d").astype(int),
        "date": d.dt.strftime("%Y-%m-%d"),
        "year": d.dt.year,
        "quarter": d.dt.quarter,
        "month": d.dt.month,
        "month_name": d.dt.strftime("%b"),
        "day": d.dt.day,
        "day_name": d.dt.strftime("%a"),
        "is_weekday": (d.dt.dayofweek < 5).astype(int),
        "financial_year": "FY" + fy_start.astype(str) + "-" + (fy_start + 1).astype(str).str[2:],
    })


def to_sql_ready(df: pd.DataFrame) -> pd.DataFrame:
    """Dates as YYYY-MM-DD text and True/False as 1/0, as the schema expects."""
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
        elif pd.api.types.is_bool_dtype(df[col]):
            df[col] = df[col].astype(int)
    return df


def load(tables: dict[str, pd.DataFrame], engine) -> None:
    """Rebuild the schema and load every table in one transaction."""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        raw.executescript(schema)
        raw.commit()
    finally:
        raw.close()

    with engine.begin() as conn:
        for key, table in TABLES:
            to_sql_ready(tables[key]).to_sql(table, conn, if_exists="append", index=False,
                                             chunksize=5000)


def check(tables: dict[str, pd.DataFrame], engine) -> list[dict]:
    """Compare row counts and look for broken links. Raises LoadError on any problem."""
    results, problems = [], []
    with engine.connect() as conn:
        for key, table in TABLES:
            in_db = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            expected = len(tables[key])
            results.append({"table": table, "rows expected": expected, "rows in db": in_db,
                            "match": "yes" if in_db == expected else "NO"})
            if in_db != expected:
                problems.append(f"{table}: {in_db:,} rows loaded, {expected:,} expected")

        broken = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        if broken:
            problems.append(f"{len(broken)} rows point to a fund or date that does not exist")
        if conn.execute(text("PRAGMA integrity_check")).scalar() != "ok":
            problems.append("SQLite integrity check failed")

    if problems:
        raise LoadError("; ".join(problems))
    return results


def write_check(results: list[dict], seconds: float) -> None:
    """Save the row counts to reports/db_load_check.md."""
    lines = ["# Database load check", "",
             f"Created by `scripts/etl_pipeline.py`. Database: `data/db/bluestock_mf.db`, "
             f"built in {seconds:.1f} seconds.", "",
             "| Table | Rows expected | Rows in database | Match |", "| --- | --- | --- | --- |"]
    lines += [f"| {r['table']} | {r['rows expected']:,} | {r['rows in db']:,} | {r['match']} |"
              for r in results]
    total = sum(r["rows in db"] for r in results)
    lines += ["", f"Total rows: {total:,}.", "",
              "Foreign keys are switched on while loading, and `PRAGMA foreign_key_check` "
              "finds no rows pointing to a missing fund or date. `PRAGMA integrity_check` "
              "returns ok.", ""]
    CHECK_PATH.parent.mkdir(parents=True, exist_ok=True)
    CHECK_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    """Clean, load and check. Returns 0 if everything passed."""
    start = time.perf_counter()
    try:
        print("Cleaning the raw data...")
        tables, logs = clean_all()
        save(tables, logs)
        tables["dates"] = build_dim_date(tables)

        print(f"Loading into {DB_PATH.relative_to(PROJECT_ROOT).as_posix()}...")
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        engine = get_engine()
        load(tables, engine)
        results = check(tables, engine)
        engine.dispose()
    except (CleaningError, LoadError, OSError, pd.errors.ParserError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    except Exception as err:  # database errors carry the failing table and value
        print(f"ERROR while loading: {err}", file=sys.stderr)
        return 1

    seconds = time.perf_counter() - start
    write_check(results, seconds)
    print()
    for r in results:
        print(f"{r['table']:<24}{r['rows in db']:>8,} rows   matches source: {r['match']}")
    print(f"\nNo broken links between tables. Finished in {seconds:.1f} seconds.")
    print("Saved reports/db_load_check.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
