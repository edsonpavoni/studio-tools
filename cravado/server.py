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
    GET  /api/models?path=<assembly.json>   every model of an assembly in one answer: [4 bytes, little endian: length of the list][json [[url, bytes], …]][the files]
    GET  /file/<path under 0000 AI>   a model file (.stl .3mf .obj .glb .json only) for the viewer, CORS open
    POST /api/measure {part, dim, value, note, status: measured|cant}   one reading; the dim turns measured (blue), derived dims extrapolated (green); a fact in the ledger
                       with a project named, the fact goes to that project's ledger; with none (the shelf), only to the part's folder. `fact_in` says which
    POST /api/undo    {part, dim}  (`undone` false: there was nothing to take back) withdraws the last fact of that dimension (and what was extrapolated from it), in the ledger it was written in
    POST /api/photo, /api/drawing, /api/newpart, /api/solve   gone: 410. Their handlers were never in this file; files go through /api/chat or /api/drawnpart
    POST /api/project  {path}      switches the project in hand to one listed in projects.json

A file that cannot be read (half written) never empties an answer: its last good content is used and the answer says so, in
`error` (an assembly, an item, a studio part), `ledger_error` (an assembly in the list) or `errors: [{file, error}]` (a job, an assembly).

The entry point (Edson, 2026-10-21): start from photos. The tool solves what it can (drawings, listings, known
references in a photo) and writes a confidence on every dimension; only low-confidence dimensions that touch
something become cards. Names (Edson, 13:05): studio parts = bought, on the shelf here; parts = a project's own,
fabricated (print, cut, engrave) or drawn, shown inside the project's assembly.
"""
import hashlib
import argparse, gzip, http.server, ipaddress, json, math, os, pathlib, re, stat, sys, time, traceback, urllib.parse, urllib.request, threading, subprocess
from concurrent.futures import ThreadPoolExecutor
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


class BadInput(ValueError):
    """the request is wrong: answered 400"""


class NoProject(Exception):
    """the request names a project cravado does not have: answered 404, never another project's data"""


class Unreadable(Exception):
    """a file a writer needs is half written: answered 503, nothing is saved"""


WRITE = threading.RLock()            # read, change, write: one at a time, or two devices erase each other's reading


def under(p):
    """a path as cravado shows it: from the 0000 AI folder"""
    return os.path.relpath(p, ROOT) if str(p).startswith(str(ROOT) + os.sep) else str(p)


def load(p):
    """for whoever writes the file back: the content now, or Unreadable. Readers use peek."""
    try:
        return json.loads(pathlib.Path(p).read_text())
    except ValueError as e:
        raise Unreadable("%s cannot be read now (%s): nothing was saved" % (under(p), e))


def save(p, obj):
    tmp = "%s.%d-%d.tmp" % (p, os.getpid(), threading.get_ident())     # a name of its own: two writers never share one
    try:
        with open(tmp, "w") as h:
            h.write(json.dumps(obj, indent=2, ensure_ascii=False) + "\n"); h.flush(); os.fsync(h.fileno())
        os.replace(tmp, p)
    except BaseException:
        pathlib.Path(tmp).unlink(missing_ok=True); raise


def save_all(*files):
    """[(path, content), …]: every one is written beside its place first, then all are named. A folder that cannot be written stops
    it before anything changed: a reading saved in the part and not in the ledger was typed again, and counted twice."""
    ready, named = [], []
    try:
        for p, obj in files:
            tmp = "%s.%d-%d.tmp" % (p, os.getpid(), threading.get_ident()); ready.append((tmp, p))
            with open(tmp, "w") as h:
                h.write(json.dumps(obj, indent=2, ensure_ascii=False) + "\n"); h.flush(); os.fsync(h.fileno())
        for tmp, p in ready:
            old = pathlib.Path(p).read_bytes() if os.path.isfile(p) else None
            os.replace(tmp, p); named.append((p, old))
    except BaseException:
        for p, old in reversed(named):         # one of them could not be replaced (locked): the ones before it go back, all or nothing
            try:
                if old is None:
                    pathlib.Path(p).unlink(); continue
                back = "%s.%d-back.tmp" % (p, os.getpid()); pathlib.Path(back).write_bytes(old); os.replace(back, p)
            except OSError:
                pass
        for tmp, _ in ready:
            pathlib.Path(tmp).unlink(missing_ok=True)
        raise


def signature(p):
    """Tells one state of a file from another. The inode and the change time are in it because a sync can put a new file in
    place with an older date."""
    s = os.stat(p)
    return (s.st_mtime_ns, s.st_size, s.st_ino, s.st_ctime_ns)


_SEEN = {}                           # path: (signature, content, error)


def peek(p, kind=dict):
    """(content, error) of a json file, read again only when it changed. Half written = the last good content and the error, so
    one bad file never empties a page. Shared between requests: never change what it returns, never save it."""
    p = str(p)
    try:
        sig = signature(p)
    except OSError:
        _SEEN.pop(p, None); return None, "%s is not there" % under(p)
    c = _SEEN.get(p)
    if c and c[0] == sig:
        return c[1], c[2]
    last = c[1] if c else None
    try:
        obj, err = json.loads(pathlib.Path(p).read_text()), None
        if not isinstance(obj, kind):
            raise ValueError("not a json %s" % ("list" if kind is list else "object"))
    except OSError as e:                 # the disk, not the file: ask again next time
        return last, "%s cannot be read now (%s)" % (under(p), e.strerror)
    except ValueError as e:
        obj, err = last, "%s cannot be read now (%s)" % (under(p), e)
    _SEEN[p] = (sig, obj, err)
    return obj, err


def part_json(pid):
    """parts/<pid>/part.json of the shelf, or None. An id is a folder name, never a path."""
    if not isinstance(pid, str) or not re.fullmatch(r"[a-z0-9_.-]+", pid) or ".." in pid or pid == ".":
        return None
    pj = HERE / "parts" / pid / "part.json"
    return pj if pj.is_file() else None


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
        touches = bool(d.get("ask")) or (part.get("id"), d["id"]) in carded
        if touches and (low or d.get("ask")):
            missing.append(d["id"])
        elif low:
            unsolved.append(d["id"])
    reason = "no shape yet" if not part.get("shape") else ("%d to measure" % len(missing) if missing else "")
    return {"flag": bool(missing) or not part.get("shape"), "missing": missing, "unsolved": unsolved, "reason": reason}


def list_parts(job):
    carded = {tuple(x.split(":", 1)) for r in (job or {}).get("rows") or [] for x in r.get("needs") or [] if ":" in x}
    out = []
    for pj in sorted((HERE / "parts").glob("*/part.json")):
        part, err = peek(pj)
        try:
            e = shelf_entry(pj, part or {}, carded)
        except Exception as x:               # one odd part never empties the shelf
            e = shelf_entry(pj, {}, carded); err = err or "%s: %r" % (under(pj), x)
        if err:
            e["error"] = err
        out.append(e)
    return out


def shelf_entry(pj, part, carded):
    dims = part.get("dims", [])
    conf = lambda d: d.get("confidence") or ("high" if d.get("source") == "measured" else "medium" if d.get("source") == "datasheet" else "low")
    counts = {k: sum(1 for d in dims if conf(d) == k) for k in ("high", "medium", "low")}
    counts["measured"] = sum(1 for d in dims if d.get("source") == "measured")
    mj = pj.parent / "measurements.json"
    last = None
    if mj.is_file():
        ms = peek(mj, list)[0]
        last = next((m.get("at") for m in reversed(ms or []) if isinstance(m, dict) and not (m.get("withdrawn") and str(m.get("note") or "").startswith("taken back; its only record"))), None)
    pid = part.get("id", pj.parent.name)
    return {"id": pid, "name": part.get("name", pid), "sku": part.get("sku", ""), "status": part.get("status", ""),
                "status_note": part.get("status_note", ""), "counts": counts, "dims": len(dims), "has_model": (pj.parent / "model.stl").is_file(),
                "has_shape": bool(part.get("shape")), "last_measured": last, **part_flag(part, carded)}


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
    rows = {r.get("id"): r for r in (job or {}).get("rows") or []}
    if any(r not in rows for r in row_ids):      # a row nobody wrote proves nothing: no stamp
        return ""
    # a row whose fit was proven on a printed coupon (PROTOCOL 28: anchored value == design) is trusted by the anchor:
    # the stamp carries the anchor, not the datasheet dims behind it (2026-10-25: the 6701 rows R7/R8 blocked every drum and lid)
    anch = {r for r in row_ids if (rows.get(r, {}).get("anchored") or {}).get("value") is not None and rows[r]["anchored"]["value"] == rows[r].get("design")}
    needs = sorted({x for r in row_ids if r not in anch for x in rows.get(r, {}).get("needs", [])})
    if not needs and not anch:
        return ""
    vals = [["anchor:" + r, rows[r]["anchored"]["value"], rows[r]["anchored"].get("on")] for r in sorted(anch)]
    for x in needs:
        pid, _, did = x.partition(":")
        pj = part_json(pid)
        sp, err = peek(pj) if pj else (None, None)
        pdims = [] if err or not sp else sp.get("dims", [])      # a stamp never rests on a file that cannot be read now
        d = next((d for d in pdims if d["id"] == did), None)
        if d and d.get("when"):          # ruled out by an earlier answer: not part of the stamp
            dm = {x["id"]: x for x in pdims}
            if any((dm.get(k.split(":")[-1]) or {}).get("source") in ("measured", "extrapolated", "intent") and dm[k.split(":")[-1]].get("value") not in (w if isinstance(w, list) else [w]) for k, w in d["when"].items()):
                continue
        if not d or d.get("source") not in ("measured", "extrapolated", "intent"):
            return ""
        vals.append([x, d.get("value"), d.get("answer")])
    return hashlib.sha256(json.dumps(vals, sort_keys=True).encode()).hexdigest()[:12]


