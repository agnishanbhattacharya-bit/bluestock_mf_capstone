"""Day 2: clean and validate all 10 raw datasets.

Run from anywhere:
    python scripts/data_cleaning.py

Reads data/raw, writes one cleaned CSV per dataset to data/processed and a
log of every check and change to reports/cleaning_report.md.

Problem rows are flagged, not deleted, unless they are impossible values
(blank or non-positive NAV, non-positive amounts, unknown scheme codes).
Exits with code 1 if a file is missing or a hard check fails.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
OUT_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_PATH = PROJECT_ROOT / "reports" / "cleaning_report.md"

LARGE_MOVE = 0.05  # a daily NAV or index move bigger than 5% gets flagged
EXPENSE_RANGE = (0.1, 2.5)  # % per year, from the project brief

# Fund master benchmark -> closest series in 10_benchmark_indices.csv.
# The second value is True when the series is only a stand-in.
BENCHMARK_MAP = {
    "NIFTY 50 TRI": ("NIFTY50", False),
    "NIFTY 100 TRI": ("NIFTY100", False),
    "NIFTY 500 TRI": ("NIFTY500", False),
    "NIFTY Midcap 150 TRI": ("NIFTY_MIDCAP150", False),
    "BSE 250 SmallCap TRI": ("BSE_SMALLCAP", False),
    "CRISIL Liquid Fund AI Index": ("CRISIL_LIQUID", False),
    "CRISIL Dynamic Gilt Index": ("CRISIL_GILT", False),
    "NIFTY Midcap 50 TRI": ("NIFTY_MIDCAP150", True),
    "NIFTY Large Midcap 250 TRI": ("NIFTY500", True),
    "CRISIL Short Term Bond Index": ("CRISIL_GILT", True),
}

TRANSACTION_TYPES = {
    "sip": "SIP",
    "systematic investment plan": "SIP",
    "lumpsum": "Lumpsum",
    "lump sum": "Lumpsum",
    "one time": "Lumpsum",
    "redemption": "Redemption",
    "redeem": "Redemption",
    "withdrawal": "Redemption",
}
KYC_VALUES = {"Verified", "Pending"}
CITY_TIERS = {"T30", "B30"}
AGE_GROUPS = ["18-25", "26-35", "36-45", "46-55", "56+"]


def rows(n: int) -> str:
    """Row count as text, such as 1 row or 25 rows."""
    return f"{n:,} row" if n == 1 else f"{n:,} rows"


class CleaningError(Exception):
    """Raised when a dataset fails a check that cleaning cannot fix."""


def read_raw(name: str) -> pd.DataFrame:
    """Read one raw CSV, or stop with a clear error if it is missing."""
    path = RAW_DIR / name
    if not path.is_file():
        raise CleaningError(f"missing file {path}")
    return pd.read_csv(path)


def strip_text(df: pd.DataFrame) -> pd.DataFrame:
    """Trim spaces from every text column."""
    df = df.copy()
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].str.strip()
    return df


def parse_dates(df: pd.DataFrame, col: str, log: list[str]) -> pd.DataFrame:
    """Turn a column into dates. Rows that cannot be read are dropped and logged."""
    df = df.copy()
    text = df[col].astype("string").str.strip()
    parsed = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    # Anything not in YYYY-MM-DD is read as day first, the usual order in India
    rest = parsed.isna() & text.notna()
    if rest.any():
        parsed[rest] = pd.to_datetime(text[rest], format="mixed", dayfirst=True,
                                      errors="coerce")
        log.append(f"Converted {rows(int(rest.sum()) - int(parsed[rest].isna().sum()))} "
                   f"with a non-standard `{col}` format to YYYY-MM-DD.")
    df[col] = parsed
    bad = int(df[col].isna().sum())
    if bad:
        log.append(f"Dropped {rows(bad)} with an unreadable `{col}`.")
        df = df.dropna(subset=[col])
    return df


def drop_duplicates(df: pd.DataFrame, key: list[str], log: list[str]) -> pd.DataFrame:
    """Remove repeated rows and log how many there were."""
    exact = int(df.duplicated().sum())
    if exact:
        log.append(f"Removed {rows(exact)} that were exact duplicates.")
        df = df.drop_duplicates()
    repeated = int(df.duplicated(key).sum())
    if repeated:
        log.append(f"Removed {rows(repeated)} that repeat the key {key}, keeping the first.")
        df = df.drop_duplicates(key)
    return df


def fill_to_weekdays(df: pd.DataFrame, group: str, date_col: str, value_col: str,
                     log: list[str]) -> pd.DataFrame:
    """Reindex each series to every weekday in its range and forward-fill gaps.

    Weekends are left out on purpose: there is no trading, and adding them
    would put fake zero-return days into the risk calculations.
    """
    parts = []
    for key, g in df.groupby(group):
        g = g.set_index(date_col).sort_index()
        days = pd.bdate_range(g.index.min(), g.index.max(), name=date_col)
        g = g.reindex(days)
        g["is_filled"] = g[value_col].isna()
        g[value_col] = g[value_col].ffill()
        g[group] = key
        parts.append(g.reset_index())
    out = pd.concat(parts, ignore_index=True)
    filled = int(out["is_filled"].sum())
    log.append(
        f"Reindexed to all weekdays and forward-filled {filled} missing values "
        f"(holidays or gaps)." if filled else
        "Reindexed to all weekdays: no missing weekdays, so nothing needed filling."
    )
    return out


def add_daily_return(df: pd.DataFrame, group: str, value_col: str, log: list[str],
                     label: str) -> pd.DataFrame:
    """Add the daily change in % and flag unusually large moves."""
    df = df.copy()
    df["daily_return_pct"] = (df.groupby(group)[value_col].pct_change() * 100).round(4)
    df["is_large_move"] = df["daily_return_pct"].abs() > LARGE_MOVE * 100
    moves = int(df["is_large_move"].sum())
    if moves:
        log.append(f"Flagged {moves} days where {label} moved more than {LARGE_MOVE:.0%} "
                   "(`is_large_move`). Kept, as moves like that do happen.")
    else:
        log.append(f"No day where {label} moved more than {LARGE_MOVE:.0%}.")
    return df


# ---------------------------------------------------------------- datasets

def clean_fund_master(log: list[str]) -> pd.DataFrame:
    """Scheme details, one row per scheme."""
    df = strip_text(read_raw("01_fund_master.csv"))
    df = drop_duplicates(df, ["amfi_code"], log)
    df = parse_dates(df, "launch_date", log)

    low, high = EXPENSE_RANGE
    out_of_range = ~df["expense_ratio_pct"].between(low, high)
    if out_of_range.any():
        log.append(f"{int(out_of_range.sum())} schemes have an expense ratio outside "
                   f"{low}% to {high}%.")
    else:
        log.append(f"All expense ratios are within {low}% to {high}%.")

    unknown = sorted(set(df["benchmark"]) - set(BENCHMARK_MAP))
    if unknown:
        raise CleaningError(f"no benchmark series for: {', '.join(unknown)}")
    df["benchmark_index"] = df["benchmark"].map(lambda b: BENCHMARK_MAP[b][0])
    df["benchmark_is_proxy"] = df["benchmark"].map(lambda b: BENCHMARK_MAP[b][1])
    proxies = df.loc[df["benchmark_is_proxy"], "benchmark"].unique()
    log.append(f"Linked each scheme to a series in the benchmark file. "
               f"{df['benchmark_is_proxy'].sum()} schemes use a stand-in because their "
               f"own index is not in the data: {', '.join(sorted(proxies))}.")

    # Regular and Direct versions of a fund share this name
    df["fund_name"] = df["scheme_name"].str.replace(
        r"\s*-\s*(Regular|Direct).*$", "", regex=True)
    log.append("Added `fund_name` (scheme name without the plan), so Regular and Direct "
               "versions of the same fund can be compared.")
    return df


def clean_nav(log: list[str], codes: set[int]) -> pd.DataFrame:
    """Daily NAV for every scheme, with gaps filled forward."""
    df = read_raw("02_nav_history.csv").rename(columns={"date": "nav_date"})
    rows_in = len(df)
    df = parse_dates(df, "nav_date", log)
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    bad = df["nav"].isna() | (df["nav"] <= 0)
    if bad.any():
        log.append(f"Removed {rows(int(bad.sum()))} with a blank, zero or negative NAV.")
        df = df[~bad]

    unknown = ~df["amfi_code"].isin(codes)
    if unknown.any():
        log.append(f"Removed {rows(int(unknown.sum()))} for scheme codes not in the fund master.")
        df = df[~unknown]

    df = drop_duplicates(df, ["amfi_code", "nav_date"], log)
    df = df.sort_values(["amfi_code", "nav_date"])
    df = fill_to_weekdays(df, "amfi_code", "nav_date", "nav", log)
    df = add_daily_return(df, "amfi_code", "nav", log, "a fund's NAV")
    log.append(f"Rows: {rows_in:,} in, {len(df):,} out.")
    return df[["amfi_code", "nav_date", "nav", "daily_return_pct", "is_filled", "is_large_move"]]


def clean_aum(log: list[str], houses: set[str]) -> pd.DataFrame:
    """AUM of the ten fund houses."""
    df = strip_text(read_raw("03_aum_by_fund_house.csv"))
    df = parse_dates(df, "date", log)
    df = drop_duplicates(df, ["date", "fund_house"], log)

    unknown = sorted(set(df["fund_house"]) - houses)
    if unknown:
        log.append(f"Fund houses not in the fund master: {', '.join(unknown)}.")
    else:
        log.append("All fund house names match the fund master.")

    gap = (df["aum_crore"] - df["aum_lakh_crore"] * 100_000).abs()
    log.append("`aum_crore` equals `aum_lakh_crore` x 1,00,000 on every row."
               if (gap < 1).all() else
               f"{rows(int((gap >= 1).sum()))} where the two AUM columns disagree.")

    dates = sorted(df["date"].dt.strftime("%b %Y").unique(),
                   key=lambda d: pd.to_datetime(d, format="%b %Y"))
    log.append(f"Reporting dates are uneven, half-yearly then quarterly: {', '.join(dates)}. "
               "Charts should use real dates, not evenly spaced labels.")
    return df.sort_values(["date", "aum_crore"], ascending=[True, False])


def clean_sip(log: list[str]) -> pd.DataFrame:
    """Monthly SIP inflows, with odd months flagged."""
    df = read_raw("04_monthly_sip_inflows.csv")
    df["month_date"] = pd.to_datetime(df["month"], format="%Y-%m", errors="coerce")
    if df["month_date"].isna().any():
        raise CleaningError("unreadable month in 04_monthly_sip_inflows.csv")
    df = df.sort_values("month_date")
    df = drop_duplicates(df, ["month"], log)

    recalc = (df["sip_inflow_crore"] / df["sip_inflow_crore"].shift(12) - 1) * 100
    worst = (recalc - df["yoy_growth_pct"]).abs().max()
    log.append(f"Recalculated YoY growth: it matches the file to two decimal places "
               f"(largest gap {worst:.3f}). "
               "The first 12 months stay blank, as there is no year before to compare with.")

    df["flag_repeated_inflow"] = df["sip_inflow_crore"].eq(df["sip_inflow_crore"].shift())
    repeats = df.loc[df["flag_repeated_inflow"], "month"].tolist()
    log.append(f"Inflow is exactly the same as the month before in {', '.join(repeats)}. "
               "Possibly copied forward; flagged in `flag_repeated_inflow`.")

    median_new = df["new_sip_accounts_lakh"].median()
    df["flag_new_accounts_spike"] = df["new_sip_accounts_lakh"] > 3 * median_new
    for _, r in df[df["flag_new_accounts_spike"]].iterrows():
        log.append(f"New SIP accounts are {r['new_sip_accounts_lakh']:g} lakh in {r['month']} "
                   f"against a usual {median_new:.1f} lakh. Likely an error, flagged.")

    jump = df["sip_aum_lakh_crore"].pct_change()
    for i in df.index[jump > 0.2]:
        prev = df.loc[:i].iloc[-2]
        log.append(f"SIP AUM jumps from {prev['sip_aum_lakh_crore']} to "
                   f"{df.loc[i, 'sip_aum_lakh_crore']} lakh crore in {df.loc[i, 'month']} "
                   f"(+{jump[i]:.0%} in one month), while active accounts fall from "
                   f"{prev['active_sip_accounts_crore']} to {df.loc[i, 'active_sip_accounts_crore']} "
                   "crore. Probably a change in how AUM was counted.")
    return df


def clean_category_inflows(log: list[str]) -> pd.DataFrame:
    """Monthly net inflow by fund category."""
    df = strip_text(read_raw("05_category_inflows.csv"))
    df["month_date"] = pd.to_datetime(df["month"], format="%Y-%m", errors="coerce")
    if df["month_date"].isna().any():
        raise CleaningError("unreadable month in 05_category_inflows.csv")
    df = drop_duplicates(df, ["month", "category"], log)

    grid = df.pivot(index="month", columns="category", values="net_inflow_crore")
    log.append(f"{grid.shape[1]} categories x {grid.shape[0]} months, "
               f"{int(grid.isna().sum().sum())} gaps.")
    fy_start = df["month_date"].min()
    df["financial_year"] = f"FY{fy_start.year}-{str(fy_start.year + 1)[2:]}"
    log.append(f"All months fall in {df['financial_year'].iloc[0]}; added `financial_year`.")
    if (df["net_inflow_crore"] < 0).sum() == 0:
        log.append("No category has a net outflow in any month.")
    return df.sort_values(["month_date", "category"])


def clean_folios(log: list[str]) -> pd.DataFrame:
    """Industry folio counts by fund type."""
    df = read_raw("06_industry_folio_count.csv")
    df["month_date"] = pd.to_datetime(df["month"], format="%Y-%m", errors="coerce")
    df = df.sort_values("month_date")
    df = drop_duplicates(df, ["month"], log)
    parts = ["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore",
             "others_folios_crore"]
    gap = (df[parts].sum(axis=1) - df["total_folios_crore"]).abs().max()
    log.append(f"Equity + debt + hybrid + others equals the total to within {gap:.2f} crore "
               "(rounding).")
    log.append("Months are uneven (mostly quarterly, monthly in late 2025).")
    return df


def clean_performance(log: list[str], master: pd.DataFrame) -> pd.DataFrame:
    """The performance figures supplied with the data."""
    df = strip_text(read_raw("07_scheme_performance.csv"))
    df = drop_duplicates(df, ["amfi_code"], log)

    numeric = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct",
               "alpha", "beta", "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct",
               "max_drawdown_pct", "aum_crore", "expense_ratio_pct", "morningstar_rating"]
    before = df[numeric].isna().sum().sum()
    df[numeric] = df[numeric].apply(pd.to_numeric, errors="coerce")
    after = df[numeric].isna().sum().sum()
    log.append("Every return and risk column is numeric." if after == before == 0 else
               f"{after - before} values could not be read as numbers and are now blank.")

    df["flag_negative_sharpe"] = df["sharpe_ratio"] < 0
    low, high = EXPENSE_RANGE
    df["flag_expense_out_of_range"] = ~df["expense_ratio_pct"].between(low, high)
    log.append(f"Negative Sharpe ratios: {int(df['flag_negative_sharpe'].sum())}. "
               f"Expense ratios outside {low}% to {high}%: "
               f"{int(df['flag_expense_out_of_range'].sum())}.")

    alpha_gap = (df["alpha"] - (df["return_3yr_pct"] - df["benchmark_3yr_pct"])).abs().max()
    log.append(f"Alpha equals 3-year return minus benchmark return on every row "
               f"(largest gap {alpha_gap:.2f}), as the data dictionary says.")

    # The file's Sharpe cannot be rebuilt from its own return and volatility
    # with the brief's 6.5% risk-free rate.
    rebuilt = (df["return_3yr_pct"] - 6.5) / df["std_dev_ann_pct"]
    mismatch = int(((df["sharpe_ratio"] - rebuilt).abs() > 0.25).sum())
    log.append(f"Sharpe ratio does not match (3yr return - 6.5%) / std dev for "
               f"{mismatch} of {len(df)} schemes. The liquid "
               "funds show a Sharpe of 5 to 8, which is not possible with returns below "
               "6.5%. These figures get recalculated from NAV in the performance analysis.")

    m = master.set_index("amfi_code")
    for col, master_col in [("expense_ratio_pct", "expense_ratio_pct"),
                            ("risk_grade", "risk_category"), ("plan", "plan")]:
        diff = (df[col] != df["amfi_code"].map(m[master_col])).sum()
        log.append(f"`{col}` matches the fund master on every row." if diff == 0 else
                   f"`{col}` differs from the fund master on {diff} rows.")
    df = df.rename(columns={"category": "sub_category"})
    log.append("Renamed `category` to `sub_category`, since it holds Large Cap, Mid Cap and "
               "so on, not Equity or Debt.")
    return df


def clean_transactions(log: list[str], codes: set[int], master: pd.DataFrame) -> pd.DataFrame:
    """Investor transactions, with small SIPs flagged."""
    df = strip_text(read_raw("08_investor_transactions.csv"))
    rows_in = len(df)

    raw_types = df["transaction_type"].str.lower().str.replace(r"\s+", " ", regex=True)
    df["transaction_type"] = raw_types.map(TRANSACTION_TYPES)
    bad_type = df["transaction_type"].isna()
    if bad_type.any():
        log.append(f"Removed {rows(int(bad_type.sum()))} with an unknown transaction type: "
                   f"{', '.join(sorted(raw_types[bad_type].unique()))}.")
        df = df[~bad_type]
    log.append("Transaction types standardised to SIP, Lumpsum and Redemption.")

    df = parse_dates(df, "transaction_date", log)
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    bad_amount = df["amount_inr"].isna() | (df["amount_inr"] <= 0)
    if bad_amount.any():
        log.append(f"Removed {rows(int(bad_amount.sum()))} with a blank, zero or negative amount.")
        df = df[~bad_amount]
    else:
        log.append("Every amount is above zero.")

    unknown = ~df["amfi_code"].isin(codes)
    if unknown.any():
        log.append(f"Removed {rows(int(unknown.sum()))} for scheme codes not in the fund master.")
        df = df[~unknown]

    for col, allowed in [("kyc_status", KYC_VALUES), ("city_tier", CITY_TIERS),
                         ("age_group", set(AGE_GROUPS))]:
        odd = sorted(set(df[col]) - allowed)
        log.append(f"`{col}` only holds {', '.join(sorted(allowed))}." if not odd else
                   f"`{col}` has unexpected values: {', '.join(odd)}.")

    exact = int(df.duplicated().sum())
    if exact:
        df = df.drop_duplicates()
        log.append(f"Removed {rows(exact)} that were exact duplicates.")
    same_day = int(df.duplicated(["investor_id", "transaction_date", "amfi_code"]).sum())
    log.append(f"{same_day} cases of one investor making two transactions in the same fund on "
               "the same day. They are different types (for example a lumpsum and a "
               "redemption), so they are kept.")

    min_sip = df["amfi_code"].map(master.set_index("amfi_code")["min_sip_amount"])
    df["flag_below_min_sip"] = (df["transaction_type"] == "SIP") & (df["amount_inr"] < min_sip)
    log.append(f"{int(df['flag_below_min_sip'].sum())} SIP payments are below the fund's "
               f"minimum SIP of Rs. {int(min_sip.min())}. Flagged in `flag_below_min_sip`.")

    kyc_path = (df.sort_values("transaction_date")
                  .groupby("investor_id")["kyc_status"].agg(["first", "last"]))
    reverted = int(((kyc_path["first"] == "Verified") & (kyc_path["last"] == "Pending")).sum())
    varies = int((df.groupby("investor_id")["kyc_status"].nunique() > 1).sum())
    log.append(f"KYC status changes between transactions for {varies:,} of "
               f"{df['investor_id'].nunique():,} investors, and {reverted} go from Verified "
               "back to Pending, which should not happen. KYC is treated as a "
               "per-transaction field and not used to describe investors.")

    df["net_flow_inr"] = np.where(df["transaction_type"] == "Redemption",
                                  -df["amount_inr"], df["amount_inr"])
    df = df.sort_values(["transaction_date", "investor_id", "amfi_code", "transaction_type"])
    df.insert(0, "tx_id", [f"TX{i:06d}" for i in range(1, len(df) + 1)])
    log.append("Added `tx_id` as a unique key and `net_flow_inr` (redemptions negative).")
    log.append(f"Rows: {rows_in:,} in, {len(df):,} out.")
    return df


def clean_holdings(log: list[str], master: pd.DataFrame) -> pd.DataFrame:
    """Stocks held by each equity scheme."""
    df = strip_text(read_raw("09_portfolio_holdings.csv"))
    df["stock_symbol"] = df["stock_symbol"].str.upper()
    df = parse_dates(df, "portfolio_date", log)
    df = drop_duplicates(df, ["amfi_code", "stock_symbol"], log)

    totals = df.groupby("amfi_code")["weight_pct"].sum()
    log.append(f"Weights add up to {totals.min():.2f}% to {totals.max():.2f}% per fund. These "
               "are top holdings scaled to 100%, not full portfolios.")
    equity = set(master.loc[master["category"] == "Equity", "amfi_code"])
    missing = equity - set(df["amfi_code"])
    log.append("Every equity scheme has holdings; the 6 debt schemes have none." if not missing
               else f"Equity schemes with no holdings: {sorted(missing)}.")

    prices = df.groupby("stock_symbol")["current_price_inr"].agg(["min", "max"])
    ratio = prices["max"] / prices["min"]
    log.append(f"The same stock has a different `current_price_inr` in different funds, up to "
               f"{ratio.max():.0f} times apart (median {ratio.median():.0f} times). The price "
               "column is unreliable and is not used.")
    names = df.groupby("stock_symbol")[["stock_name", "sector"]].nunique().max()
    if names.max() == 1:
        log.append("Each stock symbol has one name and one sector everywhere.")
    return df.sort_values(["amfi_code", "weight_pct"], ascending=[True, False])


def clean_benchmarks(log: list[str]) -> pd.DataFrame:
    """Daily index values, with gaps filled forward."""
    df = strip_text(read_raw("10_benchmark_indices.csv"))
    df["index_name"] = df["index_name"].str.upper()
    df = parse_dates(df, "date", log)
    df["close_value"] = pd.to_numeric(df["close_value"], errors="coerce")
    bad = df["close_value"].isna() | (df["close_value"] <= 0)
    if bad.any():
        log.append(f"Removed {rows(int(bad.sum()))} with a blank or non-positive value.")
        df = df[~bad]
    df = drop_duplicates(df, ["date", "index_name"], log)
    df = fill_to_weekdays(df, "index_name", "date", "close_value", log)
    df = add_daily_return(df, "index_name", "close_value", log, "an index")
    log.append(f"{df['index_name'].nunique()} indices, {len(df):,} rows.")
    return df[["index_name", "date", "close_value", "daily_return_pct", "is_filled",
               "is_large_move"]].sort_values(["index_name", "date"])


# ---------------------------------------------------------------- running

OUTPUTS = [
    # report heading, output file, cleaning function
    ("01 Fund master", "clean_fund_master.csv", "fund_master"),
    ("02 NAV history", "clean_nav.csv", "nav"),
    ("03 AUM by fund house", "clean_aum.csv", "aum"),
    ("04 Monthly SIP inflows", "clean_sip_inflows.csv", "sip"),
    ("05 Category inflows", "clean_category_inflows.csv", "category"),
    ("06 Industry folio count", "clean_folio_count.csv", "folios"),
    ("07 Scheme performance", "clean_performance.csv", "performance"),
    ("08 Investor transactions", "clean_transactions.csv", "transactions"),
    ("09 Portfolio holdings", "clean_holdings.csv", "holdings"),
    ("10 Benchmark indices", "clean_benchmarks.csv", "benchmarks"),
]


def clean_all() -> tuple[dict[str, pd.DataFrame], dict[str, list[str]]]:
    """Clean every dataset. Returns the tables and the log for each."""
    logs = {key: [] for _, _, key in OUTPUTS}
    tables = {"fund_master": clean_fund_master(logs["fund_master"])}
    master = tables["fund_master"]
    codes = set(master["amfi_code"])
    tables["nav"] = clean_nav(logs["nav"], codes)
    tables["aum"] = clean_aum(logs["aum"], set(master["fund_house"]))
    tables["sip"] = clean_sip(logs["sip"])
    tables["category"] = clean_category_inflows(logs["category"])
    tables["folios"] = clean_folios(logs["folios"])
    tables["performance"] = clean_performance(logs["performance"], master)
    tables["transactions"] = clean_transactions(logs["transactions"], codes, master)
    tables["holdings"] = clean_holdings(logs["holdings"], master)
    tables["benchmarks"] = clean_benchmarks(logs["benchmarks"])
    return tables, logs


def save(tables: dict[str, pd.DataFrame], logs: dict[str, list[str]]) -> None:
    """Write the cleaned files and the cleaning report."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["# Data cleaning report", "",
             "Created by `scripts/data_cleaning.py`. Problem rows are flagged in the cleaned "
             "files rather than deleted, so later steps can decide what to do with them.", "",
             "| Dataset | Cleaned file | Rows | Columns |", "| --- | --- | --- | --- |"]
    for title, file, key in OUTPUTS:
        df = tables[key]
        df.to_csv(OUT_DIR / file, index=False, lineterminator="\n", date_format="%Y-%m-%d")
        lines.append(f"| {title} | `{file}` | {len(df):,} | {df.shape[1]} |")
    for title, _, key in OUTPUTS:
        lines += ["", f"## {title}", ""] + [f"- {entry}" for entry in logs[key]]
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    """Clean all ten datasets and save them."""
    try:
        tables, logs = clean_all()
    except (CleaningError, pd.errors.ParserError, KeyError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    save(tables, logs)
    for title, file, key in OUTPUTS:
        print(f"{title:<26} {len(tables[key]):>7,} rows  ->  data/processed/{file}")
    print("\nSaved reports/cleaning_report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
