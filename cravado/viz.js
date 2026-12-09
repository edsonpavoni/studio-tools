/* viz.js · cravado's one 3D viewer. Every session that shows Edson a model embeds this; none writes its own.
   The page it lives in: VIZ.md (the iframe line, the module lines, the keys, what not to do).

   import { mount } from `//${location.hostname}:8874/viz.js`;
   const v = mount(el, { models: [{ part: 'roller485-lite' }, { file: 'artworks/x/out/bracket.stl', name: 'bracket', color: 'accent' }] });
   v.view(7); v.fit(); v.ortho(true); v.edges(false); v.show('bracket', false); v.load([...]); v.dispose();

   A model is one of: { part: '<studio part id>' } (its canonical model.stl, rebuilt by the server when the part changed),
   { file: '<path under 0000 AI, relative or absolute>' }, { src: '<url that sends CORS>' }, { stl: ArrayBuffer }.
   Optional on each: name, color ('bone' default · 'ash' · 'accent' · 'ink' · any hex), opacity, at [x,y,z] or a list of
   placements [{at, rot}], rot [rx,ry,rz] in degrees, marks [{axis,dir,len,label} | {pt,label} | {box:[[],[]]} | {line:[[],[]]}].
   { assembly: '<path to an assembly folder or assembly.json under 0000 AI>' } loads a whole manifest, resolved by the server.

   Keys (Onshape's order on bare digits; no modifiers, the iPad has none): 1 front · 2 back · 3 left · 4 right · 5 top ·
   6 bottom · 7 iso · 8 ortho/persp · 9 edges only · 0 fit. Also f fit · o ortho · e edges. The same ten keys as a 36px tap row
   under the model, on every device (Edson: "beautiful, and useful").
   Z stays up, as in CAD: models and marks are in millimetres, nothing is rotated but the grid. */
import * as THREE from './vendor/three.module.min.js';
import { OrbitControls } from './vendor/OrbitControls.js';
import { STLLoader } from './vendor/STLLoader.js';
import { toCreasedNormals } from './vendor/BufferGeometryUtils.js';

const BASE = new URL('.', import.meta.url).href.replace(/\/$/, '');   // the cravado server this module came from
const FALLBACK = { bg: '#000000', fg: '#e8e4dc', quiet: '#8a867e', faint: '#4a4742', rule: '#1a1a1a', ruleStrong: '#2a2a2a', accent: '#8a6420', surface: '#070707' };
const VIEWS = {
  1: ['front', [0, -1, 0]], 2: ['back', [0, 1, 0]], 3: ['left', [-1, 0, 0]], 4: ['right', [1, 0, 0]],
  5: ['top', [0, -1e-4, 1]], 6: ['bottom', [0, 1e-4, -1]], 7: ['iso', [1, -1, 0.8]],
};
const ROW = [[1, 'front'], [2, 'back'], [3, 'left'], [4, 'right'], [5, 'top'], [6, 'bottom'], [7, 'iso'], [8, 'ortho'], [9, 'edges'], [0, 'fit']];
const PT = { front: 'frente', back: 'trás', left: 'esq', right: 'dir', top: 'cima', bottom: 'baixo', iso: 'iso', ortho: 'orto', edges: 'arestas', fit: 'ajustar' };
const EDGE_LIMIT = 300000;   // triangles; above it an organic mesh would turn every face into an edge

let cssInjected = false;
function css() {
  if (cssInjected) return; cssInjected = true;
  const s = document.createElement('style'); s.dataset.cravado = 'viz';
  s.textContent = `
  .cv{position:relative;overflow:hidden;outline:none;display:flex;flex-direction:column;min-height:120px;--cv-fg:var(--fg,${FALLBACK.fg});--cv-quiet:var(--quiet,${FALLBACK.quiet});--cv-faint:var(--faint,${FALLBACK.faint});--cv-rule:var(--rule,${FALLBACK.rule});--cv-accent:var(--accent,${FALLBACK.accent});--cv-mono:var(--mono,ui-monospace,"SF Mono",Menlo,monospace);--cv-hit:var(--hit,44px)}
  .cv .cv-stage{position:relative;flex:1;min-height:0;cursor:grab}
  .cv .cv-stage:active{cursor:grabbing}
  .cv canvas{display:block;width:100%;height:100%}
  .cv .cv-labels{position:absolute;inset:0;pointer-events:none;overflow:hidden}
  .cv .cv-labels span{position:absolute;transform:translate(6px,-50%);font:11px/1 var(--cv-mono);letter-spacing:.06em;color:var(--cv-accent);white-space:nowrap}
  .cv .cv-row{display:flex;gap:2px;flex:none;border-top:1px solid var(--cv-rule)}
  .cv .cv-row button{flex:1;min-width:0;height:36px;border:0;border-radius:0;background:transparent;padding:0;margin:0;cursor:pointer;font:11px/1.2 var(--cv-mono);letter-spacing:.06em;text-transform:none;color:var(--cv-quiet);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;-webkit-tap-highlight-color:transparent}
  .cv .cv-row button b{font-weight:400;color:var(--cv-fg)}
  .cv .cv-row button.on{color:var(--cv-fg)}
  .cv .cv-row button.on b{color:var(--cv-accent)}
  .cv .cv-cap{position:absolute;left:10px;bottom:8px;font:11px/1.4 var(--cv-mono);letter-spacing:.06em;color:var(--cv-faint);pointer-events:none;white-space:nowrap}
  .cv .cv-layers{display:flex;flex-wrap:wrap;gap:0 14px;flex:none;border-top:1px solid var(--cv-rule);padding:4px 8px}
  /* tighter (Edson 2026-10-26 23:05): the layers and the keys were a third of the pane. Vow 8 bent: 28/36 px rows, still full-width targets */
  .cv .cv-layers button.sel{color:var(--cv-accent,#8a6420)}
  .cv .cv-layers button{height:28px;border:0;border-radius:0;background:transparent;padding:0;cursor:pointer;font:11px/1 var(--cv-mono);letter-spacing:.02em;text-transform:none;color:var(--cv-fg);display:flex;align-items:center;gap:8px;-webkit-tap-highlight-color:transparent}
  .cv .cv-layers button i{width:8px;height:8px;display:inline-block;background:var(--cv-fg);flex:none}
  .cv .cv-layers button.off{color:var(--cv-faint)} .cv .cv-layers button.off i{opacity:.25}
  @media (max-width:520px){.cv .cv-row button span{display:none}}`;
  document.head.append(s);
}

