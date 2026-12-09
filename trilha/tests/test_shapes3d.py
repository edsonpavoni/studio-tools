"""shapes3d.py, the fork's ladder (FORK.md), in process: every rank from a fixture with no network
(studio = a cravado stub, maker = a stub URL, kicad = a stub serving a STEP from module3d/cache,
composed = pd-trigger's cached build, lcsc / tscircuit = what circuit.json carries, box = the card or
the footprint), card -> component matching (the map first, identity.match next), one bad rung
costing only its part, the honest box in the footprint frame, asks (validation, board scope,
concurrency), /check-model's verdict, apply_report, and a board with no cards = what live trilha
draws. shapes3d's LIB / ASKS / CRAVADO / KICAD_RAW point at a temp dir for every test."""

import json
import os
import shutil
import subprocess
import threading
import unittest
from unittest import mock

import common
import common3d as C
import shapes3d

setUpModule = common.quiet

NODE = shapes3d.find_node()
HAS_CONVERTER = bool(NODE) and os.path.isdir(os.path.join(C.HERE, "node_modules", "circuit-json-to-gltf"))
HAS_OCCT = bool(NODE) and os.path.isdir(os.path.join(C.HERE, "node_modules", "occt-import-js"))


def _ranks(parts):
    return {n: p["rank"] for n, p in parts.items()}


class Base(unittest.TestCase):
    copy = ()

    def setUp(self):
        self.real = C.RealHashes()
        self.root, self.lib, self.asks = C.scratch_lib(self.copy)
        self.stub = C.Stub()
        self.restore = C.point_shapes3d(shapes3d, self.lib, self.asks, cravado=self.stub.url,
                                        kicad=self.stub.url + "/kicad/")
        self.boards = []

    def tearDown(self):
        self.restore()
        self.stub.close()
        shutil.rmtree(self.root, ignore_errors=True)
        for r in self.boards:
            shutil.rmtree(r, ignore_errors=True)
        self.assertEqual(self.real.changed(), [], "a test wrote a real file")
        self.assertEqual(self.stub.posts, [], "a test POSTed to a stub (cravado is GET only)")

    def board(self, parts, files=None):
        root, cj = C.board_dir(C.board(parts), files=files)
        self.boards.append(root)
        return cj, os.path.dirname(os.path.dirname(os.path.dirname(cj)))


# ------------------------------------------------------------------ matching

