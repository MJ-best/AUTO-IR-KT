"""초기 웹앱 재무상태표가 공시의 소계와 같은지 확인한다."""
import json
import unittest
from pathlib import Path

from pipeline.extractors.dart_parser import build_l1_financials

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("current_assets", "non_current_assets", "current_liabilities", "non_current_liabilities")


def raw(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    return doc if isinstance(doc, list) else doc["list"]


class BalanceSheet(unittest.TestCase):
    def test_subtotals_add_up_in_every_filing(self):
        for path in sorted((ROOT / "pipeline/data/raw").glob("*_cfs_*.json")):
            bs = build_l1_financials(raw(path))["balance_sheet"]
            if not bs["total_assets"]:
                continue
            with self.subTest(path.stem):
                self.assertNotIn(None, [bs[k] for k in KEYS])
                self.assertAlmostEqual(bs["current_assets"] + bs["non_current_assets"], bs["total_assets"], delta=2)
                self.assertAlmostEqual(bs["current_liabilities"] + bs["non_current_liabilities"], bs["total_liabilities"], delta=2)

    def test_spaced_account_name_is_read(self):
        bs = build_l1_financials(raw(ROOT / "pipeline/data/raw/030200_cfs_2026Q3.json"))["balance_sheet"]
        self.assertEqual([bs[k] for k in KEYS], [15313573, 29243695, 12975727, 11327198])

    def test_missing_subtotal_is_left_empty(self):
        rows = [r for r in raw(ROOT / "pipeline/data/raw/030200_cfs_2026Q3.json") if r["account_id"] != "ifrs-full_CurrentAssets"]
        self.assertIsNone(build_l1_financials(rows)["balance_sheet"]["current_assets"])

    def test_app_and_pipeline_copies_are_identical(self):
        for path in (ROOT / "web/data").glob("*_e2e_enriched.json"):
            self.assertEqual(path.read_bytes(), (ROOT / "pipeline/data" / path.name).read_bytes(), path.name)

    def test_app_data_matches_filing(self):
        for stock in ("017670", "030200", "032640"):
            bs = build_l1_financials(raw(ROOT / f"pipeline/data/raw/{stock}_cfs_2026Q3.json"))["balance_sheet"]
            for folder in ("pipeline/data", "web/data"):
                app = json.loads((ROOT / folder / f"{stock}_2026Q3_e2e_enriched.json").read_text(encoding="utf-8"))["L1_financials"]["balance_sheet"]
                self.assertEqual([app[k] for k in KEYS], [bs[k] for k in KEYS], f"{folder} {stock}")


if __name__ == "__main__":
    unittest.main()
