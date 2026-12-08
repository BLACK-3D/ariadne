"""Offline binary-event entry economics. No account, network, order, or ledger.

All inputs are supplied evidence. A research candidate is a conditional valuation,
never an authenticated quote, confirmed fill, calibrated forecast, or permission.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext
import hashlib
import json
import re


MAX_LEVELS = 512
MAX_AGE_SECONDS = 5
CONTEXT = Context(prec=60)
NUMBER = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,12})?\Z")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
RULE = {
    "id": "kalshi-research-entry-v1", "schema": 1,
    "pricing": "Buy YES against complementary NO bids; buy NO against YES bids; sweep explicit depth within fixed limit.",
    "fees": "Explicit taker schedule; six-decimal trade fees; per-order balance rounding accumulator; direct or non-direct precision.",
    "decision": "Conservative supplied probability minus depth-weighted cost, upper fee bound and explicit execution buffer.",
    "clock": "Explicit offset-aware exchange clocks, never ticker-derived time; event and receipt clocks no later than decision.",
    "authority": "Research-only conditional review; no fill, capital allocation, persistent depth, account state or promotion.",
    "max_age_seconds": MAX_AGE_SECONDS,
}
RULE_SHA256 = hashlib.sha256(json.dumps(RULE, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class KalshiResearchError(ValueError):
    """Malformed or internally inconsistent imported research evidence."""


def _require(condition, message):
    if not condition:
        raise KalshiResearchError(message)


def _fields(value, names, label):
    _require(type(value) is dict and set(value) == set(names), f"Unexpected or missing {label} fields.")


def _number(value, *, maximum=Decimal("1000000000000"), places=12):
    _require(type(value) is str and NUMBER.fullmatch(value) is not None, "Use bounded plain nonnegative decimal strings.")
    result = Decimal(value)
    _require(result <= maximum and max(0, -result.as_tuple().exponent) <= places, "Decimal exceeds its value or precision bound.")
    return result


def _text(value):
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def _identifier(value):
    _require(type(value) is str and IDENTIFIER.fullmatch(value) is not None, "Invalid bounded identifier.")
    return value


def _clock(value):
    _require(type(value) is str and len(value) <= 40 and "T" in value, "Use an explicit offset-aware timestamp.")
    try:
        clock = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise KalshiResearchError("Invalid timestamp.") from None
    _require(clock.tzinfo is not None and clock.utcoffset() is not None, "Timestamp needs a timezone offset.")
    return clock.astimezone(timezone.utc)


def fee_for_fill(*, price, quantity, coefficient, multiplier, balance_precision,
                 rounding_accumulator="0", action="buy"):
    """Official rounding arithmetic for one supplied fill and its order carry.

    This calculates a fee, but does not assert a schedule is applicable or that
    the fill occurred. Maker/taker applicability must be resolved by the caller.
    """
    with localcontext(CONTEXT):
        p = _number(price, maximum=Decimal(1), places=4)
        q = _number(quantity, maximum=Decimal("1000000"), places=2)
        c = _number(coefficient, maximum=Decimal(1))
        m = _number(multiplier, maximum=Decimal(100))
        precision = _number(balance_precision)
        carry = _number(rounding_accumulator)
        _require(0 < p < 1 and q > 0, "Fill price and quantity must be positive and bounded.")
        _require(precision in (Decimal("0.0001"), Decimal("0.01")), "Unsupported account balance precision.")
        _require(action in ("buy", "sell"), "Action must be buy or sell.")
        revenue = p * q * (-1 if action == "buy" else 1)
        model_fee = c * m * q * p * (1 - p)
        trade_fee = model_fee.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)
        aligned = (revenue - trade_fee).quantize(precision, rounding=ROUND_FLOOR)
        rounding_fee = revenue - trade_fee - aligned
        carry += rounding_fee
        rebate = (min(carry, trade_fee + rounding_fee) / precision).to_integral_value(rounding=ROUND_FLOOR) * precision
        net_fee = trade_fee + rounding_fee - rebate
        return {
            "model_fee": _text(model_fee), "trade_fee": _text(trade_fee),
            "rounding_fee": _text(rounding_fee), "rebate": _text(rebate),
            "net_fee": _text(net_fee), "rounding_accumulator": _text(carry - rebate),
            "balance_change": _text(revenue - net_fee),
        }


def _price_grid(raw):
    _require(type(raw) is list and 1 <= len(raw) <= 32, "Supply the market's explicit price ranges.")
    ranges = []
    end = Decimal(0)
    for item in raw:
        _fields(item, ("start", "end", "step"), "price range")
        a, b, step = (_number(item[k], maximum=Decimal(1), places=4) for k in ("start", "end", "step"))
        _require(a == end and a < b and step > 0 and (b - a) % step == 0, "Price ranges must be contiguous exact grids.")
        ranges.append((a, b, step))
        end = b
    _require(end == 1, "Price ranges must cover zero through one dollar.")
    return ranges


def _on_grid(price, ranges):
    return any(a <= price <= b and (price - a) % step == 0 for a, b, step in ranges)


def _bids(raw, ranges):
    _require(type(raw) is list and len(raw) <= MAX_LEVELS, "Orderbook side must be a bounded list.")
    rows = []
    previous = Decimal(0)
    for item in raw:
        _require(type(item) is list and len(item) == 2, "Each price level needs price and quantity.")
        price = _number(item[0], maximum=Decimal(1), places=4)
        quantity = _number(item[1], maximum=Decimal("1000000"), places=2)
        _require(previous < price < 1 and quantity > 0, "Bids must be strictly ascending with positive depth.")
        _require(_on_grid(price, ranges) and _on_grid(1 - price, ranges), "Book or its complementary ask contains an off-grid price.")
        rows.append((price, quantity))
        previous = price
    return rows


def review_entry(bundle):
    """Review one fully specified hold-to-settlement taker entry.

    The interval is a caller-supplied stress range, NOT a confidence interval.
    Event commitment and quote depth are not persisted between independent calls.
    """
    with localcontext(CONTEXT):
        return _review_entry(bundle)


def _review_entry(bundle):
    _fields(bundle, ("schema", "evidence_kind", "market", "book", "forecast", "fees", "request"), "review")
    _require(type(bundle["schema"]) is int and bundle["schema"] == 1, "Unsupported schema.")
    _require(bundle["evidence_kind"] in ("synthetic_fixture", "recorded_market_input"), "Identify the evidence kind.")
    market, book, forecast, fees, request = (bundle[k] for k in ("market", "book", "forecast", "fees", "request"))
    _fields(market, ("ticker", "event_ticker", "open_time", "close_time", "status", "settlement_basis", "rules_id", "price_ranges", "quantity_step"), "market")
    _fields(book, ("ticker", "quote_at", "received_at", "orderbook_fp"), "book")
    _fields(book["orderbook_fp"], ("yes_dollars", "no_dollars"), "fixed-point book")
    _fields(forecast, ("ticker", "close_time", "p_yes", "p_yes_low", "p_yes_high", "as_of", "available_at", "training_cutoff", "model_id", "settlement_basis", "rules_id"), "forecast")
    _fields(fees, ("coefficient", "multiplier", "balance_precision", "known_at", "effective_from", "effective_until", "source"), "fee schedule")
    _fields(request, ("decision_at", "side", "quantity", "limit_price", "max_total_debit", "event_debit_committed", "max_event_debit", "execution_buffer_per_contract", "min_net_edge_per_contract"), "request")
    for value in (market["ticker"], market["event_ticker"], market["rules_id"], forecast["rules_id"], forecast["model_id"]):
        _identifier(value)
    _require(type(market["status"]) is str, "Market status must be supplied.")
    _require(book["ticker"] == market["ticker"], "Book must identify the exact requested market.")
    _require(market["quantity_step"] in ("1", "0.01"), "Declare the resolved market quantity capability as 1 or 0.01.")
    quantity_step = Decimal(market["quantity_step"])
    _require(type(fees["source"]) is str and 1 <= len(fees["source"]) <= 1000, "Record the resolved fee schedule source.")
    _require(market["settlement_basis"] == "cf_benchmarks_60_sample_average", "Unsupported or unknown settlement target.")
    _require(forecast["settlement_basis"] == market["settlement_basis"] and forecast["rules_id"] == market["rules_id"], "Forecast and market settlement rules do not match.")
    opened, closed = _clock(market["open_time"]), _clock(market["close_time"])
    _require(forecast["ticker"] == market["ticker"] and _clock(forecast["close_time"]) == closed, "Forecast must identify this exact market and close time.")
    quote_at, received_at = _clock(book["quote_at"]), _clock(book["received_at"])
    decision = _clock(request["decision_at"])
    as_of, available = _clock(forecast["as_of"]), _clock(forecast["available_at"])
    known, fee_start, fee_end = (_clock(fees[k]) for k in ("known_at", "effective_from", "effective_until"))
    _require(opened < closed and quote_at <= received_at and as_of <= available and fee_start < fee_end, "Inconsistent evidence clocks.")
    if forecast["training_cutoff"] is not None:
        _require(_clock(forecast["training_cutoff"]) <= as_of, "Training cutoff follows the forecast.")
    p, lo, hi = (_number(forecast[k], maximum=Decimal(1)) for k in ("p_yes", "p_yes_low", "p_yes_high"))
    _require(lo <= p <= hi, "Probability stress bounds must contain the point estimate.")
    _require(request["side"] in ("yes", "no"), "Choose an explicit YES or NO side.")
    q = _number(request["quantity"], maximum=Decimal("1000000"), places=2)
    limit = _number(request["limit_price"], maximum=Decimal(1), places=4)
    budget, committed, event_cap = (_number(request[k]) for k in ("max_total_debit", "event_debit_committed", "max_event_debit"))
    buffer = _number(request["execution_buffer_per_contract"], maximum=Decimal(1))
    min_edge = _number(request["min_net_edge_per_contract"], maximum=Decimal(1))
    coefficient = _number(fees["coefficient"], maximum=Decimal(1))
    multiplier = _number(fees["multiplier"], maximum=Decimal(100))
    precision = _number(fees["balance_precision"])
    _require(coefficient in (Decimal(0), Decimal("0.07")), "This entry reviewer supports resolved standard quadratic taker schedules only.")
    _require(precision in (Decimal("0.0001"), Decimal("0.01")), "Unsupported balance precision.")
    _require(q > 0 and 0 < limit < 1 and budget > 0 and event_cap > 0, "Quantity, limit and explicit research budgets must be positive.")
    ranges = _price_grid(market["price_ranges"])
    _require(_on_grid(limit, ranges), "Limit price is off the explicit market grid; it will not be rounded.")
    yes = _bids(book["orderbook_fp"]["yes_dollars"], ranges)
    no = _bids(book["orderbook_fp"]["no_dollars"], ranges)
    _require(q % quantity_step == 0 and all(size % quantity_step == 0 for _, size in yes + no), "Quantity or depth conflicts with declared market quantity capability.")
    _require(not yes or not no or yes[-1][0] + no[-1][0] <= 1, "Crossed complementary orderbook.")
    reasons = []
    if market["status"] != "active" or not opened <= decision < closed:
        reasons.append("market_not_open_at_decision")
    if received_at > decision or quote_at > decision:
        reasons.append("quote_not_available_at_decision")
    elif (decision - quote_at).total_seconds() > MAX_AGE_SECONDS:
        reasons.append("stale_quote")
    if available > decision or as_of > decision:
        reasons.append("forecast_not_available_at_decision")
    elif (decision - as_of).total_seconds() > MAX_AGE_SECONDS:
        reasons.append("stale_forecast")
    if known > decision or not fee_start <= decision < fee_end:
        reasons.append("fee_schedule_not_known_or_effective")
    probability = p if request["side"] == "yes" else 1 - p
    low_probability = lo if request["side"] == "yes" else 1 - hi
    opposing = no if request["side"] == "yes" else yes
    remaining, cost, fee_estimate, carry, fee_upper_trade = q, Decimal(0), Decimal(0), "0", Decimal(0)
    levels = []
    for bid, depth in reversed(opposing):
        price = 1 - bid
        if price > limit or remaining == 0:
            break
        take = min(depth, remaining)
        detail = fee_for_fill(price=_text(price), quantity=_text(take), coefficient=_text(coefficient), multiplier=_text(multiplier), balance_precision=_text(precision), rounding_accumulator=carry)
        carry = detail["rounding_accumulator"]
        fee_estimate += Decimal(detail["net_fee"])
        cost += price * take
        # Split at the resolved market's minimum quantity quantum. Do not
        # assume every market permits fractional orders or fills.
        fragment = fee_for_fill(price=_text(price), quantity=_text(quantity_step), coefficient=_text(coefficient), multiplier=_text(multiplier), balance_precision=_text(precision))
        fragment_fee = Decimal(fragment["net_fee"])
        fee_upper_trade += fragment_fee * take / quantity_step
        remaining -= take
        levels.append({"price": _text(price), "quantity": _text(take), "hypothetical_fee": detail})
    if remaining:
        reasons.append("insufficient_depth_within_limit")
    # Ignore every rebate and split at the minimum declared quantity quantum. This
    # deliberately loose bound also covers fills too small to permit a rebate.
    # Assuming final carry < precision would be wrong when rebates are capped.
    fee_upper = fee_upper_trade
    result = {
        "schema": 1, "rule_sha256": RULE_SHA256, "evidence_kind": bundle["evidence_kind"],
        "ticker": market["ticker"], "event_ticker": market["event_ticker"],
        "side": request["side"], "decision_at": request["decision_at"],
        "model_id": forecast["model_id"], "requested_quantity": _text(q),
        "unpriced_quantity": _text(remaining), "hypothetical_price_levels": levels,
        "probability": _text(probability), "stress_probability": _text(low_probability),
        "probability_interval_kind": "caller_supplied_scenarios_not_statistical_confidence",
        "economics": None, "research_only": True, "source_authenticated": False,
        "execution_confirmed": False, "portfolio_controls_checked": False,
        "promotion_authorized": False, "forecast_empirically_validated": False,
        "scope": "Single conditional entry; no persistent depth, funds, or event-exposure ledger.",
    }
    if remaining == 0:
        reserve = cost + fee_upper + buffer * q
        expected = probability * q - cost - fee_estimate - buffer * q
        stressed = low_probability * q - reserve
        if reserve > budget:
            reasons.append("entry_debit_cap_exceeded")
        if committed + reserve > event_cap:
            reasons.append("event_debit_cap_exceeded")
        if stressed <= 0 or stressed / q < min_edge:
            reasons.append("insufficient_after_cost_stress_edge")
        result["economics"] = {
            "quoted_cost": _text(cost), "depth_weighted_price": _text(cost / q),
            "fee_estimate_one_fill_per_level": _text(fee_estimate),
            "conservative_fee_upper_bound": _text(fee_upper),
            "execution_buffer": _text(buffer * q), "reserved_total_debit": _text(reserve),
            "point_expected_profit": _text(expected), "stress_expected_profit": _text(stressed),
            "stress_edge_per_contract": _text(stressed / q),
            "cost_break_even_probability": _text(reserve / q),
            "quoted_cost_return_at_stress_probability": _text(stressed / reserve),
            "fees_basis": "Hypothetical taker fills; explicit effective schedule and account precision; worst fragmentation bound for admission.",
        }
    result.update(status="rejected" if reasons else "research_candidate", reason_codes=reasons)
    return result
