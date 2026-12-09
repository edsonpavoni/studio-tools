#!/usr/bin/env python3
"""fits: make every round hole and pin print at its CAD size on the P2S, so the CAD in cravado stays true.

  ~/.venvs/dfm/bin/python dfm/fits.py show
  ~/.venvs/dfm/bin/python dfm/fits.py test LABEL [--material PLA] [--preset draft]    → slices the quick test, board Next
  ~/.venvs/dfm/bin/python dfm/fits.py record LABEL --holes 5=4.93 10=9.95 20=19.96 --pins 5=5.06 10=10.04 20=20.03
                                                [--feel press=7 snug=8 slide=10] [--material PLA] [--preset draft]

How (dfm/fit-test/RESEARCH.md):
- Bambu Studio already corrects round holes and pins at slice time ("auto circle contour-hole compensation").
  Its model is per filament: radius offset = coef_2·D + coef_3, clamped to [limit_min, limit_max], holes and
  pins separately (LayerRegion.cpp). Bambu measured it for its own filaments on the P2S. It is off by default.
- plate.py turns it on (--fit on, the default). A filament we measured gets its coef_3 and limits shifted by
  what the quick test found; any other filament runs on Bambu's numbers and the check says it is unmeasured.
- Two owners (Edson, 2026-10-21): cravado holds the part's true sizes and the design fit classes
  (press / snug / slide gaps). forno holds only what this printer, profile and spool need to print them true.
  The feel steps of the quick test move forno's correction (Bambu's manual offset), never the CAD.
Only round features standing on Z and under Ø50 are corrected; slots, squares and lying holes are not.
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FITS = HERE / "fits.json"

# fallback only: the design fit classes belong to cravado (studio/cravado/fits.py CLASSES)
FEEL = {"PLA": {"press": 0.05, "snug": 0.15, "slide": 0.30},
        "PETG": {"press": 0.10, "snug": 0.25, "slide": 0.40},
        "ASA": {"press": 0.10, "snug": 0.25, "slide": 0.40}}

# the quick test: what each numbered step is
PINS = [5.0, 10.0, 20.0]                                   # steps 1-3, calipered
HOLES = [5.0, 20.0]                                        # steps 4-5, calipered
FEEL_GAPS = [0.00, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40]     # steps 6-12: holes Ø10 + gap, tried with the Ø10 pin (step 2)


def load():
    """fits.json: one row per spool + preset ("label|preset"), only this printer's corrections"""
    try:
        return {k: v for k, v in json.loads(FITS.read_text()).items() if not k.startswith("_")}
    except Exception:
        return {}


def design_gaps(material):
    """the fit classes are the design's truth and live in cravado (CLASSES in studio/cravado/fits.py);
    forno only reads them to judge the feel test. FEEL is the fallback if cravado cannot be read."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("cravado_fits", HERE.parents[3] / "cravado" / "fits.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return mod.CLASSES.get(material) or mod.CLASSES["PLA"], "cravado"
    except Exception:
        return FEEL.get(material, FEEL["PLA"]), "fallback"


def key(label, preset):
    return f"{label}|{preset}"


def settings(label, material, preset, fit=True):
    """→ (process overrides, filament overrides, (level, text) for the checks, summary for the board)"""
    if not fit:
        return ({"enable_circle_compensation": "0"}, {}, ("warn", "fit: off (holes and pins print with the printer's own error)"),
                {"state": "off"})
    row = load().get(key(label, preset))
    proc = {"enable_circle_compensation": "1", "circle_compensation_manual_offset": "0"}
    if row:
        proc.update(row.get("process", {}))
        return (proc, row.get("filament", {}),
                ("ok", f"fit: {label} {preset} corrected from our test of {row['measured']} "
                       f"(hole {row['hole_err']:+.2f} pin {row['pin_err']:+.2f} before, feel offset {float(proc['circle_compensation_manual_offset']):+.2f})"),
                {"state": "measured", "label": label, "preset": preset, "measured": row["measured"]})
    return (proc, {},
            ("warn", f"fit: {label} {preset} not tested on this P2S: Bambu's factory correction only. "
                     f"Quick test if fits matter: fits.py test {label} --material {material} --preset {preset}"),
            {"state": "factory", "label": label, "preset": preset})


def base_coefs(material):
    """the filament profile's own compensation numbers (as plate.py loads them)"""
    sys.path.insert(0, str(HERE.parent))
    import p2s
    r = p2s._resolve(p2s._index("filament"), p2s.MATERIALS[material][0])
    return {k: float(r[k][0]) for k in ("hole_coef_3", "hole_limit_min", "hole_limit_max",
                                         "counter_coef_3", "counter_limit_min", "counter_limit_max")}


def pairs(items):
    return {float(a): float(b) for a, b in (s.split("=") for s in items)}


