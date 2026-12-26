# CineCaptions · By Cinema Productions
# 1_codigo/pieles/helice_escena.py — v6.14: el Escenario de «Hélice de cine»: la cuenta atrás con la película enroscada, el título de cartel, la cúpula y las teclas.
"""La parte de PielHelice (helice.py) que va a lo grande en cada página. Lo quieto (el disco viejo, el título) se guarda en imágenes; la película da vueltas despacio con e.t."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient, QTransform

from pieles.base import Tinta, color, mezcla, poner_placa, ruta
from pieles.helice_dibujo import AMAR, BASE, CREMA, FILO, LUZ, NADA, NARAN, TEJA, TINTA, VERDE, pinta_isla, pinta_tarjeta
from pieles.trazos import azar, disco_horneado, marcas, renglones, rotulo

TAU = math.tau
VUELTA = (AMAR, CREMA, TEJA, AMAR, CREMA, VERDE)                       # los fotogramas del lazo, con el amarillo y el crema mandando


def _redondo(c, R):
    return QRectF(c.x() - R, c.y() - R, 2 * R, 2 * R)


def _pinta_cuenta(p, r, fondo, viejo):
    """El disco del GO, con años encima: bisel negro, papel tostado hacia el borde, marcas, motas y rayas."""
    c, R = r.center(), r.width() / 2
    p.setPen(NADA)
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    for i, q in ((0, '#6B5236'), (0.25, '#2A1D12'), (0.6, '#0E0906'), (1, '#4A3620')):
        g.setColorAt(i, QColor(q))
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R))
    p.setBrush(QColor('#0C0805'))
    p.drawEllipse(_redondo(c, R * 0.968))
    q = mezcla(fondo, '#FFFFFF', 0.45), QColor(fondo), mezcla(fondo, '#8A5A1E', 0.24), mezcla(fondo, '#5A3410', 0.52)
    g = QRadialGradient(QPointF(c.x(), c.y() - R * 0.10), R * 1.06)
    for i, k in zip((0, 0.55, 0.86, 1), q):
        g.setColorAt(i, k)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R * 0.945))
    tinta = color('#3A2714', 0.86)
    p.setBrush(tinta)
    p.drawPath(QTransform().translate(c.x(), c.y()).scale(R, R).map(marcas(60, 0.830, 0.900, 0.0072)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for d, w in ((0.79, 0.011), (0.70, 0.009)):
        p.setPen(QPen(tinta, R * w))
        p.drawEllipse(_redondo(c, R * d))
    p.setPen(QPen(color('#3A2714', 0.70), max(0.9, R * 0.007)))
    p.drawLine(QPointF(c.x() - R * 0.94, c.y()), QPointF(c.x() + R * 0.94, c.y()))
    p.drawLine(QPointF(c.x(), c.y() - R * 0.94), QPointF(c.x(), c.y() + R * 0.94))
    if viejo:
        p.setPen(NADA)
        for i in range(90):                                            # motas de la emulsión
            a, d = TAU * azar(i), R * 0.93 * math.sqrt(azar(i + 200))
            p.setBrush(color('#4A3014', 0.10 + 0.30 * azar(i + 400)))
            w = 0.6 + 2.6 * azar(i + 600) ** 3
            p.drawEllipse(QPointF(c.x() + d * math.cos(a), c.y() + d * math.sin(a)), w, w * (0.4 + 0.6 * azar(i + 800)))
        for i in range(9):
            a, d = TAU * azar(i + 31), R * (0.25 + 0.6 * azar(i + 51))
            x, y = c.x() + d * math.cos(a), c.y() + d * math.sin(a)
            p.setPen(QPen(color('#FFFBEA', 0.45), 0.8))
            p.drawLine(QPointF(x, y), QPointF(x + 2 * azar(i + 7), y + R * (0.05 + 0.16 * azar(i + 71))))
    p.setPen(QPen(color('#FFE9B8', 0.55), max(1.0, R * 0.006)))        # el filo del bisel cogiendo la luz
    p.drawArc(_redondo(c, R * 0.985), 70 * 16, 100 * 16)


def hornear(carpeta, lado=1000):
    """Herramienta: vuelve a sacar la imagen del disco viejo si se toca _pinta_cuenta."""
    im = QImage(lado, lado, QImage.Format.Format_RGB32)
    im.fill(QColor('#2A1D12'))
    p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    p.scale(lado / 548, lado / 548)
    _pinta_cuenta(p, QRectF(0, 0, 548, 548), CREMA, True)
    p.end()
    im.save(str(carpeta) + '/helice_cuenta.jpg', 'JPG', 90)


def _sitio(R, ancho, alza):
    """Un punto de la banda de película (un cilindro inclinado): a, el ángulo alrededor del disco; s, de canto a canto (-1 a 1)."""
    k = ancho / 2 * math.sqrt(1 - alza * alza)
    P = lambda a, s: QPointF(R * math.cos(a), R * alza * math.sin(a) + s * k)
    return P, lambda a, b, s, m: [P(a + (b - a) * i / m, s) for i in range(m + 1)]


def _banda(p, c, R, ancho, ladeo, delante, alza=0.30):
    """Lo quieto de media vuelta de película: su sombra sobre el disco, el celuloide y los dos cantos cogiendo la luz."""
    P, arco = _sitio(R, ancho, alza)
    a0, a1 = (0.0, math.pi) if delante else (math.pi, TAU)
    p.save()
    p.translate(c)
    p.rotate(ladeo)
    p.setPen(NADA)
    b = QPolygonF(arco(a0, a1, -1, 60) + arco(a1, a0, 1, 60))
    if delante:
        for d, a in ((0.17, 0.16), (0.08, 0.22)):
            p.setBrush(color('#1A0F05', a))
            p.drawPolygon(b.translated(0, ancho * d))
    p.setBrush(QColor(BASE if delante else '#0F0A06'))
    p.drawPolygon(b)
    if not delante:
        p.setBrush(QColor('#6B5332'))
        for i in range(36):
            a, b = a0 + math.pi * (i + 0.28) / 36, a0 + math.pi * (i + 0.72) / 36
            for s in (-0.93, 0.76):
                p.drawPolygon(QPolygonF([P(a, s), P(b, s), P(b, s + 0.17), P(a, s + 0.17)]))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(color(FILO, 0.95 if delante else 0.45), 1.1))
    for s in (-1, 1):
        p.drawPolyline(QPolygonF(arco(a0, a1, s, 60)))
    p.restore()


def _pasan(p, c, R, ancho, ladeo, fase, delante, n=18, alza=0.30):
    """Lo que se mueve: los fotogramas de esa media vuelta y sus perforaciones."""
    P, arco = _sitio(R, ancho, alza)
    k, paso, m0 = ancho / 2 * math.sqrt(1 - alza * alza), TAU / n, 0.0 if delante else math.pi
    p.save()
    p.translate(c)
    p.rotate(ladeo)
    p.setPen(NADA)
    if not delante:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)       # (en la sombra de detrás no se nota)
    perf = QPainterPath()
    perf.setFillRule(Qt.FillRule.WindingFill)
    i = math.floor((m0 - fase) / paso)
    while fase + i * paso < m0 + math.pi:
        ini = fase + i * paso
        a, b = max(m0, ini + paso * 0.05), min(m0 + math.pi, ini + paso * 0.95)
        if b - a > 0.012:
            m, tono = (a + b) / 2, VUELTA[i % 6]
            luz = abs(math.sin(m))                                     # de cara se ve encendido; en los lados, de canto, se apaga
            p.setBrush(mezcla('#7A3E0E', tono, 0.57 + 0.43 * luz) if delante else mezcla('#1A0D05', mezcla(tono, NARAN, 0.35), 0.30 + 0.24 * luz))
            p.drawPolygon(QPolygonF(arco(a, b, -0.66, 2) + arco(b, a, 0.66, 2)))
            if delante and b - a > paso * 0.7:                         # el disco de luz de cada fotograma
                p.setBrush(color(LUZ if tono != CREMA else AMAR, 0.45 + 0.5 * luz))
                p.drawEllipse(P(m, 0), max(0.5, R * luz * paso * 0.27), k * 0.40)
        for j in range(4) if delante else ():                          # (las de detrás, en la sombra, van fijas en la banda)
            a, b = ini + paso * (j + 0.28) / 4, ini + paso * (j + 0.72) / 4
            if a > m0 and b < m0 + math.pi:
                x0, x1, y0, y1 = R * math.cos(a), R * math.cos(b), R * alza * math.sin(a), R * alza * math.sin(b)
                for s in (-0.93 * k, 0.76 * k):
                    perf.addPolygon(QPolygonF([QPointF(x0, y0 + s), QPointF(x1, y1 + s), QPointF(x1, y1 + s + 0.17 * k), QPointF(x0, y0 + s + 0.17 * k)]))
        i += 1
    p.setBrush(QColor('#F6DFAE'))
    p.drawPath(perf)
    p.restore()


LAZOS = ((-22, 0.592, 0.055, 0.0), (25, 0.572, -0.042, 0.2))          # ladeo, radio, vueltas por segundo (en radianes) y por dónde empieza


def _pinta_detras(p, r, d):
    for ladeo, k, _, _ in LAZOS:
        _banda(p, r.center(), d * k, d * 0.138, ladeo, False)


def _pinta_disco(p, r, d):
    c, R = r.center(), d * 0.485
    g = QRadialGradient(c, R * 1.22)                                   # la lámpara que se escapa por detrás
    for i, a in ((0.70, 0.55), (0.86, 0.26), (1.0, 0.0)):
        g.setColorAt(i, color(NARAN, a))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R * 1.22))
    if not disco_horneado(p, c, R, 'helice_cuenta'):
        _pinta_cuenta(p, _redondo(c, R), CREMA, True)
    for ladeo, k, _, _ in reversed(LAZOS):
        _banda(p, r.center(), d * k, d * 0.138, ladeo, True)


def _pinta_titulo(p, r, texto, familia):
    """Título de cartel: la letra estrecha de las cifras del GO, a lo alto y a lo ancho; crema, con la segunda tinta corrida y un contorno de celuloide que la separa de
    cualquier video."""
    a = r.height() / 1.62                                              # (la placa trae aire de más alrededor)
    q = rotulo(texto, familia, a * 0.94, r.width() - 60, 1.14 if familia == 'Anton' else 0.80).translated(r.center())
    junta = lambda t, w: QPen(QColor(t), a * w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    for x, y, t, w in ((0.022, 0.040, BASE, 0.225), (0.032, 0.050, TEJA, 0.050)):
        p.setPen(junta(t, w))
        p.setBrush(QColor(t))
        p.drawPath(q.translated(a * x, a * y))
    p.setPen(junta(BASE, 0.050))
    p.drawPath(q)
    b = q.boundingRect()
    g = QLinearGradient(b.topLeft(), b.bottomLeft())
    for i, t in ((0, '#FFFBEF'), (0.55, '#FFF0C9'), (1, '#F3CF6A')):
        g.setColorAt(i, QColor(t))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPath(q)


def _pinta_tecla(p, r, estado):
    """Una cuenta atrás de bolsillo: papel crema con sus marcas; encendida, amarilla."""
    c, R = r.center(), r.width() / 2
    p.setPen(NADA)
    if estado:
        for d, a in ((5.5, 0.08), (3.6, 0.13), (1.8, 0.24)):
            p.setBrush(color(NARAN if estado == 1 else AMAR, a))
            p.drawEllipse(_redondo(c, R + d))
    p.setBrush(color('#000000', 0.45))
    p.drawEllipse(_redondo(c + QPointF(0, R * 0.09), R))
    p.setBrush(QColor('#0C0805'))
    p.drawEllipse(_redondo(c, R))
    p.setPen(QPen(color(FILO, 0.8), 1.0))
    p.drawEllipse(_redondo(c, R - 0.8))
    fondo = {0: CREMA, 1: '#FFF3D6', 2: AMAR}[estado]
    g = QRadialGradient(QPointF(c.x(), c.y() - R * 0.15), R)
    g.setColorAt(0, mezcla(fondo, '#FFFFFF', 0.35))
    g.setColorAt(0.7, QColor(fondo))
    g.setColorAt(1, mezcla(fondo, '#7A4C14', 0.30))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R * 0.90))
    if R > 17:
        p.setBrush(color('#3A2714', 0.75))
        p.drawPath(QTransform().translate(c.x(), c.y()).scale(R, R).map(marcas(24 if R < 40 else 36, 0.75, 0.83, 0.014)))


def _pinta_cupula(p, r, estado):
    """estado: 0 normal, 1 encendida, 2 apagada."""
    c, R = r.center(), r.width() / 2
    p.setPen(NADA)
    for d, a in ((12, 0.05), (9, 0.07), (6, 0.09), (3, 0.14)):         # el resplandor
        p.setBrush(color(NARAN, a * (0, 2.0, 0)[estado] if estado else a))
        p.drawEllipse(_redondo(c, R + d))
    p.setBrush(QColor(BASE))
    p.drawEllipse(_redondo(c, R))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(color(FILO, 0.9), 1.3))
    p.drawEllipse(_redondo(c, R - 0.8))
    _pinta_cuenta(p, _redondo(c, R * 0.835), (AMAR, '#FFE36B', '#A5956C')[estado], False)


class EscenaHelice:
    def pedestal(self, p, r, e):
        """La cuenta atrás del proyector, viva: la aguja barre despacio y dos lazos de película dan vueltas a su alrededor."""
        d, t = 4 * round(r.width() / 4), e.t                           # (de cuatro en cuatro: al mover la ventana no se rehace a cada píxel)
        q = QRectF(round(r.center().x()) - d * 0.65, round(r.center().y()) - d * 0.65, d * 1.3, d * 1.3)
        c = q.center()
        poner_placa(p, q, _pinta_detras, d)
        for ladeo, k, v, ini in LAZOS:
            _pasan(p, c, d * k, d * 0.138, ladeo, ini + v * t, False)
        poner_placa(p, q, _pinta_disco, d)
        a, R = TAU * (t * 0.05 % 1.0), d * 0.485 * 0.93
        p.save()                                                       # la aguja, por debajo de la película
        p.setClipRect(QRectF(q.x(), q.y(), q.width(), q.height()), Qt.ClipOperation.IntersectClip)
        p.setPen(QPen(QColor(TEJA), d * 0.008))
        if math.cos(a) > 0.55:                                         # (solo asoma arriba: abajo la tapan los lazos)
            p.drawLine(QPointF(c.x() + R * 0.72 * math.sin(a), c.y() - R * 0.72 * math.cos(a)), QPointF(c.x() + R * math.sin(a), c.y() - R * math.cos(a)))
        p.restore()
        for ladeo, k, v, ini in reversed(LAZOS):
            _pasan(p, c, d * k, d * 0.138, ladeo, ini + v * t, True)

    def carta(self, p, r, e):
        self._capas(p, r, e, pinta_tarjeta, 'v', e.semilla % 5)
        return Tinta(self.texto)

    AIRE_NOMBRE = (0, 11, 3)                                           # (las perforaciones, a los lados)

    def hueco_carta(self, r):
        pie = max(32.0, r.height() * 0.15)
        return QRectF(r.x() + 7, r.y() + 2, r.width() - 14, r.height() - pie - 1)

    def cupula(self, p, r, e, lineas, fuente):
        """El GO en pequeño con la lámpara a tope: disco amarillo dentro de un aro de película que rueda."""
        c, R, hi = QPointF(round(r.center().x()), round(r.center().y())), 2 * round(r.width() / 4), max(e.encima, e.elegido) if e.activo else 0.0
        q, o = QRectF(c.x() - R, c.y() - R, 2 * R, 2 * R), p.opacity()
        for estado, k in ((0 if e.activo else 2, 1.0), (1, hi)):
            if k > 0.01:
                p.setOpacity(o * k)
                poner_placa(p, q, _pinta_cupula, estado)
        p.setOpacity(o)
        p.setPen(NADA)
        p.setBrush(mezcla('#E9CC8E', LUZ, hi) if e.activo else QColor('#8C7A52'))
        p.drawPath(QTransform().translate(c.x(), c.y()).rotate(e.t * 7).scale(R, R).map(marcas(34, 0.875, 0.955, 0.030)))
        if e.activo:
            a = TAU * (e.t * 0.12 % 1.0)
            p.setPen(QPen(color(TEJA, 0.9), R * 0.022))
            p.drawLine(QPointF(c.x() + R * 0.60 * math.sin(a), c.y() - R * 0.60 * math.cos(a)), QPointF(c.x() + R * 0.78 * math.sin(a), c.y() - R * 0.78 * math.cos(a)))
        if e.pulsado > 0.01:
            p.setPen(NADA)
            p.setBrush(color('#5A3A00', 0.22 * e.pulsado))
            p.drawEllipse(_redondo(c, R * 0.79))
        renglones(p, c + QPointF(0, 2 * e.pulsado), R * 1.20, R * 0.96, lineas, fuente, QColor(TINTA), None, 1.6)

    def tecla(self, p, r, e):
        dn = 1.6 * e.pulsado
        self._capas(p, r.translated(0, dn), e, _pinta_tecla)
        return Tinta(TINTA, 0.0, dn)

    def muelle(self, p, r, e):
        self._capas(p, r, type(e)(), pinta_isla)
        return Tinta(LUZ)

    # ---- las pequeñas que vinieron con él
    def redonda(self, p, r, e):
        """La casilla redonda: el punto de lápiz graso."""
        p.setPen(QPen(QColor('#3A2A1B'), 1.8))
        p.setBrush(mezcla('#FFF7E3', '#FFFFFF', e.encima))
        p.drawEllipse(r.adjusted(1, 1, -1, -1))
        if e.elegido > 0.01:
            p.setPen(NADA)
            p.setBrush(QColor('#C4310F'))
            d = r.width() * 0.28 * e.elegido
            p.drawEllipse(r.center(), d, d * 0.94)

    def riel(self, p, r, e):
        """Un selector: la tira sin luz sobre la que se enciende un fotograma."""
        p.setPen(QPen(color(FILO, 0.6), 1.0))
        p.setBrush(QColor(BASE))
        p.drawPath(ruta(r.adjusted(0.5, 0.5, -0.5, -0.5), 6))
        return Tinta('#DCC79C')

    def opcion(self, p, r, e):
        p.setPen(NADA)
        if e.elegido > 0.01 or e.encima > 0.01:
            p.setBrush(mezcla(color('#C9A45C', 0.38 * e.encima), color(AMAR), e.elegido))
            p.drawPath(ruta(r, 5))
        return Tinta(TINTA if e.activo else '#73603F')

    def titulo(self, p, r, texto, fuente, e):
        a = round(r.height() * 0.31)
        poner_placa(p, QRectF(round(r.x()) - 30, round(r.y()) - a, r.width() + 60, r.height() + 2 * a), _pinta_titulo, texto, fuente.family())
