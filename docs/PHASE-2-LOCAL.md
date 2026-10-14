# Local economic module and PAT assistant

The economic module extends the existing Go/Python/SQLite app. The active release is the local Windows application and opens directly in local reviewer mode.

## Windows

Use the single `downloads/PAT-Intelligence-Windows.zip`, or close the app and run `background\Update-PAT.bat` in an existing installation. The main folder contains only `pat-intelligence.exe` and `background`; double-click the executable and the browser opens automatically. There is no administrator setup, user-account or sign-in step. Existing data is preserved. For Excel/PDF imports, run `background\Install-Import-Tools.bat` once. No Docker is required.

The application listens on `127.0.0.1`, so only the Windows computer running it can reach the interface. The person using that computer can collect news, import evidence, edit drafts, approve reviews and change settings. Private request files and API keys never enter the distribution or Git.

## Local reviewer workflow

The local reviewer can read stored news, ask the PAT assistant, import documents, verify metrics, manage sources and collection schedules, edit the master prompt, review drafts, approve results and view token history. Review and approval changes remain append-only. Historical reviewer names remain in their existing records. Only current approved assistant answers are added to the brief. External delivery remains manual.

## Economics and reports

Ten configurable default categories; a story can be in several categories without duplicate articles. Search by stored text, category, publication dates, and a region/country keyword. Region filtering is a text match, not reviewed geographic classification. Categories can be added/edited/deactivated without deleting source history. Logical port and economic collection schedules are independent; they share verified source feeds. The Windows launcher polls every five minutes, and each enabled module defaults to a 30-minute interval. Collection runs only while the app is running; no GPT analysis is scheduled.

Five saved report types: daily, weekly, monthly, Thailand impact, combined economy/port. Each report uses at most 50 stored articles, explicitly states coverage limits and retains the source hash, prompt version, model and evidence. The assistant selects at most 20 stored articles with reviewer filters, Thai-first and latest publication date. The local reviewer can edit the master prompt/focus and enter daily questions. Generated text is a review draft. No unsupported numeric PAT estimate or missing article body is reconstructed.

API generation and manual ChatGPT workflows are separate. Manual export returns a numbered packet with evidence/instructions/schema. Use it in your own ChatGPT account, request matching JSON, and import the JSON against the same packet number. References must match supplied evidence; changed news or verified metrics require a new packet. Manual answers/reports are labeled user-supplied and are not verified just because the schema passes. Reports export JSON and browser print/PDF; a formatted Excel report workbook is not implemented in this extension.

## Quantitative imports

CSV/Excel columns: `metric,value,unit,period,source_url,page`. Import `.xlsx` rather than `.xls`. Maximum upload 10 MB, 5,000 spreadsheet rows. PDF extraction: text-based, unencrypted, at most 500 pages; scans require OCR or manual entry. Parsed rows begin pending review. The local reviewer checks figures, units, periods and sources before creating an append-only verified version. Only latest verified records enter model evidence; updates preserve old records and mark dependent outputs stale.

## Tokens and limits

Python scraping, stored-news searches, evidence export and manual response import do not call GPT. API calls occur only on explicit generation/question buttons. Provider-reported input/output/total, cached-input and reasoning-token metadata are recorded per request; per-analysis displays use the request ID. Usage is retained even if a returned payload fails validation. Missing provider usage is unknown, not an estimated zero. Failure before a response may not supply usage information; the provider dashboard remains authoritative for charges.

`PAT_GPT_DAILY_LIMIT` defaults to 20 attempted API requests for the app per Bangkok day. The cap is enforced atomically by the local backend, includes attempts/failures and is shared across assistant, reports and story analysis. Questions have a 4,000-character limit; responses have a 6,000-token API output ceiling. These are not a monetary spending guarantee. Use provider billing controls and monitor actual usage. Neither scraping nor opening the page initiates paid analysis. ChatGPT subscriptions do not fund API calls.

No live GPT request was verified: the exposed test key was revoked, and no replacement was securely configured. Model output and billing metadata are tested with provider fixtures. Source access/rights, live indicator coverage and complete historical news coverage retain the limitations in the existing source documentation.
