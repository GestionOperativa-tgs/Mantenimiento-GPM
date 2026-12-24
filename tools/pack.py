# catalog.json -> catalog.js (fórmulas como funciones JS) + rangos de instrumentos del TE-IT-V-0163-A01
import json, sys, os, glob, warnings, re
warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl
SRC, APP = sys.argv[1], sys.argv[2]
C = json.load(open(APP + '/js/catalog.json')); D = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
ra = {}
wb = openpyxl.load_workbook(glob.glob(SRC + '/TE_IT_V_0163_A01*')[0])
for ws in wb:
    tag = None
    for r in ws.iter_rows(min_row=5, values_only=True):
        if r[0]: tag = str(r[0]).strip()
        if tag and r[2] and 'Sin DATO' not in str(r[2]): ra[tag] = (ra[tag] + ' / ' if tag in ra else '') + re.sub(r'\s+', ' ', str(r[2])).strip()
import spec
G = {f['id']: f for f in spec.FORMS}
o = ['window.CATALOG=[']
for f in C:
    fx = f.pop('fx')
    for a, b in zip(f['sec'], G[f['id']]['sec']):
        if 'gate' in b: a['gate'] = b['gate']
    o.append(D(f)[:-1] + ',"fx":{' + ','.join(f'{D(k)}:(v,X)=>{js}' for k, js in fx.items()) + '}},')
o.append('];window.RANGOS=' + D(ra) + ';')
open(APP + '/js/catalog.js', 'w').write('\n'.join(o)); print(len(C), 'formularios', len(ra), 'rangos')
import pymupdf
for p in glob.glob(APP + '/pdf/*.pdf'):   # sin nombres de autores en las plantillas
    d = pymupdf.open(p); d.set_metadata({}); d.del_xml_metadata(); d.save(p + '.t', garbage=4, deflate=True); d.close(); os.replace(p + '.t', p)
