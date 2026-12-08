"""Exact synthetic settlement arithmetic; no acquired prices or live claims."""
from copy import deepcopy
from decimal import Context, Decimal, Inexact, Rounded, ROUND_DOWN, localcontext
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ariadne.kalshi_probability import SettlementProbabilityError, settlement_probability


def estimate(**changes):
    parameters = {
        "current_price": "100", "strike": "100",
        "sigma_dollars_per_sqrt_second": "1", "seconds_to_close": 60,
        "known_samples": [],
    }
    parameters.update(changes)
    return settlement_probability(**parameters)


class SettlementProbabilityTests(unittest.TestCase):
    def test_covariance_matches_independent_pairwise_minimum_reference(self):
        # This O(n^2) reference uses Cov(W(s), W(t))=min(s,t), independently
        # of the production implementation's O(n) increment-weight method.
        for horizon in (0, 1, 2, 17, 59, 60, 61, 120, 900, 3600):
            with self.subTest(horizon=horizon), localcontext(Context(prec=80)):
                known_count = max(0, 60 - horizon)
                result = estimate(seconds_to_close=horizon, known_samples=["100"] * known_count,
                                  sigma_dollars_per_sqrt_second="2.345")
                times = [horizon - offset for offset in range(59, -1, -1) if horizon - offset > 0]
                matrix_total = sum(min(left, right) for left in times for right in times)
                reference = Decimal("2.345") ** 2 * matrix_total / Decimal(3600)
                self.assertEqual(result["future_sample_times_seconds"], times)
                self.assertEqual(result["brownian_covariance_weight_seconds"], matrix_total)
                self.assertEqual(Decimal(result["variance_final_average"]), reference)
                self.assertEqual(Decimal(result["standard_deviation_final_average"]), reference.sqrt())

    def test_correlated_levels_are_not_independent_print_noise(self):
        result = estimate()
        correct = 60 * 61 * 121 // 6
        incorrect_independent = sum(range(1, 61))
        self.assertEqual(result["brownian_covariance_weight_seconds"], correct)
        self.assertGreater(correct, 40 * incorrect_independent)

    def test_sampling_interval_before_window_is_included(self):
        near = estimate()
        far = estimate(seconds_to_close=3600)
        self.assertEqual(far["future_sample_times_seconds"][0], 3541)
        self.assertEqual(far["brownian_covariance_weight_seconds"] - near["brownian_covariance_weight_seconds"],
                         3540 * 60 * 60)

    def test_known_prefix_changes_average_and_leaves_only_last_increment_random(self):
        known = ["101"] * 58 + ["100"]
        with localcontext(Context(prec=80)):
            result = estimate(seconds_to_close=1, known_samples=known, strike="101")
            mean = (Decimal(101) * 58 + Decimal(100) * 2) / 60
            self.assertEqual(Decimal(result["mean_final_average"]), mean)
            self.assertEqual(Decimal(result["variance_final_average"]), Decimal(1) / 3600)
            self.assertEqual(result["known_samples_count"], 59)
            self.assertEqual(result["future_samples_count"], 1)
            expected = 0.5 * math.erfc(float((Decimal("100.995") - mean) * 60) / math.sqrt(2))
            self.assertAlmostEqual(result["probability_yes"], expected, places=14)

    def test_decision_time_print_is_known_at_59_seconds(self):
        result = estimate(seconds_to_close=59, known_samples=["100"])
        self.assertEqual(result["known_samples_count"], 1)
        self.assertEqual(result["future_sample_times_seconds"], list(range(1, 60)))
        self.assertEqual(result["brownian_covariance_weight_seconds"], 59 * 60 * 119 // 6)

    def test_missing_or_extra_prefix_never_imputed(self):
        for horizon, known in ((60, ["100"]), (59, []), (59, ["100", "100"]),
                               (1, ["100"] * 58), (0, ["100"] * 59), (0, ["100"] * 61)):
            with self.subTest(horizon=horizon, count=len(known)):
                with self.assertRaises(SettlementProbabilityError):
                    estimate(seconds_to_close=horizon, known_samples=known)

    def test_current_price_must_equal_same_index_time_zero_print(self):
        for horizon in (1, 30, 59):
            known = ["100"] * max(0, 60 - horizon)
            with self.subTest(horizon=horizon), self.assertRaises(SettlementProbabilityError):
                estimate(seconds_to_close=horizon, known_samples=known, current_price="100.0001")
        result = estimate(seconds_to_close=59, known_samples=["100.00"], current_price="100.0000")
        self.assertEqual(result["status"], "model_estimate")

    def test_all_known_ignores_current_and_sigma_numerically(self):
        first = estimate(seconds_to_close=0, known_samples=["101"] * 60,
                         current_price="1", sigma_dollars_per_sqrt_second="0")
        second = estimate(seconds_to_close=0, known_samples=["101"] * 60,
                          current_price="999999999999", sigma_dollars_per_sqrt_second="999999999999")
        self.assertEqual(first, second)
        self.assertEqual(first["probability_yes"], 1.0)
        self.assertEqual(first["standard_deviation_final_average"], "0")
        self.assertEqual(first["future_sample_times_seconds"], [])

    def test_all_known_still_validates_unused_arguments(self):
        for key, value in (("current_price", float("nan")), ("sigma_dollars_per_sqrt_second", "-1")):
            with self.subTest(key=key), self.assertRaises(SettlementProbabilityError):
                estimate(seconds_to_close=0, known_samples=["100"] * 60, **{key: value})

    def test_zero_sigma_rounds_before_comparison(self):
        cases = [
            ("100.004", "100", "greater_or_equal", 1.0, "100.00"),
            ("100.004", "100", "greater", 0.0, "100.00"),
            ("100.006", "100", "greater", 1.0, "100.01"),
            ("99.994", "100", "greater_or_equal", 0.0, "99.99"),
            ("99.996", "100", "greater_or_equal", 1.0, "100.00"),
        ]
        for current, strike, comparison, probability, rounded in cases:
            with self.subTest(current=current, comparison=comparison):
                result = estimate(current_price=current, strike=strike, comparison=comparison,
                                  sigma_dollars_per_sqrt_second="0")
                self.assertEqual(result["status"], "deterministic")
                self.assertEqual(result["probability_yes"], probability)
                self.assertEqual(result["deterministic_rounded_average"], rounded)

    def test_exact_deterministic_half_cent_refuses_both_comparisons(self):
        for comparison in ("greater_or_equal", "greater"):
            for horizon, samples, current, sigma in (
                (60, [], "100.005", "0"),
                (0, ["100"] * 59 + ["100.3"], "999", "99"),
                (1, ["100.005"] * 59, "100.005", "0"),
            ):
                with self.subTest(comparison=comparison, horizon=horizon):
                    result = estimate(seconds_to_close=horizon, known_samples=samples,
                                      current_price=current, sigma_dollars_per_sqrt_second=sigma,
                                      comparison=comparison)
                    self.assertEqual(result["status"], "unknown_rounding_tie")
                    self.assertIsNone(result["probability_yes"])
                    self.assertIsNone(result["deterministic_rounded_average"])
                    self.assertEqual(result["reason_codes"], ["unverified_exact_half_cent_rounding"])

    def test_values_on_each_side_of_half_cent_are_not_refused(self):
        for value, expected in (("100.004999999999", 0.0), ("100.005000000001", 1.0)):
            result = estimate(current_price=value, sigma_dollars_per_sqrt_second="0", comparison="greater")
            self.assertEqual(result["status"], "deterministic")
            self.assertEqual(result["probability_yes"], expected)

    def test_nonzero_variance_uses_comparison_specific_rounding_threshold(self):
        ge = estimate(current_price="99.995")
        gt = estimate(current_price="100.005", comparison="greater")
        self.assertEqual(ge["rounding_threshold"], "99.995")
        self.assertEqual(gt["rounding_threshold"], "100.005")
        self.assertEqual(ge["probability_yes"], 0.5)
        self.assertEqual(gt["probability_yes"], 0.5)
        self.assertEqual(ge["status"], "model_estimate")
        self.assertIsNone(ge["deterministic_rounded_average"])

    def test_complement_symmetry_around_rounded_boundary(self):
        lower = estimate(current_price="99.245")
        upper = estimate(current_price="100.745")
        self.assertAlmostEqual(lower["probability_yes"] + upper["probability_yes"], 1.0, places=15)

    def test_normal_probability_matches_independent_erf_reference(self):
        with localcontext(Context(prec=80)):
            result = estimate(current_price="102.5", sigma_dollars_per_sqrt_second="0.7")
            covariance = Decimal(sum(min(i, j) for i in range(1, 61) for j in range(1, 61)))
            sd = (Decimal("0.7") ** 2 * covariance / 3600).sqrt()
            z = float((Decimal("102.5") - Decimal("99.995")) / sd)
            self.assertAlmostEqual(result["probability_yes"], (1 + math.erf(z / math.sqrt(2))) / 2, places=15)

    def test_tiny_nonzero_sigma_stays_model_estimate_with_finite_probability(self):
        for current in ("0", "999999999999.999999999999"):
            result = estimate(current_price=current, sigma_dollars_per_sqrt_second="0.000000000001")
            self.assertEqual(result["status"], "model_estimate")
            self.assertTrue(math.isfinite(result["probability_yes"]))
            self.assertLessEqual(0.0, result["probability_yes"])
            self.assertLessEqual(result["probability_yes"], 1.0)

    def test_strike_must_be_cent_aligned_but_trailing_zeroes_are_valid(self):
        for strike in ("100.001", "0.000000000001"):
            with self.subTest(strike=strike), self.assertRaises(SettlementProbabilityError):
                estimate(strike=strike)
        self.assertEqual(estimate(strike="100.000000000000"), estimate(strike="100"))

    def test_strict_bounded_plain_decimal_inputs(self):
        invalid = [None, True, 1, 1.0, Decimal("1"), "", "NaN", "Infinity", "1e2", "+1", "-0",
                   "-1", " 1", "1 ", "01", ".5", "1.", "1000000000000", "0.0000000000001"]
        for name in ("current_price", "strike", "sigma_dollars_per_sqrt_second"):
            for value in invalid:
                with self.subTest(name=name, value=repr(value)), self.assertRaises(SettlementProbabilityError):
                    estimate(**{name: value})
        for value in invalid:
            with self.subTest(sample=repr(value)), self.assertRaises(SettlementProbabilityError):
                estimate(seconds_to_close=59, known_samples=[value])

    def test_horizon_list_and_comparison_contracts(self):
        for horizon in (True, False, -1, 3601, 60.0, "60", None):
            with self.subTest(horizon=horizon), self.assertRaises(SettlementProbabilityError):
                estimate(seconds_to_close=horizon)
        for samples in (None, (), {}, "", True):
            with self.subTest(samples=samples), self.assertRaises(SettlementProbabilityError):
                estimate(known_samples=samples)
        for comparison in ("ge", ">=", "less", True, None):
            with self.subTest(comparison=comparison), self.assertRaises(SettlementProbabilityError):
                estimate(comparison=comparison)

    def test_hostile_ambient_decimal_context_does_not_change_result(self):
        normal = estimate(current_price="100.123456", sigma_dollars_per_sqrt_second="0.345678")
        deterministic = estimate(current_price="100.005000000001", sigma_dollars_per_sqrt_second="0")
        with localcontext() as hostile:
            hostile.prec = 2
            hostile.rounding = ROUND_DOWN
            hostile.Emax = 2
            hostile.Emin = -2
            hostile.traps[Inexact] = True
            hostile.traps[Rounded] = True
            self.assertEqual(estimate(current_price="100.123456", sigma_dollars_per_sqrt_second="0.345678"), normal)
            self.assertEqual(estimate(current_price="100.005000000001", sigma_dollars_per_sqrt_second="0"), deterministic)

    def test_inputs_immutable_and_research_limits_explicit(self):
        known = ["100"] * 30
        saved = deepcopy(known)
        result = estimate(seconds_to_close=30, known_samples=known)
        self.assertEqual(known, saved)
        self.assertTrue(result["research_only"])
        for field in ("empirically_calibrated", "settlement_rules_verified", "execution_enabled"):
            self.assertFalse(result[field])
        self.assertGreaterEqual(len(result["assumptions"]), 6)


if __name__ == "__main__":
    unittest.main()
