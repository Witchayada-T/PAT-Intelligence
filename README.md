# PAT Intelligence

PAT Intelligence is a Thai-first website and Windows and macOS application for collecting public news, organizing it for port-industry review, and preparing evidence for PAT performance analysis. Go serves the dashboard and Python collects the news.

## Website

[Open the public news catalog](https://pat-intelligence.basicscarf512.chatgpt.site) or [create a Master Prompt](https://pat-intelligence.basicscarf512.chatgpt.site/master-prompt.html) without signing in. The public site collects news independently of your PC. On the updated desktop, open **เชื่อมต่อเว็บไซต์** and choose your private PAT-Owner.patlink file once to share eligible public feed headlines and links after collection. Keep the pairing file private. Imports, notes and reviews stay on your computer. See the [website guide](docs/WEBSITE.md) for GitHub Pages and self-hosting.

## Windows download and start

Use only **[downloads/PAT-Intelligence-Windows.zip](downloads/PAT-Intelligence-Windows.zip)**.

1. Install Windows Python 3.11 or newer and select **Add Python to PATH**.
2. Extract the ZIP into `C:\PAT`.
3. Double-click `pat-intelligence.exe`.
4. The dashboard opens automatically. No terminal, Docker, Ubuntu, account, password, or admin setup is required.

The main folder contains only `pat-intelligence.exe` and `background`. Open only the executable; supporting files and local data stay under `C:\PAT\background`. The app runs only while the executable is open. To stop it, press the separate **ปิดโปรแกรม** button in the main navigation and confirm. Version: `2026.12.22.5`.

For Excel/PDF import, run `background\Install-Import-Tools.bat` once. If news collection has a problem, run `background\Check-Collector.bat`; its result is saved to `background\data\collector-check.json`.

## Background archive on Windows

Keep the executable open while the archive is growing. On startup the application merges bundled public links into the local database in batches, including on upgrades. It then visits permitted dated listings from Daily News, Thai PBS and PAT as far back as the publisher provides or January 2015. It saves progress locally and resumes interrupted pages on the next launch. Existing imports and reviews stay in place. A missing date means no matching evidence was collected. No archive or private data is uploaded by this job. The public site has a separate database.

## Annual Master Prompt on Windows

1. Open **สรุปตามช่วงวันที่ → สรุปข่าวรายปี**. Choose the calendar year, PAT or economy, and the maximum stories per prompt (1–50). Press **สร้าง Master Prompt รายปี**.
2. Check the month counts. The report covers publication dates in Bangkok time through today for the current year. A blank month means the local archive has no matching evidence. This feature does not fetch missing historical news.
3. If the results fit in one prompt, review and copy it to an approved analysis tool. Otherwise use each numbered prompt in sequence. Paste each response into its matching box and select **ถัดไป**. The last prompt combines all pasted summaries and flags missing batches.
4. Save your work with **ดาวน์โหลดทุกชุด .txt** before closing or refreshing. Responses are kept in this tab only. Review headlines, excerpts and links before sharing with an external tool. The app sends no annual report or pasted response to the public site. The [standalone Thai template](docs/PAT-Annual-Master-Prompt-TH.txt) also works with existing summaries.

## Simple daily workflow

1. Open `pat-intelligence.exe`.
2. The Python collector checks due sources at startup and every 30 minutes while the app is open. The default checks all available entries in each current feed. Choose **ภาพรวม**, **ปานกลาง** or **ละเอียด** to limit checks to 20, 50 or 200 items per source. This is a ceiling, not a guaranteed result count: a feed may expose fewer items, and duplicate or excluded items do not increase the catalog total. The progress panel reports inspected, new, updated, duplicate, and excluded counts.
3. Open **แค็ตตาล็อกข่าว**. It starts with **ข่าวทั้งหมดที่ผ่านเกณฑ์**, followed by filters for PAT/maritime/logistics, energy/operating costs, the Thai economy across all industries, the global economy across all industries, and Thai/global government policy.
4. Sports, games, and entertainment are excluded before storage and from existing catalog results.
5. Open **สรุปตามช่วงวันที่**. Review up to three recent flags based on headline keywords and publication date. Suggested stories start unchecked. Tick the stories you want and press **สร้าง Master Prompt จาก … ข่าวที่เลือก**, or choose **เลือกช่วงวันที่เอง** to specify dates and 1–50 stories. The default covers every selected story. **ข่าวสำคัญเท่านั้น** lets the writer prioritize the most important events. Both modes request 7–9 sentences per story when supported, with the main event, figures or qualitative details and any verified outcome. Omit unknown results. Only the annual workflow offers separate PAT impact analysis.
6. Review the cited headlines and links, then copy or download the Master Prompt for use with a text-analysis tool approved by the organization. The app does not send it automatically.
7. When finished, press the separate **ปิดโปรแกรม** button, confirm, wait for the closed message, and then close the browser tab. Closing only the tab does not stop the local application.

The executive dashboard also shows qualitative estimated direction, severity, horizon, and confidence from stored news when no reviewed assessment exists. It never invents baht, TEU, or exact performance figures; the PAT annual report is organizational context only.

Collection, cataloging, search, imports, qualitative dashboard estimates, and Master Prompt generation run locally. The current interface has no external model configuration page and does not send stored news to an external analysis service.

## Data and updates

The package contains one public-metadata seed through 14 October 2026. A new installation imports it once, then continues collecting permitted public RSS/news-sitemap metadata. Existing databases and review history are preserved during updates.

Close the app before running `background\Update-PAT.bat`. The updater verifies the ZIP checksum and keeps `background\data`. The first start after upgrading an older installation moves existing data and source settings into `background` automatically. Do not commit local data, API keys, imported documents, or secrets to Git.

The current guides are [HTML](docs/PAT-User-Guide.html) and [PDF](docs/PAT-User-Guide.pdf).

## Mac download and start

Use **[downloads/Mac/PAT-Intelligence-Mac.zip](downloads/Mac/PAT-Intelligence-Mac.zip)**. This is a separate package; the Windows ZIP remains unchanged.

1. Double-click the ZIP and drag `PAT Intelligence.app` into Applications.
2. Open `PAT Intelligence.app`. It selects Apple Silicon or Intel automatically.
3. On the first launch, the app uses an existing Python 3.11+ installation or downloads a user-local Python 3.12 automatically. No Terminal command or administrator account is required. Internet access is required for this first-time setup and for news collection.
4. If macOS Gatekeeper blocks the unsigned pilot app, Control-click the app, choose **Open**, then choose **Open** once. Later launches use a normal double-click.
5. Use the **ปิดโปรแกรม** button before closing the browser tab.

The Mac app keeps its database and managed Python under `~/Library/Application Support/PAT Intelligence`, outside the `.app` bundle. Replacing the app therefore does not replace local data. The Mac guides are [HTML](docs/PAT-User-Guide-Mac.html) and [PDF](docs/PAT-User-Guide-Mac.pdf).

## Project folders

- `cmd/pat/` — Go desktop/local web server
- `collector/` — Python collection, screening, catalogs, prompts, and analysis adapters
- `web/` — responsive interface
- `config/` — verified source configuration and industry rules
- `seed/` — public news metadata for first start
- `docs/` — current user and technical guides
- `tests/` — automated tests
- `downloads/` — separate supported Windows and Mac packages

## Developer checks

```text
python -m unittest discover -s tests -v
go test ./...
python -m collector collect
```

Build the Windows GUI and package:

```text
GOOS=windows GOARCH=amd64 go build -trimpath -ldflags "-H=windowsgui" -o dist/pat-intelligence.exe ./cmd/pat
python scripts/package.py
```

Build the dual-architecture Mac app and its separate package:

```text
PAT_GUIDE_BROWSER=/path/to/chromium python scripts/create_macos_user_guide_pdf.py
GOOS=darwin GOARCH=arm64 CGO_ENABLED=0 go build -buildvcs=false -trimpath -o dist/macos/pat-intelligence-arm64 ./cmd/pat
GOOS=darwin GOARCH=amd64 CGO_ENABLED=0 go build -buildvcs=false -trimpath -o dist/macos/pat-intelligence-amd64 ./cmd/pat
python scripts/package_macos.py
```
