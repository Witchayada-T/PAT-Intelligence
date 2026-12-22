import {feeds, classify} from './feeds.mjs';

// Keep the first timestamp for attribution, and sort by the most recent publisher timestamp.
// App downloads may contain older or shorter headlines. Only feeds correct equal-date titles.
export function batches(db,rows,fromPublisher=false,legacy=[]) {
  const writes=[];
  for(let i=0;i<rows.length;i+=12){
    const group=rows.slice(i,i+12);
    writes.push(db.prepare(`INSERT INTO news_links(url,source,title,date,topic,pat,topic_version)
      VALUES ${group.map(()=>'(?,?,?,?,?,?,1)').join(',')}
      ON CONFLICT(url) DO UPDATE SET
        initial_date=COALESCE(news_links.initial_date,news_links.date),
        date=excluded.date, title=excluded.title, topic=excluded.topic, pat=excluded.pat,
        source=excluded.source, topic_version=1
      WHERE excluded.date>news_links.date OR
        (?=1 AND excluded.date=news_links.date AND excluded.title<>news_links.title)
      RETURNING initial_date`).bind(...group.flatMap(r=>[r.url,r.source,r.title,r.date,r.topic,+r.pat]),+fromPublisher));
  }
  // Summary or classifier changes can move a story without changing its
  // publication time. These updates return no rows and are not revisions.
  if(fromPublisher) {
    const updates=[...rows,...legacy];
    for(let i=0;i<updates.length;i+=80) {
      const data=updates.slice(i,i+80).map(r=>[r.url,r.date,r.title,r.topic,+r.pat]);
      writes.push(db.prepare(`UPDATE news_links SET topic=json_extract(j.value,'$[3]'),
        pat=json_extract(j.value,'$[4]'),topic_version=1 FROM json_each(?) j
        WHERE news_links.url=json_extract(j.value,'$[0]') AND date=json_extract(j.value,'$[1]')
          AND title=json_extract(j.value,'$[2]') AND (topic_version=0 OR
          topic<>json_extract(j.value,'$[3]') OR pat<>json_extract(j.value,'$[4]'))`).bind(JSON.stringify(data)));
    }
  }
  // A busy day must not evict the previous month. Store a year of feed links.
  const cutoff=new Date(Date.now()+7*3600000-365*86400000).toISOString().slice(0,10);
  writes.push(db.prepare('DELETE FROM news_links WHERE date<?').bind(cutoff));
  return writes;
}

export function counts(writes){
  let added=0,revised=0;
  for (const statement of writes) {
    for (const row of statement.results) {
      if (row.initial_date == null) added++;
      else revised++;
    }
  }
  return {added,revised};
}

export async function receive(request,env){
  const reply=(body,status=200)=>Response.json(body,{status,headers:{'Cache-Control':'no-store'}});
  const key=request.headers.get('X-PAT-Sync')||'';
  if(!env.PAT_OWNER_DIGEST || !/^[a-f0-9]{64}$/.test(key)) return reply({error:'unauthorized'},403);
  const raw=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(key));
  const digest=Array.from(new Uint8Array(raw),v=>v.toString(16).padStart(2,'0')).join('');
  if(digest!==env.PAT_OWNER_DIGEST) return reply({error:'unauthorized'},403);
  if(Number(request.headers.get('content-length'))>500000) return reply({error:'size'},413);
  let items;
  try {items=(await request.json()).items} catch {return reply({error:'input'},400)}
  if(!Array.isArray(items)||items.length>200) return reply({error:'input'},400);
  const rows=[];
  for(const item of items) {
    const feed=feeds.find(f=>f.name===item?.source);
    if(!feed || typeof item.url!=='string' || typeof item.title!=='string') continue;
    const row=classify(feed,item.title,item.url,item.date,Date.now());
    if(row) rows.push(row);
  }
  const writes=batches(env.DB,rows);
  writes.push(env.DB.prepare('INSERT INTO collection(id,started,app_sync) VALUES(1,0,?) ON CONFLICT(id) DO UPDATE SET app_sync=excluded.app_sync').bind(Date.now()));
  const result=await env.DB.batch(writes);
  return reply({received:items.length,accepted:rows.length,...counts(result.slice(0,-2))});
}
