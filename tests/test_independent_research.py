import json
import random
import unittest
from pathlib import Path

from ariadne.independent_research import combinations, compare, overlap, reconcile, unique_pairs


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((Path(__file__).resolve().parents[1] / "examples" /
                             "research_synthetic.json").read_text(encoding="utf-8"))

    def check_rejection(self):
        with self.assertRaises(ValueError):
            reconcile(self.d)

    def test_duplicate_and_revision(self):
        event, = reconcile(self.d)["events"]
        self.assertEqual(event["computed_close"], 70)
        self.assertEqual(event["excluded"], ["a", "c"])
        self.assertEqual(event["reported_minus_computed"], 0)

    def test_conflicting_revision(self):
        self.d["events"][-1]["change"] = 75
        self.check_rejection()

    def test_duplicate_lot(self):
        self.d["holdings"].append(dict(self.d["holdings"][1], id="different-row"))
        self.check_rejection()

    def test_missing_receipt(self):
        holding, = reconcile(self.d)["holdings"]
        self.assertEqual(holding["issued_minus_expected"], 0)
        self.assertIsNone(holding["receipt_minus_expected"])

    def test_wrong_date(self):
        self.d["holdings"][0]["as_of"] = "2024-01-02"
        self.check_rejection()

    def test_fractional(self):
        self.d["actions"]["demo"]["den"] = 7
        self.check_rejection()

    def test_tiers_and_dates(self):
        h = self.d["holdings"]
        h[0]["stage"] = "reference"
        h[0]["units"] = 10
        h.append(dict(h[1], id="r", stage="receipt", level="beneficial"))
        a, b = reconcile(self.d)["holdings"]
        self.assertIsNone(a["expected"])
        self.assertIsNone(b["receipt_evidence_units"])
        self.assertEqual(b["issued_minus_reference"], 0)
        self.assertIsNone(b["issued_minus_expected"])

    def test_partial(self):
        h = self.d["holdings"]
        h.append(dict(h[1], id="r", stage="receipt", units=2))
        self.assertEqual(reconcile(self.d)["holdings"][0]["receipt_minus_expected"], -8)

    def test_periods_and_currency(self):
        a, b, c = reconcile(self.d)["accounts"]
        self.assertEqual(c["changes"]["liabilities"], -20)
        self.assertIsNone(c["changes"]["cash"])
        self.assertEqual(c["residual"], 0)
        self.assertIsNone(b["prior"])
        self.d["accounts"].append(dict(self.d["accounts"][0], id="repeat"))
        self.check_rejection()

    def test_section_not_total(self):
        s = reconcile(self.d)["schedules"][0]
        self.assertEqual(s["matching_sections"], ["second"])
        self.assertEqual(s["total"], 70)

    def test_source_diff(self):
        before = reconcile(self.d)
        self.d["sources"]["s1"]["locator"] = "revised"
        self.d["sources"]["s2"] = {"locator": "extra"}
        diff = compare(before, reconcile(self.d))
        self.assertEqual(diff["added"], ["s2"])
        self.assertEqual(diff["revised"], ["s1"])

    def test_input_checks(self):
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=unique_pairs)
        self.d["events"][0]["source"] = "missing"
        self.check_rejection()

    def test_bad_counts(self):
        for bad in (True, -5, 0.5, "7", None):
            self.d["schedules"][0]["parts"]["first"] = [bad]
            self.check_rejection()

    def test_order_and_conservation(self):
        rng = random.Random(17)
        self.d["actions"]["demo"]["num"] = 1
        for _ in range(1000):
            a = rng.randrange(10**12)
            b = rng.randrange(10**12)
            h = self.d["holdings"]
            h[0]["units"], h[1]["units"] = a + b, a
            h[2:] = [dict(h[1], lot="y", id="y", units=b)]
            rng.shuffle(self.d["events"])
            out = reconcile(self.d)
            self.assertEqual(out["holdings"][0]["issued_minus_expected"], 0)
            self.assertEqual(out["events"][0]["computed_close"], 70)

    def test_pair_multiplicity(self):
        self.assertEqual(combinations([1, 1, 2, 2, 2, 3, 4], 4),
                         {"single_rows": 1, "row_pairs": 5, "amount_pairs": 2})
        self.assertEqual(combinations([2], 4)["row_pairs"], 0)
        self.assertEqual(reconcile(self.d)["amount_tests"][0]["row_pairs"], 2)

    def test_pair_count_against_enumeration(self):
        rng = random.Random(829)
        for _ in range(500):
            xs = [rng.randrange(10) for _ in range(rng.randrange(40))]
            t = rng.randrange(19)
            pairs = [(x, y) for i, x in enumerate(xs) for y in xs[i+1:] if x+y == t]
            result = combinations(xs, t)
            self.assertEqual(result["row_pairs"], len(pairs))
            self.assertEqual(result["amount_pairs"], len({tuple(sorted(p)) for p in pairs}))

    def test_multiplicity_and_unique_values(self):
        result, = reconcile(self.d)["overlaps"]
        self.assertEqual(result["maximum_equal"], {"rows": 2, "units": 40})
        self.assertEqual(result["unique_in_both"], {"rows": 1, "units": 10})
        self.assertEqual(result["left_excess"], {"rows": 1, "units": 30})
        self.assertEqual(result["right_excess"], {"rows": 2, "units": 30})

    def test_invalid_overlap(self):
        for name in ("s", "missing"):
            self.d["overlaps"][0]["right"] = name
            self.check_rejection()

    def test_overlap_against_row_removal(self):
        rng = random.Random(733)
        for _ in range(500):
            a, b = ([rng.randrange(15) for _ in range(rng.randrange(36))] for _ in range(2))
            remaining, pairs, unused = list(b), [], []
            for value in a:
                if value in remaining:
                    remaining.remove(value)
                    pairs.append(value)
                else:
                    unused.append(value)
            result = overlap(a, b)
            singles = [x for x in pairs if a.count(x) == b.count(x) == 1]
            for field, amounts in (("maximum_equal", pairs), ("unique_in_both", singles),
                                   ("left_excess", unused), ("right_excess", remaining)):
                self.assertEqual(result[field], {"rows": len(amounts), "units": sum(amounts)})
