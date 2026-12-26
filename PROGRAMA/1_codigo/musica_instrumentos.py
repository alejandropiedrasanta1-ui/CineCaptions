# -*- coding: utf-8 -*-
# 1_codigo/musica_instrumentos.py — Los instrumentos de la música propia (musica_propia): cada nota se calcula con numpy. No hay grabaciones de nadie ni
# sonidos hechos por una IA, así que no hay derechos que pagar ni autor que citar. Todo a 48 kHz, float32, forma (2, n) o (1, n). Notas en número MIDI (69 = la 440).
import hashlib
import math

import numpy as np

SR = 48000
TAU = 2 * np.pi


def azar(*s):
    """Un azar que siempre sale igual para las mismas señas (rehacer un video da la misma música)."""
    return np.random.default_rng(int.from_bytes(hashlib.sha1('|'.join(map(str, s)).encode()).digest()[:6], 'big'))


def tt(d):
    return np.arange(int(round(d * SR)), dtype=np.float32) / SR


def hz(m):
    return 440.0 * 2.0 ** ((float(m) - 69.0) / 12.0)


def pan(m, p=0.0):
    a = (min(1.0, max(-1.0, p)) + 1.0) * math.pi / 4
    return np.stack((m * (math.cos(a) * 1.4142), m * (math.sin(a) * 1.4142))).astype(np.float32)


def mono(y):
    """Un solo canal, (1, n): quien lo coloca lo reparte entre los dos lados (y ocupa la mitad)."""
    return np.asarray(y, np.float32)[None]


def ruido(n, *s):
    return azar(*s).standard_normal(n, dtype=np.float32)


def largo_fft(n):
    import sonido_oido as O
    return O.largo_rapido(n)


def filtro(x, lo=None, hi=None, orden=2, campanas=()):
    """Paso banda de faldas suaves (y campanas (Hz, anchura, dB)), por FFT con relleno."""
    n = x.shape[-1]
    N = largo_fft(n + 2048)
    f = np.fft.rfftfreq(N, 1 / SR)
    h = np.ones(f.size)
    if hi:
        h = h / np.sqrt(1 + (f / hi) ** (2 * orden))
    if lo:
        h = h / np.sqrt(1 + (lo / np.maximum(f, 1)) ** (2 * orden))
    for f0, q, g in campanas:
        h = h * 10 ** (g * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / f0) * q * 1.7) ** 2) / 20)
    return np.fft.irfft(np.fft.rfft(np.asarray(x, np.float32), N) * h.astype(np.float32), N)[..., :n].astype(np.float32)


# ------------------------------------------------------------------------------------------------ osciladores de tabla (sierra, cuadrada, arco…)
_CORTES = np.geomspace(90, 14000, 22)
_LOG_CORTES = np.log(_CORTES)
_TABLAS = {}
_M = 4096


