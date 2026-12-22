"""Exchange public feed metadata only. Never export from articles or private tables."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.parse
import urllib.request

from .publication import PUBLISHERS
from .economy import CATALOGS
from .screening import excluded

SITE = "https://pat-intelligence.basicscarf512.chatgpt.site"
FEEDS = {
    "Thai PBS": "https://www.thaipbs.or.th/sitemap/sitemap_news.xml",
    "Bangkok Post": "https://www.bangkokpost.com/rss/data/business.xml",
    "BBC World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "BBC Business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "Splash247": "https://splash247.com/feed/",
    "Container News": "https://container-news.com/feed/",
    "gCaptain": "https://gcaptain.com/feed/",
    "Port Technology": "https://www.porttechnology.org/feed/",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def exchange(items=None, key=None):
    url = SITE + ("/api/app-sync" if key else "/api/news")
    headers = {"User-Agent": "PATIntelligenceDesktop/1", "Accept": "application/json"}
    data = None
    if key:
        headers.update({"X-PAT-Sync": key, "Content-Type": "application/json"})
        data = json.dumps({"items": items}, ensure_ascii=False).encode()
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.build_opener(NoRedirect).open(request, timeout=20) as response:
        raw = response.read(5000001)
    if len(raw) > 5000000:
        raise ValueError("Site response too large")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("Invalid site response")
    return result


def public_url(address, source):
    parsed = urllib.parse.urlsplit(address)
    publisher = PUBLISHERS.get(parsed.netloc)
    expected = "BBC" if source in ("BBC World", "BBC Business") else source
    if (source not in FEEDS or parsed.scheme != "https" or publisher != expected
            or parsed.path in ("", "/") or len(address) > 1200 or "\\" in address
            or any(c.isspace() or not c.isprintable() for c in address)):
        return None
    return parsed._replace(query="", fragment="").geturl()


def queue_feed(c, item):
    # Called only by the RSS/sitemap parser, never by import, upload or site download.
    from .__main__ import date
    source = item["publisher"]
    if source not in FEEDS or item.get("provenance") != FEEDS[source]:
        return
    url = public_url(item["url"], source)
    title = " ".join(item["title"].split())[:130]
    if not url or not title or excluded(title) or "<" in title or ">" in title:
        return
    c.execute("INSERT OR IGNORE INTO site_queue(url,source,title,date) VALUES (?,?,?,?)",
              (url, source, title, date(item["published_at"])))


def pull(c):
    from .__main__ import store
    rows = exchange().get("news")
    if not isinstance(rows, list) or len(rows) > 1500:
        raise ValueError("Invalid news response")
    received = 0
    for row in rows:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in
                                                ("title","date","source","url","topic")):
            continue
        try:
            url = public_url(row["url"], row["source"])
            if not url or row["topic"] not in CATALOGS or not 0 < len(row["title"]) <= 150:
                continue
            existing = c.execute(
                "SELECT id,title,provenance FROM articles WHERE url=? OR (url>=? AND url<?)",
                (url, url+"?", url+"@")).fetchone()
            if existing:
                # A feed summary can clarify the region after the link was downloaded.
                # Leave local imports, edited headlines and excluded stories intact.
                if existing["provenance"] == SITE+"/api/news" and existing["title"] == row["title"]:
                    c.execute("UPDATE article_catalog SET catalog=? WHERE article_id=? "
                              "AND catalog NOT IN ('excluded',?)",
                              (row["topic"], existing["id"], row["topic"]))
                continue
            result = store(c, dict(url=url, title=row["title"], published_at=row["date"],
                                   publisher=row["source"], excerpt="", provenance=SITE+"/api/news",
                                   rights_basis="Public publisher link metadata via PAT Intelligence"))
            if result == "inserted":
                c.execute("UPDATE article_catalog SET catalog=? WHERE article_id=(SELECT id FROM articles WHERE url=?)",
                          (row["topic"], url))
                received += 1
        except (ValueError, TypeError, OverflowError):
            continue
    c.commit()
    return received


def sync(c, folder, request):
    keyfile = folder / "owner.patlink"
    action = request.get("action")
    if action == "unlink":
        keyfile.unlink(missing_ok=True)
        return {"paired": False}
    if action == "status":
        row = c.execute("SELECT detail FROM site_status WHERE id=1").fetchone()
        return dict(json.loads(row[0]) if row else {}, paired=keyfile.is_file())
    if action == "pair":
        key = request.get("key", "").strip()
        if not re.fullmatch("[a-f0-9]{64}", key) or exchange([], key).get("received") != 0:
            raise ValueError("Invalid pairing file")
        with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as out:
            out.write(key)
        os.replace(out.name, keyfile)
    elif action != "sync":
        raise ValueError("Unknown action")
    status = dict(paired=keyfile.is_file(), added=0, sent=0, received=0, ok=True)
    try:
        if status["paired"]:
            key = keyfile.read_text().strip()
            for _ in range(10):
                rows = [dict(r) for r in c.execute(
                    "SELECT url,source,title,date FROM site_queue WHERE sent=0 ORDER BY date DESC LIMIT 100")]
                if not rows:
                    break
                result = exchange(rows, key)
                if result.get("received") != len(rows):
                    raise ValueError("Incomplete upload")
                c.executemany("UPDATE site_queue SET sent=1 WHERE url=?", [(r['url'],) for r in rows])
                c.commit()
                status["sent"] += int(result["accepted"])
                status["added"] += int(result["added"])
        status["received"] = pull(c)
    except (OSError, ValueError, KeyError, TypeError):
        status["ok"] = False
    status["time"] = dt.datetime.now(dt.timezone.utc).isoformat()
    c.execute("INSERT OR REPLACE INTO site_status(id,detail) VALUES(1,?)", (json.dumps(status),))
    c.execute("DELETE FROM site_queue WHERE date < datetime('now','-45 days')")
    c.commit()
    return status
