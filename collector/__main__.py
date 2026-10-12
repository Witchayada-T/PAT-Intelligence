import argparse
import datetime as dt
import email.utils
import hashlib
import gzip
import io
import json
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from pathlib import Path

START = '2015-01-01'
USER_AGENT = 'PATIntelligenceCollector/0.1'
from .screening import screen, VERSION

def now():
 return dt.datetime.now(dt.timezone.utc).isoformat()

def date(value):
 try:
  d = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
 except ValueError:
  d = email.utils.parsedate_to_datetime(value)
 if d.tzinfo is None: raise ValueError('Publication timestamp must include timezone')
 return d.astimezone(dt.timezone.utc).isoformat()

def url(value):
 p = urllib.parse.urlsplit(value)
 if p.scheme not in ('http', 'https') or not p.hostname or p.username or p.password:
  raise ValueError('Expected public article URL without credentials')
 return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path, p.query, ''))

def db(path):
 Path(path).parent.mkdir(parents=True, exist_ok=True)
 c = sqlite3.connect(path)
 c.row_factory = sqlite3.Row
 c.executescript('''
 CREATE TABLE IF NOT EXISTS articles(id INTEGER PRIMARY KEY, url TEXT UNIQUE, publisher TEXT, title TEXT, excerpt TEXT, published_at TEXT, retrieved_at TEXT, language TEXT, rights_basis TEXT, provenance TEXT, screening TEXT, reasons TEXT, content_hash TEXT);
 CREATE TABLE IF NOT EXISTS revisions(article_id INTEGER, content_hash TEXT, recorded_at TEXT, title TEXT, excerpt TEXT, UNIQUE(article_id,content_hash));
 CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, source TEXT, started_at TEXT, finished_at TEXT, status TEXT, detail TEXT);
 CREATE TABLE IF NOT EXISTS checkpoints(job TEXT PRIMARY KEY, position INTEGER);
 ''')
 c.execute('CREATE TABLE IF NOT EXISTS screening_version(version TEXT)')
 version=c.execute('SELECT version FROM screening_version').fetchone()
 if not version or version[0]!=VERSION:
  for row in c.execute('SELECT id,title,excerpt FROM articles').fetchall():
   classification,reasons=screen(row['title']+' '+row['excerpt'])
   c.execute('UPDATE articles SET screening=?,reasons=? WHERE id=?',(classification,json.dumps(reasons,ensure_ascii=False),row['id']))
  c.execute('DELETE FROM screening_version');c.execute('INSERT INTO screening_version VALUES(?)',(VERSION,));c.commit()
 return c

def store(c, item):
 required = ('url','publisher','title','published_at','rights_basis','provenance')
 if any(not item.get(k) for k in required): raise ValueError('Missing required provenance/article fields')
 u, published = url(item['url']), date(item['published_at'])
 if not START <= published[:10] <= now()[:10]: return 'outside_window'
 title, excerpt = item['title'], item.get('excerpt','')
 if not isinstance(title,str) or not isinstance(excerpt,str): raise ValueError('Text fields must be strings')
 classification, reasons = screen(title+' '+excerpt)
 digest = hashlib.sha256((title+'\n'+excerpt).encode()).hexdigest()
 previous = c.execute('SELECT id,content_hash FROM articles WHERE url=?',(u,)).fetchone()
 if previous and previous['content_hash'] == digest: return 'duplicate'
 values = (u,item['publisher'],title,excerpt,published,now(),item.get('language') or ('th' if re.search('[\u0e00-\u0e7f]',title+excerpt) else 'und'),item['rights_basis'],item['provenance'],classification,json.dumps(reasons,ensure_ascii=False),digest)
 c.execute('''INSERT INTO articles(url,publisher,title,excerpt,published_at,retrieved_at,language,rights_basis,provenance,screening,reasons,content_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET title=excluded.title,excerpt=excluded.excerpt,retrieved_at=excluded.retrieved_at,screening=excluded.screening,reasons=excluded.reasons,content_hash=excluded.content_hash''',values)
 ident = c.execute('SELECT id FROM articles WHERE url=?',(u,)).fetchone()[0]
 c.execute('INSERT OR IGNORE INTO revisions VALUES(?,?,?,?,?)',(ident,digest,now(),title,excerpt))
 return 'updated' if previous else 'inserted'

def parse_feed(body, source):
 if b'<!DOCTYPE' in body.upper() or b'<!ENTITY' in body.upper(): raise ValueError('XML declarations not supported')
 root = ET.fromstring(body)
 def text(node,name):
  for child in node:
   if child.tag.split('}')[-1] == name: return ''.join(child.itertext()).strip()
  return ''
 for node in root.iter():
  if node.tag.split('}')[-1] not in ('item','entry'): continue
  link = text(node,'link')
  if not link:
   for child in node:
    if child.tag.split('}')[-1]=='link' and child.get('rel','alternate')=='alternate': link=child.get('href','');break
  yield dict(url=link,publisher=source['name'],title=text(node,'title'),excerpt=re.sub('<[^>]*>','',text(node,'description') or text(node,'summary')),published_at=text(node,'pubDate') or text(node,'published') or text(node,'updated'),rights_basis=source['rights_basis'],provenance=source['feed_url'])

