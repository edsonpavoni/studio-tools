#!/usr/bin/env python3
"""shapes3d.py: the part-shape ladder of the trilha-3d fork (FORK.md), used by server.py.

For each component of a board: find its card (dist/index/parts3d.map.json first, then the card's
identity.match), then the first rung that has a model:

    studio     cravado shelf part (card "cravado": id, GET http://127.0.0.1:8874/parts/<id>/model.stl = 200)
    maker      card model.url (+ model.file inside a zip), fetched once into <board>/models3d/
    composed   card model.spec = library/<card>/module.json: a module with no maker model, composed by
               module3d/compose.py (board slab + KiCad/parametric component models at photo-scaled
               positions, every dim with cravado's words); Edson's /measure-ask numbers rebuild it
    kicad      card model.kicad = "<Lib>.3dshapes/<name>.step", KiCad packages3D raw URL, fetched once
    lcsc       the model_obj_url / model_step_url already in circuit.json (modelcdn.tscircuit.com / EasyEDA)
    tscircuit  the footprinter_string body the converter makes
    box        card "box" dims (cravado words), else the footprint box, every dim "assumed"

A studio/maker/kicad model is normalized ONCE by shapes3d.mjs (board frame, origin from the card) into
models3d/norm-*.stl, and injected into a TEMP COPY of circuit.json as model_stl_url (an absolute path:
parts3d.mjs reads it from disk). The body is aligned to the EXISTING pads: when the card names the
model's leads (model.cad.pins), the translation is the least-squares fit of those leads onto the pads
with the same port hints, plus the per-board offset in parts3d.map.json; else the pad centroid plus
the offset. Footprints, .tsx and the board's circuit.json are never touched.

    python3 shapes3d.py check <circuit.json>     every placed body vs its pads, from the built parts.glb

Standard library only. MIT, like trilha.
"""
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
# TRILHA3D_* point the tests at a scratch library / asks file / local stubs; unset = the real ones
LIB = os.environ.get("TRILHA3D_LIB") or os.path.join(HERE, "library")
ASKS = os.environ.get("TRILHA3D_ASKS") or os.path.join(HERE, "asks.json")
CRAVADO = os.environ.get("TRILHA3D_CRAVADO") or "http://127.0.0.1:8874"
KICAD_RAW = os.environ.get("TRILHA3D_KICAD_RAW") or "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/"
RANKS = ["studio", "maker", "composed", "kicad", "lcsc", "tscircuit", "box"]
MODULE3D = os.path.join(HERE, "module3d", "compose.py")
MODULE3D_PY = os.path.expanduser("~/.venvs/trilha-3d/bin/python")
FIGURES = os.path.join(HERE, "module3d", "figures.py")      # the measure sheet's drawings (cravado's engine, imported read-only)
CRAVADO_DIR = os.path.join(os.path.dirname(HERE), "cravado")
UA = {"User-Agent": "trilha-3d (Edson Pavoni studio; one fetch per part, cached)"}
FAIL_TTL = 300          # s: a fetch / compose that failed is not tried again before this (a hanging network
                        # would otherwise block every /parts3d for the whole timeout, per model)

# ThreadingHTTPServer: one ladder at a time (normalize / compose write shared files), and one writer of
# asks.json and of the cards at a time (read-modify-write)
_LADDER = threading.RLock()
_WRITE = threading.RLock()
_failed = {}            # key -> (time, note): negative cache for fetches and compose builds


# ------------------------------------------------------------------ small helpers

def _sha1_file(p, _memo={}):
    st = os.stat(p)
    k = (p, st.st_mtime, st.st_size)
    if k not in _memo:
        h = hashlib.sha1()
        with open(p, "rb") as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                h.update(ch)
        _memo[k] = h.hexdigest()
    return _memo[k]


def _safe(s):
    return re.sub(r"[^\w.-]", "_", s)


def _atomic_write(path, data):
    """a unique temp file beside path, then one rename: two writers never share a temp name"""
    if isinstance(data, str):
        data = data.encode()
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix="." + os.path.basename(path) + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _recently_failed(key):
    t = _failed.get(key)
    return t[1] if t and time.time() - t[0] < FAIL_TTL else None


def _fetch(url, dest, offline, timeout=30):
    """dest if it is on disk (fetched once), else download it; None when out of reach (and then not
    tried again for FAIL_TTL s)."""
    if os.path.exists(dest):
        return dest
    if offline or _recently_failed(url):
        return None
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        _atomic_write(dest, data)
        return dest
    except (urllib.error.URLError, OSError, ValueError) as e:
        print("shapes3d: fetch %s: %s" % (url, e))
        _failed[url] = (time.time(), str(e))
        return None


def load_cards():
    out = {}
    for d in sorted(os.listdir(LIB)):
        p = os.path.join(LIB, d, "card.json")
        if os.path.isfile(p):
            try:
                c = json.load(open(p))
                out[c.get("id") or d] = c
            except ValueError as e:
                print("shapes3d: %s: %s" % (p, e))
    return out


def card_paths():
    return [os.path.join(LIB, d, "card.json") for d in sorted(os.listdir(LIB))
            if os.path.isfile(os.path.join(LIB, d, "card.json"))]


def map_path(cj_path):
    return os.path.join(os.path.dirname(cj_path), "parts3d.map.json")


def load_map(cj_path):
    try:
        m = json.load(open(map_path(cj_path)))
        return {k: v for k, v in m.items() if not k.startswith("_")}
    except (OSError, ValueError):
        return {}


def load_asks():
    try:
        a = json.load(open(ASKS))
        return a if isinstance(a, list) else []
    except (OSError, ValueError):
        return []


# ------------------------------------------------------------------ the board's components

def components(cj):
    by = {}
    for e in cj:
        by.setdefault(e["type"], []).append(e)
    src = {e["source_component_id"]: e for e in by.get("source_component", [])}
    pcb = {e["pcb_component_id"]: e for e in by.get("pcb_component", [])}
    pads = {}
    for t in ("pcb_plated_hole", "pcb_smtpad"):
        for e in by.get(t, []):
            if e.get("pcb_component_id") and "x" in e:
                pads.setdefault(e["pcb_component_id"], []).append(
                    {"x": e["x"], "y": e["y"], "hints": e.get("port_hints") or [], "smd": t == "pcb_smtpad"})
    out = []
    for cad in by.get("cad_component", []):
        s = src.get(cad.get("source_component_id"), {})
        p = pcb.get(cad.get("pcb_component_id"), {})
        out.append({"name": s.get("name"), "src": s, "cad": cad, "pcb": p,
                    "pads": pads.get(cad.get("pcb_component_id"), []),
                    "rot": float(((cad.get("rotation") or {}).get("z")) or p.get("rotation") or 0)})
    return out


def _mpns(src):
    m = src.get("manufacturer_part_number") or ""
    return m, [x for v in (src.get("supplier_part_numbers") or {}).values() for x in (v or [])]


