#!/usr/bin/env bash
# picasso installer — works from a downloaded/cloned copy or straight from curl.
set -e
REPO="iShowkot/picasso"; BRANCH="main"
RAW="https://raw.githubusercontent.com/$REPO/$BRANCH"
here="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd)"
if [ -f "$here/picasso" ] && [ -f "$here/seed.sql" ]; then
  src="$here"
else
  src="$(mktemp -d)"
  echo "Downloading picasso..."
  curl -fsSL "$RAW/picasso" -o "$src/picasso"
  curl -fsSL "$RAW/seed.sql" -o "$src/seed.sql"
fi
command -v docker >/dev/null 2>&1 || echo "! Docker isn't installed yet — get Docker Desktop: https://www.docker.com/products/docker-desktop/"
bash "$src/picasso" install