def parse_news_sitemap(body,source):
 if b'<!DOCTYPE' in body.upper() or b'<!ENTITY' in body.upper(): raise ValueError('XML declarations not supported')
 root=ET.fromstring(body)
 ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9','n':'http://www.google.com/schemas/sitemap-news/0.9'}
 for entry in root.findall('s:url',ns):
  yield dict(url=entry.findtext('s:loc',namespaces=ns),publisher=source['name'],title=entry.findtext('n:news/n:title',namespaces=ns),published_at=entry.findtext('n:news/n:publication_date',namespaces=ns),excerpt='',language='th',rights_basis=source['rights_basis'],provenance=source['feed_url'])

def fetch(address):
 req=urllib.request.Request(address,headers={'User-Agent':USER_AGENT})
 for attempt in range(3):
  try:
   with urllib.request.urlopen(req,timeout=20) as response:
    body=response.read(5_000_001)
    if len(body)>5_000_000: raise ValueError('Response exceeds 5 MB')
    if response.headers.get('Content-Encoding')=='gzip' or body.startswith(b'\x1f\x8b'):
     with gzip.GzipFile(fileobj=io.BytesIO(body)) as compressed:body=compressed.read(5_000_001)
     if len(body)>5_000_000:raise ValueError('Decompressed response exceeds 5 MB')
    return body
  except urllib.error.HTTPError as e:
   if e.code not in (429,500,502,503,504) or attempt==2: raise
   time.sleep(2**attempt)
  except urllib.error.URLError:
   if attempt==2: raise
   time.sleep(2**attempt)

def collect(c, sources):
 failed=False
 summary={'inserted':0,'updated':0,'duplicate':0,'outside_window':0,'disabled_sources':0,'failed_sources':0}
 for source in sorted(sources,key=lambda s:s.get('priority',100)):
  if source.get('kind') in ('reference','indicator_reference'):continue
  run=c.execute('INSERT INTO runs(source,started_at,status) VALUES(?,?,?)',(source['name'],now(),'running')).lastrowid;c.commit()
  try:
   if not source.get('enabled'):
    status, detail='disabled','Pending endpoint and rights verification';summary['disabled_sources']+=1
   else:
    if not source.get('rights_basis') or not source.get('feed_url'): raise ValueError('Feed and rights basis required')
    endpoint=source['feed_url']
    if urllib.parse.urlsplit(endpoint).scheme!='https': raise ValueError('Feed requires HTTPS')
    robots=urllib.robotparser.RobotFileParser()
    p=urllib.parse.urlsplit(endpoint)
    robots.parse(fetch(urllib.parse.urlunsplit((p.scheme,p.netloc,'/robots.txt','',''))).decode().splitlines())
    if not robots.can_fetch(USER_AGENT,endpoint): raise ValueError('robots.txt disallows collection')
    counts={}
    parser=parse_news_sitemap if source.get('type')=='news_sitemap' else parse_feed
    for item in parser(fetch(endpoint),source):
     if source.get('metadata_only'):item['excerpt']=''
     result=store(c,item);counts[result]=counts.get(result,0)+1
    status,detail='success',json.dumps(counts)
    for key,value in counts.items():summary[key]=summary.get(key,0)+value
   c.execute('UPDATE runs SET finished_at=?,status=?,detail=? WHERE id=?',(now(),status,detail,run));c.commit()
  except Exception as e:
   c.rollback();failed=True;summary['failed_sources']+=1
   c.execute('UPDATE runs SET finished_at=?,status=?,detail=? WHERE id=?',(now(),'failed',str(e),run));c.commit()
 print(json.dumps(summary,ensure_ascii=False))
 return failed

def import_archive(c,path):
 # Content hash pins checkpoint to this exact export, preventing accidental skips.
 job=str(Path(path).resolve())+':'+hashlib.sha256(Path(path).read_bytes()).hexdigest()
 row=c.execute('SELECT position FROM checkpoints WHERE job=?',(job,)).fetchone();position=row[0] if row else 0
 counts={}
 with open(path,encoding='utf-8') as f:
  for line_number,line in enumerate(f,1):
   if line_number<=position: continue
   item=json.loads(line);result=store(c,item)
   c.execute('INSERT INTO checkpoints VALUES(?,?) ON CONFLICT(job) DO UPDATE SET position=excluded.position',(job,line_number));c.commit()
   counts[result]=counts.get(result,0)+1
 return counts

