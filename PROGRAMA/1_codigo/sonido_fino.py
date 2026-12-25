# CineCaptions · By Cinema Productions
# 1_codigo/sonido_fino.py — el acabado de cada sonido de GO (v6.14): variación, tono de la música, sitio para la voz y techo de pico.
"""Se usa al HORNEAR (sonido_skill.hornear, sonido_motions): todo queda dentro del WAV, así suena igual en DaVinci, Premiere y el MP4.

    retono(x, factor)              tono y largo a la vez, sin perder agudos ni ensuciar (sobremuestreo ×2)
    variar(x, info, semilla, …)    cada toma, distinta: tono (±20 centésimas si es afinado, ±3 % si no), nivel, brillo y sitio en el estéreo
    tonalidad(ruta)                (nota 0–11, 'mayor' | 'menor') de una música, o None si no está clara (perfiles de Krumhansl sobre su croma)
    semitonos(raiz, tono)          lo que hay que mover un sonido afinado para que encaje (su fundamental, o su cuarta/quinta: nunca más de ±3)
    medir_voz(audio)               bandas de la voz cada 50 ms (200–4000 Hz) y su forma de onda resumida cada 2 ms → van en la Cama del Oído
    esquivar(x, ini, cama)         baja SOLO las bandas donde el sonido taparía a la voz en ese momento (nunca el sonido entero)
    techo(x, ini, cama)            baja el sonido unos milisegundos donde, sumado a la voz, pasaría de −1 dBTP
"""
import hashlib
import math

import numpy as np

SR = 48000
BLOQUE_S = 0.05                                  # el de sonido_oido (la Cama)
BORDES = (200.0, 320.0, 480.0, 700.0, 1000.0, 1450.0, 2100.0, 2950.0, 4000.0)      # 8 bandas: donde la voz se entiende
ONDA_S = 0.002
MARGEN_BANDA = 1.5                               # en cada banda, el sonido se queda por debajo de la voz (ya va ~10 dB más bajo en conjunto: esto es para
                                                 # el que tiene toda su fuerza justo donde se entiende la palabra)…
BAJA_MAX, BAJA_ATAQUE = 8.0, 3.0                 # …bajando como mucho 8 dB (3 en los primeros 15 ms: el golpe conserva su filo)
DEVUELVE = 3.0                                   # lo que se pierde ahí se recupera subiendo el resto (hasta 3 dB): se aparta, no desaparece
MINIMO = 0.04
TECHO = 10 ** (-1.5 / 20)                        # suma de voz y sonido (0,5 dB de sobra para el pico entre muestras)


def _azar(semilla):
    return np.random.default_rng(int(hashlib.sha1(str(semilla).encode('utf-8')).hexdigest()[:12], 16))


def retono(x, factor):
    if abs(factor - 1.0) < 0.001 or x.shape[1] < 16:
        return x
    import sonido_oido as O
    largo = x.shape[1]
    n = O.largo_rapido(largo + 32)
    X = np.fft.rfft(x, n, axis=1)
    Y = np.zeros((x.shape[0], n + 1), X.dtype)
    Y[:, :X.shape[1]] = X
    y = np.fft.irfft(Y, 2 * n, axis=1) * 2
    m = max(8, int(largo / factor))
    p = np.minimum(np.arange(m) * 2.0 * factor, 2 * n - 1.001)
    i = p.astype(int)
    u = (p - i).astype(np.float32)
    return (y[:, i] * (1 - u) + y[:, np.minimum(i + 1, 2 * n - 1)] * u).astype(np.float32)


def filtrar(x, agudos=None, graves=None, orden=2):
    """Corte suave de agudos / graves en frecuencia (sin mover el ataque)."""
    n = x.shape[1]
    if n < 64 or not (agudos or graves):
        return x
    import sonido_oido as O
    N = O.largo_rapido(n + 64)
    f = np.fft.rfftfreq(N, 1 / SR)
    h = np.ones(f.size)
    if agudos:
        h /= np.sqrt(1 + (f / agudos) ** (2 * orden))
    if graves:
        h /= np.sqrt(1 + (graves / np.maximum(f, 1.0)) ** (2 * orden))
    return np.fft.irfft(np.fft.rfft(x, N, axis=1) * h, N, axis=1)[:, :n].astype(np.float32)


