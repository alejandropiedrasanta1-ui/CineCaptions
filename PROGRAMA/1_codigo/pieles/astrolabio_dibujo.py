# CineCaptions · By Cinema Productions
# 1_codigo/pieles/astrolabio_dibujo.py — v6.14: el material de la piel «Astrolabio vivo»: latón torneado y grabado, esmalte sobre guilloché y gemas.
"""
Lo que comparten astrolabio.py (las piezas) y astrolabio_momentos.py (lo grande). La luz es la del GO: arriba a la izquierda, cálida, con un reflejo verde abajo a la
derecha. El latón se modela como un aro torneado (canto encendido arriba, gola oscura, un filete dentro) y las marcas van GRABADAS en él, no pintadas al lado.
"""
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QPolygonF, QRadialGradient

from pieles.base import color, mezcla, ruta
from pieles.trazos import marco

NOCHE, HONDO, PANEL = '#03110E', '#061813', '#0B211C'
ORO = ('#5A3816', '#9A6930', '#D9A458', '#F5D08A', '#FFF1CC')          # el latón, de la sombra al brillo
GRABADO = '#2A1808'                                                    # el fondo de lo grabado
ESM = ('#05382A', '#0A6147', '#0C7253', '#2BE3A0', '#C4FFE8')          # el esmalte esmeralda, de lo hondo al destello
MENTA, HUESO = '#8FF5CF', '#FFF3D6'
GEMAS = ('#17B07C', '#2C86D8', '#8B5CF0', '#F08A2C', '#E0406E')        # los colores de los aros del GO, para que dos tarjetas seguidas no salgan iguales
NADA, REDONDO = Qt.PenStyle.NoPen, Qt.PenCapStyle.RoundCap


@lru_cache(maxsize=256)
def oro(v):
    """Latón de brillo v (0..100)."""
    v = max(0.0, min(0.9999, v / 100)) * (len(ORO) - 1)
    return mezcla(ORO[int(v)], ORO[int(v) + 1], v % 1)


def brillo(a):
    """Lo que brilla un disco torneado en el ángulo de pantalla a: dos lenguas de luz enfrentadas, la de arriba a la izquierda más fuerte."""
    a += math.pi * 0.75
    return round(100 * (0.26 + 0.50 * max(0.0, math.cos(2 * a)) ** 1.6 + 0.17 * math.cos(a) + 0.06 * math.cos(6 * a + 1)))


# ---------------------------------------------------------------- formas
def cartela(r, c, d=0.0):
    """Una placa con las esquinas mordidas hacia dentro, como las de los instrumentos; d: cuánto se mete respecto al borde (los aros concéntricos salen paralelos)."""
    c = min(c, r.width() / 3, r.height() / 3)
    R, x0, y0, x1, y1 = c + d, r.x(), r.y(), r.right(), r.bottom()
    s = math.sqrt(max(0.0, R * R - d * d))
    g = math.degrees(math.atan2(s, d)) if d else 90.0
    q = QPainterPath(QPointF(x0 + d, y0 + s))
    for x, y, a in ((x0, y0, -g), (x1, y0, 180 + 90 - g), (x1, y1, 180 - g), (x0, y1, 90 - g)):
        q.arcTo(QRectF(x - R, y - R, 2 * R, 2 * R), a, 2 * g - 90)
    q.closeSubpath()
    return q


def capsula(r, d=0.0):
    return ruta(r.adjusted(d, d, -d, -d), 999)


@lru_cache(maxsize=128)
def _graduada(largo, vertical, paso, corto, cada, medio):
    s = QPainterPath()
    s.setFillRule(Qt.FillRule.WindingFill)
    for i in range(-int(largo / 2 / paso), int(largo / 2 / paso) + 1):
        c, h = largo / 2 + i * paso, corto if i % cada else medio
        s.addRect(QRectF(0, c - 0.45, h, 0.9) if vertical else QRectF(c - 0.45, 0, 0.9, h))
    return s


def graduada(x, y, largo, vertical=False, paso=6.0, corto=2.2, cada=5, medio=4.0):
    """Una regla de marcas finas, contadas desde el centro: al cambiar de tamaño, las que ya estaban no se mueven."""
    return _graduada(round(largo, 1), vertical, paso, corto, cada, medio).translated(x, y)


