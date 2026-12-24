// Completa la plantilla PDF del formulario oficial con los datos cargados (todo en el teléfono, sin conexión)
(function () {
  const { arr, fmt, visible } = CALC;
  const LAT = { 'Ω': 'Ohm', 'φ': 'phi', 'μ': 'u', '≤': '<=', '≥': '>=', '→': '->', '₂': '2', '₃': '3', '✓': 'OK', '−': '-', '\t': ' ' };
  const S = (t) => String(t == null ? '' : t).replace(/\r/g, '').replace(/[^\n\x20-\x7E\xA0-\xFF–—‘’“”•…€™]/g, (c) => LAT[c] ?? '');
  const cacheTpl = {};
  async function tpl(name) { return cacheTpl[name] || (cacheTpl[name] = fetch('pdf/' + name + '.pdf').then((r) => { if (!r.ok) throw new Error('No se encontró la plantilla ' + name); return r.arrayBuffer(); }).catch((e) => { delete cacheTpl[name]; throw e; })); }
  const b64 = (u) => { const s = atob(u.split(',')[1]), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; };

  function wrap(font, text, fs, w) {
    const out = [];
    S(text).split('\n').forEach((par) => {
      let l = '';
      par.split(/\s+/).forEach((wd) => {
        while (font.widthOfTextAtSize(wd, fs) > w && wd.length > 1) { // palabra más larga que la celda
          let n = wd.length; while (n > 1 && font.widthOfTextAtSize((l ? l + ' ' : '') + wd.slice(0, n), fs) > w) n--;
          if (n <= 1 && l) { out.push(l); l = ''; continue; }
          out.push((l ? l + ' ' : '') + wd.slice(0, n)); l = ''; wd = wd.slice(n);
        }
        const t = l ? l + ' ' + wd : wd;
        if (font.widthOfTextAtSize(t, fs) > w && l) { out.push(l); l = wd; } else l = t;
      });
      out.push(l);
    });
    return out;
  }

  async function build(rec, f, opt = {}) {
    const { PDFDocument, StandardFonts, rgb, degrees } = window.PDFLib;
    const C = CALC.calc(f, rec), INK = rgb(.05, .14, .48), BLK = rgb(.08, .08, .08), RED = rgb(.75, .15, .12), GRN = rgb(.08, .48, .25), GRY = rgb(.45, .45, .45);
    const vr = (f.variants || []).find((x) => rec.v[x.when[0]] === x.when[1]);
    const d = await PDFDocument.load(await tpl(f.id + (vr ? vr.sfx : '')));
    const F = await d.embedFont(StandardFonts.Helvetica), B = await d.embedFont(StandardFonts.HelveticaBold);
    const pages = d.getPages(), H = pages.map((p) => p.getHeight());
    const used = new Set(), over = [];
    const T = (p, t, x, y, fs, o = {}) => p.drawText(S(t), { x, y, size: fs, font: o.b ? B : F, color: o.c || BLK });

    // texto en una celda: una línea; si no entra, achica o parte en renglones
    function put(c, text, o = {}) {
      text = S(text).trim(); if (!text) return true;
      const p = pages[c.p], [x, y, w, h] = c.r, font = o.b ? B : F, pad = Math.min(2, w * .06), W = w - pad * 2; if (W < 2 || h < 2) return true;
      let fs = o.b ? Math.min(c.fs || 9, w < 95 ? 8.5 : 12, h * .84) : Math.min(9, h * .72), lines = [text.replace(/\n/g, ' ')];
      const one = font.widthOfTextAtSize(lines[0], fs);
      if (one > W || text.includes('\n')) {
        const f1 = fs * W / one; // achicar en una línea
        let best = text.includes('\n') ? 0 : f1, bl = lines;
        const wmax = Math.max(...text.split(/\s+/).map((z) => font.widthOfTextAtSize(z, 1)));
        for (let q = fs; q >= 3; q -= .25) { if (wmax * q > W) continue; const l = wrap(font, text, q, W); if (l.length * q * 1.12 <= h - .5) { if (q > best) { best = q; bl = l; } break; } }
        if (!best) { best = 3; bl = wrap(font, text, 3, W).slice(0, Math.floor(h / 3.4)); }
        fs = best; lines = bl;
      }
      if (fs < 3.8 && text.length > 8 && o.l) over.push([o.l, text]);
      const lh = fs * 1.12, tot = lines.length * lh, al = o.al || c.al || (w < 95 ? 'c' : 'l');
      let yy = H[c.p] - y - (h - tot) / 2 - fs * .86;
      lines.forEach((l) => { const tw = font.widthOfTextAtSize(l, fs); T(p, l, al === 'c' ? x + (w - tw) / 2 : al === 'r' ? x + w - pad - tw : x + pad, yy, fs, { b: o.b, c: o.c || INK }); yy -= lh; });
      used.add(c.p); return true;
    }
    // texto largo: respeta los renglones impresos; lo que no entra pasa al anexo
    function block(c, text, ln, label) {
      text = S(text).trim(); if (!text) return;
      const p = pages[c.p], [x, y, w, h] = c.r, W = w - 5; used.add(c.p);
      if (ln) {
        const bh = h / ln, fs = Math.min(9, bh * .72), l = wrap(F, text, fs, W);
        if (l.length <= ln) { l.forEach((t, i) => T(p, t, x + 2.5, H[c.p] - y - bh * (i + 1) + bh * .22, fs, { c: INK })); return; }
      }
      let fs = 9, l; for (; fs >= 5.5; fs -= .25) { l = wrap(F, text, fs, W); if (l.length * fs * 1.16 <= h - 2) break; }
      const max = Math.max(1, Math.floor((h - 1) / (Math.max(fs, 5.5) * 1.16))); fs = Math.max(fs, 5.5);
      if (l.length > max) { if (!over.some((z) => z[1] === text)) over.push([label, text]); l = l.slice(0, max); l[max - 1] = l[max - 1].slice(0, -18) + ' (sigue en anexo)'; }
      l.forEach((t, i) => T(p, t, x + 2.5, H[c.p] - y - fs * .95 - i * fs * 1.16, fs, { c: INK }));
    }
    const cellsOf = (k) => arr(k).flatMap((q) => f.cells[q] || []);
    function mark(k, type, on, label, showBox) {
      cellsOf(k).forEach((c) => {
        const p = pages[c.p], [x, y, w, h] = c.r, cx = x + w / 2, cy = H[c.p] - y - h / 2;
        if (type === 'box' && showBox) { const s = Math.min(8.5, h * .8, w * .8); p.drawRectangle({ x: cx - s / 2, y: cy - s / 2, width: s, height: s, color: rgb(1, 1, 1), borderColor: BLK, borderWidth: .7 }); }
        if (type === 'strike') { if (on === 'off') { p.drawLine({ start: { x: x + 3, y: cy - h * .28 }, end: { x: x + w - 3, y: cy + h * .28 }, thickness: 1.4, color: INK }); used.add(c.p); } return; }
        if (!on) return; used.add(c.p);
        if (type === 'ring') { p.drawEllipse({ x: cx, y: cy, xScale: w / 2 + 2.5, yScale: h / 2 + 1.5, borderColor: INK, borderWidth: 1.2 }); return; }
        const s = Math.min(w, h) * (type === 'box' ? .3 : .27), z = Math.min(s, 4.5);
        [[1, 1], [1, -1]].forEach(([a, b]) => p.drawLine({ start: { x: cx - z * a, y: cy - z * b }, end: { x: cx + z * a, y: cy + z * b }, thickness: 1.3, color: INK }));
      });
    }
    const pick = (m, val, type) => Object.entries(m).forEach(([o, k]) => mark(k, type, type === 'strike' ? (val && val !== o ? 'off' : null) : val === o));

    // --- encabezado común
    Object.entries(f.b).forEach(([h, ks]) => { const pre = f.sec.some((s) => s.t === 'fields' && s.f.some((x) => x.pre === h)); if (!pre) cellsOf(ks).forEach((c) => put(c, fmt(rec.h[h]))); });
    // --- secciones
    const val = (x) => { let v = rec.v[arr(x.k)[0]]; if (x.t === 'sel' && typeof v === 'string' && v[0] === '=') v = rec.v['0!' + v.slice(1)]; if (x.t === 'num' && v != null) v = String(v).replace('.', ','); if (x.t === 'datetime' && v) { const [a, b] = v.split('T'); v = fmt(a) + ' ' + (b || ''); } return v == null ? '' : fmt(v); };
    const optSkip = (k) => (f.optsheets || []).includes(+String(arr(k)[0]).split('!')[0]);
    const hdr = new Set(); // celdas de encabezado: no cuentan para decidir si una hoja opcional tiene datos
    const u0 = new Set(used); used.clear();
    f.sec.forEach((s) => {
      if (s.t === 'fields') s.f.forEach((x) => {
        if (x.t === 'pick') return pick(x.m, rec.v[x.k], x.mark);
        const k0 = arr(x.k)[0]; if (k0.startsWith('pre:') || !visible(rec, x)) return;
        let v = val(x); if (x.pre) v = [x.pre === 'tag' ? rec.h.tag : v, x.pre === 'tag' ? v : fmt(rec.h[x.pre])].filter(Boolean).join(x.pre === 'tag' ? ' – ' : ', ');
        const pv = rec.v['pre:' + k0]; if (pv) v = `Resultado: ${pv.toUpperCase()}. ${v}`;
        const before = new Set(used); cellsOf(x.k).forEach((c) => (x.t === 'area' || c.r[3] > 30 && v.length > 40 ? block(c, v, x.ln, x.l) : put(c, v, { l: x.l })));
        if (x.k2) cellsOf(x.k2).forEach((c) => put(c, x.m2[v])); // dato asociado a la opción elegida (CUIT)
        if (arr(x.k).length > 1 || x.k2) { used.clear(); before.forEach((z) => used.add(z)); }
      });
      else if (s.t === 'table') s.rows.forEach((r, ri) => { if (s.log && !(rec.rows[f.sec.indexOf(s)] > ri)) return; r.c.forEach((c) => {
        if (c.t === 'pick') return pick(c.m, rec.v[c.k], 'x');
        if (c.split) { const v = rec.v[c.k]; if (v) v.split('-').reverse().forEach((t, i) => cellsOf(c.split[i]).forEach((q) => put(q, i === 2 ? t.slice(2) : t, { al: 'c' }))); return; }
        if (visible(rec, c)) cellsOf(c.k).forEach((q) => put(q, val(c), { l: `${r.n} · ${c.l}` }));
      }); });
      else if (s.t === 'matrix') s.rows.forEach((r) => { const v = rec.v[r.k] || ''; Object.entries(r.m).forEach(([o, k]) => mark(k, 'x', v.includes(o))); });
      else if (s.t === 'check') s.items.forEach((it) => {
        const r = rec.c[it.k] || {}, blank = !it.q; const sel = (f.optsheets || []).length && !Object.keys(it.m).some((o) => f.cells[it.m[o]]) ? null : r.r;
        Object.entries(it.m).forEach(([o, k]) => mark(k, s.mark, sel === o, '', !blank || !!r.r));
        if (blank && r.q) cellsOf(it.txt).forEach((c) => put(c, r.q, { al: 'l', l: 'Tarea agregada' }));
        if (r.obs) cellsOf(it.obs).forEach((c) => put(c, r.obs, { al: 'l', l: `${it.n} ${it.q}`.trim() }));
      });
    });
    const data = new Set(used); u0.forEach((x) => used.add(x));
    // --- resultados calculados
    f.outs.forEach((k) => { const v = C.get(k); if (v == null || v === '') return; const t = typeof v === 'string', bad = t && /^(no|fuera)\b|no aceptada|erron|no apto|^no se/i.test(v); (f.cells[k] || []).forEach((c) => put(c, fmt(v, t ? null : c.dec), { b: c.b || (t && /acept/i.test(v)), c: bad ? RED : t && /aceptada/i.test(v) ? GRN : BLK })); });
    // --- gráfico de la válvula de combustible (TE-IT-V-0163-F01)
    if (f.chart) { const X0 = 118.7, X1 = 491.6, Y0 = 546.3, Y8 = 326.7, p = pages[0]; const tb = f.sec.find((s) => s.t === 'table');
      [[0, RED, 'LEC1'], [1, GRN, 'LEC2']].forEach(([ci, col]) => { let prev = null; tb.rows.forEach((r, i) => { const v = parseFloat(String(rec.v[arr(r.c[ci].k)[0]] ?? '').replace(',', '.')); if (!isFinite(v)) { prev = null; return; } const pt = { x: X0 + (X1 - X0) * i / 9, y: H[0] - (Y0 + (Y8 - Y0) * Math.max(0, Math.min(80, v)) / 80) }; if (prev) p.drawLine({ start: prev, end: pt, thickness: 1.6, color: col }); p.drawCircle({ x: pt.x, y: pt.y, size: 2.2, color: col }); prev = pt; }); });
      T(p, 'LEC2 [psig]', 374, H[0] - 583, 5.5, { c: GRN }); }
    // --- firmas
    const noSpot = [];
    for (let i = 0; i < f.sign.length; i++) {
      const g = f.sign[i], s = rec.firmas[i] || {}, spots = [...cellsOf(g.img ? [g.img] : []), ...cellsOf((f.stamp || [])[i] || []), ...(i === 0 && f.cert ? cellsOf(f.cert) : [])];
      if (g.n) cellsOf(g.n).forEach((c) => put(c, s.nombre)); if (g.d && s.img) cellsOf(g.d).forEach((c) => put(c, fmt(s.fecha), { al: 'l' }));
      if (!spots.length) { if (s.img || s.nombre) noSpot.push([g, s]); continue; }
      if (!s.img && !s.nombre) continue;
      const im = s.img ? await d.embedPng(b64(s.img)) : null;
      spots.forEach((c) => {
        let [x, y, w, h] = c.r; if (f.sigup) h -= f.sigup; if (f.sigdx) { x += f.sigdx; } if (f.sigw) w = Math.min(w, f.sigw); if (f.sigw && !f.sigdx) x += (c.r[2] - w) / 2;
        const name = !g.n && !/^TE-IT-V-0163-F0[34]$/.test(f.id) && h >= 22 && s.nombre, nh = name ? 8 : 0, ah = Math.max(h - nh, 26), k = Math.min((w - 2) / (im ? im.width : 1), ah / (im ? im.height : 1)), base = H[c.p] - y - h;
        if (im) pages[c.p].drawImage(im, { x: x + (w - im.width * k) / 2, y: base + nh + (h - nh - im.height * k) / 2, width: im.width * k, height: im.height * k });
        if (name) { const t = S(s.nombre + (s.legajo ? ' - Leg. ' + s.legajo : '')), fs = Math.min(7, 7 * (w - 2) / F.widthOfTextAtSize(t, 7)); T(pages[c.p], t, x + (w - F.widthOfTextAtSize(t, fs)) / 2, base + 2, fs, { c: INK }); }
      });
    }
    // --- hojas opcionales sin datos
    const drop = []; (f.optsheets || []).forEach((s) => { const ps = f.sp[s] || []; if (!ps.some((p) => data.has(p))) drop.push(...ps); }); (f.optpages || []).forEach((s) => (f.sp[s] || []).forEach((p) => { if (!data.has(p)) drop.push(p); }));

    // --- anexo (firmas sin lugar en el formulario, textos largos, fotos)
    const fotos = rec.fotos || [], tag = rec.h.tag || rec.v.__id || '';
    const annexes = [];
    const logo = async () => (logo.i || (logo.i = await d.embedPng(b64(window.LOGO_TGS))));
    const NAV = rgb(.29, .1, .42);
    async function annex(title) {
      const p = d.addPage([595.28, 841.89]); annexes.push(p); const li = await logo(), lw = 92;
      p.drawRectangle({ x: 34, y: 770, width: 527, height: 46, borderColor: BLK, borderWidth: .7 }); p.drawImage(li, { x: 42, y: 775, width: lw, height: lw * .41 });
      T(p, title, 150, 797, 11, { b: 1, c: NAV }); T(p, `${f.code} · ${f.title}`, 150, 782, 8);
      const L = [['OM SAP', rec.h.om], ['Fecha', fmt(rec.h.fecha)], ['Equipo / TAG', [rec.h.equipo, tag].filter(Boolean).join(' · ')], ['Ubicación', [rec.h.gasoducto, rec.h.base, rec.h.inst].filter(Boolean).join(' · ')], ['Responsable', rec.h.resp]];
      let y = 757; L.forEach(([a, b]) => { T(p, a + ':', 38, y, 8, { b: 1 }); T(p, wrap(F, b || '-', 8, 440)[0], 112, y, 8); y -= 12; });
      return { p, y: y - 6 };
    }
    let A = null; const need = async (h) => { if (!A || A.y - h < 50) A = await annex('ANEXO DEL REGISTRO'); return A; };
        for (const [l, t] of over) { const ls = wrap(F, t, 8.5, 515); await need(30); T(A.p, l || 'Texto completo', 38, A.y, 8.5, { b: 1, c: NAV }); A.y -= 12; for (const q of ls) { await need(12); T(A.p, q, 40, A.y, 8.5); A.y -= 11; } A.y -= 6; }
    for (let i = 0; i < noSpot.length; i += 2) {
      await need(96); const y = A.y - 88;
      for (let j = 0; j < 2 && noSpot[i + j]; j++) { const [g, s] = noSpot[i + j], x = 34 + j * 264; A.p.drawRectangle({ x, y, width: 263, height: 88, borderColor: BLK, borderWidth: .7 });
        if (s.img) { const im = await d.embedPng(b64(s.img)), k = Math.min(200 / im.width, 50 / im.height); A.p.drawImage(im, { x: x + (263 - im.width * k) / 2, y: y + 33, width: im.width * k, height: im.height * k }); }
        A.p.drawLine({ start: { x: x + 25, y: y + 31 }, end: { x: x + 238, y: y + 31 }, thickness: .5, color: GRY });
        const c = (t, yy, fs, o) => T(A.p, t, x + (263 - (o && o.b ? B : F).widthOfTextAtSize(S(t), fs)) / 2, yy, fs, o); c((s.nombre || '') + (s.legajo ? ' - Leg. ' + s.legajo : ''), y + 20, 8.5, { b: 1 }); c(g.r, y + 8, 7.5); }
      A.y = y - 12;
    }
    for (let i = 0; i < fotos.length; i += 6) {
      const a = await annex('REGISTRO FOTOGRÁFICO'); const lot = fotos.slice(i, i + 6);
      for (let j = 0; j < lot.length; j++) { const ph = lot[j], x = 34 + (j % 2) * 266, y = a.y - 208 - Math.floor(j / 2) * 214; a.p.drawRectangle({ x, y, width: 261, height: 206, borderColor: GRY, borderWidth: .6 });
        try { const im = await d.embedJpg(b64(ph.data)), k = Math.min(253 / im.width, 184 / im.height); a.p.drawImage(im, { x: x + (261 - im.width * k) / 2, y: y + 17 + (184 - im.height * k) / 2, width: im.width * k, height: im.height * k }); } catch (e) {}
        T(a.p, wrap(F, `Foto ${i + j + 1}${ph.cap ? ': ' + ph.cap : ''}`, 7.5, 252)[0], x + 4, y + 6, 7.5); }
    }
    [...new Set(drop)].sort((a, b) => b - a).forEach((p) => d.removePage(p));
    // --- pie de trazabilidad, QR y marca de borrador
    const all = d.getPages(), n = all.length, gen = new Date().toLocaleString('es-AR');
    all.forEach((p, i) => {
      const w = p.getWidth(); T(p, `OM ${rec.h.om || 's/n'}  ·  ${f.code}  ·  ID ${rec.id}  ·  ${rec.cerrado ? 'Huella ' + rec.cerrado.hash : 'BORRADOR'}  ·  Generado ${gen}  ·  App Mantenimiento tgs  ·  Hoja ${i + 1} de ${n}`, 28, 9, 5.6, { c: GRY });
      if (!rec.cerrado) p.drawText('BORRADOR', { x: w / 2 - 165, y: p.getHeight() / 2 - 130, size: 78, font: B, color: RED, opacity: .13, rotate: degrees(38) });
    });
    if (annexes.length) try { const q = window.qrcode(0, 'M'); q.addData(S(`${f.code}|OM ${rec.h.om}|${tag}|${rec.h.fecha}|${rec.id}|${rec.cerrado ? rec.cerrado.hash : 'BORRADOR'}`)); q.make(); const m = q.getModuleCount(), z = 42 / m; for (let r = 0; r < m; r++) for (let c = 0; c < m; c++) if (q.isDark(r, c)) annexes[0].drawRectangle({ x: 516 + c * z, y: 814 - (r + 1) * z, width: z, height: z, color: BLK }); } catch (e) {}
    d.setTitle(`${f.code} ${tag} OM ${rec.h.om || ''}`); d.setProducer('App Mantenimiento tgs'); d.setCreator('App Mantenimiento tgs');
    return d.save();
  }
  const fileName = (rec, f) => `${rec.h.om ? 'OM' + rec.h.om + '_' : ''}${f.id}_${rec.h.tag || rec.h.inst || rec.h.base || rec.id}_${rec.h.fecha || ''}${rec.cerrado ? '' : '_BORRADOR'}`.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\w.\-]+/g, '-') + '.pdf';
  window.PDFGEN = { build, fileName };
})();
