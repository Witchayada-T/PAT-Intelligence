import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {JSDOM} from 'jsdom';

const page = file => readFileSync(new URL('../website/'+file,import.meta.url),'utf8');
const story = (id,pat=true) => ({
  date:'2026-12-'+id+'T10:00:00+07:00',url:'https://container-news.com/'+id,
  source:'Container News',title:'Story '+id,topic:pat?'pat_maritime_logistics':'global_economy',pat
});
test('Master Prompt uses current results, preserves selected dates, and refreshes generated evidence', async t=>{
  const dom=new JSDOM(page('master-prompt.html'),{url:'https://example.org/master-prompt.html',runScripts:'outside-only'});
  const win=dom.window;
  t.after(()=>win.close());
  const el=id=>win.document.getElementById(id);
  const errors=[];
  win.addEventListener('error',event=>errors.push(event.error));
  const news=[story(21),story(20),story(19,false)];
  const calls=[];
  win.fetch=async (url,opts)=>{
    calls.push([url,opts.method]);
    return {ok:true,json:async()=>({news,checkedAt:Date.now(),sources:[{ok:true,checked:3}],ran:true,added:1})};
  };
  const wait=async()=>{
    for(let i=0;i<12&&el('collect').disabled;i++) await new Promise(r=>setImmediate(r));
    assert.equal(el('collect').disabled,false);
    assert.deepEqual(errors,[]);
    assert.match(el('sync-status').textContent,/1\/1/);
  };
  win.archive={service:'',news:[story(10)],prompts:{'pat-all':'PAT:','economy-all':'ECON:'},defaultLimit:10,maxLimit:50};
  win.eval(readFileSync(new URL('../web/highlights.js',import.meta.url),'utf8'));
  win.eval(page('site.js'));
  await wait();
  assert.equal(el('custom-range').hidden,true);
  el('use-range').click();
  assert.equal(el('to').value,'2026-12-21');
  assert.match(el('count').textContent,/เลือก 2 จาก 2/);
  el('limit').value=1;
  el('generate').click();
  assert.match(el('output').value,/^PAT:/);
  assert.match(el('output').value,/Story 21/);
  assert.equal(el('report-format').hidden,false);
  assert.equal(el('report-format').querySelectorAll('li').length,7);
  assert.match(el('output').value,/เลือก 1 จาก 2 ข่าวที่ตรงเกณฑ์/);
  assert.match(el('output').value,/PAT_News_2026-12-15_2026-12-21\.html/);
  assert.doesNotMatch(el('output').value,/Story 20/);
  assert.equal(el('copy').disabled,false);
  news.push(story(22));
  el('depth').value='200';
  el('collect').click();
  await wait();
  assert.deepEqual(calls.at(-1),['/api/collect?limit=200','POST']);
  assert.match(el('output').value,/Story 22/);
  el('to').value='2026-12-20';
  el('to').dispatchEvent(new win.Event('input',{bubbles:true}));
  assert.equal(el('output').value,'');
  el('scope').value='economy';
  el('generate').click();
  assert.match(el('output').value,/^ECON:/);
  assert.match(el('output').value,/Story 19/);
  el('collect').click();
  await wait();
  assert.equal(el('to').value,'2026-12-20');
  el('saved').click();
  assert.equal(el('generate').disabled,true);
  assert.equal(el('download').disabled,true);
});

