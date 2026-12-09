#!/usr/bin/env python3
"""
server.py — serve the trilha (hand-routing) UI to the iPad.

Always on (Oraculo, studio/oraculo, keeps it running on port 8481):

    python3 server.py --port 8481

serves whatever board the file `current-board` (beside this script) points at, and
re-reads that pointer on every request, so a board is switched without a restart:

    python3 server.py /path/to/board/dist/index/circuit.json

writes the pointer, adds the board to `recent-boards.json`, and, if a server already
answers on the port, just says so and exits (the iPad shows the new board on its next
load). Without a running server it serves the board itself, as it always did.
With no board set, the page lists the recent boards to tap.

Every save writes board.handroute NEXT TO the circuit.json (strokes + component
moves), which is where the board job (boardjob.py, for raio) and the checks look.

A legacy traces.json (pre-2026-08-25 boards) is read if no .handroute file exists
yet; the first save migrates it. Pure standard library, no installs. Saves are
atomic and every save also writes a timestamped copy under handroute-history/ so
a slip of the Pencil can't destroy an afternoon of drawing. One server per port,
one board at a time: two clients on one drawing overwrite each other.
"""

import html
import http.server
import json
import versions
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import netmap
import shapes3d
import verify

VERSION = "0.2"          # 2026-10-22, the SMD day; CHANGELOG.md
HERE = os.path.dirname(os.path.abspath(__file__))
POINTER = os.path.join(HERE, "current-board")
RECENTS = os.path.join(HERE, "recent-boards.json")
DEFAULT_PORT = 8481


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def local_name():
    n = socket.gethostname().lower()
    return n if n.endswith(".local") else n + ".local"


# ------------------------------------------------------------------ the pointer

def read_pointer():
    # TRILHA_BOARD pins a test server to one circuit.json without touching the
    # pointer the iPad's server reads (2026-10-22, for testing beside the live one).
    if os.environ.get("TRILHA_BOARD"):
        return os.environ["TRILHA_BOARD"]
    try:
        p = open(POINTER).read().strip()
    except OSError:
        return None
    return p or None


def read_recents():
    try:
        r = json.load(open(RECENTS))
        return r if isinstance(r, list) else []
    except (OSError, ValueError):
        return []


def project_name(cj_path):
    """Name the board after the PROJECT, walking up past the build folders. A file
    called "index" or "dist" is unrecognisable in a Downloads list a
    week later; "pcb-v3" is the board you cut."""
    base, proj = "board", os.path.dirname(cj_path)
    d = os.path.dirname(cj_path)
    while d and d != "/":
        nm = os.path.basename(d)
        if nm and nm.lower() not in ("index", "dist", "build", "out", "output"):
            base, proj = nm, d
            break
        d = os.path.dirname(d)
    return base, proj


def set_pointer(cj_path):
    cj_path = os.path.abspath(cj_path)
    if not os.path.isfile(cj_path) or not cj_path.endswith(".json"):
        raise FileNotFoundError("not a circuit.json: %s" % cj_path)
    tmp = POINTER + ".tmp"
    open(tmp, "w").write(cj_path + "\n")
    os.replace(tmp, POINTER)
    name, _ = project_name(cj_path)
    rec = [r for r in read_recents() if r.get("path") != cj_path]
    rec.insert(0, {"path": cj_path, "project": name, "opened": time.time()})
    tmp = RECENTS + ".tmp"
    json.dump(rec[:12], open(tmp, "w"), indent=1)
    os.replace(tmp, RECENTS)
    return cj_path


# ------------------------------------------------------------------ a board

class Board:
    def __init__(self, cj_path):
        self.cj_path = cj_path
        self.mtime = os.stat(cj_path).st_mtime
        d = os.path.dirname(cj_path)
        self.out_path = os.path.join(d, "board.handroute")
        self.legacy_path = os.path.join(d, "traces.json")
        self.hist_dir = os.path.join(d, "handroute-history")
        self.hist_last = 0.0
        self.base_name, self.proj_dir = project_name(cj_path)
        # What each net actually carries, if the board says so. Optional file, and it
        # lives beside the SOURCE (next to circuit.json, else the project dir found
        # above) rather than in dist/, which a rebuild wipes. Re-read on every /board
        # so you can rename a signal and just refresh the page.
        self.sig_dirs = [d, self.proj_dir]
        self.board = netmap.extract(cj_path)
        # the ghost as read: payload() judges it against the drawing's moves each time,
        # so a move undone brings the ghost back instead of leaving it stale for good
        self._ghost0, self._auto0 = self.board.get("ghost") or {}, self.board.get("auto") or []
        self.board["min_gap"] = 0.271          # the laser reliably separates 0.271 mm or more (Edson, 2026-11-05): the least gap between copper of different nets
        self.board["default_width"] = 0.5
        # GND is a net like any other: it appears in the checklist, its ghost shows,
        # and completeness is required. Only the converter's --moat mode treats GND
        # as a pour, and that decision belongs there, not here. (Edson, 2026-08-22:
        # the board is the full-clear style, GND is drawn by hand.)
        self.board["pour_net"] = None
        self.board["project"] = self.base_name
        self.board["path"] = cj_path

    def stale(self):
        try:
            return os.stat(self.cj_path).st_mtime != self.mtime
        except OSError:
            return True

    def load_signals(self):
        empty = {"nets": {}, "pins": {}, "polarity": {}, "pins_legend": ""}
        for d0 in self.sig_dirs:
            f = os.path.join(d0, "signals.json")
            if os.path.exists(f):
                try:
                    raw = json.load(open(f))
                    return {"nets": raw.get("nets") or {},
                            "pins": raw.get("pins") or {},
                            "polarity": raw.get("polarity") or {},
                            "pins_legend": raw.get("pins_legend") or ""}
                except Exception as e:
                    print("signals.json ignored (%s): %s" % (f, e))
                    return empty
        return empty

    def payload(self):
        self.board["signals"] = self.load_signals()   # re-read: edit the file, refresh the page
        # a part's face can be overridden in the drawing ({"faces": {"J1": "copper"}});
        # re-read like signals, so the override shows on the next load
        try:
            faces = json.loads(self.traces()).get("faces") or {}
        except ValueError:
            faces = {}
        for c in self.board.get("comps", []):
            c.setdefault("face_auto", c.get("face"))
            c["face"] = faces.get(c["name"]) or c["face_auto"]
        # the plane: a net left standing as copper (board.handroute "plane": "GND"). The
        # page treats it as the pour (no ghost, no checklist row) and the burn session's
        # minimal-isolation mode follows it. Edson, 2026-10-22, with the placer.
        d = self.drawing()
        plane = d.get("plane")
        self.board["pour_net"] = plane if plane in self.board.get("nets", {}) else None
        # the ghost was made for one placement: if the parts have moved since, it is stale
        # and its lines are not shown (the page remakes it)
        g = self._ghost0
        if g.get("state") == "fresh" and g.get("moves_hash") != netmap.moves_hash(d.get("moves") or {}):
            self.board["ghost"] = dict(g, state="stale", jumpers=[])
            self.board["auto"] = []         # a fresh ghost is where the auto lines came from
        else:
            self.board["ghost"], self.board["auto"] = g, self._auto0
        return self.board

    def drawing(self):
        try:
            return json.loads(self.traces())
        except ValueError:
            return {}

    def checks(self):
        """The SMD rules (verify.check_smd) on the drawing as saved: moves, the
        drawn board's keep-outs and the face overrides all applied, exactly as the
        converter will see them."""
        try:
            d = json.loads(self.traces())
        except ValueError:
            d = {}
        bd = netmap.extract(self.cj_path, moves=d.get("moves") or {},
                            board=d.get("board") or {}, faces=d.get("faces") or {})
        return {"ok": True, "smd": verify.check_smd(bd, d.get("strokes") or [],
                                                     min_gap=0.171),      # SMD pad pitch keeps its own floor; 0.271 is the trace rule
                "keepouts": bd["keepouts"]}

    def verify_full(self, d=None, envelope=True):
        """THE CHECK (Edson 2026-11-05): verify.full_check on a drawing, READ-ONLY. d = a drawing dict
        ({strokes, moves, faces, board}) as the page sends it, or None = the drawing as saved. Nothing is
        written: not the drawing, not the history. The rule gap is the design 0.3 mm (rows under the
        converter's 0.171 floor are marked fail, the others warn). Plus the 3D bodies at 0.5 mm."""
        t0 = time.time()
        if d is None:
            try:
                d = json.loads(self.traces())
            except ValueError:
                d = {}
        moves = d.get("moves") or {}
        bd = netmap.extract(self.cj_path, moves=moves, board=d.get("board") or {}, faces=d.get("faces") or {})
        bd["pour_net"] = None
        strokes = d.get("strokes") or []
        floor = self.board["min_gap"]
        r = verify.full_check(bd, strokes, outline=bd.get("outline"), holes=bd.get("holes"), min_gap=0.271)
        for g in r["gaps"]:
            g["level"] = "fail" if g["mm"] < floor else "warn"
        r["floor"], r["rule"] = floor, 0.271
        r["ok"] = not (r["counts"]["open"] or r["shorts"] or r["board"] or any(g["level"] == "fail" for g in r["gaps"]))
        r["warn"] = sum(1 for g in r["gaps"] if g["level"] == "warn")
        r["envelope"] = []
        if envelope:
            try:
                r["envelope"] = envelope_check(self, moves, faces=d.get("faces") or {})
            except Exception as e:
                r["envelope_error"] = str(e)[:200]
        r["ok"] = r["ok"] and not r["envelope"]
        if envelope:      # the full Check only (the live check stays light): what raio's recipe floors say, informational
            try:
                import boardjob
                r["recipe"] = boardjob.light_warnings(self.cj_path, bd, strokes)
            except Exception as e:
                r["recipe"] = []
                r["recipe_error"] = str(e)[:160]
        r["secs"] = round(time.time() - t0, 3)
        return r

    def boardjob(self, name=None, drop=False):
        """The raio board job (studio/raio/BOARD-PROTOCOL.md) of the drawing AS SAVED. READ-ONLY on the drawing: it
        writes <project>/cut/<name>.board.json and, only when drop is true (Edson's explicit go in the page),
        copies that file into raio's inbox. Refuses, with the reasons, when the check is not clean."""
        import boardjob
        d = json.loads(self.traces() or b"{}")
        base, proj = project_name(self.cj_path)
        name = boardjob._safe_name(name or "%s-%s" % (base, time.strftime("%Y-%m-%d")))
        env = None
        try:
            env = envelope_check(self, d.get("moves") or {}, faces=d.get("faces") or {})
        except Exception:
            env = None
        res = boardjob.build(self.cj_path, d, name, envelope=env)
        out = {"ok": res["ok"], "name": name, "reasons": res["reasons"], "check": res["check"],
               "warnings": res["warnings"], "summary": res["summary"], "dropped": False}
        if res["ok"]:
            bad = boardjob.validate(res["job"])
            if bad:
                out.update(ok=False, reasons=["job does not match the protocol: " + "; ".join(bad)])
                return out
            path = boardjob.write(res["job"], os.path.join(proj, "cut", name + ".board.json"))
            out["path"] = path
            if drop:
                out["dropped_to"] = boardjob.drop(path)
                out["dropped"] = True
        return out

    def traces(self):
        for p in (self.out_path, self.legacy_path):
            if os.path.exists(p):
                return open(p, "rb").read()
        return json.dumps({"strokes": []}).encode()

    def stroke_count(self):
        try:
            return len(json.loads(self.traces()).get("strokes", []))
        except ValueError:
            return 0

    def save(self, data, parsed):
        # One save at a time: the autosave, its heartbeat, /place and /autoroute arrive on
        # separate threads and share the .tmp name and the read-merge-write below.
        with _save_lock:
            # The UI autosaves every stroke; a history snapshot per save would bury the
            # folder. At most one snapshot per minute still recovers any slip of the
            # Pencil, and the live file is always current. The snapshot is the drawing as
            # it was BEFORE this save, so /place and /autoroute (which force one) can be
            # undone from the folder; the very first save snapshots what it writes.
            now = time.time()
            if now - self.hist_last > 60:
                self.hist_last = now
                os.makedirs(self.hist_dir, exist_ok=True)
                stamp = time.strftime("%Y%m%d-%H%M%S")
                prev = next((p for p in (self.out_path, self.legacy_path) if os.path.exists(p)), None)
                open(os.path.join(self.hist_dir, "board-%s.handroute" % stamp), "wb").write(
                    open(prev, "rb").read() if prev else data)
            # board choices the page may not carry (the plane, set by the placer) survive a
            # save that omits them: a drawing is never narrowed by a client that knows less
            try:
                old = json.loads(open(self.out_path).read()) if os.path.exists(self.out_path) else {}
            except ValueError:
                old = {}
            for k in ("plane", "faces"):
                if k not in parsed and k in old:
                    parsed[k] = old[k]
            data = json.dumps(parsed).encode()
            tmp = self.out_path + ".tmp"
            open(tmp, "wb").write(data)
            os.replace(tmp, self.out_path)
        return {"ok": True, "strokes": len(parsed["strokes"]),
                "moves": len(parsed.get("moves", {}))}

    def export(self, query):
        """The drawing itself, as a download (kind=handroute). LightBurn is retired (2026-11-05): there is no laser file
        built here any more; the laser route is the board job (boardjob.py -> studio/raio).
        Returns (status, body, content-type, filename)."""
        kind = query.get("kind", ["handroute"])[0]
        if kind == "handroute":
            path = self.out_path if os.path.exists(self.out_path) else self.legacy_path
            if not os.path.exists(path):
                return 404, json.dumps({"ok": False, "log": "nothing drawn yet"}), "application/json", None
            return 200, open(path, "rb").read(), "application/json", "%s.handroute" % self.base_name
        return 410, json.dumps({"ok": False, "log": "gone: LightBurn is retired. The laser route is the board job "
                                "(POST /boardjob, raio's inbox)."}), "application/json", None


