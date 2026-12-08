"""Owner acceptance checks. Run explicitly; seed intentionally fails two cases."""
import unittest
from fixtures.status_counter import counts

class StatusCounterTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(counts([]), {"ready": 0, "hold": 0, "blocked": 0})
    def test_duplicates(self):
        self.assertEqual(counts(["ready", "hold", "ready", "blocked"]),
                         {"ready": 2, "hold": 1, "blocked": 1})
    def test_unknown_mixed(self):
        self.assertEqual(counts(["READY", "unrecognized", "hold"]),
                         {"ready": 0, "hold": 1, "blocked": 0})
    def test_input_unchanged(self):
        data = ["hold", "blocked"]
        counts(data)
        self.assertEqual(data, ["hold", "blocked"])
    def test_fresh_return(self):
        a = counts([])
        a["ready"] = 99
        self.assertEqual(counts([])["ready"], 0)

if __name__ == "__main__":
    unittest.main()
