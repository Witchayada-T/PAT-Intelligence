import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {parse,feeds} from './feeds.mjs';
import {refresh,readNews,makeWorker} from './worker.mjs';

export function database(){
  const conn=new DatabaseSync(':memory:');
  conn.exec(readFileSync(new URL('./drizzle/0000_news.sql',import.meta.url),'utf8'));
  conn.exec(readFileSync(new URL('./drizzle/0001_depth.sql',import.meta.url),'utf8'));
  conn.exec(readFileSync(new URL('./drizzle/0002_revisions.sql',import.meta.url),'utf8'));
  conn.exec(readFileSync(new URL('./drizzle/0003_content_topics.sql',import.meta.url),'utf8'));
  return {
    prepare(sql){
      const stmt=conn.prepare(sql);
      let args=[];
      return {bind(...values){args=values;return this},first(){return stmt.get(...args)},run(){return stmt.run(...args)},all(){const results=stmt.all(...args);return {results,meta:{changes:conn.prepare("SELECT changes() n").get().n}}}};
    },
    batch(queries){return queries.map(q=>q.all())}
  };
}
const now=Date.now();
const item=(title,host='www.bbc.com')=>'<item><title>'+title+'</title><pubDate>'+new Date(now).toUTCString()+'</pubDate><link>https://'+host+'/news/1?track=rss</link></item>';
const sample='<rss><channel>'+item('New port opens')+item('Football games')+item('New port opens','other.example')+'</channel></rss>';
test('link, category, unsafe XML and host filtering',()=>{
  const result=parse(feeds[2],sample,now);
  assert.equal(result.rows.length,1);
  assert.equal(result.rows[0].url,'https://www.bbc.com/news/1');
  assert.equal(result.rows[0].topic,'pat_maritime_logistics');
  assert.equal(result.rows[0].pat,true);
  assert.throws(()=>parse(feeds[2],'<!DOCTYPE bad>'+sample,now));
});
test('manual and scheduled runs share a lease, keep old results and deduplicate',async()=>{
  const db=database();
  const mock=async url=>new Response(url.endsWith('robots.txt')?'User-agent: *\nAllow: /':sample);
  const runs=await Promise.all([refresh(db,true,mock,now),refresh(db,true,mock,now)]);
  assert.deepEqual(runs,[true,false]);
  assert.equal(await refresh(db,false,mock,now+299999),false);
  assert.equal(await refresh(db,false,mock,now+300000),true);
  assert.equal((await readNews(db)).news.length,1);
  const deny=async url=>new Response('User-agent: *\nDisallow: /');
  await refresh(db,true,deny,now+3600000);
  const status=await readNews(db);
  assert.equal(status.sources.filter(s=>s.ok).length,0);
  assert.equal(status.news.length,1);
});
test('public reads never require login and collection does not accept custom URLs',async()=>{
  const env={DB:database()};
  const site=makeWorker({});
  const call=path=>site.fetch(new Request('https://site.example'+path),env,{});
  assert.equal((await call('/api/support')).status,404);
  assert.equal((await call('/review')).status,404);
  assert.equal((await call('/api/collect?url=example')).status,405);
  assert.equal((await call('/api/news')).status,200);
});
test('the three desktop depths apply before filtering',()=>{
  const body='<rss><channel>'+item('Port opens').repeat(205)+'</channel></rss>';
  for(const n of [20,50,200]) assert.equal(parse(feeds[2],body,now,n).checked,n);
});
test('only a paired app can publish selected public fields',async()=>{
  const key='d'.repeat(64);
  const env={DB:database(),PAT_OWNER_DIGEST:Buffer.from(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(key))).toString('hex')};
  const site=makeWorker({});
  const rows=[{url:'https://container-news.com/update/?token=private',source:'Container News',date:new Date().toISOString(),title:'New port opens',excerpt:'private'}];
  const call=k=>site.fetch(new Request('https://site.example/api/app-sync',{method:'POST',headers:{'X-PAT-Sync':k},body:JSON.stringify({items:rows})}),env,{});
  assert.equal((await call('')).status,403);
  assert.equal((await call('a'.repeat(64))).status,403);
  assert.equal((await (await call(key)).json()).added,1);
  assert.equal((await (await call(key)).json()).added,0);
  const result=await readNews(env.DB);
  assert.equal(result.news.length,1);
  assert.ok(!JSON.stringify(result).includes('private'));
});

