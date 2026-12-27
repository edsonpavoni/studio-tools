"""fast.py · cravado 0.3's speed module (from the cravado-fast fork, merged 2026-11-05; MERGE-0.3.md).

Why each piece exists: system/optimize/research/reports/Cravado drawing to 3D speed.md (2026-11-04).
  - status line on arrival          (#2: first sign of life in ~0 s, no model involved; prose rule 26 ran 1 in 75 turns)
  - /api/changes                    (#1: the portrait 3D pane never reloaded by itself; stat-only so it can be polled)
  - PARAMS + /api/params            (#11: the model passes ~10 numbers instead of ~1,200 tokens of retyped script)
  - warm worker                     (#12: imports paid once; a rebuild costs only the script's own time)
  - drawing session (runner)        (headless `claude -p` per project answers the drawings; the cravado session is told AFTER each turn)
Standard library only (the server runs on the system python3).
"""
import ast, json, math, os, pathlib, queue, subprocess, threading, time, uuid

HERE = pathlib.Path(__file__).resolve().parent            # studio/cravado
ROOTS = []                                                # the known projects' folders (server.main sets them): builds may run there
VENVS = {"shapeopt": pathlib.Path.home() / ".venvs" / "shapeopt" / "bin" / "python",
         "cravado": pathlib.Path.home() / ".venvs" / "cravado" / "bin" / "python"}
MODEL_EXT = (".stl", ".glb", ".3mf", ".obj")
RUNNER_DIR = HERE / ".runner"
import shutil as _sh
# Oraculo / launchd start the server without the login PATH: find the CLI ourselves
CLAUDE_BIN = _sh.which("claude") or next((str(p) for p in (pathlib.Path.home() / ".local" / "bin" / "claude", pathlib.Path("/opt/homebrew/bin/claude")) if p.exists()), "claude")


def inside_fork(p):
    """0.3: inside studio/cravado or inside a known project's folder (the name is kept from the fork)"""
    rp = pathlib.Path(p).resolve()
    for root in [HERE, *ROOTS]:
        try:
            rp.relative_to(pathlib.Path(root).resolve())
            return True
        except ValueError:
            pass
    return False


# ---------------------------------------------------------------- status lines (speed item a)
STATUS = {"image": ("reading your drawing…", "lendo o desenho…"), "text": ("reading your message…", "lendo a mensagem…")}


