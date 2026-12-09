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
   6 bottom · 7 iso · 8 ortho/persp · 9 edges only · 0 fit. Also f fit · o ortho · e edges. The same ten keys as a 44px tap row
   under the model, on every device (Edson: "beautiful, and useful").
   Z stays up, as in CAD: models and marks are in millimetres, nothing is rotated but the grid. */
import * as THREE from './vendor/three.module.min.js';
import { OrbitControls } from './vendor/OrbitControls.js';
import { STLLoader } from './vendor/STLLoader.js';
import { toCreasedNormals } from './vendor/BufferGeometryUtils.js';

const BASE = new URL('.', import.meta.url).href.replace(/\/$/, '');   // the cravado server this module came from
const FALLBACK = { bg: '#000000', fg: '#e8e4dc', quiet: '#8a867e', faint: '#4a4742', rule: '#1a1a1a', ruleStrong: '#2a2a2a', accent: '#d9c8a0', surface: '#2b2927' };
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
  .cv .cv-row button{flex:1;min-width:0;height:var(--cv-hit);border:0;border-radius:0;background:transparent;padding:0;margin:0;cursor:pointer;font:11px/1.2 var(--cv-mono);letter-spacing:.06em;text-transform:none;color:var(--cv-quiet);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;-webkit-tap-highlight-color:transparent}
  .cv .cv-row button b{font-weight:400;color:var(--cv-fg)}
  .cv .cv-row button.on{color:var(--cv-fg)}
  .cv .cv-row button.on b{color:var(--cv-accent)}
  .cv .cv-cap{position:absolute;left:10px;bottom:8px;font:11px/1.4 var(--cv-mono);letter-spacing:.06em;color:var(--cv-faint);pointer-events:none;white-space:nowrap}
  .cv .cv-layers{display:flex;flex-wrap:wrap;gap:0 14px;flex:none;border-top:1px solid var(--cv-rule);padding:0 6px}
  .cv .cv-layers button{height:var(--cv-hit);border:0;border-radius:0;background:transparent;padding:0;cursor:pointer;font:13px/1 var(--cv-mono);letter-spacing:.02em;text-transform:none;color:var(--cv-fg);display:flex;align-items:center;gap:8px;-webkit-tap-highlight-color:transparent}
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
    const it = { name: m.name || m.part || (m.file || m.src || 'model').split('/').pop().replace(/\.[^.]+$/, ''), group: new THREE.Group(), meshes: [], edges: [], marks: [], visible: m.visible !== false, color: colorOf(m.color) };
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
      b.onclick = () => show(it.name, !it.visible);
      layersEl.append(b);
    }
  }
  function show(name, on) {
    const it = items.find(i => i.name === name); if (!it) return;
    it.visible = on; it.group.visible = on;
    it.meshes.forEach(m => m.visible = on); it.edges.forEach(e => e.visible = on && showEdges);
    layers(); bounds(); wake();
  }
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
    return (a.items || []).filter(i => i.url || i.part).map(i => ({ src: i.url, name: i.name, color: i.color, opacity: i.opacity, places: i.places, at: i.at, rot: i.rot, marks: i.marks, visible: i.visible }));
  }
  let gen = 0;
  async function load(models, { keep = false, fitAfter = true } = {}) {
    const g = ++gen;
    if (!keep) clear();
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
    if (fitAfter) { const first = !keep; if (first) { viewName = VIEWS[opts.view || 7] ? VIEWS[opts.view || 7][0] : 'iso'; look(VIEWS[opts.view || 7] ? VIEWS[opts.view || 7][1] : VIEWS[7][1]); } fit(); }
    if (failed.length) caption((bbox && !bbox.isEmpty() ? cap.textContent + ' · ' : '') + (lang === 'pt' ? 'falhou: ' : 'failed: ') + failed.join(', '));
    rowState(); wake();
    el.dispatchEvent(new CustomEvent('cravado:ready', { detail: { bbox: bbox && !bbox.isEmpty() ? { min: bbox.min.toArray(), max: bbox.max.toArray() } : null, failed } }));
    return { failed };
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

  const api = {
    view: n => key(String(n)), fit, ortho: on => setOrtho(on === undefined ? cam !== ortho : !!on),
    edges: (on, only) => setEdges(on === undefined ? !showEdges : !!on, only), show, key,
    load: (models, o) => load(models, o), add: models => load(models, { keep: true, fitAfter: true }),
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
   {cravado:'ortho', on} | {cravado:'fitbox', box} | {cravado:'edges', on, only} | {cravado:'show', name, on} | {cravado:'load', models} | {cravado:'add', models};
   the viewer answers {cravado:'ready', bbox, failed} after every load. */
export function bridge(viewer) {
  addEventListener('message', e => {
    const m = e.data; if (!m || m.cravado === undefined) return;
    const reply = r => { try { (e.source || parent).postMessage({ cravado: 'ready', ...r }, '*'); } catch (err) {} };
    if (m.cravado === 'view') viewer.view(m.n);
    else if (m.cravado === 'fit') viewer.fit();
    else if (m.cravado === 'ortho') viewer.ortho(m.on);
    else if (m.cravado === 'edges') viewer.edges(m.on, m.only);
    else if (m.cravado === 'show') viewer.show(m.name, m.on !== false);
    else if (m.cravado === 'fitbox') viewer.fitbox(m.box || null);
    else if (m.cravado === 'load') viewer.load(m.models || []).then(r => reply({ bbox: viewer.bbox(), failed: r && r.failed }));
    else if (m.cravado === 'add') viewer.add(m.models || []).then(r => reply({ bbox: viewer.bbox(), failed: r && r.failed }));
  });
  viewer.el.addEventListener('cravado:ready', e => { try { parent.postMessage({ cravado: 'ready', ...e.detail }, '*'); } catch (err) {} });
}
