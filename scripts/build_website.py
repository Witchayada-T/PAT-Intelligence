"""Build the read-only Pages edition from an explicit public link list."""
import argparse
import csv
import json
import shutil
import tempfile
from pathlib import Path

from collector.assistant import (
    daily_template, DEFAULT_DAILY_NEWS_LIMIT, MAX_DAILY_NEWS_LIMIT,
)
from collector.publication import public_item

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "website"
OUTPUT = ROOT / "dist" / "website"
SHARED = ("highlights.css", "highlights.js")
FILES = SHARED + ("index.html", "news.html", "master-prompt.html", "site.css", "site.js", "harbor.svg", "mark.svg",
                 "apple-touch-icon-152x152.png", "apple-touch-icon-167x167.png", "apple-touch-icon.png")

def read_links(path):
    items = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ["published_at", "catalog", "description_th", "url"]:
            raise ValueError("Unexpected public link columns")
        for row in rows:
            if None in row or not all(row.values()):
                raise ValueError(f"Malformed public link on line {rows.line_num}")
            if row["url"] in seen:
                raise ValueError(f"Duplicate link on line {rows.line_num}")
            seen.add(row["url"])
            items.append(public_item(row))
    if not items:
        raise ValueError("No public links")
    return sorted(items, key=lambda item: item["date"], reverse=True)


def build(source=SOURCE, output=OUTPUT, *, hosted=False):
    payload = dict(
        news=read_links(source / "links.csv"),
        prompts={scope+"-"+mode+("-impact" if impact else ""): daily_template(scope, {"mode":mode, "impact":impact})
                 for scope in ("pat","economy") for mode in ("all","important") for impact in (False,True)},
        defaultLimit=DEFAULT_DAILY_NEWS_LIMIT, maxLimit=MAX_DAILY_NEWS_LIMIT,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    # Stage only known public assets. Never merge stale files into the Pages artifact.
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "site"
        stage.mkdir()
        for filename in FILES:
            folder = ROOT / "web" if filename in SHARED else source
            shutil.copyfile(folder / filename, stage / filename)
        if hosted:
            (stage / "news.json").write_text(json.dumps(payload["news"], ensure_ascii=False), encoding="utf-8")
        (stage / "archive.js").write_text(
            "const archive = " + json.dumps(dict(payload, news=[]) if hosted else payload, ensure_ascii=False) + ";\n", encoding="utf-8")
        if output.exists():
            shutil.rmtree(output)
        stage.rename(output)
    print(f"Built {len(payload['news'])} public links in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosted", action="store_true", help="Use a separate JSON snapshot for the public server")
    build(hosted=parser.parse_args().hosted)
