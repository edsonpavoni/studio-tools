"""Shared bits of the trilha-3d tests (the fork's ladder, FORK.md). Offline always: the network is a
local stub (`Stub`), cravado is a stub, KiCad is a stub serving STEPs already in module3d/cache.

Nothing here writes the real library/, asks.json, sandbox/ or studio/cravado: `scratch_lib()` and
`point_shapes3d()` move shapes3d's LIB / ASKS / CRAVADO / KICAD_RAW to a temp dir, and `RealHashes`
proves it (hash before, hash after)."""

import hashlib
import http.server
import json
import os
import shutil
import struct
import tempfile
import threading

import common                     # noqa: F401  (puts the fork on sys.path)

HERE = common.HERE
LIB = os.path.join(HERE, "library")
M3D_CACHE = os.path.join(HERE, "module3d", "cache")
VENV3D = os.path.expanduser("~/.venvs/trilha-3d/bin/python")
SANDBOX = os.path.join(HERE, "sandbox")
DEAD = "http://127.0.0.1:9/"      # discard port: nothing listens, a fetch fails at once

# a KiCad STEP every machine with the fork has (module3d's cache), served by the stub as "kicad"
KICAD_REL = "Resistor_SMD.3dshapes/R_0603_1608Metric.step"
KICAD_FILE = os.path.join(M3D_CACHE, "kicad-Resistor_SMD__R_0603_1608Metric.step")


