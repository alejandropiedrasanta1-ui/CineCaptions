# CineCaptions · By Cinema Productions
# 1_codigo/motion_ui.py — las animaciones de go_motions dentro de cualquier ventana (en lugar de una explicación escrita).
"""MotionVivo(clave, color, ancho, alto): un hueco con la animación de ese paso. Se mueve cuando está `activa` o con el ratón encima (de su fila, si se le
da `vigila`), a 30 por segundo y solo si se ve; en reposo, un cuadro quieto y apagado. Sin temporizador si Windows tiene las animaciones apagadas."""
import time

from PySide6.QtCore import QEvent, QRectF, Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

import go_motions


def _sin_animaciones():
    try:
        import efectos_ui
        return bool(efectos_ui.reducir_animaciones())
    except Exception:
        return False


class MotionVivo(QWidget):
    CUADRO_QUIETO = 1.62

    def __init__(self, clave, color=None, ancho=230, alto=62, activa=False, padre=None):
        super().__init__(padre)
        self._clave, self._color = clave, color
        self._activa, self._encima = bool(activa), False
        self._t0 = time.perf_counter()
        self._a = 1.0 if activa else 0.32
        self.setFixedSize(ancho, alto)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._reloj = QTimer(self)
        self._reloj.setInterval(33)
        self._reloj.timeout.connect(self._tic)

    def vigila(self, widget):
        """Con el ratón sobre `widget` (la fila entera) también se mueve."""
        widget.installEventFilter(self)
        return self

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.Type.Enter, QEvent.Type.Leave):
            self._encima = ev.type() == QEvent.Type.Enter
            self._mover()
        return False

    def activar(self, si):
        if bool(si) != self._activa:
            self._activa = bool(si)
            self._mover()

    def _vive(self):
        return self._activa or self._encima

    def _mover(self):
        if self._vive() and not self._reloj.isActive():
            self._t0 = time.perf_counter()
        if self.isVisible():
            self._reloj.start()
        self.update()

    def _tic(self):
        meta = 1.0 if self._vive() else 0.32
        self._a += (meta - self._a) * 0.18
        if not self._vive() and abs(self._a - meta) < 0.01:
            self._a = meta
            self._reloj.stop()
        if _sin_animaciones():
            self._a = meta
            self._reloj.stop()
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        self._mover()

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        quieta = not self._vive() or _sin_animaciones()
        go_motions.pictograma(p, self._clave, QRectF(self.rect()), self.CUADRO_QUIETO if quieta else time.perf_counter() - self._t0, self._color, self._a)
        p.end()
