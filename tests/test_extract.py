import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline.issues import extract as ex
from pipeline.issues import filing
from pipeline.issues.review import accept
from pipeline.issues.run import ISSUES
from pipeline.issues.verify import amounts_in, check_citation

AXIS = "_ifrs-full_ConsolidatedAndSeparateFinancialStatementsAxis_ifrs-full_"


def td(text, ctx=None, scope="Consolidated", member=""):
    return f'<TE ACONTEXT="{ctx}{AXIS}{scope}Member{member}">{text}</TE>' if ctx else f"<TD>{text}</TD>"


def table(*rows, unit="백만원"):
    return f"<P>(단위 : {unit})</P><TABLE>" + "".join("<TR>" + "".join(r) + "</TR>" for r in rows) + "</TABLE>"


def run(reports, registered=None):
    """{(연도, 분기 수) 또는 공시 이름: xml} -> 추출 결과"""
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(ex, "RAW", Path(tmp)):
        filings = []
        for i, (key, xml) in enumerate(reports.items()):
            (Path(tmp) / str(i)).mkdir()
            (Path(tmp) / str(i) / "a.xml").write_text(xml, encoding="utf-8")
            filings.append({"rcept_no": str(i), "date": "2025-09-10", "name": str(key), "period": key if isinstance(key, tuple) else None})
        return ex.extract("000000", filings, registered)


EQUITY = table([td("자본총계"), td("1,000,000", "CFY2025eFY")])
PROV = "_ifrs-full_ClassesOfProvisionsAxis_ifrs-full_MiscellaneousOtherProvisionsMember"


class Parsing(unittest.TestCase):
    def test_context(self):
        self.assertEqual(filing.parse_context(f"CFY2026dTQA{AXIS}SeparateMember"), ((2026, 3), True, "OFS", ""))
        self.assertEqual(filing.parse_context(f"PFY2025dHYQ{AXIS}ConsolidatedMember")[:3], ((2025, 2), False, "CFS"))

    def test_units_and_header_years(self):
        row = next(filing.rows(table([td("손상차손"), td("7,161,293", "CFY2025dFY")], unit="천원")))
        self.assertAlmostEqual(row.values[0].amount, 7161.293)
        rows = list(filing.rows(table([td("구분"), td("2025년"), td("2024년")], [td("부동산분양수익"), td("970"), td("83.0"), td("-"), td("-")])))
        self.assertEqual([(v.amount, v.period) for v in rows[0].values], [(970.0, (2025, 4))])

    def test_agenda_dates(self):
        xml = "<TABLE>" + "".join(f"<TR>{r}</TR>" for r in (
            td("제1차") + td("2025.06.25") + td("2025년 3/4분기 거래(안)") + td("원안가결"), td("침해사고 보상(안)") + td("수정가결"))) + "</TABLE>"
        self.assertEqual(list(filing.agenda(xml))[1], ("2025-06-25", "침해사고 보상(안)", "수정가결"))

    def test_korean_amounts(self):
        self.assertEqual(amounts_in("총 5천억원, 22,863,411천원, 13,479,100만 원"), [500000.0, 22863.411, 134791.0])

    def test_profit_totals_are_not_costs(self):
        self.assertEqual(ex.cost_amounts("과징금 부과액 330억원 등으로 순이익은 57.8% 감소한 4,171억원을 기록"), [33000.0])


