#!/usr/bin/env python3
"""cravado server: the pages, the ledger API, the shelf of studio parts, the assemblies, the one viewer. Standard library only.

    python3 server.py [--port 8874] [--project <path to a project's cravado.json>]

Serves this folder (index.html = home, measure.html = the cards, studio.html = the shelf of studio parts, part.html = one
studio part, assembly.html = an assembly, view.html = the viewer alone, docs.html = the papers) and the project's folder
under /project/ (photos, part files). The ledger is the project's cravado.json: cards (what Edson measures), facts (his
answers, with provenance), rows (every contact, red until its cards are answered). Answers also land in the studio part's
folder: parts/<part>/measurements.json (append) and parts/<part>/part.json (the dim becomes 'measured'). See PROTOCOL.md.

Projects: projects.json lists the known ledgers; --project overrides; the server starts with none (the viewer and the
shelf do not depend on a project).

API
    GET  /api/job                  the project: asks (one dimension each), rows (red/amber/check/green), facts, counts ({} when no project)
    GET  /api/parts                the shelf: every studio part with counts by confidence and the flag (missing measures that touch something)
    GET  /api/part?id=             one studio part: part.json + model url + files
    GET  /api/model?part=          its model.stl, rebuilt by model.py when part.json is newer (CORS open)
    GET  /api/view?part=&view=     a generated drawing (svg)
    GET  /api/figure?part=&dim=    the drawing with that dimension lit (svg); ?ask=A3 also works
    GET  /api/assemblies           the project's assemblies (parts/*/assembly.json), newest first
    GET  /api/assembly?a=<folder>|path=<under 0000 AI>[&v=vN]   one assembly resolved: every item with a url, placements, status from its rows
    GET  /file/<path under 0000 AI>   a model file (.stl .3mf .obj .glb .json only) for the viewer, CORS open
    POST /api/measure {part, dim, value, note, status: measured|cant}   one reading; the dim turns measured (blue), derived dims extrapolated (green); a fact in the ledger
    POST /api/undo    {part, dim}  withdraws the last fact of that dimension (and what was extrapolated from it)
    POST /api/photo?part=&dim=     raw image body (jpeg/png/heic) → <project>/photos/cravado/, pinned to the dimension
    POST /api/drawing?part=x[&quiet=1]   a drawing/datasheet/listing image → parts/<part>/drawings/; pings the session unless quiet
    POST /api/newpart  {id, name, notes}  creates parts/<id>/ with a skeleton part.json (status from-photos); notes (links, pasted text) → drawings/<date>_notes.md
    POST /api/drawing?part=x   any file (image, pdf, text; X-Filename header keeps the name) → parts/<part>/drawings/
    POST /api/solve    {part}      asks the cravado session to solve the part's dimensions from everything in its folder
    POST /api/project  {path}      switches the project in hand to one listed in projects.json

The entry point (Edson, 2026-10-21): start from photos. The tool solves what it can (drawings, listings, known
references in a photo) and writes a confidence on every dimension; only low-confidence dimensions that touch
something become cards. Names (Edson, 13:05): studio parts = bought, on the shelf here; parts = a project's own,
fabricated (print, cut, engrave) or drawn, shown inside the project's assembly.
"""
import argparse, http.server, json, os, pathlib, re, sys, time, urllib.parse, urllib.request, threading, subprocess
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import figures
import fast          # cravado-fast: status lines, /api/changes, PARAMS, the warm worker, the session runner (fast.py)

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_PROJECT = ("/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/artworks/sunrise-sunset/"
                   "band-bench/parts/cravado.json")
RED_FITS = {"locate", "press", "slip", "gap"}
ROOT = HERE.parent.parent            # the 0000 AI folder: /file/<path> serves model files under it
FILE_EXT = {".stl", ".3mf", ".obj", ".glb", ".json", ".svg"}   # .svg: the 2d of cut parts (flat patterns, laser jobs), read-only (2026-10-27)
MODEL_EXT = {".stl"}
LOW_SOURCES = {"estimated", "assumed", "photo-estimate", "estimated (photo)"}


def load(p):
    return json.loads(pathlib.Path(p).read_text())


def save(p, obj):
    tmp = str(p) + ".tmp"
    pathlib.Path(tmp).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, p)


def in_range(card, value):
    e = card.get("expect") or {}
    if "lo" not in e or value is None or not isinstance(value, (int, float)):
        return None
    return e["lo"] <= value <= e["hi"]


def part_flag(part, carded=None):
    """The shelf flag: a dim that is not measured, whose confidence is low (or source estimated/assumed), and that
    touches something (has a card, or is named by the project's cards). Low dims that touch nothing are 'unsolved'."""
    carded = carded or set()
    missing, unsolved = [], []
    dm = {x["id"]: x for x in part.get("dims", [])}
    def ruled_out(d):   # a `when` answered the other way: this dim does not matter
        for k, want in (d.get("when") or {}).items():
            c = dm.get(k.split(":")[-1])
            if c and c.get("source") in ("measured", "extrapolated", "intent") and c.get("value") not in (want if isinstance(want, list) else [want]):
                return True
        return False
    for d in part.get("dims", []):
        if d.get("source") in ("measured", "extrapolated", "intent") or d.get("cant") or ruled_out(d):
            continue
        low = d.get("confidence") == "low" or d.get("source") in LOW_SOURCES
        touches = bool(d.get("ask")) or (part["id"], d["id"]) in carded
        if touches and (low or d.get("ask")):
            missing.append(d["id"])
        elif low:
            unsolved.append(d["id"])
    reason = "no shape yet" if not part.get("shape") else ("%d to measure" % len(missing) if missing else "")
    return {"flag": bool(missing) or not part.get("shape"), "missing": missing, "unsolved": unsolved, "reason": reason}


def list_parts(job):
    carded = {tuple(x.split(":", 1)) for r in (job or {}).get("rows", []) for x in r.get("needs", []) if ":" in x}
    out = []
    for pj in sorted((HERE / "parts").glob("*/part.json")):
        part = load(pj)
        dims = part.get("dims", [])
        conf = lambda d: d.get("confidence") or ("high" if d.get("source") == "measured" else "medium" if d.get("source") == "datasheet" else "low")
        counts = {k: sum(1 for d in dims if conf(d) == k) for k in ("high", "medium", "low")}
        counts["measured"] = sum(1 for d in dims if d.get("source") == "measured")
        mj = pj.parent / "measurements.json"
        last = None
        if mj.is_file():
            ms = load(mj)
            if ms:
                last = ms[-1].get("at")
        out.append({"id": part["id"], "name": part.get("name", part["id"]), "sku": part.get("sku", ""), "status": part.get("status", ""),
                    "status_note": part.get("status_note", ""), "counts": counts, "dims": len(dims), "has_model": (pj.parent / "model.stl").is_file(),
                    "has_shape": bool(part.get("shape")), "last_measured": last, **part_flag(part, carded)})
    return out


# ---- assemblies: <project>/parts/<folder>/assembly.json, cravado's own format (see PROTOCOL.md rule 22)
def uses_vertical(shape, did):
    """does this dim set a height in the shape (h of the body or a feature, the overall)? then it is drawn from the side"""
    import re as _re
    if not shape:
        return False
    def has(v):
        return isinstance(v, str) and did in _re.findall(r"[A-Za-z_][A-Za-z0-9_]*", v)
    if has(shape.get("h")) or shape.get("overall") == did:
        return True
    return any(has(ft.get("h")) for ft in shape.get("features", []))


