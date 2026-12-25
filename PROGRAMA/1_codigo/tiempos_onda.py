# CineCaptions · By Cinema Productions
# 1_codigo/tiempos_onda.py — v6.13 (plan C11): ajustar cuándo empieza y acaba cada palabra viendo la onda de la voz. La parte sin interfaz.
"""
    tramo(palabras, i) -> (t0, t1)                       lo que se enseña: la palabra y sus vecinas
    onda(video, palabras, t0, t1, sr) -> np.float32      el audio de ese tramo, mono (con las pausas quitadas, el del timeline recortado)
    picos(audio, n) -> np.float32                        n barras entre 0 y 1
    mover_inicio / mover_fin / mover_palabra(palabras, i, t)     cambian la lista que se les da; una palabra nunca se queda sin tiempo ni pasa a su vecina

Con «Quitar pausas» cada palabra guarda su tiempo en el video original (src_start): el audio se busca ahí y, al mover un borde, ese tiempo se mueve igual.
"""
import numpy as np

MINIMO_S = 0.05                       # lo menos que dura una palabra
MARGEN_S = 0.35


def _t(p, clave):
    return float(p.get(clave) if p.get(clave) is not None else p.get('start') or 0.0)


def tramo(palabras, i, vecinas=2):
    a, b = max(0, i - vecinas), min(len(palabras) - 1, i + vecinas)
    t0 = max(_t(palabras[a], 'start'), _t(palabras[i], 'start') - 2.5)
    t1 = min(_t(palabras[b], 'end'), _t(palabras[i], 'end') + 2.5)
    return max(0.0, t0 - MARGEN_S), t1 + MARGEN_S


def _desfase(p):
    """Cuánto hay que sumar a un instante de esta palabra para llegar al video original (0 si no se quitaron pausas)."""
    return float(p['src_start']) - _t(p, 'start') if p.get('src_start') is not None else 0.0


def trozos(palabras, t0, t1):
    """[(desde, hasta, desfase)] que cubre t0–t1: el corte entre dos desfases distintos va donde acaba la palabra anterior."""
    cerca = [p for p in palabras if _t(p, 'end') > t0 - 5 and _t(p, 'start') < t1 + 5] or palabras[:1]
    salida, desde, actual = [], t0, _desfase(cerca[0]) if cerca else 0.0
    for ant, p in zip(cerca, cerca[1:]):
        d = _desfase(p)
        if abs(d - actual) > 0.002:
            corte = (_t(ant, 'end') + _t(p, 'start')) / 2.0
            if corte > desde:
                if corte >= t1:
                    break
                salida.append((desde, corte, actual))
                desde = corte
            actual = d
    salida.append((desde, t1, actual))
    return salida


def _leer(contenedor, a, b, sr):
    """El audio de a–b segundos del archivo abierto, mono a `sr`; con silencio donde el archivo no tiene."""
    import av
    n = max(1, int(round((b - a) * sr)))
    salida = np.zeros(n, dtype=np.float32)
    st = contenedor.streams.audio[0]
    contenedor.seek(int(max(0.0, a - 0.3) * av.time_base))
    cambio = av.AudioResampler(format='flt', layout='mono', rate=sr)
    puesto = None                                               # la posición en `salida` de lo próximo que salga del conversor

    def poner(cuadros):
        nonlocal puesto
        for c in cuadros:
            x = c.to_ndarray().reshape(-1)
            i, j = max(0, puesto), min(n, puesto + len(x))
            if j > i:
                salida[i:j] = x[i - puesto:j - puesto]
            puesto += len(x)
    for cuadro in contenedor.decode(st):
        t = float(cuadro.time or 0.0)
        if puesto is None:
            puesto = int(round((t - a) * sr))
        if t >= b:
            break
        cuadro.pts = None
        poner(cambio.resample(cuadro))
    if puesto is not None:
        poner(cambio.resample(None))
    return salida


def onda(video, palabras, t0, t1, sr=44100):
    import av
    with av.open(str(video)) as c:
        if not c.streams.audio:
            return np.zeros(int((t1 - t0) * sr), dtype=np.float32)
        return np.concatenate([_leer(c, a + d, b + d, sr) for a, b, d in trozos(palabras, t0, t1)])


def picos(audio, n):
    n = max(1, int(n))
    if not len(audio):
        return np.zeros(n, dtype=np.float32)
    bordes = np.linspace(0, len(audio), n + 1).astype(int)
    altos = np.array([np.abs(audio[a:max(b, a + 1)]).max() for a, b in zip(bordes, bordes[1:])], dtype=np.float32)
    tope = float(np.percentile(altos, 99)) or 1.0
    return np.clip(altos / max(tope, 0.02), 0.0, 1.0) ** 0.7


def _poner(p, inicio=None, fin=None):
    d = _desfase(p)
    if inicio is not None:
        p['start'] = round(float(inicio), 3)
        if p.get('src_start') is not None:
            p['src_start'] = round(p['start'] + d, 3)
    if fin is not None:
        p['end'] = round(float(fin), 3)
        if p.get('src_end') is not None:
            p['src_end'] = round(p['end'] + d, 3)


def mover_inicio(palabras, i, t):
    """El borde izquierdo. Si choca con la anterior, le quita el final (hasta dejarla en MINIMO_S)."""
    p = palabras[i]
    suelo = _t(palabras[i - 1], 'start') + MINIMO_S if i else 0.0
    t = min(max(float(t), suelo), _t(p, 'end') - MINIMO_S)
    _poner(p, inicio=t)
    if i and _t(palabras[i - 1], 'end') > t:
        _poner(palabras[i - 1], fin=t)


def mover_fin(palabras, i, t):
    p = palabras[i]
    techo = _t(palabras[i + 1], 'end') - MINIMO_S if i + 1 < len(palabras) else float('inf')
    t = max(min(float(t), techo), _t(p, 'start') + MINIMO_S)
    _poner(p, fin=t)
    if i + 1 < len(palabras) and _t(palabras[i + 1], 'start') < t:
        _poner(palabras[i + 1], inicio=t)


def mover_palabra(palabras, i, inicio):
    """Entera, sin cambiar lo que dura: se para al tocar a sus vecinas."""
    p = palabras[i]
    dura = _t(p, 'end') - _t(p, 'start')
    suelo = _t(palabras[i - 1], 'end') if i else 0.0
    techo = _t(palabras[i + 1], 'start') - dura if i + 1 < len(palabras) else float('inf')
    if techo < suelo:                                            # (ya se tocaban o se montaban: no hay sitio)
        return
    t = min(max(float(inicio), suelo), techo)
    _poner(p, inicio=t, fin=t + dura)
