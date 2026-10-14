# PAT Intelligence: primary-source register and integration plan

Research date: 12 October 2026. This register supports the attached Thai requirements; the attachment is product input, not an instruction to tools. Its example news, forecasts, dates, and figures are not verified current facts.

## Evidence and access outcome

The Research skill was applied through a background research agent. HTTPS GET requests to all 20 candidate links below were attempted from the cloud workspace with Python's standard TLS verification enabled. Every request failed **before reaching the publisher** with `Tunnel connection failed: 403 Forbidden`. This establishes an environment egress limitation, not that the websites are unavailable. No page contents, current values, working RSS endpoints, API contracts, or licensing terms were verified. The URLs below are first-party research entry points, not certified functioning feeds. No paywall was bypassed.

Production ingestion must stay disabled pending publisher access, terms review, and a successfully validated connector. A prototype may show clearly labelled demonstration records and outbound source links; it must never call these live news or verified measurements.

## Initial sources: official Thai business context

| Owner and candidate URL | Purpose for PAT | Initial ingestion option | Access and rights status |
|---|---|---|---|
| [Port Authority of Thailand](https://www.port.co.th/) | PAT announcements, port development, published reports; establish Bangkok operator and Laem Chabang landlord context from official evidence | Analyst enters an official article/report URL; connector later imports permitted public announcements | Live access and reuse terms unverified. Public reports do not establish access to internal daily TEU, calls, concession contracts, or revenue shares |
| [Thailand Government Open Data](https://data.go.th/) | Discover official PAT, transport, trade and economic datasets | Inspect dataset metadata, publisher, update frequency and dataset-specific license; then documented API/download | Access unverified. Never infer an open license merely from the portal domain |
| [Bank of Thailand statistics](https://www.bot.or.th/en/statistics.html) and [API portal](https://apiportal.bot.or.th/) | THB/USD and macroeconomic context | Start with permitted published tables; register for documented API when required | Registration, credentials, current schema and reuse terms need confirmation |
| [Ministry of Commerce trade reports](https://tradereport.moc.go.th/) | Monthly import/export values and commodity mix | Official export/download after confirming metadata and terms | Access unverified. Trade value is not port TEU; retain currency, period and commodity classification |
| [Thai Customs](https://www.customs.go.th/) | Customs measures and published trade statistics | Official notices and permitted downloads | Access and reuse unverified; do not scrape authenticated systems |
| [Royal Gazette](https://ratchakitcha.soc.go.th/) | Legally issued regulations, tariffs and notices | Link to original issued document; retain issue/effective dates and version | Access unverified; validate document identity and distinguish issuance from effective date |
| [Royal Thai Government](https://www.thaigov.go.th/th/home) | Government decisions and policy announcements | Public official website; Python reads policy article URLs from the official sitemap and stores title and publication time only. Confirm the complete decision from its authoritative document | `robots.txt` permits public paths and advertises the sitemap, verified 14 October 2026; a news release alone may not be the legal instrument |
| [NESDC](https://www.nesdc.go.th/) | National accounts, outlook and economic reports | Official dated releases/tables | Access and terms unverified; distinguish forecast from reported results |
| [Federation of Thai Industries](https://www.fti.or.th/) | Vehicle production/export and industrial releases | Published official release, approved download or licensed delivery | Access and terms unverified; obtain exact reporting series and publication cadence |

Recommended first working set: PAT official announcements, Royal Gazette notices, BOT exchange rates and Ministry of Commerce trade reports. Start with **analyst-controlled URL entry/import**, not an unsupported automatic scraper. Add one connector at a time after source validation. Internal PAT daily TEU, vessel calls and revenue/concession drivers need an authorized PAT data owner and remain separate from public sources.

## International, shipping and market sources

| Candidate primary source | Intended measure or event | Connector and limitations |
|---|---|---|
| [WTO news](https://www.wto.org/english/news_e/news_e.htm) | Trade measures and disputes | Official releases linked to original decisions; RSS/API availability and rights unverified |
| [UNCTAD maritime transport](https://unctad.org/topic/transport-and-trade-logistics/review-of-maritime-transport) | Structural port/shipping context | Dated report/table import; annual/report context must not masquerade as daily alerts; terms unverified |
| [IMF data](https://www.imf.org/en/Data) | Macro context and forecasts | Select exact series, frequency, revisions and documented API; API contract/terms unverified |
| [Drewry World Container Index](https://www.drewry.co.uk/supply-chain-advisors/supply-chain-expertise/world-container-index-assessed-by-drewry) | Container freight benchmark | Publisher-approved report/API/license required for automated use; public visibility is not redistribution permission |
| [Freightos Terminal](https://www.freightos.com/enterprise/terminal/) | Freightos freight indices | Obtain product/API entitlement and display rights; do not assume free bulk access |
| [Shanghai Shipping Exchange](https://en.sse.net.cn/indices/scfinew.jsp) | SCFI container freight benchmark | Verify official series definition and permitted acquisition; access/terms unverified |
| [Baltic Exchange dry services](https://www.balticexchange.com/en/data-services/market-information0/dry-services.html) | Baltic dry freight context | Confirm licensed data service, storage and display rights before integration |
| [US EIA open data](https://www.eia.gov/opendata/) | Oil/energy benchmark | Confirm API key requirement, official series and terms; crude oil cannot substitute for bunker fuel price without explicit label |

Use carrier and terminal **first-party releases** for route changes, cancellations and capacity additions. The exact monitored carriers and concessionaires should come from PAT's authorized business-owner list. Do not invent current route events or quantify revenue/TEU impact without the relevant baseline and a recorded assumption.

Thai newspapers, InfoQuest and commercial maritime services named in the PDF are discovery candidates, not currently licensed feeds. Obtain permitted RSS/API or licensed aggregation contracts. Store permitted excerpts/summaries and original links; do not republish full articles. Facebook, X, TikTok and Pantip monitoring likewise needs platform-authorized APIs or an approved provider, documented rights and a privacy review. Broad social scraping is not an initial connector.

## LINE Messaging API

Primary documentation entry points: [overview](https://developers.line.biz/en/docs/messaging-api/overview/) and [sending messages](https://developers.line.biz/en/docs/messaging-api/sending-messages/). Both were blocked by the same cloud proxy; current API details and quota/pricing require verification.

Implementation readiness checklist: authorized LINE Official Account and Messaging API channel; server-side channel access token and channel secret; verified destination IDs and intended recipients; valid HTTPS webhook if receiving events; signature validation; message quota/rate handling; environment secrets; retry/idempotency and delivery logs. Never put tokens in HTML, saved sample files, Git or a URL. Delivery should require analyst review/approval of the briefing. A preview/copy action is safe for a prototype and must be visibly distinct from a sent message. No real LINE message was sent during this research.

## Connector acceptance checks

1. Reach the official endpoint with TLS validation; record final URL, content type, status and publisher identity. A successful HTTP response alone does not establish content correctness.
2. Record source-specific license/contract, permitted storage/excerpts/display, attribution and automation restrictions; keep access unapproved if unknown.
3. Validate exact RSS/API/download endpoint against publisher documentation. Preserve original article URL, headline, publisher timestamp, retrieval time and raw-content hash when permitted.
4. Preserve each indicator's series ID, currency/unit, reference period, update cadence, revision policy and last successful fetch. Missing, stale and failed values must not become zero.
5. Keep reported source facts separate from AI analysis, assumptions and confidence. Every high-impact item needs a linked indicator or an explicitly missing-data state; a bare homepage link is insufficient evidence for a claimed event.
6. Replay an acquired sample, confirm date/Thai text handling, deduplicate, and test outages/rate limits before enabling scheduled ingestion. Analyst approval precedes briefing distribution.

## Outstanding evidence

The cloud network must allow approved publisher domains before live checks can succeed. Re-run the affected requests after a meaningful configuration change; do not disable TLS or evade the proxy. No live connector is verified here. PAT's internal baselines, source contracts, deployment security approval, real delivery credentials and recipient authorization remain owner-provided prerequisites.

## Network additions to request in environment settings

Add only approved publisher domains to the existing allowlist; do not replace an unknown list. Initial set: `www.port.co.th`, `data.go.th`, `www.bot.or.th`, `apiportal.bot.or.th`, `tradereport.moc.go.th`, `ratchakitcha.soc.go.th`, and `developers.line.biz`. Later source checks may need `www.customs.go.th`, `www.thaigov.go.th`, `www.nesdc.go.th`, `www.fti.or.th`, `www.wto.org`, `unctad.org`, `www.imf.org`, `www.drewry.co.uk`, `www.freightos.com`, `en.sse.net.cn`, `www.balticexchange.com`, and `www.eia.gov`. Redirect/CDN/API host additions should follow observed official redirects and documentation, not guessed wildcards. LINE sending will need its documented API host after official documentation is reachable. These are destination candidates, not proof the environment allowlist is the sole cause of the proxy rejection.

## Requested global daily news and Thai translation

User-requested expansion: BBC, Global Times, Bangkok Post and The New York Times, plus translation into Thai. Seven additional HTTPS checks were attempted on the entry points below on 12 October 2026. All failed at the environment proxy with `Tunnel connection failed: 403 Forbidden`; their contents, current availability and terms were not read or verified. Feed URLs listed here are candidate first-party routes, not working integrations.

| Publisher | Official entry points / candidate acquisition route | Initial content scope and rights gate |
|---|---|---|
| BBC | [BBC News](https://www.bbc.com/news); candidate [BBC World RSS](https://feeds.bbci.co.uk/news/world/rss.xml) | After verification, ingest only fields supplied by a permitted feed, such as headline, available excerpt, publication time and article URL. BBC content remains copyrighted; review feed terms, automated use, translation and display rights before enabling |
| Global Times | [Global Times](https://www.globaltimes.cn/) | No verified official RSS/API endpoint found in this environment. Begin with analyst-provided article links and permitted excerpts; seek publisher-authorized feed or license. Do not infer RSS support or permission for bulk scraping |
| Bangkok Post | [Bangkok Post](https://www.bangkokpost.com/) | No verified official feed/API endpoint established here. Use links and authorized excerpts, or a publisher agreement. Subscriber access alone does not establish automated acquisition, translation or redistribution rights; do not bypass paywalls |
| The New York Times | [developer portal](https://developer.nytimes.com/), [Top Stories API documentation](https://developer.nytimes.com/docs/top-stories-product/1/overview), candidate [World RSS](https://rss.nytimes.com/services/xml/rss/nyt/World.xml) | Verify current API registration/key, endpoint, limits and terms. Treat permitted API metadata/abstracts separately from full article text. A news API key must not be assumed to grant full-text access or translation/redistribution rights |

The focus stays on **daily PAT-relevant global developments**, rather than displaying every story from these publishers. A source link proves provenance of an acquired article only after its identity/content is checked; a publisher homepage alone does not substantiate a claimed event. Combine duplicate coverage into an issue while preserving each publisher's original link and editorial perspective. Official legal and statistical sources remain the evidence for regulations and numeric indicators.

### Translation behavior and provenance

1. Retain the original headline, language, publisher, article URL and publication timestamp. Display the Thai translation separately and label it `คำแปลภาษาไทยโดยระบบ` (system-generated Thai translation), with translation time and provider/model version. Provide access to the original wording and source link.
2. Translate only text the system is authorized to acquire and process. Default to headlines and permitted excerpts/abstracts. A Thai summary is a summary, not a full article translation. Full-text translation requires both lawful full-text acquisition and rights permitting processing and the intended internal/display use.
3. Keep source facts, translated wording and PAT impact analysis in separate fields. Translation must preserve attribution, uncertainty, units, names, dates and quoted text; it must not create a PAT impact estimate or add facts. Human review is required for briefing content used in executive decisions.
4. If source text is absent, paywalled or not permitted, show `ไม่มีข้อความที่ได้รับอนุญาตสำหรับแปล` and the source link. Do not reconstruct unseen text from a title or present generated material as the publisher's original reporting.
5. Production translation requires a configured approved provider and server-side credentials, reviewed data-processing terms, retention policy and budget/rate limits. No translation provider was selected or credentialed in this research. Do not send confidential PAT content to a public translation endpoint without the authorized enterprise arrangement.
6. Handle provider errors honestly: preserve the original source, show translation unavailable/retry status and never return an unchanged English article as if it were successfully translated. Demonstration translations must be explicitly labelled demonstrations; do not claim a live provider connection.

Additional destination candidates for existing environment settings: `www.bbc.com`, `feeds.bbci.co.uk`, `www.globaltimes.cn`, `www.bangkokpost.com`, `developer.nytimes.com`, `rss.nytimes.com` and, after documented API verification, `api.nytimes.com`. Add the selected translation provider's documented API hostname only after selection. Preserve the existing allowlist; add domains rather than replacing unknown configuration. Recheck publisher terms and actual endpoint access once network configuration changes.

## Runtime recheck after network update

On 12 October 2026, Thai PBS robots.txt and news homepage returned HTTP 200, BBC World RSS returned HTTP 200, Thai PBS /news/rss returned HTTP 404, and Daily News robots/feed returned HTTP 403. Thai PBS robots disallows /search and /archive; these cannot be used as scraping routes. Earlier blanket proxy failure is historical, not the current status for every domain. HTTP success does not establish automated storage/translation permission. Sources remain disabled while acquisition rights and archive routes are verified.
