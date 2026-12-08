"""Conditional probability for a specified 60-print binary settlement model.

Original, standard-library research arithmetic. This module does not fetch
prints, authenticate an oracle, fit volatility, quote a market, or trade.
The caller must first establish that the actual contract uses these sampling,
rounding and comparison rules. A model probability is not a calibrated edge.
"""
from decimal import Context, Decimal, ROUND_FLOOR, localcontext
import math
import re


_NUMBER = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,12})?\Z")
_SAMPLES = 60
_CONTEXT = Context(prec=80)
_ZERO = Decimal(0)
_CENT = Decimal("0.01")
_HALF_CENT = Decimal("0.005")


class SettlementProbabilityError(ValueError):
    """The supplied observations cannot describe the specified model state."""


def _number(value, name):
    # The format itself bounds magnitude and precision before Decimal parses it.
    if type(value) is not str or not _NUMBER.fullmatch(value):
        raise SettlementProbabilityError(
            name + " must be a nonnegative plain decimal string with at most "
            "12 integer and 12 fractional digits; no floats, signs or exponents."
        )
    return Decimal(value)


def _plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def settlement_probability(*, current_price, strike,
                           sigma_dollars_per_sqrt_second, seconds_to_close,
                           known_samples, comparison="greater_or_equal"):
    """Return a research YES probability conditional on exact supplied prints.

    Sample times, relative to the decision, are H-59, ..., H seconds where H is
    ``seconds_to_close``. Times <= 0 are already known, including the decision
    print at time zero. Supply that complete chronological prefix. When it is
    nonempty and incomplete, its last print must equal ``current_price``: the
    current price and settlement prints must refer to the same index.

    Future prices follow P(t) = current_price + sigma * W(t), with zero drift
    and constant supplied sigma. Brownian *price levels* are correlated. For
    every independent future increment of duration dt, its coefficient in the
    final sum is the number of future prints still to come. Hence variance of
    the final average is sigma**2 * sum(dt * remaining**2) / 60**2.

    Settlement is assumed to round the average to the nearest cent before
    comparing with a cent-aligned strike. With nonzero variance, half-cent
    boundaries have probability zero; the effective threshold is strike-.005
    for >= and strike+.005 for >. At zero variance an exact half-cent tie is
    unknown because no tie-breaking policy has been verified.

    All amounts use bounded plain decimal strings. H is an integer 0..3600,
    never a boolean. This function does not mutate its inputs or consult a
    clock. Decimal operations use an isolated context; only the normal CDF
    approximation uses floating point. No fit or empirical validation occurs.
    """
    if type(seconds_to_close) is not int or not 0 <= seconds_to_close <= 3600:
        raise SettlementProbabilityError("seconds_to_close must be an integer from 0 through 3600.")
    if type(comparison) is not str or comparison not in ("greater_or_equal", "greater"):
        raise SettlementProbabilityError("comparison must be greater_or_equal or greater.")
    expected_known = max(0, _SAMPLES - seconds_to_close)
    if type(known_samples) is not list or len(known_samples) != expected_known:
        raise SettlementProbabilityError(
            "Supply exactly " + str(expected_known) + " known chronological settlement prints; "
            "missing or extra prints cannot be imputed."
        )

    # Construct a fresh Context so hostile ambient traps, precision, rounding,
    # exponent limits and flags cannot silently alter the calculation.
    with localcontext(_CONTEXT):
        current = _number(current_price, "current_price")
        boundary = _number(strike, "strike")
        sigma = _number(sigma_dollars_per_sqrt_second, "sigma_dollars_per_sqrt_second")
        known = [_number(value, "known_samples[" + str(index) + "]")
                 for index, value in enumerate(known_samples)]
        if boundary * 100 != (boundary * 100).to_integral_value():
            raise SettlementProbabilityError("strike must be an exact multiple of one cent.")
        if 0 < expected_known < _SAMPLES and known[-1] != current:
            raise SettlementProbabilityError(
                "The last known time-zero settlement print must equal current_price for the same index."
            )

        times = [seconds_to_close - 59 + index for index in range(_SAMPLES)
                 if seconds_to_close - 59 + index > 0]
        future_count = len(times)
        total_mean = sum(known, _ZERO) + future_count * current
        mean = total_mean / _SAMPLES
        covariance_weight = 0
        previous = 0
        for index, timestamp in enumerate(times):
            remaining = future_count - index
            covariance_weight += (timestamp - previous) * remaining * remaining
            previous = timestamp
        variance = sigma * sigma * covariance_weight / (_SAMPLES * _SAMPLES)
        sd = variance.sqrt()
        threshold = boundary - _HALF_CENT if comparison == "greater_or_equal" else boundary + _HALF_CENT

        result = {
            "schema": 1,
            "model": "zero_drift_arithmetic_brownian_60_print_average_v1",
            "status": "model_estimate" if variance else "deterministic",
            "comparison": comparison,
            "probability_yes": None,
            "mean_final_average": _plain(mean),
            "standard_deviation_final_average": _plain(sd),
            "variance_final_average": _plain(variance),
            "known_samples_count": expected_known,
            "future_samples_count": future_count,
            "future_sample_times_seconds": times,
            "brownian_covariance_weight_seconds": covariance_weight,
            "rounding_threshold": _plain(threshold),
            "deterministic_rounded_average": None,
            "reason_codes": [],
            "research_only": True,
            "empirically_calibrated": False,
            "settlement_rules_verified": False,
            "execution_enabled": False,
            "assumptions": [
                "Exactly 60 equally weighted samples at close-59 through close, one per second.",
                "The supplied known prefix is complete, chronological, and from the same index as current_price.",
                "Future same-index levels follow arithmetic Brownian motion with zero drift and constant supplied sigma.",
                "Future price levels share Brownian covariance; they are not independent observations.",
                "The final average is rounded to the nearest cent before the selected comparison.",
                "The exact half-cent tie-breaking rule is unverified and deterministic ties are refused.",
                "No jumps, index divergence, stale samples, volatility estimation error or price floor are modeled.",
                "The normal-CDF float approximation can round extreme tail probabilities to zero or one.",
                "A supplied model and observations do not establish empirical calibration, contract rules, or profitability.",
            ],
        }
        if variance:
            # erfc is more accurate in the tails than subtracting a normal CDF
            # from one. Inputs are bounded; this standardized ratio is finite.
            z = float((threshold - mean) / sd)
            result["probability_yes"] = 0.5 * math.erfc(z / math.sqrt(2.0))
            return result

        # Work from the exact sum instead of a rounded/repeating decimal mean
        # when identifying a half-cent tie. mean*100 = total_mean*100 / 60.
        cents_numerator = total_mean * 100
        remainder = cents_numerator % _SAMPLES
        if remainder == Decimal(_SAMPLES) / 2:
            result["status"] = "unknown_rounding_tie"
            result["reason_codes"] = ["unverified_exact_half_cent_rounding"]
            return result
        integral_cents = (cents_numerator / _SAMPLES).to_integral_value(rounding=ROUND_FLOOR)
        if remainder > Decimal(_SAMPLES) / 2:
            integral_cents += 1
        rounded = integral_cents * _CENT
        hit = rounded >= boundary if comparison == "greater_or_equal" else rounded > boundary
        result["probability_yes"] = 1.0 if hit else 0.0
        result["deterministic_rounded_average"] = format(rounded, ".2f")
        return result
