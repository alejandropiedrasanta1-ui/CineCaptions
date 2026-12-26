# CineCaptions · By Cinema Productions
# 1_codigo/motions_sonidos.py — v6.15: un dibujo animado por sonido (pop, moneda, campana, flash…) para elegirlos mirando y no leyendo una lista.
"""
Se apuntan solos en la biblioteca de motions_opciones, que los importa al final (mismas reglas: 48 × 48 con el 0,0 en el centro, funciones puras `f(p, u, q)`, el último
instante igual que el primero). La clave es 'snd_' + el sonido de sfx_mis_reglas.SONIDOS. Los usa «Mis palabras» (sfx_mis_reglas_ui.py).
"""
import math

from motions_opciones import _aro, _arco, _b, _bc, _en, _estrella, _l, _m, _o, _palomita, _pol, _pulso, _raton, _t, _txt, bota, sale, suave



def _rayos(p, u, ini, q, x=0.0, y=0.0, r0=13.0, r1=21.0, n=8, dura=0.45, c=None):
    v = _t(u, ini, ini + dura)
    if 0 < v < 1:
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            d0, d1 = r0 + (r1 - r0) * sale(v), r0 + (r1 - r0) * sale(min(1.0, v * 1.7))
            _l(p, [(x + math.cos(a) * d0, y + math.sin(a) * d0), (x + math.cos(a) * d1, y + math.sin(a) * d1)], c or (q.a, q.b, q.d)[i % 3], 1 - v * v, 2.8)


@_m('snd_pop', 1.8, 0.45)
def _pop(p, u, q):
    """La bolita se hincha y estalla."""
    k = suave(_t(u, 0.05, 0.55)) * (u < 0.62)
    nueva = bota(_t(u, 1.05, 1.5)) * 0.55 * (u >= 0.62)
    _o(p, 0, 0, 14.5 * (0.55 + 0.45 * k if u < 0.62 else nueva), q.a)
    _rayos(p, u, 0.60, q)


@_m('snd_acento', 1.8, 0.5)
def _acento(p, u, q):
    """El signo de exclamación da un golpe."""
    g = _pulso(u, 0.30, 0.75)
    with _en(p, 0, 15, (1 + 0.16 * g, 1 + 0.30 * g), 7 * math.sin(u * 26) * _pulso(u, 0.55, 1.2)):
        _pol(p, [(-4.6, -29), (4.6, -29), (2.4, -10), (-2.4, -10)], q.a, 1, 4.0)
        _o(p, 0, -1.2, 4.0, q.a)
    _rayos(p, u, 0.45, q, 0, -4, 15, 22, 8)


@_m('snd_impacto', 2.0, 0.55)
def _impacto(p, u, q):
    """Cae el martillo y tiembla el suelo."""
    giro = 62 * (1 - suave(_t(u, 0.28, 0.48))) if u < 1.35 else 62 * suave(_t(u, 1.35, 1.95))
    s = 1.8 * math.sin(u * 60) * (1 - _t(u, 0.48, 0.85)) * (u > 0.48)
    _bc(p, -4, 19 + s, 34, 5, q.c, 0.55, 2.5)
    with _en(p, 18, 12 + s, 1, giro):
        _l(p, [(0, 0), (-24, 0)], q.c, 1, 4.6)
        _bc(p, -24, 0, 12, 21, q.a, 1, 3.4)
    v = _t(u, 0.48, 0.95)
    if 0 < v < 1:
        for x, y in ((-15, -5), (-8, -11), (5, -9)):
            _o(p, -6 + x * sale(v), 14 + y * sale(v) * 1.4 + 12 * v * v, 2.6 * (1 - v) + 0.6, q.b)


@_m('snd_whoosh', 1.6, 0.62)
def _whoosh(p, u, q):
    """Pasa de largo dejando la estela."""
    x = -23 + 84 * _t(u, 0.0, 1.45) ** 1.5
    for j, (y, w, c) in enumerate(((-11, 20, q.b), (0, 30, q.a), (11, 17, q.d))):
        xx = x - 3 * j
        _b(p, max(-23, xx - w), y - 2.6, min(23, xx) - max(-23, xx - w), 5.2, c, 1)


@_m('snd_swoosh', 1.4, 0.55)
def _swoosh(p, u, q):
    """Un trazo rápido, como un latigazo."""
    v, w = suave(_t(u, 0.10, 0.60)), suave(_t(u, 0.55, 1.15))
    if v > w:
        n = 14
        pts = [(-19 + 38 * t, 11 - 24 * math.sin(math.pi * 0.62 * t)) for t in (w + (v - w) * i / n for i in range(n + 1))]
        for i in range(n):
            _l(p, pts[i:i + 2], q.a, 1, 1.4 + 6.2 * i / n)
        _o(p, *pts[-1], 4.6, q.b)