class Matching(Base):
    def test_identity_match_mpn_lcsc_text(self):
        C.write_card(self.lib, "by-mpn", identity={"match": {"mpn": ["SN65HVD230"]}})
        C.write_card(self.lib, "by-lcsc", identity={"match": {"lcsc": ["C12345"]}})
        C.write_card(self.lib, "by-text", identity={"match": {"text": ["CAN Board"]}})
        cards = shapes3d.load_cards()
        m = lambda **src: shapes3d.match_card(cards, src)[0]
        self.assertEqual(m(manufacturer_part_number="SN65HVD230"), "by-mpn")
        self.assertEqual(m(manufacturer_part_number="SN65HVD230 module"), "by-mpn")       # prefix + a word break
        self.assertIsNone(m(manufacturer_part_number="SN65HVD2301"))                       # not a prefix of a longer MPN
        self.assertEqual(m(supplier_part_numbers={"jlcpcb": ["C12345"]}), "by-lcsc")
        self.assertEqual(m(manufacturer_part_number="Waveshare CAN Board v2"), "by-text")
        self.assertIsNone(m(manufacturer_part_number="nothing like it"))

    def test_empty_strings_never_match(self):
        C.write_card(self.lib, "blank", identity={"match": {"mpn": [""], "lcsc": [""], "text": [""]}})
        cards = shapes3d.load_cards()
        self.assertEqual(shapes3d.match_card(cards, {})[0], None)
        self.assertEqual(shapes3d.match_card(cards, {"manufacturer_part_number": ""})[0], None)

    def test_map_first_then_identity(self):
        C.write_card(self.lib, "a-mapped", box={"w": {"v": 5, "src": "measured"}})
        C.write_card(self.lib, "b-matched", identity={"match": {"mpn": ["X1"]}})
        cj, proj = self.board([{"name": "U1", "mpn": "X1", "pads": C.two_pads(0, 0)},
                               {"name": "U2", "mpn": "X1", "pads": C.two_pads(10, 0)},
                               {"name": "U3", "mpn": "X1", "pads": C.two_pads(20, 0)}],
                              files={"parts3d.map.json": {"_": "note", "U1": {"card": "a-mapped"},
                                                          "U3": {"card": "gone"}}})
        _, parts, _ = shapes3d.resolve(cj, proj, offline=True)
        self.assertEqual((parts["U1"]["card"], parts["U1"]["matched"]), ("a-mapped", "parts3d.map.json"))
        self.assertEqual((parts["U2"]["card"], parts["U2"]["matched"]), ("b-matched", "mpn X1"))
        self.assertIsNone(parts["U3"]["card"])                      # the map names a card that is not there
        self.assertIn("not in library", parts["U3"]["matched"])

    def test_card_ids_are_their_folders(self):
        """check_model and composed_file find a card by its folder; load_cards keys by its id: they must agree"""
        for d in sorted(os.listdir(C.LIB)):
            p = os.path.join(C.LIB, d, "card.json")
            if os.path.isfile(p):
                self.assertEqual(json.load(open(p)).get("id", d), d, p)


# ------------------------------------------------------------------ the ladder, rank by rank

