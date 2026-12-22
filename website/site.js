'use strict';
const $ = id => document.getElementById(id);
const topics = {
  all: ['ทั้งหมด', 'grid'],
  pat_maritime_logistics: ['ท่าเรือและโลจิสติกส์', 'ship'],
  energy_costs: ['พลังงานและต้นทุน', 'bolt'],
  thai_economy: ['เศรษฐกิจไทย', 'chart'],
  global_economy: ['เศรษฐกิจโลก', 'globe'],
  economy_unspecified: ['เศรษฐกิจทั่วไป', 'news'],
  policy_announcements: ['นโยบายภาครัฐ', 'policy']
};
const paths = {
  arrow:'M4 12h16m-6-6 6 6-6 6',
  refresh:'M20 11a8 8 0 0 0-14-5L3 9m0-5v5h5M4 13a8 8 0 0 0 14 5l3-3m0 5v-5h-5',
  grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  ship: 'M3 17l-1-5 10-4 10 4-2 5M6 10V5h12v5M12 5V2m0 7v7M2 20q2 2 5 0t5 0 5 0 5 0',
  bolt: 'M14 2L4 14h7l-1 8 10-13h-7z',
  chart: 'M3 3v18h18M7 16v-4m5 4V6m5 10V9',
  globe: 'M22 12a10 10 0 1 0-20 0 10 10 0 1 0 20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20',
  policy: 'M2 9l10-6 10 6H2zm3 3v6m5-6v6m4-6v6m5-6v6M2 21h20',
  file: 'M13 2H5v20h14V8zM13 2v6h6M9 13h6m-6 4h5',
  search: 'M18 10a8 8 0 1 0-16 0 8 8 0 1 0 16 0m-2 6 6 6',
  filter: 'M3 7h5m5 0h8M3 17h9m5 0h4M8 4h5v6H8zm4 10h5v6h-5z',
  copy: 'M9 9h12v12H9zM5 15H3V3h12v2',
  download: 'M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5',
  save: 'M6 3h12v18l-6-4-6 4z',
  sort: 'M4 6h11M4 11h8M4 16h5M18 5v15l-3-3m3 3 3-3',
  calendar: 'M3 5h18v16H3zm5-3v6m8-6v6M3 11h18',
  news: 'M3 4h15v15a2 2 0 0 0 4 0V8m-2 13H5q-2 0-2-2zM7 9h7m-7 4h7m-7 4h4'
};
function icon(key) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[key]}"/></svg>`;
}
let news = archive.news;
let first = news.at(-1)?.date.slice(0,10);
let last = news[0]?.date.slice(0,10);
const format = new Intl.DateTimeFormat('th-TH',{dateStyle:'medium',timeZone:'Asia/Bangkok'});
const dateText = day => format.format(new Date(day));
const timeText = stamp => new Intl.DateTimeFormat('th-TH',{dateStyle:'short',timeStyle:'short',timeZone:'Asia/Bangkok'}).format(stamp);
const stampText = item => (item.initial_date ? 'อัปเดต ' : '')+dateText(item.date)+' · '+item.date.slice(11,16)+' น.';
const searchable = value => value.normalize('NFC').toLowerCase().replace(/[\u200b-\u200d\ufeff]/g,'');
let sources = [...new Set(news.map(n => n.source))].sort();
let saved;
try { saved = new Set(JSON.parse(localStorage.getItem('pat.saved') || '[]')); }
catch { saved = new Set(); }
const isPrompt = !!$('settings');
const isFront = !!$('front-stories');
const archiveStart='2026-09-24';
const bangkokToday=()=>new Date(Date.now()+7*3600000).toISOString().slice(0,10);
const redirectCatalog=isFront && (location.hash==='#saved'||['catalog','q','hours','page','from','to'].some(k=>new URLSearchParams(location.search).has(k)));
if(redirectCatalog) {
  location.replace('news.html'+location.search+location.hash);
}
document.querySelector('header').innerHTML = `<div class="wrap line">
  <a class="brand" href="index.html"><img src="mark.svg" width="40" height="40" alt="">PAT Intelligence</a>
  <nav aria-label="เมนูหลัก">
    <a id="home" href="news.html">${icon('news')}คลังข่าว</a>
    <a id="bookmarks" href="news.html#saved">${icon('save')}บันทึกไว้</a>
    <a ${isPrompt?'aria-current="page"':'class="primary"'} href="master-prompt.html">${icon('file')}Master Prompt</a>
  </nav></div>`;
