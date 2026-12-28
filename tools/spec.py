# Definición de los formularios: qué celdas se completan, cómo se piden en pantalla y dónde va cada firma.
# Clave de celda: "hoja!A1" o "hoja!A1:C3". Sufijos: ">" escribe a la derecha del rótulo de la misma celda,
# "^" escribe debajo del rótulo, "@PALABRA" ubica una palabra dentro de la celda.
import re
from openpyxl.utils import get_column_letter as L, column_index_from_string as N
FORMS = []
U_P = ["Kg/cm2 ", "Bar ", "mBar", "PSI", "Pa", "kPa", "mmH2O@60F", "mmH2O@15C", "mmH2O@4C", "mmH2O@0C", '"H2O@60F', '"H2O@15C', '"H2O@4C', '"H2O@0C']

def K(s, a):
    if isinstance(a, (list, tuple)): return [K(s, x) for x in a]
    return a if '!' in a or a.startswith(('D:','P:','pre:')) else f'{s}!{a}'
def F(l, k, t='text', **kw): return dict(l=l, k=k, t=t, **kw)
def fields(title, fs, s=0, **kw):
    for f in fs: f['k'] = K(s, f['k'])
    return dict(t='fields', title=title, f=fs, **kw)
def num(l, k, **kw): return F(l, k, 'num', **kw)
def sel(l, k, o, **kw): return F(l, k, 'sel', o=o, **kw)
def area(l, k, ln=0, **kw): return F(l, k, 'area', ln=ln, **kw)
def pick(l, m, mark='x', **kw): return dict(l=l, t='pick', m=m, mark=mark, **kw)
def rng(col, r):
    if ':' in col: a, b = col.split(':'); return f'{a}{r}:{b}{r}'
    return f'{col}{r}'
def table(title, rows, cols, s=0, log=False, labels=None, **kw):
    out = []
    for i, r in enumerate(rows):
        row = []
        for c in cols:
            c = dict(c)
            if c['t'] == 'pick': c['m'] = {o: K(s, rng(x, r)) for o, x in c['m'].items()}; c['k'] = f'{s}!p{r}.{list(c["m"].values())[0].split("!")[1]}'
            elif c.get('split'): c['split'] = [K(s, rng(x, r)) for x in c['split']]; c['k'] = f'{s}!d{r}.{c["split"][0].split("!")[1]}'
            else: c['k'] = K(s, rng(c['k'], r))
            row.append(c)
        out.append(dict(n=(labels[i] if labels else str(i + 1)), c=row))
    return dict(t='table', title=title, log=log, rows=out, **kw)
def check(title, rows, opts, obs=None, s=0, txt='D', num=None, free=True, mark='x', pre=None, **kw):
    return dict(t='check', title=title, s=s, rows=list(rows), opts=opts, obs=obs, txt=txt, num=num, free=free, mark=mark, pre=pre, **kw)
def out(title, fs, s=0, verdict=None, gate=None):
    return dict(t='out', title=title, f=[dict(l=l, k=K(s, k)) for l, k in fs], verdict=K(s, verdict) if verdict else None, gate=gate)
def form(id, cat, code, title, src, sheets, sec, b=None, sign=None, icon='doc', **kw):
    b = {k: ([K(0, x) for x in (v if isinstance(v, list) else [v])]) for k, v in (b or {}).items()}
    sign = [dict(r=x[0], img=K(0, x[1]) if x[1] else None, n=K(0, x[2]) if len(x) > 2 and x[2] else None, d=K(0, x[3]) if len(x) > 3 else None, req=(i == 0)) for i, x in enumerate(sign or [])]
    FORMS.append(dict(id=id, cat=cat, code=code, title=title, src=src, sheets=sheets, sec=sec, b=b, sign=sign, icon=icon, **kw))

PM, TC, VA, OG, PAT, PL, PS = 'pm', 'ttcc', 'valv', 'gto', 'pat', 'planta', 'psma'
SN = {'SI': 'SÍ', 'NO': 'NO', 'NA': 'N/A'}
AP = {'SI': 'APTO', 'NO': 'NO APTO', 'NA': 'N/A'}

# ---------------------------------------------------------------- Mtto en PM
form('PGCO101-F01', PM, 'PGCO101-F01', 'Calibración de presión absoluta', 'PGCO101_F01', [('Datos',), ('Certificado de calibración',)], [
    fields('Instrumento a calibrar', [F('N° de acta', 'G5:I5'), F('Marca', 'D12:E12'), F('Modelo', 'H12:I12'), F('N° de serie', 'K12'),
        sel('Unidad', 'J14', U_P, d='kPa'), num('Incertidumbre aceptada', 'F14', d='0,5'), sel('Expresada en', 'G14', ['%', '=J14'], d='%')]),
    table('Patrones utilizados', [16, 17, 18], [F('Marca', 'D'), F('Modelo', 'F:G'), F('N° serie', 'I'), F('Tag', 'K')], labels=['Patrón 1', 'Patrón 2', 'Barómetro']),
    fields('Presión atmosférica', [sel('Interviene valor fijo de P. atmosférica', 'H20', ['SI', 'NO'], d='NO'), num('Valor fijo de P. atmosférica', 'H21:I21', show=['0!H20', 'SI']), sel('Utiliza barómetro', 'H22', ['SI', 'NO'], d='SI')]),
    table('Certificado del patrón', range(29, 33), [sel('Patrón', 'E', ['1', '2'], d='1'), num('Valor ref.', 'F'), num('Desvío', 'G'), num('Incert. exp.', 'H'), num('Factor k', 'I', d='2')], labels=['Punto 1', 'Punto 2', 'Punto 3', 'Punto 4']),
    table('Certificado del barómetro', [39, 40], [num('Valor ref.', 'F'), num('Desvío', 'G'), num('Incert. exp.', 'H'), num('Factor k', 'I', d='2')], labels=['Punto 1', 'Punto 2'], show=['0!H22', 'SI']),
    fields('Resolución', [sel('Decimales del patrón', 'I43', list('123456'), d='1'), sel('Decimales del instrumento', 'I44', list('123456'), d='1')]),
    table('Lecturas de calibración', range(50, 62), [num('Leído patrón', 'E'), num('Barómetro', 'F', show=['0!H22', 'SI']), num('Leído a calibrar', 'H')], labels=[f'{p} · {i}' for p in ('I', 'II', 'III', 'IV') for i in (1, 2, 3)]),
    out('Resultado', [('Desvío I', 'I50:I52'), ('Desvío II', 'I53:I55'), ('Desvío III', 'I56:I58'), ('Desvío IV', 'I59:I61'), ('Incertidumbre ampliada', 'H63'), ('Factor de cobertura', 'H64')], verdict='E67:J67', gate=['0!F29:I32', '0!E50:E61', '0!H50:H61']),
    fields('Observaciones', [area('Observaciones', 'C70:K73', 4)])],
    dict(fecha='D8:E8', tag='J11:K11'), [('Responsable de la calibración', 'D74:F77'), ], icon='mano', cert='1!B78:E84', static=['1!H14'], noout=['0!I22', '0!J21'], state={'0!H20': 'NO', '0!H22': 'SI', '0!E30': 2}, variants=[dict(when=['0!H20', 'SI'], sfx='-fijo', state={'0!H20': 'SI', '0!E30': 2}), dict(when=['0!H22', 'NO'], sfx='-sinbar', state={'0!H20': 'NO', '0!H22': 'NO', '0!E30': 2})], warn=[f'0!L{r}' for r in range(50, 62)])

form('PGCO101-F04', PM, 'PGCO101-F04', 'Calibración de transmisor de temperatura', 'PGCO101_F04', [('Datos',), ('Certificado de calibración',)], [
    fields('Instrumento a calibrar', [F('N° de acta', 'G5:I5'), F('Marca', 'D12:E12'), F('Modelo', 'H12:I12'), F('N° de serie', 'K12'), sel('Unidad', 'J14', ['°C', '°F'], d='°C'), num('Incertidumbre aceptada', 'F14', d='0,6')]),
    table('Patrones utilizados', [16, 17], [F('Marca', 'D'), F('Modelo', 'F:G'), F('N° serie', 'I'), F('Tag', 'K')], labels=['Patrón 1', 'Patrón 2']),
    table('Certificado del patrón', range(23, 26), [sel('Patrón', 'E', ['1', '2'], d='1'), num('Valor ref.', 'F'), num('Desvío', 'G'), num('Incert. exp.', 'H'), num('Factor k', 'I', d='2')], labels=['Punto 1', 'Punto 2', 'Punto 3']),
    fields('Resolución', [sel('Decimales del patrón', 'J27', list('1234'), d='4'), sel('Decimales del instrumento', 'J28', list('1234'), d='4')]),
    table('Lecturas de calibración', range(33, 42), [num('Leído patrón', 'F'), num('Leído a calibrar', 'H')], labels=[f'{p} · {i}' for p in ('I', 'II', 'III') for i in (1, 2, 3)]),
    out('Resultado', [('Error I', 'I33:I35'), ('Error II', 'I36:I38'), ('Error III', 'I39:I41'), ('Incertidumbre ampliada', 'H46'), ('Factor de cobertura', 'H47'), ('Incert. p/ lazo de caudal (%°K)', 'I52')], verdict='E50:J50', gate=['0!F23:I25', '0!F33:F41', '0!H33:H41']),
    fields('Observaciones', [area('Observaciones', 'C57:K60', 4)])],
    dict(fecha='D8:E8', tag='J11:K11'), [('Responsable de la calibración', 'C62:E66')], icon='transmisor', cert='1!B74:E80', static=['1!H14'], state={'0!E24': 2}, warn=[f'0!L{r}' for r in range(33, 42)] + ['0!K23', '0!K24', '0!K25'])