function tokens(el) {
  const cs = getComputedStyle(el);
  const g = (n, f) => (cs.getPropertyValue(n) || '').trim() || f;
  return { bg: g('--bg', FALLBACK.bg), fg: g('--fg', FALLBACK.fg), quiet: g('--quiet', FALLBACK.quiet), faint: g('--faint', FALLBACK.faint),
           rule: g('--rule', FALLBACK.rule), ruleStrong: g('--rule-strong', FALLBACK.ruleStrong), accent: g('--accent', FALLBACK.accent), surface: FALLBACK.surface };
}

function modelUrl(m) {
  if (m.src) return m.src;
  if (m.part) return `${BASE}/api/model?part=${encodeURIComponent(m.part)}`;
  if (m.file) return `${BASE}/file/${m.file.split('/').map(encodeURIComponent).join('/')}`;
  return null;
}

export function mount(el, opts = {}) {
  css();
  el.classList.add('cv'); el.tabIndex = 0;
  const T = tokens(el);
  const lang = opts.lang || (document.documentElement.lang || 'en').slice(0, 2);
  const units = opts.units === 'm' ? 1000 : opts.units === 'cm' ? 10 : opts.units === 'in' ? 25.4 : 1;
  const colorOf = c => !c || c === 'bone' ? T.surface : c === 'ink' ? T.fg : c === 'ash' || c === 'quiet' ? T.quiet : c === 'accent' ? T.accent : c;
  const edgeOf = c => (!c || c === 'bone' || c === 'ink') ? T.fg : c === 'ash' || c === 'quiet' ? T.quiet : c === 'accent' ? T.accent : new THREE.Color(c).lerp(new THREE.Color(T.fg), 0.55).getStyle();

  const stage = document.createElement('div'); stage.className = 'cv-stage';
  const labels = document.createElement('div'); labels.className = 'cv-labels';
  const cap = document.createElement('div'); cap.className = 'cv-cap';
  stage.append(labels, cap); el.append(stage);
  const layersEl = document.createElement('div'); layersEl.className = 'cv-layers'; layersEl.hidden = true; el.append(layersEl);
  // the key row, on every device. Edson, 2026-10-21 13:42, after seeing it: "leave like this. Is beautiful, and useful."
  // opts.row: true (default) · 'touch' (only where there is no keyboard) · false (never)
  const touch = (() => { try { return matchMedia('(hover: none) and (pointer: coarse)').matches || (navigator.maxTouchPoints > 0 && !matchMedia('(hover: hover)').matches); } catch (e) { return false; } })();
  const row = document.createElement('div'); row.className = 'cv-row';
  if (opts.row === undefined || opts.row === true || (opts.row === 'touch' && touch)) {
    for (const [n, w] of ROW) {
      const b = document.createElement('button'); b.dataset.n = n;
      b.innerHTML = `<b>${n}</b><span>${lang === 'pt' ? PT[w] : w}</span>`;
      b.onclick = () => { key(String(n)); el.focus({ preventScroll: true }); };
      row.append(b);
    }
    el.append(row);
  }

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  stage.prepend(renderer.domElement);
  const scene = new THREE.Scene();
  const persp = new THREE.PerspectiveCamera(35, 1, 0.1, 10000);
  const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10000);
  persp.up.set(0, 0, 1); ortho.up.set(0, 0, 1);
  let cam = persp;
  const controls = new OrbitControls(cam, renderer.domElement);
  controls.enableDamping = true; controls.dampingFactor = 0.12; controls.screenSpacePanning = true;
  scene.add(new THREE.HemisphereLight(0xffffff, 0x1a1816, 1.0));
  const keyL = new THREE.DirectionalLight(0xffffff, 1.4); keyL.position.set(200, -300, 500); scene.add(keyL);
  const fill = new THREE.DirectionalLight(0xffffff, 0.5); fill.position.set(-300, 200, 100); scene.add(fill);
  const world = new THREE.Group(); scene.add(world);
  let grid = null;
  const items = [];        // {name, group, meshes[], edges[], marks[], visible, color}
  let showEdges = opts.edges !== false, edgesOnly = false, viewName = 'iso', bbox = null;
  // opts.fitbox [[x0,y0,z0],[x1,y1,z1]] (mm): frame this box instead of the parts (forno: the whole bed at a set zoom); the caption still measures the parts
  const toBox = (b) => Array.isArray(b) && b.length === 2 ? new THREE.Box3(new THREE.Vector3(...b[0]), new THREE.Vector3(...b[1])) : null;
  let fitBox = toBox(opts.fitbox);
  const loader = new STLLoader();

  // ---- render on demand: a loop only while the controls move
  let raf = 0, frames = 0;
  function render() { placeLabels(); renderer.render(scene, cam); }
  function tick() {
    const moved = controls.update();
    render();
    frames = moved ? 0 : frames + 1;
    raf = frames < 3 ? requestAnimationFrame(tick) : 0;
  }
  function wake() { frames = 0; if (!raf) raf = requestAnimationFrame(tick); }
  controls.addEventListener('change', wake); controls.addEventListener('start', wake);

  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
    renderer.setSize(w, h, false);
    persp.aspect = w / h; persp.updateProjectionMatrix();
    frustum(); wake();
  }
  const ro = new ResizeObserver(resize); ro.observe(stage);

  // ---- cameras
  function dist() { return cam.position.distanceTo(controls.target); }
  function frustum() {
    const w = stage.clientWidth || 1, h = stage.clientHeight || 1;
    const halfH = (cam === ortho ? persp.position.distanceTo(controls.target) : dist()) * Math.tan(THREE.MathUtils.degToRad(persp.fov / 2));
    ortho.left = -halfH * w / h; ortho.right = halfH * w / h; ortho.top = halfH; ortho.bottom = -halfH; ortho.updateProjectionMatrix();
  }
  function look(dir) {
    const d = dist() > 1e-6 ? dist() : 100;      // the first look, before anything is loaded: give the camera a distance
    const v = new THREE.Vector3(...dir).normalize().multiplyScalar(d);
    cam.position.copy(controls.target).add(v);
    cam.lookAt(controls.target);
    const other = cam === persp ? ortho : persp; other.position.copy(cam.position); other.quaternion.copy(cam.quaternion);
    controls.enableDamping = false; controls.update(); controls.enableDamping = true;
    caption(); wake();
  }
  function fit() {
    const frame = fitBox || bbox;
    if (!frame || frame.isEmpty()) return;
    const s = frame.getBoundingSphere(new THREE.Sphere());
    const r = Math.max(s.radius, 0.5);
    const w = stage.clientWidth || 1, h = stage.clientHeight || 1;
    const vfov = THREE.MathUtils.degToRad(persp.fov / 2), hfov = Math.atan(Math.tan(vfov) * w / h);
    const d = r / Math.sin(Math.min(vfov, hfov)) * 1.05;
    const dir = cam.position.clone().sub(controls.target); if (dir.lengthSq() < 1e-9) dir.set(...VIEWS[7][1]);
    controls.target.copy(s.center);
    cam.position.copy(s.center).add(dir.normalize().multiplyScalar(d));
    persp.near = Math.max(d / 100, 0.01); persp.far = d * 20 + r * 10; persp.updateProjectionMatrix();
    ortho.near = -r * 20; ortho.far = d * 20 + r * 10; ortho.zoom = 1;
    const other = cam === persp ? ortho : persp; other.position.copy(cam.position);
    cam.lookAt(controls.target); other.quaternion.copy(cam.quaternion);
    frustum();
    controls.enableDamping = false; controls.update(); controls.enableDamping = true;
    if (grid && bbox && !bbox.isEmpty()) { grid.position.z = bbox.min.z; }
    wake();
  }
  function setOrtho(on) {
    const next = on ? ortho : persp; if (next === cam) return;
    next.position.copy(cam.position); next.quaternion.copy(cam.quaternion);
    if (next === persp) { // ortho zoom → distance
      const d = ortho.position.distanceTo(controls.target) / ortho.zoom;
      const dir = ortho.position.clone().sub(controls.target).normalize();
      persp.position.copy(controls.target).add(dir.multiplyScalar(d));
    }
    cam = next; controls.object = cam; if (cam === ortho) { frustum(); ortho.zoom = 1; ortho.updateProjectionMatrix(); }
    controls.enableDamping = false; controls.update(); controls.enableDamping = true;
    rowState(); caption(); wake();
  }
  function setEdges(on, only) {
    showEdges = on; edgesOnly = !!only && on;
    for (const it of items) {
      it.edges.forEach(e => e.visible = showEdges && it.visible);
      it.meshes.forEach(m => { m.material.colorWrite = !edgesOnly; m.visible = it.visible; });
    }
    rowState(); wake();
  }

  // ---- loading
  function parse(buf) {
    let geo = loader.parse(buf);
    if (units !== 1) geo.scale(units, units, units);
    geo.computeVertexNormals();
    try { geo = toCreasedNormals(geo, THREE.MathUtils.degToRad(30)); } catch (e) {}
    geo.computeBoundingBox();
    return geo;
  }
  function build(m, geo) {
    const it = { m, name: m.name || m.part || (m.file || m.src || 'model').split('/').pop().replace(/\.[^.]+$/, ''), group: new THREE.Group(), meshes: [], edges: [], marks: [], visible: m.visible !== false, color: colorOf(m.color) };
    const opacity = m.opacity === undefined ? 1 : m.opacity;
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(it.color), roughness: 0.6, metalness: 0.08, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, transparent: opacity < 1, opacity, colorWrite: !edgesOnly });
    const tri = geo.index ? geo.index.count / 3 : geo.attributes.position.count / 3;
    const egeo = tri < EDGE_LIMIT ? new THREE.EdgesGeometry(geo, 30) : null;
    const emat = new THREE.LineBasicMaterial({ color: new THREE.Color(edgeOf(m.color)), transparent: opacity < 1, opacity: Math.min(1, opacity + 0.2) });
    const places = Array.isArray(m.places) ? m.places : [{ at: m.at, rot: m.rot }];
    for (const p of places) {
      const g = new THREE.Group();
      const mesh = new THREE.Mesh(geo, mat); g.add(mesh); it.meshes.push(mesh);
      if (egeo) { const e = new THREE.LineSegments(egeo, emat); e.visible = showEdges; g.add(e); it.edges.push(e); }
      if (p && p.at) g.position.set(p.at[0] * units, p.at[1] * units, (p.at[2] || 0) * units);
      if (p && p.rot) g.rotation.set(THREE.MathUtils.degToRad(p.rot[0] || 0), THREE.MathUtils.degToRad(p.rot[1] || 0), THREE.MathUtils.degToRad(p.rot[2] || 0));
      it.group.add(g);
    }
    for (const mk of m.marks || []) addMark(it, mk);
    it.group.visible = it.visible;
    world.add(it.group); items.push(it);
    return it;
  }
  function addMark(it, mk) {
    const mat = new THREE.LineBasicMaterial({ color: new THREE.Color(T.accent), depthTest: false, transparent: true, opacity: 0.95 });
    const pts = [];
    if (mk.axis) { const d = new THREE.Vector3(...(mk.dir || [0, 0, 1])).normalize().multiplyScalar((mk.len || 20) / 2); const c = new THREE.Vector3(...mk.axis); pts.push(c.clone().sub(d), c.clone().add(d)); }
    else if (mk.line) pts.push(new THREE.Vector3(...mk.line[0]), new THREE.Vector3(...mk.line[1]));
    else if (mk.box) { const [a, b] = mk.box; const c = [[a[0], a[1], a[2]], [b[0], a[1], a[2]], [b[0], b[1], a[2]], [a[0], b[1], a[2]], [a[0], a[1], b[2]], [b[0], a[1], b[2]], [b[0], b[1], b[2]], [a[0], b[1], b[2]]].map(p => new THREE.Vector3(...p));
      for (const [i, j] of [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]]) pts.push(c[i], c[j]); }
    else if (mk.pt) { const c = new THREE.Vector3(...mk.pt), s = mk.size || 1.5; for (const ax of [[s, 0, 0], [0, s, 0], [0, 0, s]]) { const d = new THREE.Vector3(...ax); pts.push(c.clone().sub(d), c.clone().add(d)); } }
    if (!pts.length) return;
    const line = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), mat); line.renderOrder = 10;
    it.group.add(line);
    const anchor = mk.pt ? new THREE.Vector3(...mk.pt) : mk.axis ? new THREE.Vector3(...mk.axis) : pts[pts.length - 1].clone();
    let lab = null;
    if (mk.label) { lab = document.createElement('span'); lab.textContent = mk.label; labels.append(lab); }
    it.marks.push({ line, anchor, lab });
  }
  function placeLabels() {
    const w = stage.clientWidth, h = stage.clientHeight; const v = new THREE.Vector3();
    for (const it of items) for (const mk of it.marks) {
      if (!mk.lab) continue;
      if (!it.visible) { mk.lab.style.display = 'none'; continue; }
      v.copy(mk.anchor).applyMatrix4(it.group.matrixWorld).project(cam);
      const vis = v.z < 1 && v.z > -1;
      mk.lab.style.display = vis ? '' : 'none';
      if (vis) { mk.lab.style.left = ((v.x + 1) / 2 * w) + 'px'; mk.lab.style.top = ((1 - v.y) / 2 * h) + 'px'; }
    }
  }
  function bounds() {
    world.updateMatrixWorld(true);               // placed and rotated copies count with their real pose
    bbox = new THREE.Box3();
    for (const it of items) if (it.visible) for (const m of it.meshes) bbox.expandByObject(m);
    if (bbox.isEmpty()) for (const it of items) for (const m of it.meshes) bbox.expandByObject(m);
    if (grid) { world.remove(grid); grid.geometry.dispose(); grid = null; }
    if (opts.grid !== false && !bbox.isEmpty()) {
      const size = bbox.getSize(new THREE.Vector3()); const span = Math.max(size.x, size.y) * 1.8 || 10;
      const step = Math.pow(10, Math.floor(Math.log10(span / 8)));
      const n = Math.max(2, Math.round(span / step));
      grid = new THREE.GridHelper(n * step, n, new THREE.Color(T.ruleStrong), new THREE.Color(T.rule));
      grid.rotation.x = Math.PI / 2;
      const c = bbox.getCenter(new THREE.Vector3()); grid.position.set(c.x, c.y, bbox.min.z);
      world.add(grid);
    }
    caption();
  }
  const fmt = n => Math.abs(n - Math.round(n)) < 0.005 ? String(Math.round(n)) : n.toFixed(1);
  function caption(extra) {
    if (extra !== undefined) { cap.textContent = extra; return; }
    if (!bbox || bbox.isEmpty()) { cap.textContent = ''; return; }
    const s = bbox.getSize(new THREE.Vector3());
    const small = Math.max(s.x, s.y, s.z) < 1 ? ' · units?' : '';
    cap.textContent = `${fmt(s.x)} × ${fmt(s.y)} × ${fmt(s.z)} mm · ${lang === 'pt' ? PT[viewName] || viewName : viewName}${cam === ortho ? ' · ortho' : ''}${small}`;
  }
  function rowState() {
    row.querySelectorAll('button').forEach(b => {
      const n = +b.dataset.n;
      b.classList.toggle('on', (n === 8 && cam === ortho) || (n === 9 && edgesOnly) || (VIEWS[n] && VIEWS[n][0] === viewName));
    });
  }
  function layers() {
    layersEl.innerHTML = '';
    const want = opts.layers === true || (opts.layers !== false && items.length > 1);
    layersEl.hidden = !want; if (!want) return;
    for (const it of items) {
      const b = document.createElement('button'); b.className = it.visible ? '' : 'off';
      b.innerHTML = `<i style="background:${it.color === T.surface ? T.fg : it.color}"></i>${it.name}`;
      if (sel && sel.name === it.name) b.classList.add('sel');   // layers() rebuilds the buttons: keep the selected name lit
      b.onclick = () => tapLayer(it.name);
      layersEl.append(b);
    }
  }
  // a layer's taps (Edson 2026-10-26 23:28): 1 hides it · 2 shows it alone · 3 brings back what showed before the first tap. A layer hidden
  // before the cycle stays hidden. A tap on a hidden layer outside a cycle just shows it; a tap on another layer starts a new cycle
  let cycle = null;
  function tapLayer(name) {
    const it = items.find(i => i.name === name); if (!it) return;
    // a tap on a name ends any selection first (Edson 2026-11-09 12:21: with a piece selected, its name no longer hid it: the piece
    // went, but the glow and the ghosts stayed, and an isolate left the others hidden). The view goes back to what showed before the
    // selection (camera untouched), then the layer's own cycle runs from there
    if (sel) {
      const s = sel; sel = null; paintSel();
      if (s.step === 2) for (const i of items) { const v = s.saved.has(i.name) ? s.saved.get(i.name) : i.visible; if (i.visible !== v) show(i.name, v); }
      emitSel();
    }
    if (!cycle || cycle.name !== name) {
      if (!it.visible) { cycle = null; show(name, true); return; }
      cycle = { name, step: 1, saved: new Map(items.map(i => [i.name, i.visible])) };
      show(name, false); return;
    }
    if (cycle.step === 1) { cycle.step = 2; for (const i of items) if (i.visible !== (i.name === name)) show(i.name, i.name === name); return; }
    const saved = cycle.saved; cycle = null;
    for (const i of items) { const v = saved.has(i.name) ? saved.get(i.name) : i.visible; if (i.visible !== v) show(i.name, v); }
  }
  function show(name, on) {
    const it = items.find(i => i.name === name); if (!it) return;
    it.visible = on; it.group.visible = on;
    it.meshes.forEach(m => m.visible = on); it.edges.forEach(e => e.visible = on && showEdges);
    layers(); bounds(); wake();
  }
  /* select · isolate · deselect (cravado-fast, Edson 2026-11-04: a tap on a piece in the 3D works like its name in the drawer).
     The same shape as tapLayer's cycle (a step, the visibility saved at the start, a new cycle when another piece is tapped), but its
     own steps: 1 selects (the piece lit, the rest ghosted) · 2 isolates (only the piece, framed) · 3 deselects and puts back what
     showed and the camera as it was before the first tap. tapLayer (the layer list: 1 hides first) is left as Edson approved it. */
  let api = null;
  let sel = null;                                    // {name, step: 1|2, saved: Map(name → visible), view: {camera state}}
  // the others stay readable solids, only dimmed (Edson 2026-11-05: at 0.12 with no depth write they "only show outlines": every far edge,
  // the grid and the pieces behind showed through, and the dark solids vanished on black). Now 0.35 over a depth prepass: each ghost has a
  // twin that writes only depth (drawn first, same geometry and offset), so of the ghosts only the nearest surface is drawn, once, dimmed;
  // what is behind them (the grid, far edges) stays hidden whatever order three sorts them in. The selected piece is opaque and drawn first: a
  // ghost in front of it dims it, never hides it
  const GHOST = 0.35, GHOST_EDGE = 0.5;
  const depthOnly = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 3 });   // a hair behind the ghost (units 1), so on any GPU its own fragment wins
  function twin(m, on) {                             // the ghost's depth-only twin, added while ghosted, removed after
    let t = m.userData.depthTwin;
    if (!on) { if (t) { t.removeFromParent(); m.userData.depthTwin = null; } return; }
    if (!t) { t = m.userData.depthTwin = new THREE.Mesh(m.geometry, depthOnly); t.renderOrder = -1; t.raycast = () => {}; }
    t.geometry = m.geometry;                         // reload() swaps geometry in place; the twin follows
    if (t.parent !== m.parent) m.parent.add(t);
    t.position.copy(m.position); t.quaternion.copy(m.quaternion); t.scale.copy(m.scale); t.visible = m.visible;
  }
  function camState() { return { ortho: cam === ortho, pos: cam.position.clone(), quat: cam.quaternion.clone(), target: controls.target.clone(), zoom: ortho.zoom, viewName, fitBox }; }
  function camRestore(v) {
    if (!v) return;
    setOrtho(v.ortho);
    cam.position.copy(v.pos); cam.quaternion.copy(v.quat); controls.target.copy(v.target);
    if (cam === ortho) { ortho.zoom = v.zoom; ortho.updateProjectionMatrix(); }
    const other = cam === persp ? ortho : persp; other.position.copy(cam.position); other.quaternion.copy(cam.quaternion);
    viewName = v.viewName; fitBox = v.fitBox; frustum();
    controls.enableDamping = false; controls.update(); controls.enableDamping = true;
    rowState(); caption(); wake();
  }
  function paintSel() {                              // the look of the selection; nothing selected = every material as it was
    for (const it of items) {
      const mat = it.meshes[0] && it.meshes[0].material, emat = it.edges[0] && it.edges[0].material;
      if (mat && !mat.userData.base) mat.userData.base = { transparent: mat.transparent, opacity: mat.opacity, depthWrite: mat.depthWrite, emissive: mat.emissive.getHex() };
      if (emat && !emat.userData.base) emat.userData.base = { transparent: emat.transparent, opacity: emat.opacity, color: emat.color.getHex() };
      const on = sel && sel.name === it.name, ghost = sel && !on;
      if (mat) { const b = mat.userData.base;
        mat.transparent = ghost ? true : b.transparent; mat.opacity = ghost ? Math.min(b.opacity, GHOST) : b.opacity; mat.depthWrite = ghost ? false : b.depthWrite;
        mat.emissive.setHex(on ? new THREE.Color(T.accent).multiplyScalar(0.35).getHex() : b.emissive); mat.needsUpdate = true; }
      it.meshes.forEach(m => twin(m, !!ghost));
      // the selected piece draws before the twins (renderOrder -2 < -1), so a ghost's depth never hides it: the ghost in front only dims it
      it.meshes.forEach(m => { m.renderOrder = on ? -2 : 0; }); it.edges.forEach(e => { e.renderOrder = on ? -2 : 0; });
      if (emat) { const b = emat.userData.base;
        emat.transparent = ghost ? true : b.transparent; emat.opacity = ghost ? Math.min(b.opacity, GHOST_EDGE) : b.opacity;
        emat.color.setHex(on ? new THREE.Color(T.accent).getHex() : b.color); emat.needsUpdate = true; }
    }
    layersEl.querySelectorAll('button').forEach((b, i) => b.classList.toggle('sel', !!(sel && items[i] && items[i].name === sel.name)));
    wake();
  }
  function emitSel() { el.dispatchEvent(new CustomEvent('cravado:select', { detail: { name: sel ? sel.name : null, step: sel ? sel.step : 0 } })); }
  function putBack(s) {                              // what showed before the cycle, and the camera
    if (!s) return;
    for (const i of items) { const v = s.saved.has(i.name) ? s.saved.get(i.name) : i.visible; if (i.visible !== v) show(i.name, v); }
    camRestore(s.view);
  }
  /** mode 'select' | 'isolate' | null (deselect, back to the view before the first tap). quiet: no cravado:select event */
  function select(name, mode, quiet) {
    const it = name ? items.find(i => i.name === name) : null;
    if (!mode || !it) { const s = sel; sel = null; paintSel(); if (s && s.step === 2) putBack(s); else if (s) camRestore(s.view); if (!quiet) emitSel(); return null; }
    if (sel && sel.name !== name) { const s = sel; sel = null; if (s.step === 2) putBack(s); }   // another piece: a new cycle
    if (!sel) sel = { name, step: 1, saved: new Map(items.map(i => [i.name, i.visible])), view: camState() };
    if (!it.visible) show(name, true);
    if (mode === 'isolate') {
      sel.step = 2;
      for (const i of items) if (i.visible !== (i.name === name)) show(i.name, i.name === name);
      api.fitTo(name);
    } else if (sel.step === 2) {                     // back from isolate to select: the others show again
      sel.step = 1;
      for (const i of items) { const v = sel.saved.has(i.name) ? sel.saved.get(i.name) : i.visible; if (i.name !== name && i.visible !== v) show(i.name, v); }
    }
    paintSel(); if (!quiet) emitSel();
    return { name, step: sel.step };
  }
  /** one tap on a piece: 1 select · 2 isolate · 3 deselect */
  function tapSelect(name) {
    if (!sel || sel.name !== name) return select(name, 'select');
    if (sel.step === 1) return select(name, 'isolate');
    return select(null, null);
  }
  // the pick: a tap on the model (pointer up, little movement, one finger, quick); a drag is the orbit and selects nothing,
  // a tap on empty space does nothing. 12 CSS px suits a finger on the iPad
  const TAP_PX = 12, TAP_MS = 600, ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  let down = null, fingers = 0;
  const cvs = renderer.domElement;
  cvs.addEventListener('pointerdown', e => { fingers++; down = fingers === 1 ? { x: e.clientX, y: e.clientY, t: performance.now(), id: e.pointerId, multi: false } : (down && { ...down, multi: true }); });
  const lift = e => {
    fingers = Math.max(0, fingers - 1);
    const d = down; if (!d || d.id !== e.pointerId) { if (!fingers) down = null; return; }
    down = null;
    if (e.type !== 'pointerup' || d.multi || Math.hypot(e.clientX - d.x, e.clientY - d.y) > TAP_PX || performance.now() - d.t > TAP_MS) return;
    const r = cvs.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, cam);
    const meshes = []; for (const it of items) if (it.visible) for (const m of it.meshes) meshes.push(m);   // hidden pieces are never picked
    const hit = ray.intersectObjects(meshes, false)[0]; if (!hit) return;
    const it = items.find(i => i.meshes.includes(hit.object)); if (it) tapSelect(it.name);
  };
  cvs.addEventListener('pointerup', lift); cvs.addEventListener('pointercancel', lift);

  async function fetchModel(m) {
    if (m.stl) return m.stl;
    const url = modelUrl(m); if (!url) throw new Error('no url');
    const r = await fetch(url, { cache: 'no-store' });
    if (!r.ok) throw new Error(`${r.status} ${url}`);
    return r.arrayBuffer();
  }
  async function resolveAssembly(path) {
    const r = await fetch(`${BASE}/api/assembly?path=${encodeURIComponent(path)}`, { cache: 'no-store' });
    if (!r.ok) throw new Error(`assembly ${r.status}`);
    const a = await r.json();
    // afile: the item's file relative to the assembly folder, kept so reload(files) can find the item a changed file belongs to (cravado-fast)
    return (a.items || []).filter(i => i.url || i.part).map(i => ({ src: i.url, afile: i.file, name: i.name, color: i.color, opacity: i.opacity, places: i.places, at: i.at, rot: i.rot, marks: i.marks, visible: i.visible }));
  }
  let gen = 0, lastModels = [];
  async function load(models, { keep = false, fitAfter = true } = {}) {
    const g = ++gen;
    if (!keep) { clear(); lastModels = [...(models || [])]; } else lastModels.push(...(models || []));
    let list = [];
    for (const m of models || []) list.push(...(m.assembly ? await resolveAssembly(m.assembly) : [m]));
    caption(lang === 'pt' ? 'carregando…' : 'loading…');
    const results = await Promise.allSettled(list.map(m => fetchModel(m).then(buf => [m, buf])));
    if (g !== gen) return;
    const failed = [];
    for (const r of results) {
      if (r.status === 'fulfilled') { const [m, buf] = r.value; try { build(m, parse(buf)); } catch (e) { failed.push(m.name || m.part || m.file || m.src); } }
      else failed.push(String(r.reason).replace(/^Error: /, ''));
    }
    layers(); bounds();
    if (sel) { if (!items.some(i => i.name === sel.name)) { sel = null; emitSel(); } else paintSel(); }   // a full load rebuilt the materials
    if (fitAfter) { const first = !keep; if (first) { viewName = VIEWS[opts.view || 7] ? VIEWS[opts.view || 7][0] : 'iso'; look(VIEWS[opts.view || 7] ? VIEWS[opts.view || 7][1] : VIEWS[7][1]); } fit(); }
    if (failed.length) caption((bbox && !bbox.isEmpty() ? cap.textContent + ' · ' : '') + (lang === 'pt' ? 'falhou: ' : 'failed: ') + failed.join(', '));
    rowState(); wake();
    el.dispatchEvent(new CustomEvent('cravado:ready', { detail: { bbox: bbox && !bbox.isEmpty() ? { min: bbox.min.toArray(), max: bbox.max.toArray() } : null, failed } }));
    return { failed };
  }
  /* reload(files) · cravado-fast (2026-11-04): swap only the changed models in place, keeping the camera, the layers' visibility, the
     layer cycle and the edge mode. files: paths relative to the assembly folder (what /api/changes and /api/params answer), or
     file/src paths of plain models; empty or missing = every model. A changed assembly.json, or an item list that is no longer the
     same, falls back to a full load without refitting, and the visibility of every layer that is still there is carried over. */
  let reloading = Promise.resolve();
  function reload(files) { reloading = reloading.then(() => reloadNow(files)).catch(() => {}); return reloading; }
  async function reloadNow(files) {
    const want = files && files.length ? files.map(f => String(f).replace(/^\.?\//, '')) : null;
    let list = [];
    for (const m of lastModels) list.push(...(m.assembly ? await resolveAssembly(m.assembly) : [m]));
    const names = list.map(m => m.name || m.part || (m.file || m.src || 'model').split('/').pop().replace(/\.[^.]+$/, ''));
    const same = names.length === items.length && names.every((n, i) => items[i] && items[i].name === n);
    if (!same || (want && want.some(f => /(^|\/)assembly\.json$/.test(f)))) {
      const vis = new Map(items.map(i => [i.name, i.visible]));
      await load(lastModels, { fitAfter: false });
      for (const it of items) if (vis.has(it.name) && vis.get(it.name) !== it.visible) show(it.name, vis.get(it.name));
      return { reloaded: items.map(i => i.name), full: true };
    }
    const hit = (m) => !want || want.some(f => (m.afile && (m.afile === f || m.afile.endsWith('/' + f) || f.endsWith('/' + m.afile))) || (m.file && (m.file === f || m.file.endsWith('/' + f))) || (m.src && decodeURIComponent(m.src.split('?')[0]).endsWith('/' + f)));
    const todo = list.map((m, i) => [m, items[i]]).filter(([m]) => hit(m) && !m.stl);
    const res = await Promise.allSettled(todo.map(([m, it]) => fetchModel(m).then(buf => [m, it, parse(buf)])));
    const done = [], failed = [];
    for (const r of res) {
      if (r.status !== 'fulfilled') { failed.push(String(r.reason).replace(/^Error: /, '')); continue; }
      const [m, it, geo] = r.value;
      const oldGeo = it.meshes[0] && it.meshes[0].geometry, oldE = it.edges[0] && it.edges[0].geometry;
      const tri = geo.index ? geo.index.count / 3 : geo.attributes.position.count / 3;
      const egeo = it.edges.length && tri < EDGE_LIMIT ? new THREE.EdgesGeometry(geo, 30) : null;
      it.meshes.forEach(x => { x.geometry = geo; });
      it.edges.forEach(e => { if (egeo) e.geometry = egeo; e.visible = !!egeo && showEdges && it.visible; });
      if (oldGeo && oldGeo !== geo) oldGeo.dispose(); if (oldE && egeo) oldE.dispose();
      it.m = m; done.push(it.name);
      it.meshes.forEach(x => { if (x.userData.depthTwin) x.userData.depthTwin.geometry = geo; });
    }
    bounds(); wake();
    el.dispatchEvent(new CustomEvent('cravado:ready', { detail: { bbox: bbox && !bbox.isEmpty() ? { min: bbox.min.toArray(), max: bbox.max.toArray() } : null, failed, reloaded: done } }));
    return { reloaded: done, failed };
  }
  function clear() {
    for (const it of items) {
      world.remove(it.group);
      it.meshes.forEach(m => { m.geometry.dispose(); m.material.dispose(); });
      it.edges.forEach(e => { e.geometry.dispose(); e.material.dispose(); });
      it.marks.forEach(mk => { mk.line.geometry.dispose(); mk.line.material.dispose(); if (mk.lab) mk.lab.remove(); });
    }
    items.length = 0; bbox = null;
  }

  // ---- keys
  function key(k) {
    if (VIEWS[k]) { viewName = VIEWS[k][0]; look(VIEWS[k][1]); rowState(); return true; }
    if (k === '8' || k === 'o') { setOrtho(cam !== ortho); return true; }
    if (k === '9') { setEdges(true, !edgesOnly); return true; }
    if (k === 'e') { setEdges(!showEdges, false); return true; }
    if (k === '0' || k === 'f') { fit(); return true; }
    return false;
  }
  function onKey(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const t = e.target; if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
    const d = (e.code.match(/^(?:Digit|Numpad)(\d)$/) || [])[1];
    const k = d !== undefined ? d : (e.key || '').toLowerCase();
    if (key(k)) e.preventDefault();
  }
  el.addEventListener('keydown', onKey);
  const onEnter = () => el.focus({ preventScroll: true });
  el.addEventListener('pointerenter', onEnter);
  el.addEventListener('pointerdown', onEnter);

  resize();
  const ready = load(opts.models || []);

  api = {
    view: n => key(String(n)), fit, ortho: on => setOrtho(on === undefined ? cam !== ortho : !!on),
    edges: (on, only) => setEdges(on === undefined ? !showEdges : !!on, only), show, key,
    load: (models, o) => load(models, o), add: models => load(models, { keep: true, fitAfter: true }),
    /** swap only the changed models in place (paths relative to the assembly folder); camera, layers and edges stay (cravado-fast) */
    reload: files => reload(files),
    /** select · isolate · deselect (cravado-fast): select(name, 'select'|'isolate'|null), tapSelect(name) = one tap, selected() */
    select: (name, mode, quiet) => select(name, mode, quiet), tapSelect: name => tapSelect(name),
    selected: () => sel ? { name: sel.name, step: sel.step } : null,
    items: () => items.map(i => ({ name: i.name, visible: i.visible, color: i.color })),
    bbox: () => bbox && !bbox.isEmpty() ? { min: bbox.min.toArray(), max: bbox.max.toArray() } : null,
    /** frame a box instead of the parts (null = the parts again); the caption keeps measuring the parts */
    fitbox(b) { fitBox = toBox(b); fit(); },
    /** frame one item (by name) with the rest still drawn; fitTo(null) frames everything again */
    fitTo(name) {
      const it = name ? items.find((i) => i.name === name) : null;
      if (!it) { fitBox = toBox(opts.fitbox); fit(); return; }
      const b = new THREE.Box3(); for (const m of it.meshes) b.expandByObject(m);
      fitBox = b.isEmpty() ? null : b; fit();
    },
    ready, el, three: THREE, scene, camera: () => cam,
    /** the current view as a PNG data URL (cravado 0.2: freeze the view and draw on top of it) */
    /** the current view as a PNG data URL. With {width, height} (CSS px) it is rendered at that size, the same camera at the
     *  same scale on screen: what is zoomed in the viewer appears as large, with more around it (cravado 0.2's freeze fills
     *  the drawing board, 2026-10-22 07:59: it used to be the small quarter, cropped and shrunk) */
    snapshot(size) {
      placeLabels();
      if (!size) { renderer.render(scene, cam); return renderer.domElement.toDataURL('image/png'); }
      const w0 = stage.clientWidth || 1, h0 = stage.clientHeight || 1, k = size.height / h0;
      const keep = { fov: persp.fov, aspect: persp.aspect, l: ortho.left, r: ortho.right, t: ortho.top, b: ortho.bottom };
      renderer.setSize(size.width, size.height, false);
      persp.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(keep.fov / 2)) * k));
      persp.aspect = size.width / size.height; persp.updateProjectionMatrix();
      const halfH = keep.t * k; ortho.top = halfH; ortho.bottom = -halfH; ortho.left = -halfH * size.width / size.height; ortho.right = -ortho.left; ortho.updateProjectionMatrix();
      renderer.render(scene, cam);
      const url = renderer.domElement.toDataURL('image/png');
      renderer.setSize(w0, h0, false);
      persp.fov = keep.fov; persp.aspect = keep.aspect; persp.updateProjectionMatrix();
      ortho.left = keep.l; ortho.right = keep.r; ortho.top = keep.t; ortho.bottom = keep.b; ortho.updateProjectionMatrix();
      renderer.render(scene, cam); wake();
      return url;
    },
    dispose() {
      cancelAnimationFrame(raf); raf = 0; ro.disconnect(); controls.dispose(); clear();
      el.removeEventListener('keydown', onKey); el.removeEventListener('pointerenter', onEnter); el.removeEventListener('pointerdown', onEnter);
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove(); row.remove(); layersEl.remove(); stage.remove(); el.classList.remove('cv');
    },
  };
  return api;
}

