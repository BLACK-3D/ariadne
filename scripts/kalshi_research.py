"""Offline recorded-market research reviews with immutable local receipts."""
from __future__ import annotations

import argparse
from datetime import date, datetime, time, timedelta, timezone
import hashlib
from html import escape
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
MAX_INPUT = 8 * 1024 * 1024
MAX_OUTPUT = 16 * 1024 * 1024
SOURCES = (
    "scripts/kalshi_research.py", "ariadne/kalshi_research.py",
    "ariadne/kalshi_probability.py", "ariadne/kalshi_validation.py",
    "ariadne/options_value.py", "scripts/options_market.py",
    "ariadne/atomic.py", "ariadne/tools.py", "ariadne/config.py",
)


def parser():
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument("action", choices=("entry", "probability", "compare", "options-value"))
    value.add_argument("--workspace", default="data/workspace")
    value.add_argument("--input", required=True, help="Workspace-relative imported JSON, never a URL.")
    value.add_argument("--output", required=True, help="New workspace-relative reports/<name> directory.")
    return value


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()


def _source_hashes():
    from scripts.options_market import read
    from ariadne.config import _allowed_path
    from ariadne.tools import ToolRegistry
    guard = object.__new__(ToolRegistry)
    guard.root = _allowed_path(ROOT)
    return {name: hashlib.sha256(read(guard, name, 1024 * 1024)).hexdigest() for name in SOURCES}


def _oldest(clock):
    today = clock.date()
    try:
        return today.replace(year=today.year - 1)
    except ValueError:
        return today.replace(year=today.year - 1, day=28)


def _fields(data, names):
    if type(data) is not dict or set(data) != set(names):
        raise ValueError("Unexpected or missing research input fields.")


def _header(data):
    if type(data) is not dict:
        raise ValueError("Research input must be a JSON object.")
    if type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("Use schema 1.")
    if data.get("evidence_kind") not in ("synthetic_fixture", "recorded_market_input"):
        raise ValueError("Explicitly identify synthetic versus recorded inputs.")


def _decision(raw, clock):
    from ariadne.kalshi_research import _clock
    at = _clock(raw)
    if at > clock or at.date() < _oldest(clock):
        raise ValueError("Decision must be in the last twelve calendar months and no later than registration.")
    return at


def evaluate(action, data, clock):
    from ariadne.kalshi_research import _clock, review_entry
    _header(data)
    if action == "entry":
        _decision(data["request"]["decision_at"], clock)
        return review_entry(data)
    if action == "probability":
        from ariadne.kalshi_probability import settlement_probability
        _fields(data, ("schema", "evidence_kind", "decision_at", "close_time", "parameters"))
        at = _decision(data["decision_at"], clock)
        close = _clock(data["close_time"])
        seconds = (close - at).total_seconds()
        if seconds < 0 or not seconds.is_integer() or seconds != data["parameters"].get("seconds_to_close"):
            raise ValueError("Integer model horizon must exactly match the explicit exchange close and decision clocks.")
        return settlement_probability(**data["parameters"])
    if action == "options-value":
        from ariadne.options_value import review_buy_value
        _fields(data, ("schema", "evidence_kind", "decision_at", "proposal", "scenarios", "costs"))
        at = _decision(data["decision_at"], clock)
        if _clock(data["proposal"]["decision_at"]) != at:
            raise ValueError("Options proposal must match the requested decision clock.")
        return review_buy_value(data["proposal"], data["scenarios"], **data["costs"])
    if action == "compare":
        from ariadne.kalshi_validation import compare_windows
        _fields(data, ("schema", "evidence_kind", "expected_days", "confirmed_zero_trade_days", "rows", "seed", "resamples", "cohort_frozen_at"))
        frozen = _clock(data["cohort_frozen_at"])
        if type(data["expected_days"]) is not list or not data["expected_days"]:
            raise ValueError("Declare the complete comparison-day cohort.")
        days = [date.fromisoformat(value) for value in data["expected_days"]]
        latest = clock.date() - timedelta(days=1)
        if any(day < _oldest(clock) or day > latest for day in days):
            raise ValueError("Comparison days must be completed UTC days within the last twelve calendar months.")
        if frozen > datetime.combine(min(days), time.min, timezone.utc):
            raise ValueError("Declared cohort freeze must precede the first comparison day.")
        result = compare_windows(data["rows"], expected_days=data["expected_days"],
            confirmed_zero_trade_days=data["confirmed_zero_trade_days"], seed=data["seed"], resamples=data["resamples"])
        result.update(cohort_frozen_at=data["cohort_frozen_at"], cohort_freeze_independently_verified=False)
        return result
    raise ValueError("Unknown research action.")


