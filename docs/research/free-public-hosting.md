# Free public sharing options for the existing PAT application

Research date: 12 October 2026. Scope: expose the existing Go + Python + persistent SQLite application without replacing its backend logic. No deployment or paid signup was performed. The app already provides authentication, a configurable `-listen`, and a public hostname allowlist through `-hosts` / `PAT_ALLOWED_HOSTS` at inspection time.

## Verification limitation

Seven official documentation requests were attempted using standard HTTPS validation. All were blocked before reaching their publishers with `Tunnel connection failed: 403 Forbidden`. Thus **current 2026 free-plan availability, limits, quotas and signup eligibility were not freshly verified**. The options below follow documented product concepts and are recommendations requiring a live official-terms check before use. No exact current price/quota, guaranteed capacity or guaranteed free service is claimed.

## Recommendation: a temporary Cloudflare Quick Tunnel from the user's computer

Official sources: [TryCloudflare / Quick Tunnels](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/) and [Cloudflare Tunnel overview](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/).

A Quick Tunnel is the lowest-friction **candidate for a no-hosting-bill demonstration**: keep the existing app and Python running on the computer, retain the database locally, and run the official `cloudflared` connector to forward a generated HTTPS hostname to `http://127.0.0.1:8080`. This requires no rewritten server or remote database. A tunnel forwards traffic; it is not hosting or an always-on machine. Availability depends on the computer, app process, internet connection and connector remaining running.

Typical documented command shape to validate against current official installation instructions:

```text
cloudflared tunnel --url http://127.0.0.1:8080
```

Download/install `cloudflared` from the official verified distribution for the actual OS; preserve artifact checks and TLS. Read the generated hostname, restart the PAT app with **that exact hostname** in `-hosts`, then check login and protected requests through HTTPS. The random hostname may change when the tunnel restarts. Do not use an unrestricted hostname wildcard or disable authentication. Verify that the tunnel forwards the original public Host header, since the current application's public host checks and secure-cookie behavior depend on it.

Quick Tunnels are temporary testing infrastructure, not a promise of production uptime or a stable institutional address. Current concurrent-request/SSE/other limits must be checked from the official page; they were not verified here. Existing outbound publisher/API restrictions remain: exposing the app does not create news licenses, GPT credits or translation access. Keep administrator setup private before publishing the tunnel URL.

For a stable address, investigate a **named Cloudflare Tunnel** under the currently available account/free-plan terms. This ordinarily introduces an account, a domain/DNS arrangement and connector credentials; the domain may cost money. Verify current custom-hostname/free-plan requirements, and whether Cloudflare Access policy is desired in addition to the existing app login. Do not describe a custom-domain path as unconditionally cost-free.

## Always-on candidate: Oracle Cloud Always Free compute

Official sources: [Oracle Cloud Free Tier](https://www.oracle.com/cloud/free/) and [Always Free resources documentation](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm).

An eligible Always Free VM can preserve the exact Go/Python/SQLite architecture: install the approved runtime or use the existing container packaging, persist the data on the VM's durable storage, and expose authenticated HTTPS through a reverse proxy or verified tunnel. A VM also permits scheduled collectors while the user's laptop is off.

This is more operational work than a Quick Tunnel. Current free resource allowances, supported region/architecture, capacity availability, identity/payment verification, inactivity reclamation, storage/backups and account policies need direct confirmation. **Always Free eligibility and usable instance capacity are not guaranteed by this research.** Do not enable paid resources or upgrade billing merely to satisfy deployment. Compile the Go binary for the actual VM architecture and retain Python plus required import libraries; an ARM instance cannot run a Windows executable or an amd64 binary unchanged.

Operator responsibilities remain OS updates, firewall, app authentication, HTTPS, backups, monitoring, disk capacity and recovery. A free compute allowance is not a PAT security/compliance approval. Protect secrets and obtain the user's hosting/region authorization before creating resources or transferring data.

## Why static hosting and typical ephemeral free services do not preserve this app

| Candidate | Official source | Fit for existing backend |
|---|---|---|
| GitHub Pages | [About GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/about-github-pages) | Static site publishing cannot run this Go server, Python subprocesses or SQLite writer. Suitable only for a separate static frontend with a real backend elsewhere; not a complete deployment |
| Render free web service | [Free services](https://render.com/docs/free), [persistent disks](https://render.com/docs/disks) | Current free sleep/ephemeral filesystem and disk entitlement must be checked. An ephemeral container without a persistent writable disk cannot safely retain the current SQLite store. Do not claim this exact stateful app works for free without verified persistent storage |
| Cloudflare Pages/static Workers-style rewrite | [Tunnel overview](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/) documents the preserving alternative | Static/edge hosting is not the same as forwarding the existing Go/Python process. Migrating server logic/storage would violate the requested unchanged-backend approach; use a tunnel to the existing runtime instead |

## Minimal sharing validation

1. Verify current official Quick Tunnel availability, limitations and trusted `cloudflared` installation. No paid account action is needed merely to read official docs.
2. Start the existing PAT application locally, create its sole initial administrator privately, and confirm local login. Keep SQLite files on the current persistent disk.
3. Start the tunnel; configure the exact generated hostname in the application's existing host allowlist. Confirm unauthenticated API requests are denied and session cookies remain secure over the public URL.
4. Test article search, upload/import and permitted collection through the public URL without logging credentials. Check requests, long operations and downloads against the actual tunnel limits.
5. Share only the HTTPS URL and separately provision authorized user accounts. Never share administrator credentials or API tokens with the link.
6. Explain that stopping the app, connector or computer stops availability. A stable always-on deployment is a separate hosting step, not achieved by a temporary link.

**Recommended order:** Quick Tunnel for a supervised demo, then a verified Always Free VM only if the user needs continuous availability and is eligible. Neither has been provisioned or publicly tested in this research. A free link should not be advertised as guaranteed free permanent hosting.
