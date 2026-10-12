"""Published oil observations and explicit freight/port tariff availability."""
import csv,datetime as dt,io,json,math
from .__main__ import fetch,now
SOURCES=[
 dict(id='eppo_th_fuel',label='EPPO · ราคาขายปลีกน้ำมันไทย',unit='THB/litre (แยกชนิดน้ำมัน)',frequency='published retail table',source='https://www.eppo.go.th/data-energy-statistic/energy-price-th/%E0%B8%A3%E0%B8%B2%E0%B8%84%E0%B8%B2%E0%B8%82%E0%B8%B2%E0%B8%A2%E0%B8%9B%E0%B8%9B%E0%B8%A5%E0%B8%B5%E0%B8%81%E0%B8%99%E0%B9%89%E0%B8%B3%E0%B8%A1%E0%B8%B1%E0%B8%99/',meaning='แหล่งไทยลำดับแรก · ต้องตรวจตาราง ชนิดน้ำมัน และวันที่มีผลก่อนดึงราคา · ยังไม่ใช่ราคาน้ำมันเรือ'),
 dict(id='brent',label='Brent · ราคาน้ำมันดิบ',series='DCOILBRENTEU',unit='USD/barrel',frequency='daily',source='https://fred.stlouisfed.org/series/DCOILBRENTEU',endpoint='https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU',meaning='น้ำมันดิบอ้างอิง · ไม่ใช่ราคาน้ำมันเรือหรือราคาจัดซื้อของ กทท.'),
 dict(id='wti',label='WTI · ราคาน้ำมันดิบ',series='DCOILWTICO',unit='USD/barrel',frequency='daily',source='https://fred.stlouisfed.org/series/DCOILWTICO',endpoint='https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILWTICO',meaning='น้ำมันดิบอ้างอิง · ไม่ใช่ต้นทุนจริงของ กทท.'),
 dict(id='tradingeconomics_brent',label='Trading Economics · Brent',unit='ตามนิยามราคาที่หน้าแหล่งข้อมูล',frequency='publisher update',source='https://tradingeconomics.com/commodity/brent-crude-oil',meaning='หน้าเว็บราคาสาธารณะที่เสนอมา · ยังไม่ได้ตรวจข้อมูลและวิธีดึง'),
 dict(id='bloomberg_energy',label='Bloomberg · Energy',unit='ตามสินค้าหรือดัชนี',frequency='publisher update',source='https://www.bloomberg.com/energy',meaning='ข่าวและข้อมูลพลังงานประกอบ · ยังไม่ได้ตรวจราคาและวิธีดึง'),
 dict(id='wci',label='WCI · ค่าระวางตู้สินค้า',unit='USD/40-foot container',frequency='weekly',source='https://www.drewry.co.uk/supply-chain-advisors/supply-chain-expertise/world-container-index-assessed-by-drewry',meaning='ค่าขนส่งทางทะเลอ้างอิง · ต้องตรวจสิทธิและช่องทางข้อมูลก่อนเชื่อม'),
 dict(id='fbx',label='FBX · ค่าระวางตู้สินค้า',unit='USD/40-foot container',frequency='daily',source='https://www.freightos.com/enterprise/terminal/',meaning='อัตราขนส่งตู้สินค้าอ้างอิง · ต้องมีช่องทางข้อมูลที่ได้รับอนุญาต'),
 dict(id='scfi',label='SCFI · ค่าระวางจากเซี่ยงไฮ้',unit='index points',frequency='weekly',source='https://en.sse.net.cn/indices/scfinew.jsp',meaning='ดัชนีค่าระวาง · ต้องตรวจวิธีดึงและสิทธิใช้งาน'),
 dict(id='bunker',label='น้ำมันเรือ / Bunker fuel',unit='USD/metric tonne',frequency='provider-specific',source='https://shipandbunker.com/',meaning='ต้องระบุเกรดและท่าเรือ และใช้ข้อมูลตามสิทธิ · ยังไม่เชื่อม'),
 dict(id='pat_tariffs',label='ค่าภาระท่าเทียบเรือและคลังสินค้า กทท.',unit='ตามประเภทบริการ',frequency='published tariff/contract',source='https://www.port.co.th/',meaning='อัตราบริการตามประกาศ/สัญญา · ยังไม่มีตารางอัตราที่ตรวจสอบแล้ว')]

def init(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS indicator_values(indicator TEXT,observed_at TEXT,value REAL,source TEXT,retrieved_at TEXT,PRIMARY KEY(indicator,observed_at));CREATE TABLE IF NOT EXISTS indicator_runs(id INTEGER PRIMARY KEY,indicator TEXT,retrieved_at TEXT,status TEXT,error TEXT);''');c.commit()

def parse_csv(body,series):
 rows=csv.DictReader(io.StringIO(body.decode('utf-8-sig')))
 if not rows.fieldnames or series not in rows.fieldnames:raise ValueError('Unexpected oil feed schema')
 values=[]
 for row in rows:
  period=row.get('observation_date') or row.get('DATE')
  if not period:raise ValueError('Observation date absent')
  day=dt.date.fromisoformat(period)
  if day>dt.datetime.now(dt.timezone.utc).date():continue
  raw=row.get(series)
  if not raw or raw=='.':continue
  value=float(raw)
  if not math.isfinite(value):raise ValueError('Non-finite observation')
  values.append((period,value))
 if not values:raise ValueError('No published observations in feed')
 return values

def refresh(c,transport=fetch):
 init(c);results=[]
 for source in SOURCES:
  if not source.get('endpoint'):continue
  stamp=now()
  try:
   # Recent window limits network/storage; these are published daily observations.
   start=(dt.datetime.now(dt.timezone.utc).date()-dt.timedelta(days=180)).isoformat()
   values=parse_csv(transport(source['endpoint']+'&cosd='+start),source['series'])
   for period,value in values:c.execute('INSERT OR REPLACE INTO indicator_values VALUES(?,?,?,?,?)',(source['id'],period,value,source['source'],stamp))
   c.execute('INSERT INTO indicator_runs(indicator,retrieved_at,status) VALUES(?,?,?)',(source['id'],stamp,'success'));c.commit();results.append(dict(indicator=source['id'],status='success',observations=len(values)))
  except Exception as e:
   c.rollback();c.execute('INSERT INTO indicator_runs(indicator,retrieved_at,status,error) VALUES(?,?,?,?)',(source['id'],stamp,'failed',str(e)));c.commit();results.append(dict(indicator=source['id'],status='failed',error=str(e)))
 return results

def listing(c):
 init(c);items=[]
 for source in SOURCES:
  record=c.execute('SELECT * FROM indicator_values WHERE indicator=? ORDER BY observed_at DESC LIMIT 1',(source['id'],)).fetchone()
  run=c.execute('SELECT status,error,retrieved_at FROM indicator_runs WHERE indicator=? ORDER BY id DESC LIMIT 1',(source['id'],)).fetchone()
  item=dict(source);item.pop('endpoint',None)
  item.update(value=record['value'] if record else None,observed_at=record['observed_at'] if record else None,retrieved_at=record['retrieved_at'] if record else None,status=('last_fetch_failed' if run and run['status']=='failed' else 'available') if record else ('fetch_failed' if run and run['status']=='failed' else 'not_fetched') if source.get('endpoint') else 'connection_required',error=run['error'] if run and run['status']=='failed' else None)
  item['stale']=bool(record and (dt.datetime.now(dt.timezone.utc).date()-dt.date.fromisoformat(record['observed_at'])).days>7)
  items.append(item)
 return items
