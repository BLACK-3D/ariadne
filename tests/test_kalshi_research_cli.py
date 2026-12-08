from argparse import Namespace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.kalshi_research import evaluate, run
from tests.test_kalshi_research import example


CLOCK = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)


class ResearchCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "work" / "imports").mkdir(parents=True)
        self.source = self.root / "work" / "imports" / "entry.json"
        self.source.write_text(json.dumps(example()))
        self.args = Namespace(action="entry", workspace="work", input="imports/entry.json", output="reports/review")

    def test_receipts_hash_exact_input_and_output_and_no_overwrite(self):
        receipt = run(self.args, root=self.root, now=CLOCK)
        target = self.root / "work" / "reports" / "review"
        self.assertEqual(receipt["input"]["sha256"], hashlib.sha256(self.source.read_bytes()).hexdigest())
        for name, row in receipt["artifacts"].items():
            self.assertEqual(row["sha256"], hashlib.sha256((target / name).read_bytes()).hexdigest())
        self.assertEqual(receipt["brokerage_orders"], 0)
        with self.assertRaises(FileExistsError):
            run(self.args, root=self.root, now=CLOCK)

    def test_duplicate_json_keys_do_not_publish(self):
        self.source.write_text('{"schema":1,"schema":2}')
        with self.assertRaises(ValueError):
            run(self.args, root=self.root, now=CLOCK)
        self.assertFalse((self.root / "work" / "reports").exists())

    def test_nonobject_json_is_refused(self):
        for raw in ([], None, True):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                evaluate("entry", raw, CLOCK)

    def test_future_and_outside_year_are_not_new_research(self):
        for when in ("2026-12-09T08:10:01Z", "2025-12-07T08:10:01Z"):
            data = example()
            data["request"]["decision_at"] = when
            with self.subTest(when=when), self.assertRaises(ValueError):
                evaluate("entry", data, CLOCK)

    def test_model_horizon_must_match_exchange_times(self):
        data = {"schema": 1, "evidence_kind": "synthetic_fixture", "decision_at": "2026-12-08T08:14:00Z", "close_time": "2026-12-08T08:15:00Z",
            "parameters": {"current_price": "100", "strike": "100", "sigma_dollars_per_sqrt_second": "0.1", "seconds_to_close": 60, "known_samples": []}}
        result = evaluate("probability", data, CLOCK)
        self.assertEqual(result["future_samples_count"], 60)
        data["parameters"]["seconds_to_close"] = 59
        with self.assertRaises(ValueError):
            evaluate("probability", data, CLOCK)

    def test_comparison_rejects_unfinished_day_and_posthoc_cohort(self):
        data = {"schema": 1, "evidence_kind": "synthetic_fixture", "expected_days": ["2026-12-07"], "confirmed_zero_trade_days": ["2026-12-07"], "rows": [], "seed": 1, "resamples": 100, "cohort_frozen_at": "2026-12-06T00:00:00Z"}
        self.assertEqual(evaluate("compare", data, CLOCK)["planned_days"], 1)
        data["cohort_frozen_at"] = "2026-12-07T00:00:01Z"
        with self.assertRaises(ValueError):
            evaluate("compare", data, CLOCK)
        data["expected_days"] = ["2026-12-08"]
        with self.assertRaises(ValueError):
            evaluate("compare", data, CLOCK)

    def test_output_cannot_escape_workspace(self):
        self.args.output = "reports/../../../escape"
        with self.assertRaises((ValueError, OSError)):
            run(self.args, root=self.root, now=CLOCK)


if __name__ == "__main__":
    unittest.main()