@unittest.skipUnless(HAS_OCCT, "needs node + occt-import-js (npm i --ignore-scripts)")
class Ladder(Base):
    copy = ("pd-trigger",)

    def setUp(self):
        super().setUp()
        # pd-trigger's composed build is keyed by its asks: the real ones, copied, so the cached build answers
        shutil.copyfile(os.path.join(C.HERE, "asks.json"), self.asks)
        self.stub.files.update({"/parts/t-shelf/model.stl": C.box_stl(3, 2, 1),
                                "/maker/body.stl": C.box_stl(4, 2, 1.5),
                                "/kicad/" + C.KICAD_REL: open(C.KICAD_FILE, "rb").read()})
        C.write_card(self.lib, "t-studio", cravado="t-shelf", identity={"match": {"mpn": ["ST-1"]}})
        C.write_card(self.lib, "t-maker", identity={"match": {"mpn": ["MK-1"]}},
                     model={"rank": "maker", "url": self.stub.url + "/maker/body.stl", "licence": "test",
                            "cad": {"model_board_normal_direction": "z+"}})
        C.write_card(self.lib, "t-kicad", identity={"match": {"mpn": ["KC-1"]}},
                     model={"rank": "kicad", "kicad": C.KICAD_REL, "cad": {"model_board_normal_direction": "z+"}})
        C.write_card(self.lib, "t-box", identity={"match": {"mpn": ["BX-1"]}},
                     box={"w": {"v": 7, "src": "measured"}, "h": {"v": 3, "src": "datasheet"}})
        self.parts = [
            {"name": "U_ST", "mpn": "ST-1", "pads": C.two_pads(-20, 0)},
            {"name": "U_MK", "mpn": "MK-1", "pads": C.two_pads(-10, 0)},
            {"name": "U_KC", "mpn": "KC-1", "pads": C.two_pads(0, 0)},
            {"name": "U_PD", "mpn": "", "pads": [(5, 10, ["pin1"], False), (7.54, 10, ["pin2"], False)]},
            {"name": "U_LC", "lcsc": "C25804", "pads": C.two_pads(10, 0),
             "cad": {"model_obj_url": "https://modelcdn.tscircuit.com/easyeda_models/assets/C25804.obj"}},
            {"name": "U_TS", "pads": C.two_pads(20, 0), "cad": {"footprinter_string": "0603"}},
            {"name": "U_BX", "mpn": "BX-1", "pads": C.two_pads(0, -10, smd=False, dx=2.54)},
            {"name": "U_NO", "pads": C.two_pads(10, -10)},
        ]

    def test_every_rank(self):
        cj, proj = self.board(self.parts, files={"parts3d.map.json": {"U_PD": {"card": "pd-trigger"}}})
        tmp, parts, plan = shapes3d.resolve(cj, proj, offline=False)
        self.assertEqual(_ranks(parts), {"U_ST": "studio", "U_MK": "maker", "U_KC": "kicad", "U_PD": "composed",
                                         "U_LC": "lcsc", "U_TS": "tscircuit", "U_BX": "box", "U_NO": "box"})
        cads = {c["name"]: c["cad"] for c in shapes3d.components(tmp)}
        for n in ("U_ST", "U_MK", "U_KC", "U_PD"):
            self.assertTrue(os.path.isfile(cads[n]["model_stl_url"]), n)          # a normalized STL on disk
            self.assertTrue(cads[n]["model_stl_url"].startswith(os.path.join(proj, "models3d")), n)
            self.assertNotIn("footprinter_string", cads[n])
            self.assertNotIn("size", cads[n])                                    # never rescaled
            self.assertEqual(plan[n]["rank"], parts[n]["rank"])
        self.assertTrue(parts["U_ST"]["checked"])                                # the shelf part is measured
        self.assertEqual(parts["U_ST"]["cravado"], "t-shelf")
        self.assertIn("model_obj_url", cads["U_LC"])                             # lcsc: circuit.json's own, untouched
        self.assertEqual(cads["U_TS"]["footprinter_string"], "0603")
        self.assertEqual(parts["U_BX"]["box"]["w"], {"v": 7, "src": "measured"})
        self.assertEqual(parts["U_BX"]["box"]["z"]["src"], "assumed")             # the card says nothing: footprint's
        self.assertEqual(parts["U_NO"]["box"]["w"]["src"], "assumed")
        # composed: the cached build was found in the SCRATCH library, its paths rebased there
        self.assertTrue(parts["U_PD"]["url"].startswith("/library/pd-trigger/composed/"))
        self.assertTrue(parts["U_PD"]["dims"])
        self.assertEqual(parts["U_PD"]["fit"]["pins"], 2)
        # the fetches went to the stubs, once each; the board's circuit.json is never written
        self.assertIn("/parts/t-shelf/model.stl", self.stub.hits)
        self.assertEqual(self.stub.hits.count("/maker/body.stl"), 1)
        self.assertEqual(json.load(open(cj)), C.board(self.parts))

    def test_offline_from_cache_then_cache_empty(self):
        cj, proj = self.board(self.parts[:3])
        shapes3d.resolve(cj, proj, offline=False)                        # fills models3d/
        n = len(self.stub.hits)
        shapes3d._cravado_seen.clear()
        _, parts, _ = shapes3d.resolve(cj, proj, offline=True)
        self.assertEqual(len(self.stub.hits), n)                         # offline: no request at all
        self.assertEqual(_ranks(parts), {"U_ST": "studio", "U_MK": "maker", "U_KC": "kicad"})
        shutil.rmtree(os.path.join(proj, "models3d"))
        shapes3d._cravado_seen.clear()
        _, parts, _ = shapes3d.resolve(cj, proj, offline=True)           # nothing cached: boxes, with why
        self.assertEqual(set(_ranks(parts).values()), {"box"})
        self.assertIn("not cached", parts["U_MK"]["why"])

    def test_cravado_down_falls_to_the_next_rung(self):
        C.write_card(self.lib, "t-studio", cravado="t-shelf", identity={"match": {"mpn": ["ST-1"]}},
                     model={"kicad": C.KICAD_REL, "cad": {"model_board_normal_direction": "z+"}})
        shapes3d.CRAVADO = C.DEAD.rstrip("/")
        cj, proj = self.board(self.parts[:1])
        _, parts, _ = shapes3d.resolve(cj, proj, offline=False)
        self.assertEqual(parts["U_ST"]["rank"], "kicad")
        self.assertIn("cravado t-shelf not reachable", parts["U_ST"]["why"])

    def test_cravado_html_200_is_not_a_model(self):
        self.stub.files["/parts/t-shelf/model.stl"] = b"<html>" + b"x" * 400 + b"</html>"
        cj, proj = self.board(self.parts[:1])
        _, parts, _ = shapes3d.resolve(cj, proj, offline=False)
        self.assertEqual(parts["U_ST"]["rank"], "box")

    def test_failed_fetch_is_not_retried_at_once(self):
        C.write_card(self.lib, "t-maker", identity={"match": {"mpn": ["MK-1"]}},
                     model={"url": self.stub.url + "/maker/missing.stl"})
        cj, proj = self.board(self.parts[1:2])
        for _ in range(3):
            _, parts, _ = shapes3d.resolve(cj, proj, offline=False)
        self.assertEqual(parts["U_MK"]["rank"], "box")
        self.assertEqual(self.stub.hits.count("/maker/missing.stl"), 1)

    def test_one_bad_part_never_costs_the_others(self):
        self.stub.files["/maker/body.stl"] = b"solid not really an stl at all\n" * 3
        cj, proj = self.board(self.parts)
        _, parts, _ = shapes3d.resolve(cj, proj, offline=False)
        self.assertEqual(parts["U_MK"]["rank"], "box")
        self.assertEqual((parts["U_ST"]["rank"], parts["U_KC"]["rank"]), ("studio", "kicad"))
        # a rung that RAISES (a timeout in a script, a missing file) is a note too
        real = shapes3d.normalize

        def boom(src, fmt, cad, cache, tag):
            if tag == "t-kicad":
                raise subprocess.TimeoutExpired("node", 180)
            return real(src, fmt, cad, cache, tag)
        with mock.patch.object(shapes3d, "normalize", boom):
            _, parts, _ = shapes3d.resolve(cj, proj, offline=True)
        self.assertEqual(parts["U_KC"]["rank"], "box")
        self.assertIn("kicad rung failed: TimeoutExpired", parts["U_KC"]["why"])
        self.assertEqual(parts["U_ST"]["rank"], "studio")

    def test_placement_failure_restores_the_cad(self):
        cj, proj = self.board(self.parts[2:3] + self.parts[5:6])
        real = shapes3d.place

        def bad(comp, info, entry):
            if info is not None:                # the model's placement, not the box's
                raise ZeroDivisionError("x")
            return real(comp, info, entry)
        with mock.patch.object(shapes3d, "place", bad):
            tmp, parts, plan = shapes3d.resolve(cj, proj, offline=False)
        self.assertEqual((parts["U_KC"]["rank"], parts["U_TS"]["rank"]), ("box", "tscircuit"))
        self.assertIn("placement failed", parts["U_KC"]["why"])
        cad = {c["name"]: c["cad"] for c in shapes3d.components(tmp)}["U_KC"]
        self.assertNotIn("model_stl_url", cad)