@_m('snd_dinero', 2.0, 0.0)
def _dinero(p, u, q):
    """La moneda salta, gira y brilla."""
    s = _t(u, 0.15, 1.15)
    y = -11 * math.sin(math.pi * s)
    kx = math.cos(4 * math.pi * suave(s))
    _bc(p, 0, 20.5, 20 - 8 * math.sin(math.pi * s), 3.2, q.c, 0.28)
    with _en(p, 0, 3 + y, (kx if abs(kx) > 0.10 else 0.10, 1)):
        _o(p, 0, 0, 14.5, q.a)
        _aro(p, 0, 0, 10.8, q.o, 0.45, 1.8)
        _txt(p, '$', 0, 0, 11, q.o)
    _estrella(p, 14, -11, 7.5 * _pulso(u, 1.15, 1.75), q.b, 1, 60 * u)


@_m('snd_positivo', 2.0, 1.1)
def _positivo(p, u, q):
    """La palomita de «bien»."""
    k = bota(_t(u, 0.05, 0.50)) * (1 - suave(_t(u, 1.70, 1.95)))
    _rayos(p, u, 0.62, q, r0=17, r1=23)
    if k > 0.02:
        with _en(p, 0, 0, k):
            _o(p, 0, 0, 16, q.bien)
            _palomita(p, 0, 0.4, 1.5, q.p, 1, _t(u, 0.38, 0.72), 4.6)


@_m('snd_error', 1.8, 0.95)
def _error(p, u, q):
    """El aspa dice que no con la cabeza."""
    k = bota(_t(u, 0.05, 0.45)) * (1 - suave(_t(u, 1.50, 1.75)))
    if k > 0.02:
        with _en(p, 4.2 * math.sin(u * 30) * _pulso(u, 0.42, 1.0), 0, k):
            _o(p, 0, 0, 16, q.mal)
            for s in (-1, 1):
                _l(p, [(-5.6, -5.6 * s), (5.6, 5.6 * s)], q.p, 1, 4.6)


@_m('snd_ding', 2.2, 0.55)
def _ding(p, u, q):
    """La campanilla de mostrador: el botón baja y resuena."""
    b = _pulso(u, 0.20, 0.46)
    _bc(p, 0, 16, 34, 5, q.c, 0.8, 2.5)
    _b(p, -2, -13 + 3.4 * b, 4, 8, q.c, 1, 1.5)
    _bc(p, 0, -13 + 3.4 * b, 9, 4.6, q.b, 1)
    with _en(p, 0, 12, 1, 3.0 * math.sin(u * 34) * (1 - _t(u, 0.34, 1.1)) * (u > 0.34)):
        _pol(p, [(14 * math.cos(math.pi * i / 14), -19 * math.sin(math.pi * i / 14)) for i in range(15)], q.a, 1, 2.0)
    for j in range(2):
        v = _t(u, 0.36 + 0.24 * j, 1.20 + 0.24 * j)
        if 0 < v < 1:
            _arco(p, 0, 2, 17 + 8 * sale(v), 24, 44, q.d, 1 - v, 2.6)
            _arco(p, 0, 2, 17 + 8 * sale(v), 112, 44, q.d, 1 - v, 2.6)


@_m('snd_notif', 2.2, 1.0)
def _notif(p, u, q):
    """La campana se menea y le sale el número."""
    g = 16 * math.sin(u * 21) * _pulso(u, 0.10, 0.95)
    with _en(p, 0, -15, 1, g):
        _pol(p, [(-6, 3), (6, 3), (10, 11), (11, 23), (-11, 23), (-10, 11)], q.a, 1, 7.0)
        _bc(p, 0, 26, 31, 4.4, q.a, 1)
        _o(p, 0, 0.4, 3.2, q.a)
        _o(p, -g * 0.16, 31.5, 3.8, q.b)
    k = bota(_t(u, 0.45, 0.85)) * (1 - suave(_t(u, 1.90, 2.15)))
    if k > 0.02:
        with _en(p, 11, -11, k):
            _o(p, 0, 0, 8.4, q.mal)
            _txt(p, '1', 0, 0, 8.0, q.p)


@_m('snd_shine', 2.0, 0.75)
def _shine(p, u, q):
    """Tres destellos, uno detrás de otro."""
    for x, y, r, t, c in ((-3, 3, 19, 0.10, q.a), (13, -13, 10, 0.50, q.b), (-15, -14, 7.5, 0.80, q.d)):
        k = _pulso(u, t, t + 1.15)
        _estrella(p, x, y, r * (0.28 + 0.72 * k), c, 0.35 + 0.65 * k, 22 * suave(_t(u, t, t + 1.15)) * (u < t + 1.15))


