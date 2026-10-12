# PAT Intelligence — collection stage

Python 3.11+ standard-library collector; no installation or AI key needed. The future Go backend can read its SQLite records. Website/mobile clients will use the backend, keeping provider keys server-side.

## Run

From `/workspace/PAT-Intelligence`:

```
python -m unittest discover -s tests -v
python -m collector status
python -m collector collect
python -m collector search แหลมฉบัง
python -m collector import /path/to/authorized-archive.jsonl
python -m collector watch
```

`watch` checks configured feeds every 30 minutes; Ctrl+C stops it. Do not run multiple watchers on the same database. Sources default to disabled because endpoints and rights are not verified. Set `enabled`, the verified HTTPS `feed_url`, and documented `rights_basis` in `config/sources.json` only after validation. Thai publishers run first; article language is detected independently. Failed robots checks fail closed. No full article scraping or paywall circumvention occurs.

## Historical archive

The fixed collection start is 2015-01-01 through the current UTC date. Authorized archive exports can be imported as JSONL. Each line requires `url`, `publisher`, `title`, timezone-aware `published_at`, `rights_basis`, and `provenance`; optional `excerpt` and `language`. The importer commits each record and resumes unchanged exports after interruption. URL deduplication and text revision history survive restarts. Date parsing failures stop import at that record; correct the export and rerun (deduplication prevents duplicate records).

The program searches **stored records**, not the entire internet. Historical search-provider and publisher HTML adapters are not yet implemented: access and schemas must be verified first. RSS alone cannot backfill to 2015. No historical completeness or live ingestion is claimed. Status reports observed records by publisher/year and ingestion failures, not absence of events.

## Screening

Deterministic keyword screening separates direct PAT/port mentions, broader industry candidates with geographic/port context, and general news. This is a transparent first-pass filter, not semantic impact analysis or analyst approval. General records remain searchable; downstream strategic views should exclude them. No AI summaries, translations, assessments, or fabricated news are generated.

## Storage and limits

Local SQLite is in ignored `data/news.sqlite3`. Records retain citations, source times, retrieval times, provenance, rights declarations, reasons and text revisions. No automatic age-based deletion. Rights-specific retention must be configured before production. Unknown article language is `und`; this simple detector is not a translation service. Feed errors are logged and return a nonzero collection exit code. Enabled feeds require all records to have valid dates and evidence; malformed batches roll back.

Initial cloud requests failed with proxy 403. After network settings propagated, Thai PBS robots/homepage and BBC World RSS returned 200. Thai PBS /news/rss returned 404 and its robots rules prohibit search crawling; Daily News returned 403. Source-specific permission and discovery remain unresolved. Do not disable TLS validation. See `docs/research/news-sources.md` for source candidates and limitations.

## Standalone local website

Install Go 1.23+ and Python 3.11+. From the project directory:

```
go build -o dist/pat-intelligence ./cmd/pat
./dist/pat-intelligence -root . -python python3
```

Open http://127.0.0.1:8080 in your browser. The Go server runs Python jobs and serves the Thai interface. Search, paginated news, source status, job history and JSONL import work without AI. It binds only to localhost; do not expose it publicly without authentication. Python and the project `web`, `collector`, and `config` directories must accompany the executable. The PWA manifest and service worker cache the interface shell only; API data is not cached. Phone installation requires an authenticated HTTPS deployment reachable by the phone. This localhost pilot is not a native Android/iOS app and does not bundle Python.

Windows build:

```
GOOS=windows GOARCH=amd64 go build -o dist/pat-intelligence.exe ./cmd/pat
```

On Windows run `pat-intelligence.exe -root C:\path\to\PAT-Intelligence -python python`. The Windows binary is cross-built, not Windows-runtime tested here.

## Publisher page extraction

`python -m collector enqueue /path/to/urls.jsonl` queues known public article URLs. Each JSONL line has `source` (matching the source register) and `url`. `python -m collector crawl --limit 20` processes enabled page sources, respecting robots.txt and a minimum delay. Configure `pages_enabled`, `page_hosts`, and `rights_basis` after verifying source permission. Only JSON-LD/OG headline, date and permitted description are extracted; article bodies and explicitly restricted articles are not collected. Completed URLs are skipped on resume; failed URLs are retried on the next run. This is a URL collector, not an internet search engine: automatic discovery/archive adapters remain blocked pending source access and schema verification.

