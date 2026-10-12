"""Initial public-feed discovery pass. No article-page scraping or AI."""
import datetime as dt
import json
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from collector.__main__ import db,fetch,now,parse_feed,screen,store

ROOT=Path(__file__).resolve().parents[1]
def collect_feed(c,name,address,google=False):
 run=c.execute('INSERT INTO runs(source,started_at,status) VALUES(?,?,?)',(name,now(),'running')).lastrowid;c.commit()
 counts={'discovered':0,'stored':0,'general_classified':0,'invalid':0}
 try:
  body=fetch(address)
  if google:
   root=ET.fromstring(body)
   items=[]
   for node in root.findall('./channel/item'):
    # Discovery metadata only: Google link is not a verified publisher article URL.
    items.append(dict(url=node.findtext('link'),publisher=node.findtext('source') or name,title=node.findtext('title'),published_at=node.findtext('pubDate'),excerpt='',language='th',rights_basis='Public RSS discovery metadata; full-text/storage rights not verified',provenance=address))
  else:
   items=list(parse_feed(body,dict(name=name,feed_url=address,rights_basis='Public RSS supplied metadata for local pilot; no full article text or redistribution license asserted')))
  for item in items:
   counts['discovered']+=1
   if screen(item['title']+' '+item.get('excerpt',''))[0]=='general': counts['general_classified']+=1
   # Preserve only headline/date/link for this first acquisition pass.
   item['excerpt']=''
   try:
    result=store(c,item)
    if result in ('inserted','updated'): counts['stored']+=1
   except (ValueError,TypeError): counts['invalid']+=1
  c.execute('UPDATE runs SET finished_at=?,status=?,detail=? WHERE id=?',(now(),'success',json.dumps(counts),run));c.commit()
  return dict(source=name,url=address,status='success',**counts)
 except Exception as e:
  c.rollback();c.execute('UPDATE runs SET finished_at=?,status=?,detail=? WHERE id=?',(now(),'failed',str(e),run));c.commit()
  return dict(source=name,url=address,status='failed',error=str(e))

def main():
 c=db(str(ROOT/'data/news.sqlite3'));results=[]
 query='"การท่าเรือ" OR "แหลมฉบัง" OR "ท่าเรือกรุงเทพ"'
 # Yearly windows bound requests; Google results are capped and not exhaustive.
 for year in range(2015,dt.datetime.now().year+1):
  q=f'{query} after:{year}-01-01 before:{year+1}-01-01'
  address='https://news.google.com/rss/search?'+urllib.parse.urlencode(dict(q=q,hl='th',gl='TH',ceid='TH:th'))
  r=collect_feed(c,f'Thai archive discovery {year}',address,True);results.append(r);print(json.dumps(r,ensure_ascii=False),flush=True)
  if r['status']=='failed' and ('403' in r.get('error','') or 'Tunnel' in r.get('error','')): break
  time.sleep(1)
 # Thai PBS publishes headline/date metadata in its current news sitemap.
 address='https://www.thaipbs.or.th/sitemap/sitemap_news.xml'
 try:
  root=ET.fromstring(fetch(address));counts={'discovered':0,'stored':0,'invalid':0}
  ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9','n':'http://www.google.com/schemas/sitemap-news/0.9'}
  for entry in root.findall('s:url',ns):
   item=dict(url=entry.findtext('s:loc',namespaces=ns),publisher='Thai PBS',title=entry.findtext('n:news/n:title',namespaces=ns),published_at=entry.findtext('n:news/n:publication_date',namespaces=ns),language='th',excerpt='',rights_basis='Public news sitemap discovery metadata; no full-text rights asserted',provenance=address)
   counts['discovered']+=1
   try:
    if store(c,item) in ('inserted','updated'):counts['stored']+=1
   except (ValueError,TypeError):counts['invalid']+=1
  c.commit();results.append(dict(source='Thai PBS news sitemap',status='success',**counts))
 except Exception as e:results.append(dict(source='Thai PBS news sitemap',status='failed',error=str(e)))
 for name,address in [('BBC World','https://feeds.bbci.co.uk/news/world/rss.xml'),('BBC Business','https://feeds.bbci.co.uk/news/business/rss.xml'),('Bangkok Post Business','https://www.bangkokpost.com/rss/data/business.xml'),('NYT World','https://rss.nytimes.com/services/xml/rss/nyt/World.xml')]:
  r=collect_feed(c,name,address);results.append(r);print(json.dumps(r,ensure_ascii=False),flush=True)
 output=ROOT/'downloads'/'data';output.mkdir(parents=True,exist_ok=True)
 (ROOT/'downloads'/'reports').mkdir(parents=True,exist_ok=True)
 with (output/'collected-news.jsonl').open('w',encoding='utf-8') as f:
  for row in c.execute('SELECT * FROM articles ORDER BY published_at'): f.write(json.dumps(dict(row),ensure_ascii=False)+'\n')
 report=dict(retrieved_at=now(),requested_start='2015-01-01',requested_end=now()[:10],complete_archive=False,method='Public feed/sitemap discovery metadata only; no article-page scraping',results=results,observed_coverage=[dict(r) for r in c.execute('SELECT publisher,substr(published_at,1,4) year,count(*) records FROM articles GROUP BY publisher,year')])
 (ROOT/'downloads'/'reports'/'collection-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('Stored records:',c.execute('SELECT count(*) FROM articles').fetchone()[0])
if __name__=='__main__': main()
