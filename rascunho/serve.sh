#!/bin/zsh
# Renders the Markdown docs to HTML and serves this folder on http://localhost:8880
# then starts server.py on port 8880 (the app server; see README → Server).
cd "$(dirname "$0")" || exit 1
# the reading pages are rendered by jeitinho's one renderer (studio/jeitinho/render.py → studio.css beside each page)
python3 "../jeitinho/render.py" HANDOFF.md PLAN.md README.md design/UI-SPEC.md research/*.md 2>/dev/null
# the app server (static files + /sessions + /send + sheet tiles), one instance on 8880
if lsof -nP -iTCP:8880 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "port 8880 already in use (server.py running?) — not starting another"
else
  nohup python3 "$(pwd)/server.py" --port 8880 >> "$(pwd)/server.log" 2>&1 &
  sleep 1
fi
echo "http://localhost:8880/            (iPad: http://edsons-macbook-pro.local:8880)"
echo "http://localhost:8880/PLAN.html"