## Initial collected data

Run `python scripts/collect_initial.py` for public headline/date/link acquisition and `python scripts/discover_archive.py` for resumable Thai PBS publisher-advertised archive URL discovery. Exports and exact coverage/error reports are in `downloads/`. Archive discovery URLs are not screened articles; modification dates are not publication dates. No full article pages are scraped by these scripts.

Source preference: Thai PBS, Nation Thailand, Daily News, Bangkok Post, NYT, BBC. Preserve relevant international coverage even when Thai coverage exists; ranking is not a reason to discard additional evidence. Current collection is not semantic issue clustering. Unavailable or unverified sources remain explicit limitations.

## Shared website / mobile deployment

Dockerfile and compose.yaml package Python, Go and the mobile web interface together. Caddy provides HTTPS and pilot authentication; SQLite uses a persistent volume. See [deployment instructions](docs/DEPLOYMENT.md). The container seeds collected metadata only on a new volume. No public deployment or native mobile app is claimed.

## Windows Thai headline encoding fix

The server forces UTF-8 for Python subprocess output independently of Windows code pages. If you installed an older version and Thai headlines look garbled, stop its launcher, replace only `pat-intelligence.exe` with the executable from `PAT-Windows-Update.zip`, restart `Start-PAT.bat`, and refresh the browser. Keep your existing `data` directory; do not overwrite its database with a packaged seed. This fixes output encoding, not translation of genuine English headlines.

## Repository folders

- `collector/`: Python collection and screening.
- `cmd/pat/`: Go website backend and tests.
- `web/`: browser interface and PWA assets.
- `config/`: source configuration.
- `deploy/`: container startup and HTTPS proxy configuration.
- `scripts/`: initial collection and archive-discovery jobs.
- `tests/`: Python tests.
- `docs/`: deployment/architecture guides; `docs/research/` contains source research.
- `downloads/apps/`: complete Windows and Docker packages.
- `downloads/updates/`: updates for existing users.
- `downloads/data/`: metadata and archive-discovery exports.
- `downloads/reports/`: exact coverage and collection results.
- `unused/`: superseded packages, preserved for reference.

Build configuration and launchers remain at the root so normal Go and Docker commands still work.

## Target industries and news views

Screening now follows the uploaded requirements A2/B2/B4: see `docs/industry-screening.md`. Rules live in `config/industry-scope.json`; customer industries need production/trade/cargo context. The default view excludes general news and shows category-based screening reasons; general news has its own view. Existing databases are rescreened automatically without deleting records. Screening is not an approved impact assessment. The initial broad seed has no qualifying headlines under the stricter rules; a blank strategic view is honest while targeted acquisition remains incomplete.

## Daily PAT performance briefing

The Thai “สรุปประจำวัน” view groups that Bangkok calendar day's screened evidence under revenue, cost, cargo and reputation, with citations and a review question for each dimension. `python -m collector brief --day YYYY-MM-DD` provides the same output. It is a deterministic review draft, not an AI summary or approved performance-impact analysis. Headline-only evidence, missing PAT baselines and unreviewed impacts are explicit. Empty stored evidence does not imply no real-world events. AI/analyst-reviewed analysis remains outstanding.

## GPT and reviewer workflow

See [GPT setup](docs/GPT-ANALYSIS.md). Configure PAT_GPT_API_KEY locally on the backend; no live GPT analysis is claimed until a call succeeds. The existing UI includes GPT drafts, editable local reviews, append-only history, and approved examples reused in later prompts. This is example reuse, not model fine-tuning. Approved unchanged-source assessments appear in the daily briefing. The complete source tiers and oil/trade/demand references are clickable; unconnected indicators never appear as live prices.

## Update your local Windows folder

Cloud changes are pushed to GitHub, not directly to your PC. Place the latest package in `C:\PAT` once. Thereafter close the running app and double-click `Update-PAT.bat` in that folder. Python downloads the current update, checks its SHA-256, backs up application files, merges source configuration while preserving activation/access settings, and leaves `data` unchanged. Restart Start-PAT.bat afterward. GitHub must be accessible; a private repository may require an authenticated download instead. No account token is embedded in the updater.
