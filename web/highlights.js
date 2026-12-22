// The desktop and public editions rank the same visible headlines. No analytics or AI requests.
window.PATBrief = (() => {
  const rules = [
    [8, 'การเดินทางหรือบริการอาจหยุดชะงัก', /ปิดท่า|ปิดช่องแคบ|ระงับ|หยุดชะงัก|ประท้วง|โจมตี|อุบัติเหตุ|ยกเลิก|น้ำท่วม|\b(closures?|shutdowns?|shuts?|closed|disrupt\w*|blockade|delays?|attacks?|strikes?|suspend\w*|halts?|rerout\w*|collision)\b/i],
    [6, 'นโยบายหรือกฎการค้า', /มาตรการ|ประกาศใช้|ภาษี|ครม\.|อนุมัติ|ศุลกากร|คว่ำบาตร|\b(tariffs?|sanctions?|approv\w*|regulations?|customs|bans?|duties|legislation)\b/i],
    [5, 'ราคา ค่าระวาง หรือดัชนีเศรษฐกิจ', /ค่าระวาง|เงินเฟ้อ|ดอกเบี้ย|ราคา|จีดีพี|ค่าเงินบาท|\b(freight rates?|inflation|gdp|prices?|interest rates?|surge\w*|slump\w*|plung\w*|record high|record low)\b/i],
    [4, 'การเปลี่ยนแปลงด้านการค้าและการขนส่ง', /เปิดเส้นทาง|ลงทุน|ส่งออก|นำเข้า|ขยาย|ท่าเรือแหลมฉบัง|\b(expand\w*|launch\w*|invest\w*|opens?|exports?|imports?|new service|new route|acqui\w*)\b/i],
    [3, 'เส้นทางขนส่งสำคัญ', /ทะเลแดง|ฮอร์มุซ|คลองสุเอซ|\b(red sea|hormuz|suez|panama canal)\b/i]
  ];
  function rank(rows, now=Date.now()) {
    const day=86400000, today=Math.floor((now+7*3600000)/day);
    const items=[];
    for (const row of rows) {
      const time=Date.parse(row.date), age=today-Math.floor((time+7*3600000)/day);
      if (!Number.isFinite(time) || time>now || age>6 || !/^https?:\/\//i.test(row.url)) continue;
      const rule=rules.find(([, ,pattern])=>pattern.test(row.title));
      if (!rule) continue;
      items.push({row,reason:rule[1],time,weight:rule[0]-age*1.4});
    }
    const seen = new Set();
    return items.sort((a,b)=>b.weight-a.weight || b.time-a.time).filter(({row})=>{
      const title=row.title.toLowerCase().replace(/[\s\p{P}]+/gu,'');
      if (seen.has(title) || seen.has(row.url)) return false;
      seen.add(title);seen.add(row.url);return true;
    }).slice(0,3);
  }
  function picker(root, onPick, onRange, onChange) {
    root.classList.add('brief-flags');
    root.innerHTML = '<h2>ข่าวเด่นที่ระบบแนะนำ</h2><p class="flag-intro"></p><div class="flag-list"></div>' +
      '<strong class="flag-question">เลือกข่าวจากรายการ หรือกำหนดช่วงวันที่เอง</strong>' +
      '<div class="flag-actions"><button type="button" class="outline" id="use-flags">สร้าง Master Prompt จากข่าวที่เลือก</button>' +
      '<button type="button" class="outline" id="use-range">เลือกช่วงวันที่เอง</button></div>';
    const list=root.querySelector('.flag-list'), pick=root.querySelector('#use-flags');
    const note=root.querySelector('.flag-intro'), ask=root.querySelector('.flag-question');
    let candidates=[], signature=null;
    const chosen=()=>candidates.filter((_,i)=>list.children[i].querySelector('input').checked).map(item=>item.row);
    pick.onclick=()=>{const picks=chosen();if(picks.length)onPick(picks)};
    root.querySelector('#use-range').onclick=onRange;
    function updatePick(){
      const count=chosen().length;
      pick.disabled=!count;
      pick.textContent=count?'สร้าง Master Prompt จาก '+count+' ข่าวที่เลือก':'สร้าง Master Prompt จากข่าวที่เลือก';
    }
    list.onchange=()=>{updatePick();onChange()};
    const formatter=new Intl.DateTimeFormat('th-TH',{timeZone:'Asia/Bangkok',dateStyle:'medium',timeStyle:'short'});
    return (rows,message='')=>{
      const next=rank(rows);
      const key=JSON.stringify([message,next]);
      if (signature===key) return false;
      signature=key;
      const selected=new Set(chosen().map(row=>row.url));
      candidates=next;
      list.replaceChildren();
      pick.hidden=pick.disabled=ask.hidden=!next.length;
      note.textContent=message || (next.length ? 'ระบบแนะนำจากคำสำคัญในพาดหัวช่วง 7 วันล่าสุด เลือกข่าวที่ต้องการเพื่อสร้างคำสั่งสำหรับนำไปใช้กับ AI' :
        'ยังไม่พบข่าวเด่นใน 7 วันล่าสุด ลองเปลี่ยนประเภทข่าวหรือเลือกช่วงวันที่เอง');
      for (const {row,reason} of next) {
        const item=document.createElement('div'), label=document.createElement('label');
        const check=document.createElement('input'), title=document.createElement('strong');
        const meta=document.createElement('div'), badge=document.createElement('span'), link=document.createElement('a');
        check.type='checkbox';check.checked=selected.has(row.url);
        title.textContent=row.title;
        badge.textContent='เหตุผลที่แนะนำ · '+reason;
        link.href=row.url;link.target='_blank';link.rel='noopener noreferrer';link.textContent=row.source+' ↗';
        label.className='check';label.append(check,title);
        meta.append(badge,link,formatter.format(new Date(row.date))+' น.');
        item.append(label,meta);list.append(item);
      }
      updatePick();
      return true;
    };
  }
  return {rank,picker};
})();
