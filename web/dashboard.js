/* Role-based PAT decision dashboard. All conclusions come from stored evidence. */
const directionText={positive:'บวก',negative:'ลบ',mixed:'ทั้งบวกและลบ',uncertain:'ยังไม่ทราบ'};
const confidenceText={high:'สูง',medium:'ปานกลาง',low:'ต่ำ'};
const timeframeText={immediate:'ภายใน 1 เดือน',medium:'3–12 เดือน',long:'1–3 ปี',unknown:'ยังไม่ทราบ'};
const severityText={high:'สูง',medium:'ปานกลาง',low:'ต่ำ',not_assessed:'ยังไม่ระบุ'};
const actionStatusText={assigned:'มอบหมายแล้ว',in_progress:'กำลังดำเนินการ',awaiting_review:'รอตรวจรับ',completed:'เสร็จสมบูรณ์',cancelled:'ยกเลิก'};

function formField(form,labelText,type='text'){
 const label=node('label',labelText),input=node(type==='textarea'?'textarea':'input');input.type=type==='textarea'?'text':type;input.id='dashboard-'+crypto.randomUUID();label.htmlFor=input.id;if(type==='textarea')input.rows=3;form.append(label,input);return input
}
function dashboardLink(item,label){const a=node('a',label||item.title);a.href=item.url;a.target='_blank';a.rel='noopener noreferrer';return a}
function groupPressures(items){const groups=new Map();for(const item of items){const key=[item.direction,item.severity,item.timeframe,item.confidence,item.rationale,item.estimated].join('|');if(!groups.has(key))groups.set(key,{...item,stories:[]});groups.get(key).stories.push(item)}return [...groups.values()]}

async function loadExecutive(){
 const period=$('dashboard-period').value,port=$('dashboard-port').value;$('executive-status').textContent='กำลังโหลดข้อมูลที่ตรวจทานแล้ว…';
 try{
  const [brief,actions]=await Promise.all([api('/api/brief?'+new URLSearchParams({period,port})),api('/api/actions')]);
  $('executive-status').textContent=brief.summary;$('executive-limitations').textContent=brief.limitations;
  $('exposure-grid').replaceChildren();
  for(const panel of brief.dimensions){
   const card=node('article',undefined,'exposure-card');card.dataset.dimension=panel.id;
   const hasReviewed=panel.pressures.some(x=>!x.estimated),hasEstimate=panel.pressures.some(x=>x.estimated);const head=node('div',undefined,'exposure-head');head.append(node('span',panel.label,'exposure-label'),node('span',hasReviewed?'ตรวจทานแล้ว':hasEstimate?'ประมาณการเบื้องต้น':'หลักฐานไม่พอ','review-state'));card.append(head,node('h3',panel.assessment));
   const positives=panel.pressures.filter(x=>x.direction==='positive'),negatives=panel.pressures.filter(x=>x.direction==='negative'),mixed=panel.pressures.filter(x=>!['positive','negative'].includes(x.direction));
   for(const [label,items,kind] of [['แรงส่งเชิงบวก',positives,'positive'],['แรงกดดันเชิงลบ',negatives,'negative'],['ประเด็นผสม / ยังไม่แน่ชัด',mixed,'mixed']]){
    if(!items.length)continue;const group=node('div',undefined,'pressure-group '+kind);group.append(node('strong',label));
    for(const item of groupPressures(items)){const row=node('div',undefined,'pressure-row');const basis=item.estimated?'ประมาณการจากข่าว · ยังไม่ใช่ผลจริง':'ตรวจโดย '+item.reviewer;row.append(node('p',item.rationale),node('small','ทิศทาง '+directionText[item.direction]+' · ระดับ '+severityText[item.severity]+' · '+timeframeText[item.timeframe]+' · ความมั่นใจ '+confidenceText[item.confidence]+' · '+basis));const evidence=node('details');evidence.append(node('summary','ข่าวประกอบ '+item.stories.length+' รายการ'));for(const story of item.stories){const line=node('p');line.append(dashboardLink(story));evidence.append(line)}row.append(evidence);group.append(row)}card.append(group)
   }
   if(!panel.pressures.length)card.append(node('p','ยังไม่มีหลักฐานเพียงพอสำหรับประมาณการในมิตินี้','empty-compact'));
   const evidence=node('details');evidence.append(node('summary','ดูหลักฐานที่เกี่ยวข้อง '+panel.evidence_count+' รายการ'));for(const source of panel.sources){const line=node('p');line.append(dashboardLink(source,source.publisher+' · '+source.title));evidence.append(line)}if(!panel.sources.length)evidence.append(node('p','ยังไม่มีหลักฐานในช่วงที่เลือก','meta'));card.append(evidence);$('exposure-grid').append(card)
  }
  $('priority-issues').replaceChildren();
  if(!brief.stories.length)$('priority-issues').append(node('p','ยังไม่มีข่าวที่ผ่านเกณฑ์ในช่วงและท่าเรือที่เลือก','empty'));
  for(const story of brief.stories){const card=node('article',undefined,'issue-row');const main=node('div');main.append(dashboardLink(story),node('p',story.publisher+' · '+timestamp(story.published_at),'meta'));card.append(main,node('span',story.reasons[0]||'รอตรวจความเกี่ยวข้อง','tag'));$('priority-issues').append(card)}
  renderActions(actions)
 }catch(error){$('executive-status').textContent='โหลดภาพรวมไม่สำเร็จ: '+error.message}
}

