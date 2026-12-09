#!/usr/bin/env python3
"""p2s: drive the studio's Bambu Lab P2S from the Mac (LAN Only + Developer Mode).

  p2s.py status                         state, temps, layer, AMS slots, errors
  p2s.py snap [out.jpg]                 one camera frame
  p2s.py slice MODEL [--material PLA] [--slot A1]   slice for the P2S, gate-check, report time/grams
  p2s.py send FILE.gcode.3mf --slot A1 --go [--dry-run]   upload + start (refuses unless every gate passes)
  p2s.py watch [--until-layer N] [--snap out.jpg] [--snap-every MIN --quiet]   follow a print; ALERT lines = look now
  p2s.py pause | resume | stop

Run with ~/.venvs/bambu/bin/python. The recipe and its history: studio/equipment/bambu-p2s.md → Log.
AMS slots are shown as A1–A4 (like the printer's screen); MQTT counts them 0–3.
"""
import argparse, ftplib, json, os, re, shutil, ssl, subprocess, sys, time, zipfile
from pathlib import Path

ROOT = Path("/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI")
TOOL = ROOT / "studio/equipment/tools/p2s"
ENV = ROOT / "system/secrets/bambu-p2s.env"
SLICES = TOOL / "slices"
SNAPS = TOOL / "snaps"
STUDIO = Path("/Applications/BambuStudio.app")
STUDIO_CLI = STUDIO / "Contents/MacOS/BambuStudio"
PROFILES = STUDIO / "Contents/Resources/profiles/BBL"

MACHINE = "Bambu Lab P2S 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL P2S"
MATERIALS = {  # material → (filament profile, tray_type the AMS must report)
    "PLA": ("Bambu PLA Basic @BBL P2S", "PLA"),
    # SUNLU PLA+ 2.0 (2026-10-25): Bambu ships only a SUNLU @base with no P2S variant; Generic PLA High Speed P2S
    # runs 220 °C (label 205-220 for 100-300 mm/s) and 18 mm³/s (SUNLU base 22), so it fits the label as is
    "PLA+": ("Generic PLA High Speed @BBL P2S", "PLA"),
    "PETG": ("Bambu PETG Basic @BBL P2S 0.4 nozzle", "PETG"),
    "ASA": ("Bambu ASA @BBL P2S 0.4 nozzle", "ASA"),
}
IDLE_STATES = {"IDLE", "FINISH", "FAILED"}
STAGES = {0: "printing", 1: "auto bed levelling", 2: "heating bed", 3: "mech mode sweep", 4: "changing filament",
          7: "heating hotend", 8: "calibrating extrusion", 9: "scanning bed", 10: "inspecting first layer",
          13: "homing", 14: "cleaning nozzle", 16: "paused by user", 19: "calibrating flow", 22: "unloading filament",
          24: "loading filament", 25: "motor noise calibration", 29: "cooling chamber", 255: "idle", -1: "idle"}


def die(msg):
    print(f"✖ {msg}", file=sys.stderr)
    sys.exit(1)


def env():
    e = dict(l.strip().split("=", 1) for l in open(ENV) if "=" in l and not l.startswith("#"))
    return e["BAMBU_IP"], e["BAMBU_SERIAL"], e["BAMBU_ACCESS_CODE"]


def slot_index(s):
    """'A1'..'A4' or '1'..'4' → 0..3."""
    m = re.fullmatch(r"[Aa]?([1-4])", str(s))
    if not m:
        die(f"slot must be A1–A4, got {s!r}")
    return int(m.group(1)) - 1


def tls():
    c = ssl.create_default_context()
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    return c


# ---------- MQTT ----------

