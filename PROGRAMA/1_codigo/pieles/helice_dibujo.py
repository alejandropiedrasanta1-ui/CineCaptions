# CineCaptions · By Cinema Productions
# 1_codigo/pieles/helice_dibujo.py — v6.14: el material de la piel «Hélice de cine»: celuloide, fotogramas encendidos, perforaciones y letra de cartel.
"""Lo que comparten helice.py (las piezas) y helice_momentos.py (transición, golpe, cargando, logrado). Nada de aquí sabe de botones ni de tarjetas de la app."""
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QPolygonF, QRadialGradient

from pieles.base import color, mezcla, ruta
from pieles.trazos import cartel, letra

BASE, BASE2, FILO = '#17100A', '#2B1E13', '#B98A47'                    # el celuloide, algo más claro (botones) y la luz que coge en el canto
CREMA, LUZ, TINTA = '#F4E2BB', '#FFF6DF', '#1A110A'
AMAR, TEJA, VERDE, NARAN, AZUL = '#F2CF3A', '#D2451E', '#1F6B57', '#F09A2E', '#26364A'
CUADROS = (AMAR, TEJA, VERDE, CREMA, NARAN, AZUL)                      # los colores de los fotogramas del GO
LEJOS = tuple(mezcla(c, BASE, 0.5).name() for c in CUADROS)
NADA, REDONDO = Qt.PenStyle.NoPen, Qt.PenCapStyle.RoundCap


# ---------------------------------------------------------------- formas
def pinta_cartel(p, r, s, familia, w, h, tono):
    q = cartel(s, familia, w, h, *((1.5, 1.3) if familia == 'Anton' else (1.9, 0.94)))
    p.fillPath(q.translated(-q.boundingRect().topLeft()), QColor(tono))


@lru_cache(maxsize=256)
def _fila(largo, vertical, paso, a, b, radio):
    s = QPainterPath()
    s.setFillRule(Qt.FillRule.WindingFill)
    n = int((largo / 2 - a) / paso)
    for i in range(-n, n + 1):
        c = largo / 2 + i * paso
        s.addRoundedRect(QRectF(-b / 2, c - a / 2, b, a) if vertical else QRectF(c - a / 2, -b / 2, a, b), radio, radio)
    return s


def perfos(x, y, largo, vertical, paso=13.0, a=5.4, b=7.6, radio=1.8):
    """Las perforaciones a lo largo de un canto, en un solo dibujo. (x, y): el centro del principio. Ancladas al medio: al cambiar de tamaño no bailan."""
    return _fila(round(largo, 1), vertical, round(paso, 2), a, b, radio).translated(x, y)


def puntos(p, x0, x1, ys, alto, hueco, paso, corre=0.0):
    """Perforaciones muy pequeñas: una línea de trazos por canto."""
    q = QPen(p.brush(), alto, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.FlatCap)
    q.setDashPattern([hueco / alto, (paso - hueco) / alto])
    q.setDashOffset(-(corre % paso) / alto)
    p.setPen(q)
    for y in ys:
        p.drawLine(QPointF(x0, y), QPointF(x1, y))
    p.setPen(NADA)


@lru_cache(maxsize=64)
def bocados(w, h, bocado):
    return _entrada(QRectF(0, 0, w, h), bocado)


def _entrada(r, bocado):
    """Una entrada de cine: los lados cortos con mordiscos de troquel."""
    n = max(2, int(r.height() / (bocado * 2.9)))
    q = QPainterPath()
    q.addRoundedRect(r, 2.5, 2.5)
    m = QPainterPath()
    for i in range(n):
        y = r.y() + r.height() * (i + 0.5) / n
        m.addEllipse(QPointF(r.x(), y), bocado, bocado)
        m.addEllipse(QPointF(r.right(), y), bocado, bocado)
    return q.subtracted(m)


def cinta(r):
    """Cinta de cámara cortada a mano: los extremos, en sierra."""
    n = max(3, int(r.height() / 6))
    d = r.height() / n
    q = [QPointF(r.x() + (2.6 if i % 2 else 0), r.y() + i * d) for i in range(n + 1)]
    return QPolygonF(q + [QPointF(r.right() - (2.6 if i % 2 else 0), r.bottom() - i * d) for i in range(n + 1)])


# ---------------------------------------------------------------- lo que se cachea (placas)
def celuloide(p, f, radio=5.0):
    """Un trozo de película: base casi negra, un reflejo ancho que cruza y el canto cogiendo la luz de la lámpara."""
    g = QLinearGradient(f.topLeft(), QPointF(f.x() + min(f.width(), 420), f.y() + min(f.height(), 260)))
    for i, c in ((0, '#33241A'), (0.22, '#1D140D'), (0.60, BASE), (0.80, '#241910'), (1, BASE)):
        g.setColorAt(i, QColor(c))
    p.setPen(QPen(color(FILO, 0.62), 1.0))
    p.setBrush(g)
    p.drawPath(ruta(f.adjusted(0.5, 0.5, -0.5, -0.5), radio))


