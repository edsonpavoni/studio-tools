#!/usr/bin/env python3
"""plate: slice a set of parts as one P2S plate, run the print checks, and put it on the board as "Next".

  ~/.venvs/dfm/bin/python dfm/plate.py NAME part.stl part2.stl:8 ... [--preset draft|standard]
      [--set key=value ...] [--supports] [--budget MIN] [--slot A2] [--material PLA]
      [--for "who asked"] [--label "text shown per part" ...] [--no-board]
      [--filament LABEL] [--fit on|off]

  part.stl:8 = eight copies. Parts print exactly as their STL lies (the arranger only moves and
  turns them on the bed). Writes slices/<time>_<NAME>_<MAT>/ with the .gcode.3mf, result.json,
  plate.png and check.json, then board/next.json. Exit code 1 if a check fails.

Checks (see dfm/README.md for why each exists):
  cravado      before slicing: a part listed in a cravado assembly must read green at
               :8874/api/assembly and stamped (stamp == ledger_hash); else refuse (PROTOCOL.md rules, 18 = stamp)
  gate         P2S start G-code, Textured PEI, AMS load (same as `p2s.py send`)
  one plate    the arranger must not split the parts onto a second plate
  mesh         watertight, fits the 256 mm bed, sits flat on the plate
  supports     each part sliced alone with tree supports on: any support time = it needs supports;
               the downward faces (overhangs) are listed with their height so you can see where
  gap fill     gap infill above 10 % of the time = walls that are not whole multiples of the 0.42 line
  slender      height over the narrowest footprint width: warn past 8:1, fail past 12:1 (the top sways)
  budget       plate time against --budget minutes
  fit          round holes and pins corrected to their CAD size (dfm/fits.py); says if the filament is unmeasured
"""
import shutil, argparse, json, re, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import p2s  # noqa: E402
import fits  # noqa: E402

BED = 256.0
LINE = 0.42
PRESETS = {
    "draft": {"layer_height": "0.28", "wall_loops": "2", "sparse_infill_density": "10%",
              "top_shell_layers": "3", "bottom_shell_layers": "3", "enable_support": "0"},
    "standard": {"wall_loops": "2", "sparse_infill_density": "15%", "enable_support": "0"},
}
SUPPORTS = {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1"}
PROBE = {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "0"}


def slice_models(out, process, models, name, arrange=True):
    """Run the Bambu CLI on models (list of paths, repeats allowed). Returns (3mf path, result dict, stderr)."""
    p2s.flatten("process", p2s.PROCESS, out / "process.json", {"curr_bed_type": "Textured PEI Plate", **process})
    result = out / f"{name}.gcode.3mf"
    (out / "result.json").unlink(missing_ok=True)
    # 2026-12-01: since macOS 25.6 the CLI aborts when it opens OpenGL for plate thumbnails (every export from bare
    # STLs, and any --arrange). project3mf hands it a project that already carries thumbnails, with the parts placed
    # by our own layout (order kept, never turned), so the CLI reuses them and never opens OpenGL. `arrange` is moot.
    import project3mf
    src = project3mf.build(models, out / "input.3mf", settings_dir=out)
    r = subprocess.run([str(p2s.STUDIO_CLI), "--load-settings", f"{out / 'machine.json'};{out / 'process.json'}",
                        "--load-filaments", str(out / "filament.json"), "--arrange", "0", "--slice", "0",
                        "--outputdir", str(out), "--export-3mf", result.name, str(src)],
                       capture_output=True, text=True)
    try:
        res = json.loads((out / "result.json").read_text())
    except Exception:
        res = {}
    return result, res, (r.stderr or r.stdout)[-800:]


def plate_numbers(res):
    plates = res.get("sliced_plates") or []
    secs = sum(p.get("total_predication", 0) for p in plates)
    grams = sum(f.get("total_used_g", 0) for p in plates for f in p.get("filaments", []))
    feats = {}
    for p in plates:
        for k, v in (p.get("feature_type_times") or {}).items():
            feats[k] = feats.get(k, 0) + v
    return secs, grams, feats


def mesh_check(path):
    import numpy as np, trimesh
    m = trimesh.load(path, force="mesh")
    out = {"watertight": bool(m.is_watertight), "size": [round(float(x), 1) for x in m.extents]}
    lo = m.bounds[0]
    # turned on the bed: the arranger lays a 257 mm base diagonally (2026-11-02), so try the footprint at every degree
    xy = m.vertices[:, :2]
    turns = np.radians(np.arange(0, 90))
    ext = [np.ptp(xy @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]), axis=0) for t in turns]
    out["fits"] = bool(m.extents[2] <= BED and any(e[0] <= BED and e[1] <= BED for e in ext))
    z0 = lo[2]
    n, c, a = m.face_normals, m.triangles_center, m.area_faces
    base = (n[:, 2] < -0.99) & (c[:, 2] < z0 + 0.05)
    out["contact_mm2"] = round(float(a[base].sum()))
    # slender: height over the narrowest width of the footprint (the arm stood 62 tall on a 3 mm edge, 2026-10-22)
    try:
        from shapely.geometry import MultiPoint
        sec = m.section(plane_origin=[0, 0, z0 + 0.1], plane_normal=[0, 0, 1])
        foot = MultiPoint(sec.vertices[:, :2]).convex_hull.minimum_rotated_rectangle
        xy = np.array(foot.exterior.coords)[:4]
        narrow = float(min(np.linalg.norm(xy[1] - xy[0]), np.linalg.norm(xy[2] - xy[1])))
        out["narrow_mm"], out["slender"] = round(narrow, 1), round(float(m.extents[2]) / max(narrow, 0.1), 1)
    except Exception:
        out["narrow_mm"] = out["slender"] = None
    down = (n[:, 2] < -0.7071) & (c[:, 2] > z0 + 0.3)  # steeper than 45° and above the first layer
    regions = []
    if down.any():
        idx = np.nonzero(down)[0]
        sub = m.submesh([idx], append=True)
        for comp in sub.split(only_watertight=False):
            area = float(comp.area)
            if area < 1.0:
                continue
            regions.append({"area_mm2": round(area, 1), "z": [round(float(comp.bounds[0][2] - z0), 1), round(float(comp.bounds[1][2] - z0), 1)],
                            "span": [round(float(x), 1) for x in comp.extents[:2]]})
    regions.sort(key=lambda r: -r["area_mm2"])
    out["overhangs"] = regions[:12]
    out["overhang_mm2"] = round(sum(r["area_mm2"] for r in regions), 1)
    return out


