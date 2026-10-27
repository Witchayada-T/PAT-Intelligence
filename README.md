# PAT Intelligence

PAT Intelligence is a local Windows application for collecting public news, organizing it for port-industry review, and preparing evidence for PAT performance analysis. The interface is Thai-first. The Go executable opens the website; Python collects the news.

## Download and start

Use only **[downloads/PAT-Intelligence-Windows.zip](downloads/PAT-Intelligence-Windows.zip)**.

1. Install Windows Python 3.11 or newer and select **Add Python to PATH**.
2. Extract the ZIP into `C:\PAT`.
3. Double-click `pat-intelligence.exe`.
4. The dashboard opens automatically. No terminal, Docker, Ubuntu, account, password, or admin setup is required.

The main folder contains only `pat-intelligence.exe` and `background`. Open only the executable; supporting files and local data stay under `C:\PAT\background`. The app runs only while the executable is open. To stop it, press the separate **ปิดโปรแกรม** button in the main navigation and confirm. Version: `2026.10.27.3`.

For Excel/PDF import, run `background\Install-Import-Tools.bat` once. If news collection has a problem, run `background\Check-Collector.bat`; its result is saved to `background\data\collector-check.json`.

## Simple daily workflow

1. Open `pat-intelligence.exe`.
2. The Python collector checks due sources at startup and every 30 minutes while the app is open. Choose **ภาพรวม**, **ปานกลาง**, or **ละเอียด**, then press **ตรวจข่าวใหม่ด้วย Python**. The levels inspect up to 20, 50, or 200 feed items per source. This is a ceiling, not a guaranteed result count: a feed may expose fewer items, and duplicate or excluded items do not increase the catalog total. The progress panel reports inspected, new, updated, duplicate, and excluded counts.
3. Open **แค็ตตาล็อกข่าว**. It starts with **ข่าวทั้งหมดที่ผ่านเกณฑ์**, followed by filters for PAT/maritime/logistics, energy/operating costs, the Thai economy across all industries, the global economy across all industries, and Thai/global government policy.
4. Sports, games, and entertainment are excluded before storage and from existing catalog results.
5. Open **สรุปข่าวตามช่วงวันที่**, choose the start date, end date, summary type and number of news items, then press **1. สร้าง Master Prompt**. The suggested period is the latest seven days, the suggested item count is 10, and the allowed item range is 1–50. For the PAT scope, the prompt summarizes potentially relevant news without deciding whether it affects PAT performance. It begins with the original headline and a separate 2–4 sentence core idea for every story, then groups related coverage. It preserves reported numbers, conditions and uncertainty, translates foreign-language evidence into faithful Thai, and tells a browsing-capable analysis tool to verify each core idea only through the supplied public source URLs. Prompt generation uses no AI or tokens inside the PAT app.
6. Review the cited headlines and links, then copy or download the Master Prompt for use with a text-analysis tool approved by the organization. The app does not send it automatically.
7. When finished, press the separate **ปิดโปรแกรม** button, confirm, wait for the closed message, and then close the browser tab. Closing only the tab does not stop the local application.

The executive dashboard also shows qualitative estimated direction, severity, horizon, and confidence from stored news when no reviewed assessment exists. It never invents baht, TEU, or exact performance figures; the PAT annual report is organizational context only.

Collection, cataloging, search, imports, qualitative dashboard estimates, and Master Prompt generation run locally. The current interface has no external model configuration page and does not send stored news to an external analysis service.

## Data and updates

The package contains one public-metadata seed through 14 October 2026. A new installation imports it once, then continues collecting permitted public RSS/news-sitemap metadata. Existing databases and review history are preserved during updates.

Close the app before running `background\Update-PAT.bat`. The updater verifies the ZIP checksum and keeps `background\data`. The first start after upgrading an older installation moves existing data and source settings into `background` automatically. Do not commit local data, API keys, imported documents, or secrets to Git.

The current guides are [HTML](docs/PAT-User-Guide.html) and [PDF](docs/PAT-User-Guide.pdf).

## Project folders

- `cmd/pat/` — Go desktop/local web server
- `collector/` — Python collection, screening, catalogs, prompts, and analysis adapters
- `web/` — responsive interface
- `config/` — verified source configuration and industry rules
- `seed/` — public news metadata for first start
- `docs/` — current user and technical guides
- `tests/` — automated tests
- `downloads/` — the single supported Windows package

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
