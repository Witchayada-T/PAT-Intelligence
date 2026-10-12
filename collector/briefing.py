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
   if impact:pressures.append(dict(title=assessment['title'],url=assessment['url'],reviewer=assessment['reviewer'],reviewed_at=assessment['created_at'],severity='not_assessed',**impact))
  panels.append(dict(id=ident,label=label,evidence_count=len(linked),assessment=(f'มีผลประเมินที่อนุมัติแล้ว {len(pressures)} รายการ' if pressures else 'ยังไม่ยืนยันผลกระทบ'),review_question=prompt,pressures=pressures,sources=[dict(title=r['title'],url=r['url'],publisher=r['publisher'],published_at=r['published_at']) for r in linked[:5]]))
 from .assistant import approved as approved_answers
 return dict(approved_answers=approved_answers(c),approved_assessments=[dict(title=r['title'],url=r['url'],payload=r['payload'],reviewer=r['reviewer'],reviewed_at=r['created_at']) for r in approved],day=day.isoformat(),period=period,port=port,timezone='Asia/Bangkok',status='reviewed' if approved else 'evidence_only',reviewed=bool(approved),method='Approved assessments plus deterministic evidence grouping; no financial totals are inferred',summary=f'มีการประเมินที่ตรวจทานแล้ว {len(approved)} รายการ โปรดอ่านสมมติฐานและข้อจำกัดประกอบ' if approved else f'พบข่าวที่ผ่านการคัดกรอง {len(rows)} รายการสำหรับตรวจทานผลต่อ กทท.' if rows else 'ยังไม่พบข่าวที่ผ่านเกณฑ์ในข้อมูลที่จัดเก็บสำหรับช่วงและท่าเรือที่เลือก จึงยังสรุปผลต่อ กทท. ไม่ได้',limitations='แรงกดดันเชิงบวกและลบแสดงแยกกัน ไม่หักล้างหรือรวมเป็นยอดเงิน ข้อมูลที่ยังไม่ผ่านการอนุมัติเป็นเพียงหลักฐานสำหรับตรวจทาน',dimensions=panels,stories=[dict(title=r['title'],url=r['url'],publisher=r['publisher'],published_at=r['published_at'],reasons=json.loads(r['reasons'])) for r in rows[:8]],total=len(rows))
