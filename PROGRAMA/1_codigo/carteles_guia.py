# CineCaptions · By Cinema Productions
# 1_codigo/carteles_guia.py — v6.15: los carteles de la guía (uno por página) y los de las ventanas que antes se explicaban con frases.
"""
carteles_guia.py  (v6.15)
-------------------------
Pedido (2026-12-25): «mejora todas las secciones y pestañas, menos texto y más motions». La guía llevaba un párrafo y un video grabado con la interfaz
de antes en cada paso; ahora cada paso es una escena que se dibuja en el momento, con los colores de la apariencia en uso: nunca se queda vieja.

Se apuntan solos en la biblioteca de carteles.py, que los importa al final (mismas reglas: lienzo de 100 de alto y W de ancho con el 0,0 en el centro,
funciones puras `f(p, u, W, q, d)`, el último instante igual que el primero).

    guia_inicio · guia_estilo · guia_crea · guia_corrector · guia_efectos · guia_ajustes        los seis pasos (traen su fondo)
    palabra_suena       la palabra suena (`palabra`: la que se escribe en ella)
    novedades           la caja se abre y salen las novedades
"""
import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainterPath

import apariencias as ap
import carteles as ca
from carteles import _c, _escena, _estalla, _sobre, _temblor
from motions_opciones import _aro, _b, _bc, _cara, _en, _estrella, _l, _letra, _nota, _o, _palomita, _persona, _pol, _pulso, _raton, _t, _txt
from movimiento import bota, sale, suave

_NOCHE = '#0E1016'


def _movil(p, x, y, k, q, giro=0.0, dentro=None, sombra=True):
    """Un teléfono de 40 × 70 con lo que pinte `dentro()` recortado en su pantalla."""
    with _en(p, x, y, k, giro):
        if sombra:
            _bc(p, 3, 4.4, 42, 72, '#000000', 0.26, 7.5)
        _bc(p, 0, 0, 42, 72, _NOCHE, 1, 7.5)
        _bc(p, 0, 0, 37, 67, q.f, 1, 5.2)
        if dentro:
            c = QPainterPath()
            c.addRoundedRect(QRectF(-18.5, -33.5, 37, 67), 5.2, 5.2)
            p.save()
            p.setClipPath(c, Qt.ClipOperation.IntersectClip)
            dentro()
            p.restore()


def _clic(p, x, y, u, t, c):
    """El aro que deja un clic en el instante t."""
    v = _t(u, t, t + 0.45)
    if 0 < v < 1:
        _aro(p, x, y, 3 + 11 * sale(v), c, 1 - v, 2.4 * (1 - v) + 0.4)


def _viaje(u, tramos):
    """(x, y) de un ratón que va parando en `tramos` = [(llega, x, y)]; entre parada y parada frena al llegar."""
    x, y = tramos[0][1:]
    for (t0, x0, y0), (t1, x1, y1) in zip(tramos, tramos[1:]):
        if u >= t0:
            v = suave(_t(u, max(t0, t1 - 0.55), t1))
            x, y = x0 + (x1 - x0) * v, y0 + (y1 - y0) * v
    return x, y


