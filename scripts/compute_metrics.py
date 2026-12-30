"""Return and risk metrics for all 40 schemes, from the NAV history.

    python scripts/compute_metrics.py

Reads data/db/bluestock_mf.db (run etl_pipeline.py first). Saves the result
tables to reports/metrics and the benchmark chart to reports/charts.
"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import linregress

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
METRICS_DIR = PROJECT_ROOT / "reports" / "metrics"
CHARTS_DIR = PROJECT_ROOT / "reports" / "charts"

RISK_FREE = 0.065    # RBI repo rate, as given in the brief
DAYS = 252           # trading days in a year
MARKET = "NIFTY100"  # index used for alpha and beta

# scorecard weights from the brief
WEIGHTS = {
    "return_3yr": 0.30,
    "sharpe": 0.25,
    "alpha": 0.20,
    "expense": 0.15,
    "drawdown": 0.10,
}

INFO = ["scheme_name", "fund_house", "category", "sub_category", "plan"]


def load_data(db_path=DB_PATH):
    """Funds, NAVs and index values. NAVs and indices have one column per series."""
    if not Path(db_path).is_file():
        raise FileNotFoundError(f"{db_path} not found. Run scripts/etl_pipeline.py first.")
    with closing(sqlite3.connect(db_path)) as conn:
        funds = pd.read_sql("SELECT * FROM dim_fund", conn, index_col="amfi_code")
        nav = pd.read_sql("SELECT amfi_code, nav_date, nav FROM fact_nav", conn,
                          parse_dates=["nav_date"])
        index = pd.read_sql("SELECT index_name, date, close_value FROM fact_benchmark", conn,
                            parse_dates=["date"])
    nav = nav.pivot(index="nav_date", columns="amfi_code", values="nav")
    index = index.pivot(index="date", columns="index_name", values="close_value")
    return funds.loc[nav.columns], nav, index


def daily_returns(prices):
    """Day-to-day change in NAV or index value."""
    return (prices / prices.shift(1) - 1).dropna(how="all")


def annualised_return(returns):
    """Average daily return scaled to a year."""
    return (1 + returns).prod() ** (DAYS / returns.count()) - 1


def cagr(nav, years):
    """CAGR over the last `years` x 252 trading days. Blank if the history is too short."""
    rows = int(years * DAYS)
    if len(nav) <= rows:
        return pd.Series(np.nan, index=nav.columns)
    return (nav.iloc[-1] / nav.iloc[-1 - rows]) ** (1 / years) - 1


def sharpe_ratio(returns):
    """Annualised return above the risk-free rate per unit of volatility."""
    excess = returns.mean() - RISK_FREE / DAYS
    return excess / returns.std() * np.sqrt(DAYS)


def sortino_ratio(returns):
    """Like the Sharpe ratio, but only falls count as risk."""
    # downside deviation = std of the negative return days only, as in the brief
    excess = returns.mean() - RISK_FREE / DAYS
    return excess / returns.where(returns < 0).std() * np.sqrt(DAYS)


def alpha_beta(returns, market):
    """Regress each fund's daily returns on the market's."""
    market = market.reindex(returns.index)
    rows = {}
    for code in returns:
        fit = linregress(market, returns[code])
        rows[code] = {
            "alpha_annual_pct": fit.intercept * DAYS * 100,
            "beta": fit.slope,
            "r_squared": fit.rvalue ** 2,
            "beta_p_value": fit.pvalue,
        }
    return pd.DataFrame(rows).T


def max_drawdown(nav):
    """Deepest fall from a peak, with its peak, lowest point and recovery date."""
    rows = {}
    for code, prices in nav.items():
        fall = prices / prices.cummax() - 1
        bottom = fall.idxmin()
        peak = prices.loc[:bottom].idxmax()
        after = prices.loc[bottom:]
        back = after[after >= prices[peak]]
        rows[code] = {
            "max_drawdown_pct": fall.min() * 100,
            "peak_date": peak,
            "bottom_date": bottom,
            "recovery_date": back.index[0] if len(back) else pd.NaT,
            "days_peak_to_bottom": (bottom - peak).days,
        }
    return pd.DataFrame(rows).T.infer_objects()


def tracking_error(returns, market):
    """Yearly volatility of the gap between fund and index returns."""
    return returns.sub(market.reindex(returns.index), axis=0).std() * np.sqrt(DAYS)


def information_ratio(returns, market):
    """Yearly return above the index per unit of tracking error."""
    excess = returns.sub(market.reindex(returns.index), axis=0)
    return excess.mean() / excess.std() * np.sqrt(DAYS)


def rank_score(values, higher_is_better=True):
    """Turn a metric into 0 (worst fund) to 100 (best fund) by rank."""
    ranks = values.rank(ascending=higher_is_better)
    return (ranks - 1) / (len(values) - 1) * 100


def score_parts(funds, cagr_3yr, sharpe, alpha, drawdown):
    """The five 0 to 100 parts of the score."""
    return pd.DataFrame({
        "return_3yr": rank_score(cagr_3yr),
        "sharpe": rank_score(sharpe),
        "alpha": rank_score(alpha),
        "expense": rank_score(funds["expense_ratio_pct"], higher_is_better=False),
        # drawdowns are negative, so the highest value is the smallest fall
        "drawdown": rank_score(drawdown),
    })


def total_score(parts):
    """Weighted total. Rounded so that equal scores get the same rank."""
    return sum(parts[name] * weight for name, weight in WEIGHTS.items()).round(6)


def build_scorecard(funds, cagr_3yr, sharpe, alpha, drawdown):
    """Weighted 0 to 100 score for each fund, best first."""
    parts = score_parts(funds, cagr_3yr, sharpe, alpha, drawdown)
    card = funds[INFO].copy()
    card["score"] = total_score(parts)
    card["rank"] = card["score"].rank(ascending=False, method="min").astype(int)
    card["rank_in_sub_category"] = (card.groupby("sub_category")["score"]
                                    .rank(ascending=False, method="min").astype(int))
    card["cagr_3yr_pct"] = cagr_3yr * 100
    card["sharpe_ratio"] = sharpe
    card["alpha_annual_pct"] = alpha
    card["expense_ratio_pct"] = funds["expense_ratio_pct"]
    card["max_drawdown_pct"] = drawdown
    card = card.join(parts.add_suffix("_score"))
    return card.sort_values(["rank", "sharpe_ratio"], ascending=[True, False])


def score_ranks(funds, returns, market):
    """Rank of each fund on the scorecard, straight from daily returns."""
    start = pd.DataFrame(1.0, index=[-1], columns=returns.columns)
    growth = pd.concat([start, (1 + returns.reset_index(drop=True)).cumprod()])
    market = market.reset_index(drop=True)
    gaps = market - market.mean()
    beta = returns.reset_index(drop=True).mul(gaps, axis=0).sum() / (gaps ** 2).sum()
    alpha = (returns.mean() - beta * market.mean()) * DAYS * 100
    drawdown = (growth / growth.cummax() - 1).min() * 100
    parts = score_parts(funds, cagr(growth, 3), sharpe_ratio(returns), alpha, drawdown)
    return total_score(parts).rank(ascending=False, method="min")


def reshuffled_ranks(funds, returns, market, draws=2000, block=20, seed=1):
    """Scorecard ranks on histories made by redrawing blocks of 20 days.

    One row per redrawn history, one column per fund. Every fund and the index
    get the same days, and a block can be drawn more than once.
    """
    rng = np.random.default_rng(seed)
    days = len(returns)
    market = market.reindex(returns.index)
    rows = []
    for _ in range(draws):
        starts = rng.integers(0, days - block + 1, size=days // block + 1)
        picked = (starts[:, None] + np.arange(block)).ravel()[:days]
        rows.append(score_ranks(funds, returns.iloc[picked], market.iloc[picked]))
    return pd.DataFrame(rows).reset_index(drop=True)


def rank_certainty(card, ranks):
    """How far each fund's rank moves across the redrawn histories."""
    return card[["scheme_name", "sub_category", "score", "rank"]].assign(
        rank_low=ranks.quantile(0.05),
        rank_middle=ranks.median(),
        rank_high=ranks.quantile(0.95),
        first_pct=(ranks == 1).mean() * 100,
        top_10_pct=(ranks <= 10).mean() * 100,
    )


