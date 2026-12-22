const $=id=>document.getElementById(id);let page=Number(new URLSearchParams(location.search).get('page'))||1;let sequence=0;let busy=false;const catalogOptions=['all','pat_maritime_logistics','energy_costs','thai_economy','global_economy','economy_unspecified','policy_announcements'];let catalog=catalogOptions.includes(new URLSearchParams(location.search).get('catalog'))?new URLSearchParams(location.search).get('catalog'):'all';
$('query').value=new URLSearchParams(location.search).get('q')||'';
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n}
function feedback(text){$('feedback').textContent=text}
async function api(path,options={}){const r=await fetch(path,{...options,signal:AbortSignal.timeout(options.timeout||15000)});const data=await r.json();if(!r.ok)throw Error(data.error||'ไม่สามารถดำเนินการได้');return data}
function timestamp(value){return value?new Intl.DateTimeFormat('th-TH',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Bangkok'}).format(new Date(value)):'ไม่ระบุเวลา'}
async function articles(){const id=++sequence;const query=$('query').value.trim();$('clear').hidden=!query;const params=new URLSearchParams({q:query,page:String(page),catalog});history.replaceState(null,'','?'+params);$('articles').setAttribute('aria-busy','true');
 try{const [result,links]=await Promise.all([api('/api/articles?'+params),window.PATWebsite?api('/api/public-links'):null]);if(id!==sequence)return;$('articles').replaceChildren();
 if(!result.items.length)$('articles').append(node('div',query?'ไม่พบข่าวที่ตรงกับคำค้น':'ยังไม่มีข่าวในแค็ตตาล็อกนี้','empty'));
 for(const item of result.items){const card=node('article',undefined,'story');card.append(node('div',item.publisher+' · '+timestamp(item.published_at),'meta'),node('h3',item.title),node('span',item.catalog_label,'tag'));if(item.excerpt)card.append(node('p',item.excerpt));const link=node('a','อ่านข่าวต้นฉบับ ↗');link.href=item.url;link.target='_blank';link.rel='noopener noreferrer';card.append(link,node('p','ที่มาข้อมูล: '+item.provenance+' · ข่าวต้นทางยังไม่ใช่ผลวิเคราะห์ กทท.','meta'));if(links)publicationEditor(card,item,links);$('articles').append(card)}
 $('range').textContent='หน้า '+page+' · '+result.total.toLocaleString('th-TH')+' รายการ';$('prev').disabled=page<=1;$('next').disabled=page*20>=result.total;
 }catch(e){if(id===sequence){$('articles').replaceChildren(node('div','โหลดข่าวไม่สำเร็จ กรุณาค้นหาอีกครั้ง: '+e.message,'empty'))}}finally{if(id===sequence)$('articles').setAttribute('aria-busy','false')}}
let progressTimer;
function runCounts(runs){const result={checked:0,inserted:0,updated:0,duplicate:0,excluded:0,outside_window:0};for(const run of runs){try{const detail=JSON.parse(run.detail);for(const key of Object.keys(result))result[key]+=Number(detail[key]||0)}catch{}}return result}
function collectionProgress(d){const panel=$('collection-progress');const started=Date.parse(d.job_started_at||0);const runs=d.collection.runs.filter(r=>Date.parse(r.started_at)>=started-1000);const counts=runCounts(runs);const resultText='ตรวจจากแหล่งข่าว '+counts.checked.toLocaleString('th-TH')+' รายการ · ข่าวใหม่ '+counts.inserted.toLocaleString('th-TH')+' · อัปเดต '+counts.updated.toLocaleString('th-TH')+' · ข่าวซ้ำ '+counts.duplicate.toLocaleString('th-TH')+' · ตัดออก '+counts.excluded.toLocaleString('th-TH');const collecting=d.busy&&['collect','economy'].includes(d.job_kind);if(collecting){clearTimeout(progressTimer);panel.hidden=false;panel.dataset.active='true';const total=d.sources.filter(s=>!['reference','indicator_reference'].includes(s.kind)).length||1;const done=runs.filter(r=>r.status!=='running').length;const current=runs.find(r=>r.status==='running');const percent=Math.min(99,Math.round(done*100/total));$('progress-bar').value=percent;$('progress-bar').textContent=percent+'%';$('progress-percent').textContent=percent+'%';$('progress-title').textContent='กำลังตรวจข่าวด้วย Python';$('progress-detail').textContent=(current?'กำลังตรวจ '+current.source+' · เสร็จแล้ว '+done+' จาก '+total+' แหล่ง':'กำลังเตรียมแหล่งข่าว…')+(counts.checked?' · '+resultText:'');return}if(panel.dataset.active==='true'){panel.dataset.active='false';panel.hidden=false;$('progress-bar').value=100;$('progress-bar').textContent='100%';$('progress-percent').textContent='100%';$('progress-title').textContent='ตรวจข่าวเสร็จแล้ว';$('progress-detail').textContent=resultText;$('collection-result').textContent=resultText+' · จำนวนข่าวในแค็ตตาล็อกทั้งหมด '+Number(d.collection.catalog_counts?.all||0).toLocaleString('th-TH');progressTimer=setTimeout(()=>{panel.hidden=true},5000)}else panel.hidden=true}
let displayedCount;
function archiveStatus(collection,count){
 const box=$('archive-status'), rows=collection.archive_progress||[];
 if(displayedCount!==undefined&&count!==displayedCount&&page===1)articles();
 displayedCount=count;
 if(!box)return;
 const busy=rows.filter(r=>['collecting','importing'].includes(r.stage));
 const retry=rows.filter(r=>r.stage==='retry');
 const parts=['เก็บข่าวในเครื่อง '+count.toLocaleString('th-TH')+' รายการ · เรียงล่าสุดก่อนทุกภาษา'];
 if(busy.length)parts.push('กำลังเพิ่มข่าวย้อนหลังในเบื้องหลัง');
 if(retry.length)parts.push('รอลองใหม่เมื่อเปิดโปรแกรมครั้งถัดไป '+retry.map(r=>r.source).join(', '));
 box.textContent=parts.join(' · ');
}
async function state(){try{const d=await api('/api/state');busy=d.busy;collectionProgress(d);$('collect').disabled=busy;$('collection-depth').disabled=busy;$('import').disabled=busy;$('refresh-indicators').disabled=busy;const count=d.collection.observed_records_by_publisher_year.reduce((n,r)=>n+r.records,0);archiveStatus(d.collection,count);$('count').textContent=count.toLocaleString('th-TH');$('enabled').textContent=d.sources.filter(s=>s.enabled||s.pages_enabled).length.toLocaleString('th-TH');$('job').textContent=(busy?'กำลังดำเนินการด้วย Python\n':'')+d.last_job;const latest=d.collection.latest_article;const success=d.collection.last_successful_collection;$('collection-freshness').textContent=latest?'ข่าวล่าสุดในคลัง: '+latest.publisher+' · '+timestamp(latest.published_at)+' · Python'+(success?' · รวบรวมสำเร็จ '+timestamp(success.finished_at):''):'ยังไม่มีข่าวในคลัง · เมื่อมีอินเทอร์เน็ตให้กดตรวจข่าวใหม่';$('source-list').replaceChildren();for(const s of d.sources){const card=node('article');const observed=d.collection.runs.find(r=>r.source===s.name);card.append(node('h3',s.name),node('p',['indicator_reference','reference'].includes(s.kind)?'แหล่งข้อมูลอ้างอิง · ยังไม่ได้เชื่อมข้อมูลสด':(s.enabled||s.pages_enabled)?'เปิดใช้งานตามการตั้งค่า':'ยังไม่เปิด — รอตรวจสอบการเข้าถึงและสิทธิ'));if(observed?.status==='failed')card.append(node('p','สาเหตุ: '+(observed.detail||'ไม่ระบุ'),'meta'));if(observed&&s.enabled)card.append(node('p',observed.status==='success'?'ดึงข้อมูลสำเร็จล่าสุด: '+timestamp(observed.finished_at):observed.status==='failed'?'ดึงล่าสุดไม่สำเร็จ: '+timestamp(observed.finished_at):'กำลังดึงข้อมูล','meta'));if(s.verification_status&&!observed)card.append(node('p','รอตรวจผลการดึงครั้งแรก','meta'));if(s.tier)card.append(node('span',s.tier,'tag'));if(s.access_method)card.append(node('p',s.access_method,'meta'));if(s.purpose)card.append(node('p',s.purpose));if(s.website_url){const reference=node('a','เว็บไซต์อ้างอิง ↗');reference.href=s.website_url;reference.target='_blank';reference.rel='noopener noreferrer';card.append(reference)}$('source-list').append(card)}$('runs').replaceChildren();for(const r of d.collection.runs){$('runs').append(node('p',r.source+' · '+({disabled:'ยังไม่เปิดใช้งาน',failed:'ล้มเหลว',success:'สำเร็จ',running:'กำลังดำเนินการ'})[r.status]+' · '+timestamp(r.started_at)+(r.status==='failed'?' · '+(r.detail||'ไม่ระบุสาเหตุ'):''),'meta'))}
 if(busy){const running=d.collection.runs.find(r=>r.status==='running');feedback('กำลังรวบรวม'+(running?' · '+running.source:'ข้อมูล')+' · เปิดอ่านข่าวที่เก็บไว้ได้')}
 }catch(e){feedback(e.message||'โหลดข้อมูลไม่สำเร็จ กรุณารอสักครู่แล้วลองใหม่')}}
async function job(kind,body,depth='standard'){try{await api('/api/job?kind='+kind+'&depth='+encodeURIComponent(depth),{method:'POST',headers:{'X-PAT-Request':'local'},body});feedback(kind==='collect'?'Python เริ่มตรวจข่าวแล้ว':'เริ่มงานแล้ว ดูผลในมุมมองงานรวบรวม');await state()}catch(e){feedback(e.message)}}
$('collect').onclick=()=>job('collect',undefined,$('collection-depth').value);$('upload').onsubmit=e=>{e.preventDefault();const f=$('file').files[0];$('file-error').textContent='';if(!f||!f.name.endsWith('.jsonl')||f.size>10*1024*1024){$('file-error').textContent='เลือกไฟล์ .jsonl ขนาดไม่เกิน 10 MB';$('file').setAttribute('aria-invalid','true');$('file').setAttribute('aria-describedby','file-error');$('file').focus();return}$('file').removeAttribute('aria-invalid');job('import',f)};
$('search').onsubmit=e=>{e.preventDefault();if(e.isComposing)return;page=1;articles()};$('query').oninput=()=>{$('clear').hidden=!$('query').value};$('clear').onclick=()=>{$('query').value='';$('query').focus();page=1;articles()};$('prev').onclick=()=>{page=Math.max(1,page-1);articles()};$('next').onclick=()=>{page++;articles()};
const viewIds=['executive','news','sources','archive','indicators','assistant','economy','support'];
function openView(name){for(const b of document.querySelectorAll('[data-view]'))b.setAttribute('aria-pressed',String(b.dataset.view===name));for(const id of viewIds){const section=$(id);if(section)section.hidden=id!==name}const active=document.querySelector('[data-view="'+name+'"]');document.title='PAT Intelligence · '+(active?.textContent.trim()||'ภาพรวม')}
for(const button of document.querySelectorAll('[data-view]'))button.onclick=()=>openView(button.dataset.view);
window.PATReady.then(()=>{if(!window.PATAuthenticated)return;state();articles();setInterval(async()=>{const wasBusy=busy;await state();if(wasBusy&&!busy){if(!window.PATWebsite)siteConnection('status');feedback('งานสิ้นสุดแล้ว ตรวจสอบผลและข้อผิดพลาดในประวัติ');articles();indicators()}},5000)});

if('serviceWorker' in navigator)navigator.serviceWorker.getRegistrations().then(items=>Promise.all(items.map(item=>item.unregister()))).catch(()=>{});
if('caches' in window)caches.keys().then(keys=>Promise.all(keys.filter(key=>key.startsWith('pat-shell-')).map(key=>caches.delete(key)))).catch(()=>{});

function updateCatalogReference(){$('policy-source-reference').hidden=catalog!=='policy_announcements'}
for(const button of document.querySelectorAll('[data-catalog]')){button.setAttribute('aria-pressed',String(button.dataset.catalog===catalog));button.onclick=()=>{catalog=button.dataset.catalog;page=1;for(const b of document.querySelectorAll('[data-catalog]'))b.setAttribute('aria-pressed',String(b===button));updateCatalogReference();articles()}}updateCatalogReference()
window.addEventListener('online',()=>{feedback('อินเทอร์เน็ตกลับมาแล้ว · กำลังตรวจข่าวใหม่ด้วย Python');if(!busy)job('collect')});

function field(parent,labelText,value,multiline=true){const id='f-'+crypto.randomUUID();const label=node('label',labelText);label.htmlFor=id;const input=node(multiline?'textarea':'input');input.id=id;input.value=value||'';if(multiline)input.rows=3;parent.append(label,input);return input}
function choice(parent,labelText,value,choices){const id='f-'+crypto.randomUUID();const label=node('label',labelText);label.htmlFor=id;const select=node('select');select.id=id;for(const [key,text] of Object.entries(choices)){const option=node('option',text);option.value=key;select.append(option)}select.value=value;parent.append(label,select);return select}
async function indicators(){try{const d=await api('/api/indicators');const list=$('indicator-list');list.replaceChildren();let references=$('indicator-references');if(!references){references=node('section',undefined,'indicator-references');references.id='indicator-references';references.append(node('h3','เว็บไซต์ข้อมูลตลาดเพิ่มเติม'),node('p','เปิดดูข้อมูลล่าสุดจากเว็บไซต์ต้นทาง','meta'));const links=node('div',undefined,'reference-links');links.id='indicator-reference-list';references.append(links);list.after(references)}const referenceList=$('indicator-reference-list');referenceList.replaceChildren();const available=d.items.filter(item=>item.value!==null&&Number.isFinite(Number(item.value)));const unavailable=d.items.filter(item=>!available.includes(item)&&item.source);if(!available.length)list.append(node('p','ยังไม่มีค่าตลาดที่ตรวจสอบได้ในระบบ','empty'));for(const item of available){const card=node('article');card.append(node('h3',item.label),node('p',new Intl.NumberFormat('th-TH',{maximumFractionDigits:2}).format(item.value)+' '+item.unit),node('p',item.meaning),node('small','ความถี่: '+(({daily:'รายวัน',weekly:'รายสัปดาห์','published tariff/contract':'ตามประกาศ / สัญญา','provider-specific':'ตามผู้ให้ข้อมูล','published retail table':'ตามวันที่ในตารางราคาขายปลีก','publisher update':'ตามการอัปเดตของผู้เผยแพร่'})[item.frequency]||item.frequency)));if(item.observed_at)card.append(node('p','วันที่ข้อมูล: '+item.observed_at+' · ดึงเมื่อ '+timestamp(item.retrieved_at),'meta'));if(item.stale)card.append(node('p','ข้อมูลเก่ากว่า 7 วัน','tag'));const link=node('a','แหล่งข้อมูล ↗');link.href=item.source;link.target='_blank';link.rel='noopener noreferrer';card.append(link);list.append(card)}for(const item of unavailable){const link=node('a',item.label+' ↗');link.href=item.source;link.target='_blank';link.rel='noopener noreferrer';referenceList.append(link)}references.hidden=!unavailable.length}catch(e){feedback('โหลดตัวชี้วัดไม่สำเร็จ: '+e.message)}}
$('refresh-indicators').onclick=async()=>{await job('indicators');indicators()};document.querySelector('[data-view="indicators"]').addEventListener('click',indicators);window.PATReady.then(()=>{if(window.PATAuthenticated)indicators()});

async function siteConnection(action, key) {
  const message=$('sync-state');
  const controls=$('site-connect').querySelectorAll('input,button');
  controls.forEach(el=>el.disabled=true);
  if(action!=='status') message.textContent='กำลังติดต่อเว็บไซต์…';
  try {
    const result=await api('/api/site-sync',action==='status'?{}:{
      method:'POST',headers:{'X-PAT-Request':'local','Content-Type':'application/json'},
      body:JSON.stringify({action,key}),timeout:250000
    });
    $('pair-label').hidden=result.paired;
    $('unlink-site').hidden=!result.paired;
    const mode=result.paired?'เชื่อมต่อแล้ว · ส่งและรับข่าว':'รับข่าวจากเว็บไซต์เท่านั้น';
    $('site-connect').querySelector('summary').textContent='เชื่อมต่อเว็บไซต์ · '+mode;
    message.textContent=result.ok===false?'ซิงก์ไม่สำเร็จ โปรดตรวจสอบอินเทอร์เน็ตแล้วลองใหม่':
      result.time?'ซิงก์ล่าสุด '+timestamp(result.time)+' · เพิ่มบนเว็บไซต์ '+result.added+' ข่าว · รับใหม่ '+result.received+' ข่าว':mode;
    if(action!=='status' && result.received){await state();await articles()}
  }catch(e){message.textContent=e.message}
  finally {controls.forEach(el=>el.disabled=false)}
}
window.PATReady.then(()=>{
  if(!window.PATAuthenticated||window.PATWebsite)return;
  $('site-connect').hidden=false;
  $('sync-site').onclick=()=>siteConnection('sync');
  $('unlink-site').onclick=()=>siteConnection('unlink');
  $('pair-file').onchange=async e=>{
    const file=e.target.files[0];
    e.target.value='';
    if(!file)return;
    if(file.size>128||!file.name.endsWith('.patlink')){
      $('sync-state').textContent='กรุณาเลือกไฟล์ .patlink ของคุณ';return;
    }
    if(confirm('เชื่อมต่อและเผยแพร่ข้อมูลลิงก์ข่าวสาธารณะจากฟีดที่กำหนดโดยอัตโนมัติหรือไม่?'))
      await siteConnection('pair',(await file.text()).trim());
  };
  siteConnection('status');
});
