#!/usr/bin/env python3
"""biscoito: look at, rate and choose photos of Edson's works.

Stdlib only. Serves index.html, thumbnails, large previews, originals (read-only)
and a JSON API. Started by serve.sh -> http://127.0.0.1:8801

Never writes, moves or renames a source photo. Writes only inside this folder:
state.json, state.prev.json, exports/, .cache/.
"""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pathlib as _p; sys.path.insert(0, str(_p.Path(__file__).resolve().parents[1] / "oraculo")); from both import BothServer  # http + https on one port (2026-10-27)
from urllib.parse import parse_qs, unquote, urlparse

# ---------------------------------------------------------------------------
# CONFIG: add more source roots here (relative to BASE, glob patterns allowed,
# e.g. "artworks/*/PR/photos"). Each first-level folder inside a root is one
# collection, named YYYY-MM-DD_<work-or-event>_by-<firstname-lastname>.
# ---------------------------------------------------------------------------
SOURCE_ROOTS = [
    "artworks/orbital-witnesses/PR/photos",
    "artworks/orbital-temple/PR/photos",
    "exhibitions/birth-of-a-temple/PR/photos",
    "av/2026-10-01_birth-of-a-temple/PR/photos",
    "artworks/inumeraveis/PR/photos",
]

PORT = int(os.environ.get("PP_PORT", "8801"))  # PP_PORT / PP_DIR: test instance only
HOST = os.environ.get("PP_HOST", "0.0.0.0")   # 0.0.0.0: the iPad hub reaches it on the studio Wi-Fi (2026-10-21)

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".tif", ".tiff"}
# Folder names skipped anywhere (resized duplicates, video folders).
SKIP_DIR_NAMES = {"jpg_baixa", "img 800", "img 1280", "img800", "img1280",
                  "videos", "video edits", "thumbs", "thumbnails", "baixa", "low"}
SKIP_DIR_SUFFIXES = ("_instagram",)
# Credit overrides (slug after "by-" -> printed credit).
CREDIT_OVERRIDES = {
    "uarx": "UARX",
    "estudio-em-obra": "Estúdio Em Obra",
    "unknown": "Unknown",
}

TOOL = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(TOOL, "..", ".."))
CACHE = os.path.join(TOOL, ".cache")
THUMB_DIR = os.path.join(CACHE, "thumb")
LARGE_DIR = os.path.join(CACHE, "large")
META_PATH = os.path.join(CACHE, "meta.json")
PROGRESS_PATH = os.path.join(CACHE, "progress.json")
STATE_DIR = os.environ.get("PP_DIR", TOOL)
STATE_PATH = os.path.join(STATE_DIR, "state.json")
STATE_PREV = os.path.join(STATE_DIR, "state.prev.json")
EXPORT_DIR = os.path.join(STATE_DIR, "exports")
INDEX_HTML = os.path.join(TOOL, "index.html")

THUMB_PX = 480
LARGE_PX = 1600

FOLDER_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_(.+?)_by-(.+)$")


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def atomic_write_json(path, data):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=d)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def ensure_cache_dirs():
    """Create .cache and exclude it from Dropbox sync BEFORE anything goes in."""
    if not os.path.isdir(CACHE):
        os.makedirs(CACHE, exist_ok=True)
    try:
        subprocess.run(["xattr", "-w", "com.apple.fileprovider.ignore#P", "1", CACHE],
                       check=False, capture_output=True)
    except OSError:
        pass
    os.makedirs(THUMB_DIR, exist_ok=True)
    os.makedirs(LARGE_DIR, exist_ok=True)


# Words that need their own spelling in titles.
WORD_OVERRIDES = {"inumeraveis": "Inumeráveis", "ossie": "OSSIE", "uarx": "UARX"}
# Folder work-slug -> event, when the automatic rule is not enough.
EVENT_OVERRIDES = {
    "witnesses-selected": "Orbital Witnesses",
    "witnesses-raw": "Orbital Witnesses",
}
# Suffixes that mark a sub-set of the same event, removed to find the event.
EVENT_STRIP_SUFFIXES = ("-two-picks", "-picks", "-selected", "-tests", "-raw", "-edits")