def variar(x, info, semilla, semitonos_=0, agudos=None):
    """(audio, dB): la misma toma nunca suena dos veces igual, y rehacer el mismo video da lo mismo (azar fijo por la semilla)."""
    r = _azar(semilla)
    afinado = info.get('raiz') is not None
    t = float(r.uniform(-1, 1)) * (0.011 if afinado else 0.030)
    x = retono(x, 2 ** ((semitonos_ if afinado else 0) / 12) * (1 + t))
    brillo = float(r.uniform(9500, 16000))
    x = filtrar(x, min(brillo, agudos or 1e9), orden=1 if not agudos else 2)
    if info.get('papel') != 'acento':                            # el golpe, siempre en el centro; lo demás, un poco a un lado u otro
        p = float(r.uniform(-0.16, 0.16))
        x = x * np.array([[1 - max(0.0, p)], [1 + min(0.0, p)]], np.float32)
    return x.astype(np.float32), float(r.uniform(-0.9, 0.9))


# ------------------------------------------------------------------------------------------------ el tono de la música
_MAYOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MENOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
_TONOS = {}


def tonalidad_de(x, sr):
    """(nota, modo) del audio mono x, o None si no gana con claridad."""
    n, salto = 8192, 4096
    if x.size < n * 4:
        return None
    f = np.fft.rfftfreq(n, 1 / sr)
    ok = (f > 80) & (f < 1800)
    clase = np.round(12 * np.log2(f[ok] / 261.6256)).astype(int) % 12
    ven, croma = np.hanning(n), np.zeros(12)
    for i in range(0, x.size - n, salto):
        m = np.abs(np.fft.rfft(x[i:i + n] * ven))[ok]
        m = np.where(m > np.median(m) * 6, m, 0.0)              # solo lo que sobresale: notas, no batería
        c = np.bincount(clase, m, 12)
        croma += c / (c.sum() + 1e-9)
    if croma.sum() <= 0:
        return None
    todos = sorted(((float(np.corrcoef(np.roll(p, k), croma)[0, 1]), k, modo) for p, modo in ((_MAYOR, 'mayor'), (_MENOR, 'menor')) for k in range(12)), reverse=True)
    if not math.isfinite(todos[0][0]) or todos[0][0] < 0.55:
        return None
    return todos[0][1], todos[0][2]


def tonalidad(ruta, segundos=60):
    """La de un archivo de música (en caché por ruta y fecha). Nunca lanza."""
    try:
        import os
        clave = (str(ruta), os.path.getmtime(str(ruta)))
        if clave not in _TONOS:
            import av
            trozos, total = [], 0
            with av.open(str(ruta)) as c:
                rs = av.AudioResampler(format='flt', layout='mono', rate=11025)
                for fr in c.decode(audio=0):
                    for g in rs.resample(fr) or []:
                        trozos.append(g.to_ndarray().ravel())
                        total += trozos[-1].size
                    if total > segundos * 11025:
                        break
            _TONOS[clave] = tonalidad_de(np.concatenate(trozos), 11025) if trozos else None
        return _TONOS[clave]
    except Exception:
        return None


def semitonos(raiz, tono):
    """Los sonidos afinados llevan fundamental, quinta y novena. Encajan en la música con su fundamental en la tónica, en la cuarta (los dos modos) o
    en la quinta (si es mayor): se elige el que menos los mueve (como mucho ±3 semitonos: siguen sonando a lo que son)."""
    if raiz is None or not tono:
        return 0
    destinos = [tono[0], tono[0] + 5] + ([tono[0] + 7] if tono[1] == 'mayor' else [])
    return min(((d - raiz + 6) % 12 - 6 for d in destinos), key=abs)


