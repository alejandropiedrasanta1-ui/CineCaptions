# CineCaptions · By Cinema Productions
# 1_codigo/sonido_frases.py — el sonido de los captions pensado por FRASES (v6.14): un arco con su golpe, no un pop por palabra.
"""sonido_skill.elegir decide QUÉ momentos suenan (choques, tope por 10 s); aquí se decide CUÁNTO pesa cada uno dentro de su frase:

    acento    el golpe: la palabra con más fuerza de una frase que importa (gancho, dato, revelación, resultado, llamada). Su ataque cae EN la palabra
    clave     las otras palabras que cuentan
    detalle   las que solo acompañan: el mismo material en pequeño, ~6 dB más bajo; si van pegadas, algunas callan
    cierre    la última palabra de una frase con pausa detrás
    subida    antes de los pocos golpes más fuertes del video: crece y se calla 70 ms antes (el silencio es lo que hace fuerte al golpe)

Los papeles salen del juego de cada estilo (21_ESTILOS, 4_diseno/sonidos_estilos). Un pack propio, sin juego, sigue como antes.

CARÁCTER (lo elige el usuario: preferencia `sonido_caracter`): 'suave' = pocos golpes, bajos y oscuros · 'normal' · 'cine' = lo aprendido de la referencia
del dueño (2026-12-25): pocos sonidos con cuerpo y espacio; los textos callan y los golpes llevan debajo un grave de sala grande. Un video triste («Todo por
ti» dice suave) sigue siendo suave aunque se haya elegido cine.

FUERZA POR AMBIENTE: `direccion(ctx)` lee lo que dejó «Todo por ti» en las opciones de la PRO (`_direccion`: {'sonido': 'suave' | 'normal' |
'fuerte', 'tono': texto corto}). Suave = pocos golpes, sin subidas ni cortes, más bajo y más oscuro; suave y triste (testimonio, despedida…) = casi
nada; fuerte = más arcos y +2 dB. Sin nada de eso, normal."""
import re
import unicodedata

MEDIDAS = {                                      # por estilo de sonido: s entre golpes · s mínimos para que suene un detalle · s de video por subida
    'elegante': {'golpe': 4.5, 'detalle': 1.5, 'subida': 20.0},
    'dinamico': {'golpe': 3.2, 'detalle': 1.0, 'subida': 15.0},
    'lista': {'golpe': 3.6, 'detalle': 0.8, 'subida': 20.0},
    'cinetica': {'golpe': 2.8, 'detalle': 0.85, 'subida': 13.0}}
# el Estilo 2 (la frase entera, palabra a palabra) se quedaba corto con las medidas de «elegante»: 6 sonidos en 23 s. Sus toques son de fieltro y papel, los
# más quedos de los nueve: caben más seguidos sin llenar (hueco: s sin nada a partir de los que entra un detalle; aire: lo que deja a cada lado)
MEDIDAS_ESTILO = {2: {'golpe': 3.6, 'detalle': 0.95, 'subida': 16.0, 'hueco': 2.9, 'aire': 1.05}}
HUECO_ANTES = 0.070                              # el silencio entre el final de la subida y el golpe
SITIO_SUBIDA = 0.95                              # lo que necesita libre delante
CAPTION = ('pop', 'acento', 'detalle')
AMABLES = (2, 4, 6, 8, 9)                        # estilos cuyo cierre es una nota; el de los otros (1, 3, 5, 7) es un golpe
# lo fuerte que se oye cada papel frente a la voz del video (dB de sonoridad de sus mejores 100 ms; medido, no el pico): igual en los nueve estilos
OIDO = {'clave': -10.0, 'detalle': -16.0, 'acento': -6.5, 'paso': -14.0, 'cierre': -11.5, 'subida': -12.5, 'trazo': -14.5}
OIDO_ESTILO = {8: -2.0, 9: -2.0}                 # sus notas quedan sonando: con lo mismo por golpe, el conjunto sonaba 4 dB más fuerte que los demás
TOPE_OIDO = -4.5                                 # ningún sonido de GO, del juego que sea, se acerca más que esto a la voz
FUERZA = {'suave': -4.0, 'normal': 0.0, 'fuerte': 2.0}
PREF_CARACTER = 'sonido_caracter'
CARACTERES = ('suave', 'normal', 'cine')
CINE = {'golpe': 7.0, 'detalle': 99.0, 'subida': 16.0}
CINE_DB, CINE_TOPE, CINE_CAPA = 2.5, -2.5, 0.0     # el golpe, más cerca de la voz (y su techo); la capa grave, tan fuerte como el acento
TRISTE = re.compile(r'\b(trist\w*|duel\w*|luto|testimon\w*|emotiv\w*|emocion\w*|intim\w*|llor\w*|perdida\w*|despedid\w*|muert\w*|enfermedad|dolor\w*|sad|grief|'
                    r'solemn\w*|melanc\w*|nostalg\w*|homenaje|funeral\w*|sensible|delicad\w*|respet\w*|heartfelt|emotional|somber|tearful)\b')