_cache = {"path": None, "board": None, "error": None}
_save_lock = threading.RLock()     # re-entrant: /save holds it around Board.save (versions fork)


# The board job's copper union, the envelope and the search need numpy and shapely; the interpreter the runner starts
# this server with may not have them (Homebrew 3.14 does not, 2026-10-22). ~/.venvs/trilha carries them and is used
# when present.
_VENV_PY = os.path.expanduser("~/.venvs/trilha/bin/python")
VENV_PY = _VENV_PY if os.path.exists(_VENV_PY) else sys.executable


def current_board():
    """The board the pointer names, parsed once and re-parsed when circuit.json
    changes (a `tsci build` shows up on the next page load)."""
    p = read_pointer()
    if p is None:
        _cache.update(path=None, board=None, error=None)
        return None
    p = versions.view_path(p) or p       # a version being looked at is read from its own folder (versions.py)
    b = _cache["board"]
    if b is not None and b.cj_path == p and not b.stale():
        return b
    try:
        b = Board(p)
        _cache.update(path=p, board=b, error=None)
        return b
    except Exception as e:
        _cache.update(path=p, board=None, error="%s: %s" % (type(e).__name__, e))
        print("cannot load %s: %s" % (p, _cache["error"]))
        return None


# ------------------------------------------------------------------ the 3D bodies
# The 3D view (view3d.js) asks for the part bodies of the current board as one GLB.
# tscircuit's circuit-json-to-gltf draws them (parts3d.mjs, node, deps pinned in
# package.json, installed with `npm i --ignore-scripts`). The GLB is cached next to
# circuit.json and rebuilt when circuit.json (or parts3d.mjs) is newer. Part models
# fetched from the web (LCSC/KiCad) are cached in <project>/models3d/, beside
# signals.json, so a rebuild of dist/ doesn't lose them and the board works offline
# after the first open. Any failure is an answer, not an error: the view then shows
# honest boxes and says so.

import glob as _glob
import shutil as _shutil
import threading as _threading

_parts_lock = _threading.Lock()
_parts_fail = {}          # (cj_path, mtime) -> note, so a broken node isn't re-run per request
STATIC_3D = {"view3d.js"}
VENDOR_3D = {"three.module.min.js", "OrbitControls.js", "GLTFLoader.js", "BufferGeometryUtils.js"}


def find_node():
    """node, even when this server runs under Oraculo's runner (studio/oraculo) (launchd PATH has
    no nvm). Newest nvm node wins over nothing."""
    n = _shutil.which("node")
    if n:
        return n
    cands = sorted(_glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")),
                   key=lambda p: [int(x) if x.isdigit() else 0
                                  for x in p.split("/")[-3].lstrip("v").split(".")])
    for p in reversed(cands):
        if os.access(p, os.X_OK):
            return p
    for p in ("/opt/homebrew/bin/node", "/usr/local/bin/node"):
        if os.access(p, os.X_OK):
            return p
    return None


def plated_drills(cj_path):
    """[{x,y,d}] drill of every plated hole, design positions. /board carries the
    copper size of a pad, not its hole; the 3D board needs the hole."""
    try:
        cj = json.load(open(cj_path))
    except (OSError, ValueError):
        return []
    out = []
    for e in cj:
        if e.get("type") == "pcb_plated_hole" and e.get("hole_diameter"):
            out.append({"x": round(e["x"], 3), "y": round(e["y"], 3),
                        "d": round(e["hole_diameter"], 3)})
    return out


_ghost_lock = __import__("threading").Lock()


# ------------------------------------------------------------------ the node workers (from the trilha-fast fork, merged 2026-11-04)
# ghost and place used to be one `node ghost.mjs` / `node place.mjs` per call, one after another. Now they run
# in a pool of persistent node workers (worker.mjs): @tscircuit/core loads once per worker (≈0.4 s saved per
# ghost), and /place's candidates and a ghost's tries 2..N run at the same time on different cores. A worker
# that times out is killed and replaced; when no worker can start, the old one-shot CLI runs instead.
# TRILHA_POOL sets the size (default 8: the M4 Max has 10 performance cores, ≤8 at once barely slows each).

import atexit as _atexit
import concurrent.futures as _futures
import queue as _queue

POOL_SIZE = int(os.environ.get("TRILHA_POOL") or 8)
WORKER_LOG = os.path.join(tempfile.gettempdir(), "trilha-worker.log")


class PoolUnavailable(Exception):
    pass


class _Worker:
    def __init__(self, node):
        self.p = subprocess.Popen([node, os.path.join(HERE, "worker.mjs")], cwd=HERE, text=True, bufsize=1,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=open(WORKER_LOG, "a"))
        self.q = _queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.n = 0
        msg = self.q.get(timeout=60)          # "ready" once core and the wasm are loaded
        if not msg or msg.get("result") != "ready":
            self.kill()
            raise PoolUnavailable("worker did not start")

    def _read(self):
        for line in self.p.stdout:            # only "@@TRILHA " lines are the protocol; the rest is noise
            if line.startswith("@@TRILHA "):
                try:
                    self.q.put(json.loads(line[9:]))
                except ValueError:
                    pass
        self.q.put(None)                      # the worker died

    def call(self, cmd, opts, timeout):
        self.n += 1
        self.p.stdin.write(json.dumps({"id": self.n, "cmd": cmd, "opts": opts}) + "\n")
        self.p.stdin.flush()
        while True:
            msg = self.q.get(timeout=timeout)   # queue.Empty on timeout
            if msg is None:
                raise PoolUnavailable("worker died")
            if msg.get("id") == self.n:
                return msg

    def kill(self):
        try:
            self.p.kill()
        except OSError:
            pass


class NodePool:
    def __init__(self, size):
        self.size, self.idle, self.live, self.lock, self.all = size, _queue.Queue(), 0, threading.Lock(), []

    def _get(self):
        try:
            return self.idle.get_nowait()
        except _queue.Empty:
            pass
        with self.lock:
            grow = self.live < self.size
            if grow:
                self.live += 1
        if not grow:
            return self.idle.get()
        node = find_node()
        try:
            if not node:
                raise PoolUnavailable("no node on this Mac")
            w = _Worker(node)
        except (PoolUnavailable, OSError, _queue.Empty) as e:
            with self.lock:
                self.live -= 1
            raise PoolUnavailable(str(e))
        with self.lock:
            self.all.append(w)
        return w

    def _drop(self, w):
        w.kill()
        with self.lock:
            self.live -= 1
            if w in self.all:
                self.all.remove(w)

    def call(self, cmd, opts, timeout):
        """-> the worker's reply {ok, result | error, log}. Raises TimeoutError, PoolUnavailable."""
        w = self._get()
        try:
            msg = w.call(cmd, opts, timeout)
        except _queue.Empty:
            self._drop(w)
            raise TimeoutError("%s: timed out" % cmd)
        except (PoolUnavailable, OSError, ValueError) as e:
            self._drop(w)
            raise PoolUnavailable(str(e))
        self.idle.put(w)
        return msg

    def close(self):
        with self.lock:
            ws, self.all = self.all, []
        for w in ws:
            w.kill()


POOL = NodePool(POOL_SIZE)
_atexit.register(POOL.close)


def _cli_ghost(node, opts, timeout):
    """the one-shot fallback: `node ghost.mjs` with the same options -> the worker's reply shape"""
    tmpd = tempfile.mkdtemp(prefix="trilha-ghostcli-")
    try:
        cmd = [node, os.path.join(HERE, "ghost.mjs"), opts["cjPath"], "--tries", str(opts.get("tries", 3)),
               "--out", opts["out"], "--source-mtime", repr(opts["sourceMtime"]), "--moves-hash", opts["movesHash"],
               "--win", ",".join(str(m) for m in opts.get("win", [5, 20])) or "none"]
        if opts.get("keepouts"):
            kf = os.path.join(tmpd, "keepouts.json")
            json.dump(opts["keepouts"], open(kf, "w"))
            cmd += ["--keepouts", kf]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if r.returncode != 0:
            return {"ok": False, "error": (r.stderr or r.stdout).strip()[-400:]}
        g = json.load(open(opts["out"]))
        return {"ok": True, "result": {"line": (r.stdout.splitlines() or ["ghost made"])[0], "routed": g["routed"],
                                       "pairs": g["pairs"], "jumpers": len(g["jumpers"]), "secs": g["secs"],
                                       "try_log": g.get("try_log"), "out": opts["out"],
                                       "failed": [j["from"] + ">" + j["to"] for j in g["jumpers"]]}}
    finally:
        _shutil.rmtree(tmpd, ignore_errors=True)


def node_job(cmd, opts, timeout):
    """one ghost or place job: in a pooled worker, else the old CLI. -> reply {ok, result | error}"""
    try:
        return POOL.call(cmd, opts, timeout)
    except TimeoutError as e:
        return {"ok": False, "error": str(e)}
    except PoolUnavailable:
        node = find_node()
        if not node:
            return {"ok": False, "error": "no node on this Mac"}
        try:
            if cmd == "ghost":
                return _cli_ghost(node, opts, timeout)
            tmpd = tempfile.mkdtemp(prefix="trilha-placecli-")
            try:
                f = os.path.join(tmpd, "board.json")
                json.dump(opts["board"], open(f, "w"))
                c = [node, os.path.join(HERE, "place.mjs"), f, "--iters", str(opts["iters"]),
                     "--restarts", str(opts["restarts"]), "--seed", str(opts["seed"])] + (["--swaps"] if opts.get("swaps") else [])
                r = subprocess.run(c, capture_output=True, text=True, timeout=timeout)
                if r.returncode != 0:
                    return {"ok": False, "error": (r.stderr or r.stdout).strip()[-400:]}
                return {"ok": True, "result": json.loads(r.stdout)}
            finally:
                _shutil.rmtree(tmpd, ignore_errors=True)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "%s: timed out" % cmd}


