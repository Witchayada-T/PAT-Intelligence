import {feeds, classify} from './feeds.mjs';

export function batches(db,rows) {
  const writes=[];
  for(let i=0;i<rows.length;i+=12){
    const group=rows.slice(i,i+12);
    writes.push(db.prepare(`INSERT INTO news_links(url,source,title,date,topic,pat)
      VALUES ${group.map(()=>'(?,?,?,?,?,?)').join(',')}
      ON CONFLICT(url) DO NOTHING`).bind(...group.flatMap(r=>[r.url,r.source,r.title,r.date,r.topic,+r.pat])));
  }
  writes.push(db.prepare(`DELETE FROM news_links WHERE url IN
    (SELECT url FROM news_links ORDER BY date DESC,url LIMIT -1 OFFSET 1500)`));
  return writes;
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
  return reply({received:items.length,accepted:rows.length,added:result.slice(0,-2).reduce((sum,x)=>sum+(x.meta?.changes||0),0)});
}
