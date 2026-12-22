# PAT Intelligence website

[Open the public news catalog](https://pat-intelligence.basicscarf512.chatgpt.site) or [create a Master Prompt](https://pat-intelligence.basicscarf512.chatgpt.site/master-prompt.html). Anyone with the link can use both pages without an account. The published site runs on ChatGPT Sites with a cloud worker and a D1 database. You can use it on your phone while the desktop is off. Bookmarks stay in each browser.

## Collect public news

An hourly cloud schedule requests a check. Every page load or browser reload requests a fresh collection at the depth last chosen in that tab, even within five minutes of a previous check. Periodic checks run every five minutes while visible. Choose 20, 50 or 200 items per publisher and press **ตรวจข่าวใหม่**. Manual checks fetch the publishers immediately or join a check in progress. Typing a query refreshes after a short pause. Enter refreshes immediately. The search matches all terms across the headline and source. Filter results to the previous hour, 6 hours, 24 hours or 7 days. A public visitor can refresh the shared news list without an account or an AI key. A request for a higher depth can start another check once the current check finishes. Only matching stories with public publisher links are kept. The site combines a public snapshot with current feed links and deduplicates by URL. [Open 24 September 2026 through today](https://pat-intelligence.basicscarf512.chatgpt.site/news.html?from=2026-09-24). The dashboard counts days with matches and lets you narrow the period by month. A day with matches may still lack some publishers. The December 2026 snapshot adds dated economic news from Daily News, Thai PBS and PAT. Dates and counts use Bangkok time.

Newer timestamps and corrected headlines from the same publisher URL update the original record. The 45-day cutoff applies to incoming feed items. The live database keeps about one year of links and delivers up to 1,500 per page. The search and prompt pages fetch older pages automatically. The public snapshot remains available separately. On iPad, add the home page from Safari using Share → Add to Home Screen. Remove an old shortcut first if it still shows a letter.

## How categories work

The website and PC app use bilingual rules in `config/news-topics.json`. Headlines take priority and available feed summaries supply missing context. For example, a report on US chip exports to China belongs to เศรษฐกิจโลก regardless of publisher. Thai exports to China belong to เศรษฐกิจไทย. Economic stories without a clear geographic focus appear in เศรษฐกิจทั่วไป. Ports, energy and policy have their own subject filters. A publisher filter only selects sources.

The public site retains no feed summaries. Metadata-only desktop feeds use the summary during collection and save the category. Old headlines may lack context until the next feed check. Categorization does not call GPT or read paywalled articles.

## Create a prompt

Review suggested stories from the last seven days and select which to include, or choose **เลือกช่วงวันที่เอง** for a custom Bangkok date range and 1–50 stories. Flags use headline terms and publication time. Suggestions start unchecked. By default each selected story gets a full summary, with an option to focus on important stories only. The prompt requests 7–9 sentences per story when evidence permits. It covers the event, key figures or qualitative details, and verified results. Unknown outcomes and PAT impact analysis are omitted. The default window follows the latest seven days in the catalog. An explicit date selection stays fixed when refreshing. Optionally restrict the selection to saved links. Press **สร้าง Master Prompt** and review the sources before copying or downloading. The page updates an existing prompt when the selected stories change. No AI request is made. Verify headlines and descriptions at the source.

In **สรุปครบทุกข่าวที่เลือก**, expand **ดูโครงรายงาน HTML · 7 ส่วน** to review the layout. The copied prompt includes a Thai HTML report template with the selected dates, story count, linked sections and A4 print styling. **ข่าวสำคัญเท่านั้น** uses a shorter format. Paste the prompt into your own ChatGPT account to generate the report.

## Connect the desktop

The updated desktop app downloads public links after collection or when you press **ซิงก์ข่าวตอนนี้** under **เชื่อมต่อเว็บไซต์**. To publish from your own computer, open **เชื่อมต่อเว็บไซต์**, select the private PAT-Owner.patlink file and confirm once. Keep the file and local data directory private. Share only the site URL. Use **ตรวจข่าวใหม่ด้วย Python** to collect. When paired, the app sends just publisher name, headline, date and URL from supported public feeds. Documents, notes, manual imports, full text and reviews remain local. Use **ยกเลิกการเชื่อมต่อ** to remove the local pairing. Previously published links remain public. If the file is exposed, rotate the site credential.

## Build the starter archive and cloud site

The initial snapshot contains 39 news links from September and October 2026. Review the rights and destination of each link before sharing. Add a publication timestamp with timezone, a catalog key, a short original Thai description and a public HTTPS article URL to `website/links.csv`. Supported publishers are listed in `collector/publication.py`. Never add private data to this file.

Run `python3 -m scripts.build_website` from the repository root with Python 3.11 or later. Publish the contents of `dist/website` to replace the static snapshot. The static build connects to the public service for current links and falls back to its starter archive if offline. To publish independently on GitHub Pages, put the workflow on the default branch, select **Settings → Pages → GitHub Actions**, then **Actions → Publish public news and Master Prompt → Run workflow**. This replaces the repository's existing Pages site if it has one.

To prepare the cloud worker from this repository with Python 3.11+ and Node 24, run

```sh
python3 -c "from pathlib import Path; from scripts.build_website import build; build(output=Path('dist/pages/PAT-Intelligence'))"
cd cloud
npm ci
npm test
npm run build
```

The worker bundle and migrations are in `dist/cloud` at the repository root. Use the existing Sites project for updates. Keep its DB binding and server-side PAT_OWNER_DIGEST setting. The latter holds the SHA-256 digest of the owner's random pairing key. Never place the key in project files or public assets.

## Optional self-hosted server

The Go server also serves a read-only site without a password. It accepts public GET and HEAD requests only for the website assets and health check. No browser connection to the public port can open the desktop dashboard, download private documents, stop collection, or publish links.

On your own machine with Go 1.23+ and Python 3.11+, run

```sh
python3 -m pip install -r requirements-import.txt
python3 -m scripts.build_website --hosted
export PAT_PUBLIC_URL=http://127.0.0.1:3000
go run ./cmd/pat -website -listen 127.0.0.1:3000 -review-listen 127.0.0.1:3100
```

Open `http://127.0.0.1:3000` for the public catalog and `http://127.0.0.1:3100` for the optional machine-only dashboard. The latter is disabled unless you specify `-review-listen`. Enable it only on a trusted single-user computer. It has no password, so never proxy, forward or publish that port. The normal desktop app without `-website` still runs locally.

In the local dashboard, open **แค็ตตาล็อกข่าว** and expand **เผยแพร่ลิงก์สู่คลังข่าวสาธารณะ** on a story. Check the destination and rights. Enter a Thai description and confirm. To edit or remove it, use **เผยแพร่แล้ว**. Changes apply to this self-hosted server when readers reload. The first edit creates `data/public-links.json`, which takes precedence over the starter list. Collecting news or importing documents never adds them to the public catalog automatically.

## Optional cloud hosting from GitHub

The included Render Blueprint provisions a paid Starter instance and 1 GB disk in Singapore. Check costs and data residency first. Select **New → Blueprint** in Render, connect the repository, select the deployment branch and review the service before deploying. No password setting is required. The public host defaults to `RENDER_EXTERNAL_URL`. Set `PAT_PUBLIC_URL` to your HTTPS origin for a custom domain. The health check is `/healthz`.

Alternatively build with `docker build -t pat-intelligence .` and run behind an HTTPS reverse proxy preserving the Host header. Replace the example hostname with your own.

```sh
docker run -d --name pat --restart unless-stopped \
  -p 127.0.0.1:3000:3000 -v pat-data:/app/data \
  -e PAT_PUBLIC_URL=https://news.example.org pat-intelligence
```

The container only enables the public listener. It checks for due collection jobs every five minutes. Set `PAT_COLLECT_INTERVAL=0` to disable automatic collection. Use one instance and persistent storage at `/app/data` writable by UID 10001. Stop the service before backing up the data directory and protect the backup. Use the CSV and redeploy to update an unmodified starter list. Only the public snapshot is shared. Never commit the data directory or upload it to a static host.
