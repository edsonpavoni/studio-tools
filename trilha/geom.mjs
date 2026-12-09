// geom.mjs · the pure geometry place.mjs and ghost.mjs share (2026-10-22, split out so it can be
// tested: tests/js/geom.test.mjs). No I/O, no argv: importing it runs nothing.

/** turn (x, y) counter-clockwise by r degrees (netmap._rot, the page's applyMoves). Quarter turns are exact;
 *  any other angle (free-angle rotation, 2026-11-05) takes the trigonometry */
export const rot = (x, y, r) => {
  if (r === 0) return [x, y]
  const q = ((r % 360) + 360) % 360
  if (q === 0) return [x, y]
  if (q === 90) return [-y, x]
  if (q === 180) return [-x, -y]
  if (q === 270) return [y, -x]
  const a = q * Math.PI / 180, c = Math.cos(a), s = Math.sin(a)
  return [c * x - s * y, s * x + c * y]
}

/** the bounding box [w', h'] of a w x h rect turned r degrees (exact swap at quarter turns, tilted box otherwise) */
export function turnWH(w, h, r) {
  const q = ((r % 360) + 360) % 360
  if (q === 0 || q === 180) return [w, h]
  if (q === 90 || q === 270) return [h, w]
  const a = q * Math.PI / 180, c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a))
  return [w * c + h * s, w * s + h * c]
}

/** a keep-out ({x,y,w,h} | {x,y,r} | {poly}) as its bounding box [x0, y0, x1, y1]; a circle as its square */
export function keepoutBox(k) {
  if (k.poly) {
    const xs = k.poly.map((q) => q[0]), ys = k.poly.map((q) => q[1])
    return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]
  }
  if (k.r) return [k.x - k.r, k.y - k.r, k.x + k.r, k.y + k.r]
  return [k.x - k.w / 2, k.y - k.h / 2, k.x + k.w / 2, k.y + k.h / 2]
}

/** Prim's minimum spanning tree over points with .x/.y (or [x, y]): [[i, j], ...] index pairs, n-1 of them.
    Ties go to the first pair met (tree order, then remaining order), so the result is deterministic.
    trilha-fast 2026-11-04: O(n^2) with the same ties (tests/js/geom.test.mjs checks it against the old O(n^3) one). */
export function mstPairs(P) {   // trilha-fast: O(n^2) Prim (was O(n^3)); same tie order: (d, tree position of the parent, index)
  const n = P.length, out = []
  if (n < 2) return out
  const X = new Float64Array(n), Y = new Float64Array(n)
  for (let i = 0; i < n; i++) { const p = P[i]; X[i] = Array.isArray(p) ? p[0] : p.x; Y[i] = Array.isArray(p) ? p[1] : p.y }
  const d = new Float64Array(n).fill(Infinity), par = new Int32Array(n), pos = new Int32Array(n).fill(-1), inT = new Uint8Array(n)
  let last = 0; inT[0] = 1; pos[0] = 0
  for (let k = 1; k < n; k++) {
    for (let b = 0; b < n; b++) if (!inT[b]) { const dd = Math.hypot(X[last] - X[b], Y[last] - Y[b]); if (dd < d[b]) { d[b] = dd; par[b] = last } }
    let bb = -1
    for (let b = 0; b < n; b++) if (!inT[b]) { if (bb < 0 || d[b] < d[bb] || (d[b] === d[bb] && pos[par[b]] < pos[par[bb]])) bb = b }
    out.push([par[bb], bb]); inT[bb] = 1; pos[bb] = k; last = bb
  }
  return out
}

/** proper crossing of segments ab and cd ([x, y] points): touching at an end or collinear does not count */
export function segCross(a, b, c, d) {
  const o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
  const d1 = o(c, d, a), d2 = o(c, d, b), d3 = o(a, b, c), d4 = o(a, b, d)
  return ((d1 > 0) !== (d2 > 0)) && ((d3 > 0) !== (d4 > 0))
}

