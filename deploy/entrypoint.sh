#!/bin/sh
set -eu
cd /app
if [ ! -f data/news.sqlite3 ]; then
 python -m collector import seed/news.jsonl
fi
exec pat -root /app -python python -listen 0.0.0.0:8080 -collect-interval 30m