def title_slug(s):
    words = s.replace("_", " ").replace("-", " ").split()
    small = {"a", "of", "at", "the", "and", "in", "on"}
    out = []
    for i, w in enumerate(words):
        if w.lower() in WORD_OVERRIDES:
            out.append(WORD_OVERRIDES[w.lower()])
        else:
            out.append(w if (i and w.lower() in small) else w[:1].upper() + w[1:])
    return " ".join(out)


# Works (artworks) a photo can show. A photo can show several. Users add more in the UI.
KNOWN_WORKS = ["Orbital Witnesses", "Orbital Temple", "Birth of a Temple",
               "Memorial Inumeráveis", "O.K.", "Space is our environment"]


def works_default(work_slug, event):
    """Default works for every photo of a collection (editable per photo)."""
    w = work_slug.lower()
    if "inumeraveis" in w:
        return ["Memorial Inumeráveis"]
    if "orbital-temple" in w or "ossie" in w:
        return ["Orbital Temple"]
    if "witnesses" in w or "open-studio" in w:
        return ["Orbital Witnesses"]
    if "birth-of-a-temple" in w:
        return ["Birth of a Temple"]
    return [event]


# Seed (2026-10-10, judged by eye on contact sheets): Korolkovas frames of Birth of a
# Temple where the Witnesses are clearly visible / where the launch broadcast is the subject.
KOROLKOVAS_OW = """0036 0042 0044 9298 9299 9309 9311 9337 9349 9454 9455 9457 9459 9500 9509
9513 9517 9550 9553 9555 9556 9557 9561 9592 9649 9651 9659 9688 9723 9756 9758 9760 9819
9830 9895 9904 9906 9918 9963""".split()
KOROLKOVAS_OT = "9557 9561 9649 9651 9659 9768".split()


def event_of(work_slug):
    """'orbital-temple-at-what-we-cannot-forget' -> 'What We Cannot Forget';
    'orbital-temple-two-picks' -> 'Orbital Temple'. Editable later in the UI."""
    w = work_slug.lower()
    if w in EVENT_OVERRIDES:
        return EVENT_OVERRIDES[w]
    if "-at-" in w:
        return title_slug(w.split("-at-", 1)[1])
    for suf in EVENT_STRIP_SUFFIXES:
        if w.endswith(suf):
            w = w[: -len(suf)]
            break
    return title_slug(w)


def parse_collection(name):
    m = FOLDER_RE.match(name)
    if not m:
        return {"date": "", "work": title_slug(name), "photographer": "",
                "event": title_slug(name), "works": [title_slug(name)]}
    date, work, by = m.groups()
    credit = CREDIT_OVERRIDES.get(by.lower()) or " ".join(
        p[:1].upper() + p[1:] for p in by.split("-"))
    ev = event_of(work)
    return {"date": date, "work": title_slug(work), "photographer": credit,
            "event": ev, "works": works_default(work, ev)}


def photo_id(relpath):
    return hashlib.sha1(relpath.encode("utf-8")).hexdigest()[:12]


