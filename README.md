# PAT Intelligence

PAT Intelligence is a local Windows application for collecting public news, organizing it for port-industry review, and preparing evidence for PAT performance analysis. The interface is Thai-first. The Go executable opens the website; Python collects the news.

## Download and start

Use only **[downloads/PAT-Intelligence-Windows.zip](downloads/PAT-Intelligence-Windows.zip)**.

1. Install Windows Python 3.11 or newer and select **Add Python to PATH**.
2. Extract the ZIP into `C:\PAT`.
3. Double-click `pat-intelligence.exe`.
4. The dashboard opens automatically. No terminal, Docker, Ubuntu, account, password, or admin setup is required.

The app runs only while `pat-intelligence.exe` is open. Each computer keeps its own data in `C:\PAT\data`. To stop the app, use **ปิดโปรแกรม → ปิดโปรแกรม PAT**. Version: `2026.10.14.5`.

For Excel/PDF import, run `Install-Import-Tools.bat` once. If news collection has a problem, run `Check-Collector.bat`; its result is saved to `data\collector-check.json`.

## Simple daily workflow

1. Open `pat-intelligence.exe`.
2. The Python collector checks due sources at startup and every 30 minutes while the app is open. Choose **ภาพรวม**, **ปานกลาง**, or **ละเอียด**, then press **ตรวจข่าวใหม่ด้วย Python**. The levels scan up to 20, 50, or 200 feed items per source. A cargo-ship progress panel shows the current source, completed-source count, and percentage. If the internet returns while the page is open, the app retries automatically.
3. Open **แค็ตตาล็อกข่าว**. The five catalogs cover PAT/maritime/logistics, energy/operating costs, the Thai economy across all industries, the global economy across all industries, and Thai/global government policy.
4. Sports, games, and entertainment are excluded before storage and from existing catalog results.
5. Open **สรุปข่าวประจำวัน**, choose the date and either **ข่าวที่เกี่ยวข้องกับ กทท.** or **ข่าวเศรษฐกิจไทยและโลก · ทุกอุตสาหกรรม**, then press **1. สร้าง Master Prompt**. Both outputs are concise management-level executive briefs built from stored evidence without calling AI or using tokens.
6. Copy the prompt to an approved AI, or connect an API later. Any AI result remains a draft until a person reviews it.

The executive dashboard also shows qualitative estimated direction, severity, horizon, and confidence from stored news when no reviewed assessment exists. It never invents baht, TEU, or exact performance figures; the PAT annual report is organizational context only.

Collection, cataloging, search, imports, dashboard estimates, and Master Prompt generation use no AI tokens. Tokens are used only when a user explicitly requests GPT analysis through a configured API. ChatGPT subscriptions and OpenAI API billing are separate.

## Data and updates

The package contains one public-metadata seed through 14 October 2026. A new installation imports it once, then continues collecting permitted public RSS/news-sitemap metadata. Existing databases and review history are preserved during updates.

Close the app before running `Update-PAT.bat`. The updater verifies the ZIP checksum and keeps `data`. Do not commit `data`, API keys, imported documents, or secrets to Git.

The current guides are [HTML](docs/PAT-User-Guide.html) and [PDF](docs/PAT-User-Guide.pdf). AI connection options are described in [AI-CONNECTION-POINTS.md](docs/AI-CONNECTION-POINTS.md) and the [OpenAI connection PDF](docs/PAT-OpenAI-Registration-and-Connection-Guide.pdf).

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
