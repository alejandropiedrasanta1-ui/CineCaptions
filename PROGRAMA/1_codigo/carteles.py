# CineCaptions · By Cinema Productions
# 1_codigo/carteles.py — los dibujos animados GRANDES: cada opción contada como un cartel, con letra enorme, capas de profundidad y un golpe en cada vuelta.
"""
carteles.py  (v6.14)
--------------------
Pedido (2026-12-24): «Sigue agregando más motion graphics, más impactantes». motions_opciones son los pequeños (28-50 px, dentro de filas, botones y menús); aquí,
los que llenan una tarjeta, un panel o una pantalla vacía. Mismas reglas: funciones puras del tiempo, sin estado, el último instante igual que el primero.

    cartel(p, clave, r, t, q, radio=16, **datos)     lo pinta dentro de `r`, recortado con ese redondeo
    ciclo(clave) · quieto(clave)                     sus tiempos, y el cuadro que se ve en reposo

    pro         tu video con lo elegido en el panel: genero, persona (la palabra detrás o delante), densidad (sobria, media, espectáculo) y variacion (colores y letra)
    resolve     los bloques caen en la línea de tiempo · premiere  llegan de lado y encajan · mp4  el video sale terminado
    proyectos · elegir_video · mis_palabras · crea_estilo        las pantallas vacías

Lienzo: 100 de alto y lo que toque de ancho (W), con el 0,0 en el centro. Los mueve opciones_ui.Cartel.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainter, QPainterPath, QRadialGradient

import apariencias as ap
import motions_opciones as mo
from motions_opciones import _aro, _b, _bc, _cara, _en, _estrella, _k, _l, _nota, _o, _onda_voz, _persona, _pol, _pulso, _raton, _t, _txt
from movimiento import aplasta, bota, caida, sale, suave

_TODOS = {}


def _c(clave, ciclo_, quieto_):
    def guarda(f):
        _TODOS[clave] = (f, float(ciclo_), float(quieto_))
        return f
    return guarda


def _sobre(fondo, *otros):
    """La tinta que más se separa de ese fondo."""
    return max(otros + ('#FFFFFF', '#101010'), key=lambda c: ap.contraste(c, fondo))


_CICLO = [3.0]              # lo que dura el cartel que se está pintando


def _escena(p, W, q, fondo, u, giro=-18.0):
    """El suelo del cartel: el color, su luz, y unas franjas en diagonal que se deslizan."""
    r = QRectF(-W / 2 - 1, -51, W + 2, 102)
    if q.plano:
        p.fillRect(r, _k(fondo))
    else:
        g = QRadialGradient(QPointF(W * 0.12, -28), max(W, 100) * 0.85)
        g.setColorAt(0.0, _k(ap.mezcla(fondo, '#FFFFFF', 0.16)))
        g.setColorAt(0.55, _k(fondo))
        g.setColorAt(1.0, _k(ap.mezcla(fondo, '#000000', 0.34)))
        p.fillRect(r, g)
    p.save()
    p.rotate(giro)
    paso = 26.0
    x = -W - paso + (paso * max(1, round(_CICLO[0] * 9.0 / paso)) * u / _CICLO[0]) % paso      # un número entero de franjas por vuelta: al repetirse no salta
    while x < W:
        p.fillRect(QRectF(x, -130, paso * 0.46, 260), _k(_sobre(fondo), 0.045))
        x += paso
    p.restore()


def _estalla(p, x, y, u, tam, colores, n=12, semilla=0):
    """El golpe: un aro que se abre, rayos que se estiran y trozos que salen despedidos. u de 0 a 1."""
    if not 0.0 < u < 1.0:
        return
    e = sale(u)
    _aro(p, x, y, tam * (0.35 + 0.65 * e), colores[0], (1 - u) ** 1.4, 7.0 * (1 - u) + 0.6)
    for j in range(n):
        r = 2 * math.pi * (j + 0.37 * semilla) / n
        c, s = math.cos(r), math.sin(r)
        a, b = tam * (0.45 + 0.55 * e), tam * (0.45 + 0.55 * e + 0.42 * math.sin(math.pi * min(1.0, u * 1.25)))
        if j % 2 == 0:
            _l(p, [(x + c * a, y + s * a), (x + c * b, y + s * b)], colores[1 % len(colores)], min(1.0, 2.2 * (1 - u)), 3.0)
        else:
            d = tam * (0.3 + 1.05 * e) * (0.82 + 0.18 * ((j * 7) % 3))
            with _en(p, x + c * d, y + s * d + 16 * u * u, 1, 220 * u + 40 * j):
                _bc(p, 0, 0, 5.4 * (1 - 0.6 * u), 5.4 * (1 - 0.6 * u), colores[2 % len(colores)], 1 - u * u, 1.2)


def _temblor(u, ini, fuerza, dura=0.42):
    x = _t(u, ini, ini + dura)
    if not 0.0 < x < 1.0:
        return 0.0, 0.0
    k = fuerza * (1 - x) ** 2
    return k * math.sin(x * 41.0), k * math.cos(x * 33.0)


def _tarjetita(p, x, y, w, h, c, giro, s, sombra=True, r=5.0):
    """Un trozo de papel con su sombra dura: la profundidad de los carteles."""
    if s <= 0.02:
        return False
    if sombra:
        with _en(p, x + 2.6, y + 3.6, s, giro):
            _bc(p, 0, 0, w, h, '#000000', 0.26, r)
    with _en(p, x, y, s, giro):
        _bc(p, 0, 0, w, h, c, 1, r)
    return True


# ------------------------------------------------------------------------------------------------------------------------------ la Edición PRO
@_c('pro', 3.0, 1.95)
def _pro(p, u, W, q, d):
    """Tu video, montado con lo que se elige en el panel."""
    dens, pers = d.get('densidad') or 'media', d.get('persona') or 'auto'
    var = int(d.get('variacion') or 0)
    tonos = ((q.a, q.b, q.d), (q.b, q.a, q.d), (q.d, q.b, q.a), (q.f, q.a, q.b))[var % 4]
    fondo, segundo, tercero = tonos
    letra = _sobre(fondo)
    tipo = 'serif' if var % 3 == 1 else 'negrita'
    fin = suave(_t(u, 2.62, 2.98))
    fuerza = {'sobria': 0.0, 'media': 1.4, 'espectaculo': 4.2}.get(dens, 1.4)
    _escena(p, W, q, fondo, u)
    dx, dy = _temblor(u, 0.62, fuerza)
    p.save()
    p.translate(dx, dy)
    z = 1.0 + (0.10 if dens == 'espectaculo' else 0.04) * suave(_t(u, 0.5, 2.6)) * (1 - fin)      # (vuelve a su sitio antes de repetir: sin salto)
    p.scale(z, z)
    _txt(p, 'W', -W * 0.30 + 5 * math.sin(u * 1.1), 6, 118, letra, 0.07 * (1 - fin), tipo, 1, -8)              # (la capa del fondo: la letra gigante, casi invisible)
    sube = bota(_t(u, 0.05, 0.70)) * (1 - fin)

    def persona():
        y = 62 - 44 * sube
        base = ap.mezcla(fondo, '#000000', 0.62)
        _persona(p, 2.4, y, 3.5, segundo, 1)                                                                  # (la luz del borde)
        _persona(p, 0, y + 1.2, 3.42, base, 1)

    def palabra():
        for j, ch in enumerate('WOW'):
            x = (j - 1) * 40.0
            if dens == 'sobria':
                e = suave(_t(u, 0.45 + 0.10 * j, 1.05 + 0.10 * j)) * (1 - fin)
                _txt(p, ch, x, -12 + 9 * (1 - e), 40, letra, e, tipo)
                continue
            if dens == 'media':
                e = bota(_t(u, 0.38 + 0.08 * j, 1.00 + 0.08 * j)) * (1 - fin)
                _txt(p, ch, x + 2.4, -12 + 3.0, 46 * e, '#000000', 0.25 * min(1, e), tipo)
                _txt(p, ch, x, -12, 46 * e, letra, 1 if e > 0.02 else 0, tipo)
                continue
            v = _t(u, 0.28 + 0.09 * j, 0.95 + 0.09 * j)
            if v <= 0:
                continue
            g, alto = aplasta(v), 110 * caida(v)
            with _en(p, x, 13 - alto - 120 * fin, (1 + 0.20 * g, 1 - 0.30 * g), (-10, 7, -6)[j] * (0.5 + caida(v))):
                _txt(p, ch, 3.4, -24 + 3.6, 52, segundo, 1, tipo)
                _txt(p, ch, 0, -24, 52, letra, 1, tipo)

    if pers == 'no':
        persona()
        palabra()
    else:
        palabra()
        persona()
        if pers == 'magic':                                                                                   # (el aro del pincel recorre la silueta)
            v = _t(u, 0.75, 1.6)
            _aro(p, -26 + 52 * v, 22 + 14 * math.sin(v * 13), 10, letra, _pulso(u, 0.7, 1.65), 2.6)
    if dens != 'sobria':
        t0 = 0.60 if dens == 'media' else 0.70
        _estalla(p, 0, -10, _t(u, t0, t0 + 0.62), 46 if dens == 'media' else 66, (letra, segundo, tercero), 10 if dens == 'media' else 18)
    # -- lo que pone alrededor: más cuanto más fuerte
    X = max(58.0, W * 0.36)
    s = bota(_t(u, 0.95, 1.45)) * (1 - fin)
    if _tarjetita(p, X, 10, 34, 30, segundo, 9 - 26 * (1 - s), s):
        with _en(p, X, 10, s, 9 - 26 * (1 - s)):
            for j, h in enumerate((8, 13, 10, 20)):
                e = bota(_t(u, 1.15 + 0.07 * j, 1.65 + 0.07 * j))
                _b(p, -13 + j * 7, 11 - h * e, 5, h * e, _sobre(segundo), 0.92, 1.4)
    if dens != 'sobria':
        s = bota(_t(u, 1.08, 1.58)) * (1 - fin)
        rebota = 3.0 * abs(math.sin(max(0.0, u - 1.5) * 5.0)) * (1 - fin)
        _o(p, -X + 2.4, 13 - rebota + 3.4, 13.5 * s, '#000000', 0.25)
        _o(p, -X, 13 - rebota, 15.4 * s, '#FFFFFF', 1)     # (de pegatina: amarillo, también sobre el cartel amarillo)
        _cara(p, -X, 13 - rebota, 13.5 * s, q, 1)
    clave = mo.GENERO.get(d.get('genero') or 'auto', 'gen_auto')
    s = bota(_t(u, 1.20, 1.72)) * (1 - fin)
    if s > 0.02:
        _o(p, X * 1.08 + 2, -27 + 3, 17.5 * s, '#000000', 0.26)
        _o(p, X * 1.08, -27, 17.5 * s, q.p)
        mo.dibujar(p, clave, QRectF(X * 1.08 - 13 * s, -27 - 13 * s, 26 * s, 26 * s), mo.quieto(clave), mo.paleta())
    if dens == 'espectaculo':
        for j, (x, y, k) in enumerate(((-X * 1.12, -26, 11), (-X * 0.62, -37, 6.5), (X * 0.66, 38, 7))):
            s = bota(_t(u, 1.0 + 0.1 * j, 1.5 + 0.1 * j)) * (1 - fin)
            _estrella(p, x, y, k * s * (1 + 0.14 * math.sin(u * 8 + j)), letra, 1, 50 * (1 - s) + 12 * math.sin(u * 3 + j))
    p.restore()


# ------------------------------------------------------------------------------------------------------------------------------ dónde acaba tu video
def _pista(p, x, y, w, h, c, a):
    _b(p, x, y, w, h, c, a, 3.4)


@_c('resolve', 3.2, 2.05)
def _resolve(p, u, W, q, d):
    """Los captions caen como losas en la línea de tiempo: la última pesa y la hace saltar."""
    tono = d.get('color') or q.a
    fin = suave(_t(u, 2.85, 3.18))
    _escena(p, W, q, q.f, u)
    _txt(p, 'Aa', -W * 0.16, -22 + 2 * math.sin(u * 1.3), 74, tono, 0.13)
    golpe = 1.05
    dx, dy = _temblor(u, golpe, 2.4)
    p.save()
    p.translate(dx, dy + 5.0 * _pulso(u, golpe, golpe + 0.32))
    p.shear(0, -0.05)
    ancho = W * 0.92
    x0 = -ancho / 2
    _pista(p, x0, 27, ancho, 17, q.c, 0.14)                                                                   # el video
    n = max(4, int(ancho / 24))
    for j in range(n):
        w = ancho / n
        _b(p, x0 + 2 + j * w, 29, w - 3, 13, q.g, 0.55 if j % 2 else 0.38, 2.4)
        _persona(p, x0 + 2 + j * w + (w - 3) / 2, 36.5, 0.42, q.c, 0.55)
    _pista(p, x0, 7, ancho, 17, tono, 0.12)
    trozos = (0.17, 0.25, 0.14, 0.40)
    x = x0 + 2
    for j, f in enumerate(trozos):
        w = (ancho - 4 - 3 * 2.4) * f / sum(trozos)
        ultimo = j == len(trozos) - 1
        t0 = 0.10 + 0.17 * j if not ultimo else golpe - 0.46 * 0.75
        v = _t(u, t0, t0 + 0.75)
        if v > 0:
            g = aplasta(v)
            y = 9 - (80 if not ultimo else 105) * caida(v) + 70 * fin
            c = q.b if ultimo else tono if j != 1 else ap.mezcla(tono, q.c, 0.55)
            with _en(p, x + w / 2, y + 13, (1 + 0.10 * g, 1 - 0.34 * g), (7 if j % 2 else -6) * caida(v)):
                _b(p, -w / 2 + 1.8, -13 + 2.6, w, 13, '#000000', 0.28, 3)
                _b(p, -w / 2, -13, w, 13, c, 1, 3)
                tinta = _sobre(c)
                k = max(2, int(w / 9))
                for i in range(k):
                    _bc(p, -w / 2 + (i + 0.5) * w / k, -6.5, w / k * 0.56, 5.6 if not ultimo else 7.6, tinta, 0.85, 1.3)
        x += w + 2.4
    _estalla(p, x - 0.5 * (ancho * trozos[-1]), 9, _t(u, golpe, golpe + 0.6), 34, (q.b, tono, q.c), 12)
    v = suave(_t(u, 1.45, 2.75))
    a = _t(u, 1.4, 1.5) * (1 - fin)
    xa = x0 + ancho * v
    g = QLinearGradient(xa - 26, 0, xa, 0)
    g.setColorAt(0, _k(q.c, 0.0))
    g.setColorAt(1, _k(q.c, 0.22 * a))
    if v > 0:
        p.fillRect(QRectF(max(x0, xa - 26), 3, min(26.0, xa - x0), 43), g)
    _b(p, xa - 1.1, -3, 2.2, 50, q.c, a, 1)
    _pol(p, [(xa - 5, -8), (xa + 5, -8), (xa, 0)], q.c, a, 1.6)
    p.restore()


@_c('premiere', 3.2, 2.05)
def _premiere(p, u, W, q, d):
    """Las capas de texto llegan disparadas de los lados, frenan y encajan una sobre otra."""
    tono, claro = '#9999FF', '#D6D6FF'
    fin = suave(_t(u, 2.85, 3.18))
    _escena(p, W, q, '#00005B' if not d.get('suave') else q.f, u, 18.0)
    _txt(p, 'T', W * 0.20, -8 + 2 * math.sin(u * 1.3), 108, tono, 0.16)
    golpe = 0.98
    dx, dy = _temblor(u, golpe, 2.6)
    p.save()
    p.translate(dx, dy)
    ancho = W * 0.80
    for j in range(4):
        lado = -1 if j % 2 else 1
        t0 = 0.08 + 0.15 * j
        e = bota(_t(u, t0, t0 + 0.62))
        corre = _t(u, t0, t0 + 0.30)
        w = ancho * (0.86, 0.62, 0.74, 0.98)[j]
        x = lado * W * 1.05 * (1 - e) + lado * W * 1.2 * fin * fin * (1 if j < 3 else -1)
        y = -31 + j * 18.5 if j < 3 else 31.5
        h = 13.5 if j < 3 else 19
        c = (tono, claro, tono, q.b)[j]
        if u > t0:
            _bc(p, x + lado * 13 * (1 - corre), y, w * 1.0, h * 0.5, c, 0.22 * (1 - corre), 3)                  # (la estela)
            _bc(p, x + 2.2, y + 3, w * (1 + 0.16 * (1 - corre)), h, '#000000', 0.30, 3.4)
            _bc(p, x, y, w * (1 + 0.16 * (1 - corre)), h * (1 - 0.12 * (1 - corre)), c, 1, 3.4)
            tinta = _sobre(c)
            k = max(3, int(w / 11))
            for i in range(k):
                _bc(p, x - w / 2 + (i + 0.5) * w / k, y, w / k * 0.58, h * 0.44, tinta, 0.88, 1.5)
    _estalla(p, 0, 31, _t(u, golpe, golpe + 0.6), 42, (claro, q.b, tono), 14)
    p.restore()


@_c('mp4', 3.2, 2.05)
def _mp4(p, u, W, q, d):
    """Tu video se llena de captions y sale con su sello: un MP4."""
    fin = suave(_t(u, 2.85, 3.18))
    fondo = d.get('color') or q.d
    _escena(p, W, q, fondo, u)
    tinta = _sobre(fondo)
    _pol(p, [(-34, -52), (-34, 52), (54, 0)], tinta, 0.10, 0)
    golpe = 1.22
    dx, dy = _temblor(u, golpe, 3.0)
    p.save()
    p.translate(dx, dy)
    e = bota(_t(u, 0.02, 0.62)) * (1 - fin)
    with _en(p, -2, 6 + 90 * (1 - e), 1, -7 + 13 * (1 - e)):
        _bc(p, 4, 5, 54, 92, '#000000', 0.28, 9)
        _bc(p, 0, 0, 54, 92, '#0E1016', 1, 9)
        _bc(p, 0, 0, 48, 86, q.f, 1, 6.5)
        p.save()
        p.setClipRect(QRectF(-24, -43, 48, 86))
        _persona(p, 0, 14, 2.3, q.g)
        for j, (w, c) in enumerate(((26, q.c), (38, q.a), (30, q.c), (40, q.b))):
            v = _t(u, 0.45 + 0.20 * j, 0.45 + 0.20 * (j + 1)) if j < 3 else _t(u, 1.05, 1.4)
            if (0 < v < 1) or (j == 3 and v > 0):
                s = bota(min(1.0, v * 2.2))
                _bc(p, 0, 22, w * s, 11 * s, c, 1, 3)
                for i in range(3):
                    _bc(p, (i - 1) * w * 0.29 * s, 22, w * 0.2 * s, 5 * s, _sobre(c), 0.85, 1.2)
        p.restore()
    v = _t(u, golpe - 0.30, golpe + 0.30)
    if v > 0:
        s = 1 + 2.4 * (1 - sale(_t(v, 0, 0.5))) if v < 0.5 else 1 + 0.10 * _pulso(v, 0.5, 1.0)
        x = 32 + W * fin * fin
        with _en(p, min(x, W / 2.0 - 34.0) if not fin else x, 26, s, 11):      # (en una carta alta, el sello no se sale por el lado)
            _bc(p, 2.6, 3.8, 62, 27, '#000000', 0.32 * min(1, v * 3), 5)
            _bc(p, 0, 0, 62, 27, q.c, min(1, v * 3), 5)
            _bc(p, 0, 0, 55, 20.5, None, 0)
            _txt(p, 'MP4', 0, 0, 13.5, q.n if q.n != q.c else '#101010', min(1, v * 3))
    _estalla(p, min(32, W / 2.0 - 34.0), 26, _t(u, golpe, golpe + 0.62), 46, (q.c, q.b, q.a), 14)
    p.restore()


# ------------------------------------------------------------------------------------------------------------------------------ las pantallas vacías
@_c('proyectos', 3.0, 1.75)
def _proyectos(p, u, W, q, d):
    """La carpeta da un salto, se abre y salen disparados los videos."""
    fin = suave(_t(u, 2.55, 2.95))
    x = _t(u, 0.0, 0.55)
    salto, g = 4 * x * (1 - x) * 13, _pulso(u, 0.50, 0.85)
    e = bota(_t(u, 0.50, 1.10)) * (1 - fin)
    dx, dy = _temblor(u, 0.52, 1.8)
    p.save()
    p.translate(dx, dy)
    _bc(p, 0, 45, 78 - salto * 1.4 + 8 * g, 5, '#000000', 0.22)
    p.translate(0, 42 - salto)
    p.scale(1 + 0.08 * g, 1 - 0.12 * g)
    _pol(p, [(-40, 0), (-40, -52), (-15, -52), (-7, -43), (37, -43), (37, 0)], ap.mezcla(q.a, '#000000', 0.38), 1, 5)
    for j, (dxj, alto, giro, c) in enumerate(((-24, 40, -16, q.d), (22, 44, 15, q.c), (-1, 56, -2, q.b))):
        ee = bota(_t(u, 0.52 + 0.09 * j, 1.15 + 0.09 * j)) * (1 - fin)
        flota = 1.6 * math.sin(u * 3.0 + j * 2) * ee
        with _en(p, dxj * ee, -20 - alto * ee * 0.62 + flota, 0.75 + 0.25 * ee, giro * ee):
            _bc(p, 1.8, 2.6, 38, 28, '#000000', 0.24, 4)
            _bc(p, 0, 0, 38, 28, c, 1, 4)
            _pol(p, [(-5, -7.5), (-5, 7.5), (8, 0)], _sobre(c), 0.92, 2.2)
    _estalla(p, 0, -46, _t(u, 0.56, 1.15), 34, (q.a, q.b, q.c), 12)
    _pol(p, [(-40, 0), (-40 - 6 * e, -34 + 14 * e), (40 + 6 * e, -34 + 14 * e), (37, 0)], q.a, 1, 5)
    _b(p, -31, -9, 24, 4.4, _sobre(q.a), 0.55)
    p.restore()


@_c('elegir_video', 2.8, 1.45)
def _elegir(p, u, W, q, d):
    """El video cae a plomo en su marco, lo deforma y le da al play."""
    fin = suave(_t(u, 2.4, 2.78))
    v = _t(u, 0.05, 0.80)
    g = aplasta(v)
    dx, dy = _temblor(u, 0.40, 2.6)
    p.save()
    p.translate(dx, dy)
    k = 1 + 0.05 * g
    for j, a in enumerate((0.16, 0.45)):                                                                      # (el marco, en dos planos)
        w, h = (92 + 14 * (1 - j)) * k, (62 + 12 * (1 - j)) / k
        mo._caja(p, -w / 2, -h / 2 + 4, w, h, q.c, a, 8, 2.4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m = 5 * _pulso(u, 0.38, 0.75)
            _l(p, [(sx * (50 + m), sy * (22 + m) + 4), (sx * (50 + m), sy * (35 + m) + 4), (sx * (36 + m), sy * (35 + m) + 4)], q.b, 0.95, 4.0)
    with _en(p, 0, 30 - 120 * caida(v) - 120 * fin * fin, (1 + 0.13 * g, 1 - 0.24 * g), 14 * caida(v)):
        _bc(p, 3, -26 + 4, 80, 50, '#000000', 0.26, 6)
        _bc(p, 0, -26, 80, 50, q.a, 1, 6)
        tinta = _sobre(q.a)
        for j in range(6):
            for y in (-46.5, -5.5):
                _bc(p, -33 + j * 13.2, y, 6.5, 4, tinta, 0.35, 1)
        s = bota(_t(u, 0.62, 1.10))
        _o(p, 0, -26, 14.5 * s, tinta)
        _pol(p, [(-4.6 * s, -26 - 7.6 * s), (-4.6 * s, -26 + 7.6 * s), (8.4 * s, -26)], q.a, 1 if s > 0.05 else 0, 2)
    _estalla(p, 0, 8, _t(u, 0.40, 1.0), 56, (q.b, q.a, q.c), 16)
    p.restore()


@_c('mis_palabras', 2.8, 1.5)
def _palabras(p, u, W, q, d):
    """La nota golpea la palabra y la palabra suena entera."""
    fin = suave(_t(u, 2.45, 2.78))
    v = _t(u, 0.05, 0.75)
    g = aplasta(v)
    toca = _t(u, 0.38, 2.45)
    dx, dy = _temblor(u, 0.38, 2.2)
    for j in range(3):
        s = _t(u, 0.42 + 0.16 * j, 1.5 + 0.16 * j)
        if 0 < s < 1:
            _aro(p, 0, 22, 40 + 44 * sale(s), q.a, 0.75 * (1 - s), 4.5 * (1 - s) + 0.6, 12 + 14 * sale(s))
    p.save()
    p.translate(dx, dy)
    with _en(p, 0, 34, (1 + 0.07 * g, 1 - 0.20 * g)):
        _bc(p, 2.8, -8 + 3.8, 92, 26, '#000000', 0.25, 7)
        _bc(p, 0, -8, 92, 26, q.c, 1, 7)
        for j in range(11):
            onda = math.exp(-2.2 * toca) * abs(math.sin(u * 13 - abs(j - 5) * 0.8)) if toca > 0 else 0
            h = 4.6 + 13 * onda + 3 * _onda_voz(j)
            _bc(p, -36 + j * 7.2, -8, 4.4, h, q.a if onda > 0.04 or toca > 0 else q.g, 1, 1.8)
    with _en(p, 1, -12 - 100 * caida(v) - 110 * fin * fin, (1 - 0.10 * g, 1 + 0.08 * g), 9 * math.sin(u * 7) * math.exp(-1.6 * toca)):
        _nota(p, 2.4, 2.6, 2.9, '#000000', 0.22)
        _nota(p, 0, 0, 2.9, q.b)
    _estalla(p, -4, 14, _t(u, 0.38, 0.98), 44, (q.b, q.a, q.d), 14)
    p.restore()


@_c('crea_estilo', 3.6, 1.0)
def _crea(p, u, W, q, d):
    """La A enorme: se le tira de los puntos, deja su eco y a cada tirón cambia de traje."""
    n, f = int(u / 1.2) % 3, (u % 1.2) / 1.2
    colores = (q.a, q.b, q.d)
    c, viene = colores[n], colores[(n - 1) % 3]
    e = bota(_t(f, 0.0, 0.55))
    formas = ((26.0, 34.0), (36.0, 26.0), (19.0, 40.0))
    (a0, h0), (a1, h1) = formas[(n - 1) % 3], formas[n]
    an, al = a0 + (a1 - a0) * e, h0 + (h1 - h0) * e

    def letra(ancho, alto, dx, dy, color_, a, g):
        _l(p, [(-ancho + dx, 34 + dy), (-3 + dx, 34 - 2 * alto + dy), (3 + dx, 34 - 2 * alto + dy), (ancho + dx, 34 + dy)], color_, a, g)
        _l(p, [(-ancho * 0.56 + dx, 34 - alto * 0.62 + dy), (ancho * 0.56 + dx, 34 - alto * 0.62 + dy)], color_, a, g * 0.92)
    for j in (3, 2, 1):                                                                                       # (el eco: las de antes, por detrás)
        letra(an, al, 4.4 * j * (1.2 - e * 0.55), 3.2 * j * (1.2 - e * 0.55), viene, 0.34 - 0.08 * j, 10)
    letra(an, al, 0, 0, c, 1, 11.5)
    y = 34 - 2 * al
    _l(p, [(-34, y - 6 + 4 * math.sin(u * 2.6)), (34, y - 6 - 4 * math.sin(u * 2.6))], q.c, 0.6, 1.8)
    for x, yy in ((-34, y - 6 + 4 * math.sin(u * 2.6)), (34, y - 6 - 4 * math.sin(u * 2.6))):
        _o(p, x, yy, 4.4, q.c)
    for x, yy in ((-an, 34), (an, 34), (0, y)):
        s = 1 + 0.5 * _pulso(f, 0.0, 0.3)
        _bc(p, x, yy, 10.5 * s, 10.5 * s, q.c, 1, 2.2)
        _bc(p, x, yy, 5.2 * s, 5.2 * s, q.n, 1, 1)
    _estalla(p, an, 34, _t(f, 0.08, 0.55), 21, (c, q.c, viene), 8, n)
    _raton(p, an + 1.5, 35.5, q, 1.7, 1)


def ciclo(clave):
    return _TODOS[clave][1]


def quieto(clave):
    return _TODOS[clave][2]


CLAVES = tuple(_TODOS)
LLENOS = {'pro', 'resolve', 'premiere', 'mp4'}                          # (traen su propio fondo; los demás flotan sobre lo que haya)


def cartel(p, clave, r, t, q=None, radio=16.0, a=1.0, **datos):
    de = _TODOS.get(clave)
    if de is None:
        return False
    f, dura, _q = de
    q, r = q or mo.paleta_cartel(clave in LLENOS), QRectF(r)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if clave in LLENOS:
        s = QPainterPath()
        s.addRoundedRect(r, radio, radio)
        p.setClipPath(s, Qt.ClipOperation.IntersectClip)
    if a < 1.0:
        p.setOpacity(p.opacity() * a)
    k = r.height() / 100.0
    p.translate(r.center())
    p.scale(k, k)
    _CICLO[0] = dura
    f(p, t % dura, r.width() / k, q, datos)
    p.restore()
    return True


import carteles_guia  # noqa: E402,F401  (v6.15: los de la guía y las ventanas; se apuntan solos)