form('PGCO104-F01', PM, 'PGCO104-F01', 'Calibración de sensor de temperatura (RTD / termocupla)', 'PGCO104_F01', [('Datos',), ('Certificado de calibración',)], [
    fields('Sensor a calibrar', [F('N° de acta', 'G5:I5'), sel('Tipo de sensor', 'E11:I11', ['Temperatura - sensor RTD', 'Temperatura - sensor termocupla'], d='Temperatura - sensor RTD'), F('N° de serie', 'K12:L12'), sel('Unidad', 'K14', ['°C', '°F'], d='°C'), num('Incertidumbre aceptada', 'F14', d='1')]),
    table('Patrones utilizados', [16, 17], [F('Marca', 'D'), F('Modelo', 'F:G'), F('N° serie', 'J'), F('Tag', 'L')], labels=['Termómetro', 'Lector de sensor']),
    table('Certificado del termómetro patrón', range(24, 27), [num('Valor ref.', 'F'), num('Desvío', 'G'), num('Incert. exp.', 'H'), num('Factor k', 'I', d='2')], labels=['Punto 1', 'Punto 2', 'Punto 3']),
    table('Certificado del lector de sensor', range(33, 36), [num('Desvío', 'G'), num('Incert. exp.', 'H'), num('Factor k', 'I', d='2')], labels=['Punto 1', 'Punto 2', 'Punto 3']),
    fields('Resolución', [sel('Decimales del termómetro patrón', 'I37', list('1234'), d='4'), sel('Decimales del lector', 'I38', list('1234'), d='4')]),
    table('Lecturas de calibración', range(44, 53), [num('Termómetro patrón', 'F'), num('Lector de sensor', 'H')], labels=[f'{p} · {i}' for p in ('I', 'II', 'III') for i in (1, 2, 3)]),
    out('Resultado', [('Error I', 'J44:J46'), ('Error II', 'J47:J49'), ('Error III', 'J50:J52'), ('Incertidumbre ampliada', 'H57'), ('Factor de cobertura', 'H58'), ('Incert. p/ lazo de caudal (%°K)', 'H63')], verdict='E61:J61', gate=['0!F24:I26', '0!G33:I35', '0!F44:F52', '0!H44:H52']),
    fields('Observaciones', [area('Observaciones', 'C68:L71', 4)])],
    dict(fecha='D8:E8', tag='K11:L11'), [('Responsable de la calibración', 'C74:E80')], icon='termometro', cert='1!B78:E84', warn=[f'0!M{r}' for r in range(44, 53)])

COMP = ['N2', 'CO2', 'C1', 'C2', 'C3', 'iC4', 'nC4', 'iC5', 'nC5', 'C6+', 'C7', 'C8']
form('PGCO105-F01', PM, 'PGCO105-F01', 'Verificación de computador de volumen AGA 3', 'PGCO105_F01', [('P. Dif.',)], [
    fields('Datos del acta', [F('N° de acta', 'G5:H5'), F('N° de serie', 'D14:E14')]),
    fields('Datos leídos', [F('Definición (leído)', 'H19:I19')]),
    table('Configuración vs. leído', [21, 23, 25, 47, 49], [F('Configuración', 'F:G'), F('Leído', 'H:I')], labels=['Presión atmosférica', 'Diámetro de placa', 'Diámetro tubo de medición', 'Densidad', 'Poder calorífico']),
    fields('Rangos configurados', [F('Rango de presión', 'F27:G27'), F('Rango de presión diferencial', 'F29:G29'), F('Rango de temperatura', 'F31:G31'), F('Origen composición cromatográfica', 'F33:I33')]),
    table('Composición cromatográfica', range(34, 46), [num('Configuración', 'F:G'), num('Leído', 'H:I')], labels=COMP),
    fields('Observaciones', [area('Observaciones', 'C53:K59')])],
    dict(fecha='D8:E8', tag='D13:E13'), [('Responsable de la verificación', 'D60:E63')], icon='computador')
form('PGCO105-F02', PM, 'PGCO105-F02', 'Verificación de computador de volumen AGA 7', 'PGCO105_F02', [('AGA7',)], [
    fields('Datos del acta', [F('N° de acta', 'H6:I6'), F('N° de serie', 'E14:F14')]),
    fields('Datos leídos', [F('Definición (leído)', 'I19:J19')]),
    table('Configuración vs. leído', [21, 23, 25, 47, 49], [F('Configuración', 'G:H'), F('Leído', 'I:J')], labels=['Presión atmosférica', 'Factor de pulsos', 'Factor de multiplicación', 'Densidad', 'Poder calorífico']),
    fields('Rangos configurados', [F('Rango de caudal cond. flujo', 'G27:H27'), F('Rango de presión', 'G29:H29'), F('Rango de temperatura', 'G31:H31'), F('Origen composición cromatográfica', 'G33:J33')]),
    table('Composición cromatográfica', range(34, 46), [num('Configuración', 'G:H'), num('Leído', 'I:J')], labels=COMP),
    fields('Observaciones', [area('Observaciones', 'D52:L61', 5)])],
    dict(fecha='E9:F9', tag='E13:F13'), [('Responsable de la verificación', 'E62:F65')], icon='computador')

form('PGCO108-F01', PM, 'PGCO108-F01', 'Calibración de caudal según AGA 3', 'PGCO108_F01', [('Datos', 'B2:O62'), ('Certificado de calibración',)], [
    fields('Lazo de caudal', [F('N° de acta', 'H9:J9'), num('Rango mínimo', 'G17:H17'), num('Rango máximo', 'K17:N17'), F('Unidad', 'K18:N18', d='sm3/h'), num('Beta', 'G23')]),
    table('Fuentes de incertidumbre', range(27, 33), [F('Certificado', 'H'), num('Incert. ampliada', 'I'), num('Factor k', 'J')], labels=['Transmisor de presión', 'Presión diferencial', 'Transmisor temperatura', 'Termoresistencia', 'Diámetro del orificio', 'Diámetro tubo de med.']),
    table('Otras fuentes (# = se asume la admitida)', range(33, 39), [F('Certificado', 'H'), F('Incert. ampliada', 'I', d='#'), num('Factor k', 'J')], labels=['Densidad del gas', 'Compresib. cond. flujo', 'Compresib. cond. base', 'Coef. de descarga', 'Factor de expansión', 'Poder calorífico'], calc=True),
    out('Resultado', [('Caudal estándar (%)', 'I39'), ('Caudal ref. 9300 kcal/m³ (%)', 'I40'), ('Incertidumbre de lazo (%)', 'I20')], verdict='G21:I21', gate=['0!I27:J32', '0!G23']),
    fields('Observaciones', [area('Observaciones', 'D47:M51', 5)])],
    dict(fecha='E12:F12', tag='K16:N16'), [('Responsable de la calibración', 'E53:G57'), ('Presente en la calibración', '1!J56:M63')], icon='caudal', cert='1!B56:E63')
form('PGCO108-F02', PM, 'PGCO108-F02', 'Calibración de caudal según AGA 7', 'PGCO108_F02_ACTA_DE_CALIBRACION_DE_CAUDAL_SEGUN_AGA7.xlsx', [('Datos', 'B2:N68'), ('Certificado de calibración',)], [
    fields('Lazo de caudal', [F('N° de acta', 'H9:J9'), sel('Tipo de medidor', 'F18:G18', ['Turbina', 'Ultrasónico', 'Rotativo', 'Diafragma'], d='Turbina'), num('Rango inferior: desde (sm³/h)', 'G16:H16'), num('Rango inferior: hasta', 'K16:M16'), num('Rango superior: hasta', 'K17:M17')]),
    table('Fuentes de incertidumbre', range(28, 33), [F('Certificado', 'H'), num('Incert. ampliada', 'I'), num('Factor k', 'J')], labels=['Medidor rango inferior', 'Medidor rango superior', 'Transmisor de presión', 'Transmisor de temperatura', 'Termoresistencia']),
    table('Otras fuentes (# = se asume la admitida)', range(33, 36), [F('Certificado', 'H'), F('Incert. ampliada', 'I', d='#'), num('Factor k', 'J')], labels=['Compresib. cond. base', 'Compresib. cond. fluido', 'Poder calorífico'], calc=True),
    out('Resultado', [('Lazo rango inferior (%)', 'I22'), ('Lazo rango superior (%)', 'I23')], verdict='G24:I24', gate=['0!I28:J32']),
    fields('Observaciones', [area('Observaciones', 'D48:M53', 6)])],
    dict(fecha='E12:F12', tag='L15:M15'), [('Responsable de la calibración', 'E55:G60')], icon='caudal', cert='1!B67:E74')