def compute_all(funds, nav, index):
    """Every metric table, by file name."""
    returns = daily_returns(nav)
    market = daily_returns(index)

    cagr_table = funds[INFO].assign(
        cagr_1yr_pct=cagr(nav, 1) * 100,
        cagr_3yr_pct=cagr(nav, 3) * 100,
        cagr_5yr_pct=cagr(nav, 5) * 100,
        annualised_return_pct=annualised_return(returns) * 100,
    )
    volatility = returns.std() * np.sqrt(DAYS) * 100
    sharpe = funds[INFO].assign(volatility_pct=volatility, sharpe_ratio=sharpe_ratio(returns))
    sharpe["rank"] = sharpe["sharpe_ratio"].rank(ascending=False, method="min").astype(int)
    sortino = funds[INFO].assign(sortino_ratio=sortino_ratio(returns))
    sortino["rank"] = sortino["sortino_ratio"].rank(ascending=False, method="min").astype(int)

    ab = funds[INFO].join(alpha_beta(returns, market[MARKET]))
    ab["tracking_error_nifty100_pct"] = tracking_error(returns, market["NIFTY100"]) * 100
    ab["tracking_error_nifty50_pct"] = tracking_error(returns, market["NIFTY50"]) * 100
    ab["information_ratio_nifty100"] = information_ratio(returns, market["NIFTY100"])
    dd = funds[INFO].join(max_drawdown(nav))

    card = build_scorecard(funds, cagr(nav, 3), sharpe["sharpe_ratio"],
                           ab["alpha_annual_pct"], dd["max_drawdown_pct"])
    return {
        "returns": returns,
        "cagr_report": cagr_table.sort_values("cagr_3yr_pct", ascending=False),
        "sharpe_values": sharpe.sort_values("rank"),
        "sortino_values": sortino.sort_values("rank"),
        "alpha_beta": ab.sort_values("alpha_annual_pct", ascending=False),
        "max_drawdown": dd.sort_values("max_drawdown_pct"),
        "fund_scorecard": card,
    }