document.querySelectorAll('[data-icon]').forEach(el => el.innerHTML = icon(el.dataset.icon));
function coverage(){
  if(isFront)return;
  document.querySelector('.coverage').innerHTML = !news.length ? 'ยังไม่มีข่าวเผยแพร่' : icon('calendar') +
  `ข่าวในคลัง ${dateText(first)} – ${dateText(last)} <i></i> ${sources.length} แหล่งข่าว`;
}
coverage();
document.querySelector('footer').innerHTML = `<div class="wrap line">
  <span>PAT Intelligence · ข่าวจากฟีดสาธารณะและลิงก์ในคลัง โปรดตรวจสอบข้อมูลจากต้นฉบับ</span>
</div>`;
function sourceLink(item) {
  const link = document.createElement('a');
  link.href = item.url;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  link.textContent = item.title;
  return link;
}
function setupCatalog() {
  const params = new URLSearchParams(location.search);
  let topic = Object.hasOwn(topics, params.get('catalog')) ? params.get('catalog') : 'all';
  let page = Math.max(1,parseInt(params.get('page'),10)||1);
  const filters = $('filters');
  $('q').value = params.get('q') || '';
  const preset='archive';
  for(const id of ['from','to']) $(id).value=params.get(id)||'';
  if($('from').value===archiveStart && !$('to').value) $('recent').value=preset;
  else if(!$('from').value && !$('to').value && ['1','6','24','168'].includes(params.get('hours'))) $('recent').value=params.get('hours');
  function rangeInfo(start,end,matches){
    const panel=$('period-info');
    panel.hidden=!start || !end || start>end;
    if(panel.hidden)return;
    const days=new Set(matches.map(item=>item.date.slice(0,10)));
    const months=new Map();
    const gap=[];
    const length=Math.round((Date.parse(end)-Date.parse(start))/86400000)+1;
    panel.hidden=length>3660 || length<1 || !Number.isFinite(length);
    if(panel.hidden)return;
    for(let i=0;i<length;i++){
      const day=new Date(Date.parse(start)+i*86400000).toISOString().slice(0,10);
      if(!days.has(day)) gap.push(dateText(day));
      const key=day.slice(0,7);
      if(!months.has(key))months.set(key,{from:day,count:0});
      months.get(key).to=day;
    }
    for(const row of matches)months.get(row.date.slice(0,7)).count++;
    $('period-stat').textContent=dateText(start)+' – '+dateText(end)+' · พบข่าว '+days.size+' จาก '+length+' วัน';
    $('period-months').replaceChildren();
    const monthName=new Intl.DateTimeFormat('th-TH',{month:'short',year:'2-digit',timeZone:'Asia/Bangkok'});
    if(months.size>1 && months.size<=24)for(const month of months.values()){
      const b=document.createElement('button');
      b.type='button';
      b.textContent=monthName.format(new Date(month.from))+' · '+month.count;
      b.onclick=()=>{$('recent').value='0';$('from').value=month.from;$('to').value=month.to;refresh()};
      $('period-months').append(b);
    }
    $('period-gaps').hidden=!gap.length;
    $('period-gaps').querySelector('span').textContent=gap.join(' · ');
  }
  for (const [key, [name, symbol]] of Object.entries(topics)) {
    const button = document.createElement('button');
    button.innerHTML = icon(symbol) + name;
    button.dataset.topic = key;
    button.onclick = () => { topic = key; refresh(); };
    document.querySelector('#topics .wrap').append(button);
  }
  function renderPublishers(){
  const active=new Set([...filters.querySelectorAll(':checked')].map(el=>el.value));
  $('publishers').querySelectorAll('label').forEach(el=>el.remove());
  for (const source of sources) {
    const label = document.createElement('label');
    label.className = 'check';
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.value = source;
    input.checked = active.has(source);
    const count = document.createElement('small');
    count.textContent = news.filter(item=>item.source===source).length;
    label.append(input,source,count);
    $('publishers').append(label);
  }
  }
  renderPublishers();
  function story(item) {
    const card = document.createElement('article');
    card.className = 'panel';
    card.innerHTML = `<div class="line"><div class="meta"><strong></strong><i></i><time></time></div>
      <button class="bookmark" type="button">${icon('save')}</button></div>
      <h3></h3><div class="line"><span class="tag ${item.topic}">${topics[item.topic][0]}</span>
      <a class="read" target="_blank" rel="noopener noreferrer">อ่านต้นฉบับ</a></div>`;
    card.querySelector('strong').textContent = item.source;
    const time=card.querySelector('time');
    time.dateTime=item.date;
    time.textContent=stampText(item);
    if(item.initial_date){
      time.className='revised';
      if(item.initial_date!==item.date){
        const previous=document.createElement('span');
        previous.textContent='เวลาเดิมในฟีด '+timeText(Date.parse(item.initial_date))+' น.';
        time.after(previous);
      }
    }
    card.querySelector('h3').append(sourceLink(item));
    card.querySelector('.read').href = item.url;
    const button = card.querySelector('button');
    function mark() {
      button.setAttribute('aria-pressed',saved.has(item.url));
      button.title = saved.has(item.url) ? 'นำออกจากรายการบันทึก' : 'บันทึกไว้ในเบราว์เซอร์';
      button.setAttribute('aria-label',button.title+' '+item.title);
    }
    mark();
    button.onclick = () => {
      if (saved.has(item.url)) saved.delete(item.url);
      else saved.add(item.url);
      try { localStorage.setItem('pat.saved',JSON.stringify([...saved])); }
      catch { button.after('บันทึกได้เฉพาะหน้านี้'); }
      if (location.hash==='#saved') render();
      else mark();
    };
    return card;
  }
  function render() {
    const onlySaved = location.hash==='#saved';
    $('home').classList.toggle('active',!onlySaved);
    $('bookmarks').classList.toggle('active',onlySaved);
    for (const b of document.querySelectorAll('[data-topic]')) b.setAttribute('aria-pressed',b.dataset.topic===topic);
    const selected = [...filters.querySelectorAll(':checked')].map(el=>el.value);
    const query = $('q').value.trim();
    const words=searchable(query).split(/\s+/).filter(Boolean);
    const start = $('from').value, end = $('to').value || (start?bangkokToday():'');
    const hours=Number($('recent').value)||0;
    const since=Date.now()-hours*3600000;
    const matches = news.filter(item =>
      (!hours || Date.parse(item.date)>=since) &&
      (!onlySaved || saved.has(item.url)) &&
      (topic==='all' || item.topic===topic) &&
      (!selected.length || selected.includes(item.source)) &&
      (!start || item.date.slice(0,10)>=start) && (!end || item.date.slice(0,10)<=end) &&
      words.every(word=>searchable(item.title+' '+item.source).includes(word)));
    const filtered=!!(query || hours || selected.length || topic!=='all' || start || end || onlySaved);
    const latest=$('latest-match');
    latest.hidden=!filtered || !matches.length;
    latest.textContent=latest.hidden?'':'ล่าสุดที่ตรงกับตัวกรอง · '+stampText(matches[0])+' (เวลาไทย)';
    rangeInfo(start,end,matches);
    if ($('order').value==='old') matches.reverse();
    const total=matches.length;
    const maximum=Number($('result-count').value);
    if(maximum && matches.length>maximum) matches.length=maximum;
    const pages = Math.ceil(matches.length/20);
    page = Math.min(page,pages||1);
    const state = new URLSearchParams({catalog:topic,page});
    if (query) state.set('q',query);
    if (hours) state.set('hours',hours);
    if (start) state.set('from',start);
    if ($('to').value) state.set('to',end);
    if (location.protocol!=='file:') history.replaceState(null,'','?'+state+location.hash);
    $('heading').innerHTML = (onlySaved?'บันทึกไว้':'รายการข่าว')+` <small>${matches.length<total?matches.length+" จาก "+total:total} รายการ</small>`;
    $('stories').replaceChildren(...matches.slice((page-1)*20,page*20).map(story));
    if (!matches.length) {
      $('stories').textContent = start && end && start>end ? 'วันที่เริ่มต้นต้องไม่เกินวันที่สิ้นสุด' :
        onlySaved && !saved.size ? 'กดรูปที่คั่นข่าวเพื่อบันทึกข่าวในเบราว์เซอร์นี้' : 'ไม่พบข่าว ลองเปลี่ยนคำค้นหาหรือล้างตัวกรอง';
    }
    $('pages').replaceChildren();
    for (let i=1; i<=pages && pages>1; i++) {
      if(i!==1 && i!==pages && Math.abs(page-i)>1){
        if(i===2 || i===pages-1) $('pages').append('…');
        continue;
      }
      const b = document.createElement('button');
      b.className = page===i?'primary':'outline';
      b.textContent = i;
      b.onclick = () => { page=i; render(); $('results').scrollIntoView(); };
      $('pages').append(b);
    }
  }
  function refresh() { page=1; render(); }
  filters.onsubmit = e => {e.preventDefault();synchronize(true)};
  // Filter on each keystroke. Check the publishers once the visitor finishes typing.
  $('q').addEventListener('input', e=>{
    clearTimeout(searchTimer);
    if(!e.isComposing && $('q').value.trim()) searchTimer=setTimeout(()=>synchronize(true),900);
  });
  $('q').onkeydown = e => {
    if (e.key==='Enter' && !e.isComposing) {e.preventDefault();synchronize(true)}
  };
  $('recent').onchange = ()=>{
    $('from').value=$('recent').value===preset?archiveStart:'';
    $('to').value='';
    refresh();
  };
  $('from').oninput=$('to').oninput=()=>{$('recent').value='0'};
  $('q').oninput = filters.oninput = $('result-count').onchange = $('order').onchange = window.onhashchange = refresh;
  filters.onreset = () => { clearTimeout(searchTimer); $('result-count').value='0';topic='all'; setTimeout(refresh); };
  $('toggle').onclick = () => $('toggle').setAttribute('aria-expanded',filters.classList.toggle('open'));
  render();
  return manual => {
    renderPublishers();
    if(manual){page=1;$('order').value='new'}
    render();
  };
}
const reportSections=['แก่นข่าวรายรายการ','ภาพรวมประเด็น','บทสรุปผู้บริหาร','รายละเอียดแยกตามประเด็น','รายการติดตามข่าวต่อ','ตรวจความครบถ้วน','แหล่งอ้างอิงและข้อจำกัดของข้อมูล'];
const reportCSS="\n*{box-sizing:border-box}body{font:17px/1.75 Tahoma,\"Leelawadee UI\",sans-serif;color:#173345;margin:auto;max-width:1140px;padding:3%;overflow-wrap:anywhere}header{background:#10344b;color:white;border-top:6px solid #16a49c;padding:24px}h1,h2,h3,p{margin:0 0 .6em}h1{font-size:1.85em}h2{font-size:1.36em;margin-top:1.6em;border-bottom:2px solid #127673;color:#113f54}h3{font-size:1.09em;line-height:1.45}b,a{color:#006761}a{text-underline-offset:3px}nav{display:flex;flex-wrap:wrap;gap:6px 20px;padding:15px;background:#edf6f6;font-size:.92em}table{width:100%;border-collapse:collapse}td,th{text-align:left;vertical-align:top;padding:12px;border-bottom:1px solid #cadadc}th{background:#17465a;color:white}tr:nth-child(even),article{background:#f4f8f9}td:first-child{font-weight:bold}table.news td:nth-child(2){width:64%}.news td:nth-child(3),.news td:last-child,small{font-size:.88em}article{padding:16px;margin:12px 0;border-left:3px solid #238680}li{margin:.6em 0}ul{padding-left:1.3em}:target{outline:2px solid #bc7a17;scroll-margin:12px}\n@media screen and (max-width:800px){body{font-size:16px}h1{font-size:1.5em}table,tbody,tr,td{display:block}thead{display:none}tr{border:1px solid #bdd4d7;margin:12px 0}td,table.news td:nth-child(2){width:100%;border:0;padding:6px 12px}td:first-child{background:#dceeee}}\n@page{size:A4;margin:14mm 12mm}@media print{body{font-size:10pt;line-height:1.48;padding:0}header,th,nav{color:#132f41;background:white;padding:5pt}td{padding:5pt}h2,h3,b{break-after:avoid}tr,article,li{break-inside:avoid}#s2,#s4{break-before:page}a{color:#164451}thead{display:table-header-group}#sources a[href^=http]::after{content:\"  \" attr(href);font-size:8pt}}\n";
function reportTemplate(scope,from,to,count,matching){
  const escape=value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  const period=[from,to].map(day=>new Date(day+'T00:00:00+07:00').toLocaleDateString('th-TH',{dateStyle:'long',timeZone:'Asia/Bangkok'}));
  const range=from===to?period[0]:period.join(' – ');
  const label=matching==null?'ข่าวเด่นที่เลือก '+count+' ข่าว':'เลือก '+count+' จาก '+matching+' ข่าวที่ตรงเกณฑ์';
  const nav=reportSections.map((s,i)=>'<a href="#s'+(i+1)+'">'+(i+1)+' '+s+'</a>').join(' ');
  const parts=[
    '<table class="news"><thead><tr><th>รหัสข่าว</th><th>พาดหัวต้นฉบับและแก่นข่าว</th><th>สำนักข่าวและวันที่เผยแพร่</th><th>ลิงก์ต้นฉบับ</th></tr></thead><tbody><tr id="nN"><td><a href="#aN">[N]</a></td><td><h3>{{พาดหัวเดิม}}</h3><b>ข่าวนี้เกี่ยวกับอะไร</b><p>{{เนื้อหา}}</p><b>ข้อมูลเชิงปริมาณหรือเชิงคุณภาพ</b><p>{{รายละเอียด}}</p><!-- เพิ่มผลที่เกิดขึ้นจากข่าวเมื่อยืนยันแล้วเท่านั้น --></td><td>{{สำนักข่าวและเวลาไทย}}</td><td><a href="{{URL}}">ต้นฉบับ [N]</a></td></tr></tbody></table>',
    '<table><thead><tr><th>ประเด็น</th><th>การเปลี่ยนแปลงที่สำคัญ</th><th>รหัสข่าว</th></tr></thead><tbody>{{แถวประเด็น}}</tbody></table>',
    '<p><b>{{ใจความหลัก}}</b> {{สถานการณ์พร้อมรหัสอ้างอิง}}</p>',
    '<article id="pK"><h3>{{ประเด็น}}</h3><p>{{ลำดับเหตุการณ์และข้อมูลจากแต่ละแหล่ง}}</p>{{อ้างอิง}}</article>',
    '<ul>{{กำหนดการเรียงตามเวลาพร้อมรหัส}}</ul>',
    '<table><thead><tr><th>รหัสหลักฐาน</th><th>ตำแหน่งแก่นข่าว</th><th>ประเด็นในส่วนที่ 4</th><th>อ้างอิง</th></tr></thead><tbody>{{แถวตรวจนับ}}</tbody></table>',
    '<ul id="sources"><li id="aN"><a href="#nN">[N]</a> {{สำนักข่าวและวันเผยแพร่}} <a href="{{URL}}">{{พาดหัวเดิม}}</a> {{ขอบเขตที่ตรวจได้}}</li></ul>'
  ];
  return '<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>รายงานสรุปข่าวระดับผู้บริหาร | '+range+'</title><style>'+reportCSS+'</style></head><body><header id="top">'+escape(scope)+'<h1>รายงานสรุปข่าวระดับผู้บริหาร</h1>'+range+' · เวลาไทย (Asia/Bangkok) · '+label+'</header><nav aria-label="สารบัญ"><b>สารบัญ</b> '+nav+'</nav>\n'+reportSections.map((s,i)=>'<h2 id="s'+(i+1)+'">0'+(i+1)+'　'+s+'</h2>'+parts[i]).join('\n')+'<a href="#top">กลับสู่สารบัญ</a></body></html>';
}
function reportInstructions(mode,scope,from,to,count,matching){
  if(mode!=='all')return 'ใช้หัวรายงานสีน้ำเงินเข้ม #10344b และเส้นสีเขียวอมฟ้า #16a49c แสดงช่วงวันที่เป็น พ.ศ. ตามเวลาไทย พร้อมสารบัญลิงก์ภายในเฉพาะหัวข้อที่มีจริง';
  return [
    'ใช้แม่แบบ HTML ด้านล่างในการสร้างไฟล์ PAT_News_'+from+'_'+to+'.html คงสี รูปแบบ ตาราง และลำดับ 7 ส่วน ใช้ปี พ.ศ. ในเนื้อหา และระบุวันเผยแพร่พร้อมเวลาไทยตามหลักฐาน แยก Feed update จากวันเผยแพร่',
    'สร้างแถวแก่นข่าวและแถวตรวจนับอย่างละ '+count+' แถว แทน N ด้วยรหัส 1 ถึง '+count+' และ K ด้วยลำดับประเด็น ทำซ้ำองค์ประกอบตามจำนวนจริง เชื่อม #nN #pK และ #aN ในตารางตรวจนับ พร้อมยอดรวม เชื่อมรหัสในทุกส่วนกลับไปยังแก่นข่าว',
    'เติมข้อความแทนที่ทั้งหมดและลบความคิดเห็นในแม่แบบก่อนส่ง หากมีเพียงคำอธิบายลิงก์ให้ติดป้ายกำกับตามจริง ระบุแยกรายแหล่งว่าอ่านครบ อ่านได้บางส่วน หรือใช้เฉพาะข้อมูลในคลัง หากไม่มีรายการติดตามให้แจ้งสั้น ๆ ในส่วนนั้น',
    'ใช้เฉพาะ URL ต้นฉบับจากหลักฐานใน href และลิงก์ภายในเท่านั้น เข้ารหัสอักขระ HTML ในข้อความและแอตทริบิวต์ ตรวจว่าไม่มีรหัสซ้ำ ลิงก์ภายในขาด หรือข้อความแม่แบบตกค้าง',
    reportTemplate(scope,from,to,count,matching)
  ].join('\n');
}

