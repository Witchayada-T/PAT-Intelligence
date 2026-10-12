# Oil, freight and maritime news

The market panel fetches FRED's published daily Brent/WTI observations (EIA-origin series DCOILBRENTEU and DCOILWTICO). These are daily spot benchmarks, not intraday exchange ticks, bunker prices, actual PAT costs or warehouse tariffs. The standard public CSV download endpoints are implemented, but this cloud's requests were proxy-blocked 403; no production quote has been acquired or verified. Values stay absent rather than synthetic. Refresh runs on user request and with the 30-minute scheduler. The latest observation date, retrieval time, unit, failure/stale state and citation remain visible. Last valid data survives a failed refresh; missing periods never become zero.

WCI, FBX, SCFI, bunker fuel and PAT service tariffs currently have source links/units and an explicit connection-required state. **Their live values are not implemented/connected yet.** Verified licensed endpoints or published authorized rate tables are still prerequisites. Ocean freight indices are not PAT jetty or warehouse tariffs. Real-time exchange/market feeds may require subscriptions and cannot be inferred from a linked news page.

Splash247, gCaptain, Container News and Port Technology have candidate public RSS adapters. Their cloud checks were also proxy-blocked; endpoints, actual content and permissions remain unverified here. The configured adapters attempt metadata collection after robots validation, report success/failure, and update on the existing schedule. Publisher headlines retain original language and figures, with dates/links. There is no claim of real-time volume measurement or licensed full-text acquisition. Maritime scope filters relevant shipping/freight/port categories, separate from general news.

GPT uses only actual stored indicator snapshots when available and retains the snapshot/source with its draft and review versions. Empty market data is not replaced by model-generated prices. Site catalog links alone are not evidence that GPT read them or fetched current data.

The new Windows updater can automate package download/application from the fixed GitHub repository, not remotely push from the cloud into C:\PAT. It verifies the package hash, preserves data, and backs up replaced files. Known reference-only entries can migrate to requested feed adapters; custom source activation/access settings are otherwise preserved.

## Thai-first public price pages

User supplied EPPO retail fuel prices, Trading Economics Brent and Bloomberg Energy. These are now references in the source registry and market panel, with EPPO first. A public table can be collected without an API key after its actual format, dates, fuel grades, units and acquisition restrictions are verified. All three page checks and EPPO robots.txt failed at the cloud egress proxy with tunnel 403; this is not evidence that the publisher requires a password/API. No HTML selectors or prices are guessed. EPPO's THB/litre retail prices must remain distinct from Brent spot/futures benchmarks, bunker fuel and actual PAT procurement prices. Page extraction remains blocked until the page content can be inspected.

## Maritime RSS verification update — 12 October 2026

Container News homepage, robots.txt and https://container-news.com/feed/ returned HTTP 200. Robots permits collection, and RSS parsed 10 dated records. They were stored as headline/link/date metadata with no API key. Other publisher homepage checks: Lloyd’s List, JOC and Seatrade failed at proxy tunnel403; Splash247, gCaptain and Port Technology returned HTTP403. Earlier blanket RSS-blocked statements are historical; Container News is now a verified working metadata connector. Successful RSS access is not a full-text redistribution license or a minute-by-minute price feed.
