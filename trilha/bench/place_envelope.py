"""bench/place_envelope.py · /place on scratch copies of the sandbox boards, judged by the envelope (2026-11-04).

    ~/.venvs/trilha/bin/python bench/place_envelope.py [--port 8491] [--boards ss-gambiarra,ss-rev3] [--query "..."]

For each sandbox board: copy the whole project folder to a temp dir, start this folder's server.py on --port
pinned to the copy (TRILHA_BOARD, so no pointer is read or written), POST /place, then read back the saved
moves and ghost.json and run envelope.py's layout_problems on the saved moves. Prints one JSON line per board.
Never touches the sandbox itself or any real board."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def problems(cj, moves, fixed):
    import envelope as E
    d = os.path.dirname(cj)
    env = os.path.join(d, "envelope.json")
    b = E.load_board(cj, glb=os.path.join(d, "parts.glb"), envelope=env if os.path.exists(env) else None,
                     faces=os.path.join(d, "board.handroute"))
    poses = {}
    for n, m in (moves or {}).items():
        x, y, r = b[n].design
        poses[n] = (x + m[0], y + m[1], (r + (m[2] if len(m) > 2 else 0)) % 360)
    return [p.to_json() for p in b.problems(poses, fixed=fixed)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8491)
    ap.add_argument("--boards", default="ss-gambiarra,ss-rev3")
    ap.add_argument("--query", default="", help="extra /place query, e.g. engine=krt")
    ap.add_argument("--py", default=os.path.expanduser("~/.venvs/trilha/bin/python"))
    a = ap.parse_args()
    for name in a.boards.split(","):
        root = tempfile.mkdtemp(prefix="trilha-bench-")
        proj = os.path.join(root, name)
        shutil.copytree(os.path.join(HERE, "sandbox", name), proj, ignore=shutil.ignore_patterns("handroute-history", "*.bak"))
        cj = os.path.join(proj, "dist", "index", "circuit.json")
        conf = json.load(open(os.path.join(proj, "placement.json")))
        proc = subprocess.Popen([a.py, os.path.join(HERE, "server.py"), "--port", str(a.port)], cwd=HERE,
                                env=dict(os.environ, TRILHA_BOARD=cj, OFFLINE="1"),
                                stdout=open(os.path.join(root, "server.log"), "w"), stderr=subprocess.STDOUT)
        try:
            for _ in range(200):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:%d/current" % a.port, timeout=2) as r:
                        if json.loads(r.read()).get("path") == cj:
                            break
                except OSError:
                    pass
                time.sleep(0.1)
            t0 = time.time()
            req = urllib.request.Request("http://127.0.0.1:%d/place?%s" % (a.port, a.query), data=b"", method="POST")
            with urllib.request.urlopen(req, timeout=1800) as r:
                res = json.loads(r.read())
            secs = time.time() - t0
            d = json.load(open(os.path.join(os.path.dirname(cj), "board.handroute")))
            g = json.load(open(os.path.join(os.path.dirname(cj), "ghost.json")))
            rep = res.get("report") or {}
            out = {"board": name, "query": a.query, "ok": res.get("ok"), "secs": round(secs, 1),
                   "note": res.get("note"), "saved_moves": len(d.get("moves") or {}),
                   "ghost_engine": g.get("engine", "krt"), "routed": g.get("routed"), "pairs": g.get("pairs"),
                   "jumpers": len(g.get("jumpers") or []), "ghost_fresh_for_moves": g.get("moves_hash") is not None,
                   "candidates": rep.get("candidates"), "place_problems": rep.get("problems"),
                   "envelope_problems_of_saved": problems(cj, d.get("moves"), conf.get("fixed") or [])}
            print(json.dumps(out))
            sys.stdout.flush()
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
