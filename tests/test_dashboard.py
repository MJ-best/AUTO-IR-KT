import json
import unittest
from collections import defaultdict

from pipeline import ledger
from pipeline.issues.attribute import level, recognized
from pipeline.issues.dashboard import BOARD
from pipeline.issues.run import ISSUES
from pipeline.issues.verify import check_claims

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
        total, sales = defaultdict(int), defaultdict(int)
        for r in rows("segments"):
            total[r["period"]] += r["operating_income"]
            sales[r["period"]] += r["revenue"]
        for q in rows("quarters"):
            self.assertAlmostEqual(total[q["period"]], q["operating_income"], delta=4, msg=q["period"])
            self.assertAlmostEqual(sales[q["period"]], q["revenue"], delta=4, msg=q["period"])

    def test_level_matches_first_analysis(self):
        doc = json.loads((ISSUES / "030200.json").read_text(encoding="utf-8"))
        low, high = level(ledger.load("030200").series(), doc, "kt-breach-2025", "ROE", "2026Q3")
        self.assertEqual((round(low, 2), round(high, 2)), (-0.81, -1.17))

    def test_data_matches_registered_claims(self):
        doc = json.loads((ISSUES / "030200.json").read_text(encoding="utf-8"))
        self.assertEqual({c["claim_id"] for c in doc["claims"]}, {c["id"] for c in rows("claims")})

    def test_split_is_used_only_when_part_of_the_span_overlaps(self):
        doc = json.loads((ISSUES / "030200.json").read_text(encoding="utf-8"))
        c = next(c for c in doc["claims"] if c["claim_id"] == "kt-ncp-gain")
        q = c["allocation"]["amounts_krw_m"]
        self.assertEqual([recognized(c, p) for p in ("2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3")],
                         [0, q["2025Q1"], q["2025Q1"] + q["2025Q2"], 600000, 600000, q["2025Q2"] + q["2025Q3"], q["2025Q3"], 0])
        self.assertIsNone(recognized({**c, "allocation": None}, "2025Q1"))

    def test_split_must_add_up(self):
        doc = json.loads((ISSUES / "030200.json").read_text(encoding="utf-8"))
        gates = lambda: [f["gate"] for f in check_claims(doc, ledger.load("030200").series())]
        self.assertNotIn("allocation", gates())
        next(c for c in doc["claims"] if c["claim_id"] == "kt-ncp-gain")["allocation"]["amounts_krw_m"]["2025Q1"] += 100
        self.assertIn("allocation", gates())

    def test_dupont_factors_multiply_to_roe(self):
        for q in rows("quarters"):
            if q["roe"] is not None:
                self.assertAlmostEqual(q["margin"] * q["turnover"] * q["leverage"], q["roe"], delta=0.05, msg=q["period"])

    def test_every_issue_has_a_place_in_the_diagrams(self):
        keys = {i["key"] for i in rows("issues")}
        self.assertEqual(keys, {r["key"] for r in rows("tree") if r["kind"] == "issue"})
        self.assertEqual(keys, {r["key"] for r in rows("placed") if r["key"]})

    def test_balance_and_cash_uses_add_up(self):
        uses = ("ocf", "capex", "intangibles", "other_investing", "dividends", "treasury", "borrowing", "other_financing")
        for b in rows("balance"):
            self.assertAlmostEqual(b["cur_assets"] + b["non_assets"], b["assets"], delta=2, msg=b["period"])
            self.assertAlmostEqual(b["cur_liab"] + b["non_liab"] + b["equity"], b["assets"], delta=2, msg=b["period"])
            self.assertAlmostEqual(sum(b[k] for k in uses), b["cash_change"], delta=5, msg=b["period"])


if __name__ == "__main__":
    unittest.main()
