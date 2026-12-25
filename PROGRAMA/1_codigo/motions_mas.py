# CineCaptions · By Cinema Productions
# 1_codigo/motions_mas.py — v6.15: más dibujos animados en el sitio de los textos: el Registro, el asistente de Resolve, Ayuda, las descargas y Tutoriales.
"""
Se apuntan solos en la biblioteca de motions_opciones (mismas reglas: 48 × 48 con el 0,0 en el centro, funciones puras `f(p, u, q)`, el último instante igual que el primero).
motions_opciones los importa al final: nadie tiene que importar este módulo. (Pedido del usuario, 2026-12-25: «mejora todas las secciones y pestañas, menos texto y más motions».)
"""
import math

import motions_opciones as mo
from motions_opciones import _b, _bc, _en, _l, _m, _o, _palomita, _pluma, _pol, _pulso, _t, bota, sale, suave
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainterPath


def _estrellas(p, u, ini, q, r0=15.0, r1=23.0, n=7, dura=0.55, giro=0.0):
    s = _t(u, ini, ini + dura)
    if 0 < s < 1:
        for i in range(n):
            a = 2 * math.pi * i / n + giro
            d = r0 + (r1 - r0) * sale(s)
            _o(p, math.cos(a) * d, math.sin(a) * d, 2.3 * (1 - s) + 0.4, (q.a, q.b, q.d)[i % 3], 1 - s * 0.5)


# ------------------------------------------------------------------------------------------------------------------------------ hablar con alguien
@_m('chat', 3.0, 1.9)
def _chat(p, u, q):
    """Escribe tres puntos, sale el mensaje y te contestan."""
    fin = 1 - suave(_t(u, 2.65, 3.0))
    s = bota(_t(u, 0.05, 0.5)) * fin
    if s > 0.02:
        with _en(p, 0, 3, s):
            _b(p, -21, -20, 42, 31, q.a, 1, 9)
            _pol(p, [(-13, 9), (-3, 9), (-14, 18)], q.a, 1, 1.6)
            v = suave(_t(u, 1.25, 1.5))
            for i in range(3):
                y = -4.5 - 3.4 * abs(math.sin(math.pi * max(0.0, min(1.0, (u - 0.5 - 0.13 * i) / 0.75)) * 2)) * (1 - v)
                _o(p, -9.5 + 9.5 * i, y, 2.9, q.o, 1 - v)
            if v > 0.02:
                _b(p, -13, -12.5, 26 * v, 4.4, q.o, v)
                _b(p, -13, -4.0, 17 * suave(_t(u, 1.4, 1.75)), 4.4, q.o, v * 0.8)


# ------------------------------------------------------------------------------------------------------------------------------ lo que se baja
@_m('descargar', 2.0, 0.0)
def _descargar(p, u, q):
    """La flecha cae en la bandeja, que cede con el golpe, y vuelve a bajar otra."""
    golpe = _pulso(u, 0.52, 0.86)
    y0 = 3.2 * golpe
    c = QPainterPath(QPointF(-18, 8 + y0))
    c.lineTo(-18, 14 + y0)
    c.quadTo(-18, 19 + y0, -13, 19 + y0)
    c.lineTo(13, 19 + y0)
    c.quadTo(18, 19 + y0, 18, 14 + y0)
    c.lineTo(18, 8 + y0)
    _pluma(p, q.c, 0.95, 4.2)
    p.drawPath(c)
    cae = _t(u, 0.10, 0.55)
    y = 0.0 if u < 0.10 else 9.0 * cae * cae if u < 0.62 else -22.0 + 22.0 * sale(_t(u, 0.95, 1.45))
    a = 1.0 if u < 0.62 else 1 - _t(u, 0.62, 0.80) if u < 0.80 else _t(u, 0.95, 1.2)
    y = 9.0 if 0.62 <= u < 0.80 else y
    _l(p, [(0, -18 + y), (0, 4 + y)], q.a, a, 4.6)
    _l(p, [(-7.5, -3 + y), (0, 5 + y), (7.5, -3 + y)], q.a, a, 4.6)


# ------------------------------------------------------------------------------------------------------------------------------ lo que falla
def _rueda(p, r, dientes, c, a=1.0):
    for i in range(dientes):
        with _en(p, 0, 0, 1, 360.0 * i / dientes):
            _b(p, -3.6, -r - 4.4, 7.2, 9, c, a, 2.2)
    _o(p, 0, 0, r, c, a)


