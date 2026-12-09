#!/usr/bin/env python3
"""
DtMF · Debi tirar mas fotos — the server behind the iPhone shutter.

    python3 server.py [--port 8881] [--door 8882]

What is this thing? A shutter on the iPhone that opens on an agent: one button, a photo, and it is
already in the Claude Code session you picked, as a JPEG the model reads best. The phone keeps nothing.

Two listeners:
  :8881 HTTPS   the page (index.html) and its API. The live camera (getUserMedia) only runs on a
                secure origin, so this port serves TLS with certs/cert.pem + key.pem (mkcert, 2026-10-23).
                Without the files it falls back to plain HTTP and the page says so.
  :8882 HTTP    the door: setup.html (how to trust the certificate on the phone), /ca.pem (the root
                certificate to install), and a redirect to the HTTPS page for anything else.

API (on :8881):
  GET  /sessions            running user-named Claude Code sessions (rabisco's list, re-served)
  POST /photo               headers X-Session (name), X-Note (optional); body = the image
                            -> inbox/<session>/dtmf-<stamp>.jpg (JPEG, long edge <= 2576, upright,
                            no metadata: the phone sends it that way; sips fixes anything else),
                            one line into the session's inbox socket, a watcher that marks it seen
  POST /clip                header X-Session; multipart: meta (JSON: duration, frames[], video), sheet (JPEG,
                            the contact sheet with the times burnt in), frame (JPEG, up to 12), video (mp4, optional)
                            -> inbox/<session>/dtmf-<stamp>-clip/{sheet.jpg, f01-0.0s.jpg…, clip.mp4, meta.json};
                            the session is told to read the sheet first, then any frame; the mp4 is there for a
                            tool that can use it (ffmpeg on the Mac can cut more frames: see README)
  GET  /sends[?limit=20]    recent sends, newest first (inbox/log.jsonl)
  GET  /last · POST /last?name=   the session last chosen on the bar (inbox/last.txt): remembered on the Mac,
                            so Safari, the Home Screen app and a second phone all open on the same agent
  GET  /oraculo.json        the hue for Oraculo's menu and wall (plain; warn without a certificate)

Every send is also copied onto the shelf (library.py: library/YYYY/YYYY-MM-DD/, a sidecar each), and the line to the
session asks it to file an archive description with describe.py once it has read the picture.

The send is rabisco's (studio/rascunho/server.py): list_sessions, resolve_session, post_line,
transcript helpers are imported from it, so a change there reaches both tools. Pure standard library.
"""
import argparse
import email
import email.policy
import importlib.util
import json
import os
import re
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

TOOL_DIR = Path(__file__).resolve().parent
INBOX_DIR = TOOL_DIR / "inbox"
LOG_PATH = INBOX_DIR / "log.jsonl"
LAST_PATH = INBOX_DIR / "last.txt"
# The studio's one certificate lives with Oraculo since 2026-10-24 (she holds the keys; the runner's https door uses the same);
# this folder's own certs/ is only a fallback.
CERT_DIR = next((d for d in (TOOL_DIR.parent / "oraculo" / "certs", TOOL_DIR / "certs") if (d / "cert.pem").exists()), TOOL_DIR / "certs")
CERT, KEY, CA = CERT_DIR / "cert.pem", CERT_DIR / "key.pem", CERT_DIR / "rootCA.pem"
RASCUNHO = TOOL_DIR.parent / "rascunho" / "server.py"
LONG_EDGE = 2576          # Claude 4.7+ high-resolution tier: the largest the model keeps
JPEG_MAGIC = b"\xff\xd8\xff"
MAX_PHOTO = 24 * 1024 * 1024          # a 2576 px JPEG is under 2 MB; a HEIC from a Shortcut a few
MAX_CLIP = 48 * 1024 * 1024           # frames + sheet ~6 MB, a 60 s mp4 at 4 Mbit/s ~30 MB
DOOR_FILES = {"/setup.html", "/studio.css", "/icon-180.png"}   # the door serves these three, nothing else
SEEN_WATCH_SECONDS = 15 * 60
LOG_LOCK = threading.Lock()