# ------------------------------------------------------------------------------------------------ la voz: dónde está y cuánto sitio deja
def _bandas(X, n, ven2, sr):
    f = np.fft.rfftfreq(n, 1 / sr)
    p = (X.real ** 2 + X.imag ** 2) * 2 / (n * ven2)
    return np.stack([p[..., (f >= a) & (f < b)].sum(axis=-1) for a, b in zip(BORDES, BORDES[1:])], axis=-1)


def medir_voz(x, sr=SR):
    """x (canales, k·2400) → (bandas en dB (bloques, 8), onda (tramos de 2 ms, [máx, mín]))."""
    m = int(round(BLOQUE_S * sr))
    k = x.shape[1] // m
    if not k:
        return np.zeros((0, len(BORDES) - 1), np.float32), np.zeros((0, 2), np.float16)
    ven = np.hanning(m).astype(np.float32)
    mono = x[:, :k * m].mean(axis=0).reshape(k, m)
    b = 10 * np.log10(_bandas(np.fft.rfft(mono * ven, axis=1), m, float((ven ** 2).sum()), sr) + 1e-12)
    w = int(round(ONDA_S * sr))
    q = (k * m) // w
    y = x[:, :q * w].reshape(x.shape[0], q, w)
    return b.astype(np.float32), np.stack((y.max(axis=(0, 2)), y.min(axis=(0, 2))), axis=1).astype(np.float16)


def esquivar(x, ini, cama):
    """El sonido `x`, que empieza en el segundo `ini`, sin tapar la voz: en cada banda de la voz se queda MARGEN_BANDA dB por debajo de ella."""
    b = getattr(cama, 'bandas', None)
    if b is None or not len(b) or cama.voz is None or x.shape[1] < 2048:
        return x
    n, h = 1024, 256
    largo = x.shape[1]
    y = np.pad(np.asarray(x, np.float32), ((0, 0), (n, n + h)))
    ven = np.sqrt(np.hanning(n + 1)[:n]).astype(np.float32)
    ix = np.arange(0, y.shape[1] - n, h)
    F = np.stack([np.fft.rfft(y[c][ix[:, None] + np.arange(n)] * ven, axis=1) for c in range(y.shape[0])])          # (canal, cuadro, bin)
    s = 10 * np.log10(_bandas(F, n, float((ven ** 2).sum()), SR).mean(axis=0) + 1e-12)                              # (cuadro, banda)
    t = ini + (ix - n + n / 2) / SR
    i = np.clip((t / BLOQUE_S).astype(int), 0, len(b) - 1)
    voz = np.maximum(np.maximum(b[np.maximum(i - 1, 0)], b[i]), b[np.minimum(i + 1, len(b) - 1)])
    habla = cama.l[np.minimum(i, len(cama.l) - 1)] > cama.voz - 14.0
    tope = np.where((t - ini) < 0.015, BAJA_ATAQUE, BAJA_MAX)[:, None]
    g = np.where(habla[:, None], np.clip(voz - MARGEN_BANDA - s, -tope, 0.0), 0.0)
    if g.min() > -0.3:
        return x
    g = np.stack([np.convolve(np.pad(c, 2, mode='edge'), np.ones(5) / 5, 'valid') for c in g.T], axis=1)
    f = np.fft.rfftfreq(n, 1 / SR)
    centros = np.log2([math.sqrt(a * c) for a, c in zip(BORDES, BORDES[1:])])
    ejes = np.concatenate(([math.log2(130)], centros, [math.log2(5200)]))
    curva = np.stack([np.interp(np.log2(np.maximum(f, 20)), ejes, np.concatenate(([0.0], fila, [0.0]))) for fila in g])
    F *= (10 ** (curva / 20)).astype(np.float32)[None]
    z = np.zeros_like(y)
    for c in range(y.shape[0]):
        tr = np.fft.irfft(F[c], n, axis=1) * ven
        for j, p in enumerate(ix):
            z[c, p:p + n] += tr[j]
    z = (z[:, n:n + largo] / 2.0).astype(np.float32)             # (ventanas raíz de Hann con salto n/4: suman 2)
    import sonido_oido as O
    return z * 10 ** (min(DEVUELVE, max(0.0, O.sonoridad_corta(x) - O.sonoridad_corta(z))) / 20)