UC = ['%', 'ppm']
form('PGCO112-F01', PM, 'PGCO112-F01', 'Verificación de medidor ultrasónico', 'PGCO112_F01', [('Hoja1',)], [
    fields('Medidor', [F('N° de acta', 'G5:H5'), sel('Uso', 'D13:E13', ['FISCAL', 'OPERATIVO'], d='FISCAL'), F('Marca', 'H12:J12'), F('Modelo', 'H13:J13'), sel('N° de paths', 'H14:J14', list('123456'), d='4')]),
    table('Velocidad del sonido leída (m/s)', range(19, 29), [num(f'Cuerda {c}', x, minv=['0!H14:J14', i + 1]) for i, (c, x) in enumerate(zip('ABCDEF', 'EFGHIJ'))], labels=[f'Lectura {i}' for i in range(1, 11)]),
    fields('Condiciones de proceso', [num('Caudal', 'E31:F31'), sel('Unidad de caudal', 'G31', ['m3/h', 'pie3/h'], d='m3/h'), num('Pm', 'I31'), sel('Unidad de presión', 'J31', ['BarG', 'BarA', 'PSIG', 'PSIA'], d='BarA'), num('Tm', 'E32'), sel('Unidad de temperatura', 'F32', ['°C', '°F'], d='°C'), num('VOS calculada (m/s)', 'I32')]),
    fields('Análisis de gas', [F('Cromatógrafo', 'J38:K38'), F('Tomamuestra', 'J39:K39')]),
    table('Composición del gas', range(40, 46), [num('Valor', 'D'), sel('Unidad', 'E', UC, d='%')], labels=['C1', 'C2', 'C3', 'iC4', 'nC4', 'iC5'], calc=True),
    table('Composición del gas (cont.)', range(40, 46), [num('Valor', 'G'), sel('Unidad', 'H', UC, d='%')], labels=['nC5', 'C6+', 'C7', 'C8', 'CO2', 'N2'], calc=True),
    out('Resultado', [(f'Dif. % cuerda {c}', f'{x}35') for c, x in zip('ABCDEF', 'EFGHIJ')], verdict='D48:I49', gate=['0!E19:J28', '0!I32']),
    fields('Observaciones', [area('Observaciones', 'C53:K57', 5)])],
    dict(fecha='D9:E9', tag='D12:E12'), [('Verificó', 'D59:E61'), ('Controló', 'H59:I61')], icon='ultrasonico')

def _agc():
    rows = []
    for i in range(6):
        a, b = L(4 + 2 * i), L(5 + 2 * i); mv = ['0!N14', i + 1]
        rows.append(dict(n=f'Cuerda {i+1}', c=[num('Nivel A.G.C. A', f'0!{a}21', minv=mv), num('Nivel A.G.C. B', f'0!{b}21', minv=mv), num('Límite A.G.C. A', f'0!{a}22', minv=mv), num('Límite A.G.C. B', f'0!{b}22', minv=mv), num('Performance', f'0!{a}23:{b}23', minv=mv)]))
    return dict(t='table', title='Parámetros por cuerda', log=False, rows=rows)
form('PGCO113-F01', PM, 'PGCO113-F01', 'Inspección de medidor ultrasónico Instromet', 'PGCO113_F01', [('Hoja1', 'B2:P68')], [
    fields('Medidor', [F('N° de acta', 'H5:J5'), F('Modelo', 'J13:N13'), sel('Electrónica', 'J14', ['Serie 2', 'Serie 3', 'Serie 4', 'Serie 6'], d='Serie 2'), sel('N° de paths', 'N14', list('3456'), d='6')]),
    _agc(),
    fields('Condiciones', [num('Ángulo de swirl', 'E30'), sel('Circulación de gas', 'M30', ['SI', 'NO'], d='SI'), num('Caudal (m³/h)', 'D32:E32')]),
    out('Resultado', [], verdict='C36:N36', gate=['0!D21:O23']),
    fields('Observaciones', [area('Observaciones', 'C51:O58', 8)])],
    dict(fecha='D10:E10', tag='D13:E13'), [('Verificó', 'K60:O63')], icon='ultrasonico')

form('PGCO205-F01', PM, 'PGCO205-F01', 'Determinación del contenido de azufre', 'PGCO205_F01', [('PGTO 205-F01', 'B2:W55')], [
    fields('Toma de muestra', [F('Área azufre', 'L6:Q6'), F('Toma muestra', 'L7:Q7')]),
    table('Determinaciones', range(10, 41), [F('Fecha', 'C', 'date'), F('Hora', 'D', 'time'), sel('SH2 menor a', 'E', ['', '<']), num('SH2 (ppm)', 'F'), sel('CS2 menor a', 'H', ['', '<']), num('CS2 (ppm)', 'I'), sel('Mercap. menor a', 'K', ['', '<']), num('Mercaptanos (ppm)', 'L'), F('Firma tgs (iniciales)', 'U'), F('Cliente / operador', 'V')], log=True),
    fields('Observaciones', [area('Observaciones', 'C44:V46')])],
    {}, [('Por tgs', 'E47:K49', 'E51:K52'), ('Por cliente', 'Q47:V49', 'Q51:V52')], icon='gas')

CG = ['N2', 'CO2', 'C1', 'C2', 'C3', 'iC4', 'nC4', 'iC5', 'nC5', 'C6', 'C7', 'C8', 'C9+']
form('PGCO302-F01', PM, 'PGCO302-F01', 'Verificación de cromatógrafos de línea', 'PGCO302_F01', [('Hoja1',)], [
    fields('Cromatógrafo', [F('Marca', 'D9:F9'), F('Modelo', 'D10:F10'), F('Acta N°', 'D12:F12')]),
    table('Gases patrones', [10, 11, 12], [F('Autoajuste', 'H'), F('Verificación', 'I')], labels=['Marca', 'N° de cilindro', 'Vencimiento']),
    table('Gases empleados y corridas', range(16, 29), [num('Gas de ajuste', 'E'), num('Gas de verif.', 'F'), num('1ª corrida', 'G'), num('2ª corrida', 'H')], labels=CG),
    out('Evaluación (cumple)', [(f'{c}: repetib. / reprod.', [f'F{34+i}', f'I{34+i}']) for i, c in enumerate(CG)]),
    fields('Cierre', [pick('El equipo queda funcionando de acuerdo a las tolerancias', {'SI': '0!B56:F56@SI', 'NO': '0!B56:F56@NO'}, 'ring', k='0!apto', req=1), area('Observaciones', 'B49:J55'), area('Certificaciones', 'B58:H65')])],
    dict(fecha='I58:J60', tag='D11:F11'), [('Realizado por', 'I62:J65')], icon='cromatografo')
form('PGCO314-F02', PM, 'PGCO314-F02', 'Verificación de higrómetros láser', 'PGCO314_F02', [('Hoja1', 'B2:K46')], [
    fields('Equipos', [F('Lugar', 'I7:J7', pre='fecha'), F('TAG Bureau of Mines', 'F11:J11>')]),
    table('Series de medición', range(15, 21), [num('Presión kg/cm²', 'D'), num('Temp. °C', 'E'), sel('BoM <', 'F', ['', '<']), num('BoM agua mg/m³', 'G'), sel('Higr. <', 'H', ['', '<']), num('Higrómetro mg/m³', 'I')], labels=['1 Desc.', '1 Asc.', '2 Desc.', '2 Asc.', '3 Desc.', '3 Asc.']),
    out('Resultado', [('Promedio Bureau of Mines', 'G22'), ('Promedio higrómetro', 'I22'), ('Diferencia promedio', 'J22'), ('Apto para continuar en servicio', 'I35')]),
    fields('Observaciones', [area('Observaciones', 'C26:J32')])],
    dict(tag='C11:E11>'), [('Realizado por', 'C37:D40'), ('Controlado por', 'I37:J40')], icon='higrometro')

# ---------------------------------------------------------------- Turbocompresores
def f00(hs, sheet, blocks, notes):
    form(f'TE-IT-V-0163-F00-{hs}', TC, 'TE-IT-V-0163-F00', f'Mantenimiento preventivo {hs} h – Solar Mars', 'TE_IT_V_0163_F00', [(sheet, None, dict(fity=2))], [
        fields('Datos generales', [F('Gerencia', 'V9:X9'), F('Marca', 'F12:M12', d='Solar'), F('Modelo', 'F13:M13'), F('N° de serie', 'F14:M14'), F('Potencia', 'F15:M15'), F('Servicio', 'P11:X11'), F('Datos adicionales', 'Q13:X17', 'area')]),
        *[check(t, r, dict(zip(('SI', 'NO', 'NA'), 'PQR')), 'S:X', num='C', lab=SN) for t, r in blocks],
        fields('Notas', [area('Hallazgos y/o tareas adicionales', notes)])],
        dict(fecha='P9:R9', tag='F11:M11', inst='F16:M16', equipo='F17:M17', base='P12:X12', resp='D9:M9'), [('Relevó', None)], icon='turbina', bl=dict(inst='Ubicación técnica', base='Planta'))
