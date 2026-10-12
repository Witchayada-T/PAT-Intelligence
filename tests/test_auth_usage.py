import datetime as dt,io,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from collector.__main__ import db,store
from collector import auth,assistant
from collector.analysis import generate,usage,current,init,reserve_request
from test_analysis import payload
class AccountsAndUsageTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.c=db(str(Path(self.tmp.name)/'news.db'))
  self.admin=auth.create(self.c,'admin','Long admin password','admin')
  self.user=auth.create(self.c,'user','Long user password',actor_id=self.admin)
  self.item=dict(url='https://example.org/port',publisher='Fixture',title='Shipping freight at Laem Chabang',published_at='2025-01-01T00:00:00Z',rights_basis='Test',provenance='Test')
  store(self.c,self.item);self.c.commit();self.article=self.c.execute('SELECT id FROM articles').fetchone()[0]
 def tearDown(self):self.c.close();self.tmp.cleanup()
 def test_single_admin_and_password_hash(self):
  with self.assertRaises(ValueError):auth.create(self.c,'other','Another long password','admin')
  row=self.c.execute('SELECT * FROM accounts WHERE id=?',(self.admin,)).fetchone();self.assertNotEqual(row['password_hash'],'Long admin password')
  self.assertEqual(auth.login(self.c,'ADMIN','Long admin password')['role'],'admin')
  self.assertNotIn('password_hash',auth.accounts(self.c)['items'][0])
 def test_user_cannot_administer_accounts(self):
  with self.assertRaises(ValueError):auth.change(self.c,self.user,self.admin,enabled=False)
  with self.assertRaises(ValueError):auth.change(self.c,self.admin,self.admin,enabled=False)
  auth.change(self.c,self.admin,self.user,enabled=False)
  with self.assertRaises(ValueError):auth.login(self.c,'user','Long user password')
 def test_lockout_and_password_change(self):
  for _ in range(5):
   with self.assertRaises(ValueError):auth.login(self.c,'user','wrong')
  with self.assertRaises(ValueError):auth.login(self.c,'user','Long user password')
  auth.change(self.c,self.admin,self.user,password='Replacement long password')
  auth.change_own_password(self.c,self.user,'Replacement long password','New user password long')
  self.assertEqual(auth.login(self.c,'user','New user password long')['id'],self.user)
 def test_assistant_packets_and_history_have_owners(self):
  packet=assistant.prepare(self.c,dict(question='Costs?',_user_id=self.user));answer=dict(answer_th='Uncertain',limitations='Headline only',references=[self.item['url']],data_requests=['Fuel data'])
  with self.assertRaises(ValueError):assistant.save(self.c,packet['packet_id'],answer,'Manual',self.admin)
  assistant.save(self.c,packet['packet_id'],answer,'Manual',self.user)
  self.assertEqual(len(assistant.history(self.c,self.user)['items']),1)
  self.assertEqual(assistant.history(self.c,self.admin)['items'],[])
  self.assertEqual(len(assistant.history(self.c,self.admin,True)['items']),1)
 def test_per_user_and_shared_caps_and_no_scraping_calls(self):
  init(self.c);self.assertEqual(usage(self.c)['totals']['attempts'],0)
  with patch.dict(os.environ,{'PAT_GPT_USER_DAILY_LIMIT':'1','PAT_GPT_DAILY_LIMIT':'2'}):
   reserve_request(self.c,owner_id=self.user)
   with self.assertRaises(ValueError):reserve_request(self.c,owner_id=self.user)
   reserve_request(self.c,owner_id=self.admin)
   with self.assertRaises(ValueError):reserve_request(self.c,owner_id=99)
  self.assertEqual(usage(self.c,self.user)['totals']['attempts'],1);self.assertEqual(len(usage(self.c,self.user)['requests']),1)
 def test_actual_provider_usage_saved_for_each_assessment(self):
  response=dict(id='resp_fixture',model='fixture-model',status='completed',usage=dict(input_tokens=123,output_tokens=45,total_tokens=168,input_tokens_details=dict(cached_tokens=10),output_tokens_details=dict(reasoning_tokens=20)),output=[dict(content=[dict(type='output_text',text=json.dumps(payload(self.item['url'])))])])
  with patch.dict(os.environ,{'PAT_GPT_API_KEY':'fixture-only'}),patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps(response).encode())):
   generate(self.c,self.article,owner_id=self.user)
  self.assertEqual(current(self.c)[0]['usage']['total_tokens'],168);self.assertEqual(usage(self.c,self.user)['totals']['input_tokens'],123)
  self.assertEqual(usage(self.c,self.admin)['requests'],[])
 def test_provider_usage_retained_on_invalid_payload(self):
  response=dict(status='completed',usage=dict(input_tokens=9,output_tokens=4,total_tokens=13),output=[dict(content=[dict(type='output_text',text='{}')])])
  with patch.dict(os.environ,{'PAT_GPT_API_KEY':'fixture-only'}),patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps(response).encode())):
   with self.assertRaises(ValueError):generate(self.c,self.article,owner_id=self.user)
  record=usage(self.c,self.user)['requests'][0];self.assertEqual(record['status'],'failed');self.assertEqual(record['total_tokens'],13)
 def test_manual_import_does_not_create_api_usage(self):
  packet=assistant.prepare(self.c,dict(question='Costs?',_user_id=self.user));assistant.save(self.c,packet['packet_id'],dict(answer_th='Draft',limitations='Limited',references=[self.item['url']],data_requests=[]),'Manual',self.user)
  self.assertEqual(usage(self.c)['totals']['attempts'],0)
 def test_admin_approval_preserves_draft_and_publishes_only_current_evidence(self):
  packet=assistant.prepare(self.c,dict(question='Costs?',_user_id=self.user));answer=dict(answer_th='Uncertain',limitations='Headline only',references=[self.item['url']],data_requests=['Fuel data'])
  ident=assistant.save(self.c,packet['packet_id'],answer,'Manual',self.user)
  request=dict(id=ident,status='approved',payload=answer,review_notes='Compared source and identified uncertainty',_reviewer='admin')
  with self.assertRaises(ValueError):assistant.review(self.c,request)
  self.assertEqual(assistant.approved(self.c),[])
  reviewed=assistant.review(self.c,dict(request,_admin=True))
  self.assertEqual(self.c.execute('SELECT status FROM assistant_answers WHERE id=?',(ident,)).fetchone()[0],'draft')
  self.assertEqual(assistant.approved(self.c)[0]['id'],reviewed)
  with self.assertRaises(ValueError):assistant.review(self.c,dict(request,_admin=True))
  store(self.c,dict(self.item,title='Updated shipping report'));self.c.commit();self.assertEqual(assistant.approved(self.c),[])

class FirstAdminTests(unittest.TestCase):
 def test_status_and_sole_admin_bootstrap(self):
  with tempfile.TemporaryDirectory() as tmp:
   c=db(str(Path(tmp)/'news.db'));auth.init(c)
   self.assertFalse(c.execute("SELECT 1 FROM accounts WHERE role='admin'").fetchone())
   auth.create(c,'owner','Fixture owner password','admin')
   with self.assertRaises(ValueError):auth.create(c,'intruder','Fixture other password','admin')
   self.assertEqual(auth.login(c,'owner','Fixture owner password')['role'],'admin');c.close()
