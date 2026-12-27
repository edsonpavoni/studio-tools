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
   6 bottom · 7 iso · 8 ortho/persp · 9 edges only · 0 fit. Also f fit · o ortho · e edges · h a person beside the model. The same keys as a 36px
   tap row under the model, on every device (Edson: "beautiful, and useful").
   Z stays up, as in CAD: models and marks are in millimetres, nothing is rotated but the grid. */
import * as THREE from './vendor/three.module.min.js';
import { OrbitControls } from './vendor/OrbitControls.js';
import { STLLoader } from './vendor/STLLoader.js';
import { toCreasedNormals } from './vendor/BufferGeometryUtils.js';
import { creaseAndEdges } from './fastgeo.js';

const BASE = new URL('.', import.meta.url).href.replace(/\/$/, '');   // the cravado server this module came from
const FALLBACK = { bg: '#000000', fg: '#e8e4dc', quiet: '#8a867e', faint: '#4a4742', rule: '#1a1a1a', ruleStrong: '#2a2a2a', accent: '#8a6420', surface: '#070707' };
const VIEWS = {
  1: ['front', [0, -1, 0]], 2: ['back', [0, 1, 0]], 3: ['left', [-1, 0, 0]], 4: ['right', [1, 0, 0]],
  5: ['top', [0, -1e-4, 1]], 6: ['bottom', [0, 1e-4, -1]], 7: ['iso', [1, -1, 0.8]],
};
const ROW = [[1, 'front'], [2, 'back'], [3, 'left'], [4, 'right'], [5, 'top'], [6, 'bottom'], [7, 'iso'], [8, 'ortho'], [9, 'edges'], [0, 'fit']];
const PT = { front: 'frente', back: 'trás', left: 'esq', right: 'dir', top: 'cima', bottom: 'baixo', iso: 'iso', ortho: 'orto', edges: 'arestas', fit: 'ajustar' };
/* the drawing (2.5, Edson 2026-12-24: "looks good on the ipad. we can implement for sure"; the study: system/optimize/cravado-2.5/look).
   The light comes from the eye, so what faces you is bright; a line is a darker tone of its own piece; a near-black piece is raised to a
   dark grey, so the light has something to shade, and its lines stay light. The two go together: the light alone made pale lines dissolve
   into bright wood. mount(el, { look: 'today' }) keeps the drawing from before. The directions are in the eye's space: x right, y up, z to the eye */
const EYE = { key: [-0.55, 0.75, 0.37], keyI: 2.3, front: 0.8, even: 0.9 };
const DARK = 0.035;          // linear luminance under which a fill counts as near-black (bone is 0.002)
const lum = c => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
// Edson's scale figures are black silhouettes (PROTOCOL §30): they are never raised and keep their pale outline
const isScale = m => /^escala humana/i.test(m.name || '') || /(^|\/)escala-[^/]*\.stl/i.test(m.afile || m.file || decodeURIComponent((m.src || '').split('?')[0]));
/* the person of the row (Edson 2026-12-24: "a button on the menu bar that has the views, so I can always add or take out a human scale from
   a model"). His own figures (escala/figures.json), in the order a tap on the figure goes through: man, woman, kid, seated, wheelchair, cyclist */
