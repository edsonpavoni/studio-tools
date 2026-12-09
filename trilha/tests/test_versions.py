"""versions.py over HTTP (fork trilha-versions, 2026-11-05).

A version is ONE FILE, versions/<id>.trilha (a zip); tests read its members with zipfile.
Each test gets a SCRATCH COPY of sandbox/ss-gambiarra under the system temp dir (its old versions/ folder left
out, so first use is tested too) and its own server.py on a free port, pinned by TRILHA_BOARD to the copy's
dist/index/circuit.json. Never 8491 (the fork's dev server), never the live pointer: `current-board` is hashed
before and after the module.

    ~/.venvs/trilha/bin/python -m unittest tests.test_versions      (from studio/trilha-versions)
"""

import hashlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import warnings
import zipfile

TESTS = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(TESTS)                                   # studio/trilha-versions
sys.path.insert(0, HERE)
SRC = os.path.join(HERE, "sandbox", "ss-gambiarra")
_VENV = os.path.expanduser("~/.venvs/trilha/bin/python")
SERVER_PY = os.environ.get("TRILHA_TEST_SERVER_PY") or (_VENV if os.path.exists(_VENV) else sys.executable)
POINTER = os.path.join(HERE, "current-board")
os.environ.setdefault("TRILHA_POOL", "2")


def setUpModule():
    warnings.simplefilter("ignore", ResourceWarning)


def free_port():
    while True:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", 0))
            p = s.getsockname()[1]
        finally:
            s.close()
        if p != 8491:
            return p


def sha(path):
    return hashlib.sha1(open(path, "rb").read()).hexdigest() if os.path.exists(path) else None


def rjson(path):
    with open(path) as f:
        return json.load(f)


def wjson(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f)