class Extraction(unittest.TestCase):
    def test_cumulative_becomes_quarterly(self):
        row = lambda n, q: EQUITY + table([td("희망퇴직에 따른 퇴직위로금"), td(n, f"CFY2025d{q}")])
        res = run({(2025, 1): EQUITY, (2025, 2): row("10,000", "HYA"), (2025, 3): row("150,103", "TQA"), (2025, 4): row("159,678", "FY")})
        self.assertEqual({c["recognized_period"]: c["amount_krw_m"] for c in res["claims"]}, {"2025Q2": -10000, "2025Q3": -140103, "2025Q4": -9575})

    def test_renamed_row_is_split_by_three_month_amount(self):
        gain = lambda name, *cells: EQUITY + table([td(name)] + [td(n, f"CFY2026d{q}") for n, q in cells])
        res = run({(2026, 1): gain("유형자산처분이익", ("17,205", "QA")),
                   (2026, 2): gain("유형자산및투자부동산처분이익", ("4,940", "HYQ"), ("22,145", "HYA")),
                   (2026, 3): gain("유형자산및투자부동산처분이익", ("5,116", "TQQ"), ("27,261", "TQA"))})
        self.assertEqual({c["recognized_period"]: c["amount_krw_m"] for c in res["claims"]}, {"2026Q1": 17205, "2026Q2": 4940, "2026Q3": 5116})
        for c in res["claims"]:
            self.assertIsNone(check_citation(c, c["citation"]["quote"]), c)

    def test_three_month_amount_narrows_a_missing_report(self):
        res = run({(2025, 2): EQUITY + table([td("종속기업처분이익"), td("30,000", "CFY2025dHYQ"), td("50,000", "CFY2025dHYA")])})
        self.assertEqual({c["recognized_period"]: c["amount_krw_m"] for c in res["claims"]}, {"2025Q1": 20000, "2025Q2": 30000})

    def test_new_row_without_three_month_amount_is_flagged(self):
        res = run({(2025, 1): EQUITY, (2025, 2): EQUITY + table([td("종속기업처분이익"), td("50,000", "CFY2025dHYA")])})
        self.assertIn("앞 분기 금액이 포함", res["claims"][0]["note"])

    def test_missing_report_is_flagged(self):
        res = run({(2025, 1): EQUITY, (2025, 4): EQUITY + table([td("희망퇴직 비용"), td("50,000", "CFY2025dFY")])})
        self.assertEqual(res["claims"][0]["recognized_period"], ["2025Q2", "2025Q3", "2025Q4"])
        self.assertIn("보고서가 없어", res["claims"][0]["note"])

    def test_same_row_name_in_two_subsidiaries(self):
        def sales(year, *parts):
            return EQUITY + "".join(f"<P>{head}</P>" + table([td("구분"), td(year)], [td("부동산분양수익"), td(n)]) for head, n in parts)
        estate, pfv = "[3] 부동산사업 : ㈜가나에스테이트가. 최근 3사업연도 매출", "○ 다라피에프브이㈜"
        res = run({(2025, 1): sales("2025년 1분기", (estate, "15,000")),
                   (2025, 2): sales("2025년 반기", (estate, "40,000"), (pfv, "878,000")),
                   (2025, 3): sales("2025년 3분기", (estate, "64,000"), (pfv, "970,000"))})
        got = {(c["entity"], str(c["recognized_period"])): c["amount_krw_m"] for c in res["claims"]}
        self.assertEqual(got, {
            ("가나에스테이트", "2025Q1"): 15000, ("가나에스테이트", "2025Q2"): 25000, ("가나에스테이트", "2025Q3"): 24000,
            ("다라피에프브이", "['2025Q1', '2025Q2']"): 878000, ("다라피에프브이", "2025Q3"): 92000})

    def test_unnamed_duplicates_are_flagged(self):
        xml = EQUITY + 2 * "{}"
        res = run({(2025, 4): xml.format(*(table([td("구분"), td("2025년")], [td("부동산분양수익"), td(n)]) for n in ("40,000", "900,000")))})
        self.assertIn("섞였을 수", res["claims"][0]["note"])

    def test_duplicates_and_prior_year_collapse(self):
        text = "<P>당기 중 고객정보 유출에 대하여 부과한 과징금 53,979백만원이 포함되어 있습니다.</P>"
        tbl = table([td("잡손실"), td("과징금"), td("53,979", "CFY2025dFY")]) + table([td("잡손실"), td("과징금"), td("53,979", "CFY2025dFY", "Separate")])
        res = run({(2025, 4): EQUITY + text + tbl})
        self.assertEqual([(c["type"], c["amount_krw_m"], c["mentions"]) for c in res["claims"]], [("security_incident", -53979, 2)])

    def test_sanction_date_sets_quarter(self):
        text = "<P>2025. 8. 27. 개인정보보호위원회 시정명령 과징금 53,979백만원</P><P>당기 중 정보 유출로 부과된 과징금 53,979백만원</P>"
        res = run({(2025, 1): EQUITY, (2025, 2): EQUITY, (2025, 3): EQUITY, (2025, 4): EQUITY + text})
        self.assertEqual(res["claims"][0]["recognized_period"], "2025Q3")

    def test_provision_needs_an_issue(self):
        prov = table([td("전입"), td("9", "CFY2025dFY"), td("216,000", "CFY2025dFY", member=PROV)])
        self.assertEqual(run({(2025, 4): EQUITY + prov})["claims"], [])
        res = run({"기타경영사항": "<P>1. 제목 침해사고 고객 보상 2. 내용</P>", (2025, 4): EQUITY + prov})
        self.assertEqual((res["claims"][0]["account"], res["claims"][0]["attribution_certainty"]), ("provision_expense", "inferred"))

    def test_small_items_are_only_counted(self):
        res = run({(2025, 4): EQUITY + table([td("희망퇴직 비용"), td("999", "CFY2025dFY")])})
        self.assertEqual((res["claims"], res["below_materiality"]), ([], 1))

    def test_pending_lawsuit_is_contingent_not_a_cost(self):
        res = run({(2025, 4): EQUITY + "<P>손해배상 소송(소송금액: 8,058,965천원)이 진행 중입니다.</P>"})
        self.assertEqual((res["claims"], round(res["contingent"][0]["amount"])), ([], 8059))


