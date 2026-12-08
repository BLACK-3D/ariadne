"""Seeded synthetic settlement-target probe; no prices, fills or trading returns.

The first process deliberately matches the candidate's Brownian assumptions.
The second has prespecified higher volatility and jumps. Neither is market data
or evidence of a profitable strategy. There is no parameter fitting or tuning.
"""
from datetime import date, timedelta
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ariadne.kalshi_probability import settlement_probability
from ariadne.kalshi_validation import compare_windows

SEED = 20261208
DAYS = 60
PER_DAY = 96
HORIZONS = (10, 30, 60, 300)
SIGMA = 0.10


def _decimal(value):
    return format(value, ".12f").rstrip("0").rstrip(".")


def simulate(name, *, sigma_multiplier, jump_probability, jump_size):
    rng = random.Random(SEED)
    rows = []
    expected_days = [(date(2026, 10, 1) + timedelta(days=day)).isoformat() for day in range(DAYS)]
    by_horizon = {str(h): {"windows": 0, "candidate_brier_sum": 0.0, "terminal_brier_sum": 0.0} for h in HORIZONS}
    true_sigma = SIGMA * sigma_multiplier
    for day, day_name in enumerate(expected_days):
        for window in range(PER_DAY):
            horizon = HORIZONS[(day * PER_DAY + window) % len(HORIZONS)]
            known_count = max(0, 60 - horizon)
            current = 100 + rng.gauss(0, 0.6) * SIGMA * math.sqrt(max(60, horizon))
            known = []
            for _ in range(known_count):
                current += rng.gauss(0, true_sigma)
                known.append(_decimal(current))
            current_text = known[-1] if known else _decimal(current)
            current = float(current_text)
            model = settlement_probability(current_price=current_text, strike="100.00",
                sigma_dollars_per_sqrt_second="0.10", seconds_to_close=horizon, known_samples=known)
            candidate = model["probability_yes"]
            terminal = 0.5 * math.erfc((99.995 - current) / (SIGMA * math.sqrt(horizon) * math.sqrt(2)))
            # Independently generate correlated future price levels at the
            # documented sample times, without using the model's variance.
            sample_times = list(range(max(1, horizon - 59), horizon + 1))
            jump_at = rng.randrange(len(sample_times)) if rng.random() < jump_probability else None
            jump = rng.choice((-jump_size, jump_size)) if jump_at is not None else 0.0
            previous, price = 0, current
            values = [float(value) for value in known]
            for index, timestamp in enumerate(sample_times):
                price += rng.gauss(0, true_sigma * math.sqrt(timestamp - previous))
                if jump_at == index:
                    price += jump
                values.append(price)
                previous = timestamp
            assert len(values) == 60
            outcome = int(sum(values) / 60 >= 99.995)
            candidate_text, terminal_text = _decimal(candidate), _decimal(terminal)
            rows.append({
                "window_id": f"{name}-{day:03d}-{window:03d}", "day": day_name,
                "candidate_pnl": "0", "baseline_pnl": "0", "candidate_trades": 0, "baseline_trades": 0,
                "candidate_probability": candidate_text, "baseline_probability": terminal_text,
                "outcome": outcome,
            })
            cell = by_horizon[str(horizon)]
            cell["windows"] += 1
            cell["candidate_brier_sum"] += (float(candidate_text) - outcome) ** 2
            cell["terminal_brier_sum"] += (float(terminal_text) - outcome) ** 2
    comparison = compare_windows(rows, expected_days=expected_days, seed=SEED, resamples=2000)
    for cell in by_horizon.values():
        cell["candidate_mean_brier"] = cell.pop("candidate_brier_sum") / cell["windows"]
        cell["terminal_mean_brier"] = cell.pop("terminal_brier_sum") / cell["windows"]
        cell["candidate_minus_terminal"] = cell["candidate_mean_brier"] - cell["terminal_mean_brier"]
    return {
        "name": name, "windows": len(rows), "synthetic_days": DAYS,
        "true_sigma_multiplier": sigma_multiplier, "future_jump_probability": jump_probability,
        "future_jump_size_dollars": jump_size, "by_seconds_to_close": by_horizon,
        "brier": comparison["brier"],
        "paired_observations_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
    }


def run():
    names = ("scripts/kalshi_model_probe.py", "ariadne/kalshi_probability.py", "ariadne/kalshi_validation.py")
    return {
        "schema": 1, "evidence_kind": "synthetic_correctness_probe", "seed": SEED,
        "python": platform.python_version(), "model_fitting": False,
        "real_market_observations": 0, "trade_orders": 0, "trading_pnl_computed": False,
        "baseline": "Zero-drift arithmetic Brownian terminal-price probability; same current index, strike, sigma and horizon.",
        "candidate": "Conditional probability of the rounded 60-print settlement average, including supplied known prints.",
        "limits": [
            "The matched process is constructed to satisfy the candidate assumptions; this verifies target consistency, not real predictive skill.",
            "The stress process is a fixed hypothetical perturbation, not an estimate of BTC jump frequency or volatility.",
            "Dates are fictional simulation-block labels inside the permitted calendar window, not historical market sessions.",
            "Paired intervals resample synthetic day blocks; they are not confidence intervals for expected live trading profit.",
            "No actual fills, spread, maker queue, portfolio, slippage, taxes or returns are simulated.",
            "This is not a comparison against the full Vitaegis bot, which already includes settlement-aware code.",
        ],
        "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names},
        "cases": [
            simulate("matched_brownian", sigma_multiplier=1.0, jump_probability=0.0, jump_size=0.0),
            simulate("higher_volatility_and_jumps", sigma_multiplier=1.5, jump_probability=0.15, jump_size=2.0),
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
