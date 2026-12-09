#!/bin/zsh
# Oracle chat page: just the conversation between Edson and MsCurator. http://localhost:8891
cd "$(dirname "$0")"
if lsof -iTCP:8891 -sTCP:LISTEN >/dev/null 2>&1; then echo "already on http://localhost:8891"; exit 0; fi
nohup python3 chat_server.py 8891 >/tmp/oracle-chat.log 2>&1 &
sleep 1; echo "http://localhost:8891"