def status_line(kind):
    en, pt = STATUS["image" if kind in ("image", "drawing") else "text"]
    return {"who": "it", "kind": "status", "auto": True, "text": en, "text_pt": pt,
            "at": time.strftime("%H:%M"), "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "t": round(time.time(), 3)}


_CHAT = threading.Lock()


def append_chat(chat_file, msg):
    chat_file = pathlib.Path(chat_file)
    chat_file.parent.mkdir(parents=True, exist_ok=True)
    with _CHAT, chat_file.open("a+b") as h:                 # one write a line: two long messages at once never mix
        cut = b""
        if h.seek(0, 2):
            h.seek(-1, 2); cut = b"" if h.read(1) == b"\n" else b"\n"      # the last line was cut: this one starts on its own
        h.write(cut + (json.dumps(msg, ensure_ascii=False) + "\n").encode())


def said_at(msg):
    """when a chat line was said, epoch seconds; None when it does not say (the older lines only have `ts`)"""
    msg = msg or {}
    if isinstance(msg.get("t"), (int, float)):
        return msg["t"]
    try:
        return time.mktime(time.strptime(str(msg.get("ts"))[:19], "%Y-%m-%d %H:%M:%S"))
    except (ValueError, OverflowError):
        return None


def last_it_line(chat_file, tail=16384):
    """the newest who:'it' message and the line count, reading only the file's tail (cheap enough to poll)"""
    p = pathlib.Path(chat_file)
    if not p.is_file():
        return None, 0
    size = p.stat().st_size
    with p.open("rb") as h:
        if size > tail:
            h.seek(size - tail)
        chunk = h.read().decode("utf-8", "replace")
    lines = [l for l in chunk.split("\n") if l.strip()]
    if size > tail:
        lines = lines[1:]                     # the first line may be cut
    last = None
    for l in reversed(lines):
        try:
            m = json.loads(l)
        except Exception:
            continue
        if isinstance(m, dict) and m.get("who") == "it":
            last = m; break
    n = _count_lines(p)
    return last, n


_count_cache = {}


def _count_lines(p):
    st = p.stat()
    k = str(p)
    c = _count_cache.get(k)
    if c and c[0] == st.st_mtime_ns and c[1] == st.st_size:
        return c[2]
    n = sum(1 for l in p.open("rb") if l.strip())
    _count_cache[k] = (st.st_mtime_ns, st.st_size, n)
    return n


# ---------------------------------------------------------------- changes (speed item b)
_FILES, _SCAN = {}, threading.Lock()      # folder: {name: (state, when it was first seen like that)}


def changes(folder, since, named=()):
    """(now, names) of what changed after `since`: the models, drawings and assembly.json in the assembly folder, kinds.json beside
    it, and the files the manifest names in other folders (`named`, answered as the manifest writes them). Stat only. Also what
    was put in place with an older date (a sync does that): a file in another state than at the last look counts from this look."""
    folder = str(folder)
    with _SCAN:
        now = time.time()                    # before looking: what is saved while we look is told next time too
        found = {}
        with os.scandir(folder) as it:
            for e in it:
                n = e.name.lower()
                if (n.endswith(MODEL_EXT + (".svg",)) or n == "assembly.json") and e.is_file():
                    try:
                        found[e.name] = e.stat()
                    except OSError:
                        pass                 # gone meanwhile
        for name, path in [("kinds.json", os.path.join(os.path.dirname(folder), "kinds.json"))] + [(f, os.path.join(folder, f)) for f in named]:
            try:
                found[name] = os.stat(path)
            except (OSError, ValueError):
                pass
        last, new = _FILES.get(folder), {}
        for name, st in found.items():
            state = (st.st_mtime_ns, st.st_size, st.st_ino)
            was = last.get(name) if last is not None else (state, 0)
            new[name] = was if was and was[0] == state else (state, now)
        _FILES[folder] = new
        return now, sorted(n for n, st in found.items() if since < st.st_mtime <= now or new[n][1] > since)      # a date in the future says nothing: told once, when it is first seen


# ---------------------------------------------------------------- PARAMS (speed item c)
def read_header(script):
    """PARAMS / BUILDS / VENV top-level literals of a part script, by ast (the script is never run for this)"""
    src = pathlib.Path(script).read_text()
    if "PARAMS" not in src:
        return None
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("PARAMS", "BUILDS", "VENV"):
                try:
                    found[name] = ast.literal_eval(node.value)
                except Exception:
                    pass
    if not isinstance(found.get("PARAMS"), dict):
        return None
    venv = found.get("VENV") or ("cravado" if "build123d" in src else "shapeopt")
    return {"params": found["PARAMS"], "builds": found.get("BUILDS") or [], "venv": venv}


def overrides_path(script):
    s = pathlib.Path(script)
    return s.with_name(s.stem + ".params.json")


def load_overrides(script):
    p = overrides_path(script)
    try:
        ov = json.loads(p.read_text()) if p.is_file() else {}
        return ov if isinstance(ov, dict) else {}
    except Exception:
        return {}


def script_info(folder, script, assembly=None):
    h = read_header(script)
    if not h:
        return None
    ov = load_overrides(script)
    params = []
    for name, d in h["params"].items():
        d = d if isinstance(d, dict) else {"value": d}
        default = d.get("value")
        val = ov.get(name, default)
        params.append({"name": name, "value": val, "default": default, "min": d.get("min"), "max": d.get("max"),
                       "step": d.get("step"), "unit": d.get("unit", ""), "label": d.get("label", name), "note": d.get("note", ""),
                       "changed": name in ov and ov[name] != default})
    builds = set(h["builds"])
    parts = []
    for it in (assembly or {}).get("parts", []):
        stems = {pathlib.Path(x).stem for x in (it.get("file"), it.get("print_file")) if x}
        if stems & builds:
            parts.append(it.get("name"))
    s = pathlib.Path(script)
    return {"script": str(s.relative_to(folder)), "part": parts, "builds": h["builds"], "venv": h["venv"],
            "overrides": overrides_path(s).name if overrides_path(s).is_file() else None,
            "preview_pending": (s.parent / (s.stem + ".preview-pending")).is_file(), "params": params}


def list_scripts(folder):
    folder = pathlib.Path(folder)
    a = None
    if (folder / "assembly.json").is_file():
        try:
            a = json.loads((folder / "assembly.json").read_text())
        except Exception:
            a = None
    out = []
    for s in sorted(folder.glob("*.py")):
        info = script_info(folder, s, a)
        if info:
            out.append(info)
    return out


def coerce(values, header):
    """numbers only, clamped to min..max; unknown names are an error"""
    out, bad = {}, []
    for k, v in (values or {}).items():
        d = header["params"].get(k)
        if d is None:
            bad.append(k); continue
        d = d if isinstance(d, dict) else {"value": d}
        try:
            x = float(v)
            if isinstance(v, bool) or not math.isfinite(x):      # NaN goes through min and max and lands in the file
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            bad.append(k); continue
        if d.get("min") is not None:
            x = max(float(d["min"]), x)
        if d.get("max") is not None:
            x = min(float(d["max"]), x)
        if isinstance(d.get("value"), int) and not isinstance(d.get("value"), bool) and float(x).is_integer():
            x = int(x)
        out[k] = x
    return out, bad


# ---------------------------------------------------------------- warm worker (speed item d)
class Worker:
    """one long-lived `<venv>/bin/python worker.py`; one job at a time; restarted when it dies, and the job that found it
    dead runs as a plain subprocess instead (so a crash never costs Edson a build)"""

    def __init__(self, venv):
        self.venv, self.py = venv, VENVS[venv]
        self.lock = threading.Lock()
        self.proc, self.ready, self.n = None, None, 0
        self.log = pathlib.Path.home() / ".cache" / "cravado" / ("worker-%s.log" % venv)

    def start(self):
        if not self.py.is_file():
            return False
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen([str(self.py), "-u", str(HERE / "worker.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=open(self.log, "a"), text=True, bufsize=1, cwd=str(HERE))
        line = self.proc.stdout.readline()
        try:
            self.ready = json.loads(line)
            return True
        except Exception:
            self.proc.kill(); self.proc = None
            return False

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def run(self, script, env=None, check=None, timeout=180, check_changed=False):
        with self.lock:
            mode = "warm"
            if not self.alive():
                mode = "cold"
                if not self.start():
                    return self.subprocess(script, env, check, timeout)
            self.n += 1
            req = {"id": self.n, "script": str(script), "env": env or {}, "check": check or [], "check_changed": check_changed}
            try:
                self.proc.stdin.write(json.dumps(req) + "\n"); self.proc.stdin.flush()
                res = self._read(timeout)
                if res is None:
                    raise RuntimeError("worker timed out or died")
                res["worker"] = mode
                return res
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
                self.proc = None
                return self.subprocess(script, env, check, timeout)

    def _read(self, timeout):
        box = {}
        def rd():
            box["line"] = self.proc.stdout.readline()
        t = threading.Thread(target=rd, daemon=True); t.start(); t.join(timeout)
        if t.is_alive() or not box.get("line"):
            return None
        return json.loads(box["line"])

    def subprocess(self, script, env, check, timeout):
        """the fallback: the script in a fresh process (cold imports), same env, same answer shape"""
        script = pathlib.Path(script)
        before = {p: p.stat().st_mtime_ns for p in script.parent.iterdir() if p.suffix.lower() in MODEL_EXT + (".step",)}
        t = time.perf_counter()
        try:
            r = subprocess.run([str(self.py), str(script)], cwd=str(script.parent), env={**os.environ, **(env or {})},
                               capture_output=True, text=True, timeout=timeout)
            ok, err, out = r.returncode == 0, ("" if r.returncode == 0 else r.stderr[-3000:]), r.stdout[-4000:]
        except Exception as e:
            ok, err, out = False, str(e), ""
        ms = (time.perf_counter() - t) * 1000
        files = sorted(str(p) for p in script.parent.iterdir() if p.suffix.lower() in MODEL_EXT + (".step",) and before.get(p) != p.stat().st_mtime_ns)
        return {"ok": ok, "ms": round(ms, 1), "files": files, "stdout": out, "error": err, "checks": {}, "worker": "subprocess"}

    def stop(self):
        if self.alive():
            self.proc.kill()


WORKERS = {v: Worker(v) for v in VENVS}


def _warm(w):
    with w.lock:
        if not w.alive():
            w.start()


def warm_up():
    """start both workers in the background at server start, so the first build is already warm"""
    for w in WORKERS.values():
        threading.Thread(target=_warm, args=(w,), daemon=True).start()


def build(script, venv="shapeopt", values=None, preview=False, check=None, check_changed=False):
    env = {}
    if values:
        env["CRAVADO_PARAMS"] = json.dumps(values)
    if preview:
        env["CRAVADO_PREVIEW"] = "1"
    w = WORKERS.get(venv) or WORKERS["shapeopt"]
    res = w.run(script, env, check, check_changed=check_changed)
    flag = pathlib.Path(script).with_name(pathlib.Path(script).stem + ".preview-pending")
    if res.get("ok"):
        if preview:
            flag.write_text(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
        elif flag.exists():
            flag.unlink()
    return res


_SCRIPTS, _SCRIPTS_LOCK = {}, threading.Lock()


def params_build(folder, script, values=None, reset=False, names=None, preview=False, accept=False, check=False):
    """write the overrides, rebuild through the warm worker, answer with the changed model files. One at a time for a script: two
    devices each read the overrides, and the second erased the first one's slider."""
    with _SCRIPTS_LOCK:
        lock = _SCRIPTS.setdefault(str(pathlib.Path(folder).resolve() / script), threading.Lock()) if inside_fork(pathlib.Path(folder) / script) else threading.Lock()
    with lock:
        return _params_build(folder, script, values, reset, names, preview, accept, check)


def _params_build(folder, script, values, reset, names, preview, accept, check):
    t0 = time.perf_counter()
    folder, script = pathlib.Path(folder), (pathlib.Path(folder) / script).resolve()
    if not inside_fork(script) or not script.is_file() or script.parent != folder.resolve():
        return {"ok": False, "error": "no such script in this assembly folder"}, 404
    h = read_header(script)
    if not h:
        # no PARAMS header: a plain rebuild through the warm worker still works (tools/build.py for any part script)
        if values or reset:
            return {"ok": False, "error": "the script has no PARAMS header: nothing to set"}, 400
        src = script.read_text()
        h = {"params": {}, "builds": [], "venv": "cravado" if "build123d" in src else "shapeopt", "plain": True}
    op = overrides_path(script)
    before = op.read_bytes() if op.is_file() and not h.get("plain") else None
    try:
        ov = json.loads(before) if before else {}
        if not isinstance(ov, dict):
            raise ValueError("not a json object")
    except ValueError as e:
        if not reset or names:               # read as empty it would be written back empty: every other slider lost
            return {"ok": False, "error": "%s cannot be read now (%s): nothing was changed" % (op.name, e)}, 409
        ov = {}
    if reset:
        ov = {k: v for k, v in ov.items() if names and k not in names}
    if values:
        vals, bad = coerce(values, h)
        if bad:
            return {"ok": False, "error": "unknown or non-numeric params: %s" % ", ".join(bad)}, 400
        ov.update(vals)
    defaults = {k: (d.get("value") if isinstance(d, dict) else d) for k, d in h["params"].items()}
    ov = {k: v for k, v in ov.items() if defaults.get(k) != v}          # only real changes are stored
    if h.get("plain"):
        pass
    elif ov:
        tmp = op.with_suffix(".%d.tmp" % threading.get_ident()); tmp.write_text(json.dumps(ov, indent=1) + "\n"); os.replace(tmp, op)
    elif op.exists():
        op.unlink()
    # checks (watertight + volume before/after) cost ~60 ms of STL loading: only when asked (tools/build.py asks)
    want_check = bool(check)
    check = [b for b in h["builds"] if not b.endswith("-print")] if (want_check and h["builds"]) else []
    res = build(script, h["venv"], None, preview and not accept, check,  # the script reads its own .params.json
                check_changed=want_check and not h["builds"])
    if not res.get("ok") and not h.get("plain"):       # the models are still the old ones: so are their numbers
        if before is not None:
            op.write_bytes(before)
        else:
            op.unlink(missing_ok=True)
        ov = load_overrides(script)
        if res.get("files"):             # it wrote some models before it stopped: made again with the numbers that stand
            build(script, h["venv"], None, preview and not accept, [], check_changed=False)
    files = []
    for f in res.get("files", []):
        try:
            files.append(str(pathlib.Path(f).resolve().relative_to(folder.resolve())))
        except ValueError:
            files.append(str(f))
    out = {"ok": bool(res.get("ok")), "ms": res.get("ms"), "total_ms": round((time.perf_counter() - t0) * 1000, 1),
           "worker": res.get("worker"), "files": files, "error": res.get("error", ""), "values": {**defaults, **ov},
           "overrides": ov, "preview": bool(preview and not accept), "checks": res.get("checks", {}), "stdout": (res.get("stdout") or "")[-1500:]}
    return out, 200


# ---------------------------------------------------------------- session runner (speed item g)
def runner_config():
    p = HERE / "runner.json"
    try:
        c = json.loads(p.read_text())
    except Exception:
        c = {}
    return {"model": c.get("model") or "claude-opus-5-5", "effort": c.get("effort") or "medium",
            "max_budget_usd": c.get("max_budget_usd"), "dry_run": bool(c.get("dry_run")), "drawing_session": c.get("drawing_session", True)}


def _key_name(key):
    import hashlib, re
    base = re.sub(r"[^a-z0-9]+", "-", key.lower())[-40:].strip("-")
    return base + "-" + hashlib.sha1(key.encode()).hexdigest()[:8]


class Runner:
    """One headless Claude conversation per project, continued with --resume. Messages that arrive while a turn runs
    are queued and folded into the next turn (two --resume on one session at once would collide)."""

    # deny the test answers to the session under test, and anything that reaches another session or the outside
    DENY = ["SendMessage", "Bash(*reply.py*)", "Bash(*session.sock*)", "Bash(*:8486*)", "Bash(*:8487*)", "Bash(*:8880*)",
            "Bash(*:8871*)", "Bash(*p2s*)", "Read(~/.claude/projects/**)", "Bash(*.claude/projects*)", "WebFetch", "WebSearch"]
    # Edit/Write only inside the fork (acceptEdits also limits itself to the cwd); Bash(python3 *) is still arbitrary
    # code, so CLAUDE.md's "never write outside F" stays the real rule (see FORK.md)
    ALLOW = ["Read", "Glob", "Grep", "Edit(./**)", "Write(./**)",
             "Bash(python3 tools/*)", "Bash(python3 *)", "Bash(~/.venvs/shapeopt/bin/python *)", "Bash(~/.venvs/cravado/bin/python *)",
             "Bash(%s *)" % VENVS["shapeopt"], "Bash(%s *)" % VENVS["cravado"],
             "Bash(cd *)", "Bash(ls *)", "Bash(cat *)", "Bash(head *)", "Bash(tail *)", "Bash(grep *)", "Bash(wc *)"]

    def __init__(self):
        RUNNER_DIR.mkdir(exist_ok=True); (RUNNER_DIR / "logs").mkdir(exist_ok=True)
        self.sessions_file = RUNNER_DIR / "sessions.json"
        self.q = {}
        self.busy = set()
        self.last = {}
        self.lock = threading.Lock()
        self.on_error = None          # callback(key, where, text): posts an 'it' line when a turn fails
        self.on_done = None           # callback(key, rec): after every turn (0.3: tells the cravado session, never before)

    def sessions(self):
        try:
            return json.loads(self.sessions_file.read_text())
        except Exception:
            return {}

    def save_session(self, key, sid):
        with self.lock:
            s = self.sessions(); s[key] = sid
            self.sessions_file.write_text(json.dumps(s, indent=1) + "\n")

    def submit(self, key, content, where=None):
        with self.lock:
            q = self.q.setdefault(key, [])
            q.append({"content": content, "where": where, "t": time.time()})
            start = key not in self.busy
            if start:
                self.busy.add(key)
        if start:
            threading.Thread(target=self._drain, args=(key,), daemon=True).start()
        return True

    def _drain(self, key):
        try:
            while True:
                with self.lock:
                    items = self.q.get(key) or []
                    self.q[key] = []
                    if not items:
                        self.busy.discard(key); return
                prompt = items[0]["content"] if len(items) == 1 else "\n\n".join(
                    "[message %d of %d]\n%s" % (i + 1, len(items), it["content"]) for i, it in enumerate(items))
                self._turn(key, prompt, items[-1].get("where"))
        except Exception as e:
            with self.lock:
                self.busy.discard(key)
            if self.on_error:
                self.on_error(key, None, "runner error: %s" % e)

    def command(self, key):
        c = runner_config()
        sid = self.sessions().get(key)
        settings = {"fastMode": False, "permissions": {"deny": self.DENY, "allow": self.ALLOW}}
        cmd = [CLAUDE_BIN, "-p", "--model", c["model"], "--effort", c["effort"], "--output-format", "stream-json", "--verbose",
               "--permission-mode", "acceptEdits", "--permission-prompts", "none",
               "--setting-sources", "project,local", "--settings", json.dumps(settings),
               "--strict-mcp-config", "--mcp-config", json.dumps({"mcpServers": {}}),
               "--no-chrome", "--name", "cravado-draw-" + _key_name(key)[:30]]
        if c["max_budget_usd"]:
            cmd += ["--max-budget-usd", str(c["max_budget_usd"])]
        if not key.startswith("space:"):           # the project's folder: the drawing session edits and builds there
            root = pathlib.Path(key).parent.parent
            if root.is_dir():
                cmd += ["--add-dir", str(root)]
                for a in ("Edit", "Write"):
                    self_allow = "%s(/%s/**)" % (a, str(root).lstrip("/"))
                    if self_allow not in self.ALLOW:
                        self.ALLOW.append(self_allow)
        if sid:
            cmd += ["--resume", sid]
        else:
            sid = str(uuid.uuid4())
            cmd += ["--session-id", sid]
        cmd += ["--allowedTools", ",".join(self.ALLOW), "--disallowedTools", ",".join(self.DENY)]
        return cmd, sid, c

    def _turn(self, key, prompt, where):
        cmd, sid, c = self.command(key)
        log = RUNNER_DIR / "logs" / ("%s_%s.jsonl" % (_key_name(key), time.strftime("%Y-%m-%d_%H-%M-%S")))
        t0 = time.time()
        rec = {"key": key, "session": sid, "model": c["model"], "started": t0, "log": str(log)}
        self.last[key] = rec
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_CODE_SSE") and k not in ("CLAUDECODE",)}
        env["CRAVADO_DRAW"] = "1"
        with log.open("w") as h:
            h.write(json.dumps({"t": t0, "runner": "start", "cmd": cmd[:-4] + ["…allow/deny lists…"], "prompt": prompt}) + "\n")
            if c["dry_run"]:
                h.write(json.dumps({"t": time.time(), "runner": "dry_run"}) + "\n")
                rec.update(ended=time.time(), rc=0, dry_run=True); return
            p = subprocess.Popen(cmd, cwd=str(HERE), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 text=True, env=env, bufsize=1)
            p.stdin.write(prompt); p.stdin.close()
            first = None
            for line in p.stdout:
                t = time.time()
                try:
                    ev = json.loads(line)
                except Exception:
                    ev = {"raw": line.rstrip("\n")}
                if first is None and ev.get("type") == "assistant":
                    first = t - t0
                if ev.get("type") == "system" and ev.get("subtype") == "init" and ev.get("session_id"):
                    self.save_session(key, ev["session_id"])
                h.write(json.dumps({"t": round(t, 3), "dt": round(t - t0, 3), "ev": ev}) + "\n"); h.flush()
            rc = p.wait()
            err = p.stderr.read()
            h.write(json.dumps({"t": time.time(), "runner": "end", "rc": rc, "stderr": err[-3000:], "secs": round(time.time() - t0, 2)}) + "\n")
        rec.update(ended=time.time(), rc=rc, first_event_s=first, secs=round(time.time() - t0, 2))
        if rc == 0 and not self.sessions().get(key):
            self.save_session(key, sid)
        if rc != 0 and self.on_error:
            self.on_error(key, where, "the session stopped with an error (runner log %s)" % log.name)
        if self.on_done:
            try:
                self.on_done(key, rec)
            except Exception:
                pass

    def state(self):
        return {"model": runner_config()["model"], "busy": sorted(self.busy), "queued": {k: len(v) for k, v in self.q.items() if v},
                "sessions": self.sessions(), "last": self.last}


RUNNER = Runner()
