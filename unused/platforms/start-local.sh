#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose -f compose.local.yaml up -d --build
printf 'Open http://localhost:8080 in your browser.\n'
