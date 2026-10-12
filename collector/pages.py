"""Explicit publisher URL queue. Extract public structured metadata, not paywalls."""
import json
import time
import urllib.parse
import urllib.robotparser
from html.parser import HTMLParser
from .__main__ import USER_AGENT, fetch, now, store, url

class Metadata(HTMLParser):
 def __init__(self):
  super().__init__(); self.blocks=[]; self.buffer=None; self.meta={}
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  if tag=='script' and attrs.get('type','').lower()=='application/ld+json': self.buffer=[]
  if tag=='meta': self.meta[attrs.get('property') or attrs.get('name')]=attrs.get('content','')
 def handle_data(self,data):
  if self.buffer is not None: self.buffer.append(data)
 def handle_endtag(self,tag):
  if tag=='script' and self.buffer is not None:
   try: self.blocks.append(json.loads(''.join(self.buffer)))
   except ValueError: pass
   self.buffer=None

def objects(value):
 if isinstance(value,list):
  for child in value: yield from objects(child)
 elif isinstance(value,dict):
  yield value
  if '@graph' in value: yield from objects(value['@graph'])

def extract(body,address,source):
 parser=Metadata();parser.feed(body.decode('utf-8','replace'))
 articles=[]
 for block in parser.blocks:
  for obj in objects(block):
   kinds=obj.get('@type',[]);kinds=[kinds] if isinstance(kinds,str) else kinds
   if any(k in ('NewsArticle','Article','ReportageNewsArticle') for k in kinds): articles.append(obj)
 if len(articles)>1: raise ValueError('Multiple article objects: source-specific adapter needed')
 obj=articles[0] if articles else {}
 if obj.get('isAccessibleForFree') in (False,'False','false'): raise ValueError('Restricted article: skipped')
 # Never reconstruct an article body. Store publisher-provided description only.
 return dict(url=address,publisher=source['name'],title=obj.get('headline') or parser.meta.get('og:title',''),excerpt=obj.get('description') or parser.meta.get('og:description',''),published_at=obj.get('datePublished') or parser.meta.get('article:published_time',''),language=obj.get('inLanguage') or '',rights_basis=source['rights_basis'],provenance=address)

def init_queue(c):
 c.execute('''CREATE TABLE IF NOT EXISTS page_queue(url TEXT PRIMARY KEY,source TEXT,status TEXT DEFAULT 'pending',attempts INTEGER DEFAULT 0,last_attempt TEXT,error TEXT)''');c.commit()

def enqueue(c,path,sources):
 init_queue(c);count=0
 registry={s['name']:s for s in sources}
 with open(path,encoding='utf-8') as f:
  for line in f:
   item=json.loads(line);source=registry[item['source']];address=url(item['url'])
   if urllib.parse.urlsplit(address).scheme!='https' or urllib.parse.urlsplit(address).hostname not in source.get('page_hosts',[]): raise ValueError('URL outside configured HTTPS publisher hosts')
   count+=c.execute('INSERT OR IGNORE INTO page_queue(url,source) VALUES(?,?)',(address,source['name'])).rowcount
 c.commit();return count

def crawl(c,sources,limit=20):
 init_queue(c);failed=False
 for source in sorted(sources,key=lambda s:s.get('priority',100)):
  if not source.get('pages_enabled'): continue
  if not source.get('rights_basis'): raise ValueError('Documented metadata/excerpt rights basis required')
  rows=c.execute("SELECT * FROM page_queue WHERE source=? AND status IN ('pending','failed') ORDER BY url LIMIT ?",(source['name'],limit)).fetchall()
  for row in rows:
   address=row['url'];p=urllib.parse.urlsplit(address)
   try:
    if p.scheme!='https' or p.hostname not in source.get('page_hosts',[]): raise ValueError('Publisher host not permitted')
    robots=urllib.robotparser.RobotFileParser()
    robots.parse(fetch('https://'+p.netloc+'/robots.txt').decode().splitlines())
    if not robots.can_fetch(USER_AGENT,address): raise ValueError('robots.txt disallows this URL')
    result=store(c,extract(fetch(address),address,source))
    c.execute("UPDATE page_queue SET status='done',attempts=attempts+1,last_attempt=?,error=NULL WHERE url=?",(now(),address));c.commit()
    print(json.dumps({'url':address,'result':result},ensure_ascii=False))
   except Exception as e:
    c.rollback();failed=True
    c.execute("UPDATE page_queue SET status='failed',attempts=attempts+1,last_attempt=?,error=? WHERE url=?",(now(),str(e),address));c.commit()
   time.sleep(max(1,source.get('page_delay_seconds',2)))
 return failed
