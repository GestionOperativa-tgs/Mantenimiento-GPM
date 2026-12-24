// App Mantenimiento tgs – pantallas
(function () {
  const { arr, visible, fmt } = CALC;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const view = $('#view'), bar = $('#bar');
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const now = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString(); };
  const today = () => now().slice(0, 10);
  const FORM = {}; CATALOG.forEach((f) => (FORM[f.id] = f)); const CAT = {}; CATS.forEach((c) => (CAT[c.id] = c));
  let settings = { responsable: '', legajo: '', base: '', gasoducto: 'Gasoducto Francisco Pascasio Moreno', bases: 'PC Tratayén\nPC Salliqueló\nPC Casa de Piedra\nPC Chacharramendi\nPC Doblas\nCM Acha', gasoductos: 'Gasoducto Francisco Pascasio Moreno' };
  let cur = null, saveT = null, filter = 'todos';
  const HL = { om: 'Orden de mantenimiento (SAP)', aviso: 'Aviso de avería', fecha: 'Fecha', resp: 'Responsable', base: 'Base de mantenimiento', gasoducto: 'Gasoducto', inst: 'Instalación', equipo: 'N° de equipo SAP', tag: 'TAG' };
  const lbl = (f, k) => (f.bl && f.bl[k]) || HL[k];

  function toast(m, ms = 2600) { const t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status'); t.textContent = m; document.body.appendChild(t); setTimeout(() => t.remove(), ms); }
  function theme(c) { const r = document.documentElement.style; if (c) { r.setProperty('--navy', c.c); r.setProperty('--t', c.t); r.setProperty('--a', c.a); } else ['--navy', '--t', '--a'].forEach((x) => r.removeProperty(x)); $('meta[name=theme-color]').content = c ? c.c : '#4A1A6B'; }
  function setTitle(t, sub, back) { $('#title').innerHTML = esc(t) + (sub ? `<small>${esc(sub)}</small>` : ''); $('#backBtn').classList.toggle('hidden', !back); }
  function dialog(title, body, buttons) {
    const d = $('#dlg'); $('#dlgH').textContent = title; $('#dlgB').innerHTML = body; const f = $('#dlgF'); f.innerHTML = '';
    return new Promise((res) => { buttons.forEach((b) => { const e = document.createElement('button'); e.className = 'btn ' + (b.cls || ''); e.textContent = b.t; e.onclick = () => { d.onclose = null; d.close(); res(b.v); }; f.appendChild(e); }); d.onclose = () => res(undefined); d.showModal(); });
  }
  const uid = () => 'M' + today().slice(2).replace(/-/g, '') + '-' + Math.random().toString(36).slice(2, 6).toUpperCase();
  function net() { const n = $('#net'), on = navigator.onLine; n.textContent = on ? 'En línea' : 'Sin señal'; n.classList.toggle('off', !on); }
  addEventListener('online', net); addEventListener('offline', net); net();

  // ---------- Router ----------
  function go(h) { if (location.hash === h) route(); else location.hash = h; }
  addEventListener('hashchange', route);
  let backTo = '#/'; $('#backBtn').onclick = () => go(backTo); $('#setBtn').onclick = () => go('#/ajustes');
  async function route() {
    await flush(); const h = location.hash || '#/'; window.scrollTo(0, 0); bar.innerHTML = ''; cur = null; backTo = '#/';
    if (h.startsWith('#/r/')) return viewForm(decodeURIComponent(h.slice(4)));
    if (h.startsWith('#/c/') && CAT[h.slice(4)]) return viewCat(CAT[h.slice(4)]);
    theme(null); if (h === '#/ajustes') return viewSettings(); return viewHome();
  }

  // ---------- Registro ----------
  function defs(f, rec) { // valores por defecto de los campos
    const dflt = (x) => { const k = arr(x.k)[0]; if (x.d != null && x.d[0] !== '@' && rec.v[k] == null) rec.v[k] = x.d; };
    f.sec.forEach((s) => { if (s.t === 'fields') s.f.forEach(dflt); if (s.t === 'table' && !s.log) s.rows.forEach((r) => r.c.forEach(dflt)); });
  }
  const DYN = { '@fecha': (r) => r.h.fecha || today(), '@hora': () => now().slice(11, 16), '@ahora': () => now().slice(0, 16), '@resp': (r) => r.h.resp, '@om': (r) => r.h.om };
  function addRow(rec, s, si) { const i = rec.rows[si] || 0; if (i >= s.rows.length) return false; s.rows[i].c.forEach((c) => { if (c.d) { const v = DYN[c.d] ? DYN[c.d](rec) : c.d; if (v) rec.v[arr(c.k)[0]] = v; } }); rec.rows[si] = i + 1; return true; }
  function newRec(f, base) {
    const rec = { id: uid(), formId: f.id, createdAt: Date.now(), updatedAt: Date.now(), h: { om: '', aviso: '', fecha: today(), resp: settings.responsable, base: f.b.base ? settings.base : '', gasoducto: f.b.gasoducto ? settings.gasoducto : '', inst: '', equipo: '', tag: '' }, v: {}, c: {}, rows: {}, fotos: [], firmas: f.sign.map((g, i) => ({ nombre: i === 0 ? settings.responsable : '', legajo: i === 0 ? settings.legajo : '', img: '' })), cerrado: null };
    if (base) { ['om', 'aviso', 'resp', 'base', 'gasoducto', 'inst'].forEach((k) => (rec.h[k] = base.h[k])); f.sec.forEach((s) => { if (s.t === 'table' && /^(Patrones utilizados|Certificado del|Gases patrones)/.test(s.title)) s.rows.forEach((r) => r.c.forEach((c) => { const k = arr(c.k)[0]; if (base.v[k]) rec.v[k] = base.v[k]; })); }); rec.firmas.forEach((g, i) => (g.nombre = base.firmas[i].nombre)); }
    defs(f, rec); return rec;
  }
  const touched = () => { if (!cur || cur.cerrado) return; clearTimeout(saveT); saveT = setTimeout(flush, 400); };
  async function flush() { if (saveT && cur && !cur.cerrado) { clearTimeout(saveT); saveT = null; cur.updatedAt = Date.now(); try { await DB.put(cur); } catch (e) { toast('No se pudo guardar: sin espacio en el teléfono', 5000); } } }
  function checks(f, rec) { let tot = 0, done = 0, no = 0; f.sec.forEach((s) => { if (s.t !== 'check' || (s.optional && !rec.c['on:' + s.title])) return; s.items.forEach((it) => { if (!it.q) return; tot++; const r = rec.c[it.k] && rec.c[it.k].r; if (r) done++; if (r === 'NO') no++; }); }); return { tot, done, no }; }

  // ---------- Inicio ----------
  async function viewHome() {
    setTitle('Mantenimiento tgs', 'Formularios para la orden SAP', false);
    const all = (await DB.all()).filter((r) => FORM[r.formId]).sort((a, b) => b.updatedAt - a.updatedAt);
    const list = all.filter((r) => filter === 'todos' || (filter === 'borr' ? !r.cerrado : r.cerrado));
    view.innerHTML = `${DB.volatile ? '<div class="alert warn">Este navegador no guarda datos en el teléfono: los registros se pierden al cerrar. Abrí la app desde Chrome o Safari e instalala en la pantalla de inicio.</div>' : ''}
      <div class="hello"><img src="img/logo-tgs.png" alt="tgs"><div><b>${settings.responsable ? 'Hola, ' + esc(settings.responsable.split(' ')[0]) : '¿Qué vas a hacer hoy?'}</b><span>Elegí la actividad y después el formulario.</span></div></div>
      ${!settings.responsable ? '<div class="alert info">Cargá tu nombre y tu base en <b>Ajustes</b> (⚙) para que se completen solos en cada formulario.</div>' : ''}
      <div class="cats">${CATS.map((c) => `<button class="cat" data-c="${c.id}" style="--c:${c.c};--t:${c.t};--a:${c.a}"><div class="art">${ICON(c.i)}</div><div class="tx"><b>${c.n}</b><span>${c.d}</span></div></button>`).join('')}</div>
      <div class="hd2"><span>Mis registros</span><span>${all.length}</span></div>
      <div class="tabs">${[['todos', 'Todos'], ['borr', 'En curso'], ['cerr', 'Cerrados']].map(([k, t]) => `<button class="tab ${filter === k ? 'on' : ''}" data-f="${k}">${t}</button>`).join('')}</div>
      <div id="list">${list.map(recRow).join('') || `<div class="empty"><b>${all.length ? 'Nada en este filtro' : 'Todavía no hay registros'}</b>${all.length ? '' : 'Tocá una actividad para empezar el primero.'}</div>`}</div>`;
    $$('.cat').forEach((b) => (b.onclick = () => go('#/c/' + b.dataset.c)));
    $$('.tab').forEach((b) => (b.onclick = async () => { filter = b.dataset.f; const y = scrollY; await viewHome(); scrollTo(0, y); }));
    $$('.rec').forEach((b) => (b.onclick = () => go('#/r/' + b.dataset.id)));
  }
  function recRow(r) {
    const f = FORM[r.formId], c = CAT[f.cat], s = checks(f, r);
    const st = r.cerrado ? '<span class="pill ok">Cerrado</span>' : `<span class="pill warn">${s.tot ? s.done + '/' + s.tot : 'En curso'}</span>`;
    return `<div class="rec" role="button" tabindex="0" data-id="${r.id}" style="--navy:${c.c};--t:${c.t};--a:${c.a}"><div class="ic">${ICON(f.icon)}</div><div class="t"><b>${esc(r.h.tag || r.h.inst || r.h.base || f.title)}</b><span>${esc(f.code)} · ${r.h.om ? 'OM ' + esc(r.h.om) : 'sin OM'} · ${fmt(r.h.fecha)}</span></div>${st}</div>`;
  }

  // ---------- Actividad: elegir formulario ----------
  const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  function viewCat(c) {
    theme(c); setTitle(c.n, c.d, true); const fs = CATALOG.filter((f) => f.cat === c.id);
    view.innerHTML = `<div class="banner"><div class="art">${ICON(c.i)}</div><div><b>${fs.length === 1 ? '1 formulario' : fs.length + ' formularios'}</b><span class="small">Tocá el que corresponde a la tarea.</span></div></div>${fs.length > 5 ? '<input class="search" id="q" placeholder="Buscar por nombre o código…" aria-label="Buscar formulario" autocomplete="off">' : ''}<div id="fl"></div>`;
    const draw = () => { const q = norm($('#q') ? $('#q').value : ''); $('#fl').innerHTML = fs.filter((f) => norm(f.title + ' ' + f.code).includes(q)).map((f) => `<button class="frm" data-id="${f.id}"><span class="art">${ICON(f.icon)}</span><span class="t"><b>${esc(f.title)}</b><small>${esc(f.code)}</small></span></button>`).join('') || '<div class="empty"><b>Sin resultados</b>Probá con otra palabra.</div>';
      $$('.frm').forEach((b) => (b.onclick = async () => { const rec = newRec(FORM[b.dataset.id]); await DB.put(rec); go('#/r/' + rec.id); })); };
    if ($('#q')) $('#q').oninput = draw; draw();
  }

  // ---------- Formulario ----------
  let F = null, ro = false;
  const dis = () => (ro ? 'disabled' : '');
  const opt = (o) => (Array.isArray(o) ? o : [o, o]);
  function field(x, bare) {
    const k = arr(x.k)[0], v = cur.v[k] ?? '', A = `data-k="${esc(k)}" ${dis()} aria-label="${esc(x.l)}"`; let e;
    if (x.t === 'pick') return pickHtml(x);
    if (x.t === 'sel') { const o = x.o.map(opt); e = `<select ${A}>${o.some((q) => q[0] === '') || x.d != null ? '' : '<option value="">Elegir…</option>'}${v !== '' && !o.some((q) => q[0] === v) ? `<option selected>${esc(v)}</option>` : ''}${o.map(([a, b]) => `<option value="${esc(a)}" ${a === v ? 'selected' : ''}>${esc(a[0] === '=' ? 'Unidad del instrumento' : b || '—')}</option>`).join('')}</select>`; }
    else if (x.t === 'area') e = `<textarea rows="${bare ? 1 : 3}" ${A}>${esc(v)}</textarea>`;
    else { const ty = { date: 'date', time: 'time', datetime: 'datetime-local' }[x.t] || 'text'; e = `<input type="${ty}" ${x.t === 'num' ? 'inputmode="decimal"' : ''} value="${esc(v)}" ${A} autocomplete="off">`; }
    if (bare) return e;
    const g = x.prog && !ro ? `<button type="button" class="obsbtn" style="padding:6px 0 0" data-gps="${esc(k)}">Usar GPS</button>` : '';
    return `<label class="f ${x.req ? 'req' : ''} ${x.t === 'area' || x.l.length > 34 || /^(Observaciones|Localización|Ubicación|Denominación|Descripción|Dirección|Razón|Sector de alm)/.test(x.l) ? 'fw' : ''}" data-w="${esc(k)}"><span>${esc(x.l)}</span>${e}${g}</label>`;
  }
  function pickHtml(x) { const o = Object.keys(x.m); return `<div class="pk ${x.req ? 'req' : ''} ${o.length > 2 || x.mark !== 'x' ? 'fw' : ''}" data-w="${esc(x.k)}"><span>${esc(x.l)}</span><div class="seg flat" data-p="${esc(x.k)}">${o.map((q) => `<button type="button" class="neu ${cur.v[x.k] === q ? 'on' : ''}" data-v="${esc(q)}" ${dis()}>${esc(q === 'SI' ? 'Sí' : q === 'NO' ? 'No' : q)}</button>`).join('')}</div></div>`; }
  const cap = (t) => { t = t.trim(); if (t.length > 6 && t === t.toUpperCase()) { t = t.toLowerCase().replace(/\b(gas|cgn|igv|co2|plc|ups|tc|pecc´s|std|ttcc|s\/bibliot1)\b/g, (w) => (w === 'gas' ? w : w.toUpperCase())); t = t[0].toUpperCase() + t.slice(1); } return t; };
  function rowSum(r) { return r.c.map((c) => { let v = cur.v[arr(c.k)[0]]; if (!v || c.t === 'sel' && v === c.d) return ''; if (c.t === 'date') v = fmt(v); if (c.t === 'datetime') v = fmt(v.slice(0, 10)) + ' ' + v.slice(11); return v; }).filter(Boolean).slice(0, 4).join(' · '); }

  function secHtml(s, si) {
    if (s.t === 'chart') return '';
    if (s.t === 'fields') { const b = `<div class="grid2">${s.f.map((x) => field(x)).join('')}</div>`; return s.fold ? `<details class="card"><summary>${esc(s.title)}</summary>${b}</details>` : `<div class="card"><h2>${esc(s.title)}</h2>${b}</div>`; }
    if (s.t === 'matrix') return `<div class="card"><h2>${esc(s.title)}</h2><div class="small muted" style="margin-bottom:6px">${esc(s.help)}</div>${s.rows.map((r) => `<div class="mx" data-mx="${esc(r.k)}"><span>${esc(r.n)}</span>${Object.keys(r.m).map((o) => `<button type="button" data-v="${o}" aria-label="${esc(r.n)} ${o}" class="${(cur.v[r.k] || '').includes(o) ? 'on' : ''}" ${dis()}>${o}</button>`).join('')}</div>`).join('')}</div>`;
    if (s.t === 'out') return `<div class="card" data-out="${si}"><h2>${esc(s.title)}</h2><div class="outs">${s.f.map((o, i) => `<span>${esc(o.l)}</span><b data-o="${i}">—</b>`).join('')}</div>${s.verdict ? '<div class="verd" data-verd></div>' : ''}</div>`;
    if (s.t === 'table' && s.log) { const n = cur.rows[si] || 0; return `<div class="card" data-log="${si}"><h2>${esc(s.title)} <span class="pill">${n}</span></h2>${s.rows.slice(0, n).map((r, i) => `<details class="rowc" data-row="${i}"><summary><span class="n">${i + 1}</span><span class="s">${esc(rowSum(r) || 'Sin datos')}</span></summary><div class="in"><div class="grid2">${r.c.map((c) => field(c)).join('')}</div>${(s.outs || []).length ? `<div class="alert info" style="margin:10px 0 0" data-lo="${i}"></div>` : ''}</div></details>`).join('')}${ro ? '' : `<div class="row"><button type="button" class="btn" data-add="${si}">+ Agregar renglón</button>${n ? `<button type="button" class="btn danger" data-rm="${si}">Quitar el último</button>` : ''}</div>`}</div>`; }
    if (s.t === 'table') { const cols = s.rows[0].c; const T = `<div class="scroll"><table class="tbl"><tr><th></th>${cols.map((c) => `<th>${esc(c.l)}</th>`).join('')}</tr>${s.rows.map((r) => `<tr><td class="c">${esc(r.n)}</td>${r.c.map((c) => `<td data-td="${esc(arr(c.k)[0])}">${field(c, 1)}</td>`).join('')}</tr>`).join('')}</table></div>`; return s.calc ? `<details class="card" data-tb="${si}"><summary>${esc(s.title)}</summary>${T}</details>` : `<div class="card" data-tb="${si}"><h2>${esc(s.title)}</h2>${T}</div>`; }
    if (s.t === 'check') {
      let last = null, h = ''; const neu = /requiere ajuste|Tareas a realizar/.test(s.title) || s.opts.SI === 'SÍ' && /switches|transmisores/i.test(s.title);
      s.items.forEach((it, i) => { const r = cur.c[it.k] || {}; if (it.sec && it.sec !== last) { h += `<div class="sec">${esc(it.sec)}</div>`; last = it.sec; }
        const rg = s.rango && RANGOS[it.tag] ? `<div class="small muted">Rango: ${esc(RANGOS[it.tag])}</div>` : '';
        h += `<div class="item" data-it="${esc(it.k)}"><div class="q">${it.n || !s.rango ? `<span class="num">${esc(it.n || i + 1)}</span>` : ''}<div style="flex:1">${it.q ? `<p>${it.tag ? `<span class="tagx">${esc(it.tag)}</span>` : ''}${esc(cap(it.q))}</p>` : `<input class="search" style="margin:0" placeholder="Tarea adicional (opcional)" aria-label="Tarea adicional" data-q value="${esc(r.q)}" ${dis()}>`}${rg}${it.help ? `<div class="small muted">${esc(it.help)}</div>` : ''}</div></div>
          <div class="seg">${Object.entries(s.opts).map(([o, l]) => `<button type="button" class="${o} ${neu ? 'neu' : ''} ${r.r === o ? 'on' : ''}" data-r="${o}" ${dis()}>${esc(l)}</button>`).join('')}</div>
          ${it.obs ? `<div class="sub ${r.obs ? '' : 'hidden'}"><input placeholder="Observación" aria-label="Observación" data-ob value="${esc(r.obs)}" ${dis()}></div>${r.obs || ro ? '' : '<button type="button" class="obsbtn" data-oo>+ Observación</button>'}` : ''}</div>`; });
      const on = !s.optional || cur.c['on:' + s.title];
      return `<div class="card" data-ck="${si}">${s.optional ? `<label class="switch"><input type="checkbox" data-on="${esc(s.title)}" ${on ? 'checked' : ''} ${dis()}>${esc(s.title)}</label>` : `<h2>${esc(s.title)} <span class="pill" data-pg></span></h2>`}<div data-body class="${on ? '' : 'hidden'}">${s.help ? `<div class="small muted">${esc(s.help)}</div>` : ''}${h}</div></div>`;
    }
    return '';
  }

  async function viewForm(id) {
    const rec = await DB.get(id); if (!rec || !FORM[rec.formId]) return go('#/');
    const f = FORM[rec.formId], c = CAT[f.cat]; cur = rec; F = f; ro = !!rec.cerrado; theme(c); setTitle(f.title, f.code, true); backTo = ro ? '#/' : '#/c/' + f.cat;
    const all = await DB.all(), prev = (k) => [...new Set([...(k === 'base' ? settings.bases.split('\n') : k === 'gasoducto' ? settings.gasoductos.split('\n') : []), ...all.map((r) => r.h[k])].map((x) => (x || '').trim()).filter(Boolean))].slice(0, 40);
    const hk = ['om', 'fecha', 'resp', ...['aviso', 'base', 'gasoducto', 'inst', 'equipo'].filter((k) => f.b[k]), 'tag'];
    const hf = (k) => `<label class="f ${['gasoducto', 'inst'].includes(k) || (k === 'tag' && !f.b.tag) ? 'fw ' : ''}${['om', 'fecha', 'resp'].includes(k) || (k === 'tag' && f.b.tag) ? 'req' : ''}" data-w="h:${k}"><span>${esc(k === 'tag' && !f.b.tag ? 'Identificación (nombre del archivo)' : lbl(f, k))}</span><input data-h="${k}" ${k === 'fecha' ? 'type="date"' : ''} ${['om', 'aviso', 'equipo'].includes(k) ? 'inputmode="numeric"' : ''} ${['fecha', 'om'].includes(k) ? '' : `list="dl-${k}"`} value="${esc(rec.h[k])}" ${dis()} autocomplete="off">${['fecha', 'om'].includes(k) ? '' : `<datalist id="dl-${k}">${prev(k).map((v) => `<option value="${esc(v)}">`).join('')}</datalist>`}</label>`;
    view.innerHTML = `${ro ? `<div class="alert ok"><b>Registro cerrado</b> el ${new Date(rec.cerrado.at).toLocaleString('es-AR')} · huella <span class="code" style="padding:1px 6px">${rec.cerrado.hash}</span><br>Para cambiar algo, usá <b>Reabrir</b>: se genera una huella nueva.</div>` : ''}
      <div class="banner"><div class="art">${ICON(f.icon)}</div><div><b>${esc(f.title)}</b><small>${esc(f.code)}</small></div></div>
      <div class="card"><h2>Datos de la orden</h2><div class="grid2">${hk.map(hf).join('')}</div></div>
      ${f.sec.map((s, i) => `<div id="s${i}">${secHtml(s, i)}</div>`).join('')}
      <div class="card"><h2>Fotos de evidencia <span class="pill" id="nf"></span></h2>${ro ? '' : '<div class="row"><label class="btn"><input type="file" accept="image/*" capture="environment" data-foto hidden>Sacar foto</label><label class="btn"><input type="file" accept="image/*" multiple data-foto hidden>Elegir de la galería</label></div>'}<div class="thumbs" id="thumbs"></div></div>
      <div class="card"><h2>Firmas</h2>${f.sign.map((g, i) => sigBlock(g, i)).join('<div style="height:16px"></div>')}</div>
      <div class="card"><h2>Acciones</h2><div class="row"><button class="btn" id="dupBtn">Duplicar para otro equipo</button>${ro ? '<button class="btn" id="copyBtn">Copiar resumen para SAP</button><button class="btn" id="reBtn">Reabrir</button>' : ''}<button class="btn danger" id="delBtn">Eliminar</button></div></div>`;
    bar.innerHTML = ro ? '<div class="bottombar"><button class="btn" id="pdfBtn">Descargar PDF</button><button class="btn primary" id="shareBtn">Compartir PDF</button></div>' : '<div class="bottombar"><button class="btn" id="pdfBtn">PDF borrador</button><button class="btn primary" id="closeBtn">Cerrar y generar PDF</button></div>';
    bind(rec, f);
  }
  function sigBlock(g, i) { const s = cur.firmas[i]; return `<div class="grid2"><label class="f ${g.req ? 'req' : ''}" data-w="sig${i}"><span>${esc(g.r)} – nombre y apellido</span><input data-fn="${i}" value="${esc(s.nombre)}" ${dis()} autocomplete="off"></label><label class="f"><span>Legajo</span><input data-fl="${i}" inputmode="numeric" value="${esc(s.legajo)}" ${dis()} autocomplete="off"></label></div><div class="sig" data-sig="${i}">${s.img ? `<img src="${s.img}" alt="Firma de ${esc(g.r)}">` : '<canvas></canvas><div class="hint">Firmá con el dedo</div>'}</div>${ro ? '' : `<div style="text-align:right;margin-top:4px"><button class="btn" style="min-height:36px;font-size:13px" data-sclr="${i}">Borrar firma</button></div>`}`; }

  const isBad = (v) => typeof v === 'string' && /^no\b|no aceptad|no apt|erron/i.test(v);
  function refresh() { // visibilidad, cálculos y avance
    const f = F, rec = cur; if (!rec) return; const C = CALC.calc(f, rec);
    f.sec.forEach((s, si) => {
      const el = $('#s' + si); if (!el) return;
      if (s.show) el.classList.toggle('hidden', !visible(rec, { sec: s }));
      if (s.t === 'fields') s.f.forEach((x) => { if (x.show) { const w = $(`[data-w="${CSS.escape(arr(x.k)[0])}"]`, el); if (w) w.classList.toggle('hidden', !visible(rec, x)); } });
      if (s.t === 'table' && !s.log) s.rows.forEach((r) => r.c.forEach((c) => { if (!c.show && !c.minv) return; const td = $(`[data-td="${CSS.escape(arr(c.k)[0])}"]`, el), on = visible(rec, c); if (td) { td.classList.toggle('off', !on); const i = td.firstElementChild; i.disabled = ro || !on; } }));
      if (s.t === 'out') {
        s.f.forEach((o, i) => { const v = arr(o.k).map((k) => { const x = C.get(k), cc = (f.cells[k] || [])[0]; return x == null ? '—' : fmt(x, typeof x === 'number' && cc ? cc.dec : null); }).join(' / '); const b = $(`[data-o="${i}"]`, el); b.textContent = v; b.style.color = /\bNo\b/.test(v) ? 'var(--nc)' : ''; });
        const vd = $('[data-verd]', el); if (vd) { const v = C.verdict(); vd.textContent = v || (C.miss ? `Faltan ${C.miss} dato${C.miss > 1 ? 's' : ''} para calcular el resultado` : 'Sin resultado: revisá los valores cargados'); vd.className = 'verd ' + (v ? (/no aceptad/i.test(v) ? 'nc' : 'ok') : ''); }
      }
      if (s.t === 'table' && s.outs) $$('[data-lo]', el).forEach((d) => { const k0 = arr(s.rows[+d.dataset.lo].c[0].k)[0], [sh, a] = k0.split('!'), row = a.match(/\d+/)[0]; const t = s.outs.map((c) => C.get(`${sh}!${c}${row}`)).filter((x) => x != null); d.textContent = t.length ? 'Cumple: ' + t.join(' · ') : 'Cargá el valor medido para evaluar.'; d.className = 'alert ' + (t.length ? (t[0] === 'NO' ? 'nc' : 'ok') : 'info'); });
      if (s.t === 'check') { const p = $('[data-pg]', el); if (p) { const its = s.items.filter((i) => i.q), dn = its.filter((i) => rec.c[i.k] && rec.c[i.k].r).length; p.textContent = `${dn}/${its.length}`; p.className = 'pill ' + (dn === its.length ? 'ok' : 'warn'); } }
    });
    const w = (f.warn || []).filter((k) => isBad(C.get(k)) || /erron/i.test(C.get(k) || '')); let a = $('#warnA');
    if (w.length) { if (!a) { a = document.createElement('div'); a.id = 'warnA'; a.className = 'alert warn'; const o = $('[data-out]'); if (o) o.before(a); } a.innerHTML = `<b>Revisá las lecturas:</b> ${w.length} valor${w.length > 1 ? 'es' : ''} fuera de lo esperado respecto del punto de calibración o del patrón.`; } else if (a) a.remove();
  }
  function redraw(si, open) { const el = $('#s' + si); el.innerHTML = secHtml(F.sec[si], si); bindSec(el); refresh(); if (open != null) { const d = $(`[data-row="${open}"]`, el); if (d) { d.open = true; d.scrollIntoView({ block: 'center' }); } } }
  function bindSec(root) {
    const rec = cur;
    $$('[data-k]', root).forEach((e) => (e.oninput = e.onchange = () => { const k = e.dataset.k; if (rec.v[k] === e.value) return; rec.v[k] = e.value; prod(e); const d = e.closest('.rowc'); if (d) { const si = +d.closest('[data-log]').dataset.log; $('.s', d).textContent = rowSum(F.sec[si].rows[+d.dataset.row]) || 'Sin datos'; } unmiss(e); refresh(); touched(); }));
    $$('[data-p]', root).forEach((g) => $$('button', g).forEach((b) => (b.onclick = () => { const k = g.dataset.p; rec.v[k] = rec.v[k] === b.dataset.v ? '' : b.dataset.v; $$('button', g).forEach((x) => x.classList.toggle('on', x.dataset.v === rec.v[k])); unmiss(g); const d = g.closest('.rowc'); if (d) { const si = +d.closest('[data-log]').dataset.log; $('.s', d).textContent = rowSum(F.sec[si].rows[+d.dataset.row]) || 'Sin datos'; } touched(); })));
    $$('[data-mx]', root).forEach((g) => $$('button', g).forEach((b) => (b.onclick = () => { const k = g.dataset.mx, o = b.dataset.v, v = rec.v[k] || ''; rec.v[k] = v.includes(o) ? v.replace(o, '') : v + o; b.classList.toggle('on'); touched(); })));
    $$('[data-it]', root).forEach((el) => { const k = el.dataset.it, R = () => (rec.c[k] = rec.c[k] || {});
      $$('[data-r]', el).forEach((b) => (b.onclick = () => { const r = R(); r.r = r.r === b.dataset.r ? '' : b.dataset.r; $$('[data-r]', el).forEach((x) => x.classList.toggle('on', x.dataset.r === r.r)); if (r.r === 'NO' && !b.classList.contains('neu')) showObs(el); unmiss(el); refresh(); touched(); }));
      const ob = $('[data-ob]', el), oo = $('[data-oo]', el), q = $('[data-q]', el); if (ob) ob.oninput = () => { R().obs = ob.value; touched(); }; if (oo) oo.onclick = () => { showObs(el); ob.focus(); }; if (q) q.oninput = () => { R().q = q.value; touched(); }; });
    $$('[data-on]', root).forEach((e) => (e.onchange = () => { rec.c['on:' + e.dataset.on] = e.checked; e.closest('.card').querySelector('[data-body]').classList.toggle('hidden', !e.checked); touched(); }));
    $$('[data-add]', root).forEach((b) => (b.onclick = () => { const si = +b.dataset.add; if (!addRow(rec, F.sec[si], si)) return toast(`El formulario tiene ${F.sec[si].rows.length} renglones. Usá "Duplicar" para seguir en otra hoja.`, 4500); touched(); redraw(si, rec.rows[si] - 1); }));
    $$('[data-rm]', root).forEach((b) => (b.onclick = async () => { const si = +b.dataset.rm, i = rec.rows[si] - 1, r = F.sec[si].rows[i]; if (rowSum(r) && !(await dialog('Quitar renglón', `<p>Se borra el renglón ${i + 1}: ${esc(rowSum(r))}</p>`, [{ t: 'Cancelar', v: 0 }, { t: 'Quitar', v: 1, cls: 'danger' }]))) return; r.c.forEach((c) => delete rec.v[arr(c.k)[0]]); rec.rows[si] = i; touched(); redraw(si); }));
    $$('[data-gps]', root).forEach((b) => (b.onclick = (ev) => { ev.preventDefault(); if (!navigator.geolocation) return toast('Este teléfono no permite usar el GPS'); b.textContent = 'Buscando…'; navigator.geolocation.getCurrentPosition((p) => { const k = b.dataset.gps, i = $(`[data-k="${CSS.escape(k)}"]`), t = p.coords.latitude.toFixed(5) + ', ' + p.coords.longitude.toFixed(5); i.value = i.value ? `${i.value} (${t})` : t; rec.v[k] = i.value; b.textContent = 'Usar GPS'; touched(); }, () => { b.textContent = 'Usar GPS'; toast('No se pudo obtener la ubicación'); }, { enableHighAccuracy: true, timeout: 15000 }); }));
  }
  function prod(e) { // sugerencia de potencia = tensión x corriente (termogenerador)
    const d = e.closest('.rowc'); if (!d) return; const s = F.sec[+d.closest('[data-log]').dataset.log], r = s.rows[+d.dataset.row], c = r.c.find((x) => x.prod); if (!c || e.dataset.k === arr(c.k)[0]) return;
    const row = c.k.match(/\d+$/)[0], n = c.prod.map((x) => parseFloat(String(cur.v[`0!${x}${row}`] || '').replace(',', '.'))); if (!c.prod.some((x) => e.dataset.k === `0!${x}${row}`) || n.some((x) => !isFinite(x))) return; const v = String(+(n[0] * n[1]).toFixed(1)).replace('.', ','); cur.v[c.k] = v; $(`[data-k="${CSS.escape(c.k)}"]`, d).value = v;
  }
  function showObs(el) { const s = $('.sub', el), o = $('[data-oo]', el); if (s) s.classList.remove('hidden'); if (o) o.remove(); }
  const unmiss = (e) => { const m = e.closest('.miss'); if (m) m.classList.remove('miss'); };

  function bind(rec, f) {
    bindSec(view); refresh();
    $$('[data-h]').forEach((e) => (e.oninput = () => { rec.h[e.dataset.h] = e.value; if (e.dataset.h === 'resp' && rec.firmas[0] && (!rec.firmas[0].nombre || rec.firmas[0].auto)) { rec.firmas[0].nombre = e.value; rec.firmas[0].auto = 1; const n = $('[data-fn="0"]'); if (n) n.value = e.value; } unmiss(e); touched(); }));
    const thumbs = () => { $('#nf').textContent = rec.fotos.length; $('#thumbs').innerHTML = rec.fotos.map((p, i) => `<div class="thumb"><img src="${p.data}" alt="Foto ${i + 1}">${ro ? '' : `<button data-fd="${i}" aria-label="Quitar foto ${i + 1}">×</button>`}<input data-fc="${i}" placeholder="Leyenda" aria-label="Leyenda de la foto ${i + 1}" value="${esc(p.cap)}" ${dis()}></div>`).join(''); $$('[data-fd]').forEach((b) => (b.onclick = () => { rec.fotos.splice(+b.dataset.fd, 1); thumbs(); touched(); })); $$('[data-fc]').forEach((e) => (e.oninput = () => { rec.fotos[e.dataset.fc].cap = e.value; touched(); })); };
    thumbs();
    $$('[data-foto]').forEach((fi) => (fi.onchange = async () => { for (const x of [...fi.files]) { try { rec.fotos.push(await shrink(x)); } catch (e) { toast('No se pudo leer la foto'); } } fi.value = ''; thumbs(); touched(); }));
    $$('[data-fn]').forEach((e) => (e.oninput = () => { const s = rec.firmas[e.dataset.fn]; s.nombre = e.value; delete s.auto; unmiss(e); touched(); }));
    $$('[data-fl]').forEach((e) => (e.oninput = () => { rec.firmas[e.dataset.fl].legajo = e.value; touched(); }));
    if (!ro) $$('.sig').forEach((s) => sigPad(s, rec));
    $$('[data-sclr]').forEach((b) => (b.onclick = () => { const i = b.dataset.sclr; rec.firmas[i].img = ''; const s = $(`[data-sig="${i}"]`); s.innerHTML = '<canvas></canvas><div class="hint">Firmá con el dedo</div>'; sigPad(s, rec); touched(); }));
    $('#pdfBtn').onclick = () => openPdf(rec, f, false); if ($('#shareBtn')) $('#shareBtn').onclick = () => openPdf(rec, f, true); if ($('#closeBtn')) $('#closeBtn').onclick = () => closeRec(rec, f);
    $('#dupBtn').onclick = async () => { await flush(); const n = newRec(f, rec); await DB.put(n); toast('Copia creada: misma orden y patrones. Cargá el nuevo equipo.'); go('#/r/' + n.id); };
    $('#delBtn').onclick = async () => { if (await dialog('Eliminar registro', `<p>Se borra del teléfono el registro <b>${esc(rec.h.tag || rec.id)}</b>${rec.cerrado ? ' (cerrado)' : ''}. No se puede deshacer.</p>`, [{ t: 'Cancelar', v: 0 }, { t: 'Eliminar', v: 1, cls: 'danger' }])) { clearTimeout(saveT); saveT = null; await DB.del(rec.id); cur = null; go('#/'); } };
    if ($('#reBtn')) $('#reBtn').onclick = async () => { if (await dialog('Reabrir registro', '<p>Vas a poder modificarlo. Las firmas se borran y hay que volver a firmar al cerrarlo.</p>', [{ t: 'Cancelar', v: 0 }, { t: 'Reabrir', v: 1, cls: 'primary' }])) { rec.cerrado = null; rec.firmas.forEach((s) => (s.img = '')); await DB.put(rec); viewForm(rec.id); } };
    if ($('#copyBtn')) $('#copyBtn').onclick = async () => { const t = summary(rec, f); try { await navigator.clipboard.writeText(t); toast('Resumen copiado: pegalo en el texto de la OM'); } catch (e) { dialog('Resumen para SAP', `<textarea rows="10" style="width:100%">${esc(t)}</textarea>`, [{ t: 'Cerrar', v: 1 }]); } };
  }
  function summary(rec, f) {
    const L = [`${f.code} - ${f.title}`, `Fecha: ${fmt(rec.h.fecha)}  Responsable: ${rec.h.resp}`]; const loc = [rec.h.gasoducto, rec.h.base, rec.h.inst, rec.h.equipo && 'Eq. ' + rec.h.equipo, rec.h.tag].filter(Boolean).join(' / '); if (loc) L.push(loc);
    const C = CALC.calc(f, rec), v = C.verdict(); if (v) L.push('Resultado: ' + v);
    f.sec.forEach((s) => { if (s.t === 'fields') s.f.forEach((x) => { const y = rec.v[arr(x.k)[0]]; if (/resultado/i.test(x.l) && y) L.push(`${s.title === x.l ? '' : s.title.replace(/^Resultado – /, '') + ': '}${y}`); });
      if (s.t === 'check' && (!s.optional || rec.c['on:' + s.title])) s.items.forEach((it) => { const r = rec.c[it.k] || {}; if (r.r === 'NO' && s.opts.NO !== undefined && !/realizar|ajuste/.test(s.title) || r.obs) L.push(`- ${it.tag ? it.tag + ' ' : ''}${cap(it.q || r.q || '')}: ${r.r ? s.opts[r.r] : ''}${r.obs ? ' - ' + r.obs : ''}`); }); });
    L.push(`ID ${rec.id} - huella ${rec.cerrado ? rec.cerrado.hash : ''}`); return L.join('\n');
  }

  function sigPad(s, rec) {
    const cv = $('canvas', s); if (!cv) return; const r = window.devicePixelRatio || 1, b = cv.getBoundingClientRect(); cv.width = b.width * r; cv.height = b.height * r; const g = cv.getContext('2d'); g.scale(r, r); g.lineWidth = 2.4; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = '#101d5a';
    let p = null, t = null; const at = (e) => { const q = cv.getBoundingClientRect(); return [e.clientX - q.left, e.clientY - q.top]; };
    cv.onpointerdown = (e) => { e.preventDefault(); cv.setPointerCapture(e.pointerId); clearTimeout(t); $('.hint', s).style.display = 'none'; p = at(e); };
    cv.onpointermove = (e) => { if (!p) return; const q = at(e); g.beginPath(); g.moveTo(...p); g.lineTo(...q); g.stroke(); p = q; };
    cv.onpointerup = cv.onpointercancel = () => { if (!p) return; p = null; const x = rec.firmas[s.dataset.sig]; x.img = trim(cv); x.fecha = today(); touched(); };
  }
  function trim(cv) {
    const w = cv.width, h = cv.height, d = cv.getContext('2d').getImageData(0, 0, w, h).data; let x0 = w, y0 = h, x1 = 0, y1 = 0;
    for (let y = 0; y < h; y += 2) for (let x = 0; x < w; x += 2) if (d[(y * w + x) * 4 + 3] > 10) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    if (x1 <= x0) return ''; const pad = 6, tw = x1 - x0 + pad * 2, th = y1 - y0 + pad * 2, k = Math.min(1, 500 / tw, 180 / th), t = document.createElement('canvas'); t.width = Math.round(tw * k); t.height = Math.round(th * k); t.getContext('2d').drawImage(cv, x0 - pad, y0 - pad, tw, th, 0, 0, t.width, t.height); return t.toDataURL('image/png');
  }
  function shrink(file) { return new Promise((res, rej) => { const img = new Image(), url = URL.createObjectURL(file); img.onload = () => { const s = Math.min(1, 1400 / Math.max(img.width, img.height)), c = document.createElement('canvas'); c.width = Math.round(img.width * s); c.height = Math.round(img.height * s); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url); res({ data: c.toDataURL('image/jpeg', .72), w: c.width, h: c.height, cap: '' }); }; img.onerror = rej; img.src = url; }); }

  // ---------- Validación y cierre ----------
  function validate(rec, f) {
    const e = []; const add = (t, sel) => e.push({ t, sel });
    ['om', 'fecha', 'resp', ...(f.b.tag ? ['tag'] : [])].forEach((k) => { if (!String(rec.h[k] || '').trim()) add(lbl(f, k), `[data-w="h:${k}"]`); });
    f.sec.forEach((s) => { if (s.t === 'fields') s.f.forEach((x) => { const k = arr(x.k)[0]; if (x.req && visible(rec, x) && !String(rec.v[k] ?? '').trim()) add(x.l, `[data-w="${CSS.escape(k)}"]`); }); });
    f.sign.forEach((g, i) => { const s = rec.firmas[i]; if (g.req && (!s.nombre || !s.img)) add(`Firma y nombre: ${g.r}`, `[data-w="sig${i}"]`); else if (s.img && !s.nombre) add(`Nombre de quien firma: ${g.r}`, `[data-w="sig${i}"]`); });
    const w = [], pend = []; f.sec.forEach((s, si) => { if (s.t === 'check' && (!s.optional || rec.c['on:' + s.title])) s.items.forEach((it) => { const r = rec.c[it.k] || {}; if (it.q && !r.r) pend.push(it.k); }); if (s.t === 'table' && s.log && !rec.rows[si] && !s.outs) w.push(`"${s.title}" no tiene renglones cargados`); });
    if (pend.length) w.push(`${pend.length} punto${pend.length > 1 ? 's' : ''} de verificación sin responder`);
    const C = CALC.calc(f, rec); if (C.miss) w.push(`Faltan ${C.miss} datos para calcular el resultado`); const v = C.verdict(); if (v && /no aceptad/i.test(v)) w.push('Resultado: ' + v);
    return { e, w, pend };
  }
  async function hashRec(rec) {
    const o = JSON.stringify({ ...rec, cerrado: null, updatedAt: 0 });
    try { const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(o)); return [...new Uint8Array(b)].slice(0, 6).map((x) => x.toString(16).padStart(2, '0')).join('').toUpperCase(); }
    catch (e) { let h = 2166136261; for (let i = 0; i < o.length; i++) { h ^= o.charCodeAt(i); h = Math.imul(h, 16777619); } return ('00000000' + (h >>> 0).toString(16)).slice(-8).toUpperCase(); }
  }
  async function closeRec(rec, f) {
    await flush(); const { e, w, pend } = validate(rec, f); $$('.miss').forEach((x) => x.classList.remove('miss'));
    if (e.length) { e.forEach((x) => { const q = $(x.sel); if (q) q.classList.add('miss'); }); await dialog('Falta completar', `<div class="alert warn" style="margin:0">Para cerrar el registro completá:<ul>${e.map((x) => `<li>${esc(x.t)}</li>`).join('')}</ul></div>`, [{ t: 'Ir al primero', v: 1, cls: 'primary' }]); const q = $(e[0].sel); if (q) { const d = q.closest('details'); if (d) d.open = true; q.scrollIntoView({ behavior: 'smooth', block: 'center' }); } return; }
    const r = await dialog('Cerrar registro', `${w.length ? `<div class="alert warn">Antes de cerrar, tené en cuenta:<ul>${w.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>` : ''}<p>Al cerrar, el registro queda bloqueado con una huella digital que figura al pie del PDF.</p>`, [{ t: w.length ? 'Volver y completar' : 'Cancelar', v: 0 }, { t: w.length ? 'Cerrar igual' : 'Cerrar y generar PDF', v: 1, cls: 'primary' }]);
    if (!r) { if (r === 0 && pend.length) { pend.forEach((k) => { const q = $(`[data-it="${CSS.escape(k)}"]`); if (q) q.classList.add('miss'); }); const q = $('.item.miss'); if (q) q.scrollIntoView({ block: 'center' }); } return; }
    rec.updatedAt = Date.now(); rec.cerrado = { at: Date.now(), hash: await hashRec(rec) }; await DB.put(rec); await viewForm(rec.id); scrollTo(0, 0); toast('Registro cerrado. Ya podés compartir el PDF.', 4000);
  }
  async function openPdf(rec, f, share) {
    await flush(); const b = document.activeElement; if (b && b.tagName === 'BUTTON') b.disabled = true; toast('Generando PDF…', 1500); let bytes;
    try { bytes = await PDFGEN.build(rec, f); } catch (e) { console.error(e); toast('No se pudo generar el PDF: ' + e.message, 6000); return; } finally { if (b && b.tagName === 'BUTTON') b.disabled = false; }
    const name = PDFGEN.fileName(rec, f), blob = new Blob([bytes], { type: 'application/pdf' }), file = new File([blob], name, { type: 'application/pdf' });
    if (share && navigator.canShare && navigator.canShare({ files: [file] })) { try { await navigator.share({ files: [file], title: name, text: `${f.code} · ${f.title}${rec.h.om ? ' · OM ' + rec.h.om : ''}` }); return; } catch (e) { if (e.name === 'AbortError') return; } }
    dl(blob, name); toast('PDF descargado: ' + name, 3500);
  }
  function dl(blob, name) { const a = document.createElement('a'), u = URL.createObjectURL(blob); a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); }

  // ---------- Ajustes ----------
  async function viewSettings() {
    setTitle('Ajustes', 'Se guardan solo en este teléfono', true); const all = await DB.all(), li = (k) => `<datalist id="s-${k}">${settings[k + 's'].split('\n').filter(Boolean).map((v) => `<option value="${esc(v)}">`).join('')}</datalist>`;
    view.innerHTML = `<div class="card"><h2>Mis datos</h2><div class="grid2"><label class="f"><span>Nombre y apellido</span><input data-s="responsable" value="${esc(settings.responsable)}"></label><label class="f"><span>Legajo</span><input data-s="legajo" inputmode="numeric" value="${esc(settings.legajo)}"></label><label class="f"><span>Mi base / planta</span><input data-s="base" list="s-base" value="${esc(settings.base)}">${li('base')}</label><label class="f"><span>Gasoducto habitual</span><input data-s="gasoducto" list="s-gasoducto" value="${esc(settings.gasoducto)}">${li('gasoducto')}</label></div></div>
      <div class="card"><h2>Listas para otros servicios</h2><p class="small muted" style="margin-top:0">Un nombre por línea. Aparecen como sugerencia al completar; siempre se puede escribir otro.</p><div class="grid2"><label class="f"><span>Bases y plantas</span><textarea rows="6" data-s="bases">${esc(settings.bases)}</textarea></label><label class="f"><span>Gasoductos</span><textarea rows="6" data-s="gasoductos">${esc(settings.gasoductos)}</textarea></label></div></div>
      <div class="card"><h2>Respaldo</h2><p class="small muted" style="margin-top:0">${all.length} registros en este teléfono. El respaldo incluye fotos y firmas y sirve para pasarlos a otro equipo.</p><div class="row"><button class="btn" id="expB">Exportar respaldo</button><button class="btn" id="csvB">Exportar listado (CSV)</button><label class="btn"><input type="file" accept=".json,application/json" id="impI" hidden>Importar respaldo</label></div></div>
      <div class="card"><h2>Acerca de</h2><p class="small muted" style="margin:0">${CATALOG.length} formularios en ${CATS.length} actividades. Funciona sin señal una vez abierta. Los datos quedan solo en este teléfono hasta que compartas el PDF. <span id="offl"></span></p></div>`;
    $$('[data-s]').forEach((e) => (e.oninput = () => { settings[e.dataset.s] = e.value; DB.setKV('settings', settings); }));
    $('#expB').onclick = async () => dl(new Blob([JSON.stringify({ app: 'mantenimiento-tgs', at: new Date().toISOString(), registros: await DB.all() })], { type: 'application/json' }), `respaldo-mantenimiento_${today()}.json`);
    $('#csvB').onclick = async () => { const R = [['id', 'actividad', 'codigo', 'formulario', 'om', 'aviso', 'fecha', 'responsable', 'gasoducto', 'base', 'instalacion', 'equipo', 'tag', 'estado', 'puntos', 'respondidos', 'no', 'resultado', 'fotos', 'huella']]; (await DB.all()).forEach((r) => { const f = FORM[r.formId]; if (!f) return; const s = checks(f, r); R.push([r.id, CAT[f.cat].n, f.code, f.title, r.h.om, r.h.aviso, r.h.fecha, r.h.resp, r.h.gasoducto, r.h.base, r.h.inst, r.h.equipo, r.h.tag, r.cerrado ? 'cerrado' : 'en curso', s.tot, s.done, s.no, CALC.calc(f, r).verdict() || '', r.fotos.length, r.cerrado ? r.cerrado.hash : '']); }); dl(new Blob(['\ufeff' + R.map((r) => r.map((v) => `"${String(v ?? '').replace(/^([=+@-])/, "'$1").replace(/"/g, '""')}"`).join(';')).join('\r\n')], { type: 'text/csv' }), `registros-mantenimiento_${today()}.csv`); };
    $('#impI').onchange = async (ev) => { try { const j = JSON.parse(await ev.target.files[0].text()); let n = 0; for (const r of j.registros) if (FORM[r.formId] && !(await DB.get(r.id))) { await DB.put(r); n++; } toast(`${n} registros importados`); viewSettings(); } catch (e) { toast('El archivo no es un respaldo de esta app'); } };
    if (window.caches) caches.open(window.APPV || '').then((c) => c.keys()).then((k) => { if ($('#offl')) $('#offl').textContent = k.length > 40 ? 'Lista para usar sin señal.' : 'Todavía se está descargando para usar sin señal.'; }).catch(() => {});
  }

  // ---------- Arranque ----------
  (async () => {
    const s = await DB.getKV('settings'); if (s) settings = { ...settings, ...s };
    addEventListener('visibilitychange', () => { if (document.hidden) flush(); }); route();
    if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready).then((r) => r.active && r.active.postMessage('completar')).catch(() => {});
  })();
})();
