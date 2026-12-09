// engines/ribbon-stack.js · capitu's own physics for strips that press on each other (Edson, 2026-10-27 14:00: "there is just one strip
// right now. That is why I want a sim of what would happen with multiple"). arch.js solves each strip alone, so a bundle on one mouth
// passes through itself when it rolls; here every strip is solved at once, by energy, with contact.
//   each strip: a chain of N straight segments, angles θ (inextensible exactly), clamped at drum A's mouth (position and heading) and at
//   drum B's (position by an augmented Lagrangian, heading through the last bending term); energy = bending + own weight (off when the
//   piece lies flat) + the drums as surfaces (a strip cannot enter a drum, so wrapping comes by itself, frictionless) + contact between
//   neighbouring strips: each node keeps at least one thickness on its side of the neighbour, the side read once at frame 0 and never
//   again (two strips cannot change sides without crossing). Quasi-static: each frame is the energy minimum nearest the frame before
//   (L-BFGS, warm), so a snap shows as a jump (F.snap), never as smooth motion. No friction, no dynamics, no coil set.
//   torque = −dE*/dφ (the envelope theorem): the bending moment at the mouth plus the strip's force on the mouth's lever.
// Frame 0 comes from arch.js (read in place, the module of the sim), resampled into the chain. Units in: mm, degrees; inside: m, rad.
// Same contract as ribbon-arch.js: prep(P, C) · solve(f) · draw(…) · NP; the global is self.RibbonStack (sim.json engine.global).
"use strict";
self.RibbonStack = (() => {
  const D = Math.PI / 180, NP = 200;
  let S = null, AX = null;   // AX: the v4 root on the motor axis {r, turn} (null = the strip leaves the drum's rim mouth along the tangent)

  function resampleAngles(pts, N) {   // a polyline of length L → N segment angles, unwrapped
    const s = [0]; for (let i = 1; i < pts.length; i++) s.push(s[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const L = s[s.length - 1], at = (target) => { let j = 0; while (j < s.length - 2 && s[j + 1] < target) j++; const u = (target - s[j]) / Math.max(1e-12, s[j + 1] - s[j]); return [pts[j][0] + (pts[j + 1][0] - pts[j][0]) * u, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * u]; };
    const th = new Float64Array(N); let prev = null;
    for (let j = 0; j < N; j++) { const a = at(L * j / N), b = at(L * (j + 1) / N); let t = Math.atan2(b[1] - a[1], b[0] - a[0]); if (prev != null) t += 2 * Math.PI * Math.round((prev - t) / (2 * Math.PI)); th[j] = t; prev = t; }
    return th;
  }
  // the mouths, as arch.js places them (slot k, drum turn φ); heading A leaves the drum, heading B is the strip's arriving direction
  // v4 (Edson, 2026-10-27 16:40): the root clamped on the motor's axis, turning with it; the strip leaves it straight, at radius AX.r, along
  // the rim mouth's heading turned by AX.turn (0 = the same heading as the tangent mouth, π/2 = straight out through the old mouth); B mirrored
  function mouths(st, phA, phB) {
    const r = GEO.r, sA = Math.PI - st.slot * GEO.slotStep + phA, sB = st.slotB * GEO.slotStep + phB;   // slotB: a strip may sit in another slot on drum B (thin_slot_b)
    if (AX) {
      const ra = AX.r, a = sA - Math.PI / 2 + AX.turn, b = sB + Math.PI / 2 - AX.turn;
      return { pA: [CA[0] + ra * Math.cos(a), CA[1] + ra * Math.sin(a)], dA: [-ra * Math.sin(a), ra * Math.cos(a)], hA: a,
               pB: [CB[0] + ra * Math.cos(b), CB[1] + ra * Math.sin(b)], dB: [-ra * Math.sin(b), ra * Math.cos(b)], hB: b - Math.PI + st.wind, oA: a, oB: b };
    }
    return { pA: [CA[0] + r * Math.cos(sA), CA[1] + r * Math.sin(sA)], dA: [-r * Math.sin(sA), r * Math.cos(sA)], hA: sA - Math.PI / 2 + (st.ex || 0), oA: sA - Math.PI / 2 + (st.ex || 0), oB: sB + Math.PI / 2 - (st.ex || 0),
             pB: [CB[0] + r * Math.cos(sB), CB[1] + r * Math.sin(sB)], dB: [-r * Math.sin(sB), r * Math.cos(sB)], hB: sB + Math.PI / 2 - Math.PI + st.wind - (st.ex || 0) };   // ex: the mouth turned off the tangent, + outward (thin_ex; arch.js's rb.ex)
  }

  // the energy of every strip at once and its gradient on the angles; M = the mouths per strip; fills S.work (nodes, node forces)
  function energy(th, g, M, want) {
    const { strips, kEnd, kDrum, kC, gap, skip } = S;
    let E = 0; if (g) g.fill(0);
    for (const st of strips) {                    // nodes
      const { N, ds, off } = st, x = st.x, y = st.y; x[0] = M[st.k].pA[0]; y[0] = M[st.k].pA[1];
      for (let j = 0; j < N; j++) { x[j + 1] = x[j] + ds * Math.cos(th[off + j]); y[j + 1] = y[j] + ds * Math.sin(th[off + j]); }
      st.gx.fill(0); st.gy.fill(0);
    }
    for (const st of strips) {
      const { N, ds, off, EIds, q, x, y, gx, gy } = st, m = M[st.k];
      // bending: (θ1 − θA)², (θj+1 − θj)², (θB − θN)²
      let d = th[off] - m.hA; E += EIds / 2 * d * d; if (g) g[off] += EIds * d;
      for (let j = 1; j < N; j++) { d = th[off + j] - th[off + j - 1]; E += EIds / 2 * d * d; if (g) { g[off + j] += EIds * d; g[off + j - 1] -= EIds * d; } }
      d = m.hB - th[off + N - 1]; E += EIds / 2 * d * d; if (g) g[off + N - 1] -= EIds * d;
      // weight on the nodes
      if (q) for (let i = 1; i <= N; i++) { E += q * ds * y[i]; gy[i] += q * ds; }
      // the far mouth: augmented Lagrangian on the end position
      const rx = x[N] - m.pB[0], ry = y[N] - m.pB[1];
      E += st.lam[0] * rx + st.lam[1] * ry + kEnd / 2 * (rx * rx + ry * ry); gx[N] += st.lam[0] + kEnd * rx; gy[N] += st.lam[1] + kEnd * ry;
      // the drums: no node inside either one
      for (let i = 1; i < N; i++) for (const c of [CA, CB]) {
        const dx = x[i] - c[0], dy = y[i] - c[1], dd = Math.hypot(dx, dy), pen = S.hubR - dd;
        if (pen > 0) { E += kDrum / 2 * pen * pen; gx[i] -= kDrum * pen * dx / dd; gy[i] -= kDrum * pen * dy / dd; }
      }
      if (S.flank) E += flank(st, m, want);
    }
    // contact between neighbours: the nodes of one against the frozen nearest segment of the other, both ways
    let deep = 0;
    for (const pr of S.pairs) for (const dir of [0, 1]) {
      const P = strips[dir ? pr.a : pr.b], Q = strips[dir ? pr.b : pr.a], side = dir ? pr.sideAB : pr.sideBA, idx = dir ? pr.idxAB : pr.idxBA;
      const i0 = Math.ceil(skip / P.ds), i1 = P.N - i0;
      for (let i = i0; i <= i1; i++) {
        let j = idx[i];
        if (j < 0) continue;
        for (;;) {                                   // walk to the nearest segment (the strips move little between evaluations)
          const dj = (k) => { const mx = (Q.x[k] + Q.x[k + 1]) / 2 - P.x[i], my = (Q.y[k] + Q.y[k + 1]) / 2 - P.y[i]; return mx * mx + my * my; };
          if (j > 0 && dj(j - 1) < dj(j)) j--; else if (j < Q.N - 1 && dj(j + 1) < dj(j)) j++; else break;
        }
        idx[i] = j;
        const ax = Q.x[j], ay = Q.y[j], ex = Q.x[j + 1] - ax, ey = Q.y[j + 1] - ay, wx = P.x[i] - ax, wy = P.y[i] - ay;
        const l = Math.hypot(ex, ey), u = (ex * wx + ey * wy) / (l * l); if (u < -0.25 || u > 1.25) continue;
        const c = ex * wy - ey * wx, dist = side * c / l, pen = (pr.gap != null ? pr.gap : gap) - dist;
        if (pen <= 0) continue;
        E += kC / 2 * pen * pen; if (-dist > deep) deep = -dist;
        if (!g) continue;
        const f = -kC * pen * side;   // dE/d(c/l) · side
        const dcp = [-ey, ex], dcb = [wy, -wx], dl = [ex / l, ey / l];
        // d(c/l) = dc/l − c dl / l²
        P.gx[i] += f * dcp[0] / l; P.gy[i] += f * dcp[1] / l;
        const bx = f * (dcb[0] / l - c * dl[0] / (l * l)), by = f * (dcb[1] / l - c * dl[1] / (l * l));
        Q.gx[j + 1] += bx; Q.gy[j + 1] += by;
        Q.gx[j] += -f * dcp[0] / l - bx; Q.gy[j] += -f * dcp[1] / l - by;
      }
    }
    if (g) for (const st of strips) {             // node forces → angles: θj moves every node after it
      const { N, ds, off, gx, gy } = st; let sx = 0, sy = 0;
      for (let j = N; j >= 1; j--) { sx += gx[j]; sy += gy[j]; st.sx[j] = sx; st.sy[j] = sy; const t = th[off + j - 1]; g[off + j - 1] += ds * (-Math.sin(t) * sx + Math.cos(t) * sy); }
    }
    if (want) S.deep = deep;
    return E;
  }

  // v4.20 (cravado 17:25, parts/proto42): the clamp's two lobe flanks, convex arcs of radius R tangent to the strip's plane at the root,
  // one each side, running `span` round and ending in a small round. The strip wraps onto a flank when the drum turns it off straight-out;
  // past the span it bends over the round. Penalties like the drums; the flanks turn with the drum, so their push is part of the torque (fd).
  function flank(st, m, want) {
    const F = S.flank, k = S.kDrum * 5; let E = 0;
    if (F.set != null && st.set !== F.set) return 0;   // thin_lip_r: the lips are on the thin set's clamps only
    for (const end of [0, 1]) {
      const C0 = end ? CB : CA, p = end ? m.pB : m.pA, h = end ? m.oB : m.oA, hx = Math.cos(h), hy = Math.sin(h);
      for (const sd of (F.side ? [end ? -F.side : F.side] : [1, -1])) {   // thin_lip_side: one lip only (mirrored on B)
        const nx = -hy * sd, ny = hx * sd, Rc = F.R + st.t / 2, cx = p[0] + Rc * nx, cy = p[1] + Rc * ny;   // the lobe's centre; the strip keeps outside it
        const ex = Math.sin(F.span), ey = -Math.cos(F.span);   // the end of the arc in the frame (heading, normal)
        const rx = cx + (F.R - F.r) * (ex * hx + ey * nx), ry = cy + (F.R - F.r) * (ex * hy + ey * ny), Rr = F.r + st.t / 2;   // the round's centre
        for (let q = 1; q <= st.N && q * st.ds < F.reach; q++) {
          const i = end ? st.N - q : q, x = st.x[i], y = st.y[i];
          for (const [ox, oy, R0, arc] of [[cx, cy, Rc, true], [rx, ry, Rr, false]]) {
            const ux = x - ox, uy = y - oy, d = Math.hypot(ux, uy), pen = R0 - d; if (pen <= 0) continue;
            if (arc) { const a = Math.atan2(ux * hx + uy * hy, -(ux * nx + uy * ny)); if (a < 0 || a > F.span) continue; if (want && a > S.wrapMax) S.wrapMax = a; }
            else if (want) S.past = true;
            E += k / 2 * pen * pen; const fx = -k * pen * ux / d, fy = -k * pen * uy / d;   // dE/dnode
            st.gx[i] += fx; st.gy[i] += fy;
            // dE/dφ through the obstacle turning about the axis: dE/dc = −dE/dnode, dc/dφ = ẑ × (c − C)
            if (want) S.fd[end] += -fx * -(oy - C0[1]) + -fy * (ox - C0[0]);
          }
        }
      }
    }
    return E;
  }

  function nearest(P, Q, idx, full) {             // each node of P → the nearest segment of Q (local search from the last one)
    for (let i = 0; i <= P.N; i++) {
      let lo = 0, hi = Q.N - 1;
      if (!full && idx[i] >= 0) { lo = Math.max(0, idx[i] - 6); hi = Math.min(Q.N - 1, idx[i] + 6); }
      let best = -1, bd = Infinity;
      for (let j = lo; j <= hi; j++) { const mx = (Q.x[j] + Q.x[j + 1]) / 2 - P.x[i], my = (Q.y[j] + Q.y[j + 1]) / 2 - P.y[i], d = mx * mx + my * my; if (d < bd) { bd = d; best = j; } }
      if (!full && (best === lo && lo > 0 || best === hi && hi < Q.N - 1)) { idx[i] = -1; i--; full = true; continue; }   // walked off the window: search all once
      idx[i] = best;
    }
  }
  function sideOf(P, Q, idx) {                    // the median side of P's nodes against Q
    const ds = [];
    for (let i = Math.ceil(P.N * 0.2); i <= Math.floor(P.N * 0.8); i++) { const j = idx[i], ax = Q.x[j], ay = Q.y[j], ex = Q.x[j + 1] - ax, ey = Q.y[j + 1] - ay; ds.push((ex * (P.y[i] - ay) - ey * (P.x[i] - ax)) / Math.hypot(ex, ey)); }
    ds.sort((a, b) => a - b); return ds[ds.length >> 1] < 0 ? -1 : 1;
  }

  function precond() {                            // 1 / a diagonal guess of the curvature per angle: bending + the far mouth's spring on the lever after it
    const Hd = new Float64Array(S.th.length);
    for (const st of S.strips) for (let j = 0; j < st.N; j++) { const rem = (st.N - j) * st.ds; Hd[st.off + j] = 1 / (2 * st.EIds + S.kEnd * rem * rem * 0.5 + st.q * rem * rem); }
    return Hd;
  }
  function lbfgs(th, M, maxIt) {                  // the minimum nearest th (in place); returns {it, gnorm}
    const n = th.length, m = 10, sH = [], yH = [], rho = [], g = new Float64Array(n), g2 = new Float64Array(n), d = new Float64Array(n), t2 = new Float64Array(n), Hd = S.Hd;
    let E = energy(th, g, M), it = 0, gn = 0;
    for (; it < maxIt; it++) {
      gn = 0; for (let i = 0; i < n; i++) gn = Math.max(gn, Math.abs(g[i])); if (gn < S.tol) break;
      for (let i = 0; i < n; i++) d[i] = -g[i];
      const al = [];
      for (let k = sH.length - 1; k >= 0; k--) { let a = 0; for (let i = 0; i < n; i++) a += sH[k][i] * d[i]; a *= rho[k]; al[k] = a; for (let i = 0; i < n; i++) d[i] -= a * yH[k][i]; }
      if (sH.length) { const k = sH.length - 1; let sy = 0, yy = 0; for (let i = 0; i < n; i++) { sy += sH[k][i] * yH[k][i]; yy += yH[k][i] * yH[k][i] * Hd[i]; } const h = sy / yy; for (let i = 0; i < n; i++) d[i] *= h * Hd[i]; }
      else { for (let i = 0; i < n; i++) d[i] *= Hd[i]; let dm = 0; for (let i = 0; i < n; i++) dm = Math.max(dm, Math.abs(d[i])); const h = Math.min(1, 0.05 / dm); for (let i = 0; i < n; i++) d[i] *= h; }
      for (let k = 0; k < sH.length; k++) { let b = 0; for (let i = 0; i < n; i++) b += yH[k][i] * d[i]; b *= rho[k]; for (let i = 0; i < n; i++) d[i] += sH[k][i] * (al[k] - b); }
      { let dm = 0; for (let i = 0; i < n; i++) dm = Math.max(dm, Math.abs(d[i])); if (dm > S.maxStep) for (let i = 0; i < n; i++) d[i] *= S.maxStep / dm; }   // a trust cap: never leap to another minimum, only fall when this one is gone
      let gd = 0; for (let i = 0; i < n; i++) gd += g[i] * d[i];
      if (gd >= 0) { sH.length = yH.length = rho.length = 0; for (let i = 0; i < n; i++) d[i] = -g[i] * 1e-3; gd = 0; for (let i = 0; i < n; i++) gd += g[i] * d[i]; }
      let step = 1, E2;
      for (let ls = 0; ls < 30; ls++) { for (let i = 0; i < n; i++) t2[i] = th[i] + step * d[i]; E2 = energy(t2, g2, M); if (E2 <= E + 1e-4 * step * gd) break; step *= 0.5; }
      const sv = new Float64Array(n), yv = new Float64Array(n); let sy = 0;
      for (let i = 0; i < n; i++) { sv[i] = t2[i] - th[i]; yv[i] = g2[i] - g[i]; sy += sv[i] * yv[i]; th[i] = t2[i]; g[i] = g2[i]; }
      if (sy > 1e-16) { sH.push(sv); yH.push(yv); rho.push(1 / sy); if (sH.length > m) { sH.shift(); yH.shift(); rho.shift(); } }
      if (Math.abs(E - E2) < 1e-15 * Math.max(1, Math.abs(E)) && step < 1e-3) break;
      E = E2;
    }
    return { it, gn };
  }

  function equilibrium(phA, phB) {               // the minimum at these drum angles, from the state in hand
    const M = S.strips.map((st) => mouths(st, phA, phB));
    if (!S.Hd) S.Hd = precond();
    energy(S.th, null, M);
    for (const pr of S.pairs) { nearest(S.strips[pr.b], S.strips[pr.a], pr.idxBA, false); nearest(S.strips[pr.a], S.strips[pr.b], pr.idxAB, false); }
    let its = 0, gn = 0;
    for (let outer = 0; outer < 12; outer++) {
      const r = lbfgs(S.th, M, 600); its += r.it; gn = r.gn;
      energy(S.th, null, M);
      let worst = 0;
      for (const st of S.strips) { const m = M[st.k], rx = st.x[st.N] - m.pB[0], ry = st.y[st.N] - m.pB[1]; st.lam[0] += S.kEnd * rx; st.lam[1] += S.kEnd * ry; worst = Math.max(worst, Math.hypot(rx, ry)); }
      for (const pr of S.pairs) { nearest(S.strips[pr.b], S.strips[pr.a], pr.idxBA, false); nearest(S.strips[pr.a], S.strips[pr.b], pr.idxAB, false); }
      if (worst < 2e-5 && gn < S.tol * 10) break;
    }
    S.fd = [0, 0]; S.wrapMax = 0; S.past = false;
    const g = new Float64Array(S.th.length); energy(S.th, g, M, true);
    return { M, its, gn };
  }

  function frame(phA, phB) {
    const { M, gn } = equilibrium(phA, phB);
    const out = new Float32Array(S.strips.length * NP * 2), sPer = []; let tA = 0, tB = 0, top = -1, shown = -1e9, jump = 0, sRoot = 0;
    for (const st of S.strips) {
      const { N, ds, off, EIds, x, y } = st, m = M[st.k];
      let kmax = Math.abs(S.th[off] - m.hA); for (let j = 1; j < N; j++) kmax = Math.max(kmax, Math.abs(S.th[off + j] - S.th[off + j - 1])); kmax = Math.max(kmax, Math.abs(m.hB - S.th[off + N - 1]));
      sPer.push(S.E * st.t / 2 * kmax / ds);
      // the bend right at each root (the clamp's exit edge, for the edge-radius check): curvature of the first and last joints
      sRoot = Math.max(sRoot, S.E * st.t / 2 * Math.max(Math.abs(S.th[off] - m.hA), Math.abs(m.hB - S.th[off + N - 1])) / ds);
      // −dE/dφ: the heading term at the mouth + the strip's pull on the mouth's lever (node forces summed from node 1; the end force at B)
      const dEdhA = -EIds * (S.th[off] - m.hA), dEdhB = EIds * (m.hB - S.th[off + N - 1]);
      tA -= dEdhA + st.sx[1] * m.dA[0] + st.sy[1] * m.dA[1];
      const fB = [-(st.lam[0]), -(st.lam[1])];   // dE/dpB = −(λ + k r) ≈ −λ at convergence
      tB -= dEdhB + fB[0] * m.dB[0] + fB[1] * m.dB[1];
      if (st.k === 0 && S.flank) { tA -= S.fd[0]; tB -= S.fd[1]; }   // the flanks' push, once (summed over every strip in energy)
      for (let k = 0; k < NP; k++) {
        const sIdx = N * k / (NP - 1), j = Math.min(N - 1, Math.floor(sIdx)), u = sIdx - j, px = x[j] + (x[j + 1] - x[j]) * u, py = y[j] + (y[j + 1] - y[j]) * u, o = (st.k * NP + k) * 2;
        if (S.prevPts) jump = Math.max(jump, Math.hypot(px - S.prevPts[o], py - S.prevPts[o + 1]));
        out[o] = px; out[o + 1] = py; if (py > top) top = py; const dd = Math.hypot(px, py - S.discY) - S.discR; if (dd > shown) shown = dd;
      }
    }
    S.prevPts = out;
    return { pts: out, tA, tB, smax: Math.max(...sPer), sPer, sRoot, deep: S.deep, crown: top - (S.discY + S.discR), shown, wrap: S.flank ? S.wrapMax / D : null, past: !!S.past, ok: gn < S.tol * 100, snap: jump > S.snapMm / 1000, jump };
  }

  // P: the sim's parameters {id: value}; C: the choreography (rows [t, A, B], absolute degrees)
  function prep(P, C) {
    AX = null;
    if (P.scale != null && P.scale !== 1) P = { ...P, lengths: P.lengths.map((L) => L * P.scale) };   // the master length scale: every strip by the same factor
    const mat = P._mat || { E: 110, rho: 8860 }, E = mat.E * 1e9, rho = mat.rho;
    MAT.E = E; MAT.rho = rho;                       // arch.js gives frame 0 with the same metal
    setSpacing(P.gap / 1000); setDrum(P.dia / 1000);
    // a second set (thin_lengths): its own scale, thickness and width, every strip in thin_slot (4 = the drum's inner side, hanging)
    if (P.thin_lengths && P.thin_on !== false) {
      const n0 = P.lengths.length, ts = P.thin_scale != null ? P.thin_scale : 1, tl = P.thin_lengths.map((L) => L * ts);
      P = { ...P, lengths: P.lengths.concat(tl), slots: (P.slots || P.lengths.map(() => 0)).slice(0, n0).concat(tl.map(() => P.thin_slot != null ? P.thin_slot : 4)),
            _t: P.lengths.map(() => P.t).concat(tl.map(() => P.thin_t || P.t)), _w: P.lengths.map(() => P.width).concat(tl.map(() => P.thin_width || P.width)), _set: P.lengths.map(() => 0).concat(tl.map(() => 1)) };
    }
    const slots = P.slots || P.lengths.map(() => 0), t = P.t / 1000, w = P.width / 1000;
    // thin_slot_b: the thin set clamped in another slot on drum B. arch.js knows one mirrored slot per ribbon, so frame 0 solves it in the mean slot
    // with both drums turned by half the difference (the same two mouths), and the solve uses each drum's own slot
    const slotsB = slots.map((s, k) => P._set && P._set[k] === 1 && P.thin_slot_b != null && P.thin_slot_b >= 0 ? P.thin_slot_b : s), half = slots.map((s, k) => ((slotsB[k] || 0) - (s || 0)) / 2 * GEO.slotStep);
    const tk = (k) => (P._t ? P._t[k] : P.t) / 1000, wk = (k) => (P._w ? P._w[k] : P.width) / 1000;
    const exk = (k) => P._set && P._set[k] === 1 && P.thin_ex ? P.thin_ex * D : 0;   // thin_ex (°): the thin set's mouths turned outward off the tangent
    const ribbons = P.lengths.map((L, k) => prepRibbon({ L: L / 1000, w: wk(k), t: tk(k), slot: ((slots[k] || 0) + (slotsB[k] || 0)) / 2, ex: exk(k) }));
    const solveSets = (phA, phB) => {                 // arch.js per group of the same half-turn, results back in strip order
      const res = new Array(ribbons.length); let ok = true;
      for (const h of [...new Set(half)]) { const ix = ribbons.map((_, k) => k).filter((k) => half[k] === h), r = solveAll(ix.map((k) => ribbons[k]), phA + h, phB + h); ix.forEach((k, i) => { res[k] = r.res[i]; }); ok = ok && r.ok; }
      return { res, ok };
    };
    const r0 = C.rows[0], ramp = (a, b, step = 5) => { const n = Math.max(1, Math.ceil(Math.abs(b - a) / step)); return Array.from({ length: n + 1 }, (_, i) => a + (b - a) * i / n); };
    const phi0 = (r0[1] - r0[2]) / 2;
    for (const p of ramp(0, P.day_deg || 0)) solveSets(p * D, -p * D);
    for (const p of ramp(P.day_deg || 0, phi0)) solveSets(p * D, -p * D);
    const s0 = solveSets(r0[1] * D, r0[2] * D);
    if (!s0.ok) throw new Error('arch.js cannot give frame 0 at ' + r0[1] + ', ' + r0[2]);
    const nodes = P.nodes || 160, strips = []; let off = 0;
    s0.res.forEach((r, k) => {
      const L = P.lengths[k] / 1000, N = Math.max(40, Math.round(nodes * L / (P.lengths[0] / 1000)));
      const th = resampleAngles(r.pts, N), st = { k, L, N, ds: L / N, off, t: tk(k), set: P._set ? P._set[k] : 0, slot: slots[k] || 0, slotB: slotsB[k] || 0, ex: exk(k), wind: 0, EIds: E * wk(k) * tk(k) ** 3 / 12 / (L / N), q: P.flat ? 0 : rho * 9.81 * wk(k) * tk(k),
        x: new Float64Array(N + 1), y: new Float64Array(N + 1), gx: new Float64Array(N + 1), gy: new Float64Array(N + 1), sx: new Float64Array(N + 2), sy: new Float64Array(N + 2), lam: [0, 0], th0: th };
      const m = mouths(st, r0[1] * D, r0[2] * D), turnA = 2 * Math.PI * Math.round((m.hA - th[0]) / (2 * Math.PI));
      if (turnA) for (let j = 0; j < N; j++) th[j] += turnA;   // the chain on the mouth's own turn (a drum wound past ±180° reads 2π off)
      st.wind = 2 * Math.PI * Math.round((th[N - 1] - m.hB) / (2 * Math.PI));
      strips.push(st); off += N;
    });
    const th = new Float64Array(off); for (const st of strips) th.set(st.th0, st.off);
    S = { P, C, strips, th, E, hubR: GEO.r, kEnd: 400, kDrum: 2e4, kC: (P.contact_k || 2000), gap: (P.contact === false ? -1 : 1) * t, skip: 0.02, tol: 2e-6, maxStep: 0.02, snapMm: P.snap_mm || 25,
          discR: (P.disc ? P.disc[0] : 420) / 2000, discY: (P.disc ? P.disc[1] : 25) / 1000, cache: new Map(), prevPts: null, deep: 0, pairs: [] };
    if (P.contact === false) S.kC = 0;
    // the pairs, outermost first: sides read once, here
    const M0 = strips.map((st) => mouths(st, r0[1] * D, r0[2] * D)); energy(th, null, M0);
    for (let k = 0; k + 1 < strips.length; k++) {
      if (strips[k].set !== strips[k + 1].set) continue;   // two sets (arches up, loops down) never meet: no contact pair between them
      const pr = { a: k, b: k + 1, gap: (P.contact === false ? -1 : 1) * (strips[k].t + strips[k + 1].t) / 2, idxAB: new Int32Array(strips[k].N + 1).fill(-1), idxBA: new Int32Array(strips[k + 1].N + 1).fill(-1) };
      nearest(strips[k + 1], strips[k], pr.idxBA, true); nearest(strips[k], strips[k + 1], pr.idxAB, true);
      pr.sideBA = sideOf(strips[k + 1], strips[k], pr.idxBA); pr.sideAB = sideOf(strips[k], strips[k + 1], pr.idxAB);
      S.pairs.push(pr);
    }
    // thin_lip_r: the thin set's clamps end in rounded lips (the v4.20 flank on a drum mouth): the loop rolls over radius R instead of kinking at the mouth
    if (P.thin_lip_r && P.root !== 'axis') S.flank = { set: 1, side: +P.thin_lip_side || 0, R: P.thin_lip_r / 1000, span: (P.thin_lip_deg || 60) * D, r: 0.0025, reach: (P.thin_lip_r / 1000) * (P.thin_lip_deg || 60) * D + 0.03 };
    if (P.root === 'axis') {                       // walk the roots from the rim mouth in to the axis clamp, a little at a time, so frame 0 stays on its branch
      const rR = (P.root_r || 15) / 1000, turn = (P.root_turn || 0) * D, n = Math.max(8, Math.ceil(Math.abs(P.root_turn || 0) / 5) + Math.ceil((GEO.r - rR) / 0.002));
      S.hubR = Math.min(rR, GEO.r) * 0.98;          // no drum outside the clamp: only the hub the clamp sits on
      if (P.flank_r) S.flank = { R: P.flank_r / 1000, span: (P.flank_deg || 35) * D, r: (P.flank_end || 2.5) / 1000, reach: (P.flank_r / 1000) * (P.flank_deg || 35) * D + 0.03 };
      for (let i = 1; i <= n; i++) { AX = { r: GEO.r + (rR - GEO.r) * i / n, turn: turn * i / n }; S.Hd = null; equilibrium(r0[1] * D, r0[2] * D); }
      S.prevPts = null;
    }
    return { n: C.rows.length, strips: strips.length, limitNm: (MOTORS[P.motor === 'roller485-lite' ? 'roller' : 'gim'] || MOTORS.gim).limitNm };
  }
  function solve(f) {
    const [, A, B] = S.C.rows[f], key = A + ',' + B;
    if (S.cache.has(key) && S.lastKey === key) return S.cache.get(key);
    const out = frame(A * D, B * D); S.cache.set(key, out); S.lastKey = key;
    return out;
  }
  // the same picture as ribbon-arch (frames have the same shape); with the root on the axis, the hub and the clamp instead of the drum and its mouth
  function draw(g, W, H, F, A, B, P, css, hue) {
    if (P.root !== 'axis') return self.RibbonArch.draw(g, W, H, F, A, B, P, css, hue);
    const T = self.RibbonArch.draw(g, W, H, F, A, B, Object.assign({}, P, { dia: 2 * (P.root_r || 15), _noSlot: true }), css, hue);
    const n = F && F.pts ? F.pts.length / (NP * 2) : 0;
    if (n) for (const [i, sx] of [[0, -P.gap / 2000], [NP - 1, P.gap / 2000]]) {
      g.beginPath(); g.moveTo(T.X(sx), T.Y(0)); g.lineTo(T.X(F.pts[2 * i]), T.Y(F.pts[2 * i + 1])); g.strokeStyle = css.fg; g.lineWidth = 3; g.stroke();
    }
    return T;
  }
  return { prep, solve, draw, NP, _state: () => S, _equilibrium: equilibrium, _energy: energy, _mouths: mouths };
})();
if (typeof module !== 'undefined') module.exports = self.RibbonStack;