class Server:
    def __init__(self, cj):
        self.cj, self.port = cj, free_port()
        self.base = "http://127.0.0.1:%d" % self.port
        self.proc = None

    def start(self):
        self.proc = subprocess.Popen([SERVER_PY, os.path.join(HERE, "server.py"), "--port", str(self.port)],
                                     env=dict(os.environ, TRILHA_BOARD=self.cj),
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(150):
            try:
                if self.call("/current", timeout=2)[1].get("path") == self.cj:
                    return
            except (urllib.error.URLError, OSError, AttributeError):
                pass
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        err = self.stop()
        raise RuntimeError("test server did not come up on %d: %s" % (self.port, err[-800:]))

    def stop(self):
        if not self.proc:
            return ""
        self.proc.terminate()
        try:
            _, err = self.proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            _, err = self.proc.communicate()
        self.proc = None
        return (err or b"").decode(errors="replace")

    def call(self, path, body=None, method=None, timeout=60):
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
        req = urllib.request.Request(self.base + path, data=data,
                                     method=method or ("POST" if data is not None else "GET"))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                code, raw = r.status, r.read()
        except urllib.error.HTTPError as e:
            code, raw = e.code, e.read()
        try:
            return code, json.loads(raw)
        except ValueError:
            return code, raw

    def post(self, act, **q):
        return self.call("/versions/%s?%s" % (act, urllib.parse.urlencode(q)), body=b"")


def drawing(tag, n=1):
    """a small valid drawing whose first stroke's net names it (tag), so files can be told apart."""
    return {"strokes": [{"net": tag, "w": 0.5, "pts": [[i, 0], [i, 5 + i]]} for i in range(n)], "moves": {}}


class Versions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pointer = sha(POINTER)

    @classmethod
    def tearDownClass(cls):
        assert sha(POINTER) == cls.pointer, "the fork's current-board pointer was touched"

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="trilha-versions-test-")
        dst = os.path.join(self.tmp, "ss-gambiarra")
        shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns(
            "versions", "handroute-history", "*.bak", "*.stl", "models3d", "parts.glb*", "node_modules"))
        self.dir = os.path.join(dst, "dist", "index")
        self.cj = os.path.join(self.dir, "circuit.json")
        self.hr = os.path.join(self.dir, "board.handroute")
        self.vroot = os.path.join(dst, "versions")   # the project folder, above dist/
        # a ghost made from this very circuit.json (fresh), so a restore can be judged on keeping it fresh
        g = os.path.join(self.dir, "ghost.json")
        if os.path.exists(g):
            gj = rjson(g)
            gj["source_mtime"] = os.path.getmtime(self.cj)
            wjson(g, gj)
        self.srv = Server(self.cj)
        self.srv.start()

    def tearDown(self):
        self.srv.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # helpers
    def listing(self):
        code, r = self.srv.call("/versions")
        self.assertEqual(code, 200, r)
        return r

    def ok(self, act, **q):
        code, r = self.srv.post(act, **q)
        self.assertEqual(code, 200, r)
        return r

    def save(self, d, expect=200):
        code, r = self.srv.call("/save", body=d)
        self.assertEqual(code, expect, r)
        return r

    def vzip(self, i):
        """a version is ONE file: versions/<id>.trilha"""
        return os.path.join(self.vroot, i + ".trilha")

    def vbytes(self, i, f="board.handroute"):
        """a member of a version's .trilha, or None when the version lacks it"""
        with zipfile.ZipFile(self.vzip(i)) as z:
            return z.read(f) if f in z.namelist() else None

    def vjson(self, i, f="board.handroute"):
        return json.loads(self.vbytes(i, f))

    def vsha(self, i, f="board.handroute"):
        b = self.vbytes(i, f)
        return hashlib.sha1(b).hexdigest() if b is not None else None

    def vmeta(self, i):
        return self.vjson(i, "meta.json")

    def opened(self, i, f="circuit.json"):
        """the unpacked copy the server reads while a version is viewed"""
        return os.path.join(self.vroot, ".open", i, f)

    def vparts(self, i):
        return sum(1 for e in self.vjson(i, "circuit.json") if e.get("type") == "source_component")

    def state(self):
        """everything a refused request must leave alone"""
        return (sha(os.path.join(self.vroot, "index.json")), sorted(os.listdir(self.vroot)),
                {n: sha(os.path.join(self.vroot, n)) for n in os.listdir(self.vroot) if n.endswith(".trilha")},
                sha(self.cj), sha(self.hr))

    def parts(self, path):
        return sum(1 for e in rjson(path) if e.get("type") == "source_component")

    # ------------------------------------------------------------------ tests

    def test_first_use_makes_v1(self):
        self.assertFalse(os.path.exists(self.vroot))
        r = self.listing()
        self.assertEqual(r["current"], "v1.00")
        self.assertEqual([v["id"] for v in r["versions"]], ["v1.00"])
        self.assertFalse(r["readonly"])
        self.assertEqual(self.vsha("v1.00", "circuit.json"), sha(self.cj))
        self.assertEqual(self.vsha("v1.00"), sha(self.hr))
        self.assertEqual(rjson(os.path.join(self.vroot, "index.json"))["current"], "v1.00")

    def test_numbering_and_minor_cap(self):
        ids = [self.ok("new", kind="minor", title="a")["current"] for _ in range(2)]
        self.assertEqual(ids, ["v1.10", "v1.20"])
        self.assertEqual(self.ok("new", kind="major", title="idea two")["current"], "v2.00")
        r = self.listing()
        self.assertEqual([v["id"] for v in r["versions"]], ["v1.00", "v1.10", "v1.20", "v2.00"])
        self.assertEqual(next(v for v in r["versions"] if v["id"] == "v2.00")["approach"], "idea two")
        # minors of v2 run to v2.90, the tenth is refused and changes nothing
        for k in range(1, 10):
            self.assertEqual(self.ok("new", kind="minor", title="m")["current"], "v2.%d0" % k)
        before = rjson(os.path.join(self.vroot, "index.json"))
        code, r = self.srv.post("new", kind="minor", title="too many")
        self.assertEqual(code, 400, r)
        self.assertIn("full", r["err"])
        self.assertEqual(rjson(os.path.join(self.vroot, "index.json")), before)
        self.assertFalse(os.path.exists(self.vzip("v2.100")))
        self.assertEqual(self.listing()["current"], "v2.90")

    def test_new_forks_from_viewed(self):
        self.save(drawing("A"))
        self.ok("new", kind="minor", title="b")                 # v1.10, current
        self.save(drawing("B", 2))
        self.ok("view", id="v1.00")
        r = self.ok("new", kind="major", title="from A")        # forks from v1.00 (viewed), not v1.10
        self.assertEqual(r["current"], "v2.00")
        self.assertFalse(r["readonly"])
        self.assertEqual(next(v for v in r["versions"] if v["id"] == "v2.00")["from"], "v1.00")
        self.assertEqual(rjson(self.hr)["strokes"][0]["net"], "A")
        self.assertEqual(self.vjson("v2.00")["strokes"][0]["net"], "A")
        # v1.10 was snapshotted before the switch and keeps its own drawing
        self.assertEqual(len(self.vjson("v1.10")["strokes"]), 2)
        # a minor while viewing v1.10 lands in v1's numbers (v1.20), forked from v1.10
        self.ok("view", id="v1.10")
        r = self.ok("new", kind="minor", title="c")
        self.assertEqual(r["current"], "v1.20")
        self.assertEqual(rjson(self.hr)["strokes"][0]["net"], "B")

    def test_view_is_read_only(self):
        self.save(drawing("A"))
        self.ok("new", kind="minor", title="b")
        self.save(drawing("B"))
        hr_before, cj_before = sha(self.hr), sha(self.cj)
        r = self.ok("view", id="v1.00")
        self.assertEqual(r["viewing"], "v1.00")
        self.assertTrue(r["readonly"])
        code, b = self.srv.call("/board")
        self.assertEqual(code, 200)
        self.assertEqual(b["path"], self.opened("v1.00"))
        for p in ("/save", "/autoroute", "/place", "/search/start", "/search/apply"):
            code, res = self.srv.call(p, body=drawing("X"))
            self.assertEqual(code, 409, (p, res))
        self.assertEqual(sha(self.hr), hr_before)
        self.assertEqual(sha(self.cj), cj_before)
        self.assertEqual(self.vjson("v1.00")["strokes"][0]["net"], "A")
        self.assertEqual(self.srv.call("/current")[1]["strokes"], 1)
        # viewing the current one ends the view
        r = self.ok("view", id="v1.10")
        self.assertIsNone(r["viewing"])
        self.assertEqual(self.srv.call("/board")[1]["path"], self.cj)
        self.save(drawing("C"))

    def test_make_current_restores_and_drops_stale_ghost(self):
        g = os.path.join(self.dir, "ghost.json")
        self.assertTrue(os.path.exists(g), "fixture needs a ghost.json")
        self.save(drawing("A"))
        self.ok("new", kind="minor", title="no ghost")           # v1.10 keeps the ghost (copy of v1.00)
        os.remove(g)
        self.save(drawing("B"))
        self.ok("new", kind="minor", title="really no ghost")    # v1.20 snapshot has no ghost.json
        self.assertIsNone(self.vbytes("v1.20", "ghost.json"))
        r = self.ok("current", id="v1.00")
        self.assertEqual(r["current"], "v1.00")
        self.assertTrue(os.path.exists(g))
        self.assertEqual(rjson(self.hr)["strokes"][0]["net"], "A")
        self.assertEqual(sha(self.cj), self.vsha("v1.00", "circuit.json"))
        r = self.ok("current", id="v1.20")
        self.assertFalse(os.path.exists(g), "a ghost the version lacks must leave the working folder")
        self.assertEqual(rjson(self.hr)["strokes"][0]["net"], "B")
        self.assertEqual(rjson(os.path.join(self.vroot, "index.json"))["current"], "v1.20")

    def test_restore_keeps_ghost_fresh(self):
        """a version's ghost was made from its circuit.json: after make current it must still be fresh."""
        code, b = self.srv.call("/board")
        self.assertEqual(b["ghost"]["state"], "fresh", "fixture ghost should start fresh")
        self.ok("new", kind="minor", title="b")
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "fresh")
        self.ok("current", id="v1.00")
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "fresh")
        self.ok("view", id="v1.10")
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "fresh")

    def test_switch_rereads_board_with_same_circuit_mtime(self):
        """two versions share one circuit.json (same mtime), only one has a ghost: /board follows the switch."""
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "fresh")
        self.ok("new", kind="minor", title="no ghost")            # v1.10: same cj as v1.00
        os.remove(os.path.join(self.dir, "ghost.json"))           # ...and the current one (v1.10) drops its ghost
        self.assertEqual(os.stat(self.cj).st_mtime_ns, self.vmeta("v1.00")["mtimes"]["circuit.json"])
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "none")
        self.ok("current", id="v1.00")
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "fresh")
        self.ok("current", id="v1.10")
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "none")

    def test_each_version_keeps_its_netlist(self):
        n0 = self.parts(self.cj)
        self.ok("new", kind="minor", title="drop a part")        # v1.10 current
        cj = rjson(self.cj)
        drop = next(e["source_component_id"] for e in cj if e.get("type") == "source_component")
        time.sleep(1.1)                                          # a real edit gets a new mtime
        wjson(self.cj, [e for e in cj if e.get("source_component_id") != drop or e.get("type") != "source_component"])
        self.assertEqual(self.parts(self.cj), n0 - 1)
        self.assertEqual(self.srv.call("/board")[1]["path"], self.cj)
        self.ok("current", id="v1.00")
        self.assertEqual(self.parts(self.cj), n0)
        self.assertEqual(self.vparts("v1.10"), n0 - 1)
        stats = {v["id"]: v["stats"]["parts"] for v in self.listing()["versions"]}
        self.assertEqual(stats, {"v1.00": n0, "v1.10": n0 - 1})
        self.ok("current", id="v1.10")
        self.assertEqual(self.parts(self.cj), n0 - 1)
        self.ok("view", id="v1.00")
        self.assertEqual(self.srv.call("/board")[1]["path"], self.opened("v1.00"))

    def test_bad_ids_refused(self):
        self.listing()
        outside = os.path.join(self.tmp, "evil")
        for bad in ("../../evil", "v1.00/../../evil", "/etc", "v1.0", "v1.00\x00", "..", "v1.00/../v1.00", ""):
            for act in ("view", "current"):
                code, r = self.srv.post(act, id=bad)
                self.assertEqual(code, 400, (act, bad, r))
        self.assertFalse(os.path.exists(outside))
        self.assertEqual(sorted(os.listdir(self.vroot)), ["index.json", "v1.00.trilha"])
        for bad in ("../../evil", "v1.0", ""):
            self.assertEqual(self.srv.call("/versions/file?" + urllib.parse.urlencode({"id": bad}))[0], 404, bad)
        self.assertEqual(self.listing()["current"], "v1.00")
        # an index edited by hand with a bad id is still never a path
        import versions
        with self.assertRaises(ValueError):
            versions._file(self.cj, "../x")

    def test_save_mirrors_into_current(self):
        self.listing()
        self.save(drawing("M", 3))
        self.assertEqual(self.vsha("v1.00"), sha(self.hr))
        self.ok("new", kind="major", title="two")
        self.save(drawing("N"))
        self.assertEqual(self.vjson("v2.00")["strokes"][0]["net"], "N")
        self.assertEqual(self.vjson("v1.00")["strokes"][0]["net"], "M")

    def test_concurrent_save_and_new(self):
        self.listing()
        errs, stop = [], threading.Event()

        def saver(k):
            i = 0
            while not stop.is_set():
                i += 1
                try:
                    code, r = self.srv.call("/save", body=drawing("s%d-%d" % (k, i), 1 + i % 4))
                    if code != 200:
                        errs.append(("save", code, r))
                except Exception as e:
                    errs.append(("save", repr(e)))

        ts = [threading.Thread(target=saver, args=(k,)) for k in range(3)]
        for t in ts:
            t.start()
        try:
            for j in range(8):
                code, r = self.srv.post("new", kind="major" if j % 2 else "minor", title="n%d" % j)
                if code != 200:
                    errs.append(("new", code, r))
                code, r = self.srv.post("current", id="v1.00")
                if code != 200:
                    errs.append(("current", code, r))
        finally:
            stop.set()
            for t in ts:
                t.join()
        self.assertEqual(errs, [])
        ix = rjson(os.path.join(self.vroot, "index.json"))
        ids = [v["id"] for v in ix["versions"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 9)
        for root, _, files in os.walk(self.vroot):
            for f in files:
                self.assertFalse(f.endswith(".tmp"), os.path.join(root, f))
                if f.endswith((".json", ".handroute")):
                    rjson(os.path.join(root, f))                 # every file parses
                if f.endswith(".trilha"):
                    with zipfile.ZipFile(os.path.join(root, f)) as z:
                        self.assertIsNone(z.testzip(), f)        # every container reads back whole
        for i in ids:
            self.assertIsNotNone(self.vbytes(i, "circuit.json"), i)
            json.loads(self.vbytes(i, "circuit.json"))
        rjson(self.hr)
        # one more save: the mirror equals the working file again
        self.save(drawing("last"))
        self.assertEqual(self.vsha(ix["current"]), sha(self.hr))

    def test_index_survives_restart(self):
        self.save(drawing("A"))
        self.ok("new", kind="minor", title="b")
        self.ok("new", kind="major", title="c")
        self.ok("view", id="v1.00")
        before = self.listing()
        self.srv.stop()
        self.srv.start()
        r = self.listing()
        self.assertEqual(r["current"], "v2.00")
        self.assertEqual([v["id"] for v in r["versions"]], [v["id"] for v in before["versions"]])
        self.assertEqual([v["title"] for v in r["versions"]], [v["title"] for v in before["versions"]])
        self.assertIsNone(r["viewing"])                          # a view is not kept over a restart
        self.save(drawing("D"))
        self.assertEqual(self.vjson("v2.00")["strokes"][0]["net"], "D")

    # ------------------------------------------------------------------ the one-file layout

    def zipped(self, members):
        """a zip in memory from {name: bytes|str}"""
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for n, b in members.items():
                z.writestr(n, b)
        return buf.getvalue()

    def file_of(self, i):
        code, raw = self.srv.call("/versions/file?id=" + i)
        self.assertEqual(code, 200, raw)
        self.assertIsInstance(raw, bytes)
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(raw)), i)
        return raw

    def test_each_version_is_one_file_with_meta(self):
        self.save(drawing("A"))
        self.ok("new", kind="minor", title="second")
        self.ok("new", kind="major", title="third")
        ids = [v["id"] for v in self.listing()["versions"]]
        self.assertEqual(ids, ["v1.00", "v1.10", "v2.00"])
        names = [n for n in os.listdir(self.vroot) if not n.startswith(".")]
        self.assertEqual(sorted(names), ["index.json"] + [i + ".trilha" for i in ids])
        for n in names:
            self.assertTrue(os.path.isfile(os.path.join(self.vroot, n)), n)   # no folder per version
        want = {"v1.00": (None, "the board as it was"), "v1.10": ("v1.00", "second"), "v2.00": ("v1.10", "third")}
        for i in ids:
            with zipfile.ZipFile(self.vzip(i)) as z:
                got = set(z.namelist())
            self.assertTrue({"meta.json", "circuit.json", "board.handroute"} <= got, (i, got))
            self.assertTrue(got <= {"meta.json", "circuit.json", "board.handroute", "envelope.json", "ghost.json"}, got)
            m = self.vmeta(i)
            self.assertEqual(m["id"], i)
            self.assertEqual((m["from"], m["title"]), want[i])
            self.assertEqual(set(m["mtimes"]), got - {"meta.json"})
            for f, ns in m["mtimes"].items():
                self.assertIsInstance(ns, int, (i, f))
        # the current one's circuit.json carries the working file's own time
        self.assertEqual(self.vmeta("v2.00")["mtimes"]["circuit.json"], os.stat(self.cj).st_mtime_ns)

    def test_make_current_restores_mtimes(self):
        g = os.path.join(self.dir, "ghost.json")
        cj_ns, g_ns = os.stat(self.cj).st_mtime_ns, os.stat(g).st_mtime_ns
        self.ok("new", kind="minor", title="edited")             # v1.10
        time.sleep(1.1)
        wjson(self.cj, rjson(self.cj))                            # a newer circuit.json: the ghost goes stale
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "stale")
        self.ok("current", id="v1.00")
        self.assertEqual(os.stat(self.cj).st_mtime_ns, cj_ns)
        self.assertEqual(os.stat(g).st_mtime_ns, g_ns)
        self.assertEqual(self.vmeta("v1.00")["mtimes"]["circuit.json"], cj_ns)
        self.assertLess(abs(rjson(g)["source_mtime"] - os.path.getmtime(self.cj)), 1.0)
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "fresh")
        # and back: v1.10's newer circuit.json comes back with its newer time
        self.ok("current", id="v1.10")
        self.assertGreater(os.stat(self.cj).st_mtime_ns, cj_ns + 10 ** 9)
        self.assertEqual(self.srv.call("/board")[1]["ghost"]["state"], "stale")

    def test_file_download(self):
        self.save(drawing("A"))
        self.ok("new", kind="minor", title="b")                   # v1.10 current
        raw = self.file_of("v1.00")                               # a non-current one: its own file
        self.assertEqual(raw, open(self.vzip("v1.00"), "rb").read())
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(json.loads(z.read("board.handroute"))["strokes"][0]["net"], "A")
            self.assertEqual(json.loads(z.read("meta.json"))["id"], "v1.00")
        self.save(drawing("Z", 3))                                # the current one is packed fresh for the download
        with zipfile.ZipFile(io.BytesIO(self.file_of("v1.10"))) as z:
            self.assertEqual(z.read("board.handroute"), open(self.hr, "rb").read())
            self.assertEqual(z.read("circuit.json"), open(self.cj, "rb").read())
            self.assertEqual(json.loads(z.read("meta.json"))["id"], "v1.10")
        self.assertEqual(self.srv.call("/versions/file?id=v9.00")[0], 404)

    def test_import_makes_new_current(self):
        self.save(drawing("A"))
        raw = self.file_of("v1.00")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            cj_bytes, hr_bytes = z.read("circuit.json"), z.read("board.handroute")
        self.ok("new", kind="major", title="other")               # v2.00 current
        self.save(drawing("B", 2))
        code, r = self.srv.call("/versions/import?title=handed+over", body=raw)
        self.assertEqual(code, 200, r)
        self.assertEqual(r["current"], "v2.10")                   # a new minor of the current major
        e = next(v for v in r["versions"] if v["id"] == "v2.10")
        self.assertEqual(e["title"], "handed over")
        self.assertIsNone(e["from"])
        self.assertEqual(self.vbytes("v2.10", "circuit.json"), cj_bytes)
        self.assertEqual(open(self.cj, "rb").read(), cj_bytes)
        self.assertEqual(open(self.hr, "rb").read(), hr_bytes)
        self.assertEqual(self.vjson("v2.00")["strokes"][0]["net"], "B")     # the old current was kept
        self.assertEqual(rjson(os.path.join(self.vroot, "index.json"))["current"], "v2.10")
        self.save(drawing("C"))                                   # and it is drawable
        self.assertEqual(self.vjson("v2.10")["strokes"][0]["net"], "C")

    def test_import_rejects_bad_files(self):
        self.listing()
        hr = json.dumps(drawing("X"))
        cj = open(self.cj, "rb").read()
        buf = io.BytesIO()                                        # a zip whose deflated circuit.json is damaged
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("circuit.json", cj)
            z.writestr("board.handroute", hr)
        damaged = bytearray(buf.getvalue())
        k = damaged.find(b"circuit.json") + len("circuit.json") + 20
        damaged[k:k + 40] = bytes(x ^ 0xFF for x in damaged[k:k + 40])
        before = self.state()
        for name, body in (("not a zip", b"hello, not a zip"),
                           ("damaged deflate", bytes(damaged)),
                           ("empty", b""),
                           ("no circuit.json", self.zipped({"board.handroute": hr})),
                           ("circuit.json not JSON", self.zipped({"circuit.json": "{nope", "board.handroute": hr})),
                           ("handroute not JSON", self.zipped({"circuit.json": cj, "board.handroute": "nope"})),
                           ("truncated zip", self.zipped({"circuit.json": cj, "board.handroute": hr})[:200])):
            code, r = self.srv.call("/versions/import", body=body)
            self.assertEqual(code, 400, (name, r))
            self.assertFalse(r["ok"], name)
            self.assertEqual(self.state(), before, name)
        self.assertEqual(self.listing()["current"], "v1.00")

    def test_import_ignores_traversal_names(self):
        self.listing()
        hr = json.dumps(drawing("T"))
        evil = {"../x": "x", "../../evil.json": "{}", "/tmp/trilha-abs-evil": "x", "dist/../../y": "y",
                "circuit.json": open(self.cj, "rb").read(), "board.handroute": hr,
                "meta.json": json.dumps({"title": "evil", "mtimes": {"circuit.json": "../z"}})}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            body = self.zipped(evil)
        code, r = self.srv.call("/versions/import", body=body)
        self.assertEqual(code, 200, r)
        self.assertEqual(r["current"], "v1.10")
        self.ok("new", kind="minor", title="after")               # so v1.10 can be viewed (unpacked)
        self.ok("view", id="v1.10")
        self.assertEqual(sorted(os.listdir(os.path.join(self.vroot, ".open", "v1.10"))),
                         [".stamp", "board.handroute", "circuit.json"])
        with zipfile.ZipFile(self.vzip("v1.10")) as z:
            self.assertEqual(sorted(z.namelist()), ["board.handroute", "circuit.json", "meta.json"])
        for root, dirs, files in os.walk(self.tmp):
            for f in files + dirs:
                self.assertNotIn(f, ("x", "y", "z", "evil.json"), os.path.join(root, f))
        self.assertFalse(os.path.exists("/tmp/trilha-abs-evil"))

    def test_migrates_folder_layout(self):
        self.assertFalse(os.path.exists(self.vroot))
        os.makedirs(self.vroot)
        hrs = {"v1.00": drawing("old"), "v1.10": drawing("newer", 2)}
        for i, d in hrs.items():
            vd = os.path.join(self.vroot, i)
            os.makedirs(vd)
            for f in ("circuit.json", "envelope.json", "ghost.json"):
                shutil.copy2(os.path.join(self.dir, f), vd)
            wjson(os.path.join(vd, "board.handroute"), d)
        cj_ns = os.stat(os.path.join(self.vroot, "v1.00", "circuit.json")).st_mtime_ns
        wjson(self.hr, hrs["v1.10"])
        wjson(os.path.join(self.vroot, "index.json"), {"current": "v1.10", "versions": [
            {"id": "v1.00", "M": 1, "m": 0, "title": "first", "approach": "first version", "created": 1, "from": None},
            {"id": "v1.10", "M": 1, "m": 10, "title": "second", "approach": None, "created": 2, "from": "v1.00"}]})
        r = self.listing()
        self.assertEqual(r["current"], "v1.10")
        self.assertEqual([(v["id"], v["title"]) for v in r["versions"]], [("v1.00", "first"), ("v1.10", "second")])
        self.assertEqual(sorted(os.listdir(self.vroot)), ["index.json", "v1.00.trilha", "v1.10.trilha"])
        self.assertEqual(self.vjson("v1.00")["strokes"][0]["net"], "old")
        self.assertEqual(self.vbytes("v1.00", "circuit.json"), open(self.cj, "rb").read())
        self.assertEqual(self.vmeta("v1.00")["mtimes"]["circuit.json"], cj_ns)
        self.assertEqual(self.vmeta("v1.10")["from"], "v1.00")
        self.ok("current", id="v1.00")
        self.assertEqual(rjson(self.hr)["strokes"][0]["net"], "old")

    def test_rebuilds_unreadable_index(self):
        self.save(drawing("A"))
        self.ok("new", kind="minor", title="bee")                 # v1.10
        self.save(drawing("B", 2))
        self.ok("new", kind="major", title="sea")                 # v2.00
        self.save(drawing("C", 3))
        self.ok("current", id="v1.10")                            # current is NOT the last one
        ixp = os.path.join(self.vroot, "index.json")
        for bad in ("{not json", "[]", '{"current": "v1.10"}'):
            with self.subTest(bad=bad):
                with open(ixp, "w") as f:
                    f.write(bad)
                r = self.listing()
                self.assertEqual(open(ixp + ".bad").read(), bad)  # the bad one kept aside
                self.assertEqual([v["id"] for v in r["versions"]], ["v1.00", "v1.10", "v2.00"])
                self.assertEqual([v["title"] for v in r["versions"]], ["the board as it was", "bee", "sea"])
                self.assertEqual(r["current"], "v1.10")           # matched by the working drawing
                self.assertEqual(rjson(ixp)["current"], "v1.10")
                self.assertEqual(next(v for v in r["versions"] if v["id"] == "v2.00")["from"], "v1.10")
        self.save(drawing("D"))
        self.assertEqual(self.vjson("v1.10")["strokes"][0]["net"], "D")
        self.assertEqual(self.vjson("v2.00")["strokes"][0]["net"], "C")


if __name__ == "__main__":
    unittest.main()