def match_card(cards, src):
    mpn, sup = _mpns(src)
    for cid, c in cards.items():
        m = ((c.get("identity") or {}).get("match")) or {}
        for t in m.get("mpn") or []:
            if t and mpn and (mpn == t or re.match(re.escape(t) + r"(\W|$)", mpn)):
                return cid, "mpn %s" % t
        for t in m.get("lcsc") or []:
            if t and t in sup:
                return cid, "lcsc %s" % t
        for t in m.get("text") or []:
            if t and mpn and t in mpn:
                return cid, "text \"%s\"" % t
    return None, None


# ------------------------------------------------------------------ sources of a model

_cravado_seen = {}      # id -> (time, ok)


def _is_stl(data):
    """a binary STL (84 + 50 n bytes, n > 0) or an ASCII one: never an HTML page answered with 200"""
    if len(data) > 84 and len(data) == 84 + 50 * struct.unpack("<I", data[80:84])[0]:
        return True
    return data[:5].lower() == b"solid" and b"facet" in data[:4096]


def cravado_stl(cid, cache, offline):
    """The shelf part's model.stl, refreshed from cravado at most once a minute (GET only),
    the last copy kept for offline. -> (path or None, url)."""
    url = "%s/parts/%s/model.stl" % (CRAVADO, cid)
    dest = os.path.join(cache, "cravado-%s.stl" % _safe(cid))
    now = time.time()
    t, ok = _cravado_seen.get(cid, (0, None))
    if not offline and now - t > 60:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=4) as r:
                data = r.read()
            if _is_stl(data):
                os.makedirs(cache, exist_ok=True)
                if not os.path.exists(dest) or open(dest, "rb").read() != data:
                    _atomic_write(dest, data)
                ok = True
        except (urllib.error.URLError, OSError):
            ok = os.path.exists(dest) or False
        _cravado_seen[cid] = (now, ok)
    return (dest if os.path.exists(dest) else None), url


def maker_file(model, cache, offline):
    """model.url (+ model.file in a zip) -> (local path, fmt, note). STL preferred over STEP when
    the zip holds both."""
    url = model.get("url")
    if not url:
        return None, None, "no url"
    h = hashlib.sha1(url.encode()).hexdigest()[:10]
    base = _safe(urllib.request.url2pathname(url.split("?")[0].rsplit("/", 1)[-1])) or "model"
    dl = _fetch(url, os.path.join(cache, "maker-%s-%s" % (h, base)), offline, timeout=60)
    if not dl:
        return None, None, "not cached and out of reach"
    note = ""
    if model.get("sha1") and _sha1_file(dl) != model["sha1"]:
        note = "sha1 differs from the card (the maker changed the file?)"
    if dl.lower().endswith(".zip"):
        want = model.get("file")
        with zipfile.ZipFile(dl) as z:
            names = [n for n in z.namelist() if not n.endswith("/")]
            pick = None
            if want:
                stem = os.path.splitext(want)[0].lower()
                stl = [n for n in names if os.path.splitext(os.path.basename(n))[0].lower() == stem and n.lower().endswith(".stl")]
                pick = stl[0] if stl else next((n for n in names if os.path.basename(n) == want or n == want), None)
            if not pick:
                pick = next((n for n in names if n.lower().endswith(".stl")), None) or \
                    next((n for n in names if n.lower().endswith((".step", ".stp"))), None)
            if not pick:
                return None, None, "nothing to load in the zip"
            out = os.path.join(cache, "maker-%s-%s" % (h, _safe(os.path.basename(pick))))
            if not os.path.exists(out):
                _atomic_write(out, z.read(pick))
        dl = out
    ext = dl.rsplit(".", 1)[-1].lower()
    return dl, {"stp": "step"}.get(ext, ext), note


def kicad_file(model, cache, offline):
    rel = model.get("kicad")
    url = KICAD_RAW + rel
    dl = _fetch(url, os.path.join(cache, "kicad-" + _safe(rel.replace(".3dshapes/", "__"))), offline)
    return dl, "step", url


def _rebase(meta, out):
    """compose.py writes absolute paths; the files live in out (library/<card>/composed/). Reading them by
    name in out keeps a build valid when the folder moves (the fork merging into studio/trilha)."""
    for k in ("stl", "step", "glb"):
        v = meta.get(k)
        if isinstance(v, str) and v.endswith("." + k):
            meta[k] = os.path.join(out, os.path.basename(v))
    return meta


def composed_file(cid, model, asks):
    """card model.spec -> (meta or None, note). module3d/compose.py runs in ~/.venvs/trilha-3d (build123d)
    only when the spec, compose.py or this card's asks changed; else the last build's meta is read."""
    spec = os.path.join(LIB, cid, model["spec"])
    out = os.path.join(LIB, cid, "composed")
    mine = [a for a in asks if a.get("card") == cid]
    key = hashlib.sha1(json.dumps([_sha1_file(spec), _sha1_file(MODULE3D), mine], sort_keys=True).encode()).hexdigest()
    last = os.path.join(out, "last.json")
    try:
        L = json.load(open(last))
        mp = os.path.join(out, os.path.basename(L["meta"]))
        if L.get("key") == key and os.path.exists(mp):
            m = _rebase(json.load(open(mp)), out)
            if os.path.exists(m["stl"]):
                module_figures(cid, mp, m)
                return m, "composed (cached)"
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if not os.access(MODULE3D_PY, os.X_OK):
        return None, "no ~/.venvs/trilha-3d (build123d): module3d/README.md"
    bad = _recently_failed(("compose", cid, key))
    if bad:
        return None, bad
    fd, ap = tempfile.mkstemp(suffix=".json", prefix="module3d-asks-")
    os.write(fd, json.dumps(mine).encode())
    os.close(fd)
    try:
        r = subprocess.run([MODULE3D_PY, "-I", MODULE3D, "build", spec, out, "--asks", ap, "--card", cid],
                           cwd=HERE, capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, TRILHA3D_KICAD_RAW=KICAD_RAW))
        if r.returncode != 0:
            raise RuntimeError("compose failed: " + ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:300])
        m = _rebase(json.loads(r.stdout.strip().splitlines()[-1]), out)
    except (RuntimeError, subprocess.TimeoutExpired, ValueError, IndexError, OSError) as e:
        note = str(e) if isinstance(e, RuntimeError) else "compose failed: %s: %s" % (type(e).__name__, e)
        _failed[("compose", cid, key)] = (time.time(), note)
        return None, note
    finally:
        os.unlink(ap)
    mp = os.path.join(out, "%s-%s.json" % (m["id"], m["tag"]))
    _atomic_write(last, json.dumps({"key": key, "meta": os.path.basename(mp)}))
    module_figures(cid, mp, m)
    return m, "composed (built)"


