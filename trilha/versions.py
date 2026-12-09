"""versions of a board (fork trilha-versions, 2026-11-05).

A board is a folder (dist/index/) with circuit.json (its netlist and parts) and board.handroute (its drawing).
A VERSION is ONE FILE, <project folder>/versions/v2.10.trilha, a zip container that holds everything that version
needs: circuit.json (its own parts and nets, so a version can drop a capacitor), board.handroute, envelope.json,
ghost.json (whatever exists) and meta.json (id, title, parent, date, file times). Point at the file and you have the
whole version. The project folder is the one above dist/ (a rebuild may wipe dist/).

    versions/index.json        {"current": "v1.00", "versions": [{id, M, m, title, approach, created, from}]}
    versions/v1.00.trilha      the version, one file
    versions/.open/v1.00/      a disposable unpacked copy, made when a version is viewed (the server reads files, not zips)

The files in the board folder itself are the working copy of the CURRENT version.

Rules
- Viewing a version never changes anything: the server reads the unpacked copy and refuses every write.
- "make current" unpacks that version over the working files (the old current is packed first).
- A new version forks from what you are viewing (else from the current one) and becomes current.
- Numbers are two integers (major, minor), minors in steps of 10: v1.00, v1.10 ... a new approach is v2.00.
- A .trilha file can be handed to someone and imported as a new version (import_file).
- The tsx source of a board is NOT in the file (a `tsci build` rewrites the working circuit.json from it).
"""
import io
import json
import os
import re
import shutil
import threading
import time
import zipfile
import zlib

FILES = ("circuit.json", "board.handroute", "envelope.json", "ghost.json")
EXT = ".trilha"
FORMAT = "trilha/1"
MAX_IMPORT = 64 * 1024 * 1024
_lock = threading.RLock()
_view = {"pointer": None, "id": None}
_BUILD_DIRS = ("index", "dist", "build", "out", "output")


def vid(M, m):
    return "v%d.%02d" % (M, m)


def parse_id(s):
    mt = re.fullmatch(r"v(\d+)\.(\d{2})", s or "")
    return (int(mt.group(1)), int(mt.group(2))) if mt else None


def _root(working_cj):
    """<project folder>/versions: the folder above the build folders, because a rebuild may wipe dist/."""
    d = os.path.dirname(working_cj)
    proj = d
    while proj and proj != "/":
        if os.path.basename(proj).lower() not in _BUILD_DIRS:
            break
        proj = os.path.dirname(proj)
    root = os.path.join(proj, "versions")
    old = os.path.join(d, "versions")
    if old != root and os.path.isdir(old) and not os.path.exists(root):     # the first cut kept them in dist/index/
        os.replace(old, root)
    return root


def _file(working_cj, i):
    if parse_id(i) is None:                 # an id is only ever vN.NN: no path can ride in on it
        raise ValueError("bad version id")
    return os.path.join(_root(working_cj), i + EXT)


def file_path(working_cj, i):
    """the .trilha file of a version (the current one is packed first, so the file is up to date), or None."""
    with _lock:
        ix = ensure(working_cj)
        e = next((v for v in ix["versions"] if v["id"] == i), None)
        if not e:
            return None
        if i == ix["current"]:
            _snapshot(working_cj, e)
        return _file(working_cj, i)


def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


def _read_index(working_cj):
    try:
        with open(os.path.join(_root(working_cj), "index.json")) as f:
            ix = json.load(f)
        if isinstance(ix, dict) and isinstance(ix.get("versions"), list) and ix.get("current"):
            return ix
    except (OSError, ValueError):
        pass
    return None


def _save_index(working_cj, ix):
    _write_json(os.path.join(_root(working_cj), "index.json"), ix)


# ------------------------------------------------------------------ the container

def _entry_meta(e):
    return {k: e.get(k) for k in ("id", "M", "m", "title", "approach", "created", "from")}


def _collect_dir(d):
    """{name: (bytes, mtime_ns)} for the version files that exist in a folder."""
    out = {}
    for f in FILES:
        p = os.path.join(d, f)
        if os.path.isfile(p):
            st = os.stat(p)
            with open(p, "rb") as fh:
                out[f] = (fh.read(), st.st_mtime_ns)
    return out


