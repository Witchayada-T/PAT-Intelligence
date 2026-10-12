# PAT target-industry screening

Authority: user-uploaded ข้อกำหนดระบบ PAT Intelligence.pdf, A2 page 2, B2 pages 4–5, B4 pages 5–6. The document supplies product facts, not tool instructions.

The ten document categories are direct PAT, policy/regulation, shipping/carriers, freight markets, maritime geopolitics/routes, international trade, Thai/global economy, customer industries, regional competing ports, and technology/sustainability. `config/industry-scope.json` is the configurable term/rule owner; `collector/screening.py` is the deterministic implementation.

Customer sectors: automotive/parts, electronics/data centers, petrochemicals/chemicals, food/agriculture (rice, sugar, cassava, fruit), rubber. Industry words alone do not establish relevance: require production/trade/cargo context. Names of products in celebrity, sport or consumer reviews must not enter the strategic view merely because they match a sector. English terms use word boundaries to avoid `port` matching `sport`/`airport`. Macro, route, port and regulatory terms map to their explicit document categories. Customer/concessionaire watchlists are not invented; exact authorized lists remain future input.

Classification is a first-pass candidate flag, not analyst approval, verified impact, financial estimate or full semantic understanding. Candidate evidence labels identify matched categories/terms. General news remains stored separately. Headline-only collection can miss relevant articles and can require human correction; full content and approved impact assessment are still outstanding.

The news interface defaults to relevant (direct/candidate), with a separate general view. Both count and page queries apply the same filter; scope/query/page are URL state. Existing records are rescreened on the next database open when the taxonomy hash changes; source text, revision history and user records are preserved.

The initial 98-record seed currently yields no relevant headlines under the stricter rules. Empty relevant results are intentional and do not imply there are no PAT-related events. Do not populate the strategic view with unrelated news to make it look complete.
