# CineCaptions · By Cinema Productions
# 1_codigo/palabra_viva.py — v6.15: una palabra gigante cruza la ventana entre dos franjas de color cuando algo sale bien.
"""
palabra_viva.py  (v6.15)
------------------------
El usuario (2026-12-25): «MAS MOTIONS GRAFIC IMPACTANTES». Al elegir un estilo, bajar un idioma o quedar listo Resolve solo había un estallido pequeño. Ahora:

    decir(w, texto)     dos franjas de los colores de la apariencia cruzan la ventana, cada una por su lado; encima cae la palabra letra a letra (titulo_vivo.Letras,
                        con la letra de la piel) sobre el estallido de la piel, y todo sale lanzado. Un segundo; no recibe el ratón ni el teclado

Es una _Capa de momentos.py: existe mientras dura, y sin piel o sin animaciones no sale.
"""
import math
import time

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPolygonF

import apariencias as ap
import momentos
import movimiento as mov
import vestido

DURA = 1.12                                                  # (s)
CAE, SE_VA = 0.12, 0.84                                      # cuándo empieza a caer la palabra y cuándo sale todo
GIRO = -4.0                                                  # (grados) las franjas y la palabra van inclinadas
_viva = [None]


def _flechas(p, x0, x1, y, alto, color):
    """Una fila de puntas de flecha: lo que corre por la franja."""
    p.setBrush(QColor(color))
    paso, g = alto * 0.95, alto * 0.30
    x = x0
    while x < x1:
        p.drawPolygon(QPolygonF([QPointF(x, y - alto / 2), QPointF(x + g, y - alto / 2), QPointF(x + g + alto / 2, y), QPointF(x + g, y + alto / 2),
                                 QPointF(x, y + alto / 2), QPointF(x + alto / 2, y)]))
        x += paso


def _color_de(pm):
    """El color del relleno de las letras: el de su mitad más clara (la otra es el contorno)."""
    im = pm.toImage().scaled(48, 16)
    c = [x for x in (im.pixelColor(i, j) for i in range(im.width()) for j in range(im.height())) if x.alpha() > 200]
    c = sorted((x.name() for x in c), key=ap.luz)
    return c[len(c) * 3 // 4] if c else '#FFFFFF'


class _Palabra(momentos._Capa):
    def __init__(self, ventana, texto):
        import motions_opciones as mo
        import qt_kit as ui
        import titulo_vivo
        super().__init__(ventana, 16 if ventana.devicePixelRatioF() < 1.9 else 33)
        W, H = ventana.width(), ventana.height()
        px = int(min(260, H * 0.34))
        ancho = QFontMetricsF(ui.fuente(100, peso='extra')).horizontalAdvance(texto) / 100.0
        px = max(30, min(px, int(W * 0.74 / max(0.5, ancho))))
        q = mo.paleta_cartel(True)
        self._q, self._px, self._semilla = q, px, sum(map(ord, texto)) % 7
        self._l = titulo_vivo.Letras(texto, ui.fuente(px, peso='extra'), ventana.devicePixelRatioF(), W * 0.80)
        tinta = _color_de(self._l.pm)
        self._franjas = (q.b, q.a) if sum(abs(x - y) for x, y in zip(ap.rgb(tinta), ap.rgb(q.a))) >= 200 else (q.a, q.n)      # (letras del color de la franja: la franja, oscura)
        alto = min(H, int(px * 2.7 + W * math.sin(math.radians(abs(GIRO)))))
        self.setGeometry(0, (H - alto) // 2, W, alto)
        self.show()
        self.raise_()
        self._t0 = time.perf_counter()
        self._reloj.start(self._ms)

    def _tic(self):
        if time.perf_counter() - self._t0 >= DURA:
            self.cerrar()
        else:
            self.update()

    def cerrar(self):
        if _viva[0] is self:
            _viva[0] = None
        super().cerrar()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(momentos.SUAVE)
        self.pintar(p, time.perf_counter() - self._t0)
        p.end()

    def pintar(self, p, t):
        from PySide6.QtCore import Qt
        W, H, px, q = float(self.width()), float(self.height()), self._px, self._q
        largo = W * 1.10 + H * 0.2
        fuera = mov.lim((t - SE_VA) / (DURA - SE_VA)) ** 2
        p.translate(W / 2, H / 2)
        p.save()
        p.rotate(GIRO)
        p.setPen(Qt.PenStyle.NoPen)
        for color, y, alto, s, retraso in ((self._franjas[0], px * 0.36, px * 0.92, -1, 0.05), (self._franjas[1], -px * 0.12, px * 1.12, 1, 0.0)):
            k = 1.0 - (1.0 - mov.lim((t - retraso) / 0.26)) ** 3
            if k <= 0.0:
                continue
            x0, x1 = -largo / 2, -largo / 2 + largo * k       # crece desde un borde y se vacía por el otro
            x0 += largo * fuera
            if s < 0:
                x0, x1 = -x1, -x0
            if x1 - x0 < 1.0:
                continue
            p.setBrush(QColor(color))
            p.drawRect(QRectF(x0, y - alto / 2, x1 - x0, alto))
            if s < 0:                                         # las flechas corren por la de detrás, en la tira que asoma
                p.save()
                p.setClipRect(QRectF(x0, y - alto / 2, x1 - x0, alto))
                a = alto * 0.20
                _flechas(p, x0 - (t * px * 2.2) % (a * 0.95) - a, x1, y + alto / 2 - a * 0.82, a, q.o)
                p.restore()
        p.restore()
        g = mov.lim((t - CAE - 0.10) / float(vestido.PIEL.DUR_GOLPE))
        if 0.0 < g < 1.0:
            p.save()
            vestido.PIEL.golpe(p, QPointF(0.0, 0.0), g, px * 1.15, self._semilla)
            p.restore()
        if t > CAE:
            p.rotate(GIRO)
            p.translate(W * 0.9 * fuera, 0.0)
            z = 1.0 + 0.05 * mov.lim((t - CAE) / (SE_VA - CAE)) + 0.10 * fuera
            p.scale(z, z)
            p.setOpacity(1.0 - 0.6 * fuera)
            self._l.pintar(p, -self._l.x0 - self._l.ancho / 2, 0.0, t - CAE)


def decir(w, texto):
    """`texto`: una o dos palabras. False si no sale (sin piel, sin animaciones o ventana escondida)."""
    v = w.window() if w is not None else None
    if not texto or not momentos._hay(v):
        return False
    if _viva[0] is not None and momentos._vivo(_viva[0]):
        _viva[0].cerrar()
    _viva[0] = _Palabra(v, texto)
    return True
