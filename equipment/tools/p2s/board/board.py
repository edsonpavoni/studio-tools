#!/usr/bin/env python3
"""Print board: one page on http://127.0.0.1:8871 showing the current print and the next one.

Run with ~/.venvs/bambu/bin/python (it can ask the printer for a status when no watch is running).
It reads board/current.json, board/next.json and board/live.json, which p2s.py and plate.py write.
It shows only saved camera frames and slicer renders; the camera URL and access code never reach it.
"""
import json, os, secrets, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import pathlib as _p; sys.path.insert(0, str(_p.Path(__file__).resolve().parents[4] / "oraculo")); from both import BothServer  # http + https on one port (2026-10-27)
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent
sys.path.insert(0, str(TOOL))
import p2s  # noqa: E402

PORT = 8871
VENV = os.path.expanduser("~/.venvs/bambu/bin/python")   # the board itself runs on plain python3, without paho
GO = HERE / "go.json"          # the GO button's hand-off: the session's Monitor picks it up and runs send + watch
_arm = {}                      # nonce → (file, sliced, expiry): the first tap, valid 60 s
SERVE_DIRS = (TOOL / "slices", TOOL / "snaps")
TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
_poll = {"t": 0.0, "busy": False}
PEEK_S = 20                    # a fresh camera still every 20 s while a page is open and the printer prints (Edson 21:05:
_peek = {"t": 0.0, "busy": False, "seen": 0.0, "path": None}   # "some images, like the raio printing page"); not espia, not saved for history


def load(name):
    try:
        return json.loads((HERE / name).read_text())
    except Exception:
        return None


def venv(code, timeout=40):
    """run p2s code in the bambu venv (paho, ffmpeg); returns (ok, last line)"""
    try:
        r = subprocess.run([VENV, "-c", f"import sys; sys.path.insert(0, {str(TOOL)!r}); import p2s; {code}"],
                           cwd=TOOL, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout.strip() or r.stderr.strip()).splitlines()
        if r.returncode:
            (HERE / "venv.log").write_text(time.strftime("%H:%M:%S ") + r.stderr[-2000:])
        return r.returncode == 0, out[-1] if out else ""
    except Exception as e:
        (HERE / "venv.log").write_text(time.strftime("%H:%M:%S ") + repr(e))
        return False, str(e)


def refresh_live():
    """No watch is writing live.json: ask the printer once (at most every 60 s)."""
    try:
        venv("p2s.board_live(p2s.report())")
    except BaseException:
        pass
    finally:
        _poll["busy"] = False


def peek():
    """one still into snaps/live/, the last three kept"""
    try:
        d = TOOL / "snaps" / "live"
        d.mkdir(parents=True, exist_ok=True)
        out = d / time.strftime("%H-%M-%S.jpg")
        ok, _ = venv(f"p2s.snap({str(out)!r})", timeout=30)
        if ok and out.exists():
            _peek.update(path=str(out.relative_to(TOOL)), t=time.time())
            for old in sorted(d.glob("*.jpg"), key=lambda f: f.stat().st_mtime)[:-3]:
                old.unlink(missing_ok=True)
    except BaseException:
        pass
    finally:
        _peek["busy"] = False


def data():
    live = load("live.json") or {}
    if live.get("state") in ("RUNNING", "PREPARE", "SLICING") and time.time() - _peek["t"] > PEEK_S and not _peek["busy"]:
        _peek["busy"] = True
        threading.Thread(target=peek, daemon=True).start()
    age = time.time() - live.get("epoch", 0)
    if age > 90 and time.time() - _poll["t"] > 60 and not _poll["busy"]:
        _poll.update(t=time.time(), busy=True)
        threading.Thread(target=refresh_live, daemon=True).start()
    try:
        fits = json.loads((TOOL / "dfm" / "fits.json").read_text())
    except Exception:
        fits = {}
    cur = load("current.json") or {}
    frames = []
    if cur.get("status") == "printing" and live.get("snap"):
        d = (TOOL / live["snap"]).parent
        frames = [str(f.relative_to(TOOL)) for f in sorted(d.glob("*_layer*.jpg")) if not f.stem.endswith("_look")][-12:]
    return {"current": cur, "next": load("next.json"), "live": live, "live_age": round(age), "fits": fits,
            "history": (load("history.json") or [])[:5], "go": load("go.json"), "frames": frames,
            "peek": _peek["path"] if time.time() - _peek["t"] < 120 else None, "peek_time": time.strftime("%H:%M:%S", time.localtime(_peek["t"]))}


