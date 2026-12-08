"""Bounded comparisons of caller-supplied prediction-market window summaries.

This module neither obtains market data nor verifies a source, a fill, a model,
or cohort completeness. The caller must attest that ``expected_days`` was fixed
before inspecting results and that all candidate and baseline windows are
included. Planned days without rows must be explicitly declared through
``confirmed_zero_trade_days``; an outage or missing export must not be declared
as such a day. P&L must already include every applicable cost.

One row is one unique settlement window, even if it contains many trades. P&L
intervals resample paired UTC-day totals, retaining planned zero days. Brier
intervals resample paired daily mean scores on days with predictions; a day
without predictions is not assigned a perfect score. Both equal-day and
window-weighted Brier means are reported and clearly distinguished.

Bootstrap intervals are descriptive research diagnostics. Their day-resampling
assumption does not remove serial dependence, selection bias, model fitting,
or missing-data bias, and does not establish profitability or authorize use.
"""

from collections.abc import Iterable, Mapping
from datetime import date
from decimal import Context, Decimal, DivisionByZero, InvalidOperation, Overflow
from decimal import ROUND_HALF_EVEN, localcontext
import random
import re


MAX_DAYS = 366
MAX_WINDOWS = 100_000
MIN_RESAMPLES = 100
MAX_RESAMPLES = 10_000
MAX_TRADES_PER_WINDOW = 1_000_000_000
MAX_ABS_WINDOW_PNL = Decimal("1000000000000")
MAX_DECIMAL_PLACES = 12
DECIMAL_PRECISION = 80

_REQUIRED = frozenset({"window_id", "day", "candidate_pnl", "baseline_pnl",
                       "candidate_trades", "baseline_trades"})
_PREDICTIONS = frozenset({"candidate_probability", "baseline_probability", "outcome"})
_DECIMAL = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?\Z")
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_ZERO = Decimal("0")
_ONE = Decimal("1")


class KalshiValidationError(ValueError):
    """A supplied comparison cannot be interpreted within the declared scope."""