test('flag before prompting, include only checked links and omit PAT impact analysis',async t=>{
  const dom=new JSDOM(page('master-prompt.html'),{url:'https://example.org/master-prompt.html',runScripts:'outside-only'});
  const w=dom.window;
  t.after(()=>w.close());
  const el=id=>w.document.getElementById(id);
  const news=['Port closure announced','Tariffs on container traffic','Terminal opens','Terminal opens','Holiday greeting','Old strike'].map((title,i)=>({
    ...story(i+1),title,date:new Date(Date.now()-(i===5?12:i)*86400000).toISOString()
  }));
  w.fetch=async()=>({ok:true,json:async()=>({news,checkedAt:Date.now(),sources:[{ok:true}]})});
  w.archive={news:[],service:'',defaultLimit:10,maxLimit:50,prompts:{
    'pat-all':'NEWS ONLY','pat-important':'IMPORTANT ONLY'
  }};
  w.eval(readFileSync(new URL('../web/highlights.js',import.meta.url),'utf8'));
  w.eval(page('site.js'));
  await new Promise(r=>setImmediate(r));
  assert.equal(el('output').value,'');
  assert.equal(el('impact'),null);
  assert.equal(el('mode').value,'all');
  const flags=w.document.querySelectorAll('#flagged input');
  assert.equal(flags.length,3);
  assert.ok([...flags].every(flag=>!flag.checked));
  assert.ok(el('use-flags').disabled);
  assert.equal(el('use-flags').className,el('use-range').className);
  flags[0].click();flags[2].click();
  assert.match(el('use-flags').textContent,/Master Prompt จาก 2 ข่าวที่เลือก/);
  el('use-flags').click();
  assert.match(el('output').value,/^NEWS ONLY/);
  assert.match(el('output').value,/ข่าวเด่นที่เลือก 2 ข่าว/);
  assert.match(el('output').value,/Port closure/);
  assert.doesNotMatch(el('output').value,/Tariffs|Holiday greeting|Old strike/);
  assert.equal(el('output').value.match(/^URL: /gm).length,2);
  el('mode').value='important';el('mode').dispatchEvent(new w.Event('input',{bubbles:true}));
  assert.equal(el('output').value,'');
  el('use-flags').click();
  assert.match(el('output').value,/^IMPORTANT ONLY/);
  assert.doesNotMatch(el('output').value,/<!doctype html>/);
  el('mode').dispatchEvent(new w.Event('change'));
  assert.equal(el('report-format').hidden,true);
  el('use-range').click();
  assert.equal(el('output').value,'');
  assert.equal(el('custom-range').hidden,false);
});

test('a keyword search refreshes public feeds and filters by the rolling publication time',async t=>{
  const dom=new JSDOM(page('news.html'),{url:'https://example.org/',runScripts:'outside-only'});
  const w=dom.window;
  t.after(()=>w.close());
  const el=id=>w.document.getElementById(id);
  const recent=(id,hours,title)=>({...story(id),title,date:new Date(Date.now()-hours*3600000).toISOString()});
  const news=[recent(1,2,'port older'),recent(2,0.5,'steel terminal')];
  const calls=[];
  w.fetch=async(url,options)=>{
    calls.push([url,options.method]);
    if (url.startsWith('/api/collect'))news.push(recent(3,0.1,'port today'));
    return {ok:true,json:async()=>({news,checkedAt:Date.now(),sources:[{ok:true,checked:3}],ran:true,added:1})};
  };
  w.archive={news:[],service:''};w.eval(page('site.js'));
  await new Promise(r=>setImmediate(r));
  el('recent').value='1';el('recent').dispatchEvent(new w.Event('change'));
  el('q').value='port';el('q').dispatchEvent(new w.Event('input'));
  el('q').dispatchEvent(new w.KeyboardEvent('keydown',{key:'Enter',cancelable:true}));
  await new Promise(r=>setImmediate(r));
  assert.deepEqual(calls.at(-1),['/api/collect?limit=50','POST']);
  assert.equal(el('stories').children.length,1);
  assert.match(el('stories').textContent,/port today/);
  assert.match(el('sync-status').textContent,/ข่าวล่าสุดเผยแพร่/);
  assert.equal(el('q').value,'port');
  el('recent').value='6';el('recent').dispatchEvent(new w.Event('change'));
  assert.equal(el('stories').children.length,2);
  assert.match(el('stories').firstChild.textContent,/port today/);
});

test('each page load collects immediately and shows a revised link in recent search',async t=>{
  const calls=[];
  const original=new Date(Date.now()-6*3600000).toISOString(), revision=new Date(Date.now()-60000).toISOString();
  for(const file of ['news.html','news.html','master-prompt.html']){
    const dom=new JSDOM(page(file),{url:'https://example.org/'+file+'?q=chip+export&hours=1',runScripts:'outside-only'});
    const w=dom.window;
    t.after(()=>w.close());
    const el=id=>w.document.getElementById(id);
    const initial={...story(1),title:'Chip rules',date:original};
    w.archive={service:'',news:[initial],defaultLimit:10,maxLimit:50,prompts:{}};
    w.sessionStorage.setItem('pat.depth','200');
    w.fetch=async(url,options)=>{
      calls.push([url,options.method]);
      return {ok:true,json:async()=>({news:[{...initial,title:'New chip rules for export',date:revision,initial_date:original}],checkedAt:Date.now(),sources:[{ok:true,checked:1}],revised:1,added:0})};
    };
    w.eval(readFileSync(new URL('../web/highlights.js',import.meta.url),'utf8'));
    w.eval(page('site.js'));
    await new Promise(r=>setImmediate(r));
    assert.deepEqual(calls.at(-1),['/api/collect?limit=200','POST']);
    assert.match(el('sync-status').textContent,/อัปเดต 1/);
    if (file==='news.html'){
      assert.equal(el('stories').children.length,1);
      assert.match(el('stories').textContent,/New chip rules for export/);
      assert.match(el('latest-match').textContent,/อัปเดต/);
    }
  }
  assert.equal(calls.length,3);
});

