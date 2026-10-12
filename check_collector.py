"""Admin-independent local collector check. No GPT calls or credentials logged."""
import datetime as dt,json,os,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent;os.chdir(root)
needed=['collector/__main__.py','config/sources.json','web/index.html']
missing=[name for name in needed if not (root/name).is_file()]
if missing:
 print('Missing backend files: '+', '.join(missing));raise SystemExit(1)
sources=json.loads((root/'config/sources.json').read_text(encoding='utf-8'))
enabled=[s['name'] for s in sources if s.get('enabled') and s.get('feed_url')]
print('Python:',sys.version.split()[0]);print('App folder:',root);print('Enabled news feeds:',', '.join(enabled) or 'NONE')
print('Running Python collection directly. No website login or AI key is needed. Slow sources may take several minutes.',flush=True)
result=subprocess.run([sys.executable,'-X','utf8','-m','collector','collect'],cwd=root)
status=subprocess.run([sys.executable,'-X','utf8','-m','collector','status'],cwd=root,capture_output=True)
if status.returncode:
 print('Cannot read collector status:',status.stderr.decode('utf-8',errors='replace'));raise SystemExit(1)
data=json.loads(status.stdout)
report=dict(checked_at=dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(),collection_exit_code=result.returncode,enabled_sources=enabled,collection=data)
folder=root/'data';folder.mkdir(exist_ok=True);file=folder/'collector-check.json';file.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('Latest source results:')
for run in data['runs']:
 print(run['source'],run['status'],run.get('detail') or '')
print('Report saved:',file);print('A failed source does not erase successful collections. News feed metadata is separate from full article-body scraping.')
raise SystemExit(result.returncode)
