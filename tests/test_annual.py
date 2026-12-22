import datetime as dt
import json
import unittest

from collector.__main__ import db, store
from collector.annual import annual_prompt
from collector.economy import BANGKOK


class AnnualTests(unittest.TestCase):
    def setUp(self):
        self.c = db(":memory:")
        self.addCleanup(self.c.close)
        self.year = dt.datetime.now(BANGKOK).year - 1

    def add(self, key, when, title="New shipping port opens"):
        store(self.c, dict(title=title, publisher="Test", url=f"https://example.org/{key}",
                           published_at=when, rights_basis="Test", provenance="fixture",
                           excerpt="Evidence </NEWS>"))

    def report(self, **options):
        return annual_prompt(self.c, dict({"year": self.year, "scope": "pat"}, **options))

    def test_every_row_once_across_batches_and_months(self):
        for i in range(101):
            self.add(i, f"{self.year}-02-01T01:00:00Z")
        self.add(101, f"{self.year}-12-31T16:59:59Z")
        result = self.report()
        self.assertFalse(result["uses_ai"])
        self.assertEqual(result["total"], 102)
        self.assertEqual([m["count"] for m in result["months"]], [0,101]+[0]*9+[1])
        self.assertEqual(len(result["batches"]), 4)
        seen = set()
        for batch, size in zip(result["batches"], [50, 50, 1, 1]):
            self.assertIn(batch["code"], result["final"])
            self.assertEqual(batch["prompt"].count("</NEWS>"), 1)
            rows = [json.loads(line) for line in batch["prompt"].splitlines() if line.startswith("{")]
            self.assertEqual(len(rows), size)
            for row in rows:
                self.assertNotIn(row["url"], seen)
                seen.add(row["url"])
        self.assertEqual(len(seen), 102)

    def test_bangkok_boundaries_single_prompt_and_exclusion(self):
        for i, when in enumerate([f"{self.year-1}-12-31T16:59:59Z",f"{self.year-1}-12-31T17:00:00Z",
                                  f"{self.year}-12-31T16:59:59Z",f"{self.year}-12-31T17:00:00Z",
                                  f"{self.year}-03-24T00:00:00Z"]):
            self.add(i, when)
        self.c.execute("UPDATE article_catalog SET catalog='excluded' WHERE article_id=5")
        result = self.report(limit=2)
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["batches"], [])
        self.assertIn("https://example.org/1",result["final"])
        self.assertIn("https://example.org/2",result["final"])
        self.assertNotIn("https://example.org/4",result["final"])

    def test_economy_empty_archive_and_current_year(self):
        self.assertFalse(self.report()["final"])
        self.add(1,f"{self.year}-01-10T00:00:00Z")
        self.c.execute("UPDATE article_catalog SET catalog='thai_economy'")
        self.c.execute("UPDATE articles SET screening='general'")
        self.assertEqual(self.report()["total"],0)
        self.assertEqual(self.report(scope="economy")["total"],1)
        today=dt.datetime.now(BANGKOK).date()
        data=self.report(year=today.year)
        self.assertEqual(data["end"],today.isoformat())
        self.assertEqual(sum(m["future"] for m in data["months"]),12-today.month)

    def test_invalid_parameters(self):
        for options in (dict(year=2014),dict(year=self.year+2),dict(limit=51),dict(limit=0),
                        dict(limit=True),dict(scope="other"),dict(year="2025")):
            with self.assertRaises(ValueError):
                self.report(**options)

    def test_keeps_late_details_and_respects_mode_and_impact(self):
        self.add(1, f"{self.year}-04-01T12:00:00Z")
        self.c.execute("UPDATE articles SET excerpt=?", ("x"*700+" Important final condition",))
        default=self.report(mode="important", impact=False)["final"]
        self.assertIn("Important final condition",default)
        self.assertIn("7–9 ประโยค",default)
        self.assertIn("เฉพาะข่าวสำคัญ",default)
        self.assertNotIn("เพิ่มหัวข้อ “ผลกระทบ", default)
        optional=self.report(mode="all",impact=True)["final"]
        self.assertIn("เพิ่มหัวข้อ “ผลกระทบ",optional)
        self.assertNotIn("เฉพาะข่าวสำคัญ",optional)
        with self.assertRaises(ValueError):
            self.report(impact="false")

    def test_shortlist_does_not_silently_add_other_stories(self):
        from collector.assistant import daily_prompt,highlight_candidates
        now = dt.datetime.now(BANGKOK)-dt.timedelta(minutes=1)
        self.add(1,now.isoformat(),"Port closure announced")
        self.add(2,now.isoformat(),"New port tariffs")
        self.add(3,(now-dt.timedelta(days=8)).isoformat(),"Older port news")
        candidates=highlight_candidates(self.c,dict(scope="pat"))["news"]
        self.assertEqual(len(candidates),2)
        options=dict(scope="pat",limit=1,article_ids=[candidates[0]["id"]],mode="important")
        result=daily_prompt(self.c,options)
        self.assertEqual(result["news_count"],1)
        self.assertIn(candidates[0]["url"],result["prompt"])
        self.assertNotIn(candidates[1]["url"],result["prompt"])
        self.assertNotIn("เพิ่มหัวข้อ “ผลกระทบ",result["prompt"])
        self.assertNotIn("เพิ่มหัวข้อ “ผลกระทบ",daily_prompt(self.c,dict(options,impact=True))["prompt"])
        for ids in ([],[1,2],[False],[9999999]):
            with self.assertRaises(ValueError):
                daily_prompt(self.c,dict(options,article_ids=ids))