function renderActions(data){
 $('action-create').replaceChildren();$('action-list').replaceChildren();
 if(window.PATCanReview){
  const details=node('details',undefined,'action-create');details.append(node('summary','มอบหมายการดำเนินการใหม่'));const form=node('form');form.noValidate=true;
  const title=formField(form,'สิ่งที่ต้องดำเนินการ'),description=formField(form,'รายละเอียดและผลที่คาดหวัง','textarea'),due=formField(form,'กำหนดเสร็จ','date');
  const ownerLabel=node('label','ผู้รับผิดชอบ'),owner=node('select');owner.id='action-owner';ownerLabel.htmlFor=owner.id;for(const item of data.owners){const option=node('option',item.username);option.value=item.id;owner.append(option)}form.append(ownerLabel,owner);const error=node('p');error.setAttribute('role','alert');
  const submit=node('button','มอบหมายงาน');submit.type='submit';form.append(submit,error);form.onsubmit=async event=>{event.preventDefault();error.textContent='';if(!title.value.trim()||!due.value){error.textContent='ระบุงาน ผู้รับผิดชอบ และกำหนดเสร็จ';return}submit.disabled=true;try{await api('/api/actions',{method:'POST',headers:{'X-PAT-Request':'local','Content-Type':'application/json'},body:JSON.stringify({action:'create',title:title.value,description:description.value,owner_id:Number(owner.value),due_date:due.value})});await loadExecutive();feedback('มอบหมายงานและบันทึกประวัติแล้ว')}catch(e){error.textContent=e.message}finally{submit.disabled=false}};details.append(form);$('action-create').append(details)
 }
 if(!data.items.length)$('action-list').append(node('p','ยังไม่มีการดำเนินการที่มอบหมาย','empty'));
 for(const item of data.items){const card=node('article',undefined,'action-card');const head=node('div',undefined,'action-head');head.append(node('strong',item.title),node('span',actionStatusText[item.status],'status-chip '+item.status));card.append(head,node('p',item.description||'ไม่มีรายละเอียดเพิ่มเติม'),node('p','ผู้รับผิดชอบ '+item.owner_name+' · กำหนด '+new Intl.DateTimeFormat('th-TH',{dateStyle:'medium'}).format(new Date(item.due_date+'T00:00:00')),'meta'));if(item.completion_evidence)card.append(node('p','หลักฐาน: '+item.completion_evidence));if(item.cancelled_reason)card.append(node('p','เหตุผลยกเลิก: '+item.cancelled_reason,'meta'));
  const canOwner=item.owner_name===window.PATUsername&&!['completed','cancelled'].includes(item.status),canAdmin=window.PATCanReview&&!['completed','cancelled'].includes(item.status);
  if(canOwner||canAdmin){const form=node('form',undefined,'action-update');form.noValidate=true;const status=node('select');const allowed=canAdmin?['assigned','in_progress','awaiting_review','completed','cancelled']:['in_progress','awaiting_review'];for(const key of allowed){const option=node('option',actionStatusText[key]);option.value=key;status.append(option)}status.value=allowed.includes(item.status)?item.status:allowed[0];const evidence=formField(form,'หลักฐานการดำเนินงาน','textarea');evidence.value=item.completion_evidence||'';const reason=formField(form,'เหตุผลเมื่อยกเลิก','text');const save=node('button','บันทึกสถานะ');save.type='submit';const error=node('p');error.setAttribute('role','alert');form.prepend(status);form.append(save,error);form.onsubmit=async event=>{event.preventDefault();save.disabled=true;error.textContent='';try{await api('/api/actions',{method:'POST',headers:{'X-PAT-Request':'local','Content-Type':'application/json'},body:JSON.stringify({action:'update',id:item.id,status:status.value,completion_evidence:evidence.value,cancelled_reason:reason.value})});await loadExecutive();feedback('บันทึกสถานะและประวัติแล้ว')}catch(e){error.textContent=e.message}finally{save.disabled=false}};card.append(form)}
  const history=node('details');history.append(node('summary','ประวัติ '+item.history.length+' รายการ'));for(const h of item.history)history.append(node('p',timestamp(h.recorded_at)+' · '+h.actor_name+' · '+actionStatusText[h.status]+(h.note?' · '+h.note:''),'meta'));card.append(history);$('action-list').append(card)
 }
}

