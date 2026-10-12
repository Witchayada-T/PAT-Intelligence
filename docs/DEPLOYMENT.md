# Deploy the PAT collector website and mobile PWA

This deploys the working collection pilot. It does not add the planned AI impact dashboard, organizational roles, automatic article-body scraping or complete historical coverage.

## Local first — no domain needed

Install Docker Desktop on Windows/macOS, or Docker Engine + Compose on Linux. Clone or download this repository. On Windows double-click `Start-Docker.bat`. On Linux/macOS run `./start-local.sh`. Alternatively:

```
docker compose -f compose.local.yaml up -d --build
```

Open `http://localhost:8080`. Python and Go are inside the container; no separate installation is needed. Port 8080 must be free (stop the old .exe server first). Data persists in the `pat_local_data` Docker volume. Stop with `docker compose -f compose.local.yaml down` and restart with the same up command; never add `-v` unless you intend to delete data. Local mode binds only to your computer, so a phone cannot connect to this address. Mobile layout/PWA assets exist; phone sharing is the later authenticated HTTPS deployment below.

## Server requirements

A Linux VPS with Docker Engine and the Compose plugin, a domain whose DNS points to that VPS, and inbound TCP ports 80/443 available. Use one app instance with its persistent SQLite volume. A small trusted pilot uses HTTPS Basic authentication at Caddy; every pilot account has the same collection/import access. Replace this with organizational identity and role authorization before broad organizational rollout. No public app port is published.

## Deploy

1. Clone `https://github.com/Witchayada-T/PAT-Intelligence.git` on your VPS and enter its directory.
2. Copy `.env.example` to `.env`. Set `PAT_DOMAIN` to your real domain and `PAT_USER` to a pilot username.
3. Generate a password hash interactively:

```
docker run --rm -it caddy:2.10.2-alpine caddy hash-password
```

4. Put the resulting bcrypt hash in `.env` as a **single-quoted** `PAT_PASSWORD_HASH` value, preserving every dollar sign. Keep `.env` private and uncommitted. Give authorized users the password securely; do not send it in chat.
5. Validate and start:

```
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 app proxy
```

6. Open your HTTPS domain. Confirm an unauthenticated request gets 401, then sign in. Verify news count, search, source states, collection job counts, import errors, and restart persistence. Caddy obtains certificates when DNS and network prerequisites work. Do not assume successful container startup proves HTTPS or authentication.

## Mobile

Visit the same HTTPS domain on the phone. On supported Android browsers use Install/Add to Home Screen; on iPhone Safari use Share → Add to Home Screen. The manifest and service worker cache the interface shell only. News reads and collection/import jobs require the server and network. PWA availability is not a native Android/iOS binary, offline news archive, app-store release or background phone scraper. Basic-auth and installation behavior must be checked on the actual target phones.

## Initial data and sources

A new volume is seeded once from `downloads/data/collected-news.jsonl` (98 public metadata records collected during initial setup). Existing volumes are never overwritten. General records are explicitly classified as general; they must not be interpreted as PAT impacts. Additional records may arrive later.

Source order is Thai PBS → Nation Thailand → Daily News → Bangkok Post → NYT → BBC. Relevant global reports are retained as additional evidence, not dropped because Thai coverage exists. Thai PBS current news sitemap, Bangkok Post Business RSS, and BBC feeds were fetched successfully. Nation's guessed RSS route returned HTML; Daily News and NYT checks failed. Pending connectors remain disabled; the UI must expose their status. Publisher feed endpoints are metadata-only; no full text rights are asserted.

`downloads/data/thai-pbs-archive-discovery.jsonl` contains 101,658 advertised article URLs from 117 monthly files (April 2015–December 2024). It is **not** 101,658 collected or relevant articles. January–March 2015, 2025–2026 archive gaps and full publication/relevance validation remain outstanding. Current news sitemap covers recent metadata through 12 October 2026. Later article extraction must obey source restrictions. Never substitute last-modification date for publication date.

## Backup, restore and updates

Create a consistent online SQLite backup inside the persistent volume:

```
docker compose exec -T app python -c "import sqlite3; s=sqlite3.connect('/app/data/news.sqlite3'); d=sqlite3.connect('/app/data/backup.sqlite3'); s.backup(d); d.close(); s.close()"
docker compose cp app:/app/data/backup.sqlite3 ./backup.sqlite3
```

Store backups securely outside the VPS. To restore, stop app, copy a tested backup into its data volume with correct ownership (UID/GID 10001), then start app and verify record counts and search. Test restoration on a separate volume before replacing production data. Do not run `docker compose down -v`: it deletes persistent volumes.

To update: take a backup, `git pull --ff-only`, then `docker compose up -d --build`; verify persistent records, authenticated HTTPS, source status and job behavior. The first release is single-instance only.

## What remains outside this repository

Your actual VPS/domain/DNS, deployment access, HTTPS certificate issuance, real password setup, verified phone installation, and organizational security acceptance. No public deployment has been performed. Source rights and collection completeness must be evaluated independently of deployment success.