def project_root(project_json):
    return project_json.parent.parent if project_json else None


def worst(statuses):
    for k in ("red", "check", "amber"):
        if k in statuses:
            return k
    return "green" if "green" in statuses else "none"


def ledger_hash(job, row_ids):
    """The stamp a part must carry (protocol rule 18): a hash of the trusted values behind the rows it depends on
    (measured or extrapolated dims of the studio parts). Changes whenever one of them changes; empty while any is open."""
    import hashlib
    rows = {r["id"]: r for r in (job or {}).get("rows", [])}
    # a row whose fit was proven on a printed coupon (PROTOCOL 28: anchored value == design) is trusted by the anchor:
    # the stamp carries the anchor, not the datasheet dims behind it (2026-10-25: the 6701 rows R7/R8 blocked every drum and lid)
    anch = {r for r in row_ids if (rows.get(r, {}).get("anchored") or {}).get("value") is not None and rows[r]["anchored"]["value"] == rows[r].get("design")}
    needs = sorted({x for r in row_ids if r not in anch for x in rows.get(r, {}).get("needs", [])})
    if not needs and not anch:
        return ""
    vals = [["anchor:" + r, rows[r]["anchored"]["value"], rows[r]["anchored"].get("on")] for r in sorted(anch)]
    for x in needs:
        pid, did = x.split(":", 1)
        pj = HERE / "parts" / pid / "part.json"
        pdims = load(pj)["dims"] if pj.is_file() else []
        d = next((d for d in pdims if d["id"] == did), None)
        if d and d.get("when"):          # ruled out by an earlier answer: not part of the stamp
            dm = {x["id"]: x for x in pdims}
            if any((dm.get(k.split(":")[-1]) or {}).get("source") in ("measured", "extrapolated", "intent") and dm[k.split(":")[-1]].get("value") not in (w if isinstance(w, list) else [w]) for k, w in d["when"].items()):
                continue
        if not d or d.get("source") not in ("measured", "extrapolated", "intent"):
            return ""
        vals.append([x, d.get("value"), d.get("answer")])
    return hashlib.sha256(json.dumps(vals, sort_keys=True).encode()).hexdigest()[:12]


def resolve_assembly(afile, job, version=None):
    """Every item of the manifest with a url the viewer can fetch, placements, and the fabrication-gate status of
    each part from the ledger rows it names."""
    folder = afile.parent
    a = load(afile)
    if version and version != a.get("version"):
        vf = folder / "assembly" / "versions" / version / "assembly.json"
        if vf.is_file():
            a = load(vf); folder_v = vf.parent
        else:
            return None
    else:
        folder_v = folder
    rows = {r["id"]: r.get("status", "none") for r in (job or {}).get("rows", [])}
    first_card = {r["id"]: (r.get("ask_ids") or [None])[0] for r in (job or {}).get("rows", [])}
    # the file's mtime rides in the URL: a model rebuilt under the same version is fetched again, never the cached one
    rel = lambda path: "/project/" + str(path.resolve().relative_to(project_root_of(afile))) + "?project=" + urllib.parse.quote(str(project_root_of(afile) / "parts" / "cravado.json")) + ("&m=%d" % path.stat().st_mtime if path.exists() else "")
    items = []
    for it in a.get("parts", []):
        o = dict(it)
        kind = o.get("kind") or ("studio" if o.get("studio") else "part" if o.get("make") else "drawn")
        o["kind"] = kind
        if kind == "studio":
            sid = o.get("studio", "")
            pj = HERE / "parts" / sid / "part.json"
            mf = HERE / "parts" / sid / "model.stl"
            o["url"] = ("/api/model?part=%s" % sid + ("&m=%d" % mf.stat().st_mtime if mf.exists() else "")) if pj.is_file() else None
            o["found"] = pj.is_file()
            if pj.is_file():
                sp = load(pj); o["shelf"] = {"name": sp.get("name"), "status": sp.get("status"), **part_flag(sp)}
        else:
            f = o.get("file")
            path = (folder_v / f) if f else None
            o["found"] = bool(path and path.is_file())
            o["url"] = rel(path) if o["found"] else None
        if o.get("shown") is False:
            o["solo_url"], o["url"] = o.get("url"), None     # not in the assembled view, but tapped twice it shows alone (Edson 20:09)
        if kind == "part":
            st = [rows.get(r, "none") for r in o.get("rows", [])]
            o["status"] = worst(st) if o.get("rows") else "none"
            o["row_status"] = {r: rows.get(r, "none") for r in o.get("rows", [])}
            o["row_card"] = {r: first_card.get(r) for r in o.get("rows", [])}
            o["make"] = o.get("make") or "print"
            # the stamp: what the file was built from (sidecar <file>.stamp or the item's "stamp") vs what the ledger says now
            o["ledger_hash"] = ledger_hash(job, o.get("rows", []))
            sc = (folder_v / (o.get("file") or "")).with_suffix((pathlib.Path(o.get("file") or "x").suffix) + ".stamp") if o.get("file") else None
            o["stamp"] = (sc.read_text().strip() if sc and sc.is_file() else o.get("stamp")) or ""
            o["stamped"] = bool(o["stamp"]) and o["stamp"] == o["ledger_hash"]
            if o.get("print_file"):          # the file the printer slices (the part in its print pose): listed and stamped like the placed one
                pf = folder_v / o["print_file"]
                o["print_url"] = rel(pf) if pf.is_file() else None
                ps = pf.with_suffix(pf.suffix + ".stamp")
                o["print_stamp"] = ps.read_text().strip() if ps.is_file() else ""
                o["print_stamped"] = bool(o["print_stamp"]) and o["print_stamp"] == o["ledger_hash"]
                o["stamped"] = o["stamped"] and o["print_stamped"]
        items.append(o)
    a["items"] = items
    if a.get("sketch"):
        sp = (folder / a["sketch"]).resolve()
        if sp.is_file():
            a["sketch_url"] = "/project/" + str(sp.relative_to(project_root_of(afile))) + "?project=" + urllib.parse.quote(str(project_root_of(afile) / "parts" / "cravado.json"))
    a["counts"] = {k: sum(1 for i in items if i["kind"] == k) for k in ("studio", "part", "drawn")}
    a["worst"] = worst([i.get("status") for i in items if i["kind"] == "part"])
    a["folder"] = folder.name
    a["path"] = str(afile.relative_to(ROOT)) if ROOT in afile.parents else str(afile)
    vdir = folder / "assembly" / "versions"
    a["versions"] = a.get("versions") or []
    have = {v.name for v in vdir.glob("v*")} if vdir.is_dir() else set()
    for v in a["versions"]:
        v["snapshot"] = v.get("v") in have
    return a


def project_root_of(afile):
    # <project>/parts/<folder>/assembly.json → <project>; also <project>/parts/process/<folder>/assembly.json (superseded, 2026-10-26)
    for p in afile.parents:
        if (p / "parts" / "cravado.json").is_file():
            return p
    return afile.parent.parent.parent


