# Deployable collector architecture

CodebaseDesign workflow applied. The current product is a collection pilot, not the completed executive impact system.

The application module has one browser-facing interface: read state/articles and request a collection/import job. Its implementation hides Python invocation, job exclusion, timeout, persistent storage paths and output handling. The command seam accepts an injected runner for tests; production uses the Python subprocess adapter. The same interface serves the desktop website and mobile PWA. No separate mobile data store or AI credential exists in clients.

Deployment is a second module: Compose/Caddy hide HTTPS, pilot authentication and persistence behind one public hostname. Only Caddy publishes host ports; Go is internal on the Docker network. Shared pilot Basic authentication is deliberately limited to a trusted small team, not organizational roles or a production permission model. All authenticated pilot users can collect/import. Organizational SSO and role authorization are future work.

Python owns screening, normalized records, SQLite transactions and feed/sitemap parsing. Jobs are serialized by the Go module within one instance. SQLite and its volume require a single app instance; do not scale horizontally. Source-specific collection failures remain data, not silent success. The 30-minute scheduler and manual jobs share exclusion state.

Initial seed is public headline/date/link metadata only. Thai PBS archive inventory is URL discovery, not article publication evidence or a relevance-qualified archive. No article body crawling, translation, impact analysis or full-history completeness is claimed.
