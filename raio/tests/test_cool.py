#!/usr/bin/env python3
"""raio · tests/test_cool.py — cooling between lists (layer cool_s, 2026-10-25), on a fake board. Never opens the laser:
every flag, board file, photo and log goes to a temp folder, so a frame live on the machine is never touched.

    ~/.venvs/raio/bin/python -m unittest studio/raio/tests/test_cool.py -v
"""
import io, os, sys, tempfile, threading, time, unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

os.environ["RAIO_NO_USB"] = "1"
RAIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIO)); sys.path.insert(0, str(RAIO / "lmc"))

from job import model, plan  # noqa: E402
import lmc  # noqa: E402
import raio  # noqa: E402

SQ = [(-2, -2), (2, -2), (2, 2), (-2, 2)]


def job(cools):
    layers = []
    for i, c in enumerate(cools):
        L = model.new_layer(f"L{i}", f"CELL{i}", i, "line", 100, 1000 + 100 * i, 50, 200, 2,
                            shapes=[{"type": "polyline", "closed": True, "pts": [(x + 10 * i, y) for x, y in SQ]}])
        L["cool_s"] = c
        layers.append(L)
    return {"raio": model.SCHEMA, "name": "cool-test", "material": {}, "layers": layers}


class Fake:
    """Enough of lmc.LMC for cmd_mark. status() follows `script`: a list of (seconds, status word) after each run_list."""
    def __init__(self, flags, after_list=None):
        g = plan.Galvo()
        self.u_per_mm, self.swap, self.sx, self.sy, self.cal_x, self.cal_y = g.u_per_mm, g.swap, g.sx, g.sy, g.cal_x, g.cal_y
        self.ports, self.events, self.lists, self.flags = 0, [], [], flags
        self.after_list = after_list or (lambda n: None)
        self.paused_until = 0.0

    def init(self): return {}
    def red_polyline(self, pts, until=None, **k):
        self.flags.go.touch()                                # Edson's go
        return until()
    def bit(self, b, on): self.events.append(("bit", b, on, time.time()))
    def write_port(self): pass
    def cmd(self, op, *v):
        self.events.append(("cmd", op, v, time.time()))
        return (0, 0, 0, 0)
    def run_list(self, cmds, **k):
        self.lists.append((time.time(), list(cmds)))
        self.after_list(len(self.lists))
    def status(self):
        return lmc.PAUSED | 0x220 if time.time() < self.paused_until else 0x220
    def wait(self, *a, **k): pass
    def abort(self): self.events.append(("abort", time.time()))
    def safe_idle(self): pass
    def close(self): pass