# ------------------------------------------------------------------------------------------------------------------------------ los pasos de la guía
@_c('guia_inicio', 3.6, 2.3)
def _inicio(p, u, W, q, d):
    """El video cae en GO y sale con sus captions."""
    fin, golpe = suave(_t(u, 3.2, 3.55)), 1.12
    _escena(p, W, q, q.a, u)
    dx, dy = _temblor(u, golpe, 3.2)
    p.save()
    p.translate(dx, dy)
    h = _pulso(u, golpe - 0.02, golpe + 0.42)
    k = (1 - 0.13 * h) * (1 + 0.03 * math.sin(u * 2 * math.pi / 1.2))
    tinta = _sobre(q.b)
    with _en(p, 0, -2, k):
        _o(p, 0, 6.5 * (1 - h), 31, ap.mezcla(q.b, '#000000', 0.42))
        _o(p, 0, 5.0 * h, 31, q.b)
        _aro(p, 0, 5.0 * h, 25.5, tinta, 0.22, 1.6)
        _txt(p, 'GO', 0, 5.0 * h, 25, tinta)
    _estalla(p, 0, 0, _t(u, golpe, golpe + 0.7), 54, (q.c, q.d, q.b), 16)
    v = _t(u, 0.05, golpe)                                                    # el video, de la mano del ratón
    if v < 1:
        e = suave(v)
        x, y = -W * 0.40 * (1 - e), -34 * (1 - e) - 12 * math.sin(math.pi * e)
        with _en(p, x, y, bota(_t(u, 0.0, 0.4)) * (1 - 0.45 * _t(v, 0.86, 1)), -10 * (1 - e)):
            _bc(p, 2, 3, 40, 27, '#000000', 0.26, 5)
            _bc(p, 0, 0, 40, 27, q.d, 1, 5)
            _pol(p, [(-5, -7), (-5, 7), (8, 0)], _sobre(q.d), 1, 2)
        _raton(p, x + 13, y + 9, q, 1.0, 1 - _t(v, 0.92, 1))
    for i, (px, py, w, c) in enumerate(((-0.33, -20, 32, q.c), (0.33, -16, 38, q.d), (-0.31, 23, 40, q.d), (0.32, 25, 30, q.c))):
        s = bota(_t(u, golpe + 0.10 + 0.10 * i, golpe + 0.62 + 0.10 * i)) * (1 - fin)
        if s > 0.02:
            with _en(p, px * W * (0.45 + 0.55 * min(1, s)), py + 1.5 * math.sin(u * 3 + i), s, (-6, 5, 4, -5)[i]):
                _bc(p, 1.6, 2.4, w, 13, '#000000', 0.22, 4)
                _bc(p, 0, 0, w, 13, c, 1, 4)
                _bc(p, -w * 0.18, 0, w * 0.40, 4, _sobre(c), 0.9, 1.6)
                _bc(p, w * 0.22, 0, w * 0.24, 4, _sobre(c), 0.45, 1.6)
    p.restore()


def _caption(p, i, y, q, s=1.0):
    """El mismo caption, en tres estilos."""
    c = (q.a, q.b, q.d)[i % 3]
    with _en(p, 0, y, s, (0, -4, 0)[i % 3]):
        if i % 3 == 0:
            _txt(p, 'WOW', 0, 0, 10.5, c, 1, 'negrita', 1.2)
        elif i % 3 == 1:
            _bc(p, 0, 0, 31, 13, c, 1, 3.4)
            _txt(p, 'Wow', 0, 0, 9, _sobre(c), 1, 'serif')
        else:
            _bc(p, 0, -6, 20, 3, '#FFFFFF', 0.75, 1.2)
            _txt(p, 'wow', 0, 3, 13, c, 1, 'serif')


@_c('guia_estilo', 4.2, 0.95)
def _estilo(p, u, W, q, d):
    """Las tarjetas pasan, el ratón toca la del centro y queda elegida."""
    _escena(p, W, q, q.d, u)
    vuelta = 4.2 / 3
    n, v = int(u / vuelta) % 3, (u % vuelta) / vuelta
    paso = n + suave(_t(v, 0.62, 1.0))
    orden = sorted(range(5), key=lambda j: -abs(j - 2 - (paso - n)))
    for j in orden:                                                           # las de los lados primero: la del centro queda encima
        i, lejos = (n + j - 2) % 3, j - 2 - (paso - n)
        k = 1.18 - 0.36 * min(1.0, abs(lejos))
        centro = max(0.0, 1 - abs(lejos))

        def dentro(i=i):
            _persona(p, 0, 12, 1.75, q.g)
            _caption(p, i, 13, q, 1.0 + 0.16 * _pulso(v, 0.30, 0.55) * centro)
        x = lejos * min(48.0, W * 0.31)
        if abs(x) < W / 2 + 21 * k:
            _movil(p, x, 2 + 4 * abs(lejos), k, q, 5 * lejos, dentro)
    toca = 0.30
    s = bota(_t(v, toca, toca + 0.18)) * (1 - _t(v, 0.60, 0.72))
    if s > 0.02:
        with _en(p, 23, -36, s):
            _o(p, 0, 0, 9, q.b)
            _palomita(p, 0, 0, 0.8, _sobre(q.b))
    x, y = 14 + 30 * (1 - suave(_t(v, 0.02, toca - 0.04))) + 30 * suave(_t(v, 0.62, 1)), 20 + 14 * (1 - suave(_t(v, 0.02, toca - 0.04))) + 14 * suave(_t(v, 0.62, 1))
    _clic(p, 11, 14, v, toca, q.c)
    _raton(p, x, y, q, 1.05 * (1 - 0.14 * _pulso(v, toca - 0.05, toca + 0.10)))