def rombo(x, y, a, b=None):
    b = b or a
    return QPolygonF([QPointF(x, y - b), QPointF(x + a, y), QPointF(x, y + b), QPointF(x - a, y)])


# ---------------------------------------------------------------- latón, esmalte y gemas
def laton(p, forma, r, g, brilla=0.0, apagado=False):
    """Un aro torneado de grueso g por dentro de `forma(d)`: canto con luz de arriba, gola y filete. brilla: 0..1 (el ratón, lo elegido)."""
    q = marco(forma(0), forma(g))
    v = QLinearGradient(r.topLeft(), r.bottomLeft())
    a = min(0.30, 9 / max(20.0, r.height()))
    k = 14 * brilla
    for i, n in ((0, 84 + k), (a, 62 + k), (0.5, 44 + k), (1 - a, 26 + k), (1, 40 + k)):
        v.setColorAt(i, mezcla(oro(n), '#5C5648', 0.62) if apagado else oro(n))
    p.setPen(NADA)
    p.setBrush(v)
    p.drawPath(q)
    h = QLinearGradient(r.topLeft(), r.topRight())                     # la lengua de luz que corre por el canto y la sombra del lado contrario
    f = 0.35 if apagado else 1.0
    for i, o in ((0, 0.30), (0.10, 0.62), (0.24, 0.0), (0.62, 0.0), (0.72, 0.26), (0.80, 0.0), (1, 0.42)):
        h.setColorAt(i, color('#FFF1CC' if i < 1 else '#2A1505', o * f))
    p.setBrush(h)
    p.drawPath(q)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(color('#120A03', 0.85), 0.9))                        # contorno y gola
    p.drawPath(forma(0.1))
    p.setPen(QPen(color('#0B0502', 0.80), 1.1))
    p.drawPath(forma(g))
    if g >= 2.6:
        e = QLinearGradient(r.topLeft(), r.bottomRight())
        e.setColorAt(0, color('#FFF6DC', 0.9 * f))
        e.setColorAt(0.5, color('#FFE2A6', 0.28 * f))
        e.setColorAt(1, color('#FFE2A6', 0.10 * f))
        p.setPen(QPen(e, 0.8))
        p.drawPath(forma(g * 0.30))


def filete(p, forma, d, a=0.5):
    """El hilo de latón de dentro: con la luz al revés que el canto, porque es una hendidura."""
    r = forma(d).boundingRect()
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    for i, n, o in ((0, 20, 0.7), (0.5, 48, 0.8), (1, 82, 1.0)):
        g.setColorAt(i, color(oro(n), a * o))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(g, 0.9))
    p.drawPath(forma(d))


def esmalte(p, q, r, tonos, luz=0.0, hundido=0.0):
    """Esmalte translúcido: hondo arriba, encendido abajo a la derecha (la luz entra por arriba, cruza y rebota en el metal). tonos: (hondo, medio, claro, destello)."""
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    g.setColorAt(0, mezcla(tonos[0], tonos[1], 0.30 + 0.5 * luz))
    g.setColorAt(0.55, mezcla(tonos[1], tonos[2], 0.45 * luz))
    g.setColorAt(1, mezcla(tonos[1], tonos[2], 0.75 + 0.25 * luz))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPath(q)
    if hundido > 0.01:
        s = QLinearGradient(r.topLeft(), r.bottomLeft())
        s.setColorAt(0, color('#000000', 0.55 * hundido))
        s.setColorAt(0.45, color('#000000', 0.12 * hundido))
        s.setColorAt(1, color('#000000', 0))
        p.setBrush(s)
        p.drawPath(q)


def guilloche(p, r, tono, a):
    """El torneado que se adivina bajo el esmalte, solo en las dos puntas: el centro es para el texto."""
    h = r.height()
    p.save()
    p.setClipPath(capsula(r), Qt.ClipOperation.IntersectClip)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(color(tono, a), 0.8))
    for i in range(1, 6):
        d = h * 0.105 * i
        for x in (r.x(), r.right()):
            p.drawEllipse(QPointF(x, r.center().y()), d * 1.05, d * 1.5)
    p.restore()


