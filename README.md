# PAT Intelligence

Thai-first news collection website with a Go backend and Python collector. The interface includes PAT/global economic news, a source-grounded assistant, saved report drafts, quantitative imports, approval history, token usage, and source references. Individual login has one administrator and ordinary users.

## Local Windows application — the active delivery route

Download **[PAT-Intelligence-Windows.zip](downloads/PAT-Intelligence-Windows.zip)** only. Install Python 3.11+ with “Add Python to PATH”, extract into `C:\PAT`, and double-click `pat-intelligence.exe`. The browser opens automatically. On first launch, create the sole administrator in the browser, then create ordinary accounts inside จัดการผู้ใช้. Run Install-Import-Tools.bat once only when Excel/PDF imports are needed.

For normal use, double-click `pat-intelligence.exe`. Repeated clicks reuse the running application and reopen the dashboard. To stop it, sign in as administrator, open บัญชีของฉัน, and select ปิดโปรแกรม PAT. Startup problems open a local help page and are recorded in `data/pat-intelligence.log`.

Every Windows installation uses the same application logic but keeps its own local SQLite data, accounts, approvals and settings. The application runs only while that computer is on. It does not require Docker, Ubuntu, a VPS, a domain or a public server.

If you cloned this repository with Git Bash, run `./Install-PAT-Windows.bat` from the repository terminal. It verifies the bundled ZIP and installs or repairs the runnable app in `C:\PAT` without another download. Existing `C:\PAT\data`, accounts, approvals and source settings are preserved. Keep the Git checkout in a separate folder such as `C:\PAT-source`.

The package includes the application executable and `Update-PAT.bat`. Close the app and run the updater for future versions. It checks a package checksum, backs up replaced files, moves old launch scripts into `.pat-backups`, merges source settings and preserves `data`. No working database is packaged; a new installation imports public metadata from `seed/collected-news.jsonl` once. Existing databases are not replaced.

When upgrading from the earlier BAT/VBS release, use its `Stop-PAT.vbs` once to stop the old process, then run `Update-PAT.bat`. The existing updater recognizes the retained `pat-intelligence.exe` filename. After the update, open only that executable; the obsolete launch scripts are archived automatically.

Alternative ZIPs and standalone exports are in `unused/`, for reference only. The single current download is in `downloads/`.

## Startup or collector problems

Double-click `pat-intelligence.exe` from the full extracted Windows package. The application checks Windows Python, starts locally, and opens the browser. Ubuntu/WSL Python is a separate runtime and does not replace Windows Python.

If collection appears absent, run `Check-Collector.bat` in that same folder. It runs Python collection independently of the main application and saves `data/collector-check.json`, without AI calls or login. It prints each source as work proceeds. Source failure details also appear on the website. Automatic collection checks due modules immediately at startup when scheduling is enabled; it no longer waits for the first timer tick. Full article-body crawling remains a separate rights-checked operation; active news connectors collect permitted feed/sitemap metadata.

## Current capabilities and limits

- Requirement-grounded industry screening: automotive/parts, electronics/data centers, petrochemicals/chemicals, food/agriculture, rubber, and the document's maritime/trade/port categories. Candidates are not approved impact assessments.
- Public feed collection, SQLite deduplication/revisions, resumable archive discovery, 30-minute scheduling when enabled. Container News RSS was verified and acquired 10 records; archive URL discovery is not full article collection.
- GPT creates evidence-linked drafts when a private backend API key is configured. New approvals use the signed-in administrator; edits/approval append versions. Historical local reviewer names remain as recorded. Current approved examples guide later prompts, not model fine-tuning. See [GPT setup](docs/GPT-ANALYSIS.md).
- Users ask daily PAT questions under the admin-controlled master prompt and see their own draft history. Admin can approve assistant answers for the shared brief. Actual API token usage is shown per analysis and in history; scraping/search/manual import makes no GPT calls. Defaults: 5 attempted calls/account/day and 20 overall/day, configurable. These are not dollar limits.
- Ten configurable economic categories, five report types, independent module monitoring, and verified Excel/CSV/PDF quantitative evidence extend the same SQLite store. See [local module guide](docs/PHASE-2-LOCAL.md).
- The daily brief separates reviewed assessments from insufficient/unreviewed evidence. It does not invent PAT revenue, costs or TEU.
- Oil adapters are implemented but cloud access was blocked. Freight/bunker/actual PAT tariff values need verified data access. EPPO is the preferred Thai fuel reference; public-page extraction remains unverified. See [market/news status](docs/LIVE-MARKET-AND-NEWS.md).
- The responsive interface can be opened from the Windows computer's browser. No public site or native mobile binary is part of the active local release. See [local installation](docs/DEPLOYMENT.md).

## AI connection and operator handover

[User-friendly Windows guide (HTML)](docs/PAT-User-Guide.html) opens offline and explains installation, daily use, dashboard sections, roles, AI usage, troubleshooting and backups. A [Thai PDF copy](docs/PAT-User-Guide.pdf) is also included.

No AI connection is required now. The OpenAI adapter is on the backend; Claude needs a separate adapter before it can be selected. See [connection points](docs/AI-CONNECTION-POINTS.md) and the [shareable OpenAI registration/connection PDF](docs/PAT-OpenAI-Registration-and-Connection-Guide.pdf). Do not put API keys in chat, browser forms or Git.

## Source folders

`collector/` Python; `cmd/pat/` Go; `web/` local UI; `config/` sources/taxonomy; `scripts/` collection/distribution helpers; `seed/` initial public metadata; `docs/` active local guides/research; `tests/` Python tests; `release/` updater manifest; `unused/` archived hosting, platform and old-package artifacts.

## Developer commands

```
python -m pip install -r requirements-import.txt
python -m unittest discover -s tests -v
go test ./...
go build -o dist/pat-intelligence ./cmd/pat
python -m collector collect
python -m collector brief
```

Windows distribution is cross-built as a GUI application with `GOOS=windows GOARCH=amd64 go build -ldflags "-H=windowsgui" -o dist/pat-intelligence.exe ./cmd/pat`, then `python scripts/package.py`. The app serves localhost, opens the browser, performs first-administrator setup in the browser, and keeps source keys in the local backend. Generated working databases are ignored.