@_m('averia', 3.0, 1.75)
def _averia(p, u, q):
    """La rueda tropieza, echa chispas y se le pone una tirita."""
    gira = 45.0 * suave(_t(u, 0.0, 0.55)) - 9.0 * _pulso(u, 0.55, 0.75) + 7.0 * _pulso(u, 0.72, 0.92) + 315.0 * suave(_t(u, 2.25, 3.0))
    with _en(p, 0, 0, 1, gira):
        _rueda(p, 14.5, 8, q.c)
        _o(p, 0, 0, 5.6, q.p if not q.uno else q.o)
    s = _t(u, 0.55, 1.0)
    if 0 < s < 1:
        for i, ang in enumerate((-62, -38, -14)):
            r = math.radians(ang)
            _l(p, [(math.cos(r) * (19 + 2 * s), math.sin(r) * (19 + 2 * s)), (math.cos(r) * (21 + 4 * s), math.sin(r) * (21 + 4 * s))], q.mal, 1 - s, 2.8)
    k = bota(_t(u, 1.05, 1.5)) * (1 - suave(_t(u, 2.1, 2.3)))
    if k > 0.02:
        with _en(p, 3, -3, k, -38):
            _b(p, -15, -6.2, 30, 12.4, q.p, 0 if q.uno else 1, 6.2)
            _b(p, -14, -5.2, 28, 10.4, q.a, 1, 5.2)
            _b(p, -5, -5.2, 10, 10.4, q.b, 1, 1.5)
            for x, y in ((-2, -1.8), (2, -1.8), (-2, 1.8), (2, 1.8)):
                _o(p, x, y, 0.9, q.o)


@_m('sin_red', 3.0, 1.7)
def _sin_red(p, u, q):
    """Las ondas se encienden una a una, se cae la línea y queda tachada."""
    corta = suave(_t(u, 1.15, 1.4)) * (1 - suave(_t(u, 2.6, 3.0)))
    for i, r in enumerate((9.0, 17.0, 25.0)):
        v = suave(_t(u, 0.12 + 0.2 * i, 0.34 + 0.2 * i))
        a = 0.25 + 0.75 * v * (1 - 0.82 * corta) if u < 2.6 else 0.25
        _pluma(p, q.a if corta < 0.5 else q.c, a, 4.2)
        p.drawArc(QRectF(-r, 14 - r, 2 * r, 2 * r), 45 * 16, 90 * 16)
    _o(p, 0, 13, 3.4, q.a if corta < 0.5 else q.c, 1 - 0.5 * corta)
    if corta > 0.02:
        x = -15 + 30 * sale(_t(u, 1.15, 1.5))
        _l(p, [(-15, -17), (x, -17 + (x + 15) * 1.12)], q.p, 0 if q.uno else corta, 8.4)
        _l(p, [(-15, -17), (x, -17 + (x + 15) * 1.12)], q.mal, corta, 4.2)


@_m('disco_lleno', 3.0, 1.6)
def _disco_lleno(p, u, q):
    """El disco se llena hasta arriba, tiembla y se vacía."""
    ll = suave(_t(u, 0.15, 1.05)) * (1 - suave(_t(u, 2.3, 2.85)))
    x = 1.6 * math.sin(u * 46) * _pulso(u, 1.05, 1.6)
    with _en(p, x, 0):
        _b(p, -20, -15, 40, 30, q.c, 1, 7)
        _b(p, -16.4, -11.4, 32.8, 14, q.n, 1 if not q.uno else 0, 3.6)
        _b(p, -14.6, -9.6, 29.2 * max(0.06, ll), 10.4, q.mal if ll > 0.9 else q.a, 1, 2.4)
        _o(p, 12, 9, 2.4, q.mal if ll > 0.9 else q.a)
        _b(p, -14.6, 7.2, 14, 3.6, q.n, 0.55 if not q.uno else 0)


