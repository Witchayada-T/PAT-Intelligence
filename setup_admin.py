"""Run locally before startup; passwords are entered privately, not put in Git."""
import argparse,getpass,sys
from pathlib import Path
from collector.__main__ import db
from collector.auth import init,create,reset_admin
p=argparse.ArgumentParser();p.add_argument('--reset',action='store_true');p.add_argument('--check',action='store_true');args=p.parse_args()
root=Path(__file__).resolve().parent;path=root/'data/news.sqlite3';fresh=not path.exists()
c=db(str(path));init(c)
if fresh and (seed:=root/'seed/collected-news.jsonl').exists():
 import json
 from collector.__main__ import store
 for line in seed.read_text(encoding='utf-8').splitlines():
  if line.strip():store(c,json.loads(line))
 c.commit()
exists=c.execute("SELECT id FROM accounts WHERE role='admin'").fetchone()
if args.check:c.close();sys.exit(0 if exists else 2)
if exists and not args.reset:c.close();sys.exit(0)
print('PAT Intelligence: '+('reset administrator password. Close/restart the application to invalidate sessions.' if args.reset else 'create the sole administrator. Other accounts will be users.'))
try:
 username=input('Admin username (3-64 ASCII characters): ').strip() if not exists else None
 password=getpass.getpass('Password (12+ characters): ');confirm=getpass.getpass('Confirm password: ')
 if password!=confirm:raise ValueError('Passwords do not match')
 if exists:reset_admin(c,password)
 else:create(c,username,password,'admin')
 print('Administrator configured. Keep credentials private.')
except (ValueError,EOFError,KeyboardInterrupt) as e:
 print(str(e) or 'Setup cancelled',file=sys.stderr);sys.exit(1)
finally:c.close()
