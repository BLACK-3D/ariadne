import unittest

from ariadne.options_value import OptionsValueError, review_buy_value


class OptionsValueTests(unittest.TestCase):
    def review(self, proposal=None, scenarios=None, **kwargs):
        return review_buy_value(
            proposal or {"status": "paper_proposal", "side": "buy", "proposed_quantity": 1, "quoted_price": "1.00"},
            scenarios or [{"probability": "0.5", "future_exit_bid_per_share": "1.5"}, {"probability": "0.5", "future_exit_bid_per_share": "0.52"}],
            **dict(dict(entry_fee_per_contract="0.65", exit_fee_per_contract="0.65", uncertainty_haircut_dollars="0", execution_buffer_dollars="0", minimum_edge_dollars="0"), **kwargs))

    def test_positive_gross_value_can_fail_after_fees(self):
        row = self.review()
        self.assertEqual(row["economics"]["expected_future_exit_proceeds"], "101")
        self.assertEqual(row["economics"]["expected_profit"], "-0.3")
        self.assertEqual(row["status"], "rejected")

    def test_uncertainty_buffer_is_explicit_and_not_claimed_confidence(self):
        row = self.review(scenarios=[{"probability": "1", "future_exit_bid_per_share": "1.2"}], uncertainty_haircut_dollars="5", execution_buffer_dollars="2")
        self.assertEqual(row["economics"]["stress_expected_profit"], "11.7")
        self.assertEqual(row["status"], "research_candidate")
        self.assertFalse(row["scenario_probabilities_validated"])

    def test_cannot_override_existing_liquidity_rejection(self):
        row = self.review(proposal={"side": "buy", "status": "no_fill"})
        self.assertEqual(row["status"], "rejected")
        self.assertIsNone(row["economics"])

    def test_accepts_actual_existing_liquidity_review_output(self):
        from tests.test_options_liquidity import assess
        proposal = assess()["proposals"][0]
        row = self.review(proposal=proposal, scenarios=[{"probability": "1", "future_exit_bid_per_share": "1.10"}])
        self.assertEqual(row["economics"]["entry_premium"], "208")
        self.assertEqual(row["economics"]["entry_and_exit_fees"], "2.6")
        self.assertEqual(row["economics"]["expected_profit"], "9.4")

    def test_invalid_probabilities_rejected(self):
        with self.assertRaises(OptionsValueError):
            self.review(scenarios=[{"probability": "0.9", "future_exit_bid_per_share": "10"}])


if __name__ == "__main__":
    unittest.main()