@_m('snd_burbuja', 2.4, 0.9)
def _burbuja(p, u, q):
    """Burbujas que suben y revientan."""
    for i, (x, r, f, c) in enumerate(((-9, 7.2, 0.0, q.a), (8, 9.4, 0.36, q.b), (-1, 5.0, 0.68, q.d))):
        s = (u / 2.4 + f) % 1.0
        k = bota(_t(s, 0.0, 0.25)) * (s < 0.86)
        xx, y = x + 2.6 * math.sin(s * 9 + i), 20 - 38 * s
        if k > 0.02:
            _o(p, xx, y, r * k, c, 0.30)
            _aro(p, xx, y, r * k, c, 1, 2.2)
            _arco(p, xx, y, r * k * 0.58, 105, 60, c, 1, 1.9)
        v = _t(s, 0.86, 1.0)
        if 0 < v < 1:
            for j in range(6):
                a = math.pi * j / 3
                _o(p, xx + math.cos(a) * r * (0.9 + 0.5 * v), y + math.sin(a) * r * (0.9 + 0.5 * v), 1.7 * (1 - v), c)


@_m('snd_mouse', 1.8, 0.6)
def _mouse(p, u, q):
    """El ratón pulsa el botón."""
    b = _pulso(u, 0.40, 0.70)
    with _en(p, 0, 0, 1 - 0.10 * b):
        _bc(p, 0, 0, 38, 20, q.a, 1, 8)
        _bc(p, -4, 0, 17, 4.4, q.o, 0.9)
    v = _t(u, 0.50, 1.05)
    if 0 < v < 1:
        _aro(p, 9, 6, 4 + 12 * sale(v), q.b, 1 - v, 2.6)
    d = suave(_t(u, 0.0, 0.40)) * (1 - suave(_t(u, 1.05, 1.70)))
    _raton(p, 15 - 7 * d, 12 - 8 * d, q, 1.05 - 0.14 * b)


@_m('snd_flash', 2.0, 0.42)
def _flash(p, u, q):
    """La cámara dispara el flash."""
    b, f = _pulso(u, 0.20, 0.45), 1 - _t(u, 0.36, 0.95) if u >= 0.36 else 0.0
    _b(p, -10, -14 + 1.8 * b, 9, 6, q.b, 1, 2)
    _bc(p, 0, 4, 40, 26, q.a, 1, 6)
    _o(p, 0, 4, 9.2, q.o)
    _o(p, 0, 4, 6.4 - 3.2 * _pulso(u, 0.30, 0.62), q.b)
    _bc(p, 13, -3, 7, 4, q.o, 1, 1.6)
    if f > 0.01:
        _estrella(p, 13, -9, 8 + 14 * sale(1 - f), q.d, f, 20 * (1 - f))
        _o(p, 13, -6, 5.5, '#FFFFFF', f)


@_m('snd_glitch', 1.8, 0.62)
def _glitch(p, u, q):
    """El cuadro se parte en tiras que se corren."""
    k = int(u * 14)
    g = _pulso(u, 0.25, 1.05)
    for i in range(5):
        d = 11 * g * math.sin(k * 2.3 + i * 2.1)
        y = -16 + 6.6 * i
        _b(p, -15 + d * 1.5, y, 30, 5.6, q.b, 0.85 * min(1.0, g * 4), 1.2)
        _b(p, -15 - d * 0.9, y, 30, 5.6, q.d, 0.85 * min(1.0, g * 4), 1.2)
        _b(p, -15 + d * 0.4, y, 30, 5.6, q.a, 1, 1.2)


@_m('snd_pagina', 2.2, 0.62)
def _pagina(p, u, q):
    """La hoja del cuaderno pasa."""
    v = suave(_t(u, 0.20, 1.20))
    _bc(p, -10, 0, 19, 30, q.c, 0.85, 3)
    _bc(p, 10, 0, 19, 30, q.c, 0.85, 3)
    for y in (-8, -2, 4):
        _bc(p, 10, y, 11, 2.6, q.p, 0.75)
        _bc(p, -10, y, 11, 2.6, q.p, 0.75)
    if 0 < v < 1:
        a = math.pi * v
        x, alza = 19.5 * math.cos(a), 9 * math.sin(a)
        _pol(p, [(0, -15), (x, -15 - alza), (x, 15 - alza), (0, 15)], q.a if v < 0.5 else q.b, 1, 2.0)
    for j in range(2):
        w = _t(u, 1.05 + 0.10 * j, 1.60 + 0.10 * j)
        if 0 < w < 1:
            _l(p, [(-12 - 5 * j - 6 * w, 19 + 1.5 * j), (-4 - 5 * j - 6 * w, 19 + 1.5 * j)], q.a, 1 - w, 2.2)
