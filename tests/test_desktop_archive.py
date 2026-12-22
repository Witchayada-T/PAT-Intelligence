import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collector.__main__ import db, store
from collector.desktop_archive import ARCHIVES, read_listing, run, key, listing_url
from collector.economy import catalog


class DesktopArchiveTests(unittest.TestCase):
    def setUp(self):
        self.c = db(":memory:")
        self.addCleanup(self.c.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.pat, self.daily, self.pbs = ARCHIVES
        self.record = dict(title={"rendered": "A &amp; B"}, date_gmt="2025-01-02T01:00:00",
                           link="https://www.dailynews.co.th/news/123/")

    def test_skip_untitled_without_skipping_page(self):
        raw = [dict(self.record, title={"rendered": ""}), self.record]
        rows, done = read_listing(self.daily, 1, json.dumps(raw).encode())
        self.assertTrue(done)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "A & B")
        self.assertEqual(rows[0]["topic"], "economy_unspecified")
        self.assertEqual(rows[0]["published_at"], "2025-01-02T01:00:00Z")

    def test_pbs_uses_canonical_and_publication_time(self):
        body = r'totalPage:10,id:42,_id:"ab123",title:"A \"plan\"",canonical:"https://www.thaipbs.or.th/news/content/42",publishTime:"2025-01-01T10:00:00+07:00"'
        rows, done = read_listing(self.pbs, 1, body.encode())
        self.assertFalse(done)
        self.assertEqual(rows[0]["title"], 'A "plan"')
        self.assertEqual(rows[0]["published_at"], "2025-01-01T10:00:00+07:00")
        self.assertTrue(listing_url(ARCHIVES[self.pbs][0], 1).endswith("/economy"))
        with self.assertRaises(ValueError):
            read_listing(self.pbs, 1, body.replace("content/42", "content/99").encode())

    def test_existing_record_and_revision_preserved_on_repeat(self):
        items, _ = read_listing(self.daily, 1, json.dumps([self.record]).encode())
        original = dict(items[0], title="Local title", excerpt="User note", provenance="private")
        store(self.c, original)
        self.c.commit()
        items.append(dict(items[0], url=self.record["link"]+"b"))
        path = self.folder/"desktop-news.jsonl"
        path.write_text("".join(json.dumps(item)+"\n" for item in items))
        for _ in range(2):
            run(self.c, self.folder, [], None, online=False)
        self.assertEqual(tuple(self.c.execute("SELECT title,excerpt FROM articles WHERE id=1").fetchone()),
                         ("Local title", "User note"))
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM revisions").fetchone()[0], 2)
        self.assertEqual(catalog(self.c, 2), "economy_unspecified")
        self.assertEqual(self.c.execute("SELECT added FROM archive_progress").fetchone()[0], 1)
        self.assertEqual(key("https://example.org/a?at_medium=rss"), "https://example.org/a")
        self.assertEqual(key("https://example.org/a?id=2"), "https://example.org/a?id=2")

    @patch("collector.desktop_archive.time.sleep")
    def test_retries_only_failed_page(self, _):
        seen = []
        def fetch(address):
            if address.endswith("robots.txt"):
                return b"User-agent: *\nAllow: /"
            seen.append(address[-1])
            if len(seen) == 2:
                raise OSError("temporary")
            if address.endswith("1"):
                return json.dumps([self.record]*100).encode()
            return json.dumps([dict(self.record, link=self.record["link"]+"b")]).encode()
        sources = [dict(name=self.daily, enabled=True)]
        for _ in range(3):
            run(self.c, self.folder, sources, fetch)
        self.assertEqual(seen, ["1","2","2"])
        self.assertEqual(tuple(self.c.execute("SELECT stage,page,added FROM archive_progress").fetchone()),
                         ("done",2,2))

    def test_newer_feed_time_updates_but_older_does_not_overwrite(self):
        items, _ = read_listing(self.daily, 1, json.dumps([self.record]).encode())
        item = items[0]
        self.assertEqual(store(self.c,item,feed=True),"inserted")
        later = dict(item,published_at="2025-02-01T02:00:00Z")
        self.assertEqual(store(self.c,later,feed=True),"updated")
        self.assertEqual(store(self.c,dict(item,title="Old"),feed=True),"duplicate")
        self.assertEqual(self.c.execute("SELECT title FROM articles").fetchone()[0],item["title"])
