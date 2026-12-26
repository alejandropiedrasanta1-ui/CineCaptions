# CineCaptions · By Cinema Productions
# 1_codigo/camino_ui.py — v6.15: un camino de pasos dibujados (hecho · ahora · luego) y una puerta grande con su dibujo: menos texto en el asistente y en Ayuda.
"""
Camino(pasos)            pasos = [(dibujo, estado, nombre)], estado 'bien' | 'mal' (el de ahora) | 'espera'. La línea se enciende hasta donde vas y corre hacia el que toca; ese se mueve.
Puerta(dibujo, texto)    un botón grande: el dibujo, vivo, y una o dos palabras debajo.
(Pedido del usuario, 2026-12-25: «mejora todas las secciones y pestañas, menos texto y más motions».)
"""
import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

import motions_opciones as mo
import movimiento as mov
import opciones_ui
import qt_kit as ui

SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing


class Camino(QWidget):
    LADO = 60

    def __init__(self, padre=None):
        super().__init__(padre)
        self._pasos, self._t0, self._entra = [], time.perf_counter(), {}
        self.setFixedHeight(self.LADO + 26)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._reloj = QTimer(self)
        self._reloj.setInterval(33)
        self._reloj.timeout.connect(self.update)

    def poner(self, pasos):
        ahora = time.perf_counter()
        for (_d, antes, _n), (d, e, _m) in zip(self._pasos or pasos, pasos):
            if antes != e:                                                    # (un paso que se cumple lo celebra)
                self._entra[d] = ahora
        self._pasos = list(pasos)
        self.setAccessibleName(' · '.join(n for _d, _e, n in pasos))
        self.setAccessibleDescription(next((n for _d, e, n in pasos if e == 'mal'), ''))
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        if not mov.quieto():
            self._reloj.start()

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    def paintEvent(self, _e):
        n = len(self._pasos)
        if not n:
            return
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        q, s, t = mo.paleta(self), float(self.LADO), 0.0 if mov.quieto() else time.perf_counter() - self._t0
        paso = (self.width() - s - 8) / max(1, n - 1)
        cy, xs = self.height() / 2.0, [4 + s / 2 + i * paso for i in range(n)]
        for i in range(n - 1):
            a, b, e = xs[i] + s / 2 + 5, xs[i + 1] - s / 2 - 5, self._pasos[i + 1][1]
            if b - a < 4:
                continue
            lapiz = QPen(mo._k(q.bien if e == 'bien' else q.a if e == 'mal' else q.g, 1.0 if e != 'espera' else 0.45), 5.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            if e == 'mal':
                lapiz.setDashPattern([0.01, 2.2])
                lapiz.setDashOffset(-t * 5.0)
            p.setPen(lapiz)
            p.drawLine(QPointF(a, cy), QPointF(b, cy))
        for i, (dibujo, e, _n) in enumerate(self._pasos):
            viene = min(1.0, (time.perf_counter() - self._entra.get(dibujo, -9.0)) / 0.55)
            k = (1.0 + 0.045 * math.sin(t * 3.4) if e == 'mal' else 1.0) * (1.0 + 0.22 * math.sin(math.pi * viene) * (1 - viene))
            r = QRectF(xs[i] - s * k / 2, cy - s * k / 2, s * k, s * k)
            p.setOpacity(0.5 if e == 'espera' else 1.0)
            color = q
            if ui._vest.PIEL is not None:
                tinta = ui._piel.superficie(p, r, None, n=2, encima=1.0 if e == 'mal' else 0.0, s=2)
                color = mo.segun_tinta(ui.QColorReal(tinta.color))
            else:
                p.setPen(QPen(ui.QColor(ui.ACCENT_CLARO if e == 'mal' else '#26324A'), 2.0 if e == 'mal' else 1.0))
                p.setBrush(ui.QColor('#12203A' if e == 'mal' else '#0E1728'))
                p.drawRoundedRect(r, 16, 16)
            z = r.adjusted(s * 0.14, s * 0.14, -s * 0.14, -s * 0.14)
            if e == 'mal' and t:
                mo.dibujar(p, dibujo, z, t * 1.05, color)
            else:
                mo.dibujar_quieto(p, dibujo, z, color)
            if e == 'bien':
                g = 9.0 * (1.0 if viene >= 1.0 else mov.bota(viene))
                c = QPointF(r.right() - 5, r.bottom() - 5)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(mo._k(q.p))
                p.drawEllipse(c, g + 2, g + 2)
                p.setBrush(mo._k(q.bien))
                p.drawEllipse(c, g, g)
                p.setPen(QPen(mo._k(q.p), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPolyline([c + QPointF(-4.0, 0.3), c + QPointF(-1.2, 3.1), c + QPointF(4.0, -2.8)])
        p.end()


class Puerta(QAbstractButton):
    """v6.15: se entiende por su dibujo; la palabra solo dice el sitio."""

    def __init__(self, dibujo, texto, orden=None, alto=206, lado=104, padre=None):
        super().__init__(padre)
        self.setText(texto)
        self.setAccessibleName(texto)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(alto)
        self.setMinimumWidth(180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._dibujo, self._lado = dibujo, lado
        self._latido = opciones_ui.latido_de(self, dibujo)
        if orden is not None:
            self.clicked.connect(orden)

    def showEvent(self, e):
        super().showEvent(e)
        if not mov.quieto():
            self._latido.vuelta()                                             # (se presenta al llegar; después, al señalarla)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        h, r = self.underMouse(), QRectF(self.rect())
        color, tinta = mo.paleta(), ui.QColor('#FFFFFF')
        if ui._vest.PIEL is not None:
            t = ui._piel.superficie(p, r, self, n=2, encima=1.0 if h else 0.0)
            tinta = ui.QColorReal(t.color)
            color = mo.segun_tinta(tinta)
            if not color.uno:
                color = mo.paleta_cartel(False)                              # (vivos, como los de un mosaico)
        else:
            p.setPen(QPen(ui.QColor('#2E5BCC' if h else '#1E2A42'), 1.2))
            p.setBrush(ui.QColor('#14223E' if h else '#0E1728'))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 18, 18)
        f = ui.fuente(18, peso='negrita')
        while f.pixelSize() > 11 and QFontMetricsF(f).horizontalAdvance(self.text()) > r.width() - 28:
            f.setPixelSize(f.pixelSize() - 1)
        alto = self._lado + 14 + QFontMetricsF(f).height()
        y = (r.height() - alto) / 2.0
        opciones_ui.pintar_en(p, self, self._dibujo, QRectF(r.center().x() - self._lado / 2.0, y, self._lado, self._lado), color)
        p.setFont(f)
        p.setPen(tinta)
        p.drawText(QRectF(10, y + self._lado + 12, r.width() - 20, QFontMetricsF(f).height() + 4), int(Qt.AlignmentFlag.AlignCenter), self.text())
        p.end()