class Printer:
    """Keeps the merged 'print' report; optionally sends one request on connect."""

    def __init__(self, request=None, reply_to=None):
        import paho.mqtt.client as mqtt
        self.ip, self.sn, code = env()
        self.state, self.reply, self.request, self.reply_to = {}, None, request, reply_to
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.c.username_pw_set("bblp", code)
        self.c.tls_set_context(tls())
        self.c.on_connect = self._connect
        self.c.on_message = self._message
        self.c.connect(self.ip, 8883, 30)
        self.c.loop_start()

    def _connect(self, c, *_):
        c.subscribe(f"device/{self.sn}/report")
        c.publish(f"device/{self.sn}/request", json.dumps({"pushing": {"sequence_id": "0", "command": "pushall"}}))
        if self.request:
            c.publish(f"device/{self.sn}/request", json.dumps(self.request))

    def _message(self, c, u, m):
        d = json.loads(m.payload).get("print", {})
        if self.reply_to and d.get("command") == self.reply_to:
            self.reply = d
        self.state.update(d)

    def wait(self, seconds=8, until=None):
        t0 = time.time()
        while time.time() - t0 < seconds:
            time.sleep(0.5)
            if until and until(self):
                break
        return self.state

    def close(self):
        self.c.loop_stop()
        self.c.disconnect()


def report():
    p = Printer()
    s = p.wait(10, until=lambda p: "ams" in p.state and "gcode_state" in p.state)
    p.close()
    if "gcode_state" not in s:
        die("no report from the printer (is it on and on the studio Wi-Fi?)")
    return s


def ams_slots(s):
    out = []
    for unit in (s.get("ams") or {}).get("ams") or []:
        for t in unit.get("tray", []):
            i = int(t["id"])
            out.append({"slot": f"A{i + 1}", "index": i, "type": t.get("tray_type") or "empty",
                        "color": (t.get("tray_color") or "")[:6], "remain": t.get("remain")})
    return out


def hms_text(code):
    f = TOOL / "hms_en.json"
    if not code or not f.exists():
        return ""
    key = f"{int(code):08X}"
    try:
        v = json.load(open(f))["device_error"].get(key) or ""
        return next(iter(v), "") if isinstance(v, dict) else v  # {text: [models]}
    except Exception:
        return ""


def hms_list(s):
    """Active HMS warnings (the `hms` array: attr + code) as plain sentences."""
    try:
        d = json.load(open(TOOL / "hms_en.json"))["device_hms"]
    except Exception:
        d = {}
    out = []
    for h in s.get("hms") or []:
        key = f"{int(h.get('attr', 0)):08X}{int(h.get('code', 0)):08X}"
        v = d.get(key) or ""
        out.append(f"{key} {next(iter(v), '') if isinstance(v, dict) else v}".strip())
    return out


# ---------- board (the print page on :8871, board/board.py) ----------

BOARD = TOOL / "board"


def rel(p):
    """Path as the board serves it (relative to the tool folder), or None."""
    try:
        return str(Path(p).resolve().relative_to(TOOL))
    except Exception:
        return None


def board_read(name):
    try:
        return json.loads((BOARD / name).read_text())
    except Exception:
        return None


def board_write(name, d):
    BOARD.mkdir(exist_ok=True)
    tmp = BOARD / (name + ".tmp")
    tmp.write_text(json.dumps(d, indent=1))
    tmp.replace(BOARD / name)


def board_live(s, snap=None, alerts=None, espia=None):
    old = board_read("live.json") or {}
    d = {"epoch": time.time(), "time": time.strftime("%H:%M:%S"), "state": s.get("gcode_state"),
         "stage": STAGES.get(s.get("stg_cur"), f"stage {s.get('stg_cur')}"), "job": s.get("subtask_name"),
         "percent": s.get("mc_percent"), "layer": s.get("layer_num"), "layers": s.get("total_layer_num"),
         "remaining_min": s.get("mc_remaining_time"),
         "nozzle": s.get("nozzle_temper"), "bed": s.get("bed_temper"),
         "snap": rel(snap) if snap else old.get("snap"), "snap_time": time.strftime("%H:%M") if snap else old.get("snap_time"),
         "alerts": (alerts if alerts is not None else old.get("alerts", []))[-5:],
         "ams": ams_slots(s) if "ams" in s else old.get("ams", []),
         "espia": espia if espia is not None else old.get("espia")}
    board_write("live.json", d)


