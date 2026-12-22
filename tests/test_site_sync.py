import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from collector.__main__ import collect, db, store
from collector.site_sync import FEEDS, queue_feed, sync


class DesktopConnection(unittest.TestCase):
    def setUp(self):
        self.conn = db(":memory:")
        self.addCleanup(self.conn.close)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.date = (dt.datetime.now(dt.timezone.utc)-dt.timedelta(minutes=2)).isoformat()
        self.story = dict(title="New port opens", url="https://container-news.com/port/",
                          date=self.date, source="Container News", topic="pat_maritime_logistics")

    def call(self, action="sync", **kwargs):
        return sync(self.conn, self.folder, dict(action=action, **kwargs))

    @patch("collector.site_sync.exchange")
    def test_receive_only_and_preserve_existing_data(self, exchange):
        exchange.return_value = dict(news=[self.story, dict(self.story,url="https://other.example/news")])
        self.assertEqual(self.call()["received"], 1)
        self.assertEqual(self.call()["received"], 0)
        exchange.assert_called_with()
        self.assertEqual(self.conn.execute("SELECT count(*) FROM articles").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM site_queue").fetchone()[0], 0)
        self.assertFalse(self.call("status")["paired"])

    @patch("collector.site_sync.exchange")
    def test_pair_upload_public_feed_retry_and_unlink(self, exchange):
        key = "a"*64
        private = dict(url="https://container-news.com/private/",title="Private",
                       publisher="Container News",excerpt="Private",published_at=self.date,
                       rights_basis="Private",provenance="import")
        store(self.conn, private)
        queue_feed(self.conn, private)
        source = dict(name="Container News", enabled=True, rights_basis="Link",
                      feed_url=FEEDS["Container News"])
        fixture = f"""<rss><channel><item><link>{self.story["url"]}?secret=true</link>
        <title>New port opens</title><description>Private</description>
        <pubDate>{self.date}</pubDate></item></channel></rss>""".encode()
        with patch("collector.__main__.fetch",side_effect=[b"User-agent: *\nAllow: /",fixture]):
            collect(self.conn,[source])
        exchange.side_effect = [dict(received=0), OSError("Offline")]
        self.assertFalse(self.call("pair",key=key)["ok"])
        self.assertTrue(self.call("status")["paired"])
        exchange.side_effect = [dict(received=1,accepted=1,added=1), dict(news=[])]
        self.assertEqual(self.call()["added"], 1)
        sent, auth = exchange.call_args_list[-2].args
        self.assertEqual(auth, key)
        self.assertEqual(len(sent), 1)
        self.assertEqual(set(sent[0]), {"title","date","url","source"})
        self.assertEqual(sent[0]["url"], self.story["url"])
        self.assertNotIn("private", str(sent).lower())
        self.assertFalse(self.call("unlink")["paired"])
        self.assertFalse((self.folder/"owner.patlink").exists())

    @patch("collector.site_sync.exchange")
    def test_rejected_pair(self, exchange):
        exchange.side_effect = OSError("Unauthorized")
        with self.assertRaises(OSError):
            self.call("pair",key="a"*64)
        self.assertFalse(self.call("status")["paired"])

    def test_publisher_does_not_decide_economic_scope(self):
        from collector.economy import init
        cases = [
            ("US lawmakers pass chip export restrictions aimed at China", "", "global_economy"),
            ("สหรัฐฯ จำกัดการส่งออกชิปไปจีน", "", "global_economy"),
            ("Thai exports to China hit a record", "", "thai_economy"),
            ("ธปท. คงอัตราดอกเบี้ย", "", "thai_economy"),
            ("Revenue grows", "The expansion is in Bangkok.", "thai_economy"),
            ("Revenue grows", "Japan reported an increase.", "global_economy"),
            ("Revenue grows", "", "economy_unspecified"),
        ]
        for publisher in ("BBC Business", "Bangkok Post", "Thai PBS", "Container News"):
            for i, (title, excerpt, expected) in enumerate(cases):
                address=f"https://example.org/{publisher.replace(' ', '-')}/{i}"
                store(self.conn,dict(title=title,excerpt=excerpt,publisher=publisher,url=address,
                    rights_basis='fixture',provenance='test',published_at=self.date))
        self.conn.execute("UPDATE article_catalog SET catalog='thai_economy'")
        self.conn.execute("UPDATE module_index SET version='old'")
        init(self.conn)
        for row in self.conn.execute("SELECT url,catalog FROM articles JOIN article_catalog ON article_id=id"):
            self.assertEqual(row['catalog'],cases[int(row['url'].split('/')[-1])][2],row['url'])

    def test_metadata_summary_disambiguates_without_storage(self):
        source=dict(name="BBC Business",enabled=True,rights_basis="Test",
                    feed_url=FEEDS["BBC Business"],metadata_only=True)
        for country,expected in [('Thailand','thai_economy'),('Japan','global_economy')]:
            xml=f"""<rss><channel><item><link>https://www.bbc.com/news/story</link>
            <title>Exports rebound</title><description>Exports from {country} rose.</description>
            <pubDate>{self.date}</pubDate></item></channel></rss>""".encode()
            with patch("collector.__main__.fetch",side_effect=[b"User-agent: *\nAllow: /",xml]):
                self.assertFalse(collect(self.conn,[source]))
            row=self.conn.execute("SELECT excerpt,catalog FROM articles JOIN article_catalog ON article_id=id").fetchone()
            self.assertEqual(tuple(row),('',expected))
        self.assertEqual(self.conn.execute('SELECT count(*) FROM revisions').fetchone()[0],1)

    @patch("collector.site_sync.exchange")
    def test_sync_reclassifies_matching_site_links_only(self, exchange):
        story=dict(self.story,title="Exports rebound",topic="economy_unspecified")
        exchange.return_value=dict(news=[story])
        self.assertEqual(self.call()['received'],1)
        exchange.return_value=dict(news=[dict(story,topic='thai_economy')])
        self.assertEqual(self.call()['received'],0)
        self.assertEqual(self.conn.execute("SELECT catalog FROM article_catalog").fetchone()[0],"thai_economy")
        self.conn.execute("UPDATE articles SET provenance='local import'")
        exchange.return_value=dict(news=[dict(story,topic='global_economy')])
        self.assertEqual(self.call()['received'],0)
        self.assertEqual(self.conn.execute("SELECT catalog FROM article_catalog").fetchone()[0],"thai_economy")