function setupPrompt() {
  const form=$('settings'), output=$('output');
  let customDates=false, selectedFlags=null, generatedDates='';
  const inScope=n=>$('scope').value==='pat' ? n.pat : n.topic!=='pat_maritime_logistics';
  function showFormat(){
    $('report-format').hidden=$('mode').value!=='all';
    if($('report-format').hidden) $('report-format').open=false;
  }
  $('mode').addEventListener('change',showFormat);
  showFormat();
  $('limit').value=archive.defaultLimit;
  $('limit').max=archive.maxLimit;
  function clearOutput(){
    output.value=$('message').textContent='';
    $('download').disabled=$('copy').disabled=true;
    $('preview-body').hidden=true;
  }
  function updateDates(){
    if (!last || customDates) return;
    $('to').value=last;
    $('from').value=new Date(Date.parse(last)-6*86400000).toISOString().slice(0,10);
  }
  function select(picks=null){
    clearOutput();
    const start=$('from').value,end=$('to').value;
    const valid=!!picks || (form.checkValidity() && start<=end);
    const matches=picks || (valid ? news.filter(n=>n.date.slice(0,10)>=start && n.date.slice(0,10)<=end &&
      inScope(n) && (!$('saved').checked || saved.has(n.url))) : []);
    const items=picks || matches.slice(0,Number($('limit').value));
    $('count').textContent=!valid ? 'ตรวจสอบช่วงวันที่และจำนวนข่าว 1–50 รายการ' :
      items.length ? `เลือก ${items.length} จาก ${matches.length} รายการ เรียงจากใหม่ไปเก่า` : 'ไม่พบข่าว ลองเปลี่ยนช่วงวันที่หรือประเภทสรุป';
    $('selection').hidden=!items.length;
    $('selection').querySelector('summary').textContent=`ตรวจสอบข่าวที่เลือก (${items.length})`;
    $('selection').querySelector('ol').replaceChildren(...items.map(n=>{
      const li=document.createElement('li');
      li.append(sourceLink(n),' · '+n.source+' · '+stampText(n));
      return li;
    }));
    $('generate').disabled=!items.length;
    $('generate').lastChild.textContent='สร้าง Master Prompt'+(items.length?' · '+items.length+' ข่าว':'');
    return {items,matching:matches.length};
  }
  function generate(picks=null,focus=true){
    const {items,matching}=select(picks);
    if(!items.length)return;
    const dates=items.map(n=>n.date.slice(0,10)).sort();
    const from=picks?dates[0]:$('from').value,to=picks?dates.at(-1):$('to').value;
    generatedDates=from+'-'+to;
    const evidence=items.map((n,i)=>[
      `[${i+1}] Publisher: ${n.source}`, 'Published: '+(n.initial_date||n.date), ...(n.initial_date?['Feed update: '+n.date]:[]), 'Catalog: '+topics[n.topic][0],
      'คำอธิบายลิงก์: '+n.title, 'URL: '+n.url
    ].join('\n')).join('\n\n');
    const key=$('scope').value+'-'+$('mode').value;
    output.value=[archive.prompts[key],'',
      reportInstructions($('mode').value,$('scope').selectedOptions[0].textContent,from,to,items.length,picks?null:matching),'',
      'หลักฐานในคลังเป็นพาดหัวหรือคำอธิบายลิงก์ หากตรวจต้นฉบับไม่ได้ให้ระบุข้อจำกัด ห้ามแต่งพาดหัวหรือรายละเอียด',
      `ช่วงวันที่ข่าวตามเวลา Asia/Bangkok: ${from} ถึง ${to}`,
      'แค็ตตาล็อก: '+$('scope').selectedOptions[0].textContent,
      picks ? `ผู้ใช้เลือกข่าวเด่น ${items.length} ข่าว` : `ผู้ใช้กำหนดจำนวนสูงสุด: ${$('limit').value} ข่าว เลือกหลักฐานจริง ${items.length} จาก ${matching} ข่าวที่ตรงเกณฑ์`,
      '', '<DAILY_NEWS_EVIDENCE>',evidence,'</DAILY_NEWS_EVIDENCE>'].join('\n');
    $('preview-body').hidden=false;
    $('download').disabled=$('copy').disabled=false;
    $('message').textContent='สร้าง Master Prompt แล้ว กรุณาตรวจสอบก่อนนำไปใช้';
    if(focus){
      $('copy').focus({preventScroll:true});
      $('preview-body').scrollIntoView?.({block:'start'});
    }
  }
  function chooseRange(){
    selectedFlags=null;
    $('custom-range').hidden=false;
    select();
    $('custom-range').scrollIntoView?.({block:'start'});
    $('from').focus({preventScroll:true});
  }
  const flags=PATBrief.picker($('flagged'),picks=>{
    selectedFlags=picks;
    $('custom-range').hidden=true;
    generate(picks);
  },chooseRange,()=>{if(selectedFlags){selectedFlags=null;clearOutput()}});
  for(const b of document.querySelectorAll('[data-days]')){
    b.onclick=()=>{
      const today=new Date(Date.now()+7*3600000);
      $('to').value=today.toISOString().slice(0,10);
      $('from').value=b.dataset.days==='archive'?archiveStart:new Date(today-(Number(b.dataset.days)-1)*86400000).toISOString().slice(0,10);
      customDates=true;select();
    };
  }
  form.oninput=$('custom-range').oninput=e=>{
    if(e.target.id==='depth')return;
    if(['from','to'].includes(e.target.id))customDates=true;
    if(e.target.id==='scope'){
      flags(news.filter(inScope));
      selectedFlags=null;
    }
    if(selectedFlags){selectedFlags=null;clearOutput()}
    else if(!$('custom-range').hidden) select();
    else clearOutput();
  };
  form.onsubmit=e=>{e.preventDefault();if(!$('custom-range').hidden) generate()};
  $('copy').onclick=async()=>{
    try{
      await navigator.clipboard.writeText(output.value);
      $('message').textContent='คัดลอก Master Prompt แล้ว';
    }catch{
      output.select();
      $('message').textContent='เลือกข้อความแล้ว กด Ctrl+C หรือ ⌘C เพื่อคัดลอก';
    }
  };
  $('download').onclick=()=>{
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([output.value],{type:'text/plain;charset=utf-8'}));
    link.download='PAT-master-prompt-'+generatedDates+'.txt';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
  return ()=>{
    updateDates();
    const changed=flags(news.filter(inScope));
    if(selectedFlags){
      if(changed){
        $('message').textContent='มีข่าวเด่นชุดใหม่ · Prompt นี้ยังใช้ชุดเดิม กดสร้างจากข่าวเด่นอีกครั้งเพื่อเปลี่ยนชุด';
      }
      return;
    }
    if(output.value){
      const previous=output.value;
      generate(null,false);
      if(output.value && output.value!==previous)
        $('message').textContent='อัปเดต Master Prompt ด้วยข่าวล่าสุดแล้ว กรุณาตรวจสอบอีกครั้งก่อนคัดลอก';
    }else select();
  };
}
const service = archive.service ?? 'https://pat-intelligence.basicscarf512.chatgpt.site';
const syncStatus = $('sync-status');
let searchTimer, pendingSearch=false;
function setupFront(){
  const list=$('front-stories');
  list.textContent='กำลังโหลดข่าวล่าสุด…';
  for(const [key,[label,symbol]] of Object.entries(topics)){
    if(key==='all') continue;
    const link=document.createElement('a');
    link.href='news.html?catalog='+key;
    link.innerHTML=icon(symbol)+label;
    $('by-topic').append(link);
  }
  return ()=>{
    $('today').textContent=new Intl.DateTimeFormat('th-TH',{dateStyle:'full',timeZone:'Asia/Bangkok'}).format(new Date());
    list.replaceChildren(...news.slice(0,8).map(item=>{
      const article=document.createElement('article');
      article.innerHTML='<div class="meta"><strong></strong><time></time></div><h3></h3><a class="tag"></a>';
      article.querySelector('strong').textContent=item.source;
      const time=article.querySelector('time');
      time.dateTime=item.date;
      time.textContent=stampText(item);
      article.querySelector('h3').append(sourceLink(item));
      const tag=article.querySelector('a.tag');
      tag.href='news.html?catalog='+item.topic;
      tag.textContent=topics[item.topic][0];
      tag.classList.add(item.topic);
      return article;
    }));
    if(!news.length)list.textContent='ยังไม่มีข่าวในคลัง';
  };
}
const changed = isFront ? setupFront() : isPrompt ? setupPrompt() : setupCatalog();
const sleep = ms => new Promise(resolve=>setTimeout(resolve,ms));
let checking = false;