def cristal(p, r, d, a=1.0):
    """El reflejo del cristal del GO: un filo en la punta de arriba a la izquierda y el rebote verde abajo a la derecha. Nunca media pieza blanca."""
    q = r.adjusted(d, d, -d, -d)
    g = QLinearGradient(q.topLeft(), QPointF(q.x() + min(q.width() * 0.62, q.height() * 2.6), q.y() + q.height() * 0.62))
    g.setColorAt(0, color('#FFFFFF', 0.0))
    g.setColorAt(0.20, color('#FFFFFF', 0.90 * a))
    g.setColorAt(0.60, color('#FFFFFF', 0.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(g, 1.3))
    p.drawPath(ruta(q, 999))
    g = QLinearGradient(q.bottomRight(), QPointF(q.right() - min(q.width() * 0.62, q.height() * 2.6), q.bottom() - q.height() * 0.62))
    g.setColorAt(0, color('#FFFFFF', 0.0))
    g.setColorAt(0.22, color(ESM[4], 0.45 * a))
    g.setColorAt(0.60, color(ESM[4], 0.0))
    p.setPen(QPen(g, 1.0))
    p.drawPath(ruta(q, 999))


def gema(p, x, y, r, tono, viva=1.0):
    """Un cabujón pequeño engastado en latón."""
    p.setPen(NADA)
    p.setBrush(color('#120A03', 0.8))
    p.drawEllipse(QPointF(x + 0.3, y + 0.6), r * 1.62, r * 1.62)
    g = QLinearGradient(QPointF(x - r, y - r), QPointF(x + r, y + r))
    g.setColorAt(0, oro(96))
    g.setColorAt(1, oro(18))
    p.setBrush(g)
    p.drawEllipse(QPointF(x, y), r * 1.5, r * 1.5)
    g = QRadialGradient(QPointF(x + r * 0.3, y + r * 0.4), r * 1.3)
    g.setColorAt(0, mezcla(tono, '#FFFFFF', 0.30 * viva))
    g.setColorAt(1, mezcla(tono, '#000000', 0.62))
    p.setBrush(g)
    p.drawEllipse(QPointF(x, y), r, r)
    p.setBrush(color('#FFFFFF', 0.9))
    p.drawEllipse(QPointF(x - r * 0.34, y - r * 0.38), r * 0.24, r * 0.20)


def halo(p, forma, tono, a, n=4, paso=2.2):
    """La luz del esmalte que se escapa alrededor (dentro del margen)."""
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(n):
        p.setPen(QPen(color(tono, a * (1 - i / n) ** 1.5), paso + 0.4))
        p.drawPath(forma(-(i + 0.6) * paso))


# ---------------------------------------------------------------- lo que se cachea (placas)
def pinta_tarjeta(p, r, estado, grande, sem):
    """estado: 0 normal, 1 encima, 2 elegida. Las grandes llevan aro graduado y gemas en las esquinas; las pequeñas, solo su aro."""
    f, g, c = (r.adjusted(-4, -4, 4, 4), 6.0, 12.0) if grande else (r.adjusted(-2, -2, 2, 2), 3.4, 8.0)
    forma = lambda d: cartela(f, c, d)
    if estado:
        halo(p, lambda d: ruta(f.adjusted(d, d, -d, -d), 4 - d), ESM[3] if estado > 1 else ORO[2], 0.34 if estado > 1 else 0.12)
    fondo = QLinearGradient(r.topLeft(), r.bottomLeft())
    a, b = {0: ('#0F2A23', '#081A15'), 1: ('#14362D', '#0B231C'), 2: ('#0C4B39', '#083426')}[estado]
    fondo.setColorAt(0, QColor(a))
    fondo.setColorAt(1, QColor(b))
    p.setPen(NADA)
    p.setBrush(fondo)
    p.drawPath(forma(g - 0.5))
    laton(p, forma, f, g, (0, 0.5, 1)[estado])
    if grande:                                                         # las marcas, grabadas en el latón de los dos cantos largos
        p.setPen(NADA)
        p.setBrush(QColor(GRABADO) if estado < 2 else QColor('#064A35'))
        w, h, m = f.width(), f.height(), c + 9
        if w >= h:
            p.drawPath(graduada(f.x() + m, f.y() + 1.5, w - 2 * m, False, 6.0, 1.9, 5, 3.4))
            p.drawPath(graduada(f.x() + m, f.bottom() - g + 0.9, w - 2 * m, False, 6.0, 1.9, 5, 3.4))
        else:
            p.drawPath(graduada(f.x() + 1.5, f.y() + m, h - 2 * m, True, 6.0, 1.9, 5, 3.4))
            p.drawPath(graduada(f.right() - g + 0.9, f.y() + m, h - 2 * m, True, 6.0, 1.9, 5, 3.4))
        filete(p, forma, g + 3.2, 0.42 + 0.3 * (estado > 0))
        for x, y in ((f.x() + 3.6, f.y() + 3.6), (f.right() - 3.6, f.y() + 3.6), (f.right() - 3.6, f.bottom() - 3.6), (f.x() + 3.6, f.bottom() - 3.6)):
            gema(p, x, y, 2.9, GEMAS[sem % 5])


def pinta_hueco(p, r, estado, sem):
    """Lo de dentro de una tarjeta: un rebaje en la placa. Sombra arriba, luz en el canto de abajo."""
    q = lambda d: ruta(r.adjusted(d, d, -d, -d), 9 - d)
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    a, b = {0: ('#0A1E19', '#143229'), 1: ('#113028', '#1B4236'), 2: ('#0A4635', '#0D5A44')}[estado]
    k = min(0.5, 14 / max(28.0, r.height()))
    g.setColorAt(0, QColor(a))
    g.setColorAt(k, QColor(b))
    g.setColorAt(1, QColor(b))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPath(q(0))
    e = QLinearGradient(r.topLeft(), r.bottomLeft())
    e.setColorAt(0, color('#000000', 0.75))
    e.setColorAt(0.5, color(oro(30), 0.35))
    e.setColorAt(1, color(oro(66), 0.75) if estado < 2 else QColor(ESM[3]))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(e, 1.0 + 0.5 * (estado > 1)))
    p.drawPath(q(0.5))


