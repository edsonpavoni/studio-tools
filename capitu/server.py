#!/usr/bin/env python3
"""capitu's server: http://edsons-macbook-pro.local:8885 (the bench). Standard library only.
    python3 server.py [--port 8885]
Routes
    GET  /                          the page (index.html, app.js, worker.js, engines/, materials.json)
    GET  /file/<path under 0000 AI> read-only door to the studio's files (a sim.json, a choreography, an engine); CORS open
    GET  /api/sims                  the registry (sims.json) with each sim's name, project and phase
    GET  /api/sim?id=               one sim: {id, path, sim}
    POST /api/sim   {id, sim}       writes <path>/sim.json (the page keeps a what-if, or changes the phase)
    POST /api/chat  {id, text, png} a line into the capitu session's inbox ([capitu chat · <id>] …), the PNG saved beside the sim
"""
import http.server, json, os, pathlib, socket, sys, time, urllib.parse, uuid
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "oraculo")); from both import BothMixin  # http + https on one port (2026-10-27)

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # …/0000 AI
REG = HERE / "sims.json"


def registry():
    try:
        return json.loads(REG.read_text())
    except Exception:
        return {"sims": []}


def sim_row(sid):
    return next((s for s in registry().get("sims", []) if s.get("id") == sid), None)


def notify_session(content):
    """One line into the capitu session's inbox socket: ~/.cache/capitu/session.sock names it; else a live session named 'capitu'."""
    cands = []
    hint = pathlib.Path.home() / ".cache" / "capitu" / "session.sock"
    if hint.is_file():
        cands.append(hint.read_text().strip())
    for sp in sorted((pathlib.Path.home() / ".claude" / "sessions").glob("*.json")):
        try:
            d = json.loads(sp.read_text())
            if d.get("kind") == "interactive" and d.get("name") == "capitu" and d.get("messagingSocketPath"):
                cands.append(d["messagingSocketPath"])
        except Exception:
            pass
    line = json.dumps({"type": "user", "message": {"content": content}, "from": "capitu", "msg_id": str(uuid.uuid4()), "priority": "next"}) + "\n"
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
    return False, "no capitu session reachable"


class Server(BothMixin, http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(HERE), **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        p = urllib.parse.urlparse(getattr(self, "path", "") or "").path
        if p.startswith("/api/") or p.startswith("/file/") or p.startswith("/engines/"):
            self.send_header("Access-Control-Allow-Origin", "*")
        if p.endswith((".js", ".html", ".json")) or p == "/" or p.endswith("/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(data))); self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); path, q = u.path, urllib.parse.parse_qs(u.query)
        if path.startswith("/file/"):
            rel = urllib.parse.unquote(path[6:])
            f = (ROOT / rel).resolve()
            if ".." in rel or not str(f).startswith(str(ROOT)) or not f.is_file():
                self.send_error(404); return
            ctype = {".json": "application/json", ".js": "application/javascript", ".md": "text/plain", ".txt": "text/plain", ".html": "text/html",
                     ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png"}.get(f.suffix, "application/octet-stream")   # .html: rendered reports open in place
            data = f.read_bytes()
            self.send_response(200); self.send_header("Content-Type", ctype + "; charset=utf-8"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
        if path == "/api/sims":
            out = []
            for s in registry().get("sims", []):
                sj = ROOT / s["path"] / "sim.json"
                try:
                    d = json.loads(sj.read_text()); out.append({**s, "name": d.get("name", s["id"]), "phase": d.get("phase", "idea"), "project": d.get("project_name", s.get("project"))})
                except Exception:
                    out.append({**s, "missing": True})
            self.send_json({"sims": out}); return
        if path == "/api/sim":
            s = sim_row((q.get("id") or [""])[0])
            if not s: self.send_json({"error": "unknown sim"}, 404); return
            try:
                self.send_json({"id": s["id"], "path": s["path"], "sim": json.loads((ROOT / s["path"] / "sim.json").read_text())})
            except Exception as e:
                self.send_json({"error": str(e)}, 500)
            return
        if path == "/oraculo.json":
            self.send_json({"hue": "plain", "what": "the bench"}); return
        super().do_GET()

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/sim":
            b = self.body(); s = sim_row(b.get("id", ""))
            if not s or not isinstance(b.get("sim"), dict): self.send_json({"error": "unknown sim"}, 404); return
            f = ROOT / s["path"] / "sim.json"
            f.write_text(json.dumps(b["sim"], indent=2, ensure_ascii=False) + "\n")
            self.send_json({"ok": True, "at": time.strftime("%Y-%m-%d %H:%M")}); return
        if path == "/api/timelines":   # the LIVE keyframe timelines out of the browser's storage, to a file beside the band bench (Edson presses the button)
            b = self.body(); tl = b.get("timelines")
            if not isinstance(tl, dict) or not tl: self.send_json({"error": "no timelines"}, 400); return
            d = ROOT / "artworks/sunrise-sunset/band-bench/capitu-timelines"; d.mkdir(parents=True, exist_ok=True)
            doc = {"saved": time.strftime("%Y-%m-%d %H:%M:%S"), "source": "capitu LIVE keyframes (browser storage)", "units": "board payout degrees (A = core A, B = minus core B), time in seconds",
                   "zero": "whichever zero was in force when each key was set (the page does not record it)", "map": b.get("map"), "speed_ceiling_dps": b.get("ceiling"),
                   "timelines": [dict(t, name=t.get("name") or n) for n, t in tl.items()]}
            txt = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
            f = d / (time.strftime("%Y-%m-%d_%H-%M-%S") + ".json"); f.write_text(txt); (d / "latest.json").write_text(txt)
            self.send_json({"ok": True, "file": str(f.relative_to(ROOT)), "count": len(doc["timelines"])}); return
        if path == "/api/chat":
            b = self.body(); s = sim_row(b.get("id", "")); text = (b.get("text") or "").strip()
            note = ""
            if s and b.get("png"):
                import base64
                d = ROOT / s["path"] / "chat"; d.mkdir(exist_ok=True)
                fn = d / (time.strftime("%Y-%m-%d_%H-%M-%S") + ".png")
                fn.write_bytes(base64.b64decode(b["png"].split(",", 1)[-1])); note = " · picture: " + str(fn.relative_to(ROOT))
            ok, where = notify_session("[capitu chat · %s] %s%s" % (b.get("id", "?"), text, note))
            self.send_json({"ok": ok, "where": where}); return
        self.send_error(404)


def main():
    port = 8885
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    print("capitu on http://edsons-macbook-pro.local:%d" % port, flush=True)
    Server(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