def board_started(path):
    """`send` worked: the matching next.json becomes current.json (or a bare entry from the file)."""
    nxt = board_read("next.json") or {}
    if nxt.get("file") == rel(path):
        cur = nxt
        board_write("next.json", {})
    else:
        info = slice_info(path)
        cur = {"name": path.name.replace(".gcode.3mf", ""), "file": rel(path),
               "minutes": round(float(info.get("prediction", 0) or 0) / 60), "grams": info.get("weight")}
    cur.update(status="printing", started=time.strftime("%Y-%m-%d %H:%M"), started_epoch=time.time())
    board_write("current.json", cur)
    board_write("live.json", {"epoch": 0, "alerts": []})
    g = board_read("go.json") or {}
    if g.get("file") == rel(path):              # the board's GO was taken: the page stops waiting
        g.update(state="started", started=time.strftime("%H:%M:%S"))
        board_write("go.json", g)


def board_ended(state, end_photo=None):
    cur = board_read("current.json")
    if not cur or cur.get("status") != "printing":
        return
    cur.update(status={"FINISH": "finished", "FAILED": "stopped"}.get(state, (state or "ended").lower()),
               ended=time.strftime("%Y-%m-%d %H:%M"))
    if end_photo:
        cur["end_photo"] = rel(end_photo)
    board_write("current.json", cur)
    board_history(cur)


def board_history(cur):
    """one line per finished or stopped print, newest first, for the board's runs list"""
    h = board_read("history.json") or []
    keep = ("name", "file", "minutes", "grams", "material", "slot", "status", "started", "ended", "end_photo", "plate_png", "for")
    h.insert(0, {k: cur.get(k) for k in keep})
    board_write("history.json", h[:50])


def cmd_status(a):
    s = report()
    stage = s.get("stg_cur")
    print(f"state     {s.get('gcode_state')}  ({STAGES.get(stage, f'stage {stage}')})")
    if s.get("gcode_state") not in IDLE_STATES:
        print(f"job       {s.get('subtask_name')}  {s.get('mc_percent')}%  layer {s.get('layer_num')}/{s.get('total_layer_num')}"
              f"  ~{s.get('mc_remaining_time')} min left")
    print(f"temps     nozzle {s.get('nozzle_temper')}/{s.get('nozzle_target_temper')}  bed {s.get('bed_temper')}/{s.get('bed_target_temper')}")
    err = s.get("print_error") or 0
    if err:
        print(f"error     {int(err):08X} {hms_text(err)}")
    for t in ams_slots(s):
        rem = "?" if t["remain"] in (None, -1) else f"{t['remain']}%"
        print(f"AMS {t['slot']}    {t['type']:<5} #{t['color']}  left {rem}")
    print(f"wifi      {s.get('wifi_signal')}")


# ---------- camera ----------

_relay = {}


def _cam_relay(ip):
    """a loopback port that python forwards to the camera (port 322); one per process"""
    if ip in _relay:
        return _relay[ip]
    import socket, threading
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)

    def pipe(a, b):
        try:
            while d := a.recv(65536):
                b.sendall(d)
        except OSError:
            pass
        finally:
            for s in (a, b):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

    def serve():
        while True:
            c, _ = srv.accept()
            try:
                u = socket.create_connection((ip, 322), 10)
            except OSError:
                c.close()
                continue
            threading.Thread(target=pipe, args=(c, u), daemon=True).start()
            threading.Thread(target=pipe, args=(u, c), daemon=True).start()

    threading.Thread(target=serve, daemon=True).start()
    _relay[ip] = srv.getsockname()[1]
    return _relay[ip]


