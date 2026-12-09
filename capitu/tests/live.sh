#!/bin/zsh
# tests/live.sh · the LIVE tests that need no motor: the page against a fake GimLink core and a fake wall bridge, headless. (live-board.cjs is the real board: it moves the motors and is never run from here.)
HERE="${0:A:h}"
node "$HERE/live-fake.cjs" || exit 1
echo; node "$HERE/live-wall.cjs" || exit 1
echo; node "$HERE/live-range.cjs" || exit 1
echo; node "$HERE/live-stop.cjs" || exit 1
