#!/usr/bin/env python3
"""
supervisor.py — Oraculo's runner: keeps every studio tool running and serves her page (the slip; the wall inside it).

    python3 supervisor.py [tools.json] [--port=8888]     (default: the tools.json beside this
                                                          file, or $ORACULO_TOOLS)

Reads tools.json (re-read when it changes), starts every entry in its own folder, restarts
one that dies (5 s, then doubling to 60 s), and serves the wall on the hub port:

    GET  /              the slip (index.html beside tools.json: today · sprint · mini sprint · tools;
                        it reads next.json, written by next.py); the old wall whole at /wall.html
    GET  /status        JSON: access to the Dropbox folder, the Mac's name, one entry per
                        tool (pages and services), the strays (each with its since: the
                        process start time; newest first since 2026-10-24)
    GET  /log?id=       the last lines of a tool's or a schedule's log (~/Library/Logs/oraculo/<id>.log)
    POST /restart?id=   stop a tool; the loop starts it again within 2 s
    POST /stop?port=    stop a stray (a server a session left running) by its port
    POST /hand          {"url", "label", "project", "session"}: a link a session handed Edson
                        (hand_hook.py, the Stop hook); kept in ~/Library/Logs/oraculo/hands.json,
                        newest first, 30 at most; the port is bridged at once if it needs it
    POST /forget?url=   drop a handed link
    GET  /ledger        the strays ledger: every stray ever seen (strays-ledger.json beside
                        tools.json), with the days it was seen and the links handed from it,
                        newest first by first seen (since 2026-10-24). The discipline: a stray that keeps coming back
                        becomes a tool in tools.json. Page: /ledger.html
    GET  /<file>        any other file beside tools.json (icons, manifest, rendered docs)

An entry's "kind" is "page" (a tool with a page: a tile on the wall, a line in the menu) or
"service" (a server that only other tools use: the laser's eye, Voicebox). A service names
the tool it belongs to in "of"; its state folds into that tool's line.

The clock (2026-10-27). tools.json's top-level "schedules" list holds jobs, not servers:
{"id", "kind": "schedule", "of", "dir", "cmd", "at": "mon 07:00"} (weekly, local time). Once
a minute the runner runs a job whose latest slot has passed and that has not started since
that slot, so a Mac asleep at 07:00 runs it at the next wake, as launchd did. One job at a
time, never twice for a slot (the start is recorded before the job runs, in
~/Library/Logs/oraculo/schedules.json; a job seen for the first time waits for its next slot).
Output in ~/Library/Logs/oraculo/<id>.log. They sit apart from "tools" so the pages and the
menu never draw them; /status carries them as "schedules".

Every entry may answer GET /oraculo.json on its own port with {"hue", "why", "acts"}:
hue in plain·busy·ok·warn·bad (the jeitinho hue code), why = a word or two, acts = a list of
{"title", "url"} (open) or {"title", "post"} (POST). The runner polls it and carries it in
/status; the menu and the wall only read it.

A tool whose port already answers when the runner looks (started by hand with its serve.sh)
is left alone and shown as "external".

The bridge (2026-10-23). A stray that listens on 127.0.0.1 only (python -m http.server
--bind 127.0.0.1, a session's serve.sh) cannot be reached from the iPad. For each such stray
the runner listens on the Mac's own Wi-Fi address at the same port and copies the bytes both
ways, so http://<mac>.local:<port>/ works from the iPad exactly as http://localhost:<port>/
does on the Mac: same paths, same assets, no rewriting. A bridge opens when the stray is
found and closes when it goes. Every stray in /status says how it is reached:
"reach": "direct" (it listens on every address), "bridge", or "none". Pure standard library.
Installed inside ~/Applications/Oraculo.app by install.sh; see README.md.
"""
import http.server
import json
import os
import pathlib
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path.home()


def allow_dataless_files():
    """Dropbox (a File Provider) evicts synced files to "online-only" whenever it likes;
    reading one then needs the kernel to fetch it. Processes started by launchd have
    that materialisation switched OFF by default (open() fails with EDEADLK, "Resource
    deadlock avoided", or reads come back empty), while Terminal-started ones have it
    ON. Switch it on for this process; children inherit it. Found 2026-10-20 22:20 when
    both tools died two seconds after start on freshly edited (evicted) server.py files."""
    import ctypes
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        # IOPOL_TYPE_VFS_MATERIALIZE_DATALESS_FILES=3, IOPOL_SCOPE_PROCESS=0, ..._ON=2 (sys/resource.h)
        r = libc.setiopolicy_np(3, 0, 2)
        return "on" if r == 0 else "failed errno %d" % ctypes.get_errno()
    except Exception as e:
        return "failed: %s" % e


DATALESS = allow_dataless_files()
DEFAULT_TOOLS = pathlib.Path(
    "/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/oraculo/tools.json")


def pick_tools_path():
    for a in sys.argv[1:]:
        if not a.startswith("--"):
            return pathlib.Path(a).expanduser().resolve()
    for var in ("ORACULO_TOOLS", "IPAD_TOOLS"):
        if os.environ.get(var):
            return pathlib.Path(os.environ[var]).expanduser().resolve()
    local = HERE / "tools.json"
    return local if local.exists() else DEFAULT_TOOLS


