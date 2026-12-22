import robotsParser from 'robots-parser';
import { XMLParser } from 'fast-xml-parser';

const agent = 'PATIntelligenceCollector';
const xml = new XMLParser({parseTagValue:false,processEntities:false,ignoreAttributes:true});
const list = v => v == null ? [] : Array.isArray(v) ? v : [v];
const excluded = /กีฬา|ฟุตบอล|บันเทิง|ดารา|โอลิมปิก|เกม|ภาพยนตร์|นักแสดง|คอนเสิร์ต|เทนนิส|\b(?:sports?|football|soccer|basketball|celebrit(?:y|ies)|films?|movies?|tennis|olympics|gaming|esports|games?|music|premier league)\b/i;
const port = /ท่าเรือ|แหลมฉบัง|กทท\.|เดินเรือ|ขนส่ง|ตู้สินค้า|โลจิสติกส์|ค่าระวาง|เรือขน|ทะเลแดง|ฮอร์มุซ|\b(?:ports?|shipp?ing|ships?|maritime|terminal[s]?|vessels?|tankers?|containers?|logistics|freight|cargo|hormuz|suez|seafarers?|red sea|supply chains?)\b/i;
const energy = /น้ำมัน|ก๊าซ|เชื้อเพลิง|พลังงาน|ค่าไฟ|โซลาร์|ไฟฟ้าแสงอาทิตย์|พลังงานแสงอาทิตย์|\b(?:oil|crude|gas|diesel|fuel|energy|petrol|electricity|bunker|lng|brent)\b/i;
const economy = /เศรษฐกิจ|ส่งออก|นำเข้า|การค้า|ลงทุน|สินค้า|ภาษี|อุตสาหกรรม|เงินเฟ้อ|ธนาคาร|ดอกเบี้ย|เงินบาท|หุ้น|ธุรกิจ|ค่าแรง|จีดีพี|งบประมาณ|หนี้สาธารณะ|งบกลาง|กระทรวงการคลัง|อัตราแลกเปลี่ยน|พันธบัตร|ตลาดทุน|รถไฟฟ้า|โครงสร้างพื้นฐาน|\b(?:econom\w*|exports?|imports?|trade|tariffs?|gdp|inflation|markets?|manufactur\w*|banks?|rates?|investment|industry|tax|baht|business)\b/i;
const policy = /ครม\.|มาตรการ|งบประมาณ|กรมศุลกากร|นโยบาย|ประกาศรัฐบาล|\b(?:tariffs?|sanctions?|regulations?|customs|cabinet|policy|legislation)\b/i;
function categorize(title,feed) {
  if (excluded.test(title)) return null;
  const maritime = port.test(title) || feed.maritime;
  const costs = energy.test(title);
  if (!maritime && !costs && !economy.test(title) && !feed.business && !policy.test(title)) return null;
  if (policy.test(title)) return 'policy_announcements';
  if (maritime) return 'pat_maritime_logistics';
  if (costs) return 'energy_costs';
  return feed.thai || /\b(?:thai|thailand|baht)\b/i.test(title) ? 'thai_economy':'global_economy';
}

export const feeds = [
  {name:'Thai PBS',url:'https://www.thaipbs.or.th/sitemap/sitemap_news.xml',thai:true,sitemap:true},
  {name:'Bangkok Post',url:'https://www.bangkokpost.com/rss/data/business.xml',thai:true,business:true},
  {name:'BBC Business',url:'https://feeds.bbci.co.uk/news/business/rss.xml',hosts:['www.bbc.com','www.bbc.co.uk'],business:true},
  {name:'BBC World',url:'https://feeds.bbci.co.uk/news/world/rss.xml',hosts:['www.bbc.com','www.bbc.co.uk']},
  {name:'Container News',url:'https://container-news.com/feed/',maritime:true},
  {name:'Port Technology',url:'https://www.porttechnology.org/feed/',maritime:true},
  {name:'Splash247',url:'https://splash247.com/feed/',maritime:true},
  {name:'gCaptain',url:'https://gcaptain.com/feed/',maritime:true}
];

function clean(value) {
  if (typeof value!=='string') return '';
  return value.replace(/&(?:#39|apos);/g,"'").replace(/&quot;/g,'"').replace(/&amp;/g,'&')
    .replace(/&#(\d{1,6});/g,(_,n)=>String.fromCodePoint(Number(n)))
    .replace(/\s+/g,' ').trim();
}

export function classify(feed,title,address,raw,now) {
    const hosts=feed.hosts || [new URL(feed.url).hostname];
    if(typeof raw!=='string'||address.length>1500) return null;
    const time=Date.parse(raw);
    if (!title || /[<>]/.test(title) || !/(Z|GMT|UTC|[+-]\d\d:?\d\d)$/i.test(raw) ||
        !Number.isFinite(time) || time>now || time<now-45*86400000) return null;
    const topic=categorize(title,feed);
    if(!topic) return null;
    let link;
    try {link=new URL(address)} catch {return null}
    if(link.protocol!=='https:' || link.username || link.password || !hosts.includes(link.host) || link.pathname==='/') return null;
    // Fixed publisher link, no tracking, article text, feed descriptions or HTML.
    const url=link.origin+link.pathname;
    const date=new Date(time+7*3600000).toISOString().slice(0,19)+'+07:00';
    const label=title.length>130?title.slice(0,128).trimEnd()+'…':title;
    return {url,date,topic,title:label,source:feed.name,
      pat: Boolean(feed.maritime || port.test(title) || energy.test(title))};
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
    const row=classify(feed,title,clean(entry.loc ?? entry.link),raw,now);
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