def module_figures(cid, meta_path, meta):
    """library/<card>/figures/<dim>-<view>.svg + index.json, drawn by module3d/figures.py with cravado's
    figures.py / figures_shape.py (imported read-only, run with -B so nothing is written in studio/cravado).
    Redrawn when the build (its tag: spec + measured numbers), the adapter, cravado's engine or the folder
    change. Cosmetic: a failure here (cravado's folder missing, a timeout) never costs the part its model."""
    out = os.path.join(LIB, cid, "figures")
    try:
        key = "%s %s %s %s %s" % (meta.get("tag"), _sha1_file(FIGURES), _sha1_file(os.path.join(CRAVADO_DIR, "figures.py")),
                                  _sha1_file(os.path.join(CRAVADO_DIR, "figures_shape.py")), os.path.realpath(out))
        kf = os.path.join(out, ".key")
        try:
            if open(kf).read() == key and os.path.exists(os.path.join(out, "index.json")):
                return
        except OSError:
            pass
        r = subprocess.run([sys.executable, "-B", "-I", FIGURES, "module", meta_path, out], cwd=HERE,
                           capture_output=True, text=True, timeout=60, env=dict(os.environ, TRILHA3D_LIB=LIB))
        if r.returncode == 0:
            _atomic_write(kf, key)
        else:
            print("module3d figures: " + ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:300])
    except (OSError, subprocess.TimeoutExpired) as e:
        print("module3d figures: %s: %s" % (type(e).__name__, e))


