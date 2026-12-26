# CineCaptions · By Cinema Productions
# 1_codigo/pieles/clasica.py — v6.14: las piezas del Escenario en las tres apariencias de siempre (Astrolabio, Nebulosa y Proceso): vidrio azul noche y su luz de color.
"""
Las clásicas no pasan por las pieles (pieles.piel() da None y su interfaz no cambia). Solo las pantallas que nacieron con el Escenario y no tenían versión de antes (la de las
tres propuestas de «Todo por ti») piden esta: escena_lienzo la usa cuando no hay otra. Los colores, los de la casa: el de resaltado de Ajustes sobre azul noche.
"""
import math
from types import SimpleNamespace

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QLinearGradient, QPainterPath, QPen, QRadialGradient

from pieles.base import Piel, Tinta, color, mezcla, ruta

NADA, SIN = Qt.PenStyle.NoPen, Qt.BrushStyle.NoBrush
NOCHE, BORDE, LETRA, APAGADA = '#0E1A30', '#2E4468', '#FFFFFF', '#B9C6DC'


def clasica():
    """Una por color de resaltado."""
    import qt_kit as ui
    a = SimpleNamespace(clave='clasica', panel=NOCHE, acento=QColor(ui.ACCENT).name(), acento2='#FFC857', fondo=('#050B18', '#0A1730'), borde=BORDE, sobre_fondo=LETRA, plano=False, letra='')
    return PielClasica(a)


