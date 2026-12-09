// inspector.js · the quarter that takes whatever form the decision needs: a list, dimensions, a question, contacts,
// versions, drawings. Each panel is a function (data, words) → html; app.js picks them by context and wires the taps.

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
export const fmt = (v) => v === null || v === undefined ? '—' : Array.isArray(v) ? v.map(fmt).join(' × ') : typeof v === 'number' ? (Math.abs(v - Math.round(v)) < 1e-9 ? String(Math.round(v)) : v.toFixed(2)) : String(v);
export const trust = (d) => d.source === 'measured' ? 'measured' : (d.source === 'extrapolated' || d.source === 'intent' || d.confidence === 'high') ? 'high' : d.confidence === 'medium' ? 'medium' : 'low';

export const panels = {
  projects(list, W) {
    return `<span class="label">${W('projects')}</span>
      ${list.map((p) => `<div class="row" data-go="#/p/${p.key}"><i class="sq ${p.worst || ''}"></i><span class="nm serif">${esc(p.name)}</span><span class="n">${p.open ? p.open + ' ' + W('open') : ''}</span>
        <span class="sub">${p.assemblies} ${W('assemblies')} · ${p.drawings} ${W('drawings')}${p.mock ? ` <i>· ${W('local')}</i>` : ''}</span></div>`).join('') || `<p>${W('noProjects')}</p>`}
      <button class="act" data-go="#/new">${W('newProject')}</button>`;
  },
  newProject(state, W) {
    return `<span class="label">${W('newProject')}</span>
      <h2>${W('startsOnDrawing')}</h2>
      <p>${W('startsOnDrawingP')}</p>
      <div class="field"><input id="pname" placeholder="${W('projectName')}" ${state.hasStrokes ? '' : 'disabled'} value="${esc(state.name || '')}"></div>
      <button class="act" id="pstart" ${state.hasStrokes && state.name ? '' : 'disabled'}>${W('startProject')}</button>`;
  },
  project(p, W) {
    return `<span class="label">${W('assemblies')}</span>
      ${p.asm.map((a) => `<div class="row" data-go="#/p/${p.key}/a/${a.folder}"><i class="sq ${a.stale ? '' : a.worst}"></i><span class="nm serif">${esc(a.name)}</span><span class="n">${esc(a.version || '')}</span>
        <span class="sub">${a.stale ? `<i>${W('superseded')}</i>` : `${a.counts.studio} ${W('studioParts')} · ${a.counts.part} ${W('parts')} · ${a.counts.drawn} ${W('drawn')}`}</span></div>`).join('') || `<p>${W('noAssembly')}</p>`}
      ${panels.drawings(p.sketches, W)}`;
  },
  drawings(sk, W) {
    if (!sk || !sk.length) return '';
    return `<span class="label" style="margin-top:16px">${W('drawings')} · ${sk.length}</span>
      <div class="thumbs">${sk.slice(0, 12).map((s) => `<button data-under="${esc(s.url)}" title="${esc(s.name)} · ${esc(s.at)}"><img src="${esc(s.url)}" alt="" loading="lazy"></button>`).join('')}</div>
      <p class="faint" style="font-size:var(--fs-label)">${W('tapDrawing')}</p>`;
  },
  assembly(a, p, W) {
    const g = (k) => a.items.filter((i) => i.kind === k);
    const part = (it) => `<div class="row" data-go="#/p/${p.key}/a/${a.folder}/part/${encodeURIComponent(it.kind === 'studio' ? it.studio : it.name)}"><i class="sq ${it.kind === 'part' ? it.status : it.kind === 'studio' ? (it.shelf && it.shelf.flag ? 'flag' : 'green') : ''}"></i>
      <span class="nm">${esc(it.name)}</span><span class="n">${it.kind === 'part' ? esc(it.make || '') : it.kind === 'studio' ? esc(it.studio) : ''}</span>
      ${it.kind === 'part' && (it.rows || []).length ? `<span class="sub">${it.rows.map((r) => `<span class="${it.row_status[r] === 'green' ? 'ok' : it.row_status[r] === 'red' ? 'bad' : 'warn'}">${r}</span>`).join(' ')}${it.stamped ? ' <i>· stamped</i>' : ''}</span>` : ''}</div>`;
    return `<span class="label">${esc(a.name)} · ${esc(a.version || '')}</span>
      ${g('part').length ? `<span class="label" style="margin-top:10px">${W('parts')}</span>${g('part').map(part).join('')}` : ''}
      ${g('studio').length ? `<span class="label" style="margin-top:14px">${W('studioParts')}</span>${g('studio').map(part).join('')}` : ''}
      ${g('drawn').length ? `<span class="label" style="margin-top:14px">${W('drawn')}</span>${g('drawn').map((it) => `<div class="row static"><i class="sq"></i><span class="nm" style="color:var(--quiet)">${esc(it.name)}</span><span class="n"></span></div>`).join('')}` : ''}
      ${(a.versions || []).length ? `<span class="label" style="margin-top:14px">${W('versions')}</span>${a.versions.slice().reverse().map((v) => `<div class="row static"><i class="sq"></i><span class="nm mono">${esc(v.v)}</span><span class="n">${esc((v.at || '').slice(0, 16))}</span><span class="sub">${esc(v.note || '')}</span></div>`).join('')}` : ''}`;
  },
  studioPart(part, asks, ctx, W) {
    const askOf = (d) => asks.find((a) => a.part === part.id && a.dim === d.id);
    return `<span class="label">${W('studioPart')}</span><h2>${esc(part.name)}</h2>
      <p>${esc([part.sku, part.status].filter(Boolean).join(' · '))}</p>
      ${(part.dims || []).map((d) => `<div class="row" data-go="${ctx}/m/${encodeURIComponent(d.id)}"><i class="sq ${trust(d)}"></i><span class="nm">${esc(d.what)}${askOf(d) && !['measured', 'extrapolated', 'intent'].includes(d.source) ? ` <span class="warn mono" style="font-size:var(--fs-label)">${W('ask')}</span>` : ''}</span>
        <span class="n">${fmt(d.value)} ${esc(d.unit || '')}</span><span class="sub"><i>${esc(d.source === 'measured' ? W('measuredByMe') : d.source)}</i></span></div>`).join('')}`;
  },
  projectPart(it, W) {
    return `<span class="label">${W('part')} · ${esc(it.make || '')}</span><h2>${esc(it.name)}</h2>
      <p>${esc(it.note || '')}</p>
      <div class="kv2"><span class="k">${W('file')}</span><span class="v mono">${esc(it.print_file || it.file || '')}</span>
        <span class="k">${W('orient')}</span><span class="v">${esc(it.orient || '')}</span>
        <span class="k">${W('gate')}</span><span class="v ${it.status === 'green' ? 'ok' : it.status === 'red' ? 'bad' : 'warn'}">${esc(it.status)}${it.stamped ? ' · stamped' : ''}</span>
        <span class="k">${W('contacts')}</span><span class="v">${(it.rows || []).map((r) => `${r} ${esc(it.row_status[r])}`).join(' · ') || '—'}</span></div>`;
  },
  ask(a, d, local, W) {
    const answered = local.done || (d && ['measured', 'extrapolated', 'intent'].includes(d.source));
    const choice = a && a.kind === 'choice';
    const expect = a && a.expect ? `${W('expect')} ${fmt(a.expect.lo)} – ${fmt(a.expect.hi)} ${esc(a.unit || '')}` : '';
    return `<div class="ask"><span class="label">${W('measure')}</span>
      <h2>${esc(a ? a.ask : (d ? d.what : ''))}</h2>
      <div class="kv2"><span class="k">${W('now')}</span><span class="v">${d ? `${fmt(d.value)} ${esc(d.unit || '')} · ${esc(d.source === 'measured' ? W('measuredByMe') : d.source)}` : '—'}</span>
        ${a && a.why ? `<span class="k">${W('why')}</span><span class="v">${esc(a.why)}</span>` : ''}
        ${local.serves ? `<span class="k">${W('serves')}</span><span class="v">${esc(local.serves)}</span>` : ''}</div>
      ${answered ? `<div class="done">${W('answered')}${local.done ? ` · ${esc(local.done)} · ${W('localOnly')}` : ''}</div>` :
        choice ? `<div class="opts">${a.options.map((o) => `<button data-opt="${esc(o)}" class="${local.val === o ? 'on' : ''}">${esc(o)}</button>`).join('')}</div>` :
        `<div class="val ${local.val ? '' : 'empty'}">${esc(local.val || '0.00')} <span class="faint" style="font-size:var(--fs-label)">${esc((a && a.unit) || 'mm')}</span></div>
         <div class="pad">${['7','8','9','4','5','6','1','2','3','.','0','⌫'].map((k) => `<button data-k="${k}">${k}</button>`).join('')}</div>`}
      ${!answered ? `<p class="faint" style="margin-top:8px;font-size:var(--fs-label)">${expect}</p><button class="act" id="aok" ${local.val ? '' : 'disabled'}>${W('ok')}</button>` : ''}
      ${local.next ? `<button class="act" data-go="${local.next}">${W('nextAsk')}</button>` : ''}</div>`;
  },
};