f00('8750', '8750 HS', [('Sistemas mecánicos', range(20, 63)), ('Instrumentación', range(64, 69))], 'C71:X78')
f00('17500', '17500 HS', [('Sistemas mecánicos', range(20, 69)), ('Instrumentación', range(70, 82))], 'C84:X91')
f00('35000', '35000 HS', [('Sistemas mecánicos', range(20, 77)), ('Instrumentación', range(78, 90)), ('Sistemas de control', range(91, 97))], 'C99:X106')
form('TE-IT-V-0163-F01', TC, 'TE-IT-V-0163-F01', 'Calibración de válvula de gas combustible Mars', 'TE_IT_V_0163_F01', [('Hoja1', 'A1:J68')], [
    fields('Turbina', [F('Turbina serie N°', 'A5:C6>')]),
    table('Lecturas (psig)', range(12, 22), [num('LEC1 (actual)', 'E'), num('LEC2 (calibración)', 'F:G')], labels=[f'PCD {p}' for p in (0, 5, 20, 40, 60, 80, 100, 130, 160, 200)]),
    dict(t='chart'), fields('Observaciones', [area('Observaciones', 'B59:H62', 2)])],
    dict(om='D5:F6>', fecha='G5:J6>'), [('Controló', 'G65:H67>', 'B65:F67>')], icon='valvula-control', chart=True)
def f034(n, gen, src, ck, sw, tr, y1, y2, y3, o1, o2, o3):
    a = f'F0{n}'
    names = {3: ('F02-H1 - Datos de entrada', 'F03-H2 - Check List Tareas', 'F03-H3 - Lista Switches ', 'F03-H4 - Transm.'), 4: ('F04-H1 - Datos de entrada', 'F04-H2 - Check List Tareas', 'F04-H3 - Lista Switches', 'F04-H4 - Transmisores')}[n]
    opt = lambda s, t, r, obs, **k: check(t, r, {'SI': 'M', 'NO': 'O'}, obs, s=s, num='B', mark='box', lab={'SI': 'SÍ', 'NO': 'NO'}, **k)
    form(f'TE-IT-V-0163-{a}', TC, f'TE-IT-V-0163-{a}', f'Mtto. de instrumentos Mars SoLoNOx ({gen} generación)', src, [(names[0],), (names[1],), (names[2], None, dict(opt=1)), (names[3], None, dict(opt=1))], [
        fields('Equipo', [sel('Paquete (h)', 'C8:E8', ['8750', '17500', '35000'], req=1), F('Modelo', 'C12:E12', d='MARS 90'), F('N° serie (skid)', 'C13:E13'), F('N° serie (turbina)', 'C14:E14')]),
        opt(1, 'Tareas previas al paro', range(17, 30, 2), 'R:X', txt='C'), opt(1, 'Tareas durante el paro', ck, 'R:X', txt='C'),
        fields('Observaciones de tareas', [area('Observaciones', o1)], s=1),
        opt(2, 'Lista de switches · ¿requiere ajuste?', sw, 'S:X', txt='F', pre='C', optional=1, rango=1), fields('Observaciones de switches', [area('Observaciones', o2)], s=2),
        opt(3, 'Lista de transmisores · ¿requiere ajuste?', tr, 'S:X', txt='F', pre='C', optional=1, rango=1), fields('Observaciones de transmisores', [area('Observaciones', o3)], s=3)],
        dict(om='C7:E7', fecha='C9:E9', base='C10:E10', equipo='C11:E11', resp='C15:E15'), [('Responsable', None), ('Coordinador / Responsable de planta', None, 'C16:E16')], icon='turbina', bl=dict(base='Planta'),
        stamp=[[f'{i+1}!E{y-2}:K{y-1}' for i, y in enumerate((y1, y2, y3))], [f'{i+1}!S{y-2}:X{y-1}' for i, y in enumerate((y1, y2, y3))]])
f034(3, '1ª', 'TE_IT_V_0163_F03', range(37, 68, 2), [*range(17, 36, 2), 36, 38], range(18, 65, 2), 77, 45, 73, 'A75:Y75', 'A40:Y41', 'A68:Y69')
f034(4, '2ª', 'TE_IT_V_0163_F04', range(37, 68, 2), range(17, 40, 2), range(18, 71, 2), 78, 46, 79, 'A75:Y75', 'A41:Y42', 'A74:Y75')

# ---------------------------------------------------------------- Válvulas
def psv(s, H, omk, dcol):
    d = {'tag': 'G10:N10', 'pset': 'G11:J11', 'pu': 'L11:N11', 'eq': 'G12:N12', 'pl': 'G13:N13', 'ar': 'G14:N14', 'ma': 'U10:AB10', 'ti': 'U11:AB11', 'se': 'U12:AB12', 'de': 'U13:AB13', 'sen': 'U14:AB14', 'ds': dcol[0], 'ss': dcol[1], 'cp': dcol[2], 'fe': 'F6:O6', 'om': omk}
    return {k: K(s, v) for k, v in d.items()}
def psvform(id, title, sheets, main, extra, sign, icon='psv', stamp=[]):
    ks = []
    for i, (sh, *_r) in enumerate(sheets):
        big = 'REGISTRO' in sh; c, e = ('AJ', 'AQ') if big else ('AI', 'AP')
        ks.append(psv(i, sh, 'AI6:AR6' if big else 'AH6:AQ6', [f'{c}10:{e}10', f'{c}11:{e}11', f'{c}12:{e}13']))
    g = lambda k: [x[k] for x in ks]
    form(id, VA, 'TE-IT-M-0108-F01', title, 'TE_IT_M_0108_F01', sheets, [
        fields('Datos de la PSV', [num('Presión de SET', g('pset'), req=1), sel('Unidad', g('pu'), ['Kg/cm2', 'PSI', 'Bar', 'kPa'], d='Kg/cm2'), F('Marca', g('ma')), F('Tipo', g('ti')), F('N° de serie', g('se')), F('Diámetro entrada', g('de')), F('Serie entrada', g('sen')), F('Diámetro salida', g('ds')), F('Serie salida', g('ss')), F('Datos chapa del piloto', g('cp'), 'area'), F('Área', g('ar'))]),
        *main, *extra], dict(fecha=g('fe'), om=g('om'), tag=g('tag'), equipo=g('eq'), base=g('pl')), sign, icon=icon, bl=dict(base='Planta'), stamp=stamp)
RES = ['PASÓ', 'A MANTENIMIENTO']
def ensayo(t, r, res, banco, s=0, optional=False):
    cols = [num('L1', 'J:K'), num('L2', 'L'), F('Unidad', 'O:Q', d='Kg/cm2')] if banco else [num('L1', 'J:L'), F('Unidad', 'M:O', d='Kg/cm2')]
    return [table(t, [r, r + 1], cols, s=s, labels=['Presión de apertura', 'Presión de cierre'], calc=optional), fields('Resultado – ' + t, [sel('Resultado', res, RES, req=0 if optional else 1)], s=s)]
PATR = fields('Instrumento patrón', [F('TAG y N° de serie', 'G17:R17'), F('Vencimiento verif./calib.', 'AF17:AL17', 'date')])
def matriz():
    rows = []
    P = [('Cuerpo', 34, 'HJLN'), ('Bonete', 36, 'HJLN'), ('Aro', 38, 'HJLN'), ('Tobera', 40, 'HJLN'), ('Disco obturador', 42, 'HJLN'), ('Anillo de regulación', 44, 'HJLN')]
    P += [(n, r, ['V', 'X', 'Z', 'AB']) for n, r in (('Tornillo de fijación', 34), ('Bolilla', 36), ('Juntas', 38), ('Resorte', 40), ('Arandela de resorte', 42), ('Vástago', 44))]
    P += [(n, r, ['AJ', 'AL', 'AN', 'AP']) for n, r in (('Espárragos de bridas', 34), ('Fuelle', 36), ('Tornillo de calibración', 38), ('Contratuerca', 40), ('Capuchón', 42))]
    for n, r, c in P: rows.append(dict(n=n, k=f'0!m{r}{c[0]}', m={o: f'0!{x}{r}' for o, x in zip('ILRC', c)}))
    return dict(t='matrix', title='Mantenimiento', help='I: inspección · L: limpieza · R: reparación · C: cambio', rows=rows)
def medidas(s, blow):
    o = 0 if blow else -4; R = []
    ini = lambda: [F('Inicial', 'T:X'), F('Final', 'Z:AF')]; nv = lambda: ini() + [F('Nuevo', 'AH:AK')]
    R.append(table('Medidas · tornillo', [19, 20, 21], ini(), s=s, labels=['Altura libre tornillo de regulación', 'Altura libre tornillo + contratuerca', 'Altura tuerca accionamiento manual'], calc=True))
    if blow: R.append(table('Medidas · anillo blowdown', [24, 25], ini(), s=s, labels=['Superior', 'Inferior'], calc=True))
    L3 = ['Diámetro exterior', 'Diámetro interior', 'Altura asiento']
    R.append(table('Medidas · disco / obturador', [r + o for r in (28, 29, 30)], nv(), s=s, labels=L3, calc=True))
    R.append(table('Medidas · tobera', [r + o for r in (33, 34, 35)], nv(), s=s, labels=L3, calc=True))
    R.append(table('Medidas · resorte', [r + o for r in range(38, 46)], [F('Inicial', 'T:X'), F('Nuevo', 'Z:AF')], s=s, labels=['Altura total (L)', 'Espesor de espira (d)', 'Diámetro exterior', 'Diámetro interior', 'N° de espiras', 'Suplemento altura', 'Estado resorte original', '¿Se coloca resorte nuevo?'], calc=True))
    return R