test('a visitor can trigger another live fetch immediately and other readers see its results',async()=>{
  const db=database();
  let next='First', reads=0;
  const mock=async (url,options)=>{
    if (url.endsWith('robots.txt'))return new Response('User-agent: *\nAllow: /');
    assert.equal(options.cache,'no-store');
    reads++;
    return new Response('<rss><channel>'+item(next+' port opens').replace('/news/1','/news/'+next)+'</channel></rss>');
  };
  assert.equal(await refresh(db,false,mock,now),true);
  const before=reads;
  next='Next';
  assert.equal(await refresh(db,true,mock,now+1000),true);
  assert.ok(reads>before);
  assert.equal((await readNews(db)).news.length,2);
  assert.equal((await readNews(db)).added,1);
  assert.equal(await refresh(db,true,mock,now+2000),true);
  assert.equal((await readNews(db)).added,0);
});
test('newest dated story wins even when the feed is oldest first',()=>{
  const first=item('Yesterday port opens').replace(new Date(now).toUTCString(),new Date(now-86400000).toUTCString());
  const fresh=item('Today port opens');
  const result=parse(feeds[2],'<rss><channel>'+first+fresh+'</channel></rss>',now,1);
  assert.equal(result.rows[0].title,'Today port opens');
});

test('a publisher revision moves the same link forward, once, without a stale rollback',async()=>{
  const db=database();
  const old=new Date(now-5*3600000).toUTCString(), current=new Date(now-60000).toUTCString();
  const entry=(title,stamp)=>item(title).replace(new Date(now).toUTCString(),stamp);
  let body=entry('Port rules published',old);
  const mock=async url=>new Response(url.endsWith('robots.txt')?'User-agent: *\nAllow: /':'<rss><channel>'+body+'</channel></rss>');
  await refresh(db,true,mock,now);
  const before=await readNews(db);
  assert.equal(before.added,1);
  body=entry('Port rules revised',current)+entry('Port rules published',old);
  await refresh(db,true,mock,now+1);
  const changed=await readNews(db);
  assert.equal(changed.added,0);
  assert.equal(changed.revised,1);
  assert.equal(changed.news.length,1);
  assert.equal(changed.news[0].initial_date,before.news[0].date);
  assert.equal(Date.parse(changed.news[0].date),Date.parse(current));
  body=entry('Port rules corrected',current);
  await refresh(db,true,mock,now+2);
  assert.equal((await readNews(db)).revised,1);
  await refresh(db,true,mock,now+3);
  assert.equal((await readNews(db)).revised,0);
  body=entry('Port rules published',old);
  await refresh(db,true,mock,now+4);
  const final=await readNews(db);
  assert.equal(final.news[0].title,'Port rules corrected');
  assert.equal(final.news[0].initial_date,before.news[0].date);
  assert.equal(final.revised,0);
});

test('Thai policy and solar stories can enter the catalog',()=>{
  const fixture=title=>'<urlset><url><loc>https://www.thaipbs.or.th/news/content/1</loc><news:news><news:title>'+title+'</news:title><news:publication_date>'+new Date(now).toISOString()+'</news:publication_date></news:news></url></urlset>';
  assert.equal(parse(feeds[0],fixture('ครม. เห็นชอบงบประมาณ'),now).rows[0].topic,'policy_announcements');
  assert.equal(parse(feeds[0],fixture('ลงทะเบียนโซลาร์ภาคประชาชน'),now).rows[0].topic,'energy_costs');
});

test('a rapid reload joins the original background collection after disconnect',async t=>{
  const db=database(),site=makeWorker({}),jobs=[];
  const original=globalThis.fetch;
  t.after(()=>{globalThis.fetch=original});
  let release;
  const ready=new Promise(resolve=>{release=resolve});
  globalThis.fetch=async url=>{
    await ready;
    return new Response(url.endsWith('robots.txt')?'User-agent: *\nAllow: /':sample);
  };
  const call=signal=>site.fetch(new Request('https://site.example/api/collect?limit=50',{
    method:'POST',headers:{'X-PAT-Request':'collect'},signal
  }),{DB:db},{waitUntil:job=>jobs.push(job)});
  const tab=new AbortController();
  const first=call(tab.signal);
  tab.abort();
  const second=await (await call()).json();
  release();
  assert.equal(jobs.length,2);
  assert.equal(second.running,true);
  assert.equal(second.ran,false);
  assert.deepEqual(await Promise.all(jobs),[true,false]);
  await first;
  const finished=await readNews(db);
  assert.equal(finished.running,false);
  assert.equal(finished.added,1);
});

