import json
import unittest
from collections import defaultdict

from pipeline import ledger
from pipeline.issues.attribute import level
from pipeline.issues.dashboard import BOARD
from pipeline.issues.run import ISSUES

rows = lambda name: json.loads((BOARD / f"{name}.json").read_text(encoding="utf-8"))["rows"]


class Dashboard(unittest.TestCase):
    def test_every_comparison_adds_up(self):
        pairs = defaultdict(list)
        for r in rows("impacts"):
            pairs[r["pair"]].append(r)
        for pair, rs in pairs.items():
            for side in ("low", "high"):
                total = sum(r[side] for r in rs if r["key"] != "target")
                self.assertAlmostEqual(total, rs[-1][side], delta=0.05, msg=f"{pair} {side}")

    def test_segments_add_up_to_operating_income(self):
        total = defaultdict(int)
        for r in rows("segments"):
            total[r["period"]] += r["operating_income"]
        for q in rows("quarters"):
            self.assertAlmostEqual(total[q["period"]], q["operating_income"], delta=4, msg=q["period"])

    def test_level_matches_first_analysis(self):
        doc = json.loads((ISSUES / "030200.json").read_text(encoding="utf-8"))
        low, high = level(ledger.load("030200").series(), doc, "kt-breach-2025", "ROE", "2026Q3")
        self.assertEqual((round(low, 2), round(high, 2)), (-0.81, -1.17))

    def test_data_matches_registered_claims(self):
        doc = json.loads((ISSUES / "030200.json").read_text(encoding="utf-8"))
        self.assertEqual({c["claim_id"] for c in doc["claims"]}, {c["id"] for c in rows("claims")})


if __name__ == "__main__":
    unittest.main()
