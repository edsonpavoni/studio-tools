/* fresh.js · pull down from the top to refresh, and a "new version" line when the tool changed.
   One file for every studio tool (system/optimize O13, 2026-11-04). A tool copies it beside its page and adds:
       <script src="fresh.js" defer></script>
   Options, on that script tag:
       data-watch="ui.html,view3d.js"   files to compare when he comes back (default: the page, its scripts and stylesheets)
       data-zone="72"                   how far down the pull may start, px (default 72)
   Hooks the tool may set:
       window.freshBeforeReload = () => save()    runs before the reload (may return a promise; waited up to 3 s)
       window.freshBusy = () => drawing           true = never show the "new version" line now (e.g. a stroke is open)
   Elements that should start a pull even below the zone, or never start one: data-fresh="pull" / data-fresh="off".

   Why it starts only near the top: the tools' canvases take every drag (touch-action:none), so a pull from
   the middle would draw a trace. Why not the very top 12 px: on the iPad a swipe from the edge opens the
   Notification Center. Plain ink while pulling, no hue; the rule follows the hand (MOTION.md principle 6),
   and nothing loops, so it is never a second "one element". */
(() => {
  if (window.__fresh) return; window.__fresh = true;
  const me = document.currentScript || document.querySelector('script[src$="fresh.js"]');
  const ZONE = +(me && me.dataset.zone) || 72, EDGE = 12, PULL = 110;   // px: pull start band, ignore edge, distance to arm

  const css = `
#fresh-rule{position:fixed;left:50%;top:0;height:1px;width:0;transform:translateX(-50%);z-index:2147483646;pointer-events:none;
  background:var(--quiet,#8a8780);transition:opacity var(--t-quick,120ms) var(--ease,ease)}
#fresh-rule.armed{background:var(--fg,#e8e4dc)}
#fresh-word{position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:2147483646;pointer-events:none;opacity:0;
  font:var(--fs-label,11px)/1 var(--mono,ui-monospace,Menlo,monospace);letter-spacing:.12em;text-transform:uppercase;
  color:var(--quiet,#8a8780);transition:opacity var(--t-quick,120ms) var(--ease,ease)}
#fresh-word.armed{color:var(--fg,#e8e4dc)}
#fresh-new{position:fixed;right:max(12px,env(safe-area-inset-right));top:max(8px,env(safe-area-inset-top));z-index:2147483646;
  min-height:44px;padding:0 14px;display:none;align-items:center;gap:8px;border:1px solid var(--rule,#3a3833);
  background:var(--bg,#000);color:var(--warn,#d8b23a);font:var(--fs-label,11px)/1 var(--mono,ui-monospace,Menlo,monospace);
  letter-spacing:.12em;text-transform:uppercase;cursor:pointer;-webkit-tap-highlight-color:transparent}
#fresh-new.on{display:flex;animation:fresh-in var(--t,240ms) var(--ease-out,ease-out) both}
#fresh-new:active{opacity:.6}
@keyframes fresh-in{from{opacity:0}to{opacity:1}}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  const rule = document.createElement("div"); rule.id = "fresh-rule";
  const word = document.createElement("div"); word.id = "fresh-word";
  const nv = document.createElement("button"); nv.id = "fresh-new"; nv.type = "button";
  nv.textContent = "new version · tap";
  const mount = () => document.body.append(rule, word, nv);
  document.body ? mount() : document.addEventListener("DOMContentLoaded", mount);

  // ── the reload: the tool saves first (its own hook), then a plain reload. The servers send no-store and there is
  // no service worker, so a reload always gets the code as it is on the Mac now.
  let going = false;
  async function refresh(){
    if (going) return; going = true;
    word.textContent = "refreshing"; word.style.opacity = 1;
    try{
      const h = window.freshBeforeReload;
      if (typeof h === "function") await Promise.race([Promise.resolve().then(h), new Promise(r => setTimeout(r, 3000))]);
    }catch(e){ /* a failed save must not trap him on the old page; the tool's own pagehide beacon still runs */ }
    location.reload();
  }
  nv.addEventListener("click", refresh);

  // ── the pull (touch only: on the Mac, ⌘R already exists)
  let t0 = null;
  const startOk = (t, target) => {
    const el = target && target.closest ? target.closest("[data-fresh]") : null;
    if (el && el.dataset.fresh === "off") return false;
    if (el && el.dataset.fresh === "pull") return true;
    return t.clientY >= EDGE && t.clientY <= ZONE;
  };
  document.addEventListener("touchstart", e => {
    if (going || e.touches.length !== 1) { t0 = null; return; }
    const t = e.touches[0];
    t0 = startOk(t, e.target) ? {x: t.clientX, y: t.clientY, live: false} : null;
  }, {passive: true, capture: true});
  document.addEventListener("touchmove", e => {
    if (!t0) return;
    if (e.touches.length !== 1) { cancel(); return; }
    const t = e.touches[0], dx = t.clientX - t0.x, dy = t.clientY - t0.y;
    if (!t0.live){
      if (Math.abs(dx) > 14 && Math.abs(dx) > dy) { t0 = null; return; }     // sideways: a stroke, not a pull
      if (dy < 14) return;
      if (dy < Math.abs(dx) * 1.5) { t0 = null; return; }
      t0.live = true;
    }
    e.preventDefault(); e.stopPropagation();          // ours now: the page under it never sees this drag
    const k = Math.min(1, dy / PULL), armed = dy >= PULL;
    rule.style.opacity = 1; rule.style.width = (k * 100) + "vw";
    rule.classList.toggle("armed", armed); word.classList.toggle("armed", armed);
    word.textContent = armed ? "release to refresh" : "pull to refresh";
    word.style.opacity = Math.min(1, k * 1.6);
    t0.armed = armed;
  }, {passive: false, capture: true});
  function cancel(){
    t0 = null; if (going) return;
    rule.style.opacity = 0; word.style.opacity = 0;
    setTimeout(() => { if (!going) rule.style.width = 0; }, 160);
  }
  const end = e => {
    if (!t0) return;
    const live = t0.live, armed = t0.armed;
    if (live) { e.preventDefault(); e.stopPropagation(); }
    cancel();
    if (armed) refresh();
  };
  document.addEventListener("touchend", end, {passive: false, capture: true});
  document.addEventListener("touchcancel", () => cancel(), {capture: true});

  // ── the "new version" line: when he comes back to the app, the page compares its own files with the Mac's.
  // Only on return (and once at load for the baseline): no polling, no load on the server.
  const watch = () => {
    const list = me && me.dataset.watch ? me.dataset.watch.split(",").map(s => s.trim()).filter(Boolean)
      : [location.pathname, ...[...document.querySelectorAll("script[src],link[rel=stylesheet][href]")]
          .map(n => n.src || n.href)];
    return [...new Set(list.map(u => new URL(u, location.href)).filter(u => u.origin === location.origin)
      .map(u => u.pathname + u.search))].filter(p => !/fresh\.js/.test(p));
  };
  const fnv = s => { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };
  async function stamp(){
    const parts = await Promise.all(watch().map(p => fetch(p, {cache: "no-store"})
      .then(r => r.ok ? r.text() : "").then(fnv).catch(() => 0)));
    return parts.join(".");
  }
  let base = null, checking = false;
  async function check(){
    if (checking || going || nv.classList.contains("on")) return;
    checking = true;
    try{
      const s = await stamp();
      if (base === null) base = s;
      else if (s !== base && !(typeof window.freshBusy === "function" && window.freshBusy())) nv.classList.add("on");
    }finally{ checking = false; }
  }
  const later = f => (window.requestIdleCallback || (g => setTimeout(g, 1500)))(f);
  if (document.readyState === "complete") later(check); else addEventListener("load", () => later(check));
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") check(); });
  addEventListener("pageshow", e => { if (e.persisted) check(); });
  window.fresh = {refresh, check};
})();
