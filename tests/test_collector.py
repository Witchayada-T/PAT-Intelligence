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
 def test_excluded_topics_are_not_stored(self):
  self.assertEqual(store(self.c,dict(self.item,url='https://example.org/sport',title='Football sports results')),'excluded')
  self.assertEqual(self.c.execute("SELECT count(*) FROM articles WHERE url='https://example.org/sport'").fetchone()[0],0)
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

class SitemapTests(unittest.TestCase):
 def test_news_sitemap_preserves_thai_and_publication_time(self):
  from collector.__main__ import parse_news_sitemap
  body='''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:n="http://www.google.com/schemas/sitemap-news/0.9"><url><loc>https://example.org/news</loc><n:news><n:title>ข่าวแหลมฉบัง</n:title><n:publication_date>2025-01-01T08:00:00+07:00</n:publication_date></n:news></url></urlset>'''.encode()
  item=next(parse_news_sitemap(body,dict(name='Fixture',rights_basis='Test',feed_url='https://example.org/sitemap')))
  self.assertEqual(item['title'],'ข่าวแหลมฉบัง')
  self.assertEqual(item['published_at'],'2025-01-01T08:00:00+07:00')
  self.assertEqual(item['excerpt'],'')
 def test_gzip_response_supported_for_robots(self):
  import gzip
  from unittest.mock import patch
  from collector.__main__ import fetch
  class Response:
   headers={'Content-Encoding':'gzip'}
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self,limit):return gzip.compress(b'User-agent: *\nAllow: /')
  with patch('urllib.request.urlopen',return_value=Response()):
   self.assertEqual(fetch('https://example.org/robots.txt'),b'User-agent: *\nAllow: /')
 def test_thaigov_policy_sitemap_and_page_metadata(self):
  from collector.__main__ import parse_thaigov_policy_sitemap,parse_thaigov_policy_page
  sitemap=b'''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.thaigov.go.th/th/home</loc><lastmod>2026-10-14T04:21:22Z</lastmod></url><url><loc>https://www.thaigov.go.th/th/government-policy/read/207</loc><lastmod>2026-10-14T03:58:15Z</lastmod></url></urlset>'''
  entries=list(parse_thaigov_policy_sitemap(sitemap))
  self.assertEqual(entries,[('https://www.thaigov.go.th/th/government-policy/read/207','2026-10-14T03:58:15Z')])
  page='''<html><head><meta property="og:title" content="รัฐบาลไทย | มาตรการส่งออกและโลจิสติกส์"/></head><body><script>self.__next_f.push([1,"{\\"published_at\\":\\"2026-10-14T10:58:15+07:00\\"}"])</script></body></html>'''.encode()
  item=parse_thaigov_policy_page(page,entries[0][0],dict(name='Royal Thai Government',rights_basis='Public official metadata'))
  self.assertEqual(item['title'],'มาตรการส่งออกและโลจิสติกส์')
  self.assertEqual(item['published_at'],'2026-10-14T10:58:15+07:00')

 def test_thaigov_collection_reuses_unchanged_sitemap_items(self):
  import contextlib,io
  from unittest.mock import patch
  from collector.__main__ import collect
  with tempfile.TemporaryDirectory() as tmp:
   c=db(str(Path(tmp)/'thaigov.db'))
   source=dict(name='Royal Thai Government',enabled=True,type='thaigov_policy_sitemap',feed_url='https://www.thaigov.go.th/sitemap.xml',rights_basis='Public official metadata')
   sitemap=b'''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.thaigov.go.th/th/government-policy/read/207</loc><lastmod>2025-01-01T01:00:00Z</lastmod></url></urlset>'''
   page='''<meta property="og:title" content="รัฐบาลไทย | นโยบายส่งออกและท่าเรือ"><script>{\\"published_at\\":\\"2025-01-01T08:00:00+07:00\\"}</script>'''.encode()
   calls=[]
   def transport(address):
    calls.append(address)
    if address.endswith('/robots.txt'):return b'User-agent: *\nAllow: /'
    if address.endswith('/sitemap.xml'):return sitemap
    return page
   with patch('collector.__main__.fetch',side_effect=transport),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
    self.assertFalse(collect(c,[source]));self.assertFalse(collect(c,[source]))
   self.assertEqual(c.execute("SELECT count(*) FROM articles WHERE publisher='Royal Thai Government'").fetchone()[0],1)
   self.assertEqual(calls.count('https://www.thaigov.go.th/th/government-policy/read/207'),1)
   c.close()
 def test_collection_releases_database_between_article_fetches(self):
  import contextlib,io,sqlite3
  from unittest.mock import patch
  from collector.__main__ import collect
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'concurrent.db';c=db(str(path))
   source=dict(name='Royal Thai Government',enabled=True,type='thaigov_policy_sitemap',feed_url='https://www.thaigov.go.th/sitemap.xml',rights_basis='Public official metadata')
   sitemap=b'''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.thaigov.go.th/th/government-policy/read/207</loc><lastmod>2025-01-02T01:00:00Z</lastmod></url><url><loc>https://www.thaigov.go.th/th/government-policy/read/206</loc><lastmod>2025-01-01T01:00:00Z</lastmod></url></urlset>'''
   probed=[]
   def transport(address):
    if address.endswith('/robots.txt'):return b'User-agent: *\nAllow: /'
    if address.endswith('/sitemap.xml'):return sitemap
    if address.endswith('/206'):
     other=sqlite3.connect(path,timeout=.1)
     try:other.execute('CREATE TABLE IF NOT EXISTS concurrency_probe(id INTEGER)');other.commit();probed.append(True)
     finally:other.close()
    ident=address.rsplit('/',1)[-1]
    return f'''<meta property="og:title" content="รัฐบาลไทย | นโยบายท่าเรือ {ident}"><script>{{\\"published_at\\":\\"2025-01-0{'2' if ident=='207' else '1'}T08:00:00+07:00\\"}}</script>'''.encode()
   with patch('collector.__main__.fetch',side_effect=transport),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
    self.assertFalse(collect(c,[source]))
   self.assertEqual(probed,[True]);self.assertEqual(c.execute('SELECT count(*) FROM articles').fetchone()[0],2);c.close()

