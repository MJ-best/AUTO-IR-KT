import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline import fetch_timeseries as ft
from pipeline import ledger, metrics
from pipeline.extractors.dart_parser import build_l1_financials

ROOT = Path(__file__).resolve().parent.parent
CODES = {"SKT": "017670", "KT": "030200", "LGU+": "032640"}


def row(sj, name, q, ytd="", acc="", rn="1"):
    return {"sj_div": sj, "account_nm": name, "account_id": acc, "thstrm_amount": q, "thstrm_add_amount": ytd, "rcept_no": rn}


def report(ni_name, q, ytd="", acc="ifrs-full_ProfitLoss", rn="1"):
    m = lambda x: str(x * 1_000_000) if x != "" else ""
    return [row("IS", "영업수익", m(100), m(ytd and 300)), row("IS", "영업이익", m(10), m(ytd and 30)), row("IS", ni_name, m(q), m(ytd), acc, rn),
            row("BS", "자산총계", m(900)), row("BS", "자본총계", m(500)), row("BS", "장기차입금", m(50))]


class Metrics(unittest.TestCase):
    def test_shift(self):
        self.assertEqual([metrics.shift("2026Q1", n) for n in (-5, -1, 0, 3)], ["2024Q4", "2025Q4", "2026Q1", "2026Q4"])

    def test_ltm_never_fills_gaps(self):
        self.assertIsNone(metrics.ltm({"2025Q1": 1, "2025Q2": 1, "2025Q4": 1}, "2025Q4"))


class Ledger(unittest.TestCase):
    def test_trend_matches_hand_calculation(self):
        hand = json.loads((ROOT / "analysis/out3/trend.json").read_text())["rows"]
        self.assertEqual(len(hand), 21)
        for r in hand:
            got = metrics.compute(ledger.load(CODES[r["company"]]).series(), f"20{r['period'][:2]}Q{r['period'][3]}")
            self.assertAlmostEqual(got["ROE"]["value"], r["roe"], delta=0.01)
            self.assertAlmostEqual(got["ROI"]["value"], r["roi"], delta=0.01)

    def test_no_gaps_and_sums_match(self):
        for code in CODES.values():
            led = ledger.load(code)
            s = led.series()
            for m in ("net_income", "operating_income"):
                self.assertEqual(len(s[m]), 12, (code, m))
            self.assertTrue(led.run_checks())
            self.assertEqual([c for c in led.run_checks() if not c["ok"]], [])

    def test_conflict_is_kept(self):
        self.assertEqual(ledger.load("017670").conflicts(),
                         [{"period": "2024Q4", "metric": "net_income", "values": [394800, 394805, 446500], "used": 394805}])

    def test_filing_beats_supplement_and_latest_filing_wins(self):
        led = ledger.Ledger("x")
        led.add("2025Q1", "net_income", 1, {"type": "press"})
        led.add("2025Q1", "net_income", 3, {"type": "filing", "published_at": "20260101"})
        led.add("2025Q1", "net_income", 2, {"type": "filing", "published_at": "20250501"})
        self.assertEqual(led.series()["net_income"]["2025Q1"], 3)


class Fetch(unittest.TestCase):
    def test_net_income_label_variants(self):
        for name, acc in (("반기순이익", ""), ("분기순이익(손실)", ""), ("연결분기순손익", "ifrs-full_ProfitLoss")):
            self.assertEqual(ft._extract_period_metrics(report(name, 7, 20, acc))["ni_q"], 7, name)
            self.assertEqual(ft._extract_period_metrics(report(name, 7, 20, acc))["ni_ytd"], 20, name)

    def test_negative_and_zero_ytd(self):
        self.assertEqual(ft._extract_period_metrics(report("분기순이익(손실)", -5, 0))["ni_ytd"], 0)

    def test_main_parser_reads_half_year_label(self):
        l1 = build_l1_financials(report("반기순이익", 7, 20, ""))
        self.assertEqual(l1["income_statement"]["net_income_3m"], 7)

    def test_period_specs_include_reports_needed_for_q4(self):
        labels = [s[0] for s in ft.period_specs("2026Q1", 2)]
        self.assertEqual(labels, ["2025Q3", "2025FY", "2026Q1"])
        self.assertIn("2023FY", [s[0] for s in ft.period_specs("2026Q3", 12)])

    def test_q4_is_annual_minus_nine_months(self):
        x = lambda rows, a=False: {**ft._extract_period_metrics(rows, a), "rcept_no": "1"}
        fetched = {"2025Q3": x(report("분기순이익", 7, 20)), "2025FY": x(report("당기순이익", 26), True)}
        q4 = ft.build_series(fetched, "2025Q4", 1)[0]
        self.assertEqual((q4["period"], q4["net_income"]), ("2025Q4", 6))

    def test_corrected_filing_keeps_history(self):
        a, b = {"period": "2025Q1", "rcept_no": "1", "net_income": 1}, {"period": "2025Q1", "rcept_no": "2", "net_income": 2}
        self.assertEqual(ft.merge_history([a], [a, b]), [a, b])

    def test_dropped_connection_is_retried(self):
        from pipeline.adapters import dart
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b"{}"
        ok.__enter__.return_value.headers = {}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(dart.time, "sleep"), \
                mock.patch.object(dart.urllib.request, "urlopen", side_effect=[ConnectionResetError(), ok]) as op:
            self.assertEqual(dart.DartClient("k", Path(d))._get_bytes("x", {}), b"{}")
            self.assertEqual(op.call_count, 2)

    def test_main_end_to_end_with_fake_dart(self):
        class Fake:
            def __init__(self, **_): pass
            def get_corp_code(self, _): return {"corp_code": "c"}
            def get_financial_statements(self, _c, year, code, fs_div):
                return report("당기순이익" if code == "11011" else "반기순이익" if code == "11012" else "분기순이익", 40 if code == "11011" else 10, "" if code == "11011" else 30)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "pipeline/data").mkdir(parents=True)
            target = root / "pipeline/data/000001_2026Q3_e2e_enriched.json"
            target.write_text("{}")
            with mock.patch.object(ft, "ROOT", root), mock.patch.object(ft, "DartClient", Fake), \
                    mock.patch("sys.argv", ["x", "--stocks", "000001"]), mock.patch("builtins.print"):
                ft.main()
            app = json.loads(target.read_text())["L1_timeseries"]
            self.assertEqual([len(app), app[0]["period"]], [7, "2025Q1"])
            for div in ("CFS", "OFS"):
                hist = json.loads((root / f"pipeline/data/ledger/000001_{div}.json").read_text())
                self.assertEqual(len(hist), 12)
                self.assertTrue(all(r["net_income"] is not None for r in hist))


if __name__ == "__main__":
    unittest.main()
