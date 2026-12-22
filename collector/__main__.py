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
from html.parser import HTMLParser
from pathlib import Path

START = '2015-01-01'
USER_AGENT = 'PATIntelligenceCollector/0.1'
from .screening import excluded,screen,VERSION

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
 c = sqlite3.connect(path,timeout=30)
 c.row_factory = sqlite3.Row
 c.execute('PRAGMA busy_timeout=30000')
 if c.execute('PRAGMA journal_mode').fetchone()[0].casefold()!='wal':c.execute('PRAGMA journal_mode=WAL')
 c.execute('PRAGMA synchronous=NORMAL')
 c.executescript('''
 CREATE TABLE IF NOT EXISTS articles(id INTEGER PRIMARY KEY, url TEXT UNIQUE, publisher TEXT, title TEXT, excerpt TEXT, published_at TEXT, retrieved_at TEXT, language TEXT, rights_basis TEXT, provenance TEXT, screening TEXT, reasons TEXT, content_hash TEXT);
 CREATE TABLE IF NOT EXISTS revisions(article_id INTEGER, content_hash TEXT, recorded_at TEXT, title TEXT, excerpt TEXT, UNIQUE(article_id,content_hash));
 CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, source TEXT, started_at TEXT, finished_at TEXT, status TEXT, detail TEXT);
 CREATE TABLE IF NOT EXISTS site_queue(url TEXT PRIMARY KEY,source TEXT,title TEXT,date TEXT,sent INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS site_status(id INTEGER PRIMARY KEY,detail TEXT);
 CREATE INDEX IF NOT EXISTS articles_by_time ON articles(published_at DESC,id DESC);
 CREATE TABLE IF NOT EXISTS archive_progress(source TEXT PRIMARY KEY,stage TEXT,page INTEGER,added INTEGER,message TEXT,updated INTEGER);
 CREATE TABLE IF NOT EXISTS checkpoints(job TEXT PRIMARY KEY, position INTEGER);
 ''')
 c.execute('CREATE TABLE IF NOT EXISTS screening_version(version TEXT)')
 version=c.execute('SELECT version FROM screening_version').fetchone()
 if not version or version[0]!=VERSION:
  for row in c.execute('SELECT id,title,excerpt FROM articles').fetchall():
   classification,reasons=screen(row['title']+' '+row['excerpt'])
   c.execute('UPDATE articles SET screening=?,reasons=? WHERE id=?',(classification,json.dumps(reasons,ensure_ascii=False),row['id']))
  c.execute('DELETE FROM screening_version');c.execute('INSERT INTO screening_version VALUES(?)',(VERSION,));c.commit()
 from .economy import init as init_modules
 init_modules(c)
 from .auth import init as init_accounts
 init_accounts(c)
 return c

