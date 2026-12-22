import patterns from '../config/news-topics.json' with {type:'json'};
import robotsParser from 'robots-parser';
import { XMLParser } from 'fast-xml-parser';

const agent = 'PATIntelligenceCollector';
const xml = new XMLParser({parseTagValue:false,processEntities:false,ignoreAttributes:true});
const list = v => v == null ? [] : Array.isArray(v) ? v : [v];
const excluded = /กีฬา|ฟุตบอล|บันเทิง|ดารา|โอลิมปิก|เกม|ภาพยนตร์|นักแสดง|คอนเสิร์ต|เทนนิส|\b(?:sports?|football|soccer|basketball|celebrit(?:y|ies)|films?|movies?|tennis|olympics|gaming|esports|games?|music|premier league)\b/i;
const rules=Object.fromEntries(Object.entries(patterns).map(([name,pattern])=>[name,new RegExp(pattern,'i')]));
function geography(text) {
  if (rules.thai.test(text)) return 'thai_economy';
  if (/\bUS\b/.test(text)||rules.world.test(text)) return 'global_economy';
  return null;
}

// Keep source identity out of the decision. A specific headline outranks
// incidental references in the feed summary. No summaries are published.
export function contentTopic(title,summary='',knownEconomic=false) {
  const text=title+' '+summary;
  const pat=rules.port.test(text)||rules.energy.test(text);
  if(rules.policy_context.test(title) && (pat || rules.economy.test(text)))
    return {topic:'policy_announcements',pat};
  for(const part of [title,summary]) {
    if(rules.policy.test(part)) return {topic:'policy_announcements',pat};
    if(rules.energy.test(part)) return {topic:'energy_costs',pat};
    if(rules.port.test(part)) return {topic:'pat_maritime_logistics',pat};
    if(rules.economy.test(part)) {
      knownEconomic=true;
      break;
    }
  }
  if(!knownEconomic) return null;
  return {topic:geography(title)||geography(summary)||'economy_unspecified',pat};
}

export const feeds = [
  {name:'Thai PBS',url:'https://www.thaipbs.or.th/sitemap/sitemap_news.xml',sitemap:true},
  {name:'Bangkok Post',url:'https://www.bangkokpost.com/rss/data/business.xml'},
  {name:'BBC Business',url:'https://feeds.bbci.co.uk/news/business/rss.xml',hosts:['www.bbc.com','www.bbc.co.uk']},
  {name:'BBC World',url:'https://feeds.bbci.co.uk/news/world/rss.xml',hosts:['www.bbc.com','www.bbc.co.uk']},
  {name:'Container News',url:'https://container-news.com/feed/'},
  {name:'Port Technology',url:'https://www.porttechnology.org/feed/'},
  {name:'Splash247',url:'https://splash247.com/feed/'},
  {name:'gCaptain',url:'https://gcaptain.com/feed/'}
];