def _integer(value, label, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise KalshiValidationError(
            f"{label} must be an integer from {minimum} through {maximum}")
    return value


def _number(value, label, *, probability=False):
    # Never accept floats, Decimal objects, whitespace, exponents, or NaN.
    if (type(value) is not str or len(value) > 32 or not _DECIMAL.fullmatch(value)
            or ("." in value and len(value.rsplit(".", 1)[1]) > MAX_DECIMAL_PLACES)):
        raise KalshiValidationError(
            f"{label} must be a plain decimal string with at most {MAX_DECIMAL_PLACES} decimal places")
    result = Decimal(value)
    if probability:
        if not _ZERO <= result <= _ONE:
            raise KalshiValidationError(f"{label} must be between 0 and 1")
    elif abs(result) > MAX_ABS_WINDOW_PNL:
        raise KalshiValidationError(f"{label} exceeds the per-window magnitude bound")
    return result


def _days(expected_days, *, label="expected_days", allow_empty=False):
    if isinstance(expected_days, (str, bytes, Mapping, set, frozenset)):
        raise KalshiValidationError(f"{label} must be an ordered iterable of UTC dates")
    try:
        iterator = iter(expected_days)
    except TypeError as exc:
        raise KalshiValidationError(f"{label} must be an ordered iterable of UTC dates") from exc
    result = []
    for value in iterator:
        if len(result) >= MAX_DAYS:
            raise KalshiValidationError(f"{label} exceeds {MAX_DAYS} days")
        if type(value) is not str or not _DAY.fullmatch(value):
            raise KalshiValidationError("each planned day must be an ISO YYYY-MM-DD UTC date")
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise KalshiValidationError("invalid planned UTC date") from exc
        if parsed.isoformat() != value or (result and value <= result[-1]):
            raise KalshiValidationError(f"{label} must be strictly increasing and unique")
        result.append(value)
    if not result and not allow_empty:
        raise KalshiValidationError(f"{label} must contain at least one date")
    return result


def _text(value):
    if value == 0:
        return "0"
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def _mean(values):
    return sum(values, _ZERO) / len(values)


def _percentile(sorted_values, probability):
    # Linear interpolation at (B - 1) * p; no float arithmetic is used.
    position = (len(sorted_values) - 1) * probability
    index = int(position)
    fraction = position - index
    if index == len(sorted_values) - 1:
        return sorted_values[index]
    return sorted_values[index] + fraction * (sorted_values[index + 1] - sorted_values[index])


def _paired_interval(day_deltas, *, seed, resamples):
    if len(day_deltas) < 2:
        return None
    rng = random.Random(seed)
    count = len(day_deltas)
    # Resample entire paired days. Sorting sums is equivalent to sorting their
    # means because every resample has the same positive denominator.
    sums = []
    for _ in range(resamples):
        sums.append(sum((day_deltas[rng.randrange(count)] for _ in range(count)), _ZERO))
    sums.sort()
    return {
        "lower": _text(_percentile(sums, Decimal("0.025")) / count),
        "upper": _text(_percentile(sums, Decimal("0.975")) / count),
    }


def _status(day_count):
    if day_count < 2:
        return "descriptive_only"
    return "exploratory" if day_count < 20 else "research_only"


def compare_windows(rows: Iterable[Mapping], *, expected_days,
                    confirmed_zero_trade_days=(), seed=20261208, resamples=2000):
    """Compare a fixed, complete cohort without fitting or sourcing anything.

    Required row keys: ``window_id``, ``day`` (UTC YYYY-MM-DD),
    ``candidate_pnl``, ``baseline_pnl`` (signed plain decimal strings), and
    ``candidate_trades``, ``baseline_trades`` (nonnegative integers).
    ``candidate_probability``, ``baseline_probability``, and integer ``outcome``
    (0 or 1) are optional together on a row. Missing prediction rows are counted
    explicitly; both models are always scored on the same available windows.

    Money/probability strings have at most 12 fractional digits. Window P&L is
    bounded at +/- $1 trillion. Inputs are bounded by MAX_WINDOWS, MAX_DAYS,
    and MAX_RESAMPLES. Exact sums and squared errors fit inside the isolated
    80-digit Decimal context; repeating means and percentile interpolations use
    that context's ROUND_HALF_EVEN. Caller Decimal settings cannot alter them.

    Zero-trade P&L must be zero for each side. The caller must aggregate repeated
    trades into their unique window and must not treat missing data as no trade.
    Every planned day without rows must appear in ``confirmed_zero_trade_days``.
    Those declarations must be unique, ordered, planned dates with no rows;
    they attest that both sides had zero trades and zero P&L on those dates.
    No outcome, supplied probability, or P&L is authenticated by this function.
    """
    days = _days(expected_days)
    zero_days = _days(confirmed_zero_trade_days, label="confirmed_zero_trade_days", allow_empty=True)
    zero_day_set = set(zero_days)
    if not zero_day_set <= set(days):
        raise KalshiValidationError("confirmed_zero_trade_days must belong to expected_days")
    seed = _integer(seed, "seed", 0, 2**64 - 1)
    resamples = _integer(resamples, "resamples", MIN_RESAMPLES, MAX_RESAMPLES)
    if isinstance(rows, (str, bytes, Mapping)):
        raise KalshiValidationError("rows must be an iterable of window mappings")
    try:
        iterator = iter(rows)
    except TypeError as exc:
        raise KalshiValidationError("rows must be an iterable of window mappings") from exc

    # An explicit Context also isolates caller traps, rounding, and precision.
    context = Context(prec=DECIMAL_PRECISION, rounding=ROUND_HALF_EVEN,
                      traps=[InvalidOperation, DivisionByZero, Overflow])
    with localcontext(context):
        daily = {day: {
            "day": day, "unique_windows": 0,
            "candidate_trades": 0, "baseline_trades": 0,
            "candidate_pnl": _ZERO, "baseline_pnl": _ZERO,
            "prediction_windows": 0,
            "candidate_brier_sum": _ZERO, "baseline_brier_sum": _ZERO,
        } for day in days}
        seen = set()
        for row in iterator:
            if len(seen) >= MAX_WINDOWS:
                raise KalshiValidationError(f"rows exceeds {MAX_WINDOWS} unique windows")
            if not isinstance(row, Mapping):
                raise KalshiValidationError("each row must be a mapping")
            keys = set(row)
            if not _REQUIRED <= keys or keys - (_REQUIRED | _PREDICTIONS):
                raise KalshiValidationError("row has missing required or unknown fields")
            prediction_keys = keys & _PREDICTIONS
            if prediction_keys and prediction_keys != _PREDICTIONS:
                raise KalshiValidationError("probability pair and outcome are required together")
            window_id = row["window_id"]
            if (type(window_id) is not str or not 1 <= len(window_id) <= 200
                    or window_id != window_id.strip()
                    or any(ord(character) < 32 for character in window_id)):
                raise KalshiValidationError("window_id must be a nonempty bounded identifier")
            if window_id in seen:
                raise KalshiValidationError("duplicate window_id; aggregate trades before comparison")
            day = row["day"]
            if type(day) is not str or day not in daily:
                raise KalshiValidationError("every row day must belong to expected_days")
            if day in zero_day_set:
                raise KalshiValidationError("confirmed_zero_trade_days cannot contain observed days")
            values = {}
            for side in ("candidate", "baseline"):
                pnl = _number(row[f"{side}_pnl"], f"{side}_pnl")
                trades = _integer(row[f"{side}_trades"], f"{side}_trades",
                                  0, MAX_TRADES_PER_WINDOW)
                if trades == 0 and pnl != 0:
                    raise KalshiValidationError("zero-trade P&L must be zero on each side")
                values[f"{side}_pnl"] = pnl
                values[f"{side}_trades"] = trades
            scores = None
            if prediction_keys:
                outcome = _integer(row["outcome"], "outcome", 0, 1)
                scores = {}
                for side in ("candidate", "baseline"):
                    probability = _number(row[f"{side}_probability"],
                                          f"{side}_probability", probability=True)
                    scores[side] = (probability - outcome) ** 2
            seen.add(window_id)
            target = daily[day]
            target["unique_windows"] += 1
            for key, value in values.items():
                target[key] += value
            if scores is not None:
                target["prediction_windows"] += 1
                for side, score in scores.items():
                    target[f"{side}_brier_sum"] += score

        day_rows = list(daily.values())
        uncovered_days = [row["day"] for row in day_rows
                          if row["unique_windows"] == 0 and row["day"] not in zero_day_set]
        if uncovered_days:
            raise KalshiValidationError(
                "uncovered planned days require rows or explicit confirmed_zero_trade_days: "
                + ", ".join(uncovered_days))
        candidate_total = sum((row["candidate_pnl"] for row in day_rows), _ZERO)
        baseline_total = sum((row["baseline_pnl"] for row in day_rows), _ZERO)
        deltas = [row["candidate_pnl"] - row["baseline_pnl"] for row in day_rows]
        observed_days = sum(row["unique_windows"] > 0 for row in day_rows)
        candidate_trades = sum(row["candidate_trades"] for row in day_rows)
        baseline_trades = sum(row["baseline_trades"] for row in day_rows)
        prediction_days = [row for row in day_rows if row["prediction_windows"]]
        brier = None
        if prediction_days:
            prediction_count = sum(row["prediction_windows"] for row in prediction_days)
            candidate_day_scores = [row["candidate_brier_sum"] / row["prediction_windows"]
                                    for row in prediction_days]
            baseline_day_scores = [row["baseline_brier_sum"] / row["prediction_windows"]
                                   for row in prediction_days]
            brier_deltas = [candidate - baseline for candidate, baseline
                            in zip(candidate_day_scores, baseline_day_scores)]
            candidate_window_mean = sum((row["candidate_brier_sum"] for row in prediction_days),
                                        _ZERO) / prediction_count
            baseline_window_mean = sum((row["baseline_brier_sum"] for row in prediction_days),
                                       _ZERO) / prediction_count
            brier = {
                "status": _status(len(prediction_days)),
                "predicted_windows": prediction_count,
                "prediction_days": len(prediction_days),
                "windows_without_predictions": len(seen) - prediction_count,
                "planned_days_without_predictions": len(days) - len(prediction_days),
                "direction": "negative candidate-minus-baseline delta means lower candidate squared error",
                "interval_weighting": "equal weight per UTC day with paired predictions; no missing-day zero scores",
                "window_weighted_means": {
                    "candidate": _text(candidate_window_mean),
                    "baseline": _text(baseline_window_mean),
                    "delta": _text(candidate_window_mean - baseline_window_mean),
                },
                "equal_day_weighted_means": {
                    "candidate": _text(_mean(candidate_day_scores)),
                    "baseline": _text(_mean(baseline_day_scores)),
                    "delta": _text(_mean(brier_deltas)),
                },
                "paired_daily_delta_ci95": _paired_interval(
                    brier_deltas, seed=seed ^ 0x4252494552, resamples=resamples),
                "resamples_used": resamples if len(prediction_days) > 1 else 0,
                "probabilities_fitted_or_authenticated": False,
            }

        exported_days = []
        for row, delta in zip(day_rows, deltas):
            exported_days.append({
                "day": row["day"],
                "has_observed_windows": row["unique_windows"] > 0,
                "unique_windows": row["unique_windows"],
                "candidate_trades": row["candidate_trades"],
                "baseline_trades": row["baseline_trades"],
                "candidate_pnl": _text(row["candidate_pnl"]),
                "baseline_pnl": _text(row["baseline_pnl"]),
                "delta": _text(delta),
                "prediction_windows": row["prediction_windows"],
            })

        return {
            "schema_version": 1,
            "research_only": True,
            "source_authenticated": False,
            "promotion_authorized": False,
            "input_kind": "caller_supplied_window_summaries",
            "status": _status(len(days)),
            "inference_unit": "paired UTC day",
            "cohort_complete_attestation_required": True,
            "cohort_completeness_verified": False,
            "planned_days": len(days),
            "observed_days": observed_days,
            "planned_zero_row_days": len(days) - observed_days,
            "confirmed_zero_trade_days": zero_days,
            "unique_windows": len(seen),
            "observed_trade_count": {"candidate": candidate_trades, "baseline": baseline_trades},
            "candidate_total_pnl": _text(candidate_total),
            "baseline_total_pnl": _text(baseline_total),
            "total_delta": _text(candidate_total - baseline_total),
            "mean_daily_delta": _text(_mean(deltas)),
            "paired_daily_delta_ci95": _paired_interval(deltas, seed=seed, resamples=resamples),
            "interval_method": "paired day bootstrap percentile; linear interpolation at (B-1)*p",
            "interval_level": "0.95",
            "seed": seed,
            "resamples_requested": resamples,
            "resamples_used": resamples if len(days) > 1 else 0,
            "decimal_precision": DECIMAL_PRECISION,
            "daily": exported_days,
            "brier": brier,
            "limitations": [
                "Caller must attest a preplanned complete cohort; explicit zero-day declarations are not authenticated and must not hide export gaps or outages.",
                "P&L, fills, costs, outcomes, and supplied probabilities are not authenticated.",
                "Each window is unique; trade count is not the number of independent observations.",
                "Day resampling assumes exchangeable day clusters and does not account for dependence across days.",
                "Fewer than 20 days is exploratory; one day has no bootstrap interval.",
                "Intervals do not correct threshold fitting, multiple comparisons, selection bias, or missing data.",
                "No profitability conclusion, trading authorization, or promotion follows from this summary.",
            ],
        }
