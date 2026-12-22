"""PC-only, resumable import of dated public headline metadata."""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
import time
from urllib import parse, robotparser

from .economy import CATALOGS, content_topic
from .screening import excluded

# No free-form URLs. Use the publishers' dated listings, never URL slugs or
# sitemap lastmod values as invented titles or publication times.
ARCHIVES = {
    "PAT · ข่าวประชาสัมพันธ์และประกาศ": (
        "https://www.port.co.th/port/wp-json/wp/v2/posts?categories=13,91&per_page=100&_fields=id,title,link,date_gmt,categories&page=", "PAT"),
    "Daily News · เศรษฐกิจและธุรกิจ": (
        "https://www.dailynews.co.th/wp-json/wp/v2/news?news_group=54,138&per_page=100&_fields=link,title,date_gmt,news_group&page=", "Daily News"),
    "Thai PBS · เศรษฐกิจ": (
        "https://www.thaipbs.or.th/news/categories/economy/archive?page=", "Thai PBS"),
}
RIGHTS = "Public headline and publisher link for local indexing. No article body."
HEADER = re.compile(r'id:(\d+),_id:"[a-zA-Z0-9]+",title:("(?:[^"\\]|\\.)*")')
CANONICAL = re.compile(r'canonical:"(https://www\.thaipbs\.or\.th/news/content/\d+)"')
PUBLISHED = re.compile(r'publishTime:"([^"]+)"')


def listing_url(base, page):
    if page == 1 and base.endswith('/economy/archive?page='):
        return base.split('/archive')[0]
    return base + str(page)


def read_listing(name, page, body):
    """Extract only public link, title and timestamp, without executing scripts."""
    base, publisher = ARCHIVES[name]
    origin = listing_url(base, page)
    host = parse.urlsplit(base).netloc
    rows = []

    def add(address, title, stamp):
        parsed = parse.urlsplit(address)
        if parsed.scheme != "https" or parsed.netloc != host or not parsed.path.strip("/"):
            raise ValueError("Unexpected publisher URL")
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", "", title)).split())
        if not title or not stamp:
            return  # Untitled publisher entries must not discard the rest of a page.
        rows.append(dict(url=address, title=title, published_at=stamp, publisher=publisher,
                         provenance=origin, rights_basis=RIGHTS, excerpt="",
                         topic=content_topic(title, economic=publisher != "PAT")))

    if publisher == "Thai PBS":
        text = body.decode("utf-8")
        blocks = list(HEADER.finditer(text))
        pages = re.search(r'totalPage:(\d+)', text)
        if not pages or not blocks:
            raise ValueError("Missing Thai PBS archive metadata")
        for i, header in enumerate(blocks):
            section = text[header.end():blocks[i+1].start() if i+1 < len(blocks) else None]
            link, stamp = CANONICAL.search(section), PUBLISHED.search(section)
            if not link or not stamp or not link[1].endswith("/"+header[1]):
                raise ValueError("Incomplete Thai PBS publication metadata")
            add(link[1], json.loads(header[2]), stamp[1])
        finished = page >= int(pages[1])
    else:
        records = json.loads(body)
        if not isinstance(records, list):
            raise ValueError("Invalid publisher listing")
        for record in records:
            if record.get('date_gmt'):
                add(record['link'], record['title']['rendered'], record['date_gmt']+'Z')
        finished = len(records) < 100
    if not rows and not finished:
        raise ValueError("No valid publication metadata")
    return rows, finished


def key(url):
    """Ignore RSS attribution parameters only, not query-based article IDs."""
    parsed = parse.urlsplit(url)
    if not parsed.query:
        return url
    pairs = parse.parse_qsl(parsed.query, keep_blank_values=True)
    return parsed._replace(query="", fragment="").geturl() if pairs and all(
        k.startswith(("utm_", "at_")) or k in ("ref", "fbclid") for k, _ in pairs) else url


