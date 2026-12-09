"""The fork's routes over HTTP (FORK.md): a test server on a free port (common.free_port), pinned by TRILHA_BOARD to a scratch
copy of sandbox/ss-gambiarra (circuit.json, drawing, map, models3d/), with OFFLINE=1 and TRILHA3D_LIB /
TRILHA3D_ASKS on scratch copies of library/ and asks.json, cravado and KiCad on a dead port. Covers
/parts3d (ranks, the old fields), /assembly3d(.json), /figure3d, /measure-ask, /check-model,
/send-to-cravado?dry=1 (never without dry), and path traversal on /library/. The real asks.json, cards,
pointer files and sandbox inputs are hashed before and after (common3d.RealHashes)."""

import json
import os
import shutil
import struct
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

import common
import common3d as C

setUpModule = common.quiet

PORT = common.free_port()
BASE = "http://127.0.0.1:%d" % PORT
# a frozen copy of the gambiarra board (2026-11-03) travels with the tests, so they run in the live trilha too;
# the fork's sandbox copy is the fallback
GAMB = next((p for p in (os.path.join(C.HERE, "tests", "fixtures", "board3d-gambiarra"), os.path.join(C.SANDBOX, "ss-gambiarra"))
             if os.path.isfile(os.path.join(p, "dist", "index", "circuit.json"))), os.path.join(C.SANDBOX, "ss-gambiarra"))