def cache_key(relpath, mtime):
    return hashlib.sha1(f"{relpath}|{int(mtime)}".encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------------
# scan
# ---------------------------------------------------------------------------
def expand_roots():
    roots = []
    for pat in SOURCE_ROOTS:
        hits = sorted(glob.glob(os.path.join(BASE, pat)))
        for h in hits:
            if os.path.isdir(h):
                rel = os.path.relpath(h, BASE)
                if rel not in roots:
                    roots.append(rel)
    return roots


def scan():
    """Return list of photo dicts. Uses only os.stat (safe on cloud placeholders)."""
    photos = []
    for root_rel in expand_roots():
        root_abs = os.path.join(BASE, root_rel)
        source_label = title_slug(root_rel.split("/")[1]) if "/" in root_rel else root_rel
        for coll in sorted(os.listdir(root_abs)):
            coll_abs = os.path.join(root_abs, coll)
            if coll.startswith(".") or not os.path.isdir(coll_abs):
                continue
            if coll.lower() in SKIP_DIR_NAMES or coll.lower().endswith(SKIP_DIR_SUFFIXES):
                continue
            info = parse_collection(coll)
            seen = set()  # (basename lower, size) dedupe inside a collection
            for dirpath, dirnames, filenames in os.walk(coll_abs):
                # prune skipped dirs; "tiff" skipped when a sibling "jpg" exists
                lower = {d.lower() for d in dirnames}
                keep = []
                for d in sorted(dirnames):
                    dl = d.lower()
                    if d.startswith("."):
                        continue
                    if dl in SKIP_DIR_NAMES or dl.endswith(SKIP_DIR_SUFFIXES):
                        continue
                    if dl in ("tiff", "tif") and ("jpg" in lower or "jpeg" in lower):
                        continue
                    keep.append(d)
                dirnames[:] = keep
                for fn in sorted(filenames):
                    ext = os.path.splitext(fn)[1].lower()
                    if fn.startswith(".") or ext not in IMAGE_EXT:
                        continue
                    ab = os.path.join(dirpath, fn)
                    try:
                        st = os.stat(ab)
                    except OSError:
                        continue
                    k = (fn.lower(), st.st_size)
                    if k in seen:
                        continue
                    seen.add(k)
                    rel = os.path.relpath(ab, BASE)
                    sub = os.path.relpath(dirpath, coll_abs)
                    photos.append({
                        "id": photo_id(rel),
                        "path": rel,
                        "name": fn,
                        "ext": ext,
                        "source": root_rel,
                        "source_label": source_label,
                        "collection": coll,
                        "subfolder": "" if sub == "." else sub,
                        "work": info["work"],
                        "event": info["event"],
                        "works": info["works"],
                        "date": info["date"],
                        "photographer": info["photographer"],
                        "size": st.st_size,
                        "mtime": int(st.st_mtime),
                        "key": cache_key(rel, st.st_mtime),
                    })
    return photos


# ---------------------------------------------------------------------------
# thumbnails (shared with build_cache.py)
# ---------------------------------------------------------------------------
def exif_orientation(path):
    """Read EXIF orientation from a JPEG header (first 256 KB). 1 if unknown."""
    try:
        with open(path, "rb") as f:
            data = f.read(262144)
    except OSError:
        return 1
    if data[:2] != b"\xff\xd8":
        return 1
    i = 2
    while i + 4 < len(data):
        if data[i] != 0xFF:
            return 1
        marker = data[i + 1]
        seglen = int.from_bytes(data[i + 2:i + 4], "big")
        if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
            t = i + 10
            le = data[t:t + 2] == b"II"
            bo = "little" if le else "big"
            ifd = t + int.from_bytes(data[t + 4:t + 8], bo)
            n = int.from_bytes(data[ifd:ifd + 2], bo)
            for e in range(n):
                p = ifd + 2 + e * 12
                tag = int.from_bytes(data[p:p + 2], bo)
                if tag == 0x0112:
                    v = int.from_bytes(data[p + 8:p + 10], bo)
                    return v if 1 <= v <= 8 else 1
            return 1
        if marker in (0xDA, 0xD9):
            return 1
        i += 2 + seglen
    return 1


def sips_dims(path):
    try:
        out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path],
                             capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None, None
    w = re.search(r"pixelWidth:\s*(\d+)", out)
    h = re.search(r"pixelHeight:\s*(\d+)", out)
    return (int(w.group(1)) if w else None, int(h.group(1)) if h else None)


def materialize(path):
    """Read the whole file once so Dropbox downloads a cloud-only placeholder."""
    try:
        with open(path, "rb") as f:
            while f.read(1 << 20):
                pass
        return True
    except OSError:
        return False


def build_one(photo, retry=True):
    """Make large (1600) then thumb (480, from the large). Returns meta dict or None.
    A cloud-only file can fail while Dropbox fetches it: read it fully, retry once."""
    m = _build_one(photo)
    if m is None and retry and materialize(os.path.join(BASE, photo["path"])):
        m = _build_one(photo)
    return m


def _build_one(photo):
    src = os.path.join(BASE, photo["path"])
    key = photo["key"]
    large = os.path.join(LARGE_DIR, key + ".jpg")
    thumb = os.path.join(THUMB_DIR, key + ".jpg")
    try:
        if not os.path.exists(large):
            tmp = large + ".tmp.jpg"
            r = subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82",
                                "-Z", str(LARGE_PX), src, "--out", tmp],
                               capture_output=True, timeout=300)
            if r.returncode != 0 or not os.path.exists(tmp):
                return None
            os.replace(tmp, large)
        if not os.path.exists(thumb):
            tmp = thumb + ".tmp.jpg"
            r = subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "78",
                                "-Z", str(THUMB_PX), large, "--out", tmp],
                               capture_output=True, timeout=120)
            if r.returncode != 0 or not os.path.exists(tmp):
                return None
            os.replace(tmp, thumb)
    except (OSError, subprocess.TimeoutExpired):
        return None
    w, h = sips_dims(src)
    orient = exif_orientation(src) if photo["ext"] in (".jpg", ".jpeg") else 1
    if w and h and orient in (5, 6, 7, 8):
        w, h = h, w
    return {"key": key, "w": w, "h": h, "exif_orientation": orient}


