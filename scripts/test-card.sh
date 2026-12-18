#!/bin/sh
# Headless browser tests for the Lovelace card (live updates, scene reload, error isolation).
# Needs Google Chrome or Chromium. Usage: sh scripts/test-card.sh
set -e
cd "$(dirname "$0")/.."
CHROME=${CHROME:-$(command -v chromium || command -v google-chrome || echo "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")}
PORT=${PORT:-$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')}
python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 &
SERVER=$!
trap 'kill $SERVER' EXIT
sleep 2
OUT=$("$CHROME" --headless=new --disable-gpu --virtual-time-budget=15000 --dump-dom \
  "http://127.0.0.1:$PORT/tests/frontend/update.html" 2>/dev/null | sed -n '/<pre id="out">/,/<\/pre>/p' | sed 's/<[^>]*>//g')
echo "$OUT"
echo "$OUT" | grep -q DONE || { echo "card test did not finish"; exit 1; }
! echo "$OUT" | grep -q FAIL
