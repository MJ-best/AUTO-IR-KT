import copy
import json
import unittest

from pipeline import ledger, metrics
from pipeline.issues import attribute as at
from pipeline.issues import verify as vf
from pipeline.issues.run import ISSUES, analyze


def doc(code):
    return json.loads((ISSUES / f"{code}.json").read_text())


def claim(**k):
    return {"claim_id": "c", "issue_id": "i", "account": "operating_expense", "amount_krw_m": -100, "recognized_period": "2025Q4", "tax_deductible": True,
            "amount_certainty": "disclosed", "attribution_certainty": "direct", "citation": {"quote": None}, **k}


class TelcoRegression(unittest.TestCase):
    """docs/ISSUE_IMPACT_DESIGN.md 7장의 표."""

    def check(self, code, change, low, high, verdict):
        w = analyze(code)["windows"][0]
        m = w["metrics"]["ROE"]
        r = next(x for x in m["issues"] if x["issue_id"] == w["focus_issue_id"])
        self.assertAlmostEqual(m["change"], change, delta=0.01)
        self.assertEqual((low, high), tuple(None if x is None else round(x) for x in (r["low_share_pct"], r["high_share_pct"])))
        self.assertEqual(w["verdict"]["ROE"], verdict)
        return m, r

    def test_skt(self):
        self.check("017670", -8.72, 55, 55, "강함")

    def test_kt(self):
        m, r = self.check("030200", -2.89, 3, 35, "부분적")
        self.assertEqual(r["high_method"], "top_down")
        land = next(x for x in m["issues"] if x["issue_id"] == "kt-ncp-2025")
        self.assertEqual(round(land["low_share_pct"]), 76)

    def test_lgu(self):
        _, r = self.check("032640", 3.13, None, None, "드러나지 않음")
        self.assertEqual(r["claims_unknown"], ["lgu-breach-usim"])

    def test_parts_add_up_to_change(self):
        for code in ("017670", "030200", "032640"):
            for m in analyze(code)["windows"][0]["metrics"].values():
                for k in ("low_pp", "high_pp"):
                    rest = m["change"] - m["denominator_effect_pp"] - sum(i[k] for i in m["issues"])
                    self.assertTrue(any(abs(rest - x) < 0.001 for x in m["residual_pp"]))

    def test_publish_status_follows_source_check(self):
        want = {"017670": "needs_review", "030200": "needs_review", "032640": "ready"}
        self.assertEqual({c: analyze(c)["publish_status"] for c in want}, want)


class Attribution(unittest.TestCase):
    D = staticmethod(lambda c, m="ROE", b="2025Q4", t="2026Q3": at.claim_delta(c, "operating", m, b, t))

    def test_cost_in_both_windows_does_not_move_change(self):
        self.assertEqual(self.D(claim()), 0.0)

    def test_new_cost_lowers_and_expired_cost_raises(self):
        self.assertAlmostEqual(self.D(claim(recognized_period="2026Q1")), -73.6)
        self.assertAlmostEqual(self.D(claim(recognized_period="2025Q1")), 73.6)

    def test_non_deductible_fine(self):
        c = claim(recognized_period="2026Q1", tax_deductible=False)
        self.assertEqual(at.claim_delta(c, "non_operating", "ROE", "2025Q4", "2026Q3"), -100)
        self.assertEqual(at.claim_delta(c, "non_operating", "ROI", "2025Q4", "2026Q3"), 0.0)

    def test_unknown_amount_or_partial_overlap_is_none_not_zero(self):
        self.assertIsNone(self.D(claim(recognized_period="2026Q1", amount_krw_m=None)))
        self.assertIsNone(self.D(claim(recognized_period=["2025Q3", "2025Q4"])))

    def test_superseded_claim_is_dropped(self):
        old, new = claim(), claim(claim_id="n", supersedes="c")
        self.assertEqual(at.active([old, new]), [new])

    def test_range_order_with_uncertain_offset(self):
        s = {"net_income": {p: 100.0 for p in metrics.window("2025Q4") + metrics.window("2026Q3")}}
        s["net_income"]["2026Q2"] = 0.0
        s["operating_income"] = s["net_income"]
        s["total_equity"] = s["total_debt"] = {"2025Q4": 1000.0, "2026Q3": 1000.0}
        d = {"issues": [{"issue_id": "i", "type": "security_incident", "title": "t"}],
             "claims": [claim(recognized_period="2026Q2"), claim(claim_id="r", account="provision_reversal", amount_krw_m=60, recognized_period="2026Q3", amount_certainty="press")]}
        r = at.attribute(s, d, "2025Q4", "2026Q3")["metrics"]["ROE"]["issues"][0]
        self.assertAlmostEqual(r["low_pp"], -2.944)
        self.assertAlmostEqual(r["high_pp"], -7.36)


