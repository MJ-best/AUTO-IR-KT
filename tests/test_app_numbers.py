"""화면 IR 자료의 부문·현금·현금전환주기 숫자가 서로 맞고, 누적값이 3개월 값으로 새어 들어가지 않는지 확인한다."""
import json
import unittest
from pathlib import Path

from pipeline.extractors.dart_parser import _yoy, build_l2_from_cumulative, build_l25_subsidiaries_and_orders, extract_trade_balances

ROOT = Path(__file__).resolve().parents[1]
DOCS = {p.name[:6]: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "web/data").glob("*_2026Q3_e2e_enriched.json")}


def table(*rows):
    return "<TABLE>" + "".join("<TR>" + "".join(f"<TD>{c}</TD>" for c in r) + "</TR>" for r in rows) + "</TABLE>"


def lgu_report(cur, prior):
    return "".join(table(["매출액", *rev], ["영업이익", *op]) for rev, op in (cur, prior))


class AppNumbers(unittest.TestCase):
    def test_segments_plus_adjustment_equal_company_total(self):
        self.assertEqual(set(DOCS), {"030200", "017670", "032640"})
        for stock, d in DOCS.items():
            inc, l2 = d["L1_financials"]["income_statement"], d["L2_segments"]
            parts = l2["segments"] + [l2["reconciliation"]["부문간 제거(조정)"]]
            for k in ("revenue_3m", "revenue_ytd", "operating_income_3m", "operating_income_ytd"):
                self.assertEqual(sum(s[k] for s in parts), inc[k], f"{stock} {k}")
            for s in l2["segments"]:
                self.assertTrue(0 < s["revenue_3m"] < s["revenue_ytd"], f"{stock} {s['name']}")

    def test_cash_flow_steps_reach_reported_change(self):
        for stock, d in DOCS.items():
            c = d["L1_financials"]["cash_flow_ytd"]
            self.assertAlmostEqual(c["operating_cf"] + c["investing_cf"] + c["financing_cf"] + c["fx_and_other"], c["net_cash_change"], delta=2, msg=stock)
            self.assertGreater(c["capex_ppe"], 0, stock)

    def test_cash_cycle_uses_displayed_trade_balances(self):
        for stock, d in DOCS.items():
            l1 = d["L1_financials"]
            inc, wc, ccc = l1["income_statement"], l1["working_capital"]["current"], l1["ccc_metrics"]
            self.assertAlmostEqual(wc["receivables"] / inc["revenue_ytd"] * 270, ccc["dso_days"], delta=0.06, msg=stock)
            self.assertAlmostEqual(wc["payables"] / inc["operating_cost_ytd"] * 270, ccc["dpo_days"], delta=0.06, msg=stock)
        self.assertEqual(DOCS["030200"]["L1_financials"]["working_capital"]["current"]["payables"], 1515696)

    def test_annualized_roe_is_not_built_from_rounded_factors(self):
        for stock, d in DOCS.items():
            l1 = d["L1_financials"]
            self.assertAlmostEqual(l1["income_statement"]["net_income_ytd"] * 4 / 3 / l1["balance_sheet"]["total_equity"] * 100, l1["dupont_roe"]["roe_annualized_pct"], delta=0.006, msg=stock)

    def test_subsidiary_breakdown_adds_up(self):
        for s in DOCS["030200"]["L25_subsidiaries"]:
            for total, part in (("revenue_2026_ytd", "rev_2026_ytd"), ("revenue_2025_fy", "rev_2025_fy")):
                self.assertAlmostEqual(sum(b[part] for b in s["breakdown"]), s[total], delta=1, msg=s["entity"])


class Extractors(unittest.TestCase):
    def test_three_months_is_cumulative_minus_previous(self):
        now = lgu_report((["100", "20", "120", "(4)", "(1)", "(5)", "115"], ["9", "(1)", "8", "1", "9"]), (["90", "25", "115", "(4)", "(1)", "(5)", "110"], ["6", "2", "8", "0", "8"]))
        half = lgu_report((["60", "14", "74", "(2)", "(1)", "(3)", "71"], ["5", "1", "6", "0", "6"]), (["55", "15", "70", "(2)", "(1)", "(3)", "67"], ["4", "1", "5", "0", "5"]))
        total = {"revenue_3m": 44, "revenue_ytd": 115, "operating_income_3m": 3, "operating_income_ytd": 9}
        l2 = build_l2_from_cumulative("032640", now, half, total)
        self.assertEqual([(s["revenue_3m"], s["operating_income_3m"], s["operating_income_3m_yoy_label"]) for s in l2["segments"]], [(40, 4, None), (6, -2, "적자전환")])
        self.assertTrue(l2["reconciled_with_l1"])
        self.assertFalse(build_l2_from_cumulative("032640", now, half, {**total, "revenue_3m": 115})["reconciled_with_l1"])
        with self.assertRaises(ValueError):
            build_l2_from_cumulative("032640", now, "<P>표 없음</P>", total)

    def test_trade_balances_leave_out_other_receivables(self):
        ar = lambda a: table(["유동자산", "10", "9"], ["유동자산", "매출채권", "6", a], ["기타채권", "4", "4"])
        ap = lambda a: table(["유동부채", "8"], ["유동부채", "매입채무", a], ["기타채무", "6"])
        self.assertEqual(extract_trade_balances(ar("5") + ar("3") + ap("2") + ap("1")), {"receivables": 5_000_000, "receivables_prior": 3_000_000, "payables": 2_000_000, "payables_prior": 1_000_000})
        self.assertEqual(extract_trade_balances("<P>주석 없음</P>"), {})

    def test_sign_change_has_no_percentage(self):
        self.assertEqual([_yoy(*x) for x in ((5, -2), (-5, 2), (-1, -2), (-3, -2))], [{"pct": None, "label": w} for w in ("흑자전환", "적자전환", "적자축소", "적자확대")])
        self.assertEqual(_yoy(110, 100), {"pct": 10.0, "label": None})

    def test_split_of_grand_total_is_not_added_twice(self):
        xml = "<TITLE>4. 매출 및 수주상황</TITLE><P>○ ㈜케이티지니뮤직</P>" + table(
            ["구분", "매출액", "2026년 3분기"], ["음악", "국내", "7", "7", "7"], ["해외", "2", "2", "2"], ["합계", "9", "9", "9"],
            ["기타", "국내", "1", "1", "1"], ["합계", "1", "1", "1"], ["합 계", "국내", "8", "8", "8"], ["해외", "2", "2", "2"], ["합계", "10", "10", "10"])
        s = build_l25_subsidiaries_and_orders(xml, "x")["subsidiaries"][0]
        self.assertEqual((s["revenue_2026_ytd"], [b["rev_2026_ytd"] for b in s["breakdown"]]), (10, [7, 2, 1]))


if __name__ == "__main__":
    unittest.main()