def list_assemblies(project_json, job):
    out = []
    root = project_root(project_json)
    if not root:
        return out
    for af in sorted((root / "parts").glob("*/assembly.json")) + sorted((root / "parts" / "process").glob("*/assembly.json")):   # process/ = superseded, listed last
        a = resolve_assembly(af, job)
        if not a:
            continue
        out.append({"process": af.parent.parent.name == "process", "folder": a["folder"], "path": a["path"], "id": a.get("id", a["folder"]), "name": a.get("name", a["folder"]), "name_pt": a.get("name_pt"),
                    "version": a.get("version"), "created": a.get("created"), "updated": time.strftime("%Y-%m-%d %H:%M", time.localtime(af.stat().st_mtime)),
                    "note": a.get("note", ""), "note_pt": a.get("note_pt"), "proto": a.get("proto"), "counts": a["counts"], "worst": a["worst"], "stale": bool(a.get("stale")), "versions": [v.get("v") for v in a["versions"]]})
    out.sort(key=lambda x: (x["process"], x["stale"], -(time.mktime(time.strptime(x["updated"], "%Y-%m-%d %H:%M")))))
    return out


def D(part):
    return {d["id"]: d for d in part.get("dims", [])}


def trusted(d):
    return d.get("source") in ("measured", "extrapolated", "intent") or d.get("confidence") == "high"


def extrapolate(part):
    """Fill every dim that has `derive` expressions from dims already trusted (measured, extrapolated or high).
    Measured always wins; an extrapolated dim turns green with source 'extrapolated'. Returns the ids that changed."""
    dm = D(part); changed = []
    # start clean: every extrapolated dim goes back to its earlier claim, then everything is recomputed from what is
    # measured now. An undo can never leave a green value built on a reading that no longer exists.
    before = {d["id"] for d in part.get("dims", []) if d.get("source") == "extrapolated"}
    for d in part.get("dims", []):
        if d.get("source") == "extrapolated":
            d.update(d.pop("prev_claim", {"value": None, "source": "assumed", "ref": "", "confidence": "low"}))
    for _ in range(8):
        moved = False
        for d in part.get("dims", []):
            if d.get("source") == "measured":
                continue
            for expr in (d.get("derive") or []):
                names = [n for n in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr) if n in dm]
                if not names or any(not isinstance(dm[n].get("value"), (int, float)) or not trusted(dm[n]) for n in names):
                    continue
                if not any(dm[n].get("source") in ("measured", "extrapolated", "intent") for n in names):
                    continue      # at least one real reading behind it
                try:
                    v = round(float(eval(expr, {"__builtins__": {}}, {**{n: dm[n]["value"] for n in names}, "min": min, "max": max, "abs": abs})), 3)
                except Exception:
                    continue
                if d.get("source") != "extrapolated":
                    d["prev_claim"] = {"value": d.get("value"), "source": d.get("source"), "ref": d.get("ref"), "confidence": d.get("confidence")}
                    d["value"] = v; d["source"] = "extrapolated"; d["confidence"] = "high"
                    d["ref"] = "%s, from %s" % (expr, ", ".join(names))
                    changed.append(d["id"]); moved = True
                break
        if not moved:
            break
    return [x for x in changed if x not in before]


def part_status(part):
    asked = [d for d in part.get("dims", []) if d.get("ask")]
    if asked and all(d.get("source") in ("measured", "extrapolated", "intent") or d.get("cant") for d in asked):
        return "caliper-verified"
    if any(d.get("source") == "measured" for d in part.get("dims", [])):
        return "partly measured"
    return part.get("status") if part.get("status") in ("listing", "from-photos") else "datasheet"


def project_parts(job):
    """The studio parts a project measures, in order: job['parts'] if given, else the parts its rows name."""
    seen = []
    for pid in (job or {}).get("parts", []):
        if pid not in seen:
            seen.append(pid)
    for r in (job or {}).get("rows", []):
        for need in r.get("needs", []):
            pid = need.split(":")[0]
            if pid not in seen and (HERE / "parts" / pid / "part.json").is_file():
                seen.append(pid)
    return seen


def status(job):
    """The asks (one dimension each, from the parts' dims that carry an `ask`), the rows (red / amber / check / green)
    and the counts. One ask = one drawing = one number."""
    if not job:
        return {"project": None, "asks": [], "parts": [], "rows": [], "facts": [], "counts": {"red": 0, "amber": 0, "check": 0, "green": 0}}
    latest = {}
    for f in job.get("facts", []):
        if not f.get("withdrawn"):
            latest[(f["part"], f["dim"])] = f
    asks, dims_state, moot, parts = [], {}, set(), {}
    n = 0
    for pid in project_parts(job):
        pj = HERE / "parts" / pid / "part.json"
        if pj.is_file():
            parts[pid] = load(pj)
            for d in parts[pid].get("dims", []):
                dims_state[(pid, d["id"])] = d

    def condition(pid, d):
        """'show' | 'pending' (the answer it depends on is not given yet) | 'moot' (given, and it rules this ask out)"""
        for key, want in (d.get("when") or {}).items():
            cp, cd = key.split(":", 1) if ":" in key else (pid, key)
            c = dims_state.get((cp, cd))
            if not c or c.get("source") not in ("measured", "extrapolated", "intent"):
                return "pending"
            if c.get("value") not in (want if isinstance(want, list) else [want]):
                return "moot"
        return "show"
    order = {k: i for i, k in enumerate(job.get("ask_order", []))}
    cands = []
    for pid, part in parts.items():
        for d in part.get("dims", []):
            if not d.get("ask"):
                continue
            c = condition(pid, d)
            if c == "moot":
                moot.add("%s:%s" % (pid, d["id"])); continue
            if c == "pending":
                continue
            cands.append((order.get("%s:%s" % (pid, d["id"]), 10 ** 6 + len(cands)), pid, part, d))
    for _, pid, part, d in sorted(cands, key=lambda x: x[0]):
        if True:
            n += 1
            f = latest.get((pid, d["id"]))
            measured = d.get("source") in ("measured", "extrapolated", "intent")
            a = {"id": "A%d" % n, "part": pid, "part_name": part.get("name", pid), "dim": d["id"], "what": d.get("what"), "ask": d["ask"], "ask_pt": d.get("ask_pt"),
                 "kind": "choice" if d.get("options") else "number", "options": d.get("options"), "options_pt": d.get("options_pt"), "unit": d.get("unit", "mm"),
                 "view": d.get("view"), "marks": d.get("marks"), "photo": d.get("photo"), "value": d.get("value"), "source": d.get("source"), "confidence": d.get("confidence"),
                 "ref": d.get("ref"), "why": d.get("why"), "why_pt": d.get("why_pt"), "tol": d.get("tol"),
                 "fact": f, "answered": measured, "cant": bool(d.get("cant")) or bool(f and f.get("status") == "cant"),
                 "photos": [ph for ph in job.get("photos", []) if ph.get("part") == pid and ph.get("dim") == d["id"]]}
            claim = d.get("prev", d.get("prev_claim")) if measured else d
            if isinstance(d.get("tol"), (int, float)) and claim and isinstance(claim.get("value"), (int, float)) and claim.get("confidence") in ("medium", "high"):
                a["expect"] = {"claim": claim["value"], "lo": round(claim["value"] - d["tol"], 3), "hi": round(claim["value"] + d["tol"], 3), "src": ("%s · %s" % (claim.get("source", ""), claim.get("ref", ""))).strip(" ·")}
            a["in_range"] = f.get("in_range") if f else None
            asks.append(a)
    for r in job.get("rows", []):
        need = [dims_state.get(tuple(x.split(":", 1))) for x in r.get("needs", []) if x not in moot]
        need = [d for d in need if d]
        done = bool(need) and all(d.get("source") in ("measured", "extrapolated", "intent") for d in need)
        anch = r.get("anchored") or {}
        if anch.get("value") is not None and anch.get("value") == r.get("design"):
            r["status"] = "green"          # the fit itself was proven on a printed coupon against the real part (PROTOCOL 28)
        elif not done:
            r["status"] = "red" if r.get("fit") in RED_FITS else "amber"
        elif any(latest.get((x.split(":")[0], x.split(":")[1]), {}).get("in_range") is False and not latest.get((x.split(":")[0], x.split(":")[1]), {}).get("ack")
                 for x in r.get("needs", [])):   # "ack": the model was rebuilt from the measured value (cravado, with the date and what changed)
            r["status"] = "check"
        else:
            r["status"] = "green"
        r["ask_ids"] = [a["id"] for a in asks if "%s:%s" % (a["part"], a["dim"]) in r.get("needs", [])]
    job["asks"] = asks
    job["parts"] = project_parts(job)
    job["counts"] = {s_: sum(1 for r in job["rows"] if r["status"] == s_) for s_ in ("red", "amber", "check", "green")}
    job["open"] = sum(1 for a in asks if not a["answered"] and not a["cant"])
    job["moot"] = sorted(moot)
    job["pending"] = sum(1 for part in parts.values() for d in part.get("dims", []) if d.get("ask") and condition(part["id"], d) == "pending")
    return job