GHOST_WIN = [5, 20]     # windowed routing: 5 mm, then 20 mm, then always the full board (ghostlib.mjs)


def _ghost_inputs(b, moves, board, tmpd, name="circuit.json"):
    """the circuit as drawn (moves applied, the one geometry) in tmpd, and the keep-outs moved with it"""
    cj = json.load(open(b.cj_path))
    netmap.apply_moves(cj, moves)
    tmp = os.path.join(tmpd, name)
    json.dump(cj, open(tmp, "w"))
    kos = netmap.extract(b.cj_path, moves=moves, board=board or {})["keepouts"]
    return tmp, kos


def ghost_job(b, moves, board, tmpd, out, tries, parallel, name="circuit.json", tag=""):
    """-> (ok, first line or error, reply result). The ghost of b with these moves, written to out.
    parallel: try 1 first, then tries 2..N at once in other workers, each putting try 1's failures first
    (with its own seed) instead of the running best's. Not parallel: tries one after another in one
    worker, exactly as ghost.mjs always ran them."""
    tmp, kos = _ghost_inputs(b, moves, board, tmpd, name)
    base = {"cjPath": tmp, "keepouts": kos, "sourceMtime": os.path.getmtime(b.cj_path),
            "movesHash": netmap.moves_hash(moves), "win": GHOST_WIN}
    if not parallel or tries <= 1:
        r = node_job("ghost", dict(base, tries=tries, out=out), 600)
        return (r["ok"], r["result"]["line"] if r["ok"] else "ghost: " + r.get("error", "failed"), r.get("result"))
    t1 = os.path.join(tmpd, "%stry1.ghost.json" % tag)
    r1 = node_job("ghost", dict(base, tries=1, out=t1), 600)
    if not r1["ok"]:
        return False, "ghost: " + r1.get("error", "failed"), None
    runs = [(r1["result"]["jumpers"], 1, t1, r1["result"])]
    if r1["result"]["jumpers"]:
        fails = r1["result"]["failed"]

        def one(t):
            o = os.path.join(tmpd, "%stry%d.ghost.json" % (tag, t))
            # try t replays the shuffles of tries 2..t-1 from the same seed: it IS the sequential try t whenever
            # try 1 was still the best by then (on rev3, 6 tries, the sequential best was try 4)
            r = node_job("ghost", dict(base, tries=1, seed=1, skipShuffles=t - 2, failedFirst=fails, out=o), 600)
            return (r["result"]["jumpers"], t, o, r["result"]) if r["ok"] else None
        with _futures.ThreadPoolExecutor(max_workers=max(1, min(tries - 1, POOL_SIZE))) as ex:
            runs += [x for x in ex.map(one, range(2, tries + 1)) if x]
    best = min(runs, key=lambda x: (x[0], x[1]))
    g = json.load(open(best[2]))
    g["tries"], g["try_log"], g["parallel_tries"] = tries, [x[3]["routed"] for x in sorted(runs, key=lambda x: x[1])], True
    g["secs"] = round(runs[0][3]["secs"] + (max(x[3]["secs"] for x in runs[1:]) if len(runs) > 1 else 0), 1)   # wall: try 1, then the slowest of the rest
    open(out, "w").write(json.dumps(g))
    line = "ghost: %d/%d pairs routed at %s/%s mm, %d need a jumper, best of %d tries (2..%d at once)" % (
        g["routed"], g["pairs"], g["width"], g["clearance"], len(g["jumpers"]), tries, tries)
    return True, line, best[3]


# The ghost engines (from the trilha-fastroute fork, merged 2026-11-04). "krt" is ghostlib.mjs in the node
# pool (one pair at a time, the trilha-fast path above); the others are Specctra routers run as separate
# programs by fastghost.py (GPL stays out of trilha's code: a .dsn goes in, a .ses comes out). "-j" = copper
# + the jumper layer. fastroute is the default: 30/31 (1 jumper) on gambiarra and 122/134 on rev3, against
# KRT's 28/31 and 98-103/134 (system/optimize/research/2026-11-04-forks-results.md). ?engine=krt on /ghost
# (or on the page's address) keeps the old router; TRILHA_GHOST_ENGINE changes the default.
GHOST_ENGINES = {
    "krt": None,
    "fastroute": {"engine": "fastroute", "layers": 1},
    "fastroute-j": {"engine": "fastroute", "layers": 2, "via_cost": 2000},   # 2000: best measured
    "freerouting": {"engine": "freerouting", "layers": 1, "max_time": 120},     # needs the jar (tools/README.md)
    "freerouting-j": {"engine": "freerouting", "layers": 2, "via_cost": 2000, "max_time": 120},
}
GHOST_ENGINE_DEFAULT = os.environ.get("TRILHA_GHOST_ENGINE", "fastroute")


def specctra_job(b, d, moves, out, engine, max_time=10):
    """-> (ok, line or error, ghost dict or None). fastghost.py on the board with THESE moves (the drawing's
    strokes, keep-outs and faces kept, the plane left out), written to out and stamped for these moves, so a
    /place candidate's ghost can become the board's ghost unchanged. No lock: candidates route at once."""
    e = GHOST_ENGINES[engine]
    max_time = e.get("max_time", max_time)
    dp = out + ".drawing.json"
    json.dump(dict(d, moves=moves or {}, plane=None), open(dp, "w"))
    cmd = [sys.executable, os.path.join(HERE, "fastghost.py"), b.cj_path, "--drawing", dp,
           "--engine", e["engine"], "--layers", str(e["layers"]), "--out", out,
           "--max-time", str(max_time), "--source-mtime", repr(os.path.getmtime(b.cj_path)),
           "--moves-hash", netmap.moves_hash(moves or {}), "--via-cost", str(e.get("via_cost", 2000))]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=max_time * 4 + 120)
    except subprocess.TimeoutExpired:
        return False, "ghost (%s): timed out" % engine, None
    finally:
        try:
            os.unlink(dp)
        except OSError:
            pass
    if r.returncode != 0 or not os.path.exists(out):
        return False, "ghost (%s): %s" % (engine, (r.stderr or r.stdout).strip()[-400:]), None
    return True, (r.stdout.splitlines() or ["ghost made"])[-1], json.load(open(out))


def _rm_scratch(path):
    """rmtree that survives a worker still writing into the folder (a slower KRT try finishing as the winner returns):
    the first attempt can leave the folder behind (329 `trilha-ghost-*` leftovers were found in the temp dir, 2026-11-05),
    so look again after a moment."""
    for wait in (0, 0.4, 1.5):
        if wait:
            time.sleep(wait)
        _shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return


def make_ghost_specctra(b, engine, max_time=10):
    """fastghost.py for the board AS DRAWN (it applies the drawing's moves and board itself,
    with netmap: the one geometry), GND routed like any net, never a plane. Writes the same
    ghost.json ghost.mjs writes, stamped the same way, so the page reads it unchanged."""
    d = b.drawing()
    with _ghost_lock:
        tmpd = tempfile.mkdtemp(prefix="trilha-fastghost-")
        try:
            tmp_out = os.path.join(tmpd, "ghost.json")
            ok, line, _g = specctra_job(b, d, d.get("moves") or {}, tmp_out, engine, max_time)
            if not ok:
                return False, line
            _shutil.copy(tmp_out, os.path.join(os.path.dirname(b.cj_path), "ghost.json"))
        finally:
            _rm_scratch(tmpd)
    _cache["board"] = None
    return True, line.replace(tmp_out, os.path.join(os.path.dirname(b.cj_path), "ghost.json"))


def make_ghost(b, tries=3, parallel=True, engine=None):
    """Run the ghost for the board AS DRAWN: the drawing's moves (and rotations) are
    applied to a copy of circuit.json first (netmap.apply_moves, the one geometry),
    the plane is left out, and ghost.json is stamped with the circuit's mtime and the
    moves it was made for. Drops the cached Board so the next /board carries it.
    engine: one of GHOST_ENGINES, default GHOST_ENGINE_DEFAULT (fastroute). A Specctra engine
    ignores tries. "krt": in the worker pool, windowed, tries 2..N at once (parallel=False:
    one after another)."""
    engine = engine or GHOST_ENGINE_DEFAULT
    if engine not in GHOST_ENGINES:
        return False, "ghost: unknown engine %r (one of %s)" % (engine, ", ".join(GHOST_ENGINES))
    if GHOST_ENGINES[engine]:
        return make_ghost_specctra(b, engine)
    d = b.drawing()
    moves, plane = d.get("moves") or {}, d.get("plane") or ""
    if plane:     # trilha-fast: GND (or any net) is never a plane on these one-layer boards; route it
        print("ghost: the drawing names a plane (%s); ignored, it is routed like every net" % plane)
    with _ghost_lock:
        tmpd = tempfile.mkdtemp(prefix="trilha-ghost-")
        try:
            out = os.path.join(os.path.dirname(b.cj_path), "ghost.json")
            try:
                ok, line, _ = ghost_job(b, moves, d.get("board") or {}, tmpd, out, tries, parallel)
            except ValueError as e:
                return False, "ghost: %s" % e
        finally:
            _rm_scratch(tmpd)
        if not ok:
            return False, line
    _cache["board"] = None          # re-read: the ghost is part of the board payload
    return True, line


def place_endpoint(b, iters=150000, swaps=False, cands=4, placement=None, engine=None):
    """/place: the placer, then the ghost the page shows. trilha-stage2 (2026-11-04): the candidates are
    judged by the SAME engine as the board's ghost (fastroute by default, KRT with engine=krt), each in its
    own job at once, after the envelope gate (a candidate whose bodies clash is never routed, never saved).
    The winner's ghost, made for exactly its moves, is the board's ghost: nothing is routed twice."""
    engine = engine or GHOST_ENGINE_DEFAULT
    if engine not in GHOST_ENGINES:
        return False, "place: unknown ghost engine %r (one of %s)" % (engine, ", ".join(GHOST_ENGINES)), None
    ok, note, res = run_place(b, iters=iters, swaps=swaps, candidates=cands,
                              restarts=1 if cands > 1 else 3, placement=placement,
                              reuse_ghost=True, engine=engine)
    if ok:
        if res.get("ghost_reused"):
            note += " · " + res["ghost_note"]
        else:
            nb = current_board() if read_pointer() == b.cj_path else Board(b.cj_path)
            t0 = time.time()
            gok, gnote = make_ghost(nb, tries=3, engine=engine) if nb else (False, "")
            res["ghost_secs"] = round(time.time() - t0, 1)
            note += " · " + gnote
    return ok, note, res


def _placement_conf(b, placement=None):
    """placement.json (beside circuit.json, else in the project folder), or another file of that folder
    named by ?placement= (trilha-fast: placement-anchors.json, the anchors-only case). -> (conf, error)"""
    name = os.path.basename(placement or "placement.json")
    if not name.endswith(".json") or not name.startswith("placement"):
        return None, "placement: %s is not a placement*.json" % name
    for f in (os.path.join(os.path.dirname(b.cj_path), name), os.path.join(b.proj_dir, name)):
        if os.path.exists(f):
            try:
                return json.load(open(f)), None
            except ValueError as e:
                return None, "%s: %s" % (name, e)
    return ({}, None) if name == "placement.json" else (None, "no %s here" % name)


