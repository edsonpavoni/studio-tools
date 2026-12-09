#!/bin/zsh
# cravado-fast's own rabisco (a copy of studio/rascunho): http(s)://edsons-macbook-pro.local:8490. A send goes to the fork's
# cravado server (127.0.0.1:8489/api/chat), never into a Claude session. Not registered in Oraculo. Log: ~/.cache/cravado/paper.log
# `./serve.sh restart` restarts it. Running it twice is harmless.
HERE="${0:A:h}"
cd "$HERE" || exit 1
PORT=8490
if lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
  if [[ "$1" != "restart" ]] && curl -s -m 2 http://127.0.0.1:$PORT/sessions | grep -q cravado; then
    echo "already up: http://edsons-macbook-pro.local:$PORT"; exit 0
  fi
  lsof -nP -tiTCP:$PORT -sTCP:LISTEN | xargs kill 2>/dev/null; sleep 1
fi
mkdir -p "$HOME/.cache/cravado"
nohup python3 "$HERE/server.py" --port $PORT >>"$HOME/.cache/cravado/paper.log" 2>&1 &
sleep 1
echo "http://edsons-macbook-pro.local:$PORT"