async function synchronize(manual=false,scheduled=false) {
  if(manual) clearTimeout(searchTimer);
  if(checking){
    if(manual)pendingSearch=true;
    return;
  }
  checking=true;
  $('collect').disabled=$('depth').disabled=true;
  $('collect').setAttribute('aria-busy','true');
  syncStatus.textContent = manual?'กำลังตรวจข่าวจาก 8 แหล่ง · สูงสุด '+$('depth').value+' ข่าวต่อแหล่ง…':'กำลังตรวจข่าวใหม่…';
  try {
    let result, joined=false, retried=false, failed=false;
    for(let attempt=0;attempt<12;attempt++){
      const upgrade=manual && joined && !retried && !result?.running && result?.limit<Number($('depth').value);
      if(upgrade)retried=true;
      const action = upgrade ? 'collect' : attempt ? 'news' : manual ? 'collect' : scheduled ? 'check' : 'news';
      const options = {cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(26000)};
      if(action==='collect') Object.assign(options,{method:'POST',headers:{'X-PAT-Request':'collect'}});
      const query=action==='collect'?'?limit='+$('depth').value:'';
      let response;
      try {
        response=await fetch(service+'/api/'+action+query,options);
        if(!response.ok) throw Error('Offline');
      } catch (error) {
        if (action!=='news') {
          failed=true;
          retried=true;
          continue; // Get the last good snapshot, explicitly marked as stale.
        }
        throw error;
      }
      if(action==='check') continue;
      result=await response.json();
      if(result.running){
        joined=true;
        syncStatus.textContent='กำลังดึงข่าวจากแหล่งข่าวร่วมกับผู้ใช้อื่น…';
      }else if(manual && joined && !retried && result.limit<Number($('depth').value))continue;
      else if(result.checkedAt || attempt>0) break;
      await sleep(1800);
    }
    if(!Array.isArray(result.news)) throw Error('No snapshot');
    let incomplete=false;
    if(!isFront){
      let page=result;
      while(page.hasMore && page.news.length){
        const tail=page.news.at(-1);
        const cursor=new URLSearchParams({before:tail.date,afterUrl:tail.url});
        try{
          const response=await fetch(service+'/api/news?'+cursor,{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(26000)});
          if(!response.ok)throw Error('Archive unavailable');
          page=await response.json();
          if(!Array.isArray(page.news) || page.news.at(-1)?.url===tail.url)throw Error('Invalid page');
          result.news.push(...page.news);
        }catch{incomplete=true;break}
      }
    }
    const merged=new Map((incomplete?news:archive.news).map(row=>[row.url,row]));
    for(const row of result.news){
      if(!row || !Object.hasOwn(topics,row.topic) || row.topic==='all' || !/^https:\/\//.test(row.url)
        || typeof row.title!=='string' || typeof row.source!=='string' || !Number.isFinite(Date.parse(row.date))) continue;
      const previous=merged.get(row.url);
      if(!previous || Date.parse(row.date)>=Date.parse(previous.date)) merged.set(row.url,row);
    }
    news=[...merged.values()].sort((a,b)=>Date.parse(b.date)-Date.parse(a.date));
    sources=[...new Set(news.map(n=>n.source))].sort();
    first=news.at(-1)?.date.slice(0,10);
    last=news[0]?.date.slice(0,10);
    coverage();
    changed(manual);
    const ok=result.sources.filter(s=>s.ok).length;
    const inspected=result.sources.reduce((n,s)=>n+(s.checked||0),0);
    const prefix=manual ? (joined?'ใช้ผลตรวจร่วมกัน · ':'')+'ตรวจ '+inspected+' รายการ · '+(result.added||result.revised?'ข่าวใหม่ '+(result.added||0)+' · อัปเดต '+(result.revised||0):'ไม่มีข่าวใหม่หรือการแก้ไขในฟีดที่ตรวจได้')+' · ':'';
    syncStatus.textContent=failed?'ตรวจข่าวครั้งนี้ไม่สำเร็จ · แสดงข้อมูลเดิม'+(result.lastSuccess?' ณ '+timeText(result.lastSuccess)+' น.':''):
      result.running?'กำลังรวบรวมข่าว โปรดตรวจอีกครั้งในอีกสักครู่':
      !ok?'ตรวจข่าวไม่สำเร็จ · แสดงข่าวที่เก็บไว้'+(result.lastSuccess?' ณ '+timeText(result.lastSuccess):''):
      prefix+'ตรวจเมื่อ '+timeText(result.checkedAt)+' น. · สำเร็จ '+ok+'/'+result.sources.length+' แหล่ง';
    if(news.length)syncStatus.textContent+=' · '+(news[0].initial_date?'ข่าวล่าสุดอัปเดต ':'ข่าวล่าสุดเผยแพร่ ')+timeText(Date.parse(news[0].date))+' น. (เวลาไทย)';
    if(result.appSync) syncStatus.textContent+=' · ซิงก์จากแอป '+timeText(result.appSync)+' น.';
    if((isFront||isPrompt) && ok && !failed && !result.running && result.checkedAt){
      syncStatus.textContent=(isPrompt&&(result.added||result.revised)?'ข่าวใหม่ '+(result.added||0)+' · อัปเดต '+(result.revised||0)+' · ':'')+'ตรวจเมื่อ '+timeText(result.checkedAt)+' น. (เวลาไทย) · สำเร็จ '+ok+'/'+result.sources.length+' แหล่ง';
    }
    if(incomplete)syncStatus.textContent+=' · โหลดคลังย้อนหลังได้บางส่วน กรุณาลองอีกครั้ง';
    if(!isPrompt && !isFront) {
      const report=$('feed-report');
      report.hidden=!result.sources.length;
      report.querySelector('ul').replaceChildren(...result.sources.map(s=>{
        const li=document.createElement('li');
        li.textContent=s.name+' · '+(s.ok?'ผ่านเกณฑ์ '+s.matched+' จาก '+s.checked+' ข่าว'+(s.published?' · ข่าวล่าสุดในฟีด '+timeText(Date.parse(s.published))+' น.':'')+(s.latest?' · ล่าสุดที่ผ่านเกณฑ์ '+timeText(Date.parse(s.latest))+' น.':''):'ไม่พร้อมใช้งาน');
        return li;
      }));
    }
  } catch {
    if(isFront)changed(false);
    syncStatus.textContent='เชื่อมต่อคลังออนไลน์ไม่ได้ · แสดงข่าวที่เก็บไว้';
  } finally {
    checking=false;
    $('collect').disabled=$('depth').disabled=false;
    $('collect').removeAttribute('aria-busy');
    if(pendingSearch){pendingSearch=false;synchronize(true)}
  }
}
// A reload is a fresh check, regardless of the periodic timer. Never persist a search term here.
try {
  const savedDepth=sessionStorage.getItem('pat.depth');
  if(['20','50','200'].includes(savedDepth)) $('depth').value=savedDepth;
} catch {}
$('depth').addEventListener('change',()=>{
  try {sessionStorage.setItem('pat.depth',$('depth').value)} catch {}
});
$('collect').onclick=()=>synchronize(true);
if(isPrompt) changed(false);
if(isFront)$('today').textContent=new Intl.DateTimeFormat('th-TH',{dateStyle:'full',timeZone:'Asia/Bangkok'}).format(new Date());
if(!redirectCatalog) synchronize(true);
window.addEventListener('pageshow',event=>{if(event.persisted)synchronize(true)});
setInterval(()=>{if(!document.hidden)synchronize(false,true)},5*60*1000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)synchronize(false,true)});
