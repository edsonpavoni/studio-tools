"""
DtMF gallery · the web side of the library: the page and the small API behind it. Pure standard library.

    GET  /library/                       the page (library.html)
    GET  /library/api/items?q=&session=&project=&tag=&kind=&since=&until=&undescribed=1&limit=&offset=
    GET  /library/api/facets             sessions, projects, tags with counts
    GET  /library/thumb/<rel>?w=480      a small JPEG (made with sips, cached in library/.thumbs/); a clip shows its first frame
    GET  /library/file/<rel>             the picture or the clip's video, with Range (iOS Safari needs it for video)
    POST /library/api/describe           {id, description, project, tags[]}        a hand edit (described_by "edson")
    POST /library/api/send               {id, session}                              hand a picture back to a running session
    POST /library/api/export             {ids[], name}                              copy a selection to library/selections/

What is this thing? A wall of contact sheets: every send, newest first, by the day, with the description under it. Nothing
here is public: raw /library/* paths are refused by the server's wall; only these routes reach the shelf, and every path is
resolved under library/ and refused if any part is hidden or the type is not a picture or a video.
"""
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote

import library

PAGE = library.TOOL_DIR / "library.html"
THUMBS = library.LIBRARY_DIR / ".thumbs"
SERVABLE = {".jpg": "image/jpeg", ".mp4": "video/mp4", ".webm": "video/webm"}
MAX_JSON = 64 * 1024


def safe(rel):
    """A path under library/ the page may read: resolved, inside, no hidden part, a picture or a video. Else None."""
    try:
        p = (library.LIBRARY_DIR / unquote(rel)).resolve()
        inside = p.relative_to(library.LIBRARY_DIR.resolve())
    except (ValueError, OSError):
        return None
    if any(part.startswith(".") for part in inside.parts) or not p.is_file() or p.suffix.lower() not in SERVABLE:
        return None
    if inside.parts[0] == "selections":            # exports are for editing elsewhere, not for the page
        return None
    return p


def poster_of(rel):
    """The picture that stands for a library item: the photo itself, or a clip's first frame (else its sheet)."""
    p = (library.LIBRARY_DIR / unquote(rel))
    if p.is_dir():
        frames = sorted(p.glob("f01-*.jpg")) or sorted(p.glob("f*.jpg")) or [p / "sheet.jpg"]
        return frames[0] if frames[0].is_file() else None
    return p if p.suffix == ".jpg" else None


def thumb(rel, w):
    src = poster_of(rel)
    if not src or not safe(str(src.relative_to(library.LIBRARY_DIR))):
        return None
    THUMBS.mkdir(exist_ok=True)
    out = THUMBS / (hashlib.sha1(f"{src}:{w}:{src.stat().st_mtime_ns}".encode()).hexdigest()[:20] + ".jpg")
    if not out.exists():
        fd, tmp = tempfile.mkstemp(dir=THUMBS, suffix=".jpg")
        os.close(fd)
        r = subprocess.run(["sips", "-Z", str(w), "-s", "format", "jpeg", "-s", "formatOptions", "72", str(src), "--out", tmp],
                           capture_output=True, timeout=30)
        if r.returncode != 0:
            Path(tmp).unlink(missing_ok=True)
            return None
        os.replace(tmp, out)
    return out


def shape(r):
    """An index row, ready for the page: the urls it needs and, for a clip, where the video is."""
    rel = r["path"]
    out = dict(r, thumb=f"/library/thumb/{rel}?w=480", abs=str(library.LIBRARY_DIR / rel))
    if r.get("kind") == "clip":
        video = next((v for v in ("clip.mp4", "clip.webm") if (library.LIBRARY_DIR / rel / v).is_file()), None)
        out["video"] = f"/library/file/{rel}/{video}" if video else None
        poster = poster_of(rel)
        out["file"] = f"/library/file/{poster.relative_to(library.LIBRARY_DIR)}" if poster else None
    else:
        out["file"] = f"/library/file/{rel}"
    return out