class Cool(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        f = self.flags = SimpleNamespace(go=self.tmp / "go.flag", stop=self.tmp / "stop.flag", pause=self.tmp / "pause.flag")
        self.saved = {k: getattr(lmc, k) for k in ("GO_FLAG", "STOP_FLAG", "PAUSE_FLAG")}
        lmc.GO_FLAG, lmc.STOP_FLAG, lmc.PAUSE_FLAG = f.go, f.stop, f.pause
        self.saved_raio = {k: getattr(raio, k) for k in ("HERE", "_open_laser", "_board_next", "_board_live", "_board_history", "_end_photo")}
        (self.tmp / "logs").mkdir()
        raio.HERE = self.tmp
        self.states, self.live = [], []
        raio._board_next = lambda job, p, a, state, **e: self.states.append(state)
        raio._board_live = lambda **d: self.live.append(d)
        raio._board_history = lambda e: None
        raio._end_photo = lambda kind="mark", suffix="": f"photo{suffix}"

    def tearDown(self):
        for k, v in self.saved.items(): setattr(lmc, k, v)
        for k, v in self.saved_raio.items(): setattr(raio, k, v)

    def run_mark(self, j, fake):
        path = self.tmp / "j.raio"; model.save(j, path)
        raio._open_laser = lambda on_busy=None: fake
        a = SimpleNamespace(job=str(path), pass_order="shape", no_jump_delay=False, only=None, box=False, allow_long_packets=False)
        with redirect_stdout(io.StringIO()) as out:
            raio.cmd_mark(a)
        return out.getvalue()

    def test_plan_segments_resend_settings(self):
        p = plan.plan(job([0.5, 0.5, 0]))
        self.assertEqual(len(p["segments"]), 3)
        self.assertEqual(p["stats"]["lists"], 3)
        self.assertAlmostEqual(p["stats"]["cool_s"], 1.0)
        b = 0
        for e, _ in p["segments"]:                           # every list sets its own power and speed
            ops = {c[0] for c in p["cmds"][b:e]}
            for op in ("MarkCurrent", "PulseWidth", "QSwitchPeriod", "MarkSpeed"):   # same power on every cell: only a reset cache resends it
                self.assertIn(lmc.L[op], ops, op)
            b = e
        self.assertEqual(len(plan.plan(job([0, 0]))["segments"]), 1)          # no cooling: one list as before
        self.assertEqual(len(plan.plan(job([0, 3]))["segments"]), 1)          # cooling after the last layer: nothing to wait for

    def test_cooling_runs_every_list_with_emission_off_between(self):
        fake = Fake(self.flags)
        t0 = time.time()
        self.run_mark(job([0.3, 0.3, 0]), fake)
        self.assertEqual(len(fake.lists), 3)
        self.assertGreaterEqual(fake.lists[1][0] - fake.lists[0][0], 0.3)
        self.assertGreaterEqual(fake.lists[2][0] - fake.lists[1][0], 0.3)
        self.assertEqual(self.states[-1], "done")
        # between list 1 and 2: laser bit low and MO closed, then armed again before list 2
        between = [ev for ev in fake.events if fake.lists[0][0] <= ev[-1] <= fake.lists[1][0]]
        self.assertIn(("bit", lmc.LASER_BIT, False), [ev[:3] for ev in between])
        self.assertIn(("cmd", lmc.OP["Fiber_SetMo"], (0,)), [ev[:3] for ev in between])
        self.assertEqual([ev[:3] for ev in between if ev[0] == "bit"][-1], ("bit", lmc.LASER_BIT, True))
        self.assertTrue(any(d.get("cooling_until") for d in self.live))
        self.assertLess(time.time() - t0, 5)

    def test_cancel_during_cooling(self):
        fake = Fake(self.flags, after_list=lambda n: n == 1 and threading.Timer(0.1, self.flags.stop.touch).start())
        t0 = time.time()
        self.run_mark(job([5, 0]), fake)
        self.assertEqual(len(fake.lists), 1)                 # the second list never started
        self.assertEqual(self.states[-1], "stopped")
        self.assertLess(time.time() - t0, 2)                 # not the 5 s of cooling

    def test_pause_asked_during_cooling_holds_next_list(self):
        def after(n):
            if n == 1:
                self.flags.pause.touch()
                threading.Timer(0.6, self.flags.pause.unlink).start()
        fake = Fake(self.flags, after_list=after)
        self.run_mark(job([0.1, 0]), fake)
        self.assertEqual(len(fake.lists), 2)
        self.assertGreaterEqual(fake.lists[1][0] - fake.lists[0][0], 0.55)

    def test_board_paused_mid_list_is_waited_out_before_cooling(self):
        def after(n):
            if n == 1:
                fake.paused_until = time.time() + 0.4         # run_list returned at a pause: the board still holds the list
        fake = Fake(self.flags, after_list=after)
        self.run_mark(job([0.1, 0]), fake)
        self.assertEqual(len(fake.lists), 2)
        self.assertGreaterEqual(fake.lists[1][0] - fake.lists[0][0], 0.5)   # 0.4 paused + 0.1 cooling
        offs = [ev[-1] for ev in fake.events if ev[:3] == ("bit", lmc.LASER_BIT, False)]
        self.assertTrue(offs and offs[0] >= fake.lists[0][0] + 0.39)          # emission dropped only after the pause ended


if __name__ == "__main__":
    unittest.main()
