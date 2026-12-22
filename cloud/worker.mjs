import {receive,batches,counts} from './sync.mjs';
import { collect, contentTopic } from './feeds.mjs';

const minute=60000;
const snapshot='SELECT started,finished,success,details,depth,added,revised,app_sync FROM collection WHERE id=1';
const columns='SELECT url,source,title,date,initial_date,topic,pat,topic_version FROM news_links';
const order=' ORDER BY date DESC,url LIMIT 1501';
export async function refresh(db,manual,fetcher=fetch,now=Date.now(),depth=50) {
  // A single conditional SQLite write elects one collector across all visitors.
  // Only periodic checks have a cooldown. Reloads and explicit searches join active work or run now.
  const lock=await db.prepare(`INSERT INTO collection(id,started,depth) VALUES (1,?,?)
    ON CONFLICT(id) DO UPDATE SET started=excluded.started, finished=NULL, depth=excluded.depth WHERE
    (finished IS NOT NULL AND (?=1 OR started<=?)) OR
    (finished IS NULL AND (started=0 OR started<=?))
    RETURNING started`).bind(now,depth,manual?1:0,now-5*minute,now-minute).first();
  if(!lock) return false;
  const {rows,sources}=await collect(fetcher,now,depth);
  // Reclassify older items even when they have rolled off the publisher feed.
  const legacy=await db.prepare('SELECT url,title,date FROM news_links WHERE topic_version=0').all();
  const seen=new Set(rows.map(r=>r.url));
  const stale=legacy.results.filter(r=>!seen.has(r.url)).map(r=>({...r,...contentTopic(r.title,'',true)}));
  const writes=batches(db,rows,true,stale);
  const result=await db.batch(writes);
  const {added,revised}=counts(result.slice(0,-1));
  const ok=sources.some(s=>s.ok);
  const finished=Math.max(now,Date.now());
  await db.prepare(`UPDATE collection SET finished=?,success=COALESCE(?,success),details=?,added=?,revised=? WHERE id=1 AND started=?`)
    .bind(finished,ok?finished:null,JSON.stringify(sources),added,revised,now).run();
  return true;
}

export async function readNews(db,cursor=null) {
  // Stable for ties and new arrivals while the client fetches older pages.
  const page=cursor?db.prepare(columns+' WHERE date<? OR (date=? AND url>?)'+order)
    .bind(cursor.date,cursor.date,cursor.url):db.prepare(columns+order);
  const [status,items]=await db.batch([db.prepare(snapshot),page]);
  const state=status.results[0]||{};
  return {
    limit:state.depth, added:state.added||0, revised:state.revised||0, appSync:state.app_sync||null, checkedAt:state.finished || null, lastSuccess:state.success || null,
    running:!!state.started && (!state.finished || state.finished<state.started) && Date.now()-state.started<60000,
    sources:JSON.parse(state.details||'[]'),
    hasMore:items.results.length>1500,
    news:items.results.slice(0,1500).map(({topic_version,...item})=>topic_version
      ? {...item,pat:Boolean(item.pat)}
      : {...item,...contentTopic(item.title,'',true)})
  };
}

export function makeWorker(files) {
  return { async fetch(request,env,ctx) {
    const path=new URL(request.url).pathname;
    const headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'};
    if(path==='/api/app-sync' && request.method==='POST') return receive(request,env);
    const manual=path==='/api/collect';
    if (path.startsWith('/api/')) {
      headers['Access-Control-Allow-Origin']='*';
      headers['Access-Control-Allow-Headers']='X-PAT-Request';
      headers['Access-Control-Allow-Methods']='GET,POST,OPTIONS';
      if(request.method==='OPTIONS') return new Response(null,{status:204,headers});
    }
    if (!['GET','HEAD'].includes(request.method) && !(manual && request.method==='POST')) return new Response('Read only',{status:405});
    if (manual || path==='/api/news' || path==='/api/check') {
      if(manual && (request.method!=='POST'||request.headers.get('X-PAT-Request')!=='collect'))
        return new Response('Invalid request',{status:405});
      try {
        let changed=false;
        const depth=manual?Number(new URL(request.url).searchParams.get('limit')||50):50;
        if(![20,50,200].includes(depth)) return Response.json({error:'depth'},{status:400,headers});
        if(manual || path==='/api/check') {
          // A second reload can cancel the first HTTP request. Finish the shared
          // collection even if its initiating browser disconnects.
          const run=refresh(env.DB,manual,fetch,Date.now(),depth);
          ctx?.waitUntil?.(run);
          changed=await run;
        }
        const query=new URL(request.url).searchParams;
        let cursor=null;
        if(path==='/api/news' && query.has('before')){
          cursor={date:query.get('before'),url:query.get('afterUrl')||''};
          if(!Number.isFinite(Date.parse(cursor.date)) || cursor.date.length>35 ||
              !cursor.url.startsWith('https://') || cursor.url.length>1500)
            return Response.json({error:'cursor'},{status:400,headers});
        }
        const result=await readNews(env.DB,cursor);
        if(path==='/api/check') {
          result.total=result.news.length;
          delete result.news;
        }
        return Response.json({...result,ran:changed},{headers});
      }catch(err){
        console.error('Collection service',err.message.slice(0,150));
        return Response.json({error:'unavailable'},{status:503,headers});
      }
    }
    const file=files[path==='/'?'/index.html':path];
    if(!file || !Object.hasOwn(files,path==='/'?'/index.html':path)) return new Response('Not found',{status:404});
    if(file.base64) {
      const bytes=Uint8Array.from(atob(file.base64),ch=>ch.charCodeAt(0));
      return new Response(request.method==='HEAD'?null:bytes,{headers:{...headers,'Content-Type':file.type}});
    }
    // The page starts one explicit collection at its selected depth on every load.
    return new Response(request.method==='HEAD'?null:file.text,{headers:{...headers,'Content-Type':file.type+'; charset=utf-8'}});
  }};
}
