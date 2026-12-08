"""Conditional net-value review layered after existing options book admission.

The scenario probabilities and future executable bids are supplied assumptions,
not fitted forecasts or historical fills. This module creates no paper position.
"""
from decimal import Context, Decimal, localcontext
import re


class OptionsValueError(ValueError):
    """Invalid conditional payoff assumptions or buy proposal."""


def _number(value):
    if type(value) is not str or not re.fullmatch(r"(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,12})?", value):
        raise OptionsValueError("Use bounded plain nonnegative decimal strings.")
    return Decimal(value)


def _text(value):
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def review_buy_value(proposal, scenarios, *, entry_fee_per_contract,
                     exit_fee_per_contract, uncertainty_haircut_dollars,
                     execution_buffer_dollars, minimum_edge_dollars):
    """Price caller scenarios for an existing 100-share option buy proposal.

    Each scenario supplies probability and future_exit_bid_per_share. Those
    bids are hypothetical liquidation prices; no midpoint or intrinsic-value
    scenario is silently reclassified as an executable future sale.
    All buffers/haircuts are dollar amounts for the whole proposed position.
    """
    with localcontext(Context(prec=60)):
        if type(proposal) is not dict or proposal.get("side") != "buy":
            raise OptionsValueError("Supply an existing options-liquidity buy review.")
        if type(scenarios) is not list or not 1 <= len(scenarios) <= 256:
            raise OptionsValueError("Supply 1..256 explicit payoff scenarios.")
        probabilities, payoffs = [], []
        for item in scenarios:
            if type(item) is not dict or set(item) != {"probability", "future_exit_bid_per_share"}:
                raise OptionsValueError("Each scenario requires probability and future_exit_bid_per_share.")
            probabilities.append(_number(item["probability"]))
            payoffs.append(_number(item["future_exit_bid_per_share"]))
        if sum(probabilities) != 1:
            raise OptionsValueError("Scenario probabilities must sum exactly to one.")
        fee_in, fee_out, haircut, buffer, minimum = map(_number, (
            entry_fee_per_contract, exit_fee_per_contract, uncertainty_haircut_dollars,
            execution_buffer_dollars, minimum_edge_dollars))
        result = {
            "schema": 1, "status": "rejected", "reason_codes": [], "economics": None,
            "research_only": True, "execution_confirmed": False,
            "portfolio_controls_checked": False, "source_authenticated": False,
            "promotion_authorized": False, "scenario_probabilities_validated": False,
            "scope": "Conditional hypothetical liquidation value after supplied book review; no account change.",
        }
        if proposal.get("status") != "paper_proposal":
            result["reason_codes"] = ["existing_liquidity_gate_did_not_admit_buy"]
            return result
        quantity = proposal.get("proposed_quantity")
        if type(quantity) is not int or not 1 <= quantity <= 1000000:
            raise OptionsValueError("Admitted quantity must be a positive integer.")
        ask = _number(proposal.get("quoted_price"))
        if ask <= 0:
            raise OptionsValueError("Admitted buy must have a positive quoted ask.")
        entry = ask * 100 * quantity
        expected_exit = sum(p * bid for p, bid in zip(probabilities, payoffs)) * 100 * quantity
        fees = (fee_in + fee_out) * quantity
        expected = expected_exit - entry - fees - buffer
        stressed = expected - haircut
        result["economics"] = {
            "entry_premium": _text(entry), "expected_future_exit_proceeds": _text(expected_exit),
            "entry_and_exit_fees": _text(fees), "execution_buffer": _text(buffer),
            "uncertainty_haircut": _text(haircut), "expected_profit": _text(expected),
            "stress_expected_profit": _text(stressed),
        }
        if stressed <= 0 or stressed < minimum:
            result["reason_codes"].append("insufficient_after_cost_stress_value")
        else:
            result["status"] = "research_candidate"
        return result