def progress(c, source, stage, page, added, message=""):
    c.execute("""INSERT INTO archive_progress VALUES(?,?,?,?,?,?)
        ON CONFLICT(source) DO UPDATE SET stage=excluded.stage, page=excluded.page,
        added=archive_progress.added+excluded.added, message=excluded.message, updated=excluded.updated""",
        (source, stage, page, added, message, int(time.time())))
    c.commit()


def merge(c, items, existing):
    """Only add missing links. Local revisions, imports and reviews take precedence."""
    from .__main__ import store, date, now, START
    if not c.in_transaction:
        c.execute("BEGIN IMMEDIATE")
    added = 0
    for item in items:
        url = key(item['url'])
        if url in existing or excluded(item['title']):
            continue
        stamp = date(item['published_at'])
        if stamp[:10] < START or stamp > now():
            continue
        # A live collection can insert a row while an archive page is downloading.
        if c.execute('SELECT 1 FROM articles WHERE url=?', (url,)).fetchone():
            continue
        if store(c, dict(item, url=url)) != 'inserted':
            continue
        existing.add(url)
        added += 1
        topic = item.get("topic")
        if topic in CATALOGS:
            c.execute("""UPDATE article_catalog SET catalog=? WHERE article_id=(
                 SELECT id FROM articles WHERE url=?) AND catalog IN ('general','economy_unspecified')""",
                 (topic, url))
    return added


def merge_bundle(c, path, existing):
    """Checkpoint batches atomically so an interrupted upgrade can be resumed."""
    with path.open('rb') as file:
        job = 'desktop:'+hashlib.file_digest(file, 'sha256').hexdigest()
    row = c.execute('SELECT position FROM checkpoints WHERE job=?', (job,)).fetchone()
    position = row[0] if row else 0
    if position == -1:
        return
    with path.open('rb') as file:
        file.seek(position)
        while True:
            lines = file.readlines(48*1024)
            added = merge(c, (json.loads(line) for line in lines if line.strip()), existing)
            c.execute("INSERT OR REPLACE INTO checkpoints VALUES(?,?)", (job, file.tell() if lines else -1))
            progress(c, path.name, "importing" if lines else "done", file.tell(), added)
            if not lines:
                break


def run(c, folder, sources, fetch, online=True):
    from .__main__ import START
    existing = {key(r[0]) for r in c.execute("SELECT url FROM articles")}
    for filename in ('desktop-news.jsonl', 'collected-news.jsonl', 'public-links.jsonl'):
        path = Path(folder)/filename
        if path.is_file():
            merge_bundle(c, path, existing)
    if not online or not c.execute('SELECT 1 FROM module_settings WHERE collection_enabled=1').fetchone():
        return
    enabled = {s['name'] for s in sources if s.get('enabled')}
    active = {}
    for name, (base, _) in ARCHIVES.items():
        if name not in enabled:
            continue
        saved = c.execute('SELECT stage,page FROM archive_progress WHERE source=?', (name,)).fetchone()
        if saved and saved[0] == 'done':
            continue
        page = (saved[1] if saved else 0)+1
        try:
            policy = robotparser.RobotFileParser()
            policy.parse(fetch(parse.urljoin(base, '/robots.txt')).decode().splitlines())
            active[name] = (page,policy)
        except (OSError,ValueError) as error:
            progress(c,name,'retry',page-1,0,str(error)[:140])
    while active:
        for name, (page,policy) in list(active.items()):
            base, _ = ARCHIVES[name]
            try:
                address = listing_url(base, page)
                if not policy.can_fetch('PATIntelligenceCollector/0.1',address):
                    raise ValueError("Collection unavailable under publisher rules")
                rows, done = read_listing(name,page,fetch(address))
                if rows and max(item['published_at'][:10] for item in rows) < START:
                    done = True
                added = merge(c,rows,existing)
                progress(c,name,'done' if done else 'collecting',page,added)
                if done:
                    del active[name]
                else:
                    active[name] = (page+1,policy)
            except (OSError,ValueError,KeyError,TypeError) as error:
                c.rollback()
                progress(c,name,'retry',page-1,0,str(error)[:140])
                del active[name]
        if active:
            time.sleep(2)
