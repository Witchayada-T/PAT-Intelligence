"""Collect publisher-advertised archive URL metadata; never article bodies."""
import json,re,sys,time
import xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from collector.__main__ import db,fetch,now
ROOT=Path(__file__).resolve().parents[1]
c=db(str(ROOT/'data/news.sqlite3'))
c.executescript('''CREATE TABLE IF NOT EXISTS discovery_urls(url TEXT PRIMARY KEY,publisher TEXT,last_modified TEXT,provenance TEXT,retrieved_at TEXT); CREATE TABLE IF NOT EXISTS archive_windows(url TEXT PRIMARY KEY,status TEXT,records INTEGER,error TEXT);''')
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
index='https://www.thaipbs.or.th/sitemap/sitemap_news_monthly.xml'
root=ET.fromstring(fetch(index));links=[n.text for n in root.findall('s:sitemap/s:loc',ns) if re.search(r'news-(201[5-9]|202[0-6])-\d\d.xml$',n.text or '')]
for number,address in enumerate(links,1):
 previous=c.execute('SELECT status FROM archive_windows WHERE url=?',(address,)).fetchone()
 if previous and previous[0]=='success':continue
 try:
  root=ET.fromstring(fetch(address));count=0
  for entry in root.findall('s:url',ns):
   link=entry.findtext('s:loc',namespaces=ns);modified=entry.findtext('s:lastmod',namespaces=ns)
   if not link or not link.startswith('https://www.thaipbs.or.th/news/'):continue
   c.execute('INSERT OR REPLACE INTO discovery_urls VALUES(?,?,?,?,?)',(link,'Thai PBS',modified,address,now()));count+=1
  c.execute('INSERT OR REPLACE INTO archive_windows VALUES(?,?,?,?)',(address,'success',count,None));c.commit()
  print(number,len(links),address,count,flush=True)
 except Exception as e:
  c.rollback();c.execute('INSERT OR REPLACE INTO archive_windows VALUES(?,?,?,?)',(address,'failed',0,str(e)));c.commit();print(address,str(e),flush=True)
 time.sleep(1)
folder=ROOT/'downloads'/'data';folder.mkdir(parents=True,exist_ok=True)
(ROOT/'downloads'/'reports').mkdir(parents=True,exist_ok=True)
with (folder/'thai-pbs-archive-discovery.jsonl').open('w',encoding='utf-8') as f:
 for row in c.execute('SELECT * FROM discovery_urls ORDER BY last_modified'): f.write(json.dumps(dict(row),ensure_ascii=False)+'\n')
report={'complete_news_archive':False,'note':'URL discovery only, last_modified is not publication date; relevance unknown until article extraction. Only publisher-advertised monthly files included.','requested_start':'2015-01-01','retrieved_at':now(),'discovered_urls':c.execute('SELECT count(*) FROM discovery_urls').fetchone()[0],'windows':[dict(r) for r in c.execute('SELECT * FROM archive_windows ORDER BY url')]}
(ROOT/'downloads'/'reports'/'archive-discovery-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('Discovery URLs',report['discovered_urls'])
