// flat.js · the 2D tab (Edson's sketch, 2026-10-24 01:03: "2D - laser cut traces, sheet metal"): the parts of the assembly laid flat on a
// millimetre grid, as the laser or the shear will see them. Outlines in bone, holes and cuts through, the part's gate colour on its
// contour, a dimension lit when its row is tapped. The drawing is measured, never pretty: 1px lines, the grid in --rule, 10 mm squares.
//
// UI phase (MOCK): the contours come from a stub below, not from the assembly's solids. The back end step is a section of each part's
// STEP at z=0 (build123d), one closed path per face, holes included, in millimetres: {name, make, status, paths:[[[x,y],…]…], dims:[…]}.

const NS = 'http://www.w3.org/2000/svg';
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

/** MOCK · the B6 shield foot as a laser-cut plate: an L bracket unfolded (the sheet-metal flat), two slots, three holes */
export function mockFlat(asm) {
  const foot = { name: (asm && asm.items.find((i) => i.kind === 'part') || {}).name || 'foot', make: 'cut', status: 'green',
    paths: [
      // the outline: 92 × 48, a tab 22 wide on the right (the return that folds up), the bend line dashed
      [[0, 0], [92, 0], [92, 48], [70, 48], [70, 32], [0, 32]],
      [[12, 16, 'c', 2.4]], [[46, 16, 'c', 2.4]], [[81, 40, 'c', 1.6]],                // Ø4.8 twice, Ø3.2 once (circle: x, y, 'c', r)
      [[22, 7], [36, 7], [36, 11], [22, 11]], [[52, 21], [62, 21], [62, 25], [52, 25]],    // two slots
    ],
    bends: [[[70, 32], [70, 48]]],
    dims: [
      { id: 'w', what: 'width', value: 92, from: [0, 0], to: [92, 0], off: -8, source: 'intent' },
      { id: 'h', what: 'height', value: 32, from: [0, 0], to: [0, 32], off: -8, source: 'intent' },
      { id: 'cc', what: 'holes, centre to centre', value: 34, from: [12, 16], to: [46, 16], off: 14, source: 'measured' },
      { id: 'd', what: 'hole Ø', value: 4.8, from: [12, 13.6], to: [12, 18.4], off: -6, source: 'measured', axis: 'y' },
      { id: 'tab', what: 'return', value: 16, from: [70, 32], to: [70, 48], off: 8, source: 'assumed' },
    ] };
  return { parts: [foot], mock: true };
}