def run_place(b, iters=150000, restarts=3, swaps=False, candidates=1, placement=None, reuse_ghost=True, engine="krt"):
    """The placer: netmap's design geometry + placement.json (beside circuit.json or in
    the project folder) -> place.mjs -> the drawing's moves replaced. The previous
    drawing is snapshotted to handroute-history first. Then the ghost is remade.
    trilha-fast: candidates run at once in the worker pool, and the winner's ghost is kept
    (res["ghost_reused"]): place_endpoint does not ghost it again."""
    d = b.drawing()
    # design positions (no moves), but the board as drawn: place.mjs keeps parts inside
    # the outline, off the holes and keep-outs, and those are the drawing's when it has them
    bd = netmap.extract(b.cj_path, board=d.get("board") or {})
    conf, err = _placement_conf(b, placement)
    if err:
        return False, err, None
    plane = conf.get("plane") or d.get("plane")
    if plane:     # trilha-fast: no plane, ever; the net is routed and counted like every other
        print("place: %s names a plane (%s); ignored, it is counted like every net" % (placement or "placement.json", plane))
        plane = None
    # the 3D envelope (trilha-stage2): the placer sees every body's hull, envelope.py judges every candidate.
    # fixed = placement.json's list + envelope.json's "fixed" anchors (they should agree; the union is safe)
    env, env_err = None, None
    try:
        env = envelopes_json(b)
    except Exception as e:       # no envelope = the pad-only placer, said out loud in the note
        env_err = "%s: %s" % (type(e).__name__, e)
        print("place: no envelope (%s)" % env_err)
    fixed = list(dict.fromkeys((conf.get("fixed") or []) + envelope_fixed(env)))
    bd.update({"plane": plane, "edge": conf.get("edge") or [], "fixed": fixed,
               "swaps": conf.get("swaps") or []})
    if env:
        bd["env"] = {k: env.get(k) for k in ("gap", "outline", "keepouts")}
        bd["env"]["components"] = [{k: c.get(k) for k in ("name", "face", "z", "design", "body", "hull", "outside_ok")}
                                   for c in env.get("components") or []]
    tmpd = tempfile.mkdtemp(prefix="trilha-place-")
    try:
        best = _place_candidates(b, bd, d, tmpd, iters, restarts, swaps, candidates, engine=engine,
                                 judge_bodies=env is not None, fixed=fixed, envs=env)
        if isinstance(best, str):
            return False, best, None
        res = best[1]
        res["engine"], res["envelope"] = engine, ("on" if env else "off: " + (env_err or "?"))
        if res.get("problems"):
            # Edson's rule: no candidate holds the bodies -> nothing is saved; the page shows the problems
            res.pop("_ghost", None)
            pr = res["problems"]
            return False, "place: no candidate keeps the bodies apart (best of %d has %d problem%s: %s); nothing saved" % (
                candidates, len(pr), "" if len(pr) == 1 else "s",
                "; ".join("%s %s/%s %.1f" % (p["kind"], p["a"], p["b"], p["value"]) for p in pr[:4])), res
        # the drawing keeps its strokes, keep-outs, faces; the moves are the placer's now.
        # Re-read: strokes autosaved during the placement's half minute are kept.
        d = b.drawing()
        d["moves"] = res["moves"]
        # a "plane" key in the drawing is left as it is: ghost and place ignore it (GND is never a plane here)
        d.setdefault("strokes", [])
        data = json.dumps(d).encode()
        b.hist_last = 0                 # force a history snapshot of what was there
        b.save(data, d)
        # the winner's ghost was made for exactly these moves and this circuit.json: it is the ghost
        g = res.pop("_ghost", None)
        if reuse_ghost and g and os.path.exists(g[0]) and os.path.getmtime(b.cj_path) == g[2]:
            if GHOST_ENGINES.get(engine) is not None:        # fastghost's line names its scratch out file
                g = (g[0], g[1].replace(g[0], os.path.join(os.path.dirname(b.cj_path), "ghost.json")), g[2])
            with _ghost_lock:
                _shutil.copy(g[0], os.path.join(os.path.dirname(b.cj_path), "ghost.json"))
            res["ghost_reused"], res["ghost_note"] = True, g[1]
    finally:
        _shutil.rmtree(tmpd, ignore_errors=True)
    _cache["board"] = None
    note = "placed: %d -> %d crossings, %d -> %d mm, %d parts moved" % (
        res["before"]["crossings"], res["after"]["crossings"], res["before"]["length"],
        res["after"]["length"], len(res["moves"]))
    if candidates > 1:
        note += " (best of %d placements by %s's count: %d jumpers)" % (candidates, engine, res["jumpers"])
    if env:
        note += ", bodies clear (%s mm)" % env.get("gap")
    if res.get("swaps"):
        note += ", %d pin trades (see /place report)" % len(res["swaps"])
    return True, note, res


def _place_candidates(b, bd, d, tmpd, iters, restarts, swaps, candidates, engine="krt", judge_bodies=False, fixed=(), envs=None):
    """run_place's loop, in its scratch dir: -> (key, res) of the best candidate, or
    an error string. res["_ghost"] = (path, note, cj mtime) of the winner's ghost.
    trilha-stage2: each candidate goes through the envelope first (envelope.py layout_problems on its moves);
    one with problems is not routed and loses to every clean one. The clean ones are routed by `engine`
    (krt: ghost_job in the node pool, 3 tries; fastroute & co: specctra_job), all at once."""
    # Routing in the loop (2026-10-22): zero ratsnest crossings is not zero jumpers (pad
    # order around a chip, clearances). So: several placements from different seeds,
    # each ghosted on a scratch copy, and the one the router likes best wins:
    # fewest jumpers, then fewest crossings, then shortest (then the lower seed, as the
    # one-after-another loop picked). trilha-fast: the candidates run at once in the pool,
    # each ghosted with make_ghost's own settings (3 tries in one worker), so the winner's
    # ghost is the board's ghost.
    mt = os.path.getmtime(b.cj_path)

    def cand(k):
        r = node_job("place", {"board": bd, "iters": iters, "restarts": restarts, "seed": 1 + 7 * k, "swaps": bool(swaps)}, 900)
        if not r["ok"]:
            return "place: " + r.get("error", "failed")[-400:]
        res = r["result"]
        res["problems"] = []
        if judge_bodies:
            t0 = time.time()
            try:
                res["problems"], res["as_drawn"] = as_drawn(envs, envelope_check(b, res["moves"], fixed=fixed),
                                                            res["moves"], fixed)
            except Exception as e:
                res["problems"] = [{"kind": "error", "a": "envelope", "b": "", "value": 0, "note": str(e)}]
            res["envelope_secs"] = round(time.time() - t0, 2)
        if res["problems"]:
            res["jumpers"] = 999
            key = (1, len(res["problems"]), sum(p.get("value") or 0 for p in res["problems"]), res["after"]["crossings"])
            print("place: candidate %d -> %d body problems, not routed" % (k, len(res["problems"])))
            return (key, k, res)
        gout = os.path.join(tmpd, "cand%d.ghost.json" % k)
        t0 = time.time()
        try:
            if GHOST_ENGINES.get(engine) is None:
                gok, gline, gres = ghost_job(b, res["moves"], d.get("board") or {}, tmpd, gout, 3, True,
                                             name="cand%d.circuit.json" % k, tag="cand%d" % k)
            else:
                gok, gline, g = specctra_job(b, d, res["moves"], gout, engine)
                gres = {"jumpers": len(g["jumpers"]), "routed": g["routed"]} if gok else None
        except ValueError:
            gok = False
        res["route_secs"] = round(time.time() - t0, 1)
        res["jumpers"] = gres["jumpers"] if gok else 999
        if gok:
            res["_ghost"] = (gout, gline, mt)
        key = (0, res["jumpers"], res["after"]["crossings"], res["after"]["length"])
        print("place: candidate %d -> %d jumpers (%s), %d crossings, %d mm" % (k, key[1], engine, key[2], key[3]))
        return (key, k, res)

    n = max(1, candidates)
    with _futures.ThreadPoolExecutor(max_workers=min(n, POOL_SIZE)) as ex:
        outs = list(ex.map(cand, range(n)))
    errs = [o for o in outs if isinstance(o, str)]
    if errs:
        return errs[0]
    key, _, res = min(outs, key=lambda o: (o[0], o[1]))
    res["candidates"] = [{"seed": 1 + 7 * kk, "jumpers": rr["jumpers"], "crossings": rr["after"]["crossings"],
                          "length": rr["after"]["length"], "problems": len(rr.get("problems") or []),
                          "place_secs": rr.get("secs"), "route_secs": rr.get("route_secs")} for _k, kk, rr in sorted(outs, key=lambda o: o[1])]
    return (key, res)


# ------------------------------------------------------------------ the 3D envelope (trilha-stage2, 2026-11-04)
# envelope.py (from studio/trilha-envelope) gives every component its body: the silhouette of its parts.glb
# mesh (else card box / silkscreen / pads), its face and its z, plus envelope.json's keep-outs and anchors.
# Edson's rule: moves act on whole components; bodies never overlap and keep `gap` (0.5 mm) apart.
# envelope.py needs shapely + numpy. In-process when this Python has them (~/.venvs/trilha does since
# 2026-11-04); else one subprocess per call under ~/.venvs/trilha (`envelope.py job`), as the converter runs.
try:
    import envelope as envelope_mod
except ImportError:            # Homebrew python3 (the Oraculo runner's): no numpy, no shapely
    envelope_mod = None
ENVELOPE_PY = [VENV_PY, "-B", os.path.join(HERE, "envelope.py"), "job"]
_env_lock = threading.Lock()
_env_cache = {}               # cj_path -> (key, envelope.Board or None, envelopes dict)


def envelope_inputs(b, faces=None):
    """the files the envelope is built from: circuit.json (design poses), parts.glb built from it (made or
    refreshed here; an older one is used if the converter cannot run), envelope.json beside circuit.json or
    in the project folder, and the drawing's faces"""
    d = os.path.dirname(b.cj_path)
    envf = next((f for f in (os.path.join(d, "envelope.json"), os.path.join(b.proj_dir, "envelope.json"))
                 if os.path.exists(f)), None)
    glb = None
    try:
        glb = parts_glb(b)[0]
    except Exception as e:
        print("envelope: parts.glb: %s" % e)
    if not glb and os.path.exists(os.path.join(d, "parts.glb")):
        glb = os.path.join(d, "parts.glb")
    return {"circuit": b.cj_path, "glb": glb, "envelope": envf,
            "faces": (b.drawing().get("faces") or {}) if faces is None else faces}


def _env_key(inp):
    st = lambda f: (f, os.stat(f).st_mtime, os.stat(f).st_size) if f and os.path.exists(f) else (f, None)
    lib = os.path.join(HERE, "library")
    cards = sorted(st(os.path.join(lib, c, "card.json")) for c in (os.listdir(lib) if os.path.isdir(lib) else []))
    return json.dumps([st(inp["circuit"]), st(inp["glb"]), st(inp["envelope"]), inp["faces"], cards,
                       st(os.path.join(HERE, "envelope.py"))], sort_keys=True, default=str)


