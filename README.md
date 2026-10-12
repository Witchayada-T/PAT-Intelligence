# PAT Intelligence

Thai-first news collection website with a Go backend and Python collector. The interface includes PAT/global economic news, a source-grounded assistant, saved report drafts, quantitative imports, approval history, token usage, and source references. Individual login has one administrator and ordinary users.

## Local Windows application — the active delivery route

Download **[PAT-Intelligence-Windows.zip](downloads/PAT-Intelligence-Windows.zip)** only. Install Python 3.11+ with “Add Python to PATH”, extract into `C:\PAT`, and run `Start-PAT.bat`. On first launch, privately create your sole administrator account in the terminal (password: 12+ characters). Keep the terminal open, visit http://127.0.0.1:8080 and sign in. Create user accounts inside จัดการผู้ใช้. Run Install-Import-Tools.bat once for Excel/PDF imports.

After the first administrator setup, double-click `Open-PAT.vbs`. It starts the packaged Go application without a visible terminal and opens the dashboard; repeated clicks reuse the running application. Double-click `Stop-PAT.vbs` when you want to stop it. `Start-PAT.bat` remains the diagnostic launcher when startup details are needed.

Every Windows installation uses the same application logic but keeps its own local SQLite data, accounts, approvals and settings. The application runs only while that computer is on. It does not require Docker, Ubuntu, a VPS, a domain or a public server.

If you cloned this repository with Git Bash, run `./Install-PAT-Windows.bat` from the repository terminal. It verifies the bundled ZIP and installs or repairs the runnable app in `C:\PAT` without another download. Existing `C:\PAT\data`, accounts, approvals and source settings are preserved. Keep the Git checkout in a separate folder such as `C:\PAT-source`.

The package includes the launcher and `Update-PAT.bat`. Close the app and run the updater for future versions. It checks a package checksum, backs up replaced files, merges source settings and preserves `data`. No working database is packaged; a new installation imports public metadata from `seed/collected-news.jsonl` once. Existing databases are not replaced.

Alternative ZIPs and standalone exports are in `unused/`, for reference only. The single current download is in `downloads/`.

## Startup or collector problems

Run `Start-PAT.bat` from the full extracted Windows package. The launcher checks backend files and finds Windows Python (`python` or `py -3`), then gives Go the actual interpreter path. Startup errors stay visible instead of closing the window. Ubuntu/WSL Python is a separate runtime.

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

Windows distribution is cross-built with `GOOS=windows GOARCH=amd64 go build -o dist/pat-intelligence.exe ./cmd/pat`, then `python scripts/package.py`. The app serves localhost by default; source keys stay on the backend. Generated working databases are ignored. Run `python setup_admin.py` before starting the Go application directly. The Windows launcher handles this automatically.