def snap(out=None):
    ip, _, code = env()
    out = Path(out) if out else SNAPS / time.strftime("%Y-%m-%d_%H-%M-%S.jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    # forno's page takes a still every 20 s while it prints and holds the one viewer; a still under 25 s old
    # is the frame we would get, so take it instead of fighting for the camera (watch blind all print, 2026-10-30)
    live = SNAPS / "live"
    if out.parent.resolve() != live.resolve():
        fresh = [f for f in live.glob("*.jpg") if time.time() - f.stat().st_mtime < 25 and f.stat().st_size]
        if fresh:
            shutil.copyfile(max(fresh, key=lambda f: f.stat().st_mtime), out)
            return out
    for attempt in range(3):     # the camera takes one viewer at a time: forno's 20 s stills and the watch can collide (21:31)
        # odd attempts go through python's loopback relay: macOS may deny ffmpeg the local network from a terminal
        # ("No route to host") while python is let through (2026-10-30)
        host = f"{ip}:322" if attempt % 2 == 0 else f"127.0.0.1:{_cam_relay(ip)}"
        url = f"rtsps://bblp:{code}@{host}/streaming/live/1"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-rtsp_transport", "tcp", "-i", url,
                              "-frames:v", "1", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            p.wait(20)
        except subprocess.TimeoutExpired:
            p.kill()
        if out.exists() and out.stat().st_size:
            break
        time.sleep(4)
    if not out.exists() or out.stat().st_size == 0:
        die("no camera frame (is LAN Liveview on?)")
    return out


def cmd_snap(a):
    print(snap(a.out))


# ---------- slicing ----------

def _index(kind):
    m = {}
    for f in (PROFILES / kind).rglob("*.json"):
        try:
            d = json.load(open(f))
            m[d.get("name")] = d
        except Exception:
            pass
    return m


def _resolve(m, name):
    if name not in m:
        die(f"profile not found: {name}")
    d, r = m[name], {}
    if d.get("inherits"):
        r.update(_resolve(m, d["inherits"]))
    own = dict(d)
    # The P2S start/end G-code lives in '... template ...' files pulled in by `include`.
    for inc in own.pop("include", None) or []:
        t = dict(m[inc])
        for k in ("name", "instantiation", "inherits"):
            t.pop(k, None)
        r.update(t)
    r.update(own)
    return r


def flatten(kind, name, out, extra=None):
    r = _resolve(_index(kind), name)
    r.pop("inherits", None)
    r.pop("include", None)
    r.update({"name": name, "from": "system", **(extra or {})})
    out.write_text(json.dumps(r, indent=1))
    return r


def gate(path):
    """Return a list of problems; empty means the file is safe to send."""
    problems = []
    try:
        with zipfile.ZipFile(path) as z:
            g = z.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
    except Exception as e:
        return [f"cannot read Metadata/plate_1.gcode: {e}"]
    # Check only what the printer runs: the config dump above it repeats the template text.
    if "; EXECUTABLE_BLOCK_START" not in g:
        return ["no EXECUTABLE_BLOCK in the G-code"]
    g = g.split("; EXECUTABLE_BLOCK_START", 1)[1]
    if "P2S start gcode" not in g:
        problems.append("start G-code is not the P2S one (profile `include` not resolved)")
    if not re.search(r"G29\.1 Z-?[\d.]+ ; for Textured PEI Plate", g):  # Z0.01, or Z-0.02 on a >89 °C bed
        problems.append("no Textured PEI Z-trim (bed type is not Textured PEI)")
    if not re.search(r"M620 S\d+A", g):
        problems.append("no AMS filament load (M620 S<n>A)")
    return problems


def slice_info(path):
    info = {}
    with zipfile.ZipFile(path) as z:
        x = z.read("Metadata/slice_info.config").decode()
    for k, v in re.findall(r'<metadata key="(\w+)" value="([^"]*)"', x):
        info.setdefault(k, v)
    info["filaments"] = re.findall(r"<filament ([^/]*)/>", x)
    return info


def cmd_slice(a):
    model = Path(a.model).resolve()
    if not model.exists():
        die(f"no such model: {model}")
    material = a.material.upper()
    if material not in MATERIALS:
        die(f"material must be one of {', '.join(MATERIALS)}")
    name = re.sub(r"[^\w.-]+", "-", model.stem).strip("-")
    out = SLICES / f"{time.strftime('%Y-%m-%d_%H-%M-%S')}_{name}_{material}"
    out.mkdir(parents=True, exist_ok=True)
    mc = flatten("machine", MACHINE, out / "machine.json")
    if "P2S start gcode" not in mc.get("machine_start_gcode", ""):
        die("machine profile has no P2S start G-code: refusing to slice")
    flatten("process", a.process, out / "process.json", {"curr_bed_type": "Textured PEI Plate"})
    flatten("filament", MATERIALS[material][0], out / "filament.json")
    result = out / f"{name}.gcode.3mf"
    r = subprocess.run([str(STUDIO_CLI), "--load-settings", f"{out/'machine.json'};{out/'process.json'}",
                        "--load-filaments", str(out / "filament.json"), "--arrange", "1", "--slice", "0",
                        "--outputdir", str(out), "--export-3mf", result.name, str(model)],
                       capture_output=True, text=True)
    if not result.exists():
        die(f"slicer produced no file (exit {r.returncode}):\n{(r.stderr or r.stdout)[-1500:]}")
    problems = gate(result)
    info = slice_info(result)
    secs = int(float(info.get("prediction", 0) or 0))
    print(f"file      {result}")
    print(f"material  {material}  → AMS {a.slot.upper()}")
    print(f"time      ~{secs // 3600} h {secs % 3600 // 60} min" if secs >= 3600 else f"time      ~{secs // 60} min")
    print(f"weight    {info.get('weight', '?')} g")
    print("gate      " + ("✔ P2S start G-code, Textured PEI, AMS load" if not problems else "✖ " + "; ".join(problems)))
    if problems:
        sys.exit(1)


# ---------- upload + start ----------

class ImplicitFTP(ftplib.FTP_TLS):
    """The printer speaks implicit FTPS on :990 (TLS from the first byte)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._sock = None

    @property
    def sock(self):
        return self._sock

    @sock.setter
    def sock(self, v):
        if v is not None and not isinstance(v, ssl.SSLSocket):
            v = self.context.wrap_socket(v)
        self._sock = v

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        return self.context.wrap_socket(conn, session=self.sock.session), size


def cmd_send(a):
    path = Path(a.file).resolve()
    if not path.name.endswith(".gcode.3mf") or not path.exists():
        die(f"need an existing .gcode.3mf: {path}")
    i = slot_index(a.slot)
    problems = gate(path)
    if problems:
        die("file fails the gate: " + "; ".join(problems))
    s = report()
    if s.get("gcode_state") not in IDLE_STATES:
        die(f"printer is busy ({s.get('gcode_state')}): not touching its files")
    slots = {t["index"]: t for t in ams_slots(s)}
    want = None
    with zipfile.ZipFile(path) as z:
        m = re.search(r'<filament [^>]*?\btype="(\w+)"', z.read("Metadata/slice_info.config").decode())
        want = m.group(1).upper() if m else None
    have = (slots.get(i) or {}).get("type", "empty").upper()
    if want and have != want:
        die(f"file is {want} but AMS A{i + 1} holds {have}")
    print(f"gates ✔  file {path.name} · {want} · AMS A{i + 1} ({have}) · printer {s.get('gcode_state')}")
    if a.dry_run:
        print("dry run: nothing uploaded, nothing started")
        return
    if not a.go:
        die("add --go (only after Edson said go, with a camera photo of a clear plate)")

    ip, sn, code = env()
    f = ImplicitFTP(context=tls())
    f.connect(ip, 990, timeout=15)
    f.login("bblp", code)
    f.prot_p()
    for old in [x for x in f.nlst() if x.endswith(".gcode.3mf")]:
        f.delete(old)
    with open(path, "rb") as fh:
        f.storbinary(f"STOR {path.name}", fh)
    f.voidcmd("TYPE I")
    remote, local = f.size(path.name), path.stat().st_size
    f.quit()
    if remote != local:
        die(f"upload size mismatch (printer {remote}, local {local}): not starting")
    print(f"uploaded {local} bytes")

    req = {"print": {"sequence_id": "1", "command": "project_file", "param": "Metadata/plate_1.gcode",
                     "url": f"ftp:///{path.name}", "subtask_name": path.name.replace(".gcode.3mf", ""),
                     "project_id": "0", "profile_id": "0", "task_id": "0", "subtask_id": "0",
                     "bed_type": "textured_plate", "bed_leveling": True, "flow_cali": True,
                     "vibration_cali": False, "layer_inspect": False, "timelapse": False,
                     "use_ams": True, "ams_mapping": [i]}}
    p = Printer(request=req, reply_to="project_file")
    s = p.wait(20, until=lambda p: p.state.get("gcode_state") in ("PREPARE", "RUNNING") or p.reply)
    p.close()
    if p.reply and p.reply.get("result", "").lower() not in ("", "success"):
        die(f"printer refused: {p.reply.get('reason')} {p.reply.get('err_code', '')}")
    print(f"started  state {s.get('gcode_state')}")
    board_started(path)


# ---------- watch / control ----------

def cmd_watch(a):
    """Follow a print. Lines starting with ALERT mean "Edson should look"; with --snap-every,
    each `snap <path>` line is a camera frame for Claude to open and judge (spaghetti, detached part)."""
    p = Printer()
    last, active, t0, seen_hms, next_snap = None, False, time.time(), set(), 0
    alerts, last_board, final = [], 0, None
    esp = None
    if a.espia:
        sys.path.insert(0, str(TOOL / "watch"))
        import espia as esp                     # watch/espia.py: forno peeks, the session looks only when it matters
    t_print, last_look, prev_shot, layer_seen, stalled = None, 0.0, None, (None, time.time()), False
    cur, lv = board_read("current.json") or {}, board_read("live.json") or {}
    if esp and cur.get("status") == "printing" and cur.get("started_epoch"):
        # a re-armed watch (the session's monitor lasts 30 min) carries on: same print clock, last frame, last look
        t_print, last_look = cur["started_epoch"], time.time()
        prev_shot = TOOL / lv["snap"] if lv.get("snap") and (TOOL / lv["snap"]).exists() else None
    shots = Path(a.snap_dir) if a.snap_dir else SNAPS / f"watch_{time.strftime('%Y-%m-%d_%H-%M')}"
    try:
        while True:
            time.sleep(5)
            s = p.state
            now = (s.get("gcode_state"), s.get("stg_cur"), s.get("layer_num"), s.get("mc_percent"), s.get("print_error"))
            if now != last and now[0]:
                stage = STAGES.get(now[1], f"stage {now[1]}")
                err = f"  ERROR {int(now[4]):08X} {hms_text(now[4])}" if now[4] else ""
                line = f"{time.strftime('%H:%M:%S')}  {now[0]}  {stage}  layer {now[2]}  {now[3]}%{err}"
                if not a.quiet or err or now[0] != (last or (None,))[0]:
                    print(("ALERT " if err or now[0] in ("PAUSE", "FAILED") else "") + line, flush=True)
                if err or now[0] in ("PAUSE", "FAILED"):
                    alerts.append(line)
                last = now
            for h in hms_list(s):
                if h not in seen_hms:
                    seen_hms.add(h)
                    print(f"ALERT {time.strftime('%H:%M:%S')}  HMS {h}", flush=True)
                    alerts.append(f"{time.strftime('%H:%M:%S')}  {h}")
            if active and now[0] and time.time() - last_board > 15:
                last_board = time.time()
                board_live(s, alerts=alerts)
            # Right after `send` the printer may still report the previous job (FINISH, layer 100):
            # ignore end states and layers until this job is seen preparing or running.
            if now[0] in ("PREPARE", "RUNNING", "PAUSE"):
                active = True
            if not active:
                if time.time() - t0 > 90:
                    print("no job running")
                    break
                continue
            if now[0] in IDLE_STATES:
                final = now[0]
                board_live(s, alerts=alerts)
                break
            if a.until_layer and now[1] == 0 and (now[2] or 0) >= a.until_layer:
                break
            if now[0] == "RUNNING" and now[1] == 0:
                t_print = t_print or time.time()
                # the layer counter stopped while the printer says it prints: a clog, a stuck head, a hung job
                if now[2] != layer_seen[0]:
                    layer_seen, stalled = (now[2], time.time()), False
                elif not stalled and time.time() - layer_seen[1] > 600:
                    stalled = True
                    line = f"{time.strftime('%H:%M:%S')}  layer {now[2]} has not changed for 10 min"
                    print("ALERT " + line, flush=True)
                    alerts.append(line)
            if a.snap_every and now[0] == "RUNNING" and now[1] == 0 and time.time() >= next_snap:
                next_snap = time.time() + a.snap_every * 60
                shots.mkdir(parents=True, exist_ok=True)
                try:
                    shot = snap(shots / f'{time.strftime("%H-%M")}_layer{now[2]}.jpg')
                    if esp:
                        sc = esp.score(shot, prev_shot)
                        why = esp.decide(sc, (time.time() - t_print) / 60, (time.time() - last_look) / 60)
                        prev_shot = shot
                        board_live(s, snap=shot, alerts=alerts,
                                   espia={**sc, "why": why, "time": time.strftime("%H:%M")})
                        if why:
                            last_look = time.time()
                            print(f"snap {esp.small(shot)} why={why}", flush=True)
                    else:
                        board_live(s, snap=shot, alerts=alerts)
                        print(f"snap {shot}", flush=True)
                except (Exception, SystemExit) as e:  # a missed frame must not end the watch
                    print(f"snap failed: {e}", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        p.close()
    end = None
    if a.snap:
        end = Path(a.snap) if Path(a.snap).is_absolute() else shots / a.snap
        print("snap", snap(end))
    if final:
        board_ended(final, end)


def control(command):
    p = Printer(request={"print": {"sequence_id": "2", "command": command, "param": ""}}, reply_to=command)
    s = p.wait(8, until=lambda p: p.reply)
    p.close()
    r = p.reply or {}
    print(f"{command}: {r.get('result', 'no reply')} {r.get('reason', '')}  state {s.get('gcode_state')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sp = sub.add_parser("snap"); sp.add_argument("out", nargs="?"); sp.set_defaults(fn=cmd_snap)
    sp = sub.add_parser("slice"); sp.add_argument("model"); sp.add_argument("--material", default="PLA")
    sp.add_argument("--slot", default="A1")
    sp.add_argument("--process", default=PROCESS, help=f"P2S process profile (default: {PROCESS})")
    sp.set_defaults(fn=cmd_slice)
    sp = sub.add_parser("send"); sp.add_argument("file"); sp.add_argument("--slot", required=True)
    sp.add_argument("--go", action="store_true"); sp.add_argument("--dry-run", action="store_true")
    sp.set_defaults(fn=cmd_send)
    sp = sub.add_parser("watch"); sp.add_argument("--until-layer", type=int); sp.add_argument("--snap")
    sp.add_argument("--snap-every", type=float, help="minutes between camera frames while printing")
    sp.add_argument("--snap-dir", help="where those frames go (default snaps/watch_<time>/)")
    sp.add_argument("--quiet", action="store_true", help="print only state changes, ALERTs and snaps")
    sp.add_argument("--espia", action="store_true", help="print only the frames worth a look (watch/espia.py); the board gets them all")
    sp.set_defaults(fn=cmd_watch)
    for c in ("pause", "resume", "stop"):
        sub.add_parser(c).set_defaults(fn=lambda a, c=c: control(c))
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
