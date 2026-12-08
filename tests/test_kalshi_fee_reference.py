"""Independent exact-rational oracle for Kalshi's documented fee arithmetic.

Preserves the 400-case review performed on 2026-12-08. The reference uses only
integer/Fraction arithmetic; it does not call production rounding helpers or
use Decimal. This checks arithmetic, not fee-schedule applicability or fills.

Source: https://docs.kalshi.com/getting_started/fee_rounding
"""
from fractions import Fraction
import random
import unittest

from ariadne.kalshi_research import fee_for_fill


def _ceil_fraction(value):
    return -(-value.numerator // value.denominator)


def _six_decimal_string(value):
    """Serialize an exact nonnegative micro-dollar carry without floating point."""
    units = value * 1_000_000
    if units.denominator != 1 or units < 0:
        raise AssertionError("Reference carry must be nonnegative whole micro-dollars.")
    whole, fraction = divmod(units.numerator, 1_000_000)
    return f"{whole}.{fraction:06d}"


def _reference_fill(price, quantity, coefficient, multiplier, precision, carry, action):
    p, q, c, m, unit = map(Fraction, (price, quantity, coefficient, multiplier, precision))
    revenue = p * q * (-1 if action == "buy" else 1)
    model_fee = c * m * q * p * (1 - p)
    trade_fee = Fraction(_ceil_fraction(model_fee * 1_000_000), 1_000_000)
    aligned_change = ((revenue - trade_fee) // unit) * unit
    rounding_fee = revenue - trade_fee - aligned_change
    accumulated = carry + rounding_fee
    rebate = (min(accumulated, trade_fee + rounding_fee) // unit) * unit
    net_fee = trade_fee + rounding_fee - rebate
    return {
        "model_fee": model_fee,
        "trade_fee": trade_fee,
        "rounding_fee": rounding_fee,
        "rebate": rebate,
        "net_fee": net_fee,
        "rounding_accumulator": accumulated - rebate,
        "balance_change": revenue - net_fee,
    }


class KalshiFeeRationalReferenceTests(unittest.TestCase):
    def test_400_seeded_fills_match_independent_exact_rational_reference(self):
        rng = random.Random(128137)
        checked = 0
        for precision in ("0.0001", "0.01"):
            for action in ("buy", "sell"):
                carry = Fraction(0)
                for index in range(100):
                    price_units = rng.randint(1, 9999)
                    quantity_units = rng.randint(1, 10000)
                    price = f"{price_units // 10000}.{price_units % 10000:04d}"
                    quantity = f"{quantity_units // 100}.{quantity_units % 100:02d}"
                    coefficient = rng.choice(("0", "0.07", "0.0175"))
                    multiplier = rng.choice(("0", "1", "2.5"))
                    expected = _reference_fill(
                        price, quantity, coefficient, multiplier, precision, carry, action,
                    )
                    with self.subTest(precision=precision, action=action, fill=index):
                        actual = fee_for_fill(
                            price=price, quantity=quantity, coefficient=coefficient,
                            multiplier=multiplier, balance_precision=precision,
                            rounding_accumulator=_six_decimal_string(carry), action=action,
                        )
                        self.assertEqual(set(actual), set(expected))
                        for field, reference in expected.items():
                            self.assertEqual(Fraction(actual[field]), reference, field)
                    carry = expected["rounding_accumulator"]
                    checked += 1
        self.assertEqual(checked, 400)


if __name__ == "__main__":
    unittest.main()