def _plegar(t):
    return ''.join(c for c in unicodedata.normalize('NFD', str(t or '').lower()) if unicodedata.category(c) != 'Mn')


def _de(op):
    d = (op or {}).get('_direccion') if isinstance(op, dict) else None
    return d if isinstance(d, dict) else None


def leer_direccion(plan_pro):
    """Lo que dejó «Todo por ti» en un plan de la PRO: {'sonido', 'tono'} (o None)."""
    if not isinstance(plan_pro, dict):
        return None
    d = _de(plan_pro.get('opciones')) or _de(plan_pro) or (plan_pro.get('direccion_sonido') if isinstance(plan_pro.get('direccion_sonido'), dict) else None)
    return {'sonido': d.get('sonido'), 'tono': str(d.get('tono') or '')[:120], 'callado': bool(d.get('callado')), 'silencios': _tramos(d.get('silencios'))} if d else None


def _tramos(v):
    out = []
    for x in v if isinstance(v, (list, tuple)) else ():
        try:
            a, b = float(x[0]), float(x[1])
        except (TypeError, ValueError, IndexError):
            continue
        if b > a:
            out.append([round(a, 3), round(b, 3)])
    return out


def caracter(prefs=None):
    v = _plegar((prefs if isinstance(prefs, dict) else {}).get(PREF_CARACTER)).strip()
    return v if v in CARACTERES else 'normal'


def direccion(ctx=None, plan_pro=None, prefs=None):
    """{'sonido': suave|normal|fuerte, 'triste': bool, 'db': dB, 'agudos': corte de agudos o None, 'callado': sin ningún sonido, 'silencios': [[ini, fin]]
    los tramos donde el video calla a propósito (una pausa que emociona): ahí no suena nada}."""
    d = leer_direccion(plan_pro) or leer_direccion((ctx or {}).get('plan_pro')) or _de(ctx) or {}
    s = _plegar(d.get('sonido')).strip()
    s = s if s in FUERZA else 'normal'
    elegido = caracter(prefs)
    s = 'suave' if elegido == 'suave' else s
    triste = s == 'suave' and bool(TRISTE.search(_plegar(d.get('tono'))))
    return {'sonido': s, 'triste': triste, 'db': FUERZA[s] - (2.0 if triste else 0.0), 'agudos': {'suave': 5200.0}.get(s), 'callado': bool(d.get('callado')),
            'silencios': _tramos(d.get('silencios')), 'cine': elegido == 'cine' and s != 'suave'}


def calla(dire, t):
    """¿En el segundo t el video calla a propósito? (con 0,15 s de margen: el sonido de la palabra que rompe el silencio sí suena)"""
    return any(a + 0.15 < t < b - 0.15 for a, b in (dire or {}).get('silencios') or ())