class Review(unittest.TestCase):
    CAND = {"candidate_id": "x", "status": "pending", "registered_claim_id": None, "type": "impairment", "issue_id": "i", "account": "non_operating_expense",
            "amount_krw_m": -500, "recognized_period": "2024Q4", "amount_certainty": "disclosed", "attribution_certainty": "direct",
            "citation": {"rcept_no": "1", "quote": "손상차손 900", "quote_unit": "백만원", "cumulative_krw_m": 900}}

    def test_accept_creates_verified_claim(self):
        doc = {"issues": [], "claims": []}
        accept(doc, self.CAND)
        self.assertEqual((doc["issues"][0]["issue_id"], doc["claims"][0]["amount_krw_m"]), ("i", -500))
        self.assertIsNone(check_citation(doc["claims"][0], None))

    def test_accept_as_separate_issue(self):
        doc = {"issues": [{"issue_id": "i", "type": "impairment"}], "claims": []}
        accept(doc, dict(self.CAND), "j", "다른 손상")
        self.assertEqual([i["issue_id"] for i in doc["issues"]], ["i", "j"])
        self.assertEqual((doc["issues"][1]["title"], doc["claims"][0]["issue_id"]), ("다른 손상", "j"))
        with self.assertRaises(ValueError):
            accept(doc, dict(self.CAND), "i")

    def test_new_candidates_join_the_first_issue_of_a_type(self):
        xml = EQUITY + table([td("구분"), td("2025년")], [td("부동산분양수익"), td("900,000")])
        issues = [{"issue_id": n, "type": "asset_sale", "occurred_period": "2025Q1"} for n in ("first", "second")]
        res = run({(2025, 4): xml}, {"issues": issues, "claims": [], "decisions": []})
        self.assertEqual(res["claims"][0]["issue_id"], "first")

    def test_accept_fills_unknown_amount(self):
        doc = {"issues": [{"issue_id": "i"}], "claims": [{"claim_id": "old", "issue_id": "i", "account": "non_operating_expense", "amount_krw_m": None, "recognized_period": "2024Q4", "citation": {"source_title": "기사"}}]}
        self.assertEqual(accept(doc, self.CAND), "old")
        self.assertEqual((len(doc["claims"]), doc["claims"][0]["amount_krw_m"]), (1, -500))
        self.assertEqual(doc["claims"][0]["supporting_sources"], [{"source_title": "기사"}])


class ThreeTelcos(unittest.TestCase):
    def test_finds_every_registered_claim_backed_by_a_filing(self):
        for code in ("017670", "030200", "032640"):
            # 수집은 2025년 접수분부터라 2024년 이전에 인식된 항목은 사람이 넣는다(entered_by: manual). 그 뒤 항목은 예외 없이 찾아야 한다
            before = lambda c: c.get("entered_by") == "manual" and max([c["recognized_period"]] if isinstance(c["recognized_period"], str) else c["recognized_period"]) < "2024Q1"
            want = {c["claim_id"] for c in json.loads((ISSUES / f"{code}.json").read_text())["claims"] if c["amount_certainty"] == "disclosed" and not before(c)}
            got = {c["registered_claim_id"] for c in json.loads((ex.OUT / f"{code}.json").read_text())["claims"]}
            self.assertLessEqual(want, got, code)


if __name__ == "__main__":
    unittest.main()