def _env_sub(req, timeout=120):
    r = subprocess.run(ENVELOPE_PY, input=json.dumps(req), capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError("envelope.py: " + (r.stderr or r.stdout).strip()[-400:])
    return json.loads(r.stdout)


def _envelope(b, faces=None):
    """-> (inputs, envelope.Board or None (subprocess mode), envelopes dict). Cached per board and faces until
    a file changes. faces: the page's (a flip not yet saved), else the drawing's."""
    inp = envelope_inputs(b, faces)
    key = _env_key(inp)
    with _env_lock:
        hit = _env_cache.get(key)
        if hit:
            return inp, hit[0], hit[1]
    if envelope_mod is not None:
        board = envelope_mod.load_board(inp["circuit"], glb=inp["glb"], envelope=inp["envelope"], faces=inp["faces"])
        envs = board.to_json()
    else:
        board, envs = None, _env_sub(dict(inp, cmd="build"))
    envs["inputs"] = {k: (os.path.basename(v) if isinstance(v, str) else v) for k, v in inp.items()}
    envs["inputs"]["mode"] = "in-process" if board is not None else "subprocess"
    if faces is None:
        try:                  # beside circuit.json, as parts.glb: the board's own faces' envelope
            shapes3d._atomic_write(os.path.join(os.path.dirname(b.cj_path), "envelopes.json"), json.dumps(envs))
        except OSError:
            pass
    with _env_lock:
        if len(_env_cache) > 8:
            _env_cache.clear()
        _env_cache[key] = (board, envs)
    return inp, board, envs


def envelopes_json(b):
    return _envelope(b)[2]


def envelope_fixed(envs):
    """envelope.json anchors with kind "fixed" (placement.json's fixed repeats them)"""
    return [a["part"] for a in ((envs or {}).get("anchors") or []) if a.get("kind") == "fixed" and a.get("part")]


def envelope_check(b, moves, only=None, fixed=None, gap=None, faces=None):
    """layout_problems for the board with these trilha moves ({name: [dx, dy, rot]}): [] = Edson's rule holds.
    fixed: names the placer may not move (default: placement.json fixed + the fixed anchors); a problem
    between two of them is dropped only while both sit at their design pose."""
    inp, board, envs = _envelope(b, faces)
    if fixed is None:
        conf, _err = _placement_conf(b)
        fixed = list(dict.fromkeys(((conf or {}).get("fixed") or []) + envelope_fixed(envs)))
    req = dict(inp, cmd="check", moves=moves or {}, only=list(only) if only else None, fixed=list(fixed), gap=gap)
    if board is not None:
        return envelope_mod.job(req, board)["problems"]
    return _env_sub(req)["problems"]


def as_drawn(envs, problems, moves, fixed):
    """split problems into (the placer's, accepted as drawn). A problem of ONE part (outside, keepout,
    too_tall, anchor) whose part is fixed and still at its design pose (and, for an owned keep-out, whose
    owner is too) is the drawing's, not the placer's: it cannot move that part. envelope.py already drops
    pairs of two fixed unmoved parts. Leftovers like these belong in envelope.json (outside_ok_mm)."""
    still = {n for n in fixed if not any(abs(v) > 1e-9 for v in (moves.get(n) or []))}
    owner = {k.get("id") or k.get("why"): k.get("owner") for k in (envs or {}).get("keepouts") or []}
    mine, drawn = [], []
    for p in problems:
        one = p.get("kind") in ("outside", "keepout", "too_tall", "anchor")
        own = owner.get(p.get("b")) if p.get("kind") == "keepout" else None
        (drawn if one and p.get("a") in still and (own is None or own in still) else mine).append(p)
    return mine, drawn


# ------------------------------------------------------------------ the adaptive search (trilha-stage3, 2026-11-04)
# search.py runs as its OWN process group under ~/.venvs/trilha (shapely in-process for the envelope gate, about 5 ms
# a check), niced, with cores-2 workers; this server only starts it, reads its status.json and stops it. It never
# writes the board: only /search/apply does, and only the MOVES (board.handroute, with a history snapshot). Netlist
# edits (pin swaps, bridge slots, dropped bridges) come back as a patch list and a .tsx preview for Edson to apply.
SEARCH_PY = [VENV_PY, "-B", os.path.join(HERE, "search.py"), "run"]
_search = {"proc": None, "dir": None, "board": None, "started": None}
_search_lock = threading.Lock()


def search_running():
    p = _search["proc"]
    return p is not None and p.poll() is None


def search_status(since=None):
    """the running (or last) search's status.json; the best's traces only when the page has an older version"""
    if not _search["dir"]:
        return {"ok": True, "state": "idle"}
    try:
        st = json.load(open(os.path.join(_search["dir"], "status.json")))
    except (OSError, ValueError):
        st = {"state": "starting"}
    st["ok"], st["alive"] = True, search_running()
    if not st["alive"] and st.get("state") in ("starting", "running", "stopping"):
        st["state"] = "stopped"
        st.setdefault("why", "the search process ended")
    if since is not None and st.get("best") and str(st.get("version")) == str(since):
        st["best"] = {k: v for k, v in st["best"].items() if k not in ("traces", "jumper_lines", "tsx_diff")}
        st["same_best"] = True
    return st


def search_start(b, minutes=5.0, start="drawing", seed=1, workers=None):
    with _search_lock:
        if search_running():
            return False, "a search is already running (stop it first)"
        d = b.drawing()
        inp = envelope_inputs(b)              # parts.glb made or refreshed here, as for the Components view
        conf, err = _placement_conf(b)
        if err:
            return False, err
        sconf = {}
        for f in (os.path.join(os.path.dirname(b.cj_path), "search.json"), os.path.join(b.proj_dir, "search.json")):
            if os.path.exists(f):
                try:
                    sconf = json.load(open(f))
                except ValueError as e:
                    return False, "search.json: %s" % e
                break
        tsx = next((f for f in (os.path.join(b.proj_dir, "index.circuit.tsx"),) if os.path.exists(f)), None)
        sd = tempfile.mkdtemp(prefix="trilha-search-job-")
        job = {"circuit": b.cj_path, "drawing": {"moves": d.get("moves") or {}, "board": d.get("board") or {},
                                                  "faces": d.get("faces") or {}},
               "glb": inp["glb"], "envelope": inp["envelope"], "faces": inp["faces"], "placement": conf or {},
               "conf": sconf, "minutes": float(minutes), "start": start, "seed": int(seed), "tsx": tsx,
               "workers": int(workers) if workers else max(1, (os.cpu_count() or 4) - 2), "nice": 0,
               "parent_pid": os.getpid()}
        json.dump(job, open(os.path.join(sd, "job.json"), "w"))
        log = open(os.path.join(sd, "search.log"), "w")
        cmd = (["nice", "-n", "10"] if _shutil.which("nice") else []) + SEARCH_PY + [os.path.join(sd, "job.json")]
        p = subprocess.Popen(cmd, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        _search.update(proc=p, dir=sd, board=b.cj_path, started=time.time())
        return True, "search started: %s workers, %s min, from %s" % (job["workers"], minutes, start)


def search_stop(wait=8.0):
    p = _search["proc"]
    if p is None or p.poll() is not None:
        return False, "no search running"
    open(os.path.join(_search["dir"], "stop"), "w").write("stop")
    t0 = time.time()
    while p.poll() is None and time.time() - t0 < wait:
        time.sleep(0.2)
    if p.poll() is None:
        import signal as _signal
        try:
            os.killpg(p.pid, _signal.SIGTERM)
            p.wait(5)
        except (OSError, subprocess.TimeoutExpired):
            try:
                os.killpg(p.pid, _signal.SIGKILL)
            except OSError:
                pass
    return True, "search stopped"


def search_apply(b):
    """the best state's MOVES into board.handroute (history snapshot first), after the server's own envelope check.
    The search's ghost becomes the board's ghost only when the netlist is unchanged; otherwise the patch list says
    what to change in the source, and the ghost is left to be remade after the rebuild."""
    st = search_status()
    best = st.get("best")
    if not best:
        return False, "no best layout yet", None
    if _search["board"] != b.cj_path:
        return False, "the search ran on another board (%s)" % _search["board"], None
    moves = best["state"]["moves"]
    hold = list(dict.fromkeys(((st.get("variables") or {}).get("fixed") or []) + ((st.get("variables") or {}).get("still") or [])))
    try:
        pr = envelope_check(b, moves, fixed=hold or None, only=(st.get("variables") or {}).get("movable") or None)
    except Exception as e:
        return False, "envelope: %s: %s" % (type(e).__name__, e), None
    if pr:
        return False, "the best layout breaks the body rule (%s); nothing saved" % "; ".join(
            "%s %s/%s" % (p["kind"], p["a"], p.get("b")) for p in pr[:4]), {"problems": pr}
    d = b.drawing()
    d["moves"] = moves
    d.setdefault("strokes", [])
    b.hist_last = 0
    b.save(json.dumps(d).encode(), d)
    patch = best.get("patch") or []
    res = {"moves": moves, "patch": patch, "tsx_diff": best.get("tsx_diff"), "score": best.get("score")}
    note = ("applied: %d parts moved (%s)" % (len(moves), best.get("score")) if not patch else
            "applied: %d parts moved; %s holds only after the patch below is applied to the source and rebuilt" % (
                len(moves), best.get("score")))
    gp = os.path.join(_search["dir"], "best-ghost.json")
    if not patch and os.path.exists(gp):
        g = json.load(open(gp))
        if abs(g.get("source_mtime", 0) - os.path.getmtime(b.cj_path)) < 1.0 and g.get("moves_hash") == netmap.moves_hash(moves):
            with _ghost_lock:
                shapes3d._atomic_write(os.path.join(os.path.dirname(b.cj_path), "ghost.json"), json.dumps(g))
            note += " · the search's ghost is the board's ghost"
            res["ghost_installed"] = True
    if patch:
        note += " · %d netlist edits NOT applied: change the source (patch list), rebuild, then ghost" % len(patch)
    _cache["board"] = None
    return True, note, res


def parts_glb(b, want_parts=False):
    """(path or None, note[, parts]). Builds dist/.../parts.glb when stale.
    the ladder (shapes3d.py) resolves every component to a card and a rung, and the
    models are injected into a TEMP COPY of circuit.json; parts.glb is rebuilt when that plan, the
    circuit, the map file, a card or the scripts change (parts.glb.key). parts.glb.json keeps the
    converter's report (which parts really got a mesh), so `parts` is right on a cache hit too."""
    cj = b.cj_path
    out = os.path.join(os.path.dirname(cj), "parts.glb")
    stats_f = out + ".json"
    offline = bool(os.environ.get("OFFLINE"))
    try:
        tmpcj, parts, plan = shapes3d.resolve(cj, b.proj_dir, offline=offline)
        key = shapes3d.plan_key(cj, plan)
    except Exception as e:      # the ladder must never take the bodies down
        print("parts3d ladder: %s: %s" % (type(e).__name__, e))
        tmpcj, parts, plan = json.load(open(cj)), {}, {}
        key = "ladder-failed-%s" % e

    def done(p, note):
        if p:
            try:
                st = json.load(open(stats_f))
                shapes3d.apply_report(parts, st.get("report"))
            except (OSError, ValueError):
                pass
        return (p, note, parts) if want_parts else (p, note)

    with _parts_lock:
        try:
            old = open(out + ".key").read().strip()
        except OSError:
            old = None
        if os.path.exists(out) and old == key:
            return done(out, "cached")
        fkey = (cj, key)
        if fkey in _parts_fail:
            return done(None, _parts_fail[fkey])
        node = find_node()
        if not node:
            note = "no node on this Mac"
        elif not os.path.isdir(os.path.join(HERE, "node_modules", "circuit-json-to-gltf")):
            note = "converter not installed (npm i --ignore-scripts in studio/trilha)"
        else:
            cache = os.path.join(b.proj_dir, "models3d")
            tmpd = tempfile.mkdtemp(prefix="trilha3d-parts-")
            tmp = os.path.join(tmpd, "circuit.json")
            json.dump(tmpcj, open(tmp, "w"))
            try:
                r = subprocess.run([node, os.path.join(HERE, "parts3d.mjs"), tmp, out, cache], cwd=HERE,
                                   capture_output=True, text=True, timeout=300)
                if r.returncode == 0 and os.path.exists(out):
                    try:
                        st = json.loads((r.stdout.strip().splitlines() or ["{}"])[-1])
                    except ValueError:
                        st = {}
                    shapes3d._atomic_write(stats_f, json.dumps(st))
                    if st.get("parametric"):
                        # a part model was out of reach: footprint bodies for those, and no key,
                        # so the next open tries the network again
                        try:
                            os.unlink(out + ".key")
                        except OSError:
                            pass
                        return done(out, "%d part model(s) not cached and out of reach: footprint bodies for those" % st.get("missed", 0))
                    shapes3d._atomic_write(out + ".key", key)
                    return done(out, "built in %s ms (%s models fetched, %s from cache, %s from disk)" % (
                        st.get("ms", "?"), st.get("fetched", 0), st.get("cached", 0), st.get("local", 0)))
                note = "converter failed: " + ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:300]
            except subprocess.TimeoutExpired:
                note = "converter took over 5 minutes"
            except OSError as e:
                note = "converter: %s" % e
            finally:
                _shutil.rmtree(tmpd, ignore_errors=True)
        print("parts.glb for %s: %s" % (cj, note))
        _parts_fail[fkey] = note
        return done(None, note)


# ------------------------------------------------------------------ the home's lists

PROJECTS = os.path.join(HERE, "projects.json")
NOTES = os.path.join(HERE, "notes")
_plist = {}     # path -> (key, row): a project's row is recomputed only when its files change


def projects_list():
    """The registered boards (projects.json) with what the home shows about each:
    parts, nets, how many nets are drawn, when the drawing was last saved."""
    try:
        reg = json.load(open(PROJECTS))
    except (OSError, ValueError):
        reg = []
    out = []
    for r in reg:
        path = r.get("path", "")
        row = {"name": r.get("name") or "?", "where": r.get("where") or "", "path": path,
               "exists": os.path.isfile(path)}
        if row["exists"]:
            hr = os.path.join(os.path.dirname(path), "board.handroute")
            key = (os.path.getmtime(path), os.path.getmtime(hr) if os.path.exists(hr) else 0)
            hit = _plist.get(path)
            if hit and hit[0] == key:
                row.update(hit[1])
            else:
                st = {"parts": 0, "smd": 0, "nets": 0, "drawn": 0, "saved": 0}
                try:
                    d = json.loads(open(hr).read()) if os.path.exists(hr) else {}
                    bd = netmap.extract(path, moves=d.get("moves") or {},
                                        board=d.get("board") or {}, faces=d.get("faces") or {})
                    st["parts"] = len(bd["comps"])
                    st["smd"] = sum(1 for c in bd["comps"] if c["kind"] in ("smd", "mixed"))
                    # the plane is a pour, not a net to draw: counted, it read "drawn 9/10" forever
                    bd["pour_net"] = d.get("plane") if d.get("plane") in bd["nets"] else None
                    st["nets"] = len(bd["nets"]) - (1 if bd["pour_net"] else 0)
                    strokes = d.get("strokes") or []
                    if strokes:
                        v = verify.check(bd, strokes)
                        st["drawn"] = st["nets"] - len(v["incomplete"])
                        st["saved"] = key[1]
                except Exception as e:
                    st["error"] = str(e)
                _plist[path] = (key, st)
                row.update(st)
        out.append(row)
    return out


def components_list():
    """The parts the studio has footprints (and, with an LCSC number, models) for: every
    parts/C*.tsx beside a registered board, made by `easyeda convert`. One row per LCSC
    number, naming the boards that use it."""
    import re
    try:
        reg = json.load(open(PROJECTS))
    except (OSError, ValueError):
        reg = []
    # a vendor file sometimes carries no readable name (Seeed's XIAO is "113991114"):
    # components.json beside this script names those, by LCSC number
    try:
        names = json.load(open(os.path.join(HERE, "components.json")))
    except (OSError, ValueError):
        names = {}
    comps = {}
    for r in reg:
        path = r.get("path", "")
        if not os.path.isfile(path):
            continue
        _, proj = project_name(path)
        pdir = os.path.join(proj, "parts")
        if not os.path.isdir(pdir):
            continue
        for f in sorted(os.listdir(pdir)):
            if not (f.endswith(".tsx") and f.startswith("C")):
                continue
            lcsc = f[:-4]
            try:
                src = open(os.path.join(pdir, f), errors="replace").read()
            except OSError:
                continue
            m = re.search(r'manufacturerPartNumber="([^"]+)"', src)
            ex = re.search(r"export const (\w+)", src)
            nm = m.group(1) if m else (ex.group(1) if ex else lcsc)
            nm = names.get(lcsc, nm)
            c = comps.setdefault(lcsc, {"lcsc": lcsc, "name": nm,
                                        "pads": len(re.findall(r"<smtpad ", src)),
                                        "holes": len(re.findall(r"<platedhole ", src)),
                                        "model": bool(re.search(r"(objUrl|stepUrl|model_obj_url)", src)),
                                        "used": []})
            c["used"].append(r.get("name") or os.path.basename(proj))
    return sorted(comps.values(), key=lambda c: c["name"].lower())


# ------------------------------------------------------------------ the pages

WAIT_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Trilha">
<link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/icon-180.png">
<title>Trilha</title>
<style>body{background:#1E1E1E;color:#fff;font:17px/1.5 Inter,-apple-system,sans-serif;max-width:640px;margin:0 auto;padding:60px 24px}
h1{font-size:26px;font-weight:600;margin:0 0 6px}p{color:#B3B3B3;margin:0 0 24px}
ul{list-style:none;padding:0;margin:0}li{margin:0 0 10px}
a.b{display:block;background:#2C2C2C;border:1px solid #383838;border-radius:14px;padding:14px 18px;color:#fff;text-decoration:none}
a.b small{display:block;color:#7A7A7A;font-size:12px;margin-top:2px;word-break:break-all}
.err{color:#E0705C}code{font:13px ui-monospace,Menlo,monospace;color:#B3B3B3}</style></head><body>
<h1>Trilha</h1>
%s
<ul>%s</ul>
<p style="margin-top:28px;font-size:14px">In a session: <code>open trilha on &lt;board&gt;</code>, or
<code>python3 studio/trilha/server.py &lt;path/to/circuit.json&gt;</code>.</p>
<script>document.querySelectorAll('a.b').forEach(a=>a.addEventListener('click',async e=>{e.preventDefault();
await fetch('/open?path='+encodeURIComponent(a.dataset.path),{method:'POST'});location.reload();}));</script>
</body></html>"""


def wait_page():
    err = _cache["error"]
    p = read_pointer()
    if err:
        head = '<p class="err">The current board cannot be loaded.<br><code>%s</code><br><code>%s</code></p>' % (
            html.escape(p or ""), html.escape(err))
    elif p:
        head = '<p class="err">The current board is gone: <code>%s</code></p>' % html.escape(p)
    else:
        head = "<p>No board is open. Tap one you worked on recently:</p>"
    items = "".join(
        '<li><a class="b" href="#" data-path="%s">%s<small>%s</small></a></li>' % (
            html.escape(r["path"], quote=True), html.escape(r.get("project", "board")),
            html.escape(r["path"]))
        for r in read_recents() if os.path.exists(r.get("path", "")))
    if not items:
        items = "<li><p>No recent boards yet.</p></li>"
    return WAIT_PAGE % (head, items)


# ---- gambiarra (trilha 0.3, first slice, 2026-10-27): the bench page. One bench.json per project's .trilha folder
# (parts with have / check / buy, the wiring, the bring-up asks) and one append-only ledger.jsonl beside it. A view
# never edits bench.json: it appends an event, and the page folds the events over the file. Readings that are
# dimensions still go to cravado; this ledger holds the bench's electrical facts.
GAMBIARRA_DIR = os.path.realpath(os.path.join(HERE, "..", "..", "artworks", "sunrise-sunset", "sunrise-sunset.trilha"))
_ledger_lock = threading.Lock()

def gambiarra_read():
    with open(os.path.join(GAMBIARRA_DIR, "bench.json")) as f:
        bench = json.load(f)
    events = []
    lp = os.path.join(GAMBIARRA_DIR, "ledger.jsonl")
    if os.path.exists(lp):
        for line in open(lp):
            line = line.strip()
            if line:
                try: events.append(json.loads(line))
                except ValueError: pass
    return {"bench": bench, "events": events, "dir": GAMBIARRA_DIR}

def gambiarra_append(d):
    ev = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "who": str(d.get("who") or "Edson (gambiarra page)")[:80],
          "type": str(d.get("type") or "")[:24], "target": str(d.get("target") or "")[:64],
          "value": d.get("value"), "words": str(d.get("words") or "")[:500]}
    if ev["type"] not in ("state", "reading", "note") or not ev["target"]:
        raise ValueError("type must be state|reading|note, with a target")
    if ev["type"] == "state" and ev["value"] not in ("have", "check", "buy", "ordered"):
        raise ValueError("state is have|check|buy|ordered")
    with _ledger_lock:
        with open(os.path.join(GAMBIARRA_DIR, "ledger.jsonl"), "a") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return ev


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json", filename=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        if filename:
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % filename)
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else body.encode())

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            # the home (2026-10-22): the blackboard, the boards, the parts. The board under
            # the lamp is /draw; tapping a project opens it there.
            self._send(200, open(os.path.join(HERE, "home.html"), "rb").read(),
                       "text/html; charset=utf-8")
        elif u.path == "/draw":
            b = current_board()
            if b is None:
                self._send(200, wait_page(), "text/html; charset=utf-8")
            else:
                self._send(200, open(os.path.join(HERE, "ui.html"), "rb").read(),
                           "text/html; charset=utf-8")
        elif u.path in ("/home.js", "/home-draw.js"):
            self._send(200, open(os.path.join(HERE, u.path.lstrip("/")), "rb").read(),
                       "text/javascript; charset=utf-8")
        elif u.path.startswith("/rascunho/"):
            # the home draws with rascunho's graphite engine, the files rascunho itself uses
            # (one engine, never a copy; cravado does the same): read-only, scripts only
            rroot = os.path.realpath(os.path.join(HERE, "..", "rascunho"))
            rel = urllib.parse.unquote(u.path[len("/rascunho/"):])
            target = os.path.realpath(os.path.join(rroot, rel))
            # the allow-list is judged on the RESOLVED path: "graphite/engine/../../x.js"
            # names any script in rascunho while its text starts with the allowed prefix
            rt = os.path.relpath(target, rroot).replace(os.sep, "/")
            if not target.startswith(rroot + os.sep) or not target.endswith(".js") or \
                    not (rt == "sheet.js" or rt.startswith("graphite/engine/")) or not os.path.isfile(target):
                self._send(403, "{}")
            else:
                self._send(200, open(target, "rb").read(), "text/javascript; charset=utf-8")
        elif u.path == "/gambiarra":
            self._send(200, open(os.path.join(HERE, "gambiarra.html"), "rb").read(), "text/html; charset=utf-8")
        elif u.path == "/figure3d":
            # the measure sheet of an honest box (docs/PART-SHAPES.md, measure sheet): ?q={"name","dims":{w,h,z},"dim","view"}
            try:
                fq = json.loads((q.get("q") or ["{}"])[0])
                self._send(200, shapes3d.box_figure(fq).encode(), "image/svg+xml")
            except Exception as e:
                self._send(400, json.dumps({"ok": False, "error": str(e)}))
        elif u.path.startswith("/library/"):
            # the part library (the look module): library/<part>/card.json + its pictures and PDFs, read-only, resolved path
            lroot = os.path.realpath(shapes3d.LIB)
            rel = urllib.parse.unquote(u.path[len("/library/"):])
            target = "" if "\x00" in rel else os.path.realpath(os.path.join(lroot, rel))   # a NUL made realpath raise
            ext = target.rsplit(".", 1)[-1].lower()
            types = {"json": "application/json", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "pdf": "application/pdf", "svg": "image/svg+xml",
                     # module3d's composed models (library/<card>/composed/): download, never edited here
                     "step": "application/octet-stream", "stl": "model/stl", "glb": "model/gltf-binary"}
            if not target.startswith(lroot + os.sep) or ext not in types or not os.path.isfile(target):
                self._send(404, "{}")
            else:
                self._send(200, open(target, "rb").read(), types[ext])
        elif u.path.startswith("/modules/"):
            # gambiarra's modules (capitu's law, modules/README.md): scripts in studio/trilha/modules only, judged on the resolved path
            mroot = os.path.realpath(os.path.join(HERE, "modules"))
            target = os.path.realpath(os.path.join(mroot, urllib.parse.unquote(u.path[len("/modules/"):])))
            if not target.startswith(mroot + os.sep) or not target.endswith(".js") or not os.path.isfile(target):
                self._send(404, "{}")
            else:
                self._send(200, open(target, "rb").read(), "text/javascript; charset=utf-8")
        elif u.path == "/api/bench":
            try:
                self._send(200, json.dumps(gambiarra_read()))
            except (OSError, ValueError) as e:
                self._send(500, json.dumps({"ok": False, "err": str(e)}))
        elif u.path == "/api/projects":
            self._send(200, json.dumps(projects_list()))
        elif u.path == "/api/components":
            self._send(200, json.dumps(components_list()))
        elif u.path in ("/icon-180.png", "/manifest.webmanifest", "/studio.css", "/motion.js", "/fresh.js"):   # motion.js: jeitinho's gestures beside studio.css (2026-10-23)
            f = os.path.join(HERE, u.path.lstrip("/"))
            if os.path.exists(f):
                ctype = {"png": "image/png", "css": "text/css; charset=utf-8", "js": "text/javascript; charset=utf-8"}.get(f.rsplit(".", 1)[-1], "application/manifest+json")
                self._send(200, open(f, "rb").read(), ctype)
            else:
                self._send(404, "{}")
        elif u.path == "/current":
            b = current_board()
            self._send(200, json.dumps({"version": VERSION, "path": read_pointer(), "project": b.base_name if b else None,
                                        "strokes": b.stroke_count() if b else None,
                                        "error": _cache["error"]}))
        elif u.path == "/versions/file":          # the version as ONE file: its .trilha
            wp = read_pointer()
            i = q.get("id", [""])[0]
            try:
                with _save_lock:          # not in the middle of a drawing save
                    fp = versions.file_path(wp, i) if wp else None
            except ValueError:
                fp = None
            if not fp or not os.path.isfile(fp):
                self._send(404, json.dumps({"ok": False, "err": "no version %s" % i}))
            else:
                bn = project_name(wp)[0]
                self._send(200, open(fp, "rb").read(), "application/zip", "%s-%s.trilha" % (bn, i))
        elif u.path == "/versions":
            wp = read_pointer()
            if wp is None:
                self._send(503, json.dumps({"ok": False, "err": "no board open"}))
            else:
                self._send(200, json.dumps(versions.listing(wp)))
        elif u.path == "/recents":
            self._send(200, json.dumps(read_recents()))
        elif u.path == "/board":
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "err": _cache["error"] or "no board open"}))
            else:
                self._send(200, json.dumps(b.payload()))
        elif u.path == "/export":
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "log": "no board open"}))
            else:
                code, body, ctype, fn = b.export(q)
                self._send(code, body, ctype, filename=fn)
        elif u.path == "/boardjob/reply":
            import boardjob
            nm = (q.get("name") or [""])[0]
            rp = boardjob.reply(nm) if nm else None
            self._send(200, json.dumps({"ok": True, "name": nm, "reply": rp}))
        elif u.path == "/checks":
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False}))
            else:
                try:
                    self._send(200, json.dumps(b.checks()))
                except Exception as e:      # a check must never take the page down
                    self._send(200, json.dumps({"ok": False, "err": str(e), "smd": []}))
        elif u.path == "/traces":
            b = current_board()
            self._send(200, b.traces() if b else json.dumps({"strokes": []}))
        # ---- the 3D view: its module, vendored three.js, and the part bodies
        elif u.path.lstrip("/") in STATIC_3D or (
                u.path.startswith("/vendor/") and u.path[len("/vendor/"):] in VENDOR_3D):
            f = os.path.join(HERE, u.path.lstrip("/"))
            if os.path.exists(f):
                self._send(200, open(f, "rb").read(), "text/javascript; charset=utf-8")
            else:
                self._send(404, "{}")
        elif u.path == "/ghost":
            b = current_board()
            self._send(200, json.dumps(b.board.get("ghost") if b else {"state": "none"}))
        elif u.path == "/parts3d":
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "note": "no board open"}))
            else:
                p, note, parts = parts_glb(b, want_parts=True)
                self._send(200, json.dumps({
                    "ok": p is not None, "note": note, "drills": plated_drills(b.cj_path),
                    "glb": ("/parts.glb?v=%d" % int(os.stat(p).st_mtime)) if p else None,
                    "parts": parts}))
        elif u.path in ("/assembly3d", "/assembly3d.json"):
            # trilha -> cravado (FORK.md): the board + every body as placed; json = the manifest
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "note": "no board open"}))
                return
            try:
                parts_glb(b)                       # bodies current first
                fmt = "json" if u.path.endswith(".json") else (q.get("fmt") or ["stl"])[0]
                if fmt not in ("json", "stl", "glb"):
                    self._send(400, json.dumps({"ok": False, "note": "fmt = stl | glb"}))
                elif fmt == "json":
                    self._send(200, json.dumps(shapes3d.assembly(b, "json"), indent=1))
                else:
                    data, ctype, fn = shapes3d.assembly(b, fmt)
                    self._send(200, data, ctype, filename=fn)
            except Exception as e:
                self._send(500, json.dumps({"ok": False, "note": "%s: %s" % (type(e).__name__, e)}))
        elif u.path == "/envelopes.json":
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "err": "no board open"}))
                return
            try:
                envs = envelopes_json(b)
                d = b.drawing()
                self._send(200, json.dumps(dict(envs, ok=True, problems=envelope_check(b, d.get("moves") or {}))))
            except Exception as e:
                self._send(200, json.dumps({"ok": False, "err": "%s: %s" % (type(e).__name__, e)}))
            return
        elif u.path == "/search/status":
            # the live view's poll: ?v=<version the page holds> leaves the best's traces out when unchanged
            self._send(200, json.dumps(search_status((q.get("v") or [None])[0])))
            return
        elif u.path == "/parts.glb":
            b = current_board()
            p = parts_glb(b)[0] if b else None
            if p:
                self._send(200, open(p, "rb").read(), "model/gltf-binary")
            else:
                self._send(404, "{}")
        else:
            self._send(404, "{}")

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/open":
            # Same trust model as the rest: the studio Wi-Fi. Any existing circuit.json.
            try:
                p = set_pointer(q.get("path", [""])[0])
                self._send(200, json.dumps({"ok": True, "path": p}))
            except (OSError, ValueError) as e:
                self._send(400, json.dumps({"ok": False, "err": str(e)}))
            return
        if u.path.startswith("/versions/"):
            wp = read_pointer()
            if wp is None:
                self._send(503, json.dumps({"ok": False, "err": "no board open"}))
                return
            try:
                with _save_lock:                      # no drawing save lands in the middle of a switch
                    act = u.path[len("/versions/"):]
                    if act == "view":
                        versions.set_view(wp, q.get("id", [""])[0])
                    elif act == "current":
                        versions.make_current(wp, q.get("id", [""])[0])
                    elif act == "new":
                        versions.new_version(wp, q.get("kind", ["minor"])[0], q.get("title", [""])[0])
                    elif act == "import":          # a .trilha file in the body becomes a new version
                        n = int(self.headers.get("Content-Length", 0))
                        if n > versions.MAX_IMPORT:
                            raise ValueError("file too large")
                        versions.import_file(wp, self.rfile.read(n), q.get("title", [""])[0])
                    else:
                        self._send(404, "{}")
                        return
                    _cache.update(path=None, board=None, error=None)   # copies keep their mtimes: re-read the board
                self._send(200, json.dumps(versions.listing(wp)))
            except (KeyError, ValueError, OSError, versions.zipfile.BadZipFile) as e:
                self._send(400, json.dumps({"ok": False, "err": str(e).strip("'\"")}))
            return
        _wp = read_pointer()
        if _wp and versions.viewing(_wp) and u.path in ("/save", "/autoroute", "/place", "/search/start", "/search/apply"):
            self._send(409, json.dumps({"ok": False, "err": "viewing %s: make it current to change it" % versions.viewing(_wp)}))
            return
        if u.path == "/boardjob":
            # the raio board job: READ-ONLY on the drawing, writes cut/<name>.board.json; ?drop=1 (the page asks Edson first)
            # also copies it to studio/raio/job/inbox. Nothing here frames or fires.
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "reasons": ["no board open"]}))
                return
            try:
                res = b.boardjob((q.get("name") or [None])[0], drop=(q.get("drop") or ["0"])[0] == "1")
            except Exception as e:
                res = {"ok": False, "reasons": ["%s: %s" % (type(e).__name__, e)]}
            self._send(200, json.dumps(res))
            return
        if u.path == "/verify":
            # READ-ONLY: the full check of the drawing in the body (the page's current state) or, with an empty
            # body, of the drawing as saved. Writes nothing.
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False}))
                return
            n = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(n) or b"{}") if n else {}
            except ValueError:
                body = {}
            try:
                res = b.verify_full(body if isinstance(body, dict) and "strokes" in body else None,
                                    envelope=(q.get("env", ["1"])[0] != "0"))
                self._send(200, json.dumps(dict(res, request_ok=True)))
            except Exception as e:      # a check must never take the page down
                self._send(200, json.dumps({"request_ok": False, "ok": False, "err": "%s: %s" % (type(e).__name__, e)}))
            return
        if u.path == "/clip":
            # the one clip: drawn copper exactly inside the outline and outside the free holes (boardjob.clipped_copper)
            n = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(n) or b"{}") if n else {}
                import boardjob
                polys = boardjob.clipped_copper(body.get("outline") or [], [(h["x"], h["y"], h["d"]) for h in body.get("holes") or []],
                                                [{"pts": st["pts"], "w": st.get("w", 0.5)} for st in body.get("strokes") or []])
                self._send(200, json.dumps({"ok": True, "polys": polys}))
            except Exception as e:
                self._send(200, json.dumps({"ok": False, "err": "%s: %s" % (type(e).__name__, e)}))
            return
        if u.path == "/autoroute":
            # the test routing (Edson, 2026-10-22): the fresh ghost's lines become strokes,
            # marked auto, so the board can be checked and exported before it is drawn by
            # hand. Previous auto strokes are replaced; hand strokes stay. ?clear=1 removes
            # the auto strokes. The old drawing goes to handroute-history first.
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "note": "no board open"}))
                return
            d = b.drawing()
            hand = [st for st in (d.get("strokes") or []) if not st.get("auto")]
            if (q.get("clear") or ["0"])[0] == "1":
                d["strokes"] = hand
                b.hist_last = 0
                b.save(json.dumps(d).encode(), d)
                self._send(200, json.dumps({"ok": True, "note": "auto strokes removed, %d hand strokes kept" % len(hand)}))
                return
            g = b.payload().get("ghost") or {}
            if g.get("state") != "fresh":
                self._send(200, json.dumps({"ok": False, "note": "no fresh ghost: make one first"}))
                return
            w = float(g.get("width") or 0.3)
            auto = [{"pts": [[round(x, 3), round(y, 3)] for x, y in t["pts"]], "w": w, "auto": True}
                    for t in b.board.get("auto", []) if len(t.get("pts", [])) > 1]
            d["strokes"] = hand + auto
            b.hist_last = 0
            b.save(json.dumps(d).encode(), d)
            bd = netmap.extract(b.cj_path, moves=d.get("moves") or {}, board=d.get("board") or {},
                                faces=d.get("faces") or {})
            bd["pour_net"] = b.board.get("pour_net")
            v = verify.check(bd, d["strokes"], min_gap=b.board["min_gap"])
            nets = [n for n in bd["nets"] if n != bd["pour_net"]]
            note = "auto-routed: %d strokes from the ghost · %d/%d nets complete, %d shorts, %d gaps" % (
                len(auto), len(nets) - len(v["incomplete"]), len(nets), len(v["shorts"]), len(v["gaps"]))
            self._send(200, json.dumps({"ok": True, "note": note, "strokes": len(auto),
                                        "incomplete": v["incomplete"], "shorts": v["shorts"], "gaps": v["gaps"][:20]}))
            return
        if u.path in ("/search/start", "/search/stop", "/search/apply"):
            n = int(self.headers.get("Content-Length", 0))
            try:
                req = json.loads(self.rfile.read(n) or b"{}") if n else {}
            except ValueError:
                req = {}
            arg = lambda k, dflt: req.get(k, (q.get(k) or [dflt])[0])
            if u.path == "/search/stop":
                ok, note = search_stop()
                self._send(200, json.dumps({"ok": ok, "note": note}))
                return
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "note": "no board open"}))
                return
            try:
                if u.path == "/search/start":
                    start = arg("start", "drawing")
                    if start not in ("drawing", "random", "bad"):
                        self._send(400, json.dumps({"ok": False, "note": "start: drawing, random or bad"}))
                        return
                    ok, note = search_start(b, minutes=float(arg("minutes", 5)), start=start,
                                            seed=int(arg("seed", 1)), workers=arg("workers", None))
                    self._send(200, json.dumps({"ok": ok, "note": note}))
                else:
                    ok, note, res = search_apply(b)
                    self._send(200, json.dumps({"ok": ok, "note": note, "result": res}))
            except Exception as e:
                self._send(500, json.dumps({"ok": False, "note": "%s: %s" % (type(e).__name__, e)}))
            return
        if u.path == "/envelope-check":
            # the page's hand moves (pointerup, turn, flip, home): {moves, only} -> {ok, problems}
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "err": "no board open"}))
                return
            n = int(self.headers.get("Content-Length", 0))
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                moves = req.get("moves")
                if moves is None:
                    moves = b.drawing().get("moves") or {}
                t0 = time.time()
                pr = envelope_check(b, moves, only=req.get("only"), faces=req.get("faces"))
                self._send(200, json.dumps({"ok": not pr, "problems": pr, "ms": round((time.time() - t0) * 1000)}))
            except Exception as e:
                self._send(200, json.dumps({"ok": False, "err": "%s: %s" % (type(e).__name__, e), "problems": []}))
            return
        if u.path == "/place":
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "err": "no board open"}))
                return
            iters = int((q.get("iters") or ["150000"])[0])
            swaps = (q.get("swaps") or ["0"])[0] == "1"
            cands = int((q.get("candidates") or ["4"])[0])
            placement = (q.get("placement") or [None])[0]
            ok, note, res = place_endpoint(b, iters=iters, swaps=swaps, cands=cands, placement=placement,
                                           engine=(q.get("engine") or [None])[0])
            self._send(200, json.dumps({"ok": ok, "note": note, "report": res}))
            return
        if u.path == "/ghost":
            # make (or remake) the ghost for the open board; ?tries=N orderings
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "err": "no board open"}))
                return
            tries = int((q.get("tries") or ["3"])[0])
            ok, note = make_ghost(b, tries=tries, engine=(q.get("engine") or [None])[0])
            nb = current_board()
            self._send(200, json.dumps({"ok": ok, "note": note,
                                        "ghost": nb.board.get("ghost") if nb else None}))
            return
        if u.path == "/api/event":
            n = int(self.headers.get("Content-Length", 0))
            try:
                ev = gambiarra_append(json.loads(self.rfile.read(n) or b"{}"))
                self._send(200, json.dumps({"ok": True, "event": ev}))
            except Exception as e:
                self._send(400, json.dumps({"ok": False, "err": str(e)}))
            return
        if u.path == "/api/note":
            # a note from the home: the drawing and/or the words, for the trilha session.
            # Lands in notes/<stamp>.md (+ .png); nothing else happens here.
            n = int(self.headers.get("Content-Length", 0))
            try:
                d = json.loads(self.rfile.read(n))
                text = (d.get("text") or "").strip()
                img = d.get("image") or ""
                if not text and not img:
                    raise ValueError("empty")
                os.makedirs(NOTES, exist_ok=True)
                stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
                png = None
                if img.startswith("data:image/png;base64,"):
                    import base64
                    png = stamp + ".png"
                    open(os.path.join(NOTES, png), "wb").write(base64.b64decode(img.split(",", 1)[1]))
                b = current_board()
                lines = ["# note · %s" % time.strftime("%Y-%m-%d %H:%M"),
                         "", "kind: %s" % (d.get("kind") or "text"),
                         "board open: %s" % (b.cj_path if b else "none"), ""]
                if text:
                    lines += [text, ""]
                if png:
                    lines += ["![drawing](%s)" % png, ""]
                open(os.path.join(NOTES, stamp + ".md"), "w").write("\n".join(lines))
                self._send(200, json.dumps({"ok": True, "file": stamp + ".md"}))
            except Exception as e:
                self._send(400, json.dumps({"ok": False, "err": str(e)}))
            return
        if u.path in ("/measure-ask", "/send-to-cravado", "/check-model"):
            # trilha-3d fork (FORK.md): one number -> asks.json; asks -> cravado (only from Edson's
            # button; ?dry=1 answers what would be sent and sends nothing); a look at a model -> its card
            try:
                n = int(self.headers.get("Content-Length", 0))
                d = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(d, dict):
                    raise ValueError("a JSON object")
                if u.path == "/measure-ask":
                    b = current_board()
                    a = shapes3d.add_ask(d, b.cj_path if b else None)
                    self._send(200, json.dumps({"ok": True, "id": a["id"], "ask": a}))
                elif u.path == "/check-model":
                    ca = shapes3d.check_model(str(d.get("card") or ""), d.get("verdict"), d.get("note"))
                    self._send(200, json.dumps({"ok": True, "checked_against": ca}))
                else:
                    ids = d.get("ids") or []
                    if not isinstance(ids, list) or not ids:
                        raise ValueError("ids: a list of ask ids")
                    if (q.get("dry") or ["0"])[0] == "1":
                        reqs, skipped = shapes3d.cravado_plan(ids)
                        self._send(200, json.dumps({"ok": True, "dry": True, "would_send": reqs, "skipped": skipped,
                                                    "note": "dry run: %d request(s) to cravado, nothing sent" % len(reqs)}))
                    else:
                        reqs, res, skipped, sent = shapes3d.cravado_send(ids)
                        self._send(200, json.dumps({"ok": bool(sent), "sent": sent, "results": res, "skipped": skipped,
                                                    "note": "%d ask(s) sent to cravado" % len(sent)}))
            except (ValueError, TypeError) as e:
                self._send(400, json.dumps({"ok": False, "error": str(e)}))
            except Exception as e:
                self._send(500, json.dumps({"ok": False, "error": "%s: %s" % (type(e).__name__, e)}))
            return
        if u.path != "/save":
            self._send(404, "{}")
            return
        n = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(n)
        try:
            parsed = json.loads(data)
            assert isinstance(parsed.get("strokes"), list)
            mv = parsed.get("moves", {})
            assert isinstance(mv, dict)
            for v in mv.values():          # [dx, dy] or, with a rotation, [dx, dy, rot]
                assert isinstance(v, list) and len(v) in (2, 3)
                assert all(isinstance(x, (int, float)) for x in v)
        except Exception:
            self._send(400, json.dumps({"ok": False, "err": "bad payload"}))
            return
        # board, write and mirror under the switch lock (re-entrant: Board.save takes it too), so a version switch
        # never lands between them: no save into a viewed version's folder, no old drawing over a new current
        with _save_lock:
            if _wp and versions.viewing(_wp):
                self._send(409, json.dumps({"ok": False, "err": "viewing %s: make it current to change it" % versions.viewing(_wp)}))
                return
            _v = q.get("v", [""])[0]         # the version the page believes it is drawing on
            if _v and _wp and versions.current_id(_wp) not in (None, _v):
                self._send(409, json.dumps({"ok": False, "stale": True, "err": "this page shows %s but %s is current: reload" % (_v, versions.current_id(_wp))}))
                return
            b = current_board()
            if b is None:
                self._send(503, json.dumps({"ok": False, "err": "no board open"}))
                return
            res = b.save(data, parsed)
            versions.sync(b.cj_path)         # the current version's snapshot follows the drawing
        self._send(200, json.dumps(res))


# ------------------------------------------------------------------ main

def running_server(port):
    """The /current of a trilha server on this port, or None."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/current" % port, timeout=2) as r:
            return json.load(r)
    except (urllib.error.URLError, ValueError, OSError):
        return None


# ---- http and https on the same port (2026-10-27, Edson via oracle: "lets make https a standard for the tools"). Since the
# 2026-11-04 cleanup this is the studio's shared studio/oraculo/both.py (it was a copy of cravado's _BothMixin here): a
# connection whose first byte is 0x16 (a TLS ClientHello) is wrapped with the studio's certificate (studio/oraculo/certs);
# anything else stays plain http, so every old link keeps working. No certificate on disk = plain http only.
# APPENDED to sys.path (never inserted): studio/oraculo must never shadow trilha's own modules. A clone outside studio/
# (no ../oraculo) starts on plain http with the fallback class.
sys.path.append(os.path.join(HERE, "..", "oraculo"))
try:
    from both import BothServer
except ImportError:
    class BothServer(http.server.ThreadingHTTPServer):
        daemon_threads = True
        tls = None


def main():
    args = list(sys.argv[1:])
    port = DEFAULT_PORT
    if "--port" in args:
        i = args.index("--port")
        port = int(args[i + 1])
        del args[i:i + 2]
    if args:
        cj = set_pointer(args[0])
        name, _ = project_name(cj)
        cur = running_server(port)
        if cur is not None:
            b = Board(cj)
            print("Trilha server already up on port %d: switched it to %s" % (port, name))
            print("  %s (%d strokes drawn)" % (cj, b.stroke_count()))
            print("  On the iPad:  http://%s:%d   (or http://%s:%d)" % (local_name(), port, lan_ip(), port))
            print("  On this Mac:  http://localhost:%d" % port)
            return
    elif running_server(port) is not None:
        sys.exit("a trilha server already answers on port %d" % port)

    srv = BothServer(("0.0.0.0", port), H)
    b = current_board()
    print("Trilha server; current board: %s" % (b.cj_path if b else "none (%s)" % (_cache["error"] or "pointer empty")))
    if b:
        print("Saves to                : %s" % b.out_path)
    print("Board pointer           : %s" % POINTER)
    print()
    print("  On the iPad (same WiFi):  http://%s:%d   (or http://%s:%d)" % (local_name(), port, lan_ip(), port))
    print("  On this Mac           :  http://localhost:%d" % port)
    print()
    print("Ctrl-C to stop.")
    srv.serve_forever()


if __name__ == "__main__":
    main()
