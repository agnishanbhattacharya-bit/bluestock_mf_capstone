"""Save the tables the Power BI dashboard uses to dashboard/data.

    python scripts/export_powerbi.py

Run compute_metrics.py and advanced_metrics.py first. The dashboard uses the
return and risk figures calculated from NAV, not the ones in the supplied
performance file. Only scheme AUM comes from that file.
"""

import sqlite3
import sys
from contextlib import closing

import pandas as pd

from compute_metrics import DB_PATH, METRICS_DIR, PROJECT_ROOT, short_name

OUT_DIR = PROJECT_ROOT / "dashboard" / "data"

# columns taken from the metric tables
METRICS = {
    "fund_scorecard": ["score", "rank", "cagr_3yr_pct", "sharpe_ratio", "alpha_annual_pct",
                       "max_drawdown_pct"],
    "cagr_report": ["cagr_1yr_pct", "annualised_return_pct"],
    "sharpe_values": ["volatility_pct"],
    "sortino_values": ["sortino_ratio"],
    "alpha_beta": ["beta"],
    "var_cvar_report": ["var_95_pct", "cvar_95_pct"],
}

# output table -> query on the database
QUERIES = {
    "fact_nav": "SELECT amfi_code, nav_date AS date, nav FROM fact_nav",
    "fact_benchmark": "SELECT index_name, date, close_value FROM fact_benchmark",
    "fact_aum": "SELECT date, fund_house, aum_lakh_crore FROM fact_aum",
    "fact_sip": """SELECT month_date AS date, sip_inflow_crore, active_sip_accounts_crore,
                          new_sip_accounts_lakh, sip_aum_lakh_crore
                   FROM fact_sip_industry""",
    "fact_category": """SELECT month_date AS date, category, net_inflow_crore
                        FROM fact_category_inflows""",
    "fact_folio": "SELECT month_date AS date, total_folios_crore FROM fact_folio_count",
    "fact_transactions": """SELECT tx_id, investor_id, transaction_date AS date, amfi_code,
                                   transaction_type, amount_inr, state, city, city_tier,
                                   age_group, gender
                            FROM fact_transactions""",
    "fact_holdings": "SELECT amfi_code, stock_name, sector, weight_pct FROM fact_portfolio",
}


def fund_tables(conn):
    """Two tables with one row per scheme: details and metrics."""
    funds = pd.read_sql("SELECT * FROM dim_fund", conn, index_col="amfi_code")
    aum = pd.read_sql("SELECT amfi_code, aum_crore FROM fact_performance", conn,
                      index_col="amfi_code")
    metrics = pd.DataFrame(index=funds.index)
    for name, columns in METRICS.items():
        table = pd.read_csv(METRICS_DIR / f"{name}.csv", dtype={"amfi_code": str})
        metrics = metrics.join(table.set_index("amfi_code")[columns])
    metrics = metrics.join(aum)

    funds["fund"] = funds["scheme_name"].map(short_name)
    funds = funds[["fund", "scheme_name", "fund_house", "category", "sub_category", "plan",
                   "risk_category", "expense_ratio_pct", "benchmark"]]
    return funds.reset_index(), metrics.reset_index()


def date_table(conn):
    """Calendar with every day of every year in the data."""
    dates = pd.read_sql("SELECT date FROM dim_date", conn, parse_dates=["date"])["date"]
    # Power BI needs every day of every year, without gaps
    days = pd.date_range(f"{dates.min().year}-01-01", f"{dates.max().year}-12-31")
    first = days.year.where(days.month >= 4, days.year - 1)
    return pd.DataFrame({
        "date": days,
        "year": days.year,
        "quarter": [f"Q{q}" for q in days.quarter],
        "month_number": days.month,
        "month_name": days.strftime("%b"),
        "month_start": days.to_period("M").to_timestamp(),
        "financial_year": [f"FY{y}-{(y + 1) % 100:02d}" for y in first],
    })


def main():
    """Save every dashboard table to dashboard/data."""
    if not DB_PATH.is_file():
        print(f"ERROR: {DB_PATH} not found. Run etl_pipeline.py first.", file=sys.stderr)
        return 1
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            tables = {name: pd.read_sql(query, conn) for name, query in QUERIES.items()}
            tables["dim_fund"], tables["fund_metrics"] = fund_tables(conn)
            tables["dim_date"] = date_table(conn)
    except FileNotFoundError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in sorted(tables):
        tables[name].to_csv(OUT_DIR / f"{name}.csv", index=False, lineterminator="\n",
                            date_format="%Y-%m-%d")
        print(f"{name:<20}{len(tables[name]):>8,} rows")
    print(f"\nSaved {len(tables)} tables to dashboard/data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