class Verification(unittest.TestCase):
    def test_korean_amounts(self):
        for text, want in (("과징금 539억7900만원을", 53979), ("영업이익은 1조732억원", 1073200), ("454,143백만원", 454143), ("약 0.2조원", 200000)):
            self.assertAlmostEqual(vf.amounts_in(text)[0], want, msg=text)

    def test_citation_gate(self):
        c = claim(amount_krw_m=-53979, citation={"quote": "KT에 과징금 539억7900만원을 부과"})
        self.assertIsNone(vf.check_citation(c, "위원회는 KT에  과징금\n539억7900만원을 부과했다"))
        self.assertEqual(vf.check_citation(c, "다른 글"), "인용문이 원문에 없음")
        self.assertEqual(vf.check_citation({**c, "amount_krw_m": -99999}, c["citation"]["quote"]), "금액이 인용문에 없음")
        self.assertEqual(vf.check_citation(claim(), None), "원문 미대조")
        table = claim(amount_krw_m=-134799, citation={"quote": "과징금 134,799", "quote_unit": "백만원"})
        self.assertIsNone(vf.check_citation(table, "잡손실 과징금 134,799 전기"))

    def test_stored_check_is_void_when_quote_changes(self):
        c = claim(amount_krw_m=-53979, citation={"quote": "과징금 53,979백만원", "verified_quote": "과징금 53,979백만원"})
        self.assertIsNone(vf.check_citation(c, None))
        c["citation"]["quote"] = "과징금 53,979백만원을"
        self.assertEqual(vf.check_citation(c, None), "원문 미대조")

    def gates(self, mutate):
        d = copy.deepcopy(doc("030200"))
        mutate(d)
        return {(f["claim_id"], f["gate"]) for f in vf.check_claims(d, ledger.load("030200").series())}

    def test_gates_catch_bad_claims(self):
        fine = lambda d: next(c for c in d["claims"] if c["claim_id"] == "kt-breach-fine")
        self.assertIn(("kt-breach-fine", "unit"), self.gates(lambda d: fine(d).update(amount_krw_m=-10**9)))
        self.assertIn(("kt-breach-fine", "timing"), self.gates(lambda d: fine(d).update(recognized_period="2025Q1")))
        self.assertIn(("kt-breach-fine", "account"), self.gates(lambda d: fine(d).update(account="oci")))
        self.assertIn(("dup", "duplicate"), self.gates(lambda d: d["claims"].append({**fine(d), "claim_id": "dup"})))

    def test_playbook_accounts_have_known_effect(self):
        files = sorted(at.PLAYBOOKS.glob("*.json"))
        self.assertEqual(len(files), 8)
        for f in files:
            for c in at.playbook(f.stem)["channels"]:
                self.assertIn(c["effect"], {"operating", "non_operating", "balance_sheet", "note"})

    def test_blocked_ledger_gives_no_verdict(self):
        s = ledger.load("017670").series()
        a = at.attribute(s, doc("017670"), "2025Q1", "2025Q4")
        self.assertEqual(vf.verdict(a, "ROE", doc("017670")["issues"][0], s, True), "판단 보류")


if __name__ == "__main__":
    unittest.main()
