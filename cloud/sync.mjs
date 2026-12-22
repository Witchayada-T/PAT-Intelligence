import {feeds, classify} from './feeds.mjs';

// Keep the first timestamp for attribution, and sort by the most recent publisher timestamp.
// App downloads may contain older or shorter headlines. Only feeds correct equal-date titles.
export function batches(db,rows,fromPublisher=false) {
  const writes=[];
  for(let i=0;i<rows.length;i+=12){
    const group=rows.slice(i,i+12);
    writes.push(db.prepare(`INSERT INTO news_links(url,source,title,date,topic,pat)
      VALUES ${group.map(()=>'(?,?,?,?,?,?)').join(',')}
      ON CONFLICT(url) DO UPDATE SET
        initial_date=COALESCE(news_links.initial_date,news_links.date),
        date=excluded.date, title=excluded.title, topic=excluded.topic, pat=excluded.pat,
        source=excluded.source
      WHERE excluded.date>news_links.date OR
        (?=1 AND excluded.date=news_links.date AND excluded.title<>news_links.title)
      RETURNING initial_date`).bind(...group.flatMap(r=>[r.url,r.source,r.title,r.date,r.topic,+r.pat]),+fromPublisher));
  }
  writes.push(db.prepare(`DELETE FROM news_links WHERE url IN
    (SELECT url FROM news_links ORDER BY date DESC,url LIMIT -1 OFFSET 1500)`));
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
