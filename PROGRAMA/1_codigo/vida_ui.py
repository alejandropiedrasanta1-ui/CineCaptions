# CineCaptions · By Cinema Productions
# 1_codigo/vida_ui.py — v6.14: dónde y cuándo vive la piel: miniescenas, avisos sin texto, chispas al escribir y al marcar, cifras que cambian y el final de las listas.
"""
vida_ui.py  (v6.14)
-------------------
El usuario (2026-12-25): «más motion graphics a todos los estilos de interfaz». Lo que se dibuja es de cada piel (pieles/<apariencia>_vivo.py, contrato en pieles/vida.py);
aquí están los widgets que lo enseñan. Con las tres apariencias de siempre nada de esto existe (vestido.PIEL es None) y con «reducir animaciones» se ve quieto o no se ve.

    EscenaViva(clave, lado)     una miniescena puesta en una ventana (el icono de un mensaje, una descarga: .valor(0..1)). Se queda viva; `poner(clave)` la cambia
    aviso(w, clave)             la misma, de paso: sale encima de `w` (o abajo de la ventana), hace lo suyo y se va. No recibe el ratón
    chispa(w, punto)            un detalle de medio segundo en ese punto de `w`
    Cifras                      para quien pinta números: cifras.pintar(p, r, texto, fuente, tinta, alin) anima lo que cambió
    teclea(campo)               cada letra que se escribe en un buscador salta
    con_tope(area)              al llegar al final de una lista y seguir tirando, el borde responde
"""
import time

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

import borde_suave
import movimiento as mov
import vestido

PIEL = vestido.PIEL
SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing
NACE, DURA = 1.25, 2.1                                      # (s) lo que tarda en quedar viva · lo que dura un aviso de paso


def _se_ve(w):
    v = w.window()
    return w.isVisible() and v.isVisible() and not v.isMinimized()


class EscenaViva(QWidget):
    AIRE = 0                                                # lo que se deja alrededor para que lo que salta no salga cortado

    def __init__(self, clave, lado=96, padre=None):
        super().__init__(padre)
        self._clave, self._t0, self._v, self._sale = clave, None, None, None
        self.setFixedSize(lado, lado)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)

    def poner(self, clave):
        """Cambia de caso: la de ahora se queda en su sitio y nace la nueva."""
        if clave != self._clave:
            self._clave, self._t0 = clave, time.perf_counter()
            self._andar()
            self.update()

    def valor(self, v):
        self._v = v
        self.update()

    def _andar(self):
        if self.isVisible() and not mov.quieto():
            self._reloj.start(16 if self._t() < NACE else 40)

    def _t(self):
        return 9.0 if self._t0 is None else time.perf_counter() - self._t0

    def _tic(self):
        if not _se_ve(self):
            return
        if self._reloj.interval() == 16 and self._t() > NACE:
            self._reloj.setInterval(40)                     # (ya nacida, lo que hace en reposo va más tranquilo)
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        if self._t0 is None:
            self._t0 = time.perf_counter()
        self._andar()

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        t = self._t()
        a = self.AIRE
        r = QRectF(self.rect())                             # (v6.15: lo que entra desde fuera aparece poco a poco: su hueco lo cortaba)
        borde_suave.pintar(p, r, max(a, r.width() * 0.10), lambda q: PIEL.escena(q, r.adjusted(a, a, -a, -a), self._clave, min(0.72, t / NACE * 0.72) if not mov.quieto() else 0.72,
                                                                                    t if not mov.quieto() else 0.0, self._v))
        p.end()


class _Paso(QWidget):
    """Algo que ocurre una vez encima de la ventana y se borra solo."""

    def __init__(self, ventana, caja, dura, pinta):
        super().__init__(ventana)
        self._dura, self._pinta, self._t0 = dura, pinta, time.perf_counter()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setGeometry(caja)
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)
        self._reloj.start(16)
        self.show()
        self.raise_()

    def _tic(self):
        if time.perf_counter() - self._t0 >= self._dura:
            self._reloj.stop()
            self.hide()
            self.deleteLater()
        else:
            self.update()

    def paintEvent(self, _e):
        t = time.perf_counter() - self._t0
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        self._pinta(p, QRectF(self.rect()), max(0.0, min(1.0, t / self._dura)), t)
        p.end()


def _puede(w):
    try:
        return PIEL is not None and w is not None and not mov.quieto() and _se_ve(w)
    except RuntimeError:
        return False