def orientation_of(w, h):
    if not w or not h:
        return None
    r = w / h
    if r > 1.05:
        return "landscape"
    if r < 0.95:
        return "portrait"
    return "square"


# ---------------------------------------------------------------------------
# state + seeding
# ---------------------------------------------------------------------------
SEED_MOMENTS = [
    ("press-kit-bac-oct-2026", "Press kit (BAC, Oct 2026)",
     "Images in PressKit_Edson-Pavoni_2026-10.html (BAC submission).", None),
    ("bac-brooklyn-arts-fund", "BAC Brooklyn Arts Fund work samples",
     "Application A: The Witnesses: Sky Nights in Brooklyn. Up to 10 samples (PICKS.md).", 10),
    ("bac-creative-equations", "BAC Creative Equations work samples",
     "Application B: Birth of a Temple: Names Without a Door. Up to 10 samples (PICKS.md).", 10),
    ("orbitaltemple-art", "orbitaltemple.art", "Photos for the Orbital Temple website.", None),
    ("edsonpavoni-art-orbital-witnesses", "edsonpavoni.art: Orbital Witnesses",
     "Orbital Witnesses page on edsonpavoni.art.", None),
    ("edsonpavoni-art-birth-of-a-temple", "edsonpavoni.art: Birth of a Temple",
     "Birth of a Temple page on edsonpavoni.art.", None),
    ("instagram", "Instagram", "Candidates for posts.", None),
    ("cover-hero", "Cover / hero", "One strong image for covers and hero banners.", None),
]

PICKS_MD = "proposals/grants/in-progress/brooklyn-arts-fund-2027/submission/work-samples/PICKS.md"
PRESS_HTML = ("proposals/grants/in-progress/brooklyn-arts-fund-2027/submission/press-kit/"
              "PressKit_Edson-Pavoni_2026-10.html")


def seed_from_sources(photos):
    """Return ({moment_id: [photo ids]}, [unmatched strings])."""
    by_path = {p["path"]: p["id"] for p in photos}
    unmatched = []
    result = {}

    # PICKS.md --------------------------------------------------------------
    try:
        text = open(os.path.join(BASE, PICKS_MD), encoding="utf-8").read()
    except OSError:
        text = ""
    ak = re.search(r"AK = `([^`]+)`", text)
    ak_prefix = ak.group(1) if ak else ""
    section = None
    for line in text.splitlines():
        if line.startswith("## A"):
            section = "bac-brooklyn-arts-fund"
        elif line.startswith("## B"):
            section = "bac-creative-equations"
        elif line.startswith("## "):
            section = None
        elif section:
            m = re.match(r"\s*(\d+)\.\s+`([^`]+)`", line)
            if not m:
                continue
            ref = m.group(2)
            path = ref
            am = re.match(r"AK(\d{4})\.jpg$", ref)
            if am:
                path = ak_prefix + am.group(1) + ".jpg"
            pid = by_path.get(path)
            if pid:
                result.setdefault(section, []).append(pid)
            else:
                unmatched.append(f"{section} #{m.group(1)}: {ref}")

    # Press kit ---------------------------------------------------------------
    try:
        html = open(os.path.join(BASE, PRESS_HTML), encoding="utf-8").read()
    except OSError:
        html = ""
    srcs = re.findall(r'<img[^>]*\bsrc="([^"]+)"', html)

    def find(pred, prefer=()):
        cands = [p for p in photos if pred(p)]
        for pref in prefer:
            sub = [p for p in cands if pref(p)]
            if sub:
                return sub[0]["id"]
        return cands[0]["id"] if cands else None

    press = []
    for s in srcs:
        b = os.path.basename(s)
        pid = None
        m = re.match(r"(?:cover_|bot-)(\d{4})_", b)
        if m and not pid:
            n = m.group(1)
            pid = find(lambda p: "korolkovas" in p["collection"]
                       and not p["collection"].endswith("_instagram")
                       and re.search(r"_" + n + r"\.jpe?g$", p["name"], re.I))
        m = re.match(r"ow-(\d+)[-_]mecozzi", b)
        if m and not pid:
            n = m.group(1)
            pid = find(lambda p: "chiara-mecozzi" in p["collection"]
                       and p["name"].lower() == f"edsonorbitalwitnesses-{n}.jpg")
        m = re.match(r"ot-(\d{4})_marques", b)
        if m and not pid:
            n = m.group(1)
            pid = find(lambda p: "clara-marques" in p["collection"]
                       and p["name"].upper().startswith("_MG_" + n),
                       prefer=(lambda p: "_edit" in p["name"].lower(),
                               lambda p: "selected" in p["collection"],
                               lambda p: "two-picks" in p["collection"]))
        m = re.match(r"inu-(\d{3})_em-obra", b)
        if m and not pid:
            n = m.group(1)
            pid = find(lambda p: "inumeraveis" in p["collection"]
                       and p["name"].lower().endswith(f"-{n}.jpg"))
        m = re.match(r"ow12-(ow\d+_[a-z])\.", b)
        if m and not pid:
            pid = find(lambda p: "witnesses-selected" in p["collection"]
                       and p["name"].lower() == m.group(1) + ".jpg")
        if pid:
            if pid not in press:
                press.append(pid)
        else:
            unmatched.append(f"press-kit-bac-oct-2026: {s}")
    result["press-kit-bac-oct-2026"] = press
    return result, unmatched


