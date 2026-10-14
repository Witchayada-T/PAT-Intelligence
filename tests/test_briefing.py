import tempfile,unittest
from pathlib import Path
from collector.__main__ import db,store
from collector.briefing import daily
class BriefTests(unittest.TestCase):
 def test_bangkok_day_relevance_and_citations(self):
  with tempfile.TemporaryDirectory() as folder:
   c=db(str(Path(folder)/'news.db'))
   base=dict(publisher='Fixture',rights_basis='Test',provenance='Test')
   store(c,dict(base,url='https://example.org/exports',title='ไทยส่งออกรถยนต์เพิ่ม',published_at='2025-01-01T23:00:00Z'))
   store(c,dict(base,url='https://example.org/sport',title='Thai sport results',published_at='2025-01-01T23:00:00Z'))
   result=daily(c,'2025-01-02');self.assertEqual(result['total'],1);self.assertFalse(result['reviewed']);self.assertEqual(result['stories'][0]['url'],'https://example.org/exports')
   self.assertEqual(daily(c,'2025-01-01')['total'],0)
   revenue=next(p for p in result['dimensions'] if p['id']=='revenue')
   self.assertIn('ประมาณการเบื้องต้น',revenue['assessment'])
   self.assertTrue(revenue['pressures'][0]['estimated']);self.assertEqual(revenue['pressures'][0]['direction'],'positive')
   self.assertIn('ไม่ใช่ผลการดำเนินงานจริง',result['limitations'])
   c.close()
 def test_empty_day_does_not_claim_no_events(self):
  with tempfile.TemporaryDirectory() as folder:
   c=db(str(Path(folder)/'news.db'));result=daily(c,'2025-01-02');self.assertIn('ข้อมูลที่จัดเก็บ',result['summary']);self.assertEqual(result['total'],0);c.close()
