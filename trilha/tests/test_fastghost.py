"""fastghost.py (fork trilha-fastroute): the DSN carries every pad and every net, GND
included and never as a plane; a session comes back as ghost.mjs's ghost.json shape
(traces + jumpers with from/to/a/b/len); the jumper layer's wires become jumpers.
The end-to-end test runs fastroute only when its binary is installed (FORK.md)."""

import json
import os
import re
import shutil
import tempfile
import unittest

import common
import fastghost

setUpModule = common.quiet


class DsnTest(unittest.TestCase):
    def setUp(self):
        self.m = fastghost.board_model(common.MIXED, {})

    def test_every_pad_and_net(self):
        for layers in (1, 2):
            dsn, pin_of = fastghost.to_dsn(self.m, layers)
            self.assertEqual(len(re.findall(r"\(component IMG_P\d+ ", dsn)), len(self.m["pads"]))
            self.assertEqual(len(pin_of), len(self.m["pads"]))
            for lab, idx in self.m["nets"].items():
                line = next(l for l in dsn.splitlines() if l.strip().startswith('(net "%s"' % lab))
                self.assertEqual(sorted(re.findall(r"P\d+-1", line)), sorted(pin_of[i] for i in idx))
            self.assertIn("(rule (width 300.0) (clearance %s)" % fastghost.um(0.3 + fastghost.CLEAR_MARGIN), dsn)
            self.assertNotIn("plane", dsn)
            self.assertEqual(dsn.count("(layer "), layers)

    def test_pads_on_copper_only(self):
        dsn, _ = fastghost.to_dsn(self.m, 2)
        for l in dsn.splitlines():
            if l.strip().startswith("(padstack") and "JUMPER" not in l:
                self.assertNotIn(" J ", l)


class SesTest(unittest.TestCase):
    def test_ghost_shape(self):
        m = fastghost.board_model(common.MIXED, {})
        lab, idx = next((k, v) for k, v in m["nets"].items() if len(v) == 2)
        a, b = m["pads"][idx[0]], m["pads"][idx[1]]
        u = lambda v: int(round(v * 10000))
        ses = ('(session s (routes (resolution um 10) (network_out (net "%s" '
               '(wire (path J 3000 %d %d %d %d)) (via JUMPER_1000 %d %d) (via JUMPER_1000 %d %d)))))'
               % (lab, u(a["x"]), u(a["y"]), u(b["x"]), u(b["y"]), u(a["x"]), u(a["y"]), u(b["x"]), u(b["y"])))
        d = tempfile.mkdtemp(prefix="trilha-test-")
        try:
            p = os.path.join(d, "x.ses")
            open(p, "w").write(ses)
            s = fastghost.parse_ses(p)
            self.assertEqual(len(s["wires"]), 1)
            self.assertAlmostEqual(s["wires"][0]["pts"][0][0], a["x"], places=3)
            g = fastghost.make_ghost_json(m, s, 2, 0.3, 0.3, {"engine": "test"})
        finally:
            shutil.rmtree(d, ignore_errors=True)
        js = [j for j in g["jumpers"] if j.get("layer") == "J"]
        self.assertEqual(len(js), 1)
        for k in ("source_trace_id", "from", "to", "a", "b", "len"):
            self.assertIn(k, js[0])
        self.assertEqual({js[0]["from"], js[0]["to"]}, {a["name"], b["name"]})
        self.assertEqual(g["pairs"], sum(len(v) - 1 for v in m["nets"].values()))
        # every other pair is unrouted: one jumper per missing join, nothing lost
        self.assertEqual(len(g["jumpers"]), g["pairs"])


@unittest.skipUnless(os.path.exists(fastghost.FASTROUTE), "fastroute not installed")
class FastrouteEndToEnd(unittest.TestCase):
    def test_route_mixed(self):
        g, m, ses = fastghost.route(common.MIXED, {}, "fastroute", 1, max_time=10)
        self.assertEqual(g["pairs"], sum(len(v) - 1 for v in m["nets"].values()))
        self.assertEqual(g["routed"] + len(g["jumpers"]), g["pairs"])
        json.dumps(g)


if __name__ == "__main__":
    unittest.main()