TOOLS_PATH = pick_tools_path()
FOLDER = TOOLS_PATH.parent
ROOT = FOLDER.parent.parent                      # "0000 AI": a server running from inside it is ours
LOG_DIR = HOME / "Library" / "Logs" / "oraculo"
LOG_DIR.mkdir(parents=True, exist_ok=True)
ENV_PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
HUES = ("plain", "busy", "ok", "warn", "bad")


def log(msg):
    sys.stderr.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    sys.stderr.flush()


def port_open(port, host="127.0.0.1", timeout=0.3):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def local_name():
    n = socket.gethostname().lower()
    if not n.endswith(".local"):
        n += ".local"
    return n


NOVERIFY = ssl._create_unverified_context()      # a tool on https signs its own certificate (DtMF, mkcert)


def get_json(url, timeout=1.5):
    """GET a JSON document; None when the server is down, says 404, or answers nonsense."""
    try:
        with urllib.request.urlopen(url, timeout=timeout, context=NOVERIFY if url.startswith("https") else None) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


class Tool:
    def __init__(self, spec):
        self.spec = spec
        self.id = spec["id"]
        self.kind = spec.get("kind", "page")
        self.proc = None
        self.started = 0.0
        self.restarts = 0
        self.failures = 0            # consecutive quick exits, drives the backoff
        self.next_try = 0.0
        self.last_exit = None
        self.external = False
        self.error = None
        self.oraculo = None          # the tool's own /oraculo.json, when it answers one
        self.bind = None             # "all" | "local" (127.0.0.1 only: not reachable from the iPad), from the port scan
        self.oraculo_at = 0.0
        self.log_path = LOG_DIR / ("%s.log" % self.id)

    @property
    def port(self):
        return int(self.spec["port"])

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def cwd(self):
        return (FOLDER / os.path.expanduser(self.spec["dir"])).resolve()

    def cmd(self):
        return [os.path.expanduser(a) for a in self.spec["cmd"]]

    def start(self):
        cwd = self.cwd()
        env = dict(os.environ, PATH=ENV_PATH, PYTHONUNBUFFERED="1")
        try:
            lf = open(self.log_path, "ab")
            lf.write(("\n--- %s start: %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"),
                                              " ".join(self.cmd()))).encode())
            self.proc = subprocess.Popen(self.cmd(), cwd=str(cwd), env=env,
                                         stdin=subprocess.DEVNULL, stdout=lf, stderr=lf)
            lf.close()
            self.started = time.time()
            self.error = None
            self.external = False
            log("%s: started pid %d in %s" % (self.id, self.proc.pid, cwd))
        except Exception as e:                       # folder denied, python missing…
            self.error = "%s: %s" % (type(e).__name__, e)
            self.proc = None
            self.failures += 1
            self.next_try = time.time() + min(60, 5 * 2 ** min(self.failures, 4))
            log("%s: could not start (%s); retry in %ds" % (self.id, self.error,
                                                            self.next_try - time.time()))

    def reap(self):
        """Called when the process has exited."""
        code = self.proc.returncode
        up = time.time() - self.started
        self.last_exit = {"code": code, "time": time.time(), "uptime": round(up)}
        self.proc = None
        self.restarts += 1
        self.failures = 0 if up > 600 else self.failures + 1
        self.next_try = time.time() + min(60, 5 * 2 ** min(self.failures, 4))
        log("%s: exited %s after %ds; retry in %ds" % (self.id, code, up,
                                                        self.next_try - time.time()))

    def stop(self):
        if self.alive():
            self.proc.terminate()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(3)
            log("%s: stopped" % self.id)
        self.proc = None

    def tick(self):
        if self.proc is not None and self.proc.poll() is not None:
            self.reap()
        if self.alive():
            return
        if port_open(self.port):
            if not self.external:
                log("%s: port %d already answers; leaving it alone (external)" % (self.id, self.port))
            self.external = True
            return
        self.external = False
        if time.time() >= self.next_try:
            self.start()

    def ask(self):
        """Poll the tool's own /oraculo.json (outside the lock; network)."""
        if not (self.alive() or self.external):
            self.oraculo = None
            return
        now = time.time()
        # a tool that never answered one is asked again only every 30 s
        if self.oraculo is None and now - self.oraculo_at < 30:
            return
        self.oraculo_at = now
        j = get_json("%s://127.0.0.1:%d/oraculo.json" % (self.spec.get("scheme", "http"), self.port), timeout=4)   # the eye probes the camera before answering
        if isinstance(j, dict) and j.get("hue") in HUES:
            self.oraculo = {"hue": j["hue"], "why": str(j.get("why", ""))[:40],
                            "acts": [a for a in j.get("acts", []) if isinstance(a, dict) and "title" in a][:6]}
        else:
            self.oraculo = None

    def status(self):
        up = self.alive() or self.external or port_open(self.port)
        state = ("external" if self.external else
                 "up" if (self.alive() and up) else
                 "starting" if self.alive() else
                 "down")
        s = dict(self.spec)
        s.update({"kind": self.kind, "state": state, "up": bool(up),
                  "pid": self.proc.pid if self.alive() else None,
                  "restarts": self.restarts, "last_exit": self.last_exit, "error": self.error,
                  "since": self.started or None, "oraculo": self.oraculo, "log": str(self.log_path),
                  "bind": self.bind})
        return s


DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def last_slot(at, now):
    """The latest weekly slot at or before now, as epoch seconds. at = "mon 07:00", local time."""
    day, hm = at.split()
    h, m = (int(x) for x in hm.split(":"))
    t = time.localtime(now)
    back = (t.tm_wday - DAYS.index(day[:3].lower())) % 7
    slot = time.mktime((t.tm_year, t.tm_mon, t.tm_mday - back, h, m, 0, 0, 0, -1))
    if slot > now:                               # today is the day, the hour not yet
        slot = time.mktime((t.tm_year, t.tm_mon, t.tm_mday - back - 7, h, m, 0, 0, 0, -1))
    return slot


def due(at, now, last):
    """True when the latest slot has passed and the job has not started since it."""
    return (last or 0) < last_slot(at, now)


class Schedule:
    """A job on the clock (kind "schedule"): started in its folder when due, never restarted."""
    def __init__(self, spec):
        self.spec = spec
        self.id = spec["id"]
        self.kind = "schedule"
        self.proc = None
        self.started = 0.0
        self.last_exit = None
        self.error = None
        self.log_path = LOG_DIR / ("%s.log" % self.id)

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def reap(self):
        if self.proc is not None and self.proc.poll() is not None:
            code = self.proc.returncode
            self.last_exit = {"code": code, "time": time.time(), "uptime": round(time.time() - self.started)}
            self.proc = None
            log("%s: done, exit %s after %ds" % (self.id, code, self.last_exit["uptime"]))

    def run(self):
        cwd = (FOLDER / os.path.expanduser(self.spec["dir"])).resolve()
        cmd = [os.path.expanduser(a) for a in self.spec["cmd"]]
        env = dict(os.environ, PATH=ENV_PATH, PYTHONUNBUFFERED="1")
        self.started = time.time()
        try:
            lf = open(self.log_path, "ab")
            lf.write(("\n--- %s run (%s): %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"),
                                                   self.spec["at"], " ".join(cmd))).encode())
            self.proc = subprocess.Popen(cmd, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL,
                                         stdout=lf, stderr=lf, start_new_session=True)
            lf.close()
            self.error = None
            log("%s: due (%s); started pid %d in %s" % (self.id, self.spec["at"], self.proc.pid, cwd))
        except Exception as e:                       # folder denied, script missing: waits for the next slot
            self.error = "%s: %s" % (type(e).__name__, e)
            self.proc = None
            log("%s: could not start (%s); next slot" % (self.id, self.error))

    def status(self, last):
        s = dict(self.spec)
        s.update({"kind": self.kind, "state": "running" if self.alive() else "waiting",
                  "pid": self.proc.pid if self.alive() else None, "last_run": last or None,
                  "last_exit": self.last_exit, "error": self.error, "log": str(self.log_path)})
        return s


LOOPBACK = ("127.0.0.1", "[::1]", "localhost")


def scan_listeners():
    """Every listening TCP socket on the Mac, by port: {port: {"pid", "cmd", "hosts"}}.
    hosts is the set of addresses it listens on, as lsof prints them ("*", "127.0.0.1", "[::1]")."""
    try:
        out = subprocess.run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpcn"],
                             capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return {}
    ports, pid, cmd = {}, None, ""
    for line in out.splitlines():
        if line[:1] == "p":
            pid, cmd = int(line[1:]), ""
        elif line[:1] == "c":
            cmd = line[1:]
        elif line[:1] == "n" and pid is not None and pid != os.getpid():   # not the wall, not our own bridges
            try:
                host, port = line[1:].rsplit(":", 1)
                port = int(port)
            except (ValueError, IndexError):
                continue
            d = ports.setdefault(port, {"pid": pid, "cmd": cmd, "hosts": set()})
            d["hosts"].add(host)
    return ports


def bind_of(hosts):
    """"local" when every address is a loopback one (unreachable from the iPad), else "all"."""
    return "local" if hosts and all(h in LOOPBACK for h in hosts) else "all"


