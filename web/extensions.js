/* Local modules share evidence; no secrets or model responses are invented here. */
const moduleNames={combined:'เศรษฐกิจและท่าเรือ',global_economy:'เศรษฐกิจโลก',jetty_port:'ท่าเรือ'};
const post=(route,data)=>api('/api/'+route,{method:'POST',timeout:120000,headers:{'X-PAT-Request':'local','Content-Type':'application/json'},body:JSON.stringify(data)});
function downloadData(name,data,type='application/json'){const blob=new Blob([typeof data==='string'?data:JSON.stringify(data,null,2)],{type});const url=URL.createObjectURL(blob);const link=node('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function addButton(parent,label,handler){const b=node('button',label);b.type='button';b.onclick=async()=>{b.disabled=true;try{await handler(b)}catch(e){feedback(e.message)}finally{b.disabled=false}};parent.append(b);return b}
function reference(parent,url,label){if(!/^https?:\/\//i.test(url)&&!/^\/api\/support\/file\?id=\d+$/.test(url))return;const a=node('a',label||url);a.href=url;a.target='_blank';a.rel='noopener noreferrer';const p=node('p');p.append(a);parent.append(p)}
function filters(parent,withQuestion=false){const f=node('form');const values={};if(withQuestion)values.question=field(f,'คำถามเกี่ยวกับ กทท. เช่น ราคาน้ำมันกระทบต้นทุนใด และต้องใช้ข้อมูลอะไร?','');if(withQuestion)values.question.maxLength=4000;values.module=choice(f,'ขอบเขตหลักฐาน','combined',moduleNames);values.query=field(f,'คำค้นเพื่อเลือกหลักฐาน (เว้นว่างใช้ข่าวล่าสุด)','',false);values.from=field(f,'วันที่เผยแพร่เริ่มต้น','',false);values.from.type='date';values.to=field(f,'วันที่เผยแพร่สิ้นสุด','',false);values.to.type='date';parent.append(f);return {f,values,request:()=>Object.fromEntries(Object.entries(values).map(([k,v])=>[k,v.value]))}}
function bangkokDay(offset=0){const parts=Object.fromEntries(new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Bangkok',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date(Date.now()+offset*86400000)).filter(x=>x.type!=='literal').map(x=>[x.type,x.value]));return parts.year+'-'+parts.month+'-'+parts.day}
function setupDailyPrompt(){
 const card=node('article',undefined,'story');
 const scope=choice(card,'ประเภทข่าว','pat',{pat:'ข่าวที่อาจเกี่ยวข้องกับ กทท.',economy:'เศรษฐกิจไทยและโลก · ทุกอุตสาหกรรม'});
 const mode=choice(card,'รูปแบบรายงาน','important',{important:'ข่าวสำคัญเท่านั้น',all:'สรุปครบทุกข่าวที่เลือก'});
 const impact=node('input');impact.type='checkbox';impact.id='daily-impact';
 const option=node('label');option.append(impact,' วิเคราะห์ผลกระทบต่อ กทท.');
 const flags=node('div'), range=node('div'), preview=node('div');
 flags.id='daily-flags';range.id='daily-range';
 preview.hidden=range.hidden=true;
 card.append(option,node('p','สรุปประมาณ 4–6 ประโยคต่อเรื่องเมื่อมีข้อมูลเพียงพอ · ตรวจสอบข้อความก่อนนำไปใช้กับ AI','meta'),flags,range,preview);
 const from=field(range,'วันที่เริ่มต้น (เวลาไทย)',bangkokDay(-6),false);from.type='date';from.max=bangkokDay();
 const to=field(range,'วันที่สิ้นสุด (เวลาไทย)',bangkokDay(),false);to.type='date';to.max=bangkokDay();
 const limit=field(range,'จำนวนข่าวสูงสุดที่ต้องการสรุป (1–50)','10',false);limit.type='number';limit.min='1';limit.max='50';limit.step='1';limit.inputMode='numeric';
 const status=node('p');status.setAttribute('role','status');
 const output=field(preview,'Master Prompt พร้อมหลักฐาน','');output.readOnly=true;output.rows=18;
 let generation=0, refresh=0, filename='';
 function clear(){
  generation++;preview.hidden=true;output.value='';
 }
 async function generate(picks){
  clear();
  const task=generation;
  const dates=picks?.map(row=>row.date.slice(0,10)).sort();
  const start=picks?dates[0]:from.value,end=picks?dates.at(-1):to.value;
  const count=picks?picks.length:Number(limit.value);
  if(!start||!end||start>end)throw Error('กรุณาตรวจสอบช่วงวันที่');
  if(!Number.isInteger(count)||count<1||count>50)throw Error('กรุณาระบุจำนวนข่าวตั้งแต่ 1 ถึง 50');
  const result=await post('assistant',{action:'daily_prompt',from:start,to:end,scope:scope.value,mode:mode.value,
    impact:impact.checked,limit:count,article_ids:picks?.map(row=>row.id)});
  if(task!==generation)return;
  if(!result.news_count){feedback('ไม่พบข่าวที่ตรงเกณฑ์ ลองเปลี่ยนช่วงวันที่หรือประเภทข่าว');return}
  filename='PAT-master-prompt-'+start+'-'+end+'.txt';
  output.value=result.prompt;preview.hidden=false;
  status.textContent=result.catalog_label+' · '+start+' ถึง '+end+' · เลือกข่าว '+result.news_count+' จาก '+result.matching_news+' รายการ';
  output.scrollIntoView({behavior:'smooth',block:'center'});
  feedback('สร้าง Master Prompt แล้ว โปรดตรวจสอบหลักฐานก่อนนำไปใช้');
 }
 const showFlags=PATBrief.picker(flags,picks=>{
   range.hidden=true;generate(picks).catch(e=>feedback(e.message));
 },()=>{clear();range.hidden=false;from.focus()},clear);
 async function refreshFlags(){
  const ticket=++refresh;
  try{
   const result=await post('assistant',{action:'highlight_candidates',scope:scope.value});
   if(ticket===refresh)showFlags(result.news);
  }catch{
   if(ticket===refresh)showFlags([],'โหลดข่าวเด่นไม่ได้ กรุณาเลือกช่วงวันที่เอง');
  }
 }
 showFlags([],'กำลังตรวจข่าวเด่นในเครื่อง…');
 document.querySelector('[data-view="assistant"]').addEventListener('click',refreshFlags);
 scope.onchange=()=>{clear();showFlags([],'กำลังตรวจข่าวเด่นในเครื่อง…');refreshFlags()};
 for(const control of [mode,impact,from,to,limit])control.oninput=clear;
 addButton(range,'1. สร้าง Master Prompt',()=>generate());
 addButton(preview,'2. คัดลอก Prompt',async()=>{try{await navigator.clipboard.writeText(output.value)}catch{output.select();document.execCommand('copy')}feedback('คัดลอก Master Prompt แล้ว')});
 addButton(preview,'ดาวน์โหลด .txt',()=>downloadData(filename,output.value,'text/plain;charset=utf-8'));
 preview.append(status);$('assistant-form').append(card);
}
function setupAssistant(){setupDailyPrompt()}
let economyPage=1,economyFilter;
async function setupEconomy(){const d=await post('economy',{action:'settings'});const {f,values,request}=filters($('economy-form'));values.module.value='global_economy';values.category=choice(f,'หมวดข่าว','',{'':'ทุกหมวด',...Object.fromEntries(d.categories.filter(x=>x.is_active).map(x=>[x.id,x.name]))});values.region=field(f,'ภูมิภาค / ประเทศ (จับคู่คำในข่าว ไม่ใช่ภูมิศาสตร์ที่ตรวจทานแล้ว)','',false);economyFilter=request;f.onsubmit=e=>{e.preventDefault();economyPage=1;economyNews()};const search=node('button','ค้นข่าว');search.type='submit';f.append(search);if(window.PATCanReview)addButton(f,'ตรวจข่าวใหม่',()=>job('economy'));await economyNews()}
async function economyNews(){try{const d=await post('economy',{action:'query',...economyFilter(),page:economyPage});$('economy-news').replaceChildren();if(!d.items.length)$('economy-news').append(node('p','ไม่มีข่าวตรงเกณฑ์ในคลังข้อมูล ไม่ได้หมายถึงไม่มีเหตุการณ์เกิดขึ้น','empty'));for(const item of d.items){const card=node('article',undefined,'story');card.append(node('h3',item.title),node('p',item.publisher+' · เผยแพร่ '+timestamp(item.published_at)+' · ดึง '+timestamp(item.retrieved_at),'meta'),node('p',item.categories.map(x=>x.name).join(' · '),'tag'));if(item.excerpt)card.append(node('p',item.excerpt));reference(card,item.url,'อ่านต้นฉบับ ↗');$('economy-news').append(card)}const pager=node('div',undefined,'pagination');const prev=addButton(pager,'ก่อนหน้า',()=>{economyPage--;return economyNews()});prev.disabled=economyPage<=1;pager.append(node('span','หน้า '+economyPage+' · '+d.total+' รายการ'));const next=addButton(pager,'ถัดไป',()=>{economyPage++;return economyNews()});next.disabled=economyPage*20>=d.total;$('economy-news').append(pager)}catch(e){feedback(e.message)}}
function setupSupport(){const form=node('form');form.onsubmit=e=>e.preventDefault();const file=field(form,'ไฟล์ CSV / Excel (.xlsx) / PDF ไม่เกิน 10 MB','',false);file.type='file';file.accept='.csv,.xlsx,.pdf';addButton(form,'นำเข้าเอกสาร',async()=>{const f=file.files[0];if(!f||f.size>10000000)throw Error('เลือกไฟล์ขนาดไม่เกิน 10 MB');const kind=f.name.split('.').pop().toLowerCase();if(!['csv','xlsx','pdf'].includes(kind))throw Error('รองรับ CSV / XLSX / PDF');await api('/api/support/upload?'+new URLSearchParams({kind,name:f.name}),{method:'POST',headers:{'X-PAT-Request':'local'},body:f,timeout:120000});file.value='';await supportList();feedback('นำเข้าแล้ว รอตรวจทานข้อมูล')});addButton(form,'แม่แบบ CSV สำหรับ Excel',()=>downloadData('PAT-metrics-template.csv','\ufeffmetric,value,unit,period,source_url,page\r\n','text/csv;charset=utf-8'));form.append(node('p','Excel / PDF: ติดตั้งครั้งแรกด้วย background\\Install-Import-Tools.bat · PDF สแกนต้อง OCR หรือกรอกตัวเลขเอง ไม่แปลงเป็นข้อมูลที่ยืนยันแล้วอัตโนมัติ','meta'));$('support-form').append(form);const add=node('details');add.append(node('summary','เพิ่มตัวเลขพร้อมแหล่งอ้างอิงด้วยตนเอง'));metricForm(add,{});$('support-form').append(add)}
function metricForm(parent,item){const form=node('form');form.onsubmit=e=>e.preventDefault();const fields={};for(const [key,label] of Object.entries({metric:'ชื่อตัวชี้วัด',value:'ค่า (ตัวเลข)',unit:'หน่วย',period:'ช่วงเวลารายงาน',source_url:'URL ต้นทาง (หรือใช้เอกสารที่นำเข้า)',page:'หน้า / ตาราง',reviewer:'ชื่อผู้ตรวจทาน'}))fields[key]=field(form,label,item[key]===undefined?'':String(item[key]),false);fields.reviewer.value=window.PATUsername||fields.reviewer.value;fields.reviewer.readOnly=!!window.PATUsername;fields.value.type='number';fields.value.step='any';const status=choice(form,'ผลการตรวจทาน',item.status||'pending_review',{pending_review:'รอตรวจทาน',verified:'ยืนยันตัวเลขและแหล่งอ้างอิงแล้ว',rejected:'ไม่ผ่าน'});addButton(form,'บันทึกฉบับใหม่และประวัติ',async()=>{const req=Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.value]));if(status.value==='verified'&&!fields.reviewer.value.trim())throw Error('ระบุชื่อผู้ตรวจทานก่อนยืนยัน');await post('support',{action:'metric',...req,id:item.id,document_id:item.document_id,value:fields.value.value,status:status.value});await supportList();feedback('บันทึกประวัติข้อมูลแล้ว')});parent.append(form)}
async function supportList(){const d=await api('/api/support');$('support-list').replaceChildren();for(const doc of d.documents){const card=node('article',undefined,'story');card.append(node('h3',doc.name),node('p','เอกสารประกอบ · ไม่ใช่ตัวเลขที่ตรวจทานแล้ว','tag'));reference(card,'/api/support/file?id='+doc.id,'เปิดไฟล์ต้นฉบับ');if(doc.preview){const details=node('details');details.append(node('summary','ข้อความ PDF ที่สกัด (ตรวจต้นฉบับเสมอ)'),node('pre',doc.preview));card.append(details)}const add=node('details');add.append(node('summary','กรอกตัวเลขจากเอกสารนี้'));metricForm(add,{document_id:doc.id});card.append(add);$('support-list').append(card)}for(const item of d.metrics){const details=node('details',undefined,'story');details.append(node('summary',item.metric+' · '+item.value+' '+item.unit+' · '+item.period+' · '+({verified:'ยืนยันแล้ว',pending_review:'รอตรวจทาน',rejected:'ไม่ผ่าน'})[item.status]));if(item.document_name)details.append(node('p',item.document_name));metricForm(details,item);$('support-list').append(details)}if(!d.documents.length&&!d.metrics.length)$('support-list').append(node('p','ยังไม่มีข้อมูลประกอบสำหรับใช้เป็นฐานอ้างอิง'))}
setupAssistant();setupSupport();
const loadedExtensions=new Set();const loaders={economy:setupEconomy,support:supportList};
for(const [name,load] of Object.entries(loaders))document.querySelector('[data-view="'+name+'"]').addEventListener('click',async()=>{try{if(name==='economy'&&loadedExtensions.has(name)){await economyNews();return}await load();loadedExtensions.add(name)}catch(e){feedback(e.message)}});

function setupShutdown(){$('shutdown').onclick=async()=>{if(!confirm('ปิดโปรแกรม PAT บนเครื่องนี้หรือไม่?'))return;await post('shutdown',{});document.body.innerHTML='<main class=login-panel><h1>ปิดโปรแกรม PAT แล้ว</h1><p>ปิดแท็บนี้ได้ เมื่อต้องการใช้อีกครั้งให้ดับเบิลคลิก pat-intelligence.exe</p></main>'}}
window.PATReady.then(()=>{if(!window.PATWebsite)setupShutdown()});

// Only the local website dashboard receives the publication controls.
function publicationEditor(card,item,links){
  const url=item.url.split(/[?#]/)[0];
  const current=links.find(link=>link.url===url);
  const details=node('details');
  details.append(node('summary',current?'เผยแพร่แล้ว · แก้ไขหรือถอนลิงก์':'เผยแพร่ลิงก์สู่คลังข่าวสาธารณะ'));
  details.append(node('p','ตรวจสอบสิทธิและลิงก์ก่อนเผยแพร่ ทุกคนจะเห็นวันที่ หมวด แหล่งข่าว ลิงก์ และคำอธิบายที่คุณเขียน ห้ามใส่ข้อมูลภายใน','meta'));
  reference(details,url,url);
  const description=field(details,'คำอธิบายลิงก์ภาษาไทย (ไม่เกิน 240 ตัวอักษร)',current?.title||'');
  description.maxLength=240;
  const status=node('p');
  status.setAttribute('role','status');
  async function change(request,question){
    if(!confirm(question))return;
    try {
      await post('public-links',request);
      feedback('อัปเดตคลังข่าวสาธารณะแล้ว');
      await articles();
    }catch(error){ status.textContent=error.message; }
  }
  addButton(details,current?'บันทึกคำอธิบายสาธารณะ':'เผยแพร่ลิงก์',()=>{
    const text=description.value.trim();
    if(!text){status.textContent='กรุณาเขียนคำอธิบายก่อนเผยแพร่';return}
    return change({action:'publish',id:item.id,description:text},'ยืนยันเผยแพร่คำอธิบายและลิงก์นี้ต่อสาธารณะ?');
  });
  if(current)addButton(details,'ถอนลิงก์จากคลังสาธารณะ',()=>change({action:'remove',url},'ถอนลิงก์นี้จากคลังสาธารณะและ Master Prompt สาธารณะ?'));
  details.append(status);
  card.append(details);
}