def _frases_de(out, frases):
    """Los captions que suenan, repartidos por la frase en la que caen."""
    grupos, sueltos = [], []
    caps = [e for e in out if e['pool'] in CAPTION and e['tipo'] in ('texto_grande', 'texto_chico', 'acento', 'numero_precio')]
    libres = list(caps)
    for f in frases or []:
        g = [e for e in libres if f['ini'] - 0.12 <= e['segundo'] <= f['fin'] + 0.12]
        if g:
            grupos.append((f, g))
            libres = [e for e in libres if not any(e is x for x in g)]
    sueltos = libres
    return grupos, sueltos


def frasear(out, estilo, frases, dire=None, fin=None, callados=(), numero=None):
    """`out` (lo de sonido_skill.elegir, en orden) con el papel de cada caption en su `pool` y las subidas añadidas. Lo que no es caption no se toca."""
    dire = dire or direccion()
    m = dict(MEDIDAS_ESTILO.get(numero) or MEDIDAS.get(estilo) or MEDIDAS['dinamico'])
    hueco, aire_hueco = m.get('hueco') or (7.0 if estilo == 'elegante' else 4.5), m.get('aire') or 1.4
    if dire.get('cine'):
        m = dict(CINE)
    elif numero == 1:
        m['golpe'] *= 1.7                                         # en el Estilo 1 los aros llevan la mitad del peso: el golpe del héroe, más de tarde en tarde
    if dire['sonido'] == 'fuerte':
        m = {'golpe': m['golpe'] * 0.8, 'detalle': m['detalle'], 'subida': m['subida'] * 0.7}
    elif dire['sonido'] == 'suave':
        m = {'golpe': 12.0 if dire['triste'] else 7.0, 'detalle': 99.0, 'subida': None}
    out = [dict(e) for e in out if e.get('tipo') == 'mia' or not (dire.get('callado') or calla(dire, e['segundo']))]
    if dire.get('callado'):
        return out                                               # «sin efectos: que se oiga tu voz» (solo lo que el usuario pidió para una palabra)
    grupos, sueltos = _frases_de(out, frases)
    IMPORTA = ('HOOK', 'DATA', 'REVEAL', 'RESULT', 'SOLUTION', 'CTA')
    ultimo, ultimo_cierre, ultimo_dinero, golpes = -99.0, -99.0, -99.0, []
    for k, (f, g) in enumerate(grupos):
        mejor = max(g, key=lambda e: (float(e.get('fuerza') or 0) + (2.0 if e['tipo'] in ('acento', 'numero_precio') else 0.0) + (0.8 if e is g[-1] else 0.0), e['segundo']))
        importa = f.get('rol') in IMPORTA or float(f.get('importancia') or 0) >= 0.4 or len(g) >= 4
        for e in g:
            caja = e['pool'] == 'dinero' and e['segundo'] - ultimo_dinero >= 10.0 and dire['sonido'] != 'suave'      # la caja registradora, una vez cada tanto
            ultimo_dinero = e['segundo'] if caja else ultimo_dinero
            e['pool'], e['frase'] = ('dinero' if caja else 'pop'), k
        if importa and mejor['segundo'] - ultimo >= m['golpe']:
            if mejor['pool'] != 'dinero':
                mejor['pool'] = 'acento'
            ultimo = mejor['segundo']
            golpes.append((float(mejor.get('fuerza') or 0) + 4.0 * float(f.get('importancia') or 0) + (3.0 if f.get('rol') in ('REVEAL', 'RESULT', 'DATA') else 0.0), mejor))
        # el punto final: la última palabra, si no es la del golpe y detrás hay aire
        sig = next((h[0]['ini'] for h in grupos[k + 1:]), None)
        aire = sig is None or sig - f['fin'] >= 0.28
        z = g[-1]
        if aire and z['pool'] == 'pop' and len(g) >= 2 and z['segundo'] - ultimo >= 0.8 and z['segundo'] - ultimo_cierre >= 5.0:
            z['pool'], ultimo_cierre = 'cierre', z['segundo']
        # el resto: la mitad que más cuenta, clave; la otra, detalle
        resto = [e for e in g if e['pool'] == 'pop']
        orden = sorted(resto, key=lambda e: -float(e.get('fuerza') or 0))
        n_clave = (len(resto) + 1) // 2 if len(g) < 5 else max(1, len(resto) // 3)
        for e in orden[n_clave:]:
            e['pool'] = 'detalle'
    for e in sueltos:
        if e['pool'] != 'dinero':
            e['pool'] = 'detalle' if dire['sonido'] != 'suave' else 'fuera'
    if dire['sonido'] == 'suave':
        out = _casi_nada(out, {id(g) for _p, g in golpes}, dire['triste'])
        for e in out if dire['triste'] else ():                  # en algo triste ni el golpe es un golpe: la nota suave del cierre o, si el estilo pega, su detalle
            e['pool'] = ('cierre' if numero in AMABLES else 'detalle') if e['pool'] == 'acento' else e['pool']
    if dire.get('cine'):
        out = _de_cine(out, {id(g) for _p, g in golpes})
    # lo que solo acompaña y va pegado a otro, calla (nunca un golpe, una clave ni un cierre)
    limpio = []
    for j, e in enumerate(out):
        if e['pool'] == 'detalle':
            antes = e['segundo'] - (limpio[-1]['segundo'] if limpio else -9.0)
            luego = (out[j + 1]['segundo'] if j + 1 < len(out) else 1e9) - e['segundo']
            if antes < m['detalle'] or (luego < m['detalle'] * 0.55 and out[j + 1]['pool'] != 'detalle'):
                continue
        limpio.append(e)
    out = limpio
    out = _sin_huecos(out, [e for e in callados if not calla(dire, e['segundo'])], hueco, aire_hueco, fin if numero in MEDIDAS_ESTILO else None) if dire['sonido'] != 'suave' and not dire.get('cine') else out
    # las subidas: solo los golpes más fuertes, repartidos y con sitio delante
    if m['subida'] and golpes:
        total = float(fin or max(e['segundo'] for e in out) + 1.0)
        cupo, puestas = max(1, int(total / m['subida'])), []
        for _p, g in sorted(golpes, key=lambda x: -x[0]):
            t = g['segundo']
            if len(puestas) >= cupo or t < 2.2 or any(abs(t - p) < m['subida'] * 0.6 for p in puestas):
                continue
            pegados = [e for e in out if t - SITIO_SUBIDA < e['segundo'] < t - 0.01]
            if any(e['pool'] != 'detalle' for e in pegados):
                continue
            out = [e for e in out if not any(e is x for x in pegados)]
            out.append({'segundo': round(t - HUECO_ANTES, 3), 'tipo': 'subida', 'pool': 'subida', 'prioridad': 7, 'fuerza': 9.0,
                        'detalle': f"sube hacia {str(g.get('detalle') or '')[:40]}"})
            puestas.append(t)
    return sorted(out, key=lambda e: (e['segundo'], e['pool'] != 'subida'))


