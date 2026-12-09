"""trilha-fast (2026-11-04): what the fork changed, on scratch copies of its two sandbox boards (skipped when
they are not here). GND is routed in every test: no plane, ever.

- windowed routing (5 mm, 20 mm, then the full board, on the board's grid) against the plain full-board route,
  one try: never fewer pairs routed. On both boards today the traces are identical (FORK.md has the numbers
  for three tries, where gambiarra loses one pair in one try).
- /place's winning candidate ghost, reused as the board's ghost, is the very ghost make_ghost(tries=3) makes for the saved moves (made/secs aside).
- the worker pool: a ghost through a worker equals the one-shot CLI's."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

import common

setUpModule = common.quiet
import netmap  # noqa: E402

SANDBOX = os.path.join(common.HERE, "sandbox")
GAMB = os.path.join(SANDBOX, "ss-gambiarra")
REV3 = os.path.join(SANDBOX, "ss-rev3")


def _have_node():
    import server
    return server.find_node() and os.path.isdir(os.path.join(common.HERE, "node_modules", "@tscircuit", "krt-wasm"))


def _copy(src, placement="placement.json"):
    root = tempfile.mkdtemp(prefix="trilha-test-")
    d = os.path.join(root, os.path.basename(src), "dist", "index")
    os.makedirs(d)
    for f in ("circuit.json", "board.handroute"):
        shutil.copy(os.path.join(src, "dist", "index", f), d)
    for f in ("envelope.json", "parts.glb"):      # trilha-stage2: the board's envelope travels with it
        if os.path.exists(os.path.join(src, "dist", "index", f)):
            shutil.copy(os.path.join(src, "dist", "index", f), d)
    conf = json.load(open(os.path.join(src, placement)))
    conf.pop("plane", None)
    json.dump(conf, open(os.path.join(d, "placement.json"), "w"))
    dr = json.load(open(os.path.join(d, "board.handroute")))
    dr.pop("plane", None)
    json.dump(dr, open(os.path.join(d, "board.handroute"), "w"))
    return root, os.path.join(d, "circuit.json")


def _strip(g):
    return {k: v for k, v in g.items() if k not in ("made", "secs")}


@unittest.skipUnless(os.path.exists(GAMB) and os.path.exists(REV3), "the sandbox boards are not here")
class Windowed(unittest.TestCase):
    def _ghost(self, cj, kos, win):
        import server
        out = cj + ".%s.ghost.json" % ("w" if win else "full")
        tmpd = os.path.dirname(cj)
        opts = {"cjPath": cj, "keepouts": kos, "sourceMtime": 1, "movesHash": "x", "win": win, "winMinPairs": 0, "tries": 1, "out": out}
        r = server.node_job("ghost", opts, 600)
        self.assertTrue(r["ok"], r.get("error"))
        return json.load(open(out))

    def test_windowed_never_fewer_one_try(self):
        if not _have_node():
            self.skipTest("no node")
        for src in (GAMB, REV3):
            root, cj = _copy(src)
            try:
                d = json.load(open(os.path.join(os.path.dirname(cj), "board.handroute")))
                c = json.load(open(cj))
                netmap.apply_moves(c, d.get("moves") or {})
                drawn = cj + ".drawn.json"
                json.dump(c, open(drawn, "w"))
                kos = netmap.extract(cj, moves=d.get("moves") or {})["keepouts"]
                full, win = self._ghost(drawn, kos, []), self._ghost(drawn, kos, [5, 20])
                self.assertGreaterEqual(win["routed"], full["routed"], src)
                self.assertEqual(win["routed"] + len(win["jumpers"]), win["pairs"])
                self.assertEqual(win["traces"], full["traces"], "one try: the same traces (true on both boards 2026-11-04)")
            finally:
                shutil.rmtree(root, ignore_errors=True)


@unittest.skipUnless(os.path.exists(GAMB), "the sandbox gambiarra is not here")
class PlaceReusesGhost(unittest.TestCase):
    def test_winner_ghost_is_make_ghost(self):
        if not _have_node():
            self.skipTest("no node")
        import server
        root, cj = _copy(GAMB, "placement-anchors.json")
        try:
            b = server.Board(cj)
            ok, note, res = server.place_endpoint(b, iters=3000, cands=2, engine="krt")   # 2 cands prove it as well as 3 (CLEANUP S4); tries stay 3: place_endpoint ghosts with 3
            self.assertTrue(ok, note)
            self.assertTrue(res.get("ghost_reused"), note)
            gdir = os.path.dirname(cj)
            reused = json.load(open(os.path.join(gdir, "ghost.json")))
            self.assertEqual(reused["moves_hash"], netmap.moves_hash(json.load(open(b.out_path))["moves"]))
            self.assertEqual(netmap.extract(cj, moves=json.load(open(b.out_path))["moves"])["ghost"]["state"], "fresh")
            ok, note = server.make_ghost(server.Board(cj), tries=3, engine="krt")
            self.assertTrue(ok, note)
            again = json.load(open(os.path.join(gdir, "ghost.json")))
            self.assertEqual(_strip(reused), _strip(again))
            self.assertEqual(res["jumpers"], len(again["jumpers"]))
        finally:
            shutil.rmtree(root, ignore_errors=True)


@unittest.skipUnless(os.path.exists(GAMB), "the sandbox gambiarra is not here")
class PoolEqualsCli(unittest.TestCase):
    def test_worker_ghost_equals_cli(self):
        if not _have_node():
            self.skipTest("no node")
        import server
        root, cj = _copy(GAMB)
        try:
            a, b = cj + ".a.json", cj + ".b.json"
            r = server.node_job("ghost", {"cjPath": cj, "tries": 2, "out": a, "sourceMtime": 1, "movesHash": "x", "win": [5, 20]}, 600)
            self.assertTrue(r["ok"], r.get("error"))
            subprocess.run([server.find_node(), os.path.join(common.HERE, "ghost.mjs"), cj, "--tries", "2", "--out", b,
                            "--source-mtime", "1", "--moves-hash", "x"], check=True, capture_output=True)
            self.assertEqual(_strip(json.load(open(a))), _strip(json.load(open(b))))
        finally:
            shutil.rmtree(root, ignore_errors=True)


@unittest.skipUnless(os.path.exists(GAMB), "the sandbox gambiarra is not here")
class HttpPlace(unittest.TestCase):
    """the path the iPad's place button hits: a scratch server on a free port (TRILHA_BOARD) on the production venv
    python (common.SERVER_PY, envelope in-process); TRILHA_TEST_SERVER_PY=/opt/homebrew/bin/python3 runs the subprocess fallback, POST /place,
    and ?placement=placement-anchors.json found under its own name in the project folder"""
    PORT = common.free_port()

    def call(self, path):
        import urllib.request
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.PORT, path), data=b"", method="POST")
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read())

    def test_place_over_http(self):
        if not _have_node():
            self.skipTest("no node")
        import time
        import urllib.request
        root, cj = _copy(GAMB)
        proj = os.path.join(root, "ss-gambiarra")
        shutil.copy(os.path.join(GAMB, "placement-anchors.json"), proj)
        proc = subprocess.Popen([common.SERVER_PY, os.path.join(common.HERE, "server.py"), "--port", str(self.PORT)],
                                env=dict(os.environ, TRILHA_BOARD=cj), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:%d/current" % self.PORT, timeout=2) as r:
                        if json.loads(r.read()).get("path") == cj:
                            break
                except OSError:
                    pass
                time.sleep(0.1)
            r = self.call("/place?candidates=2&iters=2000&placement=placement-anchors.json&engine=krt")
            self.assertTrue(r["ok"], r.get("note"))
            self.assertTrue(r["report"]["ghost_reused"])
            mv = json.load(open(os.path.join(os.path.dirname(cj), "board.handroute")))["moves"]
            for fixed in ("SW_L", "SW_R", "U_PD"):
                self.assertNotIn(fixed, mv)
            self.assertTrue({"U1", "U_CAN", "C_BULK", "D_5V_R"} & set(mv), mv)
            self.assertEqual(netmap.extract(cj, moves=mv)["ghost"]["state"], "fresh")
            # placement.json: since trilha-stage2 (2026-11-04) its fixed list is the anchors too (SW_L, SW_R,
            # U_PD); it used to fix every part but the hubs, which the old test asserted
            r = self.call("/place?candidates=2&iters=2000&engine=krt")
            self.assertTrue(r["ok"], r.get("note"))
            self.assertTrue(r["report"]["ghost_reused"])
            self.assertEqual(r["report"]["problems"], [])
            mv = json.load(open(os.path.join(os.path.dirname(cj), "board.handroute")))["moves"]
            self.assertFalse({"SW_L", "SW_R", "U_PD"} & set(mv), mv)
            r = self.call("/place?candidates=1&iters=100&placement=../../etc.json")
            self.assertFalse(r["ok"])
            # the default engine (fastroute): since trilha-stage2 the candidates are judged BY fastroute and the
            # winner's fastroute ghost is the board's ghost (it was: judged by KRT, then re-routed by fastroute)
            import fastghost
            if os.access(fastghost.FASTROUTE, os.X_OK):
                r = self.call("/place?candidates=2&iters=2000")
                self.assertTrue(r["ok"], r.get("note"))
                self.assertTrue(r["report"].get("ghost_reused"))
                self.assertEqual(r["report"]["engine"], "fastroute")
                mv = json.load(open(os.path.join(os.path.dirname(cj), "board.handroute")))["moves"]
                g = json.load(open(os.path.join(os.path.dirname(cj), "ghost.json")))
                self.assertEqual(g.get("engine"), "fastroute")
                self.assertEqual(netmap.extract(cj, moves=mv)["ghost"]["state"], "fresh")
            r = self.call("/place?candidates=1&iters=100&engine=nope")
            self.assertFalse(r["ok"])
        finally:
            proc.terminate()
            proc.wait(10)
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
