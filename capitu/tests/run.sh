#!/bin/zsh
# tests/run.sh · the engine and the server tests, then how to run the page test (it needs an open bench).
HERE="${0:A:h}"
echo "── engine"; node "$HERE/engine.mjs" || exit 1
echo; echo "── server + cli"; "$HERE/server.sh" || exit 1
echo; echo "── page: evaluate tests/page.js inside the open bench (tests/README.md says how)"