def new_state(photos):
    moments = []
    fills, unmatched = seed_from_sources(photos)
    for mid, name, desc, mx in SEED_MOMENTS:
        moments.append({"id": mid, "name": name, "description": desc, "max": mx,
                        "photos": fills.get(mid, [])})
    st = {"version": 2, "updated_at": now_iso(), "photos": {}, "moments": moments,
          "events": {}, "seed_unmatched": unmatched, "migrations": ["press-kit-inumeraveis"]}
    return normalize_state(migrate_state(st, photos), photos)


STATE_VERSION = 3


def migrate_state(st, photos):
    """Upgrade an older state.json in place. Never drops ratings or moments."""
    st.setdefault("migrations", [])
    if int(st.get("version") or 1) < 2:
        for ps in st.get("photos", {}).values():
            ps.setdefault("fav", False)
            ps.setdefault("tags", [])
        st.setdefault("events", {})
        st["version"] = 2
    # 2026-10-10: Inumeraveis photos indexed -> add the press-kit image now matchable.
    if "press-kit-inumeraveis" not in st["migrations"]:
        fills, _ = seed_from_sources(photos)
        pk = next((m for m in st.get("moments", []) if m["id"] == "press-kit-bac-oct-2026"), None)
        inu = [p["id"] for p in photos if "inumeraveis" in p["collection"]]
        if pk is not None:
            for pid in fills.get("press-kit-bac-oct-2026", []):
                if pid in inu and pid not in pk["photos"]:
                    pk["photos"].append(pid)
        by_id = {p["id"]: p for p in photos}
        st["seed_unmatched"] = [u for u in st.get("seed_unmatched", [])
                                if not ("inu-210" in u and any(
                                    by_id[i]["name"].endswith("-210.jpg") for i in inu))]
        st["migrations"].append("press-kit-inumeraveis")
    if int(st.get("version") or 1) < 3:
        st["works_list"] = list(KNOWN_WORKS)
        st["version"] = 3
    if "korolkovas-works-v1" not in st["migrations"]:
        for p in photos:
            if "alex-korolkovas" not in p["collection"] or p["collection"].endswith("_instagram"):
                continue
            m = re.search(r"__(\d{4})\.", p["name"])
            if not m or (m.group(1) not in KOROLKOVAS_OW and m.group(1) not in KOROLKOVAS_OT):
                continue
            ps = st["photos"].setdefault(p["id"], {"stars": 0, "reject": False, "note": "",
                                                  "fav": False, "tags": [], "moments": []})
            if "works" in ps:
                continue  # never override a choice already made
            w = list(p["works"])
            if m.group(1) in KOROLKOVAS_OW:
                w.append("Orbital Witnesses")
            if m.group(1) in KOROLKOVAS_OT:
                w.append("Orbital Temple")
            ps["works"] = w
        st["migrations"].append("korolkovas-works-v1")
    return st