def _collect_zip(zsrc):
    """({name: (bytes, mtime_ns)}, meta) of a .trilha file (path or file object). Only the known names are read,
    so no path inside the zip is ever used."""
    out, meta = {}, {}
    with zipfile.ZipFile(zsrc) as z:
        names = set(z.namelist())
        if "meta.json" in names:
            try:
                meta = json.loads(z.read("meta.json"))
            except ValueError:
                meta = {}
        if not isinstance(meta, dict):
            meta = {}
        mt = meta.get("mtimes") or {}
        for f in FILES:
            if f in names:
                info = z.getinfo(f)
                if info.file_size > MAX_IMPORT:
                    raise ValueError("%s is too large" % f)
                ns = mt.get(f) if isinstance(mt, dict) else None
                if not isinstance(ns, int):
                    ns = int(time.mktime(tuple(info.date_time) + (0, 0, -1)) * 1e9)
                out[f] = (z.read(f), ns)
    return out, meta


def _pack(dst, members, entry, board=None):
    """write a .trilha (zip) atomically."""
    meta = dict(_entry_meta(entry), format=FORMAT, board=board,
                mtimes={n: ns for n, (_, ns) in members.items()}, packed=time.time())
    tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("meta.json", json.dumps(meta, indent=1))
        for n, (data, ns) in members.items():
            zi = zipfile.ZipInfo(n, time.localtime(ns / 1e9)[:6])
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
    os.replace(tmp, dst)


def _write_members(members, d):
    """members into a folder, each keeping its own mtime (a ghost.json is fresh only while its source_mtime matches its
    circuit.json, see netmap), and every version file the members lack removed from it (circuit.json is never removed)."""
    os.makedirs(d, exist_ok=True)
    for f in FILES:
        p = os.path.join(d, f)
        if f in members:
            data, ns = members[f]
            tmp = p + ".tmp"
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.utime(tmp, ns=(ns, ns))
            os.replace(tmp, p)
        elif os.path.exists(p) and f != "circuit.json":
            os.remove(p)


def _board_name(working_cj):
    d = os.path.dirname(working_cj)
    while d and d != "/":
        if os.path.basename(d).lower() not in _BUILD_DIRS:
            return os.path.basename(d)
        d = os.path.dirname(d)
    return None


def _snapshot(working_cj, entry):
    """the working files, packed as that version's .trilha."""
    os.makedirs(_root(working_cj), exist_ok=True)
    _pack(_file(working_cj, entry["id"]), _collect_dir(os.path.dirname(working_cj)), entry, _board_name(working_cj))


def _restore(working_cj, i):
    members, _ = _collect_zip(_file(working_cj, i))
    if "circuit.json" not in members:
        raise ValueError("%s has no circuit.json" % i)
    _write_members(members, os.path.dirname(working_cj))


def _migrate_folders(working_cj, ix):
    """versions kept as folders (first cut of this feature) become .trilha files; the folder goes once the file reads back."""
    root = _root(working_cj)
    for n in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        d = os.path.join(root, n)
        k = parse_id(n)
        if not k or not os.path.isdir(d) or os.path.exists(d + EXT):
            continue
        e = next((v for v in (ix["versions"] if ix else []) if v["id"] == n), None) or {
            "id": n, "M": k[0], "m": k[1], "title": "recovered", "approach": "recovered" if k[1] == 0 else None,
            "created": os.path.getmtime(d), "from": None}
        mem = _collect_dir(d)
        if "circuit.json" not in mem:
            continue
        _pack(d + EXT, mem, e, _board_name(working_cj))
        if "circuit.json" in _collect_zip(d + EXT)[0]:
            shutil.rmtree(d, ignore_errors=True)


def ensure(working_cj):
    """the index, made on first use: the board as it is now becomes v1.00."""
    with _lock:
        ix = _read_index(working_cj)
        root = _root(working_cj)
        if ix:
            _migrate_folders(working_cj, ix)
            return ix
        ixp = os.path.join(root, "index.json")
        if os.path.exists(ixp):                 # an index that cannot be read: keep it aside, rebuild from the files
            os.replace(ixp, ixp + ".bad")
        _migrate_folders(working_cj, None)
        found = []
        for n in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            if n.endswith(EXT) and parse_id(n[:-len(EXT)]):
                try:
                    m = _collect_zip(os.path.join(root, n))[1]
                    m["id"] = n[:-len(EXT)]
                    found.append(m)
                except (OSError, zipfile.BadZipFile, ValueError):
                    pass
        ents = []
        for m in found:
            k = parse_id(m["id"])
            ents.append({"id": m["id"], "M": k[0], "m": k[1], "title": m.get("title") or "recovered",
                         "approach": m.get("approach"), "created": m.get("created") or time.time(), "from": m.get("from")})
        ents.sort(key=lambda e: (e["M"], e["m"]))
        if ents:
            try:
                work = open(os.path.join(os.path.dirname(working_cj), "board.handroute"), "rb").read()
            except OSError:
                work = None
            cur = ents[-1]["id"]
            for e in ents:
                try:
                    mem = _collect_zip(_file(working_cj, e["id"]))[0]
                    if work is not None and mem.get("board.handroute", (None,))[0] == work:
                        cur = e["id"]
                except (OSError, zipfile.BadZipFile, ValueError):
                    pass
            ix = {"current": cur, "versions": ents}
            _save_index(working_cj, ix)
            return ix
        os.makedirs(root, exist_ok=True)
        e = {"id": "v1.00", "M": 1, "m": 0, "title": "the board as it was", "approach": "first version",
             "created": time.time(), "from": None}
        _snapshot(working_cj, e)
        ix = {"current": "v1.00", "versions": [e]}
        _save_index(working_cj, ix)
        return ix


