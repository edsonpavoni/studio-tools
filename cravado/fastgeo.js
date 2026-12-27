/* fastgeo.js · the smooth faces and the edge lines of a model, about ten times quicker than three's toCreasedNormals + EdgesGeometry: integer
   tables instead of one string per corner and two per edge. Same rounding, same order, same numbers (checked bit by bit against three's on
   four real assemblies, 31 to 450 models, 2026-12-26). server.py opens this file to the other ports, as it does viz.js: forno and the hub import the viewer from there. */
export function weld(P, n, mul, round) {                     // vertex → id of its rounded place
  let size = 16; while (size < n * 2) size <<= 1;
  const table = new Int32Array(size).fill(-1), id = new Int32Array(n), K = new Int32Array(n * 3), mask = size - 1; let ids = 0;
  for (let i = 0, j = 0; i < n; i++, j += 3) {
    const x = round ? Math.round(P[j] * mul) : ~~(P[j] * mul), y = round ? Math.round(P[j + 1] * mul) : ~~(P[j + 1] * mul), z = round ? Math.round(P[j + 2] * mul) : ~~(P[j + 2] * mul);
    let h = (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)); h = (h ^ (h >>> 15)) & mask;
    for (;;) { const t = table[h]; if (t < 0) { table[h] = ids; K[ids * 3] = x; K[ids * 3 + 1] = y; K[ids * 3 + 2] = z; id[i] = ids++; break; } if (K[t * 3] === x && K[t * 3 + 1] === y && K[t * 3 + 2] === z) { id[i] = t; break; } h = (h + 1) & mask; }
  }
  return { id, ids };
}
export function creaseAndEdges(P, creaseDot, edgeDot, wantEdges) {   // P: Float32Array, 9 numbers a triangle
  const nv = P.length / 3, nt = nv / 3, N = new Float64Array(nt * 3);
  for (let i = 0; i < nt; i++) { const p = i * 9, ux = P[p + 6] - P[p + 3], uy = P[p + 7] - P[p + 4], uz = P[p + 8] - P[p + 5], vx = P[p] - P[p + 3], vy = P[p + 1] - P[p + 4], vz = P[p + 2] - P[p + 5];
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, k = 1 / (Math.sqrt(x * x + y * y + z * z) || 1); N[i * 3] = x * k; N[i * 3 + 1] = y * k; N[i * 3 + 2] = z * k; }
  const { id, ids } = weld(P, nv, (1 + 1e-10) * 1e2, false), at = new Int32Array(ids + 1), list = new Int32Array(nv);
  for (let i = 0; i < nv; i++) at[id[i] + 1]++; for (let i = 0; i < ids; i++) at[i + 1] += at[i]; const fillAt = at.slice(0, ids); for (let i = 0; i < nv; i++) list[fillAt[id[i]]++] = (i / 3) | 0;
  const out = new Float32Array(nv * 3);
  for (let i = 0; i < nv; i++) { const t = ((i / 3) | 0) * 3, a = N[t], b = N[t + 1], c = N[t + 2]; let x = 0, y = 0, z = 0;
    for (let k = at[id[i]], e = at[id[i] + 1]; k < e; k++) { const o = list[k] * 3; if (a * N[o] + b * N[o + 1] + c * N[o + 2] > creaseDot) { x += N[o]; y += N[o + 1]; z += N[o + 2]; } }
    const k = 1 / (Math.sqrt(x * x + y * y + z * z) || 1); out[i * 3] = x * k; out[i * 3 + 1] = y * k; out[i * 3 + 2] = z * k; }
  if (!wantEdges) return { normal: out, edges: null };
  const w = weld(P, nv, 1e4, true).id; let size = 16; while (size < nv * 2) size <<= 1; const mask = size - 1;
  const A = new Int32Array(size).fill(-1), B = new Int32Array(size), slot = new Int32Array(size), I0 = new Int32Array(nv), I1 = new Int32Array(nv), live = new Uint8Array(nv), E = []; let ne = 0;
  const find = (a, b) => { let h = Math.imul(a, 73856093) ^ Math.imul(b, 19349663); h = (h ^ (h >>> 15)) & mask; while (A[h] >= 0 && !(A[h] === a && B[h] === b)) h = (h + 1) & mask; return h; };
  const push = (i, j) => E.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2], P[j * 3], P[j * 3 + 1], P[j * 3 + 2]);
  for (let t = 0; t < nt; t++) { const v = t * 3, a = w[v], b = w[v + 1], c = w[v + 2]; if (a === b || b === c || c === a) continue;
    for (let j = 0; j < 3; j++) { const i0 = v + j, i1 = v + (j + 1) % 3, p = w[i0], q = w[i1], r = find(q, p);
      if (A[r] >= 0 && live[slot[r]]) { const s = slot[r], o = ((I0[s] / 3) | 0) * 3; if (N[v] * N[o] + N[v + 1] * N[o + 1] + N[v + 2] * N[o + 2] <= edgeDot) push(i0, i1); live[s] = 0; }
      else { const f = find(p, q); if (A[f] < 0) { A[f] = p; B[f] = q; slot[f] = ne; I0[ne] = i0; I1[ne] = i1; live[ne++] = 1; } } } }
  for (let s = 0; s < ne; s++) if (live[s]) push(I0[s], I1[s]);
  return { normal: out, edges: new Float32Array(E) };
}