class PielClasica(Piel):
    PANEL, PANEL2, TEXTO, TEXTO2 = NOCHE, '#182743', LETRA, APAGADA
    RADIO, RADIO_BOTON = 20.0, 12.0
    TITULO_BAJA = 0.54

    def _vidrio(self, p, s, e=None, a=0.94):
        """Una lámina de cristal: el azul, su borde de 1 px y la luz de arriba."""
        r, enc = s.boundingRect(), e.encima if e is not None else 0.0
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, color(mezcla(NOCHE, '#31507F', 0.34 + 0.16 * enc), a))
        g.setColorAt(1.0, color(NOCHE, a))
        p.setBrush(g)
        p.setPen(QPen(mezcla(BORDE, self.a.acento, enc), 1.2))
        p.drawPath(s)

    def _halo(self, p, c, d, k, a=0.5):
        g = QRadialGradient(c, d * k)
        g.setColorAt(0.0, color(self.a.acento, a))
        g.setColorAt(min(0.98, 1.0 / k), color(self.a.acento, a * 0.55))
        g.setColorAt(1.0, color(self.a.acento, 0.0))
        p.setPen(NADA)
        p.setBrush(g)
        p.drawEllipse(c, d * k, d * k)

    def tarjeta(self, p, r, e):
        self._vidrio(p, ruta(r, self.RADIO), e)
        if e.elegido > 0.01:
            p.setBrush(SIN)
            p.setPen(QPen(color(self.a.acento, e.elegido), 2.2))
            p.drawPath(ruta(r.adjusted(1, 1, -1, -1), self.RADIO - 1))
        return Tinta(LETRA)

    def chip(self, p, r, e):
        self._vidrio(p, ruta(r, r.height() / 2), e, 0.96)
        return Tinta(LETRA)

    def recorte_video(self, r):
        return ruta(r, min(26.0, r.width() * 0.09))

    def marco_video(self, p, r, e):
        s = self.recorte_video(r)
        p.setBrush(SIN)
        if e.elegido > 0.01:
            for g, a in ((9.0, 0.16), (5.0, 0.30)):
                p.setPen(QPen(color(self.a.acento, a * e.elegido), g))
                p.drawPath(s)
        p.setPen(QPen(mezcla('#5B77A6', self.a.acento, max(e.elegido, 0.6 * e.encima)), 1.6 + 1.2 * e.elegido))
        p.drawPath(s)

    # ---- el Escenario
    def pedestal(self, p, r, e):
        """Un disco de cristal con su aro encendido y dos órbitas finas, como las del astrolabio de Inicio."""
        d, c = r.width() / 2, r.center()
        self._halo(p, c, d, 1.17, 0.42)
        g = QRadialGradient(c - QPointF(0, d * 0.35), d * 1.35)
        g.setColorAt(0.0, QColor('#274674'))
        g.setColorAt(0.65, QColor('#132342'))
        g.setColorAt(1.0, QColor('#0A1428'))
        p.setBrush(g)
        p.setPen(QPen(QColor(self.a.acento), max(1.6, d * 0.012)))
        p.drawEllipse(c, d, d)
        p.setBrush(SIN)
        for k, a in ((0.90, 0.45), (0.80, 0.22)):
            p.setPen(QPen(color(self.a.acento, a), 1.2))
            p.drawEllipse(c, d * k, d * k)
        for i in range(48):
            v = i * math.tau / 48 + e.t * 0.05
            largo = 0.045 if i % 4 == 0 else 0.022
            q = QPointF(math.cos(v), math.sin(v))
            p.setPen(QPen(color(LETRA, 0.55 if i % 4 == 0 else 0.25), 1.3))
            p.drawLine(c + q * d * 0.97, c + q * d * (0.97 - largo))

    def cupula(self, p, r, e, lineas, fuente):
        d, c = r.width() / 2, r.center() + QPointF(0, r.width() * 0.015 * e.pulsado)
        on = e.activo
        if on:
            self._halo(p, c, d * 0.90, 1.14 + 0.06 * e.encima, 0.60)
        g = QLinearGradient(c - QPointF(0, d), c + QPointF(0, d))
        cara = self.a.acento if on else '#33435F'
        g.setColorAt(0.0, mezcla(cara, '#FFFFFF', 0.22 + 0.10 * e.encima))
        g.setColorAt(1.0, mezcla(cara, '#000000', 0.10))
        p.setPen(QPen(color('#FFFFFF', 0.40), 1.6))
        p.setBrush(g)
        p.drawEllipse(c, d * 0.88, d * 0.88)
        if e.elegido > 0.02:
            p.setBrush(SIN)
            p.setPen(QPen(color('#FFFFFF', 0.9 * e.elegido), 2.4))
            p.drawEllipse(c, d * 0.97, d * 0.97)
        p.setPen(QColor(max(('#FFFFFF', '#07140E'), key=lambda x: min(_c(x, mezcla(cara, '#FFFFFF', 0.12)), _c(x, cara)))))
        p.setFont(fuente)
        alto = QFontMetricsF(fuente).height() * 0.88
        for i, l in enumerate(lineas):
            p.drawText(QRectF(r.x(), c.y() + (i - (len(lineas) - 1) / 2) * alto - alto, r.width(), 2 * alto), Qt.AlignmentFlag.AlignCenter, l)

    def tecla(self, p, r, e):
        c, d = r.center() + QPointF(0, r.width() * 0.03 * e.pulsado), r.width() / 2
        if e.elegido > 0.02:
            self._halo(p, c, d, 1.22, 0.45 * e.elegido)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, mezcla(mezcla('#2C4469', '#FFFFFF', 0.08 * e.encima), self.a.acento, e.elegido))
        g.setColorAt(1.0, mezcla('#15233E', self.a.acento, e.elegido * 0.9))
        p.setBrush(g)
        p.setPen(QPen(mezcla('#45608D', self.a.acento, max(e.encima, e.elegido)), 1.4))
        p.drawEllipse(c, d - 0.7, d - 0.7)
        return Tinta(self.sobre(self.a.acento) if e.elegido > 0.5 else LETRA if e.activo else APAGADA, 0.0, c.y() - r.center().y())

    def muelle(self, p, r, e):
        self._vidrio(p, ruta(r, r.height() / 2), None, 0.96)
        return Tinta(LETRA)

    def titulo(self, p, r, texto, fuente, e):
        s = QPainterPath()
        s.setFillRule(Qt.FillRule.WindingFill)
        fm = QFontMetricsF(fuente)
        s.addText(QPointF(r.center().x() - fm.horizontalAdvance(texto) / 2, r.center().y() + fm.capHeight() / 2), fuente, texto)
        px = fuente.pixelSize()
        for g, c in ((0.34, color(self.a.acento, 0.16)), (0.24, color(self.a.acento, 0.28)), (0.16, QColor('#071226'))):
            p.setPen(QPen(c, px * g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(QColor('#071226'))
            p.drawPath(s)
        g = QLinearGradient(QPointF(0, r.center().y() - px * 0.4), QPointF(0, r.center().y() + px * 0.45))
        g.setColorAt(0.0, QColor('#FFFFFF'))
        g.setColorAt(1.0, mezcla('#FFFFFF', self.a.acento, 0.34))
        p.setPen(NADA)
        p.setBrush(g)
        p.drawPath(s)


def _c(a, b):
    from pieles.base import contraste
    return contraste(a, b)
