#!/usr/bin/env python3
"""bench/search_tsci.py · search.py's in-memory netlist patch against a REAL `tsci build` (trilha-stage3, 2026-11-04).

For each case (a pin swap, a slot swap, a dropped bridge) on the gambiarra sandbox:
  1. the state's patch is written into a scratch copy's index.circuit.tsx by search.Problem.tsx_preview
     (the same text the page shows as the diff),
  2. `tsci build` runs there (node_modules cloned with cp -c from the real gambiarra, read only),
  3. the built circuit.json is frozen in tests/fixtures/search/<case>.circuit.json.
tests/test_search.py then compares the in-memory patch with those builds (net membership by pad name, pad positions)
without running tsci.

    ~/.venvs/trilha/bin/python bench/search_tsci.py <scratch dir> [--node-modules <dir with node_modules>]
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import search  # noqa: E402

SANDBOX = os.path.join(HERE, "sandbox", "ss-gambiarra")
FIX = os.path.join(HERE, "tests", "fixtures", "search")
CASES = {
    "pin": {"moves": {}, "pins": {"U1.D10": "U1.D1", "U1.D1": "U1.D10"}, "dropped": []},
    "slot": {"moves": {}, "pins": {"HL.I3": "HL.I5", "HL.I5": "HL.I3", "HR.I3": "HR.I5", "HR.I5": "HR.I3"}, "dropped": []},
    "unbridge": {"moves": {}, "pins": {}, "dropped": ["0:I6"]},
}


def job():
    d = os.path.join(SANDBOX, "dist", "index")
    return {"circuit": os.path.join(d, "circuit.json"), "drawing": {}, "glb": os.path.join(d, "parts.glb"),
            "envelope": os.path.join(d, "envelope.json"),
            "placement": json.load(open(os.path.join(SANDBOX, "placement.json"))),
            "conf": json.load(open(os.path.join(d, "search.json")))}


def main(argv):
    scratch = argv[0]
    nm = argv[argv.index("--node-modules") + 1] if "--node-modules" in argv else \
        os.path.join(HERE, "..", "..", "artworks", "sunrise-sunset", "pcb", "gambiarra", "node_modules")
    P = search.Problem(job())
    os.makedirs(FIX, exist_ok=True)
    tsx0 = open(os.path.join(SANDBOX, "index.circuit.tsx")).read()
    for name, st in CASES.items():
        d = os.path.join(scratch, name)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        for f in ("package.json", "tsconfig.json", "tscircuit.config.json", "xiao.tsx"):
            if os.path.exists(os.path.join(SANDBOX, f)):
                shutil.copy(os.path.join(SANDBOX, f), d)
        shutil.copytree(os.path.join(SANDBOX, "parts"), os.path.join(d, "parts"))
        if os.path.isdir(os.path.join(SANDBOX, "models3d")):
            shutil.copytree(os.path.join(SANDBOX, "models3d"), os.path.join(d, "models3d"))
        subprocess.run(["cp", "-c", "-R", os.path.realpath(nm), os.path.join(d, "node_modules")], check=True)
        open(os.path.join(d, "index.circuit.tsx"), "w").write(P.tsx_preview(st, tsx0))
        print(name, "patch:", [p["text"] for p in P.patch(st)], flush=True)
        r = subprocess.run(["./node_modules/.bin/tsci", "build"], cwd=d, capture_output=True, text=True, timeout=600)
        out = os.path.join(d, "dist", "index", "circuit.json")
        if r.returncode != 0 or not os.path.exists(out):
            print(r.stdout[-1500:], r.stderr[-1500:])
            return 1
        shutil.copy(out, os.path.join(FIX, "%s.circuit.json" % name))
        json.dump(st, open(os.path.join(FIX, "%s.state.json" % name), "w"), indent=1)
        print(name, "built ->", os.path.join(FIX, "%s.circuit.json" % name), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
