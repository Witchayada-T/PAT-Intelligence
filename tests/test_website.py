import json
import tempfile
import unittest
from pathlib import Path

from collector.__main__ import db, store
from collector.publication import public_item, update
from scripts.build_website import FILES, build


class PublicWebsite(unittest.TestCase):
    def test_static_build_only_contains_public_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "website"
            out.mkdir()
            (out / "private.csv").write_text("must not ship")
            build(output=out)
            self.assertEqual({p.name for p in out.iterdir()}, set(FILES) | {"archive.js"})
            payload = json.loads((out / "archive.js").read_text(encoding="utf8").split(" = ", 1)[1].rstrip(";\n"))
            self.assertEqual(len(payload["prompts"]), 4)
            for key, prompt in payload["prompts"].items():
                self.assertIn("7–9 ประโยค", prompt)
                self.assertNotIn("ผลกระทบต่อ กทท.", prompt)
                for heading in ("ข่าวนี้เกี่ยวกับอะไร", "ข้อมูลเชิงปริมาณหรือเชิงคุณภาพ", "ผลที่เกิดขึ้นจากข่าว", "ให้งดทั้งหัวข้อและเนื้อหา"):
                    self.assertIn(heading, prompt)
                self.assertEqual("ตารางตรวจความครบถ้วน" in prompt, "-all" in key)
            self.assertNotIn("hosted", payload)
            for name in ("site.js", "index.html", "news.html", "master-prompt.html"):
                content = (out / name).read_text(encoding="utf8")
                for forbidden in ("/review", "/logout", "เข้าสู่ระบบ", "/api/support", "/api/job"):
                    self.assertNotIn(forbidden, content)
            for item in payload["news"]:
                self.assertEqual(set(item), {"title","topic","url","date","source","pat"})
                self.assertTrue(item["date"].endswith("+07:00"))

    def test_publication_is_explicit_and_reversible(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "website"
            build(output=out, hosted=True)
            initial = out / "news.json"
            output = Path(tmp) / "public-links.json"
            c = db(":memory:")
            self.addCleanup(c.close)
            url = "https://www.thaipbs.or.th/news/content/12345"
            store(c, dict(published_at="2024-01-01T20:00:00Z", url=url+"?token=private",
                          title="Shipping", publisher="private", excerpt="private",
                          provenance="private", rights_basis="private"))
            result = update(c, dict(action="publish", id=1, description="ข่าวเรือ"), output, initial)
            self.assertNotIn("private", output.read_text())
            added = next(n for n in result if n["url"] == url)
            self.assertEqual(added["date"], "2024-01-02T03:00:00+07:00")
            self.assertEqual(added["source"], "Thai PBS")
            self.assertEqual(update(c, dict(action="remove", url=url), output, initial),
                             json.loads(initial.read_text(encoding="utf8")))

    def test_public_links_require_known_sources(self):
        for url in ["javascript:alert(1)", "https://user@www.bbc.com/news",
                    "https://example.org/news", "https://www.bbc.com/news?secret=1"]:
            with self.assertRaises(ValueError):
                public_item(dict(url=url, description_th="ข่าว", catalog="energy_costs",
                                 published_at="2024-01-01T20:00:00Z"))