const PEOPLE = [50, 44, 25, 61, 40, 7];
const PERSON = '<svg viewBox="0 0 10 24" aria-hidden="true"><path d="M5 15.9L5.1 17L5.3 18.9L5.4 22.9L5.7 23.4L6.2 23.5L6.5 23.3L6.5 21.5L6.5 17.3L6.4 15.2L6 12.5L5.9 11.5L5.9 10.5L6 9.4L6.3 8.4L7.4 9.8L7.8 10.1L8.2 10.2L8.5 10L8.8 9.8L8.8 9.3L8.1 8.5L7.6 7.8L7.3 6.9L6.9 4.9L6.7 4.5L6.5 4L6.2 3.6L5.8 3.2L5.3 2.9L5.1 2.6L5 2L5.1 1.3L4.9 0.9L4.6 0.6L3.9 0.5L3.4 0.8L3.3 1.2L3.4 2.1L3.3 2.5L3 3L2.4 3.5L2 3.8L1.5 4.6L1.2 5.4L1.1 5.8L1.1 6.3L1.2 7.1L1.3 7.5L1.7 8.3L2 9L2.2 9.7L2.3 10.4L2.4 11.5L2.4 19.1L2.4 20.7L2.3 21.6L2.2 22.2L2 22.6L2.4 23.2L2.8 23.3L3.3 23.3L3.6 23.1L3.8 22.6L3.9 21.8L4 18.5L4.1 16.7L4.2 15.5L4.4 14.2L4.7 15L5 15.9Z"/></svg>';
let figures = null;          // the sheet, fetched once, on the first tap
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
  .cv .cv-row button svg{height:15px;width:auto;display:block;fill:var(--cv-fg)}
  .cv .cv-row button.on svg{fill:var(--cv-accent)}
  .cv .cv-cap{position:absolute;left:10px;bottom:8px;font:11px/1.4 var(--cv-mono);letter-spacing:.06em;color:var(--cv-faint);pointer-events:none;white-space:nowrap}
  .cv .cv-layers{display:flex;flex-wrap:wrap;gap:0 14px;flex:none;border-top:1px solid var(--cv-rule);padding:4px 8px;max-height:30%;overflow-y:auto}   /* 2026-12-14: a 46-mark jirau wrapped to 12 rows and left the 3D a strip; the names scroll, the model keeps the room */
  /* tighter (Edson 2026-10-26 23:05): the layers and the keys were a third of the pane. Vow 8 bent: 28/36 px rows, still full-width targets */
  .cv .cv-layers button.sel{color:var(--cv-accent,#8a6420)}
  .cv .cv-layers button{height:28px;border:0;border-radius:0;background:transparent;padding:0;cursor:pointer;font:11px/1 var(--cv-mono);letter-spacing:.02em;text-transform:none;color:var(--cv-fg);display:flex;align-items:center;gap:8px;-webkit-tap-highlight-color:transparent}
  .cv .cv-layers button i{width:8px;height:8px;display:inline-block;background:var(--cv-fg);flex:none}
  .cv .cv-layers button.off{color:var(--cv-faint)} .cv .cv-layers button.off i{opacity:.25}
  @media (max-width:520px){.cv .cv-row button span{display:none} .cv .cv-row{flex-wrap:wrap} .cv .cv-row button{flex:1 0 32px}}`;   /* a phone: two rows of keys a finger can hit */
  document.head.append(s);
}

function tokens(el) {
  const cs = getComputedStyle(el);
  const g = (n, f) => (cs.getPropertyValue(n) || '').trim() || f;
  return { bg: g('--bg', FALLBACK.bg), fg: g('--fg', FALLBACK.fg), quiet: g('--quiet', FALLBACK.quiet), faint: g('--faint', FALLBACK.faint),
           rule: g('--rule', FALLBACK.rule), ruleStrong: g('--rule-strong', FALLBACK.ruleStrong), accent: g('--accent', FALLBACK.accent), surface: FALLBACK.surface };
}

function modelUrl(m) {
  if (m.src) return m.ours ? BASE + m.src : m.src;       // ours: an address this server gave, also when the page is another tool's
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
    if (opts.human !== false) {
      const b = document.createElement('button'); b.dataset.n = 'h'; b.setAttribute('aria-label', lang === 'pt' ? 'pessoa, para a escala' : 'a person, for scale');
      b.innerHTML = `${PERSON}<span>${lang === 'pt' ? 'pessoa' : 'human'}</span>`;
      b.onclick = () => { key('h'); el.focus({ preventScroll: true }); };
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
  const NEW = opts.look !== 'today';
  if (NEW) {
    const hemi = scene.children.find(o => o.isHemisphereLight); hemi.groundColor.set(0xffffff); hemi.intensity = EYE.even;   // two equal halves = an even light
    keyL.intensity = EYE.keyI; fill.intensity = EYE.front;
    scene.onBeforeRender = (r, s, c) => {            // every frame, before the draw: two directions turned by the camera
      keyL.position.set(...EYE.key).applyQuaternion(c.quaternion); fill.position.set(0, 0, 1).applyQuaternion(c.quaternion);
      keyL.updateMatrixWorld(); fill.updateMatrixWorld();
    };
  }
  const world = new THREE.Group(); scene.add(world);
  let grid = null;
  const items = [];        // {name, group, meshes[], edges[], marks[], visible, color}
  let showEdges = opts.edges !== false, edgesOnly = false, viewName = 'iso', bbox = null;
  // opts.fitbox [[x0,y0,z0],[x1,y1,z1]] (mm): frame this box instead of the parts (forno: the whole bed at a set zoom); the caption still measures the parts
  const toBox = (b) => Array.isArray(b) && b.length === 2 ? new THREE.Box3(new THREE.Vector3(...b[0]), new THREE.Vector3(...b[1])) : null;
  let fitBox = toBox(opts.fitbox), pieceBox = false;   // pieceBox: the ids of the pieces fitBox is about (fitTo); false = the host's box
  const loader = new STLLoader();

  // ---- render on demand: a loop only while the controls move
  let raf = 0, frames = 0;
  /* the depth range follows the eye, every frame: from what is drawn, never from the last fit. (Until 2026-12-26 fit() set it, and any camera
     put back afterwards kept the range of the last small piece: a black 3D on the third tap.) */
  let reach = null;                                  // the ball around everything drawn: pieces (raised too), grid, person. null = measure again
  function clip() {
    if (!reach) {
      const b = new THREE.Box3(); for (const it of items) if (it.visible) { for (const m of it.meshes) b.union(boxOf(m).world); for (const k of it.marks) b.expandByObject(k.line); }   // a mark may be longer than its part: the print bed
      if (grid) b.union(new THREE.Box3().setFromObject(grid)); if (person) b.union(new THREE.Box3().setFromObject(person.mesh));
      reach = b.isEmpty() ? new THREE.Sphere(new THREE.Vector3(), 1000) : b.getBoundingSphere(new THREE.Sphere()); reach.radius = Math.max(reach.radius, 0.5);
    }
    const c = cam.position.distanceTo(reach.center), R = reach.radius * 1.02;
    const near = cam === ortho ? c * -1 - R : Math.max(c - R, Math.min(dist(), R) / 200, 0.001), far = Math.max(c + R, near + 1);
    if (Math.abs(cam.near - near) > Math.abs(near) * 1e-3 || Math.abs(cam.far - far) > far * 1e-3) { cam.near = near; cam.far = far; cam.updateProjectionMatrix(); }
  }
  function render() { clip(); placeLabels(); renderer.render(scene, cam); }
  function tick() {
    let moved; try { moved = controls.update(); render(); } catch (e) { raf = 0; throw e; }   // one bad frame does not stop the drawing for good
    frames = moved ? 0 : frames + 1;
    raf = frames < 3 ? requestAnimationFrame(tick) : 0;
  }
  function wake() { if (dead) return; frames = 0; if (!raf) { raf = requestAnimationFrame(tick); el.dispatchEvent(new CustomEvent('cravado:wake')); } }   // the wake tells a page that draws over the 3D (the letters) to follow
  controls.addEventListener('change', wake); controls.addEventListener('start', wake);

  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
    const asFitted = whole();                        // he has not touched the view since the last fit: the new shape fits too (iPad turned)
    renderer.setSize(w, h, false);
    persp.aspect = w / h; persp.updateProjectionMatrix();
    frustum(); if (asFitted) fit(); wake();
  }
  const ro = new ResizeObserver(resize); ro.observe(stage);

  // ---- cameras
  function dist() { return cam.position.distanceTo(controls.target); }
  function frustum() {
    const w = stage.clientWidth || 1, h = stage.clientHeight || 1;
    const halfH = dist() * Math.tan(THREE.MathUtils.degToRad(persp.fov / 2));
    ortho.left = -halfH * w / h; ortho.right = halfH * w / h; ortho.top = halfH; ortho.bottom = -halfH; ortho.updateProjectionMatrix();
  }
  let turned = 0;                                    // the model's own front (api.turn)
  let fitted = null;                                 // how the last fit left the eye: a view key tapped before any zoom fits again
  const whole = () => !!(NEW && fitted && Math.abs(dist() - fitted.d) < fitted.d * 1e-3 && controls.target.distanceTo(fitted.c) < fitted.d * 1e-3 && (cam !== ortho || Math.abs(ortho.zoom - 1) < 1e-3));
  function look(dir) {
    const asFitted = whole();
    const d = dist() > 1e-6 ? dist() : 100;      // the first look, before anything is loaded: give the camera a distance
    const v = new THREE.Vector3(...dir).applyAxisAngle(new THREE.Vector3(0, 0, 1), THREE.MathUtils.degToRad(turned)).normalize().multiplyScalar(d);
    cam.position.copy(controls.target).add(v);
    cam.lookAt(controls.target);
    const other = cam === persp ? ortho : persp; other.position.copy(cam.position); other.quaternion.copy(cam.quaternion);
    controls.enableDamping = false; controls.update(); controls.enableDamping = true;
    if (asFitted) fit();
    caption(); wake();
  }
  /** a mesh's true boxes, corner by corner (a box around a turned box is too big): world = along the axes, own = along the model's own (turned).
      Kept until the shape or its rotation changes; a move only shifts them */
  function boxOf(m) {
    m.updateWorldMatrix(true, false);
    const e = m.matrixWorld.elements, key = turned + '|' + e.slice(0, 12).join(); let k = m.userData.own;
    if (!k || k.key !== key || k.geo !== m.geometry) {
      const P = m.geometry.attributes.position, v = new THREE.Vector3(), w = new THREE.Box3(), o = new THREE.Box3(), a = THREE.MathUtils.degToRad(-turned), c = Math.cos(a), n = Math.sin(a);
      for (let i = 0; i < P.count; i++) {
        const x = P.getX(i), y = P.getY(i), z = P.getZ(i);
        v.set(e[0] * x + e[4] * y + e[8] * z, e[1] * x + e[5] * y + e[9] * z, e[2] * x + e[6] * y + e[10] * z); w.expandByPoint(v);
        if (turned) o.expandByPoint(v.set(c * v.x - n * v.y, n * v.x + c * v.y, v.z));
      }
      k = m.userData.own = { key, geo: m.geometry, w, o: turned ? o : w, c, n };
    }
    const t = new THREE.Vector3(e[12], e[13], e[14]), world = k.w.clone().translate(t);
    return { world, own: turned ? k.o.clone().translate(new THREE.Vector3(k.c * t.x - k.n * t.y, k.n * t.x + k.c * t.y, t.z)) : world };
  }
  const boxAll = (list, own) => { const b = new THREE.Box3(); for (const it of list) for (const m of it.meshes) b.union(boxOf(m)[own ? 'own' : 'world']); return b; };
  /** the corners of the box to frame, in the model's own axes (turned): a kitchen at 27 degrees is not framed by the big box around its diagonal */
  function corners(list, frame) {
    const b = new THREE.Box3(), v = new THREE.Vector3(), up = new THREE.Vector3(0, 0, 1), a = THREE.MathUtils.degToRad(turned), back = new THREE.Matrix4().makeRotationAxis(up, -a);
    for (const it of list || []) for (const m of it.meshes) b.union(boxOf(m).own);
    if (person && withPerson() && !b.isEmpty()) { const h = new THREE.Box3().setFromObject(person.mesh); for (let i = 0; i < 8; i++) b.expandByPoint(v.set(i & 1 ? h.max.x : h.min.x, i & 2 ? h.max.y : h.min.y, i & 4 ? h.max.z : h.min.z).applyMatrix4(back)); }
    const own = !b.isEmpty(), box = own ? b : frame;
    return [0, 1, 2, 3, 4, 5, 6, 7].map(i => { const p = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z); return own ? p.applyAxisAngle(up, a) : p; });
  }
  // the whole model: the person belongs to it. One piece: only the person added beside that piece
  const withPerson = () => !pieceBox || (!!sel && person.sel === sel);
  const framed = () => pieceBox ? items.filter(i => pieceBox.includes(i.id)) : [];
  function fit() {
    if (pieceBox) { const l = framed(); if (l.length) fitBox = boxAll(l); else { pieceBox = false; fitBox = toBox(opts.fitbox); } }   // where the piece is now
    let frame = fitBox || bbox;
    if (!frame || frame.isEmpty()) return;
    if (person && withPerson()) frame = frame.clone().expandByObject(person.mesh);
    const s = frame.getBoundingSphere(new THREE.Sphere());
    const r = Math.max(s.radius, 0.5);
    const w = stage.clientWidth || 1, h = stage.clientHeight || 1;
    const vfov = THREE.MathUtils.degToRad(persp.fov / 2), hfov = Math.atan(Math.tan(vfov) * w / h);
    const dir = cam.position.clone().sub(controls.target); if (dir.lengthSq() < 1e-9) dir.set(...VIEWS[7][1]);
    // 2.5: the box's own corners as this eye sees them, not the ball around it: a long bench fills the view (opts.look 'today' keeps the ball)
    let d = r / Math.sin(Math.min(vfov, hfov)) * 1.05;
    if (NEW) {
      const inv = cam.quaternion.clone().invert(), q = new THREE.Vector3(), pts = corners(fitBox && !pieceBox ? null : pieceBox ? framed() : items.filter(i => i.visible), frame); d = 0.5;
      s.center.copy(pts.reduce((m, p) => m.add(p), new THREE.Vector3()).multiplyScalar(1 / pts.length));
      for (const p of pts) {
        q.copy(p).sub(s.center).applyQuaternion(inv);
        d = Math.max(d, Math.abs(q.x) / (0.9 * Math.tan(hfov)) + q.z, Math.abs(q.y) / (0.86 * Math.tan(vfov)) + q.z);
      }
    }
    controls.target.copy(s.center);
    cam.position.copy(s.center).add(dir.normalize().multiplyScalar(d));
    ortho.zoom = 1;
    const other = cam === persp ? ortho : persp; other.position.copy(cam.position);
    cam.lookAt(controls.target); other.quaternion.copy(cam.quaternion);
    frustum();
    controls.enableDamping = false; controls.update(); controls.enableDamping = true;
    if (grid && bbox && !bbox.isEmpty()) { grid.position.z = bbox.min.z; }
    fitted = { d: dist(), c: s.center.clone() };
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
      it.edges.forEach(e => e.material.color.copy(lineOf(it)));
    }
    if (person) person.mesh.material.colorWrite = !edgesOnly;
    gridTurn(); if (sel) paintSel();
    rowState(); wake();
  }

  // ---- loading
  function parse(buf) {
    let geo = loader.parse(buf);
    const P = geo.attributes.position; if (!P || P.count < 3) throw new Error('empty');
    for (let i = 0, a = P.array; i < a.length; i++) if (!Number.isFinite(a[i])) throw new Error('broken');   // one corner that is not a number blanks the whole view
    if (units !== 1) geo.scale(units, units, units);
    geo.computeBoundingBox();
    const b = geo.boundingBox, big = Math.max(...b.min.toArray().map(Math.abs), ...b.max.toArray().map(Math.abs)) > 2e5;
    if (!geo.index && !big) {                        // the integer tables hold up to 200 m; past that, three's own
      const A = geo.attributes.position.array, cos = Math.cos(THREE.MathUtils.degToRad(30)), r = creaseAndEdges(A, cos, cos, A.length / 9 < EDGE_LIMIT);
      geo.setAttribute('normal', new THREE.BufferAttribute(r.normal, 3));
      if (r.edges) geo.userData.lines = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(r.edges, 3));
      return geo;
    }
    geo.computeVertexNormals();
    try { geo = toCreasedNormals(geo, THREE.MathUtils.degToRad(30)); } catch (e) {}
    geo.computeBoundingBox();
    return geo;
  }
  const linesOf = geo => (geo.index ? geo.index.count : geo.attributes.position.count) / 3 < EDGE_LIMIT ? geo.userData.lines || new THREE.EdgesGeometry(geo, 30) : null;
  function dress(it) {                               // face, line, and wire: the line when the lines stand alone on black (key 9)
    const own = new THREE.Color(it.color); it.wire = new THREE.Color(edgeOf(it.m.color)); it.face = own; it.line = it.wire;
    if (!NEW || isScale(it.m)) return;
    const dark = lum(own) < DARK;
    if (dark) it.face = own.clone().addScalar(0.05 * (1 - lum(own) / DARK));
    it.line = dark ? new THREE.Color(0x8a867e) : own.clone().multiplyScalar(0.1);
  }
  const lineOf = it => edgesOnly ? it.wire : it.line;
  function build(m, geo) {
    const it = { id: m.index === undefined ? items.length : m.index, m, name: m.name || m.part || (m.file || m.src || 'model').split('/').pop().replace(/\.[^.]+$/, ''), group: new THREE.Group(), meshes: [], edges: [], marks: [], visible: m.visible !== false, color: colorOf(m.color) };
    dress(it);
    const opacity = m.opacity === undefined ? 1 : m.opacity;
    const mat = new THREE.MeshStandardMaterial({ color: it.face.clone(), roughness: 0.6, metalness: 0.08, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, transparent: opacity < 1, opacity, colorWrite: !edgesOnly });
    const egeo = geo.userData.lines = linesOf(geo);
    const emat = it.emat = new THREE.LineBasicMaterial({ color: lineOf(it).clone(), transparent: opacity < 1, opacity: Math.min(1, opacity + 0.2) });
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
    bbox.copy(boxAll(items.filter(i => i.visible))); if (bbox.isEmpty()) bbox.copy(boxAll(items));
    reach = null;
    if (grid) { world.remove(grid); grid.geometry.dispose(); grid.material.dispose(); grid = null; }
    if (opts.grid !== false && !bbox.isEmpty()) {
      const size = bbox.getSize(new THREE.Vector3()); const span = Math.max(size.x, size.y) * 1.8 || 10;
      const step = Math.pow(10, Math.floor(Math.log10(span / 8)));
      const n = Math.max(2, Math.round(span / step));
      grid = new THREE.GridHelper(n * step, n, new THREE.Color(T.ruleStrong), new THREE.Color(T.rule));
      grid.rotation.x = Math.PI / 2; gridTurn(); grid.material.depthWrite = false;      // drawn first: on a small screen a thin plate is thinner than the depth between two pixels, and the floor showed through it
      const c = bbox.getCenter(new THREE.Vector3()); grid.position.set(c.x, c.y, bbox.min.z);
      world.add(grid);
    }
    caption();
  }
  function gridTurn() { if (grid) grid.renderOrder = edgesOnly ? 1 : sel ? -0.5 : -2; }
  const fmt = n => Math.abs(n - Math.round(n)) < 0.005 ? String(Math.round(n)) : n.toFixed(1);
  const seenFrom = () => viewName ? ' · ' + (lang === 'pt' ? PT[viewName] || viewName : viewName) : '';   // nothing after a turn by hand: it is no longer 'front'
  let failed = [];                                   // what the last load could not show, said until it can
  const broken = new Map();                          // the same by id (names repeat): a save of another file does not make a broken one whole
  function caption(extra) {
    if (extra !== undefined) { cap.textContent = extra; return; }
    const bad = failed.length ? (lang === 'pt' ? 'falhou: ' : 'failed: ') + failed.slice(0, 3).join(', ') + (failed.length > 3 ? ` +${failed.length - 3}` : '') : '';
    if (!bbox || bbox.isEmpty()) { cap.textContent = bad; return; }
    if (bad) { const f = failed; failed = []; caption(); failed = f; cap.textContent += ' · ' + bad; return; }
    if (items.some(i => Math.abs(i.group.position.z) > 0.5)) { cap.textContent = `${lang === 'pt' ? 'separado' : 'pulled apart'}${seenFrom()}`; return; }   // its height now is not the model's
    // one piece alone: its own size, without the screws and cuts lit with it. Along the model's own axes (turned), as it would be cut
    const alone = sel && sel.step === 2 ? items.filter(i => sel.list.has(i.id)) : null;
    const seen = items.filter(i => i.visible), model = seen.filter(i => !isScale(i.m));   // his figures give the scale, they are not part of the size
    const s = boxAll(alone && alone.length ? alone : model.length ? model : seen.length ? seen : items, true).getSize(new THREE.Vector3());
    const small = Math.max(s.x, s.y, s.z) < 1 ? ' · units?' : '';
    cap.textContent = `${fmt(s.x)} × ${fmt(s.y)} × ${fmt(s.z)} mm${seenFrom()}${cam === ortho ? ' · ortho' : ''}${small}${person ? ` · ${lang === 'pt' ? 'pessoa' : 'human'} ${(person.f.h_mm / 1000).toFixed(2)} m` : ''}`;
  }
  function rowState() {
    row.querySelectorAll('button').forEach(b => {
      const n = +b.dataset.n;
      // !!: an undefined second argument makes toggle() flip, so 8, 9 and 0 used to light up at random (found 2026-12-24)
      b.classList.toggle('on', !!((n === 8 && cam === ortho) || (n === 9 && edgesOnly) || (b.dataset.n === 'h' && humanOn()) || (VIEWS[n] && VIEWS[n][0] === viewName)));
    });
  }
  function layers() {
    layersEl.innerHTML = '';
    // 'panel' (the project page, 2.5): the names step aside when the pieces carry groups or marks, the page's own panel lists them
    const want = opts.layers === true || (opts.layers === 'panel' ? items.length > 1 && !items.some(i => i.m.sorted) : opts.layers !== false && items.length > 1);
    layersEl.hidden = !want; if (!want) return;
    for (const it of items) {
      const b = document.createElement('button'); b.className = it.visible ? '' : 'off';
      const sw = document.createElement('i'); sw.style.background = it.color === T.surface ? T.fg : it.color; b.append(sw, it.name);
      if (sel && sel.ids.has(it.id)) b.classList.add('sel');   // layers() rebuilds the buttons: keep the selected name lit
      b.onclick = () => tapLayer(it);
      layersEl.append(b);
    }
  }
  // a layer's taps (Edson 2026-10-26 23:28): 1 hides it · 2 shows it alone · 3 brings back what showed before the first tap. A layer hidden
  // before the cycle stays hidden. A tap on a hidden layer outside a cycle just shows it; a tap on another layer starts a new cycle
  let cycle = null;
  function tapLayer(it) {
    // a tap on a name ends any selection first (Edson 2026-11-09 12:21: with a piece selected, its name no longer hid it: the piece
    // went, but the glow and the ghosts stayed, and an isolate left the others hidden). The view goes back to what showed before the
    // selection (camera untouched), then the layer's own cycle runs from there
    endSel();
    if (!cycle || cycle.id !== it.id) {
      if (!it.visible) { cycle = null; setVis([[it, true]]); return; }
      cycle = { id: it.id, step: 1, saved: new Map(items.map(i => [i.id, i.visible])) };
      setVis([[it, false]]); return;
    }
    if (cycle.step === 1) { cycle.step = 2; setVis(items.map(i => [i, i.id === it.id])); return; }
    const saved = cycle.saved; cycle = null;
    setVis(items.map(i => [i, saved.has(i.id) ? saved.get(i.id) : i.visible]));
  }
  /** the items behind a ref: an id (number), a name (string: the first of that name, as always), or a list of either. Names repeat: 72 of
      them in the kitchen; ids do not (an assembly item's id is its place in the manifest) */
  function refs(r) {
    if (r === null || r === undefined || r === '') return [];
    if (typeof r === 'string') { const it = items.find(i => i.name === r); return it ? [it] : []; }
    if (typeof r === 'number') { const it = items.find(i => i.id === r); return it ? [it] : []; }
    return [...new Set([...r].flatMap(refs))];
  }
  function setVis(pairs) {                           // [[item, on], …]: many pieces, one redraw
    let n = 0;
    for (const [it, on] of pairs) {
      if (it.visible === on) continue; n++;
      it.visible = on; it.group.visible = on;
      it.meshes.forEach(m => { m.visible = on; if (m.userData.depthTwin) m.userData.depthTwin.visible = on; }); it.edges.forEach(e => e.visible = on && showEdges);
    }
    if (n) { layers(); bounds(); rowState(); wake(); }
  }
  function show(ref, on) {
    const list = refs(ref); if (sel) for (const i of list) sel.saved.set(i.id, !!on);   // asked for by name while a piece is lit: it holds after the piece is let go
    setVis(list.map(it => [it, !!on]));
  }
  const before = s => items.map(i => [i, s.saved.has(i.id) ? s.saved.get(i.id) : i.visible]);
  /** the selection ends, the camera stays: what showed before it, and key 0 frames the model again, not the piece */
  function endSel(quiet) {
    if (!sel) return; const s = sel; sel = null;
    fitBox = s.view.fitBox; pieceBox = s.view.pieceBox || false; if (s.step === 2) fitted = { d: 0, c: new THREE.Vector3() };       // framed once, but not as it stands: null would mean never, and the next save would throw his view back to iso
    setVis(before(s)); paintSel(); leave(s); caption(); if (!quiet) emitSel();
  }
  /* select · isolate · deselect (cravado-fast, Edson 2026-11-04: a tap on a piece in the 3D works like its name in the drawer).
     The same shape as tapLayer's cycle (a step, the visibility saved at the start, a new cycle when another piece is tapped), but its
     own steps: 1 selects (the piece lit, the rest ghosted) · 2 isolates (only the piece, framed) · 3 deselects and puts back what
     showed and the camera as it was before the first tap. tapLayer (the layer list: 1 hides first) is left as Edson approved it. */
  let api = null, dead = false;
  let sel = null;                                    // {name, step: 1|2, saved: Map(name → visible), view: {camera state}}
  // the others stay readable solids, only dimmed (Edson 2026-11-05: at 0.12 with no depth write they "only show outlines": every far edge,
  // the grid and the pieces behind showed through, and the dark solids vanished on black). Now 0.35 over a depth prepass: each ghost has a
  // twin that writes only depth (drawn first, same geometry and offset), so of the ghosts only the nearest surface is drawn, once, dimmed;
  // what is behind them (the grid, far edges) stays hidden whatever order three sorts them in. The selected piece is opaque and drawn first: a
  // ghost in front of it dims it, never hides it
  const GHOST = 0.35, GHOST_EDGE = 0.5, NEAR = 0.6;   // NEAR: the lit piece's siblings, half lit (Edson 2026-12-24, Q2)
  const depthOnly = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 3 });   // a hair behind the ghost (units 1), so on any GPU its own fragment wins
  function twin(m, on) {                             // the ghost's depth-only twin, added while ghosted, removed after
    let t = m.userData.depthTwin;
    if (!on) { if (t) { t.removeFromParent(); m.userData.depthTwin = null; } return; }
    if (!t) { t = m.userData.depthTwin = new THREE.Mesh(m.geometry, depthOnly); t.renderOrder = -1; t.raycast = () => {}; }
    t.geometry = m.geometry;                         // reload() swaps geometry in place; the twin follows
    if (t.parent !== m.parent) m.parent.add(t);
    t.position.copy(m.position); t.quaternion.copy(m.quaternion); t.scale.copy(m.scale); t.visible = m.visible;
  }
  function camState() { return { ortho: cam === ortho, pos: cam.position.clone(), quat: cam.quaternion.clone(), target: controls.target.clone(), zoom: ortho.zoom, viewName, fitBox, pieceBox, fitted, whole: whole() && frameNow() }; }
  const frameNow = () => { const b = boxAll(items.filter(i => i.visible), true); return [stage.clientWidth, stage.clientHeight, turned, person ? 1 : 0, ...b.min.toArray(), ...b.max.toArray()].map(n => Math.round(n)).join(); };
  function camRestore(v) {
    if (!v) return;
    setOrtho(v.ortho);
    cam.position.copy(v.pos); cam.quaternion.copy(v.quat); controls.target.copy(v.target);
    if (cam === ortho) { ortho.zoom = v.zoom; ortho.updateProjectionMatrix(); }
    const other = cam === persp ? ortho : persp; other.position.copy(cam.position); other.quaternion.copy(cam.quaternion);
    viewName = v.viewName; fitBox = v.fitBox; pieceBox = v.pieceBox || false; fitted = v.fitted || null; frustum();
    controls.enableDamping = false; controls.update(); controls.enableDamping = true;
    if (v.whole && v.whole !== frameNow()) fit();                              // it was framed whole: framed again, the screen or the model may have another shape by now
    rowState(); caption(); wake();
  }
  function paintSel() { gridTurn();                              // the look of the selection; nothing selected = every material as it was
    for (const it of items) {
      const mat = it.meshes[0] && it.meshes[0].material, emat = it.edges[0] && it.edges[0].material;
      if (mat && !mat.userData.base) mat.userData.base = { transparent: mat.transparent, opacity: mat.opacity, depthWrite: mat.depthWrite, emissive: mat.emissive.getHex() };
      if (emat && !emat.userData.base) emat.userData.base = { transparent: emat.transparent, opacity: emat.opacity };
      const on = sel && sel.ids.has(it.id), near = sel && !on && sel.near.has(it.id), ghost = sel && !on;
      if (mat) { const b = mat.userData.base;
        const solid = on && sel.step === 1 && b.transparent;   // a see-through piece, lit: solid while the others are ghosts, or their depth would hide it
        mat.transparent = ghost ? true : b.transparent && !solid; mat.opacity = ghost ? Math.min(b.opacity, near ? NEAR : GHOST) : solid ? 1 : b.opacity; mat.depthWrite = ghost ? false : solid || b.depthWrite;
        if (NEW) mat.color.copy(on ? it.face.clone().lerp(new THREE.Color(T.accent).multiplyScalar(1.8), 0.7) : it.face);   // the brighter light washed the old gold out to cream
        mat.emissive.setHex(on ? new THREE.Color(T.accent).multiplyScalar(0.35).getHex() : b.emissive); mat.needsUpdate = true; }
      it.meshes.forEach(m => twin(m, !!ghost));
      // the selected piece draws before the twins (renderOrder -2 < -1), so a ghost's depth never hides it: the ghost in front only dims it
      it.meshes.forEach(m => { m.renderOrder = on ? -2 : 0; }); it.edges.forEach(e => { e.renderOrder = on ? -2 : 0; });
      if (emat) { const b = emat.userData.base;
        emat.transparent = ghost ? true : b.transparent; emat.opacity = ghost ? Math.min(b.opacity, GHOST_EDGE) : b.opacity;
        emat.color.copy(!on ? lineOf(it) : NEW && !edgesOnly ? new THREE.Color(T.accent).multiplyScalar(0.12) : new THREE.Color(T.accent)); emat.needsUpdate = true; }
    }
    layersEl.querySelectorAll('button').forEach((b, i) => b.classList.toggle('sel', !!(sel && items[i] && sel.ids.has(items[i].id))));
    wake();
  }
  function emitSel() { el.dispatchEvent(new CustomEvent('cravado:select', { detail: { name: sel ? sel.name : null, id: sel ? sel.id : null, step: sel ? sel.step : 0 } })); }
  function putBack(s) {                              // what showed before the cycle, and the camera
    if (!s) return;
    setVis(before(s)); camRestore(s.view); if (s.refit) fit(); leave(s);
  }
  // who belongs to a piece: { with: [ids lit together with it: its screws, its cuts], near: [ids half lit: its siblings] }. The host page
  // knows (it reads the assembly); alone, a piece has nobody (Edson 2026-12-24, Q2 = 1: the first tap lights only that piece, with its screws)
  let kin = null;
  /** mode 'select' | 'isolate' | null (deselect, back to the view before the first tap). ref: a name, an id, or a list. quiet: no cravado:select event */
  function select(ref, mode, quiet) {
    const list = refs(ref);
    if (!mode || !list.length) { const s = sel; sel = null; paintSel(); putBack(s); if (!quiet) emitSel(); return null; }
    const key = list.map(i => i.id).join();
    if (sel && sel.key !== key) { const s = sel; sel = null; if (s.step === 2) putBack(s); else { fitBox = s.view.fitBox; pieceBox = s.view.pieceBox || false; setVis(before(s)); } }   // key 0 frames the model again, not the one a link had framed. another piece: a new cycle
    if (!sel) {
      const one = list.length === 1 ? list[0] : null, k = (one && kin && kin(one.id)) || {};
      sel = { key, name: one ? one.name : null, id: one ? one.id : null, list: new Set(list.map(i => i.id)), ids: new Set([...list.map(i => i.id), ...(k.with || [])]), near: new Set(k.near || []),
              step: 1, saved: new Map(items.map(i => [i.id, i.visible])), view: camState() };
    }
    if (mode === 'isolate') {
      sel.step = 2;
      setVis(items.map(i => [i, sel.ids.has(i.id)]));
      api.fitTo(list.map(i => i.id)); caption();
    } else {                                         // lit: shown even when its group is hidden. Back from isolate: the others show again
      sel.step = 1;
      setVis(items.map(i => [i, sel.ids.has(i.id) || (sel.saved.has(i.id) ? sel.saved.get(i.id) : i.visible)]));
    }
    paintSel(); if (!quiet) emitSel();
    return { name: sel.name, id: sel.id, step: sel.step };
  }
  /** one tap on a piece: 1 select · 2 isolate · 3 deselect */
  function tapSelect(ref) {
    const key = refs(ref).map(i => i.id).join();
    if (!sel || sel.key !== key) return select(ref, 'select');
    if (sel.step === 1) return select(ref, 'isolate');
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
    if (e.type !== 'pointerup' || e.button > 0 || d.multi || Math.hypot(e.clientX - d.x, e.clientY - d.y) > TAP_PX || performance.now() - d.t > TAP_MS) return;
    const r = cvs.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, cam); if (cam === ortho) ray.ray.origin.addScaledVector(ray.ray.direction, Math.min(0, cam.near));   // flat drawing: also what is behind the eye is drawn
    const meshes = []; for (const it of items) if (it.visible) for (const m of it.meshes) meshes.push(m);   // hidden pieces are never picked
    const hit = ray.intersectObjects(meshes, false)[0]; if (!hit) return;
    const it = items.find(i => i.meshes.includes(hit.object)); if (it) tapSelect(it.id);
  };
  cvs.addEventListener('pointerup', lift); cvs.addEventListener('pointercancel', lift);

  async function fetchModel(m) {
    if (m.stl) return m.stl;
    const url = modelUrl(m); if (!url) throw new Error('no url');
    const r = await fetch(url, { cache: 'no-store' });
    if (!r.ok) throw new Error(`${r.status} ${url}`);
    return r.arrayBuffer();
  }
  /** many models of one assembly in one answer (/api/models): 450 downloads took 3.7 s on a slow Wi-Fi, one takes 0.07. An older server has no
      such door: then file by file, as before */
  async function together(models, need) {
    const got = new Map(), a = (models || []).length === 1 && models[0].assembly; if (!a || need.length <= 12) return got;
    try {
      const r = await fetch(`${BASE}/api/models?path=${encodeURIComponent(a)}`, { cache: 'no-store' }); if (!r.ok) return got;
      const b = await r.arrayBuffer(), n = new DataView(b).getUint32(0, true); let at = 4 + n;
      for (const [u, len] of JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n)))) { if (at + len <= b.byteLength) got.set(u, b.slice(at, at + len)); at += len; }
    } catch (e) {}
    return got;
  }
  async function resolveAssembly(path) {
    const r = await fetch(`${BASE}/api/assembly?path=${encodeURIComponent(path)}`, { cache: 'no-store' });
    if (!r.ok) throw new Error(`assembly ${r.status}`);
    const a = await r.json();
    // afile: the item's file relative to the assembly folder, kept so reload(files) can find the item a changed file belongs to (cravado-fast)
    const all = (a.items || []).map((i, index) => ({ ...i, index }));
    const list = all.filter(i => i.url || i.part).map(i => ({ index: i.index, sorted: !!(i.group || i.mark), src: i.url, ours: !!i.url, afile: i.file, name: i.name, color: i.color, opacity: i.opacity, places: i.places, at: i.at, rot: i.rot, marks: i.marks, visible: i.visible }));
    return { list, count: all.length, lost: all.filter(i => !i.url && !i.part && i.file && i.shown !== false).map(i => i.name || i.file) };
  }
  /** every model behind what the host asked for, each with its id: its place in the first assembly's list, then counting on */
  async function resolve(models, from, strict) {
    const list = [], lost = []; let base = from;
    for (const m of models || []) {
      if (!m.assembly) { list.push({ ...m, index: base++ }); continue; }
      try {
        const a = await resolveAssembly(m.assembly);
        if (m.marks && a.list.length) a.list[0] = { ...a.list[0], marks: [...(a.list[0].marks || []), ...m.marks] };
        list.push(...a.list.map(i => ({ ...i, index: base + i.index }))); lost.push(...a.lost); base += a.count;
      } catch (e) { if (strict) throw e; lost.push(String(e.message || e)); }
    }
    return { list, lost };
  }
  const nameOf = m => m.name || m.part || (m.file || m.src || 'model').split('/').pop().replace(/\.[^.]+$/, '');
  const fileOf = m => m.afile || m.file || (m.src || m.part || '').split('?')[0];
  /** which piece of a refreshed list is which of the old one: {old id: new id}. Names repeat (155 pieces of the kitchen share one), and a script
      that writes the kitchen again gives the files other numbers: first by name and the place it stands in, then by name and file (it moved),
      then by name (both), then by file and place (it was given another name) */
  function pair(old, now) {
    const to = new Map(), left = new Set(now.map(i => i.id));
    for (const key of [i => i.name + '|' + i.box, i => i.name + '|' + i.file, i => i.name, i => i.file + '|' + i.box]) {
      const free = {}; for (const i of now) if (left.has(i.id)) (free[key(i)] = free[key(i)] || []).push(i.id);
      for (const o of old) if (!to.has(o.id)) { const id = (free[key(o)] || []).shift(); if (id !== undefined) { to.set(o.id, id); left.delete(id); } }
    }
    return to;
  }
  /** where a piece stands by itself, to 0.1 mm, not counting how high "pull apart" has raised it */
  const placeOf = i => { const b = new THREE.Box3(); for (const m of i.meshes) { const g = m.geometry; if (!g.boundingBox) g.computeBoundingBox(); m.parent.updateMatrix(); b.union(g.boundingBox.clone().applyMatrix4(m.parent.matrix)); } return [...b.min.toArray(), ...b.max.toArray()].map(n => Math.round(n * 10)).join(); };
  const names = () => items.map(i => ({ id: i.id, name: i.name, file: fileOf(i.m), box: placeOf(i) }));
  const hiddenAway = new Map();                      // hidden by him, and gone for one save (its file was being written): hidden again when it is back
  let aim = null, gen = 0, lastModels = [], wanted3d = [], loading = Promise.resolve(), round = 0;   // wanted3d: what the last load asked for, shown or failed
  function load(models, o = {}) {
    if (!o.keep) round++;
    const mine = round, go = () => mine === round ? loadNow(models, o) : undefined;
    return loading = o.keep ? loading.catch(() => {}).then(go) : loadNow(models, o);   // add() waits for what is loading; a new load replaces it
  }
  async function loadNow(models, { keep = false, fitAfter = true, refresh = false, changed = null } = {}) {
    const g = ++gen;
    if (!keep && !refresh) {                         // another model: its own floor, size, frame and names
      takeOut(false); cycle = null; pieceBox = false; fitBox = toBox(opts.fitbox); if (fitAfter) fitted = null; failed = []; aim = null; hiddenAway.clear();
      const had = sel; sel = null; clear(); if (had) emitSel();
    }
    if (!refresh) { if (keep) lastModels.push(...(models || [])); else lastModels = [...(models || [])]; }
    if (!refresh) caption(lang === 'pt' ? 'carregando…' : 'loading…');
    const { list, lost } = await resolve(models, keep ? items.reduce((n, i) => Math.max(n, i.id + 1), 0) : 0, refresh);
    if (g !== gen) return;
    // a refresh: a model whose address did not change (it carries the file's time to the nanosecond) keeps its shape, nothing is read again
    const have = new Map(); if (refresh) for (const i of items) { const x = i.meshes[0]; if (x && i.m.src && /^\/project\/.*[?&]m=\d{15,}/.test(i.m.src) && !(changed || []).some(f => i.m.afile && (i.m.afile === f || i.m.afile.endsWith('/' + f) || f.endsWith('/' + i.m.afile)))) have.set(i.m.src, x.geometry); }
    const got = await together(models, list.filter(m => m.src && !have.has(m.src)));
    if (g !== gen) return;
    const results = await Promise.allSettled(list.map(async m => [m, have.has(m.src) ? null : got.get(m.src) || await fetchModel(m)]));
    if (g !== gen) return;
    const was = refresh ? carry() : null; if (refresh) clear(new Set(have.values()));   // a refresh of the same model: the old one stays on screen until the new one is here
    failed = keep ? [...failed, ...lost] : [...lost]; if (!keep) broken.clear();
    results.forEach((r, n) => {
      const m = list[n]; try { if (r.status !== 'fulfilled') throw r.reason; build(m, r.value[1] ? parse(r.value[1]) : have.get(m.src)); } catch (e) { failed.push(nameOf(m)); broken.set(m.index, nameOf(m)); }
    });
    { const used = new Set(items.flatMap(i => i.meshes.map(x => x.geometry))); for (const geo of have.values()) if (!used.has(geo)) { geo.userData.lines?.dispose(); geo.dispose(); } }   // kept for a piece that left
    wanted3d = keep ? [...wanted3d, ...list] : list;
    if (was) putCarried(was);
    if (person && own().length) takeOut(false);      // it brought its own figures: the button is theirs now
    layers(); bounds(); if (sel) paintSel();
    if (fitAfter || !fitted) { if (!keep) { viewName = VIEWS[opts.view || 7] ? VIEWS[opts.view || 7][0] : 'iso'; look(VIEWS[opts.view || 7] ? VIEWS[opts.view || 7][1] : VIEWS[7][1]); } fit(); }
    caption(); rowState(); wake();
    el.dispatchEvent(new CustomEvent('cravado:ready', { detail: { bbox: bbox && !bbox.isEmpty() ? { min: bbox.min.toArray(), max: bbox.max.toArray() } : null, failed: [...failed] } }));
    return { failed: [...failed] };
  }
  /* a refresh gives the pieces new places in the list (a session added one at the top): everything kept by id moves with its piece */
  function carry() { return { list: names(), vis: new Map(items.map(i => [i.id, i.visible])), z: new Map(items.map(i => [i.id, aim ? aim.get(i.id) || 0 : i.group.position.z])) }; }
  function putCarried(was) {
    const to = pair(was.list, names()), from = new Map([...to].map(([a, b]) => [b, a]));
    const ids = set => new Set([...set].map(i => to.get(i)).filter(i => i !== undefined)), map = m => new Map([...m].map(([id, v]) => [to.get(id), v]).filter(([id]) => id !== undefined));
    const box = b => { if (!Array.isArray(b)) return b; const l = [...ids(b)]; return l.length ? l : false; };
    for (const it of items) it.group.position.z = was.z.get(from.get(it.id)) || 0;
    if (aim) aim = map(aim);
    world.updateMatrixWorld(true); reach = null;
    for (const o of was.list) if (!to.has(o.id) && (sel ? sel.saved : cycle && cycle.step === 2 ? cycle.saved : was.vis).get(o.id) === false) hiddenAway.set(o.name + '|' + o.file, false);
    setVis(items.map(i => { const k = i.name + '|' + fileOf(i.m), kept = !from.has(i.id) && hiddenAway.has(k); hiddenAway.delete(k); return [i, from.has(i.id) ? was.vis.get(from.get(i.id)) : kept ? false : i.visible]; }));
    if (cycle) { const id = to.get(cycle.id); cycle = id === undefined ? null : { ...cycle, id, saved: map(cycle.saved) }; }
    pieceBox = box(pieceBox); if (person && person.back) person.back.pieceBox = box(person.back.pieceBox);
    if (!sel) return;
    const fresh = items.filter(i => !from.has(i.id));   // new pieces: as their manifest says, once the selection ends
    const list = ids(sel.list), saved = map(sel.saved), gone = list.size < sel.list.size; for (const i of fresh) saved.set(i.id, i.visible && i.m.visible !== false);
    if (sel.view && !(person && person.back === sel.view)) sel.view.pieceBox = box(sel.view.pieceBox);
    const id = sel.id === null ? null : to.get(sel.id);
    Object.assign(sel, { saved, list, id, key: [...list].join(), ids: ids(sel.ids), near: ids(sel.near) });
    if (gone) { const s = sel; sel = null; putBack(s); emitSel(); return; }   // the piece is gone: what showed before it comes back
    if (sel.step === 2) setVis(items.map(i => [i, sel.ids.has(i.id)]));   // a piece that has just arrived stays out of an isolate
    emitSel();
  }
  /* reload(files) · cravado-fast (2026-11-04): swap only the changed models in place, keeping the camera, the layers' visibility, the
     layer cycle and the edge mode. files: paths relative to the assembly folder (what /api/changes and /api/params answer), or
     file/src paths of plain models; empty or missing = every model. A changed assembly.json, or an item list that is no longer the
     same, falls back to a full load without refitting, and the visibility of every layer that is still there is carried over. */
  let reloading = Promise.resolve();
  function reload(files) { reloading = reloading.then(() => loading).catch(() => {}).then(() => reloadNow(files)).catch(e => ({ reloaded: [], failed: [String(e.message || e)] })); return reloading; }   // after the first load, never instead of it
  async function reloadNow(files) {
    const want = files && files.length ? files.map(f => String(f).replace(/^\.?\//, '')) : null;
    const g = gen, { list, lost } = await resolve(lastModels, 0, true);   // a half-written assembly.json: keep what is on screen, the next change comes
    if (g !== gen) return { reloaded: [], failed: [] };
    const same = !lost.length && list.length === wanted3d.length && list.every((m, i) => nameOf(m) === nameOf(wanted3d[i]) && m.index === wanted3d[i].index);
    const shown = new Map(items.map(i => [i.id, i]));
    if (!same || (want && want.some(f => /(^|\/)assembly\.json$/.test(f)))) {
      const r = await loadNow(lastModels, { fitAfter: false, refresh: true, changed: want });
      return { reloaded: items.map(i => i.name), full: true, failed: r ? r.failed : [] };
    }
    const hit = (m) => !want || want.some(f => (m.afile && (m.afile === f || m.afile.endsWith('/' + f) || f.endsWith('/' + m.afile))) || (m.file && (m.file === f || m.file.endsWith('/' + f))) || (m.src && decodeURIComponent(m.src.split('?')[0]).endsWith('/' + f)));
    const todo = list.map(m => [m, shown.get(m.index)]).filter(([m]) => hit(m) && !m.stl);
    if (todo.some(([, it]) => !it)) { const r = await loadNow(lastModels, { fitAfter: false, refresh: true, changed: want }); return { reloaded: items.map(i => i.name), full: true, failed: r ? r.failed : [] }; }   // one that failed before may be whole now
    const res = await Promise.allSettled(todo.map(([m, it]) => fetchModel(m).then(buf => [m, it, parse(buf)])));
    if (g !== gen) return { reloaded: [], failed: [] };
    const done = []; for (const [m] of todo) broken.delete(m.index);
    for (const [n, r] of res.entries()) {
      if (r.status !== 'fulfilled') { broken.set(todo[n][0].index, nameOf(todo[n][0])); continue; }   // its old shape stays on screen, and the caption says so
      const [m, it, geo] = r.value;
      const oldGeo = it.meshes[0] && it.meshes[0].geometry, oldE = it.edges[0] && it.edges[0].geometry;
      const egeo = geo.userData.lines = linesOf(geo);
      it.edges.forEach(e => e.removeFromParent()); it.edges.length = 0;
      it.meshes.forEach(x => { x.geometry = geo; if (egeo) { const e = new THREE.LineSegments(egeo, it.emat); e.visible = showEdges && it.visible; x.parent.add(e); it.edges.push(e); } });
      if (oldGeo && oldGeo !== geo) oldGeo.dispose(); if (oldE) oldE.dispose();
      it.m = m; done.push(it.name);
      it.meshes.forEach(x => { if (x.userData.depthTwin) x.userData.depthTwin.geometry = geo; });
    }
    failed = [...broken.values()]; wanted3d = list; bounds(); if (sel) paintSel(); wake();
    el.dispatchEvent(new CustomEvent('cravado:ready', { detail: { bbox: bbox && !bbox.isEmpty() ? { min: bbox.min.toArray(), max: bbox.max.toArray() } : null, failed: [...failed], reloaded: done } }));
    return { reloaded: done, failed: [...failed] };
  }
  function clear(keepGeo = new Set()) {
    for (const it of items) {
      world.remove(it.group);
      it.meshes.forEach(m => { if (!keepGeo.has(m.geometry)) { m.geometry.userData.lines?.dispose(); m.geometry.dispose(); } m.material.dispose(); });
      it.emat.dispose();
      it.marks.forEach(mk => { mk.line.geometry.dispose(); mk.line.material.dispose(); if (mk.lab) mk.lab.remove(); });
    }
    items.length = 0; bbox = null; reach = null;
  }

  let flatMats = null;
  function seen(cols) {
    const w = Math.max(8, cols | 0), h = Math.max(8, Math.round(w * (stage.clientHeight || 1) / (stage.clientWidth || 1))), ids = new Int32Array(w * h).fill(-1);
    const target = new THREE.WebGLRenderTarget(w, h), swap = [], hidden = [], clear0 = renderer.getClearColor(new THREE.Color()), alpha0 = renderer.getClearAlpha();
    flatMats = flatMats || [];
    const hide = o => { if (o && o.visible) { hidden.push(o); o.visible = false; } };
    items.forEach((it, n) => {
      const mat = flatMats[n] = flatMats[n] || new THREE.MeshBasicMaterial({ toneMapped: false, color: new THREE.Color().setRGB(((n + 1) & 255) / 255, ((n + 1) >> 8 & 255) / 255, ((n + 1) >> 16 & 255) / 255, THREE.LinearSRGBColorSpace) });
      it.meshes.forEach(m => { swap.push([m, m.material]); m.material = mat; hide(m.userData.depthTwin); }); it.edges.forEach(hide); it.marks.forEach(k => hide(k.line));
    });
    hide(grid); if (person) hide(person.mesh);
    const bg = scene.background; scene.background = null;
    try {
      clip(); renderer.setRenderTarget(target); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(scene, cam);
      const px = new Uint8Array(w * h * 4); renderer.readRenderTargetPixels(target, 0, 0, w, h, px);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = ((h - 1 - y) * w + x) * 4, n = px[i] + (px[i + 1] << 8) + (px[i + 2] << 16); if (n && items[n - 1]) ids[y * w + x] = items[n - 1].id; }
    } finally {
      renderer.setRenderTarget(null); renderer.setClearColor(clear0, alpha0); scene.background = bg; for (const [m, mat] of swap) m.material = mat; for (const o of hidden) o.visible = true; target.dispose();
    }
    return { w, h, ids };
  }

  /* pull apart: raise(id => mm) raises each item by its own height and glides there; raise(null) puts them down */
  let lifting = 0, landed = null;                    // aim: how high each piece is going, by id; a save in the middle of the glide lands there
  function raise(of) {
    cancelAnimationFrame(lifting); if (landed) landed();   // a new pull takes over: the one before is answered, not forgotten
    const t0 = performance.now(), go = items.map(it => [it.group, it.group.position.z, of ? of(it.id) || 0 : 0]);
    aim = new Map(items.map((it, n) => [it.id, go[n][2]]));
    if (person) go.push([person.mesh, person.mesh.position.z, floorOf(new Map(go.map(([g, , b]) => [g, b])))]);
    if (sel && sel.view) sel.refit = true;           // the view kept for later was made for the other state
    return new Promise(done => {
      landed = () => { landed = null; done(); };
      const step = t => {
        const u = Math.min(1, Math.max(0, (t - t0) / 420)), e = 1 - (1 - u) ** 3;
        for (const [g, a, b] of go) g.position.z = a + (b - a) * e;
        reach = null; wake(); if (u < 1) lifting = requestAnimationFrame(step); else { if (person) person.mesh.updateMatrixWorld(true); bounds(); if (landed) landed(); }
      };
      lifting = requestAnimationFrame(step);
    });
  }
  const going = () => aim ? new Map(items.map(i => [i.group, aim.get(i.id) || 0])) : null;      // where each piece will be when the glide ends
  /** where a person stands: z = 0 when the model is a room-size thing drawn with a slab under its floor, else its lowest point; the lowest
      raised point while pulled apart. to: group → the height it is going to */
  function floorOf(to, list) {
    const all = list || items.filter(i => sel ? sel.saved.get(i.id) !== false : i.visible), rest = new THREE.Box3(); let low = Infinity, up = false;
    for (const it of all) { const b = boxAll([it]), z = it.group.position.z, n = to && to.has(it.group) ? to.get(it.group) : z; if (b.isEmpty()) continue; b.min.z -= z; b.max.z -= z; rest.union(b); low = Math.min(low, b.min.z + n); if (Math.abs(n) > 0.5) up = true; }
    if (rest.isEmpty()) return 0;
    if (up) return low;
    return rest.max.z - rest.min.z > 1000 && rest.min.z < 0 && rest.min.z > -400 ? 0 : rest.min.z;
  }

  // ---- the person beside the model
  /* The button adds one of Edson's figures, standing at the right of the model on its floor; the button again takes it out. Drag the figure
     and it walks on the floor; a tap on it changes who it is. It belongs to the view, not to the project: nothing is written, it is not in
     items(), the caption still measures the model alone. An assembly with its own figures (escala.place, PROTOCOL §30): the button hides and
     shows those, where he put them. */
  let person = null, wanted = false;                 // {mesh, f, k, back: the camera before, moved: he turned the view since}
  const own = () => items.filter(i => isScale(i.m));
  const humanOn = () => !!person || own().some(i => i.visible);
  async function human(on, fig) {
    if (on === undefined) on = !(humanOn() || wanted);
    wanted = on;
    const mine = own();
    if (mine.length) { takeOut(false); show(mine.map(i => i.id), on); wanted = false; rowState(); return humanOn(); }
    if (!on) { wanted = false; takeOut(true); return false; }
    if (person && fig === undefined) { wanted = false; return true; }
    if (!figures) figures = fetch(`${BASE}/file/studio/cravado/escala/figures.json`).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(j => j.figures);
    let sheet; try { sheet = await figures; } catch (e) { figures = null; wanted = false; caption(lang === 'pt' ? 'as figuras não abriram' : 'the figures did not open'); return false; }
    if (!wanted || !bbox || bbox.isEmpty()) { wanted = false; return !!person; }   // taken out while it loaded
    if (own().length) return human(true);            // the assembly's own figures arrived meanwhile
    wanted = false;
    const back = person ? person.back : camState(), at = person ? person.mesh.position.clone() : null, moved = person ? person.moved : false, by = person ? person.sel : sel && sel.step === 2 ? sel : null, put = person ? person.put : false;
    takeOut(false);
    const k = fig === undefined ? 0 : fig, f = sheet.find(x => x.n === PEOPLE[k]) || sheet[PEOPLE[k]];
    const pt = ([a, b]) => new THREE.Vector2(a, b);
    const geo = new THREE.ExtrudeGeometry(f.polys.map(p => { const s = new THREE.Shape(p.outer.map(pt)); s.holes = p.holes.map(h => new THREE.Path(h.map(pt))); return s; }), { depth: 12, bevelEnabled: false });
    geo.rotateX(Math.PI / 2); geo.translate(0, 6, 0);
    const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.6, metalness: 0.08, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }));
    mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, 30), new THREE.LineBasicMaterial({ color: new THREE.Color(edgeOf('#111111')) })));
    scene.add(mesh); mesh.updateMatrixWorld(true);
    mesh.material.colorWrite = !edgesOnly;
    person = { mesh, f, k, back, moved, sel: by, put };   // sel: added beside a piece alone; put: he dragged it there himself
    if (at) { mesh.position.copy(at); if (lifting && landed) mesh.position.z = floorOf(going()); } else { stand(by ? items.filter(i => by.list.has(i.id)) : null); fit(); }
    reach = null; mesh.updateMatrixWorld(true); rowState(); caption(); wake();
    return true;
  }
  /** the person's place: at the right of the model (or of the piece alone), on its floor */
  function stand(list) {
    const all = list || items.filter(i => sel ? sel.saved.get(i.id) !== false : i.visible), b = boxAll(all.length ? all : items); if (b.isEmpty()) return;
    const s = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3());
    person.mesh.position.set(b.max.x + person.f.w_mm / 2 + Math.min(300, Math.max(s.x, s.y) * 0.3), c.y, floorOf(going(), all)); person.mesh.updateMatrixWorld(true); reach = null;
  }
  /** the piece the person was added beside is let go: the person walks to the model, unless he put it somewhere himself */
  function leave(s) {
    if (!person || person.sel !== s) return;
    person.sel = null; person.back = s.view; if (!person.put) { stand(); if (cam && s.step === 2) fit(); }
  }
  function takeOut(camera) {
    const p = person; if (!p) return; person = null;
    scene.remove(p.mesh); p.mesh.geometry.dispose(); p.mesh.material.dispose(); p.mesh.children.forEach(c => { c.geometry.dispose(); c.material.dispose(); });
    reach = null; if (camera && !p.moved && p.sel === (sel && sel.step === 2 ? sel : null)) camRestore(p.back);   // he did not turn the view: it goes back to where it was
    rowState(); caption(); wake();
  }
  controls.addEventListener('start', () => { if (person) person.moved = true; });
  controls.addEventListener('change', () => { if (byHand && viewName && cam.quaternion.angleTo(byHand) > 1e-3) { byHand = null; viewName = ''; rowState(); caption(); } });
  controls.addEventListener('start', () => { byHand = cam.quaternion.clone(); }); controls.addEventListener('end', () => { setTimeout(() => { byHand = null; }, 400); });
  let byHand = null;
  const turnedView = () => { if (person) person.moved = true; };
  // the finger on the figure, caught before the orbit and the pick (capture on the stage)
  const hand = { ray: new THREE.Raycaster(), p: new THREE.Vector2(), plane: new THREE.Plane(), at: new THREE.Vector3(), on: null };
  const aimHand = e => { const r = renderer.domElement.getBoundingClientRect(); hand.p.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); hand.ray.setFromCamera(hand.p, cam); if (cam === ortho) hand.ray.ray.origin.addScaledVector(hand.ray.ray.direction, Math.min(0, cam.near)); };
  const grab = e => {
    if (hand.pass) return;
    if (hand.on && person && e.pointerId !== hand.on.id) {   // a second finger: a pinch, not a walk. The person goes back, the first finger joins the view
      const h = hand.on; hand.on = null; person.mesh.position.copy(h.start); person.mesh.updateMatrixWorld(true); reach = null; wake();
      try { stage.releasePointerCapture(h.id); } catch (err) {}
      hand.pass = true; cvs.dispatchEvent(new PointerEvent('pointerdown', { pointerId: h.id, pointerType: e.pointerType, clientX: h.lx, clientY: h.ly, button: 0, buttons: 1, isPrimary: true, bubbles: false })); hand.pass = false;
      return;
    }
    if (!person || hand.on || fingers > 0 || e.button > 0) return;
    aimHand(e);
    const mine = hand.ray.intersectObject(person.mesh, false)[0]; if (!mine) return;
    const others = []; for (const it of items) if (it.visible) for (const m of it.meshes) others.push(m);
    const first = hand.ray.intersectObjects(others, false)[0]; if (first && first.distance < mine.distance) return;
    e.stopPropagation(); e.preventDefault(); el.focus({ preventScroll: true });
    hand.plane.set(new THREE.Vector3(0, 0, 1), -mine.point.z);
    // seen from the side the floor is a line: the figure slides on the upright plane that faces the eye
    const eye = cam.getWorldDirection(new THREE.Vector3());   // the view decides, not this one ray: from the front the ray to a foot leans enough to throw the figure away
    if (Math.abs(eye.z) < 0.2) { const n = eye; n.z = 0; hand.plane.setFromNormalAndCoplanarPoint(n.normalize(), mine.point); }
    hand.on = { id: e.pointerId, x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, from: mine.point.clone(), start: person.mesh.position.clone(), drag: false };
    try { stage.setPointerCapture(e.pointerId); } catch (err) {}
  };
  const walk = e => {
    const h = hand.on; if (!h || h.id !== e.pointerId || !person) return;
    h.lx = e.clientX; h.ly = e.clientY;
    if (!h.drag && Math.hypot(e.clientX - h.x, e.clientY - h.y) <= TAP_PX) return;
    h.drag = true; aimHand(e);
    if (!hand.ray.ray.intersectPlane(hand.plane, hand.at)) return;
    const to = new THREE.Vector2(h.start.x + hand.at.x - h.from.x, h.start.y + hand.at.y - h.from.y);
    if (bbox && !bbox.isEmpty()) { const c = bbox.getCenter(new THREE.Vector3()), s = bbox.getSize(new THREE.Vector3()), m = new THREE.Vector2(c.x, c.y), far = Math.max(s.x, s.y, 1000) * 3; if (to.distanceTo(m) > far) to.sub(m).setLength(far).add(m); }   // never lost on the horizon
    person.put = true; reach = null; person.mesh.position.set(to.x, to.y, h.start.z); person.mesh.updateMatrixWorld(true); wake();
  };
  const letGo = e => {
    const h = hand.on; if (!h || h.id !== e.pointerId) return; hand.on = null;
    if (e.type === 'pointerup' && !h.drag && person) human(true, (person.k + 1) % PEOPLE.length);
  };
  stage.addEventListener('pointerdown', grab, true); stage.addEventListener('pointermove', walk);
  stage.addEventListener('pointerup', letGo); stage.addEventListener('pointercancel', letGo);

  // ---- keys
  function key(k) {
    byHand = null; if (VIEWS[k] || k === '8' || k === 'o') turnedView();
    if (VIEWS[k]) { viewName = VIEWS[k][0]; look(VIEWS[k][1]); rowState(); return true; }
    if (k === '8' || k === 'o') { setOrtho(cam !== ortho); return true; }
    if (k === '9') { setEdges(true, !edgesOnly); return true; }
    if (k === 'e') { setEdges(!showEdges, false); return true; }
    if (k === '0' || k === 'f') { fit(); return true; }
    if (k === 'h' && opts.human !== false) { human(); return true; }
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

  const onBack = () => wake();
  cvs.addEventListener('webglcontextrestored', onBack);   // the iPad may take the graphics away in the background: draw again when it is back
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
    selected: () => sel ? { name: sel.name, id: sel.id, ids: [...sel.ids], list: [...sel.list], step: sel.step } : null,
    /** who is lit with a piece: kin(id => ({ with: [ids], near: [ids] })) */
    kin: fn => { kin = fn; }, raise,
    /** many pieces shown or hidden at once: visible(id => true|false). It ends a selection first, the camera stays */
    visible(fn) { endSel(); cycle = null; setVis(items.map(i => [i, !!fn(i.id)])); },
    /** is the view as the last fit left it (nobody has moved it since)? A page asks before it changes what shows, and frames again only then */
    untouched: () => whole(),
    /** which piece is under each point of the view, on a small grid: { w, h, ids: Int32Array (-1 = nobody) }, first row at the top. One draw */
    seen(cols = 256) { return seen(cols); },
    /** the model's own front, degrees from the world's: keys 1 to 4 and 7 turn with it (a kitchen on a wall that runs at 27 degrees) */
    turn(deg) { turned = deg || 0; caption(); },
    /** the loaded items with their meshes, for a page that measures or pictures them (read only) */
    parts: () => items.map(i => ({ id: i.id, name: i.name, visible: i.visible, group: i.group, meshes: i.meshes, edges: i.edges })),
    items: () => items.map(i => ({ id: i.id, name: i.name, visible: i.visible, color: i.color })),
    bbox: () => bbox && !bbox.isEmpty() ? { min: bbox.min.toArray(), max: bbox.max.toArray() } : null,
    /** frame a box instead of the parts (null = the parts again); the caption keeps measuring the parts */
    fitbox(b) { fitBox = toBox(b); pieceBox = false; fit(); },
    /** frame one item (by name) with the rest still drawn; fitTo(null) frames everything again */
    fitTo(name) {
      const list = refs(name);
      if (!list.length) { fitBox = toBox(opts.fitbox); pieceBox = false; fit(); return; }
      const b = boxAll(list);
      fitBox = b.isEmpty() ? null : b; pieceBox = fitBox ? list.map(i => i.id) : false; fit();
    },
    /** a person beside the model, for scale: human() = the button's tap, human(true|false) */
    human: on => human(on), hasHuman: () => humanOn(),
    ready, el, three: THREE, scene, camera: () => cam,
    /** the current view as a PNG data URL (cravado 0.2: freeze the view and draw on top of it) */
    /** the current view as a PNG data URL. With {width, height} (CSS px) it is rendered at that size, the same camera at the
     *  same scale on screen: what is zoomed in the viewer appears as large, with more around it (cravado 0.2's freeze fills
     *  the drawing board, 2026-10-22 07:59: it used to be the small quarter, cropped and shrunk) */
    snapshot(size) {
      clip(); placeLabels();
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
      dead = true; gen++; round++; cancelAnimationFrame(lifting); if (landed) landed(); cvs.removeEventListener('webglcontextrestored', onBack);
      takeOut(false); cancelAnimationFrame(raf); raf = 0; ro.disconnect(); controls.dispose(); clear();
      el.removeEventListener('keydown', onKey); el.removeEventListener('pointerenter', onEnter); el.removeEventListener('pointerdown', onEnter);
      (flatMats || []).forEach(m => m.dispose()); depthOnly.dispose();
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove(); row.remove(); layersEl.remove(); stage.remove(); el.classList.remove('cv');
    },
  };
  return api;
}

/* postMessage bridge for the iframe case (view.html calls this): the host sends {cravado:'view', n} | {cravado:'fit'} |
   {cravado:'ortho', on} | {cravado:'fitbox', box} | {cravado:'edges', on, only} | {cravado:'show', name, on} | {cravado:'human', on} | {cravado:'load', models} | {cravado:'add', models} | {cravado:'reload', files};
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
    else if (m.cravado === 'human') viewer.human(m.on);
    else if (m.cravado === 'fitbox') viewer.fitbox(m.box || null);
    else if (m.cravado === 'load') viewer.load(m.models || []).then(r => reply({ bbox: viewer.bbox(), failed: r && r.failed }));
    else if (m.cravado === 'reload') viewer.reload(m.files || null).then(r => reply({ bbox: viewer.bbox(), reloaded: r && r.reloaded, failed: r && r.failed }));
    else if (m.cravado === 'select') viewer.select(m.id !== undefined && m.id !== null ? m.id : m.name === undefined ? null : m.name, m.mode === undefined ? 'select' : m.mode, m.quiet);
    else if (m.cravado === 'add') viewer.add(m.models || []).then(r => reply({ bbox: viewer.bbox(), failed: r && r.failed }));
  });
  const host = parent !== window;                     // no host when view.html is opened by itself
  viewer.el.addEventListener('cravado:select', e => { if (host) try { parent.postMessage({ cravado: 'select', ...e.detail }, '*'); } catch (err) {} });
  viewer.el.addEventListener('cravado:ready', e => { if (host) try { parent.postMessage({ cravado: 'ready', ...e.detail }, '*'); } catch (err) {} });
}