def send_file(h, p, head=False):
    size = p.stat().st_size
    start, end, code = 0, size - 1, 200
    rng = h.headers.get("Range", "")
    if rng.startswith("bytes=") and "," not in rng:
        a, _, b = rng[6:].partition("-")
        try:
            if a == "":
                start = max(0, size - int(b))
            else:
                start = int(a)
                end = min(size - 1, int(b)) if b else size - 1
            code = 206
        except ValueError:
            start, end, code = 0, size - 1, 200
        if start > end or start >= size:
            h.send_response(416)
            h.send_header("Content-Range", f"bytes */{size}")
            h.end_headers()
            return
    h.send_response(code)
    h.send_header("Content-Type", SERVABLE[p.suffix.lower()])
    h.send_header("Accept-Ranges", "bytes")
    h.send_header("Content-Length", str(end - start + 1))
    if code == 206:
        h.send_header("Content-Range", f"bytes {start}-{end}/{size}")
    h.send_header("Cache-Control", "private, max-age=3600")
    h.end_headers()
    if head:
        return
    with p.open("rb") as f:
        f.seek(start)
        left = end - start + 1
        while left > 0:
            chunk = f.read(min(1 << 20, left))
            if not chunk:
                break
            h.wfile.write(chunk)
            left -= len(chunk)


def read_json_body(h):
    n = int(h.headers.get("Content-Length") or 0)
    if n <= 0 or n > MAX_JSON:
        raise ValueError("a small JSON body is expected")
    j = json.loads(h.rfile.read(n))
    if not isinstance(j, dict):
        raise ValueError("a JSON object is expected")
    return j


def handle_get(h, path, query, head=False):
    """True when the path was a library route (and was answered)."""
    if path in ("/library", "/library/"):
        data = PAGE.read_bytes()
        h.send_response(200)
        h.send_header("Content-Type", "text/html; charset=utf-8")
        h.send_header("Content-Length", str(len(data)))
        h.end_headers()
        if not head:
            h.wfile.write(data)
        return True
    if not path.startswith("/library/"):
        return False
    q = lambda k, d="": (query.get(k) or [d])[0]
    if path == "/library/api/items":
        try:
            limit, offset = max(1, min(200, int(q("limit", "60")))), max(0, int(q("offset", "0")))
        except ValueError:
            limit, offset = 60, 0
        total, rows = library.search(q("q"), q("session") or None, q("project") or None, q("tag") or None, q("kind") or None,
                                     q("since") or None, q("until") or None, q("undescribed") == "1", limit, offset)
        h.send_json({"total": total, "items": [shape(r) for r in rows]})
    elif path == "/library/api/facets":
        h.send_json(library.facets())
    elif path.startswith("/library/thumb/"):
        try:
            w = max(120, min(1200, int(q("w", "480"))))
        except ValueError:
            w = 480
        t = thumb(path[len("/library/thumb/"):], w)
        if not t:
            return h.send_json({"ok": False}, 404) or True
        send_file(h, t, head)
    elif path.startswith("/library/file/"):
        p = safe(path[len("/library/file/"):])
        if not p:
            return h.send_json({"ok": False}, 404) or True
        send_file(h, p, head)
    else:
        h.send_json({"ok": False, "error": "no such route"}, 404)
    return True


def handle_post(h, path, R):
    """True when the path was a library route. R is rabisco's server module (sessions, the socket line)."""
    if not path.startswith("/library/api/"):
        return False
    j = read_json_body(h)
    if path == "/library/api/describe":
        tags = j.get("tags")
        p = library.describe(str(j.get("id") or ""), j.get("description"), j.get("project") or None,
                             [str(t) for t in tags] if isinstance(tags, list) else None, by="edson")
        h.send_json({"ok": True, "path": str(p.relative_to(library.LIBRARY_DIR))})
    elif path == "/library/api/send":
        p = library.find(str(j.get("id") or ""))
        if not p:
            raise ValueError("no such item")
        matches = R.resolve_session(str(j.get("session") or ""))
        if len(matches) != 1:
            raise ValueError("pick one running session" if matches else "no such running session")
        side = library.read_json(library.sidecar_for(p))
        target = poster_of(str(p.relative_to(library.LIBRARY_DIR))) if p.is_dir() else p
        what = "a clip's frame" if p.is_dir() else "a photo"
        content = (f"From the DtMF library: {what} from {side.get('time')}, `{target}`\n"
                   + (f"Filed as: {side['description']}\n" if side.get("description") else "") + "Read it to see it.")
        delivered, detail = R.post_line(matches[0]["socket"], content, sender="dtmf")
        h.send_json({"ok": bool(delivered), "detail": detail})
    elif path == "/library/api/export":
        ids = j.get("ids")
        if not isinstance(ids, list) or not ids or len(ids) > 500 or not all(isinstance(i, str) for i in ids):
            raise ValueError("ids: a list of 1 to 500 send ids")
        dest, n = library.export_selection(ids, str(j.get("name") or "")[:60])
        h.send_json({"ok": True, "folder": str(dest), "count": n})
    else:
        h.send_json({"ok": False, "error": "no such route"}, 404)
    return True