def techo(x, ini, cama, limite=TECHO):
    """Baja `x` donde, sumado a la voz del video, pasaría del límite (unos 40 ms alrededor: más corto, la ganancia seguiría cada vibración de la voz y
    ensuciaría). Un video cuya voz ya llega sola al tope no tiene arreglo desde aquí: ahí se baja 8 dB como mucho, para que el sonido no desaparezca."""
    e = getattr(cama, 'onda', None)
    w = int(round(ONDA_S * SR))
    if e is None or not len(e) or x.shape[1] < w * 8:
        return x
    k = int(math.ceil(x.shape[1] / w))
    y = np.pad(x, ((0, 0), (0, k * w - x.shape[1]))).reshape(x.shape[0], k, w)
    i = np.clip(int(ini / ONDA_S) + np.arange(k), 0, len(e) - 1)
    v = e[i].astype(np.float32)
    v = np.stack((np.maximum(v[:, 0], np.roll(v[:, 0], -1)), np.minimum(v[:, 1], np.roll(v[:, 1], -1))), axis=1)       # (el tramo no cae justo)
    arriba, abajo = np.maximum(y.max(axis=(0, 2)), 1e-6), np.maximum(-y.min(axis=(0, 2)), 1e-6)
    g = np.minimum(np.maximum(limite - v[:, 0], 0.0) / arriba, np.maximum(limite + v[:, 1], 0.0) / abajo)
    quemada = float(np.percentile(np.abs(e).max(axis=1), 99.5)) > 0.90          # (no un golpe suelto al micrófono: la voz entera)
    g = np.maximum(g, MINIMO / np.maximum(arriba, abajo))                                # (tan bajo ya no sube el pico ni medio dB: no se toca)
    g = np.clip(g, 10 ** ((-8 if quemada else -20) / 20), 1.0)
    if g.min() >= 0.999:
        return x
    g = np.pad(g, 12, mode='edge')
    g = np.min(np.stack([g[j:j + k + 8] for j in range(17)]), axis=0)                    # ya está abajo cuando llega el pico…
    g = np.convolve(g, np.hanning(11)[1:-1] / np.hanning(11).sum(), 'valid')[:k]         # …y entra y sale en ~20 ms
    curva = np.interp(np.arange(x.shape[1]), (np.arange(k) + 0.5) * w, g).astype(np.float32)
    return x * curva


# ------------------------------------------------------------------------------------------------ el mismo objeto, con el material de cada estilo
EJES = (60, 220, 1000, 3500, 9000)
COLOR = {1: (0, 0, 0, 1.5, 2), 2: (0, 1, 0, -3, -7), 3: (-1, -1, 0, 2, 2), 4: (0, 1.5, 0, 0, -2), 5: (2.5, 1, 0, -2, -4), 6: (-3, -1, 0, 1, 0), 7: (1.5, 1, 1, 0, -5),
         8: (0, 1, 0, -3, -6), 9: (2, 1, 0, -3.5, -8)}               # dB en EJES (Hz): neón claro · fieltro y papel · vidrio · madera · piedra · lápiz · máquina · ámbar · sala oscura


def colorear(x, curva):
    """Ecualización suave (dB en EJES), sin mover el ataque."""
    n = x.shape[1]
    if n < 64 or not any(curva):
        return x
    import sonido_oido as O
    N = O.largo_rapido(n + 64)
    g = np.interp(np.log2(np.maximum(np.fft.rfftfreq(N, 1 / SR), 20.0)), np.log2(EJES), curva)
    return np.fft.irfft(np.fft.rfft(x, N, axis=1) * 10 ** (g / 20), N, axis=1)[:, :n].astype(np.float32)


def en_sala(x, sala, db=-17.0):
    """`x` con la habitación `sala` (respuesta estéreo, 26_SALAS) `db` por debajo de él."""
    if sala is None or not sala.size:
        return x
    import sonido_oido as O
    n = x.shape[1] + sala.shape[1]
    N = O.largo_rapido(n)
    w = np.fft.irfft(np.fft.rfft(x, N, axis=1) * np.fft.rfft(sala, N, axis=1), N, axis=1)[:, :n].astype(np.float32)
    w *= 10 ** (db / 20) * float(np.sqrt((x ** 2).sum()) / (np.sqrt((w ** 2).sum()) + 1e-9))
    w[:, :x.shape[1]] += x
    return w


