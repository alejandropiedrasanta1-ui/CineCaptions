# CineCaptions · By Cinema Productions
# 1_codigo/pieles/agujero_dibujo.py — v6.14: con qué se dibuja la piel de «Agujero negro»: el material, los bordes, las letras y los objetos sacados de su GO.
"""
La luz de cada pieza es la del GO en pequeño: pegado al borde, el anillo de fotones, finísimo; un hueco negro; y fuera, el disco en hebras que se apagan. Todo brilla más
y más blanco por la izquierda, por donde el disco viene hacia nosotros, y se enrojece por la derecha. `_calor()` son los colores del shader (brasa, oro, blanco, azul).
Lo principal es disco macizo (oro encendido, letra negra); lo elegido enciende el suyo. Los objetos grandes salen del propio shader (2_recursos/pieles/agujero_*.jpg).
"""
import math
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPainterPathStroker, QPen, QTransform

from pieles.base import MARGEN
from pieles.recuerdo import anota

F = np.float32
NEGRO, HONDO, HUMO, CREMA, ORO, NARANJA, BRASA, TINTA = '#0B0807', '#030202', '#1D140D', '#FFF1D9', '#FFC861', '#FF8A2B', '#B8380C', '#170B03'
FUEGO = ((0.0, (.30, .035, .005)), (.18, (.72, .17, .03)), (.42, (1.0, .50, .13)), (.66, (1.0, .77, .36)), (.86, (1.0, .92, .72)), (1.0, (1.0, .985, .95)))
HIELO_ = ((0.0, (.05, .09, .28)), (.30, (.20, .40, .92)), (.62, (.55, .78, 1.0)), (1.0, (.94, .98, 1.0)))      # el disco pasado de temperatura: «listo»
SANGRE = ((0.0, (.16, .01, .01)), (.45, (.62, .06, .04)), (1.0, (.80, .13, .09)))                                # el disco que se aleja: «peligro»
RAMPAS = {'fuego': FUEGO, 'hielo': HIELO_, 'sangre': SANGRE}
ND, NX, PASO = 360, 64, 8                                  # la tabla de luz: distancia al borde (de −22 a +23 px, en octavos) × de izquierda a derecha