@_m('archivo_mal', 2.8, 1.5)
def _archivo_mal(p, u, q):
    """La hoja niega con la cabeza y le sale la exclamación."""
    g = 11.0 * math.sin(math.pi * 4 * _t(u, 0.15, 0.95)) * (1 - _t(u, 0.15, 0.95))
    with _en(p, 0, 18, 1, g):
        c = QPainterPath(QPointF(-14, -38))
        for xy in ((5, -38), (14, -29), (14, 0), (-14, 0)):
            c.lineTo(*xy)
        c.closeSubpath()
        _pluma(p, q.c, 1, 3.0)
        p.setBrush(mo._k(q.c))
        p.drawPath(c)
        _pol(p, [(5, -38), (14, -29), (5, -29)], q.g, 1, 1.0)
        for i, w in enumerate((18, 13, 16)):
            _b(p, -9, -23 + 6.6 * i, w, 3.2, q.n, 0.5 if not q.uno else 0)
    k = bota(_t(u, 0.85, 1.25)) * (1 - suave(_t(u, 2.45, 2.75)))
    if k > 0.02:
        with _en(p, 13, 12, k):
            _o(p, 0, 0, 10.6, q.p, 0 if q.uno else 1)
            _o(p, 0, 0, 9.2, q.mal)
            _b(p, -1.7, -5.6, 3.4, 7, '#FFFFFF' if not q.uno else q.o)
            _o(p, 0, 4.4, 1.9, '#FFFFFF' if not q.uno else q.o)


# ------------------------------------------------------------------------------------------------------------------------------ conectar con Resolve, paso a paso
@_m('app_lista', 2.8, 1.6)
def _app_lista(p, u, q):
    """El programa cae en su sitio y queda puesto."""
    fin = 1 - suave(_t(u, 2.45, 2.75))
    k = bota(_t(u, 0.08, 0.6)) * fin
    if k > 0.02:
        with _en(p, 0, -13 * (1 - min(1.0, k)), k):
            _b(p, -17, -17, 34, 34, q.c, 1, 9)
            _b(p, -13.6, -13.6, 27.2, 27.2, q.n, 1 if not q.uno else 0, 6.4)
            for i, (x, y) in enumerate(((0, -6.2), (-5.6, 4.0), (5.6, 4.0))):
                _o(p, x, y, 5.4, (q.a, q.b, q.d)[i], 1 if not q.uno else 0.0)
                _o(p, x, y, 5.4, q.o, 0 if not q.uno else 1)


@_m('app_abierta', 2.8, 1.5)
def _app_abierta(p, u, q):
    """La ventana se abre desde un punto y se carga."""
    fin = 1 - suave(_t(u, 2.4, 2.75))
    k = sale(_t(u, 0.08, 0.5)) * fin
    if k > 0.02:
        with _en(p, 0, 0, (0.25 + 0.75 * k, k)):
            _b(p, -22, -17, 44, 34, q.c, min(1.0, k * 2), 6)
            _b(p, -19.4, -9, 38.8, 23.4, q.n, 1 if not q.uno else 0, 3.4)
            for i in range(3):
                _o(p, -17 + 5.4 * i, -13, 1.7, (q.mal, q.b, q.bien)[i] if not q.uno else q.o)
            _b(p, -13, 1.2, 26, 4.2, q.g, 0.5)
            _b(p, -13, 1.2, 26 * max(0.03, suave(_t(u, 0.55, 1.35))), 4.2, q.a)


@_m('proyecto_abierto', 3.0, 1.9)
def _proyecto_abierto(p, u, q):
    """Los clips caen en la línea de tiempo y el cabezal los recorre."""
    fin = 1 - suave(_t(u, 2.6, 2.95))
    _b(p, -22, 13, 44, 3.4, q.c, 0.9)
    for i, (x, w, y, c) in enumerate(((-22, 15, 2, q.a), (-5.4, 19, 2, q.b), (15.2, 6.8, 2, q.a), (-16, 21, -9, q.d), (6.6, 12, -9, q.c))):
        k = sale(_t(u, 0.08 + 0.13 * i, 0.42 + 0.13 * i))
        if k > 0.01:
            _b(p, x, y - 16 * (1 - k), w, 8.6, c, k * fin, 2.4)
    v = suave(_t(u, 1.05, 2.35))
    if u > 0.95:
        a = _t(u, 0.95, 1.1) * fin
        x = -21 + 42 * v
        _l(p, [(x, -15), (x, 18)], q.p, 0 if q.uno else a, 5.0)
        _l(p, [(x, -15), (x, 18)], q.c, a, 2.6)
        _pol(p, [(x - 4.4, -20), (x + 4.4, -20), (x, -13)], q.c, a, 1.0)