def vestir(x, sync, estilo, detalle=None, detalle_sync=0.0, sala=None, capa=-10.0):
    """El sonido de un objeto (limpio, 23_FOLEY) con el material de un estilo: su color, su habitación y, debajo del golpe, un `detalle` de su propio juego.
    El golpe sigue en `sync`. Así una llave suena a llave en los nueve, pero en el 2 es de fieltro y en el 5 está en una sala de piedra."""
    y = colorear(x, COLOR.get(estilo) or (0, 0, 0, 0, 0))
    if detalle is not None and detalle.size:
        i = int((sync - detalle_sync) * SR)
        d = detalle[:, max(0, -i):]
        i = max(0, i)
        k = int(.05 * SR)
        a = int(sync * SR)
        ref = float(np.sqrt((y[:, a:a + 2 * k] ** 2).mean()) + 1e-9) if y.shape[1] > a + 64 else float(np.sqrt((y ** 2).mean()) + 1e-9)
        d = d * (10 ** (capa / 20) * ref / float(np.sqrt((d[:, :2 * k] ** 2).mean()) + 1e-9))
        if y.shape[1] < i + d.shape[1]:
            y = np.pad(y, ((0, 0), (0, i + d.shape[1] - y.shape[1])))
        y[:, i:i + d.shape[1]] += d
    y = en_sala(y, sala).astype(np.float32)
    m = np.abs(y).max(axis=0)
    fin = int(np.flatnonzero(m > m.max() * 0.002)[-1]) + 1 if m.any() else m.size          # la sala deja un rastro que ya no se oye (−54 dB): fuera
    n = min(fin, 960)
    y = y[:, :fin].copy()
    y[:, fin - n:] *= np.linspace(1, 0, n, dtype=np.float32)
    return y


def cruzar(x, sync, hacia, cuanto=.85, tramo=.16):
    """Le da dirección a una transición: 'derecha', 'izquierda' (lo que pasa de 300 Hz cruza; el cuerpo se queda en el centro), 'dentro' (de ancho a
    un punto… y se abre en el corte) o 'fuera' (al revés). El centro del cruce es el corte (`sync`)."""
    if hacia not in ('derecha', 'izquierda', 'dentro', 'fuera') or x.shape[0] != 2:
        return x
    alto = filtrar(x, graves=300.0)
    bajo = x - alto
    p = np.tanh((np.arange(x.shape[1]) / SR - sync) / tramo).astype(np.float32)
    if hacia in ('derecha', 'izquierda'):
        p = p * (cuanto if hacia == 'derecha' else -cuanto)
        m = alto.mean(axis=0)
        s = (alto[0] - alto[1]) * .25
        an = (p + 1) * (np.pi / 4)
        alto = np.vstack((m * np.cos(an) * 1.4142 + s, m * np.sin(an) * 1.4142 - s))
    else:
        g = 1.0 + (p if hacia == 'dentro' else -p) * .75
        m, s = alto.mean(axis=0), (alto[0] - alto[1]) * .5 * g
        alto = np.vstack((m + s, m - s))
    return (bajo + alto).astype(np.float32)


def repetir(x, dur, entra=.35, sale=.6):
    """Un ambiente (25_AMBIENTES, un bucle sin costura) durante `dur` segundos, con su entrada y su salida."""
    n = max(1, int(dur * SR))
    y = np.tile(x, (1, n // x.shape[1] + 1))[:, :n].copy()
    a, b = min(n // 2, int(entra * SR)), min(n // 2, int(sale * SR))
    if a:
        y[:, :a] *= np.sin(np.linspace(0, np.pi / 2, a, dtype=np.float32))
    if b:
        y[:, -b:] *= np.cos(np.linspace(0, np.pi / 2, b, dtype=np.float32))
    return y.astype(np.float32)
