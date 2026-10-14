"""Append-only internal action tracker for local reviewer or account-backed use."""
import datetime as dt,os
from .__main__ import now

STATUSES = ('assigned', 'in_progress', 'awaiting_review', 'completed', 'cancelled')

def init(c):
 c.executescript('''
 CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY,title TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',owner_id INTEGER NOT NULL,due_date TEXT NOT NULL,status TEXT NOT NULL,completion_evidence TEXT NOT NULL DEFAULT '',cancelled_reason TEXT NOT NULL DEFAULT '',created_by INTEGER NOT NULL,confirmed_by INTEGER,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS action_history(id INTEGER PRIMARY KEY,action_id INTEGER NOT NULL,actor_id INTEGER NOT NULL,status TEXT NOT NULL,note TEXT NOT NULL DEFAULT '',evidence TEXT NOT NULL DEFAULT '',recorded_at TEXT NOT NULL);
 ''');c.commit()

def _account(c,ident):
 row=c.execute('SELECT id,username,role,enabled FROM accounts WHERE id=?',(int(ident),)).fetchone()
 if not row or not row['enabled']:raise ValueError('Action owner account is unavailable')
 return row

def listing(c):
 init(c)
 rows=c.execute('''SELECT a.*,o.username owner_name,creator.username created_by_name,confirmer.username confirmed_by_name FROM actions a JOIN accounts o ON o.id=a.owner_id JOIN accounts creator ON creator.id=a.created_by LEFT JOIN accounts confirmer ON confirmer.id=a.confirmed_by ORDER BY CASE a.status WHEN 'awaiting_review' THEN 0 WHEN 'in_progress' THEN 1 WHEN 'assigned' THEN 2 WHEN 'completed' THEN 3 ELSE 4 END,a.due_date,a.id DESC''').fetchall()
 items=[]
 for row in rows:
  item=dict(row);item['history']=[dict(h) for h in c.execute('''SELECT h.*,u.username actor_name FROM action_history h JOIN accounts u ON u.id=h.actor_id WHERE h.action_id=? ORDER BY h.id DESC''',(row['id'],))];items.append(item)
 owners=[dict(r) for r in c.execute("SELECT id,username FROM accounts WHERE enabled=1"+(" AND id=0" if os.environ.get('PAT_LOCAL_REVIEWER')=='1' else '')+" ORDER BY role='admin' DESC,username")]
 return dict(items=items,owners=owners,statuses=STATUSES)

def mutate(c,request):
 init(c);actor=int(request.get('_actor_id') or 0);admin=bool(request.get('_admin'));_account(c,actor);operation=request.get('action')
 if operation=='create':
  if not admin:raise ValueError('Administrator access required to assign actions')
  title=str(request.get('title') or '').strip();description=str(request.get('description') or '').strip()
  if not title or len(title)>240:raise ValueError('Action title is required (maximum 240 characters)')
  owner=_account(c,request.get('owner_id'))
  try:due=dt.date.fromisoformat(str(request.get('due_date') or ''))
  except ValueError:raise ValueError('Valid due date is required') from None
  stamp=now();ident=c.execute('''INSERT INTO actions(title,description,owner_id,due_date,status,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)''',(title,description,owner['id'],due.isoformat(),'assigned',actor,stamp,stamp)).lastrowid
  c.execute('INSERT INTO action_history(action_id,actor_id,status,note,recorded_at) VALUES(?,?,?,?,?)',(ident,actor,'assigned','Assigned to '+owner['username'],stamp));c.commit();return ident
 if operation!='update':raise ValueError('Unknown action operation')
 ident=int(request.get('id') or 0);row=c.execute('SELECT * FROM actions WHERE id=?',(ident,)).fetchone()
 if not row:raise ValueError('Action not found')
 if not admin and row['owner_id']!=actor:raise ValueError('Only the assigned owner can update this action')
 status=str(request.get('status') or row['status'])
 if status not in STATUSES:raise ValueError('Invalid action status')
 evidence=str(request.get('completion_evidence') or row['completion_evidence']).strip();reason=str(request.get('cancelled_reason') or row['cancelled_reason']).strip()
 if not admin and status not in ('in_progress','awaiting_review'):raise ValueError('Owner can mark work in progress or submit it for review')
 if status=='awaiting_review' and not evidence:raise ValueError('Completion evidence is required before review')
 if status=='completed':
  if not admin:raise ValueError('Assigning administrator must confirm completion')
  if row['status']!='awaiting_review':raise ValueError('Action must be awaiting review before completion')
  if not evidence:raise ValueError('Completion evidence is required')
 if status=='cancelled' and not reason:raise ValueError('Cancellation reason is required')
 title=row['title'];description=row['description'];owner_id=row['owner_id'];due_date=row['due_date']
 if admin:
  title=str(request.get('title') or title).strip();description=str(request.get('description',description)).strip();owner_id=_account(c,request.get('owner_id',owner_id))['id'];due_date=dt.date.fromisoformat(str(request.get('due_date') or due_date)).isoformat()
 stamp=now();confirmed=actor if status=='completed' else row['confirmed_by']
 c.execute('''UPDATE actions SET title=?,description=?,owner_id=?,due_date=?,status=?,completion_evidence=?,cancelled_reason=?,confirmed_by=?,updated_at=? WHERE id=?''',(title,description,owner_id,due_date,status,evidence,reason,confirmed,stamp,ident))
 note=reason if status=='cancelled' else str(request.get('note') or '').strip();c.execute('INSERT INTO action_history(action_id,actor_id,status,note,evidence,recorded_at) VALUES(?,?,?,?,?,?)',(ident,actor,status,note,evidence,stamp));c.commit();return ident