/** a box [x0,y0,x1,y1] turned r degrees about the origin of its coordinates, as a box again */
export function rotBox(b, r) {
  const cs = [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]].map(([x, y]) => rot(x, y, r))
  return [Math.min(...cs.map((q) => q[0])), Math.min(...cs.map((q) => q[1])), Math.max(...cs.map((q) => q[0])), Math.max(...cs.map((q) => q[1]))]
}

/** overlap area of two boxes, each grown by gap (0 when apart by more than gap) */
export const overlap = (a, b, gap) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]) + gap) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]) + gap)

/** the seeded LCG both tools use: same seed, same run */
export function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32) }

// ---- bodies (trilha-stage2, 2026-11-04: the 3D envelope, studio/trilha-envelope/place_hook.md). A body is the
// convex hull of a part's silhouette: [[x, y], ...] CCW or CW, <= 64 vertices. envelope.py (shapely, exact
// polygons) stays the final gate; these are the annealer's fast, conservative stand-ins.

/** (x, y) turned r degrees CCW, any r (quarter turns exact, as envelope.py R()) */
export function rotA(x, y, r) {
  const q = ((r % 360) + 360) % 360
  if (q === 0) return [x, y]
  if (q === 90) return [-y, x]
  if (q === 180) return [-x, -y]
  if (q === 270) return [y, -x]
  const a = q * Math.PI / 180, c = Math.cos(a), s = Math.sin(a)
  return [c * x - s * y, s * x + c * y]
}

/** a local hull turned r degrees CCW about the pivot and moved to (x, y) */
export function hullWorld(hull, x, y, r) { return hull.map(([hx, hy]) => { const [a, b] = rotA(hx, hy, r); return [x + a, y + b] }) }

export function polyBox(P) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity
  for (const [x, y] of P) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y }
  return [x0, y0, x1, y1]
}

/** SAT over both polygons' edge normals: > 0 = penetration depth (mm), <= 0 = minus the widest separation
    found. The separation is a lower bound of the true distance, so a clash test on it is conservative. */
export function satDepth(A, B) {
  let best = Infinity
  for (const P of [A, B]) {
    for (let i = 0; i < P.length; i++) {
      const p = P[i], q = P[(i + 1) % P.length]
      let nx = q[1] - p[1], ny = p[0] - q[0]
      const L = Math.hypot(nx, ny)
      if (L < 1e-12) continue
      nx /= L; ny /= L
      let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity
      for (const v of A) { const d = v[0] * nx + v[1] * ny; if (d < a0) a0 = d; if (d > a1) a1 = d }
      for (const v of B) { const d = v[0] * nx + v[1] * ny; if (d < b0) b0 = d; if (d > b1) b1 = d }
      const o = Math.min(a1, b1) - Math.max(a0, b0)
      if (o < best) best = o
    }
  }
  return best
}

/** point in polygon (even-odd), any simple polygon */
export function inPoly(x, y, P) {
  let inside = false
  for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
    const [xi, yi] = P[i], [xj, yj] = P[j]
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside
  }
  return inside
}

/** distance from (x, y) to the polygon's boundary */
export function distToEdges(x, y, P) {
  let d = Infinity
  for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
    const [ax, ay] = P[j], [bx, by] = P[i], dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy
    const t = L ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L)) : 0
    d = Math.min(d, Math.hypot(x - ax - t * dx, y - ay - t * dy))
  }
  return d
}

/** distance from (x, y) to a convex polygon (0 inside) */
export function distToConvex(x, y, P) { return inPoly(x, y, P) ? 0 : distToEdges(x, y, P) }

/** how far a convex body A pokes outside the board outline (any simple polygon), in mm, past `ok` mm of
    allowance: the body's boundary sampled every `step` mm, plus every outline vertex inside the body
    (a notch biting into it). 0 = inside. */