/* postMessage bridge for the iframe case (view.html calls this): the host sends {cravado:'view', n} | {cravado:'fit'} |
   {cravado:'ortho', on} | {cravado:'fitbox', box} | {cravado:'edges', on, only} | {cravado:'show', name, on} | {cravado:'load', models} | {cravado:'add', models} | {cravado:'reload', files};
   the viewer answers {cravado:'ready', bbox, failed} after every load. */
export function bridge(viewer) {
  addEventListener('message', e => {
    const m = e.data; if (!m || m.cravado === undefined) return;
    if (e.source === window) return;   // opened alone (no host), parent === window: its own select/ready echoes must not drive it (2026-11-09: a tap on a name was undone by the echo)
    const reply = r => { try { (e.source || parent).postMessage({ cravado: 'ready', ...r }, '*'); } catch (err) {} };
    if (m.cravado === 'view') viewer.view(m.n);
    else if (m.cravado === 'fit') viewer.fit();
    else if (m.cravado === 'ortho') viewer.ortho(m.on);
    else if (m.cravado === 'edges') viewer.edges(m.on, m.only);
    else if (m.cravado === 'show') viewer.show(m.name, m.on !== false);
    else if (m.cravado === 'fitbox') viewer.fitbox(m.box || null);
    else if (m.cravado === 'load') viewer.load(m.models || []).then(r => reply({ bbox: viewer.bbox(), failed: r && r.failed }));
    else if (m.cravado === 'reload') viewer.reload(m.files || null).then(r => reply({ bbox: viewer.bbox(), reloaded: r && r.reloaded, failed: r && r.failed }));
    else if (m.cravado === 'select') viewer.select(m.name || null, m.mode === undefined ? 'select' : m.mode, m.quiet);
    else if (m.cravado === 'add') viewer.add(m.models || []).then(r => reply({ bbox: viewer.bbox(), failed: r && r.failed }));
  });
  const host = parent !== window;                     // no host when view.html is opened by itself
  viewer.el.addEventListener('cravado:select', e => { if (host) try { parent.postMessage({ cravado: 'select', ...e.detail }, '*'); } catch (err) {} });
  viewer.el.addEventListener('cravado:ready', e => { if (host) try { parent.postMessage({ cravado: 'ready', ...e.detail }, '*'); } catch (err) {} });
}
