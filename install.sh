#!/usr/bin/env bash
# picasso installer — works from a downloaded/cloned copy or straight from curl.
set -e
REPO="iShowkot/picasso"; BRANCH="main"
RAW="https://raw.githubusercontent.com/$REPO/$BRANCH"
# Download the newest commit by its id: raw.githubusercontent.com caches "main" for up to 5 minutes.
SHA="$(curl -fsSL -m 15 -H 'Accept: application/vnd.github.sha' "https://api.github.com/repos/$REPO/commits/$BRANCH?nocache=$(date +%s)" 2>/dev/null || true)"
case "$SHA" in [0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]*) RAW="https://raw.githubusercontent.com/$REPO/$SHA" ;; esac
# Use local files only when this script is a real file (not piped from curl).
here=""
[ -f "${BASH_SOURCE[0]:-}" ] && here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -n "$here" ] && [ -f "$here/picasso" ] && [ -f "$here/seed.sql" ]; then
  src="$here"
else
  src="$(mktemp -d)"; trap 'rm -rf "$src"' EXIT
  echo "Downloading picasso..."
  curl -fsSL "$RAW/picasso" -o "$src/picasso"
  curl -fsSL "$RAW/seed.sql" -o "$src/seed.sql"
  mkdir -p "$src/docs"; curl -fsSL "$RAW/docs/picasso-command-guide.pdf" -o "$src/docs/picasso-command-guide.pdf" || true
  mkdir -p "$src/ui"
  for f in picasso-ui.py index.html Picasso.swift; do curl -fsSL "$RAW/ui/$f" -o "$src/ui/$f" || echo "Note: couldn't download ui/$f — picasso ui won't work until you run: picasso update"; done
fi
command -v docker >/dev/null 2>&1 || echo "Note: Docker not found — picasso will offer to install it the first time you run: picasso rise ..."
bash "$src/picasso" install
