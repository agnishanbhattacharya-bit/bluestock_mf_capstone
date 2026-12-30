"""VaR, rolling Sharpe, investor cohorts, SIP continuity and sector concentration.

    python scripts/advanced_metrics.py

Run etl_pipeline.py first. Saves four tables to reports/metrics and the rolling
Sharpe chart to reports/charts.
"""

import sys

import matplotlib
import numpy as np
import pandas as pd

from compute_metrics import (CHARTS_DIR, DAYS, METRICS_DIR, PROJECT_ROOT, daily_returns, load_data,
                             short_name)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
WINDOW = 90           # trading days in the rolling Sharpe
MIN_SIPS = 6
MAX_GAP_DAYS = 35     # the brief's at-risk limit
LATE_FACTOR = 2       # second rule: late by more than twice the investor's usual gap

# the five large cap schemes named in the brief
KEY_FUNDS = ["119551", "120503", "118632", "119092", "120841"]


def load_transactions():
    """Cleaned investor transactions."""
    return pd.read_csv(DATA_DIR / "clean_transactions.csv", dtype={"amfi_code": str},
                       parse_dates=["transaction_date"])


def load_holdings():
    """Cleaned portfolio holdings."""
    return pd.read_csv(DATA_DIR / "clean_holdings.csv", dtype={"amfi_code": str})


def var_cvar(returns, level=0.05):
    """Historical VaR and the average loss on the days that are worse than it."""
    var = returns.quantile(level)
    cvar = returns.where(returns < var).mean()
    return pd.DataFrame({"var_95_pct": var * 100, "cvar_95_pct": cvar * 100})


def rolling_sharpe(returns, window=WINDOW):
    """Annualised Sharpe ratio over a moving window."""
    # the brief's formula, which leaves out the risk-free rate
    rolling = returns.rolling(window)
    return (rolling.mean() / rolling.std() * np.sqrt(DAYS)).dropna(how="all")


def add_cohort(tx):
    """Add each investor's first transaction date and its year."""
    first = tx.groupby("investor_id")["transaction_date"].transform("min")
    return tx.assign(first_date=first, cohort=first.dt.year)


def cohort_table(tx, funds):
    """One row per cohort (year of the investor's first transaction)."""
    tx = add_cohort(tx)
    rows = {}
    for year, group in tx.groupby("cohort"):
        sips = group[group["transaction_type"] == "SIP"]
        paid_in = group[group["transaction_type"] != "Redemption"]
        by_fund = paid_in.groupby("amfi_code")["investor_id"].nunique()
        investors = group["investor_id"].nunique()
        rows[year] = {
            "investors": investors,
            "sip_transactions": len(sips),
            "avg_sip_inr": sips["amount_inr"].mean(),
            "median_sip_inr": sips["amount_inr"].median(),
            "total_invested_crore": paid_in["amount_inr"].sum() / 1e7,
            "invested_per_investor_inr": paid_in["amount_inr"].sum() / investors,
            "top_fund": funds.loc[by_fund.idxmax(), "scheme_name"],
            "top_fund_investors": by_fund.max(),
        }
    return pd.DataFrame(rows).T.rename_axis("cohort").infer_objects()


def sip_continuity(tx):
    """Gaps between SIPs for investors with 6 or more, with both at-risk rules."""
    sips = tx[tx["transaction_type"] == "SIP"].sort_values(["investor_id", "transaction_date"])
    gaps = sips.groupby("investor_id")["transaction_date"].diff().dt.days
    table = sips.assign(gap=gaps).groupby("investor_id").agg(
        sip_count=("tx_id", "size"),
        avg_gap_days=("gap", "mean"),
        usual_gap_days=("gap", "median"),
        last_sip=("transaction_date", "max"),
    )
    table = table[table["sip_count"] >= MIN_SIPS].copy()
    table["days_since_last_sip"] = (tx["transaction_date"].max() - table["last_sip"]).dt.days
    table["at_risk_35_days"] = table["avg_gap_days"] > MAX_GAP_DAYS
    table["at_risk_own_gap"] = (table["days_since_last_sip"]
                                > LATE_FACTOR * table["usual_gap_days"])
    return table


def sector_hhi(holdings, funds):
    """HHI of sector weights. 10,000 = everything in one sector."""
    weights = holdings.pivot_table(index="amfi_code", columns="sector", values="weight_pct",
                                   aggfunc="sum", fill_value=0)
    table = funds.loc[weights.index, ["scheme_name", "sub_category"]].copy()
    table["hhi"] = (weights ** 2).sum(axis=1)
    table["sectors"] = (weights > 0).sum(axis=1)
    table["top_sector"] = weights.idxmax(axis=1)
    table["top_sector_pct"] = weights.max(axis=1)
    return table.sort_values("hhi", ascending=False)


def rolling_sharpe_chart(rolling, funds, path=None):
    """One panel per fund, with the other funds in grey."""
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(rolling.columns), 1, figsize=(7.6, 6.2), sharex=True, sharey=True)
    for ax, code in zip(axes, rolling):
        ax.plot(rolling.drop(columns=code), color="#D1D5DB", lw=0.8)
        ax.plot(rolling[code], color="#4154F1", lw=1.8)
        ax.axhline(0, color="#6B7280", lw=0.8)
        ax.set_title(short_name(funds.loc[code, "scheme_name"]), loc="left", fontsize=11.5,
                     color="#012970")
        ax.spines[["top", "right"]].set_visible(False)
        ax.margins(x=0)
    fig.suptitle(f"Rolling {WINDOW}-day Sharpe ratio, 5 large cap funds", x=0.01, ha="left",
                 fontsize=13, color="#012970")
    fig.tight_layout()
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=150)
    return fig


def main():
    """Calculate every table and save them to reports/metrics."""
    matplotlib.use("Agg")
    try:
        funds, nav, _ = load_data()
        tx, holdings = load_transactions(), load_holdings()
    except FileNotFoundError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    returns = daily_returns(nav)
    info = funds[["scheme_name", "category", "sub_category"]]
    tables = {
        "var_cvar_report": info.join(var_cvar(returns)).sort_values("var_95_pct"),
        "cohort_analysis": cohort_table(tx, funds),
        "sip_continuity": sip_continuity(tx),
        "sector_hhi": sector_hhi(holdings, funds),
    }
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(METRICS_DIR / f"{name}.csv", lineterminator="\n", date_format="%Y-%m-%d",
                     float_format="%.4f")
        print(f"{name:<18}{len(table):>6,} rows")
    rolling_sharpe_chart(rolling_sharpe(returns[KEY_FUNDS]), funds,
                         CHARTS_DIR / "rolling_sharpe_chart.png")

    gaps = tables["sip_continuity"]
    print(f"\nInvestors with {MIN_SIPS}+ SIPs: {len(gaps):,}")
    print(f"At risk, average gap over {MAX_GAP_DAYS} days: {gaps['at_risk_35_days'].sum():,}")
    print(f"At risk, late by their own usual gap: {gaps['at_risk_own_gap'].sum():,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
