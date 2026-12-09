"""search.py (trilha-stage3, 2026-11-04): the adaptive search loop. The netlist patch against real tsci builds
(frozen by bench/search_tsci.py), the proposal generator, the envelope gate, the objective, and the
/search/start · status · stop · apply endpoints on a scratch server."""
import json
import os
import random
import shutil
import subprocess
import tempfile
import time
import unittest
import urllib.request

import common
import netmap

setUpModule = common.quiet

GAMB = os.path.join(common.HERE, "sandbox", "ss-gambiarra")
FIX = os.path.join(common.FIXTURES, "search")


def _shapely():
    try:
        import shapely  # noqa: F401
        return True
    except ImportError:
        return False


def _job(cj=None):
    d = os.path.join(GAMB, "dist", "index")
    return {"circuit": cj or os.path.join(d, "circuit.json"), "drawing": {}, "glb": os.path.join(d, "parts.glb"),
            "envelope": os.path.join(d, "envelope.json"),
            "placement": json.load(open(os.path.join(GAMB, "placement.json"))),
            "conf": json.load(open(os.path.join(d, "search.json")))}


def _nets(cj_path):
    """net membership by pad name: a set of frozensets (labels differ between builds, members do not)"""
    x = netmap.extract(cj_path)
    return {frozenset(x["pads"][i]["name"] for i in idx) for idx in x["nets"].values()}


def _pads(cj_path):
    return {p["name"]: (round(p["x"], 3), round(p["y"], 3)) for p in netmap.extract(cj_path)["pads"]}