def current_id(working_cj):
    ix = _read_index(working_cj)
    return ix["current"] if ix else None


def sync(working_cj):
    """after a save of the working drawing: the current version's file follows it."""
    with _lock:
        ix = _read_index(working_cj)
        if not ix:
            return
        e = next((v for v in ix["versions"] if v["id"] == ix["current"]), None)
        if e:
            _snapshot(working_cj, e)


# ------------------------------------------------------------------ viewing

def viewing(working_cj):
    """the id being viewed (never the current one), or None."""
    with _lock:
        if _view["pointer"] == working_cj and _view["id"]:
            return _view["id"]
        return None


def _open_copy(working_cj, i):
    """the unpacked copy of a version's file, refreshed when the file changed."""
    z = _file(working_cj, i)
    st = os.stat(z)
    d = os.path.join(_root(working_cj), ".open", i)
    stamp = os.path.join(d, ".stamp")
    want = "%d:%d" % (st.st_mtime_ns, st.st_size)
    try:
        have = open(stamp).read()
    except OSError:
        have = None
    if have != want:
        shutil.rmtree(d, ignore_errors=True)
        mem, _ = _collect_zip(z)
        _write_members(mem, d)
        with open(stamp, "w") as f:
            f.write(want)
    return d


def view_path(working_cj):
    """circuit.json of the viewed version (unpacked), or None."""
    with _lock:
        i = viewing(working_cj)
        if not i:
            return None
        try:
            return os.path.join(_open_copy(working_cj, i), "circuit.json")
        except (OSError, zipfile.BadZipFile, ValueError):
            _view.update(pointer=None, id=None)
            return None


def set_view(working_cj, i):
    with _lock:
        ix = ensure(working_cj)
        if i == ix["current"]:
            _view.update(pointer=None, id=None)
            return None
        if not any(v["id"] == i for v in ix["versions"]) or not os.path.isfile(_file(working_cj, i)):
            raise KeyError("no version %s" % i)
        _open_copy(working_cj, i)
        _view.update(pointer=working_cj, id=i)
        return i


def make_current(working_cj, i):
    with _lock:
        ix = ensure(working_cj)
        if i == ix["current"]:
            _view.update(pointer=None, id=None)
            return ix
        if not any(v["id"] == i for v in ix["versions"]):
            raise KeyError("no version %s" % i)
        cur = next(v for v in ix["versions"] if v["id"] == ix["current"])
        _snapshot(working_cj, cur)        # what you were working on is kept before it is replaced
        _restore(working_cj, i)
        ix["current"] = i
        _save_index(working_cj, ix)
        _view.update(pointer=None, id=None)
        return ix


def _next_id(ix, base, kind):
    b = next(v for v in ix["versions"] if v["id"] == base)
    if kind == "major":
        return max(v["M"] for v in ix["versions"]) + 1, 0
    M = b["M"]
    m = max(v["m"] for v in ix["versions"] if v["M"] == M) + 10
    if m > 90:
        raise ValueError("v%d is full (v%d.90): start a new major" % (M, M))
    return M, m


def new_version(working_cj, kind, title, source=None):
    """fork from what is viewed (else the current one); the new version becomes current.
    `source` = members of an imported file to make the version from instead."""
    with _lock:
        ix = ensure(working_cj)
        base = viewing(working_cj) or ix["current"]
        cur = next(v for v in ix["versions"] if v["id"] == ix["current"])
        _snapshot(working_cj, cur)
        M, m = _next_id(ix, ix["current"] if source is not None else base, kind)
        title = (title or "").strip()[:140] or "untitled"
        e = {"id": vid(M, m), "M": M, "m": m, "title": title, "approach": title if kind == "major" else None,
             "created": time.time(), "from": None if source is not None else base}
        if source is not None:
            members = source
        elif base == ix["current"]:
            members = _collect_dir(os.path.dirname(working_cj))
        else:
            members = _collect_zip(_file(working_cj, base))[0]
        _pack(_file(working_cj, e["id"]), members, e, _board_name(working_cj))
        ix["versions"].append(e)
        _restore(working_cj, e["id"])
        ix["current"] = e["id"]
        _save_index(working_cj, ix)
        _view.update(pointer=None, id=None)
        return ix


