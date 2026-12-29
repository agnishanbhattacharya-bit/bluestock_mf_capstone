"""Suggest three funds for a risk appetite.

    python scripts/recommender.py Moderate

Picks the three funds with the best Sharpe ratio among the risk grades that
match. Without an argument it asks for the risk appetite. Reads the CSV files
in data/processed and reports/metrics (run compute_metrics.py first).
"""

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FUND_FILE = PROJECT_ROOT / "data" / "processed" / "clean_fund_master.csv"
SHARPE_FILE = PROJECT_ROOT / "reports" / "metrics" / "sharpe_values.csv"

# the data has five risk grades, the brief asks for three levels
RISK_GRADES = {
    "Low": ["Low"],
    "Moderate": ["Moderate", "Moderately High"],
    "High": ["High", "Very High"],
}


def load_funds():
    """Fund details with their Sharpe ratio and volatility."""
    funds = pd.read_csv(FUND_FILE, dtype={"amfi_code": str}).set_index("amfi_code")
    sharpe = pd.read_csv(SHARPE_FILE, dtype={"amfi_code": str}).set_index("amfi_code")
    return funds.join(sharpe[["sharpe_ratio", "volatility_pct"]])


def recommend(funds, appetite, count=3):
    """Top funds by Sharpe ratio within the matching risk grades."""
    level = str(appetite).strip().capitalize()
    if level not in RISK_GRADES:
        raise ValueError(f"'{appetite}' is not a risk appetite. Use Low, Moderate or High.")
    matching = funds[funds["risk_category"].isin(RISK_GRADES[level])]
    top = matching.nlargest(count, "sharpe_ratio")
    return top[["scheme_name", "sub_category", "risk_category", "sharpe_ratio",
                "volatility_pct", "expense_ratio_pct"]]


def main():
    """Print the three funds for the risk appetite given."""
    appetite = sys.argv[1] if len(sys.argv) > 1 else input("Risk appetite (Low/Moderate/High): ")
    try:
        top = recommend(load_funds(), appetite)
    except (ValueError, FileNotFoundError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(f"\nTop {len(top)} funds for a {appetite.strip().lower()} risk appetite\n")
    print(top.round(2).to_string(index=False))
    if (top["sharpe_ratio"] < 0).any():
        print("\nA Sharpe ratio below 0 means the fund earned less than the 6.5% risk-free rate.")
    print("\nBased on simulated past data. Not investment advice.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