export function createFlat(host) {
  host.innerHTML = `<svg class="flat" xmlns="${NS}"></svg><div class="flatcap mono"></div>`;
  const svg = host.querySelector('svg'), cap = host.querySelector('.flatcap');
  let data = null, lit = null, view = null;

  function render() {
    if (!data) { svg.innerHTML = ''; cap.textContent = ''; return; }
    const r = host.getBoundingClientRect(), W = Math.max(1, r.width), H = Math.max(1, r.height);
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    // bounds of every part, laid side by side with 12 mm between them
    let cursor = 0; const placed = [];
    for (const p of data.parts) {
      const xs = [], ys = [];
      for (const path of p.paths) for (const q of path) { xs.push(q[0] + (q[2] === 'c' ? q[3] : 0), q[0] - (q[2] === 'c' ? q[3] : 0)); ys.push(q[1] + (q[2] === 'c' ? q[3] : 0), q[1] - (q[2] === 'c' ? q[3] : 0)); }
      const b = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
      placed.push({ p, b, dx: cursor - b.x0 }); cursor += b.x1 - b.x0 + 12;
    }
    const bx1 = cursor - 12, by0 = Math.min(...placed.map((q) => q.b.y0)), by1 = Math.max(...placed.map((q) => q.b.y1));
    const pad = 46, k = Math.min((W - 2 * pad) / Math.max(1, bx1), (H - 2 * pad) / Math.max(1, by1 - by0));
    const ox = (W - k * bx1) / 2, oy = (H + k * (by1 + by0)) / 2;          // y up, as in the sheet's own coordinates
    const X = (x) => ox + k * x, Y = (y) => oy - k * y;
    view = { X, Y, k };
    let out = '';
    // the grid: 10 mm squares, every fifth line a little stronger, in the page's rules (never a picture of paper)
    const gx0 = Math.floor((0 - ox / k) / 10) * 10, gx1 = Math.ceil((W - ox) / k / 10) * 10, gy0 = Math.floor((oy - H) / k / 10) * 10, gy1 = Math.ceil(oy / k / 10) * 10;
    out += '<g class="grid">';
    for (let x = gx0; x <= gx1; x += 10) out += `<line x1="${X(x).toFixed(1)}" y1="0" x2="${X(x).toFixed(1)}" y2="${H}" class="${x % 50 === 0 ? 'g5' : ''}"/>`;
    for (let y = gy0; y <= gy1; y += 10) out += `<line x1="0" y1="${Y(y).toFixed(1)}" x2="${W}" y2="${Y(y).toFixed(1)}" class="${y % 50 === 0 ? 'g5' : ''}"/>`;
    out += '</g>';
    for (const { p, dx } of placed) {
      out += `<g class="part ${p.status || ''}" data-part="${esc(p.name)}">`;
      for (const path of p.paths) {
        if (path.length === 1 && path[0][2] === 'c') { const [cx, cy, , rr] = path[0]; out += `<circle cx="${X(cx + dx).toFixed(1)}" cy="${Y(cy).toFixed(1)}" r="${(rr * k).toFixed(1)}"/>`; continue; }
        out += `<path d="${path.map((q, i) => `${i ? 'L' : 'M'}${X(q[0] + dx).toFixed(1)} ${Y(q[1]).toFixed(1)}`).join(' ')} Z"/>`;
      }
      for (const b of p.bends || []) out += `<line class="bend" x1="${X(b[0][0] + dx).toFixed(1)}" y1="${Y(b[0][1]).toFixed(1)}" x2="${X(b[1][0] + dx).toFixed(1)}" y2="${Y(b[1][1]).toFixed(1)}"/>`;
      // dimensions: a line with two ticks and the number, lit (warn) when it is the one in hand, quiet otherwise
      for (const d of p.dims || []) {
        const vert = d.from[0] === d.to[0];
        const ax = X(d.from[0] + dx) + (vert ? d.off * k : 0), ay = Y(d.from[1]) - (vert ? 0 : d.off * k);
        const bx = X(d.to[0] + dx) + (vert ? d.off * k : 0), by = Y(d.to[1]) - (vert ? 0 : d.off * k);
        const t = 4;
        out += `<g class="dim ${lit === d.id ? 'lit' : ''} ${d.source}" data-dim="${esc(d.id)}"><line x1="${ax}" y1="${ay}" x2="${bx}" y2="${by}"/>`
          + (vert ? `<line x1="${ax - t}" y1="${ay}" x2="${ax + t}" y2="${ay}"/><line x1="${bx - t}" y1="${by}" x2="${bx + t}" y2="${by}"/>`
                  : `<line x1="${ax}" y1="${ay - t}" x2="${ax}" y2="${ay + t}"/><line x1="${bx}" y1="${by - t}" x2="${bx}" y2="${by + t}"/>`)
          + `<text x="${(ax + bx) / 2 + (vert ? -6 : 0)}" y="${(ay + by) / 2 + (vert ? 4 : -5)}" text-anchor="${vert ? 'end' : 'middle'}">${d.value}</text></g>`;
      }
      out += '</g>';
    }
    svg.innerHTML = out;
    cap.textContent = `${bx1.toFixed(1)} × ${(by1 - by0).toFixed(1)} mm · ${data.parts.length} ${data.parts.length === 1 ? 'part' : 'parts'} · 10 mm${data.mock ? ' · mock' : ''}`;
  }
  new ResizeObserver(render).observe(host);
  /** the flat as seen, a canvas at the pane's own size (freeze): the page's colours are written into the copy, since a serialised
      SVG cannot read studio.css */
  async function snapshot() {
    if (!data) return null;
    const r = svg.getBoundingClientRect(), W = Math.round(r.width), H = Math.round(r.height);
    const copy = svg.cloneNode(true);
    const src = svg.querySelectorAll('*'), dst = copy.querySelectorAll('*');
    src.forEach((el, i) => { const cs = getComputedStyle(el), d = dst[i]; for (const p of ['stroke', 'stroke-width', 'stroke-dasharray', 'fill', 'font', 'font-size', 'font-family', 'opacity']) d.style.setProperty(p, cs.getPropertyValue(p)); });
    copy.setAttribute('width', W); copy.setAttribute('height', H);
    const url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(copy));
    const img = await new Promise((res) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = url; });
    if (!img) return null;
    const dpr = Math.min(window.devicePixelRatio || 1, 3), c = document.createElement('canvas'); c.width = W * dpr; c.height = H * dpr; c.dpr = dpr;
    const x = c.getContext('2d'); x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg') || '#000'; x.fillRect(0, 0, c.width, c.height);
    x.drawImage(img, 0, 0, c.width, c.height);
    return c;
  }
  return {
    load(d) { data = d; lit = null; render(); },
    light(id) { lit = id; render(); },
    get data() { return data; },
    render, snapshot,
  };
}
