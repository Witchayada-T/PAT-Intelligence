# Deployment research: PAT Intelligence collector

Research date: 12 October 2026. Scope: the current Go HTTP interface, Python collector and local SQLite store. This does **not** establish that AI analysis, Thai translation, an executive dashboard, LINE delivery, authentication or a complete PAT decision system is implemented.

## Evidence limits

Ten official documentation URLs below were requested with Python's standard HTTPS/TLS verification. Every request failed before reaching the owner: `Tunnel connection failed: 403 Forbidden`. Consequently, current documentation text, hosting prices, platform limits, Compose versions and provider-specific behavior were not verified here. These are primary-source entry points and engineering recommendations to verify before deployment, not a successful deployed service. No cloud resources were created and no public hostname was tested.

Repository inspection confirms `go.mod` declares Go 1.23; the Go server executes `python -m collector`; Python uses `sqlite3` and defaults to `data/news.sqlite3`. At inspection time the Go listener was `127.0.0.1:8080`. A normal separate Caddy container cannot reach that loopback listener through the Compose bridge: add and test a configurable listener bound to `0.0.0.0:8080` inside the application container, with no application port published externally. Retest this observation if concurrent implementation changes it.

## Primary references

| Official source | What to verify before release |
|---|---|
| [Docker Compose](https://docs.docker.com/compose/) | Compose install/version, service networks, volumes, environment/secrets handling, restart policy and health checks |
| [Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/) | Supported OS, authoritative signed installation, firewall behavior and security configuration |
| [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https) | DNS/hostname requirements, certificate issuance/renewal, challenge connectivity and persistent certificate storage |
| [MDN: installable PWAs](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable) | Secure context, manifest, icons and browser-specific installation behavior; do not promise identical installation across devices |
| [SQLite appropriate uses](https://www.sqlite.org/whentouse.html) | Local storage/concurrency suitability and when a client/server database becomes necessary |
| [SQLite backup API](https://www.sqlite.org/backup.html) | A consistent backup during live database use; avoid blindly copying only the main file during writes |
| [Go HTTP package](https://pkg.go.dev/net/http) | Server configuration, timeouts, graceful shutdown and proxy behavior |
| [Python virtual environments](https://docs.python.org/3/library/venv.html) | Python installation/runtime isolation if not containerized; include the standard `sqlite3` module |
| [Render persistent disks](https://render.com/docs/disks) | Current filesystem persistence, disk attachment, deploy/scale constraints, backup and pricing |
| [Fly volumes](https://fly.io/docs/volumes/overview/) | Current volume locality, replication, snapshots, single-instance behavior and pricing |

## Suggested VPS architecture

Use a Linux VPS with a Docker Compose application service containing the compiled Linux Go binary, Python 3 runtime, `collector/`, `config/` and `web/` files. The binary alone cannot run the collector; a Go-only static image is insufficient. Set the application working directory explicitly so `python -m collector` and its relative SQLite path resolve. Keep dependencies pinned and verify official build artifacts. Do not disable TLS or image/package integrity checks.

Place Caddy on the public edge; expose only HTTPS and the port(s) required by its verified certificate challenge configuration. Route to the application over a private container network. Persist Caddy's certificate/account storage and SQLite's data directory in volumes or explicitly managed host paths outside the disposable image. A redeploy must preserve existing data. Configure publisher egress separately from inbound web access.

Operate **one application instance and one collection worker** initially. Avoid overlapping collection jobs and concurrent independent writers; implement scheduling/job locking and error reporting. SQLite supports multiple readers but writes need coordination; a shared network filesystem or several replicas pointing at a single database file is not the default deployment plan. If multi-instance availability becomes required, redesign around a server database and coordinated queue rather than claiming that Docker replicas solve it.

Before public exposure, require authentication for UI/API and all collection/import/export mutations. Prefer an approved identity-aware proxy or a deliberately implemented login/session system. HTTPS alone does not restrict access. Review CSRF/origin protections, request/body limits, input validation, privileged endpoints, audit logs and secret handling; never expose source/provider secrets in downloaded files or browser JavaScript. Authentication choice and real credentials are owner/deployment prerequisites, not completed features established by this research.

Retain bounded operational logs and collection status. Back up SQLite using its supported backup mechanism or a deliberate stopped-writer snapshot; verify restoration to a separate temporary database and record backup age. Include data, configuration and necessary operational settings while protecting credentials. Choose retention and off-host encrypted backup storage based on PAT requirements.

## VPS versus managed host

| Option | Advantage | Required checks / limitation |
|---|---|---|
| VPS + Compose + Caddy | Direct control of Python runtime, filesystem, persistent SQLite and scheduling; portable deployment files | Operator owns patching, firewall, authentication, TLS verification, backups, monitoring and recovery. Needs domain/DNS and authorized VPS access |
| Managed container host with persistent disk | Platform may manage ingress/TLS and routine runtime operation | Confirm Python-capable image, persistent writable disk, one-instance attachment, external requests, long-running jobs, disk backups and deployment behavior against official current documentation. Ephemeral-only hosting loses SQLite data |
| Static web hosting alone | Simple HTML delivery | Cannot run Go/Python collection or persist SQLite; needs a separate authenticated backend |

Neither option is selected or paid for here. Do not assume Render/Fly plans meet PAT's approved cloud/security requirements. Record the actual provider/region and production security approval before placing sensitive records there.

## PWA expectations

The repository contains a manifest and service worker, but file presence alone does not prove installability. Validate their paths, manifest fields/icons, scope, response types and secure HTTPS origin on the actual deployed hostname. Test the installed application on target Android/iOS/desktop browsers. Browser installation criteria and UI vary. A PWA is not automatically a native App Store/Play Store package. A cross-built Windows executable is a separate desktop artifact and requires platform runtime tests; it does not replace a publicly accessible web service.

For sensitive information, cache only the minimum deliberate assets. Do not cache authenticated API responses or sensitive exports indiscriminately. Clear user-specific cached state on logout, and show when displayed collection status/data are offline or stale. The current collector should not imply that an offline page can fetch new publisher content.

## Concrete release gates

1. Re-run official documentation checks after network configuration changes. Add approved `docs.docker.com`, `caddyserver.com`, `developer.mozilla.org`, `www.sqlite.org`, `pkg.go.dev`, `docs.python.org` and the selected hosting provider's documented domains to the existing allowlist if needed; do not replace unknown configuration.
2. Build a trusted Linux image containing Go binary plus Python/module/assets; validate Python `sqlite3`, HTTP startup, a representative local import/search, and graceful restart.
3. Verify configurable internal listener, private network routing, persistent data after container replacement and restart, and non-overlapping collector jobs.
4. Test authentication and denied unauthenticated requests before public exposure; verify that no secrets appear in the UI, logs or exports.
5. Configure actual DNS/domain, check HTTPS issuance and renewal configuration, and confirm the internal Go port is not publicly reachable.
6. Perform a consistent SQLite backup and restore check. Monitor disk capacity, job failures and last successful collection.
7. Test manifest/service worker and install/offline behavior on actual target devices. Mark source access, translations and executive analysis by their real implementation status.

A reviewed deployment artifact is not a published deployment. VPS/provider choice, credentials, DNS, authentication arrangement, production data rights and PAT approval remain necessary before publication.