def kind_of(it):
    return it.get("kind") or ("studio" if it.get("studio") else "part" if it.get("make") else "drawn")


def row_state(rows, ids):
    """the status of each row an item names; a row the ledger does not have is red (PROTOCOL 15: nothing leaves on it)"""
    return {r: rows.get(r, "red") for r in ids or []}


def state_of(st):
    """a file's state as it rides in a url and in `drawings`: two saves in one second, or an older file put back, still differ"""
    return "%d-%d" % (st.st_mtime_ns, st.st_size)


def resolve_assembly(afile, job, version=None, paths=None):
    """Every item of the manifest with a url the viewer can fetch, placements, and the fabrication-gate status of
    each part from the ledger rows it names. paths: a dict to fill with {url: the file behind it} (/api/models)."""
    folder = folder_v = afile.parent
    a, err = peek(afile)
    vf = folder / "assembly" / "versions" / version / "assembly.json" if version else None
    if vf and vf.is_file():                          # the kept copy first, also when the live file still carries the same version
        a, err = peek(vf); folder_v = vf.parent
    elif version and version != (a or {}).get("version"):
        return None
    if a is None:
        raise Unreadable(err)
    a = dict(a)
    errors = list((job or {}).get("errors") or [])
    if err:
        a["error"] = err; errors.insert(0, {"file": under(afile), "error": err})
    rows = {r.get("id"): r.get("status", "none") for r in (job or {}).get("rows") or []}
    first_card = {r.get("id"): (r.get("ask_ids") or [None])[0] for r in (job or {}).get("rows") or []}
    root = project_root_of(afile)
    where, base = str(root.resolve()) + os.sep, str(folder_v.resolve())      # once per assembly, not once per item (450 in the kitchen)
    ask = "?project=" + urllib.parse.quote(str(root / "parts" / "cravado.json"))

    def rel(f):
        """(found, url, what is wrong) of a file named by an item. The file's state rides in the URL: a model rebuilt under the
        same version is fetched again, never the cached one"""
        path = os.path.normpath(os.path.join(base, f))
        try:
            st = os.lstat(path)
            if stat.S_ISLNK(st.st_mode):
                path = os.path.realpath(path); st = os.stat(path)
        except OSError:
            return False, None, None
        if not stat.S_ISREG(st.st_mode):
            return False, None, None
        if path.startswith(where):
            url = "/project/" + urllib.parse.quote(path[len(where):]) + ask + "&m=" + state_of(st)
        elif path.startswith(str(ROOT) + os.sep) and pathlib.Path(path).suffix.lower() in FILE_EXT:      # another project's model: the other door
            url = "/file/" + urllib.parse.quote(under(path)) + "?m=" + state_of(st)
        else:
            return True, None, "%s is outside the project" % f
        if paths is not None:
            paths[url] = path
        return True, url, None

    def stamp_of(f):
        try:
            return pathlib.Path(os.path.join(base, f) + ".stamp").read_text().strip()
        except (OSError, ValueError):
            return ""

    def resolve_item(o):
        kind = o["kind"] = kind_of(o)
        if kind == "studio":
            sid = o.get("studio", "")
            pj = part_json(sid)
            mf = HERE / "parts" / sid / "model.stl" if pj else None
            sp, perr = peek(pj) if pj else (None, None)
            # a measure-only part (no shape, no model: a list of site measures) draws nothing, so no url to fail on
            has = bool(mf and mf.exists())
            o["url"] = ("/api/model?part=%s" % sid + ("&m=" + state_of(mf.stat()) if has else "")) if sp and (sp.get("shape") or has) else None
            if paths is not None and o["url"]:
                paths[o["url"]] = sid
            o["found"] = bool(pj)
            if sp:
                o["shelf"] = {"name": sp.get("name"), "status": sp.get("status"), **part_flag(sp)}
            if perr or model_error(sid):
                o["error"] = perr or model_error(sid)
        else:
            o["found"], o["url"], bad = rel(o["file"]) if o.get("file") else (False, None, None)
            if bad:
                o["error"] = bad
        if o.get("shown") is False:
            o["solo_url"], o["url"] = o.get("url"), None     # not in the assembled view, but tapped twice it shows alone (Edson 20:09)
        if kind == "part":
            ids = o.get("rows") or []
            o["row_status"] = row_state(rows, ids)
            o["status"] = worst(list(o["row_status"].values())) if ids else "none"
            o["row_card"] = {r: first_card.get(r) for r in ids}
            lost = [r for r in ids if r not in rows]
            if lost:
                o["row_missing"] = lost
            o["make"] = o.get("make") or "print"
            # the stamp: what the file was built from (sidecar <file>.stamp or the item's "stamp") vs what the ledger says now
            o["ledger_hash"] = ledger_hash(job, ids)
            o["stamp"] = (stamp_of(o["file"]) if o.get("file") and ids else "") or o.get("stamp") or ""
            o["stamped"] = bool(o["stamp"]) and o["stamp"] == o["ledger_hash"]
            if o.get("print_file"):          # the file the printer slices (the part in its print pose): listed and stamped like the placed one
                o["print_url"] = rel(o["print_file"])[1]
                o["print_stamp"] = stamp_of(o["print_file"])
                o["print_stamped"] = bool(o["print_stamp"]) and o["print_stamp"] == o["ledger_hash"]
                o["stamped"] = o["stamped"] and o["print_stamped"]

    items = []
    for it in a.get("parts") or []:
        o = dict(it) if isinstance(it, dict) else {}
        try:
            if not o:
                raise ValueError("not an item: %r" % (it,))
            resolve_item(o)
        except Exception as e:                       # one odd item never takes the assembly away
            o.update(kind=o.get("kind") or "drawn", url=None, found=False, error="this item cannot be read (%s)" % e)
            if o["kind"] == "part":
                o.update(status="red", stamped=False)
        items.append(o)
    a["items"] = items
    if a.get("sketch"):
        try:
            sp = (folder / a["sketch"]).resolve()
            if sp.is_file():
                a["sketch_url"] = "/project/" + str(sp.relative_to(root)) + ask
        except (TypeError, ValueError):              # outside the project: no picture, the 3D still opens
            errors.append({"file": under(afile), "error": "the sketch is outside the project"})
    a["counts"] = {k: sum(1 for i in items if i["kind"] == k) for k in ("studio", "part", "drawn")}
    a["worst"] = worst([i.get("status") for i in items if i["kind"] == "part"])
    a["folder"] = folder.name
    a["path"] = str(afile.relative_to(ROOT)) if ROOT in afile.parents else str(afile)
    vdir = folder / "assembly" / "versions"
    a["versions"] = versions_of(a)
    have = {v.name for v in vdir.glob("v*")} if vdir.is_dir() else set()
    for v in a["versions"]:
        v["snapshot"] = v.get("v") in have
    a["drawings"] = drawings_of(folder, a)
    a["has_kinds"] = (folder.parent / "kinds.json").is_file()
    if errors:
        a["errors"] = errors
    return a


