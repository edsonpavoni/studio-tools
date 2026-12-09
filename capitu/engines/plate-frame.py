"""capitu engine plate-frame · a flat plate screwed to beam arms, linear statics (2026-10-27, for summit-arms).

The disc is a flat shell in z = 0 (CST membrane + DKT plate, 6 dof per node, a token drilling stiffness); each arm is a
chain of 3D Euler beams on its own centroid plane z_c < 0 (behind the disc), clamped at its root; at a summit the arm's
node is tied to the disc node above it (u, v, w, rx, ry; rz free: one screw is a pin in the disc's plane). Ties are
penalty rows. Option `bear`: the disc also bears (compression only, active set) on the arm tops along their length
and on the hub flanges, which are rigid. Units mm, N, MPa. Gravity is -y (the disc hangs, front view); a push is -z
(toward the wall). Solve: scipy sparse LU.

Read by artworks/sunrise-sunset/band-bench/sims/summit-arms/run.py. Validation: tests at the bottom (python plate-frame.py).
"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.spatial import Delaunay

# ---------------------------------------------------------------- sections
def rect(b, d):
    """b across (in the disc's plane), d deep (normal to the disc). Returns A, Iy (out of plane), Iz (in plane), J, top/bottom fibre"""
    a, c = max(b, d) / 2, min(b, d) / 2
    J = a * c**3 * (16 / 3 - 3.36 * c / a * (1 - c**4 / (12 * a**4)))
    return dict(A=b * d, Iy=b * d**3 / 12, Iz=d * b**3 / 12, J=J, ct=d / 2, cb=d / 2, hw=b / 2, d=d, name=f"{b:g}x{d:g}")

def tee(bf, tf, tw, d):
    """a T: flange bf x tf on top (against the disc), web tw wide, total depth d"""
    hw = d - tf; A1, A2 = bf * tf, tw * hw
    zt = (A1 * tf / 2 + A2 * (tf + hw / 2)) / (A1 + A2)          # centroid below the top
    Iy = bf * tf**3 / 12 + A1 * (zt - tf / 2)**2 + tw * hw**3 / 12 + A2 * (tf + hw / 2 - zt)**2
    Iz = tf * bf**3 / 12 + hw * tw**3 / 12
    J = (bf * tf**3 + hw * tw**3) / 3 * 0.9
    return dict(A=A1 + A2, Iy=Iy, Iz=Iz, J=J, ct=zt, cb=d - zt, hw=bf / 2, d=d, name=f"T{bf:g}x{tf:g}+{tw:g}x{hw:g}")

# ---------------------------------------------------------------- elements
def dkt(xy, E, nu, t):
    """DKT plate (Batoz 1980), dofs per node (w, rx, ry) with rx = w,y, ry = -w,x"""
    x, y = xy[:, 0], xy[:, 1]
    x23, x31, x12 = x[1] - x[2], x[2] - x[0], x[0] - x[1]
    y23, y31, y12 = y[1] - y[2], y[2] - y[0], y[0] - y[1]
    A2 = x31 * y12 - x12 * y31
    L = lambda a, b: a * a + b * b
    P4, P5, P6 = -6 * x23 / L(x23, y23), -6 * x31 / L(x31, y31), -6 * x12 / L(x12, y12)
    t4, t5, t6 = -6 * y23 / L(x23, y23), -6 * y31 / L(x31, y31), -6 * y12 / L(x12, y12)
    q4, q5, q6 = 3 * x23 * y23 / L(x23, y23), 3 * x31 * y31 / L(x31, y31), 3 * x12 * y12 / L(x12, y12)
    r4, r5, r6 = 3 * y23**2 / L(x23, y23), 3 * y31**2 / L(x31, y31), 3 * y12**2 / L(x12, y12)
    D = E * t**3 / (12 * (1 - nu**2)) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    K = np.zeros((9, 9))
    def B(xi, et):
        Hxx = np.array([P6 * (1 - 2 * xi) + (P5 - P6) * et, q6 * (1 - 2 * xi) - (q5 + q6) * et, -4 + 6 * (xi + et) + r6 * (1 - 2 * xi) - et * (r5 + r6),
                        -P6 * (1 - 2 * xi) + et * (P4 + P6), q6 * (1 - 2 * xi) - et * (q6 - q4), -2 + 6 * xi + r6 * (1 - 2 * xi) + et * (r4 - r6),
                        -et * (P5 + P4), et * (q4 - q5), -et * (r5 - r4)])
        Hyx = np.array([t6 * (1 - 2 * xi) + et * (t5 - t6), 1 + r6 * (1 - 2 * xi) - et * (r5 + r6), -q6 * (1 - 2 * xi) + et * (q5 + q6),
                        -t6 * (1 - 2 * xi) + et * (t4 + t6), -1 + r6 * (1 - 2 * xi) + et * (r4 - r6), -q6 * (1 - 2 * xi) - et * (q4 - q6),
                        -et * (t4 + t5), et * (r4 - r5), -et * (q4 - q5)])
        Hxe = np.array([-P5 * (1 - 2 * et) - xi * (P6 - P5), q5 * (1 - 2 * et) - xi * (q5 + q6), -4 + 6 * (xi + et) + r5 * (1 - 2 * et) - xi * (r5 + r6),
                        xi * (P4 + P6), xi * (q4 - q6), -xi * (r6 - r4),
                        P5 * (1 - 2 * et) - xi * (P4 + P5), q5 * (1 - 2 * et) + xi * (q4 - q5), -2 + 6 * et + r5 * (1 - 2 * et) + xi * (r4 - r5)])
        Hye = np.array([-t5 * (1 - 2 * et) - xi * (t6 - t5), 1 + r5 * (1 - 2 * et) - xi * (r5 + r6), -q5 * (1 - 2 * et) + xi * (q5 + q6),
                        xi * (t4 + t6), xi * (r4 - r6), -xi * (q4 - q6),
                        t5 * (1 - 2 * et) - xi * (t4 + t5), -1 + r5 * (1 - 2 * et) + xi * (r4 - r5), -q5 * (1 - 2 * et) - xi * (q4 - q5)])
        return np.vstack([y31 * Hxx + y12 * Hxe, -x31 * Hyx - x12 * Hye, -x31 * Hxx - x12 * Hxe + y31 * Hyx + y12 * Hye]) / A2
    for xi, et in ((1 / 6, 1 / 6), (2 / 3, 1 / 6), (1 / 6, 2 / 3)):
        b = B(xi, et); K += b.T @ D @ b * A2 / 6
    return K, D, B

def cst(xy, E, nu, t):
    x, y = xy[:, 0], xy[:, 1]
    A2 = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
    b = [y[1] - y[2], y[2] - y[0], y[0] - y[1]]; c = [x[2] - x[1], x[0] - x[2], x[1] - x[0]]
    B = np.zeros((3, 6))
    for i in range(3):
        B[0, 2 * i] = b[i]; B[1, 2 * i + 1] = c[i]; B[2, 2 * i] = c[i]; B[2, 2 * i + 1] = b[i]
    B /= A2
    D = E / (1 - nu**2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    return B.T @ D @ B * t * A2 / 2, D, B

def beam(p0, p1, E, G, s):
    """3D Euler beam; local x along, local z = global z (the depth), local y = z x x"""
    L = np.linalg.norm(p1 - p0); ex = (p1 - p0) / L; ez = np.array([0, 0, 1.0]); ey = np.cross(ez, ex)
    A, Iy, Iz, J = s["A"], s["Iy"], s["Iz"], s["J"]
    k = np.zeros((12, 12))
    def put(i, j, v): k[i, j] += v; (k.__setitem__((j, i), k[j, i] + v) if i != j else None)
    a = E * A / L; put(0, 0, a); put(6, 6, a); put(0, 6, -a)
    g = G * J / L; put(3, 3, g); put(9, 9, g); put(3, 9, -g)
    for (v, r, I, sg) in ((1, 5, Iz, 1), (2, 4, Iy, -1)):          # bending in local xy (about z) and xz (about y)
        c1, c2, c3, c4 = 12 * E * I / L**3, 6 * E * I / L**2, 4 * E * I / L, 2 * E * I / L
        put(v, v, c1); put(v + 6, v + 6, c1); put(v, v + 6, -c1)
        put(v, r, sg * c2); put(v, r + 6, sg * c2); put(v + 6, r, -sg * c2); put(v + 6, r + 6, -sg * c2)
        put(r, r, c3); put(r + 6, r + 6, c3); put(r, r + 6, c4)
    R = np.vstack([ex, ey, ez]); T = np.kron(np.eye(4), R)
    return T.T @ k @ T, k, T, L

# ---------------------------------------------------------------- model
class Model:
    def __init__(s, disc_r, t, plate, points, arms, h=10.0, fixed_points=(), flanges=()):
        """points: {name: (x, y)} screw points on the disc; arms: list of dict(name, root (x,y), tip name, sec, mat, zc);
        fixed_points: names of disc points screwed to a rigid boss; flanges: [(cx, cy, r)] rigid flanges the disc may bear on"""
        s.R, s.t, s.pm = disc_r, t, plate
        pts = [(0.0, 0.0)]
        for k in range(1, int(round(disc_r / h)) + 1):
            r = min(k * h, disc_r); n = max(6, int(round(2 * np.pi * r / h)))
            a = np.arange(n) * 2 * np.pi / n + (k % 2) * np.pi / n
            pts += list(zip(r * np.cos(a), r * np.sin(a)))
        pts = np.array(pts)
        forced = [np.array(v, float) for v in points.values()]
        s.armline = {}
        for a in arms:                                  # nodes along every arm, so the disc has a node over each
            p0, p1 = np.array(a["root"], float), np.array(points[a["tip"]], float)
            n = max(2, int(np.ceil(np.linalg.norm(p1 - p0) / h)))
            line = [p0 + (p1 - p0) * i / n for i in range(n + 1)]
            s.armline[a["name"]] = line; forced += line[:-1]
        for (cx, cy, r) in flanges:
            for k in range(1, int(r // h) + 1):
                n = max(6, int(round(2 * np.pi * k * h / h)))
                forced += [np.array((cx + k * h * np.cos(q), cy + k * h * np.sin(q))) for q in np.arange(n) * 2 * np.pi / n]
            forced.append(np.array((cx, cy), float))
        forced = np.array(forced)
        keep = np.ones(len(pts), bool)
        for f in forced: keep &= np.hypot(*(pts - f).T) > 0.55 * h
        fu = []
        for f in forced:                                # forced points: drop near-duplicates
            if all(np.hypot(*(f - g)) > 0.3 * h for g in fu): fu.append(f)
        P = np.vstack([pts[keep], np.array(fu)])
        P = P[np.hypot(*P.T) <= disc_r + 1e-6]
        tri = Delaunay(P).simplices
        A2 = (P[tri[:, 1], 0] - P[tri[:, 0], 0]) * (P[tri[:, 2], 1] - P[tri[:, 0], 1]) - (P[tri[:, 2], 0] - P[tri[:, 0], 0]) * (P[tri[:, 1], 1] - P[tri[:, 0], 1])
        tri[A2 < 0] = tri[A2 < 0][:, [0, 2, 1]]; tri = tri[np.abs(A2) > 1e-6 * h * h]
        s.P, s.tri = P, tri
        near = lambda q: int(np.argmin(np.hypot(*(P - np.array(q, float)).T)))
        s.pnode = {k: near(v) for k, v in points.items()}
        s.nd = len(P)
        # arms: own nodes
        s.arms, s.bx, nn = [], [], s.nd
        for a in arms:
            line = s.armline[a["name"]]
            ids = list(range(nn, nn + len(line))); nn += len(line)
            s.bx += [(q[0], q[1], a["zc"]) for q in line]
            s.arms.append(dict(a, ids=ids, over=[near(q) for q in line]))
        s.N = nn
        s.X = np.vstack([np.c_[P, np.zeros(len(P))], np.array(s.bx)]) if s.bx else np.c_[P, np.zeros(len(P))]
        s.fixed_points, s.flanges = fixed_points, flanges

    def assemble(s):
        E, nu = s.pm["E"], s.pm["nu"]; t = s.t
        I, J, V = [], [], []
        def add(dofs, k):
            d = np.repeat(dofs, len(dofs)); e = np.tile(dofs, len(dofs)); I.append(d); J.append(e); V.append(k.ravel())
        drill = np.zeros(s.N)
        for tr in s.tri:
            xy = s.P[tr]
            km, _, _ = cst(xy, E, nu, t); kb, _, _ = dkt(xy, E, nu, t)
            add(np.array([6 * n + c for n in tr for c in (0, 1)]), km)
            add(np.array([6 * n + c for n in tr for c in (2, 3, 4)]), kb)
            drill[tr] += 1e-4 * E * t**3 * 1.0
        I.append(np.arange(s.nd) * 6 + 5); J.append(np.arange(s.nd) * 6 + 5); V.append(drill[:s.nd])
        s.kmax = E * t
        for a in s.arms:
            m = a["mat"]
            for i in range(len(a["ids"]) - 1):
                n0, n1 = a["ids"][i], a["ids"][i + 1]
                ke, _, _, _ = beam(s.X[n0], s.X[n1], m["E"], m["G"], s.sec(a, i))
                add(np.r_[6 * n0:6 * n0 + 6, 6 * n1:6 * n1 + 6], ke)
        s.K0 = sp.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(6 * s.N, 6 * s.N))
        # ties: arm tip -> disc node (u, v, w, rx, ry), offset dz = -zc
        alpha = 1e4 * E * t
        rows = []
        for a in s.arms:
            m, d = a["ids"][-1], s.pnode[a["tip"]]; dz = -a["zc"]
            # disc point = arm point + theta x (0,0,dz): u += ry*dz, v -= rx*dz
            rows += [{6 * d: 1, 6 * m: -1, 6 * m + 4: -dz}, {6 * d + 1: 1, 6 * m + 1: -1, 6 * m + 3: dz},
                     {6 * d + 2: 1, 6 * m + 2: -1}, {6 * d + 3: 1, 6 * m + 3: -1}, {6 * d + 4: 1, 6 * m + 4: -1}]
        for nm in s.fixed_points:
            d = s.pnode[nm]; rows += [{6 * d + c: 1} for c in range(5)]
        s.Kt = s.penalty(rows, alpha)
        # bearing pairs (disc node, support dof or None = rigid), compression when w_disc < w_support
        s.pairs = []
        for a in s.arms:
            for k, (m, d) in enumerate(zip(a["ids"][:-1], a["over"][:-1])):
                if k == 0: continue                     # the root node sits on the clamp: handled by the flange
                s.pairs.append((d, 6 * m + 2))
        for (cx, cy, r) in s.flanges:
            for d in np.where(np.hypot(s.P[:, 0] - cx, s.P[:, 1] - cy) <= r + 1e-6)[0]:
                s.pairs.append((int(d), None))
        s.alpha = alpha
        # clamps: arm roots
        fixed = set()
        for a in s.arms: fixed |= set(range(6 * a["ids"][0], 6 * a["ids"][0] + 6))
        s.free = np.array(sorted(set(range(6 * s.N)) - fixed))

    def sec(s, a, i):
        """the section of arm a's element i: a["sec_at"](distance from the root to the element's middle) when given"""
        if "sec_at" not in a: return a["sec"]
        p0, p1 = s.X[a["ids"][0]], (s.X[a["ids"][i]] + s.X[a["ids"][i + 1]]) / 2
        return a["sec_at"](float(np.hypot(*(p1 - p0)[:2])))

    def penalty(s, rows, alpha):
        I, J, V = [], [], []
        for r in rows:
            ks, vs = list(r.keys()), list(r.values())
            for i, a in zip(ks, vs):
                for j, b in zip(ks, vs): I.append(i); J.append(j); V.append(alpha * a * b)
        return sp.csr_matrix((V, (I, J)), shape=(6 * s.N, 6 * s.N))

    def loads_gravity(s, g=9.81):
        """N per node, -y: the disc (rho from the plate) and the arms (rho from their material)"""
        F = np.zeros(6 * s.N)
        for tr in s.tri:
            x, y = s.P[tr, 0], s.P[tr, 1]
            A = abs((x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])) / 2
            F[6 * tr + 1] -= s.pm["rho"] * A * s.t * g / 3
        for a in s.arms:
            ids = a["ids"]
            for i in range(len(ids) - 1):
                L = np.linalg.norm(s.X[ids[i + 1]] - s.X[ids[i]]); w = a["mat"]["rho"] * a["sec"]["A"] * L * g / 2
                F[6 * ids[i] + 1] -= w; F[6 * ids[i + 1] + 1] -= w
        return F

    def load_point(s, xy, fz=-1.0):
        F = np.zeros(6 * s.N); d = int(np.argmin(np.hypot(*(s.P - np.array(xy, float)).T))); F[6 * d + 2] = fz
        return F, d

    def solve(s, F, bear=False, it=30):
        K = (s.K0 + s.Kt).tocsr()
        active = set(range(len(s.pairs))) if bear else set()
        for _ in range(it):
            Kc = K
            if active:
                rows = []
                for i in active:
                    d, m = s.pairs[i]; rows.append({6 * d + 2: 1, m: -1} if m is not None else {6 * d + 2: 1})
                Kc = K + s.penalty(rows, s.alpha)
            f = s.free; u = np.zeros(6 * s.N)
            u[f] = spl.spsolve(Kc[f][:, f].tocsc(), F[f])
            if not bear: return u, set()
            gap = {i: u[6 * s.pairs[i][0] + 2] - (u[s.pairs[i][1]] if s.pairs[i][1] is not None else 0.0) for i in range(len(s.pairs))}
            new = {i for i, g in gap.items() if (g < 0 if i not in active else g < 1e-9)}
            if new == active: return u, active
            active = new
        return u, active

    def disc_stress(s, u):
        """von Mises at the two faces, per triangle (MPa)"""
        E, nu, t = s.pm["E"], s.pm["nu"], s.t
        out = np.zeros(len(s.tri))
        for k, tr in enumerate(s.tri):
            xy = s.P[tr]
            _, Dm, Bm = cst(xy, E, nu, t); _, Db, Bb = dkt(xy, E, nu, t)
            sm = Dm @ Bm @ u[np.array([6 * n + c for n in tr for c in (0, 1)])]
            kap = Bb(1 / 3, 1 / 3) @ u[np.array([6 * n + c for n in tr for c in (2, 3, 4)])]
            sb = 6 * (Db @ kap) / t**2
            vm = lambda q: np.sqrt(q[0]**2 - q[0] * q[1] + q[1]**2 + 3 * q[2]**2)
            out[k] = max(vm(sm + sb), vm(sm - sb))
        return out

    def arm_forces(s, u):
        """per arm: the root's local end forces (N, Vy, Vz, T, My, Mz) and the peak fibre stress along the arm"""
        res = {}
        for a in s.arms:
            m, ids = a["mat"], a["ids"]; peak = 0; root = None
            for i in range(len(ids) - 1):
                n0, n1 = ids[i], ids[i + 1]; sec = s.sec(a, i)
                _, k, T, L = beam(s.X[n0], s.X[n1], m["E"], m["G"], sec)
                fl = k @ (T @ np.r_[u[6 * n0:6 * n0 + 6], u[6 * n1:6 * n1 + 6]])
                for e in (fl[:6], -fl[6:]):
                    Nx, My, Mz = e[0], e[4], e[5]
                    sg = abs(Nx) / sec["A"] + abs(My) * max(sec["ct"], sec["cb"]) / sec["Iy"] + abs(Mz) * sec["hw"] / sec["Iz"]
                    peak = max(peak, sg)
                if i == 0: root = fl[:6]
            res[a["name"]] = dict(N=root[0], Vy=root[1], Vz=root[2], T=root[3], My=root[4], Mz=root[5], peak=peak)
        return res


# ---------------------------------------------------------------- validation
if __name__ == "__main__":
    E, nu, t = 70000.0, 0.33, 2.0
    # 1 rigid rotations give no energy (checks rx = w,y, ry = -w,x)
    xy = np.array([[0, 0], [12, 1], [3, 9.0]]); K, _, _ = dkt(xy, E, nu, t)
    ux = np.r_[[(xy[i, 1], 1, 0) for i in range(3)]].ravel(); uy = np.r_[[(-xy[i, 0], 0, 1) for i in range(3)]].ravel()
    print("rigid rotation energy (want ~0):", float(ux @ K @ ux), float(uy @ K @ uy))
    # 2 clamped circular plate, central load: w = P a^2 / (16 pi D)
    plate = dict(E=E, nu=nu, rho=2.68e-6)
    for h in (20.0, 10.0):
        M = Model(240.0, t, plate, {"c": (0.0, 0.0)}, [], h=h); M.assemble()
        rim = np.where(np.hypot(*M.P.T) > 240 - 1e-6)[0]
        keep = set(M.free) - set(np.r_[[6 * n + c for n in rim for c in range(6)]].ravel())
        M.free = np.array(sorted(keep))
        F, d = M.load_point((0, 0)); u, _ = M.solve(F)
        Dp = E * t**3 / (12 * (1 - nu**2))
        print(f"clamped plate h {h:g}: w {u[6 * d + 2]:.4f} vs {-240**2 / (16 * np.pi * Dp):.4f} mm per N")
    # 3 a lone PLA arm against PL^3/3EI, out of plane and in plane
    pla = dict(E=2500.0, G=925.0, rho=1.24e-6); sec = rect(15, 13)
    X = np.array([[0, 0, 0], [175.0, 0, 0]]); n = 10
    K = np.zeros((6 * (n + 1), 6 * (n + 1)))
    for i in range(n):
        ke, *_ = beam(X[0] + (X[1] - X[0]) * i / n, X[0] + (X[1] - X[0]) * (i + 1) / n, pla["E"], pla["G"], sec)
        K[6 * i:6 * i + 12, 6 * i:6 * i + 12] += ke
    f = np.zeros(6 * (n + 1)); f[-4] = -1; f[-5] = -1
    u = np.zeros_like(f); u[6:] = np.linalg.solve(K[6:, 6:], f[6:])
    print(f"arm 175: w {u[-4]:.3f} vs {-175**3 / (3 * 2500 * sec['Iy']):.3f}; v {u[-5]:.3f} vs {-175**3 / (3 * 2500 * sec['Iz']):.3f} mm per N")
