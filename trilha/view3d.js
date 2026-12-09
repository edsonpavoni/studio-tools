/* view3d.js · trilha's 3D view. What is this thing? The board in your hand, turned
   over under the lamp: our FR4, our hand-drawn copper, the real part bodies.

   Mounted by ui.html the first time the 3D view is shown (render3d -> import()).
   - board: trilha's own outline, 1.6 mm FR4, every hole; copper = the drawn strokes
     + the pads, 35 um on the copper face (z = 0). The bare face is z = -1.6.
   - bodies: tscircuit's circuit-json-to-gltf (server.py /parts3d -> parts.glb, MIT).
     Its own board is dropped. Parts with face "copper" sit on the copper face;
     face "bare" parts go under the bare face, leads through the holes: boxes
     mirrored in z, real bodies turned over (a rotation, never a mirror). Order: the /parts3d rank (FORK.md ladder) -> measured
     override (pcb-v3) -> the GLB body -> a box.
   - the flip turns the board over about its vertical axis (as the schematic does).
   - renders on demand only (orbit, resize, flip): nothing runs while you look.
   Frame: PCB mm, z up. glTF (x,y,z) = (-x_pcb, z_pcb, y_pcb), a proper rotation. */

import * as THREE from "./vendor/three.module.min.js";
import { OrbitControls } from "./vendor/OrbitControls.js";
import { GLTFLoader } from "./vendor/GLTFLoader.js";

const THICK = 1.6, CU = 0.035;

/* Measured bodies, per board (project name) and per part. The footprints of The
   Source are pin headers whatever is soldered there (a bent axial resistor, a radial
   can, a standing TO-220), so these honest sizes win over the converter's bodies.
   Keyed by project: two boards may both have a C1. */
const MEASURED = {
  "pcb-v3": {
    JP:{w:24, h:2.6, z:8.5, c:"#4a4440"},  JS:{w:19, h:2.6, z:8.5, c:"#4a4440"},
    JU:{w:11, h:2.6, z:9, c:"#333333"},    PA:{w:16, h:2.6, z:9, c:"#333333"},
    PB:{w:16, h:2.6, z:9, c:"#333333"},    LA:{w:6, h:2.6, z:9, c:"#333333"},
    LB:{w:6, h:2.6, z:9, c:"#333333"},
    QA:{w:10.2, h:4.6, z:16, c:"#66727e"}, QB:{w:10.2, h:4.6, z:16, c:"#66727e"},
    RGA:{w:9.5, h:2.5, z:2.6, c:"#a8763e"}, RGB:{w:9.5, h:2.5, z:2.6, c:"#a8763e"},
    RPA:{w:9.5, h:2.5, z:2.6, c:"#a8763e"}, RPB:{w:9.5, h:2.5, z:2.6, c:"#a8763e"},
    C1:{w:10.5, h:10.5, z:17, c:"#2e3a6e"},
  },
};
const LEGEND = {
  "pcb-v3": [
    ["JP JS",   "#4a4440", "XIAO ESP32-S3 + sockets",      "24 × 18 × 13 mm"],
    ["JU",      "#333333", "USB-C escape, 4 pin",          "11 × 2.6 × 9 mm"],
    ["PA PB",   "#333333", "ToF pod header, 6 pin",        "16 × 2.6 × 9 mm"],
    ["LA LB",   "#333333", "laser header, 2 pin",          "6 × 2.6 × 9 mm"],
    ["QA QB",   "#66727e", "IRLZ44N TO-220, standing",     "10.2 × 4.6 × 16 mm"],
    ["RGA RGB", "#a8763e", "120 Ω axial, bent 7.62", "9.5 × 2.5 × 2.6 mm"],
    ["RPA RPB", "#a8763e", "10 kΩ axial, bent 7.62", "9.5 × 2.5 × 2.6 mm"],
    ["C1",      "#2e3a6e", "330 µF 63 V · square = +", "⌀ 10.5 × 17 mm"],
  ],
};

const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
// the fork's sandbox names the board "the-source-pcb-v3"; the tables keep the live key "pcb-v3"
const measKey = proj => MEASURED[proj] ? proj : String(proj || "").replace(/^the-source-/, "");

/* The ladder (FORK.md, 2026-11-03): where a body comes from, first hit wins. The first four are
   real shapes; tscircuit is drawn from the footprint; box is an honest box. Ranks are words, never hues. */
// composed (module3d, 2026-11-03): a module with no maker model, built from Edson's photos + the few measures it asks
const RANKS = ["studio", "maker", "composed", "kicad", "lcsc", "tscircuit", "box"];
const REAL = ["studio", "maker", "composed", "kicad", "lcsc"];
const DIMS = [["w", "along x"], ["h", "along y"], ["z", "tall"]];
// POST /check-model {card, verdict, note} stores Edson's look on the card; false = localStorage only
const CHECK_ENDPOINT = true;
// the footprint's own box: the size on the board, a guessed height, every number assumed
const footBox = c => ({w: {v: Math.max(c.w || 0, .6), src: "assumed"}, h: {v: Math.max(c.h || 0, .6), src: "assumed"},
                       z: {v: c.kind === "smd" ? 1 : 3, src: "assumed"}});
// a card's box in cravado's words: {w: {v, src, who, at}, …} (a bare number is an assumed value)
function normBox(b, c){
  if (!b || typeof b !== "object") return null;
  const f = footBox(c), out = {};
  for (const [k] of DIMS){
    const x = b[k];
    out[k] = typeof x === "number" ? {v: x, src: "assumed"} : x && isFinite(+x.v) ? {...x, v: +x.v} : f[k];
  }
  return out;
}
/* cravado's trust square (studio/cravado/v2/inspector.js trust(), measure.html): measured = quiet,
   extrapolated / datasheet / high = ok, medium = warn, assumed / estimated / low = bad (it asks). */
const trust = d => !d ? "low" : d.src === "measured" ? "measured"
  : (d.src === "extrapolated" || d.src === "intent" || d.confidence === "high" || (d.src === "datasheet" && !d.confidence)) ? "high"
  : d.confidence === "medium" ? "medium" : "low";

