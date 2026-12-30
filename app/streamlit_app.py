"""Bluestock mutual fund explorer.

    streamlit run app/streamlit_app.py

Reads the CSV files in data/processed and reports/metrics, so it works without
the database.
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from recommender import RISK_GRADES, load_funds, recommend  # noqa: E402

DATA = ROOT / "data" / "processed"
METRICS = ROOT / "reports" / "metrics"

COLOURS = ["#4154F1", "#F5950D", "#0E9F8E", "#C026A3", "#8A5A12"]
BLUE, ORANGE, GREY = "#4154F1", "#F5950D", "#6B7280"
AGES = ["18-25", "26-35", "36-45", "46-55", "56+"]
CODE = {"amfi_code": str}

st.set_page_config(page_title="Bluestock mutual funds", layout="wide",
                   page_icon=str(ROOT / "dashboard" / "brand" / "bluestock_logo.png"))


@st.cache_data
def load():
    """Read every table the app uses. Cached, so it runs once."""
    nav = pd.read_csv(DATA / "clean_nav.csv", dtype=CODE, parse_dates=["nav_date"])
    index = pd.read_csv(DATA / "clean_benchmarks.csv", parse_dates=["date"])
    card = pd.read_csv(METRICS / "fund_scorecard.csv", dtype=CODE).set_index("amfi_code")
    risk = pd.read_csv(METRICS / "var_cvar_report.csv", dtype=CODE).set_index("amfi_code")
    vol = pd.read_csv(METRICS / "sharpe_values.csv", dtype=CODE).set_index("amfi_code")
    card = card.join(risk[["var_95_pct"]]).join(vol[["volatility_pct"]])
    card["fund"] = card["scheme_name"].str.split(" - ").str[0].str.replace(" Fund", "")
    card.loc[card["plan"] == "Direct", "fund"] += " (Direct)"
    return {
        "nav": nav.pivot(index="nav_date", columns="amfi_code", values="nav"),
        "index": index.pivot(index="date", columns="index_name", values="close_value"),
        "card": card,
        "aum": pd.read_csv(DATA / "clean_aum.csv", parse_dates=["date"]),
        "sip": pd.read_csv(DATA / "clean_sip_inflows.csv", parse_dates=["month_date"]),
        "category": pd.read_csv(DATA / "clean_category_inflows.csv"),
        "folios": pd.read_csv(DATA / "clean_folio_count.csv", parse_dates=["month_date"]),
        "tx": pd.read_csv(DATA / "clean_transactions.csv", dtype=CODE,
                          parse_dates=["transaction_date"]),
    }


def style(fig, height=380, legend=False):
    """Give a chart the project colours and a plain background."""
    fig.update_layout(template="plotly_white", height=height, showlegend=legend,
                      margin=dict(l=10, r=10, t=50, b=10), title_font_color="#012970",
                      legend=dict(orientation="h", y=-0.15, title=""))
    fig.update_xaxes(title="")
    fig.update_yaxes(title="")
    fig.update_traces(textangle=0, selector=dict(type="bar"))
    return fig


def show(fig, **kwargs):
    """Draw a chart across the full width of the page."""
    # no button bar, because it covers the chart title on a phone
    st.plotly_chart(style(fig, **kwargs), config={"displayModeBar": False})


def industry_tab(d):
    """AUM by fund house, SIP inflows and category inflows."""
    aum, sip, folios = d["aum"], d["sip"], d["folios"]
    latest = aum[aum["date"] == aum["date"].max()]
    last, year_ago = sip.iloc[-1], sip.iloc[-13]
    a, b, c, e = st.columns(4)
    a.metric("AUM, 10 houses (Rs. lakh cr)", f"{latest['aum_lakh_crore'].sum():.1f}")
    b.metric("SIP inflow, Dec 2025 (Rs. cr)", f"{last['sip_inflow_crore']:,.0f}",
             f"{last['sip_inflow_crore'] / year_ago['sip_inflow_crore'] - 1:.0%} in a year")
    c.metric("Active SIP accounts (cr)", f"{last['active_sip_accounts_crore']:.2f}",
             f"{last['active_sip_accounts_crore'] / year_ago['active_sip_accounts_crore'] - 1:.0%} in a year")
    e.metric("Folios (cr)", f"{folios['total_folios_crore'].iloc[-1]:.2f}")

    left, right = st.columns(2)
    with left:
        fig = px.area(sip, x="month_date", y="sip_inflow_crore",
                      title="Monthly SIP inflow (Rs. crore)", color_discrete_sequence=[BLUE])
        show(fig)
    with right:
        bars = latest.sort_values("aum_lakh_crore")
        fig = px.bar(bars, x="aum_lakh_crore", y="fund_house", orientation="h", text="aum_lakh_crore",
                     title="AUM by fund house, Dec 2025 (Rs. lakh crore)",
                     color_discrete_sequence=[BLUE])
        fig.update_xaxes(visible=False)
        show(fig)

    category = d["category"]
    names = sorted(category["category"].unique())
    picked = st.multiselect("Fund categories", names, default=[n for n in names if n != "Liquid"],
                            help="Liquid funds are left out at first because they are about "
                                 "four times larger than the next category.")
    if picked:
        heat = category[category["category"].isin(picked)].pivot(
            index="category", columns="month", values="net_inflow_crore")
        heat = heat.loc[heat.sum(axis=1).sort_values(ascending=False).index]
        fig = px.imshow(heat, color_continuous_scale=["#F3F5FF", BLUE, "#012970"], aspect="auto",
                        title="Net inflow by category, FY 2024-25 (Rs. crore)")
        fig.update_xaxes(type="category")
        show(fig, height=430)


def funds_tab(d):
    """Compare funds by NAV, risk and return."""
    card, nav, index = d["card"], d["nav"], d["index"]
    a, b, c = st.columns(3)
    houses = a.multiselect("Fund house", sorted(card["fund_house"].unique()))
    types = b.multiselect("Category", sorted(card["sub_category"].unique()))
    plans = c.multiselect("Plan", ["Regular", "Direct"])
    view = card
    for column, chosen in [("fund_house", houses), ("sub_category", types), ("plan", plans)]:
        if chosen:
            view = view[view[column].isin(chosen)]
    if view.empty:
        st.info("No fund matches these filters.")
        return

    fig = px.scatter(view, x="cagr_3yr_pct", y="volatility_pct", hover_name="fund",
                     hover_data={"score": ":.0f", "cagr_3yr_pct": ":.1f", "volatility_pct": ":.1f"},
                     title="3-year return (across) and volatility (up), % a year",
                     color_discrete_sequence=[BLUE])
    fig.update_traces(marker=dict(size=11, line=dict(width=1, color="white")))
    show(fig)

    table = view[["rank", "fund", "sub_category", "score", "cagr_3yr_pct", "sharpe_ratio",
                  "max_drawdown_pct", "var_95_pct", "expense_ratio_pct"]]
    st.dataframe(table.round(2), hide_index=True, column_config={
        "rank": "Rank", "fund": "Fund", "sub_category": "Category",
        "score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f"),
        "cagr_3yr_pct": "3-yr return %", "sharpe_ratio": "Sharpe",
        "max_drawdown_pct": "Worst fall %", "var_95_pct": "VaR 95% (1 day)",
        "expense_ratio_pct": "Expense %"})

    st.subheader("Compare NAVs")
    names = card["fund"]
    a, b = st.columns([3, 1])
    chosen = a.multiselect("Up to 4 funds", list(view.index), default=list(view.index[:2]),
                           format_func=names.get, max_selections=4)
    bench = b.selectbox("Index", ["NIFTY100", "NIFTY50", "NIFTY_MIDCAP150", "BSE_SMALLCAP"])
    first, last = nav.index[0].date(), nav.index[-1].date()
    start, end = st.slider("Dates", first, last, (first, last), format="DD MMM YYYY")
    if (end - start).days < 30:
        st.info("Pick a range of at least 30 days.")
        return
    lines = nav[chosen].loc[str(start):str(end)]
    lines = lines / lines.iloc[0] * 100
    market = index[bench].reindex(lines.index).ffill()
    fig = go.Figure()
    for code, colour in zip(chosen, COLOURS):
        fig.add_scatter(x=lines.index, y=lines[code], name=names[code], line=dict(color=colour))
    fig.add_scatter(x=lines.index, y=market / market.iloc[0] * 100, name=bench,
                    line=dict(color=GREY, dash="dash"))
    fig.update_layout(title=f"Rs. 100 invested on {start:%d %b %Y}", hovermode="x unified")
    fig.update_traces(hovertemplate="%{y:.0f}")
    show(fig, height=430, legend=True)


def investors_tab(d):
    """Transactions by state, age group and type."""
    tx = d["tx"]
    a, b, c = st.columns(3)
    states = a.multiselect("State", sorted(tx["state"].unique()))
    ages = b.multiselect("Age group", AGES)
    tiers = c.multiselect("City tier", ["T30", "B30"])
    for column, chosen in [("state", states), ("age_group", ages), ("city_tier", tiers)]:
        if chosen:
            tx = tx[tx[column].isin(chosen)]
    sips = tx[tx["transaction_type"] == "SIP"]
    if sips.empty:
        st.info("No SIPs match these filters.")
        return
    a, b, c = st.columns(3)
    a.metric("Investors", f"{tx['investor_id'].nunique():,}")
    b.metric("Transactions", f"{len(tx):,}")
    c.metric("Average SIP", f"Rs. {sips['amount_inr'].mean():,.0f}")

    left, right = st.columns(2)
    with left:
        by_state = (tx.groupby("state", as_index=False)["amount_inr"].sum()
                    .sort_values("amount_inr").assign(crore=lambda t: t["amount_inr"] / 1e7))
        show(px.bar(by_state, x="crore", y="state", orientation="h", text_auto=".1f",
                    title="Transaction amount by state (Rs. crore)",
                    color_discrete_sequence=[BLUE]))
    with right:
        split = tx.groupby("transaction_type", as_index=False)["amount_inr"].sum()
        fig = px.pie(split, names="transaction_type", values="amount_inr", hole=0.55,
                     title="Share of amount by type", color="transaction_type",
                     color_discrete_map={"Lumpsum": BLUE, "Redemption": ORANGE, "SIP": COLOURS[2]})
        fig.update_traces(textinfo="label+percent")
        show(fig)
    left, right = st.columns(2)
    with left:
        by_age = sips.groupby("age_group")["amount_inr"].mean().reindex(AGES).dropna().reset_index()
        show(px.bar(by_age, x="age_group", y="amount_inr", text_auto=",.0f",
                    title="Average SIP by age group (Rs.)", color_discrete_sequence=[BLUE]))
    with right:
        monthly = tx.groupby(tx["transaction_date"].dt.to_period("M").dt.to_timestamp()).size()
        fig = px.line(x=monthly.index, y=monthly.values, title="Transactions per month",
                      color_discrete_sequence=[BLUE])
        fig.update_yaxes(rangemode="tozero")
        show(fig)


def recommender_tab():
    """Three funds for a chosen risk appetite."""
    st.write("Shows the three funds with the best past Sharpe ratio for a risk appetite.")
    appetite = st.radio("Risk appetite", list(RISK_GRADES), index=1, horizontal=True)
    top = recommend(load_funds(), appetite)
    for column, (_, fund) in zip(st.columns(3), top.iterrows()):
        with column.container(border=True):
            st.markdown(f"**{fund['scheme_name'].split(' - ')[0]}**")
            st.caption(f"{fund['sub_category']}, risk grade: {fund['risk_category']}")
            st.metric("Sharpe ratio", f"{fund['sharpe_ratio']:.2f}")
            st.write(f"Volatility {fund['volatility_pct']:.1f}%, "
                     f"expense ratio {fund['expense_ratio_pct']:.2f}%")
    if (top["sharpe_ratio"] < 0).any():
        st.warning("A Sharpe ratio below 0 means the fund earned less than the 6.5% risk-free rate.")


def main():
    """Page title and the four tabs."""
    data = load()
    st.logo(str(ROOT / "dashboard" / "brand" / "bluestock_logo.png"), size="large")
    st.title("Mutual fund explorer")
    st.caption("40 schemes, January 2022 to May 2026. NAVs and investor transactions are simulated, "
               "so this describes the dataset and not the real funds. Not investment advice.")
    industry, funds, investors, finder = st.tabs(["Industry", "Funds", "Investors", "Find a fund"])
    with industry:
        industry_tab(data)
    with funds:
        funds_tab(data)
    with investors:
        investors_tab(data)
    with finder:
        recommender_tab()


main()
