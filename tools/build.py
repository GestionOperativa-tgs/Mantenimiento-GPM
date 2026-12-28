# Genera las plantillas PDF (pdf/*.pdf) y el catálogo (js/catalog.js) a partir de los formularios originales.
# Uso: soffice --headless --accept="socket,host=localhost,port=2002;urp;" &  ;  python3 build.py <carpeta_originales> <carpeta_app> [ids...]
import sys, os, re, json, glob, time, warnings, tempfile, shutil, colorsys
warnings.filterwarnings('ignore')
import uno, pdfplumber, openpyxl
from com.sun.star.beans import PropertyValue
from com.sun.star.table import CellRangeAddress
from openpyxl.utils import get_column_letter as L, range_boundaries
from openpyxl.formula.translate import Translator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec, formula
SRC, APP = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); ONLY = sys.argv[3:]
TMP = tempfile.mkdtemp()
def pv(n, v): p = PropertyValue(); p.Name = n; p.Value = v; return p
def connect():
    c = uno.getComponentContext(); r = c.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', c)
    for _ in range(40):
        try: return r.resolve('uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext')
        except Exception: time.sleep(.5)
    raise SystemExit('sin soffice')
ctx = connect(); desk = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
def load_xl(p):
    try: return openpyxl.load_workbook(p)
    except KeyError: return openpyxl.load_workbook(p, keep_links=False)
def split(k):
    """'0!A1:B2>' -> (0,'A1:B2','>',None)"""
    m = re.match(r'^(\d+)!([A-Z]+\d+(?::[A-Z]+\d+)?)(?:@([^>^]+))?([>^]?)$', k); assert m, k
    return int(m[1]), m[2], m[4], m[3]
def allkeys(f):
    ks = []
    def add(k, role='in'):
        for x in (k if isinstance(k, list) else [k]):
            if x and not x.startswith('pre:'): ks.append((x, role))
    for s in f['sec']:
        for x in s.get('f', []) if s['t'] == 'fields' else []:
            if x['t'] == 'pick': [add(v, 'mark') for v in x['m'].values()]
            else: add(x['k']); add(x.get('k2'))
        for r in s.get('rows', []) if s['t'] in ('table', 'matrix') else []:
            if s['t'] == 'matrix': [add(v, 'mark') for v in r['m'].values()]; continue
            for c in r['c']:
                if c['t'] == 'pick': [add(v, 'mark') for v in c['m'].values()]
                elif c.get('split'): add(c['split'])
                else: add(c['k'])
        for it in s.get('items', []) if s['t'] == 'check' else []:
            [add(v, 'mark') for v in it['m'].values()]; add(it.get('obs')); add(it.get('txt'))
    for v in f['b'].values(): add(v)
    for g in f['sign']: add(g['img'], 'sign'); add(g['n']); add(g['d'])
    for a in f.get('stamp', []): add(a, 'sign')
    add(f.get('cert'), 'sign')
    seen = {}
    for k, r in ks: seen.setdefault(k, r)
    return seen
