#!/usr/bin/env python3
"""
deixa · the cue card under the lens — the Mac side of the iPhone teleprompter-recorder.

    python3 server.py [--port 8884]            the server (Oraculo runs it; by hand only for a test)
    python3 server.py --stab <take.mp4>        stabilize one take by hand and exit
    python3 server.py --transcribe <take.mp4>  transcribe one take by hand and exit
    python3 server.py --adopt                  close every orphan .part (a take whose tab died) and exit

What is this thing? The iPhone films Edson with the front camera while the script rolls just under the lens (index.html +
deixa.js); each take is sent here in 2 s slices while it is still being recorded, and when it ends the Mac transcribes it
and stabilizes it, so a session can read what was really said and rewrite the script.

HTTPS only (the live camera needs a secure origin), with the studio's one certificate (studio/oraculo/certs).

API
  GET  /scripts                    [{id, title, mtime}] from scripts/*.md, newest first
  GET  /script?id=                 {id, title, md, mtime}
  POST /script?id=                 body = markdown; saves scripts/<id>.md and re-renders its reading page (jeitinho render.py)
  POST /take/start?script=         -> {id}; opens takes/<script>/take-<stamp>.part
  POST /take/chunk?id=&seq=        body = the next MediaRecorder slice, appended in order
                                   (409 {want} when seq is ahead, {dup} when behind, 404 when the server forgot the take)
  POST /take/end?id=&ext=&secs=    closes the take: .part -> take-<stamp>.mp4 + .json (ffprobe, chunks, secs), then in the
                                   background whisper writes take-<stamp>.txt and ffmpeg/vidstab take-<stamp>-stab.mp4
  GET  /takes?script=              [{name, secs, size, stab, text}] newest first (stab: working | done | failed: … | null)
  POST /log                        one line from the phone (camera settings, audio, take ends, errors) -> takes/log.txt
  GET  /oraculo.json               the hue for Oraculo (plain; warn without a certificate)
  GET  /, /deixa.js, /studio.css, /motion.js, /manifest.webmanifest, /icon-180.png, /fonts/*.woff2, /scripts/*.html

Files
  scripts/<id>.md                  the scripts (markdown; the format is in README.md). nos-nao-vamos-esquecer.md is the script session's
  takes/<script>/take-<stamp>.*    .mp4 (or .webm) the take · .json its meta · .txt the transcription · -stab.mp4 the stabilized copy
  takes/log.txt                    what the phone reported, one line per event, with the time and the phone's address

Orphans: a take whose page died before /take/end stays a .part. Every five minutes (and with --adopt) any .part untouched for
10 minutes is closed like a normal take, with "adopted": true in its .json. MediaRecorder's fragmented mp4 plays without
its last slice, so the footage is kept.

Pure standard library. ffmpeg/ffprobe on the PATH; transcription uses ~/.venvs/pt-transcriber (mlx-whisper large-v3-turbo).
"""
import argparse
import json
import re
import ssl
import subprocess
import sys
import threading
import time
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

TOOL = Path(__file__).resolve().parent
SCRIPTS, TAKES, FONTS = TOOL / "scripts", TOOL / "takes", TOOL / "fonts"
CERT_DIR = TOOL.parent / "oraculo" / "certs"
CERT, KEY = CERT_DIR / "cert.pem", CERT_DIR / "key.pem"
WHISPER = Path.home() / ".venvs/pt-transcriber/bin/mlx_whisper"
WHISPER_MODEL = "mlx-community/whisper-large-v3-turbo"
RENDER = TOOL.parent / "jeitinho" / "render.py"
STATIC = {"/": "index.html", "/index.html": "index.html", "/deixa.js": "deixa.js", "/studio.css": "studio.css", "/motion.js": "motion.js",
          "/manifest.webmanifest": "manifest.webmanifest", "/icon-180.png": "icon-180.png"}
TYPES = {"html": "text/html; charset=utf-8", "css": "text/css", "js": "text/javascript", "webmanifest": "application/manifest+json",
         "png": "image/png", "woff2": "font/woff2"}
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
ORPHAN_AFTER = 600            # seconds a .part may sit unopened before it is adopted
OPEN = {}                     # take id -> {path, seq, script, stamp, t0}
LOCK = threading.Lock()