export function mount(canvas){
  const stage = canvas.parentNode;
  /* ---- chrome: labels overlay, flip, caption. Elements only (an instrument). */
  const st = document.createElement("style");
  st.textContent = `
  #v3over{position:absolute;inset:0;pointer-events:none;z-index:4;overflow:hidden;display:none}
  #v3over .lb{position:absolute;transform:translate(-50%,-100%);font:var(--fs-label) var(--mono);color:var(--fg);
    letter-spacing:.04em;white-space:nowrap;padding-bottom:4px;transition:opacity var(--t) var(--ease)}
  #v3over .lb.far{opacity:.35}
  #v3over .lb .v{display:block;text-align:center;color:var(--quiet);letter-spacing:.02em}
  #v3over .lb.sel{color:var(--accent)} #v3over .lb.sel .v{color:var(--accent)}
  /* pin 1 = a square, the silkscreen's own word for it, with the 1 beside it */
  #v3over .p1{position:absolute;width:6px;height:6px;margin:-4px 0 0 -4px;
    background:var(--fg);border:1px solid var(--bg);transition:opacity var(--t) var(--ease)}
  #v3over .p1::after{content:"1";position:absolute;left:9px;top:-5px;font:var(--fs-label) var(--mono);color:var(--quiet);
    text-shadow:0 0 3px var(--bg)}
  /* polarity: + − on the cans, A K on the diodes, G D S on the MOSFETs; haloed, never boxed */
  #v3over .mk{position:absolute;transform:translate(-50%,-50%);font:var(--fs-meta) var(--mono);color:var(--fg);
    text-shadow:0 0 3px var(--bg),0 0 3px var(--bg);white-space:nowrap;transition:opacity var(--t) var(--ease)}
  #v3over .far,#v3over .p1.far,#v3over .mk.far{opacity:.35}
  #v3over.noinfo .lb:not(.sel),#v3over.noinfo .p1,#v3over.noinfo .mk{display:none!important}
  /* the panel (#p3dBody, ui.html's right column): since 2026-10-22 it uses ui.html's one inspector
     vocabulary (.sect .lab .row .switch) and the panel scrolls as a whole; the r3/plist rules below are dead */
  #p3dBody{display:flex;flex-direction:column;flex:none}
  #p3dBody .bodies{font:var(--fs-label)/1.6 var(--mono);color:var(--quiet)}
  #p3dBody .why{font:var(--fs-label)/1.5 var(--mono);color:var(--faint);margin-top:6px}
  #p3dBody .why b{font-weight:400;color:var(--quiet)}
  #p3dBody .r3{display:flex;align-items:center;gap:10px;min-height:44px;border-bottom:1px solid var(--rule);
    font:var(--fs-meta) var(--mono);color:var(--quiet);cursor:pointer;padding:0 2px;-webkit-user-select:none;user-select:none}
  #p3dBody .r3:active{opacity:.6}
  #p3dBody .r3 span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
  #p3dBody .r3 .nm,#p3dBody .r3 .hd{flex:none}
  #p3dBody .r3 .nm{color:var(--fg)} #p3dBody .r3.sel .nm{color:var(--accent)}
  #p3dBody .r3 .hd{margin-left:auto;color:var(--faint);font-size:var(--fs-label)}
  #p3dBody .r3 svg{width:18px;height:18px;flex:none;stroke:currentColor;fill:none}
  #p3dBody .plist{overflow-y:auto;-webkit-overflow-scrolling:touch;touch-action:pan-y;flex:1;min-height:0;padding-bottom:16px}
  #p3dBody .sect.grow{flex:1;min-height:0;display:flex;flex-direction:column;border-bottom:0}
  #v3flip{position:absolute;left:14px;bottom:10px;z-index:6;display:none;align-items:center;gap:4px}
  #v3flip span{font:var(--fs-label) var(--mono);letter-spacing:.04em;color:var(--quiet);white-space:nowrap;min-height:44px;display:flex;align-items:center;padding-right:8px}   /* a state, so lowercase (jeitinho vow 4; UI review 2026-10-22) */
  #v3cap{position:absolute;left:14px;top:12px;z-index:5;display:none;font:var(--fs-label)/1.6 var(--mono);
    color:var(--faint);pointer-events:none;max-width:60%}
  #v3cap b{font-weight:400;color:var(--quiet)}
  /* the measured bodies, under the caption: values, no box. Narrow: the caption's count is enough */
  #v3leg{display:grid;grid-template-columns:8px auto auto auto;column-gap:10px;margin-top:8px;align-items:baseline}
  #v3leg i{width:7px;height:7px;border-radius:50%;align-self:center}
  #v3leg b{color:var(--quiet)}
  #v3cap.narrow #v3leg{display:none}
  /* the fork (2026-11-03): the photo beside the model, the dims in cravado's words */
  #p3dBody .row.dim{opacity:.4}
  #p3dBody figure.ph{margin:0 0 4px}
  #p3dBody figure.ph img{display:block;width:100%;max-height:220px;object-fit:contain;background:var(--surface);border:1px solid var(--rule)}
  #p3dBody figure.ph figcaption{font:var(--fs-label)/1.45 var(--mono);color:var(--faint);margin-top:6px}
  #p3dBody .row.dim3{grid-template-columns:8px 64px minmax(0,1fr) auto;column-gap:10px}
  #p3dBody .row.dim3 .sub{grid-column:3/-1}
  #p3dBody .row.dim3 .dk{font:var(--fs-meta)/1.3 var(--mono);color:var(--fg)}
  #p3dBody .row.dim3 .dk em{font-style:normal;color:var(--faint);font-size:var(--fs-label);margin-left:6px}
  #p3dBody .row.dim3 .f{height:var(--hit)}
  #p3dBody .row.dim3 .sw{font:var(--fs-label)/1.3 var(--mono);color:var(--quiet);text-align:right;white-space:nowrap}
  #p3dBody .sq{width:8px;height:8px;display:inline-block;background:var(--faint)}
  #p3dBody .sq.measured{background:var(--quiet)} #p3dBody .sq.high{background:var(--ok)}
  #p3dBody .sq.medium{background:var(--warn)} #p3dBody .sq.low{background:var(--bad)}
  #p3dBody .row .v a{color:var(--fg);text-decoration:none;border-bottom:1px solid var(--rule-strong)}
  #p3dBody .row.dim3.tap{grid-template-columns:8px minmax(0,1fr) auto auto;cursor:pointer}
  #p3dBody .row.dim3.tap .dk{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  #p3dBody .row.dim3.tap:active{opacity:.6}
  #p3dBody .row.dim3 .val{font:var(--fs-meta) var(--mono);color:var(--fg);font-variant-numeric:tabular-nums;align-self:center}
  #p3dBody .row.dim3.open .dk{color:var(--accent)}
  /* MEASURE SHEET (2026-11-03): cravado's measure screen, beside the inspector. What is it? the bench where one
     number is asked at a time: one drawing with one dimension lit (cravado's own engine), the question, where the
     caliper goes, the keypad. A sheet over the stage's right edge, nigredo, hairlines, 44 px under a finger. */
  #v3sheet{position:absolute;top:0;right:0;bottom:0;width:min(420px,52%);z-index:8;background:var(--bg);border-left:1px solid var(--rule);
    display:none;flex-direction:column;overflow-y:auto;-webkit-overflow-scrolling:touch;touch-action:pan-y;overscroll-behavior:contain}
  #v3sheet.on{display:flex}
  #v3sheet>*{flex:none}
  #v3sheet .hd{display:flex;align-items:center;gap:10px;padding:4px 6px 0 16px;border-bottom:1px solid var(--rule);min-height:var(--hit)}
  #v3sheet .hd .ttl{font:400 var(--fs-label)/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--quiet);flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  #v3sheet .hd .ttl b{font-weight:400;color:var(--accent);letter-spacing:.04em;text-transform:none;font-family:var(--mono)}
  #v3sheet .hd button{min-width:var(--hit);min-height:var(--hit)}
  #v3sheet .hd svg{width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:1.5}
  #v3sheet .dots{display:flex;gap:4px;padding:10px 16px 0}
  #v3sheet .dots button{flex:1 1 0;min-width:0;height:var(--hit);border:1px solid var(--rule);color:var(--faint);padding:0;font:var(--fs-label) var(--mono);letter-spacing:.06em}
  #v3sheet .dots button.done{color:var(--quiet);border-color:var(--rule-strong)}
  #v3sheet .dots button.on{color:var(--fg);border-color:var(--fg)}
  #v3sheet .body{padding:12px 16px 20px}
  #v3sheet .fig{position:relative;aspect-ratio:1/1;width:100%;overflow:hidden;border:1px solid var(--rule);cursor:pointer}
  #v3sheet .fig svg.dwg,#v3sheet .fig iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
  #v3sheet .fig .sw{position:absolute;right:6px;top:6px;display:flex;gap:4px}
  #v3sheet .fig .sw button{min-height:var(--hit);min-width:var(--hit);background:var(--bg);font:var(--fs-label) var(--mono);letter-spacing:.04em;text-transform:lowercase;color:var(--quiet);border:1px solid var(--rule)}
  #v3sheet .fig .sw button.on{color:var(--fg);border-color:var(--fg)}
  #v3sheet .fig .none{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:var(--fs-label) var(--mono);color:var(--faint)}
  /* cravado's drawing classes (measure.html .dwg, copied as written so the drawings look the same) */
  .dwg line,.dwg rect,.dwg circle{fill:none;stroke:var(--fg);stroke-width:1;vector-effect:non-scaling-stroke}
  .dwg .q{stroke:var(--quiet)} .dwg .hid{stroke:var(--quiet);stroke-dasharray:4 3} .dwg .cl{stroke:var(--faint);stroke-dasharray:9 3 2 3}
  .dwg .dim{stroke:var(--quiet)} .dwg .lit{stroke:var(--accent);stroke-width:1.4}
  .dwg text{font:10px var(--mono);fill:var(--quiet);letter-spacing:.04em;stroke:none !important}
  .dwg text.lit{fill:var(--accent);font-size:12px} .dwg text.q{fill:var(--faint);font-size:9px} .dwg text.cap{fill:var(--faint);font-size:9px;letter-spacing:.08em}
  #v3sheet .code{font:var(--fs-label) var(--mono);color:var(--quiet);margin-top:14px;letter-spacing:.04em}
  #v3sheet .title{font:400 var(--fs-body)/1.35 var(--serif);color:var(--fg);margin:4px 0 6px}
  #v3sheet .kv3{display:grid;grid-template-columns:64px 1fr;gap:6px 12px;font-size:var(--fs-meta);margin-top:10px}
  #v3sheet .kv3 .k{font:400 var(--fs-label)/1.6 var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--faint)}
  #v3sheet .kv3 .v{color:var(--quiet);line-height:1.4}
  #v3sheet .kv3 .v .sq{margin-right:6px;vertical-align:1px}
  #v3sheet .sq{width:8px;height:8px;display:inline-block;background:var(--faint)}
  #v3sheet .sq.measured{background:var(--quiet)} #v3sheet .sq.high{background:var(--ok)}
  #v3sheet .sq.medium{background:var(--warn)} #v3sheet .sq.low{background:var(--bad)}
  #v3sheet .inp{display:flex;align-items:center;min-height:var(--hit);border:1px solid var(--fg);padding:0 14px;gap:12px;margin-top:16px}
  #v3sheet .inp .l{flex:1;color:var(--quiet);font-size:var(--fs-meta);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  #v3sheet .inp .val{font-family:var(--mono);font-size:var(--fs-name);min-width:90px;text-align:right;font-variant-numeric:tabular-nums}
  #v3sheet .inp .val.empty{color:var(--faint)}
  #v3sheet .inp .unit{color:var(--faint);font-size:var(--fs-label)}
  #v3sheet .inp .pm{min-width:var(--hit);height:var(--hit);margin-left:-14px;border:0;border-right:1px solid var(--rule);font:var(--fs-body) var(--mono);color:var(--quiet)}
  #v3sheet .pad{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:12px}
  #v3sheet .pad button{width:100%;height:52px;font:var(--fs-name) var(--mono);letter-spacing:0;text-transform:none;color:var(--fg);border:1px solid var(--rule)}
  #v3sheet .pad button.k{color:var(--quiet);font-size:var(--fs-meta)}
  #v3sheet .note{margin-top:12px}
  #v3sheet .note input{-webkit-user-select:text;user-select:text}
  #v3sheet .acts3{display:grid;grid-template-columns:1fr 1fr 2fr;gap:6px;margin:12px 0 6px}
  #v3sheet .acts3 button{width:100%;height:var(--hit);border:1px solid var(--rule);color:var(--quiet)}
  #v3sheet .acts3 button.go{color:var(--fg);border-color:var(--quiet)}
  #v3sheet .acts3 button:disabled{color:var(--faint);border-color:var(--rule);cursor:default}
  #v3sheet .said{font:var(--fs-label)/1.5 var(--mono);color:var(--faint);min-height:18px;letter-spacing:.02em}
  #v3sheet .said.busy{color:var(--busy)} #v3sheet .said.bad{color:var(--bad)} #v3sheet .said.ok{color:var(--ok)}`;
  document.head.appendChild(st);
  const over = document.createElement("div"); over.id = "v3over"; stage.appendChild(over);
  const flipW = document.createElement("div"); flipW.id = "v3flip";
  flipW.innerHTML = `<button title="Turn the board over"><svg><use href="#i-flip"/></svg></button><span>copper face</span>`;
  stage.appendChild(flipW);
  const cap = document.createElement("div"); cap.id = "v3cap"; stage.appendChild(cap);
  const sheetEl = document.createElement("div"); sheetEl.id = "v3sheet"; stage.appendChild(sheetEl);
  const flipTag = flipW.querySelector("span");
  /* the panel: ui.html owns #panel3d and its Info toggle; this module fills #p3dBody.
     Looked up on use, so a page that is being rebuilt around us never breaks the view. */
  const infoCb = () => document.getElementById("info3dB");
  const infoOn = () => { const b = infoCb(); return !b || b.checked; };
  const paintInfo = () => over.classList.toggle("noinfo", !infoOn());
  document.addEventListener("change", e => {
    if (e.target && e.target.id === "info3dB"){ paintInfo(); requestRender(); }
  });
  let selName = null;              // the part lit in aurum; the camera never moves for it
  let lastBuild = null;            // what the panel lists: [{c, rank, P, dims, why, unchecked, holder, src}]
  let lastState = null, lastCounts = null;   // the last show() (a measure rebuilds with it) and its rank counts
  const localDims = new Map();     // part -> {w|h|z: {v, src: "measured", pending}}: Edson's numbers, shown before cravado has them
  // the 3D chrome lives and dies with the canvas, whoever toggles it
  const syncShown = () => {
    const on = canvas.style.display === "block";
    over.style.display = cap.style.display = on ? "block" : "none";
    if (!on && sheet.part) closeSheet();
    flipW.style.display = on ? "flex" : "none";
    if (on && flipped){            // each visit starts copper face up, as the schematic does
      flipped = false; flipA = 0; paintFlip(); placeRoot();
    }
    paintInfo();
    if (on) requestRender();
  };
  new MutationObserver(syncShown).observe(canvas, {attributes: true, attributeFilter: ["style"]});

  /* ---- three ---- */
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(css("--bg") || "#000");
  const camera = new THREE.PerspectiveCamera(30, 1, 0.5, 4000);
  camera.up.set(0, 0, 1);
  scene.add(new THREE.HemisphereLight(0xf2ece0, 0x2a2420, 1.6));
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(-40, -60, 120); scene.add(key);
  const rim = new THREE.DirectionalLight(0xffffff, 0.6); rim.position.set(60, 80, -60); scene.add(rim);

  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = false;            // damping needs a frame loop; this view sleeps
  controls.screenSpacePanning = true;
  controls.addEventListener("change", () => requestRender());

  // tap a part in 3D = pick it (same as its row in the list). A tap is a press that barely
  // moves and lets go quickly; anything longer is the orbit/pan the controls already own.
  // Tapping empty space lets the selection go. (Edson, 2026-11-03: "when I tap a component nothing opens")
  const ray = new THREE.Raycaster(), tapAt = {x: 0, y: 0, t: 0, id: null};
  canvas.addEventListener("pointerdown", e => { if (e.isPrimary) Object.assign(tapAt, {x: e.clientX, y: e.clientY, t: performance.now(), id: e.pointerId}); });
  canvas.addEventListener("pointerup", e => {
    if (e.pointerId !== tapAt.id || Math.hypot(e.clientX - tapAt.x, e.clientY - tapAt.y) > 8 || performance.now() - tapAt.t > 450) return;
    const r = canvas.getBoundingClientRect();
    ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
    const hits = ray.intersectObject(partsObj, true);
    for (const h of hits){
      for (let o = h.object; o && o !== partsObj; o = o.parent){
        const b = (lastBuild || []).find(x => x.holder === o);
        if (b){ if (selName !== b.c.name) select(b.c.name); return; }
      }
    }
    if (selName) select(selName);           // empty space: let go
  });

  const root = new THREE.Group();            // the board in your hand; the flip turns this
  scene.add(root);
  let boardObj = null, copperObj = null, partsObj = new THREE.Group();
  root.add(partsObj);

  let pending = false;
  function requestRender(){
    if (pending) return; pending = true;
    requestAnimationFrame(() => { pending = false; frame(); });
  }
  function resize(){
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return false;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
    cap.classList.toggle("narrow", w < 900);
    return true;
  }
  new ResizeObserver(() => { if (resize()) requestRender(); }).observe(canvas);

  /* ---- flip: turn the board over about its vertical axis, animated, on demand ---- */
  let flipped = false, flipA = 0, flipAnim = null;
  // the label is part of the target: tapping the words turns the board too
  flipTag.style.cursor = "pointer";
  flipTag.onclick = () => flipW.querySelector("button").click();
  function paintFlip(){
    flipTag.textContent = flipped ? "bare face" : "copper face";
    const r = document.querySelector("#p3dBody .flipRow");
    if (r) r.classList.toggle("on", flipped);
  }
  flipW.querySelector("button").onclick = () => {
    flipped = !flipped;
    paintFlip();
    const a0 = flipA, a1 = flipped ? Math.PI : 0, t0 = performance.now(), T = 420;
    if (flipAnim) cancelAnimationFrame(flipAnim);
    const step = now => {
      const u = Math.min(1, (now - t0) / T), e = u < .5 ? 2*u*u : 1 - Math.pow(-2*u + 2, 2) / 2;
      flipA = a0 + (a1 - a0) * e; placeRoot(); frame();
      flipAnim = u < 1 ? requestAnimationFrame(step) : null;
    };
    flipAnim = requestAnimationFrame(step);
  };
  let centre = new THREE.Vector3();
  function placeRoot(){
    // rotate about the vertical (y) axis through the board's centre
    root.matrixAutoUpdate = false;
    const m = new THREE.Matrix4().makeTranslation(centre.x, centre.y, -THICK/2)
      .multiply(new THREE.Matrix4().makeRotationY(flipA))
      .multiply(new THREE.Matrix4().makeTranslation(-centre.x, -centre.y, THICK/2));
    root.matrix.copy(m); root.matrixWorldNeedsUpdate = true;
  }

  /* ---- parts.glb, once per page per build ---- */
  let glbState = null;     // a promise of {parts: Map(name -> Object3D in pcb frame), topZ, note, drills}
  function loadParts(){
    // one load per page: show() can be called again (a view switch, the panel hidden) before the
    // first load answers, and a second fetch would also end the busy sign while the first still runs
    if (glbState) return glbState;
    // the page's loading sign while the bodies are built and fetched (the first open of a board builds them)
    if (window.trilhaBusy) window.trilhaBusy("parts3d", "building the 3D bodies");
    return (glbState = loadPartsRun().finally(() => { if (window.trilhaUnbusy) window.trilhaUnbusy("parts3d"); }));
  }
  async function loadPartsRun(){
    let info = {ok: false, note: "server gave no answer", drills: []};
    try { info = await (await fetch("/parts3d")).json(); } catch (e) { info.note = String(e); }
    const parts = new Map(); let topZ = 0.7, note = info.note;
    if (info.ok && info.glb){
      try {
        const g = await new GLTFLoader().loadAsync(info.glb);
        // glTF -> PCB: x = -xg, y = zg, z = yg
        const M = new THREE.Matrix4().set(-1,0,0,0, 0,0,1,0, 0,1,0,0, 0,0,0,1);
        const holder = new THREE.Group(); holder.matrixAutoUpdate = false; holder.matrix.copy(M);
        holder.add(g.scene); holder.updateMatrixWorld(true);
        const kids = [...g.scene.children];
        for (const n of kids){
          const ts = n.userData && n.userData.tscircuit;
          if (!ts){             // tscircuit's own board: read its top face, then drop it
            const bb = new THREE.Box3().setFromObject(n);
            if (bb.max.z > 0 && bb.max.z < 5) topZ = bb.max.z;
            continue;
          }
          const p = new THREE.Group();          // pcb frame, world == holder frame
          p.attach(n);
          parts.set(ts.componentName || n.name, p);
        }
      } catch (e){ note = "parts.glb did not load: " + e.message; info.ok = false; }
    }
    // meta: the /parts3d `parts` map (FORK.md: rank, card, source, licence, checked, why, box, asks);
    // null on a server that does not send it yet, and then the view behaves as before the fork
    const meta = info.parts && typeof info.parts === "object" ? info.parts : null;
    return {parts, topZ, note, ok: info.ok && parts.size > 0, drills: info.drills || [], meta};
  }

  /* ---- geometry helpers: flat copper as one triangle soup ---- */
  function soup(){
    const pos = [];
    return {
      pos,
      tri(a, b, c){ pos.push(a[0],a[1],0, b[0],b[1],0, c[0],c[1],0); },
      disc(x, y, r, n = 16){
        for (let i = 0; i < n; i++){
          const a0 = i*2*Math.PI/n, a1 = (i+1)*2*Math.PI/n;
          this.tri([x,y], [x+r*Math.cos(a0), y+r*Math.sin(a0)], [x+r*Math.cos(a1), y+r*Math.sin(a1)]);
        }
      },
      ring(x, y, r0, r1, n = 24){
        for (let i = 0; i < n; i++){
          const a0 = i*2*Math.PI/n, a1 = (i+1)*2*Math.PI/n;
          const o0 = [x+r1*Math.cos(a0), y+r1*Math.sin(a0)], o1 = [x+r1*Math.cos(a1), y+r1*Math.sin(a1)];
          const i0 = [x+r0*Math.cos(a0), y+r0*Math.sin(a0)], i1 = [x+r0*Math.cos(a1), y+r0*Math.sin(a1)];
          this.tri(i0, o0, o1); this.tri(i0, o1, i1);
        }
      },
      shape(contour, holes){
        const idx = THREE.ShapeUtils.triangulateShape(contour.map(p=>new THREE.Vector2(p[0],p[1])),
          holes.map(h => h.map(p=>new THREE.Vector2(p[0],p[1]))));
        const all = contour.concat(...holes);
        for (const [a,b,c] of idx) this.tri(all[a], all[b], all[c]);
      },
      seg(a, b, hw){
        const dx = b[0]-a[0], dy = b[1]-a[1], L = Math.hypot(dx, dy) || 1;
        const nx = -dy/L*hw, ny = dx/L*hw;
        const p0 = [a[0]+nx,a[1]+ny], p1 = [b[0]+nx,b[1]+ny], p2 = [b[0]-nx,b[1]-ny], p3 = [a[0]-nx,a[1]-ny];
        this.tri(p0, p1, p2); this.tri(p0, p2, p3);
      },
    };
  }
  const circ = (x, y, r, n = 24) => Array.from({length: n}, (_, i) =>
    [x + r*Math.cos(-i*2*Math.PI/n), y + r*Math.sin(-i*2*Math.PI/n)]);   // clockwise: a hole

  const disposeMat = m => { for (const x of [].concat(m || [])) x.dispose && x.dispose(); };
  // board and copper are rebuilt on every show(): their geometry AND materials are ours to free
  function freeGlb(G){
    for (const p of (G && G.parts ? G.parts.values() : [])) p.traverse(m => {
      if (m.geometry) m.geometry.dispose();
      for (const x of [].concat(m.material || [])){ if (x.map) x.map.dispose(); x.dispose && x.dispose(); }
    });
  }
  function disposeObj(o){ if (!o) return; o.traverse(m => { if (m.geometry) m.geometry.dispose(); disposeMat(m.material); }); o.parent && o.parent.remove(o); }

  /* ---- build the scene from the drawing ---- */
  let lastFitKey = null, labels = [], marks = [];
  async function show(s){
    lastState = s;
    const {B, strokes, moves, outline, holes} = s;
    const proj = B.project || "";
    const G = await loadParts();
    const drillAt = new Map(G.drills.map(d => [d.x.toFixed(2) + "," + d.y.toFixed(2), d.d]));
    const drillOf = p => p.smd ? 0 : (drillAt.get((p.bx ?? p.x).toFixed(2) + "," + (p.by ?? p.y).toFixed(2)) || Math.max(0.6, p.d * 0.55));

    // board: outline extruded 1.6, holes cut (free holes + every plated hole, moved with its part)
    disposeObj(boardObj); disposeObj(copperObj);
    let ol = outline.slice();
    if (THREE.ShapeUtils.isClockWise(ol.map(p => new THREE.Vector2(p[0], p[1])))) ol.reverse();
    const shape = new THREE.Shape(ol.map(p => new THREE.Vector2(p[0], p[1])));
    for (const h of holes) shape.holes.push(new THREE.Path().absarc(h.x, h.y, h.d/2, 0, Math.PI*2, true));
    for (const p of B.pads){ const d = drillOf(p); if (d) shape.holes.push(new THREE.Path().absarc(p.x, p.y, d/2, 0, Math.PI*2, true)); }
    const bg = new THREE.ExtrudeGeometry(shape, {depth: THICK, bevelEnabled: false, curveSegments: 20});
    bg.translate(0, 0, -THICK);
    boardObj = new THREE.Mesh(bg, [
      new THREE.MeshStandardMaterial({color: 0x8a7350, roughness: .85, metalness: 0}),   // faces: FR4, yellowed
      new THREE.MeshStandardMaterial({color: 0x5c4a33, roughness: .9, metalness: 0}),    // sides
    ]);
    root.add(boardObj);

    // copper on the copper face: the drawn strokes and the pads, nothing else (the laser clears the rest)
    const S = soup();
    let clipped = null;     // the server's one clip: copper exactly inside the outline, outside the free holes
    try {
      const r = await fetch("/clip", {method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({outline, holes: holes.map(h => ({x: h.x, y: h.y, d: h.d})), strokes: strokes.map(st => ({pts: st.pts, w: st.w}))})});
      const j = await r.json();
      if (j.ok) clipped = j.polys;
    } catch (e) { clipped = null; }
    if (clipped){
      for (const pl of clipped) S.shape(pl.ext, pl.holes);
    } else for (const st of strokes){          // no server: the old, unclipped way
      const pts = st.pts || [], hw = (st.w || 0.5) / 2;
      if (!pts.length) continue;
      for (let i = 0; i < pts.length; i++){
        S.disc(pts[i][0], pts[i][1], hw, 12);
        if (i) S.seg(pts[i-1], pts[i], hw);
      }
    }
    for (const p of B.pads){
      const d = drillOf(p);
      if (p.shape === "rect"){
        const w = (p.pad_w || p.d)/2, h = (p.pad_h || p.d)/2;
        const r = [[p.x-w,p.y-h],[p.x+w,p.y-h],[p.x+w,p.y+h],[p.x-w,p.y+h]];
        S.shape(r, d ? [circ(p.x, p.y, d/2)] : []);
      } else if (d) S.ring(p.x, p.y, d/2, p.d/2);
      else S.disc(p.x, p.y, p.d/2, 20);
    }
    const cg = new THREE.BufferGeometry();
    cg.setAttribute("position", new THREE.Float32BufferAttribute(S.pos, 3));
    cg.computeVertexNormals();
    copperObj = new THREE.Mesh(cg, new THREE.MeshStandardMaterial({
      color: new THREE.Color(css("--cu") || "#D0865A"), metalness: .55, roughness: .38, side: THREE.DoubleSide}));
    copperObj.position.z = CU;
    root.add(copperObj);

    // parts
    for (const ch of [...partsObj.children]){      // boxes are ours to free; GLB clones share geometry
      ch.traverse(m => { if (m.userData.own){ if (m.geometry) m.geometry.dispose(); disposeMat(m.material); } });
      partsObj.remove(ch);
    }
    const meas = MEASURED[measKey(proj)] || {};
    const count = Object.fromEntries(RANKS.map(r => [r, 0]));
    let nUnchecked = 0;
    labels = []; marks = [];
    const build = [];
    const compOf = p => p.comp || p.name.split(".")[0];
    const pin1 = new Map(B.pads.filter(p => /\.pin1$|\.1$/.test(p.name)).map(p => [compOf(p), p]));
    const padsOf = new Map();
    for (const p of B.pads){ const k = compOf(p); if (!padsOf.has(k)) padsOf.set(k, []); padsOf.get(k).push(p); }
    const sg = B.signals || {}, POL = sg.polarity || {}, PINS = sg.pins || {};
    function turnOver(c, glb){
      const pp = padsOf.get(c.name) || [];
      const px = p => p.bx ?? p.x, py = p => p.by ?? p.y;
      const cx = pp.length ? pp.reduce((a, p) => a + px(p), 0)/pp.length : (c.bx ?? c.x);
      const cy = pp.length ? pp.reduce((a, p) => a + py(p), 0)/pp.length : (c.by ?? c.y);
      const p1 = pin1.get(c.name);
      const bb = new THREE.Box3().setFromObject(glb);
      const longX = (bb.max.x - bb.min.x) >= (bb.max.y - bb.min.y);
      // about x: y -> 2cy - y; about y: x -> 2cx - x
      const dX = p1 ? Math.abs(py(p1) - cy) : 0, dY = p1 ? Math.abs(px(p1) - cx) : 0;
      const aboutX = Math.abs(dX - dY) > 0.3 ? dX < dY : longX;
      return new THREE.Matrix4().makeTranslation(0, 0, -THICK)
        .multiply(new THREE.Matrix4().makeTranslation(cx, cy, 0))
        .multiply(aboutX ? new THREE.Matrix4().makeRotationX(Math.PI) : new THREE.Matrix4().makeRotationY(Math.PI))
        .multiply(new THREE.Matrix4().makeTranslation(-cx, -cy, -G.topZ));
    }
    for (const c of (B.comps || [])){
      const bare = c.face === "bare";
      const m = moves[c.name] || [0, 0, 0];
      const holder = new THREE.Group(); holder.matrixAutoUpdate = false;
      // copper: lift onto the copper. bare: mirror through the board, body under the bare face.
      // a move may carry a rotation (the placer): about the part's design centre, before the shift
      const cx = c.bx ?? c.x, cy = c.by ?? c.y;
      const T = new THREE.Matrix4().makeTranslation(m[0], m[1], 0);
      if (m[2]) T.multiply(new THREE.Matrix4().makeTranslation(cx, cy, 0)).multiply(new THREE.Matrix4().makeRotationZ(m[2]*Math.PI/180)).multiply(new THREE.Matrix4().makeTranslation(-cx, -cy, 0));
      /* the rank (FORK.md ladder). With the server's `parts` map: its rank, except that a claimed
         model the GLB does not carry is shown as the box it really is. Without it (a server from
         before the fork): the pcb-v3 MEASURED table is a box with measured dims, a GLB body is
         tscircuit, the rest a footprint box with assumed dims. */
      const P = G.meta ? (G.meta[c.name] || null) : null;
      const md = c.kind === "tht" || c.kind === "mixed" ? meas[c.name] : null;
      const glbBody = G.parts.get(c.name);
      const mdDims = md ? {w: {v: md.w, src: "measured", who: "pcb-v3 table"}, h: {v: md.h, src: "measured", who: "pcb-v3 table"},
                           z: {v: md.z, src: "measured", who: "pcb-v3 table"}} : null;
      let rank, dims = null, why = "";
      const realModel = P && REAL.includes(P.rank) && glbBody;
      const pBox = P && normBox(P.box, c);
      const pMeasured = pBox && DIMS.some(([k]) => pBox[k].src === "measured");
      if (md && !realModel && !pMeasured){
        // pcb-v3: a header footprint carries a bent resistor, a can, a TO-220; the measured table
        // beats the converter's header body and the server's assumed footprint box
        rank = "box"; dims = mdDims; why = "measured: the footprint is a header, the part is not";
      } else if (P && RANKS.includes(P.rank)){
        dims = pBox || mdDims;
        if (P.rank === "box" || P.rank === "tscircuit" && !glbBody){ rank = "box"; dims = dims || footBox(c); }
        else if (glbBody) rank = P.rank;
        else { rank = "box"; dims = dims || footBox(c); why = `${P.rank} model not in parts.glb: a box until it loads`; }
        why = why || P.why || "";
      } else if (md){ rank = "box"; dims = mdDims; why = "measured: the footprint is a header, the part is not"; }
      else if (glbBody) rank = "tscircuit";
      else { rank = "box"; dims = footBox(c);
        why = G.ok ? `no body in parts.glb for ${c.ftype || "this footprint"}` : (G.note || "no part bodies"); }
      // Edson's numbers typed here win at once (the ask is on its way to cravado)
      const lo = localDims.get(c.name);
      if (lo && dims) dims = {...dims, ...lo};
      const glb = rank !== "box" && glbBody;
      count[rank]++;
      const unchecked = !!P && P.checked === false && rank !== "box";
      if (unchecked) nUnchecked++;
      let obj;
      if (!glb){
        const bd = {w: Math.max(dims.w.v, .3), h: Math.max(dims.h.v, .3), z: Math.max(dims.z.v, .2), c: md ? md.c : "#5a5a5a"};
        // c.w × c.h is the part's DESIGN box on the board's axes (tscircuit's pcb_component width/height
        // already include its rotation: pcb-v3 C1 at 90° is 1.5 × 6.5 with its pads stacked in y), so a box
        // takes no rotation of its own beyond lying its long side along c's; T adds the move's turn.
        // (It used to take the design rotation too: a 90° part's box came out across its pads.)
        // The server knows better when it says so (Agent A, 2026-11-03): box_at = where the body really
        // sits (a module's outline centre, not its pads' centre), box_rot = the footprint's turn, w along its x.
        const at = P && Array.isArray(P.box_at) && P.box_at.length >= 2 && isFinite(+P.box_at[0]) && isFinite(+P.box_at[1]);
        const rot = at ? (+P.box_rot || 0) : (bd.w >= bd.h) === (c.w >= c.h) ? 0 : 90;
        const g = new THREE.BoxGeometry(bd.w, bd.h, bd.z); g.translate(0, 0, bd.z/2);
        obj = new THREE.Mesh(g, new THREE.MeshStandardMaterial({color: bd.c, roughness: .7}));
        obj.userData.own = true;
        if (at) obj.position.set(+P.box_at[0], +P.box_at[1], 0); else obj.position.set(c.bx ?? c.x, c.by ?? c.y, 0);
        obj.rotation.z = rot * Math.PI/180;
        const w = new THREE.Group(); w.add(obj); obj = w;
        holder.matrix.copy(T).multiply(bare
          ? new THREE.Matrix4().makeTranslation(0, 0, -THICK).multiply(new THREE.Matrix4().makeScale(1, 1, -1))
          : new THREE.Matrix4().makeTranslation(0, 0, CU));
      } else {
        obj = glb.clone();
        // A real body on the bare face is TURNED over, never mirrored (a scale(1,1,-1) makes a XIAO
        // mirror-handed): 180° about an axis in the board plane through the pads' centre. The axis is the
        // one that moves pin 1 least; on a tie (a square DIP) the body's long axis, so its ends stay its
        // ends (the XIAO's USB-C stays at the pin-1 end). Where the footprint was drawn as the module's own
        // top view, the leads then land on the mirrored pads: that is the drawing's handedness, shown true.
        holder.matrix.copy(T).multiply(bare ? turnOver(c, glb) : new THREE.Matrix4().makeTranslation(0, 0, CU - G.topZ));
      }
      holder.add(obj);
      partsObj.add(holder);
      build.push({c, rank, P, dims, why, unchecked, holder, src: rank});

      // polarity marks: signals.polarity first (+ −), then a diode's pad names (A K),
      // then a MOSFET's pin functions (G D S). A sign shared by several pads is one mark
      // at their middle. Each sits just outside its pads, along the axis they lie on.
      const pp = padsOf.get(c.name) || [], groups = new Map();
      const isDiode = /diode/i.test(c.ftype || "") || /^D/.test(c.name);
      for (const p of pp){
        let s = POL[p.name];
        if (!s && isDiode) s = /anode$/i.test(p.name) ? "A" : /cathode$/i.test(p.name) ? "K" : null;
        if (!s && /^[GDS]$/.test(PINS[p.name] || "")) s = PINS[p.name];
        if (!s) continue;
        if (!groups.has(s)) groups.set(s, []);
        groups.get(s).push(p);
      }
      const p1 = pin1.get(c.name);
      const p1Signed = p1 && (POL[p1.name] || (isDiode && /anode$|cathode$/i.test(p1.name)));
      for (const [s, g] of groups){
        const gx = g.reduce((a, p) => a + p.x, 0)/g.length, gy = g.reduce((a, p) => a + p.y, 0)/g.length;
        const ring = Math.max(...g.map(p => Math.max(p.pad_w || 0, p.pad_h || 0, (p.d || 1) + .6)));
        let dx = gx - c.x, dy = gy - c.y;
        if (Math.abs(dx) >= Math.abs(dy)){ dx = Math.sign(dx) || 1; dy = 0; } else { dx = 0; dy = Math.sign(dy) || 1; }
        const off = ring/2 + 1.1;
        marks.push({c: c.name, bare, text: s, at: new THREE.Vector3(gx + dx*off, gy + dy*off, bare ? -THICK : CU)});
      }
      labels.push({name: c.name, value: c.value || c.val || "", bare, pin1: p1Signed ? null : p1, holder});
    }
    lastBuild = build;

    // camera: fit once per board shape, keep the user's orbit after that
    const xs = ol.map(p => p[0]), ys = ol.map(p => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    centre.set((x0+x1)/2, (y0+y1)/2, 0);
    placeRoot();
    // label anchors are taken in root's unflipped frame: rebuild them with root at identity
    const save = root.matrix.clone(); root.matrix.identity(); root.updateMatrixWorld(true);
    for (const L of labels){
      const bb = new THREE.Box3().setFromObject(L.holder);
      L.top = new THREE.Vector3((bb.min.x+bb.max.x)/2, (bb.min.y+bb.max.y)/2, L.bare ? bb.min.z : bb.max.z);
      if (L.pin1) L.p1 = new THREE.Vector3(L.pin1.x, L.pin1.y, L.bare ? bb.min.z : bb.max.z);
    }
    root.matrix.copy(save); root.matrixWorldNeedsUpdate = true;

    const fitKey = [x0, x1, y0, y1].map(v => v.toFixed(1)).join(",");
    if (fitKey !== lastFitKey){
      lastFitKey = fitKey;
      const R = Math.max(x1-x0, y1-y0, 10);
      const D = R / (2*Math.tan(camera.fov*Math.PI/360)) * 1.25;
      controls.target.set(centre.x, centre.y, 0);
      // from the front, tilted like the old view: +y reads up, +x right
      camera.position.set(centre.x, centre.y - D*Math.cos(1.0), D*Math.sin(1.0));
      camera.near = D/100; camera.far = D*20; camera.updateProjectionMatrix();
      controls.minDistance = R*0.15; controls.maxDistance = D*4;
      controls.update();
    }

    // the labels' DOM, once per build
    over.innerHTML = "";
    for (const L of labels){
      L.el = document.createElement("div"); L.el.className = "lb" + (L.name === selName ? " sel" : "");
      L.el.textContent = L.name;
      // the value under the name (netmap's c.value, when the board has one) and the face when it is the bare one
      const val = L.value.length > 14 ? L.value.slice(0, 13) + "…" : L.value;   // a part number is not a value
      const sub = [val, L.bare ? "bare" : ""].filter(Boolean).join(" · ");
      if (sub){ const v = document.createElement("span"); v.className = "v"; v.textContent = sub; L.el.appendChild(v); }
      over.appendChild(L.el);
      if (L.p1){ L.d1 = document.createElement("div"); L.d1.className = "p1"; over.appendChild(L.d1); }
    }
    for (const M of marks){ M.el = document.createElement("div"); M.el.className = "mk"; M.el.textContent = M.text; over.appendChild(M.el); }
    paintInfo();

    // the caption: what you are looking at, and quietly what fell back
    const bw = Math.round(x1-x0), bh = Math.round(y1-y0);
    const parts = RANKS.filter(r => count[r]).map(r => `${count[r]} ${r}`);
    cap.innerHTML = `<b>${bw} × ${bh} × 1.6 mm FR4</b> · bodies: ${parts.join(" · ") || "none"}` +
      (nUnchecked ? ` · ${nUnchecked} unchecked` : "") +
      (G.ok ? (/out of reach/.test(G.note || "") ? `<br>${escapeHtml(G.note)}` : "")
            : `<br>no part bodies: ${escapeHtml(G.note || "")} — honest boxes`);

    // the measured legend belongs to the board it was measured on; ui.html's boxed
    // #legend sat over the board at half-screen, so it stays hidden and the rows live here
    const leg = document.getElementById("legend");
    if (leg) leg.style.display = "none";
    const rows = LEGEND[measKey(proj)];
    if (rows) cap.insertAdjacentHTML("beforeend", `<div id="v3leg">` + rows.map(([refs, col, what, dims]) =>
      `<i style="background:${col}"></i><b>${refs}</b><span>${what}</span><span>${dims}</span>`).join("") + `</div>`);
    lastCounts = {count, nUnchecked, G};
    fillPanel();
    paintSel();
    resize(); requestRender();
  }

  /* ---- the panel: the face, the ranks, the selected part, cravado, the parts ----
     (2026-11-03, the fork) Every part carries its rank on the ladder (FORK.md); the Bodies
     section counts them, so how much of the board is real reads at a glance. A tapped part
     opens above the list: where its body came from, the card's photo beside the 3D for the
     look-right check, and its box dims in cravado's words, one number at a time. */
  function fillPanel(){
    const body = document.getElementById("p3dBody");
    if (!body || !lastBuild || !lastCounts) return;
    const {count, nUnchecked, G} = lastCounts;
    // one scroll per inspector (2026-10-22): the panel (#panel3d) scrolls, so its scrollTop is what survives a rebuild
    const pane = body.closest(".panel"), scroll = pane ? pane.scrollTop : 0;
    const kv = (k, v, cls = "") => `<div class="row static${cls}"><span class="k">${k}</span><span class="v">${v}</span></div>`;
    const fell = lastBuild.filter(b => b.why && b.rank === "box");
    // one row per reason, the parts that share it as its name
    const byWhy = new Map();
    for (const b of fell){ if (!byWhy.has(b.why)) byWhy.set(b.why, []); byWhy.get(b.why).push(b.c.name); }
    const whys = [...byWhy].map(([w, ns]) => `<div class="row static"><span class="nm">${ns.map(escapeHtml).join(" ")}</span>` +
      `<span class="n"></span><span class="sub">${escapeHtml(w)}</span></div>`).join("");
    const note = G.ok && /out of reach/.test(G.note || "") ? `<div class="hint">${escapeHtml(G.note)}</div>` : "";
    const real = REAL.reduce((a, r) => a + count[r], 0);
    const sel = selName ? lastBuild.find(b => b.c.name === selName) : null;
    const asks = pendingAsks();
    body.innerHTML =
      `<div class="sect"><div class="lab">Face</div>` +
        `<button class="switch flipRow${flipped ? " on" : ""}" title="Turn the board over"><span class="nm">bare face up</span><i class="mk"></i>` +
        `<span class="sub">turn the board over</span></button></div>` +
      `<div class="sect"><div class="lab">Bodies<span class="meta">${real} real of ${lastBuild.length}</span></div>` +
        RANKS.map(r => kv(r, count[r], count[r] ? "" : " dim")).join("") +
        (nUnchecked ? kv("unchecked", nUnchecked) : "") +
        `<div class="hint">studio = the cravado shelf · maker = the maker's model · composed = built from photos + measures · kicad · lcsc · tscircuit = drawn from the footprint · box = an honest box</div>` +
        (whys ? `<div class="lab inner">Boxes, why</div>${whys}` : "") + note + `</div>` +
      (sel ? selSect(sel) : "") +
      `<div class="sect cravado"><div class="lab">Cravado${asks.length ? `<span class="meta warn">${asks.length} ask${asks.length > 1 ? "s" : ""}</span>` : ""}</div>` +
        asks.map(a => `<div class="row static"><span class="nm v">${escapeHtml(a.part)} ${escapeHtml(a.dim)} = ${escapeHtml(a.value)} mm</span>` +
          `<span class="n">${a.id ? "" : "not saved"}</span><span class="sub">${escapeHtml([a.card, a.at ? String(a.at).slice(0, 16).replace("T", " ") : ""].filter(Boolean).join(" · "))}</span></div>`).join("") +
        `<div class="acts">` +
          (asks.length ? `<button class="act sendB${sendArmed ? " on" : ""}" title="Send the asks to cravado: the first tap is a dry run, the second sends">${sendArmed ? "send for real" : "send to cravado"}</button>` : "") +
          `<button class="act stlB" title="The board and every body as placed, one STL, for an enclosure in cravado">board stl</button>` +
          `<button class="act jsonB" title="Board size, parts, cards, cravado ids, ranks, positions">assembly json</button>` +
        `</div><div class="hint sendHint">${escapeHtml(sendNote)}</div></div>` +
      `<div class="sect"><div class="lab">Parts<span class="meta">${lastBuild.length}</span></div><div class="parts3"></div></div>`;
    body.querySelector(".flipRow").onclick = () => flipW.querySelector("button").click();
    const sb = body.querySelector(".sendB"); if (sb) sb.onclick = () => sendAsks(sb);
    body.querySelector(".stlB").onclick = () => { const a = document.createElement("a"); a.href = "/assembly3d?fmt=stl"; a.download = "board-assembly.stl"; document.body.appendChild(a); a.click(); a.remove(); };
    body.querySelector(".jsonB").onclick = () => window.open("/assembly3d.json", "_blank");
    if (sel) wireSel(body, sel);
    const list = body.querySelector(".parts3");
    const mv = (lastState && lastState.moves) || {};
    for (const b of lastBuild){
      const c = b.c, m = mv[c.name], rot = m && m[2] ? ((Math.round(m[2]) % 360) + 360) % 360 : 0;
      const d = document.createElement("div");
      d.className = "row" + (c.name === selName ? " sel" : "");
      d.dataset.name = c.name;
      const v = verdictOf(b);
      const what = [c.value || c.val || c.kind || "", c.face === "bare" ? "bare face" : "",
                    v ? "looks " + v : b.unchecked ? "unchecked" : ""].filter(Boolean).join(" · ");
      d.innerHTML = `<span class="nm">${escapeHtml(c.name)}</span>` +
                    `<span class="n">${b.rank}${rot ? " · " + rot + "°" : ""}</span>` +
                    `<span class="sub">${escapeHtml(what)}</span>`;
      d.onclick = () => select(c.name);
      list.appendChild(d);
    }
    if (pane) pane.scrollTop = scroll;
  }
  function select(name){
    selName = selName === name ? null : name;
    fillPanel(); paintSel();
    const s = document.querySelector("#p3dBody .selSect"), pane = s && s.closest(".panel");
    if (s && pane) pane.scrollTop = s.offsetTop - pane.offsetTop - 8;       // the part's facts, not the list, under the eye
  }

  /* the selected part: rank, source, licence, why · the photo beside the model · the dims */
  function selSect(b){
    const c = b.c, P = b.P || {}, v = verdictOf(b);
    const src = P.url && /^https?:\/\//.test(P.url)
      ? `<a href="${escapeHtml(P.url)}" target="_blank" rel="noopener">${escapeHtml(P.source || "link")}</a>` : escapeHtml(P.source || "");
    const kv = (k, val) => val ? `<div class="row static"><span class="k">${k}</span><span class="v">${val}</span></div>` : "";
    const checkWord = v ? `looks ${v}` : b.unchecked ? "unchecked" : P.checked === true ? "checked" : "";
    let dims = "";
    if (Array.isArray(P.dims) && P.dims.length){
      // module3d: the dims that touch something, the asked ones first (ranked); typing one rebuilds the model
      dims = `<div class="lab inner">Measures<span class="meta">mm · asked first · tap one</span></div>` +
        P.dims.map(d => { const lo = (localDims.get(c.name) || {})[d.id]; const x = lo || d; const t = trust(x);
          return `<div class="row static dim3 tap${sheet.part === c.name && sheet.dim === d.id ? " open" : ""}" data-sheet="${escapeHtml(d.id)}"><i class="sq ${t}"></i>` +
            `<span class="dk">${d.ask ? d.ask + ". " : ""}${escapeHtml(d.id.replace(/_/g, " "))}</span>` +
            `<span class="val">${x.v != null ? fmtV(x.v) : "—"}</span>` +
            `<span class="sw ${t}">${escapeHtml(x.src || "assumed")}${lo && lo.pending ? " · ask" : ""}</span></div>`; }).join("") +
        `<div class="hint">tap a measure: its drawing opens beside the panel (cravado's way); the model rebuilds from the number</div>`;
    } else if (b.dims){
      dims = `<div class="lab inner">Size<span class="meta">mm · tap one</span></div>` +
        DIMS.map(([k, word]) => { const d = b.dims[k] || {}; const t = trust(d);
          return `<div class="row static dim3 tap${sheet.part === c.name && sheet.dim === k ? " open" : ""}" data-sheet="${k}"><i class="sq ${t}"></i><span class="dk">${k}<em>${word}</em></span>` +
            `<span class="val">${d.v != null ? fmtV(d.v) : "—"}</span>` +
            `<span class="sw ${t}">${escapeHtml(d.src || "assumed")}${d.pending ? " · ask" : ""}</span></div>`; }).join("") +
        `<div class="hint">tap a size: its drawing opens beside the panel; the box changes at once</div>`;
    }
    return `<div class="sect selSect"><div class="lab">Selected part</div>` +
      `<div class="big sel">${escapeHtml(c.name)}</div>` +
      kv("rank", b.rank) + kv("card", escapeHtml(P.card || "")) + kv("source", src) + kv("licence", escapeHtml(P.licence || "")) +
      kv("cravado", escapeHtml(P.cravado || "")) + kv("model", escapeHtml(checkWord)) +
      (b.why ? `<div class="hint">${escapeHtml(b.why)}</div>` : "") +
      (P.card ? `<div class="lab inner">Photo<span class="meta">beside the model</span></div>` +
        `<figure class="ph" data-card="${escapeHtml(P.card)}"><span class="hint">loading the card…</span></figure>` +
        `<div class="acts"><button class="act lookB${v === "right" ? " on" : ""}" data-v="right">looks right</button>` +
        `<button class="act lookB${v === "wrong" ? " on" : ""}" data-v="wrong">looks wrong</button></div>` +
        `<div class="hint lookHint">${CHECK_ENDPOINT ? "" : "kept on this device for now: trilha's /check-model will write it to the card"}</div>` : "") +
      dims + `</div>`;
  }
  function wireSel(body, b){
    const P = b.P || {};
    for (const btn of body.querySelectorAll(".selSect .lookB")) btn.onclick = () => setVerdict(b, btn.dataset.v);
    for (const r of body.querySelectorAll(".selSect [data-sheet]")) r.onclick = () => openSheet(b.c.name, r.dataset.sheet);
    for (const inp of body.querySelectorAll(".selSect input[data-dim]")){
      inp.onkeydown = e => { if (e.key === "Enter") inp.blur(); };
      inp.onchange = () => {
        const val = parseFloat(inp.value), k = inp.dataset.dim;
        const d = inp.dataset.v !== undefined ? {v: inp.dataset.v} : (b.dims || {})[k] || {};
        // a module's overhang may be 0 (flush): only box dims must be > 0
        if (!isFinite(val) || (inp.dataset.v === undefined ? val <= 0 : val < 0) || Math.abs(val - (+d.v || 0)) < 1e-6) return;
        measure(b, k, Math.round(val * 100) / 100);
      };
    }
    const fig = body.querySelector(".selSect figure.ph");
    if (fig && P.card) loadCard(P.card).then(card => {
      if (!fig.isConnected) return;
      const ph = P.photo ? {src: P.photo, cap: ""} : pickPhoto(card);
      if (!ph){ fig.innerHTML = `<span class="hint">no photo on the card yet</span>`; return; }
      const url = /^https?:\/\//.test(ph.src) ? ph.src : `/library/${encodeURIComponent(P.card)}/${ph.src.split("/").map(encodeURIComponent).join("/")}`;
      fig.innerHTML = `<img alt="" src="${escapeHtml(url)}"><figcaption>${escapeHtml(ph.cap || ph.src)}</figcaption>`;
      fig.querySelector("img").onerror = () => { fig.innerHTML = `<span class="hint">the photo did not load: ${escapeHtml(ph.src)}</span>`; };
    });
  }

  /* the card, once per card per page (the library is read-only) */
  const cards = new Map();
  function loadCard(id){
    if (!cards.has(id)) cards.set(id, fetch(`/library/${encodeURIComponent(id)}/card.json`)
      .then(r => r.ok ? r.json() : null).catch(() => null));
    return cards.get(id);
  }
  // Edson's own photo first (a local file), else the maker's
  const pickPhoto = card => { const ps = (card && card.photos) || []; return ps.find(p => p.src && !/^https?:/.test(p.src)) || ps[0] || null; };

  /* looks right / looks wrong: per card, on this device until /check-model is on the server */
  const VKEY = "trilha3d.verdicts";
  const lsGet = () => { try { return JSON.parse(localStorage.getItem(VKEY) || "{}") || {}; } catch (e){ return {}; } };
  const verdictOf = b => { const id = b.P && b.P.card; if (!id) return null; const x = lsGet()[id]; return x ? x.verdict : null; };
  async function setVerdict(b, verdict){
    const id = b.P && b.P.card; if (!id) return;
    const all = lsGet();
    if (all[id] && all[id].verdict === verdict) delete all[id]; else all[id] = {verdict, at: new Date().toISOString(), part: b.c.name};
    try { localStorage.setItem(VKEY, JSON.stringify(all)); } catch (e){}
    let said = "";
    if (CHECK_ENDPOINT && all[id]) try {
      const r = await fetch("/check-model", {method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({card: id, verdict, note: ""})});
      said = r.ok ? "written to the card" : `the server said ${r.status}: kept on this device`;
    } catch (e){ said = "the server did not answer: kept on this device"; }
    fillPanel();
    const h = document.querySelector("#p3dBody .lookHint"); if (h && said) h.textContent = said;
  }

  /* measure: one number for one dim -> POST /measure-ask -> the box changes at once */
  const sessionAsks = [];
  async function measure(b, k, value, note){
    const body = {part: b.c.name, card: (b.P && b.P.card) || null, dim: k, value, unit: "mm"};
    if (note) body.note = note;
    const at = new Date().toISOString();
    const lo = localDims.get(b.c.name) || {};
    lo[k] = {v: value, src: "measured", who: "Edson", at: at.slice(0, 10), pending: true};
    localDims.set(b.c.name, lo);
    const ask = {...body, id: null, at};
    try {
      const r = await fetch("/measure-ask", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
      const j = r.ok ? await r.json().catch(() => ({})) : null;
      if (j){ const a = j.ask || j; ask.id = a.id || j.id || null; ask.saved = true; sendNote = ""; }
      else sendNote = `not saved: the server answered ${r.status} to /measure-ask`;
    } catch (e){ sendNote = "not saved: the server did not answer /measure-ask"; }
    sessionAsks.push(ask);
    sendArmed = 0;
    lastSaved = ask;
    // a real body (module3d) is rebuilt by the server from the number: load it again, and free the old
    // GLB once the new scene no longer shows it (the scene's parts are clones sharing its geometry)
    const old = b.rank !== "box" ? glbState : null;
    if (old) glbState = null;
    if (lastState) await show(lastState); else fillPanel();
    if (old) old.then(freeGlb, () => {});
  }
  // the asks still to go: the server's (parts[*].asks) and this session's, once each, minus the sent ones
  function pendingAsks(){
    const out = [], seen = new Set();
    const isSent = a => a.sent || a.state === "sent" || a.status === "sent";
    const fromServer = [];
    for (const [part, P] of Object.entries((lastCounts && lastCounts.G.meta) || {}))
      for (const a of ((P && P.asks) || [])) fromServer.push({part, card: P.card, ...a});
    for (const a of [...sessionAsks, ...fromServer]){
      const key = a.id || `${a.part}.${a.dim}.${a.value}.${a.at}`;
      if (seen.has(key) || isSent(a) || sentIds.has(a.id)) continue;
      seen.add(key); out.push(a);
    }
    return out;
  }
  /* send to cravado: the first tap is a dry run (what would go), the second, within 12 s, sends.
     A page opened with ?dry=1 only ever dry-runs (the fork's own tests). */
  let sendArmed = 0, sendNote = "";
  const sentIds = new Set();
  async function sendAsks(btn){
    const asks = pendingAsks(), ids = asks.map(a => a.id).filter(Boolean);
    if (!ids.length){ sendNote = "no saved asks to send yet (the server has to keep them first)"; fillPanel(); return; }
    const forceDry = /(^|[?&])dry=1(&|$)/.test(location.search);
    const real = sendArmed && Date.now() - sendArmed < 12000 && !forceDry;
    btn.classList.add("on");
    try {
      const r = await fetch("/send-to-cravado" + (real ? "" : "?dry=1"), {method: "POST",
        headers: {"Content-Type": "application/json"}, body: JSON.stringify({ids})});
      const j = await r.json().catch(() => ({}));
      const said = j.note || j.message || j.error || (Array.isArray(j.sent) ? `${j.sent.length} sent` : "") || `answer ${r.status}`;
      if (!r.ok){ sendArmed = 0; sendNote = `cravado send: ${r.status} ${said}`; }
      else if (real){ sendArmed = 0; for (const id of ids) sentIds.add(id); sendNote = `sent: ${said}`; }
      else { sendArmed = forceDry ? 0 : Date.now(); sendNote = `dry run: ${said}${forceDry ? "" : " · tap again to send"}`; }
    } catch (e){ sendArmed = 0; sendNote = "the server did not answer /send-to-cravado"; }
    fillPanel();
  }

  /* ---- MEASURE SHEET (2026-11-03, Edson: "tapping a measure opens a sidebar with the actual drawing of what to
     measure, like cravado, same engine"). cravado's measure screen (studio/cravado/measure.html), one ask at a time:
     the drawing (cravado's figures.py / figures_shape.py through module3d/figures.py, one dim lit in aurum, the rest
     ash) · the question · the face · where the caliper goes · now (trust square + cravado's word) · the number on
     cravado's keypad · a note · save → (POST /measure-ask, the model rebuilds, the next ask opens) · next → · close.
     Box parts: cravado's shape_top / shape_side of a plain box (GET /figure3d). The drawing's 3d tab is cravado's
     own viewer (VIZ.md: view.html on this hostname :8874, marks=), loaded only when tapped. */
  const sheet = {part: null, dim: null, view: 0, val: "", note: "", said: "", saidCls: ""};
  let lastSaved = null;
  const BOX_SHEET = {w: {views: ["top", "side"], face: "top", caliper: "jaws across the part, along the board's x (left to right in the drawing)"},
                     h: {views: ["top"], face: "top", caliper: "jaws along the part, the board's y (bottom to top in the drawing)"},
                     z: {views: ["side"], face: "side", caliper: "depth rod or jaws from the board's face to the top of the part"}};
  const DWG = new Map();          // url -> svg text ('' = none)
  const fmtV = v => { const n = +v; return Math.abs(n - Math.round(n)) < 1e-9 ? String(Math.round(n)) : n.toFixed(2).replace(/0$/, ""); };
  // the rows of the sheet's part: [{id, v, src, what, q, why, caliper, face, figs:[{view,url}], mark, stl, ask}]
  function sheetRows(b){
    const P = b.P || {}, lo = localDims.get(b.c.name) || {};
    if (Array.isArray(P.dims) && P.dims.length) return P.dims.map(d => ({...d, ...(lo[d.id] ? {v: lo[d.id].v, src: lo[d.id].src} : {})}));
    if (!b.dims) return [];
    return DIMS.map(([k, word]) => { const d = b.dims[k] || {}, S = BOX_SHEET[k];
      const q = {name: b.c.name, dims: Object.fromEntries(DIMS.map(([j]) => [j, {v: +(b.dims[j] || {}).v || 1, src: (b.dims[j] || {}).src || "assumed"}])), dim: k};
      return {id: k, v: d.v, src: d.src, who: d.who, at: d.at, what: `${k}, ${word}`, q: `The part's ${word === "tall" ? "height" : "size " + word}?`,
              caliper: S.caliper, face: S.face, figs: S.views.map(view => ({view, url: "/figure3d?q=" + encodeURIComponent(JSON.stringify({...q, view}))}))}; });
  }
  const sheetPart = () => sheet.part ? (lastBuild || []).find(x => x.c.name === sheet.part) : null;
  function openSheet(part, dim){
    Object.assign(sheet, {part, dim, view: 0, val: "", note: "", said: "", saidCls: ""});
    if (selName !== part){ selName = part; paintSel(); }
    renderSheet(); fillPanel();
  }
  function closeSheet(){
    sheet.part = sheet.dim = null;
    sheetEl.classList.remove("on"); sheetEl.innerHTML = "";
    fillPanel();
  }
  function renderSheet(){
    const b = sheetPart();
    if (!b){ if (sheet.part) closeSheet(); return; }
    const rows = sheetRows(b), i = Math.max(0, rows.findIndex(r => r.id === sheet.dim)), d = rows[i];
    if (!d){ closeSheet(); return; }
    sheet.dim = d.id;
    const t = trust(d), figs = (d.figs || []).slice();
    const isBoxRow = !(Array.isArray((b.P || {}).dims) && b.P.dims.length);
    if (d.stl && d.mark) figs.push({view: "3d"});
    sheet.view = Math.min(sheet.view, Math.max(figs.length - 1, 0));
    const f = figs[sheet.view];
    const nowTxt = `${d.v != null ? fmtV(d.v) + " mm" : "—"} · ${escapeHtml(d.src || "assumed")}` +
      (d.who || d.at ? ` · ${escapeHtml([d.who, d.at].filter(Boolean).join(" · "))}` : "") + (d.ref && !d.who ? ` · ${escapeHtml(d.ref)}` : "");
    sheetEl.innerHTML =
      `<div class="hd"><span class="ttl">Measure · <b>${escapeHtml(b.c.name)}</b> · ${i + 1} of ${rows.length}</span>` +
        `<button class="xB" title="Close the measure sheet"><svg><use href="#i-close"/></svg></button></div>` +
      `<div class="dots">${rows.map((r, j) => `<button data-j="${j}" class="${r.src === "measured" ? "done" : ""}${j === i ? " on" : ""}" title="${escapeHtml(r.id)}">${r.ask ? r.ask : j + 1}</button>`).join("")}</div>` +
      `<div class="body">` +
        `<div class="fig">${f ? "" : `<span class="none">no drawing for this one yet</span>`}` +
          (figs.length > 1 ? `<div class="sw">${figs.map((g, j) => `<button data-v="${j}" class="${j === sheet.view ? "on" : ""}">${g.view}</button>`).join("")}</div>` : "") + `</div>` +
        `<div class="code">${escapeHtml(d.id)} · ${escapeHtml((b.P && b.P.card) || b.c.name)}${d.ask ? ` · ask ${d.ask}` : ""}</div>` +
        `<div class="title">${escapeHtml(d.q || d.what || d.id)}</div>` +
        `<div class="kv3">` +
          `<span class="k">now</span><span class="v"><i class="sq ${t}"></i>${nowTxt}</span>` +
          (d.face ? `<span class="k">face</span><span class="v">${escapeHtml(d.face)}</span>` : "") +
          (d.caliper ? `<span class="k">caliper</span><span class="v">${escapeHtml(d.caliper)}</span>` : "") +
          (d.why ? `<span class="k">why</span><span class="v">${escapeHtml(d.why)}</span>` : "") +
        `</div>` +
        `<div class="inp">${isBoxRow ? "" : `<button class="pm" data-k="-" title="plus or minus (a set-back is negative)">±</button>`}<span class="l">${escapeHtml(d.what || d.id)}</span><span class="val ${sheet.val ? "" : "empty"}">${escapeHtml(sheet.val || "0.00")}</span><span class="unit">mm</span></div>` +
        `<div class="pad">${["7","8","9","4","5","6","1","2","3"].map(k => `<button data-k="${k}">${k}</button>`).join("")}` +
          `<button data-k="." class="k">.</button><button data-k="0">0</button><button data-k="bs" class="k">⌫</button></div>` +
        `<div class="f note"><i>note</i><input class="noteI" type="text" placeholder="where you read it, how sure" value="${escapeHtml(sheet.note)}"></div>` +
        `<div class="acts3"><button class="nextB">next →</button><button class="xB2">close</button>` +
          `<button class="go saveB" ${sheet.val && isFinite(parseFloat(sheet.val)) ? "" : "disabled"}>save →</button></div>` +
        `<div class="said ${sheet.saidCls}">${escapeHtml(sheet.said)}</div>` +
      `</div>`;
    sheetEl.classList.add("on");
    paintFig(f, d, b);
    sheetEl.querySelector(".xB").onclick = sheetEl.querySelector(".xB2").onclick = closeSheet;
    for (const x of sheetEl.querySelectorAll(".dots button")) x.onclick = () => { Object.assign(sheet, {dim: rows[+x.dataset.j].id, view: 0, val: "", note: "", said: ""}); renderSheet(); fillPanel(); };
    for (const x of sheetEl.querySelectorAll(".sw button")) x.onclick = e => { e.stopPropagation(); sheet.view = +x.dataset.v; renderSheet(); };
    const fig = sheetEl.querySelector(".fig");
    fig.onclick = e => { if (figs.length > 1 && !(f && f.view === "3d")){ sheet.view = (sheet.view + 1) % figs.length; renderSheet(); } };
    for (const x of sheetEl.querySelectorAll(".pad button,.inp .pm")) x.onclick = () => sheetKey(x.dataset.k);
    const ni = sheetEl.querySelector(".noteI");
    ni.oninput = () => { sheet.note = ni.value; };
    ni.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") ni.blur(); };
    sheetEl.querySelector(".nextB").onclick = () => sheetNext(rows, d.id);
    sheetEl.querySelector(".saveB").onclick = () => sheetSave(b, d);
  }
  function paintFig(f, d, b){
    const box = sheetEl.querySelector(".fig");
    if (!f || !box) return;
    if (f.view === "3d"){
      // cravado's one viewer (VIZ.md): the composed STL from cravado's /file/, the asked distance as a mark in aurum
      const ifr = document.createElement("iframe");
      ifr.src = `//${location.hostname}:8874/view.html?file=${encodeURIComponent(d.stl)}&marks=${encodeURIComponent(JSON.stringify(d.mark))}&row=touch&view=7`;
      box.prepend(ifr); return;
    }
    const put = svg => { if (!box.isConnected) return;
      if (!svg){ box.insertAdjacentHTML("afterbegin", `<span class="none">the drawing did not load</span>`); return; }
      box.insertAdjacentHTML("afterbegin", svg.replace("<svg ", '<svg class="dwg" ')); };
    if (DWG.has(f.url)) return put(DWG.get(f.url));
    fetch(f.url).then(r => r.ok ? r.text() : "").catch(() => "").then(t => { DWG.set(f.url, t); put(t); });
  }
  function sheetKey(k){
    let v = sheet.val || "";
    if (k === "bs") v = v.slice(0, -1);
    else if (k === ".") { if (!v.includes(".")) v = (v || "0") + "."; }
    else if (k === "-") { v = v.startsWith("-") ? v.slice(1) : "-" + v; }
    else { if (v.replace(/[.-]/g, "").length >= 6) return; v += k; }
    sheet.val = v;
    const el = sheetEl.querySelector(".inp .val"); if (el){ el.textContent = v || "0.00"; el.classList.toggle("empty", !v); }
    const g = sheetEl.querySelector(".saveB"); if (g) g.disabled = !(v && isFinite(parseFloat(v)));
  }
  // next: the first open ask after this one (ranked), else the next row; wraps
  function sheetNext(rows, from){
    const i = rows.findIndex(r => r.id === from);
    const order = rows.slice(i + 1).concat(rows.slice(0, Math.max(i, 0)));
    const n = order.find(r => r.ask != null && r.src !== "measured") || order[0];
    if (!n){ closeSheet(); return; }
    Object.assign(sheet, {dim: n.id, view: 0, val: "", note: "", said: ""});
    renderSheet(); fillPanel();
  }
  async function sheetSave(b, d){
    const val = Math.round(parseFloat(sheet.val) * 100) / 100;
    const isBox = !(Array.isArray((b.P || {}).dims) && b.P.dims.length);
    if (!isFinite(val) || (isBox ? val <= 0 : val < -50) || val > 2000){ sheet.said = isBox ? "a size is more than 0 mm" : "out of range"; sheet.saidCls = "bad"; renderSheet(); return; }
    const g = sheetEl.querySelector(".saveB"); if (g) g.disabled = true;
    const s = sheetEl.querySelector(".said"); if (s){ s.className = "said busy"; s.textContent = isBox ? "saving…" : "saving · the model rebuilds…"; }
    const savedDim = d.id, part = b.c.name;
    lastSaved = null;
    await measure(b, savedDim, val, sheet.note.trim());
    const nb = (lastBuild || []).find(x => x.c.name === part);
    if (!nb || sheet.part !== part){ return; }
    const ok = lastSaved && lastSaved.id;
    const said = ok ? `${savedDim} = ${fmtV(val)} mm saved (${lastSaved.id})` : (sendNote || "not saved");
    // like cravado: the next open ask comes up by itself (from the rebuilt list: the ranks move after a number)
    const rows = sheetRows(nb);
    const n = rows.find(r => r.id !== savedDim && r.ask != null && r.src !== "measured");
    Object.assign(sheet, {dim: n ? n.id : savedDim, view: 0, val: "", note: "", said, saidCls: ok ? "ok" : "bad"});
    renderSheet(); fillPanel();
  }
  document.addEventListener("keydown", e => {
    if (!sheet.part || !sheetEl.classList.contains("on")) return;
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    if (/^[0-9]$/.test(e.key)) sheetKey(e.key); else if (e.key === "." || e.key === ",") sheetKey(".");
    else if (e.key === "-") sheetKey("-");
    else if (e.key === "Backspace") sheetKey("bs");
    else if (e.key === "Escape") closeSheet();
    else if (e.key === "Enter"){ const g = sheetEl.querySelector(".saveB"); if (g && !g.disabled) g.click(); }
    else return;
    e.preventDefault(); e.stopPropagation();
  }, true);

  /* the lit part: its body in aurum (own materials, so the shared GLB ones stay clean),
     its name in aurum, the row in aurum. The camera stays where the hand left it. */
  const lit = [];
  function paintSel(){
    while (lit.length){ const [mesh, mat] = lit.pop(); mesh.material.dispose && mesh.material.dispose(); mesh.material = mat; }
    if (selName && !(lastBuild || []).some(b => b.c.name === selName)) selName = null;
    const gold = new THREE.Color(css("--accent") || "#d9c8a0");
    for (const b of (lastBuild || [])){
      if (b.c.name !== selName) continue;
      b.holder.traverse(o => {
        if (!o.isMesh) return;
        lit.push([o, o.material]);
        o.material = new THREE.MeshStandardMaterial({color: gold, emissive: gold, emissiveIntensity: .35, roughness: .5, metalness: .2});
      });
    }
    for (const L of labels) L.el && L.el.classList.toggle("sel", L.name === selName);
    for (const r of document.querySelectorAll("#p3dBody .row[data-name]")) r.classList.toggle("sel", r.dataset.name === selName);
    requestRender();
  }

  /* ---- one frame, then the labels follow the projection ---- */
  const v = new THREE.Vector3(), nrm = new THREE.Vector3(), camDir = new THREE.Vector3();
  function frame(){
    if (canvas.style.display !== "block") return;
    root.updateMatrixWorld(true);
    renderer.render(scene, camera);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    // which face looks at the camera: the copper face's normal, turned with the board
    nrm.set(0, 0, 1).transformDirection(root.matrixWorld);
    camDir.copy(camera.position).sub(controls.target).normalize();
    const copperUp = nrm.dot(camDir) > 0;
    for (const L of labels){
      if (!L.el) continue;
      v.copy(L.top).applyMatrix4(root.matrixWorld).project(camera);
      const vis = v.z < 1;
      L.el.style.display = vis ? "" : "none";
      L.el.style.left = ((v.x+1)/2*w) + "px"; L.el.style.top = ((1-v.y)/2*h) + "px";
      const near = L.bare ? !copperUp : copperUp;
      L.el.classList.toggle("far", !near);
      if (L.d1){
        v.copy(L.p1).applyMatrix4(root.matrixWorld).project(camera);
        L.d1.style.display = v.z < 1 ? "" : "none";
        L.d1.classList.toggle("far", !near);
        L.d1.style.left = ((v.x+1)/2*w) + "px"; L.d1.style.top = ((1-v.y)/2*h) + "px";
      }
    }
    for (const M of marks){
      if (!M.el) continue;
      v.copy(M.at).applyMatrix4(root.matrixWorld).project(camera);
      M.el.style.display = v.z < 1 ? "" : "none";
      M.el.classList.toggle("far", M.bare ? copperUp : !copperUp);
      M.el.style.left = ((v.x+1)/2*w) + "px"; M.el.style.top = ((1-v.y)/2*h) + "px";
    }
  }

  function escapeHtml(s){ return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }

  // build: each part, where its body came from and its holder (the rotation check reads it)
  return {show, requestRender, get flipped(){ return flipped; }, get build(){ return lastBuild; }};
}
