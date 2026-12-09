"""server.py over HTTP: a test server on a free port (common.free_port) pinned by TRILHA_BOARD to a scratch
copy of research/smd-3d/smd-test (never the iPad's pointer), started on the same
python the live one runs on (the venv, common.SERVER_PY) and stopped at the end. Then the slow parts called
directly: the ghost (needs node), the placer (node).

The live pointer `current-board`, `projects.json` and `recent-boards.json` are hashed
before and after: a test that touches them fails. Nothing here POSTs /open or
/raio/load, and /api/note is only sent an empty note (refused, nothing written)."""

import glob
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.request

import common
import netmap

setUpModule = common.quiet

PORT = common.free_port()
BASE = "http://127.0.0.1:%d" % PORT
LIVE = [os.path.join(common.HERE, f) for f in ("current-board", "projects.json", "recent-boards.json")]


def live_hashes():
    return {f: hashlib.sha1(open(f, "rb").read()).hexdigest() if os.path.exists(f) else None
            for f in LIVE}


def call(path, body=None, method=None, timeout=60):
    """-> (status, parsed JSON or raw bytes)."""
    data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
    req = urllib.request.Request(BASE + path, data=data, method=method or ("POST" if data is not None else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    try:
        return code, json.loads(raw)
    except ValueError:
        return code, raw


GHOST_TRACE = [[-18, -14], [-15, -14]]           # touches nothing on smd-test


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.live = live_hashes()
        cls.root, cls.cj = common.board_dir(common.SMD_TEST, name="smd-test")
        cls.dir = os.path.dirname(cls.cj)
        # a fresh ghost for the design placement, so /autoroute has lines to take
        json.dump({"source_mtime": os.path.getmtime(cls.cj), "moves_hash": netmap.moves_hash({}),
                   "routed": 1, "pairs": 1, "width": 0.3, "jumpers": [],
                   "traces": [{"source_trace_id": "x", "pts": GHOST_TRACE}]},
                  open(os.path.join(cls.dir, "ghost.json"), "w"))
        cls.proc = subprocess.Popen([common.SERVER_PY, os.path.join(common.HERE, "server.py"),
                                     "--port", str(PORT)],
                                    env=dict(os.environ, TRILHA_BOARD=cls.cj),
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(100):
            try:
                if call("/current", timeout=2)[1].get("path") == cls.cj:
                    return
            except (urllib.error.URLError, OSError, AttributeError):
                pass
            if cls.proc.poll() is not None:
                break
            time.sleep(0.1)
        cls.tearDownClass()
        raise RuntimeError("test server did not come up on %d" % PORT)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        try:
            cls.proc.wait(10)
        except subprocess.TimeoutExpired:
            cls.proc.kill()
        cls.proc.stderr.close()
        shutil.rmtree(cls.root, ignore_errors=True)

    def drawing(self):
        return json.load(open(os.path.join(self.dir, "board.handroute")))

    def test_01_board(self):
        code, b = call("/board")
        self.assertEqual(code, 200)
        self.assertEqual((b["project"], len(b["comps"]), len(b["pads"]), b["pour_net"]),
                         ("smd-test", 10, 57, None))
        self.assertEqual((b["ghost"]["state"], len(b["auto"])), ("fresh", 1))
        faces = {c["name"]: c["face"] for c in b["comps"]}
        self.assertEqual((faces["J1"], faces["U1"]), ("bare", "copper"))

    def test_02_checks(self):
        code, c = call("/checks")
        self.assertEqual(code, 200)
        self.assertTrue(c["ok"])
        self.assertEqual({x["comp"] for x in c["smd"] if x["level"] == "FAIL"}, {"U2", "U3", "U5"})

    def test_03_preview_is_gone(self):
        code, _ = call("/preview?mode=clear", timeout=120)      # LightBurn retired (2026-11-05): no converter preview
        self.assertEqual(code, 404)

    def test_04_autoroute(self):
        code, r = call("/autoroute", b"")
        self.assertEqual(code, 200)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["strokes"], 1)
        st = self.drawing()["strokes"]
        self.assertEqual([(s["pts"], s["w"], s.get("auto")) for s in st], [(GHOST_TRACE, 0.3, True)])

    def test_05_autoroute_clear_keeps_hand(self):
        d = self.drawing()
        hand = {"pts": [[15, 12], [18, 12]], "w": 0.5}
        code, _ = call("/save", dict(d, strokes=d["strokes"] + [hand]))
        self.assertEqual(code, 200)
        code, r = call("/autoroute?clear=1", b"")
        self.assertTrue(r["ok"], r)
        self.assertEqual(self.drawing()["strokes"], [hand])
        # the forced snapshot is the drawing BEFORE the clear: it still has the auto stroke
        snap = sorted(glob.glob(os.path.join(self.dir, "handroute-history", "*.handroute")))[-1]
        self.assertTrue(any(s.get("auto") for s in json.load(open(snap))["strokes"]))

    def test_06_save_keeps_plane_and_faces(self):
        d = self.drawing()
        d.update(plane="GND", faces={"J1": "copper"})
        json.dump(d, open(os.path.join(self.dir, "board.handroute"), "w"))
        moves = {"R1": [1, 2], "U5": common.CLEAN_MOVES["U5"]}       # 2- and 3-number moves
        code, r = call("/save", {"strokes": d["strokes"], "moves": moves})
        self.assertEqual((code, r["ok"], r["moves"]), (200, True, 2))
        saved = self.drawing()
        self.assertEqual((saved["plane"], saved["faces"], saved["moves"]),
                         ("GND", {"J1": "copper"}, moves))
        code, b = call("/board")
        self.assertEqual({c["name"]: c["face"] for c in b["comps"]}["J1"], "copper")

    def test_07_save_refuses_bad_payload(self):
        for bad in ({"moves": {}}, {"strokes": [], "moves": {"R1": [1, 2, 3, 4]}},
                    {"strokes": [], "moves": {"R1": ["1", 2]}}):
            self.assertEqual(call("/save", bad)[0], 400, bad)
        self.assertEqual(call("/save", b"not json")[0], 400)

    def test_08_checks_follow_moves(self):
        code, c = call("/checks")
        self.assertEqual({x["comp"] for x in c["smd"] if x["level"] == "FAIL"}, {"U3"})

    def test_08b_verify_is_read_only(self):
        """POST /verify (2026-11-05): the full check of the drawing in the body, or of the saved one, and it writes nothing"""
        files = glob.glob(os.path.join(self.dir, "*.handroute")) + glob.glob(os.path.join(self.dir, "handroute-history", "*"))
        before = {f: hashlib.sha1(open(f, "rb").read()).hexdigest() for f in files}
        code, r = call("/verify?env=0", {"strokes": [], "moves": {}})
        self.assertEqual(code, 200)
        self.assertTrue(r["request_ok"], r)
        self.assertIn("counts", r)
        self.assertIn("nets", r)
        self.assertTrue(all(not n["started"] for n in r["nets"]))      # nothing drawn: no net begun, so the page stays quiet
        code, r2 = call("/verify?env=0", b"")                          # empty body = the drawing as saved
        self.assertTrue(r2["request_ok"], r2)
        after = {f: hashlib.sha1(open(f, "rb").read()).hexdigest() for f in files}
        self.assertEqual(before, after)

    def test_09_ghost_stale_then_back(self):
        code, b = call("/board")
        self.assertEqual((b["ghost"]["state"], b["auto"]), ("stale", []))
        d = self.drawing()
        call("/save", dict(d, moves={}))
        code, b = call("/board")
        self.assertEqual((b["ghost"]["state"], len(b["auto"])), ("fresh", 1))

    def test_10_projects(self):
        code, p = call("/api/projects", timeout=180)
        self.assertEqual(code, 200)
        self.assertIsInstance(p, list)
        for row in p:
            self.assertTrue({"name", "where", "path", "exists"} <= set(row), row)
            if row["exists"]:
                self.assertNotIn("error", row, row)
                self.assertGreaterEqual(row["nets"], row["drawn"])

    def test_11_components(self):
        code, c = call("/api/components", timeout=60)
        self.assertEqual(code, 200)
        for row in c:
            self.assertTrue({"lcsc", "name", "pads", "holes", "model", "used"} <= set(row), row)

    def test_12_rascunho_paths(self):
        rroot = os.path.join(common.HERE, "..", "rascunho")
        if not os.path.exists(os.path.join(rroot, "sheet.js")):
            self.skipTest("studio/rascunho not here")
        self.assertEqual(call("/rascunho/sheet.js")[0], 200)
        self.assertEqual(call("/rascunho/app.js")[0], 403)
        # the allow-list is judged on the resolved path, not on the text of the request
        self.assertEqual(call("/rascunho/graphite/engine/../../app.js")[0], 403)
        self.assertEqual(call("/rascunho/../trilha/server.py")[0], 403)

    def test_13_note_empty_refused(self):
        self.assertEqual(call("/api/note", {"text": "  "})[0], 400)

    def test_99_live_files_untouched(self):
        self.assertEqual(live_hashes(), self.live)


def _node():
    import server
    n = server.find_node()
    ok = n and os.path.isdir(os.path.join(common.HERE, "node_modules", "@tscircuit", "krt-wasm"))
    return server if ok else None


def _scratch_dirs(prefix):
    return set(glob.glob(os.path.join(tempfile.gettempdir(), prefix + "*")))


def _new_scratch(prefixes, before, wait=15.0):
    """Scratch dirs that appeared since `before` AND stay. Other test modules run in parallel in the same tmp (and the
    live server may run a ghost), so a dir that is in flight vanishes within seconds; one that is left behind stays."""
    t0 = time.time()
    while True:
        now = set().union(*[_scratch_dirs(p) for p in prefixes]) - before
        if not now or time.time() - t0 > wait:
            return now
        time.sleep(0.5)


class Direct(unittest.TestCase):
    """make_ghost and run_place on a scratch board (node). Called in
    this process: what they write lands beside the scratch circuit.json."""

    def setUp(self):
        self.live = live_hashes()
        self.root, self.cj = common.board_dir(common.SMD_TEST, {"strokes": [
            {"pts": [[15, 12], [18, 12]], "w": 0.5}]}, name="smd-test")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        self.assertEqual(live_hashes(), self.live)

    def test_ghost(self):
        server = _node()
        if not server:
            self.skipTest("no node or no `npm i` in studio/trilha")
        import fastghost
        engines = ["krt"] + (["fastroute"] if os.access(fastghost.FASTROUTE, os.X_OK) else [])
        for eng in engines:      # KRT (the node pool) and the default engine, fastroute (merged 2026-11-04)
            before = _scratch_dirs("trilha-ghost-") | _scratch_dirs("trilha-fastghost-")
            ok, note = server.make_ghost(server.Board(self.cj), tries=1, engine=eng)
            self.assertTrue(ok, note)
            g = json.load(open(os.path.join(os.path.dirname(self.cj), "ghost.json")))
            self.assertEqual((g["moves_hash"], g["source_mtime"]),
                             (netmap.moves_hash({}), os.path.getmtime(self.cj)))
            self.assertEqual(g.get("engine", "krt"), eng)
            self.assertEqual(netmap.extract(self.cj)["ghost"]["state"], "fresh")
            self.assertEqual(netmap.extract(self.cj)["ghost"]["engine"], eng)
            self.assertEqual(_new_scratch(("trilha-ghost-", "trilha-fastghost-"), before), set())
        ok, note = server.make_ghost(server.Board(self.cj), engine="nope")
        self.assertFalse(ok)

    def test_place(self):
        server = _node()
        if not server:
            self.skipTest("no node or no `npm i` in studio/trilha")
        before = _scratch_dirs("trilha-place-")
        b = server.Board(self.cj)
        ok, note, res = server.run_place(b, iters=2000, restarts=1, candidates=2)
        self.assertTrue(ok, note)
        d = json.load(open(b.out_path))
        self.assertEqual(d["moves"], res["moves"])
        self.assertEqual(d["strokes"], [{"pts": [[15, 12], [18, 12]], "w": 0.5}])   # kept
        for v in d["moves"].values():
            self.assertIn(len(v), (2, 3))
        netmap.extract(self.cj, moves=d["moves"])          # every move names a real part
        hist = glob.glob(os.path.join(os.path.dirname(self.cj), "handroute-history", "*"))
        self.assertTrue(hist)
        self.assertNotIn("moves", json.load(open(hist[0])))   # the snapshot is the drawing before
        self.assertEqual(_new_scratch(("trilha-place-",), before), set())


if __name__ == "__main__":
    unittest.main()