export function polyOutside(A, outline, ok = 0, step = 1) {
  if (!outline || outline.length < 3) return 0
  let pen = 0
  const probe = (x, y) => { if (!inPoly(x, y, outline)) { const d = distToEdges(x, y, outline) - ok; if (d > 1e-6) pen += d } }
  for (let i = 0; i < A.length; i++) {
    const p = A[i], q = A[(i + 1) % A.length], n = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / step))
    for (let k = 0; k < n; k++) probe(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n)
  }
  for (const [x, y] of outline) if (inPoly(x, y, A)) { const d = distToEdges(x, y, A) - ok; if (d > 1e-6) pen += d }
  return pen
}

/** a field for polyOutside's question, built once per board: f(x, y) = how far (mm) the point lies outside
    the outline (0 inside), on a `res` mm grid, bilinear; the outline's reflex corners are kept to catch a
    notch biting into a body. outsideBy(field, A, ok) answers like polyOutside, in O(perimeter / step). */
export function outsideField(outline, res = 0.25, pad = 30) {
  const [x0, y0, x1, y1] = polyBox(outline)
  const X0 = x0 - pad, Y0 = y0 - pad, nx = Math.ceil((x1 - x0 + 2 * pad) / res) + 1, ny = Math.ceil((y1 - y0 + 2 * pad) / res) + 1
  const F = new Float32Array(nx * ny)
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const x = X0 + i * res, y = Y0 + j * res
    F[j * nx + i] = inPoly(x, y, outline) ? 0 : distToEdges(x, y, outline)
  }
  // reflex corners (the outline's orientation from its signed area)
  let A2 = 0
  for (let i = 0, j = outline.length - 1; i < outline.length; j = i++) A2 += outline[j][0] * outline[i][1] - outline[i][0] * outline[j][1]
  const reflex = []
  for (let i = 0; i < outline.length; i++) {
    const p = outline[(i + outline.length - 1) % outline.length], q = outline[i], r = outline[(i + 1) % outline.length]
    const cr = (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])
    if (cr * A2 < -1e-9) reflex.push(q)
  }
  const at = (x, y) => {
    const fx = (x - X0) / res, fy = (y - Y0) / res
    if (fx < 0 || fy < 0 || fx >= nx - 1 || fy >= ny - 1) return distToEdges(x, y, outline)
    const i = Math.floor(fx), j = Math.floor(fy), u = fx - i, v = fy - j, k = j * nx + i
    return (F[k] * (1 - u) + F[k + 1] * u) * (1 - v) + (F[k + nx] * (1 - u) + F[k + nx + 1] * u) * v
  }
  return { at, reflex, outline }
}

function properCross(a, b, c, d) {
  const o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
  const d1 = o(c, d, a), d2 = o(c, d, b), d3 = o(a, b, c), d4 = o(a, b, d)
  return d1 * d2 < -1e-12 && d3 * d4 < -1e-12
}

export function outsideBy(field, A, ok = 0, step = 1) {
  let pen = 0
  for (let i = 0; i < A.length; i++) {
    const p = A[i], q = A[(i + 1) % A.length], n = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / step))
    for (let k = 0; k < n; k++) { const d = field.at(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) - ok; if (d > 1e-3) pen += d }
  }
  const [bx0, by0, bx1, by1] = polyBox(A)
  if (pen <= 0) {       // every sample inside: an outline edge crossing the body's still means part of it is out
    const O = field.outline
    for (let i = 0, j = O.length - 1; i < O.length; j = i++) {
      const a = O[j], b = O[i]
      if (Math.max(a[0], b[0]) < bx0 || Math.min(a[0], b[0]) > bx1 || Math.max(a[1], b[1]) < by0 || Math.min(a[1], b[1]) > by1) continue
      for (let k = 0; k < A.length; k++) if (properCross(a, b, A[k], A[(k + 1) % A.length])) { pen += 0.1; break }
    }
  }
  if (field.reflex.length) {
    for (const [x, y] of field.reflex) if (x > bx0 && x < bx1 && y > by0 && y < by1 && inPoly(x, y, A)) { const d = distToEdges(x, y, A) - ok; if (d > 1e-6) pen += d }
  }
  return pen
}