def load_rascunho():
    spec = importlib.util.spec_from_file_location("rascunho_server", RASCUNHO)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = load_rascunho()
sys.path.insert(0, str(TOOL_DIR))
import gallery                                   # the page + API over the shelf (/library/)
import library                                   # the shelf: library/YYYY/YYYY-MM-DD/, sidecars, the describe command


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def stamp():
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def log_append(entry):
    with LOG_LOCK:
        INBOX_DIR.mkdir(exist_ok=True)
        with LOG_PATH.open("a") as handle:
            handle.write(json.dumps(entry) + "\n")


def shelve(entry):
    """Copy the send onto the library shelf. The send never fails because the shelf did: the inbox copy is what the agent reads."""
    try:
        dest, _created = library.add(entry)           # takes the shelf's lock, writes the index line itself
        return str(dest.relative_to(library.LIBRARY_DIR)) if dest else None
    except Exception as err:
        sys.stderr.write(f"library: {err}\n")
        return None


def describe_ask(entry_id):
    """The sentence that asks the session for the archive line once it has read the picture and answered."""
    # the text goes in a quoted heredoc: whatever it contains ($, quotes, backticks, !) is taken literally by the shell
    return (f"After you have read it and answered me, file one neutral archive line (what it is, which project, its state: "
            f"not your answer to me) by running this, with your sentences between the EOF lines:\n"
            f"python3 '{TOOL_DIR / 'describe.py'}' '{entry_id}' --project '<name>' --tags a,b <<'EOF'\n<one or two sentences>\nEOF")


def log_read(limit=None):
    if not LOG_PATH.is_file():
        return []
    entries = {}
    with LOG_LOCK:
        for line in LOG_PATH.read_text().splitlines():
            try:
                entry = json.loads(line)
                entries[entry["id"]] = {**entries.get(entry["id"], {}), **entry}
            except Exception:
                continue
    items = sorted(entries.values(), key=lambda e: e.get("time", ""), reverse=True)
    return items[:limit] if limit else items


def watch_seen(entry, session, offset):
    """Background: the session's transcript from `offset` until a Read of the JPEG appears (or give up)."""
    path = R.transcript_path(session)
    needle = entry["path"].encode()
    deadline = time.monotonic() + SEEN_WATCH_SECONDS
    while time.monotonic() < deadline:
        time.sleep(2)
        if not path.is_file():
            continue
        with path.open("rb") as handle:
            handle.seek(offset)
            chunk = handle.read()
        chunk = chunk[:chunk.rfind(b"\n") + 1]
        offset += len(chunk)
        for raw in chunk.split(b"\n"):
            if b'"tool_use"' in raw and b'"Read"' in raw and needle in raw:
                log_append({"id": entry["id"], "seen": now_iso()})
                return


# ---------------------------------------------------------------- the image

def jpeg_size(data):
    """(width, height) from the JPEG's SOF marker; None when it is not a baseline/progressive JPEG."""
    if not data.startswith(JPEG_MAGIC):
        return None
    i = 2
    try:
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker == 0xFF:                     # padding before a marker
                i += 1
                continue
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            ln = struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + ln
    except struct.error:
        return None
    return None


def jpeg_orientation(data):
    """The EXIF orientation (1..8) from APP1, or 1. The page's canvas JPEGs carry none; a Shortcut's might."""
    try:
        i = 2
        while i + 4 < len(data) and data[i] == 0xFF:
            marker, ln = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
                t = data[i + 10:i + 2 + ln]
                end = ">" if t[:2] == b"MM" else "<"
                off = struct.unpack(end + "I", t[4:8])[0]
                n = struct.unpack(end + "H", t[off:off + 2])[0]
                for k in range(n):
                    e = off + 2 + 12 * k
                    tag = struct.unpack(end + "H", t[e:e + 2])[0]
                    if tag == 0x0112:
                        return struct.unpack(end + "H", t[e + 8:e + 10])[0]
                return 1
            if marker == 0xDA:
                break
            i += 2 + ln
    except Exception:
        pass
    return 1