def _de_cine(out, golpes):
    """Los textos callan: quedan los golpes, el último cierre, lo que pidió el usuario y los cortes, aros y motions que respiran (≥ 2,5 s de todo lo demás)."""
    ultimo_cierre = max((e['segundo'] for e in out if e['pool'] == 'cierre'), default=None)
    fijos = [e for e in out if id(e) in golpes or e.get('tipo') in ('mia', 'gancho', 'logo', 'remate') or e['pool'] == 'impacto' or (e['pool'] == 'cierre' and e['segundo'] == ultimo_cierre)]
    quedan = list(fijos)
    for e in out:
        if any(e is x for x in fijos) or e['pool'] in CAPTION + ('cierre', 'dinero'):
            continue
        if all(abs(e['segundo'] - x['segundo']) >= 2.5 for x in quedan):
            quedan.append(e)
    return sorted(quedan, key=lambda e: e['segundo'])


def sin_juego(out):
    """Los papeles de una frase con la biblioteca general (un pack propio no tiene juego): el detalle es su pop 5 dB más bajo; el cierre, un pop; la subida, un riser."""
    otro = {'detalle': ('pop', -5.0), 'cierre': ('pop', -1.0), 'subida': ('riser', -3.0)}
    return [dict(e, pool=otro[e['pool']][0], ganancia_db=otro[e['pool']][1]) if e['pool'] in otro else e for e in out]