def _u(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def _rebote(x, s=1.7):
    x = max(0.0, min(1.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x * x


def _calor(t, rampa='fuego'):
    r = RAMPAS[rampa]
    x = [a for a, _ in r]
    return np.stack([np.interp(t, x, [c[i] for _, c in r]) for i in range(3)], -1).astype(F)


def _tono(t, a=1.0, rampa='fuego'):
    c = _calor(np.array([max(0.0, min(1.0, t))]), rampa)[0]
    return QColor.fromRgbF(float(c[0]), float(c[1]), float(c[2]), max(0.0, min(1.0, a)))


def _hebras(d, semilla=0.0):
    """El dibujo del disco a cada distancia: hebras finas de brillo desigual (0 a 1)."""
    n = .5 + .5 * np.sin(d * 2.9 + 1.3 * np.sin(d * .83 + semilla) + semilla * 3)
    return n * (.55 + .45 * np.sin(d * 1.27 + 2.0 + semilla))


@lru_cache(maxsize=48)
def _tabla(cuerpo, fuerza, macizo, ancho):
    """La luz de una pieza según lo lejos que se está de su borde y de qué lado: píxeles de Qt, listos para copiar."""
    d = ((np.arange(ND, dtype=F) - 176) / PASO)[:, None]   # negativo, dentro
    x = np.linspace(-1, 1, NX, dtype=F)[None]
    dop = .16 + 1.02 * ((1 - x) / 2) ** 1.5                # el Doppler: de blanco (izquierda) a brasa (derecha)
    foton = np.exp(-((d - .5) / .62) ** 2)
    v = np.clip(d - 2.2, 0, None)                          # tras el anillo, un hueco negro, y el disco
    disco = np.exp(-(v / ancho) ** 1.5) * np.clip((d - 1.7) / 1.0, 0, 1) * (.30 + .95 * _hebras(d)) * np.clip((13.4 - d) / 3.0, 0, 1)
    luz = (foton * (.50 + .75 * dop) + disco * 1.05 * dop) * fuerza
    al = np.clip(luz, 0, 1)
    temp = np.clip((.16 + .78 * dop * fuerza ** .5) * (.42 + .62 * al) + .16 * foton * dop, 0, 1)      # (lo tenue, siempre dorado: como en el shader)
    rgb = _calor(temp) * al[..., None]
    cob = np.clip(.5 - d, 0, 1)                            # la pieza en sí
    if macizo:                                             # disco encendido: hebras que siguen el borde; hacia el centro, liso (ahí va el texto)
        h = _hebras(d * .30, 1.7) * np.clip(1 - (-d - 4) / 8, 0, 1)
        t = {'fuego': .84 - .32 * (x + 1) / 2, 'hielo': .80 - .28 * (x + 1) / 2, 'sangre': .92 - .52 * (x + 1) / 2}[macizo] - .20 * h * (macizo != 'sangre') - .16 * h * (macizo == 'sangre')
        c = _calor(np.broadcast_to(t, (ND, NX)), macizo)
    else:
        c = np.broadcast_to(np.array(QColor(cuerpo).getRgbF()[:3], F), (ND, NX, 3)) + _calor(np.broadcast_to(.40 + .3 * dop, (ND, NX))) * (np.exp(d / 3.2) * .22 * dop * fuerza)[..., None]
    fuera = (1 - cob)[..., None]
    q = np.clip(c, 0, 1) * cob[..., None] * (1 - al[..., None] * .9) + rgb * (fuera + cob[..., None] * .9)
    a = np.maximum(cob + (1 - cob) * al, q.max(-1))
    v = (np.clip(np.concatenate((q, a[..., None]), -1), 0, 1) * 255 + .5).astype(np.uint32)
    return ((v[..., 3] << 24) | (v[..., 0] << 16) | (v[..., 1] << 8) | v[..., 2]).ravel()


@lru_cache(maxsize=220)
@anota
def _loseta(w, h, radio, k, cuerpo, fuerza, macizo, ancho, fase):
    m = round(MARGEN * k)
    x, y = np.arange(w + 2 * m, dtype=F) + F(.5 - m - w / 2), np.arange(h + 2 * m, dtype=F) + F(.5 - m - h / 2)
    qx, qy = np.abs(x) - F(w / 2 - radio), np.abs(y) - F(h / 2 - radio)
    mx, my = np.maximum(qx, 0), np.maximum(qy, 0)
    d = (np.sqrt((mx * mx)[None] + (my * my)[:, None]) + np.minimum(np.maximum(qx[None], qy[:, None]), 0) - F(radio)) * F(1 / k)
    fuera = np.clip(d - 2.0, 0, 3) * F(.30)                # las hebras de fuera ondulan: el disco no es un filo paralelo
    d = d + fuera * (np.sin(x * F(.045 / k) + fase)[None] + np.sin(y * F(.06 / k) + fase * 2)[:, None])
    i = np.clip(d * F(PASO) + F(176.5), 0, ND - 1).astype(np.int32)
    j = np.clip((x / (w / 2) + 1) * F(NX / 2), 0, NX - 1).astype(np.int32)
    px = _tabla(cuerpo, fuerza, macizo, ancho)[i * NX + j[None]]
    return QImage(px.data, px.shape[1], px.shape[0], px.shape[1] * 4, QImage.Format.Format_ARGB32_Premultiplied).copy()


def _k(p):
    return round(p.device().devicePixelRatioF(), 2)


def _cuadra(p, r):
    """`r` en píxeles enteros de pantalla (cantos nítidos al 125 y 150 %); si la pieza va girada, tal cual."""
    t = p.combinedTransform()
    if abs(t.m12()) > 1e-6 or t.m11() <= 0:
        return r
    a, b, i = t.map(r.topLeft()), t.map(r.bottomRight()), t.inverted()[0]
    return QRectF(i.map(QPointF(round(a.x()), round(a.y()))), i.map(QPointF(round(b.x()), round(b.y()))))


def _pieza(p, r, radio, cuerpo=NEGRO, fuerza=.62, macizo='', ancho=3.4, op=1.0, fase=0.0):
    """Una pieza con su disco. Las esquinas van tal cual y lo de en medio se estira (la luz cambia despacio de izquierda a derecha: estirada, es la misma)."""
    if op <= .004 or r.width() < 2 or r.height() < 2:
        return
    r, k = _cuadra(p, r), _k(p)
    radio = min(radio, r.width() / 2, r.height() / 2)
    w, h, m = round(r.width() * k), round(r.height() * k), round(MARGEN * k)
    c = math.ceil(max(radio, 12.0) * k) + 1
    W, H = min(w, 2 * c + round(72 * k)), min(h, 2 * c + round(20 * k))
    if abs(p.combinedTransform().m12()) > 1e-6:            # girada (las cartas del Escenario): de una pieza
        W, H = w, h
    im = _loseta(W, H, round(radio * k, 1), k, QColor(cuerpo).name(), fuerza, macizo, ancho, fase)
    p.save()
    p.setOpacity(p.opacity() * op)
    if W == w and H == h:
        p.drawImage(QRectF(r.x() - m / k, r.y() - m / k, r.width() + 2 * m / k, r.height() + 2 * m / k), im, QRectF(im.rect()))
    else:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)   # (así dos trozos vecinos redondean igual y no queda rendija)
        cx, cy = min(c, W // 2), min(c, H // 2)
        X = ((0, m + cx, r.x() - m / k, r.x() + cx / k), (m + cx, m + W - cx, r.x() + cx / k, r.right() - cx / k), (m + W - cx, W + 2 * m, r.right() - cx / k, r.right() + m / k))
        Y = ((0, m + cy, r.y() - m / k, r.y() + cy / k), (m + cy, m + H - cy, r.y() + cy / k, r.bottom() - cy / k), (m + H - cy, H + 2 * m, r.bottom() - cy / k, r.bottom() + m / k))
        for i, (x0, x1, u0, u1) in enumerate(X):
            for j, (y0, y1, v0, v1) in enumerate(Y):
                if x1 > x0 and y1 > y0 and u1 > u0 and v1 > v0:
                    if i == j == 1 and not macizo:
                        p.fillRect(QRectF(u0, v0, u1 - u0, v1 - v0), QColor(cuerpo))
                    else:
                        p.drawImage(QRectF(u0, v0, u1 - u0, v1 - v0), im, QRectF(x0, y0, x1 - x0, y1 - y0))
    p.restore()


@lru_cache(maxsize=4)
def _objeto(nombre):
    """El agujero del GO, sacado de su shader (2_recursos/pieles): el color y, aparte, la transparencia. Se lee una
    vez (unos milisegundos) y se pinta tal cual, a la escala que toque. None si falta el archivo."""
    from sfx_rules import base_recursos
    c, a = (QImage(str(base_recursos() / 'pieles' / (nombre + x))) for x in ('.jpg', '_a.jpg'))
    if c.isNull() or a.isNull():
        return None
    c = c.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    c.setAlphaChannel(a.convertToFormat(QImage.Format.Format_Grayscale8))
    return c


def _pon_objeto(p, nombre, c, d):
    """Lo pinta centrado en `c`, con `d` de lado: la imagen de 640 px o la de 1200, la que baste. False si no está."""
    im = _objeto(nombre + ('_2' if d * _k(p) > 820 else '_1')) or _objeto(nombre + '_1')
    if im is None:
        return False
    p.drawImage(_cuadra(p, QRectF(c.x() - d / 2, c.y() - d / 2, d, d)), im, QRectF(im.rect()))
    return True


def _bloque(q, s, ancho, col):
    """El contorno grueso de una letra, de una pieza y sin huecos (ni el ojo de la «o» ni la boca de la «c»): por ahí no debe asomar el vídeo. Los huecos se buscan
    en pequeño (unir trazos es lento y crece con el tamaño) y se tapan; el borde de fuera es el trazo de verdad."""
    q.strokePath(s, QPen(QColor(col), ancho, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    e = 30 / max(30.0, s.boundingRect().height())
    t, chico = QPainterPathStroker(), QTransform.fromScale(e, e).map(s)
    t.setWidth(ancho * e * .94)
    t.setCurveThreshold(.6)
    b = t.createStroke(chico)
    b.addPath(chico)
    b.setFillRule(Qt.FillRule.WindingFill)
    q.setPen(Qt.PenStyle.NoPen)
    q.setBrush(QColor(col))
    for v in b.simplified().toSubpathPolygons():
        q.drawPolygon(QTransform.fromScale(1 / e, 1 / e).map(v))


def _creciente(p, c, R, g, col, ang=180.0, alto=1.0):
    """Un aro que engorda hacia un lado (el que se acerca): dos círculos, el de dentro corrido. `g`: lo que mide por la parte gorda."""
    if R < .5 or g < .15:
        return
    s = QPainterPath()
    s.addEllipse(QPointF(0, 0), R, R)
    o = min(g * .42, R * .4)
    r = max(.05, R - g * .58)
    s.addEllipse(QPointF(o, 0), r, r)
    p.save()
    p.translate(c)
    p.scale(1, alto)
    p.rotate(ang + 180)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(col if isinstance(col, QColor) else QColor(col))
    p.drawPath(s)
    p.restore()


def _agujerito(p, c, R, luz=1.0, ang=196.0):
    """El GO en miniatura (pulgar, casilla, barra): negro, su anillo de fotones y el disco, gordo por la izquierda."""
    for g, t, a in ((.95, .22, .85), (.66, .48, 1.0), (.36, .80, 1.0)):
        _creciente(p, c, R * (1 + g * .30), R * g * (.35 + .65 * luz), _tono(t * (.55 + .45 * luz), a), ang)
    p.setPen(QPen(_tono(.55 + .4 * luz), max(.8, R * .11)))
    p.setBrush(QColor(HONDO))
    p.drawEllipse(c, R * .80, R * .80)


def _estela(p, c, a, b, ang, largo, grosor, col, giro=-12.0):
    """Algo que orbita: una raya que se afina por la cola, sobre una elipse de semiejes a, b."""
    g, n = math.radians(giro), 7
    fu, de = [], []
    for i in range(n + 1):
        q = ang - largo * i / n
        x, y = math.cos(q) * a, math.sin(q) * b
        nx, ny = math.cos(q) * b, math.sin(q) * a
        l, w = math.hypot(nx, ny) or 1.0, grosor * (1 - i / n) ** .8 / 2
        for z, s in ((fu, 1), (de, -1)):
            u, v = x + nx / l * w * s, y + ny / l * w * s
            z.append(QPointF(c.x() + u * math.cos(g) - v * math.sin(g), c.y() + u * math.sin(g) + v * math.cos(g)))
    s = QPainterPath(fu[0])
    for q in fu[1:] + de[::-1]:
        s.lineTo(q)
    s.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(col if isinstance(col, QColor) else QColor(col))
    p.drawPath(s)
    p.drawEllipse((fu[0] + de[0]) / 2, grosor / 2, grosor / 2)