def _tablas(f0, forma):
    """Una onda por cada posición del filtro (con una pizca de resonancia), sin armónicos por encima de 17 kHz."""
    k = (round(12 * math.log2(f0 / 440.0) * 2), forma)
    if k not in _TABLAS:
        n = np.arange(1, max(2, int(min(_M / 2 - 2, 17000 / f0))) + 1)
        a = {'sierra': 1 / n, 'cuadrada': np.where(n % 2, 1 / n, 0), 'pulso': np.sin(np.pi * n * 0.28) / n, 'dulce': 1 / n ** 1.9,
             'arco': 1 / n ** 1.05 * (1 + 0.5 * np.cos(n * 0.9))}[forma]
        A = np.zeros((_CORTES.size, _M // 2 + 1), complex)
        for j, fc in enumerate(_CORTES):
            h = 1 / np.sqrt(1 + (n * f0 / fc) ** 6)
            A[j, 1:n.size + 1] = -1j * a * h * (1 + 0.55 * np.exp(-0.5 * (np.log2(n * f0 / fc) / 0.28) ** 2))
        w = np.fft.irfft(A, _M, axis=1) * _M / 2
        _TABLAS[k] = np.concatenate((w, w[:, :1]), 1).astype(np.float32)
    return _TABLAS[k]


def _corte(fc, n):
    """La curva del filtro en posición de tabla: (fila de abajo, cuánto de la de arriba)."""
    if np.ndim(fc) == 0:
        j = float(np.interp(math.log(min(_CORTES[-1], max(_CORTES[0], fc))), _LOG_CORTES, np.arange(_CORTES.size)))
        j0 = min(int(j), _CORTES.size - 2)
        return j0, np.float32(j - j0)
    j = np.interp(np.log(np.clip(fc, _CORTES[0], _CORTES[-1])), _LOG_CORTES, np.arange(_CORTES.size))
    j0 = np.minimum(j.astype(np.int32), _CORTES.size - 2)
    return j0, (j - j0).astype(np.float32)


def osc(f0, d, corte, forma='sierra', vib=0.0, fase=0.0, s=0):
    """Un oscilador. `corte` = lo que da _corte (se comparte entre las voces de un acorde)."""
    n = int(round(d * SR))
    T = _tablas(f0, forma)
    if vib:
        t = np.arange(n) / SR
        ph = np.cumsum(f0 * (1 + vib * np.sin(TAU * (5.1 + 0.2 * (s % 3)) * t + s) * np.minimum(1, t / 0.5))) / SR + fase
    else:
        ph = np.arange(n) * (f0 / SR) + fase
    x = (ph % 1.0) * _M
    i = x.astype(np.int32)
    u = (x - i).astype(np.float32)
    j0, v = corte
    a = T[j0, i] * (1 - u) + T[j0, i + 1] * u
    return a * (1 - v) + (T[j0 + 1, i] * (1 - u) + T[j0 + 1, i + 1] * u) * v


def _capa(m, d, corte, forma, voces, des, ancho, vib, s):
    """Varias voces algo desafinadas y repartidas de un lado a otro: colchón o sección de cuerda."""
    y = np.zeros((2, int(round(d * SR))), np.float32)
    r = azar('capa', m, s, voces)
    for k in range(voces):
        q = (k - (voces - 1) / 2) / max(1.0, (voces - 1) / 2)
        y += pan(osc(hz(m) * (1 + des * q + r.normal(0, des * 0.15)), d, corte, forma, vib, r.random(), s * 7 + k), q * ancho)
    return y / math.sqrt(voces)


def _forma(d, a, r):
    t = tt(d)
    return np.minimum(1, t / max(a, 1e-3)) * np.minimum(1, np.maximum(0, d - t) / max(r, 1e-3)) ** 1.3


# ------------------------------------------------------------------------------------------------ lo que sostiene
def colchon(ns, d, fc=(500, 1400), a=0.5, r=0.7, forma='sierra', s=0, voces=5):
    c = _corte(np.interp(tt(d), (0, d * 0.6, d), (fc[0], fc[1], fc[0])), 0)
    y = sum(_capa(m, d, c, forma, voces, 0.0034, 0.85, 0.0, s + i) for i, m in enumerate(ns))
    return (y / math.sqrt(len(ns)) * _forma(d, a, r)).astype(np.float32)


def cuerdas(ns, d, fc=(700, 1500), a=0.35, r=0.6, s=0, vib=0.0035, voces=6):
    """Sección de arco: sierra redondeada con vibrato, la caja de madera y el aire del arco."""
    c = _corte(np.interp(tt(d), (0, d * 0.65, d), (fc[0], fc[1], fc[0] * 0.9)), 0)
    y = sum(_capa(m, d, c, 'arco', voces, 0.0042, 0.75, vib, s + 11 * i) for i, m in enumerate(ns)) / math.sqrt(len(ns))
    e = _forma(d, a, r).astype(np.float32)
    y = filtro(y * e, campanas=((290, 1.3, 2.5), (2600, 1.0, -4)))
    return y + filtro(np.stack((ruido(y.shape[1], 'ax', s), ruido(y.shape[1], 'ay', s))), 1800, 6000) * 0.012 * e


def laton(ns, d, fc=1100, a=0.18, r=0.8, s=0):
    """Metal cálido que se hincha: el filtro se abre con el aire."""
    t = tt(d)
    c = _corte(180 + fc * np.minimum(1, t / a) * np.exp(-t / (d * 0.9)), 0)
    return (sum(_capa(m, d, c, 'sierra', 3, 0.0022, 0.45, 0.002, s + i) for i, m in enumerate(ns)) / math.sqrt(len(ns)) * _forma(d, a, r)).astype(np.float32)


def fondo(ms, d, respira=3.7, s=0):
    """Quinta grave que respira."""
    t = tt(d)
    y = sum(np.sin(TAU * hz(m) * t + i) + 0.30 * np.sin(TAU * 2 * hz(m) * t + i) + 0.10 * np.sin(TAU * 3 * hz(m) * t) for i, m in enumerate(ms))
    return mono(y * (0.75 + 0.25 * np.sin(TAU * t / respira + s)) * _forma(d, 0.25, 0.4) * 0.5)


# ------------------------------------------------------------------------------------------------ graves
def bajo(m, d, fc=420, s=0, cae=None, aire=0.35):
    t, f = tt(d), hz(m)
    c = _corte(120 + fc * np.exp(-t / 0.16) + fc * 0.25, 0)
    y = 0.85 * np.sin(TAU * f * t) + aire * osc(f, d, c, 'sierra', s=s) + 0.22 * osc(f * 2, d, c, 'sierra', s=s + 3)
    y = np.tanh(y * 1.1) * np.minimum(1, t / 0.006) * np.minimum(1, (d - t) / 0.05)
    return mono(y * np.exp(-t / cae) if cae else y)


def contrabajo(m, d=0.6, s=0, cae=0.32):
    """Cuerda gruesa pellizcada, seca."""
    t, f, y = tt(d), hz(m), 0.0
    for k in range(1, 15):
        y = y + math.sin(math.pi * k * 0.22) / k ** 1.15 * np.sin(TAU * f * k * math.sqrt(1 + 0.00012 * k * k) * t + k) * np.exp(-t / (cae / (1 + 0.32 * (k - 1))))
    y = y + 0.30 * filtro(ruido(t.size, 'cb', s, m), 200, 1700) * np.exp(-t / 0.012)
    return mono(np.tanh(y * 0.9) * np.minimum(1, t / 0.003) * np.minimum(1, (d - t) / 0.06))


# ------------------------------------------------------------------------------------------------ lo que se toca
def punteo(m, d=0.34, fc=2600, cierra=0.10, s=0, cae=0.13):
    t, f = tt(d), hz(m)
    c = _corte(180 + fc * np.exp(-t / cierra), 0)
    r = azar('pt', s)
    y = (osc(f, d, c, fase=r.random()) + 0.6 * osc(f * 1.004, d, c, fase=r.random())) * np.minimum(1, t / 0.002) * np.exp(-t / cae) * np.minimum(1, (d - t) / 0.02)
    return mono(y * 0.7)


def solo(ms, ts, d, fc=1900, s=0):
    """Una línea de sintetizador que canta: una nota lleva a la otra (`ts` = segundo de cada nota dentro de `d`)."""
    t = tt(d)
    n = np.zeros(t.size)
    for m, a in zip(ms, ts):
        n[int(a * SR):] = m
    k = int(0.05 * SR)
    n = np.convolve(np.pad(n, (k, 0), mode='edge'), np.ones(k) / k, 'valid')[:t.size]
    f = 440.0 * 2.0 ** ((n - 69) / 12) * (1 + 0.0045 * np.sin(TAU * 5.2 * t) * np.clip(t / 0.6, 0, 1))
    j0, v = _corte(fc, 0)
    T = _tablas(hz(float(np.median(ms))), 'sierra')
    y = np.zeros((2, t.size), np.float32)
    for q, g in ((-1, 0.7), (0, 1.0), (1, 0.7)):
        x = ((np.cumsum(f * (1 + 0.0028 * q)) / SR) % 1.0) * _M
        i = x.astype(np.int32)
        y += pan((T[j0, i] * (1 - (x - i)) + T[j0, i + 1] * (x - i)) * g, q * 0.4)
    e = np.ones(t.size)
    for a in ts:
        i = int(a * SR)
        w = min(int(0.09 * SR), t.size - i)
        e[i:i + w] *= np.linspace(0.45, 1, w)
    return (y * 0.5 * e * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.35)).astype(np.float32)


def fieltro(m, d=3.2, s=0):
    """Piano con fieltro entre el martillo y la cuerda: dos cuerdas por nota, armónicos que se apagan antes y el roce del macillo."""
    t, f = tt(d), hz(m)
    r = azar('fi', m, s)
    y = 0.0
    for q in range(1, 9):
        fn = f * q * math.sqrt(1 + 0.00035 * q * q)
        if fn > 9000:
            break
        cae = np.exp(-t * (0.55 + 0.38 * q + f / 900))
        y = y + q ** -1.75 * cae * (np.sin(TAU * fn * t + r.random() * 6) + 0.55 * np.sin(TAU * fn * 1.0007 * t + r.random() * 6))
    y = y * np.minimum(1, t / 0.007) * np.minimum(1, (d - t) / 0.3) * 0.65 + filtro(ruido(t.size, 'mz', m, s), None, 700) * np.exp(-t / 0.012) * 0.06
    return mono(filtro(y, None, 2800, 1))


def cuerda(m, d=2.4, s=0, brillo=0.5):
    """Cuerda de nailon pulsada."""
    t, f = tt(d), hz(m)
    r = azar('cu', m, s)
    y = 0.0
    for k in range(1, 15):
        if f * k > 9000:
            break
        y = y + math.sin(math.pi * k * 0.23) / k ** (1.45 - 0.35 * brillo) * np.sin(TAU * f * k * math.sqrt(1 + 0.00006 * k * k) * t + r.random()) \
            * np.exp(-t * (0.9 + f / 420) * (1 + 0.55 * (k - 1)))
    y = filtro(y + 0.16 * filtro(ruido(t.size, 'un', m, s), 500, 3200) * np.exp(-t / 0.006), campanas=((210, 1.2, 2.5),))
    return mono(y * np.minimum(1, t / 0.0015) * np.minimum(1, (d - t) / 0.2) * 0.9)


def arpa(m, d=1.8, s=0):
    t, f = tt(d), hz(m)
    y = sum(math.sin(math.pi * k * 0.38) / k ** 1.35 * np.sin(TAU * f * k * t + 0.3 * k) * np.exp(-t / ((0.35 + 60 / f) / (1 + 0.42 * (k - 1)))) for k in range(1, 11))
    return mono(y * np.minimum(1, t / 0.0014) * np.minimum(1, (d - t) / 0.25))


def pizzicato(m, s=0):
    """Sección de cuerda pellizcada: cuatro atriles, cada uno un pelo a destiempo."""
    n = int(0.7 * SR)
    y, f0 = np.zeros((2, n), np.float32), hz(m)
    for a in range(4):
        r = azar('pz', m, s, a)
        i = int(r.uniform(0, 0.014) * SR)
        t = np.arange(n - i, dtype=np.float32) / SR
        f, q = f0 * (1 + r.normal(0, 0.0016)), 0.0
        for k in range(1, 13):
            q = q + math.sin(math.pi * k * 0.17) / k ** 1.25 * np.sin(TAU * f * k * t + r.uniform(0, 0.5)) * np.exp(-t / ((0.16 + 20 / f) / (1 + 0.5 * (k - 1))))
        q = q + 0.22 * filtro(ruido(t.size, 'pzr', m, s, a), 400, 2600) * np.exp(-t / 0.007)
        y[:, i:] += pan(q * np.minimum(1, t / 0.0012) * np.minimum(1, (t[-1] - t) / 0.05), (a - 1.5) * 0.16)
    return filtro(y, campanas=((480, 1.0, 3),)) * 0.42


def arcos_cortos(ns, d=0.2, fc=1800, s=0):
    """Cuerdas a golpe de arco, cortas (el pulso de los tráilers)."""
    t = tt(d)
    c = _corte(300 + fc * np.exp(-t / 0.08), 0)
    y = sum(_capa(m, d, c, 'arco', 4, 0.0045, 0.6, 0.0, s + 5 * i) for i, m in enumerate(ns)) / math.sqrt(len(ns))
    y = y + pan(filtro(ruido(t.size, 'ac', s), 1200, 5200) * np.exp(-t / 0.018) * 0.16)
    return (y * np.minimum(1, t / 0.008) * np.exp(-t / (d * 0.55)) * np.minimum(1, (d - t) / 0.03)).astype(np.float32)


def lamina(m, d=0.5, cae=0.13, dureza=0.35, s=0):
    """Lámina de madera (marimba)."""
    t, f = tt(d), hz(m)
    y = np.sin(TAU * f * t) * np.exp(-t / cae) + 0.33 * np.sin(TAU * 3.93 * f * t) * np.exp(-t / (cae * 0.28)) + 0.12 * np.sin(TAU * 9.2 * f * t) * np.exp(-t / (cae * 0.1))
    y = y + dureza * filtro(ruido(t.size, 'la', s, m), 300, 3200) * np.exp(-t / 0.004)
    return mono(y * np.minimum(1, t / 0.0008) * np.minimum(1, (d - t) / 0.03))


def celesta(m, d=1.6, cae=0.7, s=0):
    t, f = tt(d), hz(m)
    y = np.sin(TAU * f * t) * np.exp(-t / cae) + 0.30 * np.sin(TAU * 2.0 * f * t) * np.exp(-t / (cae * 0.6)) \
        + 0.16 * np.sin(TAU * 4.07 * f * t) * np.exp(-t / (cae * 0.22)) + 0.05 * np.sin(TAU * 7.1 * f * t) * np.exp(-t / (cae * 0.08))
    return mono(y * np.minimum(1, t / 0.0015) * np.minimum(1, (d - t) / 0.2))


LOZA = ((1, 1, 0.30), (2.76, 0.55, 0.16), (5.40, 0.34, 0.09), (8.93, 0.16, 0.05))           # (razón, nivel, caída en s) de cada modo
METAL = ((1, 1, 0.9), (2.01, 0.5, 0.7), (3.1, 0.42, 0.5), (4.7, 0.26, 0.35), (6.9, 0.14, 0.2))
MADERA = ((1, 1, 0.07), (2.4, 0.5, 0.04), (4.1, 0.25, 0.025))
RATON = ((1, 1, 0.012), (1.7, 0.6, 0.008), (3.1, 0.4, 0.004))


def cuerpo(f, modos, d=1.0, golpe=0.35, s=0):
    """Un cuerpo que suena al tocarlo: loza, metal, madera o el clic de un ratón."""
    t = tt(d)
    r = azar('mo', f, s)
    y = sum(a * np.sin(TAU * f * q * t + r.uniform(0, 0.6)) * np.exp(-t / c) for q, a, c in modos if f * q < 16000)
    y = y + filtro(ruido(t.size, 'go', s), 900, 7000) * np.exp(-t / 0.004) * golpe
    return mono(y * np.minimum(1, t / 0.0006) * np.minimum(1, (d - t) / 0.02) * 0.6)


# ------------------------------------------------------------------------------------------------ percusión
def bombo(f=(120, 46), cae=0.17, clic=0.25, s=0, d=0.55):
    t = tt(d)
    y = np.sin(TAU * np.cumsum(f[1] + (f[0] - f[1]) * np.exp(-t / 0.022), dtype=np.float64) / SR) * np.exp(-t / cae)
    y = y + clic * filtro(ruido(t.size, 'bo', s), 1200, 6500) * np.exp(-t / 0.0035)
    return mono(np.tanh(y * 1.4) * np.minimum(1, (d - t) / 0.05))


def tambor(s=0, g=1.0):
    """Tambor grande de cine: el parche, el aro y la sala que se le pega."""
    t = tt(1.5)
    y = np.sin(TAU * np.cumsum(44 + 62 * np.exp(-t / 0.03), dtype=np.float64) / SR) * np.exp(-t / 0.36)
    y = y + 0.45 * np.sin(TAU * np.cumsum(92 + 50 * np.exp(-t / 0.02), dtype=np.float64) / SR) * np.exp(-t / 0.13)
    y = y + 0.9 * filtro(ruido(t.size, 'ta', s), 90, 1500) * np.exp(-t / 0.05) + 0.25 * filtro(ruido(t.size, 'tb', s), 1500, 6000) * np.exp(-t / 0.012)
    return mono(np.tanh(y * 1.3 * g) * np.minimum(1, t / 0.0015) * np.minimum(1, (1.5 - t) / 0.3))


def caja(s=0, cola=0.14):
    t = tt(0.5)
    y = 0.5 * np.sin(TAU * np.cumsum(185 + 70 * np.exp(-t / 0.01), dtype=np.float64) / SR) * np.exp(-t / 0.05)
    n = filtro(np.stack((ruido(t.size, 'ca', s), ruido(t.size, 'cb', s))), 900, 7800) * (np.exp(-t / 0.05) + 0.55 * (t < cola) * np.exp(-t / 0.4))
    return ((np.stack((y, y)) + 0.55 * n) * np.minimum(1, (0.5 - t) / 0.05)).astype(np.float32)


def palma(s=0):
    t = tt(0.32)
    n = filtro(np.stack((ruido(t.size, 'pa', s), ruido(t.size, 'pb', s))), 800, 6200)
    e = sum(np.exp(-np.maximum(0, t - q) / 0.009) * (t >= q) for q in (0, 0.011, 0.023)) * 0.5 + np.exp(-np.maximum(0, t - 0.03) / 0.07) * (t >= 0.03)
    return (n * e * 0.6 * np.minimum(1, (0.32 - t) / 0.05)).astype(np.float32)


def hierro(s=0, cae=0.03, f=7500):
    t = tt(0.16)
    return mono(filtro(ruido(t.size, 'hi', s), f, None, 3) * np.exp(-t / cae))


def chasca(s=0):
    t = tt(0.2)
    n = filtro(ruido(t.size, 'sn', s), 1200, 5200)
    return mono(n * (np.exp(-t / 0.012) + 0.7 * np.exp(-np.maximum(0, t - 0.011) / 0.02) * (t > 0.011)) + 0.35 * np.sin(TAU * 1750 * t) * np.exp(-t / 0.008))


def aro(s=0):
    t = tt(0.12)
    return mono(np.sin(TAU * 840 * t) * np.exp(-t / 0.012) + 0.7 * np.sin(TAU * 1690 * t) * np.exp(-t / 0.008)
               + 0.3 * filtro(ruido(t.size, 'ar', s), 2500, 9000) * np.exp(-t / 0.004))


def cepillo(s=0, d=0.12):
    """Roce de papel."""
    t = tt(d)
    return mono(filtro(ruido(t.size, 'ce', s), 3200, 9500) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5)


def platillo(s=0, d=2.2):
    t = tt(d)
    return (filtro(np.stack((ruido(t.size, 'cr', s), ruido(t.size, 'cs', s))), 2500, 11000) * np.exp(-t / 0.45) * np.minimum(1, (d - t) / 0.3)).astype(np.float32)


def sube(d, s=0, f=(300, 7000)):
    """Aire que crece hasta el golpe."""
    t = tt(d)
    u, y = t / d, 0.0
    for j, c in enumerate(np.geomspace(f[0], f[1], 9)):
        y = y + filtro(np.stack((ruido(t.size, 'su', s, j), ruido(t.size, 'sv', s, j))), c * 0.75, c * 1.35) * np.exp(-0.5 * ((u * 8 - j) / 1.3) ** 2)
    return (y * u ** 2.2 * np.minimum(1, (d - t) / 0.012) * 0.5).astype(np.float32)


# ------------------------------------------------------------------------------------------------ la sala
def sala(seg, brillo=5200, pre=0.015, s=0):
    """La respuesta de una sala inventada: ruido que se apaga antes en los agudos y unos primeros rebotes. Energía 1 en cada lado."""
    n = int((seg * 1.15 + pre) * SR)
    t = np.arange(n) / SR
    y, k = np.zeros((2, n)), int(pre * SR)
    for lo, hi, m in ((90, 350, 1.0), (350, 1400, 0.95), (1400, 4200, 0.68), (4200, 11000, 0.36)):
        y += filtro(np.stack((ruido(n, 'ir', s, lo), ruido(n, 'iq', s, lo))), lo, max(lo * 1.1, min(hi, brillo * 1.6))) * np.exp(-6.9 * t / (seg * m))
    y[:, k:] = y[:, :n - k].copy()
    y[:, :k] = 0
    r, techo = azar('ec', s), float(np.abs(y).max())
    for e in range(9):
        y[e % 2, k + int(r.uniform(0.002, min(0.05, seg * 0.2)) * SR)] += r.uniform(-1, 1) * techo * 0.9
    y *= np.minimum(1, np.maximum(0, np.arange(n) - k) / (0.004 * SR) + 0.15)
    return (y / np.sqrt((y ** 2).sum(1, keepdims=True))).astype(np.float32)
