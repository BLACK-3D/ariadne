"""Synthetic arithmetic/cohort tests; no investment-return evidence."""

from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal, Inexact, ROUND_UP, localcontext
import unittest
from unittest.mock import patch

from ariadne import kalshi_validation as review


def days(count):
    return [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(count)]


def row(window="w0", day="2026-01-01", *, candidate="1", baseline="0",
        candidate_trades=1, baseline_trades=0, predictions=None):
    result = {"window_id": window, "day": day,
              "candidate_pnl": candidate, "baseline_pnl": baseline,
              "candidate_trades": candidate_trades, "baseline_trades": baseline_trades}
    if predictions is not None:
        result.update(candidate_probability=predictions[0],
                      baseline_probability=predictions[1], outcome=predictions[2])
    return result


def compare(rows, planned=None, **kwargs):
    return review.compare_windows(rows, expected_days=planned or days(2), resamples=300, **kwargs)


class KalshiValidationTests(unittest.TestCase):
    def test_trade_count_does_not_inflate_window_or_day_sample_units(self):
        rows = [row("a", days(2)[0]), row("b", days(2)[1], candidate="-2")]
        first = compare(rows)
        repeated = deepcopy(rows)
        repeated[0]["candidate_trades"] = 34
        second = compare(repeated)
        self.assertEqual(first["unique_windows"], 2)
        self.assertEqual(second["unique_windows"], 2)
        self.assertEqual(first["planned_days"], second["planned_days"])
        self.assertEqual(first["paired_daily_delta_ci95"], second["paired_daily_delta_ci95"])
        self.assertEqual(first["observed_trade_count"]["candidate"], 2)
        self.assertEqual(second["observed_trade_count"]["candidate"], 35)

    def test_duplicate_window_rejected_even_on_a_different_day(self):
        with self.assertRaisesRegex(review.KalshiValidationError, "duplicate"):
            compare([row("a", days(2)[0]), row("a", days(2)[1])])

    def test_preplanned_zero_days_remain_in_pnl_denominator_and_interval(self):
        result = compare([row(candidate="8")], days(4), confirmed_zero_trade_days=days(4)[1:])
        self.assertEqual(result["planned_days"], 4)
        self.assertEqual(result["observed_days"], 1)
        self.assertEqual(result["planned_zero_row_days"], 3)
        self.assertEqual(result["mean_daily_delta"], "2")
        self.assertEqual(result["daily"][1]["candidate_pnl"], "0")
        self.assertFalse(result["daily"][1]["has_observed_windows"])
        self.assertEqual(result["paired_daily_delta_ci95"]["lower"], "0")
        self.assertTrue(result["cohort_complete_attestation_required"])
        self.assertFalse(result["cohort_completeness_verified"])
        self.assertEqual(result["confirmed_zero_trade_days"], days(4)[1:])

    def test_missing_planned_days_require_explicit_zero_trade_declarations(self):
        with self.assertRaisesRegex(review.KalshiValidationError, "uncovered planned days"):
            compare([row()], days(3))
        with self.assertRaisesRegex(review.KalshiValidationError, "uncovered planned days"):
            compare([row()], days(3), confirmed_zero_trade_days=[days(3)[1]])
        with self.assertRaisesRegex(review.KalshiValidationError, "uncovered planned days"):
            compare([], days(2))

    def test_zero_trade_declarations_are_unique_ordered_unobserved_planned_dates(self):
        invalid = (["2026-01-01"], ["2026-01-04"],
                   ["2026-01-02", "2026-01-02"], ["2026-01-03", "2026-01-02"],
                   ["2026-02-30"], "2026-01-02", {"2026-01-02"}, [True])
        for zero_days in invalid:
            with self.subTest(zero_days=zero_days):
                with self.assertRaises(review.KalshiValidationError):
                    compare([row()], days(3), confirmed_zero_trade_days=zero_days)
        with self.assertRaisesRegex(review.KalshiValidationError, "observed days"):
            compare([row(candidate="0", candidate_trades=0)], days(1),
                    confirmed_zero_trade_days=days(1))

    def test_paired_day_differences_cancel_shared_large_day_variation(self):
        planned = days(20)
        rows = []
        for index, day in enumerate(planned):
            common = (index - 10) * 10000
            rows.append(row(str(index), day, candidate=str(common + 2),
                            baseline=str(common), baseline_trades=1))
        result = compare(rows, planned)
        self.assertEqual(result["mean_daily_delta"], "2")
        self.assertEqual(result["total_delta"], "40")
        self.assertEqual(result["paired_daily_delta_ci95"], {"lower": "2", "upper": "2"})
        self.assertEqual(result["status"], "research_only")

    def test_seeded_percentiles_are_deterministic_and_inputs_unmodified(self):
        planned = days(6)
        rows = [row(str(i), day, candidate=str(i * i - 3)) for i, day in enumerate(planned)]
        before = deepcopy(rows)
        first = compare(rows, planned, seed=19)
        self.assertEqual(first, compare(iter(rows), iter(planned), seed=19))
        self.assertEqual(first, compare(list(reversed(rows)), planned, seed=19))
        self.assertEqual(rows, before)

    def test_percentile_linear_interpolation_is_exact(self):
        self.assertEqual(review._percentile([Decimal("0"), Decimal("10")], Decimal("0.025")),
                         Decimal("0.250"))

    def test_single_day_is_descriptive_without_an_interval(self):
        result = compare([row(predictions=("0.8", "0.5", 1))], days(1))
        self.assertEqual(result["status"], "descriptive_only")
        self.assertIsNone(result["paired_daily_delta_ci95"])
        self.assertEqual(result["resamples_used"], 0)
        self.assertEqual(result["brier"]["status"], "descriptive_only")
        self.assertIsNone(result["brier"]["paired_daily_delta_ci95"])

    def test_two_to_nineteen_days_are_exploratory(self):
        for count in (2, 19):
            result = compare([], days(count), confirmed_zero_trade_days=days(count))
            self.assertEqual(result["status"], "exploratory")
            self.assertEqual(result["unique_windows"], 0)
            self.assertEqual(result["total_delta"], "0")
            self.assertEqual(result["paired_daily_delta_ci95"], {"lower": "0", "upper": "0"})

    def test_brier_means_and_ci_use_declared_weighting(self):
        rows = [row("a", candidate="0", candidate_trades=0, predictions=("0", "0.5", 0)),
                row("b", candidate="0", candidate_trades=0, predictions=("0", "0.5", 0)),
                row("c", days(3)[1], candidate="0", candidate_trades=0,
                    predictions=("1", "0.5", 0))]
        result = compare(rows, days(3), confirmed_zero_trade_days=[days(3)[2]])["brier"]
        self.assertEqual(result["predicted_windows"], 3)
        self.assertEqual(result["prediction_days"], 2)
        self.assertEqual(result["planned_days_without_predictions"], 1)
        self.assertEqual(result["equal_day_weighted_means"],
                         {"candidate": "0.5", "baseline": "0.25", "delta": "0.25"})
        self.assertLess(Decimal(result["window_weighted_means"]["candidate"]), Decimal("0.34"))
        self.assertGreater(Decimal(result["window_weighted_means"]["candidate"]), Decimal("0.33"))
        self.assertEqual(result["paired_daily_delta_ci95"], {"lower": "-0.25", "upper": "0.75"})
        self.assertIn("equal weight per UTC day", result["interval_weighting"])

    def test_brier_scores_candidate_and_baseline_on_identical_windows(self):
        rows = [row("a", predictions=("0.9", "0.5", 1)),
                row("b", days(3)[1], predictions=("0.1", "0.5", 0)),
                row("c", days(3)[2])]
        result = compare(rows, days(3))["brier"]
        self.assertEqual(result["windows_without_predictions"], 1)
        self.assertEqual(result["equal_day_weighted_means"]["delta"], "-0.24")
        self.assertEqual(result["paired_daily_delta_ci95"], {"lower": "-0.24", "upper": "-0.24"})
        self.assertFalse(result["probabilities_fitted_or_authenticated"])

    def test_invalid_money_types_and_notation_rejected(self):
        for value in (True, 1, 0.1, Decimal("1"), "NaN", "Infinity", "1e3", " 1", "1 ",
                      "", ".5", "1.", "0.0000000000001", "1000000000001"):
            with self.subTest(value=value):
                with self.assertRaises(review.KalshiValidationError):
                    compare([row(candidate=value)])

    def test_missing_side_unknown_fields_and_partial_predictions_rejected(self):
        variants = []
        value = row(); del value["baseline_pnl"]; variants.append(value)
        value = row(); value["unverified_extra"] = "1"; variants.append(value)
        value = row(); value["candidate_probability"] = "0.5"; variants.append(value)
        value = row(predictions=("0.6", "0.5", 1)); del value["baseline_probability"]; variants.append(value)
        for value in variants:
            with self.assertRaises(review.KalshiValidationError):
                compare([value])

    def test_zero_trade_nonzero_pnl_rejected_for_each_side(self):
        for value in (row(candidate_trades=0), row(baseline="1"),
                      row(candidate="-1", candidate_trades=0)):
            with self.assertRaisesRegex(review.KalshiValidationError, "zero-trade"):
                compare([value])
        result = compare([row(candidate="-0.000", candidate_trades=0)], days(1))
        self.assertEqual(result["candidate_total_pnl"], "0")

    def test_trade_counts_and_outcomes_are_strict_integers(self):
        for value in (-1, True, "1", 1.0, review.MAX_TRADES_PER_WINDOW + 1):
            with self.subTest(value=value):
                with self.assertRaises(review.KalshiValidationError):
                    compare([row(candidate_trades=value)])
        for value in (-1, True, "1", 1.0, 2):
            with self.assertRaises(review.KalshiValidationError):
                compare([row(predictions=("0.5", "0.5", value))])

    def test_probabilities_are_bounded_plain_decimal_strings(self):
        for value in ("-0.1", "1.01", "NaN", 0.5, True):
            with self.assertRaises(review.KalshiValidationError):
                compare([row(predictions=(value, "0.5", 1))])

    def test_days_are_valid_ordered_unique_and_cover_rows(self):
        for planned in ([], ["2026-02-30"], ["2026-1-01"], ["2026-01-01", "2026-01-01"],
                        ["2026-01-02", "2026-01-01"], "2026-01-01", [True]):
            with self.assertRaises(review.KalshiValidationError):
                review.compare_windows([], expected_days=planned)
        with self.assertRaises(review.KalshiValidationError):
            compare([row(day="2025-12-31")])

    def test_identifier_and_container_validation(self):
        for window in ("", " a", "a\n", "x" * 201, 1, True):
            with self.assertRaises(review.KalshiValidationError):
                compare([row(window=window)])
        for rows in ("rows", {}, None, [1]):
            with self.assertRaises(review.KalshiValidationError):
                compare(rows)

    def test_limits_bound_lazy_inputs_and_bootstrap_work(self):
        with patch.object(review, "MAX_WINDOWS", 2):
            with self.assertRaises(review.KalshiValidationError):
                compare((row(str(i)) for i in range(3)))
        with self.assertRaises(review.KalshiValidationError):
            compare([], days(review.MAX_DAYS + 1))
        for count in (99, review.MAX_RESAMPLES + 1, True, 100.0):
            with self.assertRaises(review.KalshiValidationError):
                review.compare_windows([], expected_days=days(2), resamples=count)
        for seed in (-1, 2**64, True, 1.0):
            with self.assertRaises(review.KalshiValidationError):
                compare([], seed=seed)

    def test_exact_sums_and_independence_from_callers_decimal_context(self):
        rows = [row("a", candidate="1000000000000"),
                row("b", candidate="-999999999999.999999999999"),
                row("c", days(3)[1], candidate="0.000000000002",
                    predictions=("0.333333333333", "0.5", 1))]
        baseline = compare(rows, days(3), confirmed_zero_trade_days=[days(3)[2]])
        with localcontext() as context:
            context.prec = 4
            context.rounding = ROUND_UP
            context.traps[Inexact] = True
            hostile = compare(rows, days(3), confirmed_zero_trade_days=[days(3)[2]])
        self.assertEqual(baseline, hostile)
        self.assertEqual(baseline["candidate_total_pnl"], "0.000000000003")
        self.assertEqual(baseline["mean_daily_delta"], "0.000000000001")

    def test_research_flags_never_imply_source_authentication_or_promotion(self):
        result = compare([row(candidate="999999999999")], days(20),
                         confirmed_zero_trade_days=days(20)[1:])
        self.assertTrue(result["research_only"])
        self.assertFalse(result["source_authenticated"])
        self.assertFalse(result["promotion_authorized"])
        self.assertNotIn("profitable", result)
        self.assertNotIn("winner", result)


if __name__ == "__main__":
    unittest.main()