def sips_long_edge(path):
    """The long edge of any image sips can read (HEIC, PNG…); 0 when it cannot."""
    try:
        r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)], capture_output=True, text=True, timeout=30)
        dims = [int(l.split(":")[1]) for l in r.stdout.splitlines() if "pixel" in l]
        return max(dims) if len(dims) == 2 else 0
    except Exception:
        return 0


def normalise(path):
    """The contract: JPEG, long edge <= LONG_EDGE, upright. The page sends it so; anything else
    (a HEIC from a Shortcut, an oversize JPEG) goes through sips. Returns the final path."""
    data = path.read_bytes()
    size = jpeg_size(data)
    orient = jpeg_orientation(data) if size else 1
    if size and max(size) <= LONG_EDGE and orient == 1:
        return path
    out = path.with_suffix(".jpg") if path.suffix != ".jpg" else path.with_name(path.stem + "-fit.jpg")
    cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85"]
    if (size and max(size) > LONG_EDGE) or (not size and sips_long_edge(path) > LONG_EDGE):
        cmd += ["-Z", str(LONG_EDGE)]           # shrink only: a small picture stays small
    if orient in (3, 6, 8):                      # rotate the pixels the way the tag says, then the tag is moot
        cmd += ["-r", {3: "180", 6: "90", 8: "270"}[orient]]
    cmd += [str(path), "--out", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode != 0 or not out.is_file() or not jpeg_size(out.read_bytes()):
        out.unlink(missing_ok=True)
        path.unlink(missing_ok=True)             # nothing unreadable stays in the inbox
        raise ValueError("not an image sips can read: " + (r.stderr or r.stdout).strip().splitlines()[0][:120] if (r.stderr or r.stdout).strip() else "not an image sips can read")
    if out != path:
        path.unlink(missing_ok=True)
    return out


# ---------------------------------------------------------------- HTTP

class Handler(SimpleHTTPRequestHandler):
    server_version = "dtmf/0.1"
    timeout = 30          # a client that stalls mid-upload lets its thread go
    door = False          # the plain-HTTP listener: setup + ca.pem + redirect

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(TOOL_DIR), **kw)

    def setup(self):
        # the TLS handshake runs here, in this connection's thread, with a timeout: a client that connects
        # and says nothing (a scanner, a stalled phone) cannot hold the accept loop
        if isinstance(self.request, ssl.SSLSocket):
            self.request.settimeout(10)
            self.request.do_handshake()
            self.request.settimeout(60)
        super().setup()

    def private(self):
        """True for anything under inbox/ or certs/ once the path is resolved the way the file server resolves it."""
        real = os.path.realpath(self.translate_path(self.path))
        rel = os.path.relpath(real, TOOL_DIR).lower()      # the Mac's file system ignores case: so does this
        return rel.startswith("..") or rel.split(os.sep)[0] in ("inbox", "library", "certs", "__pycache__") or rel.endswith(".py")

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_body(self, limit):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            raise ValueError("empty body")
        if n > limit:
            self.close_connection = True          # the phone is still sending; nothing to wait for
            raise ValueError("body over %d MB" % (limit // 1048576))
        data = self.rfile.read(n)
        if len(data) != n:
            self.close_connection = True
            raise ValueError("short body: %d of %d bytes" % (len(data), n))
        return data

    def route(self):
        parts = urlsplit(self.path)
        return parts.path, parse_qs(parts.query)

    def do_HEAD(self):
        # SimpleHTTPRequestHandler answers HEAD without going through do_GET: apply the same wall here
        path, _ = self.route()
        if self.door and path not in DOOR_FILES and path not in ("/", "/setup", "/setup.html", "/ca.pem"):
            return self.send_error(404)
        if not self.door and self.private():
            return self.send_error(404)
        if path in ("/", "/setup", "/setup.html") and self.door:
            self.path = "/setup.html"
        return super().do_HEAD()

    def do_GET(self):
        path, query = self.route()
        try:
            if path == "/ca.pem":
                if not CA.is_file():
                    return self.send_json({"ok": False, "error": "no certs/rootCA.pem"}, 404)
                data = CA.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "application/x-pem-file")   # Safari offers it as a profile
                self.send_header("Content-Disposition", 'attachment; filename="dtmf-rootCA.pem"')
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                return self.wfile.write(data)
            if self.door:
                if path in ("/", "/setup", "/setup.html"):
                    path = "/setup.html"
                if path in DOOR_FILES:
                    self.path = path
                    return super().do_GET()
                self.send_response(302)
                self.send_header("Location", "https://%s:%d/" % (door_host(self.headers.get("Host", "")), PORT))
                self.end_headers()
                return
            if gallery.handle_get(self, path, query):
                return
            if path == "/sessions":
                return self.send_json([R.public(s) for s in R.list_sessions()])
            if path == "/sends":
                try:
                    limit = max(1, min(500, int(query.get("limit", ["20"])[0])))
                except ValueError:
                    limit = 20
                return self.send_json(log_read(limit))
            if path == "/oraculo.json":
                return self.send_json(oraculo_state())
            if path == "/last":
                try:
                    last = LAST_PATH.read_text().strip()
                except OSError:
                    last = ""
                return self.send_json({"last": last or None})
            if path == "/":
                self.path = "/index.html"
            if self.private():
                return self.send_json({"ok": False}, 404)
            return super().do_GET()
        except Exception as err:
            return self.send_json({"ok": False, "error": str(err)}, 500)

    def do_POST(self):
        path, _ = self.route()
        try:
            if not self.door and gallery.handle_post(self, path, R):
                return
            if path == "/photo" and not self.door:
                return self.handle_photo()
            if path == "/clip" and not self.door:
                return self.handle_clip()
            if path == "/last" and not self.door:
                name = unquote((parse_qs(urlsplit(self.path).query).get("name") or [""])[0]).strip()[:80]
                if not name:
                    raise ValueError("name required")
                INBOX_DIR.mkdir(exist_ok=True)
                LAST_PATH.write_text(name + "\n")
                return self.send_json({"ok": True, "last": name})
            return self.send_json({"ok": False, "error": "no such route"}, 404)
        except ValueError as err:
            return self.send_json({"ok": False, "error": str(err)}, 400)
        except Exception as err:
            return self.send_json({"ok": False, "error": str(err)}, 500)

    def session_name(self):
        name = unquote(self.headers.get("X-Session", "")).strip()
        if not name:
            raise ValueError("X-Session header required")
        return name

    @staticmethod
    def folder_name(session_name):
        """The inbox folder for a session: rabisco's sanitize, and never hidden."""
        return R.sanitize(session_name).lstrip(".") or "_"

    def handle_photo(self):
        session_name = self.session_name()
        note = unquote(self.headers.get("X-Note", "")).strip()[:500]
        data = self.read_body(MAX_PHOTO)
        folder = INBOX_DIR / self.folder_name(session_name)
        folder.mkdir(parents=True, exist_ok=True)
        ext = ".jpg" if data.startswith(JPEG_MAGIC) else ".bin"
        path = folder / f"dtmf-{stamp()}-{uuid.uuid4().hex[:4]}{ext}"   # the tail keeps two sends in one second apart
        path.write_bytes(data)
        path = normalise(path)
        size = jpeg_size(path.read_bytes())

        entry = {"id": f"{folder.name}/{path.stem}", "time": now_iso(), "session": session_name, "sessionId": None,
                 "path": str(path), "size": size, "bytes": path.stat().st_size, "note": note or None,
                 "delivered": False, "seen": None}
        entry["library"] = shelve(entry)
        matches = R.resolve_session(session_name)
        result = {"ok": True, "id": entry["id"], "path": str(path), "size": size, "session": None,
                  "delivered": False, "detail": ""}
        if len(matches) == 0:
            result["detail"] = f"no running session called {session_name!r}; saved only"
        elif len(matches) > 1:
            result.update(ok=False, detail="ambiguous", sessions=[R.public(m) for m in matches])
        else:
            session = matches[0]
            content = (f"New photo from the iPhone (DtMF): `{path}`\n" + (f"{note}\n" if note else "")
                       + "Read it to see it.\n" + describe_ask(entry["id"]))
            offset = R.transcript_offset(session)
            delivered, detail = R.post_line(session["socket"], content, sender="dtmf")
            self.log_message("photo -> %s (pid %s): %s %s", session_name, session["pid"], size, detail)
            entry.update(sessionId=session["sessionId"], delivered=delivered)
            result.update(session=R.public(session), delivered=delivered, detail=detail)
            if delivered:
                threading.Thread(target=watch_seen, args=(entry, session, offset), daemon=True).start()
        log_append(entry)
        self.send_json(result, 200 if result["ok"] else 409)


    def read_multipart(self):
        """The parts of a multipart/form-data body: [(field, filename, bytes)], by the standard library's email parser."""
        ctype = self.headers.get("Content-Type", "")
        if not ctype.startswith("multipart/form-data"):
            raise ValueError("multipart/form-data expected")
        body = self.read_body(MAX_CLIP)
        msg = email.message_from_bytes(b"Content-Type: " + ctype.encode() + b"\r\nMIME-Version: 1.0\r\n\r\n" + body,
                                       policy=email.policy.HTTP)
        parts = []
        for part in msg.iter_parts():
            parts.append((part.get_param("name", header="content-disposition") or "", part.get_filename() or "",
                          part.get_payload(decode=True) or b""))
        return parts

    def handle_clip(self):
        session_name = self.session_name()
        parts = self.read_multipart()
        meta = {}
        for field, _, data in parts:
            if field == "meta":
                try:
                    meta = json.loads(data.decode("utf-8", "replace"))
                except Exception:
                    meta = {}
        if not isinstance(meta, dict):
            meta = {}
        meta = {k: meta[k] for k in ("duration", "frames", "video") if k in meta}      # what the phone may say about itself; nothing else is kept
        if not any(field in ("frame", "sheet") and data for field, _, data in parts):
            raise ValueError("a clip needs at least one frame")
        folder = INBOX_DIR / self.folder_name(session_name) / f"dtmf-{stamp()}-{uuid.uuid4().hex[:4]}-clip"
        folder.mkdir(parents=True, exist_ok=True)
        frames, sheet, video = [], None, None
        try:
            for field, filename, data in parts:
                if not data:
                    continue
                if field == "sheet":
                    sheet = folder / "sheet.jpg"
                    sheet.write_bytes(data)
                    fit = normalise(sheet)
                    if fit != sheet:              # sips wrote sheet-fit.jpg: the name the session is told stays sheet.jpg
                        fit.replace(sheet)
                elif field == "frame":
                    stem = Path(R.sanitize(filename or "frame")).stem.lstrip(".") or "frame"
                    f = folder / f"f{len(frames) + 1:02d}-{stem}.jpg"      # numbered: never two the same, never meta/sheet/clip
                    if not data.startswith(JPEG_MAGIC):
                        f = f.with_suffix(".bin")
                    f.write_bytes(data)
                    frames.append(normalise(f))
                elif field == "video":
                    video = folder / ("clip.mp4" if "mp4" in (filename or "") or data[4:8] == b"ftyp" else "clip.webm")
                    video.write_bytes(data)
            if not frames and not sheet:
                raise ValueError("a clip needs at least one readable frame")
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)   # nothing half-made stays in the inbox
            raise
        if sheet is None:
            sheet = frames[0]
        times = meta.get("frames") if isinstance(meta.get("frames"), list) else None
        meta.update({"session": session_name, "time": now_iso(), "sheet": sheet.name, "times": times,
                     "frames": [f.name for f in frames], "video": video.name if video else None})
        (folder / "meta.json").write_text(json.dumps(meta, indent=1))
        duration = meta.get("duration")
        entry = {"id": f"{folder.parent.name}/{folder.name}", "time": meta["time"], "session": session_name, "sessionId": None, "kind": "clip",
                 "path": str(sheet), "folder": str(folder), "duration": duration, "frames": len(frames),
                 "bytes": sum(p.stat().st_size for p in folder.iterdir()), "delivered": False, "seen": None}
        entry["library"] = shelve(entry)
        matches = R.resolve_session(session_name)
        result = {"ok": True, "id": entry["id"], "path": str(folder), "session": None, "delivered": False, "detail": ""}
        if len(matches) == 0:
            result["detail"] = f"no running session called {session_name!r}; saved only"
        elif len(matches) > 1:
            result.update(ok=False, detail="ambiguous", sessions=[R.public(m) for m in matches])
        else:
            session = matches[0]
            secs = f"{duration:.1f} s" if isinstance(duration, (int, float)) else "a clip"
            n = len(frames)
            if sheet.name == "sheet.jpg":
                how = (f"Read `{sheet}` first: every frame with its time on one sheet. Then Read any single frame "
                       f"({', '.join(f.name for f in frames[:3])}{'…' if n > 3 else ''}) for detail.")
            elif n == 1:
                how = f"One frame: Read `{sheet}`."
            else:
                how = f"No contact sheet came; Read the frames in order ({', '.join(f.name for f in frames)})."
            content = (f"New clip from the iPhone (DtMF): {secs}, {n} frame{'s' if n != 1 else ''}, no audio, in `{folder}`\n{how}"
                       + (f" The video itself is {video.name}; ffmpeg can cut more frames from it." if video else "")
                       + "\n" + describe_ask(entry["id"]))
            offset = R.transcript_offset(session)
            delivered, detail = R.post_line(session["socket"], content, sender="dtmf")
            self.log_message("clip -> %s (pid %s): %s frames %s", session_name, session["pid"], len(frames), detail)
            entry.update(sessionId=session["sessionId"], delivered=delivered)
            result.update(session=R.public(session), delivered=delivered, detail=detail)
            if delivered:
                threading.Thread(target=watch_seen, args=(entry, session, offset), daemon=True).start()
        log_append(entry)
        self.send_json(result, 200 if result["ok"] else 409)