def store(c, item, *, feed=False):
 required = ('url','publisher','title','published_at','rights_basis','provenance')
 if any(not item.get(k) for k in required): raise ValueError('Missing required provenance/article fields')
 u, published = url(item['url']), date(item['published_at'])
 if not START <= published[:10] <= now()[:10]: return 'outside_window'
 title, excerpt = item['title'], item.get('excerpt','')
 if not isinstance(title,str) or not isinstance(excerpt,str): raise ValueError('Text fields must be strings')
 digest = hashlib.sha256((title+'\n'+excerpt).encode()).hexdigest()
 if feed:
  from .desktop_archive import key
  u=key(u)
  if published>now():return 'outside_window'
 previous = c.execute('SELECT id,content_hash,published_at,provenance FROM articles WHERE url=?',(u,)).fetchone()
 if feed and previous:
  if previous['published_at']>published:return 'duplicate'
  if previous['provenance']!=item['provenance'] and previous['published_at']==published:return 'duplicate'
  if previous['content_hash']==digest and previous['published_at']<published:
   c.execute('UPDATE articles SET published_at=?,retrieved_at=? WHERE id=?',(published,now(),previous['id']))
   return 'updated'
 if excluded(title+' '+excerpt):
  if previous:c.execute('INSERT OR REPLACE INTO article_catalog VALUES(?,?)',(previous['id'],'excluded'))
  return 'excluded'
 classification, reasons = screen(title+' '+excerpt)
 if previous and previous['content_hash'] == digest: return 'duplicate'
 values = (u,item['publisher'],title,excerpt,published,now(),item.get('language') or ('th' if re.search('[\u0e00-\u0e7f]',title+excerpt) else 'und'),item['rights_basis'],item['provenance'],classification,json.dumps(reasons,ensure_ascii=False),digest)
 c.execute('''INSERT INTO articles(url,publisher,title,excerpt,published_at,retrieved_at,language,rights_basis,provenance,screening,reasons,content_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET title=excluded.title,excerpt=excluded.excerpt,published_at=excluded.published_at,retrieved_at=excluded.retrieved_at,screening=excluded.screening,reasons=excluded.reasons,content_hash=excluded.content_hash''',values)
 ident = c.execute('SELECT id FROM articles WHERE url=?',(u,)).fetchone()[0]
 c.execute('INSERT OR IGNORE INTO revisions VALUES(?,?,?,?,?)',(ident,digest,now(),title,excerpt))
 from .economy import index_article
 index_article(c,dict(id=ident,title=title,excerpt=excerpt))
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
  yield dict(url=entry.findtext('s:loc',namespaces=ns),publisher=source['name'],title=entry.findtext('n:news/n:title',namespaces=ns),published_at=entry.findtext('n:news/n:publication_date',namespaces=ns),excerpt='',language=entry.findtext('n:news/n:publication/n:language',namespaces=ns) or 'und',rights_basis=source['rights_basis'],provenance=source['feed_url'])

def parse_thaigov_policy_sitemap(body):
 if b'<!DOCTYPE' in body.upper() or b'<!ENTITY' in body.upper(): raise ValueError('XML declarations not supported')
 root=ET.fromstring(body);ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
 for entry in root.findall('s:url',ns):
  address=entry.findtext('s:loc',namespaces=ns) or ''
  if re.fullmatch(r'https://www\.thaigov\.go\.th/th/government-policy/read/\d+',address):
   yield address,entry.findtext('s:lastmod',namespaces=ns) or ''

class ThaiGovMetadata(HTMLParser):
 def __init__(self):super().__init__();self.title=''
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  if tag=='meta' and attrs.get('property')=='og:title':self.title=attrs.get('content','').strip()

def parse_thaigov_policy_page(body,address,source):
 text=body.decode('utf-8','replace');parser=ThaiGovMetadata();parser.feed(text)
 match=re.search(r'\\"published_at\\":\\"([^"\\]+)\\"',text)
 title=re.sub(r'^รัฐบาลไทย\s*\|\s*','',parser.title).strip()
 if not title or not match:raise ValueError('Thai Government policy metadata is incomplete')
 return dict(url=address,publisher=source['name'],title=title,excerpt='',published_at=match.group(1),language='th',rights_basis=source['rights_basis'],provenance=source.get('feed_url',address))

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

