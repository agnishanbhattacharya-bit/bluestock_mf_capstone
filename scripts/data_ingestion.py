"""Day 1: load the 10 raw CSV files, describe them and check their quality.

Run from anywhere:
    python scripts/data_ingestion.py

Prints the shape, column types and first rows of every dataset, then writes
reports/data_quality_summary.md. Exits with code 1 if a file is missing or a
scheme code check fails, so a pipeline can stop early.
"""

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_summary.md"

# name used in code -> (file, columns that should identify one row, or None)
DATASETS = {
    "fund_master": ("01_fund_master.csv", ["amfi_code"]),
    "nav_history": ("02_nav_history.csv", ["amfi_code", "date"]),
    "aum_by_fund_house": ("03_aum_by_fund_house.csv", ["date", "fund_house"]),
    "monthly_sip_inflows": ("04_monthly_sip_inflows.csv", ["month"]),
    "category_inflows": ("05_category_inflows.csv", ["month", "category"]),
    "industry_folio_count": ("06_industry_folio_count.csv", ["month"]),
    "scheme_performance": ("07_scheme_performance.csv", ["amfi_code"]),
    "investor_transactions": ("08_investor_transactions.csv", None),
    "portfolio_holdings": ("09_portfolio_holdings.csv", ["amfi_code", "stock_symbol"]),
    "benchmark_indices": ("10_benchmark_indices.csv", ["date", "index_name"]),
}


def load_all(raw_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    """Load every dataset. Raise FileNotFoundError naming all missing files."""
    missing = [f for f, _ in DATASETS.values() if not (raw_dir / f).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing from {raw_dir}: {', '.join(missing)}")
    return {name: pd.read_csv(raw_dir / file) for name, (file, _) in DATASETS.items()}


def describe(name: str, df: pd.DataFrame) -> None:
    """Print the shape, column types and first rows of one dataset."""
    print(f"\n{'=' * 70}\n{name}  ({DATASETS[name][0]})")
    print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"\nColumn types:\n{df.dtypes.to_string()}")
    print(f"\nFirst rows:\n{df.head().to_string()}")


def basic_checks(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Count rows, blank cells, repeated rows and repeated keys per dataset."""
    rows = []
    for name, (file, key) in DATASETS.items():
        df = data[name]
        rows.append(
            {
                "file": file,
                "rows": len(df),
                "columns": df.shape[1],
                "blank_cells": int(df.isna().sum().sum()),
                "repeated_rows": int(df.duplicated().sum()),
                "repeated_keys": int(df.duplicated(key).sum()) if key else None,
            }
        )
    return pd.DataFrame(rows).astype({"repeated_keys": "Int64"})


def check_scheme_codes(data: dict[str, pd.DataFrame]) -> dict[str, list[int]]:
    """Compare AMFI codes across files. Every list should be empty."""
    master = set(data["fund_master"]["amfi_code"])
    result = {
        "In fund_master but not in nav_history": sorted(
            master - set(data["nav_history"]["amfi_code"])
        )
    }
    for name in ("nav_history", "scheme_performance", "investor_transactions", "portfolio_holdings"):
        result[f"In {name} but not in fund_master"] = sorted(
            set(data[name]["amfi_code"]) - master
        )
    return result


def find_anomalies(data: dict[str, pd.DataFrame]) -> list[str]:
    """Return plain-English notes on oddities that affect later work."""
    notes = []

    nav_dates = pd.to_datetime(data["nav_history"]["date"])
    years = (nav_dates.max() - nav_dates.min()).days / 365.25
    notes.append(
        f"NAV history runs from {nav_dates.min():%d %b %Y} to {nav_dates.max():%d %b %Y} "
        f"({years:.1f} years), so a 5-year CAGR "
        + ("can" if years >= 5 else "cannot")
        + " be calculated from it."
    )

    weekdays = pd.bdate_range(nav_dates.min(), nav_dates.max())
    gaps = len(weekdays.difference(pd.DatetimeIndex(nav_dates.unique())))
    weekend = int((nav_dates.dt.dayofweek >= 5).sum())
    notes.append(
        f"NAV dates have {gaps} missing weekdays and {weekend} weekend rows."
    )

    growth = data["monthly_sip_inflows"]["yoy_growth_pct"]
    notes.append(
        f"yoy_growth_pct is blank for {int(growth.isna().sum())} months. "
        "These are the first 12 months, which have no earlier year to compare with."
    )

    sip = data["monthly_sip_inflows"]
    new = sip["new_sip_accounts_lakh"]
    for _, row in sip[new > 3 * new.median()].iterrows():
        notes.append(
            f"New SIP accounts jump to {row['new_sip_accounts_lakh']:g} lakh in {row['month']}, "
            f"against a usual {new.median():.1f} lakh. Possible data error."
        )

    tx = data["investor_transactions"]
    kyc = tx.groupby("investor_id")["kyc_status"].nunique()
    notes.append(
        f"KYC status changes between transactions for {int((kyc > 1).sum()):,} "
        f"of {len(kyc):,} investors."
    )

    no_holdings = data["fund_master"].loc[
        ~data["fund_master"]["amfi_code"].isin(data["portfolio_holdings"]["amfi_code"]),
        "category",
    ]
    notes.append(
        f"{len(no_holdings)} schemes have no portfolio holdings. "
        f"Their category: {', '.join(sorted(no_holdings.unique()))}."
    )
    return notes


def to_markdown(df: pd.DataFrame) -> str:
    """Turn a small table into Markdown without needing extra packages."""
    lines = ["| " + " | ".join(df.columns) + " |", "|" + " --- |" * df.shape[1]]
    for row in df.itertuples(index=False):
        cells = ["n/a" if pd.isna(v) else f"{v:,}" if isinstance(v, int) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def write_summary(checks: pd.DataFrame, codes: dict[str, list[int]], notes: list[str]) -> None:
    """Write the data quality summary as a Markdown file."""
    code_lines = [f"- {label}: {', '.join(map(str, c)) if c else 'none'}" for label, c in codes.items()]
    verdict = "All scheme codes match." if not any(codes.values()) else "Some scheme codes do not match."
    text = "\n".join(
        [
            "# Data quality summary",
            "",
            "Created by `scripts/data_ingestion.py`. Run the script again to refresh it.",
            "",
            "## Files",
            "",
            to_markdown(checks),
            "",
            "Repeated keys is n/a for transactions because that file has no ID column.",
            "",
            "## Scheme codes",
            "",
            verdict,
            "",
            *code_lines,
            "",
            "## Things to know before using the data",
            "",
            *[f"- {n}" for n in notes],
            "",
        ]
    )
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(text, encoding="utf-8")


def main() -> int:
    """Run every Day 1 check and return an exit code."""
    try:
        data = load_all()
    except (FileNotFoundError, pd.errors.ParserError, pd.errors.EmptyDataError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1

    for name, df in data.items():
        describe(name, df)

    checks, codes, notes = basic_checks(data), check_scheme_codes(data), find_anomalies(data)
    write_summary(checks, codes, notes)

    print(f"\n{'=' * 70}\nSUMMARY\n{checks.to_string(index=False)}\n")
    for label, found in codes.items():
        print(f"{label}: {found or 'none'}")
    print()
    for note in notes:
        print(f"- {note}")
    print(f"\nSaved {REPORT_PATH.relative_to(PROJECT_ROOT).as_posix()}")
    return 1 if any(codes.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