def short_name(name):
    """Scheme name without the plan and option."""
    return name.split(" - ")[0].replace(" Fund", "") + (" (Direct)" if "Direct" in name else "")


def benchmark_chart(nav, index, card, path=None):
    """Top 5 funds and the two Nifty indices over 3 years, all starting at 100."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    top = card.index[:5]
    window = 3 * DAYS + 1
    funds = nav[top].iloc[-window:]
    lines = funds / funds.iloc[0] * 100
    bench = index[["NIFTY50", "NIFTY100"]].reindex(funds.index)
    bench = bench / bench.iloc[0] * 100

    colours = ["#4154F1", "#F5950D", "#0E9F8E", "#C026A3", "#8A5A12"]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ends = []
    for code, colour in zip(top, colours):
        ax.plot(lines.index, lines[code], color=colour, lw=1.8)
        ends.append((lines[code].iloc[-1], short_name(card.loc[code, "scheme_name"]), colour))
    for name, label, style in [("NIFTY50", "Nifty 50", "--"), ("NIFTY100", "Nifty 100", "-")]:
        ax.plot(bench.index, bench[name], color="#374151", lw=1.6, ls=style)
        ends.append((bench[name].iloc[-1], label, "#374151"))

    # label each line at its end, nudging labels apart where they would overlap
    ends.sort()
    low, high = ax.get_ylim()
    gap, y = (high - low) * 0.058, None
    for value, label, colour in ends:
        y = value if y is None else max(value, y + gap)
        ax.annotate(f"{label}  {value:.0f}", xy=(lines.index[-1], value),
                    xytext=(lines.index[-1] + pd.Timedelta(days=22), y), color="#1F2937",
                    va="center", fontsize=11, annotation_clip=False,
                    arrowprops={"arrowstyle": "-", "color": colour, "lw": 1.2})

    ax.set_title("Top 5 funds by score against Nifty 50 and Nifty 100", loc="left",
                 fontsize=13, color="#012970", pad=24)
    ax.text(0, 1.02, f"Value of Rs. 100 invested on {funds.index[0]:%d %b %Y}", fontsize=11,
            transform=ax.transAxes, color="#4B5563")
    ax.axhline(100, color="#9CA3AF", lw=0.8)
    ax.grid(axis="y", color="#E5E7EB", lw=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, colors="#4B5563", labelsize=10.5)
    ax.set_xticks(pd.date_range(funds.index[0], funds.index[-1], freq="6MS"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.margins(x=0)
    fig.subplots_adjust(right=0.67, left=0.06, top=0.86, bottom=0.08)
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=150)
    return fig


def save_tables(results):
    """Write each table to reports/metrics."""
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    returns = results["returns"].rename_axis(index="date", columns="amfi_code")
    long = returns.stack().rename("daily_return").reset_index()
    long["daily_return"] = long["daily_return"].round(6)
    long.to_csv(METRICS_DIR / "returns_computed.csv", index=False, lineterminator="\n",
                date_format="%Y-%m-%d")
    for name, table in results.items():
        if name != "returns":
            table.to_csv(METRICS_DIR / f"{name}.csv", lineterminator="\n",
                         date_format="%Y-%m-%d", float_format="%.4f")


def main():
    """Calculate the metrics, save them and draw the benchmark chart."""
    matplotlib.use("Agg")
    try:
        funds, nav, index = load_data()
    except (FileNotFoundError, sqlite3.Error, pd.errors.DatabaseError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    results = compute_all(funds, nav, index)
    save_tables(results)
    benchmark_chart(nav, index, results["fund_scorecard"], CHARTS_DIR / "benchmark_chart.png")

    card = results["fund_scorecard"]
    print(f"{len(card)} funds, {len(nav):,} trading days "
          f"({nav.index[0]:%d %b %Y} to {nav.index[-1]:%d %b %Y})\n")
    print(card[["scheme_name", "score", "cagr_3yr_pct", "sharpe_ratio", "alpha_annual_pct"]]
          .head(5).round(2).to_string(index=False))
    print("\nSaved 7 tables to reports/metrics and benchmark_chart.png to reports/charts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