def support_probe(path, work, base):
    work.mkdir(parents=True, exist_ok=True)
    for f in ("machine.json", "filament.json"):
        (work / f).write_text((base / f).read_text())
    _, res, err = slice_models(work, {**PROBE}, [path], "probe")
    if not res:
        return None, err
    _, _, feats = plate_numbers(res)
    return round(sum(v for k, v in feats.items() if "upport" in k)), None


ROOT = HERE.parents[4]   # 0000 AI
CRAVADO = "http://localhost:8874"


def bed_mesh(result, out):
    """the plate as the slicer arranged it, one STL: the board's one 3D view
    (Edson, 2026-10-22: "one 3d viz of the actual bed so I can look at it before print")"""
    import numpy as np, trimesh, xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    P = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path"
    mat = lambda t: np.vstack([np.array(t.split(), float).reshape(4, 3).T, [0, 0, 0, 1]])   # 3MF row-vector 4x3 → 4x4
    parts = []
    with zipfile.ZipFile(result) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        objs = {o.get("id"): o for o in root.iter("{%s}object" % ns["m"])}
        for item in root.iter("{%s}item" % ns["m"]):
            T = mat(item.get("transform", "1 0 0 0 1 0 0 0 1 0 0 0"))
            for c in objs[item.get("objectid")].iter("{%s}component" % ns["m"]):
                sub = ET.fromstring(z.read(c.get(P).lstrip("/")))
                o = next(x for x in sub.iter("{%s}object" % ns["m"]) if x.get("id") == c.get("objectid"))
                v = np.array([[float(e.get(k)) for k in "xyz"] for e in o.iter("{%s}vertex" % ns["m"])])
                f = np.array([[int(e.get(k)) for k in ("v1", "v2", "v3")] for e in o.iter("{%s}triangle" % ns["m"])])
                mesh = trimesh.Trimesh(v, f, process=False)
                mesh.apply_transform(T @ mat(c.get("transform", "1 0 0 0 1 0 0 0 1 0 0 0")))
                parts.append(mesh)
    dst = out / "bed.stl"
    trimesh.util.concatenate(parts).export(dst)    # parts only: the viewer fits them on load (an outline of the bed made them tiny, 05:17)
    return dst


