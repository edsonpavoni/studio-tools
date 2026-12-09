#!/bin/zsh
# borogodo UI: http://127.0.0.1:8802 (server.py: files + /api/state + /api/decide). Running it twice is harmless.
HERE="${0:A:h}"
cd "$HERE"
if lsof -nP -iTCP:8802 -sTCP:LISTEN >/dev/null 2>&1; then
  # an older plain http.server may be holding the port: replace it with server.py
  if ! curl -s -m 2 http://127.0.0.1:8802/api/state | head -c 1 | grep -q '{'; then
    lsof -nP -tiTCP:8802 -sTCP:LISTEN | xargs kill 2>/dev/null; sleep 1
  else
    echo "already up: http://127.0.0.1:8802"; exit 0
  fi
fi
nohup python3 server.py >/dev/null 2>"$HOME/.cache/borogodo/server.err" &
sleep 1
echo "http://127.0.0.1:8802"
