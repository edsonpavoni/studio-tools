#!/bin/zsh
# The session's half of the GO button: wait for board/go.json to say "waiting", print it once, exit.
# Run by the 3dprinter session as a Monitor while a plate waits on the board; the session then runs send + watch.
cd "$(dirname "$0")"     # works under bash too (07:01: run as `bash go_wait.sh`, ${0:A:h} is zsh only, it never saw the GO)
until python3 -c "import json,sys; sys.exit(0 if json.load(open('go.json')).get('state') == 'waiting' else 1)" 2>/dev/null; do sleep 3; done
echo "GO from forno: $(python3 -c "import json; d=json.load(open('go.json')); print(d['time'], d['file'], d['slot'], 'bed', d.get('bed_photo'))")"