def box_figure(q):
    """one drawing of an honest box (w / h / z), on demand: cravado's shape_top / shape_side through the adapter"""
    r = subprocess.run([sys.executable, "-B", "-I", FIGURES, "box", json.dumps(q)], cwd=HERE,
                       capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        raise ValueError(((r.stderr or r.stdout).strip().splitlines() or ["figure failed"])[-1][:300])
    return r.stdout


def module_dims(meta, cid=None):
    """For the view: the asked dims first (ranked), then the other dims that touch something.
    Each row carries its measure sheet (library/<card>/figures/index.json): drawings, face, caliper, marks."""
    asked = {a["dim"]: a for a in meta.get("asks") or []}
    try:
        FI = json.load(open(os.path.join(LIB, cid or meta.get("id") or "", "figures", "index.json")))
    except (OSError, ValueError):
        FI = {}
    rows = []
    for k, d in meta.get("dims", {}).items():
        if k not in asked and not (d.get("touches") and not d.get("expr")):
            continue
        a = asked.get(k) or {}
        rows.append({"id": k, "what": d.get("what"), "v": d.get("v"), "src": d.get("src"), "sigma": d.get("sigma"),
                     "who": d.get("who"), "at": (d.get("at") or "")[:16] or None, "ref": d.get("ref"),
                     "ask": a.get("rank"), "q": a.get("q"), "figure": a.get("figure"), "why": a.get("why"),
                     "touches": d.get("touches")})
        f = (FI.get("dims") or {}).get(k)
        if f:
            v = "?v=%s" % FI.get("tag")
            rows[-1].update(figs=[{"view": w, "url": "/library/%s/figures/%s%s" % (cid or meta.get("id"), f["files"][w], v)}
                                  for w in f.get("views") or [] if w in f.get("files", {})],
                            face=f.get("face"), caliper=f.get("caliper"), mark=f.get("mark"), stl=FI.get("stl"),
                            q=rows[-1]["q"] or f.get("q"), why=rows[-1]["why"] or f.get("why"))   # a measured ask keeps its words
    rows.sort(key=lambda r: (r["ask"] is None, r["ask"] or 0))
    return rows


# ------------------------------------------------------------------ normalize (once per model)

def find_node():
    n = shutil.which("node")
    if n:
        return n
    import glob
    c = sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")))
    for p in reversed(c):
        if os.access(p, os.X_OK):
            return p
    for p in ("/opt/homebrew/bin/node", "/usr/local/bin/node"):
        if os.access(p, os.X_OK):
            return p
    return None


def normalize(src, fmt, cad, cache, tag):
    """-> (stl path, info) from the cache, or by running shapes3d.mjs once."""
    script = os.path.join(HERE, "shapes3d.mjs")
    spec = {"fmt": fmt, "normal": cad.get("model_board_normal_direction") or "z+",
            "rotation": cad.get("rotation") or {}, "drop": cad.get("drop") or [],
            "origin": cad.get("origin"), "origin_meshes": cad.get("origin_meshes"), "pins": cad.get("pins") or {}}
    key = hashlib.sha1(json.dumps([spec, _sha1_file(src), _sha1_file(script)], sort_keys=True).encode()).hexdigest()[:12]
    out = os.path.join(cache, "norm-%s-%s.stl" % (_safe(tag), key))
    meta = out[:-4] + ".json"
    if os.path.exists(out) and os.path.exists(meta):
        try:
            return out, json.load(open(meta))
        except ValueError:
            pass
    node = find_node()
    if not node:
        return None, {"err": "no node on this Mac"}
    spec.update(src=src, out=out)
    fd, sp = tempfile.mkstemp(suffix=".json", prefix="shapes3d-")
    os.write(fd, json.dumps(spec).encode())
    os.close(fd)
    try:
        r = subprocess.run([node, script, sp], cwd=HERE, capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            return None, {"err": ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:300]}
        info = json.loads(r.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return None, {"err": "shapes3d.mjs took over 3 minutes"}
    except (ValueError, IndexError) as e:
        return None, {"err": "shapes3d.mjs answered no JSON: %s" % e}
    finally:
        os.unlink(sp)
    _atomic_write(meta, json.dumps(info))
    return out, info


# ------------------------------------------------------------------ boxes and asks

def _dim(v, src="assumed", **kw):
    d = {"v": round(float(v), 3), "src": src}
    d.update({k: x for k, x in kw.items() if x})
    return d


def _ask_is_mine(a, name, cid, cj_path):
    """An ask belongs to a part by its card (the same physical part on every board), or, with no card,
    by the part's name on the SAME board (U1 on one board is not U1 on another)."""
    if cid and a.get("card") == cid:
        return True
    return a.get("part") == name and not a.get("card") and (not a.get("board") or not cj_path or a["board"] == cj_path)


def box_for(card, comp, asks, cid, cj_path=None):
    """The honest box, in the FOOTPRINT's frame (w along its x; the view and /assembly3d turn it by
    box_rot): the card's dims (cravado words) with the asks' numbers on top, else the footprint's own
    box, every dim assumed. pcb_component width/height are in the BOARD frame (already turned), so a
    footprint turned 90/270 swaps them back."""
    p = comp["pcb"]
    smd = comp["pads"] and all(x["smd"] for x in comp["pads"])
    pw, ph = p.get("width") or 1, p.get("height") or 1
    if round(float(comp.get("rot") or 0)) % 180 == 90:
        pw, ph = ph, pw
    fb = {"w": _dim(max(pw, .6)), "h": _dim(max(ph, .6)), "z": _dim(1 if smd else 3)}
    b = dict(fb)
    for k, v in ((card or {}).get("box") or {}).items():
        if k in ("w", "h", "z") and isinstance(v, dict) and v.get("v") is not None:
            b[k] = dict(v)
    for a in asks:
        if a.get("dim") in ("w", "h", "z") and _ask_is_mine(a, comp["name"], cid, cj_path):
            b[a["dim"]] = _dim(a["value"], "measured", who=a.get("who"), at=a.get("at"), ask=a.get("id"))
    return b


# ------------------------------------------------------------------ placement on the existing pads

def _R(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return lambda v: (c * v[0] - s * v[1], s * v[0] + c * v[1])


def _hint_pin(hints):
    for h in hints:
        if re.fullmatch(r"pin\d+", h):
            return h
    for h in hints:
        if re.fullmatch(r"\d+", h):
            return "pin" + h
    return None


def place(comp, info, entry):
    """-> (world anchor (x,y), theta, fit report). Lead fit when the card names the leads."""
    th = comp["rot"] + float(entry.get("rotZ") or 0)
    R = _R(th)
    off = entry.get("offset") or [0, 0, 0]
    pins = (info or {}).get("pins") or {}
    pads = comp["pads"]
    fit = {"how": None, "pins": 0, "rms_mm": None, "max_mm": None, "per_pin": {}}
    pairs = []
    for p in pads:
        k = _hint_pin(p["hints"])
        if k and k in pins:
            pairs.append((k, (p["x"], p["y"]), R(pins[k])))
    if len(pairs) >= 2:
        W = (sum(pd[0] - pr[0] for _, pd, pr in pairs) / len(pairs),
             sum(pd[1] - pr[1] for _, pd, pr in pairs) / len(pairs))
        fit["how"] = "leads fitted to the pads (%d)" % len(pairs)
    elif pads:
        W = (sum(p["x"] for p in pads) / len(pads), sum(p["y"] for p in pads) / len(pads))
        fit["how"] = "pad centroid"
    else:
        c = comp["pcb"].get("center") or {"x": 0, "y": 0}
        W = (c["x"], c["y"])
        fit["how"] = "component centre (no pads)"
    o = R(off[:2])
    W = (W[0] + o[0], W[1] + o[1])
    if pairs:
        errs = {}
        for k, pd, pr in pairs:
            errs[k] = round(math.hypot(pd[0] - (W[0] + pr[0]), pd[1] - (W[1] + pr[1])), 3)
        fit.update(pins=len(pairs), per_pin=errs, max_mm=max(errs.values()),
                   rms_mm=round(math.sqrt(sum(e * e for e in errs.values()) / len(errs)), 3))
    if any(off):
        fit["offset"] = off
    return W, th, fit


# ------------------------------------------------------------------ the ladder

def _licence(model):
    return (model or {}).get("licence")


def _checked(card, rank):
    if rank == "studio":
        return True
    ca = ((card or {}).get("model") or {}).get("checked_against") or {}
    if ca.get("edson"):                     # Edson's own look (POST /check-model) wins
        return ca["edson"].get("verdict") == "right"
    return bool(ca.get("verdict") and ca.get("by"))


def _rungs(card, cid, model, mcad, cache, offline, asks, notes):
    """The model rungs in ladder order (studio, maker, composed, kicad): -> (got or None, module meta or None).
    got = (rank, stl, info, source, url, licence). Each rung is tried alone: one that raises (a timeout,
    garbage from a script, a missing file) is a note and the next rung is tried, never the whole board."""
    def studio():
        if not (card and card.get("cravado")):
            return None
        stl, url = cravado_stl(card["cravado"], cache, offline)
        if not stl:
            notes.append("cravado %s not reachable and not cached" % card["cravado"])
            return None
        scad = dict(mcad)
        scad.update((card.get("studio_cad") or {}))
        p, info = normalize(stl, "stl", scad, cache, "cravado-" + card["cravado"])
        if not p:
            notes.append("cravado model did not normalize: %s" % info.get("err"))
            return None
        # the page's link: the Mac's name, never 127.0.0.1 (the iPad opens it); the server GETs 127.0.0.1
        return ("studio", p, info, "cravado shelf: %s" % card["cravado"],
                "http://edsons-macbook-pro.local:8874/part.html?id=%s" % card["cravado"], "ours (cravado)"), None

    def maker():
        if not model.get("url"):
            return None
        f, fmt, n = maker_file(model, cache, offline)
        if not f:
            notes.append("maker model %s" % n)
            return None
        p, info = normalize(f, fmt, mcad, cache, cid)
        if not p:
            notes.append("maker model did not normalize: %s" % info.get("err"))
            return None
        if n:
            notes.append(n)
        return ("maker", p, info, model.get("source") or "maker", model["url"], _licence(model)), None

    def composed():
        if not model.get("spec"):
            return None
        meta, n = composed_file(cid, model, asks)
        if not meta:
            notes.append(n)
            return None
        ccad = dict(mcad)
        ccad.update(model_board_normal_direction="z+", origin=[0, 0, 0], pins=meta.get("pins") or {})
        p, info = normalize(meta["stl"], "stl", ccad, cache, cid + "-composed")
        if not p:
            notes.append("composed model did not normalize: %s" % info.get("err"))
            return None
        return ("composed", p, info, "composed from photos + measures (module3d): %s" % model["spec"],
                "/library/%s/composed/%s" % (cid, os.path.basename(meta["step"])),
                "ours; parts from KiCad packages3D (CC-BY-SA 4.0 + design exception), local only"), meta

    def kicad():
        if not model.get("kicad"):
            return None
        f, fmt, url = kicad_file(model, cache, offline)
        if not f:
            notes.append("kicad model not cached and out of reach")
            return None
        p, info = normalize(f, fmt, mcad, cache, cid)
        if not p:
            notes.append("kicad model did not normalize: %s" % info.get("err"))
            return None
        return ("kicad", p, info, "KiCad packages3D: " + model["kicad"], url,
                "CC-BY-SA 4.0 + design exception (KiCad libraries)"), None

    for rung in (studio, maker, composed, kicad):
        try:
            r = rung()
        except Exception as e:          # noqa: BLE001: one bad rung is a note, the ladder goes on
            notes.append("%s rung failed: %s: %s" % (rung.__name__, type(e).__name__, str(e)[:200]))
            continue
        if r:
            return r
    return None, None


def resolve(cj_path, proj_dir, offline=False, cards=None):
    """-> (temp circuit.json list, parts map, plan) for the board. plan = what was injected (the
    staleness key and the GLB check read it). One ladder at a time (normalize / compose share files)."""
    with _LADDER:
        return _resolve(cj_path, proj_dir, offline, cards)


def _resolve(cj_path, proj_dir, offline, cards):
    cj = json.load(open(cj_path))
    cards = cards if cards is not None else load_cards()
    bmap = load_map(cj_path)
    asks = load_asks()
    cache = os.path.join(proj_dir, "models3d")    # made only when a part has a card (a board none match: none, as live)
    parts, plan = {}, {}
    for comp in components(cj):
        name = comp["name"]
        if not name:
            continue
        cad = comp["cad"]
        entry = bmap.get(name) or {}
        if "card" in entry:
            cid, how = entry.get("card"), "parts3d.map.json"
        else:
            cid, how = match_card(cards, comp["src"])
        card = cards.get(cid) if cid else None
        if cid and not card:
            how, cid = "map names card %s, not in library/" % cid, None
        model = (card or {}).get("model") or {}
        mcad = dict(model.get("cad") or {})
        mcad.update({k: v for k, v in (entry.get("cad") or {}).items()})
        rec = {"rank": None, "card": cid, "cravado": (card or {}).get("cravado"), "source": None, "url": None,
               "licence": None, "checked": False, "why": "", "box": None, "asks": [],
               "matched": how, "fit": None}
        rec["asks"] = [a for a in asks if not a.get("sent") and _ask_is_mine(a, name, cid, cj_path)]
        notes = []
        got, module = None, None
        if card:
            os.makedirs(cache, exist_ok=True)
            got, module = _rungs(card, cid, model, mcad, cache, offline, asks, notes)
        if got:
            cad0 = json.loads(json.dumps(cad))
            try:
                _inject(comp, cad, entry, got, module, card, cid, model, rec, plan, notes)
            except Exception as e:      # noqa: BLE001: a placement that fails leaves the part as circuit.json had it
                cad.clear()
                cad.update(cad0)
                notes.append("placement failed: %s: %s" % (type(e).__name__, str(e)[:200]))
                plan.pop(name, None)
                rec.update(rank=None, fit=None)
                got = None
        if got:
            pass                        # injected: rank, source, fit set by _inject
        elif any(re.match(r"^model_.*_url$", k) for k in cad):
            u = cad.get("model_stl_url") or cad.get("model_obj_url") or cad.get("model_gltf_url") or \
                cad.get("model_glb_url") or cad.get("model_step_url")
            lc = bool(re.search(r"easyeda|modelcdn\.tscircuit", u or ""))
            rec.update(rank="lcsc" if lc else "maker", source="EasyEDA/LCSC model by C-number" if lc else "circuit.json model",
                       url=u, licence="EasyEDA terms (cached locally, never republished)" if lc else None,
                       why=("EasyEDA's model for %s, placed by tscircuit" % (_mpns(comp["src"])[1] or ["?"])[0]) if lc
                       else "the model named in circuit.json")
            plan[name] = {"rank": rec["rank"], "url": u}
        elif cad.get("footprinter_string"):
            rec.update(rank="tscircuit", source="tscircuit footprinter: %s" % cad["footprinter_string"],
                       why="parametric body from the footprint string")
            plan[name] = {"rank": "tscircuit"}
        else:
            rec.update(rank="box", why="no model on any rung%s: a box from %s" % (
                (" (" + "; ".join(notes) + ")") if notes else "",
                "the card's numbers" if (card or {}).get("box") else "the footprint, every size assumed"))
            plan[name] = {"rank": "box"}
        if rec["rank"] == "box" or (card or {}).get("box"):
            rec["box"] = box_for(card, comp, asks, cid, cj_path)
        if rec["rank"] == "box" and (card or entry):
            # where the box really sits: the pad centroid + the map's offset (footprint frame); the
            # view draws boxes at the component centre, which for a module is its pads, not its body.
            # A part with no card and no map entry gets neither: the view and /assembly3d then draw its
            # footprint box at the footprint's centre, exactly as live trilha (a wire cone's pads sit
            # 1.4 mm off its outline's centre, so the pad centroid would move the box)
            W, th, fit = place(comp, None, entry)
            rec["box_at"] = [round(W[0], 3), round(W[1], 3)]
            rec["box_rot"] = round(th % 360, 3)
            plan[name]["box_at"] = rec["box_at"]
        parts[name] = rec
    return cj, parts, plan


def _inject(comp, cad, entry, got, module, card, cid, model, rec, plan, notes):
    """A real model onto the existing pads: the cad_component of the TEMP copy gets model_stl_url + its place."""
    name = comp["name"]
    rank, stl, info, source, url, lic = got
    if "model_offset" in entry:          # the box's offset is not the model's (a module's body vs its pads)
        entry = dict(entry, offset=entry["model_offset"])
    W, th, fit = place(comp, info, entry)
    off = entry.get("offset") or [0, 0, 0]
    z0 = float((cad.get("position") or {}).get("z") or 0) + float(off[2] if len(off) > 2 else 0)
    for k in [k for k in cad if re.match(r"^model_.*_url$", k)] + ["footprinter_string", "show_as_bounding_box",
                                                                     "model_jscad", "size"]:
        cad.pop(k, None)
    cad.update(model_stl_url=stl, model_board_normal_direction="y+",
               model_origin_position={"x": 0, "y": 0, "z": 0},
               position={"x": round(W[0], 4), "y": round(W[1], 4), "z": round(z0, 4)},
               rotation={"x": 0, "y": 0, "z": round(th % 360, 4)})
    if model.get("color"):
        cad["color"] = model["color"]
    plan[name] = {"rank": rank, "stl": os.path.basename(stl), "at": [round(W[0], 4), round(W[1], 4), round(z0, 4)],
                  "rot": round(th % 360, 4), "top": info.get("top"), "bbox": info.get("bbox"),
                  "card": cid, "cravado": rec["cravado"] if rank == "studio" else None}
    ca = model.get("checked_against") or {}
    rec.update(rank=rank, source=source, url=url, licence=lic, checked=_checked(card, rank), fit=fit,
               why="%s model, aligned to the existing pads (%s)%s%s" % (
                   {"studio": "cravado studio", "maker": "maker's", "kicad": "KiCad", "composed": "composed"}[rank], fit["how"],
                   "; residual max %.2f mm" % fit["max_mm"] if fit.get("max_mm") is not None else "",
                   ("; " + "; ".join(notes)) if notes else ""))
    if ca.get("simplified"):
        rec["simplified"] = ca["simplified"]
    if ca.get("verdict"):
        rec["verdict"] = ca["verdict"]
    rec["bbox_mm"] = info.get("bbox")
    if module:
        rec["dims"] = module_dims(module, cid)
        rec["module"] = {"spec": "/library/%s/%s" % (cid, model["spec"]), "step": rec["url"],
                         "glb": "/library/%s/composed/%s" % (cid, os.path.basename(module["glb"]))
                         if str(module.get("glb", "")).endswith(".glb") else None,
                         "tag": module.get("tag"), "bbox": module.get("bbox"), "placed": module.get("placed"),
                         "asks": module.get("asks")}


def plan_key(cj_path, plan):
    files = [cj_path, map_path(cj_path), os.path.join(HERE, "parts3d.mjs"), os.path.join(HERE, "shapes3d.mjs")]
    files += [os.path.join(LIB, c, "card.json") for c in sorted({p.get("card") for p in plan.values() if p.get("card")})]
    st = [(f, os.stat(f).st_mtime) for f in files if os.path.exists(f)]
    return hashlib.sha1(json.dumps([st, plan], sort_keys=True).encode()).hexdigest()


def apply_report(parts, report):
    """Rank achieved, not intended: a model that did not load falls to box."""
    if report is None:
        return parts
    for name, rec in parts.items():
        r = report.get(name) or {}
        if rec["rank"] not in ("studio", "maker", "composed", "kicad", "lcsc", "tscircuit"):
            continue
        if not r.get("mesh"):
            rec["why"] = "%s model did not load (%s): drawn as a box" % (rec["rank"], rec.get("url") or "?")
            rec["rank"] = "box"
        elif rec["rank"] != "tscircuit" and not r.get("url"):
            # the model missed and parts3d.mjs stripped it: the mesh is the footprint body, not the model
            rec["why"] = "%s model did not load (%s): the footprint body instead" % (rec["rank"], rec.get("url") or "?")
            rec["rank"] = "tscircuit"
    return parts


# ------------------------------------------------------------------ the GLB, read back

def read_glb(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    off = 20 + n
    bin_ = b""
    if off + 8 <= len(b):
        ln = struct.unpack("<I", b[off:off + 4])[0]
        bin_ = b[off + 8:off + 8 + ln]
    return j, bin_


def _quat(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


def glb_parts(path):
    """{componentName: [(x,y,z) points in the PCB frame]} for every part node."""
    return {name: pts for name, (pts, _) in glb_meshes(path)[0].items()}


def check(cj_path, proj_dir, glb=None):
    """Each placed body against its pads, from the built GLB: centre error (body bbox centre vs
    where the plan put it), fiducial error (the top band's centre vs its predicted place), leads."""
    cj, parts, plan = resolve(cj_path, proj_dir, offline=True)
    glb = glb or os.path.join(os.path.dirname(cj_path), "parts.glb")
    got = glb_parts(glb)
    comps = {c["name"]: c for c in components(json.load(open(cj_path)))}
    rows = []
    for name, p in plan.items():
        c = comps.get(name)
        pts = got.get(name)
        row = {"part": name, "rank": parts[name]["rank"], "card": parts[name]["card"]}
        if c and c["pads"]:
            xs, ys = [q["x"] for q in c["pads"]], [q["y"] for q in c["pads"]]
            row["pads_bbox"] = [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]
        if pts:
            xs, ys, zs = [q[0] for q in pts], [q[1] for q in pts], [q[2] for q in pts]
            row["body_bbox"] = [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]
            row["body_z"] = [round(min(zs), 2), round(max(zs), 2)]
        if pts and p.get("bbox"):
            R = _R(p["rot"])
            lo, hi = p["bbox"]
            cs = [R((x, y)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]
            ex = (p["at"][0] + (min(q[0] for q in cs) + max(q[0] for q in cs)) / 2,
                  p["at"][1] + (min(q[1] for q in cs) + max(q[1] for q in cs)) / 2)
            bc = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
            row["centre_err_mm"] = round(math.hypot(bc[0] - ex[0], bc[1] - ex[1]), 3)
            if p.get("top"):
                zt = max(zs)
                band = [q for q in pts if q[2] > zt - 0.5]
                fc = (sum(q[0] for q in band) / len(band), sum(q[1] for q in band) / len(band))
                tp = R(p["top"])
                row["fiducial_err_mm"] = round(math.hypot(fc[0] - (p["at"][0] + tp[0]), fc[1] - (p["at"][1] + tp[1])), 3)
                row["fiducial_local"] = p["top"]
        f = parts[name].get("fit") or {}
        if f.get("pins"):
            row["leads"] = {"n": f["pins"], "rms_mm": f["rms_mm"], "max_mm": f["max_mm"]}
        row["in_glb"] = bool(pts)
        rows.append(row)
    return rows


# ------------------------------------------------------------------ the board as placed: /assembly3d

THICK, CU = 1.6, 0.035          # as view3d.js


def glb_meshes(path):
    """{name: (points, tris)} for every part node, points in the PCB frame; + the converter
    board's top (view3d's topZ)."""
    j, bin_ = read_glb(path)

    def acc(i):
        a = j["accessors"][i]
        bv = j["bufferViews"][a["bufferView"]]
        o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        n = {"SCALAR": 1, "VEC3": 3, "VEC2": 2, "VEC4": 4}[a["type"]]
        fmt = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[a["componentType"]]
        size = struct.calcsize("<" + fmt)
        stride = bv.get("byteStride") or size * n
        return [struct.unpack_from("<%d%s" % (n, fmt), bin_, o + k * stride) for k in range(a["count"])]

    out, top = {}, 0.7
    for nd in j.get("nodes", []):
        if "mesh" not in nd:
            continue
        ts = ((nd.get("extras") or {}).get("tscircuit")) or {}
        t = nd.get("translation") or [0, 0, 0]
        q = nd.get("rotation")
        s = nd.get("scale") or [1, 1, 1]
        pts, tris = [], []
        for prim in j["meshes"][nd["mesh"]]["primitives"]:
            base = len(pts)
            for v in acc(prim["attributes"]["POSITION"]):
                v = (v[0] * s[0], v[1] * s[1], v[2] * s[2])
                if q:
                    v = _quat(q, v)
                pts.append((-(v[0] + t[0]), v[2] + t[2], v[1] + t[1]))
            idx = [i[0] for i in acc(prim["indices"])] if "indices" in prim else list(range(len(pts) - base))
            for k in range(0, len(idx) - 2, 3):
                # glTF -> PCB is a proper rotation (view3d's matrix), the winding stays
                tris.append((base + idx[k], base + idx[k + 1], base + idx[k + 2]))
        name = ts.get("componentName")
        if name:
            out[name] = (pts, tris)
        else:
            zs = [p[2] for p in pts]
            if zs and 0 < max(zs) < 5:
                top = max(zs)
    return out, top


def _box_tris(w, h, z):
    xs, ys = (-w / 2, w / 2), (-h / 2, h / 2)
    P = [(x, y, zz) for zz in (0, z) for y in ys for x in xs]       # 0..3 bottom, 4..7 top
    F = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4),
         (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
    return P, F


def assembly(b, fmt="json"):
    """The board as drawn + every body as placed (the drawing's moves, each part on its face, as
    view3d.js shows it). Frame: mm, Z up, board bottom face at z 0, the copper face up at z 1.6;
    bare-face parts hang below z 0 (mirrored through the board, as the view draws them).
    -> (bytes, ctype, filename) for fmt stl|glb, or a dict for json."""
    cj_path, proj = b.cj_path, b.proj_dir
    p_glb = os.path.join(os.path.dirname(cj_path), "parts.glb")
    _, parts, plan = resolve(cj_path, proj, offline=True)
    pay = b.payload()
    moves = (b.drawing().get("moves") or {})
    comps = {c["name"]: c for c in pay.get("comps", [])}
    meshes, top = glb_meshes(p_glb) if os.path.exists(p_glb) else ({}, 0.7)
    items = []          # (name, pts, tris, kind)
    man = []
    for name, rec in parts.items():
        c = comps.get(name) or {}
        bare = c.get("face") == "bare"
        m = moves.get(name) or [0, 0, 0]
        cx, cy = c.get("bx", c.get("x", 0)), c.get("by", c.get("y", 0))
        R = _R(m[2] if len(m) > 2 else 0)

        def xf(p):
            x, y = p[0] - cx, p[1] - cy
            x, y = R((x, y))
            return (x + cx + m[0], y + cy + m[1], p[2])
        if rec["rank"] != "box" and name in meshes:
            pts, tris = meshes[name]
            pts = [(p[0], p[1], (-THICK - (p[2] - top)) if bare else (p[2] - top + CU)) for p in pts]
            if bare:
                tris = [(a, c2, b2) for a, b2, c2 in tris]          # the mirror flips the winding
            how = "parts.glb body"
        else:
            bx = rec.get("box") or box_for(None, {"pcb": {"width": c.get("w", 1), "height": c.get("h", 1)}, "pads": []}, [], None)
            w, h, z = bx["w"]["v"], bx["h"]["v"], bx["z"]["v"]
            at = rec.get("box_at") or [c.get("x", 0), c.get("y", 0)]
            rot = rec.get("box_rot")
            if rot is None:
                rot = 0 if (w >= h) == (c.get("w", w) >= c.get("h", h)) else 90
            P, tris = _box_tris(w, h, z)
            Rb = _R(rot)
            pts = []
            for p in P:
                q = Rb(p[:2])
                zz = (-THICK - p[2]) if bare else (p[2] + CU)
                pts.append((q[0] + at[0], q[1] + at[1], zz))
            if bare:
                tris = [(a, c2, b2) for a, b2, c2 in tris]
            how = "box"
        pts = [xf(p) for p in pts]
        pts = [(p[0], p[1], p[2] + THICK) for p in pts]               # board bottom at z 0
        xs, ys, zs = [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts]
        man.append({"name": name, "rank": rec["rank"], "card": rec["card"], "cravado": rec.get("cravado"),
                    "face": "bare" if bare else "copper", "body": how, "move": m,
                    "at": [round(v, 3) for v in xf(((plan.get(name) or {}).get("at") or rec.get("box_at") or [cx, cy])[:2] + [0])[:2]]
                          + [0.0 if bare else round(THICK + CU, 3)],
                    "rot": round((((plan.get(name) or {}).get("rot", rec.get("box_rot")) or 0) + (m[2] if len(m) > 2 else 0)) % 360, 3),
                    "bbox": [[round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
                             [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]] if pts else None})
        items.append((name, pts, tris, how))
    outline = pay.get("outline") or []
    holes = list(pay.get("holes") or [])
    holes += _plated(cj_path)
    xs, ys = [p[0] for p in outline] or [0], [p[1] for p in outline] or [0]
    studio = []
    for e in man:
        if e["rank"] == "studio" and e["cravado"]:
            studio.append({"name": e["name"], "kind": "studio", "studio": e["cravado"],
                           "places": [{"at": e["at"], "rot": [0, 0, e["rot"]], "face": e["face"]}]})
    manifest = {
        "board": {"project": b.base_name, "circuit": cj_path, "thick_mm": THICK,
                  "size_mm": [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3)],
                  "bbox_mm": [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)],
                  "holes": len(holes)},
        "frame": "mm, Z up, board bottom face at z 0, copper face up (z 1.6); bare-face parts hang below z 0, mirrored through the board as trilha's 3D view draws them; x, y = the board's own design coordinates",
        "files": {"stl": "/assembly3d?fmt=stl", "glb": "/assembly3d?fmt=glb"},
        "cravado": {"drawn": {"name": "%s board + bodies (trilha)" % b.base_name, "kind": "drawn", "file": "<save /assembly3d?fmt=stl here>"},
                    "studio": studio,
                    "note": "cravado assembly.json items: the STL is one 'drawn' item already in the board's coordinates; studio parts can be placed from the shelf instead with 'places' (cravado's canonical model.stl)"},
        "parts": man,
    }
    if fmt == "json":
        return manifest
    node = find_node()
    if not node:
        raise RuntimeError("no node on this Mac: /assembly3d?fmt=stl|glb needs it (the .json does not)")
    fd, jp = tempfile.mkstemp(suffix=".json", prefix="board3d-")
    os.write(fd, json.dumps({"outline": outline, "holes": holes, "thick": THICK}).encode())
    os.close(fd)
    try:
        r = subprocess.run([node, os.path.join(HERE, "board3d.mjs"), jp], cwd=HERE, capture_output=True, text=True, timeout=120)
    finally:
        os.unlink(jp)
    if r.returncode != 0:
        raise RuntimeError("board3d: " + (r.stderr or r.stdout)[-300:])
    btris = json.loads(r.stdout)["tris"]
    bpts = [p for t in btris for p in t]
    items.insert(0, ("board", bpts, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(btris))], "board"))
    if fmt == "stl":
        n = sum(len(t) for _, _, t, _ in items)
        out = bytearray(b"trilha-3d assembly (mm, Z up, board bottom z 0)".ljust(80, b" "))
        out += struct.pack("<I", n)
        for _, pts, tris, _ in items:
            for a, b2, c2 in tris:
                A, B, C = pts[a], pts[b2], pts[c2]
                u = (B[0] - A[0], B[1] - A[1], B[2] - A[2])
                v = (C[0] - A[0], C[1] - A[1], C[2] - A[2])
                nr = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                ln = math.sqrt(sum(x * x for x in nr)) or 1
                out += struct.pack("<12fH", nr[0] / ln, nr[1] / ln, nr[2] / ln, *A, *B, *C, 0)
        return bytes(out), "model/stl", "%s-assembly.stl" % b.base_name
    return _write_glb(items), "model/gltf-binary", "%s-assembly.glb" % b.base_name


def _plated(cj_path):
    try:
        cj = json.load(open(cj_path))
    except (OSError, ValueError):
        return []
    return [{"x": e["x"], "y": e["y"], "d": e["hole_diameter"]} for e in cj
            if e.get("type") == "pcb_plated_hole" and e.get("hole_diameter")]


def _write_glb(items):
    """One node per item, Z-up mm turned into glTF's Y-up (x, z, -y): a proper rotation."""
    COL = {"board": [0.12, 0.35, 0.18, 1], "box": [0.45, 0.45, 0.45, 1], "parts.glb body": [0.3, 0.3, 0.32, 1]}
    blob = bytearray()
    acc, views, meshes, nodes, mats = [], [], [], [], []
    for kind, col in COL.items():
        mats.append({"name": kind, "pbrMetallicRoughness": {"baseColorFactor": col, "metallicFactor": 0.1, "roughnessFactor": 0.8}})
    mi = {k: i for i, k in enumerate(COL)}
    for name, pts, tris, kind in items:
        if not tris:
            continue
        P = [(p[0], p[2], -p[1]) for p in pts]
        pos = struct.pack("<%df" % (3 * len(P)), *[c for p in P for c in p])
        ind = struct.pack("<%dI" % (3 * len(tris)), *[i for t in tris for i in t])
        for data, target in ((pos, 34962), (ind, 34963)):
            while len(blob) % 4:
                blob.append(0)
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target})
            blob += data
        lo = [min(p[k] for p in P) for k in range(3)]
        hi = [max(p[k] for p in P) for k in range(3)]
        acc.append({"bufferView": len(views) - 2, "componentType": 5126, "count": len(P), "type": "VEC3", "min": lo, "max": hi})
        acc.append({"bufferView": len(views) - 1, "componentType": 5125, "count": 3 * len(tris), "type": "SCALAR"})
        meshes.append({"name": name, "primitives": [{"attributes": {"POSITION": len(acc) - 2}, "indices": len(acc) - 1, "material": mi.get(kind, 2)}]})
        nodes.append({"name": name, "mesh": len(meshes) - 1})
    while len(blob) % 4:
        blob.append(0)
    j = {"asset": {"version": "2.0", "generator": "trilha-3d shapes3d.py"}, "scene": 0,
         "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": mats,
         "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(j).encode()
    while len(js) % 4:
        js += b" "
    total = 12 + 8 + len(js) + 8 + len(blob)
    return struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(js), 0x4E4F534A) + js + \
        struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)