@unittest.skipUnless(_shapely(), "search.py needs shapely (~/.venvs/trilha)")
class NetlistPatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import search
        cls.search = search
        cls.P = search.Problem(_job())
        cls.tmp = tempfile.mkdtemp(prefix="trilha-test-search-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _write(self, st, name):
        p = os.path.join(self.tmp, name, "circuit.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(self.P.net.patched(self.P.cj, st["pins"], self.P.dropped_pairs(st)), open(p, "w"))
        return p

    def test_identity_is_the_circuit(self):
        p = self._write({"moves": {}, "pins": {}, "dropped": []}, "id")
        self.assertEqual(_nets(p), _nets(self.P.cj_path))

    def test_against_real_tsci_builds(self):
        """the in-memory patch == `tsci build` of the patched .tsx (pin swap, slot swap, dropped bridge)"""
        cases = [c for c in ("pin", "slot", "unbridge") if os.path.exists(os.path.join(FIX, c + ".circuit.json"))]
        self.assertEqual(len(cases), 3, "run bench/search_tsci.py to freeze the builds")
        for c in cases:
            st = json.load(open(os.path.join(FIX, c + ".state.json")))
            mine = self._write(st, c)
            built = os.path.join(FIX, c + ".circuit.json")
            self.assertEqual(_nets(mine), _nets(built), c)
            self.assertNotEqual(_nets(mine), _nets(self.P.cj_path), c)     # the edit did change something
            a, b = _pads(mine), _pads(built)
            self.assertEqual(set(a), set(b), c)
            for k in a:
                self.assertAlmostEqual(a[k][0], b[k][0], places=2, msg=(c, k))
                self.assertAlmostEqual(a[k][1], b[k][1], places=2, msg=(c, k))

    def test_pin_swap_moves_the_net(self):
        st = {"moves": {}, "pins": {}, "dropped": []}
        new, desc = self.P._pin(st, "U1", "D1", "D0")        # D0 is free: TX_R goes to D0
        nets = _nets(self._write(new, "pin2"))
        tx = next(n for n in nets if "HR.I5" in n)
        self.assertIn("U1.D0", tx)
        self.assertNotIn("U1.D1", tx)
        self.assertFalse(any("U1.D1" in n for n in nets))     # D1 is free now

    def test_unbridge_joins_the_halves(self):
        st = {"moves": {}, "pins": {}, "dropped": ["0:I6"]}
        nets = _nets(self._write(st, "ub"))
        v = next(n for n in nets if "U_CAN.V3V3" in n)
        self.assertIn("U1.V3V3_OUT", v)
        self.assertFalse(any("HL.I6" in n or "HR.I6" in n for n in nets))
        self.assertEqual(self.P.bridges(st), 7)

    def test_patch_list_and_preview(self):
        st = json.load(open(os.path.join(FIX, "slot.state.json")))
        texts = [p["text"] for p in self.P.patch(st)]
        self.assertIn("slot: .HL > .I5 → .HL > .I3 (TX_L)", texts)
        tsx = open(os.path.join(GAMB, "index.circuit.tsx")).read()
        new = self.P.tsx_preview(st, tsx)
        self.assertIn('<trace from=".HL > .I3" to="net.TX_L" />', new)
        self.assertIn('<trace from=".HL > .I5" to="net.CANH_L" />', new)
        self.assertEqual(self.P.patch({"moves": {"U1": [1, 0, 0]}, "pins": {}, "dropped": []}), [])


@unittest.skipUnless(_shapely(), "search.py needs shapely (~/.venvs/trilha)")
class Proposals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import search
        cls.search = search
        cls.P = search.Problem(_job())

    def test_variables(self):
        P = self.P
        self.assertEqual(sorted(P.movable), ["C_BULK", "D_5V_R", "U1", "U_CAN"])
        for n in ("SW_L", "SW_R", "U_PD", "HL", "HR"):
            self.assertIn(n, P.hold)
        self.assertEqual(len(P.groups), 1)
        self.assertEqual(P.groups[0]["part"], "U1")
        self.assertNotIn("GND", P.groups[0]["pins"])
        self.assertNotIn("V3V3_OUT", P.groups[0]["pins"])
        self.assertEqual(P.links[0]["slots"], ["I%d" % k for k in range(1, 9)])

    def test_random_proposals_keep_the_rules(self):
        P, rnd = self.P, random.Random(5)
        st = P.random_start(rnd)
        self.assertIsNotNone(st)
        self.assertEqual(P.body_problems(st["moves"]), [])
        swappable = {"U1.%s" % p for p in P.groups[0]["pins"]}
        slots = {"%s.I%d" % (h, k) for h in ("HL", "HR") for k in range(1, 9)}
        kinds = set()
        for _ in range(400):
            new, desc = P._random(st, rnd)
            if new is None:
                continue
            kinds.add(desc["kind"])
            for n in P.hold:                      # anchors and hubs never move
                self.assertNotIn(n, new["moves"])
            for ph, ro in new["pins"].items():    # only interchangeable pins and slots trade
                self.assertTrue((ph in swappable and ro in swappable) or (ph in slots and ro in slots), (ph, ro))
                self.assertEqual(ph.split(".")[0], ro.split(".")[0])
            hl = {k.split(".")[1]: v.split(".")[1] for k, v in new["pins"].items() if k.startswith("HL.")}
            hr = {k.split(".")[1]: v.split(".")[1] for k, v in new["pins"].items() if k.startswith("HR.")}
            self.assertEqual(hl, hr)              # a slot moves on both hubs at once
            for m in new["moves"].values():
                self.assertEqual(m[0] * 2, round(m[0] * 2))
                self.assertIn(m[2] % 360, (0, 90, 180, 270))
        self.assertTrue({"move", "turn", "jump", "pin", "slot", "unbridge"} <= kinds, kinds)

    def test_aimed_at_the_unrouted_net(self):
        """with TX_R unrouted (U1.D1 apart from HR.I5), the aimed proposals touch D1, I5, U1 or what blocks them"""
        P, rnd = self.P, random.Random(1)
        st = {"moves": {}, "pins": {}, "dropped": []}
        r = P.evaluate(st)
        r["unrouted"] = [{"net": "TX_R", "islands": [["U1.D1"], ["HR.I5"]]}]
        hits = 0
        for _ in range(200):
            new, desc = P._aimed(st, r, r["unrouted"][0], rnd)
            if new is None:
                continue
            ok = ("U1.D1" in new["pins"].values() or "HR.I5" in new["pins"].values()
                  or desc.get("part") == "U1" or "TX_R" in desc["text"] or "blocks" in desc["text"])
            hits += ok
        self.assertGreater(hits, 150)

    def test_envelope_rejects_a_clash(self):
        P = self.P
        st = {"moves": {}, "pins": {}, "dropped": []}
        c, u = P.env.components["C_BULK"].design, P.env.components["U_PD"].design
        new, desc = P._move(st, "C_BULK", u[0] - c[0], u[1] - c[1], 0, "test")
        pr = P.gate(new, desc)
        self.assertTrue(pr)
        self.assertIn(pr[0]["kind"], ("overlap", "gap"))
        self.assertEqual(P.gate(*P._pin(st, "U1", "D1", "D0")), [])   # a pin swap has no body

    def test_objective(self):
        b = self.search.better
        self.assertTrue(b({"jumpers": 1, "mm": 900, "bridges": 8}, {"jumpers": 2, "mm": 500, "bridges": 8}))
        self.assertTrue(b({"jumpers": 1, "mm": 500, "bridges": 8}, {"jumpers": 1, "mm": 600, "bridges": 8}))
        self.assertTrue(b({"jumpers": 1, "mm": 505, "bridges": 7}, {"jumpers": 1, "mm": 500, "bridges": 8}))
        self.assertFalse(b({"jumpers": 1, "mm": 600, "bridges": 7}, {"jumpers": 1, "mm": 500, "bridges": 8}))


@unittest.skipUnless(_shapely() and os.path.exists(common.SERVER_PY), "needs shapely in the venv")
class HttpSearch(unittest.TestCase):
    """start · status · stop · apply on a scratch server (a free port) and a scratch copy of the sandbox gambiarra"""
    PORT = common.free_port()

    def call(self, path, post=True):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.PORT, path), data=b"" if post else None,
                                     method="POST" if post else "GET")
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())

    def wait(self, pred, secs):
        t0 = time.time()
        while time.time() - t0 < secs:
            s = self.call("/search/status", post=False)
            if pred(s):
                return s
            time.sleep(0.5)
        return s

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="trilha-test-")
        proj = os.path.join(self.root, "ss-gambiarra")
        d = os.path.join(proj, "dist", "index")
        os.makedirs(d)
        for f in ("circuit.json", "envelope.json", "parts.glb", "search.json"):
            shutil.copy(os.path.join(GAMB, "dist", "index", f), d)
        json.dump({"strokes": []}, open(os.path.join(d, "board.handroute"), "w"))
        for f in ("placement.json", "index.circuit.tsx"):
            shutil.copy(os.path.join(GAMB, f), proj)
        self.cj = os.path.join(d, "circuit.json")
        self.proc = subprocess.Popen([common.SERVER_PY, os.path.join(common.HERE, "server.py"), "--port", str(self.PORT)],
                                     env=dict(os.environ, TRILHA_BOARD=self.cj),
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/current" % self.PORT, timeout=2) as r:
                    if json.loads(r.read()).get("path") == self.cj:
                        break
            except OSError:
                pass
            time.sleep(0.1)

    def tearDown(self):
        try:
            self.call("/search/stop")
        except OSError:
            pass
        self.proc.terminate()
        self.proc.wait(10)
        shutil.rmtree(self.root, ignore_errors=True)

    def test_start_stop(self):
        self.assertEqual(self.call("/search/status", post=False)["state"], "idle")
        r = self.call("/search/start?start=random&minutes=2&workers=2&seed=3")
        self.assertTrue(r["ok"], r)
        self.assertFalse(self.call("/search/start?start=random&minutes=2")["ok"])   # one at a time
        s = self.wait(lambda s: s.get("state") == "running", 60)
        self.assertEqual(s["state"], "running")
        pid = s["pid"]
        r = self.call("/search/stop")
        self.assertTrue(r["ok"], r)
        s = self.call("/search/status", post=False)
        self.assertFalse(s["alive"])
        self.assertEqual(s["state"], "stopped")
        time.sleep(0.5)
        self.assertNotEqual(subprocess.run(["pgrep", "-g", str(pid)], capture_output=True).returncode, 0,
                            "the search's process group outlived the stop")

    def test_search_then_apply(self):
        before = open(self.cj, "rb").read()
        r = self.call("/search/start?start=random&minutes=2&workers=3&seed=1")
        self.assertTrue(r["ok"], r)
        s = self.wait(lambda s: s.get("state") in ("done", "stopped") and not s.get("alive"), 150)
        self.assertEqual(s["state"], "done", s.get("why"))
        best = s["best"]
        self.assertEqual(best["res"]["jumpers"], 0)
        self.assertEqual(best["env_problems"], [])
        self.assertTrue(best["traces"])
        v = s["version"]
        self.assertTrue(self.call("/search/status?v=%s" % v, post=False)["same_best"])
        self.assertNotIn("traces", self.call("/search/status?v=%s" % v, post=False)["best"])
        # nothing was written before apply
        self.assertEqual(json.load(open(os.path.join(os.path.dirname(self.cj), "board.handroute"))), {"strokes": []})
        r = self.call("/search/apply")
        self.assertTrue(r["ok"], r)
        dr = json.load(open(os.path.join(os.path.dirname(self.cj), "board.handroute")))
        self.assertEqual(dr["moves"], best["state"]["moves"])
        for n in ("SW_L", "SW_R", "U_PD", "HL", "HR"):
            self.assertNotIn(n, dr["moves"])
        self.assertEqual(open(self.cj, "rb").read(), before)        # circuit.json never touched
        self.assertEqual(r["result"]["patch"], best["patch"])
        g = netmap.extract(self.cj, moves=dr["moves"])["ghost"]
        if best["patch"]:
            self.assertFalse(r["result"].get("ghost_installed"))
        else:
            self.assertTrue(r["result"].get("ghost_installed"))
            self.assertEqual(g["state"], "fresh")


if __name__ == "__main__":
    unittest.main()
