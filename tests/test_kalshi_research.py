import copy
from decimal import Decimal, localcontext, Inexact
import unittest

from ariadne.kalshi_research import KalshiResearchError, fee_for_fill, review_entry


def example():
    return {
        "schema": 1, "evidence_kind": "synthetic_fixture",
        "market": {
            "ticker": "SYNTHETIC-BTC-15M", "event_ticker": "SYNTHETIC-WINDOW",
            "open_time": "2026-12-08T08:00:00Z", "close_time": "2026-12-08T08:15:00Z",
            "status": "active", "settlement_basis": "cf_benchmarks_60_sample_average",
            "rules_id": "synthetic-rules-v1", "quantity_step": "0.01",
            "price_ranges": [{"start": "0", "end": "1", "step": "0.001"}],
        },
        "book": {"ticker": "SYNTHETIC-BTC-15M", "quote_at": "2026-12-08T08:10:00Z", "received_at": "2026-12-08T08:10:00.100Z",
            "orderbook_fp": {"yes_dollars": [["0.39", "20.00"]], "no_dollars": [["0.58", "20.00"], ["0.60", "4.00"]]}},
        "forecast": {"ticker": "SYNTHETIC-BTC-15M", "close_time": "2026-12-08T08:15:00Z",
            "p_yes": "0.70", "p_yes_low": "0.65", "p_yes_high": "0.75",
            "as_of": "2026-12-08T08:10:00Z", "available_at": "2026-12-08T08:10:00.200Z",
            "training_cutoff": None, "model_id": "synthetic-probability",
            "settlement_basis": "cf_benchmarks_60_sample_average", "rules_id": "synthetic-rules-v1"},
        "fees": {"coefficient": "0.07", "multiplier": "1", "balance_precision": "0.0001",
            "known_at": "2026-12-08T00:00:00Z", "effective_from": "2026-12-08T00:00:00Z",
            "effective_until": "2026-12-09T00:00:00Z", "source": "synthetic resolved schedule"},
        "request": {"decision_at": "2026-12-08T08:10:01Z", "side": "yes", "quantity": "10.00",
            "limit_price": "0.45", "max_total_debit": "10", "event_debit_committed": "0", "max_event_debit": "20",
            "execution_buffer_per_contract": "0.01", "min_net_edge_per_contract": "0.02"},
    }


class FeeTests(unittest.TestCase):
    def fee(self, **kwargs):
        return fee_for_fill(**dict(dict(price="0.055", quantity="1", coefficient="0.07", multiplier="1", balance_precision="0.0001"), **kwargs))

    def test_official_direct_and_nondirect_examples(self):
        direct = self.fee()
        other = self.fee(balance_precision="0.01")
        self.assertEqual(direct["trade_fee"], "0.003639")
        self.assertEqual(Decimal(direct["net_fee"]), Decimal("0.0037"))
        self.assertEqual(Decimal(direct["balance_change"]), Decimal("-0.0587"))
        self.assertEqual(Decimal(other["net_fee"]), Decimal("0.005"))
        self.assertEqual(Decimal(other["balance_change"]), Decimal("-0.06"))

    def test_rebate_carries_across_order_and_is_capped(self):
        carry, net, rebates = "0", Decimal(0), Decimal(0)
        for _ in range(12):
            row = self.fee(price="0.40", quantity="0.01", rounding_accumulator=carry)
            carry = row["rounding_accumulator"]
            net += Decimal(row["net_fee"])
            rebates += Decimal(row["rebate"])
            self.assertGreaterEqual(Decimal(row["net_fee"]), 0)
        self.assertGreater(rebates, 0)
        self.assertEqual(net, Decimal("0.002016") + Decimal(carry))

    def test_small_fee_cap_can_leave_carry_above_precision(self):
        carry = "0"
        for _ in range(4):
            row = self.fee(price="0.005", quantity="0.01", coefficient="0", rounding_accumulator=carry)
            carry = row["rounding_accumulator"]
            self.assertEqual(row["rebate"], "0")
        self.assertEqual(Decimal(carry), Decimal("0.0002"))

    def test_sell_uses_positive_signed_revenue(self):
        row = self.fee(action="sell")
        self.assertEqual(Decimal(row["balance_change"]), Decimal("0.0513"))

    def test_hostile_ambient_context_does_not_change_result(self):
        expected = self.fee()
        with localcontext() as ctx:
            ctx.prec = 2
            ctx.traps[Inexact] = True
            self.assertEqual(self.fee(), expected)

    def test_rejects_lossy_or_nonfinite_input(self):
        for bad in (0.5, True, "NaN", "Infinity", "1e-2", "-1", " 0.1", "0.00001"):
            with self.subTest(bad=bad), self.assertRaises(KalshiResearchError):
                self.fee(price=bad)


