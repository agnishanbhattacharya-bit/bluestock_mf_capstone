"""Checks for the main formulas, on small examples worked out by hand.

    python -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import advanced_metrics as am  # noqa: E402
import compute_metrics as cm  # noqa: E402


def table(values, name="A"):
    """One fund as a table, which is what the functions expect."""
    return pd.DataFrame({name: values}, index=pd.bdate_range("2022-01-03", periods=len(values)))


class FormulaTests(unittest.TestCase):

    def test_cagr_of_a_fund_that_doubles_in_three_years(self):
        nav = table(np.linspace(100, 200, 3 * 252 + 1))
        self.assertAlmostEqual(cm.cagr(nav, 3)["A"], 2 ** (1 / 3) - 1)

    def test_cagr_is_blank_when_the_history_is_too_short(self):
        self.assertTrue(np.isnan(cm.cagr(table(np.full(1000, 10.0)), 5)["A"]))

    def test_sharpe_ratio(self):
        # returns of 0% and 0.2% in turn: mean 0.1%, 25.2% a year
        returns = table([0.0, 0.002] * 100)
        volatility = returns["A"].std() * 252 ** 0.5
        self.assertAlmostEqual(cm.sharpe_ratio(returns)["A"], (0.252 - 0.065) / volatility)

    def test_max_drawdown(self):
        found = cm.max_drawdown(table([100, 120, 90, 60, 80, 130])).loc["A"]
        self.assertAlmostEqual(found["max_drawdown_pct"], -50)
        self.assertEqual(found["peak_date"], pd.Timestamp("2022-01-04"))
        self.assertEqual(found["recovery_date"], pd.Timestamp("2022-01-10"))

    def test_beta_and_alpha(self):
        market = table(np.random.default_rng(0).normal(0, 0.01, 300))["A"]
        fund = (0.0004 + 1.5 * market).to_frame("A")
        found = cm.alpha_beta(fund, market).loc["A"]
        self.assertAlmostEqual(found["beta"], 1.5)
        self.assertAlmostEqual(found["alpha_annual_pct"], 0.0004 * 252 * 100)

    def test_var_and_cvar(self):
        # -50% to +50% in steps of 1: the 5th percentile is -45%,
        # and the days below it are -46% to -50%
        found = am.var_cvar(table(np.arange(-50, 51) / 100)).loc["A"]
        self.assertAlmostEqual(found["var_95_pct"], -45)
        self.assertAlmostEqual(found["cvar_95_pct"], -48)

    def test_scores_run_from_0_to_100(self):
        self.assertEqual(list(cm.rank_score(pd.Series([3, 1, 2]))), [100, 0, 50])
        self.assertAlmostEqual(sum(cm.WEIGHTS.values()), 1)


@unittest.skipUnless(cm.DB_PATH.is_file(), "run scripts/etl_pipeline.py first")
class DataTests(unittest.TestCase):

    def test_nav_table_is_complete(self):
        funds, nav, _ = cm.load_data()
        self.assertEqual((len(funds), nav.shape), (40, (1150, 40)))
        self.assertEqual(nav.isna().sum().sum(), 0)
        self.assertTrue((nav > 0).all().all())

    def test_redrawn_scoring_matches_the_scorecard(self):
        # same days in the same order, so both ways of scoring must agree
        funds, nav, index = cm.load_data()
        card = cm.compute_all(funds, nav, index)["fund_scorecard"]
        returns = cm.daily_returns(nav)
        market = cm.daily_returns(index)[cm.MARKET].reindex(returns.index)
        ranks = cm.score_ranks(funds, returns, market)
        self.assertTrue((ranks.reindex(card.index) == card["rank"]).all())


if __name__ == "__main__":
    unittest.main()