def aviso(w, clave, lado=0, encima=False, donde=None):
    """`clave` de pieles/vida.CLAVES. Sobre `w` si `encima` (un botón, una tarjeta); si no, abajo en el centro de su ventana, donde no hay que leer nada."""
    if not _puede(w):
        return False
    v = w.window()
    if donde is not None:                                   # (un punto de `w`)
        c, lado = w.mapTo(v, donde.toPoint()), lado or 210
    elif encima:
        c, lado = w.mapTo(v, w.rect().center()), lado or 150
    else:
        lado = lado or int(max(170, min(260, v.height() * 0.27)))
        c = QPoint(v.width() // 2, int(v.height() - lado * 0.66))
    caja = QRect(c.x() - lado // 2, c.y() - lado // 2, lado, lado)
    caja.moveLeft(max(0, min(v.width() - lado, caja.left())))
    caja.moveTop(max(0, min(v.height() - lado, caja.top())))
    a = lado * 0.3                                          # (sitio para lo que salta, que no salga cortado)
    _Paso(v, caja.adjusted(-int(a), -int(a), int(a), int(a)), DURA, lambda p, r, u, t: borde_suave.pintar(
        p, r, a * 0.8, lambda q: PIEL.escena(q, r.adjusted(a, a, -a, -a), clave, u, t, None)))
    return True


_AZAR = [0]


def chispa(w, punto=None, tam=26):
    if not _puede(w):
        return
    v, _AZAR[0] = w.window(), _AZAR[0] + 1
    n = _AZAR[0]
    c = w.mapTo(v, punto.toPoint() if isinstance(punto, QPointF) else punto or w.rect().center())
    m = int(tam * 2.2)
    _Paso(v, QRect(c.x() - m, c.y() - m, 2 * m, 2 * m), 0.62, lambda p, r, u, t: PIEL.chispa(p, r.center(), u, tam, n))


# ======================================================================================================================== las cifras
class Cifras:
    """Un número que se pinta en `w`: cuando cambia, sus cifras se relevan como las mueve la piel."""

    def __init__(self, w, dura=0.55):
        self._w, self._dura, self._ahora, self._antes, self._t0 = w, dura, None, '', -9.0

    def pintar(self, p, r, texto, fuente, tinta, alin):
        if texto != self._ahora:
            if self._ahora is not None and not mov.quieto():
                self._antes, self._t0 = self._ahora, time.perf_counter()
            self._ahora = texto
        u = min(1.0, (time.perf_counter() - self._t0) / self._dura)
        PIEL.cifra(p, QRectF(r), self._antes, texto, u, fuente, tinta, int(alin))
        if u < 1.0:
            QTimer.singleShot(16, self._w, self._w.update)


# ======================================================================================================================== escribir en un buscador
class _Teclea(QObject):
    def __init__(self, campo):
        super().__init__(campo)
        self._largo = len(campo.text())
        campo.textEdited.connect(self._va)
        self._campo = campo

    def _va(self, texto):
        c, n = self._campo, len(texto)
        if n != self._largo and c.hasFocus() and c.echoMode() == c.EchoMode.Normal:
            r = c.cursorRect()
            chispa(c, QPointF(r.center()), 11 if n > self._largo else 8)
        self._largo = n


def teclea(campo):
    if PIEL is not None and campo.property('teclea') is None:
        campo.setProperty('teclea', True)
        _Teclea(campo)


# ======================================================================================================================== el final de una lista
class _Tope(QWidget):
    """Una franja en el borde de arriba o de abajo de una lista: se tira de más y vuelve."""
    ALTO = 46

    def __init__(self, area):
        super().__init__(area.viewport())
        self._area, self._f, self._v, self._abajo, self._ult = area, 0.0, 0.0, True, 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)
        area.viewport().installEventFilter(self)

    def eventFilter(self, o, ev):
        if ev.type() == QEvent.Type.Wheel and not mov.quieto():
            b, dy = self._area.verticalScrollBar(), ev.angleDelta().y()
            if dy and b.maximum() > b.minimum() and (dy < 0 and b.value() >= b.maximum() or dy > 0 and b.value() <= b.minimum()):
                self._tirar(dy < 0, abs(dy) / 120.0)
        return False

    def _tirar(self, abajo, cuanto):
        r = self._area.viewport().rect()
        self._abajo, self._v = abajo, min(9.0, self._v + 5.0 * cuanto)
        self.setGeometry(0, r.height() - self.ALTO if abajo else 0, r.width(), self.ALTO)
        self._ult = time.perf_counter()
        self.show()
        self.raise_()
        if not self._reloj.isActive():
            self._reloj.start(16)

    def _tic(self):
        ahora = time.perf_counter()
        dt, self._ult = min(0.04, ahora - self._ult), ahora
        self._v += (-150.0 * self._f - 17.0 * self._v) * dt
        self._f = max(0.0, min(1.0, self._f + self._v * dt * 2.2))
        if self._f < 0.004 and abs(self._v) < 0.15:
            self._f = self._v = 0.0
            self._reloj.stop()
            self.hide()
            return
        self.update()

    def paintEvent(self, _e):
        if self._f > 0.004:
            p = QPainter(self)
            p.setRenderHints(SUAVE)
            PIEL.tope(p, QRectF(self.rect()), self._f, self._abajo)
            p.end()


def con_tope(area):
    if PIEL is not None and area.property('tope') is None:
        area.setProperty('tope', True)
        _Tope(area)
