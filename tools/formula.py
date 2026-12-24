# Traduce fórmulas de Excel a JavaScript (sólo las funciones que usan estos formularios).
import re
from openpyxl.utils import get_column_letter as L, range_boundaries
TK = re.compile(r'''\s*(?:(?P<str>"(?:[^"]|"")*")|(?P<num>\d+\.?\d*(?:[eE][+-]?\d+)?)|(?P<ref>(?:(?:'[^']+'|[A-Za-z_][\w. ]*?)!)?\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?)(?![\w(])|(?P<fn>[A-Z][A-Z.]*)\(|(?P<bool>TRUE|FALSE)|(?P<op><=|>=|<>|[-+*/^&=<>(),;%]))''')
def tok(s):
    i, o = 0, []
    while i < len(s):
        if not s[i:].strip(): break
        m = TK.match(s, i)
        if not m: raise ValueError(f'token {s[i:]!r} en {s!r}')
        o.append((m.lastgroup, m.group(m.lastgroup))); i = m.end()
    return o
class P:
    def __init__(s, f, sheet, idx, canon): s.t = tok(f); s.i = 0; s.sh = sheet; s.idx = idx; s.canon = canon; s.refs = []
    def pk(s): return s.t[s.i] if s.i < len(s.t) else (None, None)
    def nx(s): s.i += 1; return s.t[s.i - 1]
    def isop(s, *o): return s.pk()[0] == 'op' and s.pk()[1] in o
    def cmp(s):
        a = s.cat()
        while s.isop('=', '<>', '<', '>', '<=', '>='): o = s.nx()[1]; a = f'X.c({a},"{o}",{s.cat()})'
        return a
    def cat(s):
        a = s.add()
        while s.isop('&'): s.nx(); a = f'(X.s({a})+X.s({s.add()}))'
        return a
    def add(s):
        a = s.mul()
        while s.isop('+', '-'): o = s.nx()[1]; a = f'(X.n({a}){o}X.n({s.mul()}))'
        return a
    def mul(s):
        a = s.pw()
        while s.isop('*', '/'): o = s.nx()[1]; b = s.pw(); a = f'X.d({a},{b})' if o == '/' else f'(X.n({a})*X.n({b}))'
        return a
    def pw(s):
        a = s.un()
        while s.isop('^'): s.nx(); a = f'X.POWER({a},{s.un()})'
        return a
    def un(s):
        if s.isop('-'): s.nx(); return f'(-X.n({s.un()}))'
        if s.isop('+'): s.nx(); return s.un()
        a = s.at()
        while s.isop('%'): s.nx(); a = f'(X.n({a})/100)'
        return a
    def at(s):
        k, v = s.nx()
        if k == 'num': return v
        if k == 'bool': return v.lower()
        if k == 'str': import json; return json.dumps(v[1:-1].replace('""', '"'), ensure_ascii=False)
        if k == 'ref': return s.ref(v)
        if k == 'op' and v == '(': a = s.cmp(); assert s.nx()[1] == ')'; return f'({a})'
        if k == 'fn':
            a = []
            while not s.isop(')'):
                a.append('null' if s.isop(',', ';') else s.cmp())
                if s.isop(',', ';'): s.nx()
            s.nx()
            if v == 'IF': return f'(X.b({a[0]})?{a[1]}:{a[2] if len(a) > 2 else "false"})'
            return f'X.{v}({",".join(a)})'
        raise ValueError((k, v))
    def ref(s, v):
        sh = s.sh
        if '!' in v: n, v = v.rsplit('!', 1); sh = s.idx[n.strip("'")]
        v = v.replace('$', '')
        if ':' in v:
            c1, r1, c2, r2 = range_boundaries(v)
            ks = [s.canon(sh, f'{L(c)}{r}') for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]
            s.refs += ks; return '[' + ','.join(f'v("{k}")' for k in ks) + ']'
        k = s.canon(sh, v); s.refs.append(k); return f'v("{k}")'
def compile_(f, sheet, idx, canon):
    p = P(f.lstrip('='), sheet, idx, canon); js = p.cmp()
    if p.i != len(p.t): raise ValueError('sobra ' + repr(p.t[p.i:]) + ' en ' + f)
    return js, p.refs