def _sin_huecos(out, callados, hueco, aire=1.4, fin=None):
    """Un tramo largo sin nada (captions sin palabra grande) se oía como un sonido que se cae: ahí entra, en pequeño, el caption que más cuenta."""
    callados = [dict(e) for e in callados if e.get('tipo') == 'texto_chico']
    if fin and out:                                              # (y también el tramo que queda hasta el final)
        return _sin_huecos(out + [{'segundo': float(fin)}], callados, hueco, aire)[:-1]
    i = 0
    while i + 1 < len(out):
        a, b = out[i]['segundo'], out[i + 1]['segundo']
        cand = [e for e in callados if a + aire <= e['segundo'] <= b - aire]
        if b - a > hueco and cand:
            e = max(cand, key=lambda e: (float(e.get('fuerza') or 0) - abs(e['segundo'] - (a + b) / 2) * .4))
            out.insert(i + 1, dict(e, pool='detalle', prioridad=1))
            callados = [x for x in callados if x['segundo'] != e['segundo']]
        else:
            i += 1
    return out


def _casi_nada(out, golpes, triste):
    """Ambiente suave: quedan los golpes (y los cierres, si no es triste); los aros y los motions, separados; ni cortes, ni subidas, ni efectos."""
    quedan, ultimo = [], -99.0
    for e in out:
        caption = e['pool'] in CAPTION + ('cierre', 'dinero', 'fuera')
        if e.get('tipo') == 'mia' or (e.get('tipo') == 'remate' and not triste) or (id(e) in golpes) or (e['pool'] == 'cierre' and not triste):
            pass                                                 # (una palabra con regla del usuario suena siempre: la pidió él)
        elif caption or e['pool'] in ('swoosh', 'whoosh', 'riser', 'glitch', 'flash', 'impacto') or e['segundo'] - ultimo < (9.0 if triste else 4.0):
            continue
        quedan.append(e)
        ultimo = e['segundo']
    return quedan


MUESTRAS = 'muestras'                            # en 2_recursos/biblioteca_sonido: «ESTILO_<n>_<carácter>.ogg», horneadas por 4_diseno/sonidos_estilos/construir.py muestras
MUESTRA_S = 7.4


def muestra(car, pack='Kinetic'):
    """La ruta de unos segundos con cómo suena ese carácter en ese estilo (dos frases imaginarias, sin voz), para el botón de escuchar junto a su control. Viajan
    horneadas con el programa: es inmediato. Solo si faltara la suya se calcula (tarda: en un hilo). None si no se puede."""
    try:
        import sfx_rules
        import sonido_skill as S
        car = caracter({PREF_CARACTER: car})
        ruta = sfx_rules.base_recursos() / S.INCLUIDA / MUESTRAS / f'ESTILO_{S.numero_estilo(pack) or 0}_{car}.ogg'
        if ruta.is_file():
            return str(ruta)
        import director_sonido_estado as E
        ruta = E.CARPETA / 'muestras' / f'{S.numero_estilo(pack) or 0}_{car}' / 'muestra.wav'
        x = componer_muestra(car, pack, ruta.parent)
        S._escribir_wav(ruta, x * min(1.0, 0.85 / (float(abs(x).max()) or 1.0)))
        return str(ruta)
    except Exception:
        return None


