import tempfile,unittest
from pathlib import Path
from collector.__main__ import db
from collector.auth import init as auth_init,create
from collector.actions import listing,mutate

class ActionTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.c=db(str(Path(self.temp.name)/'news.sqlite3'));auth_init(self.c)
  create(self.c,'owneradmin','A secure fixture password','admin');create(self.c,'department','Another secure fixture','user',1)
 def tearDown(self):self.c.close();self.temp.cleanup()
 def test_assignment_owner_submission_and_admin_confirmation(self):
  ident=mutate(self.c,dict(action='create',title='ตรวจปริมาณตู้สินค้า',description='เทียบหลักฐาน',owner_id=2,due_date='2026-10-20',_actor_id=1,_admin=True))
  mutate(self.c,dict(action='update',id=ident,status='in_progress',_actor_id=2,_admin=False))
  mutate(self.c,dict(action='update',id=ident,status='awaiting_review',completion_evidence='รายงานเลขที่ 42',_actor_id=2,_admin=False))
  mutate(self.c,dict(action='update',id=ident,status='completed',completion_evidence='รายงานเลขที่ 42',_actor_id=1,_admin=True))
  item=listing(self.c)['items'][0];self.assertEqual(item['status'],'completed');self.assertEqual(item['confirmed_by'],1);self.assertEqual(len(item['history']),4)
 def test_user_cannot_assign_or_complete(self):
  with self.assertRaises(ValueError):mutate(self.c,dict(action='create',title='x',owner_id=2,due_date='2026-10-20',_actor_id=2,_admin=False))
  ident=mutate(self.c,dict(action='create',title='ตรวจสอบ',owner_id=2,due_date='2026-10-20',_actor_id=1,_admin=True))
  with self.assertRaises(ValueError):mutate(self.c,dict(action='update',id=ident,status='completed',completion_evidence='x',_actor_id=2,_admin=False))
 def test_cancel_requires_reason(self):
  ident=mutate(self.c,dict(action='create',title='ตรวจสอบ',owner_id=2,due_date='2026-10-20',_actor_id=1,_admin=True))
  with self.assertRaises(ValueError):mutate(self.c,dict(action='update',id=ident,status='cancelled',_actor_id=1,_admin=True))
