"""계열사 용역비 자료가 최신이고, 역할의 합이 총액과 맞고, 화면과 연결되는지 확인한다."""
import json
import re
import unittest
from pathlib import Path

from pipeline import service_costs as sc

WEB = Path(__file__).resolve().parents[1] / "web"


class ServiceCosts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((WEB / "data" / "service_costs.json").read_text(encoding="utf-8"))

    def test_file_is_up_to_date(self):
        self.assertEqual(self.data, json.loads(json.dumps(sc.build())), "python3 -m pipeline.service_costs 를 다시 실행")

    def test_roles_add_up_and_leave_no_negative_rest(self):
        for c in self.data["companies"].values():
            for p in sc.PERIODS:
                self.assertAlmostEqual(sum(r[p] for r in c["roles"]), c["total"][p], delta=4, msg=f"{c['name']} {p}")
                self.assertTrue(all(r[p] >= 0 for r in c["roles"]), f"{c['name']} {p}")

    def test_labor_never_exceeds_the_amount_paid(self):
        for c in self.data["companies"].values():
            for a in c["affiliates"]:
                if a["labor"] is not None:
                    self.assertLess(a["labor"], a["2025"], a["name"])
                    self.assertRegex(a["rcept_no"], r"^\d{14}$", a["name"])

    def test_script_uses_ids_that_exist_in_the_page(self):
        html, js = ((WEB / f).read_text(encoding="utf-8") for f in ("index.html", "service.js"))
        ids = set(re.findall(r'\$\("([\w-]+)"\)', js))
        self.assertGreater(len(ids), 6)
        for i in ids:
            self.assertIn(f'id="{i}"', html)


if __name__ == "__main__":
    unittest.main()