def clean_tags(tags):
    out = []
    for t in tags or []:
        t = re.sub(r"\s+", " ", str(t)).strip().lower()[:40]
        if t and t not in out:
            out.append(t)
    return out


def normalize_state(st, photos=None):
    """moment.photos is the truth for order; photo.moments is derived from it."""
    st.setdefault("photos", {})
    st.setdefault("moments", [])
    ev = st.get("events")
    st["events"] = {str(k): str(v).strip() for k, v in (ev or {}).items()
                    if isinstance(ev, dict) and str(v).strip()}
    st["version"] = max(STATE_VERSION, int(st.get("version") or 1))
    wl = []
    for w in list(st.get("works_list") or KNOWN_WORKS):
        w = re.sub(r"\s+", " ", str(w)).strip()[:60]
        if w and w not in wl:
            wl.append(w)
    st["works_list"] = wl
    path_of = {p["id"]: p["path"] for p in (photos or [])}
    for ps in st["photos"].values():
        ps["moments"] = []
    for m in st["moments"]:
        seen = []
        for pid in m.get("photos", []):
            if pid not in seen:
                seen.append(pid)
        m["photos"] = seen
        for pid in seen:
            ps = st["photos"].setdefault(pid, {"stars": 0, "reject": False, "note": "",
                                              "fav": False, "tags": [], "moments": []})
            ps["moments"].append(m["id"])
    for pid, ps in list(st["photos"].items()):
        ps["stars"] = max(0, min(5, int(ps.get("stars") or 0)))
        ps["reject"] = bool(ps.get("reject"))
        ps["note"] = str(ps.get("note") or "")
        ps["fav"] = bool(ps.get("fav"))
        ps["tags"] = clean_tags(ps.get("tags"))
        if "works" in ps:
            ws = []
            for w in ps.get("works") or []:
                w = re.sub(r"\s+", " ", str(w)).strip()[:60]
                if w and w not in ws:
                    ws.append(w)
                if w and w not in st["works_list"]:
                    st["works_list"].append(w)
            ps["works"] = ws
        if pid in path_of:
            ps["path"] = path_of[pid]
        if not (ps["stars"] or ps["reject"] or ps["note"] or ps["moments"] or ps["fav"]
                or ps["tags"] or "works" in ps):
            del st["photos"][pid]
    return st


