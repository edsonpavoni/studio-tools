#!/bin/zsh
# jeitinho: http://localhost:8875/jeitinho/ (codex, vows, review). Rooted at studio/ so the codex reaches ../ipad/icons and tools.json.
HERE="${0:A:h}"
cd "$HERE/.."
if lsof -nP -iTCP:8875 -sTCP:LISTEN >/dev/null 2>&1; then
  kill $(lsof -nP -t -iTCP:8875 -sTCP:LISTEN) 2>/dev/null; sleep 0.5
fi
mkdir -p "$HOME/.cache/studio-jeitinho"
nohup python3 -m http.server 8875 --bind 0.0.0.0 >/dev/null 2>"$HOME/.cache/studio-jeitinho/server.err" &
sleep 1
echo "http://localhost:8875/jeitinho/"
