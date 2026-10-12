import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from collector.__main__ import db,store
from collector.analysis import generate,review,current,examples,validate,DIMENSIONS

def payload(url):
 return dict(summary_th='ข่าวท่าเรือ',relevant_to_pat=True,relevance_reason='เกี่ยวข้องกับเส้นทางเรือ',citations=[url],impacts=[dict(dimension=d,direction='uncertain',confidence='low',timeframe='unknown',rationale='ข้อมูลหัวข่าวไม่เพียงพอ',assumptions='ต้องตรวจต้นฉบับ',missing_data='ตัวเลขจริง กทท.') for d in DIMENSIONS])
class AnalysisTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.c=db(str(Path(self.temp.name)/'news.db'));self.url='https://example.org/pat'
  self.item=dict(url=self.url,publisher='Fixture',title='แหลมฉบังเพิ่มเส้นทางเดินเรือ',published_at='2025-01-01T00:00:00Z',rights_basis='Test',provenance='Test')
  store(self.c,self.item);self.c.commit();self.id=self.c.execute('SELECT id FROM articles').fetchone()[0]
 def tearDown(self):self.c.close();self.temp.cleanup()
 def test_missing_key_does_not_fabricate_analysis(self):
  with patch.dict(os.environ,{},clear=True):
   with self.assertRaises(ValueError):generate(self.c,self.id)
  self.assertEqual(current(self.c),[])
 def test_approved_examples_and_append_only_review(self):
  ident=generate(self.c,self.id,provider=lambda evidence:payload(self.url));self.assertEqual(examples(self.c),[])
  approved=review(self.c,ident,'Local Reviewer',payload(self.url),'approved','ตรวจแหล่งข่าวและข้อมูลที่เกี่ยวข้องแล้ว')
  self.assertEqual(len(examples(self.c)),1);self.assertEqual(self.c.execute('SELECT status FROM assessments WHERE id=?',(ident,)).fetchone()[0],'draft')
  seen=[]
  generate(self.c,self.id,provider=lambda evidence:(seen.append(evidence) or payload(self.url)))
  self.assertEqual(len(seen[0]['approved_examples']),1);self.assertEqual(examples(self.c),[])
  with self.assertRaises(ValueError):review(self.c,approved,'Reviewer',payload(self.url),'approved','stale version')
 def test_source_changes_invalidate_approval(self):
  ident=generate(self.c,self.id,provider=lambda evidence:payload(self.url));review(self.c,ident,'Reviewer',payload(self.url),'approved','Verified')
  store(self.c,dict(self.item,title='แหลมฉบังแก้ไขข่าว'));self.c.commit();self.assertTrue(current(self.c)[0]['stale']);self.assertEqual(examples(self.c),[])
 def test_citation_and_approval_validation(self):
  with self.assertRaises(ValueError):validate(payload('https://invented.invalid/'),[self.url])
  ident=generate(self.c,self.id,provider=lambda evidence:payload(self.url))
  with self.assertRaises(ValueError):review(self.c,ident,'',payload(self.url),'approved','verified')
  with self.assertRaises(ValueError):review(self.c,ident,'Reviewer',payload(self.url),'approved','')
 def test_budget_stops_provider_call(self):
  with patch.dict(os.environ,{'PAT_GPT_DAILY_LIMIT':'0'}):
   with self.assertRaises(ValueError):generate(self.c,self.id,provider=lambda evidence:self.fail('must not call'))
 def test_responses_request_and_structured_output(self):
  import io
  response=dict(status='completed',output=[dict(content=[dict(type='output_text',text=json.dumps(payload(self.url),ensure_ascii=False))])])
  captured=[]
  def transport(request,timeout):
   captured.append(json.loads(request.data));return io.BytesIO(json.dumps(response).encode())
  with patch.dict(os.environ,{'PAT_GPT_API_KEY':'fixture-key'}),patch('urllib.request.urlopen',side_effect=transport):
   ident=generate(self.c,self.id)
  self.assertEqual(current(self.c)[0]['status'],'draft');self.assertFalse(captured[0]['store']);self.assertEqual(captured[0]['text']['format']['type'],'json_schema');self.assertTrue(current(self.c)[0]['prompt_version'])
