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
def daily(c,day=None):
 day=dt.date.fromisoformat(day) if day else dt.datetime.now(BANGKOK).date()
 start=dt.datetime.combine(day,dt.time(),BANGKOK).astimezone(dt.timezone.utc)
 end=start+dt.timedelta(days=1)
 rows=[dict(r) for r in c.execute("SELECT * FROM articles WHERE screening IN ('direct','industry_candidate') AND published_at>=? AND published_at<? ORDER BY (screening='direct') DESC,published_at DESC",(start.isoformat(),end.isoformat()))]
 panels=[]
 for ident,label,categories,prompt in DIMENSIONS:
  linked=[row for row in rows if any(any(reason.startswith(cat+':') for cat in categories) for reason in json.loads(row['reasons']))]
  panels.append(dict(id=ident,label=label,evidence_count=len(linked),assessment='ยังไม่ยืนยันผลกระทบ',review_question=prompt,sources=[dict(title=r['title'],url=r['url'],publisher=r['publisher']) for r in linked]))
 from .analysis import current
 approved=[r for r in current(c) if r['status']=='approved' and not r['stale'] and r['payload']['relevant_to_pat'] and dt.datetime.fromisoformat(r['published_at']).astimezone(BANGKOK).date()==day]
 from .assistant import approved as approved_answers
 return dict(approved_answers=approved_answers(c),approved_assessments=[dict(title=r['title'],url=r['url'],payload=r['payload'],reviewer=r['reviewer'],reviewed_at=r['created_at']) for r in approved],day=day.isoformat(),timezone='Asia/Bangkok',status='draft',reviewed=False,method='Deterministic evidence grouping; no AI or approved impact estimates',summary=f'มีการประเมินที่ตรวจทานแล้ว {len(approved)} รายการสำหรับวันนี้ โปรดอ่านสมมติฐานและข้อจำกัดประกอบ' if approved else f'พบข่าวที่ผ่านการคัดกรอง {len(rows)} รายการสำหรับตรวจทานผลต่อ กทท.' if rows else 'ยังไม่พบข่าวที่ผ่านเกณฑ์ในข้อมูลที่จัดเก็บของวันนี้ จึงยังสรุปผลต่อ กทท. ไม่ได้',limitations='มีเพียงหัวข่าวและข้อมูลอ้างอิง การจัดกลุ่มเป็นประเด็นให้ตรวจทาน ไม่ใช่ผลกระทบที่ยืนยัน ไม่มีข้อมูลรายได้ ต้นทุน หรือ TEU จริง',dimensions=panels,stories=[dict(title=r['title'],url=r['url'],publisher=r['publisher'],reasons=json.loads(r['reasons'])) for r in rows[:3]],total=len(rows))