@_m('menu_scripts', 2.8, 1.7)
def _menu_scripts(p, u, q):
    """El menú se despliega y nuestra línea se enciende."""
    k = sale(_t(u, 0.08, 0.5)) * (1 - suave(_t(u, 2.4, 2.75)))
    _b(p, -20, -20, 24, 8.4, q.a, 1, 3.4)
    if k > 0.02:
        p.save()
        p.setClipRect(QRectF(-24, -9.6, 48, 32 * k))
        _b(p, -20, -9, 40, 30, q.c, 1, 5)
        e = suave(_t(u, 0.7, 0.95))
        _b(p, -17.6, -0.6 - 0, 35.2, 8.8, q.a, e, 3)
        for i, w in enumerate((20, 26, 16)):
            en = i == 1 and e > 0.4
            _b(p, -14, -5.4 + 9.0 * i - (0.2 if i == 1 else 0), w, 3.6, (q.o if en else q.n), 0.95 if en else 0.55 if not q.uno else 0)
        p.restore()


@_m('puente', 2.4, 0.0)
def _puente(p, u, q):
    """Dos orillas, un arco y el recado que va y vuelve."""
    for s, c in ((-1, q.c), (1, q.a)):
        _b(p, s * 16 - 7.5, -1, 15, 19, c, 1, 4.4)
    c = QPainterPath(QPointF(-16, -4))
    c.cubicTo(QPointF(-9, -21), QPointF(9, -21), QPointF(16, -4))
    _pluma(p, q.g, 0.9, 3.6)
    p.drawPath(c)
    v = u / 2.4
    for k in (0.0, 0.5):
        w = (v + k) % 1.0
        ida = k == 0.0
        x = c.pointAtPercent(suave(w) if ida else 1 - suave(w))
        a = min(1.0, w * 8, (1 - w) * 8)
        _o(p, x.x(), x.y(), 4.2, q.b if ida else q.a, a)


# ------------------------------------------------------------------------------------------------------------------------------ el resto
@_m('detalle', 2.6, 1.6)
def _detalle(p, u, q):
    """Unas líneas de código que se escriben entre sus llaves."""
    fin = 1 - suave(_t(u, 2.25, 2.6))
    ab = 3.0 * bota(_t(u, 0.05, 0.4)) * fin
    _l(p, [(-13 - ab, -11), (-21 - ab * 0.4, 0), (-13 - ab, 11)], q.c, 0.95, 4.0)
    _l(p, [(13 + ab, -11), (21 + ab * 0.4, 0), (13 + ab, 11)], q.c, 0.95, 4.0)
    for i, (x, w, c) in enumerate(((-7, 13, q.a), (-4, 11, q.b), (-7, 9, q.d))):
        k = suave(_t(u, 0.3 + 0.28 * i, 0.62 + 0.28 * i)) * fin
        _b(p, x, -8.4 + 6.8 * i, w * k, 3.8, c, 1)


@_m('todo_bien', 3.0, 1.5)
def _todo_bien(p, u, q):
    """El escudo se planta, la palomita se escribe y salta el confeti."""
    k = bota(_t(u, 0.05, 0.5)) * (1 - suave(_t(u, 2.65, 2.95)))
    _estrellas(p, u, 0.8, q, 17, 23.5, 9, 0.7)
    if k > 0.02:
        with _en(p, 0, 0, k):
            c = QPainterPath(QPointF(0, -20))
            c.cubicTo(QPointF(6, -15), QPointF(12, -14.4), QPointF(17, -14))
            c.cubicTo(QPointF(17, 2), QPointF(13, 14), QPointF(0, 20))
            c.cubicTo(QPointF(-13, 14), QPointF(-17, 2), QPointF(-17, -14))
            c.cubicTo(QPointF(-12, -14.4), QPointF(-6, -15), QPointF(0, -20))
            _pluma(p, q.bien, 1, 1.6)
            p.setBrush(mo._k(q.bien))
            p.drawPath(c)
            _palomita(p, 0, -0.6, 1.15, q.p if not q.uno else q.o, 1, _t(u, 0.45, 0.85), 4.2)


@_m('sonando', 1.6, 0.0)
def _sonando(p, u, q):
    """Cuatro barras de lo que está sonando."""
    v = 2 * math.pi * u / 1.6
    for i, (f, g) in enumerate(((1, 0.0), (2, 1.3), (1, 2.6), (2, 4.0))):
        h = 14 + 8 * math.sin(f * v + g)
        _bc(p, -15 + 10 * i, 0, 6.2, 2 * h * 0.8, q.a if i % 2 else q.b, 1, 3.1)

