"""voice-fast speaker: keeps the Oracle voice warm and streams it. 127.0.0.1:17495, run by Oraculo's runner with
Voicebox's venv python (read-only use). Plays nothing itself: oracle_say.py pulls the stream and plays it.
  GET  /health            {"ok": true}
  POST /stream {"text"}   raw PCM, float32 little-endian, 24 kHz mono, sentence after sentence as it is made"""
import json, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from speaker_core import Speaker

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 17495
GEN = threading.Lock()  # one generation at a time on the GPU
sp = None


def log(m):
    print(time.strftime("%F %T"), m, flush=True)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"  # body ends when the connection closes: no length needed for a stream

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/health"):
            b = json.dumps({"ok": sp is not None}).encode()
            self.send_response(200 if sp else 503)
            self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.path.startswith("/stream") or sp is None:
            return self.send_error(404 if sp else 503)
        text = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}").get("text", "")
        parts = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream"); self.end_headers()
        t0 = time.time()
        with GEN:
            try:
                for s in parts:
                    for c in sp.chunks(s):
                        self.wfile.write(c.tobytes()); self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                log("client left (cut off): %s" % text[:60]); return
            except Exception as e:
                log("error %r: %s" % (e, text[:60])); return
        log("said in %.1fs: %s" % (time.time() - t0, text[:60]))


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    log("loading the Oracle voice…")
    sp = Speaker()
    log("ready on %d" % PORT)
    threading.Event().wait()
