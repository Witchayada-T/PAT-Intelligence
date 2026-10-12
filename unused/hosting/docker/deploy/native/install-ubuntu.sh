#!/usr/bin/env bash
# Run on YOUR Ubuntu VPS after reviewing this script. No Docker or AI key needed.
set -euo pipefail
if [[ ${EUID} -ne 0 ]]; then echo 'Run with sudo on the VPS.' >&2; exit 1; fi
PAT_DOMAIN=${1:-}
if [[ ! $PAT_DOMAIN =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$ || $PAT_DOMAIN != *.* || $PAT_DOMAIN == *..* ]]; then
  echo 'Usage: sudo bash deploy/native/install-ubuntu.sh pat.your-domain.example' >&2; exit 1
fi
PAT_OS_ID=$(awk -F= '$1=="ID"{gsub(/"/,"",$2);print $2}' /etc/os-release)
PAT_OS_VERSION=$(awk -F= '$1=="VERSION_ID"{gsub(/"/,"",$2);print $2}' /etc/os-release)
if [[ $PAT_OS_ID != ubuntu || ${PAT_OS_VERSION%%.*} -lt 24 ]]; then echo 'This installer targets Ubuntu 24.04+ with Python 3.12+. Use the native deployment guide for another OS.' >&2; exit 1; fi
PAT_SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
PAT_BASE=/opt/pat-intelligence
PAT_BUILD=$(mktemp -d /tmp/pat-install.XXXXXX)
trap 'rm -rf -- "$PAT_BUILD"' EXIT
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl python3 python3-venv rsync caddy
install -d "$PAT_BASE" "$PAT_BASE/bin" "$PAT_BASE/app"
# Download the official pinned Go SDK and verify the published SHA256 before use.
python3 - "$PAT_BUILD" <<'PY'
import hashlib,json,platform,tarfile,urllib.request,sys
from pathlib import Path
folder=Path(sys.argv[1]);version='go1.27.2';arch={'x86_64':'amd64','aarch64':'arm64'}.get(platform.machine())
if not arch:raise SystemExit('Unsupported VPS architecture; use amd64 or arm64')
with urllib.request.urlopen('https://go.dev/dl/?mode=json&include=all',timeout=60) as r:releases=json.load(r)
release=next((x for x in releases if x['version']==version),None)
if not release:raise SystemExit('Pinned Go version unavailable; stop rather than install an unverified SDK')
entry=next(x for x in release['files'] if x['os']=='linux' and x['arch']==arch and x['kind']=='archive')
file=folder/entry['filename']
with urllib.request.urlopen('https://go.dev/dl/'+entry['filename'],timeout=120) as r:file.write_bytes(r.read())
if hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:raise SystemExit('Go SDK checksum mismatch')
with tarfile.open(file,'r:gz') as archive:
 for member in archive.getmembers():
  target=(folder/member.name).resolve()
  if not target.is_relative_to(folder.resolve()):raise SystemExit('Unsafe SDK archive path')
 archive.extractall(folder,filter='data')
PY
(cd "$PAT_SOURCE" && GOCACHE="$PAT_BUILD/go-cache" "$PAT_BUILD/go/bin/go" build -trimpath -o "$PAT_BUILD/pat-intelligence" ./cmd/pat)
# Stage dependencies before replacing the running program.
if [[ ! -x $PAT_BASE/venv/bin/python ]]; then python3 -m venv "$PAT_BASE/venv"; fi
"$PAT_BASE/venv/bin/python" -m pip install -r "$PAT_SOURCE/requirements-import.txt"
if ! id pat >/dev/null 2>&1; then useradd --system --user-group --home-dir "$PAT_BASE" --shell /usr/sbin/nologin pat; fi
install -d -o pat -g pat -m 700 "$PAT_BASE/app/data"
if [[ -f $PAT_BASE/app/data/news.sqlite3 ]]; then
  python3 - "$PAT_BASE/app/data/news.sqlite3" "$PAT_BASE/app/data/pre-update-$(date -u +%Y%m%dT%H%M%SZ).sqlite3" <<'PY'