def drawings_of(folder, a):
    """the .svg files the 2d page can ask for (beside the models, or at an item's `flat`) with their state: it asks for no others"""
    out = {}
    try:
        with os.scandir(folder) as it:
            for e in it:
                if e.name.endswith(".svg") and e.is_file():
                    out[e.name] = state_of(e.stat())
    except OSError:
        pass
    for i in a.get("parts") or []:
        f = i.get("flat") if isinstance(i, dict) else None
        if isinstance(f, str) and f.endswith(".svg") and f not in out:
            try:
                out[f] = state_of(os.stat(folder / f))
            except OSError:
                pass
    return out


def versions_of(a):
    return [dict(v) if isinstance(v, dict) else {"v": str(v)} for v in a.get("versions") or []]


def project_root_of(afile):
    # <project>/parts/<folder>/assembly.json → <project>; also <project>/parts/process/<folder>/assembly.json (superseded, 2026-10-26)
    for p in afile.parents:
        if (p / "parts" / "cravado.json").is_file():
            return p
    return afile.parent.parent.parent


def manifests(lj):
    """the assembly.json files of a project; process/ = superseded, listed last"""
    p = project_root(lj) / "parts"
    return sorted(p.glob("*/assembly.json")) + sorted((p / "process").glob("*/assembly.json"))


_COUNTS = {}                         # path: (the manifest as read, counts by kind, the rows each part names)


def counts_of(af, a):
    """what the list needs of the items, counted again only when the manifest was read again"""
    c = _COUNTS.get(str(af))
    if not c or c[0] is not a:
        items = [i for i in a.get("parts") or [] if isinstance(i, dict)]
        kinds = [kind_of(i) for i in items]
        c = _COUNTS[str(af)] = (a, {k: kinds.count(k) for k in ("studio", "part", "drawn")}, [i.get("rows") or [] for i, k in zip(items, kinds) if k == "part"])
    return c[1], c[2]


def list_assemblies(project_json, job):
    """The list, from the manifests alone: no model file is looked at (that was 67,000 stats a call for 112 assemblies)."""
    out = []
    if not project_json:
        return out
    rows = {r.get("id"): r.get("status", "none") for r in (job or {}).get("rows") or []}
    for af in manifests(project_json):
        a, err = peek(af)
        try:
            e = list_entry(af, a or {}, rows)
        except Exception as x:               # one odd manifest never takes the others away
            e = list_entry(af, {}, rows); err = err or "%s: %r" % (under(af), x)
        if err:
            e["error"] = err
        out.append(e)
    out.sort(key=lambda x: (x["process"], x["stale"], -x["minute"]))
    for x in out:
        del x["minute"]
    return out


def list_entry(af, a, rows):
    try:
        m = af.stat().st_mtime
    except OSError:                          # deleted meanwhile
        m = 0
    counts, named = counts_of(af, a)
    proto = a.get("proto")
    if isinstance(proto, dict) and proto.get("state") == "superseded":      # the version menu knows live and archived: superseded is archived
        proto = {**proto, "state": "archived", "was": "superseded"}
    folder = af.parent.name
    return {"process": af.parent.parent.name == "process", "folder": folder, "path": under(af), "id": a.get("id", folder), "name": a.get("name", folder), "name_pt": a.get("name_pt"),
            "version": a.get("version"), "created": a.get("created"), "updated": time.strftime("%Y-%m-%d %H:%M", time.localtime(m)), "minute": int(m) // 60,
            "note": a.get("note", ""), "note_pt": a.get("note_pt"), "hold": a.get("hold"), "proto": proto, "counts": dict(counts),
            "worst": worst([worst(list(row_state(rows, ids).values())) if ids else "none" for ids in named]), "stale": bool(a.get("stale")), "versions": [v.get("v") for v in versions_of(a)]}


CLAIM = ("value", "source", "ref", "confidence")          # what a reading replaces, and an undo gives back


def believed(d, acked=False):
    """the number a reading is judged against: the drawing's or the datasheet's under all the readings, or a reading the model was already
    rebuilt from ("ack"). None = nothing worth trusting (rule 11: a range around a guess catches nothing)"""
    for _ in range(200):
        if not isinstance(d, dict):
            return None
        if d.get("source") in ("intent", "extrapolated"):       # what is meant, or worked out from others: the number is in the claim under it
            d, acked = (d["source"] == "extrapolated" and d.get("prev_claim")) or d.get("prev"), False
            continue
        if d.get("source") != "measured" or acked or d.get("ack"):
            break
        d, acked = d.get("prev"), False
    if not isinstance(d.get("value"), (int, float)) or isinstance(d.get("value"), bool) or d.get("confidence") not in ("medium", "high"):
        return None
    return d


def same_fact(f, pid, did, v, cant=False):
    return isinstance(f, dict) and f.get("part") == pid and f.get("dim") == did and not f.get("withdrawn") and (f.get("status") == "cant") == cant and (cant or f.get("value") == v)


def shallow(claim):
    """a claim without the claims under it: the dimension itself keeps the whole chain, once"""
    return {k: v for k, v in (claim or {}).items() if k != "prev"}


def just_said(d, note):
    """the reading on the dimension is less than two minutes old and has the same note"""
    m = re.match(r"Edson (\d{4}-\d\d-\d\d \d\d:\d\d)(?: · (.*))?$", str(d.get("ref") or ""), re.S)
    try:
        return bool(m) and (m.group(2) or "") == str(note or "") and -60 <= time.time() - time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M")) < 120
    except (ValueError, OverflowError):
        return False


def borrowed_notes(target):
    """the notes of the other versions whose drawings this one shows: a jirau seen from the apartment is as little for cutting as the jirau itself"""
    out, a = {}, peek(target)[0] or {}
    for p in a.get("parts") or []:
        f = str((p.get("file") if isinstance(p, dict) else "") or "")
        if "/" not in f:
            continue
        m = pathlib.Path(os.path.normpath(target.parent / f)).parent / "assembly.json"
        if m == target or m in out or not fast.inside_fork(m) or not m.is_file():
            continue
        o = peek(m)[0] or {}
        out[m] = {"id": o.get("id") or m.parent.name, "note": o.get("note", ""), "note_pt": o.get("note_pt"), "hold": o.get("hold")}
    return list(out.values())


def fact_behind(pid, d, facts):
    """the fact a measured dimension stands on: the one it names, in whatever ledger that is; an older dimension names none, then this
    ledger's last reading of it"""
    at = d.get("fact")
    if at and at.get("project"):
        facts = (peek(ROOT / at["project"])[0] or {}).get("facts") or []
    elif at:
        return {}                        # read on the shelf: no ledger has it
    return next((f for f in reversed(facts) if isinstance(f, dict) and f.get("part") == pid and f.get("dim") == d.get("id") and not f.get("withdrawn") and f.get("status") != "cant"
                 and (not at or f.get("id") == at["id"])), {})


def doubtful(pid, d, facts):
    """measured outside the expected range, and nobody has looked at it yet: its row says check"""
    f = fact_behind(pid, d, facts)
    return d.get("source") == "measured" and (d.get("in_range") is False or f.get("in_range") is False) and not f.get("ack") and not d.get("ack")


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
        if d.get("source") == "extrapolated" and (d.get("derive") or d.get("prev_claim")):       # one with no rule was written by hand: a claim like another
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
    for pid in (job or {}).get("parts") or []:
        if pid not in seen:
            seen.append(pid)
    for r in (job or {}).get("rows") or []:
        for need in r.get("needs") or []:
            pid = need.split(":")[0]
            if pid not in seen and part_json(pid):
                seen.append(pid)
    return seen


def expected(d):
    """the range a reading of this dimension should fall in, or None. The measuring page asks twice outside it, on the shelf too"""
    claim = believed(d.get("prev") if d.get("source") == "measured" and not d.get("ack") else d)
    if not claim or not isinstance(d.get("tol"), (int, float)):
        return None
    return {"claim": claim["value"], "lo": round(claim["value"] - d["tol"], 3), "hi": round(claim["value"] + d["tol"], 3), "src": ("%s · %s" % (claim.get("source", ""), claim.get("ref", ""))).strip(" ·")}