@_c('guia_crea', 4.2, 1.0)
def _crea(p, u, W, q, d):
    """Cada color que toca cambia la letra: tu propio estilo."""
    vuelta = 4.2 / 3
    n, v = int(u / vuelta) % 3, (u % vuelta) / vuelta
    colores, tipos = (q.b, q.d, q.c), ('negrita', 'serif', 'negrita')
    _escena(p, W, q, q.a, u)
    toca = 0.40
    ya = v >= toca
    i = n if ya else (n + 2) % 3
    s = 1 + 0.20 * _pulso(v, toca, toca + 0.30) - 0.10 * _pulso(v, toca - 0.10, toca + 0.02)
    c = colores[i]
    fondo = ap.mezcla(q.a, '#000000', 0.55)
    with _en(p, 3, -9, s, (-4, 3, 0)[i]):
        _txt(p, 'Aa', 2.5, 4, 62, fondo, 0.42, tipos[i], 1, (0, 0, -8)[i])
        _txt(p, 'Aa', 0, 0, 62, c, 1, tipos[i], 1, (0, 0, -8)[i])
    _estalla(p, 3, -9, _t(v, toca, toca + 0.42), 46, (c, q.c, q.d), 12, n)
    xs = [-24.0, 0.0, 24.0]
    _bc(p, 0, 35, 78, 19, '#000000', 0.22, 9.5)
    _bc(p, 0, 33.5, 78, 19, _NOCHE, 1, 9.5)
    for j in range(3):
        el = 1.0 if j == i else 0.0
        _o(p, xs[j], 33.5, 5.4 + 1.4 * el + 1.6 * (_pulso(v, toca, toca + 0.25) if j == n else 0), colores[j])
        if el:
            _aro(p, xs[j], 33.5, 8.4, '#FFFFFF', 0.95, 1.5)
    x0, x1 = xs[(n + 2) % 3], xs[n]
    e = suave(_t(v, 0.05, toca - 0.05))
    _clic(p, x1, 33.5, v, toca, '#FFFFFF')
    _raton(p, x0 + (x1 - x0) * e + 3, 37 - 9 * math.sin(math.pi * e), q, 1.05 * (1 - 0.14 * _pulso(v, toca - 0.06, toca + 0.10)))


@_c('guia_corrector', 3.8, 2.1)
def _corrector(p, u, W, q, d):
    """Toca una palabra y esa es la que sale grande."""
    fin, toca = suave(_t(u, 3.3, 3.75)), 1.15
    _escena(p, W, q, q.b, u)
    dx = min(46.0, W * 0.29)
    s = bota(_t(u, toca, toca + 0.5)) * (1 - fin)
    papel, tinta = '#FFFFFF', '#1A2036'
    with _en(p, -dx * 0.72, 0):
        _bc(p, 2.4, 3.8, 78, 74, '#000000', 0.22, 9)
        _bc(p, 0, 0, 78, 74, papel, 1, 9)
        filas = ((16, 24, 14), (13, 30, 15), (24, 15, 19))
        for f, anchos in enumerate(filas):
            x = -(sum(anchos) + 5 * (len(anchos) - 1)) / 2.0
            for j, w in enumerate(anchos):
                es = f == 1 and j == 1
                hunde = _pulso(u, toca - 0.06, toca + 0.24) if es else 0
                cx, cy = x + w / 2, -22 + 22 * f
                _bc(p, cx, cy, w * (1 + 0.10 * s * es) * (1 - 0.10 * hunde), 14 * (1 + 0.14 * s * es) * (1 - 0.16 * hunde),
                    ap.mezcla('#E3E8F6', q.a, min(1.0, s) if es else 0), 1, 6)
                _bc(p, cx, cy, w * 0.58, 3.6, _sobre(q.a) if es and s > 0.5 else tinta, 0.85, 1.6)
                x += w + 5

    def dentro():
        _persona(p, 0, 12, 1.75, q.g)
        _bc(p, 0, 3 - 3 * s, 19, 3, '#FFFFFF', 0.8, 1.2)
        _bc(p, 0, 12, 14 + 17 * s, 4 + 11 * s, q.a if s > 0.05 else '#FFFFFF', 1, 1.2 + 2 * s)
        if s > 0.05:
            _bc(p, 0, 12, 21 * s, 4 * s, _sobre(q.a), 0.95, 1.4)
        _bc(p, 0, 19 + 3.5 * s, 23, 3, '#FFFFFF', 0.8, 1.2)
    _movil(p, dx, 0, 1.12 + 0.05 * _pulso(u, toca, toca + 0.4), q, 4, dentro)
    _estalla(p, dx, 12, _t(u, toca + 0.05, toca + 0.6), 36, (q.a, q.c, q.d), 12)
    x, y = _viaje(u, [(0.0, -dx * 0.72 + 44, 34), (0.95, -dx * 0.72 + 1, 3), (2.7, -dx * 0.72 + 1, 3), (3.75, -dx * 0.72 + 44, 34)])
    _clic(p, -dx * 0.72 - 1, 0, u, toca, q.a)
    _raton(p, x, y, q, 1.05 * (1 - 0.14 * _pulso(u, toca - 0.06, toca + 0.16)))