def componer_muestra(car, pack, carpeta):
    """El audio (2, n) de una muestra, a su nivel de GO sin voz: siete captions imaginarios (con aros en el Estilo 1) y un corte."""
    import numpy as np
    import sonido_skill as S
    lib = S.lib_incluida()
    cat = S.catalogo(lib)
    dire = direccion(prefs={PREF_CARACTER: car})
    n = S.numero_estilo(pack)
    ev = [{'segundo': t, 'tipo': 'texto_grande', 'pool': 'pop', 'prioridad': 3, 'fuerza': f, 'detalle': 'muestra'} for t, f in ((0.35, 5), (1.15, 7), (1.95, 5), (2.65, 6), (4.45, 9), (5.35, 5), (6.05, 6))]
    if n == 1:
        for k in (2, 5):
            ev[k] = dict(ev[k], tipo='aro', pool='kinetic', prioridad=8)
    ev = sorted(ev + [{'segundo': 3.35, 'tipo': 'corte', 'pool': 'swoosh', 'prioridad': 5, 'fuerza': 6, 'detalle': 'corte'}], key=lambda e: e['segundo'])
    frases = [{'ini': 0.3, 'fin': 3.0, 'rol': 'HOOK', 'importancia': 0.6}, {'ini': 4.3, 'fin': 6.4, 'rol': 'REVEAL', 'importancia': 0.9}]
    if n or car != 'normal':                                      # (un pack propio en «normal» no lleva arco: como suena en GO)
        ev = frasear(ev, 'dinamico', frases, dire, 30.0, (), n)
    filas = S.asignar(ev if n else sin_juego(ev), cat, lib, pack)
    y = np.zeros((2, int(MUESTRA_S * S.SR)), np.float32)
    for e in S.hornear(filas, cat, lib, carpeta, con_voz=False, dire=dire):
        x, i = S.leer_audio(e['archivo']), int(e['ini'] * S.SR)
        y[:, i:i + x.shape[1]] += x[:, :max(0, y.shape[1] - i)]
    k = int(0.35 * S.SR)
    y[:, -k:] *= np.linspace(1.0, 0.0, k, dtype=np.float32) ** 1.5
    return y


class Turno:
    """Qué toma suena: todas las de un papel antes de repetir ninguna, nunca una de las dos últimas y, en los estilos afinados, subiendo de nota
    dentro de la frase (la melodía acompaña el arco)."""

    def __init__(self, cat):
        self.cat, self.usos, self.ultimas, self.frase, self.nota = cat, {}, {}, None, 0.0

    def elegir(self, lista, pool, frase=None):
        if frase is not None and frase != self.frase:
            self.frase, self.nota = frase, 0.0
        prohibidas = self.ultimas.get(pool, [])[-min(2, len(lista) - 1):] if len(lista) > 1 else []
        menos = min(self.usos.get(r, 0) for r in lista)
        cand = [r for r in lista if r not in prohibidas and self.usos.get(r, 0) <= menos + (1 if len(lista) > 3 else 0)] or [r for r in lista if r not in prohibidas] or lista
        def nota(r):
            i = self.cat.get(r) or {}
            return float(i.get('nota') or 0.0) if i.get('raiz') is not None else 0.0
        suben = [r for r in cand if nota(r) > self.nota * 1.01] if pool in ('pop', 'detalle') and nota(cand[0]) else []
        r = min(suben, key=lambda x: (self.usos.get(x, 0), nota(x))) if suben else min(cand, key=lambda x: (self.usos.get(x, 0), lista.index(x)))
        self.usos[r] = self.usos.get(r, 0) + 1
        self.ultimas.setdefault(pool, []).append(r)
        if pool in ('pop', 'detalle'):
            self.nota = nota(r)
        return r