def call(path, body=None, method=None, timeout=120, headers=None):
    data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
    req = urllib.request.Request(BASE + path, data=data, method=method or ("POST" if data is not None else "GET"),
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, raw, ct = r.status, r.read(), r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        code, raw, ct = e.code, e.read(), e.headers.get("Content-Type")
    try:
        return code, json.loads(raw), ct
    except ValueError:
        return code, raw, ct


@unittest.skipUnless(os.path.isfile(os.path.join(GAMB, "dist", "index", "circuit.json")), "no gambiarra fixture")
class Http3d(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.real = C.RealHashes()
        cls.root, cls.lib, cls.asks = C.scratch_lib()
        shutil.rmtree(cls.lib)
        shutil.copytree(C.LIB, cls.lib)
        shutil.copyfile(os.path.join(C.HERE, "asks.json"), cls.asks)     # pd-trigger's build is keyed by them
        b = os.path.join(cls.root, "ss-gambiarra")
        os.makedirs(os.path.join(b, "dist", "index"))
        for f in ("circuit.json", "board.handroute", "parts3d.map.json"):
            shutil.copyfile(os.path.join(GAMB, "dist", "index", f), os.path.join(b, "dist", "index", f))
        shutil.copytree(os.path.join(GAMB, "models3d"), os.path.join(b, "models3d"))
        cls.cj = os.path.join(b, "dist", "index", "circuit.json")
        # outside the library: a file a traversal would reach, and a symlink in the library pointing at it
        cls.secret = os.path.join(cls.root, "secret.json")
        json.dump({"secret": True}, open(cls.secret, "w"))
        os.symlink(cls.secret, os.path.join(cls.lib, "xiao-esp32s3", "link.json"))
        env = dict(os.environ, TRILHA_BOARD=cls.cj, **C.env3d(cls.lib, cls.asks))
        cls.proc = subprocess.Popen([common.SERVER_PY, os.path.join(C.HERE, "server.py"), "--port", str(PORT)],
                                    env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(150):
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
        changed = cls.real.changed()
        assert not changed, "a test wrote a real file: %s" % changed

    def test_01_parts3d(self):
        code, j, _ = call("/parts3d")
        self.assertEqual(code, 200)
        for k in ("ok", "glb", "note", "drills", "parts"):                # live's fields + the fork's one
            self.assertIn(k, j)
        self.assertTrue(j["ok"], j["note"])
        ranks = {}
        for p in j["parts"].values():
            ranks[p["rank"]] = ranks.get(p["rank"], 0) + 1
        self.assertEqual(ranks, {"studio": 2, "maker": 2, "composed": 1, "kicad": 2, "box": 7}, j["note"])
        self.assertEqual(j["parts"]["U_PD"]["card"], "pd-trigger")
        self.assertTrue(j["parts"]["U_PD"]["dims"])
        code, again, _ = call("/parts3d")
        self.assertEqual(again["note"], "cached")
        self.assertEqual({n: p["rank"] for n, p in again["parts"].items()},
                         {n: p["rank"] for n, p in j["parts"].items()})       # ranks right on a cache hit too

    def test_02_assembly_json(self):
        code, m, _ = call("/assembly3d.json")
        self.assertEqual(code, 200)
        self.assertEqual(set(m), {"board", "frame", "files", "cravado", "parts"})
        self.assertEqual(m["board"]["thick_mm"], 1.6)
        self.assertGreater(m["board"]["holes"], 0)
        self.assertEqual(len(m["parts"]), 14)
        for p in m["parts"]:
            self.assertEqual(set(p) >= {"name", "rank", "card", "cravado", "face", "body", "at", "rot", "bbox"}, True, p)
            self.assertIn(p["face"], ("bare", "copper"))
            lo, hi = p["bbox"]
            self.assertTrue(all(a <= b for a, b in zip(lo, hi)))
            # copper-face bodies stand above the board's top (1.6), bare-face ones hang below 0 (leads may
            # pass through the board either way)
            if p["face"] == "copper":
                self.assertGreater(hi[2], 1.6, p["name"])
            else:
                self.assertLess(lo[2], 0, p["name"])
        self.assertEqual({s["studio"] for s in m["cravado"]["studio"]}, {"microswitch-sub-lever"})

    def test_03_assembly_stl_and_bad_fmt(self):
        code, raw, ct = call("/assembly3d?fmt=stl")
        self.assertEqual((code, ct), (200, "model/stl"))
        n = struct.unpack("<I", raw[80:84])[0]
        self.assertEqual(len(raw), 84 + 50 * n)
        self.assertGreater(n, 1000)
        code, raw, ct = call("/assembly3d?fmt=glb")
        self.assertEqual((code, raw[:4]), (200, b"glTF"))
        code, j, _ = call("/assembly3d?fmt=obj")
        self.assertEqual((code, j["ok"]), (400, False))

    def test_04_library_traversal(self):
        good = call("/library/xiao-esp32s3/card.json")
        self.assertEqual(good[0], 200)
        for p in ("/library/../asks.json", "/library/%2e%2e/asks.json", "/library/xiao-esp32s3/../../asks.json",
                  "/library/xiao-esp32s3/%2e%2e%2f%2e%2e%2fasks.json", "/library/..%2f..%2fserver.py",
                  "/library//etc/passwd", "/library/xiao-esp32s3/link.json", "/library/%2e%2e/secret.json",
                  "/library/../server.py", "/library/xiao-esp32s3/card.json%00.png", "/library/"):
            code, body, _ = call(p)
            self.assertEqual(code, 404, p)
            self.assertNotIn(b"secret", body if isinstance(body, bytes) else json.dumps(body).encode(), p)

    def test_05_figure3d(self):
        q = {"name": "C_BULK", "dims": {"w": {"v": 8, "src": "assumed"}, "h": {"v": 8, "src": "assumed"},
                                        "z": {"v": 11, "src": "measured"}}, "dim": "z", "view": "side"}
        code, svg, ct = call("/figure3d?q=" + urllib.parse.quote(json.dumps(q)))
        self.assertEqual((code, ct), (200, "image/svg+xml"))
        self.assertTrue(svg.lstrip().startswith(b"<svg"))
        evil = {"name": "<script>alert(1)</script>", "dims": {"w": {"v": "<b>", "src": "<img src=x onerror=1>"},
                                                              "h": {"v": 3, "src": "measured", "what": "<i>"}},
                "dim": "w", "view": "top"}
        code, svg, _ = call("/figure3d?q=" + urllib.parse.quote(json.dumps(evil)))
        self.assertEqual(code, 200)
        for bad in (b"<script", b"<img", b"<b>", b"<i>", b"onerror"):
            self.assertNotIn(bad, svg)
        for q in ("not json", "[1,2]", json.dumps({"dims": [1]})):
            code, j, _ = call("/figure3d?q=" + urllib.parse.quote(q))
            self.assertEqual(code, 400, q)

    def test_06_measure_ask(self):
        n0 = len(json.load(open(self.asks)))
        code, j, _ = call("/measure-ask", {"part": "C_BULK", "card": None, "dim": "z", "value": 11.5, "unit": "mm"})
        self.assertEqual(code, 200)
        self.assertTrue(j["ok"])
        a = json.load(open(self.asks))
        self.assertEqual(len(a), n0 + 1)
        self.assertEqual((a[-1]["id"], a[-1]["board"], a[-1]["value"]), (j["id"], self.cj, 11.5))
        code, p, _ = call("/parts3d")
        self.assertEqual((p["parts"]["C_BULK"]["box"]["z"]["v"], p["parts"]["C_BULK"]["box"]["z"]["src"]), (11.5, "measured"))
        for bad in ({"dim": "z", "value": -2}, {"dim": "z"}, [1, 2], "x"):
            code, j, _ = call("/measure-ask", bad)
            self.assertEqual((code, j["ok"]), (400, False), bad)
        code, j, _ = call("/measure-ask", b"{not json")
        self.assertEqual(code, 400)
        code, j, _ = call("/measure-ask", b"{}", headers={"Content-Length": "nope"})
        self.assertEqual(code, 400)
        self.assertEqual(len(json.load(open(self.asks))), n0 + 1)

    def test_07_check_model(self):
        for cid in ("../..", "..", "xiao-esp32s3/../../x", "/etc", "nope"):
            code, j, _ = call("/check-model", {"card": cid, "verdict": "right"})
            self.assertEqual((code, j["ok"]), (400, False), cid)
        code, j, _ = call("/check-model", {"card": "xiao-esp32s3", "verdict": "maybe"})
        self.assertEqual(code, 400)
        code, j, _ = call("/check-model", {"card": "xiao-esp32s3", "verdict": "right", "note": "test"})
        self.assertEqual(code, 200)
        c = json.load(open(os.path.join(self.lib, "xiao-esp32s3", "card.json")))
        self.assertEqual(c["model"]["checked_against"]["edson"]["note"], "test")
        self.assertFalse([f for f in os.listdir(os.path.join(self.lib, "xiao-esp32s3")) if f.endswith(".tmp")])

    def test_08_send_to_cravado_dry_only(self):
        a = json.load(open(self.asks))
        code, j, _ = call("/send-to-cravado?dry=1", {"ids": [a[0]["id"], "A999"]})
        self.assertEqual(code, 200)
        self.assertTrue(j["dry"])
        self.assertEqual([s["id"] for s in j["skipped"]], ["A999"])
        self.assertTrue(all(r["url"].startswith(C.DEAD.rstrip("/")) for r in j["would_send"]))   # the dead stub
        self.assertEqual(json.load(open(self.asks)), a)                    # a dry run writes nothing
        for bad in ({"ids": []}, {"ids": "A1"}, {}):
            code, j, _ = call("/send-to-cravado?dry=1", bad)
            self.assertEqual(code, 400, bad)


if __name__ == "__main__":
    unittest.main()