def record(a):
    holes, pins = pairs(a.holes), pairs(a.pins)
    he = sum(m - d for d, m in holes.items()) / len(holes)       # diameter error, + = too big
    pe = sum(m - d for d, m in pins.items()) / len(pins)
    rows = load()
    old = rows.get(key(a.label, a.preset), {}).get("filament", {})
    b = base_coefs(a.material)
    cur = {k: float(old[k][0]) if k in old else v for k, v in b.items()}
    dh, dp = -he / 2, -pe / 2                                     # radius: a hole too small opens up, a pin too big closes in
    new = {"hole_coef_3": cur["hole_coef_3"] + dh, "hole_limit_min": cur["hole_limit_min"] + dh, "hole_limit_max": cur["hole_limit_max"] + dh,
           "counter_coef_3": cur["counter_coef_3"] + dp, "counter_limit_min": cur["counter_limit_min"] + dp, "counter_limit_max": cur["counter_limit_max"] + dp}
    row = {"material": a.material, "measured": time.strftime("%Y-%m-%d"), "hole_err": round(he, 3), "pin_err": round(pe, 3),
           "holes": holes, "pins": pins, "filament": {k: [f"{v:.4f}"] for k, v in new.items()}}
    if a.feel:
        # the CAD gap at which each feel happened vs the gap cravado designs for it. The manual offset loosens by
        # 2·m in diameter (pins −m, holes +m), so m = (gap that felt snug − designed snug gap) / 2, averaged.
        steps = {k: int(v) for k, v in (s.split("=") for s in a.feel)}
        got = {k: FEEL_GAPS[n - 6] for k, n in steps.items()}
        want, src = design_gaps(a.material)
        prev = float(rows.get(key(a.label, a.preset), {}).get("process", {}).get("circle_compensation_manual_offset", 0))
        m = prev + sum(got[k] - want[k] for k in got) / len(got) / 2     # the test itself printed with prev on
        row.update(feel_steps=steps, feel_found=got, feel_design=want, feel_design_from=src,
                   process={"circle_compensation_manual_offset": f"{m:.3f}"})
        print(f"feel: {got} vs designed {want} ({src}) → manual offset {m:+.3f}")
    rows[key(a.label, a.preset)] = row
    FITS.write_text(json.dumps(rows, indent=1))
    print(f"{a.label} {a.preset}: holes {he:+.3f} mm, pins {pe:+.3f} mm (diameter) → coef_3 hole {dh:+.3f}, pin {dp:+.3f} (radius)")
    if max(abs(m - d - he) for d, m in holes.items()) > 0.06 or max(abs(m - d - pe) for d, m in pins.items()) > 0.06:
        print("⚠ the error changes with the size by more than 0.06 mm: Bambu's slope may not fit this filament; tell the print session")


def coupon():
    """two small cards from make_fit_test's pieces → dfm/fit-test/quick-*.stl"""
    sys.path.insert(0, str(HERE / "fit-test"))
    import make_fit_test as M
    T = 1.2
    pins = M.card(3, 26, 30, T, 3, pad=lambda i: PINS[i] + 4,
                  add=lambda i, x, y: [M.cyl(PINS[i], 6.0, T, x, y), M.cone(PINS[i], PINS[i] - 0.6, 0.3, T + 6.0, x, y)])
    holes = HOLES + [10 + g for g in FEEL_GAPS]
    H = 5.0
    hcard = M.card(5, 26, 32, H, len(holes), pad=lambda i: holes[i] + 4.8, first=4,
                   cut=lambda i, x, y: M.through(holes[i], H, x, y))
    out = {}
    for name, m in (("quick-pins", pins), ("quick-holes", hcard)):
        assert m.is_watertight, name
        p = HERE / "fit-test" / f"{name}.stl"
        m.export(p)
        out[name] = p
    return out


def test(a):
    stls = coupon()
    cmd = [sys.executable, str(HERE / "plate.py"), f"tolerance-{a.label}", *map(str, stls.values()),
           "--preset", a.preset, "--material", a.material, "--filament", a.label, "--fit", "on",
           "--budget", "25", "--for", f"tolerance test for {a.label} ({a.preset})"]
    if a.slot:
        cmd += ["--slot", a.slot]
    subprocess.run(cmd)
    print("\nAfter the print, caliper and tell the session:\n"
          f"  steps 1-3 pins Ø{', '.join(map(str, PINS))}: outside diameter, mid-height\n"
          f"  steps 4-5 holes Ø{', '.join(map(str, HOLES))}: inside diameter, mid-depth\n"
          "  steps 6-12: holes Ø10.00 10.05 10.10 10.15 10.20 10.30 10.40 with the Ø10 pin (step 2):\n"
          "  the first that goes in only with force (press), by hand and holds (snug), turns freely (slide)")


def show(a):
    rows = load()
    if not rows:
        print("no spool tested yet: every print uses Bambu's factory correction")
    for k, r in rows.items():
        print(f"{k:32s} tested {r['measured']}  hole {r['hole_err']:+.2f} pin {r['pin_err']:+.2f}  "
              f"feel offset {r.get('process', {}).get('circle_compensation_manual_offset', '—')}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show")
    for name in ("test", "record"):
        s = sub.add_parser(name)
        s.add_argument("label"); s.add_argument("--material", default="PLA"); s.add_argument("--preset", default="draft")
        if name == "test":
            s.add_argument("--slot")
        else:
            s.add_argument("--holes", nargs="+", required=True); s.add_argument("--pins", nargs="+", required=True)
            s.add_argument("--feel", nargs="*")
    a = ap.parse_args()
    {"show": show, "test": test, "record": record}[a.cmd](a)
