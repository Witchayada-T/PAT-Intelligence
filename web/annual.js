/* Annual reports use one local archive snapshot. No entries are posted to the public service. */
window.PATReady.then(() => {
  if (!window.PATAuthenticated || window.PATWebsite) return;
  const el = name => document.getElementById('annual-' + name);
  const yearNow = Number(bangkokDay().slice(0, 4));
  for (let year = yearNow; year >= 2015; year--)
    el('year').add(new Option('พ.ศ. ' + (year + 543) + ' (' + year + ')', String(year)));

  $('period-switch').hidden = false;
  function mode(annual) {
    $('period-range').setAttribute('aria-pressed', !annual);
    $('period-year').setAttribute('aria-pressed', annual);
    $('range-report').hidden = annual;
    el('report').hidden = !annual;
  }
  $('period-range').onclick = () => mode(false);
  $('period-year').onclick = () => mode(true);

  let report;
  const replies = new Map();
  const stage = el('stage');
  const answered = () => replies.size > 0;
  function reset() {
    report = undefined;
    replies.clear();
    el('result').hidden = true;
    el('months').replaceChildren();
    for (const field of ['output', 'reply']) el(field).value = '';
    for (const field of ['message', 'status', 'progress']) el(field).textContent = '';
  }
  // Protect locally pasted summaries while changing report settings.
  const filters = ['year','scope','limit','mode','impact'].map(el);
  let settings;
  for (const field of filters) field.onchange = () => {
    if (answered() && !confirm('การเปลี่ยนตัวเลือกจะล้างคำตอบที่วางไว้ ต้องการเปลี่ยนหรือไม่?')) {
      filters.forEach((f,i) => { if (f.type==='checkbox') f.checked=settings[i]; else f.value=settings[i]; });
      return;
    }
    reset();
  };

  function finalPrompt() {
    if (!report.batches.length) return report.final;
    const summaries = report.batches.filter(b => replies.has(b.code))
      .map(b => 'ชุด ' + b.code + '\n' + replies.get(b.code));
    return report.final + '\n\n<SUMMARIES>\n' +
      (summaries.join('\n\n') || '[วางหรือแนบบทสรุปแต่ละชุดพร้อมรหัสที่นี่]') + '\n</SUMMARIES>';
  }

  function showProgress() {
    const missing = report.batches.filter(b => !replies.has(b.code));
    el('progress').textContent = !report.batches.length ? '' :
      'วางผลสรุปแล้ว ' + replies.size + ' จาก ' + report.batches.length + ' ชุด' +
      (missing.length && !stage.value ? ' · ยังขาด ' + missing.map(b=>b.code).join(', ') +
        ' กรุณาแนบบทสรุปที่ขาดเมื่อใช้ Prompt รวม' : '');
  }
  function renderStage() {
    const batch = report.batches[stage.selectedIndex];
    el('prev').disabled = stage.selectedIndex === 0;
    el('next').disabled = !batch;
    el('output').value = batch ? batch.prompt : finalPrompt();
    el('title').textContent = batch ? batch.label : 'Master Prompt รวมรายปี พ.ศ. ' + (report.year + 543);
    el('replies').hidden = !batch;
    el('reply').value = replies.get(stage.value) || '';
    el('message').textContent = '';
    showProgress();
  }
  stage.onchange = renderStage;
  el('prev').onclick = () => { stage.selectedIndex--; renderStage(); };
  el('next').onclick = () => { stage.selectedIndex++; renderStage(); };
  el('reply').oninput = () => {
    const text = el('reply').value.trim();
    if (text) replies.set(stage.value, text);
    else replies.delete(stage.value);
    showProgress();
  };

  el('form').onsubmit = async event => {
    event.preventDefault();
    if (answered() && !confirm('สร้างชุดใหม่และล้างคำตอบชั่วคราวที่วางไว้หรือไม่?')) return;
    reset();
    settings = filters.map(f=>f.type==="checkbox"?f.checked:f.value);
    const [year, scope, limit, mode, impact] = settings;
    el('status').textContent = 'กำลังตรวจข่าวในเครื่อง…';
    const controls = [...filters,el('generate')];
    controls.forEach(f=>f.disabled=true);
    try {
      report = await post('assistant',{action:'annual_prompt',year:Number(year),scope,mode,impact,limit:Number(limit)});
      const covered = report.months.filter(m=>m.count).length;
      const end = new Intl.DateTimeFormat('th-TH',{timeZone:'Asia/Bangkok',dateStyle:'medium'}).format(new Date(report.end));
      el('status').textContent = '1 ม.ค. – ' + end + ' · ' + report.total + ' ข่าว · พบข้อมูล ' + covered + ' จาก 12 เดือน' +
        (report.total ? ' · ตรวจสอบความครอบคลุมก่อนสรุป' : ' · ไม่พบข่าวที่ตรงเกณฑ์ ลองเปลี่ยนปีหรือประเภทข่าว');
      for (const m of report.months) {
        const cell = node('div',undefined,m.future?'future':m.count?'available':'missing');
        cell.append(node('span',m.name),node('strong',m.future?'ยังไม่ถึง':m.count || 'ไม่มีข้อมูล'));
        el('months').append(cell);
      }
      if (!report.total) return;
      const multi = report.batches.length > 0;
      el('guide').textContent = multi ?
        'ใช้ Prompt ทีละชุดกับเครื่องมือ AI ที่ได้รับอนุญาต วางคำตอบในช่องของชุดนั้นก่อนกด “ถัดไป” เมื่อครบแล้วใช้ Prompt รวมรายปี หากมีบทสรุปอยู่แล้ว ให้เลือกชุดสุดท้ายและแนบบทสรุปโดยตรงได้' :
        'Prompt นี้มีข่าวที่ตรงเกณฑ์ทั้งหมดในปีที่เลือก คัดลอกหรือดาวน์โหลดเพื่อนำไปสรุปกับเครื่องมือ AI ที่ได้รับอนุญาต';
      el('navigation').hidden = el('all').hidden = !multi;
      stage.replaceChildren(...report.batches.map(b => new Option(b.label,b.code)),new Option('รวมรายปี',''));
      stage.selectedIndex = 0;
      renderStage();
      el('result').hidden = false;
    } catch (err) {
      el('status').textContent = 'สร้างชุดข่าวไม่สำเร็จ · ' + err.message;
    } finally {
      controls.forEach(f=>f.disabled=false);
    }
  };
  el('copy').onclick = async () => {
    try {
      await navigator.clipboard.writeText(el('output').value);
      el('message').textContent = 'คัดลอก Prompt แล้ว';
    } catch {
      el('output').select();
      el('message').textContent = 'กด Ctrl+C เพื่อคัดลอกข้อความที่เลือก';
    }
  };
  function download(suffix, text) {
    downloadData('PAT-annual-' + report.year + '-' + report.scope + '-' + suffix + '.txt', text, 'text/plain;charset=utf-8');
  }
  el('download').onclick = () => download(stage.value || 'final', el('output').value);
  el('all').onclick = () => download('all', [
    'ใช้ทีละชุด แล้วแนบผลสรุปทุกชุดกับ Master Prompt รวมรายปีที่ท้ายไฟล์',
    ...report.batches.map(b=>b.prompt), finalPrompt()
  ].join('\n\n────────────────────────\n\n'));
});