# ---------------------------------------------------------------------------
# app
# ---------------------------------------------------------------------------
class App:
    def __init__(self):
        self.lock = threading.Lock()
        self.photos = []
        self.by_id = {}
        self.build_proc = None
        self.gen_sem = threading.Semaphore(4)
        self.rescan()
        if not os.path.exists(STATE_PATH):
            st = new_state(self.photos)
            atomic_write_json(STATE_PATH, st)
            print(f"seeded state.json; unmatched: {len(st['seed_unmatched'])}")
        st = read_json(STATE_PATH, None)
        if isinstance(st, dict) and isinstance(st.get("moments"), list):
            before = json.dumps(st, sort_keys=True)
            st = normalize_state(migrate_state(st, self.photos), self.photos)
            if json.dumps(st, sort_keys=True) != before:
                old_v = int(json.loads(before).get("version") or 1)
                bk = os.path.join(STATE_DIR, "state.pre-migration.json" if old_v < 2
                                  else f"state.pre-v{STATE_VERSION}.json")
                shutil.copyfile(STATE_PATH, bk)
                atomic_write_json(STATE_PATH, st)
                print(f"state.json migrated v{old_v} -> v{STATE_VERSION} (backup: {os.path.basename(bk)})")

    def rescan(self):
        photos = scan()
        with self.lock:
            self.photos = photos
            self.by_id = {p["id"]: p for p in photos}

    def photos_json(self):
        meta = read_json(META_PATH, {})
        out = []
        for p in self.photos:
            m = meta.get(p["id"])
            ok = bool(m and m.get("key") == p["key"])
            w = m.get("w") if ok else None
            h = m.get("h") if ok else None
            out.append({
                "id": p["id"], "path": p["path"], "name": p["name"],
                "source": p["source"], "source_label": p["source_label"],
                "collection": p["collection"], "subfolder": p["subfolder"],
                "work": p["work"], "event_default": p["event"], "works_default": p["works"],
                "date": p["date"],
                "photographer": p["photographer"],
                "width": w, "height": h, "orientation": orientation_of(w, h),
                "size": p["size"], "cached": ok and os.path.exists(
                    os.path.join(THUMB_DIR, p["key"] + ".jpg")),
            })
        return out

    def ensure_derivative(self, p):
        """On-demand generation for a single photo (lightbox / not yet built)."""
        large = os.path.join(LARGE_DIR, p["key"] + ".jpg")
        thumb = os.path.join(THUMB_DIR, p["key"] + ".jpg")
        if os.path.exists(large) and os.path.exists(thumb):
            return True
        with self.gen_sem:
            m = build_one(p)
        if m:
            with self.lock:
                meta = read_json(META_PATH, {})
                meta[p["id"]] = m
                atomic_write_json(META_PATH, meta)
        return m is not None

    def build_status(self):
        prog = read_json(PROGRESS_PATH, {})
        running = self.build_proc is not None and self.build_proc.poll() is None
        if not running:
            pid = prog.get("pid")
            if pid and prog.get("running"):
                try:
                    os.kill(pid, 0)
                    running = True
                except OSError:
                    running = False
        prog["running"] = running
        return prog

    def start_build(self):
        if self.build_status().get("running"):
            return False
        log = open(os.path.join(CACHE, "build.log"), "a")
        self.build_proc = subprocess.Popen(
            [sys.executable, os.path.join(TOOL, "build_cache.py")],
            stdout=log, stderr=subprocess.STDOUT, cwd=TOOL, start_new_session=True)
        return True


def slugify(s):
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "moment"


def export_moment(app, st, mid):
    m = next((x for x in st.get("moments", []) if x["id"] == mid), None)
    if not m:
        return None, None
    lines_txt = []
    md = [f"# {m['name']}", ""]
    if m.get("description"):
        md += [m["description"], ""]
    mx = m.get("max")
    md += [f"Exported {now_iso()} from studio/biscoito. "
           f"{len(m['photos'])} photo(s)" + (f", max {mx}" if mx else "") + ".", ""]
    for i, pid in enumerate(m["photos"], 1):
        p = app.by_id.get(pid)
        if not p:
            md.append(f"{i}. (missing photo id {pid})")
            continue
        full = os.path.join(BASE, p["path"])
        credit = f"Photo: {p['photographer']}" if p["photographer"] else ""
        ps = st["photos"].get(pid, {})
        lines_txt.append(f"{full}\t{credit}")
        extra = []
        if ps.get("stars"):
            extra.append("★" * ps["stars"])
        if ps.get("fav"):
            extra.append("♥")
        works = ps.get("works", p.get("works"))
        if works:
            extra.append("works: " + ", ".join(works))
        if ps.get("tags"):
            extra.append("#" + " #".join(ps["tags"]))
        if ps.get("note"):
            extra.append(ps["note"])
        md.append(f"{i}. `{p['path']}` · {credit}" + (f" · {' · '.join(extra)}" if extra else ""))
    md.append("")
    os.makedirs(EXPORT_DIR, exist_ok=True)
    fn = os.path.join(EXPORT_DIR, slugify(m["name"]) + ".md")
    with open(fn + ".tmp", "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    os.replace(fn + ".tmp", fn)
    return "\n".join(lines_txt), os.path.relpath(fn, BASE)


MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".heic": "image/heic", ".tif": "image/tiff", ".tiff": "image/tiff"}


