#!/bin/zsh
# biscoito: rate and choose photos of the works. http://127.0.0.1:8801
# Running it twice is harmless. Log: studio/biscoito/.cache/server.log
DIR="${0:A:h}"
PORT=8801
if lsof -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
  echo "biscoito already running -> http://127.0.0.1:$PORT"; exit 0
fi
mkdir -p "$DIR/.cache" "$DIR/exports"
xattr -w 'com.apple.fileprovider.ignore#P' 1 "$DIR/.cache" 2>/dev/null
cd "$DIR"
nohup python3 server.py >> "$DIR/.cache/server.log" 2>&1 &
sleep 1.5
if lsof -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
  echo "biscoito -> http://127.0.0.1:$PORT"
  echo "Thumbnails: press Build in the page, or: python3 \"$DIR/build_cache.py\""
else
  echo "Failed to start; see $DIR/.cache/server.log"; tail -5 "$DIR/.cache/server.log"; exit 1
fi