@_c('guia_efectos', 3.8, 2.45)
def _efectos(p, u, W, q, d):
    """Las cartas entran en el video y cada una le pone lo suyo."""
    fin = suave(_t(u, 3.35, 3.75))
    _escena(p, W, q, q.d, u)
    entra = (0.55, 1.15, 1.75)
    luz, letra, cara = [bota(_t(u, t, t + 0.45)) * (1 - fin) for t in entra]
    dx, dy = _temblor(u, entra[1], 2.6)

    def dentro():
        if luz > 0.01:
            for j in range(9):
                r = 2 * math.pi * j / 9 + u * 0.5
                _pol(p, [(0, 2), (60 * math.cos(r - 0.17), 2 + 60 * math.sin(r - 0.17)), (60 * math.cos(r + 0.17), 2 + 60 * math.sin(r + 0.17))], q.b, 0.85 * min(1, luz), 0)
        if letra > 0.01:
            _txt(p, 'WOW', 0, -14, 12 * letra, q.a, min(1, letra * 1.5), 'negrita', 1.7)
        _persona(p, 0, 12 - 1.5 * _pulso(u, entra[0], entra[0] + 0.4), 1.75 + 0.18 * min(1, luz), q.g if luz < 0.5 else ap.mezcla(q.g, '#000000', 0.45))
        _bc(p, 0, 24, 25, 5, '#FFFFFF', 0.9, 1.8)
    p.save()
    p.translate(dx, dy)
    _movil(p, 0, 0, 1.24 + 0.06 * sum(_pulso(u, t, t + 0.3) for t in entra), q, 0, dentro)
    if cara > 0.01:
        with _en(p, 25, -29, cara, 12):
            _o(p, 1.4, 2, 12, '#000000', 0.24)
            _o(p, 0, 0, 12, q.b)
            _cara(p, 0, 0, 12, q)
    for t in entra:
        _estalla(p, 0, 0, _t(u, t, t + 0.55), 58, (q.c, q.b, q.a), 12, int(t * 9))
    p.restore()
    for j, t in enumerate(entra):                                             # las tres cartas, esperando su turno a los lados
        lado = (-1, 1, -1)[j]
        x0, y0 = lado * W * (0.37, 0.36, 0.33)[j], (-20, 6, 24)[j]
        v = _t(u, t - 0.42, t)
        vuelve = bota(_t(u, 3.35 + 0.06 * j, 3.75)) if u > 3.2 else 0
        k = (1 - 0.72 * v) if u < t else vuelve
        if k > 0.02:
            e = v * v
            with _en(p, x0 * (1 - e) if u < t else x0, y0 * (1 - e) + 1.4 * math.sin(u * 2 * math.pi / 1.9 + j) if u < t else y0 + 1.4 * math.sin(u * 2 * math.pi / 1.9 + j), k,
                     (-9, 8, 6)[j] * (1 - e) if u < t else (-9, 8, 6)[j]):
                c = (q.b, q.a, q.c)[j]
                _bc(p, 1.8, 2.8, 25, 31, '#000000', 0.24, 5)
                _bc(p, 0, 0, 25, 31, c, 1, 5)
                if j == 0:
                    _estrella(p, 0, 0, 9.5, _sobre(c))
                elif j == 1:
                    _txt(p, 'Aa', 0, 0, 13, _sobre(c))
                else:
                    _cara(p, 0, 0, 9, q)