VENV_PY = pathlib.Path.home() / ".venvs" / "cravado" / "bin" / "python"


def model_for(pid):
    """parts/<pid>/model.stl rebuilt when part.json is newer. Returns the URL path or None."""
    import subprocess
    pdir = HERE / "parts" / pid
    pj, stl = pdir / "part.json", pdir / "model.stl"
    if not pj.is_file() or not VENV_PY.is_file():
        return None
    if not stl.is_file() or stl.stat().st_mtime < pj.stat().st_mtime:
        try:
            r = subprocess.run([str(VENV_PY), str(HERE / "model.py"), str(pj)], capture_output=True, text=True, timeout=120)
            (pdir / "model.log").write_text(r.stdout + r.stderr)
            if r.returncode != 0:
                return None
        except Exception as e:
            (pdir / "model.log").write_text(str(e)); return None
    return "parts/%s/model.stl?t=%d" % (pid, int(stl.stat().st_mtime)) if stl.is_file() else None


RABISCO_REPLY = "http://127.0.0.1:8490/reply"   # cravado's own paper (studio/cravado/rabisco, :8490), not the studio rabisco on :8880


def to_paper(msg):
    if not fast.runner_config().get("drawing_session", True):        # the studio rabisco gets its replies from each session's reply.py
        return
    """cravado-fast: an answer of the session ('it', not a status line; from tools/say.py or build.py --say) goes to the fork
    rabisco's reply channel too, so the card shows on the paper as the real cravado's reply.py did. In a thread, 2 s, errors ignored."""
    payload = {"from": "cravado", "text": msg.get("text") or "", **({"image": msg["file"]} if msg.get("file") else {})}
    if not payload["text"] and "image" not in payload:
        return

    def go():
        try:
            req = urllib.request.Request(RABISCO_REPLY, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=2).read()
        except Exception:
            pass
    threading.Thread(target=go, daemon=True).start()


def notify_session(content, key=None, where=None):
    """0.3 (Edson 2026-11-05 03:41): a drawing goes FIRST to the drawing session (fast.RUNNER: headless `claude -p --resume`,
    one conversation per project, cwd studio/cravado, brief in CLAUDE.md). The cravado session hears of it only AFTER the turn
    (notify_live, from RUNNER.on_done): it reviews, resets the drawing session, and alone sends anything to the printer."""
    if not fast.runner_config().get("drawing_session", True):        # 2026-11-09 Edson: rolled back to sessions he picks himself
        return notify_live(content)
    fast.RUNNER.submit(key or "space:home", content, where)
    return True, "drawing session"


def notify_live(content):
    """One line into the cravado session's inbox socket (0.2's channel, kept for the after-turn copy): ~/.cache/cravado/session.sock
    names it; otherwise a live session named 'cravado'."""
    import socket, uuid
    cands = []
    hint = pathlib.Path.home() / ".cache" / "cravado" / "session.sock"
    if hint.is_file():
        cands.append(hint.read_text().strip())
    for sp in sorted((pathlib.Path.home() / ".claude" / "sessions").glob("*.json")):
        try:
            d = json.loads(sp.read_text())
            if d.get("kind") in ("interactive", "bg") and d.get("name") == "cravado" and d.get("messagingSocketPath"):
                cands.append(d["messagingSocketPath"])
        except Exception:
            pass
    line = json.dumps({"type": "user", "message": {"content": content}, "from": "cravado-draw", "msg_id": str(uuid.uuid4()), "priority": "later"}) + "\n"
    for sock in cands:
        if not os.path.exists(sock):
            continue
        c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); c.settimeout(3)
        try:
            c.connect(sock); c.sendall(line.encode()); return True, sock
        except OSError:
            pass
        finally:
            c.close()
    return False, "no cravado session reachable"


# ---- http and https on the same port (2026-10-27, Edson: "lets make https a standard for the tools"): the studio's one module,
# studio/oraculo/both.py (a connection starting 0x16 is wrapped with the studio certificate, anything else stays http). If it cannot be
# loaded, a plain mixin keeps the server on http, as before.
import importlib.util as _ilu, pathlib as _pathlib
try:
    _spec = _ilu.spec_from_file_location("studio_both", _pathlib.Path(__file__).resolve().parent.parent / "oraculo" / "both.py")
    _both = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_both)
    _BothMixin = _both.BothMixin
except Exception:
    class _BothMixin:
        pass