class CollectionFailureVisibilityTests(unittest.TestCase):
 def test_success_survives_other_source_failure_with_visible_details(self):
  import contextlib,io,urllib.error
  from unittest.mock import patch
  from collector.__main__ import collect
  with tempfile.TemporaryDirectory() as tmp:
   c=db(str(Path(tmp)/'mixed.db'))
   sources=[dict(name='Working',enabled=True,feed_url='https://working.example/feed',rights_basis='Fixture metadata'),dict(name='Failed',enabled=True,feed_url='https://failed.example/feed',rights_basis='Fixture metadata')]
   def transport(address):
    if 'failed.example' in address:raise urllib.error.URLError('Fixture source unavailable')
    if address.endswith('/robots.txt'):return b'User-agent: *\nAllow: /'
    return b'<rss><channel><item><title>Thai shipping exports</title><link>https://working.example/news</link><pubDate>Wed, 01 Jan 2025 00:00:00 GMT</pubDate></item></channel></rss>'
   stdout=io.StringIO();stderr=io.StringIO()
   with patch('collector.__main__.fetch',side_effect=transport),contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):failed=collect(c,sources)
   summary=json.loads(stdout.getvalue());self.assertTrue(failed);self.assertEqual(summary['inserted'],1);self.assertEqual(summary['checked'],1)
   self.assertEqual(c.execute('SELECT count(*) FROM articles').fetchone()[0],1)
   working=json.loads(c.execute("SELECT detail FROM runs WHERE source='Working'").fetchone()[0]);self.assertEqual(working['checked'],1)
   row=c.execute("SELECT detail FROM runs WHERE source='Failed'").fetchone();self.assertIn('unavailable',row[0])
   self.assertIn('Collecting: Working',stderr.getvalue());c.close()
