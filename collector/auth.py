"""One administrator and individual users, with local password hashes only."""
import datetime as dt,hashlib,hmac,os,re
ITERATIONS=600000

def init(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password_hash TEXT,salt TEXT,role TEXT,enabled INTEGER DEFAULT 1,failed_attempts INTEGER DEFAULT 0,lock_until TEXT,created_at TEXT);
 CREATE UNIQUE INDEX IF NOT EXISTS sole_admin ON accounts(role) WHERE role='admin';
 CREATE TABLE IF NOT EXISTS account_audit(id INTEGER PRIMARY KEY,actor_id INTEGER,subject_id INTEGER,action TEXT,created_at TEXT);''');c.commit()
 if os.environ.get('PAT_LOCAL_REVIEWER')=='1':
  c.execute("INSERT OR IGNORE INTO accounts(id,username,role,enabled,created_at) VALUES(0,'ผู้ตรวจทานในเครื่อง','local',1,?)",(stamp(),));c.commit()
def stamp():return dt.datetime.now(dt.timezone.utc).isoformat()
def validate_password(password):
 if not isinstance(password,str) or not 12<=len(password)<=200:raise ValueError('Use a password of 12–200 characters')
def digest(password,salt):return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),ITERATIONS).hex()
def create(c,username,password,role='user',actor_id=0):
 init(c);username=username.strip().casefold();validate_password(password)
 if not re.fullmatch(r'[a-z0-9][a-z0-9_.@-]{2,63}',username):raise ValueError('Username: 3–64 ASCII letters/numbers, dot, underscore, @ or hyphen')
 if role not in ('admin','user'):raise ValueError('Invalid role')
 if role=='admin' and c.execute("SELECT 1 FROM accounts WHERE role='admin'").fetchone():raise ValueError('Only one administrator is allowed')
 if c.execute('SELECT 1 FROM accounts WHERE username=?',(username,)).fetchone():raise ValueError('Username already exists')
 salt=os.urandom(16).hex();ident=c.execute('INSERT INTO accounts(username,password_hash,salt,role,created_at) VALUES(?,?,?,?,?)',(username,digest(password,salt),salt,role,stamp())).lastrowid
 c.execute('INSERT INTO account_audit(actor_id,subject_id,action,created_at) VALUES(?,?,?,?)',(actor_id,ident,'create_'+role,stamp()));c.commit();return ident

def login(c,username,password):
 init(c);row=c.execute('SELECT * FROM accounts WHERE username=?',(str(username).strip().casefold(),)).fetchone()
 # Unknown names still incur password hashing; errors never reveal account existence.
 salt=row['salt'] if row else '00'*16
 check=digest(str(password)[:201],salt)
 now=dt.datetime.now(dt.timezone.utc)
 if row and row['lock_until'] and dt.datetime.fromisoformat(row['lock_until'])>now:raise ValueError('Sign-in failed; check credentials or wait before trying again')
 if not row or not row['enabled'] or not hmac.compare_digest(check,row['password_hash']):
  if row:
   until=(now+dt.timedelta(minutes=15)).isoformat()
   c.execute('UPDATE accounts SET failed_attempts=failed_attempts+1,lock_until=CASE WHEN failed_attempts+1>=5 THEN ? ELSE NULL END WHERE id=?',(until,row['id']));c.commit()
  raise ValueError('Sign-in failed; check credentials or wait before trying again')
 c.execute('UPDATE accounts SET failed_attempts=0,lock_until=NULL WHERE id=?',(row['id'],));c.commit()
 return dict(id=row['id'],username=row['username'],role=row['role'])

def accounts(c):
 init(c);return dict(items=[dict(r) for r in c.execute('SELECT id,username,role,enabled,created_at FROM accounts ORDER BY id')])

def change(c,actor_id,target_id,enabled=None,password=None):
 init(c);actor=c.execute('SELECT * FROM accounts WHERE id=?',(int(actor_id),)).fetchone();target=c.execute('SELECT * FROM accounts WHERE id=?',(int(target_id),)).fetchone()
 if not actor or not actor['enabled'] or actor['role']!='admin' or not target:raise ValueError('Administrator access required')
 if target['role']=='admin':raise ValueError('Administrator password changes use the local setup script; admin cannot be disabled')
 if password is not None:
  validate_password(password);salt=os.urandom(16).hex();c.execute('UPDATE accounts SET password_hash=?,salt=?,failed_attempts=0,lock_until=NULL WHERE id=?',(digest(password,salt),salt,target_id));action='reset_password'
 else:
  c.execute('UPDATE accounts SET enabled=? WHERE id=?',(int(bool(enabled)),target_id));action='enable' if enabled else 'disable'
 c.execute('INSERT INTO account_audit(actor_id,subject_id,action,created_at) VALUES(?,?,?,?)',(actor_id,target_id,action,stamp()));c.commit()

def reset_admin(c,password):
 init(c);validate_password(password);row=c.execute("SELECT id FROM accounts WHERE role='admin'").fetchone()
 if not row:raise ValueError('Administrator not yet created')
 salt=os.urandom(16).hex();c.execute('UPDATE accounts SET password_hash=?,salt=?,failed_attempts=0,lock_until=NULL WHERE id=?',(digest(password,salt),salt,row['id']));c.execute('INSERT INTO account_audit(actor_id,subject_id,action,created_at) VALUES(?,?,?,?)',(row['id'],row['id'],'local_admin_reset',stamp()));c.commit()


def change_own_password(c,actor_id,current_password,new_password):
 init(c);row=c.execute('SELECT username FROM accounts WHERE id=?',(int(actor_id),)).fetchone()
 if not row:raise ValueError('Account not found')
 login(c,row['username'],current_password);validate_password(new_password);salt=os.urandom(16).hex()
 c.execute('UPDATE accounts SET password_hash=?,salt=?,failed_attempts=0,lock_until=NULL WHERE id=?',(digest(new_password,salt),salt,actor_id));c.execute('INSERT INTO account_audit(actor_id,subject_id,action,created_at) VALUES(?,?,?,?)',(actor_id,actor_id,'change_password',stamp()));c.commit()