def pinta_isla(p, r, estado):
    """El menú: un aro del astrolabio estirado."""
    f = r.adjusted(-5, -5, 5, 5)
    forma = lambda d: capsula(f, d)
    g = QLinearGradient(f.topLeft(), f.bottomLeft())
    g.setColorAt(0, QColor('#06150F'))
    g.setColorAt(1, QColor('#0E2A22'))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPath(forma(5))
    laton(p, forma, f, 5.6)
    p.setPen(NADA)
    p.setBrush(QColor(GRABADO))
    m = f.height() / 2
    for y in (f.y() + 1.3, f.bottom() - 4.8):
        p.drawPath(graduada(f.x() + m, y, f.width() - 2 * m, False, 6.0, 2.0, 5, 3.4))


def pinta_dial(p, r, n):
    """Un cuarto de esfera grabado en la placa (el adorno de la esquina)."""
    c = r.topRight()
    p.setClipPath(ruta(r, 3))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for d, a, g in ((0.96, 0.42, 0.9), (0.80, 0.30, 0.7), (0.52, 0.34, 0.8), (0.46, 0.18, 0.7)):
        p.setPen(QPen(color(ORO[2], a), g))
        p.drawEllipse(c, r.width() * d, r.width() * d)
    for i in range(0, 31):
        a = math.pi / 2 * (1 + i / 30)
        d = 0.90 if i % 5 else 0.96
        p.setPen(QPen(color(ORO[2], 0.40 if i % 5 else 0.62), 0.8))
        x, y = r.width() * math.cos(a), r.width() * math.sin(a)
        p.drawLine(QPointF(c.x() + 0.81 * x, c.y() + 0.81 * y), QPointF(c.x() + d * x, c.y() + d * y))
    p.setPen(NADA)
    p.setBrush(color(ORO[2], 0.45))
    for a in (110, 135, 160):
        x, y = c.x() + r.width() * 0.66 * math.cos(math.radians(a)), c.y() + r.width() * 0.66 * math.sin(math.radians(a))
        p.drawPolygon(rombo(x, y, 1.6 if a != 135 else 2.4, 2.6 if a != 135 else 4.0))
