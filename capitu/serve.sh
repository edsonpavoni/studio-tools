#!/bin/zsh
# capitu: http://edsons-macbook-pro.local:8885 (the bench). Running it twice is harmless.
# Oraculo (studio/oraculo) also starts it from login once registered; this is for a session that wants it now.
HERE="${0:A:h}"
cd "$HERE"
if lsof -nP -iTCP:8885 -sTCP:LISTEN >/dev/null 2>&1; then
  if curl -s -m 2 http://127.0.0.1:8885/api/sims | head -c 1 | grep -q '{'; then
    echo "already up: http://edsons-macbook-pro.local:8885"; exit 0
  fi
  lsof -nP -tiTCP:8885 -sTCP:LISTEN | xargs kill 2>/dev/null; sleep 1   # an older plain http.server
fi
mkdir -p "$HOME/.cache/capitu"
nohup python3 server.py --port 8885 "$@" >"$HOME/.cache/capitu/server.log" 2>&1 &
sleep 1
echo "http://edsons-macbook-pro.local:8885"