def viewable(m, out):
    """the model's path for cravado's viewer, relative to 0000 AI. A model from outside (a scratch copy, a
    rotated pose) is copied into the slice folder first: the viewer cannot reach it (404 on 2026-10-22)."""
    if ROOT not in m.parents:
        dst = out / "models" / m.name
        dst.parent.mkdir(exist_ok=True)
        shutil.copy2(m, dst)
        m = dst
    return str(m.relative_to(ROOT))


def same_part(a, b):
    """same solid in another pose: equal volume and principal moments (rotation and translation drop out)"""
    import numpy as np, trimesh
    A, B = trimesh.load(a), trimesh.load(b)
    return (abs(A.volume - B.volume) <= 1e-3 * abs(B.volume) and
            np.allclose(np.sort(A.principal_inertia_components), np.sort(B.principal_inertia_components), rtol=1e-3))


def cravado_gate(unique):
    """Each STL that cravado lists as an assembly part must be green; others are not project parts.
    Returns (level, text) per STL. cravado down while an STL sits in a parts/ folder = fail."""
    def get(path):
        # 30 s + one retry: cravado can stall on Dropbox online-only files while up (2026-10-26)
        for attempt in (1, 2):
            try:
                with urllib.request.urlopen(CRAVADO + path, timeout=30) as r:
                    return json.load(r)
            except Exception:
                if attempt == 2:
                    raise
    broken = []
    try:
        known, listed, broken = {}, set(), []
        for asm in get("/api/assemblies"):
            folder = (ROOT / asm["path"]).parent
            listed.add(folder.resolve())
            # one assembly cravado cannot open must not blind the gate for every other project (2026-10-29)
            try:
                items = get(f"/api/assembly?a={asm['id']}").get("items", [])
            except Exception as e:
                broken.append((folder.resolve(), asm["id"], str(e)))
                continue
            for it in items:
                if it.get("kind") == "part" and it.get("file"):
                    known[(folder / it["file"]).resolve()] = (asm["id"], it)
                    if it.get("print_file"):                   # the same part in its print pose
                        known[(folder / it["print_file"]).resolve()] = (asm["id"], it)
    except Exception as e:
        known = None
        err = str(e)
    out = []
    for p in unique:
        pose = ""
        bad = next((b for b in broken if b[0] in p.parents), None) if known is not None else None
        if bad:
            out.append(("fail", f"cravado: {p.name}: cravado cannot open assembly {bad[1]} ({bad[2]})"))
            continue
        home = next((d for d in p.parents if d in listed), None) if known is not None and p not in known else None
        if home:
            # a print-pose copy (arm.stl beside the stamped arm_placed.stl, 2026-10-22), or a copy in a
            # subfolder of the assembly, is judged as the listed part it is
            twin = next((k for k in known if k.parent == home and same_part(p, k)), None)
            if twin is None and p.parent != home:
                out.append(("ok", f"cravado: {p.name} is not a part of {home.name} (an export or reference, not a project part)"))
                continue
            if twin is None:
                out.append(("fail", f"cravado: {p.name} sits in assembly {p.parent.name} but is not a part it lists; "
                                    f"list it (or its print pose) in cravado"))
                continue
            p, pose = twin, f" (printed from {p.name}, same part rotated)"
        if known is None:
            lvl = "fail" if "parts" in p.parts else "warn"
            out.append((lvl, f"cravado: {p.name}: cravado not answering ({err})"))
        elif p in known:
            aid, it = known[p]
            st, rows = it.get("status"), " ".join(it.get("rows") or [])
            if st == "green" and it.get("stamped"):
                out.append(("ok", f"cravado: {aid}/{it['name']} green ({rows}), stamped {it.get('stamp')}{pose}"))
            elif st == "green":
                why = "unstamped" if not it.get("stamp") else "stamp stale: the measurements moved after the file was made"
                out.append(("fail", f"cravado: {aid}/{it['name']} is green but {why}; "
                                    f"regenerate and run studio/cravado/assembly.py stamp"))
            elif st == "none":
                out.append(("warn", f"cravado: {aid}/{it['name']} names no ledger rows: if it touches anything, it is missing a row"))
            else:
                out.append(("fail", f"cravado: unmeasured interface, waiting for the caliper facts: "
                                    f"{aid}/{it['name']} is {st} ({rows})"))
        elif any((d / "assembly.json").exists() for d in p.parents[:4]) and not listed & set(p.parents):
            # an assembly folder cravado did not list (it once dropped two-drum for 20 min, 2026-10-21)
            out.append(("fail", f"cravado: {p.name} sits in an assembly folder cravado did not list; ask cravado"))
        else:
            out.append(("ok", f"cravado: {p.name} is not in any assembly (not a project part)"))
    return out


