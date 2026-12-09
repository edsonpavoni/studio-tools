#!/usr/bin/env python3
"""raio · tests/brass-1.5/make_plate_brass.py — cravado's viberater plate (v0.10, read only from
studio/cravado/projects/viberater/parts/plate/plate.svg) in BRASS 1.5 mm. Edson 2026-12-01 18:53: "now let's cut the same in brass 1.5mm".

Settings from the studio's records (research/materials.json):
  cut      Brass 1.6 mm CUT, verified Feb 2026 (studio/equipment/MACHINES.md + the .clb): 50 mm/s, 100 %, 30 kHz, wobble
           0.06 / 0.03, 80 passes; "pause every 40-50 passes to blow off brass dust". 1.5 is a touch thinner: 80 kept.
  engrave  Brass lid poem, proven (OW1, May 2026): fill 300 mm/s, 100 %, 100 ns, 3 passes, interval 0.03.
So three jobs, the sheet never moved between them:
  A  words + inside 40 + outline 40     then blow the dust off (air, brush), do not move the sheet
  B  inside 40 + outline 40             the piece should be free or nearly
  C  inside 5 + outline 5               fire again only if it is still held
    ~/.venvs/raio/bin/python make_plate_brass.py
"""
import re, sys, pathlib
import xml.etree.ElementTree as ET
HERE = pathlib.Path(__file__).resolve().parent
RAIO = HERE.parents[1]
sys.path.insert(0, str(RAIO))
from job import model  # noqa: E402

SVG = RAIO.parent / "cravado/projects/viberater/parts/plate/plate.svg"
NS = "{http://www.w3.org/2000/svg}"


def loops(g):
    out = []
    for p in g.iter(NS + "path"):
        for sub in re.findall(r"M([^MZ]+)Z", p.get("d")):
            pts = [tuple(float(v) for v in xy.split(",")) for xy in sub.replace("L", " ").split()]
            out.append([(x, -y) for x, y in pts])        # svg y is down, raio's is up (as cravado's make_raio.py)
    return out


G = {g.get("id"): loops(g) for g in ET.parse(SVG).getroot().iter(NS + "g")}
inner, outline = G["cut"][:-1], G["cut"][-1:]
MAT = {"name": "brass sheet", "thickness_mm": 1.5}
CUT = dict(power_pct=100, speed_mm_s=50, freq_khz=30, pulse_ns=200, wobble={"size_mm": 0.06, "step_mm": 0.03})
SETUP = ("BRASS 1.5 mm, flat and LIFTED off the bed, focus on the top face, air + extraction on. Sheet never moved between A, B, C. "
         "Settings: cut = Brass 1.6 verified Feb 2026 (50 mm/s 100 % 30 kHz wobble 0.06/0.03, 80 passes in two halves, dust "
         "blown between); words = OW1 brass poem (300 mm/s 100 % 100 ns, 3 passes, 0.03). No kerf compensation.")


def job(tag, passes, words, what, wobble="recipe"):
    cut = CUT if wobble == "recipe" else dict(CUT, wobble=wobble)
    L = []
    if words:
        L.append(model.new_layer("L1", "ENGRAVE_WORDS", 1, "fill", 100, 300, 40, 100, 3,
                                 fill={"interval_mm": 0.03, "angle_deg": 0, "angle_per_pass_deg": 0, "bidir": True,
                                       "cross": False, "even_odd": True},
                                 shapes=[model.polyline(l, True) for l in G["engrave"]]))
    L.append(model.new_layer("L2", "CUT_INSIDE", 2, "line", passes=passes, shapes=[model.polyline(l, True) for l in inner], **cut))
    L.append(model.new_layer("L3", "CUT_OUTLINE", 3, "line", passes=passes, shapes=[model.polyline(l, True) for l in outline], **cut))
    j = model.new_job(f"viberater-plate-brass-{tag}", L, notes=f"viberater plate v0.10 in brass, job {tag}: {what} " + SETUP,
                      material=MAT, source={"file": "studio/cravado/projects/viberater/parts/plate/plate.svg", "kind": "cravado",
                                            "make": "studio/raio/tests/brass-1.5/make_plate_brass.py"})
    model.save(j, HERE / f"plate-brass-{tag}.raio")


job("A", 40, True, "words, then inside + outline 40 passes each. Then blow the dust off without moving the sheet; fire B.")
job("B", 40, False, "inside + outline 40 more (80 in all). The piece should be free or nearly.")
job("C", 5, False, "5 more on everything, only if the piece is still held. Repeat as needed.")
# Edson 20:16, after A (40 passes, 73 min): "almost cut, a new cut file with less wobble so it can finish through".
# The trench is 0.06 wide already; a smaller circle keeps the beam on the bottom of it instead of the walls.
job("D", 10, False, "FINISH: 10 more on everything, wobble halved (0.03 / 0.015). Fire again until free.",
    wobble={"size_mm": 0.03, "step_mm": 0.015})
job("E", 50, False, "FINISH, no wobble: 50 plain passes down the middle of the trench (about the same dose as D, a third of the time). If D stalls.", wobble=None)
print("wrote plate-brass-A/B/C/D/E.raio")
