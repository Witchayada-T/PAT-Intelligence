# Collector interface contract

User decisions in this conversation are the product authority: Thai-first collection, fixed 2015 start, no invented assessments, source provenance, local pilot, and deferred AI.

| Capability | Canonical owner | Policy | Verification |
|---|---|---|---|
| Form | web/app.js upload/search handlers | Native labeled inputs; owned inline validation; no native bubbles | Browser file and search checks |
| Scrollbar | web/style.css global baseline | Visible, standards and WebKit fallback, forced colors | Browser narrow viewport |
| Feedback | web/app.js feedback + field-error | Live region for jobs, inline field errors | Browser job checks |
| Lists | web/app.js articles | 20 per page, query/page in URL, Thai first, original links | Python list + browser |
| Navigation | native button view switch | aria-pressed, semantic section visibility | Keyboard/browser |

No selection, dropdown, date picker, destructive action, authentication or approval controls exist at this stage. No modal required. UI is localhost only; production authentication is outstanding. Jobs are single-flight, with visible completion/error state; read operations remain available. Archive imports preserve per-record progress and evidence. No external notifications occur.