test('publisher, language and publisher boilerplate do not assign economic scope',()=>{
  for(const feed of [feeds[1],feeds[2],feeds[4]]) {
    const host=feed.hosts?.[0]||new URL(feed.url).host;
    for(const [title,summary,topic] of [
      ['US lawmakers pass chip export restrictions aimed at China','Bangkok Post','global_economy'],
      ['สหรัฐฯ จำกัดการส่งออกชิปไปจีน','','global_economy'],
      ['Thai exports to China hit a record','US demand also rose','thai_economy'],
      ['ธปท. คงอัตราดอกเบี้ย','','thai_economy'],
      ['US inflation falls','Analysts in Thailand commented','global_economy'],
      ['Exports rebound','<b>Thailand</b> sold more goods abroad.','thai_economy'],
      ['Exports rebound','Japan reported an increase.','global_economy'],
      ['Revenue grows','Bangkok Post','economy_unspecified'],
      ['Oil prices climb in Tokyo','','energy_costs']
    ]) {
      const body=item(title,host).replace('</item>','<description><![CDATA['+summary+']]></description></item>');
      const [row]=parse(feed,'<rss><channel>'+body+'</channel></rss>',now).rows;
      assert.equal(row.topic,topic,feed.name+' / '+title);
      assert.equal(row.pat,topic==='energy_costs');
      assert.ok(!('summary' in row));
    }
  }
});

test('legacy labels and later feed summaries change categories without fake revisions',async()=>{
  const db=database();
  const title='US lawmakers pass chip export restrictions aimed at China';
  db.prepare("INSERT INTO news_links VALUES(?,?,?,?,?,?,NULL,0)").bind(
    'https://www.bangkokpost.com/example','Bangkok Post',title,'2026-12-22T13:45:00+07:00','thai_economy',0).run();
  assert.equal((await readNews(db)).news[0].topic,'global_economy');
  let place='Thailand';
  const mock=async url=>new Response(url.endsWith('robots.txt')?'User-agent: *\nAllow: /':
    '<rss><channel>'+item('Exports rebound').replace('</item>','<description>Exports from '+place+' increased.</description></item>')+'</channel></rss>');
  await refresh(db,true,mock,now);
  const row=db.prepare("SELECT topic,initial_date FROM news_links WHERE source='Bangkok Post'").first();
  assert.equal(row.topic,'global_economy');
  assert.equal(row.initial_date,null);
  assert.equal((await readNews(db)).news.find(n=>n.title==='Exports rebound').topic,'thai_economy');
  place='Japan';
  await refresh(db,true,mock,now+1);
  const result=await readNews(db);
  assert.equal(result.news.find(n=>n.title==='Exports rebound').topic,'global_economy');
  assert.equal(result.added+result.revised,0);
  assert.ok(result.news.every(n=>!n.initial_date));
});

test('iPad home icons are binary PNG assets on the public site',async()=>{
  const icon='apple-touch-icon-167x167.png';
  const data=readFileSync(new URL('../website/'+icon,import.meta.url));
  const site=makeWorker({['/'+icon]:{type:'image/png',base64:data.toString('base64')}});
  const r=await site.fetch(new Request('https://site.example/'+icon),{},{});
  assert.equal(r.headers.get('content-type'),'image/png');
  assert.deepEqual(Buffer.from(await r.arrayBuffer()),data);
  assert.equal(data.readUInt32BE(16),167);
  for(const page of ['index.html','news.html','master-prompt.html']){
    const html=readFileSync(new URL('../website/'+page,import.meta.url),'utf8');
    assert.ok(html.includes('apple-mobile-web-app-title" content="PAT Intelligence"'));
    assert.ok(html.includes('rel="apple-touch-icon" sizes="167x167" href="'+icon+'"'));
  }
});

test('collection retains older links past 1500, cursor respects ties and new arrivals',async()=>{
  const db=database();
  const stamp=new Date(Date.now()-90*86400000).toISOString();
  db.prepare(`WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM nums WHERE n<1502)
    INSERT INTO news_links SELECT 'https://container-news.com/'||n,'Container News','Port opens',?,'pat_maritime_logistics',1,NULL,1 FROM nums`).bind(stamp).run();
  await refresh(db,true,async u=>new Response(u.endsWith('robots.txt')?'':sample));
  const one=await readNews(db);
  assert.equal(one.news.length,1500);
  assert.ok(one.hasMore);
  const last=one.news.at(-1);
  const link='https://example.org/api/news?'+new URLSearchParams({before:last.date,afterUrl:last.url});
  const two=await (await makeWorker({}).fetch(new Request(link),{DB:db},{})).json();
  assert.equal(two.hasMore,false);
  assert.equal(new Set([...one.news,...two.news].filter(r=>r.date===stamp).map(r=>r.url)).size,1502);
});