function clean(value) {
  if (typeof value!=='string') return '';
  return value.replace(/&(?:#39|apos);/g,"'").replace(/&quot;/g,'"').replace(/&amp;/g,'&')
    .replace(/&#(\d{1,6});/g,(_,n)=>String.fromCodePoint(Number(n)))
    .replace(/\s+/g,' ').trim();
}

export function classify(feed,title,address,raw,now,summary='') {
    const hosts=feed.hosts || [new URL(feed.url).hostname];
    if(typeof raw!=='string'||address.length>1500) return null;
    const time=Date.parse(raw);
    if (!title || /[<>]/.test(title) || !/(Z|GMT|UTC|[+-]\d\d:?\d\d)$/i.test(raw) ||
        !Number.isFinite(time) || time>now || time<now-45*86400000) return null;
    if(excluded.test(title)) return null;
    const result=contentTopic(title,summary);
    if(!result) return null;
    let link;
    try {link=new URL(address)} catch {return null}
    if(link.protocol!=='https:' || link.username || link.password || !hosts.includes(link.host) || link.pathname==='/') return null;
    // Fixed publisher link, no tracking, article text, feed descriptions or HTML.
    const url=link.origin+link.pathname;
    const date=new Date(time+7*3600000).toISOString().slice(0,19)+'+07:00';
    const label=title.length>130?title.slice(0,128).trimEnd()+'…':title;
    return {url,date,...result,title:label,source:feed.name};
}

export function parse(feed, body, now,limit=50) {
  if (/<!DOCTYPE|<!ENTITY/i.test(body)) throw Error('unsafe XML');
  const root = xml.parse(body);
  const entries = list(feed.sitemap ? root.urlset?.url : root.rss?.channel?.item);
  if (!entries.length) throw Error('empty feed');
  const rows=[];
  // A sitemap may list yesterday's news before today's. Apply depth only after ordering.
  const ordered=entries.map(entry=>{
    const raw=clean(entry?.['news:news']?.['news:publication_date'] ?? entry?.pubDate);
    return {entry,raw,time:Date.parse(raw)};
  }).filter(({time})=>Number.isFinite(time) && time<=now).sort((a,b)=>b.time-a.time);
  for (const {entry,raw} of ordered.slice(0,limit)) {
    const title=clean(entry['news:news']?.['news:title'] ?? entry.title);
    const summary=clean(entry.description ?? entry.summary).slice(0,2000)
      .replace(/<[^>]*>/g,' ').replace(/https?:\/\/\S+/gi,' ').replace(/\s+/g,' ').trim();
    const row=classify(feed,title,clean(entry.loc ?? entry.link),raw,now,summary);
    if(row)rows.push(row);
  }
  return {rows,checked:Math.min(ordered.length,limit),
    published:ordered.length?new Date(ordered[0].time).toISOString():null};
}

async function download(url,fetcher,signal,robots=false) {
  const response = await fetcher(url,{signal,redirect:'error',cache:'no-store',headers:{'User-Agent':agent+'/0.3','Cache-Control':'no-cache'}});
  if (robots && response.status===404) return '';
  if (!response.ok) throw Error('HTTP '+response.status);
  const reader=response.body.getReader();
  const decoder=new TextDecoder();
  let body='',bytes=0;
  for (;;) {
    const {done,value}=await reader.read();
    if(done) break;
    bytes+=value.byteLength;
    if(bytes>2000000){await reader.cancel();throw Error('feed too large')}
    body+=decoder.decode(value,{stream:true});
  }
  return body+decoder.decode();
}

export async function collect(fetcher,now,limit=50) {
  const robots=new Map();
  const rows=new Map(),sources=[];
  const controller=new AbortController();
  const timeout=setTimeout(()=>controller.abort(),18000);
  try {
    const pending=[...feeds];
    async function run(){
      while(pending.length){
        const feed=pending.shift();
        try {
          const rules=new URL('/robots.txt',feed.url).href;
          if(!robots.has(rules)) robots.set(rules,download(rules,fetcher,controller.signal,true));
          const text=await robots.get(rules);
          if(/<html/i.test(text) || robotsParser(rules,text).isAllowed(feed.url,agent)===false) throw Error('robots');
          const result=parse(feed,await download(feed.url,fetcher,controller.signal),now,limit);
          for(const row of result.rows) {
            // One URL can appear in several feeds and in several revisions of one feed.
            const existing=rows.get(row.url);
            if (!existing || row.date>existing.date ||
                (row.date===existing.date && row.source<existing.source)) rows.set(row.url,row);
          }
          sources.push({name:feed.name,ok:true,checked:result.checked,matched:result.rows.length,published:result.published,latest:result.rows.map(r=>r.date).sort().at(-1)||null});
        } catch (err) {
          console.warn('Feed unavailable',feed.name,err.message.slice(0,65));
          sources.push({name:feed.name,ok:false});
        }
      }
    }
    await Promise.all([run(),run(),run(),run()]);
  } finally {clearTimeout(timeout)}
  return {rows:[...rows.values()],sources};
}
