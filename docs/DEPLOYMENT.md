# Share the website / mobile PWA

No public site has been deployed. The current Windows package runs locally without Docker; a domain alone does not supply a server. AI credentials remain optional and are configured only on the backend.

## Current shared route — native Go on a VPS

Use [VPS Go deployment](VPS-GO-DEPLOYMENT.md): Go/systemd, Python and Caddy on Ubuntu, with persistent data and a token-gated first-admin browser setup. Users need only the HTTPS URL. No Docker is required. Render is an unused alternative.

## Local Windows first

Download the single `downloads/PAT-Intelligence-Windows.zip`, extract into `C:\PAT`, install Python 3.11+ and run `Start-PAT.bat`. First launch asks privately for the sole admin account; then sign in at `http://127.0.0.1:8080`. Keep the terminal open. Use the admin account to create ordinary users. `Install-Import-Tools.bat` enables Excel/PDF parsing. Close the app before running `Update-PAT.bat`; it backs up program files and preserves existing data/configuration.

Localhost belongs to your computer: another person's phone cannot reach it. The app includes a mobile layout and PWA shell, but shared use requires the server/HTTPS setup below.

## Optional local container

```
docker compose -f compose.local.yaml up -d --build
docker compose -f compose.local.yaml exec app python setup_admin.py
```

The container includes Python and the import tools. Open `http://localhost:8080`, sign in and create users. Port 8080 must be free. Data persists in `pat_local_data`. Stop with `docker compose -f compose.local.yaml down`; do not add `-v`, which deletes volumes. This is an optional deployment route, not a required Windows dependency.

## One shared HTTPS domain on your VPS

Use one app instance, a persistent SQLite volume, Docker/Compose on a server you control, a domain with DNS pointing to it, and ports 80/443 available. The app has its own individual login/role enforcement; Caddy provides HTTPS and proxies to a non-public app port. The older shared Basic-auth gate has been replaced by individual application accounts.

1. Clone the repository on the VPS and enter its directory.
2. Copy `.env.example` to a private `.env`; set `PAT_DOMAIN`. Leave AI credentials empty until you choose a provider. No API key is required to start the site.
3. Validate and start:

```
docker compose config --quiet
docker compose up -d --build
docker compose exec app python setup_admin.py
```

4. Complete the admin setup interactively, with a private 12+ character password. Open the HTTPS domain, sign in and create ordinary users; give initial credentials privately. Users can change their password in their profile. Do not paste passwords or model keys into chat/Git.
5. Test anonymous API denial, user denial of account/source/import/approval operations, own draft history and usage, admin approval and shared briefing, persistence/restart and backups on this deployment. Certificate issuance depends on DNS/network access; a running container alone does not prove HTTPS works.

Sessions are HTTP-only, SameSite Strict and Secure on non-localhost domains, expire after 12 hours and are invalidated on restart, password change or account disable. The app uses one administrator and users; organizational SSO, password reset email, multi-admin support and multi-instance storage are deferred. See [Phase 2 local guide](PHASE-2-LOCAL.md) for the complete permission table.

## AI and costs

Later configure `PAT_GPT_API_KEY` privately in the server environment/.env and restart/recreate app; never in the browser. `PAT_GPT_MODEL` defaults to `gpt-5-mini`, `PAT_GPT_DAILY_LIMIT` to 20 attempted calls overall/day and `PAT_GPT_USER_DAILY_LIMIT` to 5/account/day. These are request caps, not a hard dollar limit. All users share the server project's API billing; scraping and stored-news search use no GPT tokens. Actual provider-reported tokens appear in per-analysis/history views. Claude needs an additional adapter before selection. See [AI connection points](AI-CONNECTION-POINTS.md) and the [shareable setup PDF](PAT-OpenAI-Registration-and-Connection-Guide.pdf).

## Mobile

Visit the same HTTPS domain on the phone and sign in. Supported Android browsers offer Install/Add to Home Screen; iPhone Safari offers Share → Add to Home Screen. The service worker caches the public interface shell, not private API responses. News reads and GPT require the server/network. This is a PWA, not a native app-store binary or a background phone scraper. Validate installation on actual target phones; browser layout tests do not establish native-device behavior.

## Data and updates

New installations receive public metadata from the seed file once; existing databases are preserved. Collected news is not complete historical coverage. The discovered Thai PBS archive URLs are not collected/approved news. Current source rights, feed/indicator gaps and relevant-industry screening remain documented in the source/research guides.

Back up the SQLite database consistently and include `data/support/` for uploaded supporting documents:

```
docker compose exec -T app python -c "import sqlite3; s=sqlite3.connect('/app/data/news.sqlite3'); d=sqlite3.connect('/app/data/backup.sqlite3'); s.backup(d); d.close(); s.close()"
docker compose cp app:/app/data/backup.sqlite3 ./backup.sqlite3
docker compose cp app:/app/data/support ./support-backup
```

The support-folder command applies after the first upload. Keep backups private because they include account password hashes and imported data. Test restoration in a separate volume before replacing production data. Never run `docker compose down -v` for a routine update. Take a backup, `git pull --ff-only`, then `docker compose up -d --build`; revalidate logins, permissions, persistent records and source status. Your server/domain/DNS and actual publishing remain outside this local update.