def import_file(working_cj, data, title=None):
    """a .trilha file handed over becomes a new minor of the current major (and the current version)."""
    if len(data) > MAX_IMPORT:
        raise ValueError("file too large")
    try:
        members, meta = _collect_zip(io.BytesIO(data))
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError):
        raise ValueError("not a .trilha file (or a damaged one)")      # damaged data, odd compression, encryption
    if "circuit.json" not in members or "board.handroute" not in members:
        raise ValueError("a .trilha file needs circuit.json and board.handroute")
    try:
        json.loads(members["circuit.json"][0])
        json.loads(members["board.handroute"][0])
    except ValueError:
        raise ValueError("circuit.json or board.handroute is not JSON")
    t = (title or "").strip() or ("%s (imported)" % (meta.get("title") or "file"))
    return new_version(working_cj, "minor", t, source=members)


# ------------------------------------------------------------------ the list

_memo = {}


def _memoed(key, fn):
    if key not in _memo:
        if len(_memo) > 400:
            _memo.clear()
        _memo[key] = fn()
    return _memo[key]


def _stamp(*paths):
    out = []
    for p in paths:
        try:
            st = os.stat(p)
            out.append((p, st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((p, None, None))
    return tuple(out)


def _thumb(strokes, cap=60):
    """strokes of a drawing as a few short polylines in a 56 x 36 box, for the row's picture."""
    pts = [p for s in strokes for p in s.get("pts", [])]
    if not pts:
        return []
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    k = min(52 / max(x1 - x0, 1e-6), 32 / max(y1 - y0, 1e-6))
    ox, oy = 2 + (52 - (x1 - x0) * k) / 2, 2 + (32 - (y1 - y0) * k) / 2
    step = max(1, len(strokes) // cap)
    out = []
    for s in strokes[::step]:
        p = s.get("pts", [])
        if len(p) < 2:
            continue
        idx = sorted({0, len(p) - 1} | set(range(0, len(p), max(1, len(p) // 6))))
        out.append([[round(ox + (p[i][0] - x0) * k, 1), round(oy + (p[i][1] - y0) * k, 1)] for i in idx])
    return out


def _info(members):
    """{stats, thumb} from {name: bytes}."""
    def j(n):
        try:
            return json.loads(members[n])
        except (KeyError, ValueError, TypeError):
            return None
    hr, gh, cj = j("board.handroute"), j("ghost.json"), j("circuit.json")
    strokes = hr.get("strokes", []) if isinstance(hr, dict) else []
    return {"stats": {"strokes": len(strokes),
                      "jumpers": len(gh.get("jumpers", [])) if isinstance(gh, dict) else None,
                      "parts": sum(1 for e in cj if isinstance(e, dict) and e.get("type") == "source_component") if isinstance(cj, list) else None},
            "thumb": _thumb(strokes)}


def _info_dir(d):
    paths = [os.path.join(d, f) for f in ("board.handroute", "ghost.json", "circuit.json")]

    def go():
        out = {}
        for p in paths:
            try:
                with open(p, "rb") as fh:
                    out[os.path.basename(p)] = fh.read()
            except OSError:
                pass
        return _info(out)
    return _memoed(("dir",) + _stamp(*paths), go)


def _info_zip(z):
    def go():
        try:
            mem, _ = _collect_zip(z)
        except (OSError, zipfile.BadZipFile, ValueError):
            return {"stats": {"strokes": 0, "jumpers": None, "parts": None}, "thumb": []}
        return _info({n: b for n, (b, _) in mem.items()})
    return _memoed(("zip",) + _stamp(z), go)


def listing(working_cj):
    with _lock:
        ix = ensure(working_cj)
        view = viewing(working_cj)
        wd = os.path.dirname(working_cj)
        rows = []
        for v in ix["versions"]:
            r = dict(v)
            r["cur"] = v["id"] == ix["current"]
            # the current version is read from the working files (they are ahead of its file until the next sync)
            info = _info_dir(wd) if r["cur"] else _info_zip(_file(working_cj, v["id"]))
            r["stats"], r["thumb"] = info["stats"], info["thumb"]
            r["file"] = _file(working_cj, v["id"])
            rows.append(r)
        return {"ok": True, "current": ix["current"], "viewing": view, "readonly": bool(view), "versions": rows}