def make_handler(app):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *a):
            if "/thumb/" in self.path or "/large/" in self.path:
                return
            sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % a))

        def send_json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def send_file(self, path, ctype, cache=True):
            try:
                size = os.path.getsize(path)
                f = open(path, "rb")
            except OSError:
                return self.send_json({"error": "not found"}, 404)
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(size))
            self.send_header("Cache-Control", "max-age=86400" if cache else "no-cache")
            self.end_headers()
            with f:
                while True:
                    chunk = f.read(1 << 16)
                    if not chunk:
                        break
                    try:
                        self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        break

        def read_body(self):
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            return json.loads(raw.decode("utf-8") or "{}")

        def do_GET(self):
            u = urlparse(self.path)
            path = unquote(u.path)
            q = parse_qs(u.query)
            if path in ("/", "/index.html"):
                return self.send_file(INDEX_HTML, "text/html; charset=utf-8", cache=False)
            if path == "/studio.css":
                return self.send_file(os.path.join(TOOL, "studio.css"), "text/css; charset=utf-8", cache=False)
            if path == "/motion.js":   # jeitinho's motion verbs, placed beside studio.css by transmute.py sync (2026-10-23)
                return self.send_file(os.path.join(TOOL, "motion.js"), "text/javascript; charset=utf-8", cache=False)
            if path == "/icon-180.png":
                return self.send_file(os.path.join(TOOL, "icon-180.png"), "image/png")
            if path == "/manifest.webmanifest":
                return self.send_file(os.path.join(TOOL, "manifest.webmanifest"), "application/manifest+json")
            if path == "/api/photos":
                if q.get("refresh"):
                    app.rescan()
                return self.send_json({"base": BASE, "roots": expand_roots(),
                                       "photos": app.photos_json()})
            if path == "/api/state":
                st = read_json(STATE_PATH, None)
                if not isinstance(st, dict) or not isinstance(st.get("moments"), list):
                    return self.send_json({"error": "state.json unreadable"}, 503)
                return self.send_json(st)
            if path == "/api/build":
                return self.send_json(app.build_status())
            m = re.match(r"^/(thumb|large|orig)/([0-9a-f]{12})$", path)
            if m:
                kind, pid = m.groups()
                p = app.by_id.get(pid)
                if not p:
                    return self.send_json({"error": "unknown id"}, 404)
                if kind == "orig":
                    return self.send_file(os.path.join(BASE, p["path"]),
                                          MIME.get(p["ext"], "application/octet-stream"))
                d = THUMB_DIR if kind == "thumb" else LARGE_DIR
                f = os.path.join(d, p["key"] + ".jpg")
                if not os.path.exists(f):
                    app.ensure_derivative(p)
                return self.send_file(f, "image/jpeg")
            return self.send_json({"error": "not found"}, 404)

        def do_POST(self):
            path = urlparse(self.path).path
            try:
                body = self.read_body()
            except ValueError:
                return self.send_json({"error": "bad json"}, 400)
            if path == "/api/state":
                if not isinstance(body, dict) or not isinstance(body.get("moments"), list):
                    return self.send_json({"error": "state needs moments[]"}, 400)
                if int(body.get("version") or 1) < STATE_VERSION:
                    return self.send_json({"error": "old page: reload the tab"}, 409)
                with app.lock:
                    st = normalize_state(body, app.photos)
                    st["updated_at"] = now_iso()
                    st.setdefault("version", 1)
                    if os.path.exists(STATE_PATH):
                        try:  # copy, never move: state.json must exist at all times
                            shutil.copyfile(STATE_PATH, STATE_PREV)
                        except OSError:
                            pass
                    atomic_write_json(STATE_PATH, st)
                return self.send_json({"ok": True, "updated_at": st["updated_at"]})
            if path == "/api/export":
                st = read_json(STATE_PATH, {})
                txt, fn = export_moment(app, st, body.get("moment_id"))
                if txt is None:
                    return self.send_json({"error": "unknown moment"}, 404)
                return self.send_json({"ok": True, "text": txt, "file": fn})
            if path == "/api/build":
                started = app.start_build()
                return self.send_json({"started": started, **app.build_status()})
            if path == "/api/rescan":
                app.rescan()
                return self.send_json({"ok": True, "count": len(app.photos)})
            return self.send_json({"error": "not found"}, 404)

    return H


def main():
    ensure_cache_dirs()
    os.makedirs(EXPORT_DIR, exist_ok=True)
    app = App()
    try:
        srv = BothServer((HOST, PORT), make_handler(app))
    except OSError as e:
        sys.exit(f"Port {PORT} is busy ({e}). Is the photo picker already running? "
                 f"Check: lsof -iTCP:{PORT} -sTCP:LISTEN")
    srv.daemon_threads = True
    print(f"biscoito: {len(app.photos)} photos  ->  http://{HOST}:{PORT}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
