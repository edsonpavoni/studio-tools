"""trilha-fast bench (2026-11-04): time /ghost and /place on a SCRATCH copy of a sandbox board,
with either implementation (the fork, or a copy of the original code), and print one JSON line.

  python bench/bench.py --impl <dir holding server.py> --board gamb|rev3 --what ghost|place
                        [--tries 3] [--cands 4] [--iters 150000] [--placement placement.json]

Nothing is written in sandbox/: the board's circuit.json, board.handroute and the placement file are
copied to a temp dir first. GND is routed (the sandbox copies carry no plane; --plane is never passed).
The /place timing is the whole endpoint: run_place + the ghost the page then shows."""
import argparse, importlib.util, json, os, shutil, sys, tempfile, time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARDS = {"gamb": "sandbox/ss-gambiarra", "rev3": "sandbox/ss-rev3"}

ap = argparse.ArgumentParser()
ap.add_argument("--impl", default=HERE)
ap.add_argument("--board", required=True, choices=BOARDS)
ap.add_argument("--what", required=True, choices=("ghost", "place"))
ap.add_argument("--tries", type=int, default=3)
ap.add_argument("--cands", type=int, default=4)
ap.add_argument("--iters", type=int, default=150000)
ap.add_argument("--placement", default="placement.json")
ap.add_argument("--tag", default="")
ap.add_argument("--repeat", type=int, default=1, help="run N times in this process: run 2+ finds the worker pool warm, as the server has it")
a = ap.parse_args()

sys.path.insert(0, a.impl)
spec = importlib.util.spec_from_file_location("server_under_test", os.path.join(a.impl, "server.py"))
srv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(srv)
def run(rep):
    src = os.path.join(HERE, BOARDS[a.board])
    tmp = tempfile.mkdtemp(prefix="trilha-bench-")
    idx = os.path.join(tmp, a.board, "dist", "index")
    os.makedirs(idx)
    for f in ("circuit.json", "board.handroute"):
        shutil.copy(os.path.join(src, "dist", "index", f), idx)
    shutil.copy(os.path.join(src, a.placement), os.path.join(idx, "placement.json"))
    d = json.load(open(os.path.join(idx, "board.handroute")))
    assert not d.get("plane"), "a plane in the drawing: GND must be routed"
    assert not json.load(open(os.path.join(idx, "placement.json"))).get("plane"), "a plane in placement"

    cj = os.path.join(idx, "circuit.json")
    b = srv.Board(cj)
    t0 = time.time()
    out = {"rep": rep, "impl": a.impl, "board": a.board, "what": a.what, "tag": a.tag, "placement": a.placement}
    if a.what == "ghost":
        ok, note = srv.make_ghost(b, tries=a.tries)
        out.update(tries=a.tries)
    else:
        out.update(cands=a.cands, iters=a.iters)
        if hasattr(srv, "place_endpoint"):
            ok, note, res = srv.place_endpoint(b, iters=a.iters, swaps=False, cands=a.cands)
        else:   # the original /place handler, line for line
            ok, note, res = srv.run_place(b, iters=a.iters, swaps=False, candidates=a.cands,
                                          restarts=1 if a.cands > 1 else 3)
            if ok:
                nb = srv.Board(cj)
                gok, gnote = srv.make_ghost(nb, tries=3)
                note += " · " + gnote
        out["placer"] = res and {k: res.get(k) for k in ("before", "after", "jumpers")}
    out["secs"] = round(time.time() - t0, 2)
    out["ok"], out["note"] = ok, note
    g = json.load(open(os.path.join(idx, "ghost.json")))
    out.update(pairs=g["pairs"], routed=g["routed"], jumpers=len(g["jumpers"]), ghost_secs=g.get("secs"))
    if a.what == "place":
        out["moves"] = json.load(open(os.path.join(idx, "board.handroute"))).get("moves")
    print(json.dumps(out))
    shutil.rmtree(tmp, ignore_errors=True)


for rep in range(1, a.repeat + 1):
    run(rep)
