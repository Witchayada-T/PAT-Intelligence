# Local economic module and PAT assistant

The economic module extends the existing Go/Python/SQLite app. Supabase, React migration and organizational SSO are deferred. The later user decision adds individual local accounts: exactly one administrator; other accounts are users. No public domain is provisioned by this update.

## Windows

Use the single `downloads/PAT-Intelligence-Windows.zip`, or close the app and run `Update-PAT.bat` in an existing installation. `Start-PAT.bat` invokes `setup_admin.py` on first launch, privately prompts for the sole admin username/password, then starts the server. Passwords must be 12–200 characters; accounts use salted PBKDF2-SHA256 hashes (600,000 iterations). Existing data is preserved. For Excel/PDF imports, run `Install-Import-Tools.bat` once. No Docker is required.

Sign in as admin and create accounts in จัดการผู้ใช้. Give initial credentials privately; users change their password in บัญชีของฉัน. Admin can disable/re-enable users, which invalidates their sessions. Local admin recovery: close the app, run `python setup_admin.py --reset`, restart. Sessions expire after 12 hours and are invalidated by app restart. Login failures trigger per-account lockout after five failures for 15 minutes. HTTPS cookies are secure on non-localhost domains. Credentials and private request files never enter the distribution or Git.

## Permissions

| Operation | Administrator | User |
|---|---|---|
| Read stored news, market availability, approved shared brief | Yes | Yes |
| Ask PAT assistant / export manual ChatGPT evidence packet | Yes | Yes |
| View assistant drafts | All users | Own only |
| View token history | All API requests | Own only |
| Import documents / verify metrics | Yes | No |
| Sources, collection jobs, categories, schedules, master prompt | Yes | No |
| Story/assistant editing and approval | Yes | No |
| Create or disable accounts | Yes | No |

Roles and packet ownership are enforced by the backend, rather than only hiding controls. User-supplied role, owner and reviewer fields cannot override session identity. Historical self-declared reviewer names remain historical records; new approvals/metric verification record the signed-in admin. Only current approved assistant answers are added to the shared brief; users' other drafts remain private from other ordinary users. Admin approval clearly says it makes the answer available to all users. External delivery remains manual.

## Economics and reports

Ten configurable default categories; a story can be in several categories without duplicate articles. Search by stored text, category, publication dates, and a region/country keyword. Region filtering is a text match, not reviewed geographic classification. Categories can be added/edited/deactivated without deleting source history. Logical port and economic collection schedules are independent; they share verified source feeds. The Windows launcher polls every five minutes, and each enabled module defaults to a 30-minute interval. Collection runs only while the app is running; no GPT analysis is scheduled.

Five saved report types: daily, weekly, monthly, Thailand impact, combined economy/port. Each report uses at most 50 stored articles, explicitly states coverage limits and retains the source hash, prompt version, model and evidence. The assistant selects at most 20 stored articles with user filters, Thai-first and latest publication date. A master prompt/focus is managed by the admin; ordinary users enter questions, not prompts. Generated text is a review draft. No unsupported numeric PAT estimate or missing article body is reconstructed.

API generation and manual ChatGPT workflows are separate. Manual export returns a numbered packet with evidence/instructions/schema. Use it in your own ChatGPT account, request matching JSON, and import the JSON against the same packet number. References must match supplied evidence; changed news or verified metrics require a new packet. Manual answers/reports are labeled user-supplied and are not verified just because the schema passes. Reports export JSON and browser print/PDF; a formatted Excel report workbook is not implemented in this extension.

## Quantitative imports

CSV/Excel columns: `metric,value,unit,period,source_url,page`. Import `.xlsx` rather than `.xls`. Maximum upload 10 MB, 5,000 spreadsheet rows. PDF extraction: text-based, unencrypted, at most 500 pages; scans require OCR or manual entry. Parsed rows begin pending review. Admin checks figures, units, periods and sources before creating an append-only verified version. Only latest verified records enter model evidence; updates preserve old records and mark dependent outputs stale. A verified uploaded document can be opened by a user when referenced by their evidence; unverified uploads are admin-only.

## Tokens and limits

Python scraping, stored-news searches, evidence export and manual response import do not call GPT. API calls occur only on explicit generation/question buttons. Provider-reported input/output/total, cached-input and reasoning-token metadata are recorded per request; per-analysis displays use the request ID. Usage is retained even if a returned payload fails validation. Missing provider usage is unknown, not an estimated zero. Failure before a response may not supply usage information; the provider dashboard remains authoritative for charges.

`PAT_GPT_DAILY_LIMIT` defaults to 20 attempted API requests for the app per Bangkok day; `PAT_GPT_USER_DAILY_LIMIT` defaults to 5 per authenticated account. Caps are enforced atomically on the server, include attempts/failures and are shared across assistant, reports and story analysis. Questions have a 4,000-character limit; responses have a 6,000-token API output ceiling. These are not a monetary spending guarantee. Use provider billing controls and monitor actual usage. Neither scraping nor opening the page initiates paid analysis. ChatGPT subscriptions do not fund API calls.

No live GPT request was verified: the exposed test key was revoked, and no replacement was securely configured. Model output and billing metadata are tested with provider fixtures. Source access/rights, live indicator coverage and complete historical news coverage retain the limitations in the existing source documentation.