psvform('TE-IT-M-0108-F01-H1', 'PSV · Acta de verificación en banco', [('H1 - ACTA VERIFICACION EN BANCO',), ('H4 - REGISTRO MEDIDAS PSV', None, dict(opt=1))],
    [PATR, *ensayo('Ensayo de recepción', 22, 'W22:AC22', True), matriz(), *ensayo('Ensayo final', 52, 'W52:AE52', True, optional=True), fields('Observaciones', [area('Observaciones', 'D57:AP66')])], medidas(1, True),
    [('Controló', 'D71:L72>', None), ('Verificó', 'N71:AB72>', None)], stamp=[['1!D69:L70>']])
for _i, _t, _sh, _x in (('H2', 'PSV · Verificación in situ', [('H2 - ACTA VERIF. IN SITU',)], []), ('H3', 'PSV · Verificación in situ del piloto', [('H3 - ACTA VERIF. PILOTO',), ('H5 - REGISTRO MEDIDAS PILOTO', None, dict(opt=1))], medidas(1, False))):
    psvform('TE-IT-M-0108-F01-' + _i, _t, _sh, [fields('Instrumento patrón', [F('TAG y N° de serie', 'G17:R17'), F('Vencimiento verif./calib.', 'AF17:AL17', 'date')]),
        *ensayo('Prueba inicial', 23, 'U23:AA23', False), *ensayo('Prueba final', 53, 'U53:AC53', False, optional=True), fields('Observaciones', [area('Observaciones', 'D57:AP67')])], _x,
        [('Controló', 'D72:L73>', None), ('Verificó', 'N72:AB73>', None)], stamp=[['1!D65:L66>']] if _i == 'H3' else [])
form('TE-IT-M-0108-F02', VA, 'TE-IT-M-0108-F02', 'Solicitud de prórroga de válvulas', 'TE_IT_M_0108_F02', [('POPE003 - F02',)], [
    fields('Solicitante', [F('Cargo', 'D14:E14', req=1), F('Departamento', 'D15:E15', req=1)]),
    fields('Prórroga', [area('Justificación', 'B18:E18', req=1), F('Datos complementarios de la válvula (ubicación, etc.)', 'B21:E21', 'area', pre='tag'), F('Fecha programada inicialmente', 'B24:E24', 'date', req=1), F('Nueva fecha propuesta', 'B27:E27', 'date', req=1), area('Riesgos asociados y medidas', 'B30:E30', req=1)])],
    dict(fecha='D12:E12', resp='D13:E13'), [('Solicitante', 'D32:D33', None, 'B35:D35@Fecha:>'), ('Responsable de Operaciones', 'D36:D37', None, 'B39:D39@Fecha:>'), ('Gerente de Operaciones', 'D40:D41', None, 'B42:D42@Fecha:>'), ('Gerente de Mantenimiento', 'D43:D44', None, 'B45:D45@Fecha:>')], icon='calendario', sigw=120, sigdx=150)
EST = ['Semestral', 'Anual', 'Bienal']
def _dup(*c): return [f'{a}{r}' if ':' not in a else rng(a, r) for a, r in c]
form('TE-IT-M-0108-F03', VA, 'TE-IT-M-0108-F03', 'Válvulas de seguridad de presión y vacío', 'TE_IT_M_0108_F03', [('Acta Verificacion', None, dict(brk=[44]))], [
    fields('Datos generales', [F('Gerencia', ['V9:X9', 'V52:X52']), F('Marca', ['G12:M12', 'G55:M55']), F('Modelo', ['G13:M13', 'G56:M56']), F('N° de serie', ['G14:M14', 'G57:M57']), F('Presión de SET', ['G15:M15', 'G58:M58']), F('Presión de SET vacío', ['H16:M16', 'H59:M59']), F('Servicio', ['Q11:X11', 'Q54:X54']), F('Diámetro', ['Q13:X13', 'Q56:X56']), F('Serie', ['Q14:X14', 'Q57:X57']), sel('Estrategia', ['Q15:X15', 'Q58:X58'], EST), F('Datos adicionales', ['Q16:X18', 'Q59:X61'], 'area')]),
    check('Verificación', range(20, 24), dict(SI='P', NO='Q', NA='R'), 'S:X', lab=AP),
    *[check(t, r, dict(SI='P', NO='Q', NA='R'), 'S:X', lab=SN) for t, r in (('Cuerpo', range(25, 29)), ('Arresta llamas', range(30, 34)), ('Plato lado vacío', range(35, 39)), ('Plato lado presión', range(40, 44)), ('Anclaje', [63, 64]), ('Tapas', range(66, 70)))],
    fields('Notas', [area('Notas', 'D70:X73', 4)])],
    dict(resp=['E9:M9', 'E52:M52'], fecha=['Q9:S9', 'Q52:S52'], tag=['G11:M11', 'G54:M54'], base=['Q12:X12', 'Q55:X55'], inst=['G17:M17', 'G60:M60'], equipo=['G18:M18', 'G61:M61']), [('Relevó', None)], icon='psv', bl=dict(base='Planta', inst='Ubicación técnica'))
form('TE-IT-M-0108-F04', VA, 'TE-IT-M-0108-F04', 'Válvulas de seguridad en línea (exceso de flujo / Shand & Jurs)', 'TE_IT_M_0108_F04', [('Acta Verificacion',)], [
    fields('Datos generales', [F('Gerencia', 'U8:W8'), F('Marca', 'F11:L11'), F('Modelo', 'F12:L12'), F('N° de serie', 'F13:L13'), F('Presión de SET', 'F14:L14'), F('Servicio', 'P10:W10'), F('Diámetro / serie / datos adicionales', 'P12:W16', 'area')]),
    check('Verificación anual', range(18, 21), dict(SI='O', NO='P', NA='Q'), 'R:W', txt='C', lab=AP), check('Mantenimiento', range(22, 25), dict(SI='O', NO='P', NA='Q'), 'R:W', txt='C', lab=SN),
    fields('Notas', [area('Notas', 'C25:W31', 7)])],
    dict(resp='D8:L8', fecha='P8:R8', tag='F10:L10', base='P11:W11', inst='F15:L15', equipo='F16:L16'), [('Relevó', None)], icon='psv', bl=dict(base='Planta', inst='Ubicación técnica'))
def sina(t, rows, si, na): return dict(t='check', title=t, opts={'SI': 'SÍ', 'NA': 'N/A'}, mark='x', items=[dict(n='', q=q, k=f'0!c.{si}{r}', m={'SI': f'0!{si}{r}', 'NA': f'0!{na}{r}'}) for q, r in rows])
form('TE-IT-V-0346-F02', VA, 'TE-IT-V-0346-F02', 'Line break · Engrase y F. de purga', 'TE_IT_V_0346_F02', [('F-PGTO-346-02',)], [
    fields('Ubicación', [F('Progresiva', 'L12', prog=1)]),
    *[fields(f'Pérdidas {n}', [pick(f'Resultado: ¿fugas {n} detectadas?', {'SI': f'0!C{r}', 'NO': f'0!D{r}'}, k=f'0!fuga{r}', req=1), pick('Reparación', {'Reparada': f'0!E{r}', 'No reparada': f'0!F{r}'}, k=f'0!rep{r}'), F('Método de inspección', f'G{r}:I{r}'), F('Observaciones', f'J{r}:L{r}')]) for n, r in (('internas', 23), ('externas', 25))],
    fields('Tipos', [F('Tipo de válvula de línea', 'B31:D31'), F('Tipo de controlador', 'G31:H31'), F('Tipo de actuador', 'J31:L31'), sel('Tipo de válvulas manuales', 'C38:D38', ['ESFÉRICA', 'MTL', 'ESFÉRICA / MTL'])]),
    sina('Válvula de línea', [('Engrase', 33), ('Operación', 34), ('Purgado de fondo de válvula', 35), ('Verificación de sellos de válvula', 36)], 'C', 'D'),
    sina('Válvulas manuales', [('Prueba de válvula', 40), ('Limpieza', 41), ('Engrase / lubricación', 42), ('Engrase / operador', 43)], 'C', 'D'),
    sina('Controlador', [(q, 33 + i) for i, q in enumerate(('Filtro de alta presión', 'Válvula de 4 vías', 'Piloto diferencial', 'Orificio calibrado', 'Válvula de retención', 'Drenadores', 'Reguladores de presión', 'PSV', 'Manómetros', 'Válvula de bloqueo', 'Conexiones neumáticas', 'Gabinete'))], 'G', 'H'),
    sina('Actuador', [('Verificación de estanqueidad', 33), ('Verificación del sistema override', 34), ('Verificación de mecanismo', 35)], 'K', 'L'),
    sina('Telemedición', [('Tensión de panel', 38), ('Verificación de cierre', 39), ('Verificación de apertura', 40), ('Tensión de batería', 41)], 'K', 'L'),
    fields('Telemedición · voltaje', [num(l, f'J{r}') for l, r in (('Tensión de panel (V)', 38), ('Verificación de cierre (V)', 39), ('Verificación de apertura (V)', 40), ('Tensión de batería (V)', 41))]),
    dict(t='check', title='Cierre de la tarea', opts={'SI': 'Realizado'}, mark='box', items=[dict(n='', q='Check out de la instalación', k='0!c.F46', m={'SI': '0!F46'})]),
    fields('Observaciones', [area('Observaciones', 'A50:L54')])],
    dict(base='B10:D10', gasoducto='B12:D12', inst='G10:I10', fecha='L10', equipo='G12:I12', aviso='D57:F57', om='D58:F58', resp='D59:F59'), [('Responsable', 'D60:F60')], icon='engrase', colw={0: {'L': 1.9}}, nofoot=1)
