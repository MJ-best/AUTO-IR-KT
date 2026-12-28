"""웹앱 원인 추적 자료가 최신이고, 더하면 맞고, 화면과 연결되는지 확인한다."""
import json
import re
import unittest
from pathlib import Path

from pipeline.issues import webapp

WEB = Path(__file__).resolve().parents[1] / "web"


class WebApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {s: json.loads((WEB / "data" / f"{s}_impact.json").read_text(encoding="utf-8")) for s in webapp.STOCKS}

    def test_files_are_up_to_date(self):
        for s, d in self.data.items():
            self.assertEqual(d, json.loads(json.dumps(webapp.build(s))), f"{s}: python3 -m pipeline.issues.webapp 를 다시 실행")

    def test_every_comparison_adds_up(self):
        for s, d in self.data.items():
            q = {x["period"]: x for x in d["quarters"]}
            for key, pair in d["pairs"].items():
                a, b = key.split("|")
                for m, v in pair.items():
                    for i, side in enumerate(("low", "high")):
                        total = q[a][m.lower()] + v["capital"] + v["rest"][i] + sum(r[side] for r in v["issues"].values())
                        self.assertAlmostEqual(total, q[b][m.lower()], delta=0.06, msg=f"{s} {key} {m} {side}")

    def test_links_point_to_existing_issues(self):
        for s, d in self.data.items():
            keys = {i["key"] for i in d["issues"]}
            self.assertLessEqual({c["issue"] for c in d["claims"]} | {x["issue"] for x in d["decisions"]}, keys, s)
            self.assertLessEqual({c["decision"] for c in d["claims"]} - {""}, {x["id"] for x in d["decisions"]}, s)
            self.assertIn(f"{d['base']}|{d['target']}", d["pairs"], s)

    def test_scripts_use_ids_that_exist_in_the_page(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        js = (WEB / "impact.js").read_text(encoding="utf-8")
        ids = set(re.findall(r'\$\("([\w-]+)"\)', js)) | set(re.findall(r'put\("([\w-]+)"', js)) | set(re.findall(r'"(tab-\w+)"', js))
        self.assertGreater(len(ids), 15)
        for i in ids:
            self.assertIn(f'id="{i}"', html)


if __name__ == "__main__":
    unittest.main()