@_c('guia_ajustes', 3.6, 1.9)
def _ajustes(p, u, W, q, d):
    """El engranaje gira y de él salen el idioma, los colores y los tutoriales."""
    fin, toca = suave(_t(u, 3.1, 3.55)), 0.62
    _escena(p, W, q, q.a, u)
    giro = 60 * suave(_t(u, toca, 1.7)) + 0.0
    k = 1 - 0.10 * _pulso(u, toca - 0.05, toca + 0.25)
    c, tinta = _NOCHE, q.a
    with _en(p, 1.5, 4, k, giro):
        for j in range(6):
            with _en(p, 0, 0, 1, 60 * j):
                _bc(p, 0, -25, 13, 14, '#000000', 0.16, 3.4)
    with _en(p, 0, 0, k, giro):
        for j in range(6):
            with _en(p, 0, 0, 1, 60 * j):
                _bc(p, 0, -25, 13, 14, c, 1, 3.4)
        _o(p, 0, 0, 24, c)
        _o(p, 0, 0, 10.5, tinta)
    for j, (px, py) in enumerate(((-0.35, -16), (0.35, -16), (0.33, 24), (-0.33, 24))):
        s = bota(_t(u, toca + 0.12 + 0.11 * j, toca + 0.70 + 0.11 * j)) * (1 - fin)
        if s < 0.02:
            continue
        col = (q.b, q.d, q.c, q.b)[j]
        t = _sobre(col)
        with _en(p, px * W * min(1.0, 0.3 + 0.7 * s), py + 1.4 * math.sin(u * 2 * math.pi / 1.8 + j), s, (-7, 6, -5, 5)[j]):
            _bc(p, 1.8, 2.8, 32, 27, '#000000', 0.24, 6)
            _bc(p, 0, 0, 32, 27, col, 1, 6)
            if j == 0:                                                        # el idioma
                _txt(p, 'A', -6.5, -0.5, 13, t)
                _txt(p, 'あ', 7, 0.5, 12, t, 0.75)
            elif j == 1:                                                      # los colores
                for i, cc in enumerate((q.a, q.c, q.b)):
                    _o(p, -8.5 + 8.5 * i, 0, 4.6 + 1.2 * _pulso(u, 1.5 + 0.15 * i, 1.9 + 0.15 * i), cc)
            elif j == 2:                                                      # los tutoriales
                _pol(p, [(-5, -7), (-5, 7), (8, 0)], t, 1, 2)
            else:                                                             # lo que se enciende y se apaga
                v = suave(_t(u, 1.7, 2.0))
                _bc(p, 0, 0, 21, 11, t, 0.30 + 0.70 * v, 5.5)
                _o(p, -5 + 10 * v, 0, 4, col if v > 0.5 else t)
    _estalla(p, 0, 0, _t(u, toca, toca + 0.6), 46, (q.c, q.b, q.d), 12)
    x, y = _viaje(u, [(0.0, 36, 38), (toca - 0.08, 6, 7), (2.7, 6, 7), (3.55, 36, 38)])
    _clic(p, 3, 3, u, toca, '#FFFFFF')
    _raton(p, x, y, q, 1.05 * (1 - 0.14 * _pulso(u, toca - 0.06, toca + 0.16)))


# ------------------------------------------------------------------------------------------------------------------------------ las ventanas
def _ancho(texto, alto):
    return _letra(texto).boundingRect().width() * alto


def _letras(p, x, y, w, h, c, a=1.0, trozos=(0.42, 0.26)):
    """Una palabra sin idioma: su pastilla y dos rayas."""
    _bc(p, x, y, w, h, c, a, h * 0.42)
    t, total = _sobre(c), sum(trozos) + 0.06
    x0 = x - w * total / 2
    for v in trozos:
        _bc(p, x0 + w * v / 2, y, w * v, h * 0.27, t, 0.9 * a, h * 0.12)
        x0 += w * (v + 0.06)