form('TE-IT-V-0346-F05', VA, 'TE-IT-V-0346-F05', 'Line break · Check out de válvula', 'TE_IT_V_0346_F05', [('TE-IT-V-0346-F05',)], [
    fields('Ubicación', [F('Progresiva', 'E13:G13', prog=1)]),
    check('Check out', range(22, 46), dict(SI='F', NA='G'), 'H:L', txt='B', mark='box', lab={'SI': 'SÍ', 'NA': 'N/A'})],
    dict(base='E7:G7', gasoducto='E9:G9', inst='E11:G11', fecha='K7:L7', equipo='K9:L9', aviso='E49:G49', om='E50:G50', resp='E51:G51'), [('Responsable', 'E52:G52')], icon='actuador')

# ---------------------------------------------------------------- Oficial de gasoducto
def pie(c, a): return {k: f'{c.split(":")[0]}{r}:{c.split(":")[1]}{r}' if ':' in c else f'{c}{r}' for k, r in zip(('aviso', 'om', 'resp'), a)}
form('PGMT311-F01', OG, 'PGMT311-F01', 'Control de pérdidas en cruces (carreteras y FFCC)', 'PGMT311_F01', [('F-PGTO-311-F01',)], [
    fields('Ubicación', [F('Tramo', 'D11')]),
    table('Controles', range(17, 39), [F('Fecha', 'B', 'date', d='@fecha'), F('Progresiva', 'C', prog=1), F('Descripción', 'D'), num('Pérdida %', 'E'), num('Pérdida ppm', 'F'), F('Observaciones', 'G')], log=True)],
    dict(base='D7', gasoducto='D9', fecha='G7', equipo='G9', **pie('D', (40, 42, 44))), [('Responsable', 'D46')], icon='cruce')
form('PGMT311-F02', OG, 'PGMT311-F02', 'Control de instalaciones de superficie', 'PGMT311_F02', [('PGMT311-F02',)], [
    fields('Instalación', [F('Nombre o N° de instalación', 'C12'), F('Progresiva (km)', 'I12:K12', prog=1), sel('Tipo de instalación', 'F15', [['1', '1 · Válvula de línea'], ['2', '2 · Trampa scraper'], ['3', '3 · Planta reguladora'], ['4', '4 · Otras']], req=1), sel('Motivo de inspección', 'L15', [['1', '1 · Inspección inst. superficie'], ['2', '2 · Otras']], req=1)]),
    dict(t='check', title='Tareas a realizar', opts={'SI': 'SÍ', 'NO': 'NO'}, mark='box', items=[dict(n='', q='Desmalezar', k='0!c23', m={'SI': '0!E23', 'NO': '0!M23'})] +
         [dict(n='', q=q, k=f'0!c{r}', m={'SI': f'0!E{r}', 'NO': f'0!G{r}'}) for q, r in (('Reponer alambre de púa', 29), ('Reponer alambre romboidal', 31), ('Tensar alambre púa', 33), ('Tensar alambre romboidal', 35), ('Reparar portón de acceso', 37), ('Reparar postes alambrados', 39), ('Falta pintura', 41), ('Eliminar pérdida (aceite/grasa)', 43))] +
         [dict(n='', q=q, k=f'0!d{r}', m={'SI': f'0!L{r}', 'NO': f'0!N{r}'}) for q, r in (('Reparar portón acceso', 29), ('Reparar poste alambrado', 31), ('Pintar cerco', 33), ('Pintar válvula completa', 35), ('Pintar válvula parcial', 37), ('Reponer cartel señalización', 39), ('Nivelar terreno', 41))]),
    fields('Comentarios', [area('Comentarios', 'C47:O58', 6)])],
    dict(base='D5:I5', gasoducto='D7:I7', inst='D9:I9', fecha='L5:O5', equipo='L7:O7', **pie('D:I', (62, 64, 66))), [('Responsable', 'D68:I68')], icon='instalacion', settext={0: {'L28': 'Si', 'N28': 'No'}})
form('PGMT311-F03', OG, 'PGMT311-F03', 'Picadas, accesos y cursos de agua', 'PGMT311_F03', [('F-PGTO-311-F03',)], [
    fields('Ubicación', [F('Tramo', 'F10:J10')]),
    table('Relevamiento', range(17, 33), [F('Prog. km', 'B', prog=1), pick('Tipo', {'Río/arroyo': 'C', 'Canal': 'D', 'Cuneta': 'E'}), pick('Agua', {'Con agua': 'F', 'Sin agua': 'G'}), num('Ancho', 'H'), num('Prof.', 'I'), pick('Posibilidad de paso', {'SI': 'J', 'NO': 'K'}), pick('Gasoducto', {'Tapado': 'L', 'Destapado': 'M'}), pick('Caño', {'Reparar': 'N', 'No reparar': 'O'}), pick('Revestimiento', {'Reparar': 'P', 'No reparar': 'Q'}), pick('Aviso de falla', {'SI': 'R', 'NO': 'S'}), F('Observaciones', 'T')], log=True)],
    dict(base='F6:J6', gasoducto='F8:J8', fecha='T6', equipo='T8', **pie('G:K', (36, 38, 40))), [('Responsable', 'G42:K42')], icon='agua')
form('PGMT311-F05', OG, 'PGMT311-F05', 'Relevamiento de tranqueras', 'PGMT311_F05', [('F-PGTO-311-5',)], [
    fields('Ubicación', [F('Tramo', 'E11:H11')]),
    table('Tranqueras', range(17, 34), [F('Prog. km', 'B', prog=1), pick('Tranquera existente', {'Cambiar': 'C', 'Reparar': 'D'}), pick('Tranquera del propietario', {'Buena': 'E', 'Mala': 'F'}), pick('Cadena de cierre', {'SI': 'G', 'NO': 'H'}), pick('Candado', {'SI': 'I', 'NO': 'J'}), F('Observaciones', 'K:L')], log=True)],
    dict(base='E7:H7', gasoducto='E9:H9', fecha='K7', equipo='L9', **pie('E:G', (37, 39, 41))), [('Responsable', 'E43:G43')], icon='tranquera')
form('PGMT311-F07', OG, 'PGMT311-F07', 'Recorrida diaria', 'PGMT311_F07', [('PGTO311-F07',)], [
    fields('Ubicación', [F('Tramo', 'E11:G11')]),
    table('Recorrida', range(18, 39), [F('Fecha y hora', 'B', 'datetime', d='@ahora'), pick('Novedades', {'Sin novedad': 'C', 'Con novedad': 'D'}), F('Observaciones', 'E:J'), F('Contacto', 'K'), F('Recorredor', 'L', d='@resp')], log=True)],
    dict(base='E7:I7', gasoducto='E9:I9', fecha='E51:H51', **pie('E:H', (43, 45, 47))), [('Responsable', 'E49:H49')], icon='camioneta')
form('PGMT311-F08', OG, 'PGMT311-F08', 'Control de fugas en instalaciones de superficie', 'PGMT311_F08', [('PGTO311-F08',)], [
    fields('Ubicación', [F('Progresiva', 'L7:N7', prog=1), F('P&I N° / Rev.', 'C12'), F('Método de inspección', 'I12:K12', req=1)]),
    table('Mediciones de fuga', range(17, 48), [F('TAG / válvula N°', 'B'), num('Inicial % LEL', 'C'), num('Inicial ppm', 'D'), num('Final % LEL', 'E:F'), num('Final ppm', 'G'), F('Grado', 'H:I'), sel('Sección de pérdida', 'J', [['1', '1 · Cuerpo'], ['2', '2 · Bridas'], ['3', '3 · Actuador'], ['4', '4 · Empaquetadura'], ['5', '5 · Vástago'], ['6', '6 · Otros']]), F('Localización precisa', 'K:L'), F('Observaciones', 'M:N')], log=True)],
    dict(base='D5:I5', gasoducto='D7:I7', inst='D9:I9', fecha='L5:N5', equipo='L9:N9', **pie('E:I', (54, 56, 58))), [('Responsable', 'E60:I60')], icon='fuga')