def status(job):
    """The asks (one dimension each, from the parts' dims that carry an `ask`), the rows (red / amber / check / green)
    and the counts. One ask = one drawing = one number."""
    if not job:
        return {"project": None, "asks": [], "parts": [], "rows": [], "facts": [], "counts": {"red": 0, "amber": 0, "check": 0, "green": 0}}
    job = dict(job); job["facts"] = [f for f in job.get("facts") or [] if isinstance(f, dict)]; job["rows"] = [dict(r) for r in job.get("rows") or [] if isinstance(r, dict)]      # the ledger as read is shared (peek): only the copy is marked
    errors = []
    latest = {}
    for f in job.get("facts") or []:
        if not f.get("withdrawn") and f.get("part") and f.get("dim"):
            latest[(f["part"], f["dim"], f.get("status") == "cant")] = f
    asks, dims_state, moot, parts = [], {}, set(), {}
    n = 0
    for pid in project_parts(job):
        pj = part_json(pid)
        if pj:
            part, err = peek(pj)
            if err:
                errors.append({"file": under(pj), "error": err})
            if not part:
                continue
            parts[pid] = part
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
            f = latest.get((pid, d["id"], "cant" in d))
            measured = d.get("source") in ("measured", "extrapolated", "intent")
            a = {"id": "A%d" % n, "part": pid, "part_name": part.get("name", pid), "dim": d["id"], "what": d.get("what"), "ask": d["ask"], "ask_pt": d.get("ask_pt"),
                 "kind": "choice" if d.get("options") else "number", "options": d.get("options"), "options_pt": d.get("options_pt"), "unit": d.get("unit", "mm"),
                 "view": d.get("view"), "marks": d.get("marks"), "photo": d.get("photo"), "value": d.get("value"), "source": d.get("source"), "confidence": d.get("confidence"),
                 "ref": d.get("ref"), "why": d.get("why"), "why_pt": d.get("why_pt"), "tol": d.get("tol"),
                 "fact": f, "said": d.get("cant_fact" if "cant" in d else "fact"), "answered": measured, "cant": bool(d.get("cant")),
                 "photos": [ph for ph in job.get("photos") or [] if isinstance(ph, dict) and ph.get("part") == pid and ph.get("dim") == d["id"]]}
            a["expect"] = expected(d); a["in_range"] = d["in_range"] if "in_range" in d else f.get("in_range") if f else None
            if not a["expect"]:
                del a["expect"]
            asks.append(a)
    for r in job["rows"]:
        needs = r.get("needs") or []
        need = [dims_state.get(tuple(x.split(":", 1))) for x in needs if x not in moot]
        lost = [x for x in needs if x not in moot and not dims_state.get(tuple(x.split(":", 1)))]
        if lost:                          # a dimension or part that does not exist was never measured: the row stays open and says which
            r["missing"] = lost
        done = bool(need) and not lost and all(d.get("source") in ("measured", "extrapolated", "intent") for d in need)
        anch = r.get("anchored") or {}
        if anch.get("value") is not None and anch.get("value") == r.get("design"):
            r["status"] = "green"          # the fit itself was proven on a printed coupon against the real part (PROTOCOL 28)
        elif not done:
            r["status"] = "red" if r.get("fit") in RED_FITS else "amber"
        elif any(doubtful(x.split(":", 1)[0], dims_state[tuple(x.split(":", 1))], job.get("facts") or []) for x in needs if x not in moot):   # "ack": the model was rebuilt from the measured value (cravado, with the date and what changed)
            r["status"] = "check"
        else:
            r["status"] = "green"
        r["ask_ids"] = [a["id"] for a in asks if "%s:%s" % (a["part"], a["dim"]) in needs]
    job["asks"] = asks
    job["parts"] = project_parts(job)
    job["counts"] = {s_: sum(1 for r in job["rows"] if r["status"] == s_) for s_ in ("red", "amber", "check", "green")}
    job["open"] = sum(1 for a in asks if not a["answered"] and not a["cant"])
    job["moot"] = sorted(moot)
    job["pending"] = sum(1 for part in parts.values() for d in part.get("dims", []) if d.get("ask") and condition(part.get("id"), d) == "pending")
    if errors:
        job["errors"] = errors
    return job


def job_of(lj):
    """a ledger with its asks and row status, for reading. (job, error): the error is the ledger's own, half written"""
    job, err = peek(lj) if lj else (None, None)
    job = status(job)
    if err:
        job["errors"] = [{"file": under(lj), "error": err}] + (job.get("errors") or [])
    return job, err


VENV_PY = pathlib.Path.home() / ".venvs" / "cravado" / "bin" / "python"


_MODELS = {}                         # part id: {lock, failed: signature of what did not build, why}


def model_error(pid):
    """why the model on disk is older than its numbers, or None"""
    return (_MODELS.get(pid) or {}).get("why")


def model_for(pid):
    """parts/<pid>/model.stl rebuilt when part.json is newer. Returns the URL path or None."""
    pj = part_json(pid)
    if not pj or not VENV_PY.is_file():
        return None
    pdir = pj.parent; stl = pdir / "model.stl"
    url = lambda: "parts/%s/model.stl?t=%d" % (pid, int(stl.stat().st_mtime)) if stl.is_file() else None
    if not (peek(pj)[0] or {}).get("shape"):     # nothing to build (a list of site measures: 2 s of python at every look), or a model made by hand
        return url()
    m = _MODELS.setdefault(pid, {"lock": threading.Lock()})
    with m["lock"]:                              # one build at a time, and nobody reads it half written
        now = signature(pj)[:3]                  # taken before the numbers are read: a reading saved during the build is built next time
        if stl.is_file() and stl.stat().st_mtime >= pj.stat().st_mtime and m.get("built", now) == now:      # built: also a part.json put in place with an older date is new
            m["why"] = None; m["built"] = now; return url()
        sig = (now, signature(HERE / "model.py"))
        if m.get("failed") != sig:               # what failed is not tried again until something changes
            try:
                r = subprocess.run([str(VENV_PY), str(HERE / "model.py"), str(pj)], capture_output=True, text=True, timeout=120)
                (pdir / "model.log").write_text(r.stdout + r.stderr)
                m["failed"] = sig if r.returncode else None
                if not r.returncode:
                    m["built"] = now
                m["why"] = "the model could not be rebuilt from the new numbers: %s" % ((r.stderr or r.stdout).strip().splitlines() or ["no reason given"])[-1] if r.returncode else None
            except Exception as e:
                (pdir / "model.log").write_text(str(e)); m["why"] = "the model could not be rebuilt: %s" % e
        return None if m["why"] else url()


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


TAILNET = ipaddress.ip_network("100.64.0.0/10")       # Tailscale: the studio's own devices, away from home (their long names end in .ts.net)


def studio_host(name):
    """is this host the studio's: this Mac, a .local name, a private address. Any other is a website."""
    name = (name or "").rstrip(".").lower()
    if name.endswith((".local", ".ts.net")) or (name and re.fullmatch(r"[a-z0-9-]*[a-z][a-z0-9-]*", name)):      # localhost, or a machine's bare name: no website has one
        return True
    try:
        ip = ipaddress.ip_address(name.split("%")[0])
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or (ip.version == 4 and ip in TAILNET)


def host_of(url):
    try:
        return urllib.parse.urlsplit(url).hostname
    except ValueError:
        return None


