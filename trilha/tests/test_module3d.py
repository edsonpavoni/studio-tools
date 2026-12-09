"""module3d (FORK.md MODULE3D + MEASURE SHEET): compose.py rebuilding the PD trigger from its module.json
(in ~/.venvs/trilha-3d, skipped without it), the build cache and a measured number moving the build,
shapes3d.composed_file reading a build whose meta was written in another folder (the merge), and the
measure sheet's drawings (figures.py, cravado's engine imported read-only, always a subprocess with -B -I)
for the PD and for a plain box. Everything is written in a temp dir; KiCad STEPs come from
module3d/cache (a miss goes to a dead port, never the network)."""

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import common
import common3d as C
import shapes3d

setUpModule = common.quiet

COMPOSE = os.path.join(C.HERE, "module3d", "compose.py")
FIGURES = os.path.join(C.HERE, "module3d", "figures.py")
CRAVADO_FIG = os.path.join(os.path.dirname(C.HERE), "cravado", "figures.py")
PD = os.path.join(C.LIB, "pd-trigger")
ENV = dict(os.environ, TRILHA3D_KICAD_RAW=C.DEAD)


def compose(*args):
    r = subprocess.run([C.VENV3D, "-I", COMPOSE] + list(args), capture_output=True, text=True, timeout=300, env=ENV)
    return r, (json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and args[0] == "build" else None)


def figures(*args, env=None):
    return subprocess.run([sys.executable, "-B", "-I", FIGURES] + list(args), capture_output=True, text=True,
                          timeout=60, env=dict(os.environ, **(env or {})))