class EntryTests(unittest.TestCase):
    def test_complementary_asks_and_multilevel_depth(self):
        raw = example()
        unchanged = copy.deepcopy(raw)
        row = review_entry(raw)
        self.assertEqual(row["status"], "research_candidate")
        self.assertEqual(row["economics"]["quoted_cost"], "4.12")
        self.assertEqual(row["economics"]["depth_weighted_price"], "0.412")
        self.assertEqual([(x["price"], x["quantity"]) for x in row["hypothetical_price_levels"]], [("0.4", "4"), ("0.42", "6")])
        self.assertEqual(raw, unchanged)
        self.assertFalse(row["execution_confirmed"])

    def test_no_side_uses_upper_yes_probability_for_lower_bound(self):
        raw = example()
        raw["request"].update(side="no", limit_price="0.65")
        row = review_entry(raw)
        self.assertEqual(row["probability"], "0.3")
        self.assertEqual(row["stress_probability"], "0.25")
        self.assertEqual(row["economics"]["quoted_cost"], "6.1")
        self.assertEqual(row["status"], "rejected")

    def test_high_win_rate_can_have_negative_value(self):
        raw = example()
        raw["forecast"].update(p_yes="0.90", p_yes_low="0.90", p_yes_high="0.90")
        raw["book"]["orderbook_fp"] = {"yes_dollars": [["0.89", "10"]], "no_dollars": [["0.09", "10"]]}
        raw["request"]["limit_price"] = "0.95"
        row = review_entry(raw)
        self.assertIn("insufficient_after_cost_stress_edge", row["reason_codes"])
        self.assertLess(Decimal(row["economics"]["stress_expected_profit"]), 0)

    def test_depth_and_fixed_limit_never_clip_the_order(self):
        raw = example()
        raw["request"]["limit_price"] = "0.41"
        row = review_entry(raw)
        self.assertIn("insufficient_depth_within_limit", row["reason_codes"])
        self.assertEqual(row["unpriced_quantity"], "6")
        self.assertIsNone(row["economics"])

    def test_explicit_event_exposure_and_entry_cap(self):
        raw = example()
        raw["request"].update(max_total_debit="4", event_debit_committed="19")
        reasons = review_entry(raw)["reason_codes"]
        self.assertIn("entry_debit_cap_exceeded", reasons)
        self.assertIn("event_debit_cap_exceeded", reasons)

    def test_stale_future_forecast_and_expired_fee(self):
        for key, edit, reason in (
            ("book", {"quote_at": "2026-12-08T08:09:00Z"}, "stale_quote"),
            ("book", {"received_at": "2026-12-08T08:10:02Z"}, "quote_not_available_at_decision"),
            ("forecast", {"available_at": "2026-12-08T08:10:02Z"}, "forecast_not_available_at_decision"),
            ("fees", {"effective_until": "2026-12-08T08:09:00Z"}, "fee_schedule_not_known_or_effective"),
        ):
            with self.subTest(reason=reason):
                raw = example()
                raw[key].update(edit)
                self.assertIn(reason, review_entry(raw)["reason_codes"])

    def test_ticker_is_not_used_to_infer_time(self):
        raw = example()
        raw["market"]["ticker"] = raw["forecast"]["ticker"] = raw["book"]["ticker"] = "KXBTC15M-26DEC080300-00"
        self.assertEqual(review_entry(raw)["status"], "research_candidate")

    def test_wrong_market_or_settlement_target_rejected(self):
        for key, value in (("ticker", "OTHER"), ("settlement_basis", "coinbase_terminal"), ("close_time", "2026-12-08T09:00:00Z")):
            with self.subTest(key=key), self.assertRaises(KalshiResearchError):
                raw = example()
                raw["forecast"][key] = value
                review_entry(raw)

    def test_subcent_and_fractional_sizes_preserved(self):
        raw = example()
        raw["book"]["orderbook_fp"] = {"yes_dollars": [["0.398", "0.25"]], "no_dollars": [["0.601", "0.25"]]}
        raw["request"].update(quantity="0.25", limit_price="0.399")
        row = review_entry(raw)
        self.assertEqual(row["economics"]["quoted_cost"], "0.09975")

    def test_fractional_order_requires_resolved_capability(self):
        raw = example()
        raw["market"]["quantity_step"] = "1"
        raw["request"]["quantity"] = "0.25"
        with self.assertRaises(KalshiResearchError):
            review_entry(raw)

    def test_book_identity_cannot_be_substituted(self):
        raw = example()
        raw["book"]["ticker"] = "OTHER"
        with self.assertRaises(KalshiResearchError):
            review_entry(raw)

    def test_asymmetric_grid_cannot_create_offgrid_complementary_ask(self):
        raw = example()
        raw["market"]["price_ranges"] = [{"start": "0", "end": "0.5", "step": "0.1"}, {"start": "0.5", "end": "1", "step": "0.25"}]
        raw["book"]["orderbook_fp"] = {"yes_dollars": [["0.1", "10"]], "no_dollars": [["0.75", "10"]]}
        raw["request"]["limit_price"] = "0.5"
        with self.assertRaises(KalshiResearchError):
            review_entry(raw)

    def test_unknown_fee_or_offgrid_or_crossed_book_fail(self):
        mutations = (
            lambda x: x["fees"].update(coefficient="0.025"),
            lambda x: x["request"].update(limit_price="0.4501"),
            lambda x: x["book"]["orderbook_fp"].update(yes_dollars=[["0.7", "10"]]),
        )
        for edit in mutations:
            raw = example()
            edit(raw)
            with self.assertRaises(KalshiResearchError):
                review_entry(raw)

    def test_fee_bound_covers_fragmented_fills(self):
        raw = example()
        row = review_entry(raw)
        actual, carry = Decimal(0), "0"
        for price, count in (("0.40", 400), ("0.42", 600)):
            for _ in range(count):
                fee = fee_for_fill(price=price, quantity="0.01", coefficient="0.07", multiplier="1", balance_precision="0.0001", rounding_accumulator=carry)
                carry = fee["rounding_accumulator"]
                actual += Decimal(fee["net_fee"])
        self.assertLessEqual(actual, Decimal(row["economics"]["conservative_fee_upper_bound"]))


if __name__ == "__main__":
    unittest.main()