class Door(Handler):
    door = True


def door_host(host_header):
    """Where the door sends the phone: the Host it used, if it is this Mac's name or an address of it; else the .local name."""
    mine = socket.gethostname().lower().removesuffix(".local") + ".local"
    h = host_header.strip().lower()
    h = h[1:h.index("]")] if h.startswith("[") and "]" in h else h.split(":")[0]
    if h == mine or re.fullmatch(r"\d+\.\d+\.\d+\.\d+", h or ""):
        return h
    return mine


def oraculo_state():
    if not (CERT.is_file() and KEY.is_file()):
        return {"hue": "warn", "why": "no certificate", "acts": [{"title": "Open the door", "url": "http://localhost:%d/" % DOOR}]}
    return {"hue": "plain", "why": "", "acts": [{"title": "Open the door (certificate)", "url": "http://localhost:%d/" % DOOR}]}


PORT, DOOR = 8881, 8882


def main():
    global PORT, DOOR
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--port", type=int, default=8881)
    ap.add_argument("--door", type=int, default=8882)
    a = ap.parse_args()
    PORT, DOOR = a.port, a.door
    INBOX_DIR.mkdir(exist_ok=True)
    host = socket.gethostname().lower().removesuffix(".local") + ".local"

    main_srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    main_srv.daemon_threads = True
    scheme = "http"
    if CERT.is_file() and KEY.is_file():
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(CERT), str(KEY))
        main_srv.socket = ctx.wrap_socket(main_srv.socket, server_side=True, do_handshake_on_connect=False)
        scheme = "https"
    else:
        sys.stderr.write("no certs/cert.pem + key.pem: serving plain HTTP; the live camera will not start on the phone\n")
    door_srv = ThreadingHTTPServer(("0.0.0.0", DOOR), Door)
    door_srv.daemon_threads = True
    threading.Thread(target=door_srv.serve_forever, daemon=True).start()
    sys.stderr.write(f"DtMF: {scheme}://{host}:{PORT}/   door: http://{host}:{DOOR}/\n")
    try:
        main_srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