import sqlite3,sys
s=sqlite3.connect(sys.argv[1]);d=sqlite3.connect(sys.argv[2]);s.backup(d);d.close();s.close()
PY
  chown pat:pat "$PAT_BASE/app/data/"*.sqlite3
  chmod 600 "$PAT_BASE/app/data/"*.sqlite3
fi
if systemctl is-active --quiet pat-intelligence; then systemctl stop pat-intelligence; fi
rsync -a --exclude=.git --exclude=data --exclude=config --exclude=.env --exclude='.env.*' --exclude=dist --exclude=unused --exclude=downloads --exclude=release --exclude=tests --exclude=__pycache__ "$PAT_SOURCE/" "$PAT_BASE/app/"
if [[ ! -d $PAT_BASE/app/config ]]; then rsync -a "$PAT_SOURCE/config/" "$PAT_BASE/app/config/"; fi
install -m 755 "$PAT_BUILD/pat-intelligence" "$PAT_BASE/bin/pat-intelligence"
# Create a private bootstrap token only once. Preserve existing AI/user settings.
if [[ ! -f /etc/pat-intelligence.env ]]; then
  python3 - "$PAT_DOMAIN" <<'PY'
import os,secrets,sys
path='/etc/pat-intelligence.env'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:
 f.write('PAT_ALLOWED_HOSTS='+sys.argv[1]+'\nPAT_ADMIN_SETUP_TOKEN='+secrets.token_hex(32)+'\nPAT_GPT_API_KEY=\nPAT_GPT_MODEL=gpt-5-mini\nPAT_GPT_DAILY_LIMIT=20\nPAT_GPT_USER_DAILY_LIMIT=5\n')
PY
else
  echo 'Existing /etc/pat-intelligence.env preserved; check PAT_ALLOWED_HOSTS if your domain changed.'
fi
install -m 644 "$PAT_SOURCE/deploy/native/pat-intelligence.service" /etc/systemd/system/pat-intelligence.service
# Preserve other Caddy sites; add this service through its own import file.
install -d -m 755 /etc/caddy/pat-sites
PAT_CADDY_BACKUP="/etc/caddy/Caddyfile.pat-backup-$(date -u +%Y%m%dT%H%M%SZ)"
cp -p /etc/caddy/Caddyfile "$PAT_CADDY_BACKUP"
PAT_SITE=/etc/caddy/pat-sites/pat-intelligence.caddy
if [[ -f $PAT_SITE ]]; then cp -p "$PAT_SITE" "$PAT_BUILD/previous-site"; fi
printf '%s {\n encode gzip\n reverse_proxy 127.0.0.1:8080\n}\n' "$PAT_DOMAIN" > "$PAT_SITE"
if ! rg -q '^import /etc/caddy/pat-sites/\*.caddy$' /etc/caddy/Caddyfile 2>/dev/null; then
  if ! grep -q '^import /etc/caddy/pat-sites/\*.caddy$' /etc/caddy/Caddyfile; then printf '\nimport /etc/caddy/pat-sites/*.caddy\n' >> /etc/caddy/Caddyfile; fi
fi
if ! caddy validate --config /etc/caddy/Caddyfile; then
  cp -p "$PAT_CADDY_BACKUP" /etc/caddy/Caddyfile
  if [[ -f $PAT_BUILD/previous-site ]]; then cp -p "$PAT_BUILD/previous-site" "$PAT_SITE"; else rm -f "$PAT_SITE"; fi
  echo 'Caddy validation failed; previous site configuration restored.' >&2; exit 1
fi
systemctl daemon-reload
systemctl enable --now pat-intelligence
systemctl restart pat-intelligence
systemctl enable --now caddy
systemctl reload caddy
curl --fail --retry 8 --retry-connrefused --retry-delay 1 --silent http://127.0.0.1:8080/api/auth/status >/dev/null
printf 'Go service installed. Point DNS to this VPS and allow ports 80/443. Open https://%s when HTTPS is ready.\n' "$PAT_DOMAIN"
echo 'First admin: retrieve only PAT_ADMIN_SETUP_TOKEN privately from /etc/pat-intelligence.env, then use the browser setup form. Never paste it in chat.'
echo 'AI is off. Persistent application data is in /opt/pat-intelligence/app/data.'
