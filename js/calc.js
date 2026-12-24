// Motor de cálculo: evalúa en el teléfono las mismas fórmulas del Excel original
(function () {
  class Err extends Error {}
  const flat = (a) => a.flat(Infinity);
  const nums = (a) => flat(a).filter((x) => typeof x === 'number');
  const X = {
    n(x) { if (x == null) return 0; if (typeof x === 'number') return x; if (typeof x === 'boolean') return +x; const t = String(x).trim().replace(',', '.'); if (t !== '' && isFinite(t)) return +t; throw new Err('#VALOR'); },
    s(x) { return x == null ? '' : String(x); },
    b(x) { return typeof x === 'string' ? x !== '' : !!x; },
    d(a, b) { const q = X.n(b); if (q === 0) throw new Err('#DIV/0'); return X.n(a) / q; },
    c(a, o, b) {
      if (a == null) a = typeof b === 'string' ? '' : 0; if (b == null) b = typeof a === 'string' ? '' : 0;
      let r; if (typeof a === typeof b) { if (typeof a === 'string') { a = a.toLowerCase(); b = b.toLowerCase(); } r = a < b ? -1 : a > b ? 1 : 0; } else r = typeof a === 'string' ? 1 : -1;
      return o === '=' ? r === 0 : o === '<>' ? r !== 0 : o === '<' ? r < 0 : o === '>' ? r > 0 : o === '<=' ? r <= 0 : r >= 0;
    },
    POWER: (a, b) => { const r = Math.pow(X.n(a), X.n(b)); if (!isFinite(r)) throw new Err('#NUM'); return r; },
    SQRT: (a) => { const r = X.n(a); if (r < 0) throw new Err('#NUM'); return Math.sqrt(r); },
    ABS: (a) => Math.abs(X.n(a)),
    SUM: (...a) => nums(a).reduce((x, y) => x + y, 0),
    MAX: (...a) => { const n = nums(a); return n.length ? Math.max(...n) : 0; },
    MIN: (...a) => { const n = nums(a); return n.length ? Math.min(...n) : 0; },
    AVERAGE: (...a) => { const n = nums(a); if (!n.length) throw new Err('#DIV/0'); return n.reduce((x, y) => x + y, 0) / n.length; },
    STDEV: (...a) => { const n = nums(a); if (n.length < 2) throw new Err('#DIV/0'); const m = n.reduce((x, y) => x + y, 0) / n.length; return Math.sqrt(n.reduce((s, x) => s + (x - m) ** 2, 0) / (n.length - 1)); },
    OR: (...a) => flat(a).some((x) => X.b(x)), AND: (...a) => flat(a).every((x) => X.b(x)),
    CONCATENATE: (...a) => a.map(X.s).join(''),
    LOOKUP: (x, a, r) => { let k = -1; for (let i = 0; i < a.length; i++) if (typeof a[i] === typeof x && a[i] <= x) k = i; if (k < 0) throw new Err('#N/A'); return (r || a)[k]; }
  };
  const colN = (c) => [...c].reduce((n, x) => n * 26 + x.charCodeAt(0) - 64, 0);
  const colS = (n) => { let s = ''; while (n) { s = String.fromCharCode(65 + (n - 1) % 26) + s; n = (n - 1) / 26 | 0; } return s; };
  const arr = (k) => (Array.isArray(k) ? k : [k]);
  // Índice de campos de un formulario (se arma una vez)
  function index(f) {
    if (f._ix) return f._ix;
    const alias = {}, fld = {}, base = {};
    const reg = (k, o) => { const ks = arr(k); fld[ks[0]] = o; ks.forEach((x) => { alias[x] = ks[0]; base[x.split(/[:>^@]/)[0]] = ks[0]; }); };
    f.sec.forEach((s) => {
      if (s.t === 'fields') s.f.forEach((x) => { if (x.t !== 'pick') reg(x.k, x); });
      if (s.t === 'table') s.rows.forEach((r) => r.c.forEach((c) => { if (c.t !== 'pick' && !c.split) { c.sec = s; reg(c.k, c); } }));
    });
    const hk = {}; Object.entries(f.b).forEach(([h, ks]) => ks.forEach((k) => (hk[k] = h)));
    f.sign.forEach((g, i) => { if (g.n) hk[g.n] = '#' + i; });
    return (f._ix = { alias, fld, base, hk });
  }
  const conv = (s) => { if (s == null || s === '') return null; if (typeof s === 'number') return s; const t = String(s).trim().replace(',', '.'); return /^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(t) ? +t : s; };
  function visible(rec, c) {
    const g = (k) => rec.v[k];
    if (c.show && String(g(c.show[0]) ?? '') !== c.show[1]) return false;
    if (c.minv && !(+(g(c.minv[0]) || 0) >= c.minv[1])) return false;
    if (c.sec && c.sec.show && String(g(c.sec.show[0]) ?? '') !== c.sec.show[1]) return false;
    return true;
  }
  function expand(ix, r) {
    const m = r.match(/^(\d+)!([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$/), out = new Set(); if (!m) return [];
    for (let c = colN(m[2]); c <= colN(m[4] || m[2]); c++) for (let q = +m[3]; q <= +(m[5] || m[3]); q++) { const k = ix.base[`${m[1]}!${colS(c)}${q}`]; if (k) out.add(k); }
    return [...out];
  }
  function gateMissing(f, rec, gate) {
    const ix = index(f); let n = 0;
    (gate || []).forEach((r) => expand(ix, r).forEach((k) => { if (visible(rec, ix.fld[k]) && (rec.v[k] == null || rec.v[k] === '')) n++; }));
    return n;
  }
  function calc(f, rec) {
    const ix = index(f), memo = {}; let taint = false;
    const v = (k) => {
      if (k in ix.alias) { const kk = ix.alias[k]; if (ix.fld[kk] && !visible(rec, ix.fld[kk])) return null; let x = rec.v[kk]; if (typeof x === 'string' && x[0] === '=') x = rec.v['0!' + x.slice(1)]; if (x == null || x === '') { taint = true; return null; } return conv(x); }
      if (k in ix.hk) { const q = ix.hk[k], x = q[0] === '#' ? (rec.firmas && rec.firmas[+q.slice(1)] || {}).nombre : rec.h[q]; if (x == null || x === '') { taint = true; return null; } return x; }
      if (k in f.fx) {
        let m = memo[k];
        if (!m) { const t0 = taint; taint = false; m = memo[k] = { e: 1 }; try { const r = f.fx[k](v, X); m.r = typeof r === 'number' && !isFinite(r) ? null : r; m.e = 0; if (typeof r === 'number' && !isFinite(r)) m.e = 1; } catch (e) { m.e = 1; if (!(e instanceof Err)) console.error(k, e); } m.t = taint; taint = t0; }
        if (m.t) taint = true; if (m.e) throw new Err('ref'); return m.r;
      }
      return k in f.kc ? f.kc[k] : null;
    };
    const gsec = f.sec.find((s) => s.gate), miss = gsec ? gateMissing(f, rec, gsec.gate) : 0, full = gsec && !miss;
    const get = (k) => {
      if (!(k in f.fx)) return null; let r; taint = false;
      try { r = v(k); } catch (e) { return null; }
      const t = memo[k].t, nd = f.need[k];
      if (nd) { if (nd.some((q) => { const x = rec.v[ix.alias[q] || q]; return x == null || x === ''; })) return null; return r; }
      if (gsec && k === gsec.verdict) return full ? r : null;
      return (!t || full) && r != null && r !== ' ' ? r : null;
    };
    return { get, miss, raw: v, verdict: () => (gsec && gsec.verdict ? get(gsec.verdict) : null) };
  }
  const fmt = (x, dec) => { if (x == null) return ''; if (typeof x === 'boolean') return x ? 'SI' : 'NO'; if (typeof x === 'number') return (dec != null ? x.toFixed(dec) : String(+x.toPrecision(6))).replace('.', ','); const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(x); return m ? `${m[3]}/${m[2]}/${m[1]}` : x; };
  window.CALC = { X, calc, visible, index, fmt, arr, gateMissing, Err };
})();