# ------------------------------------------------------------------ asks, verdicts, cravado

def add_ask(d, board_path):
    if not isinstance(d, dict):
        raise ValueError("a JSON object: {part, card, dim, value, unit}")
    dim = str(d.get("dim") or "").strip()
    try:
        val = float(d.get("value"))
    except (TypeError, ValueError):
        raise ValueError("value must be a number")
    # a box size is > 0; a module3d dim may be 0 or negative (a USB-C flush with the edge, or set back)
    lo_ok = val > 0 if dim in ("w", "h", "z") else val >= -50
    if not dim or not lo_ok or val > 2000:
        raise ValueError("need a dim and a value in (0, 2000] mm (module dims: [-50, 2000])")
    if (d.get("unit") or "mm") != "mm":
        raise ValueError("unit must be mm")
    with _WRITE:
        return _add_ask(d, dim, val, board_path)


def _add_ask(d, dim, val, board_path):
    asks = load_asks()
    n = 1 + max([int(a["id"][1:]) for a in asks if str(a.get("id", "")).startswith("A") and a["id"][1:].isdigit()] or [0])
    a = {"id": "A%d" % n, "part": d.get("part"), "card": d.get("card"), "dim": dim, "value": round(val, 3),
         "unit": "mm", "who": d.get("who") or "Edson (trilha page)", "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
         "board": board_path, "sent": False}
    if str(d.get("note") or "").strip():          # the measure sheet's note (where it was read, how sure)
        a["note"] = str(d["note"]).strip()[:500]
    asks.append(a)
    _atomic_write(ASKS, json.dumps(asks, indent=1, ensure_ascii=False) + "\n")
    return a


