#!/bin/zsh
# tests/server.sh · the server's doors and the CLI, with curl and python, against a running capitu (:8885).
# Run: studio/capitu/tests/server.sh   (starts the server if it is not up). Writes nothing lasting: the sim it makes is removed at the end.
HERE="${0:A:h}"; CAPITU="$HERE/.."; ROOT="$CAPITU/../.."
H=http://127.0.0.1:8885
fail=0; ok() { echo "✓ $1"; }; bad() { echo "✗ $1"; fail=$((fail+1)); }
"$CAPITU/serve.sh" >/dev/null 2>&1
code() { curl -s -m 5 -o /dev/null -w '%{http_code}' "$@"; }

[ "$(code $H/)" = 200 ] && ok "the page answers" || bad "the page answers"
[ "$(code $H/app.js)" = 200 ] && ok "app.js served" || bad "app.js served"
[ "$(code $H/modules/index.js)" = 200 ] && ok "modules served" || bad "modules served"
curl -s $H/api/sims | python3 -c "import json,sys; d=json.load(sys.stdin); assert any(s['id']=='contact-orbit2' for s in d['sims']); print(len(d['sims']),'sims')" >/dev/null && ok "/api/sims lists contact-orbit2" || bad "/api/sims lists contact-orbit2"
curl -s "$H/api/sim?id=contact-orbit2" | python3 -c "import json,sys; d=json.load(sys.stdin); assert d['sim']['engine']['id']=='ribbon-arch' and d['sim']['params']" && ok "/api/sim returns the sim" || bad "/api/sim returns the sim"
[ "$(code "$H/api/sim?id=nope")" = 404 ] && ok "/api/sim unknown → 404" || bad "/api/sim unknown → 404"
[ "$(code "$H/file/artworks/sunrise-sunset/tools/ribbon-2d-v3/arch.js")" = 200 ] && ok "/file door serves the engine" || bad "/file door serves the engine"
[ "$(code "$H/file/../../etc/passwd")" = 404 ] && ok "/file door refuses .." || bad "/file door refuses .."
[ "$(code "$H/file/artworks/nope.json")" = 404 ] && ok "/file door missing → 404" || bad "/file door missing → 404"
curl -s -I "$H/file/artworks/sunrise-sunset/tools/ribbon-2d-v3/arch.js" | grep -qi "access-control-allow-origin: \*" && ok "/file door is CORS open" || bad "/file door is CORS open"
curl -s -I "$H/app.js" | grep -qi "cache-control: no-store" && ok "scripts are never cached" || bad "scripts are never cached"
curl -s $H/oraculo.json | grep -q '"hue"' && ok "/oraculo.json" || bad "/oraculo.json"

# POST /api/sim round trip: write the file back unchanged and compare
before=$(curl -s "$H/api/sim?id=contact-orbit2")
echo "$before" | python3 -c "import json,sys; d=json.load(sys.stdin); print(json.dumps({'id':'contact-orbit2','sim':d['sim']}))" > /tmp/capitu-roundtrip.json
[ "$(code -X POST -H 'Content-Type: application/json' --data-binary @/tmp/capitu-roundtrip.json $H/api/sim)" = 200 ] && ok "POST /api/sim accepted" || bad "POST /api/sim accepted"
after=$(curl -s "$H/api/sim?id=contact-orbit2")
python3 -c "import json,sys; a=json.loads(sys.argv[1])['sim']; b=json.loads(sys.argv[2])['sim']; assert a==b" "$before" "$after" && ok "POST /api/sim round trip keeps the file" || bad "POST /api/sim round trip keeps the file"
[ "$(code -X POST -H 'Content-Type: application/json' -d '{"id":"nope","sim":{}}' $H/api/sim)" = 404 ] && ok "POST /api/sim unknown → 404" || bad "POST /api/sim unknown → 404"

# the CLI
python3 "$CAPITU/capitu.py" list | grep -q contact-orbit2 && ok "capitu.py list" || bad "capitu.py list"
python3 "$CAPITU/capitu.py" status contact-orbit2 | grep -q "engine:  ribbon-arch" && ok "capitu.py status" || bad "capitu.py status"
T=studio/capitu/tests/tmp-project
python3 "$CAPITU/capitu.py" new "$T" test-sim --name "test sim" --what "a test" --set gap=200 --set lengths=800,700 --set material=steel | grep -q "#/s/test-sim" && ok "capitu.py new" || bad "capitu.py new"
python3 - "$ROOT/$T/sims/test-sim/sim.json" <<'EOF' && ok "new sim carries the --set values with intent" || bad "new sim carries the --set values with intent"
import json,sys; d=json.load(open(sys.argv[1])); P={p['id']:p for p in d['params']}
assert P['gap']['value']==200 and P['gap']['from']=='intent' and P['lengths']['value']==[800,700] and d['material']['family']=='steel' and d['phase']=='idea' and d['versions'][0]['v']=='v1'
EOF
curl -s $H/api/sims | grep -q '"test-sim"' && ok "the new sim is registered" || bad "the new sim is registered"
python3 "$CAPITU/capitu.py" phase test-sim study | grep -q "study" && ok "capitu.py phase" || bad "capitu.py phase"
python3 "$CAPITU/capitu.py" preset test-sim save | grep -q "preset 1" && ok "capitu.py preset save → 1" || bad "capitu.py preset save → 1"
python3 "$CAPITU/capitu.py" preset test-sim save --set t=0.2 --set lengths=900 --name "thin" | grep -q "preset 2 · thin" && ok "capitu.py preset save --set --name → 2" || bad "capitu.py preset save --set --name → 2"
python3 "$CAPITU/capitu.py" preset test-sim drop 2 >/dev/null; python3 "$CAPITU/capitu.py" preset test-sim save | grep -q "preset 3" && ok "a dropped number is never reused" || bad "a dropped number is never reused"
python3 "$CAPITU/capitu.py" preset test-sim name 3 "named later" >/dev/null
python3 - "$ROOT/$T/sims/test-sim/sim.json" <<'EOF' && ok "presets[] in sim.json: numbers, names, params" || bad "presets[] in sim.json: numbers, names, params"
import json,sys; d=json.load(open(sys.argv[1])); ps={p['n']:p for p in d['presets']}
assert sorted(ps)==[1,3] and ps[3]['name']=='named later' and ps[1]['params']['gap']==200 and ps[1]['material']=='steel' and d['preset_next']==4
EOF
python3 "$CAPITU/capitu.py" preset test-sim list | grep -q "named later" && ok "capitu.py preset list" || bad "capitu.py preset list"
# clean: unregister and remove
python3 - "$CAPITU/sims.json" <<'EOF'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); d['sims']=[s for s in d['sims'] if s['id']!='test-sim']; open(p,'w').write(json.dumps(d,indent=2)+'\n')
EOF
rm -rf "$ROOT/$T"
curl -s $H/api/sims | grep -q '"test-sim"' && bad "the test sim was removed" || ok "the test sim was removed"

echo; [ $fail = 0 ] && echo "all passed" || echo "$fail failed"; exit $fail
