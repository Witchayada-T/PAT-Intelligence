"""Evidence-linked daily review brief; never infer realized PAT performance."""
import datetime as dt
import json
BANGKOK=dt.timezone(dt.timedelta(hours=7))
DIMENSIONS=[
 ('revenue','รายได้',['กทท. โดยตรง','การค้าระหว่างประเทศ','อุตสาหกรรมลูกค้า','การเดินเรือและสายเรือ','คู่แข่งและท่าเรือภูมิภาค'],'ตรวจว่าปริมาณธุรกิจและเงื่อนไขสัมปทาน/ค่าภาระมีผลต่อรายได้หรือไม่'),
 ('cost','ต้นทุน',['ค่าระวางและตลาดขนส่ง','การเดินเรือและสายเรือ','เทคโนโลยีและความยั่งยืน','นโยบายและกฎระเบียบ'],'ตรวจต้นทุนพลังงาน การดำเนินงาน และภาระการปฏิบัติตามข้อกำหนด'),
 ('cargo','ปริมาณสินค้า',['การค้าระหว่างประเทศ','อุตสาหกรรมลูกค้า','การเดินเรือและสายเรือ','ภูมิรัฐศาสตร์และเส้นทางเดินเรือ','ค่าระวางและตลาดขนส่ง','คู่แข่งและท่าเรือภูมิภาค'],'ตรวจคำสั่งซื้อ การแวะท่า เส้นทาง และปริมาณสินค้าที่ผ่านท่า'),
 ('reputation','ชื่อเสียงและผู้มีส่วนได้ส่วนเสีย',['กทท. โดยตรง','นโยบายและกฎระเบียบ','เทคโนโลยีและความยั่งยืน'],'ตรวจการกล่าวถึง กทท. และข้อกังวลชุมชน/สิ่งแวดล้อมจากต้นฉบับ'),
]
POSITIVE_TERMS=('increase','increases','increased','growth','grow','grew','rise','rises','rose','recovery','recover','expand','expansion','boost','record high','new route','demand improves','เพิ่มขึ้น','เพิ่ม','เติบโต','ฟื้นตัว','ขยายตัว','ขยายเส้นทาง','ทำสถิติ','อุปสงค์เพิ่ม','ส่งออกเพิ่ม')
NEGATIVE_TERMS=('decrease','decreases','decreased','decline','declines','fell','fall','drop','disruption','delay','congestion','shortage','war','sanction','tariff','closure','accident','pollution','surge in oil','เพิ่มต้นทุน','ลดลง','ลด','หดตัว','ชะลอตัว','หยุดชะงัก','ล่าช้า','แออัด','ขาดแคลน','สงคราม','คว่ำบาตร','ภาษี','ปิดเส้นทาง','อุบัติเหตุ','มลพิษ','ราคาน้ำมันพุ่ง')
COST_UP_TERMS=('oil price rises','oil prices rise','fuel price rises','inflation rises','higher costs','cost increase','ราคาน้ำมันเพิ่ม','ราคาน้ำมันพุ่ง','เงินเฟ้อเพิ่ม','ต้นทุนเพิ่ม','ค่าระวางเพิ่ม')
COST_DOWN_TERMS=('oil price falls','oil prices fall','fuel price falls','lower costs','cost reduction','ราคาน้ำมันลด','ต้นทุนลด','ค่าระวางลด')

def estimate_direction(row,dimension):
 text=(row['title']+' '+row['excerpt']).casefold()
 if dimension=='cost':positive=any(t in text for t in COST_DOWN_TERMS);negative=any(t in text for t in COST_UP_TERMS)
 else:positive=any(t in text for t in POSITIVE_TERMS);negative=any(t in text for t in NEGATIVE_TERMS)
 if positive and negative:return 'mixed'
 if positive:return 'positive'
 if negative:return 'negative'
 return 'uncertain'

def estimated_pressure(row,dimension):
 direction=estimate_direction(row,dimension);text=(row['title']+' '+row['excerpt']).casefold()
 horizon='immediate' if dimension in ('cost','reputation') or any(t in text for t in ('disruption','delay','oil price','หยุดชะงัก','ล่าช้า','ราคาน้ำมัน')) else 'medium'
 severity='medium' if row['screening']=='direct' or direction in ('positive','negative','mixed') else 'low'
 rationale={
  'revenue':'อาจส่งผ่านมายังความต้องการใช้บริการและรายได้ของ กทท. แต่ยังไม่มีข้อมูลรายได้แยกบริการเพื่อคำนวณเป็นจำนวนเงิน',
  'cost':'อาจส่งผ่านมายังต้นทุนพลังงาน การดำเนินงาน หรือการปฏิบัติตามข้อกำหนด แต่ยังไม่มีโครงสร้างต้นทุนภายในเพื่อคำนวณเป็นจำนวนเงิน',
  'cargo':'อาจส่งผ่านมายังปริมาณสินค้า การแวะท่า หรือเส้นทางขนส่ง แต่ยังไม่มีฐานปริมาณสินค้าแยกประเภทเพื่อคำนวณผล',
  'reputation':'อาจมีผลต่อความเชื่อมั่นหรือผู้มีส่วนได้ส่วนเสีย แต่ยังไม่มีตัวชี้วัดชื่อเสียงเพื่อวัดผลจริง',
 }[dimension]
 return dict(title=row['title'],url=row['url'],reviewer='',reviewed_at='',direction=direction,severity=severity,timeframe=horizon,confidence='low',rationale=rationale,assumptions='ประมาณการเชิงคุณภาพจากชื่อข่าว/ข้อความย่อและหมวดคัดกรอง',missing_data='ข้อมูลผลการดำเนินงานแยกบริการหรือท่าเรือ',estimated=True)
