#!/usr/bin/env python3
"""worker.py · cravado-fast's warm build worker (one long-lived process per venv).

Why (research: Cravado drawing to 3D speed, cad_kernels_viewers §1/§3): a fresh `python make_*.py` pays the imports every
time (trimesh + manifold + shapely, or build123d/OCP: ~0.5-1.5 s). This process imports them once and then execs part
scripts on demand, so a parameter change rebuilds in the script's own time only.

    <venv>/bin/python worker.py            (started by fast.py; speaks one JSON object per line on stdin/stdout)

Request:  {"id": n, "script": "/abs/make_x.py", "env": {"CRAVADO_PARAMS": "{...}", "CRAVADO_PREVIEW": "1"}, "check": ["stem", ...]}
Reply:    {"id": n, "ok": bool, "ms": float, "files": [abs paths of model files written], "stdout": "...", "error": "...",
           "checks": {stem: {"before": {...}, "after": {...}}}}
The first line it prints is {"ready": true, "venv": ..., "import_ms": ...}.

Each run: a fresh namespace (__name__ = "__main__", __file__ = the script), cwd and sys.path[0] = the script's folder,
sibling modules purged from sys.modules (a stale `import make_lid_6705` would hide an edit), os.environ restored after.
One job at a time (chdir is process-wide). Only scripts under the fork folder (F) run here.
"""
import contextlib, functools, importlib, io, json, os, sys, time, traceback

T0 = time.perf_counter()
F = os.path.dirname(os.path.abspath(__file__))
KIND = "none"
try:                                 # the shapeopt venv: trimesh scripts
    import numpy, trimesh, shapely, manifold3d  # noqa: F401
    import trimesh.boolean, trimesh.creation, trimesh.repair  # noqa: F401
    KIND = "trimesh"
except Exception:
    pass
try:                                 # the cravado venv: build123d scripts
    import build123d  # noqa: F401
    KIND = "build123d" if KIND == "none" else KIND + "+build123d"
except Exception:
    pass
IMPORT_MS = (time.perf_counter() - T0) * 1000
MODEL_EXT = (".stl", ".glb", ".3mf", ".step", ".obj")
ROOT = os.path.dirname(os.path.dirname(F))          # 0000 AI: every project's scripts, not only cravado's own folder
sys.dont_write_bytecode = True                      # a .pyc is trusted by its second and its size: an edit inside one second would be missed
real = functools.lru_cache(4096)(os.path.realpath)  # folders only, so a build does not resolve a thousand library files


def ours(mod):
    """is this module (or package folder) one of the studio's scripts? Those are read again at every build, libraries never."""
    d = getattr(mod, "__dict__", {})
    f = d.get("__file__")
    if f and "site-packages" in f:
        return False
    try:
        places = [os.path.dirname(f)] if f else list(d.get("__path__") or [])
        return any((real(p) + os.sep).startswith(ROOT + os.sep) for p in places)
    except (TypeError, ValueError):
        return False


def snapshot(folder):
    out = {}
    try:
        with os.scandir(folder) as it:
            for e in it:
                if e.is_file() and e.name.lower().endswith(MODEL_EXT):
                    out[e.path] = e.stat().st_mtime_ns
    except OSError:
        pass
    return out


def probe(path):
    """watertight + volume of one STL, for build.py's checks (needs trimesh)"""
    try:
        import trimesh as _t
        m = _t.load(path, force="mesh")
        return {"watertight": bool(m.is_watertight), "volume_mm3": round(float(m.volume), 2), "faces": int(len(m.faces)),
                "bounds": [[round(float(v), 2) for v in r] for r in m.bounds]}
    except Exception as e:
        return {"error": str(e)[:200]}


def run(req):
    script = os.path.abspath(req["script"])
    folder = os.path.dirname(script)
    if not script.startswith(ROOT + os.sep) or not os.path.isfile(script):
        return {"ok": False, "error": "script must be a file inside 0000 AI: %s" % script, "files": [], "ms": 0}
    checks = {}
    for stem in req.get("check") or []:
        p = os.path.join(folder, stem + ".stl")
        checks[stem] = {"before": probe(p) if os.path.isfile(p) else None}
    before = snapshot(folder)
    old_env, old_cwd, old_path = dict(os.environ), os.getcwd(), list(sys.path)
    for k, v in (req.get("env") or {}).items():
        os.environ[k] = str(v)
    for name, mod in list(sys.modules.items()):          # purge the project's own modules (siblings, ../proto3 helpers)
        if name != "__main__" and ours(mod):             # one project's `common` was used for another's, and an edited sibling was not seen
            del sys.modules[name]
    importlib.invalidate_caches()
    out, err = io.StringIO(), io.StringIO()
    t = time.perf_counter()
    ok, error = True, ""
    try:
        os.chdir(folder)
        sys.path.insert(0, folder)
        code = compile(open(script).read(), script, "exec")
        g = {"__name__": "__main__", "__file__": script, "__builtins__": __builtins__}
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):   # the script's prints never reach the protocol
            try:
                exec(code, g)
            except SystemExit as e:
                if e.code not in (None, 0):
                    ok, error = False, "exit %s" % e.code
    except Exception:
        ok, error = False, traceback.format_exc()[-3000:]
    finally:
        ms = (time.perf_counter() - t) * 1000
        os.chdir(old_cwd); sys.path[:] = old_path
        os.environ.clear(); os.environ.update(old_env)
    after = snapshot(folder)
    files = sorted(p for p, m in after.items() if before.get(p) != m)
    for stem in checks:
        p = os.path.join(folder, stem + ".stl")
        checks[stem]["after"] = probe(p) if os.path.isfile(p) else None
    if req.get("check_changed"):                         # a script with no BUILDS list: probe what it wrote (no 'before')
        for p in files:
            stem = os.path.splitext(os.path.basename(p))[0]
            if p.lower().endswith(".stl") and stem not in checks and not stem.endswith("-print"):
                checks[stem] = {"before": None, "after": probe(p)}
    s = out.getvalue()
    return {"ok": ok, "ms": round(ms, 1), "files": files, "stdout": s[-4000:], "stderr": err.getvalue()[-2000:], "error": error, "checks": checks}


def main():
    # the protocol gets its own fd; fd 1 is pointed at stderr so a stray C-level print can never corrupt a reply line
    proto = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)
    sys.stdout = proto
    sys.stdout.write(json.dumps({"ready": True, "venv": sys.prefix, "kind": KIND, "import_ms": round(IMPORT_MS, 1), "pid": os.getpid()}) + "\n")
    sys.stdout.flush()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        if req.get("ping"):
            res = {"pong": True}
        else:
            try:
                res = run(req)
            except Exception:
                res = {"ok": False, "error": traceback.format_exc()[-3000:], "files": [], "ms": 0}
        res["id"] = req.get("id")
        proto.write(json.dumps(res) + "\n")
        proto.flush()


if __name__ == "__main__":
    main()
