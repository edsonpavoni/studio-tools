#!/bin/zsh
# cravado: http://localhost:8874 (the cards; /docs.html = plan, protocol, research). Running it twice is harmless.
# Oraculo (studio/oraculo) also starts it from login; this is for a session that wants it now.
HERE="${0:A:h}"
cd "$HERE"
if lsof -nP -iTCP:8874 -sTCP:LISTEN >/dev/null 2>&1; then
  if curl -s -m 2 http://127.0.0.1:8874/api/job | head -c 1 | grep -q '{'; then
    echo "already up: http://localhost:8874"; exit 0
  fi
  lsof -nP -tiTCP:8874 -sTCP:LISTEN | xargs kill 2>/dev/null; sleep 1   # an older plain http.server
fi
mkdir -p "$HOME/.cache/cravado"
nohup python3 server.py --port 8874 "$@" >"$HOME/.cache/cravado/server.log" 2>&1 &
sleep 1
echo "http://localhost:8874"
