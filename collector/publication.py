"""Explicitly reviewed public link snapshots, separate from private records."""
import datetime as dt
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from .economy import BANGKOK, CATALOGS
from .screening import excluded, screen

PUBLISHERS = {
    "www.dailynews.co.th": "Daily News",
    "www.port.co.th": "PAT",
    "www.thaigov.go.th": "รัฐบาลไทย",
    "www.bbc.com": "BBC",
    "www.bbc.co.uk": "BBC",
    "www.thaipbs.or.th": "Thai PBS",
    "www.bangkokpost.com": "Bangkok Post",
    "container-news.com": "Container News",
    "gcaptain.com": "gCaptain",
    "www.porttechnology.org": "Port Technology",
    "splash247.com": "Splash247",
}


def public_item(row):
    url = row["url"]
    parsed = urlsplit(url)
    label = row["description_th"].strip()
    catalog = row["catalog"]
    published = dt.datetime.fromisoformat(row["published_at"])
    if (parsed.scheme != "https" or parsed.netloc not in PUBLISHERS
            or parsed.path in ("", "/") or parsed.query or parsed.fragment
            or "\\" in url or any(c.isspace() or not c.isprintable() for c in url)):
        raise ValueError("Check publisher or URL")
    if (catalog not in CATALOGS or not label or len(label) > 240 or excluded(label)
            or any(c in label for c in "<>\r\n") or not published.tzinfo
            or published > dt.datetime.now(BANGKOK) or published.year < 2015):
        raise ValueError("Check date, topic or description")
    return dict(
        date=published.astimezone(BANGKOK).isoformat(timespec="seconds"),
        topic=catalog, title=label, url=url, source=PUBLISHERS[parsed.netloc],
        pat=catalog in ("pat_maritime_logistics", "energy_costs") or screen(label)[0] != "general",
    )


def update(c, request, output, initial):
    """Caller serializes updates. Readers see the old or new complete file."""
    rows = json.loads((output if output.exists() else initial).read_text(encoding="utf-8"))
    items = {item["url"]: item for item in rows}
    if request["action"] == "remove":
        items.pop(request["url"])
    elif request["action"] == "publish":
        row = c.execute(
            "SELECT a.published_at, a.url, ac.catalog FROM articles a "
            "JOIN article_catalog ac ON ac.article_id=a.id WHERE a.id=?", (int(request["id"]),)
        ).fetchone()
        if not row:
            raise ValueError("Missing article")
        url = row["url"].split("#")[0].split("?")[0]
        items[url] = public_item(dict(row, description_th=request["description"], url=url))
    else:
        raise ValueError("Unknown publication action")
    result = sorted(items.values(), key=lambda item: item["date"], reverse=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, mode="w", encoding="utf-8", delete=False) as f:
        json.dump(result, f, ensure_ascii=False)
    Path(f.name).replace(output)
    return result