test('home shows the eight newest stories with news, search and prompt shortcuts', async t=>{
  const dom=new JSDOM(page('index.html'),{url:'https://site.example/',runScripts:'outside-only'});
  const w=dom.window;
  t.after(()=>w.close());
  const doc=w.document;
  w.archive={service:'',news:[story(10)]};
  const calls=[];
  w.fetch=async(url,options)=>{
    calls.push([url,options.method]);
    return {ok:true,json:async()=>({news:Array.from({length:10},(_,i)=>story(i+11)),sources:[{name:'test',ok:true}],checkedAt:Date.now()})}
  };
  w.eval(page('site.js'));
  await new Promise(r=>setImmediate(r));
  assert.deepEqual(calls,[['/api/collect?limit=50','POST']]);
  assert.equal(doc.querySelectorAll('#front-stories article').length,8);
  assert.equal(doc.querySelector('#front-stories h3 a').textContent,'Story 20');
  assert.equal(doc.querySelector('form').getAttribute('action'),'news.html');
  assert.equal(doc.querySelector('#bookmarks').getAttribute('href'),'news.html#saved');
  assert.deepEqual([...doc.querySelectorAll('.shortcut')].map(a=>a.getAttribute('href')),['news.html','master-prompt.html']);
});

test('Bangkok archive preset merges older links and exposes gaps in a custom range',async t=>{
  const dom=new JSDOM(page('news.html'),{url:'https://example.org/news.html?from=2026-09-24',runScripts:'outside-only'});
  const w=dom.window;
  t.after(()=>w.close());
  const el=id=>w.document.getElementById(id);
  const dated=(n,date)=>({...story(n),date:date+'T00:01:00+07:00'});
  w.archive={news:[dated(1,'2026-09-23'),dated(2,'2026-09-24')],service:''};
  w.fetch=async url=>({ok:true,json:async()=>url.includes('before=')?
    {news:[dated(3,'2026-09-26')]}:{news:[dated(4,'2026-10-02')],hasMore:true,checkedAt:Date.now(),sources:[{ok:true}]}});
  w.eval(page('site.js'));
  await new Promise(r=>setImmediate(r));
  assert.equal(el('recent').value,'archive');
  assert.equal(el('stories').children.length,3);
  el('period-months').firstChild.click();
  assert.equal(el('stories').children.length,2);
  assert.match(el('period-stat').textContent,/2 จาก 7 วัน/);
  assert.equal(el('period-gaps').hidden,false);
  assert.match(w.location.search,/to=2026-09-30/);
  el('recent').value='archive';el('recent').dispatchEvent(new w.Event('change'));
  assert.equal(el('to').value,'');
  assert.equal(el('stories').children.length,3);
});

test('full report template preserves Thai dates, section links and print layout',t=>{
  const dom=new JSDOM(page('master-prompt.html'),{runScripts:'outside-only'});
  const w=dom.window;
  t.after(()=>w.close());
  const js=page('site.js');
  const template=w.eval(js.slice(js.indexOf('const reportSections'),js.indexOf('function setupPrompt'))+';reportTemplate');
  for(const count of [1,5,50]){
    const html=template('<script>','2026-12-21','2026-12-22',count,count+3);
    const doc=new w.DOMParser().parseFromString(html,'text/html');
    assert.equal(doc.querySelector('script'),null);
    assert.ok(doc.querySelector('header').textContent.includes('เลือก '+count+' จาก '+(count+3)));
    assert.match(doc.title,/22 ธันวาคม 2569/);
    assert.equal(doc.querySelectorAll('h2').length,7);
    const links=doc.querySelectorAll('nav a');
    assert.equal(links.length,7);
    for(const link of links) assert.equal(doc.querySelector(link.hash).tagName,'H2');
    assert.match(doc.querySelector('style').textContent,/@media print/);
  }
});