form('PGMT321-F04', OG, 'PGMT321-F04', 'Control de termogenerador Global 8550', 'PGMT321_F04', [('F-PGTO 321-4',)], [
    fields('Termogenerador', [F('Progresiva', 'D9:G9', prog=1), F('Marca', 'L7:N7', d='Global'), F('Modelo', 'L9:N9', d='8550'), F('N° de serie', 'L11:N11')]),
    table('Controles', range(19, 32), [F('Fecha', 'B', 'date', d='@fecha'), F('Controlado por', 'C', d='@resp'), F('OM SAP', 'D', d='@om'), num('Horómetro (h)', 'E'), num('Presión gas quemador (kPa)', 'F:H'), num('Temp. ambiente °C', 'I:J'), num('Temp. corregida °C', 'K:L'), num('Tensión V', 'M'), num('Corriente A', 'N'), num('Potencia W', 'O', prod=['M', 'N']), F('Observaciones', 'P:R')], log=True)],
    dict(base='D5:G5', gasoducto='D7:G7', equipo='D11:G11'), [('Controló', None)], icon='termogenerador')
form('PGMT321-F05', OG, 'PGMT321-F05', 'Relevamiento de rectificadores en plantas', 'PGMT321_F05', [('Hoja1',)], [
    fields('Planta', [F('Código de planta', 'B14:F14>')]),
    table('Rectificadores', range(16, 39, 2), [dict(l='Fecha', t='date', split=['B', 'C', 'D'], d='@fecha'), F('Hora', 'F', 'time', d='@hora'), F('Relevador', 'H', d='@resp'), F('Punto de medición', 'J'), F('Módulo N°', 'L'), num('Potencial ON', 'N'), num('Potencial OFF', 'P'), num('Tensión encontrada', 'R'), num('Corriente encontrada', 'T'), num('Tensión dejada', 'V'), num('Corriente dejada', 'X'), num('Horómetro', 'Z'), F('Rango F', 'AB'), F('Rango G', 'AC'), F('Marca', 'AE'), F('Serie', 'AF'), F('Observaciones / OM', 'AH')], log=True)],
    dict(base='J14:V14>'), [('Relevador', None)], icon='rectificador', bl=dict(base='Planta'))
form('PGMT321-F06', OG, 'PGMT321-F06', 'Relevamiento de ánodo dispersor', 'PGMT321_F06', [('Hoja1',)], [
    fields('Planta', [F('Código de planta', 'B14:G14>')]),
    table('Dispersores', range(16, 49, 2), [dict(l='Fecha', t='date', split=['B', 'C', 'D'], d='@fecha'), F('Relevador', 'F', d='@resp'), F('Ánodo tipo', 'H'), F('Coke breeze tipo', 'J')] + [num(f'Ánodo {i+1}', L(12 + 2 * i)) for i in range(20)], log=True)],
    dict(base='H14:Z14>'), [('Relevador', None)], icon='anodo', bl=dict(base='Planta'))

# ---------------------------------------------------------------- Puesta a tierra
TERR = ['Lecho Seco', 'Arcilloso', 'Pantanoso', 'Lluvias recientes', 'Arenoso seco o húmedo', 'Otro']
USO = ['Seguridad', 'Protección de equipos electrónicos', 'Neutro de transformador', 'Informática', 'Iluminación', 'Pararrayos', 'Otros']
ESQ = ['TT', 'TN-S', 'TN-C', 'TN-C-S', 'IT']
_off = [0, 41, 81, 121, 161]
# Empresas del desplegable: razón social que se imprime en la carátula, nombre en la lista, CUIT (va a todas las hojas)
EMP = [('TRANSPORTADORA DE GAS DEL SUR S.A.', 'TGS', '30-65786206-8'), ('TRANSPORTADORA DE GAS DEL SUR S.A. SDE', 'IP01', '30-71942389-9')]
_con = lambda o: ([f'3!A{9+o}:H{33+o}', f'3!I{9+o}:O{33+o}'] if o == 0 else [f'3!A{9+o}:H{32+o}', f'3!I{9+o}:O{32+o}'])
_CN = ['Puesta a tierra (PAT)', 'PAT de pararrayos', 'Continuidad de masas (RCGE)', 'Dispositivos diferenciales (ID)', 'Dispositivos de sobrecorriente (I>)']
form('B1C15-PAT', PAT, 'B1C15', 'Protocolo de medición de PAT y continuidad de masas (SRT 900/15)', 'B1C15_PAT', [('Carátula',), ('F01-PAT', None, dict(opt=1)), ('F02-RCGE', None, dict(opt=1)), ('F05-Conclusiones', None, dict(brk=[40, 80, 120, 160], optp=1))], [
    fields('Establecimiento', [sel('Razón social y CUIT', ['B4:G4', '1!A2:D2>', '2!A2:F2>'] + [f'3!A{2+o}:F{2+o}>' for o in _off], [[n, f'{l} - CUIT {c}'] for n, l, c in EMP], req=1, k2=['0!B8:C8', '1!E2:F2>', '2!G2:H2>'] + [f'3!G{2+o}:H{2+o}>' for o in _off], m2={**{n: c for n, l, c in EMP}, 'TGS SDE - Sucursal Dedicada 01': '30-71942389-9'}), F('Dirección / instalación', ['B5:G5', '1!H2:I2', '2!I2:O2>'] + [f'3!I{2+o}:O{2+o}>' for o in _off], req=1), F('Localidad', ['B6:G6', '1!A3:B3>', '2!A3:C3>'] + [f'3!A{3+o}:C{3+o}>' for o in _off]), F('Provincia', ['B7:E7', '1!D3', '2!D3:F3>'] + [f'3!D{3+o}:F{3+o}>' for o in _off]), F('C.P.', ['G7', '1!E3:F3>', '2!G3:H3>'] + [f'3!G{3+o}:H{3+o}>' for o in _off])]),
    fields('Instrumento y medición', [F('Instrumento', 'B10:E10', req=1), F('Marca', 'G10'), F('Modelo', 'B11:E11'), F('N° de serie', 'G11'), F('Fecha de calibración', 'D12:E12', 'date'), F('Certificado N°', 'G12'), F('Hora de inicio', 'D14:E15', 'time'), F('Hora de finalización', 'F14:G15', 'time'), area('Metodología utilizada', 'A17:G18'), area('Observaciones', 'A20:G26')]),
    table('F01 · Medición de PAT', range(8, 33), [F('TAG PAT', 'A'), F('Ubicación', 'B:C'), sel('Terreno', 'D', TERR), sel('Uso', 'E', USO), sel('Esquema', 'F', [''] + ESQ), num('Valor (Ω)', 'G')], s=1, log=True, outs=['H', 'I']),
    table('F02 · Continuidad de masas (RCGE)', range(16, 49), [F('TAG RCGE', 'A'), F('Ubicación', 'B:E'), sel('Esquema', 'F', ESQ, d='TN-S'), sel('Protección', 'G', ['Protección', 'Int. diferencial (ID)', 'Int. termomagnético (Iterm)', 'Int. regulable (I>)', 'Fusible (Fuse)', 'Otros']), num('Valor (Ω)', 'H'), num('Sección línea mm²', 'K'), num('Sección conductor prot. mm²', 'L'), sel('Capacidad de carga', 'M:O', ['SI', 'NO'])], s=2, log=True, outs=['I', 'J']),
    *[fields('F05 · ' + n, [area('Conclusiones', _con(o)[0]), area('Recomendaciones', _con(o)[1])], fold=i > 0) for i, (n, o) in enumerate(zip(_CN, _off))],
    fields('Documentación adjunta', [F('Certificado de calibración', 'A30:G30'), F('Plano o esquema (adjuntar foto)', 'A32:G33')])],
    dict(fecha=['A14:C15', '1!H3:I3', '2!I3:O3>'] + [f'3!I{3+o}:O{3+o}>' for o in _off]), [('Profesional interviniente (aclaración y registro)', '0!C42:G45')], icon='tester',
    stamp=[['3!K34:O36', '3!K74:O75', '3!K114:O115', '3!K154:O156', '3!K194:O196']], fill={1: ('H8', 'I8', range(8, 33)), 2: ('I16', 'J16', range(16, 49))})

# ---------------------------------------------------------------- Planta
SIT = ['Puesta en Marcha Normal', 'Puesta en Marcha Post Paro Normal', 'Puesta en Marcha Post Paro de Emergencia', 'Puesta en Marcha Post Mantenimiento', 'Puesta en Marcha Post Mantenimiento Mayor']
for _sh, _nm, _r, _sc, _nv, _l in (('PPCC', 'Plantas compresoras', range(18, 66), [18, 24, 32, 37, 42, 49, 54, 62], 67, ('seguimiento operativo', 'Mtto. Planta', 'Jefatura de Operaciones Transporte y Mtto. Transporte')), ('GPYA', 'Complejo Cerri / GPyA', range(18, 68), [18, 26, 34, 39, 44, 51, 56, 64], 69, ('seguimiento operativo', 'Mtto. Cerri', 'Mtto. Transporte'))):
    form('POPE013-A01-' + _sh, PL, 'POPE013-A01', f'Check list previo y post arranque – {_nm}', 'POPE013_A01', [(_sh, None, dict(fity=2))], [
        fields('Arranque', [F('Turno', 'D10:G10', req=1), sel('Situación', 'D12:G12', SIT, req=1), sel('Equipo', 'D14:E14', ['TC', 'MC', 'MG', 'Calentador Indirecto'], req=1, d='TC'), sel('ID del equipo', 'G14', [str(i) for i in range(1, 11)], req=1, d='1')]),
        check('Verificaciones', _r, dict(SI='D:E', NO='F:G', NA='H'), 'I', txt='C', lab=SN, secs=_sc),
        fields('Novedades para informar', [area(f'Novedades: {_l[i]}', f'C{_nv+i}:I{_nv+i}^') for i in range(3)])],
        dict(base='D7:I7', fecha='I10'), [('Operador', 'C9:C10')], icon='turbina', bl=dict(base='Planta'), sigw=110)
