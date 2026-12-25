# CineCaptions · By Cinema Productions
# 1_codigo/motion_ui.py — las animaciones de go_motions dentro de cualquier ventana (en lugar de una explicación escrita).
"""MotionVivo(clave, color, ancho, alto): un hueco con la animación de ese paso. Se mueve cuando está `activa` o con el ratón encima (de su fila, si se le
da `vigila`), a 30 por segundo y solo si se ve; en reposo, un cuadro quieto y apagado. v6.14: con el reloj de opciones_ui, el mismo para todos los dibujos del
programa; y una cosa a la vez: al señalar otro, el que estaba activo se queda quieto (encendido)."""
import time

from PySide6.QtCore import QEvent, QRectF, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

import go_motions
import opciones_ui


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
        self._activa, self._encima, self._callada = bool(activa), False, False
        self._t0 = time.perf_counter()
        self._a = 1.0 if activa else 0.32
        self._quieto = True                                    # (sin el reloj)
        self._fraccion = None                                  # cuánto lleva una descarga (0..1): poner_fraccion
        self._antes, self._t_cambio = None, 0.0                # al cambiar de animación, la de antes se va hacia arriba
        self.setFixedSize(ancho, alto)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def vigila(self, widget):
        """Con el ratón sobre `widget` (la fila entera) también se mueve."""
        widget.installEventFilter(self)
        return self

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.Type.Enter, QEvent.Type.Leave):
            self._encima = ev.type() == QEvent.Type.Enter
            if self._encima:
                opciones_ui.reloj().manda(self)
            self._mover()
        return False

    def activar(self, si):
        if bool(si) != self._activa:
            self._activa, self._callada = bool(si), False
            if si:
                opciones_ui.reloj().manda(self)
            self._mover()

    def _soltar(self):
        """Se señaló otra cosa: quieto hasta que se vuelva a señalar o a elegir."""
        self._callada = True
        self.update()

    def poner_fraccion(self, f):
        self._fraccion = None if f is None else max(0.0, min(1.0, float(f)))
        self.update()

    def poner_clave(self, clave, color=None):
        """Otra animación en el mismo hueco (con el mismo relevo que los pasos de GO)."""
        if clave != self._clave:
            self._antes, self._t_cambio = (self._clave, self._color, self._t0), time.perf_counter()
            self._clave, self._color, self._t0 = clave, color, time.perf_counter()
            self._mover()

    def _vive(self):
        return (self._activa and not self._callada) or self._encima

    def _mover(self):
        if self._vive() and self._quieto:
            self._t0 = time.perf_counter()
        if self.isVisible():
            self._quieto = False
            opciones_ui.reloj().pedir(self)
        self.update()

    def paso(self, _dt):
        """Un cuadro (lo llama el reloj de opciones_ui): False cuando ya no hace falta otro."""
        meta = 1.0 if self._activa or self._encima else 0.32
        self._a += (meta - self._a) * 0.18
        if _sin_animaciones() or not self.isVisible() or (not self._vive() and abs(self._a - meta) < 0.01):
            self._a, self._quieto = meta, True
        self.update()
        return not self._quieto

    def showEvent(self, e):
        super().showEvent(e)
        self._mover()

    def hideEvent(self, e):
        self._quieto = True
        super().hideEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        quieta = not self._vive() or _sin_animaciones()
        p.setClipRect(self.rect())
        r, u, ahora = QRectF(self.rect()), 1.0, time.perf_counter()
        if self._antes is not None:
            u = 1.0 if quieta else go_motions._sale((ahora - self._t_cambio) / go_motions.CAMBIO)
            if u >= 1.0:
                self._antes = None
            else:
                clave, color, t0 = self._antes
                go_motions.pictograma(p, clave, r.translated(0, -r.height() * 0.3 * u), ahora - t0, color, self._a * (1 - u))
        go_motions.pictograma(p, self._clave, r.translated(0, r.height() * 0.3 * (1 - u)), self.CUADRO_QUIETO if quieta else ahora - self._t0, self._color,
                              self._a * u, self._fraccion)
        p.end()