def ventana(p, v, estado, radio=7.0):
    """El fotograma encendido: la lámpara da más en el centro y la luz sangra un poco en la película de alrededor."""
    halo = {0: NARAN, 1: NARAN, 2: AMAR}[estado]
    p.setBrush(Qt.BrushStyle.NoBrush)
    for d, a in ((4.5, 0.10), (2.8, 0.17), (1.2, 0.34)):
        p.setPen(QPen(color(halo, a * (1 + 0.5 * estado)), d))
        p.drawPath(ruta(v, radio))
    g = QRadialGradient(QPointF(v.center().x(), v.y() + v.height() * 0.42), max(v.width(), v.height()) * 0.72)
    c = {0: ('#F9EBCB', CREMA, '#E9D2A1'), 1: ('#FFFBEF', '#FDF1D3', '#F4E2BB'), 2: ('#FFE884', AMAR, '#E8BE22')}[estado]
    for i, q in zip((0, 0.12, 0.58, 1), (c[0], mezcla(c[0], c[1], 0.12), c[1], c[2])):       # (casi llano en medio: que no se vea la punta del cono)
        g.setColorAt(i, QColor(q))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPath(ruta(v, radio))


def numero(p, x, y, n, alto=6.2, tono=NARAN, giro=0):
    """El número de cuadro impreso en el canto: ▸24A."""
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.setPen(NADA)
    p.setBrush(color(tono, 0.92))
    p.drawPolygon(QPolygonF([QPointF(0, -alto / 2), QPointF(alto * 0.8, 0), QPointF(0, alto / 2)]))
    s = letra(n, estira=0.95)
    p.translate(alto * 1.3 + s.boundingRect().width() * alto / 2, 0)
    p.scale(alto, alto)
    p.drawPath(s)
    p.restore()


def pinta_tarjeta(p, r, estado, forma, sem):
    """forma: 'h' perforaciones arriba · 'v' a los dos lados · 'm' una fila baja, a la izquierda. estado: 0 normal, 1 encima, 2 elegida."""
    if estado:                                                         # la luz que se escapa alrededor de la película
        p.setBrush(Qt.BrushStyle.NoBrush)
        for d in range(4):
            p.setPen(QPen(color(AMAR if estado > 1 else NARAN, (0.13, 0.09, 0.05, 0.03)[d] * (1.6 if estado > 1 else 0.8)), 2.4))
            p.drawPath(ruta(r.adjusted(-7 - 2 * d, -7 - 2 * d, 7 + 2 * d, 7 + 2 * d), 7 + 2 * d))
    luz = color({0: '#D8BC85', 1: LUZ, 2: AMAR}[estado])
    f = r.adjusted(-6, -6, 6, 6)
    if forma == 'h':
        celuloide(p, f)
        ventana(p, r.adjusted(0, 10, 0, -4 if r.height() > 150 else 0), estado)
        p.setPen(NADA)
        p.setBrush(luz)
        p.drawPath(perfos(f.x(), r.y() + 1.6, f.width(), False))
        if r.height() > 150 and r.width() > 200:                       # el canto de abajo, sin perforar: los números de cuadro de la película de verdad
            for i in range(int(r.width() / 190)):
                numero(p, r.x() + 16 + i * 190, r.bottom() + 1.2, '%d%s' % (sem * 7 + 4 + i // 2, 'A' if i % 2 else ''), 5.6)
    else:
        celuloide(p, f)
        d = 9 if forma == 'v' else 7
        ventana(p, r.adjusted(d, 0, -d if forma == 'v' else 0, 0), estado)
        p.setPen(NADA)
        p.setBrush(luz)
        p.drawPath(perfos(r.x() + 1.2, f.y(), f.height(), True))
        if forma == 'v':
            p.drawPath(perfos(r.right() - 1.2, f.y(), f.height(), True))


def pinta_hoja(p, r, estado, sem):
    """Lo de dentro de una tarjeta: película en hojas, con las muescas del canto que dicen a oscuras qué emulsión es."""
    s = ruta(r, 6)
    m = QPainterPath()
    if r.width() > 60 and r.height() > 30:
        for i in range(2 + sem % 2):
            x = r.right() - 16 - i * 9
            m.addEllipse(QPointF(x, r.y()), 2.9, 3.6)
    p.setPen(NADA)
    p.setBrush(QColor({0: '#E7D09C', 1: '#F0DCB0', 2: AMAR}[estado]))
    p.drawPath(s.subtracted(m))


def pinta_isla(p, r, estado):
    k = max(1.0, min(1.5, r.height() / 52))                            # (el muelle es más alto que el menú: su película, más ancha)
    f = r.adjusted(-8, -5 * k, 8, 5 * k)
    celuloide(p, f, 6)
    p.setPen(NADA)
    p.setBrush(QColor('#A58A5A'))
    for y in (r.y() + 0.2, r.bottom() - 0.2):
        p.drawPath(perfos(f.x(), y, f.width(), False, 13 * k, 5.4 * k, 5.6 * k, 1.6 * k))