def parse_models(specs):
    models, unique = [], []
    for s in specs:
        m = re.match(r"(.+?)(?::(\d+))?$", s)
        p, n = Path(m.group(1)).expanduser().resolve(), int(m.group(2) or 1)
        if not p.exists():
            p2s.die(f"no such model: {p}")
        models += [p] * n
        if p not in unique:
            unique.append(p)
    return models, unique


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name"); ap.add_argument("models", nargs="+")
    ap.add_argument("--preset", choices=PRESETS, default="draft")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="any Bambu process setting")
    ap.add_argument("--supports", action="store_true", help="tree supports, from the build plate only")
    ap.add_argument("--budget", type=float, help="minutes this plate may take")
    ap.add_argument("--material", default="PLA"); ap.add_argument("--slot", default="A2")
    ap.add_argument("--for", dest="for_", default=""); ap.add_argument("--label", action="append", default=[])
    ap.add_argument("--no-board", action="store_true")
    ap.add_argument("--rotate", type=float, default=0, metavar="DEG", help="turn every model about Z on the bed (the gate still judges the stamped file)")
    ap.add_argument("--filament", help="label of the spool, e.g. sunlu-pla+2-black (fits are kept per label + preset)")
    ap.add_argument("--fit", choices=("on", "off"), default="on", help="Bambu circle compensation with our fits (dfm/fits.py)")
    ap.add_argument("--override", metavar="EDSON_WORDS", help="Edson only: slice past a red cravado gate, his words quoted (prototype)")
    a = ap.parse_args()

    material = a.material.upper()
    if material not in p2s.MATERIALS:
        p2s.die(f"material must be one of {', '.join(p2s.MATERIALS)}")
    models, unique = parse_models(a.models)
    gate_c = cravado_gate(unique)
    if a.override:    # Edson's call, never a peer's (2026-10-22 21:00: "override. Print as they are for prototype only"): the red rows stay on the plate as warnings
        gate_c = [("warn", f"OVERRIDE ({a.override}): {t}") if lvl == "fail" else (lvl, t) for lvl, t in gate_c]
    for lvl, text in gate_c:
        print(("✖ " if lvl == "fail" else "⚠ " if lvl == "warn" else "✔ ") + text)
    if any(lvl == "fail" for lvl, _ in gate_c):
        p2s.die("cravado gate: not slicing (studio/cravado/PROTOCOL.md)")
    name = re.sub(r"[^\w.-]+", "-", a.name).strip("-")
    out = p2s.SLICES / f"{time.strftime('%Y-%m-%d_%H-%M-%S')}_{name}_{material}"
    out.mkdir(parents=True)
    mc = p2s.flatten("machine", p2s.MACHINE, out / "machine.json")
    if "P2S start gcode" not in mc.get("machine_start_gcode", ""):
        p2s.die("machine profile has no P2S start G-code: refusing to slice")
    label = a.filament or p2s.MATERIALS[material][0]
    fit_proc, fit_fil, fit_check, fit_sum = fits.settings(label, material, a.preset, a.fit == "on")
    fil = p2s.flatten("filament", p2s.MATERIALS[material][0], out / "filament.json", fit_fil)
    process = dict(PRESETS[a.preset], **fit_proc)
    if a.supports:
        process.update(SUPPORTS)
    fil_set = {}
    for kv in a.set:
        k, _, v = kv.partition("=")
        k, v = k.strip(), v.strip()
        if k in fil:            # a filament key (nozzle_temperature ...) never reached the slicer as a process key (2026-10-30)
            fil_set[k] = [v] * len(fil[k]) if isinstance(fil[k], list) else v
        else:
            process[k] = v
    if fil_set:
        p2s.flatten("filament", p2s.MATERIALS[material][0], out / "filament.json", {**(fit_fil or {}), **fil_set})

    if a.rotate:
        # the CLI's own --rotate sank the base half under the bed (2026-11-02 14:51): turn a copy in the slice folder,
        # the gate above already judged the stamped file. One part per plate: no arranger, so it is centred here
        if len(set(models)) > 1 or len(models) > 1:
            p2s.die("--rotate places one part at the bed centre; slice it on its own plate")
        import numpy as np, trimesh
        turned = {}
        for p in dict.fromkeys(models):
            m = trimesh.load(p, force="mesh")
            m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(a.rotate), [0, 0, 1]))
            m.apply_translation(np.array([BED / 2, BED / 2, 0]) - [*m.bounds.mean(0)[:2], m.bounds[0][2]])    # one part, bed centre
            (out / "turned").mkdir(exist_ok=True)
            turned[p] = out / "turned" / p.name
            m.export(turned[p])
        models = [turned[p] for p in models]
    t0 = time.time()
    result, res, err = slice_models(out, process, models, name, arrange=not a.rotate)    # the arranger squares a turned part again
    if not result.exists() or not res:
        p2s.die(f"slicer produced no file:\n{err}")
    secs, grams, feats = plate_numbers(res)
    checks = []

    def add(level, text):
        checks.append({"level": level, "text": text})

    for lvl, text in gate_c:
        add(lvl, text)
    add(*fit_check)
    moved = [kv.partition("=")[0] for kv in a.set if any(w in kv for w in ("wall", "speed", "accel", "layer_height", "line_width"))]
    if moved and fit_sum.get("state") == "measured":
        add("warn", f"fit: --set {', '.join(moved)} differs from the measured {a.preset}; the fits may be off")
    problems = p2s.gate(result)
    add("fail" if problems else "ok", "gate: " + ("; ".join(problems) if problems else "P2S start G-code, Textured PEI, AMS load"))
    with zipfile.ZipFile(result) as z:
        names = z.namelist()
        plates = sorted(n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
        png = z.read("Metadata/plate_1.png") if "Metadata/plate_1.png" in names else None
    if len(plates) > 1:
        add("fail", f"one plate: the arranger split the parts onto {len(plates)} plates; only plate 1 would print")
    else:
        add("ok", f"one plate: all {len(models)} parts fit on plate 1")
    plate_png = None
    if png:
        plate_png = out / f"plate-{time.strftime('%H%M%S')}.png"
        plate_png.write_bytes(png)

    parts = []
    for i, p in enumerate(unique):
        n = models.count(p)
        plabel = a.label[i] if i < len(a.label) else p.stem    # not `label`: that one names the spool (fits)
        mc_ = mesh_check(p)
        sup, perr = support_probe(p, out / "probe" / p.stem, out)
        tag = f"{p.stem}{f' ×{n}' if n > 1 else ''}"
        parts.append(f"{plabel}{f' ×{n}' if n > 1 else ''} · {mc_['size'][0]:g}×{mc_['size'][1]:g}×{mc_['size'][2]:g} mm")
        if not mc_["watertight"]:
            add("warn", f"{tag}: mesh is not watertight (the slicer may guess walls)")
        if not mc_["fits"]:
            add("fail", f"{tag}: {mc_['size']} mm does not fit the 256 mm bed")
        if mc_["contact_mm2"] < 30:
            add("warn", f"{tag}: only {mc_['contact_mm2']} mm² touches the plate (may not stick or may not lie flat)")
        sl = mc_.get("slender")
        if sl and sl > 8:
            add("fail" if sl > 12 else "warn",
                f"{tag}: stands {mc_['size'][2]:g} mm tall on a footprint {mc_['narrow_mm']:g} mm wide ({sl:g}:1): the top sways "
                f"under the nozzle past about 8:1; lay it on a wider face or brace it")
        where = "; ".join(f"{r['area_mm2']:g} mm² at z {r['z'][0]:g}–{r['z'][1]:g}" for r in mc_["overhangs"][:4])
        if sup is None:
            add("warn", f"{tag}: support probe failed ({perr[-120:] if perr else 'no result'})")
        elif sup > 0 and (sup > 120 or (mc_["overhangs"] and mc_["overhangs"][0]["area_mm2"] > 300)):
            lvl = "warn" if a.supports else "fail"
            add(lvl, f"{tag}: needs supports ({sup} s of support when the slicer may add them)" + (f"; overhangs: {where}" if where else ""))
        elif sup > 0:
            add("warn", f"{tag}: small overhang prints without supports but may droop ({where}); a 45° chamfer under it removes it")
        else:
            add("ok", f"{tag}: prints with no supports" + (f" (small overhangs bridged: {where})" if where else ""))
        mc_.update(support_s=sup, file=str(p), copies=n)
        unique[i] = (p, mc_)

    model_time = sum(v for k, v in feats.items() if k not in ("Custom", "Flush", "Travel", "Undefined")) or 1
    gap = feats.get("Gap infill", 0) / model_time
    add("warn" if gap > 0.10 else "ok", f"gap fill {gap:.0%} of the extrusion time" +
        (": some walls are not whole multiples of the 0.42 mm line (make them 0.84, 1.26 or 1.68 mm)" if gap > 0.10 else ""))
    mins = round(secs / 60)
    if a.budget:
        add("ok" if mins <= a.budget else "fail", f"budget: {mins} min of {a.budget:g} min")
    else:
        add("warn", f"budget: none set ({mins} min)")
    walls = sum(feats.get(k, 0) for k in ("Outer wall", "Inner wall", "Overhang wall"))
    top = sorted(((v, k) for k, v in feats.items() if k not in ("Custom", "Flush", "Undefined")), reverse=True)[:4]
    slow = ", ".join(f"{k.lower()} {v / 60:.0f} min" for v, k in top)

    settings = f"{a.preset}: " + ", ".join(f"{k}={v}" for k, v in process.items())
    try:
        bm = bed_mesh(result, out)
        bed_model = str(bm.relative_to(ROOT))
        import trimesh
        bed_box = [[round(float(x), 1) for x in r] for r in trimesh.load(bm).bounds]    # the board zooms to the parts (Edson 07:11)
    except Exception as e:
        bed_model = bed_box = None
        add("warn", f"bed view: could not build the plate's 3D view ({e})")
    summary = {"name": a.name, "file": p2s.rel(result), "minutes": mins, "grams": round(grams, 1), "material": material,
               "slot": a.slot.upper(), "settings": settings, "fit": fit_sum, "filament": label, "for": a.for_, "parts": parts,
               "plate_png": p2s.rel(plate_png) if plate_png else None, "checks": checks,
               "features_s": {k: round(v) for k, v in feats.items()}, "walls_share": round(walls / model_time, 2),
               "slowest": slow, "sliced": time.strftime("%Y-%m-%d %H:%M"), "slice_s": round(time.time() - t0),
               "meshes": [m for _, m in unique],
               "models": [viewable(m, out) for m in dict.fromkeys(models)],
               "bed_model": bed_model, "bed_box": bed_box,
               "waiting": "waiting for your go"}
    (out / "check.json").write_text(json.dumps(summary, indent=1))
    if not a.no_board:
        p2s.board_write("next.json", summary)

    worst = "fail" if any(c["level"] == "fail" for c in checks) else "warn" if any(c["level"] == "warn" for c in checks) else "ok"
    print(f"file      {result}")
    print(f"plate     {mins // 60} h {mins % 60} min · {grams:.1f} g {material} → AMS {a.slot.upper()}" if mins >= 60 else
          f"plate     {mins} min · {grams:.1f} g {material} → AMS {a.slot.upper()}")
    print(f"slowest   {slow}")
    for c in checks:
        print({"ok": "  ✔ ", "warn": "  ⚠ ", "fail": "  ✖ "}[c["level"]] + c["text"])
    print(f"result    {worst.upper()}" + ("" if a.no_board else " · on the board as Next: http://localhost:8871/"))
    sys.exit(1 if worst == "fail" else 0)


if __name__ == "__main__":
    main()