def collect(c, sources, depth='standard'):
 limits={'overview':20,'standard':50,'detailed':200,'all':None}
 if depth not in limits:raise ValueError('Invalid collection depth')
 item_limit=limits[depth]
 failed=False
 summary={'depth':depth,'items_per_source_limit':item_limit,'checked':0,'inserted':0,'updated':0,'duplicate':0,'excluded':0,'outside_window':0,'disabled_sources':0,'failed_sources':0}
 for source in sorted(sources,key=lambda s:s.get('priority',100)):
  if source.get('kind') in ('reference','indicator_reference'):continue
  run=c.execute('INSERT INTO runs(source,started_at,status) VALUES(?,?,?)',(source['name'],now(),'running')).lastrowid;c.commit()
  print('Collecting: '+source['name'],file=__import__('sys').stderr,flush=True)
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
    counts={'checked':0}
    if source.get('type')=='thaigov_policy_sitemap':
     entries=parse_thaigov_policy_sitemap(fetch(endpoint))
     for position,(address,lastmod) in enumerate(entries):
      if item_limit is not None and position>=item_limit:break
      counts['checked']+=1;summary['checked']+=1
      previous=c.execute('SELECT retrieved_at FROM articles WHERE url=?',(address,)).fetchone()
      if previous and lastmod and date(lastmod)<=previous['retrieved_at']:
       result='duplicate'
      else:
       result=store(c,parse_thaigov_policy_page(fetch(address),address,source))
      counts[result]=counts.get(result,0)+1
      c.commit()
    else:
     parser=parse_news_sitemap if source.get('type')=='news_sitemap' else parse_feed
     body=fetch(endpoint)
     if source.get('type')=='archive_listing':
      from .desktop_archive import read_listing
      items,_=read_listing(source['name'],1,body)
     else:
      items=list(parser(body,source))
     from .desktop_archive import key
     def published(item):
      try:return date(item['published_at'])
      except (ValueError,TypeError,AttributeError):return ''
     for position,item in enumerate(sorted(items,key=published,reverse=True)):
      if item_limit is not None and position>=item_limit:break
      counts['checked']+=1;summary['checked']+=1
      # Use feed context transiently for metadata-only sources. Persist just the label.
      feed_summary=item.get('excerpt','')[:2000] if source.get('metadata_only') else ''
      if source.get('metadata_only'):item['excerpt']=''
      if not item.get('url') or not item.get('title') or not published(item):
       counts['excluded']=counts.get('excluded',0)+1
       continue
      item['url']=key(item['url'])
      result=store(c,item,feed=True)
      if result in ('inserted','updated','duplicate'):
       if result != 'duplicate' and item.get('topic') and item['topic']!='general':
        c.execute("UPDATE article_catalog SET catalog=? WHERE article_id=(SELECT id FROM articles WHERE url=?) AND catalog='general'", (item['topic'],item['url']))
       if feed_summary:
        from .economy import assign_catalog
        article=c.execute('SELECT id,title,excerpt,screening FROM articles WHERE url=?',(url(item['url']),)).fetchone()
        assign_catalog(c,article,feed_summary)
       from .site_sync import queue_feed
       queue_feed(c,item)
      counts[result]=counts.get(result,0)+1
      c.commit()
    status,detail='success',json.dumps(counts)
    for key,value in counts.items():
     if key!='checked':summary[key]=summary.get(key,0)+value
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
  sub=commands.add_parser(command);sub.add_argument('--sources',default='config/sources.json');sub.add_argument('--modules',default='jetty_port,global_economy');sub.add_argument('--depth',choices=['overview','standard','detailed','all'],default='standard')
 sub=commands.add_parser('desktop-archive');sub.add_argument('--offline',action='store_true')
 sub=commands.add_parser('import');sub.add_argument('file')
 sub=commands.add_parser('enqueue');sub.add_argument('file');sub.add_argument('--sources',default='config/sources.json')
 sub=commands.add_parser('crawl');sub.add_argument('--sources',default='config/sources.json');sub.add_argument('--limit',type=int,default=20)
 sub=commands.add_parser('search');sub.add_argument('query');sub.add_argument('--limit',type=int,default=50)
 sub=commands.add_parser('list');sub.add_argument('--query',default='');sub.add_argument('--page',type=int,default=1);sub.add_argument('--catalog',choices=['pat_maritime_logistics','energy_costs','thai_economy','global_economy','economy_unspecified','policy_announcements','all'],default='pat_maritime_logistics')
 sub=commands.add_parser('brief');sub.add_argument('--day');sub.add_argument('--period',choices=['active','24h','7d','30d','year'],default='active');sub.add_argument('--port',choices=['all','laem_chabang','bangkok','regional'],default='all')
 sub=commands.add_parser('auth');sub.add_argument('--input',required=True)
 sub=commands.add_parser('site-sync');sub.add_argument('--input',required=True)
 sub=commands.add_parser('publication');sub.add_argument('--input',required=True)
 sub=commands.add_parser('assistant');sub.add_argument('--input',required=True)
 sub=commands.add_parser('economy');sub.add_argument('--input',required=True)
 sub=commands.add_parser('support');sub.add_argument('--input',required=True)
 sub=commands.add_parser('actions');sub.add_argument('--input',required=True)
 commands.add_parser('indicators')
 commands.add_parser('refresh-indicators')
 commands.add_parser('assessments')
 sub=commands.add_parser('assess');sub.add_argument('--input',required=True)
 sub=commands.add_parser('usage');sub.add_argument('--owner',type=int)
 commands.add_parser('monitor-due')
 commands.add_parser('status')
 args=p.parse_args();c=db(args.db)
 if args.command in ('enqueue','crawl'):
  from .pages import enqueue,crawl
  sources=json.loads(Path(args.sources).read_text(encoding='utf-8'))
  if args.command=='enqueue': print(json.dumps({'queued':enqueue(c,args.file,sources)}))
  else: raise SystemExit(1 if crawl(c,sources,max(1,min(args.limit,100))) else 0)
 elif args.command=='desktop-archive':
  from .desktop_archive import run
  run(c,'seed',json.loads(Path('config/sources.json').read_text(encoding='utf-8')),fetch,not args.offline)
 elif args.command=='import': print(json.dumps(import_archive(c,args.file)))
 elif args.command=='support':
  from .support import listing,import_document,save_metric,init
  request=json.loads(Path(args.input).read_text(encoding='utf-8'));init(c)
  try:
   if request['action']=='import':result=dict(id=import_document(c,request['path'],request['kind'],request['name'],str(Path(args.db).parent/'support')))
   elif request['action']=='metric':result=dict(id=save_metric(c,request))
   elif request['action']=='file':
    row=c.execute('SELECT path,kind FROM support_documents WHERE id=?',(int(request['id']),)).fetchone()
    if not row:raise ValueError('Document not found')
    if request.get('_verified_only'):
     from .support import metrics
     if not any(m['document_id']==int(request['id']) for m in metrics(c,True)):raise ValueError('No verified evidence for this document')
    result=dict(row)
   else:result=listing(c)
   print(json.dumps(result,ensure_ascii=False))
  except (ValueError,KeyError) as e:print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
 elif args.command=='auth':
  from .auth import login,accounts,create,change,change_own_password
  request=json.loads(Path(args.input).read_text(encoding='utf-8'))
  try:
   action=request['action']
   if action=='status':
    from .auth import init
    init(c);result=dict(setup_needed=not bool(c.execute("SELECT 1 FROM accounts WHERE role='admin'").fetchone()))
   elif action=='bootstrap':
    create(c,request['username'],request['password'],'admin');result=login(c,request['username'],request['password'])
   elif action=='login':result=login(c,request['username'],request['password'])
   elif action=='list':result=accounts(c)
   elif action=='create':
    actor=c.execute("SELECT id FROM accounts WHERE id=? AND role='admin' AND enabled=1",(int(request['_actor_id']),)).fetchone()
    if not actor:raise ValueError('Administrator access required')
    create(c,request['username'],request['password'],'user',actor[0]);result=accounts(c)
   elif action=='change':change(c,request['_actor_id'],request['id'],request.get('enabled'),request.get('password'));result=accounts(c)
   elif action=='password':change_own_password(c,request['_actor_id'],request['current_password'],request['new_password']);result=dict(changed=True)
   else:raise ValueError('Unknown authentication action')
   print(json.dumps(result))
  except (ValueError,KeyError) as e:print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
 elif args.command=='actions':
  from .actions import listing,mutate
  request=json.loads(Path(args.input).read_text(encoding='utf-8'))
  try:
   result=listing(c) if request.get('action')=='list' else dict(id=mutate(c,request))
   print(json.dumps(result,ensure_ascii=False))
  except (ValueError,KeyError,TypeError) as e:print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
 elif args.command=='site-sync':
  from .site_sync import sync
  request=json.loads(Path(args.input).read_text(encoding='utf-8'))
  try:print(json.dumps(sync(c,Path(args.db).parent,request)))
  except (ValueError,OSError,TypeError,AttributeError):raise SystemExit('Site connection failed')
 elif args.command=='publication':
  from .publication import update
  request=json.loads(Path(args.input).read_text(encoding='utf-8'))
  try:
   print(json.dumps(update(c,request,Path(args.db).parent/'public-links.json',Path('dist/website/news.json')),ensure_ascii=False))
  except (KeyError,ValueError,TypeError,AttributeError) as e:
   print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
 elif args.command=='assistant':
  from .assistant import prepare,ask,save,history,settings,configure,review,approved,daily_prompt
  request=json.loads(Path(args.input).read_text(encoding='utf-8'))
  try:
   action=request.get('action','history')
   if action=='prepare':result=prepare(c,request)
   elif action=='daily_prompt':result=daily_prompt(c,request)
   elif action=='highlight_candidates':
    from .assistant import highlight_candidates
    result=highlight_candidates(c,request)
   elif action=='annual_prompt':
    from .annual import annual_prompt
    result=annual_prompt(c,request)
   elif action=='ask':result=dict(id=ask(c,request))
   elif action=='import':result=dict(id=save(c,request['packet_id'],request['payload'],'Manual ChatGPT / user supplied',request.get('_user_id',0)))
   elif action=='approved':result=dict(items=approved(c))
   elif action=='review':result=dict(id=review(c,request))
   elif action=='settings':result=settings(c)
   elif action=='configure':
    if not request.get('_admin'):raise ValueError('Administrator access required')
    result=configure(c,request)
   elif action=='history':result=history(c,request.get('_user_id',0),request.get('_admin',False))
   else:raise ValueError('Unknown assistant action')
   print(json.dumps(result,ensure_ascii=False))
  except (ValueError,KeyError) as e:print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
 elif args.command=='economy':
  from .economy import settings,save_settings,query,make_report,report,prepare_packet,import_report
  request=json.loads(Path(args.input).read_text(encoding='utf-8'))
  try:
   action=request.get('action','query')
   if action=='catalog':result=dict(categories=settings(c)['categories'])
   elif action=='settings':result=settings(c)
   elif action in ('category','monitoring'):save_settings(c,request);result=settings(c)
   elif action=='report':result=report(c,request['id'])
   elif action=='generate':result=dict(id=make_report(c,request))
   elif action=='prepare':result=prepare_packet(c,request)
   elif action=='import_report':result=dict(id=import_report(c,request))
   else:result=query(c,request)
   print(json.dumps(result,ensure_ascii=False))
  except (ValueError,KeyError) as e:print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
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
   if request['action']=='generate':ident=generate(c,int(request['article_id']),request.get('context',''),owner_id=request.get('_user_id',0))
   elif request['action']=='review':ident=review(c,int(request['id']),request['reviewer'],request['payload'],request['status'],request.get('context',''))
   else:raise ValueError('Invalid action')
   print(json.dumps(dict(id=ident)))
  except (ValueError,KeyError) as e:
   print(str(e),file=__import__('sys').stderr);raise SystemExit(1)
 elif args.command=='brief':
  from .briefing import daily
  print(json.dumps(daily(c,args.day,args.period,args.port),ensure_ascii=False))
 elif args.command=='list':
  term='%'+args.query+'%';page=max(1,args.page)
  from .economy import CATALOGS
  visible=tuple(CATALOGS)
  if args.catalog=='all':
   placeholders=','.join('?' for _ in visible);predicate='ac.catalog IN ('+placeholders+')';catalog_params=list(visible)
  else:predicate='ac.catalog=?';catalog_params=[args.catalog]
  where='('+predicate+') AND (a.title LIKE ? OR a.excerpt LIKE ?)'
  params=catalog_params+[term,term]
  total=c.execute('SELECT count(*) FROM articles a JOIN article_catalog ac ON ac.article_id=a.id WHERE '+where,params).fetchone()[0]
  rows=c.execute('SELECT a.*,ac.catalog FROM articles a JOIN article_catalog ac ON ac.article_id=a.id WHERE '+where+' ORDER BY a.published_at DESC,a.id DESC LIMIT 20 OFFSET ?',params+[(page-1)*20])
  items=[]
  for row in rows:
   item=dict(row);item['catalog_label']=CATALOGS[item['catalog']];items.append(item)
  print(json.dumps(dict(items=items,total=total,page=page,page_size=20,catalog=args.catalog,catalogs=CATALOGS),ensure_ascii=False))
 elif args.command=='search':
  rows=c.execute("SELECT a.* FROM articles a JOIN article_catalog ac ON ac.article_id=a.id WHERE ac.catalog!='excluded' AND (a.title LIKE ? OR a.excerpt LIKE ?) ORDER BY a.published_at DESC,a.id DESC LIMIT ?",('%'+args.query+'%','%'+args.query+'%',min(500,max(1,args.limit))))
  print(json.dumps([dict(r) for r in rows],ensure_ascii=False,indent=2))
 elif args.command=='usage':
  from .analysis import usage
  print(json.dumps(usage(c,args.owner),ensure_ascii=False))
 elif args.command=='monitor-due':
  from .economy import due
  print(json.dumps(due(c)))
 elif args.command=='status':
  latest=c.execute("SELECT a.publisher,a.title,a.published_at,a.retrieved_at,a.url FROM articles a JOIN article_catalog ac ON ac.article_id=a.id WHERE ac.catalog IN ('pat_maritime_logistics','energy_costs','thai_economy','global_economy','economy_unspecified','policy_announcements') ORDER BY a.published_at DESC LIMIT 1").fetchone()
  successful=c.execute("SELECT source,finished_at,detail FROM runs WHERE status='success' ORDER BY id DESC LIMIT 1").fetchone()
  catalog_counts={r['catalog']:r['records'] for r in c.execute("SELECT catalog,count(*) records FROM article_catalog WHERE catalog IN ('pat_maritime_logistics','energy_costs','thai_economy','global_economy','economy_unspecified','policy_announcements') GROUP BY catalog")}
  catalog_counts['all']=sum(catalog_counts.values())
  print(json.dumps({'archive_progress':[dict(r) for r in c.execute('SELECT * FROM archive_progress ORDER BY source')],'coverage_is_complete':False,'collector_method':'Python HTTP collection from permitted RSS, news sitemaps and configured public pages','collection_uses_ai':False,'latest_article':dict(latest) if latest else None,'last_successful_collection':dict(successful) if successful else None,'catalog_counts':catalog_counts,'observed_records_by_publisher_year':[dict(r) for r in c.execute("SELECT a.publisher,substr(a.published_at,1,4) year,count(*) records FROM articles a JOIN article_catalog ac ON ac.article_id=a.id WHERE ac.catalog IN ('pat_maritime_logistics','energy_costs','thai_economy','global_economy','economy_unspecified','policy_announcements') GROUP BY a.publisher,year")],'runs':[dict(r) for r in c.execute('SELECT * FROM runs ORDER BY id DESC LIMIT 30')]},ensure_ascii=False,indent=2))
 else:
  sources=json.loads(Path(args.sources).read_text(encoding='utf-8'))
  while True:
   failed=collect(c,sources,args.depth)
   if not failed:
    from .economy import mark_collection
    mark_collection(c,args.modules.split(','))
   if args.command=='collect':raise SystemExit(1 if failed else 0)
   time.sleep(1800)

if __name__=='__main__': main()
