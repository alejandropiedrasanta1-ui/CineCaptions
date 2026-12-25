# CineCaptions · By Cinema Productions
# 1_codigo/pieles/astrolabio.py — v6.14: la piel de «Astrolabio vivo»: instrumento de joyero, latón torneado y grabado con esmalte esmeralda encendido. Ver base.py.
"""
Cada pieza es algo que un relojero sabría hacer: las tarjetas son placas de esquinas mordidas con su aro graduado; el botón principal, un cabujón de esmalte bajo cristal; el
interruptor, un sol que releva a la luna; el deslizador, una alidada sobre su escala. Encendido = esmalte con luz dentro; latón macizo = lo conseguido; rubí = peligro.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QPolygonF, QRadialGradient

from pieles.astrolabio_dibujo import (ESM, GEMAS, GRABADO, HUESO, NADA, NOCHE, ORO, PANEL, REDONDO, capsula, cartela, cristal, esmalte, gema, graduada, guilloche, halo, laton,
                                      oro, pinta_dial, pinta_hueco, pinta_isla, pinta_tarjeta, rombo)
from pieles.astrolabio_escena import EscenaAstrolabio
from pieles.astrolabio_momentos import MomentosAstrolabio
from pieles.base import MARGEN, Piel, Tinta, color, mezcla, placa, poner_placa, ruta
from pieles.trazos import salta, tramo

RUBI = ('#3E060D', '#8E1424', '#C02638')
PIZARRA = ('#0E211C', '#16342B', '#28594A')
APAGADO = ('#17241F', '#1E2E28', '#24372F')


class PielAstrolabio(EscenaAstrolabio, MomentosAstrolabio, Piel):
    PANEL, PANEL2, TEXTO, TEXTO2 = PANEL, '#143229', '#EFFAF3', '#A3C7B8'
    RADIO, RADIO_BOTON = 12.0, 999.0

    # ---- superficies
    def _capas(self, p, r, e, pinta, *datos):
        """La pieza en reposo y, encima, la encendida con la fuerza que toque: dos imágenes por tamaño y nada que recalcular al pasar el ratón."""
        dpr = round(p.device().devicePixelRatioF(), 2)
        q = QPointF(round((r.x() - MARGEN) * dpr) / dpr, round((r.y() - MARGEN) * dpr) / dpr)
        o = p.opacity()
        for estado, k in ((0, 1.0), (1, e.encima * (1 - e.elegido)), (2, e.elegido)):
            if k > 0.01 and not (estado == 0 and e.elegido > 0.99):
                p.setOpacity(o * k)
                p.drawImage(q, placa(pinta, round(r.width()), round(r.height()), dpr, estado, *datos))
        p.setOpacity(o)

    def tarjeta(self, p, r, e):
        if e.nivel > 1:
            self._capas(p, r, e, pinta_hueco, 0)
        else:
            self._capas(p, r, e, pinta_tarjeta, r.width() >= 220 and r.height() >= 104, 0)
        return Tinta(self.texto)

    def dialogo(self, p, r, e):
        self._capas(p, r, e, pinta_tarjeta, True, 0)
        return Tinta(self.texto)

    def recorte_video(self, r):
        return cartela(r, 9.0, 1.0)

    def marco_video(self, p, r, e):
        """El vídeo, montado en su aro; el elegido, con el esmalte encendido alrededor y una gema arriba."""
        self._capas(p, r, e, _pinta_marco, 0)

    # ---- controles
    def boton(self, p, r, e):
        t, on, hi, dn = e.tipo or 'neutro', e.activo, e.encima if e.activo else 0.0, e.pulsado if e.activo else 0.0
        if t == 'fantasma':                                            # solo la letra y una regla grabada debajo; el ratón la alarga y enciende el fondo
            p.setPen(QPen(color(ORO[2], 0.55 * hi), 1.0) if hi > 0.01 else NADA)
            p.setBrush(mezcla(color(NOCHE, 0.42), color(ESM[1], 0.84), 0.75 * hi + 0.25 * dn))
            p.drawPath(ruta(r.adjusted(0.5, 0.5, -0.5, -0.5), 999))
            w = min(r.width() - r.height(), 34 + 30 * hi)
            if w > 12:
                p.setPen(NADA)
                p.setBrush(color(ORO[2] if on else '#6E6A58', 0.62 + 0.38 * hi))
                p.drawPath(graduada(r.center().x() - w / 2, r.bottom() - 6.4, w, False, 4.0, 1.6, 4, 3.2))
            return Tinta('#F3E3BE' if on else '#8FA39A', 0, dn)
        o = p.opacity()
        for estado, k in ((0, 1.0), (1, hi * (1 - dn)), (2, dn)) if on else ((3, 1.0),):
            if k > 0.01:
                p.setOpacity(o * k)
                poner_placa(p, r, _pinta_boton, t, estado)
        p.setOpacity(o)
        if not on:
            return Tinta('#101814' if t == 'exito' else '#9DB0A7')
        return Tinta({'exito': '#1D1004', 'neutro': '#EFE6CC'}.get(t, '#FFFFFF'), 0, 1.2 * dn)

    def chip(self, p, r, e):
        """Una chapa con su rombo: hueco, o encendido."""
        self._capas(p, r, e, _pinta_chip, e.activo)
        return Tinta('#FFFFFF' if e.elegido > 0.5 else '#E9EDDD' if e.activo else '#9DB0A7', 2.5 if r.width() > 56 else 0)

    def interruptor(self, p, r, e):
        """De noche, la luna; al encender, el sol le quita la sombra, saca los rayos y el cielo se vuelve esmalte."""
        k, h = max(0.0, min(1.0, e.elegido)), r.height()
        d = h - 9
        c = QPointF(r.x() + 4.5 + d / 2 + (r.width() - d - 9) * k, r.center().y())
        o = p.opacity()
        for on, a in ((False, 1.0), (True, k)):
            if a > 0.01:
                p.setOpacity(o * a)
                poner_placa(p, r, _pinta_cielo, on, e.activo)
        p.setOpacity(o)
        if e.encima > 0.01:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color(ORO[4], 0.8 * e.encima), 1.0))
            p.drawPath(capsula(r, 0.8))
        if k > 0.05:                                                   # los rayos
            p.setPen(QPen(color(ORO[3], k), 1.5, Qt.PenStyle.SolidLine, REDONDO))
            for i in range(10):
                a = math.tau * i / 10 + 1.6 * k
                u, v = d * 0.44, d * (0.44 + 0.13 * k)
                p.drawLine(QPointF(c.x() + u * math.cos(a), c.y() + u * math.sin(a)), QPointF(c.x() + v * math.cos(a), c.y() + v * math.sin(a)))
        a = d / 2 * (1 - 0.24 * k)
        g = QRadialGradient(QPointF(c.x() - a * 0.4, c.y() - a * 0.5), a * 1.9)
        g.setColorAt(0, mezcla('#FFFFFF', '#FFF6D8', k))
        g.setColorAt(1, mezcla('#9FB6B0', ORO[2], k))
        p.setPen(NADA)
        p.setBrush(g)
        disco = QPainterPath()
        disco.addEllipse(c, a, a)
        if k < 0.98:                                                   # la sombra que hace el cuarto creciente
            s = QPainterPath()
            s.addEllipse(QPointF(c.x() + a * (0.55 + 1.6 * k), c.y() - a * (0.22 + 0.6 * k)), a * 0.86, a * 0.86)
            p.setBrush(color('#3B5A5C', 1 - k))
            p.drawPath(disco)
            p.setBrush(g)
            disco = disco.subtracted(s)
        p.drawPath(disco)

    def deslizador(self, p, r, e, v):
        """Una alidada: el tirador corre por la ranura y su punta señala la escala grabada."""
        y, x = r.center().y() - 3.5, r.x() + r.width() * v
        self._ranura(p, QRectF(r.x(), y - 3.5, r.width(), 7), v)
        n = 20 if r.width() > 130 else 10
        esc, luz = QPainterPath(), QPainterPath()
        for i in range(n + 1):
            q = r.x() + 4 + (r.width() - 8) * i / n
            (luz if q <= x else esc).addRect(QRectF(q - 0.5, y + 7.0, 1.0, 5.0 if i % 5 == 0 else 3.0))
        p.setPen(NADA)
        p.setBrush(color(ORO[2], 0.55))
        p.drawPath(esc)
        p.setBrush(QColor(ORO[3]))
        p.drawPath(luz)
        a = 8.6 + 0.9 * e.encima
        p.setBrush(oro(70))
        p.drawPolygon(QPolygonF([QPointF(x - 3.6, y + a - 1.6), QPointF(x + 3.6, y + a - 1.6), QPointF(x, y + a + 4.6)]))
        g = QLinearGradient(QPointF(x - a, y - a), QPointF(x + a, y + a))
        for i, m in ((0, 98), (0.45, 62), (1, 18)):
            g.setColorAt(i, oro(m))
        p.setPen(QPen(color('#120A03', 0.9), 1.0))
        p.setBrush(g)
        p.drawEllipse(QPointF(x, y), a, a)
        g.setColorAt(0, oro(20))
        g.setColorAt(1, oro(92))
        p.setPen(NADA)
        p.setBrush(g)
        p.drawEllipse(QPointF(x, y), a * 0.66, a * 0.66)
        gema(p, x, y, a * 0.36, ESM[3] if e.activo else '#5D6F67')

    def _ranura(self, p, r, v, de_pie=False):
        q = ruta(r, 99)
        p.setPen(QPen(color(oro(46), 0.9), 1.0))
        p.setBrush(QColor('#04100C'))
        p.drawPath(q)
        if v <= 0:
            return
        d = min(2.0, min(r.width(), r.height()) * 0.24)
        s = r.adjusted(d, d, -d, -d)
        if de_pie:
            s.setHeight(max(s.width(), s.height() * v))
        else:
            s.setWidth(max(s.height(), s.width() * v))
        g = QLinearGradient(s.topLeft(), s.topRight() if de_pie else s.bottomLeft())
        g.setColorAt(0, QColor('#8CFFD6'))
        g.setColorAt(0.45, QColor(ESM[3]))
        g.setColorAt(1, QColor('#0F8F66'))
        p.setPen(NADA)
        p.setBrush(g)
        p.drawPath(ruta(s, 99))

    def barra(self, p, r, v):
        v = max(0.0, min(1.0, v))
        self._ranura(p, r, v, r.width() < r.height())
        if r.width() > 60 and 0.02 < v < 0.995 and r.height() > 6:      # la punta: un filete de latón, como el índice de un reloj
            x, h = r.x() + r.width() * v, r.height()
            p.setPen(QPen(color('#120A03', 0.9), 0.8))
            p.setBrush(oro(88))
            p.drawPath(ruta(QRectF(x - 2.2, r.y() - 1.6, 4.4, h + 3.2), 1.6))

    def campo(self, p, r, e):
        """Un rebaje en la placa, con su aro; al escribir se enciende el esmalte del borde."""
        o = p.opacity()
        for foco, k in ((False, 1.0), (True, e.foco)):
            if k > 0.01:
                p.setOpacity(o * k)
                poner_placa(p, r, _pinta_campo, foco, e.activo)
        p.setOpacity(o)
        return Tinta('#EFFAF3' if e.activo else '#8FA39A')

    def casilla(self, p, r, e):
        """Un engaste ochavado: vacío o con su esmeralda tallada."""
        k = max(0.0, min(1.0, e.elegido))
        if k in (0.0, 1.0):
            poner_placa(p, r, _pinta_casilla, k, e.encima > 0.5)
        else:
            _pinta_casilla(p, r, k, e.encima > 0.5)

    # ---- navegación
    def isla(self, p, r, e):
        self._capas(p, r, type(e)(), pinta_isla)
        return Tinta('#E9EFE2')

    def isla_activa(self, p, r, e):
        poner_placa(p, r, _pinta_boton, 'pagina', 0)
        return Tinta('#FFFFFF')

    def pestana_activa(self, p, r, e):
        """El índice: la escala bajo la palabra y, en medio, la punta con su gema."""
        k, x, y = e.elegido or 1.0, r.center().x(), r.bottom() - 2.5
        g = QLinearGradient(QPointF(x, r.y()), QPointF(x, y))
        g.setColorAt(0, color(ESM[1], 0.80 * k))
        g.setColorAt(1, color(ESM[1], 0.95 * k))
        p.setPen(NADA)
        p.setBrush(g)
        p.drawPath(ruta(r.adjusted(0, 0, 0, -2), 9))
        w = r.width() * (0.4 + 0.6 * k)
        g = QLinearGradient(QPointF(x - w / 2, y), QPointF(x + w / 2, y))
        for i, n, a in ((0, 40, 0.0), (0.15, 60, 1), (0.40, 96, 1), (0.85, 56, 1), (1, 30, 0.0)):
            g.setColorAt(i, color(oro(n), a * k))
        p.setBrush(g)
        p.drawRect(QRectF(x - w / 2, y - 1.2, w, 2.4))
        p.drawPath(graduada(x - w / 2, y - 4.2, w, False, 6.0, 1.8, 5, 1.8))
        gema(p, x, y, 2.7, ESM[3])
        return Tinta('#FFFFFF', 0, -1.5)

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        """Una rueda de corona, de dientes finos, con el esmalte de una de las gemas dentro."""
        poner_placa(p, r, _pinta_rueda, 0, e.elegido > 0.5)
        return Tinta('#FFFFFF' if e.elegido > 0.5 else HUESO)

    def separador(self, p, r):
        """Una raya de buril con su rombo."""
        y, x = r.center().y(), r.center().x()
        for d, c, a in ((-0.5, '#020A08', 0.9), (0.6, ORO[2], 0.50)):
            for x0, x1 in ((r.x(), x - 7), (r.right(), x + 7)):
                g = QLinearGradient(QPointF(x0, y), QPointF(x1, y))
                g.setColorAt(0, color(c, 0))
                g.setColorAt(0.25, color(c, a))
                g.setColorAt(1, color(c, a))
                p.fillRect(QRectF(min(x0, x1), y + d - 0.5, abs(x1 - x0), 1.0), g)
        p.setPen(NADA)
        p.setBrush(oro(66))
        p.drawPolygon(rombo(x, y, 3.6, 2.4))

    def adorno(self, p, r, e):
        d = min(62.0, r.width() * 0.3, r.height() * 0.4)
        if d > 26:
            poner_placa(p, QRectF(r.right() - d - 2, r.y() + 2, round(d), round(d)), pinta_dial, 0)


def _pinta_rueda(p, r, sem, on):
    c, R = r.center(), min(r.width(), r.height()) / 2
    n = 40 if R > 15 else 24
    s = QPainterPath()
    pts = []
    for i in range(n * 4):
        a = math.tau * (i + 0.5) / (n * 4)
        d = R if i % 4 in (1, 2) else R * 0.915
        pts.append(QPointF(c.x() + d * math.cos(a), c.y() + d * math.sin(a)))
    s.addPolygon(QPolygonF(pts))
    s.closeSubpath()
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    for i, v in ((0, 92), (0.30, 74), (0.55, 40), (0.80, 28), (1, 56)):
        g.setColorAt(i, oro(v))
    p.setPen(QPen(color('#120A03', 0.8), 0.7))
    p.setBrush(g)
    p.drawPath(s)
    aro = lambda d: ruta(QRectF(c.x() - d, c.y() - d, 2 * d, 2 * d), 999)
    p.setPen(QPen(color(GRABADO, 0.7), 0.9))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(aro(R * 0.84))
    h = QRadialGradient(QPointF(c.x() + R * 0.18, c.y() + R * 0.34), R * 1.0)
    t = GEMAS[sem]
    h.setColorAt(0, mezcla(t, NOCHE, 0.34 if on else 0.52))
    h.setColorAt(1, mezcla(t, NOCHE, 0.70 if on else 0.82))
    p.setPen(QPen(QColor('#150B04'), 1.2))
    p.setBrush(h)
    p.drawPath(aro(R * 0.74))
    cristal(p, QRectF(c.x() - R * 0.74, c.y() - R * 0.74, R * 1.48, R * 1.48), 2.0, 0.75)


# ---------------------------------------------------------------- las piezas cacheadas
def _pinta_boton(p, r, tipo, estado):
    """tipo: 'primario', 'neutro', 'exito', 'peligro' o 'pagina' (la elegida del menú). estado: 0 normal, 1 encima, 2 pulsado, 3 apagado."""
    hi, dn, on = float(estado == 1), float(estado == 2), estado != 3
    forma = lambda d: capsula(r, d)
    g = {'primario': 3.0, 'peligro': 3.0, 'pagina': 2.2}.get(tipo, 1.9) * (0.75 if r.height() < 28 else 1)
    if tipo == 'exito':                                                # latón macizo cepillado: lo conseguido
        v = QLinearGradient(r.topLeft(), r.bottomRight())
        for i, n in ((0, 78), (0.18, 88), (0.42, 68), (0.66, 78), (0.80, 86), (1, 62)):
            c = oro(n + 5 * hi - 8 * dn)
            v.setColorAt(i, c if on else mezcla(c, '#4F5A50', 0.62))
        p.setPen(NADA)
        p.setBrush(v)
        p.drawPath(forma(g))
        laton(p, forma, r, g, hi, not on)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color(GRABADO, 0.55), 0.9))
        p.drawPath(forma(g + 2.6))
        return
    viva = '#FF5A6E' if tipo == 'peligro' else ESM[3]
    if tipo == 'pagina':
        halo(p, lambda d: ruta(r.adjusted(d, d, -d, -d), 999), viva, 0.24, 3, 1.8)
    elif hi and tipo != 'neutro':
        halo(p, lambda d: ruta(r.adjusted(d, d, -d, -d), 999), viva, 0.32)
    tonos = APAGADO if not on else RUBI if tipo == 'peligro' else PIZARRA if tipo == 'neutro' else ESM[:3]
    esmalte(p, forma(g - 0.4), r, tonos, 0.20 * hi + 0.12 * (tipo == 'pagina') + 0.7 * hi * (tipo == 'neutro'), dn)
    if on and tipo != 'neutro' and r.width() > 64:                     # la luz de dentro se junta en las puntas, lejos de la letra; debajo, el torneado
        v = QLinearGradient(r.topLeft(), r.topRight())
        k = min(0.13, r.height() * 0.34 / r.width())
        for i, a in ((0, 0.62), (k, 0.0), (1 - k, 0.0), (1, 0.52)):
            v.setColorAt(i, color(viva, a * (1 - 0.6 * dn)))
        p.setBrush(v)
        p.drawPath(forma(g - 0.4))
        guilloche(p, r.adjusted(g, g, -g, -g), ESM[4] if tipo != 'peligro' else '#FFB3BC', 0.24 + 0.10 * hi)
    laton(p, forma, r, g, hi, not on)
    if tipo != 'neutro':
        cristal(p, r, g + 1.7, (1 - 0.6 * dn) if on else 0.18)


def _pinta_chip(p, r, estado, activo):
    k, forma = float(estado == 2), lambda d: capsula(r, d)
    esmalte(p, forma(1), r, APAGADO if not activo else ESM[:3] if k else PIZARRA, 0.6 * (estado == 1))
    laton(p, forma, r, 2.1 if k else 1.4, float(estado > 0), not activo)
    if r.width() > 56:
        x, y, a = r.x() + r.height() * 0.42, r.center().y(), 2.6 + 0.8 * k
        p.setPen(QPen(QColor(ESM[4] if k else ORO[2]), 1.0))
        p.setBrush(QColor(ESM[4]) if k else Qt.BrushStyle.NoBrush)
        p.drawPolygon(rombo(x, y, a, a * 1.3))


def _pinta_marco(p, r, estado, sem):
    f = r.adjusted(-3, -3, 3, 3)
    forma = lambda d: cartela(f, 10.0, d)
    if estado:
        halo(p, lambda d: ruta(f.adjusted(d, d, -d, -d), 4 - d), ESM[3], 0.40 if estado > 1 else 0.16)
    laton(p, forma, f, 4.6, estado / 2)
    if estado > 1:
        p.setPen(QPen(QColor(ESM[3]), 1.8))
        p.drawPath(forma(5.4))
    p.setPen(NADA)
    p.setBrush(QColor(GRABADO))
    w, h = f.width(), f.height()
    for a in (1.1, (w if h > w else h) - 3.7):
        p.drawPath(graduada(f.x() + a, f.y() + 18, h - 36, True, 6.0, 1.5, 5, 2.6) if h > w else graduada(f.x() + 18, f.y() + a, w - 36, False, 6.0, 1.5, 5, 2.6))
    gema(p, r.center().x(), f.y() + 2.4, 3.3 if estado > 1 else 2.4, GEMAS[0 if estado > 1 else sem])


def _pinta_cielo(p, r, dia, activo):
    """La pista del interruptor: la noche con sus estrellas, o el esmalte encendido."""
    forma = lambda d: capsula(r, d)
    esmalte(p, forma(1), r, APAGADO if not activo else ESM[:3] if dia else ('#07151C', '#0B2230', '#10303C'), 0.6 * dia)
    p.setPen(NADA)
    if not dia:
        p.setBrush(color(HUESO, 0.85 if activo else 0.4))
        for x, y, a in ((0.60, 0.32, 0.9), (0.76, 0.60, 1.2), (0.86, 0.34, 0.7)):
            p.drawEllipse(QPointF(r.x() + r.width() * x, r.y() + r.height() * y), a, a)
    laton(p, forma, r, 1.9, 0.6 * dia, not activo)


def _pinta_campo(p, r, foco, activo):
    q = lambda d: ruta(r.adjusted(d, d, -d, -d), 10 - d)
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    for i, c, a in ((0, '#030D0A', '#101C18'), (0.35, '#08201A', '#15241F'), (1, '#0A261E', '#15241F')):
        g.setColorAt(i, QColor(c if activo else a))
    if foco:
        halo(p, q, ESM[3], 0.34, 3)
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPath(q(1))
    laton(p, q, r, 2.1 if foco else 1.6, float(foco), not activo)
    if foco:
        p.setPen(QPen(QColor(ESM[3]), 1.3))
        p.drawPath(q(2.9))


def _pinta_casilla(p, r, k, encima):
    c, w = r.center(), r.width() / 2
    ocho = lambda a: [QPointF(c.x() + a * math.cos(math.pi * (i + 0.5) / 4), c.y() + a * math.sin(math.pi * (i + 0.5) / 4)) for i in range(8)]

    def forma(d):
        s = QPainterPath()
        s.addPolygon(QPolygonF(ocho(w * 1.08 - d) + ocho(w * 1.08 - d)[:1]))
        return s
    p.setPen(NADA)
    p.setBrush(QColor('#123A2E' if encima else '#05140F'))
    p.drawPath(forma(1))
    z = salta(tramo(k, 0.05, 1)) if k > 0.05 else 0.0
    if z > 0.02:
        f, m = ocho(w * 0.90 * z), ocho(w * 0.52 * z)
        for i in range(8):                                             # ocho facetas: cada una coge la luz de arriba a la izquierda a su manera
            j = (i + 1) % 8
            p.setBrush(mezcla(ESM[1], ESM[3], 0.5 + 0.5 * math.cos(math.pi * (i + 1) / 4 + math.pi * 0.75)))
            p.drawPolygon(QPolygonF([f[i], f[j], m[j], m[i]]))
        p.setBrush(QColor(ESM[1]))
        p.drawPolygon(QPolygonF(m))
    laton(p, forma, r, max(2.2, w * 0.2), max(float(encima), 0.4 + 0.4 * k))
    b = tramo(k, 0.45, 1)
    if b > 0:
        s = QPainterPath(QPointF(c.x() - w * 0.36, c.y() + w * 0.02))
        s.lineTo(c.x() - w * 0.08, c.y() + w * 0.30)
        s.lineTo(c.x() - w * 0.08 + w * 0.48 * b, c.y() + w * 0.30 - w * 0.62 * b)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor('#FFFFFF'), max(1.8, w * 0.22), Qt.PenStyle.SolidLine, REDONDO, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(s)