# ── the takes: what happens on the Mac after the phone is done ──────────────────────────────────────────────────────────────

def title_of(md, fallback):
    m = re.search(r"^#\s+(.+)$", md, re.M)
    return m.group(1).strip() if m else fallback


def probe(video: Path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:stream_side_data=rotation:format=duration",
                            "-of", "json", str(video)], capture_output=True, text=True, timeout=30)
        return json.loads(r.stdout or "{}")
    except Exception as e:
        return {"error": str(e)}


def note(video: Path, **fields):
    """Merge fields into the take's .json; a video with no meta (one stabilized by hand from Downloads) gets none."""
    meta = video.with_suffix(".json")
    if not meta.exists():
        return
    try:
        m = json.loads(meta.read_text())
        m.update(fields)
        meta.write_text(json.dumps(m, indent=1))
    except Exception:
        pass


def transcribe(video: Path):
    """mlx-whisper writes take-<stamp>.txt beside the take (Portuguese, large-v3-turbo). Silent when the venv is missing."""
    if not WHISPER.exists():
        return
    subprocess.run([str(WHISPER), str(video), "--model", WHISPER_MODEL, "--language", "pt",
                    "--output-format", "txt", "--output-dir", str(video.parent)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stabilize(video: Path):
    """The phone's camera stabilizes in the Camera app, not in Safari (no control from a web page, 2026-10-24), so the Mac
    does it after the take: a clean constant-rate copy, vidstab's two passes, take-<stamp>-stab.mp4 beside the raw take.
    vidstabdetect keeps its defaults: with shakiness/accuracy set, ffmpeg 8's libvidstab writes a .trf the transform
    pass cannot parse ("Cannot parse localmotion"). About 3× real time, single core. State in the .json: stab = working | done | failed: …"""
    out = video.with_name(video.stem + "-stab.mp4")
    clean, trf = video.with_name("." + video.stem + ".clean.mp4"), video.with_name("." + video.stem + ".trf")
    note(video, stab="working")
    try:
        steps = [["ffmpeg", "-v", "error", "-y", "-i", str(video), "-r", "30", "-fps_mode", "cfr", "-pix_fmt", "yuv420p", "-color_range", "tv",
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "copy", str(clean)],
                 ["ffmpeg", "-v", "error", "-y", "-i", str(clean), "-vf", "vidstabdetect=result=%s" % trf, "-f", "null", "-"],
                 ["ffmpeg", "-v", "error", "-y", "-i", str(clean), "-vf", "vidstabtransform=input=%s:smoothing=30:zoom=3:optzoom=1:interpol=bicubic,unsharp=5:5:0.4:3:3:0" % trf,
                  "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "copy", "-movflags", "+faststart", str(out)]]
        for cmd in steps:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
            if r.returncode:
                raise RuntimeError(r.stderr.strip()[-300:])
        note(video, stab="done")
        print("STAB", out, out.stat().st_size, flush=True)
    except Exception as e:
        note(video, stab="failed: %s" % e)
        print("STAB FAIL", video, e, flush=True)
    finally:
        for f in (clean, trf):
            try:
                f.unlink()
            except Exception:
                pass


def close_take(part: Path, ext="mp4", secs=0.0, chunks=None, script="", adopted=False):
    """.part -> take-<stamp>.<ext> + .json, then transcription and stabilization in the background."""
    stamp = part.stem.replace("take-", "")
    video = part.with_name("take-%s.%s" % (stamp, ext))
    part.rename(video)
    pr = probe(video)
    if not secs:
        try:
            secs = round(float(pr["format"]["duration"]), 1)
        except Exception:
            pass
    meta = {"script": script or part.parent.name, "stamp": stamp, "secs": secs, "chunks": chunks, "size": video.stat().st_size, "probe": pr}
    if adopted:
        meta["adopted"] = True
    video.with_suffix(".json").write_text(json.dumps(meta, indent=1))
    threading.Thread(target=transcribe, args=(video,), daemon=True).start()
    threading.Thread(target=stabilize, args=(video,), daemon=True).start()
    print("TAKE", video, meta["size"], "adopted" if adopted else "", flush=True)
    return video, meta


def adopt_orphans(wait=True):
    """A .part untouched for ORPHAN_AFTER seconds is closed as a take; the server forgets the take that held it open."""
    with LOCK:
        for tid in [k for k, t in OPEN.items() if t["path"].exists() and time.time() - t["path"].stat().st_mtime > ORPHAN_AFTER]:
            OPEN.pop(tid, None)
        open_paths = {t["path"] for t in OPEN.values()}
    done = []
    for part in TAKES.glob("*/take-*.part"):
        if part in open_paths or time.time() - part.stat().st_mtime < ORPHAN_AFTER:
            continue
        if part.stat().st_size == 0:
            part.unlink()
            continue
        video, _ = close_take(part, adopted=True)
        done.append(video)
    if wait:                                       # from the CLI: let the background work finish before exiting
        for t in threading.enumerate():
            if t is not threading.current_thread() and t.daemon:
                t.join()
    return done


def adopt_loop():
    """Under the server: orphans are looked for at start-up and then every five minutes."""
    while True:
        try:
            adopt_orphans(wait=False)
        except Exception as e:
            print("ADOPT FAIL", e, flush=True)
        time.sleep(300)


# ── the server ───────────────────────────────────────────────────────────────────────────────────────────────────────────

class Handler(SimpleHTTPRequestHandler):
    server_version = "deixa"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (datetime.now().strftime("%H:%M:%S"), fmt % args))

    def end_headers(self):
        if not getattr(self, "_cached", False):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, f: Path, cache=False):
        if not f.is_file():
            return self.send_error(404)
        data = f.read_bytes()
        self._cached = cache
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(f.suffix[1:], "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        if cache:
            self.send_header("Cache-Control", "max-age=86400")
        self.end_headers()
        self.wfile.write(data)

    def body(self, limit=64 * 1024 * 1024):
        n = int(self.headers.get("Content-Length", 0))
        if n > limit:
            raise ValueError("too large")
        chunks, left = [], n
        while left:
            c = self.rfile.read(min(1 << 20, left))
            if not c:
                break
            chunks.append(c)
            left -= len(c)
        return b"".join(chunks)

    def do_GET(self):
        u = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        name = Path(u.path).name
        if u.path in STATIC:
            return self.send_file(TOOL / STATIC[u.path])
        if u.path.startswith("/fonts/") and name.endswith(".woff2"):                 # the face of the words (fonts/README.md)
            return self.send_file(FONTS / name, cache=True)
        if u.path.startswith("/scripts/") and name.endswith((".html", ".css")):      # the rendered reading pages + their studio.css
            return self.send_file(SCRIPTS / name)
        if u.path == "/scripts":
            out = []
            for f in sorted(SCRIPTS.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True):
                out.append({"id": f.stem, "title": title_of(f.read_text(), f.stem), "mtime": int(f.stat().st_mtime)})
            return self.send_json(out)
        if u.path == "/script":
            sid = q.get("id", "")
            f = SCRIPTS / (sid + ".md")
            if not SLUG.match(sid) or not f.exists():
                return self.send_json({"error": "no such script"}, 404)
            md = f.read_text()
            return self.send_json({"id": sid, "title": title_of(md, sid), "md": md, "mtime": int(f.stat().st_mtime)})
        if u.path == "/takes":
            sid = q.get("script", "")
            d = TAKES / sid
            out = []
            if SLUG.match(sid) and d.is_dir():
                videos = [p for p in list(d.glob("take-*.mp4")) + list(d.glob("take-*.webm")) if not p.stem.endswith("-stab")]
                for v in sorted(videos, reverse=True):
                    meta = {}
                    m = v.with_suffix(".json")
                    if m.exists():
                        try:
                            meta = json.loads(m.read_text())
                        except Exception:
                            pass
                    t = v.with_suffix(".txt")
                    out.append({"name": v.name, "secs": meta.get("secs"), "size": v.stat().st_size, "stab": meta.get("stab"),
                                "adopted": meta.get("adopted", False), "text": t.read_text().strip() if t.exists() else None})
            return self.send_json(out)
        if u.path == "/oraculo.json":
            if not (CERT.exists() and KEY.exists()):
                return self.send_json({"hue": "warn", "why": "no certificate", "acts": []})
            hot = [t for t in OPEN.values() if time.time() - t["t0"] < 3600]
            return self.send_json({"hue": "busy" if hot else "plain", "why": "recording" if hot else "", "acts": []})
        self.send_error(404)

    def do_POST(self):
        u = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/log":
                line = self.body(64 * 1024).decode(errors="replace")[:2000]
                TAKES.mkdir(exist_ok=True)
                with open(TAKES / "log.txt", "a") as f:
                    f.write("%s %s %s\n" % (datetime.now().isoformat(timespec="seconds"), self.client_address[0], line))
                print("PHONE", line, flush=True)
                return self.send_json({"ok": True})
            if u.path == "/script":
                sid = q.get("id", "")
                if not SLUG.match(sid):
                    return self.send_json({"error": "bad id"}, 400)
                md = self.body(1024 * 1024).decode()
                f = SCRIPTS / (sid + ".md")
                f.write_text(md)
                if RENDER.exists():
                    subprocess.Popen([sys.executable, str(RENDER), str(f)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self.send_json({"ok": True, "mtime": int(f.stat().st_mtime)})
            if u.path == "/take/start":
                sid = q.get("script", "")
                if not SLUG.match(sid):
                    sid = "loose"
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                d = TAKES / sid
                d.mkdir(parents=True, exist_ok=True)
                tid = "%s-%s" % (sid, stamp)
                with LOCK:
                    OPEN[tid] = {"path": d / ("take-%s.part" % stamp), "seq": 0, "script": sid, "stamp": stamp, "t0": time.time()}
                OPEN[tid]["path"].write_bytes(b"")
                return self.send_json({"id": tid})
            if u.path == "/take/chunk":
                tid, seq = q.get("id", ""), int(q.get("seq", "-1"))
                t = OPEN.get(tid)
                if not t:
                    return self.send_json({"error": "no such take"}, 404)
                data = self.body()
                with LOCK:
                    if seq < t["seq"]:
                        return self.send_json({"ok": True, "dup": True})     # a retry of a slice already written
                    if seq != t["seq"]:
                        return self.send_json({"error": "out of order", "want": t["seq"]}, 409)
                    with open(t["path"], "ab") as f:
                        f.write(data)
                    t["seq"] += 1
                return self.send_json({"ok": True, "seq": t["seq"]})
            if u.path == "/take/end":
                tid = q.get("id", "")
                with LOCK:
                    t = OPEN.pop(tid, None)
                if not t:
                    return self.send_json({"error": "no such take"}, 404)
                ext = "webm" if q.get("ext") == "webm" else "mp4"
                video, meta = close_take(t["path"], ext=ext, secs=float(q.get("secs", 0) or 0), chunks=t["seq"], script=t["script"])
                return self.send_json({"ok": True, "name": video.name, "size": meta["size"]})
        except Exception as e:
            return self.send_json({"error": str(e)}, 500)
        self.send_error(404)


def main():
    ap = argparse.ArgumentParser(description="deixa, the cue card under the lens")
    ap.add_argument("--port", type=int, default=8884)
    ap.add_argument("--stab", metavar="TAKE.mp4", help="stabilize one take by hand and exit")
    ap.add_argument("--transcribe", metavar="TAKE.mp4", help="transcribe one take by hand and exit")
    ap.add_argument("--adopt", action="store_true", help="close every orphan .part and exit")
    a = ap.parse_args()
    if a.stab:
        return stabilize(Path(a.stab).resolve())
    if a.transcribe:
        return transcribe(Path(a.transcribe).resolve())
    if a.adopt:
        for v in adopt_orphans():
            print("adopted", v)
        return
    SCRIPTS.mkdir(exist_ok=True)
    TAKES.mkdir(exist_ok=True)
    threading.Thread(target=adopt_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), Handler)
    if CERT.exists() and KEY.exists():
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(CERT), str(KEY))
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        print("deixa on https://edsons-macbook-pro.local:%d/" % a.port, flush=True)
    else:
        print("deixa: no certificate in %s, plain http (the camera will not open on the phone)" % CERT_DIR, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
