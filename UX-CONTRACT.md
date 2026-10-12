# Collector interface contract

User decisions in this conversation are the product authority: Thai-first collection, fixed 2015 start, no invented assessments, source provenance, local pilot, and deferred AI.

| Capability | Canonical owner | Policy | Verification |
|---|---|---|---|
| Form | web/app.js upload/search handlers | Native labeled inputs; owned inline validation; no native bubbles | Browser file and search checks |
| Scrollbar | web/style.css global baseline | Visible, standards and WebKit fallback, forced colors | Browser narrow viewport |
| Feedback | web/app.js feedback + field-error | Live region for jobs, inline field errors | Browser job checks |
| Lists | web/app.js articles | 20 per page, query/page in URL, Thai first, original links | Python list + browser |
| Navigation | native button view switch | aria-pressed, semantic section visibility | Keyboard/browser |
| Executive home | `web/dashboard.js` + `/api/brief` | Four exposure dimensions first; positive and negative pressures never netted; approved conclusions separated from evidence-only items | Desktop/mobile browser + briefing tests |
| Action tracker | `collector/actions.py` + `/api/actions` | Admin assigns; designated owner updates progress/evidence; admin confirms completion; append-only history, no delete | Python domain tests + authenticated API tests |

Native select and date controls are intentionally platform-owned. Authentication and permissions are server-enforced: one administrator manages configuration, accounts, reviews and assignments; ordinary users read approved material, ask questions and update actions assigned to their account. Approval uses an app-owned dialog. Jobs are single-flight, with visible completion/error state; read operations remain available. Archive imports preserve per-record progress and evidence. No external notifications occur.

News scope is persisted in URL state; relevant is the default, general is explicitly separate. Daily briefing shares source-card/link/feedback primitives and uses Asia/Bangkok calendar dates. All impacts remain unconfirmed until evidence and analyst review support them; no headline-only financial effect is invented.

After sign-in, the executive dashboard is the default for every role. Administrators can switch to the denser analyst workspace. Collection, source configuration, imports, account management and token details remain under the administrator tools menu instead of competing with decision tasks in primary navigation. Time and port filters state incomplete coverage honestly; “active” uses the retained current evidence window and does not imply every unresolved real-world event is known.

GPT drafts and approved local reviews have distinct status. Reviewer names are self-declared. Approval requires a review basis and app-owned confirmation dialog (native dialog with title, keyboard dismissal, least destructive initial focus). Native select popups are intentionally platform-owned. Edits append versions; stale sources cannot be approved or reused. GPT credentials never appear in client state. The source registry distinguishes reference-only sources from active acquisition.

## Market values and reference-only sources

The market dashboard gives visual weight only to values the collector has actually retrieved. A source without a verified numeric observation does not appear as an empty market card. Its direct publisher link remains available in a compact expandable reference list so a user can check the source manually.