def box_stl(w=2.0, h=1.0, z=0.5):
    """a closed binary STL box, centred in x/y, z 0..z"""
    xs, ys, zs = (-w / 2, w / 2), (-h / 2, h / 2), (0, z)
    P = [(x, y, zz) for zz in zs for y in ys for x in xs]
    F = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4),
         (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
    out = bytearray(b"trilha-3d test box".ljust(80, b" ")) + struct.pack("<I", len(F))
    for a, b, c in F:
        out += struct.pack("<12fH", 0, 0, 0, *P[a], *P[b], *P[c], 0)
    return bytes(out)


class Stub:
    """A local HTTP server: {path: bytes}; every GET is counted in .hits. POSTs are refused and counted
    in .posts (a test that ever POSTs to the cravado stub fails on it)."""

    def __init__(self, files=None):
        self.files, self.hits, self.posts = dict(files or {}), [], []
        stub = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                stub.hits.append(self.path)
                data = stub.files.get(self.path.split("?")[0])
                if data is None:
                    self.send_response(404); self.end_headers(); return
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                stub.posts.append(self.path)
                self.send_response(405); self.end_headers()

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d" % self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def write_card(lib, cid, **fields):
    d = os.path.join(lib, cid)
    os.makedirs(d, exist_ok=True)
    c = {"id": cid, "name": cid}
    c.update(fields)
    json.dump(c, open(os.path.join(d, "card.json"), "w"), indent=1)
    return c


def scratch_lib(copy=()):
    """a temp library/ (+ the named real cards copied in, with their files). -> (root, lib, asks path)"""
    root = tempfile.mkdtemp(prefix="trilha3d-test-")
    lib = os.path.join(root, "library")
    os.makedirs(lib)
    for cid in copy:
        shutil.copytree(os.path.join(LIB, cid), os.path.join(lib, cid))
    asks = os.path.join(root, "asks.json")
    json.dump([], open(asks, "w"))
    return root, lib, asks


def point_shapes3d(shapes3d, lib, asks, cravado=DEAD, kicad=DEAD):
    """shapes3d's module globals -> the scratch ones; -> a restore function"""
    old = {k: getattr(shapes3d, k) for k in ("LIB", "ASKS", "CRAVADO", "KICAD_RAW")}
    shapes3d.LIB, shapes3d.ASKS, shapes3d.CRAVADO, shapes3d.KICAD_RAW = lib, asks, cravado.rstrip("/"), kicad
    shapes3d._cravado_seen.clear()
    shapes3d._failed.clear()

    def restore():
        for k, v in old.items():
            setattr(shapes3d, k, v)
        shapes3d._cravado_seen.clear()
        shapes3d._failed.clear()
    return restore


def env3d(lib, asks, cravado=DEAD, kicad=DEAD):
    return {"TRILHA3D_LIB": lib, "TRILHA3D_ASKS": asks, "TRILHA3D_CRAVADO": cravado.rstrip("/"),
            "TRILHA3D_KICAD_RAW": kicad, "OFFLINE": "1"}


# ------------------------------------------------------------------ a small board, built by hand

def board(parts, rot=None):
    """circuit.json for parts = [{name, mpn?, lcsc?, pads: [(x, y, hints, smd)], cad: {...}, w, h, rot}]"""
    cj = [{"type": "pcb_board", "pcb_board_id": "b0", "width": 60, "height": 40, "center": {"x": 0, "y": 0},
           "num_layers": 1, "thickness": 1.6}]
    for i, p in enumerate(parts):
        sc, pc = "sc%d" % i, "pc%d" % i
        src = {"type": "source_component", "source_component_id": sc, "name": p["name"]}
        if p.get("mpn") is not None:
            src["manufacturer_part_number"] = p["mpn"]
        if p.get("lcsc"):
            src["supplier_part_numbers"] = {"jlcpcb": [p["lcsc"]]}
        xs = [q[0] for q in p["pads"]] or [0]
        ys = [q[1] for q in p["pads"]] or [0]
        cj.append(src)
        cj.append({"type": "pcb_component", "pcb_component_id": pc, "source_component_id": sc,
                   "center": {"x": sum(xs) / len(xs), "y": sum(ys) / len(ys)}, "width": p.get("w", 2),
                   "height": p.get("h", 1), "rotation": p.get("rot", 0), "layer": "top"})
        for j, (x, y, hints, smd) in enumerate(p["pads"]):
            if smd:
                cj.append({"type": "pcb_smtpad", "pcb_smtpad_id": "%s_p%d" % (pc, j), "pcb_component_id": pc,
                           "shape": "rect", "x": x, "y": y, "width": 0.8, "height": 0.8, "layer": "top",
                           "port_hints": hints})
            else:
                cj.append({"type": "pcb_plated_hole", "pcb_plated_hole_id": "%s_h%d" % (pc, j), "pcb_component_id": pc,
                           "shape": "circle", "x": x, "y": y, "hole_diameter": 1.0, "outer_diameter": 1.8,
                           "layers": ["top", "bottom"], "port_hints": hints})
        cad = {"type": "cad_component", "cad_component_id": "cad%d" % i, "source_component_id": sc,
               "pcb_component_id": pc, "position": {"x": sum(xs) / len(xs), "y": sum(ys) / len(ys), "z": 0.7},
               "rotation": {"x": 0, "y": 0, "z": p.get("rot", 0)}, "layer": "top"}
        cad.update(p.get("cad") or {})
        cj.append(cad)
    return cj


def two_pads(x, y, smd=True, dx=1.6):
    return [(x - dx / 2, y, ["pin1", "1"], smd), (x + dx / 2, y, ["pin2", "2"], smd)]


def board_dir(cj, name="t3d", files=None):
    """<tmp>/<name>/dist/index/circuit.json (+ files: {name: json}) -> (root, circuit.json path)"""
    root = tempfile.mkdtemp(prefix="trilha3d-board-")
    d = os.path.join(root, name, "dist", "index")
    os.makedirs(d)
    p = os.path.join(d, "circuit.json")
    json.dump(cj, open(p, "w"))
    for fn, data in (files or {}).items():
        json.dump(data, open(os.path.join(d, fn), "w"))
    return root, p


# ------------------------------------------------------------------ the real files must not move

class RealHashes:
    """sha1 of every file the fork's tests must never write: the real asks.json, the pointer files,
    every library/ card and figure, the sandbox boards' parts3d inputs."""

    def __init__(self):
        fs = [os.path.join(HERE, f) for f in ("asks.json", "current-board", "projects.json", "recent-boards.json")]
        for dp, _, fn in os.walk(LIB):
            fs += [os.path.join(dp, f) for f in fn]
        for b in os.listdir(SANDBOX) if os.path.isdir(SANDBOX) else []:
            d = os.path.join(SANDBOX, b, "dist", "index")
            fs += [os.path.join(d, f) for f in ("circuit.json", "board.handroute", "parts3d.map.json")]
        self.files = sorted(fs)
        self.before = self.now()

    def now(self):
        out = {}
        for f in self.files:
            try:
                out[f] = hashlib.sha1(open(f, "rb").read()).hexdigest()
            except OSError:
                out[f] = None
        return out

    def changed(self):
        n = self.now()
        return [os.path.relpath(f, HERE) for f in self.files if n[f] != self.before[f]]