class Server(_BothMixin, http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(http.server.SimpleHTTPRequestHandler):
    project_json = None          # set in main(); None = no project in hand
    projects = []                # [{name, path}] from projects.json

    def ledger(self, want=None):
        """The ledger this request is about: ?project=<path> (or body.project) when it is a known project, else the
        project in hand. Pages pass their own, so the iPad and the Mac never stomp each other's project."""
        if want is None:
            want = (self.q().get("project") or [None])[0]
        if want:
            known = {p["path"] for p in self.projects}
            if want in known and pathlib.Path(want).is_file():
                return pathlib.Path(want).resolve()
        return self.project_json

    def job(self, want=None):
        lj = self.ledger(want)
        return load(lj) if lj and lj.is_file() else None

    def sjob(self, want=None):
        """The ledger with ask and row status computed (what the assemblies need)."""
        j = self.job(want)
        return status(j) if j else None

    def all_ledgers(self):
        """Every known project's ledger path, the one in hand first. The print gate must see every assembly,
        whatever project the page has in hand."""
        out = []
        for lj in [self.project_json] + [pathlib.Path(p["path"]).resolve() for p in self.projects]:
            if lj and lj.is_file() and lj not in out:
                out.append(lj)
        return out

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(HERE), **kw)

    def log_message(self, fmt, *args):
        pass

    # ---- helpers
    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def serve_file(self, path: pathlib.Path, cors=False):
        if not path.is_file():
            self.send_error(404); return
        ctype = self.guess_type(str(path))
        if path.suffix == ".stl":
            ctype = "model/stl"
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def end_headers(self):
        # the viewer and its vendor files may be imported by pages on other ports (VIZ.md)
        # a request that is not HTTP (a browser trying HTTPS) gets its error reply before any path is parsed: no path, no extra headers
        p = urllib.parse.urlparse(getattr(self, "path", "") or "").path
        if p == "/viz.js" or p.startswith("/vendor/") or p.startswith("/api/") or p.startswith("/file/") or p.startswith("/project/"):
            self.send_header("Access-Control-Allow-Origin", "*")
        if p.endswith(".js") or p.endswith(".html") or p == "/" or p.endswith("/"):
            self.send_header("Cache-Control", "no-store")     # a page always gets the viewer and the pages as they are now
        super().end_headers()

    def q(self):
        return urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

    # ---- routes
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/job":
            lj = self.ledger()
            j = status(self.job())
            j["projects"] = self.projects
            j["project_path"] = str(lj) if lj else None
            return self.send_json(j)
        if path == "/api/parts":
            return self.send_json(list_parts(self.job()))
        if path == "/api/changes":           # cravado-fast (speed item b): what changed since the page last looked; stat only
            folder, lj = self.assembly_folder((self.q().get("a") or [""])[0])
            if not folder:
                return self.send_json({"error": "no such assembly"}, 404)
            try:
                since = float((self.q().get("since") or ["0"])[0] or 0)
            except ValueError:
                since = 0.0
            now = time.time()
            last, n = fast.last_it_line(project_root(lj) / "chat.jsonl") if lj else (None, 0)
            return self.send_json({"now": now, "files": fast.changes(folder, since), "status": (last or {}).get("text", ""),
                                   "status_pt": (last or {}).get("text_pt"), "status_t": (last or {}).get("t"), "status_kind": (last or {}).get("kind"),
                                   "chat_n": n, "busy": str(lj) in fast.RUNNER.busy})
        if path == "/api/params":            # cravado-fast (speed item c): the knobs of the part scripts in an assembly folder
            a = (self.q().get("a") or [""])[0]
            folder, _ = self.assembly_folder(a)
            if not folder:
                return self.send_json({"error": "no such assembly"}, 404)
            return self.send_json({"a": a, "folder": str(folder), "scripts": fast.list_scripts(folder)})
        if path == "/api/runner":
            return self.send_json(fast.RUNNER.state())
        if path == "/api/model":
            pid = (self.q().get("part") or [""])[0]
            if not (HERE / "parts" / pid / "part.json").is_file():
                self.send_error(404); return
            model_for(pid)
            return self.serve_file(HERE / "parts" / pid / "model.stl", cors=True)
        if path == "/api/assemblies":
            # every project's assemblies (the print gate reads this); each carries its project_path for the home to filter
            out = []
            for lj in self.all_ledgers():
                for a in list_assemblies(lj, status(load(lj))):
                    a["project_path"] = str(lj); out.append(a)
            return self.send_json(out)
        if path == "/api/assembly":
            q = self.q()
            a, pth, v = (q.get("a") or [""])[0], (q.get("path") or [""])[0], (q.get("v") or [None])[0]
            if pth:
                target = (ROOT / pth.replace(str(ROOT) + "/", "", 1)).resolve()
                if target.is_dir():
                    target = target / "assembly.json"
                if ROOT not in target.parents or not target.is_file():
                    self.send_error(404); return
            else:
                target, tj = None, None
                for lj in ([self.ledger()] if self.q().get("project") else []) + self.all_ledgers():
                    t = project_root(lj) / "parts" / a / "assembly.json" if lj and a else None
                    if t and not t.is_file():
                        t = project_root(lj) / "parts" / "process" / a / "assembly.json"   # superseded folders
                    if t and t.is_file():
                        target, tj = t, lj; break
                if not target and a:          # an id that differs from its folder (wire-cone-cap lives in parts/cap, 2026-10-29)
                    for lj in self.all_ledgers():
                        for t in sorted((project_root(lj) / "parts").glob("*/assembly.json")) if lj else []:
                            try:
                                if json.loads(t.read_text()).get("id") == a:
                                    target, tj = t, lj; break
                            except Exception:
                                pass
                        if target:
                            break
                if not target:
                    self.send_error(404); return
            if pth:
                tj = next((lj for lj in self.all_ledgers() if project_root(lj) in target.parents), None)
            res = resolve_assembly(target, status(load(tj)) if tj else None, v)
            if not res:
                self.send_error(404); return
            return self.send_json(res)
        if path.startswith("/rascunho/"):
            # cravado 0.2 draws with rascunho's engine, the same files rascunho uses (one engine, never a copy): read-only, scripts only
            rroot = (HERE.parent / "rascunho").resolve()
            rel = urllib.parse.unquote(path[len("/rascunho/"):])
            target = (rroot / rel).resolve()
            if rroot not in target.parents or target.suffix != ".js" or not (rel == "sheet.js" or rel.startswith("graphite/engine/")):
                self.send_error(403); return
            return self.serve_file(target, cors=True)
        if path == "/api/chat":
            # the conversation of a project (or of a space: home, new-studio-part), oldest first; ?after=n returns only newer ones
            f, _ = self.chat_file()
            if not f:
                return self.send_json({"error": "no chat here"}, 400)
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            after = int((q.get("after") or ["0"])[0] or 0)
            msgs = [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.is_file() else []
            return self.send_json({"n": len(msgs), "messages": msgs[after:]})
        if path == "/api/sketches":
            # the drawings of a project (its sketches/ folder), newest first; ?space=<key> lists cravado's own boards/<key>/
            # (the home screen, a project not created yet). Boards drawn in cravado 0.2 are board_<id>.png beside Edson's sheets.
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            space = (q.get("space") or [""])[0]
            out = []
            if space:
                if not re.fullmatch(r"[a-z0-9-]{1,60}", space):
                    return self.send_json([])
                d = HERE / "boards" / space
                for f in sorted(d.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True) if d.is_dir() else []:
                    out.append({"name": f.name, "url": "/boards/%s/%s?m=%d" % (space, urllib.parse.quote(f.name), f.stat().st_mtime),
                                "at": time.strftime("%Y-%m-%d %H:%M", time.localtime(f.stat().st_mtime)), "board": f.name.startswith("board_")})
                return self.send_json(out)
            lj = self.ledger()
            root = lj.parent.parent if lj else None
            if root and (root / "sketches").is_dir():
                for f in sorted((root / "sketches").glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True):
                    out.append({"name": f.name, "url": "/project/sketches/%s?project=%s&m=%d" % (urllib.parse.quote(f.name), urllib.parse.quote(str(lj)), f.stat().st_mtime),
                                "at": time.strftime("%Y-%m-%d %H:%M", time.localtime(f.stat().st_mtime)), "board": f.name.startswith("board_")})
            return self.send_json(out)
        if path.startswith("/file/"):
            rel = urllib.parse.unquote(path[len("/file/"):])
            rel = rel.replace(str(ROOT) + "/", "", 1).lstrip("/")
            target = (ROOT / rel).resolve()
            if ROOT not in target.parents or target.suffix.lower() not in FILE_EXT:
                self.send_error(403); return
            return self.serve_file(target, cors=True)
        if path == "/api/part":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            pid = (q.get("id") or [""])[0]
            pj = HERE / "parts" / pid / "part.json"
            if not pj.is_file():
                self.send_error(404); return
            part = load(pj)
            part["model"] = model_for(pid)
            part["files"] = sorted(p.name for p in (HERE / "parts" / pid / "drawings").glob("*")) if (HERE / "parts" / pid / "drawings").is_dir() else []
            return self.send_json(part)
        if path == "/api/view":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            pid, view = (q.get("part") or [""])[0], (q.get("view") or [""])[0]
            pj = HERE / "parts" / pid / "part.json"
            if not pj.is_file():
                self.send_error(404); return
            svg = figures.figure({"view": view, "dim": (q.get("dim") or [None])[0]}, load(pj)).encode()
            self.send_response(200); self.send_header("Content-Type", "image/svg+xml; charset=utf-8"); self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(svg))); self.end_headers(); self.wfile.write(svg); return
        if path == "/api/figure":
            q = self.q()
            pid, did = (q.get("part") or [""])[0], (q.get("dim") or [""])[0]
            if q.get("ask"):
                a = next((a for a in status(self.job())["asks"] if a["id"] == q["ask"][0]), None)
                if a:
                    pid, did = a["part"], a["dim"]
            pj = HERE / "parts" / pid / "part.json"
            if not pj.is_file():
                self.send_error(404); return
            part = load(pj)
            d = next((d for d in part["dims"] if d["id"] == did), {})
            view = d.get("view") or (("shape-side" if uses_vertical(part.get("shape"), did) else "shape-top") if part.get("shape") else None)
            if not view or (view.startswith("shape") and not part.get("shape")):
                self.send_error(404); return
            svg = figures.figure({"view": view, "dim": did, "marks": d.get("marks")}, part).encode()
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(svg)))
            self.end_headers()
            self.wfile.write(svg)
            return
        if path.startswith("/project/"):
            rel = urllib.parse.unquote(path[len("/project/"):])
            for lj in ([self.ledger()] if self.q().get("project") else []) + self.all_ledgers():
                root = lj.parent.parent.resolve()
                target = (root / rel).resolve()
                if root in target.parents and target.is_file():
                    return self.serve_file(target)
            self.send_error(404); return
        if path == "/":
            # cravado 0.2 is the tool now (Edson 05:15: "everything we need are those 4 screens"); 0.1 stays at /index.html
            self.send_response(302); self.send_header("Location", "/v2/"); self.end_headers(); return
        if path == "/v2":
            self.send_response(301); self.send_header("Location", "/v2/"); self.end_headers(); return
        return super().do_GET()

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/answer":          # the old name of /api/measure
            return self.measure(self.read_json())
        if path == "/api/undo":
            return self.undo(self.read_json())
        if path == "/api/chat":
            return self.chat_post(self.read_json())
        if path in ("/api/params", "/api/params/reset", "/api/params/accept"):    # cravado-fast (speed items c, d)
            b = self.read_json()
            folder, _ = self.assembly_folder(b.get("a") or "", b.get("project"))
            if not folder:
                return self.send_json({"ok": False, "error": "no such assembly"}, 404)
            out, code = fast.params_build(folder, b.get("script") or "", values=b.get("values") if path == "/api/params" else None,
                                          reset=path.endswith("/reset"), names=b.get("names"), preview=bool(b.get("preview")),
                                          accept=path.endswith("/accept"), check=bool(b.get("check")))
            return self.send_json(out, code)
        if path == "/api/newproject":
            return self.newproject(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query))
        if path == "/api/drawnpart":
            return self.drawnpart(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query))
        if path == "/api/board":
            return self.board(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query))
        if path in ("/api/photo", "/api/drawing", "/api/newpart", "/api/solve"):
            # cravado-fast: disabled. Their handlers are not in this server.py (nor in the original's: the calls raised
            # AttributeError), and anything that pings a session must go through notify_session -> the fork runner only.
            return self.send_json({"ok": False, "error": "not in cravado 0.3 (use /api/chat or /api/drawnpart)"}, 410)
        if path == "/api/measure":
            return self.measure(self.read_json())
        if path == "/api/project":
            want = (self.read_json().get("path") or "").strip()
            known = {p["path"] for p in self.projects}
            if want not in known or not pathlib.Path(want).is_file():
                return self.send_json({"error": "not a known project (projects.json)"}, 400)
            Handler.project_json = pathlib.Path(want).resolve()
            j = status(self.job()); j["projects"] = self.projects; j["project_path"] = str(self.project_json)
            return self.send_json(j)
        self.send_error(404)

    def assembly_folder(self, a, want=None):
        """cravado-fast: (folder, ledger) of an assembly folder name, looked up like /api/assembly?a= (parts/<a>, then
        parts/process/<a>). Only folders inside the fork are served: the fork never builds in a live project."""
        if not a or not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", a):
            return None, None
        for lj in ([self.ledger(want)] if (want or self.q().get("project")) else []) + self.all_ledgers():
            if not lj:
                continue
            for t in (project_root(lj) / "parts" / a, project_root(lj) / "parts" / "process" / a):
                if (t / "assembly.json").is_file() and fast.inside_fork(t):
                    return t, lj
        return None, None

    def chat_file(self):
        """(chat.jsonl, folder for its pictures) of the request's ?project= or ?space=."""
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        space = (q.get("space") or [""])[0]
        if space:
            if not re.fullmatch(r"[a-z0-9-]{1,60}", space):
                return None, None
            d = HERE / "boards" / space
            return d / "chat.jsonl", d
        lj = self.ledger() if (q.get("project") or [""])[0] else None
        if not lj:
            return None, None
        return lj.parent.parent / "chat.jsonl", lj.parent.parent / "sketches"

    def chat_post(self, body):
        """One message into a conversation (cravado 0.2's chat). who 'me' (Edson, from the page) is passed to this session's
        inbox with how to answer; who 'it' (the session, via tools/say.py) only lands in the thread. A drawing comes as
        a PNG data URL and is kept beside the project's sketches."""
        import base64
        f, pics = self.chat_file()
        if not f:
            return self.send_json({"error": "no chat here"}, 400)
        who = body.get("who") if body.get("who") in ("me", "it") else "me"
        kind = body.get("kind") if body.get("kind") in ("text", "image", "voice", "status") else "text"
        text = str(body.get("text") or "")[:8000]
        msg = {"who": who, "kind": kind, "text": text, "at": time.strftime("%H:%M"), "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "t": round(time.time(), 3)}
        img = body.get("image") or ""
        if img.startswith("data:image/png;base64,"):
            data = base64.b64decode(img.split(",", 1)[1])
            pics.mkdir(parents=True, exist_ok=True)
            name = ("chat_%s.png" if who == "me" else "reply_%s.png") % time.strftime("%Y-%m-%d_%H-%M-%S")   # his drawings and the session's pictures apart
            (pics / name).write_bytes(data)
            msg["file"] = str(pics / name)
            q = urllib.parse.urlparse(self.path).query
            msg["src"] = ("/boards/%s/%s" % (pics.name, name)) if "space=" in q else ("/project/sketches/%s?project=%s" % (name, urllib.parse.quote(str(self.ledger()))))
        elif body.get("src"):
            msg["src"] = str(body["src"])
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a") as h:
            h.write(json.dumps(msg, ensure_ascii=False) + "\n")
        told, st = None, None
        if who == "it" and kind != "status":
            to_paper(msg)                        # the answer also shows on cravado's paper (:8490)
        if who == "me":
            # cravado-fast (speed item a): the server answers at once, before the model has read anything. Rule 26's
            # "say a status line" ran 1 time in 75 when it was left to the model; a line the server writes cannot be forgotten.
            st = fast.status_line(kind); fast.append_chat(f, st)
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            where = ("--space %s" % q["space"][0]) if q.get("space") else ("--project '%s'" % self.ledger())
            ctx = body.get("context") or ""
            told, _ = notify_session("[cravado chat%s] Edson %s: %s%s\nAnswer him in the page: python3 '%s' %s \"your words\" (add --image <png> for a picture). "
                                     "If he asks for a change (a part to add, split, rename, a size), make it in the project files, then answer."
                                     % ((" · " + ctx) if ctx else "", "said (voice)" if kind == "voice" else ("sent a drawing" if kind == "image" else "wrote"),
                                        text or "(no words)", ("\nDrawing: " + msg["file"]) if msg.get("file") else "", HERE / "tools" / "say.py", where),
                                     key=("space:" + q["space"][0]) if q.get("space") else str(self.ledger()), where=where)
        return self.send_json({"ok": True, "told": told, "message": msg, "status": st})

    def _png_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(n)
        return data if 100 < n < 30_000_000 and data.startswith(b"\x89PNG") else None

    def newproject(self, q):
        """cravado 0.2 (Edson 04:59): a project is born from a drawing, with no name asked. The folder is made here
        (studio/cravado/projects/<key>/: sketches/, parts/cravado.json), it joins projects.json, the drawing is its first
        sketch, and the cravado session is told to name it from the drawing and make a first rough model and its parts."""
        bid = (q.get("id") or [""])[0]
        if not re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d(-\d+)?", bid):
            return self.send_json({"error": "bad id"}, 400)
        data = self._png_body()
        if not data:
            return self.send_json({"error": "not a png"}, 400)
        key = "p-" + bid[:16].replace("_", "-")
        root = HERE / "projects" / key
        n = 2
        while root.exists():
            root = HERE / "projects" / ("%s-%d" % (key, n)); n += 1
        key = root.name
        (root / "sketches").mkdir(parents=True); (root / "parts").mkdir()
        name = "untitled · " + time.strftime("%d %b %H:%M")
        ledger = {"project": name, "project_pt": name.replace("untitled", "sem título"), "created": time.strftime("%Y-%m-%d %H:%M"),
                  "note": "born on cravado 0.2's board; the session names it from the drawing", "rows": [], "facts": [], "photos": [],
                  "drawings": ["sketches/board_%s.png" % bid], "parts": [], "ask_order": [], "decisions": []}
        (root / "parts" / "cravado.json").write_text(json.dumps(ledger, indent=1, ensure_ascii=False))
        sk = root / "sketches" / ("board_%s.png" % bid); sk.write_bytes(data)
        lj = str((root / "parts" / "cravado.json").resolve())
        pf = HERE / "projects.json"; pj = json.loads(pf.read_text())
        pj["projects"].insert(0, {"name": name, "name_pt": ledger["project_pt"], "path": lj})
        pf.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + "\n")
        Handler.projects = pj["projects"]
        fast.append_chat(root / "chat.jsonl", fast.status_line("image"))      # cravado-fast: instant status (speed item a)
        ok, _ = notify_session("[cravado new project] Edson started a project on the board. Drawing: %s . Project folder: %s . "
                               "Read the drawing: name the project from what he drew or wrote (projects.json + the ledger's project/project_pt), "
                               "and make your best first visualization of it right away, even rough: the parts (studio parts if any are recognisable, "
                               "product parts otherwise) and an assembly in parts/<folder>/assembly.json so the 3D is never empty. Then say in a "
                               "line what you read and what you made." % (sk, root), key=lj, where="--project '%s'" % lj)
        return self.send_json({"ok": True, "key": key, "path": lj, "name": name, "told": ok})

    def drawnpart(self, q):
        """A product part drawn on the new part page: the drawing joins the project's sketches and the session is told to
        make the part (auto name) and put it in the assembly."""
        bid = (q.get("id") or [""])[0]
        if not re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d(-\d+)?", bid):
            return self.send_json({"error": "bad id"}, 400)
        data = self._png_body()
        lj = self.ledger()
        if not data or not lj:
            return self.send_json({"error": "no drawing or no project"}, 400)
        d = lj.parent.parent / "sketches"; d.mkdir(exist_ok=True)
        f = d / ("part_%s.png" % bid); f.write_bytes(data)
        fast.append_chat(lj.parent.parent / "chat.jsonl", fast.status_line("image"))   # cravado-fast: instant status (speed item a)
        ok, _ = notify_session("[cravado new part] Edson drew a new part for the project %s. Drawing: %s . Give it a name from the drawing "
                               "(or an automatic one), make a first rough model, add it to the project's assembly so it shows in the 3D and the parts list, "
                               "and say in a line what you made." % (lj, f), key=str(lj), where="--project '%s'" % lj)
        return self.send_json({"ok": True, "file": f.name, "told": ok})

    def board(self, q):
        """cravado 0.2's history (Edson 03:47: everything I draw gets saved). One PNG per board, as seen (chalk on black),
        rewritten while he draws on it: <project>/sketches/board_<id>.png, or boards/<space>/ for the home screen."""
        bid = (q.get("id") or [""])[0]
        if not re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d(-\d+)?", bid):
            return self.send_json({"error": "bad id"}, 400)
        n = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(n)
        if n < 100 or n > 30_000_000 or not data.startswith(b"\x89PNG"):
            return self.send_json({"error": "not a png"}, 400)
        space = (q.get("space") or [""])[0]
        if space:
            if not re.fullmatch(r"[a-z0-9-]{1,60}", space):
                return self.send_json({"error": "bad space"}, 400)
            d = HERE / "boards" / space
        else:
            lj = self.ledger()
            if not lj:
                return self.send_json({"error": "no project"}, 400)
            d = lj.parent.parent / "sketches"
        d.mkdir(parents=True, exist_ok=True)
        f = d / ("board_%s.png" % bid)
        tmp = f.with_suffix(".tmp"); tmp.write_bytes(data); tmp.replace(f)
        return self.send_json({"ok": True, "name": f.name})

    def measure(self, body):
        """One reading for one dimension (Edson, 21:46: one drawing, one number; the tool extrapolates the rest).
        {part, dim, value (number, or an option for a choice), note, status: measured | cant}. The dim becomes
        measured (blue); dims that derive from it become extrapolated (green). A fact lands in the project ledger."""
        pid, did = body.get("part") or "", body.get("dim") or ""
        pj = HERE / "parts" / pid / "part.json"
        if not pj.is_file():
            return self.send_json({"error": "no such part"}, 400)
        part = load(pj)
        d = next((x for x in part["dims"] if x["id"] == did), None)
        if not d:
            return self.send_json({"error": "no such dim"}, 400)
        st = body.get("status", "measured")
        now = time.strftime("%Y-%m-%d %H:%M")
        lj = self.ledger(body.get("project"))
        job = load(lj) if lj and lj.is_file() else None
        fact = {"id": "F-%03d" % (len((job or {}).get("facts", [])) + 1), "part": pid, "dim": did, "what": d.get("what"), "value": body.get("value"),
                "status": st, "note": body.get("note", ""), "who": "Edson", "at": now, "instrument": "caliper" if not d.get("options") else "eyes",
                "photos": [ph["path"] for ph in (job or {}).get("photos", []) if ph.get("part") == pid and ph.get("dim") == did and not ph.get("fact")]}
        if st == "measured":
            v = body.get("value")
            if d.get("options"):
                if v not in d["options"]:
                    return self.send_json({"error": "not one of the options"}, 400)
            elif isinstance(d.get("value"), list):          # e.g. a counterbore Ø × depth
                if not (isinstance(v, list) and len(v) == len(d["value"]) and all(isinstance(x, (int, float)) for x in v)):
                    return self.send_json({"error": "give %d numbers" % len(d["value"])}, 400)
            elif isinstance(d.get("value"), str) or (d.get("value") is None and not d.get("unit")):
                if not (isinstance(v, str) and v.strip()):
                    return self.send_json({"error": "no value"}, 400)
            elif not isinstance(v, (int, float)):
                return self.send_json({"error": "no value"}, 400)
            fact["prev"] = {"value": d.get("value"), "source": d.get("source"), "ref": d.get("ref"), "confidence": d.get("confidence")}
            # flag "read again?" only against a number worth trusting (a drawing or a datasheet: medium or high);
            # a range around a guess catches nothing (rule 11, 2026-10-21 23:25)
            if isinstance(v, (int, float)) and isinstance(d.get("tol"), (int, float)) and isinstance(d.get("value"), (int, float)) and d.get("source") not in ("measured", "extrapolated", "intent") and d.get("confidence") in ("medium", "high"):
                fact["in_range"] = abs(v - d["value"]) <= d["tol"]
            d["value"] = v; d["source"] = "measured"; d["confidence"] = "high"; d.pop("cant", None)
            d["ref"] = "Edson %s%s" % (now, (" · " + body["note"]) if body.get("note") else "")
            d["prev"] = fact["prev"]
            fact["extrapolated"] = extrapolate(part)
            mj = pj.parent / "measurements.json"
            ms = load(mj) if mj.is_file() else []
            ms.append({k: fact.get(k) for k in ("id", "dim", "what", "value", "who", "at", "instrument", "note", "extrapolated")})
            save(mj, ms)
        else:
            d["cant"] = body.get("note") or "can't measure"
        part["status"] = part_status(part)
        save(pj, part)
        if job is not None:
            for ph in job.get("photos", []):
                if ph.get("part") == pid and ph.get("dim") == did and not ph.get("fact"):
                    ph["fact"] = fact["id"]
            job.setdefault("facts", []).append(fact)
            save(lj, job)
        out = status(load(lj)) if job is not None else status(None)
        out["part"] = part; out["project_path"] = str(lj) if lj else None; out["projects"] = self.projects
        return self.send_json(out)

    def undo(self, body):
        """Withdraw the last fact of a dimension: the dim gets its previous claim back, and so do the dims that were
        extrapolated from it."""
        pid, did = body.get("part") or "", body.get("dim") or ""
        lj = self.ledger(body.get("project"))
        job = load(lj) if lj and lj.is_file() else None
        pj = HERE / "parts" / pid / "part.json"
        if not pj.is_file():
            return self.send_json({"error": "no such part"}, 400)
        part = load(pj); dm = D(part)
        fact = None
        for f in reversed((job or {}).get("facts", [])):
            if f["part"] == pid and f["dim"] == did and not f.get("withdrawn"):
                fact = f; break
        d = dm.get(did)
        if d is not None:
            if fact and fact.get("prev"):
                d.update(fact["prev"]); d.pop("prev", None)
            elif d.get("prev"):
                d.update(d["prev"]); d.pop("prev", None)
            d.pop("cant", None)
            extrapolate(part)        # resets every extrapolated dim and recomputes from what is still measured
            part["status"] = part_status(part)
            save(pj, part)
        if fact:
            fact["withdrawn"] = True
            for ph in job.get("photos", []):
                if ph.get("fact") == fact["id"]:
                    ph.pop("fact", None)
            save(lj, job)
        out = status(load(lj)) if job is not None else status(None)
        out["part"] = part; out["project_path"] = str(lj) if lj else None; out["projects"] = self.projects
        return self.send_json(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8874)
    ap.add_argument("--project", default=None, help="a project's cravado.json; default: the first in projects.json")
    a = ap.parse_args()
    pj = HERE / "projects.json"
    Handler.projects = load(pj).get("projects", []) if pj.is_file() else []
    chosen = a.project or (DEFAULT_PROJECT if any(p.get("path") == DEFAULT_PROJECT for p in Handler.projects) else (Handler.projects[0]["path"] if Handler.projects else None))
    Handler.project_json = pathlib.Path(chosen).expanduser().resolve() if chosen else None
    if Handler.project_json and not Handler.project_json.is_file():
        print("no ledger at %s: starting with no project in hand" % Handler.project_json, flush=True)
        Handler.project_json = None
    srv = Server(("0.0.0.0", a.port), Handler)
    fast.warm_up()                       # cravado-fast: both build workers start now, so the first rebuild is warm

    def runner_error(key, where, text):  # a failed headless turn says so in the thread instead of going silent
        if key.startswith("space:"):
            f = HERE / "boards" / key[6:] / "chat.jsonl"
        else:
            f = pathlib.Path(key).parent.parent / "chat.jsonl"
        if fast.inside_fork(f):
            fast.append_chat(f, {"who": "it", "kind": "status", "auto": True, "text": text, "text_pt": text,
                                 "at": time.strftime("%H:%M"), "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "t": round(time.time(), 3)})
    fast.RUNNER.on_error = runner_error
    fast.ROOTS[:] = [str(project_root(pathlib.Path(p["path"]))) for p in Handler.projects if p.get("path")]

    def runner_done(key, rec):             # 0.3: the cravado session hears AFTER the drawing session's turn, never before
        if key.startswith("space:") or rec.get("dry_run"):
            return
        f = pathlib.Path(key).parent.parent / "chat.jsonl"
        last, _ = fast.last_it_line(f)
        said = (last or {}).get("text", "")[:600] if isinstance(last, dict) else ""
        notify_live("[cravado-draw] the drawing session finished a turn on %s in %ss (rc %s). Its last line: %s\nThread: %s . "
                    "Review when Edson asks for a print; reset it from the cravado session (MERGE-0.3.md)."
                    % (pathlib.Path(key).parent.parent.name, rec.get("secs"), rec.get("rc"), said or "(none)", f))
    fast.RUNNER.on_done = runner_done

    def paper():                           # cravado's own paper (rabisco copy, :8490): Oraculo starts only this server, so start it here
        import socket as _s
        c = _s.socket(); c.settimeout(1)
        try:
            c.connect(("127.0.0.1", 8490)); return
        except OSError:
            pass
        finally:
            c.close()
        log = pathlib.Path.home() / ".cache" / "cravado"; log.mkdir(parents=True, exist_ok=True)
        subprocess.Popen(["python3", str(HERE / "rabisco" / "server.py"), "--port", "8490"], cwd=str(HERE / "rabisco"),
                         stdout=open(log / "paper.log", "a"), stderr=subprocess.STDOUT, start_new_session=True)
    try:
        if fast.runner_config().get("drawing_session", True):
            paper()
    except Exception as e:
        print("paper not started: %s" % e, flush=True)
    print("cravado http://localhost:%d  ledger %s" % (a.port, Handler.project_json or "(none)"), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