Q = 'D:1:0,0:'
form('PGOT671-F01', PL, 'PGOT671-F01', 'Informe de parada de emergencia (PDE)', 'PGOT671_F01', [], [
    fields('Ensayo', [F('Hora', Q + '1:0,0@Hora:>', 'time', req=1), pick('Tipo de ensayo', {'Venteo total': 'P:tipo1', 'Venteo parcial': 'P:tipo2', 'En blanco': 'P:tipo3'}, k='tipo', req=1), F('Método de ensayo empleado', Q + '3:0,0>')]),
    fields('Datos operativos (sólo PDE con venteo)', [num('P. aspiración antes (kg/cm²)', Q + '5:0,1'), num('P. aspiración después', Q + '5:1,1'), num('P. descarga antes (kg/cm²)', Q + '5:2,1'), num('P. descarga después', Q + '5:3,1'), num('Gas venteado (Std m³)', Q + '5:4,1')]),
    fields('I. Resumen del ensayo', [F('Tiempo de venteo total (máx. 4 min)', Q + '6:1,2'), F('Máquinas en operación', Q + '6:2,1'), F('Equipo no incluido en el ensayo', Q + '6:3,1'), area('Áreas excluidas y motivo', Q + '6:4,0^')]),
    fields('II. Resumen de inspección', [pick('A. Control y prueba de válvulas de bloqueo', {'SI': Q + '7:1,4', 'NO': Q + '7:1,6'}, 'strike', k='ii.a', req=1), area('Comentarios A', Q + '7:2,0^'),
        pick('B. Control y prueba de válvulas de venteo', {'SI': Q + '7:3,4', 'NO': Q + '7:3,6'}, 'strike', k='ii.b', req=1), area('Comentarios B', Q + '7:4,0^'),
        pick('C. Prueba en blanco de sensores de fuego y LEL', {'SI': Q + '7:5,3', 'NO': Q + '7:5,5', 'N/A': Q + '7:5,7'}, 'strike', k='ii.c', req=1), area('Comentarios C', Q + '8:0,0^'),
        pick('D. Prueba en blanco de pulsadores de PDE', {'SI': Q + '9:0,2', 'NO': Q + '9:0,3'}, 'strike', k='ii.d', req=1)]),
    fields('III a V. Resultados', [area('III. Equipos que exceden los tiempos', Q + '10:0,0^'), area('IV. Conclusiones y medidas correctivas', Q + '11:0,0^'), sel('V. Resultado del ensayo', 'pre:' + Q + '12:0,0^', ['Satisfactorio', 'No satisfactorio'], req=1), area('Recomendaciones para reensayo', Q + '12:0,0^')])],
    dict(inst='D:0:0,0>', resp=Q + '0:0,0>', fecha=Q + '1:0,0@Fecha:>'), [('Por planta', Q + '12:3,0'), ('Por GSAC', Q + '12:3,1'), ('Por Jefe Op. / Gerente GOT Área', Q + '12:3,2')], icon='esd', sigup=13, man={'P:tipo1': (0, 205.5, 256.5, 14, 13), 'P:tipo2': (0, 378, 256.5, 14, 13), 'P:tipo3': (0, 491, 256.5, 14, 13)})
form('POPE100-F01', PL, 'POPE100-F01', 'Control de activos fijos de instalaciones', 'POPE100_F01', [('Control Semestral', 'A2:O78', dict(a3=1))], [
    fields('Emplazamiento', [F('Emplazamiento / sector', 'D7:J8', req=1)]),
    table('Activos', range(12, 77), [sel('¿Existe en planta?', 'A', ['Si', 'No'], d='Si'), sel('¿Corresponde N° equipo SAP?', 'B', ['SI', 'NO']), F('N° equipo SAP', 'C'), F('N° activo fijo / genérico', 'D'), sel('Clase', 'E', '@Tablas!J4:J25'), F('Denominación', 'F'), F('Denominación (cont.)', 'G'), num('Stock', 'H'), F('N° de serie', 'I'), F('Fecha de alta', 'J', 'date'), num('Valor neto ($)', 'K'), sel('Inspección', 'L', '@Tablas!D4:D8'), sel('Estado', 'M', '@Tablas!F4:F8'), sel('Acción', 'N', '@Tablas!H4:H7'), F('Observaciones', 'O')], log=True)],
    dict(resp='N2:O2', fecha='N3:O3'), [('Líder / Responsable', 'N4:O5')], icon='inventario')

# ---------------------------------------------------------------- PSMA
form('PSMA555-F01', PS, 'PSMA555-F01', 'Inspección de automotor liviano', 'PSMA555_F01', [], [
    fields('Vehículo', [F('Dominio', 'D:0:2,0>', req=1), F('Tipo', 'D:0:2,3>'), num('Kilometraje', 'D:0:2,7>', req=1)]),
    dict(t='check', docx=(0, range(5, 46), 0, 1, {'SI': 4, 'NO': 5, 'NA': 6}, 7), title='Ítems inspeccionados', opts={'SI': 'S', 'NO': 'NS', 'NA': 'N/A'}, mark='x', help='S: satisfactorio · NS: no satisfactorio (indicá acción, fecha y responsable) · N/A: no aplica'),
    *[fields('Daños · ' + n, [F(f'Daño {r}', f'D:{t}:{r},1') for r in (1, 2, 3)], fold=1) for t, n in ((1, 'vista trasera'), (2, 'vista frontal'), (3, 'vista superior'), (4, 'lateral conductor'), (5, 'lateral opuesto'))]],
    dict(inst='D:0:3,0>', resp='D:0:3,3>', fecha='D:0:3,7>'), [('Inspector', None)], icon='camioneta', bl=dict(resp='Inspector'))
form('PSMA555-F03', PS, 'PSMA555-F03', 'Inventario de neumáticos', 'PSMA555_F03', [('Hoja1', 'A2:G28')], [
    fields('Relevamiento', [F('Año de relevamiento', 'B4', req=1), F('Sector', 'E4:G4', req=1)]),
    table('Neumáticos', range(9, 27), [sel('Tipo', 'A', ['Neumático M/S', 'Neumático con Clavos', 'Neumático Especial', 'Neumático Común']), num('Año de fabricación', 'B'), sel('En uso / almacenado', 'C', ['En Uso', 'Almacenado']), sel('Estado', 'D:F', ['Nuevo', 'Buen estado', 'Regular estado', 'Obsoleto', 'De baja']), F('Sector de almacenamiento / vehículo', 'G')], log=True)],
    {}, [('Responsable', None)], icon='neumatico')

# Resultados que sólo se muestran si están cargadas estas celdas (evita que un formulario vacío diga "cumple").
NEED = {
    'PGCO302-F01': {**{f'0!{c}{34+i}': [f'0!F{16+i}', f'0!G{16+i}', f'0!H{16+i}'] for i in range(13) for c in 'DEFGHI'}, **{f'0!I{16+i}': [f'0!G{16+i}', f'0!H{16+i}'] for i in range(13)}, '0!E29': ['0!E18'], '0!F29': ['0!F18'], '0!G29': ['0!G18'], '0!H29': ['0!H18'], '0!I29': ['0!G18', '0!H18']},
    'PGCO314-F02': {**{f'0!J{r}': [f'0!G{r}', f'0!I{r}'] for r in range(15, 21)}, '0!G22': ['0!G15'], '0!I22': ['0!I15'], '0!J22': [f'0!{c}{r}' for r in range(15, 21) for c in 'GI'], '0!I35': [f'0!{c}{r}' for r in range(15, 21) for c in 'GI']},
    'PGCO205-F01': {f'0!{o}{r}': [f'0!{i}{r}'] for r in range(10, 41) for o, i in (('G', 'F'), ('J', 'I'), ('M', 'L'))} | {f'0!{o}{r}': [f'0!{i}{r}' for i in 'FIL'] for r in range(10, 41) for o in 'PQ'},
    'TE-IT-M-0108-F01-H1': {f'0!M{r}:N{r}': [f'0!J{r}:K{r}'] for r in (22, 23, 52, 53)},
    'B1C15-PAT': {**{f'1!{c}{r}': [f'1!G{r}'] for r in range(8, 33) for c in 'HI'}, **{f'2!{c}{r}': [f'2!H{r}'] for r in range(16, 49) for c in 'IJ'}},
}