def find_strays(known_ports, own_pids, listeners=None):
    """Listening TCP servers that run from inside the studio folder and are not in tools.json:
    a session's serve.sh left behind. Shown, never killed (except by the stop act)."""
    listeners = scan_listeners() if listeners is None else listeners
    procs = {}
    for port, d in listeners.items():
        pid = d["pid"]
        if port in known_ports or pid in own_pids:
            continue
        procs.setdefault(pid, {"pid": pid, "cmd": d["cmd"], "ports": {}})["ports"][port] = d["hosts"]
    if not procs:
        return []
    try:
        out = subprocess.run(["lsof", "-a", "-p", ",".join(str(p) for p in procs), "-d", "cwd", "-Fpn"],
                             capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return []
    cwd, pid = {}, None
    for line in out.splitlines():
        if line[:1] == "p":
            pid = int(line[1:])
        elif line[:1] == "n" and pid is not None:
            cwd[pid] = line[1:]
    args = {}                                   # the full command line, for the ledger ("python -m http.server 8822 --bind 127.0.0.1")
    try:
        out = subprocess.run(["ps", "-o", "pid=,command=", "-p", ",".join(str(p) for p in procs)],
                             capture_output=True, text=True, timeout=5).stdout
        for line in out.splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2:
                exe, _, rest = parts[1].partition(" ")
                args[int(parts[0])] = (exe.rsplit("/", 1)[-1] + (" " + rest if rest else ""))[:160]
    except Exception:
        pass
    since = {}                                  # when each process started (ps lstart, the real start time; 2026-10-24: the wall orders strays by it, newest first)
    try:
        out = subprocess.run(["ps", "-o", "pid=,lstart=", "-p", ",".join(str(p) for p in procs)],
                             capture_output=True, text=True, timeout=5, env=dict(os.environ, LC_ALL="C")).stdout
        for line in out.splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2:
                since[int(parts[0])] = time.mktime(time.strptime(" ".join(parts[1].split()), "%a %b %d %H:%M:%S %Y"))
    except Exception:
        pass
    strays = []
    for p, d in procs.items():
        c = cwd.get(p, "")
        if not c.startswith(str(ROOT) + "/") and c != str(ROOT):
            continue
        rel = os.path.relpath(c, ROOT)
        for port in sorted(d["ports"]):
            st = {"port": port, "pid": p, "cmd": d["cmd"], "args": args.get(p, d["cmd"]), "dir": rel,
                  "bind": bind_of(d["ports"][port])}
            if p in since:
                st["since"] = since[p]
            strays.append(st)
    return sorted(strays, key=lambda s: (-s.get("since", 0), s["port"]))   # newest first (2026-10-24); note_strays fills a missing since from the ledger


def lan_ips():
    """The Mac's own IPv4 addresses that the iPad can reach (not loopback, not link-local)."""
    try:
        out = subprocess.run(["ifconfig"], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return []
    ips = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("inet "):
            ip = line.split()[1]
            if not ip.startswith("127.") and not ip.startswith("169.254."):
                ips.append(ip)
    return ips


class Bridge(threading.Thread):
    """One loopback-only server made reachable from the iPad: the runner listens on a LAN
    address at the same port and pumps bytes both ways to 127.0.0.1:<port>. Raw TCP, so
    every path, asset and long poll goes through untouched."""
    def __init__(self, ip, port):
        super().__init__(daemon=True, name="bridge-%s-%d" % (ip, port))
        self.ip, self.port, self.closed = ip, port, False
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((ip, port))          # beside the stray's 127.0.0.1 bind: a different address
        self.sock.listen(16)

    def run(self):
        while not self.closed:
            try:
                client, _ = self.sock.accept()
            except OSError:
                break
            threading.Thread(target=self.pair, args=(client,), daemon=True).start()

    def pair(self, client):
        try:
            up = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        except OSError:
            client.close()
            return
        up.settimeout(None)
        client.settimeout(None)
        t = threading.Thread(target=self.pump, args=(client, up), daemon=True)
        t.start()
        self.pump(up, client)
        t.join()
        for s in (client, up):
            try:
                s.close()
            except OSError:
                pass

    @staticmethod
    def pump(src, dst):
        try:
            while True:
                data = src.recv(65536)
                if not data:
                    break
                dst.sendall(data)
        except OSError:
            pass
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    def close(self):
        self.closed = True
        try:
            self.sock.close()
        except OSError:
            pass


class Supervisor:
    def __init__(self):
        self.tools = {}
        self.schedules = {}                   # id -> Schedule, the jobs on the clock
        self.ran = self.load_ran()            # id -> epoch of its last start
        self.config = {"hub_port": 8888, "tools": []}
        self.config_mtime = None
        self.config_error = None
        self.access = "unknown"
        self.strays = []
        self.bridges = {}                     # (ip, port) -> Bridge, one per loopback-only stray
        self.hands = self.load_hands()        # links sessions handed Edson, newest first
        self.ledger = self.load_ledger()      # every stray ever seen, by "dir:port"
        self.lock = threading.Lock()
        self.stopping = False

    def check_access(self):
        try:
            os.listdir(FOLDER)
            self.access = "ok"
        except PermissionError:
            self.access = "denied"
        except FileNotFoundError:
            self.access = "missing"
        return self.access

    def load_config(self):
        try:
            m = TOOLS_PATH.stat().st_mtime
        except OSError as e:
            self.config_error = str(e)
            return
        if m == self.config_mtime:
            return
        try:
            cfg = json.loads(TOOLS_PATH.read_text())
            assert isinstance(cfg.get("tools"), list)
        except Exception as e:
            self.config_error = "%s: %s" % (type(e).__name__, e)
            log("tools.json not usable (%s); keeping the last good one" % self.config_error)
            self.config_mtime = m
            return
        self.config_error = None
        self.config_mtime = m
        self.config = cfg
        with self.lock:
            seen = set()
            for spec in cfg["tools"]:
                seen.add(spec["id"])
                t = self.tools.get(spec["id"])
                if t is None:
                    self.tools[spec["id"]] = Tool(spec)
                elif t.spec != spec:
                    log("%s: definition changed; restarting" % spec["id"])
                    t.stop()
                    self.tools[spec["id"]] = Tool(spec)
            for tid in [k for k in self.tools if k not in seen]:
                self.tools[tid].stop()
                del self.tools[tid]
            specs = {j["id"]: j for j in cfg.get("schedules", [])}
            for jid, spec in specs.items():
                j = self.schedules.get(jid)
                if j is None or j.spec != spec:
                    new = Schedule(spec)
                    if j is not None:                # a running job keeps running; the new spec takes the next slot
                        new.proc, new.started = j.proc, j.started
                    self.schedules[jid] = new
                if jid not in self.ran:              # first sight: wait for the next slot, never fire at once
                    self.ran[jid] = last_slot(spec["at"], time.time())
                    self.save_ran()
            for jid in [k for k in self.schedules if k not in specs]:
                del self.schedules[jid]
        log("tools.json loaded: %s" % ", ".join(t["id"] for t in cfg["tools"] + cfg.get("schedules", [])))

    RAN_PATH = LOG_DIR / "schedules.json"

    def load_ran(self):
        try:
            return json.loads(self.RAN_PATH.read_text())
        except Exception:
            return {}

    def save_ran(self):
        try:
            self.RAN_PATH.write_text(json.dumps(self.ran, indent=1))
        except OSError as e:
            log("schedules: %s" % e)

    def clock(self, now):
        """Once a minute: start the first due job, if none is running (one at a time)."""
        for j in self.schedules.values():
            j.reap()
        if any(j.alive() for j in self.schedules.values()):
            return
        for j in self.schedules.values():
            if due(j.spec["at"], now, self.ran.get(j.id)):
                self.ran[j.id] = now                 # recorded before it runs: a crash never runs it twice
                self.save_ran()
                j.run()
                return

    def loop(self):
        n = 0
        while not self.stopping:
            if n % 5 == 0:
                self.check_access()
                self.load_config()
            with self.lock:
                for t in list(self.tools.values()):
                    try:
                        t.tick()
                    except Exception as e:
                        log("%s: tick failed: %s" % (t.id, e))
                if n % 30 == 0:
                    try:
                        self.clock(time.time())
                    except Exception as e:
                        log("clock: %s" % e)
            n += 1
            time.sleep(2)

    def ask_loop(self):
        """Every 3 s ask each running tool for its /oraculo.json; every 30 s look for strays."""
        n = 0
        while not self.stopping:
            with self.lock:
                tools = list(self.tools.values())
            for t in tools:
                try:
                    t.ask()
                except Exception as e:
                    log("%s: ask failed: %s" % (t.id, e))
            if n % 10 == 0 or n in (2, 4):      # 2, 4: the tools are not listening yet on the first scan
                try:
                    known = {t.port for t in tools} | {int(self.config.get("hub_port", 8888))}
                    own = {t.proc.pid for t in tools if t.alive()}
                    listeners = scan_listeners()
                    for t in tools:
                        t.bind = bind_of(listeners[t.port]["hosts"]) if t.port in listeners else None
                    self.strays = find_strays(known, own, listeners)
                    self.note_strays(self.strays)
                    self.sync_bridges()
                except Exception as e:
                    log("strays: %s" % e)
            n += 1
            time.sleep(3)

    HANDS_PATH = LOG_DIR / "hands.json"
    LEDGER_PATH = FOLDER / "strays-ledger.json"   # in Dropbox, beside tools.json: part of the studio's record

    def load_ledger(self):
        try:
            d = json.loads(self.LEDGER_PATH.read_text())
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}

    def save_ledger(self):
        try:
            self.LEDGER_PATH.write_text(json.dumps(self.ledger, indent=1, sort_keys=True) + "\n")
        except OSError as e:
            log("ledger: %s" % e)

    def note_strays(self, strays):
        """Every stray seen goes in the ledger: first and last seen, the days it was up, its command.
        Written only when something is new (a stray, a day)."""
        today = time.strftime("%Y-%m-%d")
        changed = False
        for st in strays:
            key = "%s:%d" % (st["dir"], st["port"])
            e = self.ledger.get(key)
            if e is None:
                e = self.ledger[key] = {"dir": st["dir"], "port": st["port"], "cmd": st.get("args", st["cmd"]),
                                        "first_seen": time.time(), "days": [], "handed": 0, "links": []}
                changed = True
            if today not in e["days"]:
                e["days"].append(today)
                changed = True
            e["last_seen"] = time.time()
            if st.get("args") and e.get("cmd") != st["args"]:
                e["cmd"] = st["args"]
                changed = True
            if "since" not in st:                 # ps gave no start time: the first time the runner saw it
                st["since"] = e["first_seen"]
        strays.sort(key=lambda s: (-s.get("since", 0), s["port"]))   # newest first, in place (2026-10-24)
        if changed:
            self.save_ledger()

    def note_hand(self, url):
        """A handed link whose port is a stray right now: count it on that stray's ledger entry."""
        try:
            u = urllib.parse.urlparse(url)
            port, path = int(u.port or 80), u.path or "/"
        except Exception:
            return
        st = next((x for x in self.strays if x["port"] == port), None)
        if not st:
            return
        e = self.ledger.get("%s:%d" % (st["dir"], port))
        if not e:
            return
        e["handed"] = e.get("handed", 0) + 1
        if path not in e["links"]:
            e["links"] = (e["links"] + [path])[-50:]
        self.save_ledger()

    def ledger_rows(self):
        """The ledger, newest first: by first seen (since 2026-10-24; until then most recurrent first)."""
        rows = list(self.ledger.values())
        live = {(x["dir"], x["port"]) for x in self.strays}
        out = []
        for r in sorted(rows, key=lambda r: r.get("first_seen", 0), reverse=True):
            d = dict(r)
            d["live"] = (r["dir"], r["port"]) in live
            out.append(d)
        return out

    def load_hands(self):
        try:
            h = json.loads(self.HANDS_PATH.read_text())
            return h if isinstance(h, list) else []
        except Exception:
            return []

    def save_hands(self):
        try:
            self.HANDS_PATH.write_text(json.dumps(self.hands, indent=1))
        except OSError as e:
            log("hands: %s" % e)

    def hand(self, d):
        """A link a session handed Edson: to the top of the list (one entry per url), then make
        sure its port is reachable from the iPad now, not at the next 30 s scan."""
        url = str(d.get("url", "")).strip()
        if not url.startswith("http"):
            return False
        entry = {"url": url, "label": str(d.get("label", ""))[:80], "project": str(d.get("project", ""))[:80],
                 "session": str(d.get("session", ""))[:8], "time": time.time()}
        with self.lock:
            self.hands = [entry] + [h for h in self.hands if h.get("url") != url]
            self.hands = self.hands[:30]
            tools = list(self.tools.values())
        self.save_hands()
        try:
            known = {t.port for t in tools} | {int(self.config.get("hub_port", 8888))}
            own = {t.proc.pid for t in tools if t.alive()}
            self.strays = find_strays(known, own)
            self.note_strays(self.strays)
            self.sync_bridges()
        except Exception as e:
            log("hand: scan failed: %s" % e)
        self.note_hand(url)
        log("handed: %s (%s)" % (url, entry["project"]))
        return True

    def forget(self, url):
        with self.lock:
            n = len(self.hands)
            self.hands = [h for h in self.hands if h.get("url") != url]
            gone = len(self.hands) != n
        if gone:
            self.save_hands()
        return gone

    def sync_bridges(self):
        """One bridge per (LAN address, loopback-only stray); open the missing, close the gone.
        Sets each stray's "reach": direct · bridge · none."""
        ips = lan_ips()
        want = {(ip, s["port"]) for s in self.strays if s["bind"] == "local" for ip in ips}
        for key in list(self.bridges):
            if key not in want:
                self.bridges.pop(key).close()
                log("bridge %s:%d closed" % key)
        for key in sorted(want - set(self.bridges)):
            try:
                b = Bridge(*key)
                b.start()
                self.bridges[key] = b
                log("bridge %s:%d -> 127.0.0.1:%d" % (key[0], key[1], key[1]))
            except OSError as e:
                log("bridge %s:%d failed: %s" % (key[0], key[1], e))
        for s in self.strays:
            if s["bind"] != "local":
                s["reach"] = "direct"
            elif any(k[1] == s["port"] for k in self.bridges):
                s["reach"] = "bridge"
            else:
                s["reach"] = "none"

    def shutdown(self, *_):
        if self.stopping:
            return
        self.stopping = True
        log("stopping")
        for b in list(self.bridges.values()):
            b.close()
        with self.lock:
            for t in self.tools.values():
                t.stop()
            for j in self.schedules.values():       # a job is left to finish (its own session); its slot is already recorded
                if j.alive():
                    log("%s: left running, pid %d" % (j.id, j.proc.pid))
        os._exit(0)

    def status(self):
        with self.lock:
            tools = [t.status() for t in self.tools.values()]
            schedules = [j.status(self.ran.get(j.id)) for j in self.schedules.values()]
        return {"schedules": schedules, "access": self.access, "folder": str(FOLDER), "config_error": self.config_error,
                "host": local_name(), "hub_port": self.config.get("hub_port", 8888),
                "time": time.time(), "tools": tools, "strays": self.strays, "hands": self.hands,
                "logs": str(LOG_DIR)}


SUP = Supervisor()

FALLBACK_HTML = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Oraculo</title><body style="font:18px/1.5 -apple-system,sans-serif;max-width:640px;margin:60px auto;padding:0 20px;color:#eee;background:#000">
<h1>Oraculo</h1><p>The runner is up but cannot read its folder in Dropbox:</p><pre style="white-space:pre-wrap">%s</pre>
<p>On the Mac: System Settings › Privacy &amp; Security › Files and Folders (or Full Disk Access) › <code>~/Applications/Oraculo.app</code> (Cmd+Shift+G to type the path), switch Dropbox on. This page recovers by itself within 10 s.</p>
<p>Status: <a href="/status" style="color:#8ab4f8">/status</a></p></body>"""


# ---- the ears, for the button on her page (2026-10-24). The app (Oraculo.swift) records; this only passes words.
EARS_STATE = pathlib.Path.home() / ".cache/oracle_ears_state.json"
EARS_CMD = pathlib.Path.home() / ".cache/oracle_ears_cmd"


def oraculo_pid():
    """The app's pid: our parent when she started us, else the one Oraculo running."""
    try:
        pp = os.getppid()
        name = subprocess.run(["ps", "-o", "comm=", "-p", str(pp)], capture_output=True, text=True).stdout.strip()
        if name.endswith("Oraculo"):
            return pp
    except Exception:
        pass
    out = subprocess.run(["pgrep", "-x", "Oraculo"], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else None


EARS_FLAG = pathlib.Path.home() / ".cache/oracle_ears_recording"      # exists while a mic is open; oracle_say.py waits on it
EARS_CLIPS = pathlib.Path.home() / ".cache/oracle_ears_clips"
EARS_PY = pathlib.Path.home() / ".local/share/oracle-ears/venv/bin/python"
EARS_TRANSCRIBE = next((c for c in (HERE / "ears_transcribe.py", FOLDER.parent / "voice/ears_transcribe.py") if c.exists()), None)
EARS_LOG = pathlib.Path.home() / ".cache/oracle_ears.log"
# The device path (2026-10-24 17:30): the page records with its own mic (the iPhone's, the iPad's, the Mac's) and uploads the clip;
# this is only the gate between the page and the transcriber. BROWSER says whether a page is recording and when it last said so.
BROWSER = {"active": False, "live": 0.0}


def ears_set(state, note=""):
    try:
        tmp = EARS_STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps({"state": state, "since": time.time(), "note": note[:120]}))
        os.replace(tmp, EARS_STATE)
    except OSError:
        pass


def ears_begin():
    BROWSER["active"] = True
    BROWSER["live"] = time.time()
    try:
        EARS_FLAG.touch()
    except OSError:
        pass
    subprocess.run(["pkill", "-x", "afplay"], capture_output=True)   # he pressed to talk: she stops mid-sentence
    ears_set("recording")
    return True


def ears_end(state=None, note=""):
    BROWSER["active"] = False
    try:
        EARS_FLAG.unlink()
    except OSError:
        pass
    if state:
        ears_set(state, note)


def ears_clip(body, ext, secs):
    """A clip from the page: saved, then the transcriber runs on it exactly as on a Mac take."""
    if not body:
        return False, "empty clip"
    if not (EARS_PY.exists() and EARS_TRANSCRIBE):
        ears_end("dropped", "the transcriber is not installed")
        return False, "no transcriber"
    EARS_CLIPS.mkdir(parents=True, exist_ok=True)
    ext = ext if ext in ("m4a", "mp4", "webm", "ogg", "wav") else "bin"
    path = EARS_CLIPS / ("page_%d.%s" % (time.time(), ext))
    path.write_bytes(body)
    ears_end("transcribing")
    args = [str(EARS_PY), "-I", str(EARS_TRANSCRIBE), str(path)] + (["--limit"] if secs >= 890 else [])
    env = dict(os.environ, PATH="/opt/homebrew/bin:" + os.environ.get("PATH", "/usr/bin:/bin"))
    with open(EARS_LOG, "a") as lg:
        subprocess.Popen(args, stdout=lg, stderr=lg, env=env, start_new_session=True)
    log("ears: clip from the page, %d bytes, %ss, %s" % (len(body), secs, path.name))
    return True, ""


def ears_watch():
    """A page that stops saying 'still recording' for 15 s has gone (closed, slept): the flag must not stay."""
    while True:
        time.sleep(5)
        if BROWSER["active"] and time.time() - BROWSER["live"] > 15:
            log("ears: the page went quiet while recording; cleared")
            ears_end("cancelled", "the page went away")


def ears_state():
    try:
        d = json.loads(EARS_STATE.read_text())
    except Exception:
        d = {"state": "idle", "since": 0, "note": ""}
    d["app"] = oraculo_pid() is not None
    d["now"] = time.time()
    return d


def ears_command(word):
    """start · stop · toggle · cancel → the app, as a word in a file and SIGUSR2."""
    if word not in ("start", "stop", "toggle", "cancel"):
        return False
    pid = oraculo_pid()
    if not pid:
        log("ears: %s asked but Oraculo is not running" % word)
        return False
    try:
        EARS_CMD.write_text(word)
        os.kill(pid, signal.SIGUSR2)
        return True
    except OSError as e:
        log("ears: could not signal Oraculo (%s)" % e)
        return False


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/ledger":
            self._send(200, json.dumps({"host": local_name(), "time": time.time(), "strays": SUP.ledger_rows()}))
        elif u.path == "/status":
            self._send(200, json.dumps(SUP.status()))
        elif u.path == "/ears":
            if q.get("rec") and BROWSER["active"]:
                BROWSER["live"] = time.time()
            self._send(200, json.dumps(ears_state()))
        elif u.path == "/log":
            tid = q.get("id", [""])[0]
            t = SUP.tools.get(tid) or SUP.schedules.get(tid)     # a job on the clock has a log too
            if not t:
                self._send(404, json.dumps({"error": "no such tool"}))
                return
            n = int(q.get("n", ["80"])[0])
            try:
                lines = t.log_path.read_text(errors="replace").splitlines()[-n:]
            except OSError:
                lines = []
            self._send(200, "\n".join(lines), "text/plain; charset=utf-8")
        else:
            rel = "index.html" if u.path in ("", "/") else u.path.lstrip("/")
            p = (FOLDER / rel)
            try:
                p = p.resolve()
                if FOLDER.resolve() not in p.parents or not p.is_file():
                    raise FileNotFoundError(rel)
                data = p.read_bytes()
            except PermissionError as e:
                self._send(503, FALLBACK_HTML % e, "text/html; charset=utf-8")
                return
            except (FileNotFoundError, NotADirectoryError):
                if rel == "index.html":
                    self._send(503, FALLBACK_HTML % ("index.html not found in %s" % FOLDER),
                               "text/html; charset=utf-8")
                else:
                    self._send(404, "not found", "text/plain")
                return
            ext = p.suffix.lower()
            ctype = {".html": "text/html; charset=utf-8", ".json": "application/json",
                     ".webmanifest": "application/manifest+json", ".png": "image/png",
                     ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml",
                     ".md": "text/markdown; charset=utf-8"}.get(ext, "application/octet-stream")
            self._send(200, data, ctype)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/ears":
            word = (q.get("do") or ["toggle"])[0]
            if word == "begin":            # the page's own mic is open
                ok = ears_begin()
            elif word == "abort":
                ears_end("cancelled", "cancelled")
                ok = True
            else:                          # the Mac's mic, through the app
                ok = ears_command(word)
            self._send(200 if ok else 503, json.dumps({"ok": ok, **ears_state()}))
        elif u.path == "/ears/clip":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
            except Exception:
                body = b""
            try:
                secs = int(float((q.get("secs") or ["0"])[0]))
            except ValueError:
                secs = 0
            ok, err = ears_clip(body, (q.get("ext") or ["m4a"])[0], secs)
            self._send(200 if ok else 400, json.dumps({"ok": ok, "error": err, **ears_state()}))
        elif u.path == "/restart":
            tid = q.get("id", [""])[0]
            t = SUP.tools.get(tid)
            if not t:
                self._send(404, json.dumps({"ok": False, "error": "no such tool"}))
                return
            with SUP.lock:
                if t.external:
                    # started by hand elsewhere: stop whatever holds the port, then adopt it
                    out = subprocess.run(["lsof", "-tnP", "-iTCP:%d" % t.port, "-sTCP:LISTEN"],
                                         capture_output=True, text=True).stdout.split()
                    for pid in out:
                        try:
                            os.kill(int(pid), signal.SIGTERM)
                        except OSError:
                            pass
                    t.external = False
                else:
                    t.stop()
                t.next_try = 0
            log("%s: restart asked" % tid)
            self._send(200, json.dumps({"ok": True}))
        elif u.path == "/hand":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                d = json.loads(self.rfile.read(n).decode("utf-8", "replace")) if n else {}
            except Exception:
                d = {}
            ok = SUP.hand(d) if isinstance(d, dict) else False
            self._send(200 if ok else 400, json.dumps({"ok": ok}))
        elif u.path == "/forget":
            url = (q.get("url") or [""])[0]
            self._send(200, json.dumps({"ok": SUP.forget(url)}))
        elif u.path == "/stop":
            # a stray, by port: only one the last scan found inside the studio folder
            try:
                port = int(q.get("port", ["0"])[0])
            except ValueError:
                port = 0
            s = next((s for s in SUP.strays if s["port"] == port), None)
            if not s:
                self._send(404, json.dumps({"ok": False, "error": "no such stray"}))
                return
            try:
                os.kill(s["pid"], signal.SIGTERM)
                log("stray on %d (pid %d, %s) stopped" % (port, s["pid"], s["dir"]))
                SUP.strays = [x for x in SUP.strays if x["pid"] != s["pid"]]
                SUP.sync_bridges()
                self._send(200, json.dumps({"ok": True}))
            except OSError as e:
                self._send(500, json.dumps({"ok": False, "error": str(e)}))
        else:
            self._send(404, json.dumps({"ok": False}))


def main():
    log("Oraculo's runner; tools.json = %s" % TOOLS_PATH)
    log("dataless-file materialisation: %s" % DATALESS)
    SUP.check_access()
    SUP.load_config()
    if SUP.access != "ok":
        log("folder not readable (%s): the wall will say so and keep trying" % SUP.access)
    signal.signal(signal.SIGTERM, SUP.shutdown)
    signal.signal(signal.SIGINT, SUP.shutdown)
    threading.Thread(target=SUP.loop, daemon=True).start()
    threading.Thread(target=SUP.ask_loop, daemon=True).start()
    port = int(SUP.config.get("hub_port", 8888))
    for a in sys.argv[1:]:
        if a.startswith("--port="):
            port = int(a.split("=", 1)[1])
    # http and https on the same port (2026-10-27, the studio standard): both.py from the tools.json folder (this file
    # runs as a copy in Application Support, the certs live beside both.py); plain http if it cannot be read.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("both", str(FOLDER / "both.py"))
        both = importlib.util.module_from_spec(spec); spec.loader.exec_module(both)
        srv = both.BothServer(("0.0.0.0", port), Handler)
    except Exception as e:
        log("both.py not loaded (%r): the wall is plain http" % (e,))
        srv = http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler)
    srv.daemon_threads = True
    log("wall: http://localhost:%d  (iPad: http://%s:%d)" % (port, local_name(), port))
    threading.Thread(target=ears_watch, daemon=True).start()
    # The same page over https (2026-10-24): a phone's or iPad's mic only opens on a secure origin. The certificate is
    # the studio's one (mkcert, in ./certs, moved from DtMF 2026-10-24; the phone trusts its root through DtMF's door at :8882).
    # hub_tls_port / hub_certs in tools.json.
    tls_port = int(SUP.config.get("hub_tls_port", 8889))
    certs = pathlib.Path(os.path.expanduser(SUP.config.get("hub_certs", str(FOLDER / "certs"))))
    if tls_port and (certs / "cert.pem").exists() and (certs / "key.pem").exists():
        try:
            import ssl
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(str(certs / "cert.pem"), str(certs / "key.pem"))
            tls = http.server.ThreadingHTTPServer(("0.0.0.0", tls_port), Handler)
            tls.daemon_threads = True
            tls.socket = ctx.wrap_socket(tls.socket, server_side=True, do_handshake_on_connect=False)
            threading.Thread(target=tls.serve_forever, daemon=True).start()
            log("ear: https://%s:%d  (the device's own mic)" % (local_name(), tls_port))
        except Exception as e:
            log("https door not opened: %r" % (e,))
    else:
        log("https door not opened: no certs at %s" % certs)
    try:
        srv.serve_forever()
    finally:
        SUP.shutdown()


if __name__ == "__main__":
    main()