def cravado_plan(ids):
    """What /send-to-cravado sends for these asks: one POST /api/measure per ask when the card has a
    cravado part (the card's cravado_dims maps w/h/z to cravado's dim ids), else one /api/newpart
    + /api/solve per card with every number in its notes."""
    asks = {a["id"]: a for a in load_asks()}
    cards = load_cards()
    reqs, skipped, newparts = [], [], {}
    for i in ids:
        a = asks.get(i)
        if not a:
            skipped.append({"id": i, "why": "no such ask"})
            continue
        if a.get("sent"):
            skipped.append({"id": i, "why": "already sent"})
            continue
        card = cards.get(a.get("card")) or {}
        cid = card.get("cravado")
        if cid:
            dim = (card.get("cravado_dims") or {}).get(a["dim"], a["dim"])
            reqs.append({"ask": i, "method": "POST", "url": CRAVADO + "/api/measure",
                         "body": {"part": cid, "dim": dim, "value": a["value"], "status": "measured",
                                  "note": "trilha-3d ask %s: %s %s = %s mm (%s, %s, board %s)" % (
                                      i, a.get("part"), a["dim"], a["value"], a.get("who"), a.get("at"), a.get("board"))}})
        else:
            key = a.get("card") or _safe(str(a.get("part") or "part")).lower()
            newparts.setdefault(key, {"card": card, "asks": []})["asks"].append(a)
    for key, np in newparts.items():
        card, al = np["card"], np["asks"]
        lines = ["From trilha-3d (the board's 3D view), %s." % time.strftime("%Y-%m-%d"),
                 "Card: studio/trilha/library/%s/card.json" % key if card else "No card yet."]
        for k, v in ((card.get("box") or {}).items()):
            if isinstance(v, dict):
                lines.append("box %s = %s mm (%s%s)" % (k, v.get("v"), v.get("src"), (", " + v["ref"]) if v.get("ref") else ""))
        for a in al:
            lines.append("MEASURED %s (%s) = %s mm, %s, %s, ask %s" % (a["dim"], {"w": "footprint x", "h": "footprint y", "z": "height"}.get(a["dim"], a["dim"]),
                                                                      a["value"], a.get("who"), a.get("at"), a["id"]))
        for u in [l.get("url") for l in card.get("links", [])][:4]:
            lines.append("link: %s" % u)
        reqs.append({"ask": [a["id"] for a in al], "method": "POST", "url": CRAVADO + "/api/newpart",
                     "body": {"id": key, "name": card.get("name") or key, "notes": "\n".join(lines)}})
        reqs.append({"ask": [a["id"] for a in al], "method": "POST", "url": CRAVADO + "/api/solve", "body": {"part": key}})
    return reqs, skipped