def colors():
    i = 0
    while True:
        i += 1; yield (8 + (i % 15) * 16, 8 + (i // 15 % 15) * 16, 8 + (i // 225 % 15) * 16 + 4)
def decs(fmt):
    f = fmt.split(';')[0]; f = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', '', f)
    if re.search(r'[dmyhs]{2}', f, re.I) or f in ('General', 'Standard', '@', 'Estándar'): return None
    m = re.search(r'[.]([0#]+)', f); return len(m[1]) if m else (0 if re.search(r'[0#]', f) else None)

def parse_rects(pdf, cmap):
    out = {}
    with pdfplumber.open(pdf) as P:
        pages = [(float(p.width), float(p.height)) for p in P.pages]
        for pi, p in enumerate(P.pages):
            for r in p.rects:
                c = r.get('non_stroking_color')
                if not r.get('fill') or not c or len(c) != 3: continue
                t = tuple(round(x * 255) for x in c)
                k = next((cmap[q] for q in (t,) if q in cmap), None)
                if k is None: continue
                b = out.setdefault((k, pi), [1e9, 1e9, -1e9, -1e9])
                b[0] = min(b[0], r['x0']); b[1] = min(b[1], r['top']); b[2] = max(b[2], r['x1']); b[3] = max(b[3], r['bottom'])
    return out, pages
def words(pdf):
    with pdfplumber.open(pdf) as P: return [p.extract_words(extra_attrs=['size'], keep_blank_chars=False) for p in P.pages]
def adjust(rect, suf, word, ws):
    x0, y0, x1, y1 = rect
    ins = [w for w in ws if w['x0'] >= x0 - 2 and w['x0'] <= x1 and w['top'] >= y0 - 2 and w['bottom'] <= y1 + 2]
    if word:
        h = [w for w in ins if w['text'].strip('/ ') == word]
        assert h, ('palabra no hallada', word, [w['text'] for w in ins][:30]); w = h[0]
        if not suf: return [w['x0'] - 1, w['top'] - 1, w['x1'] + 1, w['bottom'] + 1]
        nx = [q['x0'] for q in ins if not q['text'].startswith('_') and q['x0'] > w['x1'] + 3 and abs(q['top'] - w['top']) < 4]
        return [w['x1'] + 2, w['top'] - 2, (min(nx) - 2) if nx else x1, w['bottom'] + 2]
    if suf and ins:
        if suf == '^': return [x0 + 2, max(w['bottom'] for w in ins) + .5, x1 - 1, y1]
        t = min(w['top'] for w in ins); l = [w for w in ins]
        return [max(w['x1'] for w in l) + 3, y0, x1, y1]
    return [x0, y0, x1, y1]

def build_xlsx(f):
    path = [p for p in glob.glob(SRC + '/*.xlsx') if os.path.basename(p).startswith(f['src'])]; assert path, f['src']; path = sorted(path, key=len)[0]
    wb = load_xl(path); names = [s[0] for s in f['sheets']]
    idx = {n: i for i, n in enumerate(names)}; ex = len(names)
    for ws in wb:
        if ws.title not in idx: idx[ws.title] = ex; ex += 1
    inv = {v: k for k, v in idx.items()}
    # resolver listas de opciones de otras hojas y textos de verificaciones
    for s in f['sec']:
        for r in s.get('rows', []) if s['t'] == 'table' else []:
            for c in r['c']:
                if isinstance(c.get('o'), str): sh, rg = c['o'][1:].split('!'); c['o'] = [str(x[0].value).strip() for x in wb[sh][rg] if x[0].value]
        if s['t'] == 'check' and 'items' not in s:
            ws = wb[names[s['s']]]; its = []; si = s['s']; mg = {str(m).split(':')[0] for m in ws.merged_cells.ranges}
            K = lambda c, r: f'{si}!' + (spec.rng(c, r)); lab = s.pop('lab'); sec = None
            for r in s['rows']:
                t = ws[f"{s['txt']}{r}"].value; n = ws[f"{s['num']}{r}"].value if s['num'] else None
                t = re.sub(r'\s+', ' ', str(t)).strip() if t is not None else ''
                if r in s.get('secs', []): sec = t; continue
                if s['num'] and not t and isinstance(n, str) and len(n) > 6: sec = re.sub(r'\s+', ' ', n).strip(); continue
                if not t and not s['free']: continue
                it = dict(n=str(n) if n is not None and len(str(n)) < 4 else '', q=t, k=f'{si}!c{r}', m={o: K(c, r) for o, c in s['opts'].items()}, obs=K(s['obs'], r))
                if s['pre']: it['tag'] = str(ws[f"{s['pre']}{r}"].value or '').strip()
                if sec: it['sec'] = sec
                if not t:
                    e = {'D': 'O', 'C': 'L', 'F': 'L'}[s['txt']] if not s.get('secs') else None
                    it['txt'] = K(f"{s['txt']}:{e}" if e else s['txt'], r)
                its.append(it)
            s['items'] = its; s['opts'] = lab
        for a in ('rows', 's', 'obs', 'txt', 'num', 'free', 'pre', 'secs'):
            if s['t'] == 'check': s.pop(a, None)
    for sh, (c1, c2, rs) in f.get('fill', {}).items():
        ws = wb[names[sh]]
        for c in (c1, c2):
            for r in rs: ws[f'{c[0]}{r}'] = Translator(ws[c].value, c).translate_formula(f'{c[0]}{r}')
    ks = allkeys(f)
    # celda base -> clave de ingreso
    base = {}
    for k, role in ks.items():
        s, a, suf, w = split(k)
        if role == 'in' and not suf and not w: base[(s, a.split(':')[0])] = k
    mergeTop = {}
    for ws in wb:
        for m in ws.merged_cells.ranges:
            for (r, c) in m.cells: mergeTop[(idx[ws.title], f'{L(c)}{r}')] = f'{L(m.min_col)}{m.min_row}'
    form = {}; consts = {}; outk = {}
    cellv = lambda s, a: wb[inv[s]][a].value
    okeys = {}
    for s in f['sec']:
        for o in s.get('f', []) if s['t'] == 'out' else []:
            for x in (o['k'] if isinstance(o['k'], list) else [o['k']]): q = split(x); okeys[(q[0], q[1].split(':')[0])] = x
        if s.get('verdict'): q = split(s['verdict']); okeys[(q[0], q[1].split(':')[0])] = s['verdict']
    for k in spec.NEED.get(f['id'], {}): q = split(k); okeys[(q[0], q[1].split(':')[0])] = k
    def canon(s, a):
        if (s, a) in base: return base[(s, a)]
        c0, r0, *_ = range_boundaries(a)
        for (bs, _), k in base.items():
            if bs == s and ':' in k and cellv(s, a) is None:
                q = range_boundaries(split(k)[1])
                if q[0] <= c0 <= q[2] and q[1] <= r0 <= q[3]: return k
        v = cellv(s, a)
        if (s, a) in okeys: k = okeys[(s, a)]
        else: k = f'{s}!{a}'
        if isinstance(v, str) and v.startswith('=') : need.append((s, a))
        elif v is not None: consts[k] = v if isinstance(v, (int, float)) else str(v)
        return k
    # áreas de impresión
    areas = {}
    for i, sh in enumerate(f['sheets']):
        pa = (sh[1] if len(sh) > 1 and sh[1] else None) or (wb[sh[0]].print_area or wb[sh[0]].dimensions)
        areas[i] = pa.split('!')[-1].replace('$', '')
    need = []
    for i, n in enumerate(names):
        c1, r1, c2, r2 = range_boundaries(areas[i])
        for row in wb[n].iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2):
            for c in row:
                if isinstance(c.value, str) and c.value.startswith('=') and (i, c.coordinate) not in base and f'{i}!{c.coordinate}' not in f.get('static', []):
                    need.append((i, c.coordinate)); outk[(i, c.coordinate)] = okeys.get((i, c.coordinate), f'{i}!{c.coordinate}')
    done = set()
    while need:
        s, a = need.pop()
        if (s, a) in done: continue
        done.add((s, a)); js, _ = formula.compile_(cellv(s, a), s, idx, canon); form[okeys.get((s, a), f'{s}!{a}')] = js
    # ---- LibreOffice
    doc = desk.loadComponentFromURL(uno.systemPathToFileUrl(path), '_blank', 0, (pv('Hidden', True),))
    try:
        doc.lockControllers(); sh = doc.Sheets; styles = doc.StyleFamilies.getByName('PageStyles'); info = {}
        try: doc.CurrentController
        except Exception: pass
        nf = doc.NumberFormats
        for i in range(sh.Count):
            s = sh.getByIndex(i)
            if s.isProtected():
                try: s.unprotect('')   # sólo quita protecciones sin contraseña
                except Exception: pass
        # Hojas con contraseña: se respetan. Sólo se escriben las celdas que el formulario deja editar.
        prot = {i for i in range(len(names)) if sh.getByName(names[i]).isProtected()}
        for i in range(sh.Count):
            s = sh.getByIndex(i)
            if s.Name not in names: s.setPrintAreas(()); continue
        for i, d in enumerate(f['sheets']):
            s = sh.getByName(d[0]); o = d[2] if len(d) > 2 and d[2] else {}
            dp = s.DrawPage
            for j in range(dp.Count - 1, -1, -1):
                if i in prot: break
                q = dp.getByIndex(j)
                if q.ShapeType == 'com.sun.star.drawing.ControlShape': dp.remove(q)
                elif f['id'].startswith('TE-IT-V-0163-F0') and i > 0 and q.ShapeType.endswith('GraphicObjectShape') and q.Size.Width < 1200: dp.remove(q)
            c1, r1, c2, r2 = range_boundaries(areas[i])
            a = CellRangeAddress(); a.Sheet = s.RangeAddress.Sheet; a.StartColumn = c1 - 1; a.StartRow = r1 - 1; a.EndColumn = c2 - 1; a.EndRow = r2 - 1
            st = styles.getByName(s.PageStyle)
            if i in prot: nm = s.PageStyle; ns = st
            else: nm = f'app_{i}'; styles.insertByName(nm, doc.createInstance('com.sun.star.style.PageStyle')); ns = styles.getByName(nm)
            for p in ('HeaderIsOn', 'FooterIsOn', 'CenterHorizontally', 'HeaderHeight', 'FooterHeight', 'FooterBodyDistance', 'HeaderBodyDistance'):
                try: setattr(ns, p, getattr(st, p))
                except Exception: pass
            land = st.IsLandscape; ns.IsLandscape = land; ns.Width, ns.Height = ((42000, 29700) if o.get('a3') else (29700, 21000)) if land else (21000, 29700)
            ns.LeftMargin = ns.RightMargin = 700; ns.TopMargin = 700; ns.BottomMargin = 900; ns.CenterHorizontally = True
            for side in ('Footer', 'Header'):
                if getattr(st, side + 'IsOn'):
                    hc = getattr(st, f'RightPage{side}Content')
                    if any('Caterpillar' in t.String for t in (hc.LeftText, hc.CenterText, hc.RightText)): setattr(ns, side + 'IsOn', False)
                    else: setattr(ns, f'RightPage{side}Content', hc)
            for p in ('PrintHeaders', 'PrintGrid', 'PrintAnnotations'): setattr(ns, p, False)
            if f.get('nofoot'): ns.HeaderIsOn = ns.FooterIsOn = False   # pie de página del Excel con código viejo
            for col, z in f.get('colw', {}).get(i, {}).items(): q = s.Columns.getByName(col); q.Width = int(q.Width * z)   # columnas donde no entra el dato
            if i not in prot: s.PageStyle = nm
            s.setPrintAreas((a,)); s.setPrintTitleRows(False); s.setPrintTitleColumns(False)
            if i not in prot: s.removeAllManualPageBreaks()
            if o.get('brk'):
                bs = [r1 - 1, *o['brk'], r2]; hs = [s.getCellRangeByPosition(c1 - 1, x, c2 - 1, y - 1).Size for x, y in zip(bs, bs[1:])]
                hf = (ns.HeaderHeight if ns.HeaderIsOn else 0) + (ns.FooterHeight if ns.FooterIsOn else 0)
                z = min((ns.Width - 1400) / hs[0].Width, (ns.Height - 1600 - hf) / max(h.Height for h in hs), 1.2)
                ns.ScaleToPagesX = 0; ns.ScaleToPagesY = 0; ns.PageScale = int(z * 100) - 1
                for b in o['brk']: s.Rows.getByIndex(b).IsStartOfNewPage = True
            else: ns.ScaleToPagesX = 1; ns.ScaleToPagesY = o.get('fity', 1)
            for cell, t in f.get('settext', {}).get(i, {}).items(): s.getCellRangeByName(cell).String = t
        S = lambda i: sh.getByName(names[i])
        # vaciar ingresos y resultados
        for k, role in ks.items():
            s, a, suf, w = split(k); r = S(s).getCellRangeByName(a); tl = r.getCellByPosition(0, 0)
            if w or role == 'mark' and not (tl.String.strip().upper() in ('X', '□')): continue
            if suf or role == 'sign':
                t = tl.String
                if suf and ':' in t and role == 'in' and f['id'] == 'B1C15-PAT': tl.String = re.match(r'[^:.]*(?:C\.P\.|:)', t)[0]
                continue
            try: r.clearContents(1 | 2 | 4 | 16)
            except Exception: print('   celda bloqueada', k)
        for (s, a) in outk:
            if s not in prot: S(s).getCellRangeByName(a).clearContents(1 | 2 | 4 | 16)
        if f['id'] == 'B1C15-PAT':
            for r in (45, 85, 125, 165):   # el registro siempre lo emite Mantenimiento (el original decía IDM)
                c = S(3).getCellRangeByName(f'A{r}'); q = c.createTextCursor(); t = c.String; n = t.index('IDM')
                q.gotoStart(False); q.goRight(n, False); q.goRight(3, True); w = q.CharWeight; c.insertString(q, 'Mantenimiento', True); q.CharWeight = 100
            S(1).getCellRangeByName('E3').String = 'C.P.'; S(2).getCellRangeByName('G3').String = 'C.P.'; S(3).getCellRangeByName('G3').String = 'C.P.'
        doc.calculateAll()
        locked = {k for k, role in ks.items() if role == 'in' and split(k)[0] in prot and not split(k)[2] and S(split(k)[0]).getCellRangeByName(split(k)[1]).getCellByPosition(0, 0).String.strip()}
        meta = {}
        for k in list(ks) + list(outk.values()):
            s, a, suf, w = split(k); r = S(s).getCellRangeByName(a); c = r.getCellByPosition(0, 0)
            hj = c.HoriJustify.value; fs = c.CharHeight
            meta[k] = dict(fs=fs, w=r.Size.Width, al={'CENTER': 'c', 'RIGHT': 'r', 'LEFT': 'l'}.get(hj, '' if not suf else 'l'), va=str(c.VertJustify.value if hasattr(c.VertJustify, 'value') else c.VertJustify), dec=decs(nf.getByKey(c.NumberFormat).FormatString), b=c.CharWeight > 120, col=c.CharColor)
        exp = lambda p: doc.storeToURL(uno.systemPathToFileUrl(p), (pv('FilterName', 'calc_pdf_Export'), pv('FilterData', uno.Any('[]com.sun.star.beans.PropertyValue', (pv('UseTaggedPDF', False), pv('ExportBookmarks', False), pv('ReduceImageResolution', True), pv('MaxImageResolution', 200), pv('Quality', 85))))))
        def setst(st):
            for k in set(f.get('state', {})) | {k for v in f.get('variants', []) for k in v['state']}:
                s, a, *_ = split(k); c = S(s).getCellRangeByName(a).getCellByPosition(0, 0); v = st.get(k)
                if v is None: c.clearContents(1 | 2 | 4 | 16)
                elif isinstance(v, str): c.String = v
                else: c.Value = v
            doc.calculateAll()
        tpls = []
        for v in f.get('variants', []): setst(v['state']); tpls.append(f'{TMP}/{f["id"]}{v["sfx"]}.pdf'); exp(tpls[-1])
        if f.get('state'): setst(f['state'])
        tpl = f'{TMP}/{f["id"]}.pdf'; exp(tpl); tpls.append(tpl)
        pos = {}
        for k in dict.fromkeys(list(ks) + list(outk.values())):
            s, a, suf, w = split(k); r = S(s).getCellRangeByName(a)
            if ':' not in a:
                cu = S(s).createCursorByRange(r); cu.collapseToMergedArea(); r = cu
            pos[k] = (s, r.Position.X, r.Position.Y, r.Size.Width, r.Size.Height)
        # segunda exportación con un color por celda
        rects = {}; pend = list(dict.fromkeys(list(ks) + list(outk.values())))
        g = colors()   # colores únicos entre pasadas
        while pend:
            used = {}; cmap = {}; later = []
            for k in pend:
                if int(k.split('!')[0]) in prot: continue
                s, a, suf, w = split(k); b = (s, *range_boundaries(a))
                if any(b[0] == u[0] and b[1] <= u[3] and u[1] <= b[3] and b[2] <= u[4] and u[2] <= b[4] for u in used): later.append(k); continue
                used[b] = 1; c = next(g); cmap[c] = k
                r = S(s).getCellRangeByName(a); r.IsCellBackgroundTransparent = False; r.CellBackColor = (c[0] << 16) | (c[1] << 8) | c[2]
                try: r.ConditionalFormat = doc.createInstance('com.sun.star.sheet.TableConditionalFormat')
                except Exception: pass
            cp = f'{TMP}/{f["id"]}_c.pdf'; exp(cp); rr, pages = parse_rects(cp, cmap); rects.update(rr); pend = later
        # geometría de las hojas protegidas: escala entera de Calc + centrado
        pg = 0
        for i in range(len(names)):
            if i not in prot: continue
            assert all(not (len(d) > 2 and d[2]) for d in f['sheets'])   # una página por hoja
            s = S(i); ar = s.getCellRangeByName(areas[i]); ns = styles.getByName(s.PageStyle)
            hh = (ns.HeaderHeight if ns.HeaderIsOn else 0); fh = (ns.FooterHeight if ns.FooterIsOn else 0)
            pw = ns.Width - ns.LeftMargin - ns.RightMargin; ph = ns.Height - ns.TopMargin - ns.BottomMargin - hh - fh
            z = int(min(pw / ar.Size.Width, ph / ar.Size.Height, 1) * 100) / 100
            ox = ns.LeftMargin + (pw - ar.Size.Width * z) / 2 - ar.Position.X * z; oy = ns.TopMargin + hh - ar.Position.Y * z
            u = 72 / 2540
            for k, (q, X, Y, w_, h_) in pos.items():
                if q == i: rects[(k, i)] = [(ox + X * z) * u, (oy + Y * z) * u, (ox + (X + w_) * z) * u, (oy + (Y + h_) * z) * u]
        # celdas que no aparecieron coloreadas: se interpolan con las vecinas
        import numpy as np
        for k, (q, X, Y, w_, h_) in pos.items():
            if q in prot or any(kk == k for kk, _ in rects) or not w_ or not h_: continue
            ref = [(pos[kk], p, r) for (kk, p), r in rects.items() if pos[kk][0] == q]
            ref = [x for x in ref if abs(x[0][2] - Y) < 60000]
            if len(ref) < 4: continue
            near = min(ref, key=lambda x: abs(x[0][2] - Y))[1]; ref = [x for x in ref if x[1] == near]
            ax = np.polyfit([x[0][1] for x in ref] + [x[0][1] + x[0][3] for x in ref], [x[2][0] for x in ref] + [x[2][2] for x in ref], 1)
            ay = np.polyfit([x[0][2] for x in ref] + [x[0][2] + x[0][4] for x in ref], [x[2][1] for x in ref] + [x[2][3] for x in ref], 1)
            rects[(k, near)] = [np.polyval(ax, X), np.polyval(ay, Y), np.polyval(ax, X + w_), np.polyval(ay, Y + h_)]
        if prot:   # quitar del PDF los resultados que quedaron impresos en celdas bloqueadas
            import fitz
            stk = locked | set(f.get('state', {})) | {k for v in f.get('variants', []) for k in v['state']}
            for tq in tpls:
                D = fitz.open(tq)
                for (k, p), r in rects.items():
                    if k in set(outk.values()) or any(split(z)[:2] == split(k)[:2] for z in stk): D[p].add_redact_annot(fitz.Rect(r[0] + .6, r[1] + 1.2, r[2] - .6, r[3] - 1.2), fill=False, cross_out=False)
                for p in D: p.apply_redactions(images=0, graphics=0, text=0)
                D.save(tq + '.r', garbage=4, deflate=True); D.close(); os.replace(tq + '.r', tq)
    finally: doc.close(True)
    return tpl, rects, meta, form, consts, ks, set(outk.values())

def build_docx(f):
    import docx
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.enum.table import WD_ROW_HEIGHT_RULE
    path = [p for p in glob.glob(SRC + '/*.docx') if os.path.basename(p).startswith(f['src'])][0]
    d = docx.Document(path)
    for s in f['sec']:
        if s.get('docx'):
            t, rows, nc, tc, m, oc = s.pop('docx'); T = d.tables[t]; its = []; sec = None
            for r in rows:
                c = T.rows[r].cells; n = c[nc].text.strip(); q = re.sub(r'\s+', ' ', c[tc].text).strip()
                if not n: sec = q; continue
                its.append(dict(n=n, q=q, k=f'D!c{r}', sec=sec, m={o: f'D:{t}:{r},{x}' for o, x in m.items()}, obs=f'D:{t}:{r},{oc}' + ('^' if c[oc].text.strip() else ''), help=re.sub(r'\s+', ' ', c[oc].text).strip()))
            s['items'] = its
    if f['id'] == 'PSMA555-F01':
        from docx.shared import Pt
        for t in d.tables:
            for r in t.rows:
                if r.height_rule == WD_ROW_HEIGHT_RULE.EXACTLY: r.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for x in d.element.body.iter(qn('w:rFonts')):
            for a in ('w:ascii', 'w:hAnsi', 'w:cs'): x.set(qn(a), 'Arial')
        for st in d.styles.element.iter(qn('w:rFonts')):
            for a in ('w:ascii', 'w:hAnsi', 'w:cs'): st.set(qn(a), 'Arial')
    def cell(k):
        m = re.match(r'^D:(.+?)(?:@([^>^]+))?([>^]?)$', k); p = m[1].split(':'); c = d.tables[int(p[0])]
        for j, q in enumerate(p[1:]):
            if ',' in q: r, x = q.split(','); c = c.rows[int(r)].cells[int(x)]
            else: c = c.tables[int(q)]
        return c, m[3], m[2]
    def pdf(name):
        q = f'{TMP}/{name}.docx'; d.save(q)
        w = desk.loadComponentFromURL(uno.systemPathToFileUrl(q), '_blank', 0, (pv('Hidden', True),))
        try: w.storeToURL(uno.systemPathToFileUrl(f'{TMP}/{name}.pdf'), (pv('FilterName', 'writer_pdf_Export'),))
        finally: w.close(True)
        return f'{TMP}/{name}.pdf'
    ks = {k: r for k, r in allkeys(f).items() if not k.startswith('P:')}
    tpl = pdf(f['id']); g = colors(); cmap = {}; bycell = {}
    for k in ks:
        c, suf, w = cell(k); ip = c._tc.getroottree().getpath(c._tc)
        if ip in bycell: bycell[ip].append(k); continue
        bycell[ip] = [k]; col = next(g); cmap[col] = k; pr = c._tc.get_or_add_tcPr()
        for o in pr.findall(qn('w:shd')): pr.remove(o)
        e = OxmlElement('w:shd'); e.set(qn('w:val'), 'clear'); e.set(qn('w:color'), 'auto'); e.set(qn('w:fill'), '%02X%02X%02X' % col); pr.append(e)
    rr, pages = parse_rects(pdf(f['id'] + '_c'), cmap); rects = {}
    for l in bycell.values():
        for k in l:
            for (kk, p), b in rr.items():
                if kk == l[0]: rects[(k, p)] = list(b)
    meta = {k: dict(fs=9, w=None, al='l' if cell(k)[1] or r != 'mark' else 'c', va='', dec=None, b=False, col=-1) for k, r in ks.items()}
    return tpl, rects, meta, {}, {}, ks, set()

def finish(f, res):
    tpl, rects, meta, form, consts, ks, outs = res; W = words(tpl); cells = {}; sheetpages = {}
    with pdfplumber.open(tpl) as P: pages = [[round(float(p.width), 1), round(float(p.height), 1)] for p in P.pages]
    for (k, p), b in rects.items():
        m = meta[k]
        if k.startswith('D:'):
            q = re.match(r'^D:(.+?)(?:@([^>^]+))?([>^]?)$', k); suf, w = q[3], q[2]; s = 0
        else: s, a, suf, w = split(k); sheetpages.setdefault(s, set()).add(p)
        full = b; r = adjust(b, suf, w, W[p])
        fs = m['fs']
        if m['w']:
            if (k, p) not in sc: sc[(k, p)] = (b[2] - b[0]) / (m['w'] / 2540 * 72)
            fs = m['fs'] * sc[(k, p)]
        c = dict(p=p, r=[round(x, 1) for x in (r[0], r[1], r[2] - r[0], r[3] - r[1])], fs=round(fs, 1))
        if m['al']: c['al'] = m['al']
        if m['dec'] is not None and k in outs: c['dec'] = m['dec']
        if m['b'] and k in outs: c['b'] = 1
        cells.setdefault(k, []).append(c)
    dup = [k for k, v in cells.items() if len(v) > 1 and not k.startswith('D:')]
    if dup: print('   en más de una hoja:', dup[:5])
    for k, (p, x, y, w, h) in f.pop('man', {}).items(): cells[k] = [dict(p=p, r=[x, y, w, h], fs=10, al='c')]
    miss = [k for k in list(ks) + list(outs) if k not in cells]
    f['cells'] = cells; f['fx'] = form; f['kc'] = consts; f['outs'] = sorted(o for o in outs if o in cells and o not in f.get('noout', [])); f['pages'] = pages; f['sp'] = {str(k): sorted(v) for k, v in sheetpages.items()}
    f['need'] = spec.NEED.get(f['id'], {})
    f['optsheets'] = [i for i, d in enumerate(f['sheets']) if len(d) > 2 and d[2] and d[2].get('opt')]
    f['optpages'] = [i for i, d in enumerate(f['sheets']) if len(d) > 2 and d[2] and d[2].get('optp')]
    for x in ('sheets', 'src', 'settext', 'fill', 'static', 'state', 'noout', 'colw', 'nofoot'): f.pop(x, None)
    return miss
sc = {}
os.makedirs(APP + '/pdf', exist_ok=True); os.makedirs(APP + '/js', exist_ok=True); old = {}
cat = APP + '/js/catalog.json'
if ONLY and os.path.exists(cat): old = {x['id']: x for x in json.load(open(cat))}
res = []
for f in spec.FORMS:
    if ONLY and f['id'] not in ONLY and f['id'] in old: res.append(old[f['id']]); continue
    try:
        r = build_xlsx(f) if f['sheets'] else build_docx(f); [shutil.copy(x, APP + '/pdf/') for x in glob.glob(f'{TMP}/{f["id"]}*.pdf') if not x.endswith('_c.pdf') and (os.path.basename(x)[:-4] == f['id'] or any(os.path.basename(x)[:-4] == f['id'] + v['sfx'] for v in f.get('variants', [])))]
        miss = finish(f, r); res.append(f); print(f['id'], 'págs', len(f['pages']), 'celdas', len(f['cells']), 'fórmulas', len(f['fx']), 'FALTAN ' + str(miss[:8]) if miss else '')
    except Exception as e:
        import traceback; traceback.print_exc(); print('ERROR', f['id'], e)
json.dump(res, open(cat, 'w'), ensure_ascii=False, separators=(',', ':'))
shutil.rmtree(TMP)
