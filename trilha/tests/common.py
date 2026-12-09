"""Shared paths and helpers for trilha's tests. Imported first by every test module:
it puts studio/trilha on sys.path so `import netmap` finds the code under test."""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import warnings

TESTS = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(TESTS)                       # studio/trilha
FIXTURES = os.path.join(TESTS, "fixtures")
sys.path.insert(0, HERE)

MIXED = os.path.join(FIXTURES, "mixed.circuit.json")
SMD_TEST = os.path.join(HERE, "research", "smd-3d", "smd-test", "dist", "index", "circuit.json")
PCB_V3 = os.path.join(HERE, "..", "instrument", "versions", "2026_the-source", "pcb-v3",
                      "dist", "index")

# the interpreter server.py runs its subprocesses with (numpy + shapely)
_VENV = os.path.expanduser("~/.venvs/trilha/bin/python")
VENV_PY = _VENV if os.path.exists(_VENV) else sys.executable
# the live server runs on the venv python under Oraculo (studio/oraculo/tools.json, since 2026-11-04 07:53):
# envelope in-process. Every scratch server runs on it too. To exercise server.py's subprocess-envelope fallback
# (a python without shapely), run the suite with TRILHA_TEST_SERVER_PY=/opt/homebrew/bin/python3.
SERVER_PY = os.environ.get("TRILHA_TEST_SERVER_PY") or VENV_PY

# a test process (and every scratch server it starts, which inherits this env) needs 2 node workers, not the
# production 8: /place runs 2-3 candidates, a ghost 3 tries. Set before any test module imports server
# (POOL_SIZE is read at import). An explicit TRILHA_POOL in the env wins.
os.environ.setdefault("TRILHA_POOL", "2")


def free_port():
    """a port nobody listens on, for one scratch server (never a fixed one: the forks' copies of this suite
    used 8496-8498 too, and two suites at once collided). Bind 0, read it, close; the server binds it next."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
    finally:
        s.close()


def quiet():
    """setUpModule for every test module. The code under test opens files without
    closing them (the house's one-liner style) and unittest turns ResourceWarning on;
    the runner resets filters when it starts, so this runs per module, not at import."""
    warnings.simplefilter("ignore", ResourceWarning)


def has_numpy(py=VENV_PY):
    return subprocess.run([py, "-c", "import numpy"], capture_output=True).returncode == 0


def board_dir(src_cj, drawing=None, name="board"):
    """A scratch board: <tmp>/<name>/dist/index/circuit.json (+ board.handroute), so
    project_name() finds <name>. Returns (tmp root, circuit.json path). Never Dropbox."""
    root = tempfile.mkdtemp(prefix="trilha-test-")
    d = os.path.join(root, name, "dist", "index")
    os.makedirs(d)
    cj = os.path.join(d, "circuit.json")
    shutil.copyfile(src_cj, cj)
    if drawing is not None:
        json.dump(drawing, open(os.path.join(d, "board.handroute"), "w"))
    return root, cj


def smd_test_clean(dst):
    """smd-test without U3: its QFN corner pads overlap in tscircuit's own footprint
    (a pitch FAIL no move can fix), and declared one layer as every real board is
    (its tsx left tscircuit's default of two, which the converter counts as a problem).
    Written to dst; the moves that make the rest clean are CLEAN_MOVES."""
    cj = json.load(open(SMD_TEST))
    sc = next(e["source_component_id"] for e in cj
              if e.get("type") == "source_component" and e.get("name") == "U3")
    pc = next(e["pcb_component_id"] for e in cj
              if e.get("type") == "pcb_component" and e.get("source_component_id") == sc)
    sp = {e["source_port_id"] for e in cj
          if e.get("type") == "source_port" and e.get("source_component_id") == sc}
    keep = [e for e in cj if e.get("source_component_id") != sc
            and e.get("pcb_component_id") != pc and e.get("source_port_id") not in sp]
    for e in keep:
        if e.get("type") == "pcb_board":
            e["num_layers"] = 1
    json.dump(keep, open(dst, "w"))
    return dst


# U5 (SOT-223, turned 90 in the design) sits on U2 and beside J1's holes; this move
# takes it clear of both. A 3-number move, rotation 0.
CLEAN_MOVES = {"U5": [-3, 3, 0]}
