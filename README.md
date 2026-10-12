# PAT Intelligence

Thai-first news collection website with a Go backend and Python collector. The interface includes PAT-related/general/maritime views, a daily review brief, GPT assessment/review workflow, market-data availability, and source references.

## One download — Windows without Docker

Download **[PAT-Intelligence-Windows.zip](downloads/PAT-Intelligence-Windows.zip)** only. Install Python 3.11+ with “Add Python to PATH”, extract into `C:\PAT`, and run `Start-PAT.bat`. Keep the terminal open and visit http://127.0.0.1:8080.

The package includes the launcher and `Update-PAT.bat`. Close the app and run the updater for future versions. It checks a package checksum, backs up replaced files, merges source settings and preserves `data`. No working database is packaged; a new installation imports public metadata from `seed/collected-news.jsonl` once. Existing databases are not replaced.

Alternative ZIPs and standalone exports are in `unused/`, for reference only. The single current download is in `downloads/`.

## Current capabilities and limits

- Requirement-grounded industry screening: automotive/parts, electronics/data centers, petrochemicals/chemicals, food/agriculture, rubber, and the document's maritime/trade/port categories. Candidates are not approved impact assessments.
- Public feed collection, SQLite deduplication/revisions, resumable archive discovery, 30-minute scheduling when enabled. Container News RSS was verified and acquired 10 records; archive URL discovery is not full article collection.
- GPT creates evidence-linked drafts when a server-side API key is configured. Local reviewer names are self-declared; edits/approval append versions. Current approved examples guide later prompts, not model fine-tuning. See [GPT setup](docs/GPT-ANALYSIS.md).
- The daily brief separates reviewed assessments from insufficient/unreviewed evidence. It does not invent PAT revenue, costs or TEU.
- Oil adapters are implemented but cloud access was blocked. Freight/bunker/actual PAT tariff values need verified data access. EPPO is the preferred Thai fuel reference; public-page extraction remains unverified. See [market/news status](docs/LIVE-MARKET-AND-NEWS.md).
- PWA assets and Docker hosting configuration exist; shared phone use requires authenticated HTTPS deployment. No native mobile binary is claimed. See [deployment](docs/DEPLOYMENT.md).

## Source folders

`collector/` Python; `cmd/pat/` Go; `web/` UI/PWA; `config/` sources/taxonomy; `deploy/` container/proxy; `scripts/` collection/distribution helpers; `seed/` initial public metadata; `docs/` guides/research; `tests/` Python tests; `release/` updater manifest; `unused/` archived artifacts.

## Developer commands

```
python -m unittest discover -s tests -v
go test ./...
go build -o dist/pat-intelligence ./cmd/pat
python -m collector collect
python -m collector brief
```

Windows distribution is cross-built with `GOOS=windows GOARCH=amd64 go build -o dist/pat-intelligence.exe ./cmd/pat`, then `python scripts/package.py`. The app serves localhost by default; source keys stay on the backend. Generated working databases are ignored.
