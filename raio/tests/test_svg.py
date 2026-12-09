#!/usr/bin/env python3
"""raio · tests/test_svg.py — part SVGs (job/svg.py, the disc session's format, 2026-11-09).

    ~/.venvs/raio/bin/python -m unittest studio/raio/tests/test_svg.py -v
"""
import os, sys, tempfile, unittest
from pathlib import Path

os.environ["RAIO_NO_USB"] = "1"
RAIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIO))

from job import svg  # noqa: E402


def part(body, w=20, h=10, extra=""):
    f = tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False)
    f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"{extra}>{body}</svg>')
    f.close()
    return f.name


class Svg(unittest.TestCase):
    def test_tone_groups_become_fill_layers_centred_and_flipped(self):
        p = part('<g id="tone-2"><path d="M0,0 L2,0 L2,1 Z"/></g><g id="tone-1"><path d="m10,5 h1 v1 h-1 z"/></g>'
                 '<g id="line"><path d="M0,10 L20,10"/></g>')
        j = svg.import_file(p)
        names = [L["name"] for L in j["layers"]]
        self.assertEqual(names, ["PART_REF", "TONE_1", "TONE_2", "LINE"])
        t2 = j["layers"][2]["shapes"][0]
        self.assertEqual(j["layers"][2]["mode"], "fill")
        self.assertEqual(t2["pts"][0], [-10.0, 5.0])         # SVG top-left → raio top-left (y up), viewBox centred
        self.assertTrue(t2["closed"])
        self.assertEqual(j["layers"][1]["shapes"][0]["pts"], [[0, 0], [1, 0], [1, -1], [0, -1]])
        self.assertEqual(j["layers"][3]["mode"], "line")

    def test_curves_flatten(self):
        loops = svg.path_loops("M0,0 C0,1 1,1 1,0 Q0.5,-1 0,0 Z", steps=4)
        self.assertEqual(len(loops[0][0]), 9)
        self.assertAlmostEqual(loops[0][0][4][0], 1.0)

    def test_refusals(self):
        for body, extra, word in (('<text>x</text>', "", "text"), ('<path d="M0,0 A1,1 0 0 1 2,2"/>', "", "command"),
                                  ('<g transform="scale(2)"><path d="M0,0 L1,1"/></g>', "", "transform")):
            with self.assertRaises(svg.SvgError) as e:
                svg.import_file(part(body, extra=extra))
            self.assertTrue(any(word in r for r in e.exception.reasons), e.exception.reasons)
        bad = part("<path d=\"M0,0 L1,1\"/>")
        Path(bad).write_text('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="10" viewBox="0 0 20 10"><path d="M0,0 L1,1"/></svg>')
        with self.assertRaises(svg.SvgError):
            svg.import_file(bad)                             # no mm unit
        with self.assertRaises(svg.SvgError):
            svg.import_file(part('<path d="M0,0 L1,1"/>', w=160, h=10))   # beyond the field


if __name__ == "__main__":
    unittest.main()