# ------------------------------------------------------------------ the honest box

class Box(Base):
    def test_footprint_box_is_in_the_footprint_frame(self):
        """pcb_component width/height are the BOARD frame; turned by box_rot the box must cover its pads"""
        for rot in (0, 90, 180, 270):
            pads = [(0, -5, ["pin1"], False), (0, 5, ["pin2"], False)] if rot % 180 else \
                   [(-5, 0, ["pin1"], False), (5, 0, ["pin2"], False)]
            w, h = (2, 12) if rot % 180 else (12, 2)
            cj, proj = self.board([{"name": "D1", "pads": pads, "w": w, "h": h, "rot": rot}],
                                  files={"parts3d.map.json": {"D1": {"offset": [0, 0, 0]}}})
            _, parts, _ = shapes3d.resolve(cj, proj, offline=True)
            p = parts["D1"]
            bw, bh = p["box"]["w"]["v"], p["box"]["h"]["v"]
            if round(p["box_rot"]) % 180 == 90:
                bw, bh = bh, bw
            self.assertEqual((bw, bh), (w, h), "rot %d" % rot)

    def test_no_card_box_drawn_as_live(self):
        """no card, no map entry: no box_at / box_rot, so the view and /assembly3d use the footprint's own
        centre and live's turn rule; the footprint box (footprint frame) turned by that rule = the outline"""
        cj, proj = self.board([{"name": "J1", "pads": [(0, -5, ["pin1"], False), (0, -2.46, ["pin2"], False)],
                                "w": 4.85, "h": 10.3, "rot": 90}])
        _, parts, _ = shapes3d.resolve(cj, proj, offline=True)
        p = parts["J1"]
        self.assertNotIn("box_at", p)
        self.assertNotIn("box_rot", p)
        w, h = p["box"]["w"]["v"], p["box"]["h"]["v"]
        rot = 0 if (w >= h) == (4.85 >= 10.3) else 90                     # view3d.js / assembly(): live's rule
        self.assertEqual((w, h) if rot == 0 else (h, w), (4.85, 10.3))

    def test_no_models3d_folder_without_cards_or_map(self):
        cj, proj = self.board([{"name": "R1", "pads": C.two_pads(0, 0), "cad": {"footprinter_string": "0603"}}])
        shapes3d.resolve(cj, proj, offline=True)
        self.assertFalse(os.path.exists(os.path.join(proj, "models3d")))