def cravado_send(ids):
    reqs, skipped = cravado_plan(ids)
    results = []
    for r in reqs:
        try:
            req = urllib.request.Request(r["url"], data=json.dumps(r["body"]).encode(), method="POST",
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                results.append({"url": r["url"], "status": resp.status, "answer": resp.read(2000).decode("utf8", "replace")})
        except (urllib.error.URLError, OSError) as e:
            results.append({"url": r["url"], "error": str(e)})
    ok_ids = set()
    for r, res in zip(reqs, results):
        if res.get("status") == 200:
            for i in ([r["ask"]] if isinstance(r["ask"], str) else r["ask"]):
                ok_ids.add(i)
    with _WRITE:
        asks = load_asks()
        for a in asks:
            if a.get("id") in ok_ids:
                a.update(sent=True, sent_at=time.strftime("%Y-%m-%dT%H:%M:%S"), state="sent")
        _atomic_write(ASKS, json.dumps(asks, indent=1, ensure_ascii=False) + "\n")
    return reqs, results, skipped, sorted(ok_ids)


def check_model(card_id, verdict, note):
    if verdict not in ("right", "wrong"):
        raise ValueError("verdict must be right or wrong")
    card_id = str(card_id or "")
    if not re.fullmatch(r"[A-Za-z0-9][\w.-]*", card_id) or ".." in card_id:
        raise ValueError("no such card")
    p = os.path.join(LIB, card_id, "card.json")
    if not os.path.isfile(p) or os.path.realpath(p) != os.path.join(os.path.realpath(LIB), card_id, "card.json"):
        raise ValueError("no such card")
    ent = {"verdict": verdict, "note": str(note or "")[:500], "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "by": "Edson (trilha page)"}
    with _WRITE:
        c = json.load(open(p))
        ca = c.setdefault("model", {}).setdefault("checked_against", {})
        ca.setdefault("history", []).append(ent)
        ca["edson"] = ent
        _atomic_write(p, json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    return ca


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "check":
        cjp = os.path.abspath(sys.argv[2])
        d = os.path.dirname(cjp)
        proj = d
        while os.path.basename(proj).lower() in ("index", "dist", "build", "out", "output"):
            proj = os.path.dirname(proj)
        for r in check(cjp, proj):
            print(json.dumps(r))
    else:
        print(__doc__)
