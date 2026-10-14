import unittest
from collector.screening import excluded,screen
class ScopeTests(unittest.TestCase):
 def test_customer_industries(self):
  for title in ['ไทยส่งออกรถยนต์เพิ่มขึ้น','ไทยนำเข้าอิเล็กทรอนิกส์','ส่งออกเคมีภัณฑ์จากไทย','ส่งออกข้าวไทย','ไทยส่งออกยางพารา','Thailand semiconductor exports grow']:
   with self.subTest(title=title):
    classification,reasons=screen(title);self.assertEqual(classification,'industry_candidate');self.assertTrue(any('อุตสาหกรรมลูกค้า' in r for r in reasons))
 def test_irrelevant_headlines_and_substrings(self):
  for title in ['Thai sports team wins trophy','New car review','Celebrity eats Thai food','US actor starts dating','Airport concert opens tonight']:
   with self.subTest(title=title):self.assertEqual(screen(title)[0],'general')
 def test_excluded_topics_use_word_boundaries(self):
  for title in ['Thai sports team wins trophy','ฟุตบอลพรีเมียร์ลีก','เปิดตัว video game ใหม่','ข่าวดาราบันเทิง']:
   with self.subTest(title=title):self.assertTrue(excluded(title))
  self.assertFalse(excluded('Transport logistics and cargo throughput'))
 def test_pat_and_shipping(self):
  self.assertEqual(screen('ท่าเรือแหลมฉบังเปิดเส้นทางใหม่')[0],'direct')
  self.assertEqual(screen('Red Sea shipping routes disrupted')[0],'industry_candidate')
 def test_regional_competitor(self):
  self.assertEqual(screen('Port Klang adds container capacity')[0],'industry_candidate')

class StoredScopeTests(unittest.TestCase):
 def test_existing_database_is_rescreened_and_default_list_excludes_general(self):
  import tempfile,subprocess,json,sys
  from pathlib import Path
  from collector.__main__ import db,store
  with tempfile.TemporaryDirectory() as temp:
   path=str(Path(temp)/'news.sqlite3');c=db(path)
   base=dict(publisher='Fixture',published_at='2025-01-01T00:00:00Z',rights_basis='Test',provenance='Test')
   self.assertEqual(store(c,dict(base,url='https://example.org/general',title='Thai sports team wins')),'excluded')
   store(c,dict(base,url='https://example.org/relevant',title='ไทยส่งออกรถยนต์เพิ่ม'))
   c.execute("UPDATE articles SET screening='industry_candidate' WHERE url='https://example.org/general'")
   c.execute("UPDATE screening_version SET version='old'");c.commit();c.close()
   r=subprocess.run([sys.executable,'-X','utf8','-m','collector','--db',path,'list','--catalog','all'],capture_output=True,check=True)
   result=json.loads(r.stdout);self.assertEqual(result['total'],1);self.assertEqual(result['items'][0]['url'],'https://example.org/relevant')
   r=subprocess.run([sys.executable,'-X','utf8','-m','collector','--db',path,'list','--catalog','all'],capture_output=True,check=True)
   self.assertEqual(json.loads(r.stdout)['total'],1)
