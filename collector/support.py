"""Local evidence imports; parsed rows require explicit human verification."""
import csv,datetime as dt,hashlib,io,json,math,os,shutil,uuid
from pathlib import Path

def init(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS support_documents(id INTEGER PRIMARY KEY,name TEXT,kind TEXT,path TEXT,sha256 TEXT,text TEXT,status TEXT,created_at TEXT);
 CREATE TABLE IF NOT EXISTS performance_metrics(id INTEGER PRIMARY KEY,document_id INTEGER,metric TEXT,value REAL,unit TEXT,period TEXT,source_url TEXT,page TEXT,status TEXT,reviewer TEXT,created_at TEXT,parent_id INTEGER);''');c.commit()

def stamp():return dt.datetime.now(dt.timezone.utc).isoformat()

def parse_rows(path,kind):
 if kind=='csv':return list(csv.DictReader(io.StringIO(Path(path).read_text(encoding='utf-8-sig'))))
 if kind=='xlsx':
  import zipfile
  with zipfile.ZipFile(path) as archive:
   if len(archive.infolist())>1000 or sum(i.file_size for i in archive.infolist())>50000000:raise ValueError('Expanded Excel file too large')
  try:from openpyxl import load_workbook
  except ImportError:raise ValueError('Excel import tools missing. Run Install-Import-Tools.bat.') from None
  workbook=load_workbook(path,read_only=True,data_only=True)
  try:
   rows=iter(workbook.active.values);headers=next(rows,())
   return [dict(zip([str(x).strip() for x in headers],row)) for row in rows if any(v is not None for v in row)]
  finally:workbook.close()
 return []

def import_document(c,path,kind,name,folder):
 init(c)
 if kind not in ('csv','xlsx','pdf'):raise ValueError('Only CSV, XLSX or PDF supported')
 raw=Path(path).read_bytes()
 if not raw or len(raw)>10_000_000:raise ValueError('File must be 1 byte–10 MB')
 text='';rows=[]
 if kind=='pdf':
  try:from pypdf import PdfReader
  except ImportError:raise ValueError('PDF import tools missing. Run Install-Import-Tools.bat.') from None
  reader=PdfReader(path)
  if reader.is_encrypted:raise ValueError('Encrypted PDF not supported')
  if len(reader.pages)>500:raise ValueError('PDF exceeds 500-page limit')
  pages=[page.extract_text() or '' for page in reader.pages]
  if not any(page.strip() for page in pages):raise ValueError('No extractable PDF text; scanned documents need OCR or manual data entry')
  text='\n'.join(f'[page {i+1}] '+text for i,text in enumerate(pages))[:100000]
  if not text.strip():raise ValueError('No extractable PDF text; scanned documents need OCR or manual data entry')
 else:rows=parse_rows(path,kind)
 if len(rows)>5000:raise ValueError('Maximum 5000 spreadsheet rows')
 parsed=[]
 for row in rows:
  if not row.get('metric'):continue
  try:value=float(row.get('value'))
  except (ValueError,TypeError):raise ValueError('Use columns metric,value,unit,period,source_url,page; value must be numeric') from None
  if not math.isfinite(value) or not row.get('unit') or not row.get('period'):raise ValueError('Each numeric row needs unit and reporting period')
  parsed.append((str(row['metric']),value,str(row['unit']),str(row['period']),str(row.get('source_url') or ''),str(row.get('page') or '')))
 destination=Path(folder);destination.mkdir(parents=True,exist_ok=True);file=destination/(uuid.uuid4().hex+'.'+kind);shutil.copyfile(path,file)
 try:
  ident=c.execute('INSERT INTO support_documents(name,kind,path,sha256,text,status,created_at) VALUES(?,?,?,?,?,?,?)',(Path(name.replace('\\','/')).name,kind,str(file),hashlib.sha256(raw).hexdigest(),text,'pending_review',stamp())).lastrowid
  for metric,value,unit,period,url,page in parsed:c.execute('INSERT INTO performance_metrics(document_id,metric,value,unit,period,source_url,page,status,reviewer,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(ident,metric,value,unit,period,url,page,'pending_review','',stamp()))
  c.commit();return ident
 except Exception:c.rollback();file.unlink(missing_ok=True);raise

def save_metric(c,request):
 init(c);value=float(request['value']);metric=request['metric'].strip();unit=request['unit'].strip();period=request['period'].strip();reviewer=request.get('reviewer','').strip();status=request.get('status','pending_review')
 if not math.isfinite(value) or not metric or not unit or not period or status not in ('pending_review','verified','rejected'):raise ValueError('Metric, finite value, unit, period and valid status required')
 if status=='verified' and not reviewer:raise ValueError('Local reviewer name required to verify figures')
 doc=request.get('document_id');url=request.get('source_url','').strip()
 if doc and not c.execute('SELECT id FROM support_documents WHERE id=?',(int(doc),)).fetchone():raise ValueError('Source document not found')
 if not doc and not url:raise ValueError('Source URL or uploaded document required')
 if url:
  from .__main__ import url as validate_url
  url=validate_url(url)
 parent=request.get('id')
 if parent:
  row=c.execute('SELECT * FROM performance_metrics WHERE id=?',(int(parent),)).fetchone()
  if not row:raise ValueError('Metric not found')
  latest=c.execute('SELECT max(id) FROM performance_metrics WHERE metric=? AND period=? AND coalesce(document_id,0)=?',(row['metric'],row['period'],row['document_id'] or 0)).fetchone()[0]
  if latest!=int(parent) or c.execute('SELECT 1 FROM performance_metrics WHERE parent_id=?',(int(parent),)).fetchone():raise ValueError('Metric changed; reload before reviewing')
 ident=c.execute('INSERT INTO performance_metrics(document_id,metric,value,unit,period,source_url,page,status,reviewer,created_at,parent_id) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(doc,metric,value,unit,period,url,request.get('page',''),status,reviewer,stamp(),parent)).lastrowid;c.commit();return ident

def metrics(c,verified=False):
 init(c)
 rows=c.execute('''SELECT m.*,d.name document_name FROM performance_metrics m LEFT JOIN support_documents d ON d.id=m.document_id WHERE NOT EXISTS(SELECT 1 FROM performance_metrics y WHERE y.parent_id=m.id) AND m.id=(SELECT max(x.id) FROM performance_metrics x WHERE x.metric=m.metric AND x.period=m.period AND coalesce(x.document_id,0)=coalesce(m.document_id,0)) ORDER BY m.id DESC LIMIT 100''').fetchall()
 result=[]
 for row in rows:
  r=dict(row)
  if verified and r['status']!='verified':continue
  r['source_ref']=r['source_url'] or '/api/support/file?id='+str(r['document_id']);result.append(r)
 return result

def listing(c):
 init(c)
 return dict(documents=[dict(r) for r in c.execute('SELECT id,name,kind,status,created_at,substr(text,1,10000) preview FROM support_documents ORDER BY id DESC LIMIT 50')],metrics=metrics(c))


def evidence_is_current(c,records):
 current={m['id'] for m in metrics(c,True)}
 return all(m['id'] in current for m in records)
