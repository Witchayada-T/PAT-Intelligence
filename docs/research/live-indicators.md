# Live oil, fuel and freight indicators: verified blockers and connector choices

Research checked 12 October 2026. User need: actual current indicators relevant to PAT port/jetty and warehouse decisions. Primary-source checks below used standard HTTPS verification; no paywall bypass, fabricated measurements or successful-feed claims.

## Outcome

No live value, machine-readable schema or automated reuse permission could be verified in this environment. Drewry, Freightos, SSE, EIA API/documentation and Ship & Bunker requests failed **before reaching the publisher** with `Tunnel connection failed: 403 Forbidden`. PAT's homepage returned HTTP 503; its content and tariff documents were not obtained. These observations do not establish publisher unavailability globally or a missing license. They establish that a production connector cannot yet be validated here.

Keep dashboard values **unavailable/not connected** until a connector fetches permitted real data, validates it, and records its observation time. An external reference link is not a functioning data feed. Do not fill missing values with sample prices or label examples as current.

## Source-specific findings

| Indicator | First-party entry point checked | Intended series / exact endpoint status | Automation and rights gate |
|---|---|---|---|
| Container freight WCI | [Drewry World Container Index](https://www.drewry.co.uk/supply-chain-advisors/supply-chain-expertise/world-container-index-assessed-by-drewry) | Public page was proxy-blocked. No official downloadable/API endpoint or schema verified | Obtain publisher-documented acquisition and internal display/storage rights. Public visibility alone is insufficient permission for automatic extraction |
| Container freight FBX | [Freightos Terminal](https://www.freightos.com/enterprise/terminal/) | Page was proxy-blocked. No official current API entitlement or endpoint/schema verified | Obtain permitted product/API access and verify composite versus route series, currency/unit and observation period |
| Container freight SCFI | [Shanghai Shipping Exchange SCFI](https://en.sse.net.cn/indices/scfinew.jsp) | Page was proxy-blocked. No official machine-readable current response verified | Confirm publisher permission and series definitions. Composite SCFI index points must not be treated as a dollar container rate |
| Brent / WTI spot crude | [EIA API documentation](https://www.eia.gov/opendata/documentation.php), [spot-price tables](https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm), [API v2 root](https://api.eia.gov/v2/) | All proxy-blocked. Candidate API request below was attempted, but no JSON/error response reached us | EIA is the primary data provider. Verify registration/key requirements, source terms, series metadata and actual JSON schema before enabling |
| Marine bunker fuel | [Ship & Bunker prices](https://www.shipandbunker.com/prices) | First-party publisher page proxy-blocked. No verified permitted public machine-readable endpoint identified | Obtain a licensed/documented feed or authorized data export. Select actual port, grade (for example VLSFO/HSFO/MGO), unit and observation date; crude cannot replace bunker price |
| Actual PAT tariffs / warehouse rates | [Port Authority of Thailand](https://www.port.co.th/) | HTTP 503; no authoritative tariff/version/effective dates checked | Request officially issued tariffs or authorized PAT rate tables, then version by port, service, cargo category, unit and effective date. Do not infer rates from freight indices |

## EIA concrete candidate request — not a verified connector

Attempted HTTPS request (no key embedded):

```text
https://api.eia.gov/v2/petroleum/pri/spt/data/?frequency=daily&data%5B0%5D=value&facets%5Bseries%5D%5B0%5D=RBRTE&sort%5B0%5D%5Bcolumn%5D=period&sort%5B0%5D%5Bdirection%5D=desc&length=5
```

This is a candidate EIA v2 spot-price route/query for Brent series `RBRTE`, constructed from known EIA v2 conventions. It failed at the proxy before an API response, so **current route, series identifier and response schema are not verified**. `RWTC` is the candidate WTI series to check against authoritative API metadata, not a validated second connector. Obtain the owner's documentation and API key registration requirements, inspect route/facet metadata, and then fetch a sample using a securely injected key. Never record a full authenticated URL containing a key in logs or screenshots.

Expected validation questions, not an asserted schema: does the response identify the correct series; does it supply dated numeric values and explicit units; what field reports observation period; what ordering, pagination and errors are returned; how are missing observations and revisions represented? Preserve any source units. A daily series can publish with a delay and is not necessarily intraday/live trading data. Show the latest **source observation date** alongside retrieval time and staleness.

If EIA becomes accessible first, implement Brent/WTI only after this evidence passes. Do not silently fall back to FRED/World Bank or an unofficial finance endpoint: existing FRED/World Bank checks were reported proxy-blocked, and alternate data requires its own terms/schema validation.

## Meaning for PAT services

Ocean freight benchmarks measure the shipping market; they are **not** PAT container-handling, berth, storage or warehouse tariff rates. They can inform shipping demand/route pressure and analyst hypotheses about PAT volumes, but do not directly establish PAT revenue per TEU or customer charges.

Brent/WTI indicate crude market context, not the price PAT pays for equipment diesel, electricity, or a carrier's bunker delivery. PAT operating-cost analysis needs actual approved fuel procurement/energy prices and asset consumption; carrier-cost analysis needs a relevant bunker grade and port. Quantitative impact must state the baseline, conversion, lag and assumption rather than treating correlated indices as invoices.

Show separate categories: `ค่าระวางเรือในตลาด` (ocean freight benchmarks), `พลังงาน/น้ำมัน` (energy/oil), and `อัตราค่าบริการ กทท.` (PAT service tariffs). Keep units explicit: USD/barrel, USD/tonne, USD per container size/route, index points, or THB per PAT service unit. Warehouse charges may depend on cargo, dwell-time bands and contracts; preserve the official applicable tariff rather than generating a single invented price.

## Required next evidence / acceptance

1. Add approved `api.eia.gov`, `www.eia.gov`, `www.drewry.co.uk`, `www.freightos.com`, `en.sse.net.cn`, `www.shipandbunker.com` and PAT's verified host to the **existing** network allowlist when applicable; do not replace unknown settings or guess wildcard API hosts. Retry after configuration changes.
2. Read publisher terms and documented API/download definitions. Record permission for acquisition, caching, internal display, derived summaries and permitted retention. Do not bypass paid data services.
3. Validate a response against exact source identity, series/route, unit, period, numeric range and error behavior. Add tests using a retained permitted real-response sample; do not write extraction code that assumes unseen HTML/JSON.
4. Store source URL/series, observation date, fetched-at time, currency/unit, value and provenance. Distinguish fresh, stale, unavailable and failed states. Never convert failed/missing observations into zero.
5. Confirm polling matches publication frequency and contract/rate limits. Keep previous verified observations visibly stale during outages, rather than presenting them as newly updated.
6. Get official PAT tariff data separately and validate service/effective-date applicability with its owner. Analyst-reviewed impact explanations should link these baselines when making PAT cost/revenue estimates.

**Blocker remains:** no permitted, reachable freight/bunker endpoint with verified schema, and no live EIA sample. A live integration should not be claimed until those steps succeed.