class Handler(http.server.SimpleHTTPRequestHandler):
    timeout = 30                 # a client that goes silent in the middle lets its thread go
    project_json = None          # set in main(); None = no project in hand
    projects = []                # [{name, path}] from projects.json
    known = {}                   # {path as listed: the ledger's real path}

    def ledger(self, want=None):
        """The ledger this request is about: ?project=<path> (or body.project), else the project in hand. A project that is named
        but unknown, or whose ledger is not there now, is an error: it was answered with the project in hand, and a measure landed there."""
        if want is None:
            want = (self.q().get("project") or [None])[0]
        if not want:
            return self.project_json
        lj = self.known.get(want)
        if not lj:                       # the same file by another spelling
            real = pathlib.Path(want).resolve() if isinstance(want, str) and "\0" not in want else None
            lj = real if real in self.known.values() or (real and real == self.project_json) else None
        if not lj or not lj.is_file():
            raise NoProject("no such project now: %s" % want)
        return lj

    def job(self, want=None):
        """for reading (shared, see peek)"""
        lj = self.ledger(want)
        return peek(lj)[0] if lj else None

    projects_sig = None

    @classmethod
    def refresh_projects(cls):
        """projects.json re-read when it changed: a new project needs no restart (Edson 2026-12-13: 'I have to close and open cravado')"""
        pj = HERE / "projects.json"
        try:
            m = signature(pj)
        except OSError:
            return
        if m != cls.projects_sig:
            try:
                found = [p for p in load(pj).get("projects", []) if p.get("path")]
                cls.known = {p["path"]: pathlib.Path(p["path"]).resolve() for p in found}
                cls.projects = found
                cls.projects_sig = m
                fast.ROOTS[:] = [str(project_root(pathlib.Path(p["path"]))) for p in cls.projects]
            except Exception:
                pass                         # half-written file: keep the old list, try again next poll

    def tree_sig(self):
        """one cheap signature (stat only) of what the home and the version menus are built from: projects.json, every ledger,
        every assembly.json (live and process/) and its snapshot folders, every studio part. Any new or changed version changes it.
        In a fixed order: with the project in hand first, opening a project looked like a change to every open page."""
        self.refresh_projects()
        h = hashlib.sha1()

        def add(p):
            try:
                h.update(("%s %r" % (p, signature(p)[:3])).encode())      # not the change time: a sync touches it without a new content
            except OSError:
                pass
        add(HERE / "projects.json")
        for lj in sorted(self.all_ledgers()):
            add(lj)
            for af in manifests(lj):
                add(af); add(af.parent / "assembly" / "versions")
        for pj in sorted((HERE / "parts").glob("*/part.json")):      # a half written part empties a job: its repair must be seen too
            add(pj)
        return h.hexdigest()[:16]

    def all_ledgers(self):
        """Every known project's ledger path, the one in hand first. The print gate must see every assembly,
        whatever project the page has in hand."""
        out = []
        for lj in [self.project_json, *self.known.values()]:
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
        self.send_body(body)

    def send_body(self, data):
        for i in range(0, len(data), 1 << 18):       # in pieces: the 30 s of `timeout` are for one piece, not for a whole big model
            self.wfile.write(data[i:i + (1 << 18)])

    def body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise BadInput("bad Content-Length")
        if not 0 <= n <= 64_000_000:
            raise BadInput("too big")
        data = self.rfile.read(n)
        if len(data) != n:
            raise BadInput("the request was cut")
        return data

    def read_json(self):
        def no(x):
            raise BadInput("%s is not a number" % x)
        try:
            b = json.loads(self.body() or b"{}", parse_constant=no)
        except BadInput:
            raise
        except ValueError as e:
            raise BadInput("not json: %s" % e)
        if not isinstance(b, dict):
            raise BadInput("not a json object")
        return b

    def answer(self, route):
        """Every request goes through here. It must be for a host of the studio (a website cannot stand in for one), a POST must not
        come from a website's page, and what goes wrong is answered in json instead of closing the connection without a word."""
        self.sent = False
        origin, host = self.headers.get("Origin"), self.headers.get("Host")
        try:
            if (host and not studio_host(host_of("//" + host))) or (self.command == "POST" and origin and not studio_host(host_of(origin))):
                return self.send_json({"ok": False, "error": "only from the studio's own pages"}, 403)
            path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path).replace(str(ROOT) + "/", "", 1)
            if "\0" in path:
                raise BadInput("not a path")
            if any(x.startswith(".") and x != "." for x in path.split("/")):       # .runner, .git, ..
                self.send_error(404); return
            return route()
        except (BrokenPipeError, ConnectionResetError, TimeoutError) as e:
            if self.sent or not getattr(e, "filename", None):
                self.close_connection = True; return            # the client left
            out = ({"ok": False, "error": "the disk did not answer in time: %s" % under(e.filename)}, 503)
        except BadInput as e:
            out = ({"ok": False, "error": str(e)}, 400)
        except NoProject as e:
            out = ({"ok": False, "error": str(e)}, 404)
        except Unreadable as e:
            out = ({"ok": False, "error": str(e)}, 503)
        except Exception as e:
            traceback.print_exc()
            out = ({"ok": False, "error": "%s: %s" % (type(e).__name__, e)}, 500)
        if not self.sent:
            self.send_json(*out)

    def send_response(self, *a, **kw):
        self.sent = True
        super().send_response(*a, **kw)

    def serve_file(self, path: pathlib.Path, cors=False, stale=None):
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
        if stale:                        # the model shown is older than its numbers, and why
            self.send_header("X-Cravado-Stale", stale.encode("ascii", "replace").decode()[:300])
        self.end_headers()
        self.send_body(data)

    def end_headers(self):
        # the viewer and its vendor files may be imported by pages on other ports (VIZ.md)
        # a request that is not HTTP (a browser trying HTTPS) gets its error reply before any path is parsed: no path, no extra headers
        p = urllib.parse.urlparse(getattr(self, "path", "") or "").path
        if p in ("/viz.js", "/fastgeo.js") or p.startswith("/vendor/") or p.startswith("/api/") or p.startswith("/file/") or p.startswith("/project/"):
            origin = self.headers.get("Origin") if getattr(self, "headers", None) else None
            if origin and studio_host(host_of(origin)):       # the studio's pages, by name: with * any website could read the projects
                self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        if not any(h.lower().startswith(b"cache-control") for h in getattr(self, "_headers_buffer", [])):
            # a page always gets the viewer and the pages as they are now; the rest (css, fonts, pt.json) is kept but asked for again
            self.send_header("Cache-Control", "no-store" if p.endswith((".js", ".html", "/")) else "no-cache")
        super().end_headers()

    def q(self):
        return urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

    def manifest_at(self, pth):
        """the assembly.json a request names (?path=, its folder or the file, under 0000 AI), or None"""
        target = (ROOT / pth.replace(str(ROOT) + "/", "", 1)).resolve() if "\0" not in pth else ROOT
        if target.is_dir():
            target = target / "assembly.json"
        return target if ROOT in target.parents and target.name == "assembly.json" and target.is_file() and not any(x.startswith(".") for x in target.relative_to(ROOT).parts) else None

    # ---- routes
    def do_GET(self):
        return self.answer(self.get)

    def do_HEAD(self):
        return self.answer(super().do_HEAD)

    def do_POST(self):
        return self.answer(self.post)

    def get(self):
        self.refresh_projects()          # stat only: a project added to projects.json is known on the next request
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/job":
            lj = self.ledger()
            j, _ = job_of(lj)
            j["projects"] = self.projects
            j["project_path"] = str(lj) if lj else None
            return self.send_json(j)
        if path == "/api/parts":
            return self.send_json(list_parts(self.job()))
        if path == "/api/tree":              # 2026-12-13: new versions, projects and ledgers show up without closing the page
            return self.send_json({"sig": self.tree_sig()})
        if path == "/api/changes":           # cravado-fast (speed item b): what changed since the page last looked; stat only
            folder, lj = self.assembly_folder((self.q().get("a") or [""])[0])
            if not folder:
                return self.send_json({"error": "no such assembly"}, 404)
            try:
                since = float((self.q().get("since") or ["0"])[0] or 0)
            except ValueError:
                since = 0.0
            shelf = self.shelf_files(folder / "assembly.json")
            now, files = fast.changes(folder, since, self.elsewhere(folder / "assembly.json") | shelf)
            if shelf & set(files):           # a studio part was measured: its model comes with the assembly
                files = sorted(set(files) - shelf | {"assembly.json"})
            last, n = fast.last_it_line(project_root(lj) / "chat.jsonl") if lj else (None, 0)
            return self.send_json({"now": now, "files": files, "status": (last or {}).get("text", ""),
                                   "status_pt": (last or {}).get("text_pt"), "status_t": fast.said_at(last), "status_kind": (last or {}).get("kind"),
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
            if not part_json(pid):
                self.send_error(404); return
            model_for(pid)
            return self.serve_file(HERE / "parts" / pid / "model.stl", cors=True, stale=model_error(pid))
        if path == "/api/assemblies":
            # every project's assemblies (the print gate reads this); each carries its project_path for the home to filter
            out, ledgers = [], self.all_ledgers()
            cold = [af for lj in ledgers for af in manifests(lj) if str(af) not in _SEEN]
            if len(cold) > 8:            # the first look after a start: read together, a file Dropbox must bring back does not hold the next
                with ThreadPoolExecutor(8) as ex:
                    list(ex.map(peek, cold))
            for lj in ledgers:
                job, err = job_of(lj)
                for a in list_assemblies(lj, job):
                    a["project_path"] = str(lj); out.append({**a, "ledger_error": err} if err else a)
            return self.send_json(out)
        if path == "/api/assembly":
            q = self.q()
            a, pth, v = (q.get("a") or [""])[0], (q.get("path") or [""])[0], (q.get("v") or [None])[0]
            if ".." in a or a.startswith("/") or (v and not re.fullmatch(r"[\w. +-]+", v)) or ".." in (v or ""):      # names, never paths
                self.send_error(404); return
            if pth:
                target = self.manifest_at(pth)
                if not target:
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
                            if (peek(t)[0] or {}).get("id") == a:
                                target, tj = t, lj; break
                        if target:
                            break
                if not target:
                    self.send_error(404); return
            if pth:                      # its own project's ledger: the jirau lives inside the mezanino's folder, the first that contains it is not its own
                tj = project_root_of(target) / "parts" / "cravado.json"
            fast.changes(target.parent, 0, self.elsewhere(target) | self.shelf_files(target))      # the same names as /api/changes asks for, or each look forgets what the other saw and the page redraws for ever
                  # what the page is about to load is what "changed" is counted from
            res = resolve_assembly(target, job_of(tj)[0] if tj and tj.is_file() else None, v)
            if not res:
                self.send_error(404); return
            res["borrowed"] = borrowed_notes(target)
            return self.send_json(res)
        if path == "/api/models":
            # every model of an assembly in one answer (the kitchen: 450): [4 bytes: length of the list][the list, [[url, bytes], …]][the files].
            # The urls are the ones /api/assembly gives; a file that cannot be read is left out and the viewer asks for it alone.
            target, files = self.manifest_at((self.q().get("path") or [""])[0]), {}
            if not target:
                self.send_error(404); return
            res = resolve_assembly(target, None, paths=files)
            urls, blobs = [], []
            for u in dict.fromkeys(i["url"] for i in res["items"] if i.get("url")):
                f = files.get(u)
                if u.startswith("/api/model?"):          # a studio part: rebuilt first when its numbers changed
                    if model_error(f) or not model_for(f):
                        continue                         # asked alone, so its answer can say why it is old
                    f = HERE / "parts" / f / "model.stl"
                try:
                    blobs.append(pathlib.Path(f).read_bytes()); urls.append(u)
                except (OSError, TypeError):
                    pass
            head = json.dumps([[u, len(b)] for u, b in zip(urls, blobs)]).encode()
            data = len(head).to_bytes(4, "little") + head + b"".join(blobs)
            zipped = "gzip" in (self.headers.get("Accept-Encoding") or "")
            if zipped:
                data = gzip.compress(data, 1)
            self.send_response(200); self.send_header("Content-Type", "application/octet-stream"); self.send_header("Cache-Control", "no-store")
            if zipped:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.send_body(data); return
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
            try:
                after = int((q.get("after") or ["0"])[0] or 0)
            except ValueError:
                raise BadInput("after is a number")

            def line(l):                 # a broken line keeps its place (the page counts them) and never hides the others
                try:
                    m = json.loads(l)
                    if isinstance(m, dict):
                        return m
                except ValueError:
                    pass
                return {"who": "it", "kind": "status", "text": "(a line of this conversation cannot be read)"}
            msgs = [line(l) for l in f.read_text(errors="replace").split("\n") if l.strip()] if f.is_file() else []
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
            if ROOT not in target.parents or target.suffix.lower() not in FILE_EXT or any(x.startswith(".") for x in target.relative_to(ROOT).parts):
                self.send_error(403); return
            return self.serve_file(target, cors=True)
        if path == "/api/part":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            pid = (q.get("id") or [""])[0]
            pj = part_json(pid)
            if not pj:
                self.send_error(404); return
            part, err = peek(pj)
            if part is None:
                raise Unreadable(err)
            part = dict(part)
            if err:
                part["error"] = err
            part["model"] = model_for(pid)
            part["dims"] = [dict(d, expect=x) if x else d for d in part.get("dims") or [] for x in [expected(d)]]
            if model_error(pid):
                part["model_error"] = model_error(pid)
            part["files"] = sorted(p.name for p in (HERE / "parts" / pid / "drawings").glob("*")) if (HERE / "parts" / pid / "drawings").is_dir() else []
            return self.send_json(part)
        if path == "/api/view":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            pid, view = (q.get("part") or [""])[0], (q.get("view") or [""])[0]
            pj = part_json(pid)
            if not pj:
                self.send_error(404); return
            svg = figures.figure({"view": view, "dim": (q.get("dim") or [None])[0]}, peek(pj)[0] or {}).encode()
            self.send_response(200); self.send_header("Content-Type", "image/svg+xml; charset=utf-8"); self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(svg))); self.end_headers(); self.wfile.write(svg); return
        if path == "/api/figure":
            q = self.q()
            pid, did = (q.get("part") or [""])[0], (q.get("dim") or [""])[0]
            if q.get("ask"):
                a = next((a for a in status(self.job())["asks"] if a["id"] == q["ask"][0]), None)
                if a:
                    pid, did = a["part"], a["dim"]
            pj = part_json(pid)
            if not pj:
                self.send_error(404); return
            part = peek(pj)[0] or {}
            d = next((d for d in part.get("dims", []) if d["id"] == did), {})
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
            # a named project answers for itself: another project's file with the same name is not the one asked for
            for lj in [self.ledger()] if self.q().get("project") else self.all_ledgers():
                root = lj.parent.parent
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

    def post(self):
        self.refresh_projects()
        path = urllib.parse.urlparse(self.path).path
        if path in ("/api/measure", "/api/answer", "/api/undo"):          # answer: the old name of measure
            b = self.read_json(); b["project"] = b.get("project") or (self.q().get("project") or [None])[0]
            with WRITE:                    # answered after: a slow iPad does not hold the next reading
                out = self.undo(b) if path == "/api/undo" else self.measure(b)
            return self.send_json(*out)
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
            self.body()                    # taken in and dropped, or the browser sees a cut connection instead of this answer
            # cravado-fast: disabled. Their handlers are not in this server.py (nor in the original's: the calls raised
            # AttributeError), and anything that pings a session must go through notify_session -> the fork runner only.
            return self.send_json({"ok": False, "error": "not in cravado 0.3 (use /api/chat or /api/drawnpart)"}, 410)
        if path == "/api/project":
            want = str(self.read_json().get("path") or "").strip()
            if want not in self.known or not self.known[want].is_file():
                return self.send_json({"error": "not a known project (projects.json)"}, 400)
            Handler.project_json = self.known[want]
            j, _ = job_of(self.project_json); j["projects"] = self.projects; j["project_path"] = str(self.project_json)
            return self.send_json(j)
        self.send_error(404)

    def shelf_files(self, afile):
        """the part.json of every studio part in an assembly, as names relative to its folder"""
        return {os.path.relpath(HERE / "parts" / i["studio"] / "part.json", afile.parent) for i in (peek(afile)[0] or {}).get("parts") or []
                if isinstance(i, dict) and part_json(i.get("studio"))}

    def elsewhere(self, afile):
        """the files a manifest uses from other folders (../): /api/changes watches them too"""
        man = peek(afile)[0] or {}
        return {f for i in man.get("parts") or [] if isinstance(i, dict) for f in (i.get("file"), i.get("print_file"), i.get("flat")) if isinstance(f, str) and "/" in f}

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
        img = str(body.get("image") or "")
        if img.startswith("data:image/png;base64,"):
            try:
                data = base64.b64decode(img.split(",", 1)[1])
            except ValueError:
                raise BadInput("the picture is not base64")
            pics.mkdir(parents=True, exist_ok=True)
            stem, n = ("chat_%s" if who == "me" else "reply_%s") % time.strftime("%Y-%m-%d_%H-%M-%S"), 1   # his drawings and the session's pictures apart
            while True:                          # two in one second: the second gets -2, never the first one's place
                name = stem + ("-%d" % n if n > 1 else "") + ".png"
                try:
                    with (pics / name).open("xb") as h:
                        h.write(data)
                    break
                except FileExistsError:
                    n += 1
            msg["file"] = str(pics / name)
            q = urllib.parse.urlparse(self.path).query
            msg["src"] = ("/boards/%s/%s" % (pics.name, name)) if "space=" in q else ("/project/sketches/%s?project=%s" % (name, urllib.parse.quote(str(self.ledger()))))
        elif body.get("src"):
            msg["src"] = str(body["src"])
        f.parent.mkdir(parents=True, exist_ok=True)
        fast.append_chat(f, msg)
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
        data = self.body(); n = len(data)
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
        with WRITE:                      # two at once each kept their own list of projects, and one was lost
            pf = HERE / "projects.json"; pj = load(pf)      # first: when it cannot be read nothing is made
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
            pj["projects"].insert(0, {"name": name, "name_pt": ledger["project_pt"], "path": lj})
            save(pf, pj); self.refresh_projects()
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
        data = self.body(); n = len(data)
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
        tmp = f.with_suffix(".%d.tmp" % threading.get_ident()); tmp.write_bytes(data); tmp.replace(f)
        return self.send_json({"ok": True, "name": f.name})

    def fact_place(self, body, pid):
        """(ledger, its content) where a reading is written as a fact, or (None, None): the project the request names, when the part
        is one of its own. With no project named (the shelf) it stays with the part: it was put in whatever project was in hand."""
        want = body.get("project")
        if not want:
            return None, None
        lj = self.ledger(want); job = load(lj)
        used = set(project_parts(job)) | {f.get("part") for f in job.get("facts") or [] if isinstance(f, dict)}
        read = [peek(af)[0] for af in manifests(lj)]           # one that cannot be read now may be the one that has it: the project named is believed
        if pid not in used and all(read) and not any(i.get("studio") == pid for a in read for i in a.get("parts") or [] if isinstance(i, dict)):
            return None, None
        return lj, job

    def after_fact(self, body, part, **more):
        """what measure and undo answer: the job the page is on, the part, and where the fact went"""
        lj = self.ledger(body.get("project"))
        out, _ = job_of(lj)
        out.update(part=part, project_path=str(lj) if lj else None, projects=self.projects, **more)
        return out, 200

    def measure(self, body):
        """One reading for one dimension (Edson, 21:46: one drawing, one number; the tool extrapolates the rest).
        {part, dim, value (number, or an option for a choice), note, status: measured | cant}. The dim becomes
        measured (blue); dims that derive from it become extrapolated (green). A fact lands in the ledger of the project
        named; the part's own measurements.json has every reading. Called with WRITE held; returns (answer, http code)."""
        pid, did = body.get("part") or "", body.get("dim") or ""
        pj = part_json(pid)
        if not pj:
            return {"error": "no such part"}, 400
        part = load(pj)
        d = next((x for x in part["dims"] if x["id"] == did), None)
        if not d:
            return {"error": "no such dim"}, 400
        st = body.get("status", "measured")
        if st not in ("measured", "cant"):
            return {"error": "status is measured or cant"}, 400
        now = time.strftime("%Y-%m-%d %H:%M")
        lj, job = self.fact_place(body, pid)
        mj = pj.parent / "measurements.json"
        ms = load(mj) if mj.is_file() else []            # everything is read before anything is written
        free = lambda k, used: next(x for x in ("%s-%03d" % (k, n) for n in range(len(used) + 1, len(used) + 9999)) if x not in used)
        fid = free("F", {f.get("id") for f in job.get("facts") or [] if isinstance(f, dict)}) if job is not None else free("S", {m.get("id") for m in ms})     # S: read on the shelf, no project
        photos = [ph for ph in (job or {}).get("photos") or [] if isinstance(ph, dict) and ph.get("part") == pid and ph.get("dim") == did and not ph.get("fact")]
        extra = []
        fact = {"id": fid, "part": pid, "dim": did, "what": d.get("what"), "value": body.get("value"),
                "status": st, "note": body.get("note", ""), "who": "Edson", "at": now, "instrument": d.get("instrument") or ("caliper" if not d.get("options") else "eyes"),
                "photos": [ph["path"] for ph in photos]}
        where = {"id": fid, "project": under(lj) if lj else None}      # the dimension remembers which fact it stands on, so undo takes back that one
        if st == "measured":
            v = body.get("value")
            number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e9
            if d.get("options"):
                if v not in d["options"]:
                    return {"error": "not one of the options"}, 400
            elif isinstance(d.get("value"), list):          # e.g. a counterbore Ø × depth
                if not (isinstance(v, list) and len(v) == len(d["value"]) and all(number(x) for x in v)):
                    return {"error": "give %d numbers" % len(d["value"])}, 400
            elif isinstance(d.get("value"), str) or (d.get("value") is None and not d.get("unit")):
                if not (isinstance(v, str) and v.strip()):
                    return {"error": "no value"}, 400
            elif not number(v):
                return {"error": "no value"}, 400
            ref = "Edson %s%s" % (now, (" · " + str(body["note"])) if body.get("note") else "")
            if d.get("fact") and "cant" not in d and d.get("source") == "measured" and d.get("value") == v and d["fact"].get("project") == where["project"] and just_said(d, body.get("note")):
                # the same reading sent again (the answer got lost): kept once. When the first save was cut in the middle, what is missing is written now
                at, files = d["fact"]["id"], []
                fact.update(id=at, prev=shallow(d.get("prev")), again=True, **({"in_range": d["in_range"]} if "in_range" in d else {}))
                if job is not None and not any(f.get("id") == at and same_fact(f, pid, did, v) for f in job.get("facts") or [] if isinstance(f, dict)):
                    if any(isinstance(f, dict) and f.get("id") == at for f in job.get("facts") or []):
                        fact["id"] = at = free("F", {f.get("id") for f in job["facts"] if isinstance(f, dict)}); d["fact"]["id"] = at; files.append((pj, part))
                    job.setdefault("facts", []).append(fact); files.append((lj, job))
                if not any(m.get("id") == at and m.get("dim") == did and not m.get("withdrawn") for m in ms):
                    ms.append({**{k: fact.get(k) for k in ("id", "dim", "what", "value", "who", "at", "instrument", "note", "prev")}, "project": where["project"]}); files.append((mj, ms))
                if files:
                    save_all(*files)
                return self.after_fact(body, part, fact_in=where["project"], repeated=True)
            under_it = fact_behind(pid, d, (job or {}).get("facts") or []) if d.get("source") == "measured" else {}
            if not under_it and not d.get("fact") and d.get("source") == "measured":       # an older reading names no ledger: from the shelf, or another project, "the model was rebuilt from it" is still in the one it was read in
                under_it = next((f for x in self.all_ledgers() for f in [fact_behind(pid, d, (peek(x)[0] or {}).get("facts") or [])] if f.get("ack") and f.get("value") == d.get("value")), {})
            fact["prev"] = {k: d.get(k) for k in CLAIM}
            for k in ("fact", "prev", "in_range", "ack"):          # all of it, or a second undo finds nothing under the first
                if d.get(k) is not None:
                    fact["prev"][k] = d[k]
            if d.get("source") == "extrapolated" and d.get("prev_claim"):
                fact["prev"]["prev_claim"] = d["prev_claim"]
            if under_it.get("ack"):
                fact["prev"]["ack"] = under_it["ack"]       # the model was rebuilt from it: the readings after it are judged against it, not only the first
            # flag "read again?" only against a number worth trusting (a drawing or a datasheet: medium or high);
            # a range around a guess catches nothing (rule 11, 2026-10-21 23:25). Every reading is judged against that number, not against
            # the reading before it: the same slip typed twice turned a "check" row green
            claim = believed(d, bool(under_it.get("ack")))
            for k in ("in_range", "ack", "cant"):
                d.pop(k, None)
            old = d.pop("cant_fact", None)
            if claim and isinstance(v, (int, float)) and isinstance(d.get("tol"), (int, float)):
                fact["in_range"] = d["in_range"] = round(abs(v - claim["value"]), 6) <= d["tol"]
            d["value"] = v; d["source"] = "measured"; d["confidence"] = "high"
            d["ref"] = ref
            d["prev"] = fact["prev"]; d["fact"] = where
            fact["extrapolated"] = extrapolate(part)
            fact["prev"] = shallow(fact["prev"])            # the chain is kept once, on the dimension: three copies of it grew with the cube of the readings
            ms.append({**{k: fact.get(k) for k in ("id", "dim", "what", "value", "who", "at", "instrument", "note", "extrapolated", "prev")}, "project": where["project"]})
            if old and old.get("project"):       # measured after all: the "can't" is over, in whatever ledger it was said
                olj = ROOT / old["project"]
                if not olj.is_file():       # its folder was moved
                    olj = next((x for x in self.all_ledgers() if any(isinstance(f, dict) and f.get("id") == old.get("id") and same_fact(f, pid, did, None, True) for f in (peek(x)[0] or {}).get("facts") or [])), olj)
                try:
                    ojob = job if job is not None and (olj == lj or old["project"] == where["project"]) else load(olj) if olj.is_file() else None
                except Unreadable:          # half written now: the reading is worth more than closing that note
                    ojob = None
                for f in (ojob or {}).get("facts") or []:
                    if isinstance(f, dict) and f.get("id") == old.get("id") and f.get("status") == "cant":
                        f["withdrawn"] = True
                if ojob is not None and ojob is not job:
                    extra.append((olj, ojob))
        elif "cant" in d:                # said already: his words are kept up to date, not said twice
            d["cant"] = body.get("note") or d["cant"]; part["status"] = part_status(part)
            at = d.get("cant_fact") or {}; alj = ROOT / at["project"] if at.get("project") else None; ajob = load(alj) if alj and alj.is_file() else None
            told = next((f for f in (ajob or {}).get("facts") or [] if isinstance(f, dict) and f.get("id") == at.get("id") and same_fact(f, pid, did, None, True)), None)
            if told and body.get("note"):
                told["note"] = body["note"]
            elif not told and ajob is not None:       # the first save was cut before the ledger
                ajob.setdefault("facts", []).append(dict(fact, id=at["id"] if not any(isinstance(f, dict) and f.get("id") == at["id"] for f in ajob.get("facts") or []) else free("F", {f.get("id") for f in ajob["facts"] if isinstance(f, dict)}), value=None, note=d["cant"])); d["cant_fact"]["id"] = ajob["facts"][-1]["id"]; told = True
            save_all((pj, part), *([(alj, ajob)] if told else []))
            return self.after_fact(body, part, fact_in=(d.get("cant_fact") or {}).get("project"), repeated=True)
        else:
            d["cant"] = body.get("note") or "can't measure"; d["cant_fact"] = where
        part["status"] = part_status(part)
        files = [(pj, part)] + ([(mj, ms)] if st == "measured" else [])
        if job is not None:
            for ph in photos:
                ph["fact"] = fact["id"]
            job.setdefault("facts", []).append(fact)
            files.append((lj, job))
        save_all(*files, *extra)
        return self.after_fact(body, part, fact_in=where["project"])

    def undo(self, body):
        """Takes back the last thing said about a dimension, one step: a "can't measure" goes and the reading under it stays; a
        reading goes and the claim before it returns, and so do the dims that were extrapolated from it. The fact is withdrawn in
        the ledger it was written in, which may not be the one the page is on. `fact` in the request = the note ({id, project}, or null)
        of the reading the page shows: when another is current now, nothing is taken back (a second tap, or another device)."""
        page = self.ledger(body.get("project"))              # an unknown project is refused before anything changes
        pid, did = body.get("part") or "", body.get("dim") or ""
        pj = part_json(pid)
        if not pj:
            return {"error": "no such part"}, 400
        part = load(pj); d = D(part).get(did)
        if d is None:
            return {"error": "no such dim"}, 400
        cant = "cant" in d
        if not cant and d.get("source") not in ("measured", "intent"):
            return self.after_fact(body, part, undone=False, fact_in=None)      # nothing said: nothing to take back
        at = d.get("cant_fact" if cant else "fact")
        if "fact" in body and (body["fact"] or None) != (at or None):
            return self.after_fact(body, part, undone=False, fact_in=None)
        said = lambda f: isinstance(f, dict) and f.get("part") == pid and f.get("dim") == did and not f.get("withdrawn") and (f.get("status") == "cant") == cant and f.get("status") in ("cant", "measured", None)
        if at:
            lj = (ROOT / at["project"]) if at.get("project") else None
            if lj and not lj.is_file():         # the project's folder was moved: the ledger that has this very fact now
                lj = next((x for x in self.all_ledgers() if any(f.get("id") == at["id"] and same_fact(f, pid, did, d.get("value"), cant) for f in (peek(x)[0] or {}).get("facts") or [] if isinstance(f, dict))), None)
            if at.get("project") and not lj:
                raise Unreadable("%s is not there now: nothing was taken back" % at["project"])
        else:                            # no note of it = older than the notes: the ledger that has this very reading, the page's first
            lj = next((x for x in dict.fromkeys([page, *self.all_ledgers()]) if x and any(said(f) and (cant or f.get("value") == d.get("value")) for f in (peek(x)[0] or {}).get("facts") or [])), page)
        job = load(lj) if lj and lj.is_file() else None
        mine = [f for f in (job or {}).get("facts") or [] if said(f)]
        fact = next((f for f in reversed(mine) if (f.get("id") == at.get("id") if at else cant or f.get("value") == d.get("value"))), None) or (None if at or not mine else mine[-1])
        mj = pj.parent / "measurements.json"
        ms = load(mj) if mj.is_file() else []
        lone = None
        if cant:
            d.pop("cant"); d.pop("cant_fact", None)
        else:
            read = next((m for m in reversed(ms) if m.get("dim") == did and not m.get("withdrawn")
                         and (m.get("id") == (at or fact or {}).get("id") if (at or fact) else m.get("value") == d.get("value"))), None)
            # the claim before it: as the fact kept it, else as the reading or the dimension did, else the fact before this one, else open
            prev = (fact or {}).get("prev") or (read or {}).get("prev") or d.get("prev")
            if prev and d.get("prev") and all(prev.get(k) == d["prev"].get(k) for k in ("value", "source")):
                prev = {**prev, **{k: v for k, v in d["prev"].items() if v is not None}}            # the same claim, with the ones under it, and with what one of the two forgot (a confidence)
            if not prev and len(mine) > 1 and mine[-1] is fact:
                f = mine[-2]; prev = {"value": f.get("value"), "source": "measured", "ref": "Edson %s" % f.get("at"), "confidence": "high"}
            if not prev and (d.get("source") == "intent" or not (fact or read)):
                return self.after_fact(body, part, undone=False, fact_in=None)      # written by a session, with no record of it: taken back here, the number would be lost
            if not fact and not read and d.get("value") is not None:       # the dimension was the only place that had this number: written down before it goes
                used = {m.get("id") for m in ms}
                lone = {"id": next(x for x in ("S-%03d" % n for n in range(len(ms) + 1, len(ms) + 9999)) if x not in used), "dim": did, "what": d.get("what"), "value": d.get("value"), "who": "Edson" if d.get("source") == "measured" else None,
                        "at": time.strftime("%Y-%m-%d %H:%M"), "note": "taken back; its only record was the part: %s" % (d.get("ref") or d.get("source")), "prev": shallow(prev), "project": None, "withdrawn": True}
                ms.append(lone)
            for k in ("prev", "fact", "in_range", "ack"):
                d.pop(k, None)
            for k in CLAIM:             # an old claim may have no ref or confidence: the reading's own must not stay on it
                d.pop(k, None)
            d.update({"value": None, "source": "assumed", **(prev or {"ref": "", "confidence": "low"})})
            extrapolate(part)        # resets every extrapolated dim and recomputes from what is still measured
            if read:
                read["withdrawn"] = True
        part["status"] = part_status(part)
        files = [(mj, ms), (pj, part)] if lone else [(pj, part)] + ([(mj, ms)] if not cant and read else [])      # its only record is written before it goes
        if fact:
            fact["withdrawn"] = True
            for ph in job.get("photos") or []:
                if isinstance(ph, dict) and ph.get("fact") == fact["id"]:
                    ph.pop("fact", None)
            files.append((lj, job))
        save_all(*files)
        return self.after_fact(body, part, undone=True, fact_in=under(lj) if fact else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8874)
    ap.add_argument("--project", default=None, help="a project's cravado.json; default: the first in projects.json")
    a = ap.parse_args()
    Handler.refresh_projects()
    chosen = a.project or (DEFAULT_PROJECT if any(p.get("path") == DEFAULT_PROJECT for p in Handler.projects) else (Handler.projects[0]["path"] if Handler.projects else None))
    Handler.project_json = pathlib.Path(chosen).expanduser().resolve() if chosen else None
    if Handler.project_json and not Handler.project_json.is_file():
        print("no ledger at %s: starting with no project in hand" % Handler.project_json, flush=True)
        Handler.project_json = None
    srv = Server(("0.0.0.0", a.port), Handler)
    fast.warm_up()                       # cravado-fast: both build workers start now, so the first rebuild is warm
    threading.Thread(target=lambda: [peek(af) for lj in list(Handler.known.values()) if lj.is_file() for af in manifests(lj)], daemon=True).start()   # and the first list

    def runner_error(key, where, text):  # a failed headless turn says so in the thread instead of going silent
        if key.startswith("space:"):
            f = HERE / "boards" / key[6:] / "chat.jsonl"
        else:
            f = pathlib.Path(key).parent.parent / "chat.jsonl"
        if fast.inside_fork(f):
            fast.append_chat(f, {"who": "it", "kind": "status", "auto": True, "text": text, "text_pt": text,
                                 "at": time.strftime("%H:%M"), "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "t": round(time.time(), 3)})
    fast.RUNNER.on_error = runner_error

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