def daily(c,day=None,period='active',port='all'):
 requested_day=bool(day);day=dt.date.fromisoformat(day) if day else dt.datetime.now(BANGKOK).date();end=dt.datetime.now(BANGKOK)
 if requested_day:end=dt.datetime.combine(day+dt.timedelta(days=1),dt.time(),BANGKOK)
 starts={'24h':end-dt.timedelta(hours=24),'7d':end-dt.timedelta(days=7),'30d':end-dt.timedelta(days=30),'year':dt.datetime(end.year,1,1,tzinfo=BANGKOK),'active':end-dt.timedelta(days=30)}
 if period not in starts:raise ValueError('Invalid dashboard period')
 start=(dt.datetime.combine(day,dt.time(),BANGKOK) if requested_day else starts[period]).astimezone(dt.timezone.utc);end_utc=end.astimezone(dt.timezone.utc)
 rows=[dict(r) for r in c.execute("SELECT * FROM articles WHERE screening IN ('direct','industry_candidate') AND published_at>=? AND published_at<? ORDER BY (screening='direct') DESC,published_at DESC",(start.isoformat(),end_utc.isoformat()))]
 port_terms={'all':(), 'laem_chabang':('แหลมฉบัง','laem chabang'), 'bangkok':('ท่าเรือกรุงเทพ','bangkok port'), 'regional':('เชียงแสน','เชียงของ','ระนอง','regional port')}
 if port not in port_terms:raise ValueError('Invalid port filter')
 if port!='all':rows=[r for r in rows if any(term in (r['title']+' '+r['excerpt']).lower() for term in port_terms[port])]
 from .analysis import current
 approved=[r for r in current(c) if r['status']=='approved' and not r['stale'] and r['payload']['relevant_to_pat']]
 if period!='active' or requested_day:approved=[r for r in approved if start<=dt.datetime.fromisoformat(r['published_at'])<end_utc]
 if port!='all':approved=[r for r in approved if any(term in r['title'].lower() for term in port_terms[port])]
 panels=[]
 for ident,label,categories,prompt in DIMENSIONS:
  linked=[row for row in rows if any(any(reason.startswith(cat+':') for cat in categories) for reason in json.loads(row['reasons']))]
  pressures=[]
  for assessment in approved:
   impact=next((p for p in assessment['payload']['impacts'] if p['dimension']==ident),None)
   if impact:pressures.append(dict(title=assessment['title'],url=assessment['url'],reviewer=assessment['reviewer'],reviewed_at=assessment['created_at'],severity='not_assessed',estimated=False,**impact))
  if not pressures:pressures=[estimated_pressure(row,ident) for row in linked[:5]]
  directions={p['direction'] for p in pressures}
  if not pressures:assessment='ยังไม่มีหลักฐานเพียงพอสำหรับประมาณการ'
  elif any(not p['estimated'] for p in pressures):assessment=f'มีผลประเมินที่อนุมัติแล้ว {len(pressures)} รายการ'
  elif 'positive' in directions and 'negative' in directions or 'mixed' in directions:assessment='ประมาณการเบื้องต้น: มีทั้งแรงบวกและแรงลบ'
  elif 'negative' in directions:assessment='ประมาณการเบื้องต้น: แนวโน้มเชิงลบ'
  elif 'positive' in directions:assessment='ประมาณการเบื้องต้น: แนวโน้มเชิงบวก'
  else:assessment='ประมาณการเบื้องต้น: ยังไม่ชัดเจน'
  panels.append(dict(id=ident,label=label,evidence_count=len(linked),assessment=assessment,review_question=prompt,pressures=pressures,sources=[dict(title=r['title'],url=r['url'],publisher=r['publisher'],published_at=r['published_at']) for r in linked[:5]]))
 from .assistant import approved as approved_answers
 return dict(approved_answers=approved_answers(c),approved_assessments=[dict(title=r['title'],url=r['url'],payload=r['payload'],reviewer=r['reviewer'],reviewed_at=r['created_at']) for r in approved],day=day.isoformat(),period=period,port=port,timezone='Asia/Bangkok',status='reviewed' if approved else 'qualitative_estimate',reviewed=bool(approved),method='Approved assessments when available; otherwise deterministic qualitative estimates from stored news categories and wording. No AI call or financial total.',summary=f'มีผลที่ตรวจทานแล้ว {len(approved)} รายการ · ใช้ Master Prompt เมื่อต้องการสรุปรายละเอียด' if approved else f'แสดงทิศทางเบื้องต้นจากข่าวที่ผ่านเกณฑ์ {len(rows)} รายการ · ใช้ Master Prompt เมื่อต้องการวิเคราะห์รายละเอียด' if rows else 'ยังไม่พบข่าวที่ผ่านเกณฑ์ในข้อมูลที่จัดเก็บสำหรับช่วงและท่าเรือที่เลือก จึงยังประมาณการผลต่อ กทท. ไม่ได้',limitations='ประมาณการที่ยังไม่ผ่านการอนุมัติเป็นทิศทางเบื้องต้นจากข่าว ไม่ใช่ผลการดำเนินงานจริง รายงานประจำปีใช้เป็นบริบทองค์กรเท่านั้น เพราะไม่มีฐานรายได้ ต้นทุน และปริมาณสินค้าแยกบริการ แรงบวกและแรงลบจึงแสดงแยกกันและไม่รวมเป็นยอดเงิน',dimensions=panels,stories=[dict(title=r['title'],url=r['url'],publisher=r['publisher'],published_at=r['published_at'],reasons=json.loads(r['reasons'])) for r in rows[:8]],total=len(rows))
