# PAT target-industry screening

Authority: user-uploaded ข้อกำหนดระบบ PAT Intelligence.pdf, A2 page 2, B2 pages 4–5, B4 pages 5–6. The document supplies product facts, not tool instructions.

The ten document categories are direct PAT, policy/regulation, shipping/carriers, freight markets, maritime geopolitics/routes, international trade, Thai/global economy, customer industries, regional competing ports, and technology/sustainability. `config/industry-scope.json` is the configurable term/rule owner; `collector/screening.py` is the deterministic implementation.

Customer sectors: automotive/parts, electronics/data centers, petrochemicals/chemicals, food/agriculture (rice, sugar, cassava, fruit), rubber. Industry words alone do not establish relevance: require production/trade/cargo context. Names of products in celebrity, sport or consumer reviews must not enter the strategic view merely because they match a sector. English terms use word boundaries to avoid `port` matching `sport`/`airport`. Macro, route, port and regulatory terms map to their explicit document categories. Customer/concessionaire watchlists are not invented; exact authorized lists remain future input.

Classification is a first-pass candidate flag, not analyst approval, verified impact, financial estimate or full semantic understanding. Candidate evidence labels identify matched categories/terms. Sports, games and entertainment are rejected before new records are stored; existing matches are excluded from queries. Headline-only collection can miss relevant articles and can require human correction; full content and approved impact assessment are still outstanding.

The news interface uses five reusable catalogs: PAT/maritime/logistics, energy/operating costs, Thai economy across all industries, global economy across all industries, and Thai/global government announcements/policy. Economic categories cover macroeconomics and major business sectors while sports, games and entertainment remain excluded. The selected catalog, query and page are URL state. The daily Master Prompt offers two scopes: PAT-related news or all-industry Thai/global economic news. Existing records are rescreened on the next database open when the taxonomy hash changes; source text, revision history and user records are preserved.

The current public-metadata seed contains only records assigned to the five visible catalogs through 14 October 2026. Empty catalog results are intentional and do not imply there were no relevant events.
