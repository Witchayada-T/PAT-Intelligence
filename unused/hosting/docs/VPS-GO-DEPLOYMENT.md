# Shared Go website on a VPS — no Docker

Users open one HTTPS URL and sign in; they install nothing and run no local terminal. The VPS runs the Go backend continuously under systemd, Python handles collection/analysis, and Caddy provides HTTPS. AI stays disconnected until configured later.

Do not download Ubuntu from Microsoft Store, install WSL, or replace Windows. Ubuntu is selected as the VPS server operating system when the provider creates it. Your Windows computer only needs a browser (and its existing SSH client for the operator).

## What is required

An Ubuntu VPS (24.04 or later), its SSH access held by your operator, a domain/subdomain pointing to the server IP, and inbound 80/443 allowed. The installer supports amd64/arm64 and verifies the official pinned Go 1.27.2 SDK checksum before building. Hosting/domain charges belong to your provider; no service is purchased or public site provisioned by these files.

## Install on YOUR VPS

Review the script before running it. On the VPS:

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/Witchayada-T/PAT-Intelligence.git
cd PAT-Intelligence
git sparse-checkout set cmd collector config web docs deploy seed scripts
sudo bash deploy/native/install-ubuntu.sh pat.your-real-domain.example
```

The sparse checkout skips unused archives and old Git history to reduce the initial download. Replace the example with your real hostname. The script installs dependencies, builds the Go executable, installs pinned Python import tools, configures systemd, and adds a Caddy site while preserving other sites. It preserves application data, existing source configuration and `/etc/pat-intelligence.env`; reruns make a consistent SQLite pre-update backup. It never places an OpenAI key in the deployment.

The root installer is prepared and syntax-checked, not executed against your VPS. Actual SSH access, apt repositories, official Go download, DNS, certificates, service privileges and firewall remain to be checked on that server. On Ubuntu 22.04, install Python 3.11+ separately before adapting the installer. On another Linux distribution, adapt the package/service paths; the Go/Python/Caddy architecture is unchanged.

## First administrator in the browser

1. Wait for DNS and Caddy HTTPS to work, then open your domain.
2. Privately retrieve only `PAT_ADMIN_SETUP_TOKEN` from `/etc/pat-intelligence.env` on the VPS. Do not share this token, the entire environment file, passwords or keys in chat.
3. Open the first-setup form. Enter the setup token, choose your sole admin username and 12+ character password. The token gate prevents a random first visitor taking ownership. Database uniqueness permits only one admin.
4. Create ordinary user accounts and share the HTTPS URL. Users can ask the assistant (when AI is connected), read their own draft history and approved shared results, and see their own usage. Admin manages sources, verified imports, master prompt, accounts and approvals.
5. `PAT_GPT_API_KEY` is empty; no model connection is required now. Collection/search/manual evidence export remain usable. Remove the bootstrap token from private settings after confirmed setup if desired. Existing admins cannot be replaced through the setup form.

## Service and configuration

- Executable: `/opt/pat-intelligence/bin/pat-intelligence`
- App: `/opt/pat-intelligence/app`
- Python: `/opt/pat-intelligence/venv/bin/python`
- Persistent database/uploads: `/opt/pat-intelligence/app/data`
- Private environment: `/etc/pat-intelligence.env` (root mode 600)
- Service: `pat-intelligence.service`; app listens only on `127.0.0.1:8080`
- Caddy site: `/etc/caddy/pat-sites/pat-intelligence.caddy`

If the domain changes, update `PAT_ALLOWED_HOSTS` privately and the Caddy site. Later set the chosen API key/model and limits only in the environment file, then restart the service. Never commit it. The ordinary user browser/mobile never receives the provider key. Current adapter is OpenAI; Claude needs an additional adapter.

```
sudo systemctl status pat-intelligence
sudo journalctl -u pat-intelligence --since '10 minutes ago'
sudo systemctl restart pat-intelligence
```

Check login, anonymous API denial, ordinary user restrictions, own draft history, admin approval/shared briefing, guide downloads, source failures, restart persistence and consistent backups on the actual VPS. Back up both SQLite (using its online backup API) and supporting uploads, including account hashes; keep backups private and test restore separately. Never replace the live database while the service is running.

## Updates and alternatives

Back up, pull the source with `git pull --ff-only`, rerun the installer with the same domain, then recheck the service/permissions. It keeps existing data/configuration. Render is an unused alternative in `unused/`; it is not the current deployment route. The active Windows ZIP remains for local use, while VPS deployment builds directly from Git rather than needing another application ZIP.
