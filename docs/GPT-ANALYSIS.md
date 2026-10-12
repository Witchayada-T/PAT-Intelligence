# GPT analysis and local account pilot

The browser sends an article ID to the Go server. Python calls OpenAI Responses at `https://api.openai.com/v1/responses`. The key stays server-side. No browser automation or DocChat integration is used. This implementation has mock-provider tests; no live GPT call has been verified because no key is configured.

## Windows setup (without Docker)

1. Create an API key in your OpenAI API account. A ChatGPT subscription/login is not an API key and does not establish API billing access.
2. Open Windows **Edit environment variables for your account**. Add `PAT_GPT_API_KEY` with the key locally; never paste it into chat, Git or the browser app.
3. Optionally add `PAT_GPT_MODEL` (default `gpt-5-mini`, availability must be verified for your account) , `PAT_GPT_DAILY_LIMIT` (default 20 attempted requests/day overall, Bangkok timezone) and `PAT_GPT_USER_DAILY_LIMIT` (default 5 per account).
4. Close the old terminal, restart Start-PAT.bat, and open GPT / ตรวจทาน. It shows only whether a key is present, never the value.
5. Open a story and click วิเคราะห์ด้วย GPT. This makes a paid API request; configure provider-side spending controls. The request-count cap is not a monetary spending guarantee.

For Docker, set the same variables in a private `.env` and recreate app. The compose files forward them to the backend. Never publish `.env` or credentials. The cloud draft separately declares PAT_GPT_API_KEY with api.openai.com as its destination; review/save/publish through environment settings when using cloud tasks.

## Evidence and review

GPT receives the acquired title/excerpt, source URL/date, reviewer context, and at most three current approved examples. It does not automatically read article links, fetch oil/demand indicators, or reconstruct unseen full articles. Headline-only evidence must be explicit and low confidence. Added oil/trade references are clickable catalog links; they do not provide live numerical evidence to GPT yet.

Output includes a Thai summary, relevance explanation, four potential-impact dimensions (revenue/cost/cargo/reputation), direction, confidence, horizon, assumptions and missing data. Source URLs must belong to the supplied evidence. No hidden chain-of-thought is requested or stored; the rationale is a concise evidence-based explanation. Prompt instructions require no invented prices, TEU, revenue figures or quantitative performance forecasts. Model output still requires human verification; schema/citation validation cannot prove factual accuracy.

The signed-in administrator adds context and edits fields, then saves a draft, rejects, or confirms approval in an app-owned dialog. Each save appends a version; original drafts remain intact. Approval requires a review basis. Only latest approved, unchanged-source records appear as approved in the daily brief and are reused as examples. Subsequent drafts/rejections or changed source hashes prevent reuse. New reviewer identities come from authenticated admin sessions; historical self-declared names remain historical records. Organizational SSO is deferred; shared deployment still requires HTTPS and operational validation.

Approved examples guide future prompts; they do not train/fine-tune GPT's model weights. Further retrieved examples are analogies, not factual evidence for the new story. There is no autonomous dispatch, publishing or messaging. API/network/refusal/schema failures save no fabricated assessment. Requests are bounded by a daily attempt limit and are not automatically retried.

## Data

SQLite `assessments` stores article/source hash, payload, model, local reviewer, context, timestamps and parent version. `gpt_requests` records attempts/status without credentials. They live in the existing data database, covered by its backup procedure. Reviewer context must be information you are authorized to send to the selected provider. Organizational confidential-data use and deployment authentication remain separate requirements.

Stored indicator snapshots, when present, are supplied to GPT with dates/units/citations and retained with each assessment. Prompt versions are stored by content hash. Additional data can be entered in the review form and used for reanalysis. Absent/failed price feeds are never filled by GPT.

## Assistant, economic reports and token history

See [Phase 2 local module](PHASE-2-LOCAL.md) for individual user accounts, private assistant draft history, admin-controlled master instructions, administrator approval, verified quantitative imports, report export/manual import and actual provider token recording. Scraping/search makes no GPT calls. User-submitted owner/role/reviewer fields cannot override backend session identity. The shared PDF is [here](PAT-OpenAI-Registration-and-Connection-Guide.pdf). No provider must be connected now; [connection points](AI-CONNECTION-POINTS.md) explain the implemented OpenAI route and future Claude adapter.
