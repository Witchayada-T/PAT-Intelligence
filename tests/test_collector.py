import tempfile
import unittest
from pathlib import Path
from collector.__main__ import db,store,screen,parse_feed,import_archive
import json

class CollectorTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.c=db(str(Path(self.tmp.name)/'test.db'))
  self.item=dict(url='https://example.org/story',publisher='Fixture',title='แหลมฉบังปรับการเดินเรือ',published_at='2025-01-01T00:00:00Z',rights_basis='Synthetic test fixture',provenance='test')
 def tearDown(self): self.c.close();self.tmp.cleanup()
 def test_revisions_and_duplicates(self):
  self.assertEqual(store(self.c,self.item),'inserted')
  self.assertEqual(store(self.c,self.item),'duplicate')
  self.assertEqual(store(self.c,dict(self.item,title='แหลมฉบังปรับปรุงข่าว')),'updated')
  self.assertEqual(self.c.execute('SELECT count(*) FROM revisions').fetchone()[0],2)
 def test_window_and_invalid_evidence(self):
  self.assertEqual(store(self.c,dict(self.item,published_at='2014-01-01T00:00:00Z')),'outside_window')
  with self.assertRaises(ValueError): store(self.c,dict(self.item,rights_basis=''))
  with self.assertRaises(ValueError): store(self.c,dict(self.item,published_at='2025-01-01'))
 def test_screening(self):
  self.assertEqual(screen('Thai export tariffs')[0],'industry_candidate')
  self.assertEqual(screen('Sport results')[0],'general')
  self.assertEqual(screen(self.item['title'])[0],'direct')
 def test_feed_and_import_resume(self):
  source=dict(name='Fixture',rights_basis='Test',feed_url='https://example.org/feed')
  body=b'<rss><channel><item><title>Thai shipping</title><link>https://example.org/1</link><pubDate>Wed, 01 Jan 2025 00:00:00 GMT</pubDate></item></channel></rss>'
  self.assertEqual(store(self.c,next(parse_feed(body,source))),'inserted')
  path=Path(self.tmp.name)/'archive.jsonl';path.write_text(json.dumps(self.item)+'\n')
  self.assertEqual(import_archive(self.c,path),{'inserted':1})
  self.assertEqual(import_archive(self.c,path),{})
 def test_xml_entity_rejected(self):
  with self.assertRaises(ValueError): list(parse_feed(b'<!DOCTYPE x><rss/>',{}))

if __name__=='__main__': unittest.main()
