#!/bin/zsh
# run_all.sh: trilha's two suites at once, the Python modules in parallel (CLEANUP-PLAN S1, 2026-11-04).
#   tests/run_all.sh            # from anywhere; exit 0 only when every module is OK and node passes
#   JOBS=4 tests/run_all.sh     # fewer modules at once (default 6)
#   VERBOSE=1 tests/run_all.sh  # one line per module: its count and its time
# The reference stays the plain one, and it must give the same counts:
#   ~/.venvs/trilha/bin/python -m unittest discover -s tests      (from studio/trilha)
#   node --test tests/js/
# Every server test binds its own free port (common.free_port), so modules never collide, and TRILHA_POOL=2
# (common.py) keeps each process to 2 node workers.
emulate -L zsh
TESTS=${0:A:h}
ROOT=${TESTS:h}
PY=${TRILHA_TEST_PY:-$HOME/.venvs/trilha/bin/python}
[[ -x $PY ]] || PY=python3
JOBS=${JOBS:-6}
export TRILHA_POOL=${TRILHA_POOL:-2}
LOGS=$(mktemp -d -t trilha-run-all)
T0=$SECONDS

# slowest first, so the pool is never left waiting on one long module at the end
slow=(test_fast test_server test_envelope_hook test_search test_module3d test_server3d test_shapes3d)
mods=($slow)
for f in $TESTS/test_*.py; do
  m=${f:t:r}
  (( ${slow[(Ie)$m]} )) || mods+=$m
done

# the two longest modules run class by class (each class in its own process), so neither bounds the wall time
split=(test_fast test_search)
units=()
cd $TESTS
for m in $mods; do
  if (( ${split[(Ie)$m]} )); then
    cls=($($PY -c '
import sys, unittest
seen = []
def walk(s):
    for t in s:
        if isinstance(t, unittest.TestSuite): walk(t)
        else:
            c = type(t).__module__ + "." + type(t).__name__
            if c not in seen: seen.append(c)
walk(unittest.defaultTestLoader.loadTestsFromName(sys.argv[1]))
print("\n".join(seen))' $m 2>/dev/null))
    (( ${#cls} )) && units+=($cls) || units+=$m
  else
    units+=$m
  fi
done
mods=($units)

( cd $ROOT && node --test tests/js/ > $LOGS/node.log 2>&1; echo $? > $LOGS/node.rc ) &
NODE_PID=$!

print -l $mods | xargs -P $JOBS -I{} sh -c '"$1" -m unittest "$2" > "$3/$2.log" 2>&1; echo $? > "$3/$2.rc"' _ $PY {} $LOGS

wait $NODE_PID

ran=0; bad=()
for m in $mods; do
  n=$(grep -E '^Ran [0-9]+ test' $LOGS/$m.log | awk '{print $2}')
  ran=$(( ran + ${n:-0} ))
  rc=$(cat $LOGS/$m.rc 2>/dev/null || echo 1)
  if [[ $rc != 0 ]] || ! grep -qE '^OK' $LOGS/$m.log; then bad+=$m; fi
done
if [[ -n $VERBOSE ]]; then
  for m in $mods; do printf "  %-30s %s\n" $m "$(grep -E '^Ran [0-9]+ test' $LOGS/$m.log)"; done
fi
npass=$(grep -E '^# pass' $LOGS/node.log | awk '{print $3}')
nfail=$(grep -E '^# fail' $LOGS/node.log | awk '{print $3}')
nrc=$(cat $LOGS/node.rc 2>/dev/null || echo 1)

echo "python: Ran $ran tests in ${#mods} modules, $([[ ${#bad} == 0 ]] && echo OK || echo "FAILED: $bad")"
echo "node:   pass ${npass:-0}, fail ${nfail:-?}"
echo "wall:   $(( SECONDS - T0 )) s   (logs: $LOGS)"
for m in $bad; do echo "---- $m"; tail -40 $LOGS/$m.log; done
[[ $nrc != 0 ]] && { echo "---- node"; tail -40 $LOGS/node.log; }
[[ ${#bad} == 0 && $nrc == 0 ]] && rm -rf $LOGS && exit 0
exit 1