# ------------------------------------------------------------------ asks

class Asks(Base):
    def test_add_ask_and_the_box_takes_it(self):
        C.write_card(self.lib, "bx", identity={"match": {"mpn": ["BX-1"]}}, box={"w": {"v": 7, "src": "assumed"}})
        cj, proj = self.board([{"name": "U1", "mpn": "BX-1", "pads": C.two_pads(0, 0)},
                               {"name": "U2", "pads": C.two_pads(5, 0)}])
        a = shapes3d.add_ask({"part": "U1", "card": "bx", "dim": "w", "value": "7.25", "unit": "mm", "note": " calipers "}, cj)
        self.assertEqual((a["id"], a["value"], a["note"], a["sent"]), ("A1", 7.25, "calipers", False))
        shapes3d.add_ask({"part": "U2", "card": None, "dim": "z", "value": 4}, cj)
        _, parts, _ = shapes3d.resolve(cj, proj, offline=True)
        self.assertEqual((parts["U1"]["box"]["w"]["v"], parts["U1"]["box"]["w"]["src"]), (7.25, "measured"))
        self.assertEqual(parts["U2"]["box"]["z"]["v"], 4)
        self.assertEqual([x["id"] for x in parts["U1"]["asks"]], ["A1"])
        # the same part NAME on another board does not take U2's number; the same CARD does take U1's
        cj2, proj2 = self.board([{"name": "U2", "pads": C.two_pads(0, 0)},
                                 {"name": "U9", "mpn": "BX-1", "pads": C.two_pads(5, 0)}])
        _, p2, _ = shapes3d.resolve(cj2, proj2, offline=True)
        self.assertEqual(p2["U2"]["box"]["z"]["src"], "assumed")
        self.assertEqual(p2["U2"]["asks"], [])
        self.assertEqual(p2["U9"]["box"]["w"]["v"], 7.25)

    def test_add_ask_refuses(self):
        for bad in ({"dim": "w", "value": 0}, {"dim": "w", "value": -1}, {"dim": "", "value": 3},
                    {"dim": "w", "value": "x"}, {"dim": "w", "value": 3, "unit": "in"},
                    {"dim": "standoff", "value": -51}, {"dim": "w", "value": 2001}, ["not", "a", "dict"]):
            with self.assertRaises(ValueError, msg=bad):
                shapes3d.add_ask(bad, None)
        self.assertEqual(shapes3d.add_ask({"dim": "usb_overhang", "value": 0}, None)["value"], 0)   # module dims: 0 ok
        self.assertEqual(len(json.load(open(self.asks))), 1)

    def test_concurrent_asks_get_unique_ids(self):
        errs = []

        def one(i):
            try:
                shapes3d.add_ask({"part": "U%d" % i, "dim": "w", "value": 1 + i}, None)
            except Exception as e:      # noqa: BLE001
                errs.append(e)
        ts = [threading.Thread(target=one, args=(i,)) for i in range(24)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        a = json.load(open(self.asks))
        self.assertEqual(errs, [])
        self.assertEqual(len(a), 24)
        self.assertEqual(len({x["id"] for x in a}), 24)
        self.assertFalse([f for f in os.listdir(self.root) if f.endswith(".tmp")])

    def test_cravado_plan_is_what_would_be_sent(self):
        C.write_card(self.lib, "shelf", cravado="sh-1", cravado_dims={"w": "width"})
        C.write_card(self.lib, "new", box={"w": {"v": 3, "src": "assumed"}}, links=[{"url": "https://x.example/p"}])
        a1 = shapes3d.add_ask({"part": "U1", "card": "shelf", "dim": "w", "value": 5}, None)
        a2 = shapes3d.add_ask({"part": "U2", "card": "new", "dim": "z", "value": 2}, None)
        reqs, skipped = shapes3d.cravado_plan([a1["id"], a2["id"], "A99"])
        self.assertEqual(skipped, [{"id": "A99", "why": "no such ask"}])
        self.assertEqual([r["url"].rsplit("/", 1)[-1] for r in reqs], ["measure", "newpart", "solve"])
        self.assertEqual((reqs[0]["body"]["part"], reqs[0]["body"]["dim"]), ("sh-1", "width"))
        self.assertIn("MEASURED z", reqs[1]["body"]["notes"])
        self.assertEqual(self.stub.hits, [])                        # a plan sends nothing


# ------------------------------------------------------------------ Edson's look

class CheckModel(Base):
    def test_verdict_written_atomically(self):
        C.write_card(self.lib, "xi", model={"url": "u", "checked_against": {"verdict": "close", "by": "agent"}})
        ca = shapes3d.check_model("xi", "wrong", "USB on the wrong end")
        c = json.load(open(os.path.join(self.lib, "xi", "card.json")))
        self.assertEqual(c["model"]["checked_against"]["edson"]["verdict"], "wrong")
        self.assertEqual(c["model"]["url"], "u")                    # the rest of the card kept
        self.assertEqual(len(ca["history"]), 1)
        self.assertFalse(shapes3d._checked(c, "maker"))             # Edson's word beats the agent's
        shapes3d.check_model("xi", "right", "")
        c = json.load(open(os.path.join(self.lib, "xi", "card.json")))
        self.assertTrue(shapes3d._checked(c, "maker"))
        self.assertEqual(len(c["model"]["checked_against"]["history"]), 2)
        self.assertEqual(sorted(os.listdir(os.path.join(self.lib, "xi"))), ["card.json"])   # no temp left

    def test_refuses_traversal_and_bad_verdicts(self):
        C.write_card(self.lib, "xi")
        outside = os.path.join(self.root, "card.json")
        json.dump({"id": "outside"}, open(outside, "w"))
        for cid in ("..", ".", "", "../library/xi", "xi/../xi", "/etc", "xi/", "..%2fxi", None, "a" * 300 + "/.."):
            with self.assertRaises(ValueError, msg=cid):
                shapes3d.check_model(cid, "right", "")
        with self.assertRaises(ValueError):
            shapes3d.check_model("xi", "maybe", "")
        self.assertEqual(json.load(open(outside)), {"id": "outside"})


# ------------------------------------------------------------------ what the converter really drew

class Report(unittest.TestCase):
    def test_apply_report(self):
        parts = {n: {"rank": r, "url": "u"} for n, r in
                 (("A", "maker"), ("B", "lcsc"), ("C", "tscircuit"), ("D", "box"), ("E", "kicad"))}
        shapes3d.apply_report(parts, {"A": {"url": "/m/a.stl", "mesh": True},
                                      "B": {"url": None, "mesh": True},          # stripped: the footprint body
                                      "C": {"url": None, "mesh": True},
                                      "E": {"url": "/k.step", "mesh": False}})
        self.assertEqual(_ranks(parts), {"A": "maker", "B": "tscircuit", "C": "tscircuit", "D": "box", "E": "box"})
        before = {n: dict(p) for n, p in parts.items()}
        shapes3d.apply_report(parts, None)                          # an old stats file: nothing changes
        self.assertEqual(parts, before)


# ------------------------------------------------------------------ a board with no cards = live trilha

class NoCards(Base):
    """the real merge invariant: the REAL library (a scratch copy of every card) on boards none of its
    cards are meant for. Nothing may match by identity.match, nothing is injected, no models3d/."""

    def setUp(self):
        super().setUp()
        shutil.rmtree(self.lib)
        shutil.copytree(C.LIB, self.lib)

    def test_nothing_injected(self):
        """smd-test and The Source pcb-v3 (the board that was cut): no card is theirs, so the temp copy IS the
        circuit and no models3d/ appears. ss-rev1/2: only U1 (the XIAO, by its MPN), as designed."""
        want = {common.SMD_TEST: {}}
        for b, w in (("the-source-pcb-v3", {}), ("ss-rev1", {"U1": "xiao-esp32s3"}), ("ss-rev2", {"U1": "xiao-esp32s3"})):
            want[os.path.join(C.SANDBOX, b, "dist", "index", "circuit.json")] = w
        for cj, w in want.items():
            if not os.path.exists(cj):
                continue
            root, cjp = common.board_dir(cj, name="nocards")
            self.boards.append(root)
            tmp, parts, plan = shapes3d.resolve(cjp, os.path.join(root, "nocards"), offline=True)
            self.assertEqual({n: p["card"] for n, p in parts.items() if p["card"]}, w, cj)
            if not w:
                self.assertEqual(tmp, json.load(open(cj)), cj)      # the temp copy IS the circuit
                self.assertFalse(os.path.exists(os.path.join(root, "nocards", "models3d")), cj)

    @unittest.skipUnless(HAS_CONVERTER, "needs node + circuit-json-to-gltf")
    def test_parts_glb_same_bodies_as_live(self):
        """the fork's parts_glb on smd-test with an empty library draws the parts the live converter drew
        (tests/fixtures/smd-test.glb, made by live trilha) and answers /parts3d's old fields"""
        import server
        root, cjp = common.board_dir(common.SMD_TEST, name="smd-test")
        self.boards.append(root)
        with mock.patch.dict(os.environ, {"OFFLINE": "1"}):
            p, note, parts = server.parts_glb(server.Board(cjp), want_parts=True)
        self.assertTrue(p and os.path.exists(p), note)
        got = set(shapes3d.glb_parts(p))
        want = set(shapes3d.glb_parts(os.path.join(common.FIXTURES, "smd-test.glb")))
        self.assertEqual(got, want)
        self.assertEqual(set(parts), {c["name"] for c in shapes3d.components(json.load(open(cjp))) if c["name"]})
        p2, note2 = server.parts_glb(server.Board(cjp))             # the old two-value call still works
        self.assertEqual((p2, note2), (p, "cached"))


if __name__ == "__main__":
    unittest.main()