def idle_now():
    """the printer's state, fresh: live.json if a watch wrote it in the last 30 s, else ask"""
    live = load("live.json") or {}
    if time.time() - live.get("epoch", 0) > 30:
        venv("p2s.board_live(p2s.report())")
        live = load("live.json") or {}
    return live.get("state"), live.get("state") in p2s.IDLE_STATES


def go_check(body):
    """the press must name the plate on the board now, and the printer must be free"""
    n = load("next.json") or {}
    if not n.get("file"):
        return "nothing is waiting"
    if body.get("file") != n.get("file") or body.get("sliced") != n.get("sliced"):
        return "the plate changed since this page drew it; look again"
    if any(c.get("level") == "fail" for c in n.get("checks", [])):
        return "a check fails on this plate"
    g = load("go.json") or {}
    if g.get("file") == n["file"] and g.get("state") in ("waiting", "sending"):
        return "go already given for this plate"
    state, idle = idle_now()
    if not idle:
        return f"the printer is {state or 'not answering'}"
    return None


def bed_photo():
    out = TOOL / "snaps" / "bed" / time.strftime("%Y-%m-%d_%H-%M-%S.jpg")
    ok, line = venv(f"print(p2s.snap({str(out)!r}))", timeout=40)
    return str(out.relative_to(TOOL)) if ok and out.exists() else None


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/studio.css":
            return self.send(200, (HERE / "studio.css").read_bytes(), "text/css; charset=utf-8")
        if path == "/motion.js":   # jeitinho's gestures, placed beside studio.css by transmute.py sync (2026-10-23)
            return self.send(200, (HERE / "motion.js").read_bytes(), "text/javascript; charset=utf-8")
        if path == "/icon-180.png":
            return self.send(200, (HERE / "icon-180.png").read_bytes(), "image/png")
        if path == "/manifest.webmanifest":
            return self.send(200, (HERE / "manifest.webmanifest").read_bytes(), "application/manifest+json")
        if path == "/data":
            return self.send(200, json.dumps(data()).encode(), "application/json")
        if path.startswith("/f/"):
            f = (TOOL / path[3:].replace("%20", " ")).resolve()
            if f.suffix.lower() in TYPES and f.exists() and any(d in f.parents for d in SERVE_DIRS):
                return self.send(200, f.read_bytes(), TYPES[f.suffix.lower()])
        self.send(404, b"not found", "text/plain")

    def do_POST(self):
        # The GO button is Edson's go (2026-10-22 02:23). Sessions never call these endpoints.
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except Exception:
            body = {}
        j = lambda code, d: self.send(code, json.dumps(d).encode(), "application/json")
        path = self.path.split("?")[0]
        if path == "/api/arm":            # first tap: check, take a photo of the bed, hand back a nonce
            why = go_check(body)
            if why:
                return j(409, {"why": why})
            photo = bed_photo()
            nonce = secrets.token_hex(8)
            _arm.clear()
            _arm[nonce] = (body["file"], body["sliced"], time.time() + 60)
            return j(200, {"nonce": nonce, "photo": photo, "time": time.strftime("%H:%M:%S")})
        if path == "/api/go":             # second tap: "the bed is clear, go"
            a = _arm.pop(body.get("nonce"), None)
            if not a or a[2] < time.time() or (a[0], a[1]) != (body.get("file"), body.get("sliced")):
                return j(409, {"why": "the first tap ran out; tap go again"})
            why = go_check(body)
            if why:
                return j(409, {"why": why})
            n = load("next.json")
            p2s.board_write("go.json", {"file": n["file"], "sliced": n["sliced"], "slot": n.get("slot"), "name": n.get("name"),
                                        "time": time.strftime("%H:%M:%S"), "epoch": time.time(), "state": "waiting",
                                        "bed_photo": body.get("photo")})
            return j(200, {"ok": True})
        if path in ("/api/pause", "/api/resume"):   # stop means pause (Edson): there is no cancel on this page
            ok, line = venv(f"p2s.control({path[5:]!r})", timeout=20)
            return j(200 if ok else 500, {"ok": ok, "line": line})
        j(404, {"why": "not found"})


if __name__ == "__main__":
    BothServer(("0.0.0.0", PORT), H).serve_forever()   # 0.0.0.0 for the iPad hub (2026-10-21)