class Base(unittest.TestCase):
    def setUp(self):
        self.real = C.RealHashes()
        self.tmp = tempfile.mkdtemp(prefix="trilha3d-m3d-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.assertEqual(self.real.changed(), [], "a test wrote a real file")


@unittest.skipUnless(os.access(C.VENV3D, os.X_OK), "no ~/.venvs/trilha-3d (build123d): module3d/README.md")
class Compose(Base):
    """build123d's cold start is ~6 s a build: the PD is built ONCE per class (setUpClass, with an empty asks
    file) and each test starts from a copy of that build put back at the same path (the meta holds absolute
    paths, so a build moved elsewhere would not be a cache hit). CLEANUP-PLAN S3, 2026-11-04."""

    @classmethod
    def setUpClass(cls):
        cls.ctmp = tempfile.mkdtemp(prefix="trilha3d-m3d-c-")
        cls.spec = os.path.join(cls.ctmp, "module.json")
        shutil.copyfile(os.path.join(PD, "module.json"), cls.spec)
        cls.out = os.path.join(cls.ctmp, "composed")
        cls.asks = os.path.join(cls.ctmp, "asks.json")
        json.dump([], open(cls.asks, "w"))
        cls.r0, cls.m0 = compose("build", cls.spec, cls.out, "--asks", cls.asks, "--card", "pd-trigger")
        cls.pristine = os.path.join(cls.ctmp, "pristine")
        if cls.r0.returncode == 0:
            shutil.copytree(cls.out, cls.pristine, copy_function=shutil.copy2)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.ctmp, ignore_errors=True)

    def setUp(self):
        super().setUp()
        self.assertEqual(self.r0.returncode, 0, self.r0.stderr[-800:])
        shutil.rmtree(self.out, ignore_errors=True)
        shutil.copytree(self.pristine, self.out, copy_function=shutil.copy2)
        json.dump([], open(self.asks, "w"))

    def test_rebuild_from_module_json(self):
        spec, out, asks, m = self.spec, self.out, self.asks, self.m0     # the first build (setUpClass)
        for k in ("stl", "step"):
            self.assertTrue(os.path.getsize(m[k]) > 1000, k)
        self.assertEqual(set(m["pins"]), {"pin1", "pin2"})               # the holes the lead fit puts on the pads
        lo, hi = m["bbox"]
        self.assertAlmostEqual(hi[0] - lo[0], m["dims"]["board_w"]["v"], delta=0.6)
        self.assertAlmostEqual(hi[2] - lo[2], m["dims"]["total_h"]["v"], delta=0.6)
        self.assertTrue(m["asks"] and m["asks"][0]["rank"] == 1)
        self.assertFalse(glob.glob(os.path.join(out, "*.tmp")))
        # the same inputs: the cached build, at once
        t = time.time()
        r, m2 = compose("build", spec, out, "--asks", asks, "--card", "pd-trigger")
        self.assertEqual((m2["tag"], m2["stl"]), (m["tag"], m["stl"]))
        self.assertLess(time.time() - t, 2.5)
        # one measured number: a new build, the old one's files gone, that dim measured and no longer asked
        dim = m["asks"][0]["dim"]
        json.dump([{"id": "A1", "card": "pd-trigger", "dim": dim, "value": m["dims"][dim]["v"] + 0.4}], open(asks, "w"))
        r, m3 = compose("build", spec, out, "--asks", asks, "--card", "pd-trigger")
        self.assertNotEqual(m3["tag"], m["tag"])
        self.assertEqual(m3["dims"][dim]["src"], "measured")
        self.assertNotIn(dim, [a["dim"] for a in m3["asks"]])
        self.assertFalse(os.path.exists(m["stl"]))
        self.assertEqual(sorted(os.listdir(out)), sorted("pd-trigger-%s.%s" % (m3["tag"], e) for e in ("glb", "json", "step", "stl")))
        # another card's ask never moves this one
        json.dump([{"id": "A1", "card": "other", "dim": dim, "value": 99}], open(asks, "w"))
        r, m4 = compose("build", spec, out, "--asks", asks, "--card", "pd-trigger")
        self.assertEqual(m4["tag"], m["tag"])

    def test_half_written_meta_is_rebuilt(self):
        spec, out, m = self.spec, self.out, self.m0
        meta = os.path.join(out, "pd-trigger-%s.json" % m["tag"])
        open(meta, "w").write('{"ok": tr')                               # a build killed mid-write
        r, m2 = compose("build", spec, out, "--asks", self.asks, "--card", "pd-trigger")
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        self.assertEqual(m2["tag"], m["tag"])
        json.load(open(meta))

    def test_asks_list(self):
        r, _ = compose("asks", os.path.join(PD, "module.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("1. "))


class ComposedFile(Base):
    def test_a_build_from_another_folder_is_read_here(self):
        """library/pd-trigger/composed/*.json holds absolute paths of where it was built; a copy of the
        library elsewhere (the fork merged into studio/trilha) must use its own files, not the old folder's"""
        if not glob.glob(os.path.join(PD, "composed", "*.stl")):
            self.skipTest("no composed build in library/pd-trigger")
        first = os.path.join(self.tmp, "first", "library")
        shutil.copytree(PD, os.path.join(first, "pd-trigger"))
        asks = shapes3d.load_asks()
        card = json.load(open(os.path.join(first, "pd-trigger", "card.json")))

        def run(lib):
            restore = C.point_shapes3d(shapes3d, lib, os.path.join(C.HERE, "asks.json"))
            try:
                return shapes3d.composed_file("pd-trigger", card["model"], asks)
            finally:
                restore()
        if not os.access(C.VENV3D, os.X_OK):
            # no build123d here: only the copied build can answer, so it must match today's compose.py
            m, note = run(first)
            if m is None:
                self.skipTest("the copied build is stale and there is no venv to rebuild it")
        else:
            m, note = run(first)                       # cached, or built once in the first folder
            self.assertIsNotNone(m, note)
        lib = os.path.join(self.tmp, "moved", "library")
        shutil.move(first, lib)                        # the whole library moves (the merge)
        m, note = run(lib)
        self.assertEqual(note, "composed (cached)")
        for k in ("stl", "step"):
            self.assertTrue(m[k].startswith(lib), m[k])
            self.assertTrue(os.path.exists(m[k]), m[k])
        idx = json.load(open(os.path.join(lib, "pd-trigger", "figures", "index.json")))
        root = os.path.dirname(os.path.dirname(C.HERE))                    # 0000 AI: cravado's viewer reads from there
        self.assertEqual(os.path.realpath(os.path.join(root, idx["stl"])), os.path.realpath(m["stl"]))


@unittest.skipUnless(os.path.isfile(CRAVADO_FIG), "no studio/cravado/figures.py")
class Figures(Base):
    def test_pd_trigger_sheet(self):
        metas = glob.glob(os.path.join(PD, "composed", "pd-trigger-*.json"))
        if not metas:
            self.skipTest("no composed build in library/pd-trigger")
        out = os.path.join(self.tmp, "figures")
        pyc = sorted(glob.glob(os.path.join(os.path.dirname(CRAVADO_FIG), "__pycache__", "*")))
        r = figures("module", metas[0], out)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        idx = json.load(open(os.path.join(out, "index.json")))
        self.assertIn("hole_from_far_end", idx["dims"])
        for k, d in idx["dims"].items():
            for v, f in d["files"].items():
                svg = open(os.path.join(out, f)).read()
                self.assertTrue(svg.startswith("<svg"), f)
                self.assertIn('class="', svg)
        lit = open(os.path.join(out, idx["dims"]["hole_from_far_end"]["files"]["holes"])).read()
        self.assertIn("lit", lit)                                          # the asked dimension is lit
        # the drawings in the library are exactly what figures.py draws from that build
        for f in os.listdir(out):
            if f.endswith(".svg") and os.path.exists(os.path.join(PD, "figures", f)) and \
                    idx["tag"] in open(os.path.join(PD, "figures", ".key")).read():
                self.assertEqual(open(os.path.join(out, f)).read(), open(os.path.join(PD, "figures", f)).read(), f)
        self.assertFalse(glob.glob(os.path.join(out, "*.tmp")))
        self.assertEqual(sorted(glob.glob(os.path.join(os.path.dirname(CRAVADO_FIG), "__pycache__", "*"))), pyc)

    def test_plain_box(self):
        for view in ("top", "side"):
            q = {"name": "C_BULK", "dims": {"w": {"v": 8, "src": "measured"}, "h": {"v": 6, "src": "assumed"},
                                            "z": {"v": 11, "src": "datasheet"}}, "dim": "w", "view": view}
            r = figures("box", json.dumps(q))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(r.stdout.startswith("<svg"))
            self.assertIn("lit", r.stdout)
        r = figures("box", json.dumps({"name": "x"}))                       # no dims: every dim assumed, still a drawing
        self.assertEqual(r.returncode, 0, r.stderr)
        r = figures("box", "[1]")
        self.assertNotEqual(r.returncode, 0)

    def test_box_figure_escapes(self):
        svg = shapes3d.box_figure({"name": "</text><script>x</script>", "dims": {"w": {"v": 2, "src": "<x>", "what": "<y>"}},
                                   "dim": "w", "view": "top"})
        for bad in ("<script", "<x>", "<y>"):
            self.assertNotIn(bad, svg)


if __name__ == "__main__":
    unittest.main()