def main():
 p=argparse.ArgumentParser(description='PAT news collection; no AI or financial scoring')
 p.add_argument('--db',default='data/news.sqlite3')
 commands=p.add_subparsers(dest='command',required=True)
 for command in ('collect','watch'):
  sub=commands.add_parser(command);sub.add_argument('--sources',default='config/sources.json')
 sub=commands.add_parser('import');sub.add_argument('file')
 sub=commands.add_parser('enqueue');sub.add_argument('file');sub.add_argument('--sources',default='config/sources.json')
 sub=commands.add_parser('crawl');sub.add_argument('--sources',default='config/sources.json');sub.add_argument('--limit',type=int,default=20)
 sub=commands.add_parser('search');sub.add_argument('query');sub.add_argument('--limit',type=int,default=50)
 sub=commands.add_parser('list');sub.add_argument('--query',default='');sub.add_argument('--page',type=int,default=1);sub.add_argument('--scope',choices=['relevant','general','maritime','all'],default='relevant')
 sub=commands.add_parser('brief');sub.add_argument('--day')
 commands.add_parser('indicators')
 commands.add_parser('refresh-indicators')
 commands.add_parser('assessments')
 sub=commands.add_parser('assess');sub.add_argument('--input',required=True)
 commands.add_parser('status')
 args=p.parse_args();c=db(args.db)
 if args.command in ('enqueue','crawl'):
  from .pages import enqueue,crawl
  sources=json.loads(Path(args.sources).read_text())
  if args.command=='enqueue': print(json.dumps({'queued':enqueue(c,args.file,sources)}))
  else: raise SystemExit(1 if crawl(c,sources,max(1,min(args.limit,100))) else 0)
 elif args.command=='import': print(json.dumps(import_archive(c,args.file)))
 elif args.command=='indicators':
  from .indicators import listing
  print(json.dumps(dict(items=listing(c)),ensure_ascii=False))
 elif args.command=='refresh-indicators':
  from .indicators import refresh
  result=refresh(c);print(json.dumps(result,ensure_ascii=False))
  if any(r['status']=='failed' for r in result):raise SystemExit(1)
 elif args.command=='assessments':
  from .analysis import listing
  print(json.dumps(listing(c),ensure_ascii=False))
 elif args.command=='assess':
  from .analysis import generate,review
  request=json.loads(Path(args.input).read_text(encoding='utf-8'))
  try:
   if request['action']=='generate':ident=generate(c,int(request['article_id']),request.get('context',''))
   elif request['action']=='review':ident=review(c,int(request['id']),request['reviewer'],request['payload'],request['status'],request.get('context',''))
   else:raise ValueError('Invalid action')
   print(json.dumps(dict(id=ident)))
  except (ValueError,KeyError) as e:
   print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
 elif args.command=='brief':
  from .briefing import daily
  print(json.dumps(daily(c,args.day),ensure_ascii=False))
 elif args.command=='list':
  term='%'+args.query+'%';page=max(1,args.page)
  predicate={'relevant':"screening IN ('direct','industry_candidate')",'general':"screening='general'",'maritime':"screening!='general' AND (screening='direct' OR reasons LIKE '%การเดินเรือ%' OR reasons LIKE '%ค่าระวาง%' OR reasons LIKE '%ท่าเรือ%' OR reasons LIKE '%เส้นทางเดินเรือ%')",'all':'1=1'}[args.scope]
  where='('+predicate+') AND (title LIKE ? OR excerpt LIKE ?)'
  total=c.execute('SELECT count(*) FROM articles WHERE '+where,(term,term)).fetchone()[0]
  rows=c.execute('SELECT * FROM articles WHERE '+where+' ORDER BY (language="th") DESC,published_at DESC LIMIT 20 OFFSET ?',(term,term,(page-1)*20))
  print(json.dumps(dict(items=[dict(r) for r in rows],total=total,page=page,page_size=20),ensure_ascii=False))
 elif args.command=='search':
  rows=c.execute('SELECT * FROM articles WHERE title LIKE ? OR excerpt LIKE ? ORDER BY (language="th") DESC,published_at DESC LIMIT ?',('%'+args.query+'%','%'+args.query+'%',min(500,max(1,args.limit))))
  print(json.dumps([dict(r) for r in rows],ensure_ascii=False,indent=2))
 elif args.command=='status':
  print(json.dumps({'coverage_is_complete':False,'observed_records_by_publisher_year':[dict(r) for r in c.execute('SELECT publisher,substr(published_at,1,4) year,count(*) records FROM articles GROUP BY publisher,year')],'runs':[dict(r) for r in c.execute('SELECT * FROM runs ORDER BY id DESC LIMIT 30')]},ensure_ascii=False,indent=2))
 else:
  sources=json.loads(Path(args.sources).read_text())
  while True:
   failed=collect(c,sources)
   if args.command=='collect': raise SystemExit(1 if failed else 0)
   time.sleep(1800)

if __name__=='__main__': main()
