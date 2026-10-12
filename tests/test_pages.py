import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from collector.__main__ import db
from collector.pages import extract,enqueue,crawl

BODY=b'<script type="application/ld+json">{"@type":"NewsArticle","headline":"Thai shipping export","datePublished":"2025-02-01T00:00:00Z","description":"Public test excerpt"}</script>'
class PageTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.c=db(str(Path(self.tmp.name)/'db'))
  self.source=dict(name='Fixture',page_hosts=['example.org'],pages_enabled=True,rights_basis='Synthetic fixture')
 def tearDown(self): self.c.close();self.tmp.cleanup()
 def queue(self):
  p=Path(self.tmp.name)/'urls.jsonl';p.write_text(json.dumps(dict(source='Fixture',url='https://example.org/story'))+'\n')
  return enqueue(self.c,p,[self.source])
 def test_metadata_and_paywall(self):
  self.assertEqual(extract(BODY,'https://example.org/story',self.source)['title'],'Thai shipping export')
  with self.assertRaises(ValueError): extract(BODY.replace(b'"headline"',b'"isAccessibleForFree":false,"headline"'),'https://example.org/story',self.source)
 def test_queue_crawl_resume(self):
  self.assertEqual(self.queue(),1);self.assertEqual(self.queue(),0)
  with patch('collector.pages.fetch',side_effect=[b'User-agent: *\nAllow: /',BODY]),patch('collector.pages.time.sleep'):
   self.assertFalse(crawl(self.c,[self.source]))
  with patch('collector.pages.fetch') as request:
   self.assertFalse(crawl(self.c,[self.source]));request.assert_not_called()
  self.assertEqual(self.c.execute('SELECT count(*) FROM articles').fetchone()[0],1)
 def test_robots_denial(self):
  self.queue()
  with patch('collector.pages.fetch',return_value=b'User-agent: *\nDisallow: /'),patch('collector.pages.time.sleep'):
   self.assertTrue(crawl(self.c,[self.source]))
  self.assertEqual(self.c.execute('SELECT count(*) FROM articles').fetchone()[0],0)
  self.assertEqual(self.c.execute('SELECT status FROM page_queue').fetchone()[0],'failed')