async function loadAnalyst(){
 try{const [brief,actions]=await Promise.all([api('/api/brief?period=active&port=all'),api('/api/actions')]);const awaiting=actions.items.filter(x=>x.status==='awaiting_review').length,active=actions.items.filter(x=>['assigned','in_progress'].includes(x.status)).length,dimensions=brief.dimensions.filter(x=>x.evidence_count>0).length;
  $('analyst-metrics').replaceChildren();for(const [label,value,detail] of [['ข่าวรอตรวจ',brief.total,'ช่วง 30 วันล่าสุด'],['มิติที่มีหลักฐาน',dimensions,'รายได้ ต้นทุน สินค้า ชื่อเสียง'],['งานกำลังดำเนินการ',active,'มอบหมายแล้วหรือกำลังทำ'],['งานรอตรวจรับ',awaiting,'ต้องยืนยันหลักฐาน']]){const card=node('article');card.append(node('span',label),node('strong',String(value)),node('small',detail));$('analyst-metrics').append(card)}
  $('analyst-queue').replaceChildren();for(const story of brief.stories.slice(0,6)){const row=node('article');row.append(node('span','รอตรวจ','queue-state'),dashboardLink(story),node('span',story.publisher,'meta'));$('analyst-queue').append(row)}if(!brief.stories.length)$('analyst-queue').append(node('p','ไม่มีข่าวในคิวช่วงนี้','empty'))
 }catch(e){$('analyst-queue').replaceChildren(node('p','โหลดโต๊ะนักวิเคราะห์ไม่สำเร็จ: '+e.message,'empty'))}
}

$('dashboard-period').onchange=loadExecutive;$('dashboard-port').onchange=loadExecutive;
for(const button of document.querySelectorAll('[data-open-view]'))button.onclick=()=>openView(button.dataset.openView);
document.querySelector('[data-view="executive"]').addEventListener('click',loadExecutive);document.querySelector('[data-view="analyst"]').addEventListener('click',loadAnalyst);
window.PATReady.then(()=>{if(!window.PATAuthenticated)return;$('news').hidden=true;$('executive').hidden=false;openView('executive');loadExecutive();if(window.PATCanReview)loadAnalyst()});