def render(result):
    evaluation = result["evaluation"]
    title = {
        "entry": "Entry economics", "probability": "Settlement probability",
        "compare": "Paired research comparison", "options-value": "Options expected value",
    }[result["action"]]
    detail = escape(json.dumps(evaluation, sort_keys=True, indent=2, allow_nan=False))
    kind = "SYNTHETIC CORRECTNESS EXAMPLE" if result["evidence_kind"] == "synthetic_fixture" else "IMPORTED RESEARCH EVIDENCE"
    return ("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'\">"
        "<title>Ariadne research</title><style>body{background:#101820;color:#e8eef2;font:16px/1.6 system-ui;margin:0;padding:32px}"
        "main{max-width:980px;margin:auto}h1{font-size:38px}a,.tag{color:#6fe0bb}.note{border-left:4px solid #6fe0bb;padding:16px;background:#182731}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#17212b;padding:20px;font-size:13px}details{margin:24px 0}</style><main>"
        "<p class='tag'>ARIADNE / " + kind + "</p><h1>" + title + "</h1>"
        "<p class='note'>Conditional research only. The supplied forecasts, source identity, fills and cohort completeness are unverified. "
        "A passing review does not authorize trading or establish profitable predictions.</p>"
        "<p>Status: <strong>" + escape(str(evaluation.get("status", "research_only"))) + "</strong></p>"
        "<p>Recorded at " + escape(result["registered_at"]) + ". No network calls, orders or paper-account changes.</p>"
        "<details open><summary>Checked results and assumptions</summary><pre>" + detail + "</pre></details>"
        "<p><a href='review.json'>Complete review</a> · <a href='completed.json'>Reproduction receipt</a></p></main></html>")


def run(args, *, root=ROOT, now=None):
    from scripts.options_market import guard_for, read, metadata
    from ariadne.atomic import publish_bytes
    clock = datetime.now(timezone.utc) if now is None else now
    if not isinstance(clock, datetime) or clock.tzinfo is None or clock.utcoffset() is None:
        raise ValueError("Use an aware registration clock.")
    clock = clock.astimezone(timezone.utc)
    guard = guard_for(args.workspace, root=root)
    if not args.output.startswith("reports/") or len(args.output) > 240:
        raise ValueError("Use a new reports/<name> directory.")
    destination = guard._path(args.output)
    if destination.exists():
        raise FileExistsError("Prior output exists; inspect it rather than overwriting or replaying.")
    hashes = _source_hashes()
    raw = read(guard, args.input, MAX_INPUT)
    data = metadata(raw)
    evaluation = evaluate(args.action, data, clock)
    result = {
        "schema": 1, "action": args.action, "registered_at": clock.isoformat(),
        "evidence_kind": data["evidence_kind"], "evaluation": evaluation,
        "current_live_market_certified": False, "research_only": True,
        "study_window": {"oldest_date": _oldest(clock).isoformat(), "timezone": "UTC",
            "comparison_latest_complete_day": (clock.date() - timedelta(days=1)).isoformat()},
    }
    if read(guard, args.input, MAX_INPUT) != raw or _source_hashes() != hashes:
        raise ValueError("Input or review code changed during evaluation.")
    encoded = json.dumps(result, sort_keys=True, indent=2, allow_nan=False).encode()
    page = render(result).encode()
    if len(encoded) + len(page) > MAX_OUTPUT:
        raise ValueError("Review output exceeded its bound.")
    artifacts = {"review.json": encoded, "report.html": page}
    receipt = {
        "schema": 1, "status": "completed", "action": args.action,
        "registered_at": clock.isoformat(),
        "input": {"path": args.input, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
        "source_sha256": hashes,
        "artifacts": {name: {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()} for name, body in artifacts.items()},
        "network_calls": 0, "brokerage_orders": 0, "paper_ledger_writes": 0,
    }
    with guard._directory(destination.parent, create=True):
        destination.mkdir()
        with guard._directory(destination):
            publish_bytes(destination / "attempt.json", _canonical({"action": args.action, "input_sha256": receipt["input"]["sha256"]}))
            for name, body in artifacts.items():
                publish_bytes(destination / name, body)
            publish_bytes(destination / "completed.json", _canonical(receipt))
    return receipt


def main(argv=None):
    import os
    os.environ["ARIADNE_OFFLINE"] = "1"
    from ariadne.network_policy import install_network_policy
    install_network_policy()
    args = parser().parse_args(argv)
    try:
        receipt = run(args)
    except (ValueError, OSError, KeyError, TypeError, UnicodeError, RecursionError, OverflowError) as error:
        print("Research review refused: " + type(error).__name__, file=sys.stderr)
        return 2
    print(json.dumps({"status": receipt["status"], "action": args.action, "output": args.output, "input_sha256": receipt["input"]["sha256"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