@_c('palabra_suena', 2.8, 1.35)
def _suena(p, u, W, q, d):
    """La palabra se dice y salen sus ondas y sus notas."""
    fin, golpe = suave(_t(u, 2.4, 2.75)), 0.70
    s = bota(_t(u, 0.0, 0.45)) * (1 - fin)
    palabra = str(d.get('palabra') or '').strip()[:16]
    w = min(W * 0.62, 26 + _ancho(palabra, 12.0)) if palabra else 70
    medio = max(34, w / 2 - 1)
    late = _pulso(u, golpe, golpe + 0.35) + 0.6 * _pulso(u, golpe + 0.55, golpe + 0.90)
    for j in range(3):
        v = _t(u, golpe + 0.18 * j, golpe + 1.15 + 0.18 * j)
        if 0 < v < 1:
            for lado in (-1, 1):
                r = medio + 40 * sale(v)
                pts = [(lado * (r * math.cos(a)), 4 + r * 0.62 * math.sin(a)) for a in [(-0.62 + 1.24 * i / 10) for i in range(11)]]
                _l(p, pts, (q.a, q.b, q.d)[j], 1 - v, 4.4 * (1 - v) + 0.8)
    if s > 0.02:
        with _en(p, 0, 4, s * (1 + 0.10 * late), -2 * late):
            _bc(p, 1.6, 3, w, 27, '#000000', 0.14, 11)
            if palabra:                                                       # (la que se acaba de poner en su ficha)
                _bc(p, 0, 0, w, 27, q.a, 1, 11)
                _txt(p, palabra, 0, 0, 12.0 * min(1.0, (w - 18) / max(1.0, _ancho(palabra, 12.0))), _sobre(q.a))
            else:
                _letras(p, 0, 0, 70, 27, q.a)
    for j, (x, c) in enumerate(((-40, q.b), (42, q.d), (-14, q.d), (18, q.b))):
        v = _t(u, golpe + 0.10 * j, golpe + 1.25 + 0.10 * j)
        if 0 < v < 1:
            with _en(p, x * (0.75 + 0.35 * v), -13 - 28 * sale(v), bota(min(1, v * 2.4)) * 1.5, 14 * math.sin(v * 6 + j)):
                _nota(p, 0, 0, 1.0, c, 1 - v * v)


@_c('novedades', 3.2, 1.9)
def _novedades(p, u, W, q, d):
    """La caja da un salto, se abre y salen las novedades."""
    fin = suave(_t(u, 2.75, 3.15))
    g = _pulso(u, 0.42, 0.80)
    e = bota(_t(u, 0.55, 1.10)) * (1 - fin)
    salto = 10 * math.sin(math.pi * _t(u, 0.05, 0.50))
    for j, (dx, alto, giro, c) in enumerate(((-34, 40, -14, q.d), (34, 42, 13, q.b), (0, 55, 0, q.c))):
        s = bota(_t(u, 0.62 + 0.10 * j, 1.2 + 0.10 * j)) * (1 - fin)
        if s > 0.02:
            with _en(p, dx * s, 14 - alto * s * 0.86 + 1.6 * math.sin(u * 3 + j * 2), 0.4 + 0.6 * s, giro):
                _bc(p, 1.6, 2.6, 30, 24, '#000000', 0.18, 6)
                _bc(p, 0, 0, 30, 24, c, 1, 6)
                t = _sobre(c)
                if j == 0:
                    _estrella(p, 0, 0, 8, t)
                elif j == 1:
                    _txt(p, 'Aa', 0, 0, 12, t)
                else:
                    _pol(p, [(-4.5, -6.5), (-4.5, 6.5), (7, 0)], t, 1, 1.8)
    _estalla(p, 0, -2, _t(u, 0.60, 1.25), 46, (q.b, q.a, q.d), 14)
    with _en(p, 0, 45 - salto, 1):
        p.scale(1 + 0.07 * g, 1 - 0.12 * g)
        _b(p, -27, -34, 54, 34, q.a, 1, 5)
        _b(p, -5, -34, 10, 34, _sobre(q.a), 0.28, 0)
        with _en(p, -30 * (1 if e > 0 else 0) * min(1, e), -39 - 6 * e, 1, -24 * e):
            _bc(p, 30 * min(1, e), 0, 62, 11, ap.mezcla(q.a, '#000000', 0.20), 1, 4)


ca.CLAVES = tuple(ca._TODOS)
ca.LLENOS |= {'guia_inicio', 'guia_estilo', 'guia_crea', 'guia_corrector', 'guia_efectos', 'guia_ajustes'}
