# CineCaptions · By Cinema Productions
# 1_codigo/opciones_ui.py — los dibujos de motions_opciones puestos en la interfaz: en filas, botones y menús, con UN solo reloj para todos.
"""
opciones_ui.py  (v6.14)
-----------------------
En reposo, cada dibujo es un cuadro quieto (el que mejor lo explica) y no gasta nada: el reloj está parado. Al señalar su fila, arranca enseguida desde ahí;
al irse, acaba en su cuadro sin saltos. Al elegir una opción, da UNA vuelta. Como mucho se mueve uno a la vez: el último que se señaló manda (`_Reloj.manda`).

    MotionOpcion(clave, lado)          el widget: .vigila(fila) · .poner(clave) cambia de dibujo con relevo · .vuelta() · .elegir(si) (apagado si no es la elegida)
    pintar_en(p, widget, clave, rect)  en el paintEvent de un widget que se pinta a mano: una línea y ya se mueve al señalarlo
    en_boton(boton, clave, lado)       el icono de un Boton, vivo: se mueve al pasar por encima y se aprieta al pulsar
    en_menu(accion, clave) · agregar(menu, clave, texto, fn, elegida)      lo mismo en las opciones de un ui.Menu
    Latido(clave, repinta)             el movimiento sin widget, para quien pinta a mano: .t · .escala · .senalar(si) · .vuelta() · .pulsar()
    pintar_nav(p, isla, clave, …)                                        los iconos de la isla: un gesto al señalar y otro al pulsar
    ChipVivo(texto, color, comando, clave)                                un ui.Chip con su dibujo
    Cartel(clave, …) · TarjetaCartel(clave, nombre, …)                    los grandes (carteles.py): solos, o en una tarjeta que se elige
    cartel_en(p, widget, clave, rect)                                    un cartel en el paintEvent de un widget que se pinta a mano
    golpe_en(widget, …)                                                  el estallido al elegir algo (el de la piel de la apariencia, si lo tiene)
    Mosaico(opciones, …)               2-5 opciones grandes, cada una con su dibujo y su nombre; la pastilla de la elegida se desliza y se estira
    pintar_deslizador · pintar_casilla · estirada                          la respuesta física de los controles de siempre (los usa qt_kit)

Sin temporizadores propios, sin globos y sin efectos de Qt. Con «reducir animaciones», quietos siempre.
"""
import math
import time
import weakref

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFontMetricsF, QIcon, QIconEngine, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QStyleOptionSlider, QWidget

import borde_suave
import carteles
import motions_opciones as mo
import movimiento as mov
import qt_kit as ui
import vestido

CUADRO = 33                              # ms: 30 por segundo
VUELVE = 0.45                            # lo que tarda, como mucho, en acabar en su cuadro quieto al dejar de señalarlo
SUELTA = 0.20                            # lo que tarda en soltar el cuadro quieto para volver a empezar
APAGADO = 0.60                           # la opacidad de las que no son la elegida


# ------------------------------------------------------------------------------------------------------------------------------ el reloj
class _Reloj(QObject):
    """Uno para todo el programa: corre solo mientras algo se mueve."""

    def __init__(self):
        super().__init__()
        self._vivos = weakref.WeakSet()
        self._manda = None
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.setInterval(CUADRO)
        self._reloj.timeout.connect(self._tic)
        self._ultimo = 0.0

    def pedir(self, latido):
        self._vivos.add(latido)
        if not self._reloj.isActive():
            self._ultimo = time.perf_counter()
            self._reloj.start()

    def manda(self, latido):
        """El que se acaba de señalar: el anterior que siguiera dando vueltas se va a su sitio."""
        otro = self._manda() if self._manda is not None else None
        if otro is not None and otro is not latido:
            otro._soltar()
        self._manda = weakref.ref(latido)

    def _tic(self):
        ahora = time.perf_counter()
        dt = min(0.10, ahora - self._ultimo)
        self._ultimo = ahora
        for x in list(self._vivos):
            try:
                sigue = x.paso(dt)
            except RuntimeError:                                              # (su widget ya no existe)
                sigue = False
            if not sigue:
                self._vivos.discard(x)
        if not self._vivos:
            self._reloj.stop()


_RELOJ = None


def reloj():
    global _RELOJ
    if _RELOJ is None:
        _RELOJ = _Reloj()
    return _RELOJ


class Latido:
    """En qué instante va un dibujo. `repinta()` se llama en cada cuadro; `se_ve()` dice si vale la pena moverse."""
    __slots__ = ('clave', 't', 'escala', 'giro', 'ritmo', '_libro', '_repinta', '_se_ve', '_modo', '_vel', '_senalado', '_dedo', '_brinco', '__weakref__')
    QUIETO, SUELTA, CORRE, VUELVE = range(4)

    def __init__(self, clave, repinta, se_ve=None, libro=mo, ritmo=1.3):
        """`libro`: de dónde salen sus tiempos (motions_opciones o carteles). `ritmo`: los pequeños van más deprisa que los grandes."""
        self.clave, self._repinta, self._se_ve, self._libro, self.ritmo = clave, repinta, se_ve, libro, ritmo
        self.t = libro.quieto(clave)
        self.escala, self.giro = 1.0, 0.0                                     # el brinco al señalarlo y el apretón al pulsar
        self._modo, self._vel, self._senalado, self._dedo, self._brinco = self.QUIETO, 1.0, False, -1.0, -1.0

    def poner(self, clave):
        self.clave, self.t, self._modo = clave, 0.0, self.CORRE
        self._arranca()

    # -- órdenes
    def senalar(self, si):
        si = bool(si)
        if si == self._senalado or (si and mov.quieto()):
            return
        self._senalado = si
        if si:
            reloj().manda(self)
            self._brinco = 0.0
            self._empezar()
        else:
            self._soltar()

    def vuelta(self):
        """Una vuelta entera y a su sitio."""
        self._empezar(True)

    def pulsar(self):
        self._dedo = 0.0
        self._arranca()

    def desde(self, t=0.0):
        """Una vuelta, empezando ya en ese instante (sin la salida): algo ha cambiado y se tiene que ver."""
        self.t, self._modo = t, self.CORRE
        self._arranca()

    def quieta(self):
        self.t, self._modo = self._libro.quieto(self.clave), self.QUIETO
        self.escala, self.giro, self._dedo, self._brinco, self._senalado = 1.0, 0.0, -1.0, -1.0, False

    def reposa(self):
        return self._modo == self.QUIETO and self._dedo < 0.0 and self._brinco < 0.0

    # -- por dentro
    def _arranca(self):
        if mov.quieto() or (self._se_ve is not None and not self._se_ve()):
            self.quieta()
            try:
                self._repinta()
            except RuntimeError:                                              # (v6.15: su widget ya no está)
                pass
        else:
            reloj().pedir(self)

    def _empezar(self, otra=False):
        if self._modo == self.VUELVE and not otra:
            self._modo = self.CORRE
        elif self._modo == self.QUIETO or otra:
            dura = self._libro.ciclo(self.clave)
            resto = dura - self.t
            if 0 < resto < 0.72 * dura:                                       # (lo que queda es casi todo espera: se suelta deprisa y empieza de nuevo)
                self._modo, self._vel = self.SUELTA, max(1.0, resto / SUELTA)
            else:
                self._modo = self.CORRE
        self._arranca()

    def _soltar(self):
        if self._modo in (self.SUELTA, self.CORRE):
            falta = (self._libro.quieto(self.clave) - self.t) % self._libro.ciclo(self.clave)
            self._modo, self._vel = self.VUELVE, max(1.15, falta / VUELVE)
            self._arranca()

    def paso(self, dt):
        if self._se_ve is not None and not self._se_ve():
            self.quieta()
            return False
        dura, meta = self._libro.ciclo(self.clave), self._libro.quieto(self.clave)
        self.escala, self.giro = 1.0, 0.0
        if self._brinco >= 0.0:                                               # señalado: crece de golpe, se ladea y encaja
            self._brinco += dt
            x = self._brinco / 0.42
            if x >= 1.0:
                self._brinco = -1.0
            elif self._libro is mo:
                self.escala = 1.0 + 0.10 * math.exp(-4.2 * x) * math.cos(9.0 * x) * min(1.0, x * 9.0)
                self.giro = 8.0 * math.exp(-4.0 * x) * math.sin(11.0 * x)
        if self._dedo >= 0.0:                                                 # el dedo: se hunde de verdad, se pasa y encaja
            self._dedo += dt
            x = self._dedo / 0.36
            if x >= 1.0:
                self._dedo = -1.0
            else:
                self.escala *= 1.0 - 0.26 * math.exp(-6.5 * x) * math.cos(10.0 * x)
        dt *= self.ritmo
        if self._modo == self.SUELTA:
            self.t += self._vel * dt
            if self.t >= dura:
                self.t, self._modo = 0.0, self.CORRE
        elif self._modo == self.CORRE:
            antes = self.t
            self.t += dt
            if self.t >= dura:
                self.t -= dura
                antes = -1.0
            if not self._senalado and antes < meta <= self.t:                 # la vuelta de una elección acaba aquí
                self.t, self._modo = meta, self.QUIETO
        elif self._modo == self.VUELVE:
            falta = (meta - self.t) % dura
            avanza = self._vel * dt
            if falta <= avanza or falta > dura - 1e-3:
                self.t, self._modo = meta, self.QUIETO
            else:
                self.t = (self.t + avanza) % dura
        self._repinta()
        return self._modo != self.QUIETO or self._dedo >= 0.0 or self._brinco >= 0.0


# ------------------------------------------------------------------------------------------------------------------------------ el widget
def _a_la_vista(w):
    return ui.vivo(w) and w.isVisible() and not w.window().isMinimized()


def latido_de(widget, clave):
    """El Latido de un widget que se pinta a mano (se crea la primera vez): se mueve al señalarlo y se aprieta al pulsarlo."""
    lat = getattr(widget, '_latido_op', None)
    if lat is None:
        lat = widget._latido_op = Latido(clave, widget.update, lambda: _a_la_vista(widget))
        widget._latido_dedo = _Dedo(widget, lat)
        if widget.underMouse():
            lat.senalar(True)
    elif lat.clave != clave:
        lat.poner(clave)
    return lat


def pintar_latido(p, lat, rect, q=None, a=1.0):
    r = QRectF(rect)
    if lat.escala != 1.0:
        d = r.width() * (1.0 - lat.escala) / 2.0
        r = r.adjusted(d, d, -d, -d)
    if lat.reposa():
        mo.dibujar_quieto(p, lat.clave, r, q, a)
    elif abs(lat.giro) > 0.3 or lat.escala > 1.0:                             # (v6.15: crece y se ladea sin que su hueco lo corte)
        c = r.center()

        def ladeado(l):
            with mo._en(l, c.x(), c.y(), 1.0, lat.giro):
                mo.dibujar(l, lat.clave, r.translated(-c), lat.t, q, a, True)
        borde_suave.pintar(p, QRectF(rect), 0.05 * rect.width(), ladeado)
    else:
        mo.dibujar(p, lat.clave, r, lat.t, q, a)


def pintar_en(p, widget, clave, rect, q=None, a=1.0):
    """En el paintEvent de cualquier widget: su dibujo en `rect`, ya con vida propia."""
    pintar_latido(p, latido_de(widget, clave), rect, q, a)


class MotionOpcion(QWidget):
    """Un hueco con el dibujo de una opción. `caja`: con su cajita redondeada detrás (las filas de un panel)."""

    def __init__(self, clave, lado=32, padre=None, color=None, caja=False, tenue=False, viva=False):
        """`viva`: sin que nadie la señale (un vacío, donde es lo único que se mueve)."""
        super().__init__(padre)
        self._lado, self._color, self._caja, self._a, self._meta = int(lado), color, bool(caja), 1.0, 1.0
        self._antes, self._t_relevo, self._viva = None, 1.0, bool(viva)
        self.latido = Latido(clave, self.update, lambda: _a_la_vista(self), ritmo=1.3 if lado <= 56 else 1.05)
        self.setFixedSize(self._lado, self._lado)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        if tenue:
            self._a = self._meta = APAGADO

    @property
    def clave(self):
        return self.latido.clave

    def vigila(self, *widgets):
        """Se mueve con el ratón sobre cualquiera de ellos (la fila entera) y se aprieta al pulsarlos."""
        for w in widgets:
            w.installEventFilter(self)
        return self

    def eventFilter(self, obj, e):
        t = e.type()
        if t == QEvent.Type.Enter:
            self.latido.senalar(True)
        elif t in (QEvent.Type.Leave, QEvent.Type.Hide):
            self.latido.senalar(False)
        elif t == QEvent.Type.MouseButtonPress and e.button() == Qt.MouseButton.LeftButton and isinstance(obj, QAbstractButton):
            self.latido.pulsar()
        return False

    def poner(self, clave, color=None, animar=True):
        """Otro dibujo en el mismo sitio: el de antes se va y el nuevo da una vuelta."""
        if color is not None:
            self._color = color
        if clave == self.latido.clave:
            self.update()
            return self
        if animar and _a_la_vista(self) and not mov.quieto():
            self._antes, self._t_relevo = (self.latido.clave, self.latido.t), time.perf_counter()
            self.latido.poner(clave)
        else:
            self.latido.clave = clave
            self.latido.quieta()
            self.update()
        return self

    def vuelta(self):
        self.latido.vuelta()

    def elegir(self, si, animar=True):
        """Encendido si es la opción elegida (y entonces da una vuelta); si no, apagado."""
        meta = 1.0 if si else APAGADO
        if meta != self._meta:
            self._a = self._meta = meta
            if si and animar:
                self.latido.vuelta()
            self.update()

    def color(self, color):
        if color != self._color:
            self._color = color
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        q = mo.con_color(mo.paleta(self), self._color)
        if self._caja:
            s = mo.piel()
            if s is not None:                                                 # (el cuadrito de la piel, y el dibujo en la tinta que pida)
                r = r.adjusted(2, 2, -2, -2)
                t = s.cuadro_icono(p, r, _estado(encima=1.0 if self.latido._senalado else 0.0, elegido=1.0 if self._meta >= 1.0 else 0.0, semilla=sum(map(ord, self.clave)), nivel=2))
                q = mo.con_color(mo.segun_tinta(t.color if t is not None else None, vestido.cara_de(s, 'cuadro_icono', self._meta >= 1.0, 2), self._meta >= 1.0), self._color)
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(mo._k(q.c, 0.07))
                rad = vestido.radio(self._lado * 0.27, self._lado)
                p.drawRoundedRect(r, rad, rad)
            r = r.adjusted(5, 5, -5, -5)
        p.setClipRect(QRectF(self.rect()))
        a = self._a if self.isEnabled() else 0.35
        if self._antes is not None:
            u = mov.sale((time.perf_counter() - self._t_relevo) / 0.22)
            if u >= 1.0:
                self._antes = None
            else:
                mo.dibujar(p, self._antes[0], r.translated(0, -r.height() * 0.35 * u), self._antes[1], q, a * (1 - u))
                mo.dibujar(p, self.latido.clave, r.translated(0, r.height() * 0.35 * (1 - u)), self.latido.t, q, a * u)
                p.end()
                return
        pintar_latido(p, self.latido, r, q, a)
        p.end()

    def showEvent(self, e):
        super().showEvent(e)
        if self._viva:
            self.latido.senalar(True)

    def hideEvent(self, e):
        self.latido.senalar(False)
        self.latido.quieta()
        self._antes = None
        super().hideEvent(e)


# ------------------------------------------------------------------------------------------------------------------------------ los grandes
class _Golpe(QWidget):
    """El estallido, en una capa que no molesta al ratón y se borra sola."""

    def __init__(self, ventana, centro, tam, semilla):
        super().__init__(ventana)
        self._tam, self._semilla, self._t, self._piel = float(tam), semilla, 0.0, mo.piel()
        self._dura = getattr(self._piel, 'DUR_GOLPE', 0.55) if self._piel is not None else 0.55
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        m = int(tam * 1.5)
        self.setGeometry(int(centro.x()) - m, int(centro.y()) - m, 2 * m, 2 * m)
        self.show()
        self.raise_()
        reloj().pedir(self)

    def paso(self, dt):
        self._t += dt
        if self._t >= self._dura:
            self.hide()
            self.deleteLater()
            return False
        self.update()
        return True

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c, u = QPointF(self.width() / 2.0, self.height() / 2.0), min(1.0, self._t / self._dura)
        if self._piel is not None:
            self._piel.golpe(p, c, u, self._tam, self._semilla)
        else:
            q = mo.paleta_cartel(False)
            carteles._estalla(p, c.x(), c.y(), u, self._tam * 0.7, (q.a, q.b, q.d), 14, self._semilla)
        p.end()


def golpe_en(widget, punto=None, tam=90, semilla=0):
    """Al elegir algo: el estallido sale de ahí (`punto`, en coordenadas del widget; sin él, su centro). Nada con «reducir animaciones»."""
    if mov.quieto() or not _a_la_vista(widget):
        return
    v = widget.window()
    c = widget.mapTo(v, QPointF(widget.rect().center()) if punto is None else QPointF(punto)) if widget is not v else QPointF(punto or widget.rect().center())
    _Golpe(v, c, tam, semilla)


class Cartel(QWidget):
    """Un dibujo de carteles.py en su hueco. `viva`: se mueve sin que lo señalen (una pantalla vacía). `poner(**datos)`: lo que cambia se ve al momento."""

    def __init__(self, clave, ancho=0, alto=150, padre=None, viva=False, radio=14, vacia=True, **datos):
        """`vacia`: con `viva`, la apariencia puede poner ahí SU pantalla vacía; False = siempre este dibujo (la guía, las ventanas)."""
        super().__init__(padre)
        self._vacia = bool(vacia)
        self._datos, self._viva, self._radio, self._a = dict(datos), bool(viva), radio, 1.0
        self.latido = Latido(clave, self.update, lambda: _a_la_vista(self), carteles, 1.0)
        self.setFixedHeight(int(alto))
        if ancho:
            self.setFixedWidth(int(ancho))
        else:
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    vigila = MotionOpcion.vigila

    def eventFilter(self, _obj, e):
        if e.type() in (QEvent.Type.Enter, QEvent.Type.Leave, QEvent.Type.Hide) and not self._viva:
            self.latido.senalar(e.type() == QEvent.Type.Enter and self._a >= 1.0)
        return False

    def cambiar(self, clave, **datos):
        """Otra escena en el mismo hueco, desde su principio."""
        if clave == self.latido.clave and not datos:
            return
        self._datos = dict(datos)
        self.latido.clave = clave
        self.latido.quieta()
        if _a_la_vista(self):
            self.latido.desde(0.0)
            self.latido.senalar(self._viva)
        self.update()

    def poner(self, animar=True, desde=0.12, encendido=True, **datos):
        cambia = any(self._datos.get(k) != v for k, v in datos.items()) or (encendido and self._a < 1.0)
        self._datos.update(datos)
        self._a = 1.0 if encendido else 0.30
        if not encendido:
            self.latido.senalar(False)
        if cambia and animar and encendido and _a_la_vista(self):
            self.latido.desde(desde)
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        if self._viva:
            self.latido.desde(0.0)
            self.latido.senalar(True)

    def hideEvent(self, e):
        self.latido.senalar(False)
        self.latido.quieta()
        super().hideEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(borde_suave.SUAVE)                                  # (v6.15: sin esto, las ilustraciones salían con los bordes en escalera)
        r, s = QRectF(self.rect()), mo.piel()
        if self._viva and self._vacia and s is not None and type(s).vacio is not pieles_base().vacio:                        # (la pantalla vacía que dibuja esa apariencia)
            m = 0.07 * r.height()                                            # (encogida ese poco, nada de lo que salta llega al borde)
            borde_suave.pintar(p, r, m, lambda q: s.vacio(q, r.adjusted(m * 1.6, m, -m * 1.6, -m), _estado(t=self.latido.t if not self.latido.reposa() else 1.0)))
        else:
            carteles.cartel(p, self.latido.clave, r, self.latido.t, None, vestido.radio(self._radio, self.height()), self._a, **self._datos)
        p.end()


def cartel_en(p, widget, clave, rect, viva=False, a=1.0, **datos):
    """Un cartel en el paintEvent de un widget que se pinta a mano: una línea y ya se mueve al señalarlo (o siempre, con `viva`)."""
    lat = getattr(widget, '_latido_cartel', None)
    if lat is None:
        lat = widget._latido_cartel = Latido(clave, widget.update, lambda: _a_la_vista(widget), carteles, 1.0)
        if not viva:
            widget._latido_dedo_c = _Dedo(widget, lat)
    if viva:
        lat.senalar(True)
    s, r = mo.piel(), QRectF(rect)
    if viva and s is not None and type(s).vacio is not pieles_base().vacio:
        s.vacio(p, r, _estado(t=lat.t))
    else:
        carteles.cartel(p, lat.clave, r, lat.t, None, vestido.radio(14, r.height()), a, **datos)


def pieles_base():
    from pieles.base import Piel
    return Piel


def _estado(**k):
    from pieles.base import Estado
    return Estado(**k)


class TarjetaCartel(QAbstractButton):
    """Una opción grande: su cartel, su nombre (y el icono de su programa). La elegida lleva el aro y su check; señalada, sube y se mueve; al elegirla, golpe."""
    ALTO_PIE = 62

    def __init__(self, clave, nombre, elegida=False, logo=None, alto=268, padre=None, **datos):
        super().__init__(padre)
        self.setText(str(nombre))
        self._datos, self._logo = dict(datos), logo
        self._sel, self._res, self._foco = bool(elegida), ui.Resorte(1.0 if elegida else 0.0, 420.0, 30.0), ui.Resorte(0.0, 320.0, 22.0)
        self.latido = Latido(clave, self.update, lambda: _a_la_vista(self), carteles, 1.0)
        self._visto = Latido('usar', self.update, lambda: _a_la_vista(self), ritmo=1.0)
        self.setFixedHeight(int(alto))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def elegir(self, si, animar=True):
        if bool(si) == self._sel:
            return
        self._sel = bool(si)
        self._res.objetivo = 1.0 if si else 0.0
        ui.motor_resortes.pedir(self)
        if si and animar and _a_la_vista(self):
            self._visto.desde(0.0)
            self.latido.desde(0.10)
            golpe_en(self, None, max(120, self.height() * 0.55), id(self) >> 4 & 7)

    def paso_resorte(self, dt):
        sigue = self._res.paso(dt)
        sigue = self._foco.paso(dt) or sigue
        self.update()
        return sigue

    def _encima(self, si):
        self._foco.objetivo = 1.0 if si else 0.0
        ui.motor_resortes.pedir(self)
        self.latido.senalar(si)

    def enterEvent(self, e):
        self._encima(True)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._encima(False)
        super().leaveEvent(e)

    def hideEvent(self, e):
        self.latido.senalar(False)
        self.latido.quieta()
        super().hideEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        q, s = mo.paleta(self), mo.piel()
        foco, sel = max(0.0, min(1.0, self._foco.x)), max(0.0, min(1.0, self._res.x))
        baja = 1.5 if self.isDown() else 0.0
        r = QRectF(self.rect()).adjusted(4, 7 - 4 * foco + baja, -4, -7 - 4 * foco + baja)
        rad = vestido.radio(18.0, r.height())
        tinta = q.c
        if s is not None:
            t = s.tarjeta(p, r, _estado(encima=foco, elegido=sel, pulsado=1.0 if self.isDown() else 0.0, semilla=len(self.text())))
            tinta = t.color if t is not None else tinta
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(mo._k('#000000', 0.20 + 0.10 * foco))
            p.drawRoundedRect(r.translated(0, 3 + 3 * foco), rad, rad)
            p.setBrush(ui.QColor('#13203A' if foco > 0.5 else '#0F1A30'))
            p.setPen(QPen(ui.QColor('#22314E'), 1.0))
            p.drawRoundedRect(r, rad, rad)
        c = r.adjusted(9, 9, -9, -self.ALTO_PIE)
        carteles.cartel(p, self.latido.clave, c, self.latido.t, None, max(4.0, rad - 7.0), 0.70 + 0.30 * max(sel, foco), **self._datos)
        x = r.x() + 18
        cy = r.bottom() - self.ALTO_PIE / 2.0 + 1
        if self._logo is not None:
            p.drawPixmap(QRectF(x, cy - 17, 34, 34), self._logo, QRectF(self._logo.rect()))
            x += 46
        f = ui.fuente(16, peso='negrita')
        ancho = r.right() - 14 - x
        while f.pixelSize() > 11 and QFontMetricsF(f).horizontalAdvance(self.text()) > ancho:
            f.setPixelSize(f.pixelSize() - 1)
        p.setFont(f)
        p.setPen(ui.QColorReal(tinta))
        p.drawText(QRectF(x, cy - 20, ancho, 40), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), QFontMetricsF(f).elidedText(self.text(), Qt.TextElideMode.ElideRight, ancho))
        if sel > 0.01 and s is None:                                          # (con piel, el aro y la marca de la elegida son los suyos)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(mo._k(q.a, sel), 2.6))
            p.drawRoundedRect(r.adjusted(1.3, 1.3, -1.3, -1.3), rad - 1.3, rad - 1.3)
            lado = 38.0 * max(0.0, self._res.x)
            en = QPointF(c.right() - 24, c.top() + 24)
            mo._o(p, en.x(), en.y(), lado / 2.0 - 1.0, q.p)
            pintar_latido(p, self._visto, QRectF(en.x() - lado / 2, en.y() - lado / 2, lado, lado), q)
        p.end()


# ------------------------------------------------------------------------------------------------------------------------------ iconos vivos
class _Dibujo(QIconEngine):
    """Un QIcon que pinta el instante en que va su Latido. (Qt solo lo copiaría con addPixmap o setIsMask, y aquí nadie los usa: `clone` no se puede hacer
    en Python sin que el objeto acabe con dos dueños.)"""

    def __init__(self, latido, paleta):
        super().__init__()
        self.latido, self.paleta = latido, paleta

    def paint(self, p, rect, modo, _estado):
        r, lat = QRectF(rect), self.latido
        r.setWidth(min(r.width(), r.height()))
        pintar_latido(p, lat, r, self.paleta(), 0.38 if modo == QIcon.Mode.Disabled else 1.0)

    def pixmap(self, tam, modo, estado):
        pm = QPixmap(tam)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        self.paint(p, QRectF(0, 0, tam.width(), tam.height()), modo, estado)
        p.end()
        return pm


class _Dedo(QObject):
    """El ratón sobre un botón con dibujo."""

    def __init__(self, boton, latido):
        super().__init__(boton)
        self.latido = latido
        boton.installEventFilter(self)

    def eventFilter(self, obj, e):
        if not ui.vivo(obj):                                                  # v6.15: al destruirse aún se oculta, y Python ya lo da por borrado
            return False
        t = e.type()
        if t == QEvent.Type.Enter:
            self.latido.senalar(obj.isEnabled())
        elif t in (QEvent.Type.Leave, QEvent.Type.Hide):
            self.latido.senalar(False)
        elif t == QEvent.Type.MouseButtonPress and obj.isEnabled():
            self.latido.pulsar()
        return False


def _paleta_boton(boton):
    """Sobre el botón principal, en su color de letra; en los demás, los colores de la apariencia."""
    tipo = boton.property('tipo') or ''
    if tipo in ('primario', 'exito', 'peligro_fuerte', 'cancelar_go') or (boton.isCheckable() and boton.isChecked() and tipo != 'fantasma'):
        if vestido.AP is not None:
            cara, letra = vestido._pinta_de(tipo if tipo != 'secundario' else 'primario', vestido.en_fondo(boton))
            return mo.de_un_color(letra, cara)
        return mo.de_un_color(ui.texto_acento() if tipo == 'primario' else '#FFFFFF', ui.ACCENT)
    if tipo == 'fantasma':
        return mo.paleta(boton)
    if vestido.PIEL is not None:                                              # (v6.15: Hélice pone botones oscuros sobre papel crema: el dibujo, en la tinta del botón y no en la del panel)
        cara, letra = vestido._pinta_de(tipo or 'secundario', vestido.en_fondo(boton))
        return mo.segun_tinta(letra, cara)
    return mo.paleta()


def en_boton(boton, clave, lado=22):
    """Pone el dibujo como icono del botón (y lo devuelve, para escribirlo en la misma línea en que se crea)."""
    viejo = getattr(boton, '_latido', None)
    if viejo is not None:
        if viejo.clave != clave:
            viejo.poner(clave)
        return boton
    latido = Latido(clave, boton.update, lambda: _a_la_vista(boton))
    boton._latido = latido
    boton._latido_dedo = _Dedo(boton, latido)
    boton.setIcon(QIcon(_Dibujo(latido, lambda b=weakref.ref(boton): _paleta_boton(b()) if b() is not None else mo.paleta())))
    boton.setIconSize(QSize(int(lado) + (6 if vestido.AP is None and boton.text() else 0), int(lado)))      # (la hoja de estilos pega el icono al texto)
    return boton


NAV = {'inicio': 'nav_inicio', 'nuevo': 'nav_estilo', 'editor': 'nav_corrector', 'efectos': 'nav_efectos', 'ajustes': 'nav_ajustes', 'registro': 'nav_registro'}


def _nombre(c):
    return c.name() if hasattr(c, 'name') else (ui.QColorReal(c) if vestido.PIEL is not None else ui.QColor(c)).name()      # (con piel, la tinta ya es la buena)


def pintar_nav(p, duenio, clave, lado, color, hueco, encima, pulsado):
    """Un icono de la isla, centrado en el 0,0 del lápiz: un gesto corto al pasar por encima y un apretón (y otro gesto) al pulsar; quieto el resto del
    tiempo. False si esa clave no tiene dibujo (entonces, el icono de siempre)."""
    dibujo = NAV.get(clave)
    if dibujo is None:
        return False
    estado = duenio.__dict__.setdefault('_latidos_nav', {})
    if clave not in estado:
        estado[clave] = [Latido(dibujo, duenio.update, lambda: _a_la_vista(duenio)), False, False]
    e = estado[clave]
    lat, antes_encima, antes_pulsado = e
    e[1], e[2] = bool(encima), bool(pulsado)
    if pulsado and not antes_pulsado:
        lat.pulsar()
    if (encima and not antes_encima) or (antes_pulsado and not pulsado):
        lat.vuelta()
    pintar_latido(p, lat, QRectF(-lado / 2.0, -lado / 2.0, lado, lado), mo.de_un_color(_nombre(color), _nombre(hueco)))
    return True


def _hoja_menu(lado):
    lados = '6px 22px 6px 14px' if vestido.AP is None else '7px 40px 7px 22px'                 # (con piel, cada opción lleva su aire alrededor)
    return f'QMenu {{ icon-size: {lado}px; }} QMenu::item {{ padding: {lados}; }} QMenu::icon {{ padding-left: 12px; }}'


class _Senalada(QObject):
    """La opción del menú bajo el ratón (o las flechas): solo ella se mueve."""

    def __init__(self, menu):
        super().__init__(menu)
        self._menu, self._la = weakref.ref(menu), None
        menu.hovered.connect(self._cambia)
        menu.aboutToHide.connect(lambda: self._cambia(None))

    def _cambia(self, accion):
        nuevo = getattr(accion, '_latido', None) if accion is not None else None
        if nuevo is not self._la:
            if self._la is not None:
                self._la.senalar(False)
            self._la = nuevo
            if nuevo is not None:
                nuevo.senalar(True)


def en_menu(accion, clave, lado=30, color=None):
    """El dibujo de una opción de un ui.Menu; se mueve solo la señalada."""
    menu = accion.parent()
    if getattr(menu, '_senalada', None) is None:
        menu._senalada = _Senalada(menu)
        menu.setStyleSheet(_hoja_menu(int(lado)))
        menu._dibujos = []
    ref_m, ref_a = weakref.ref(menu), weakref.ref(accion)

    def repinta():
        m, a = ref_m(), ref_a()
        if m is not None and a is not None:
            m.update(m.actionGeometry(a))

    def colores():
        a = ref_a()
        if a is not None and a.isCheckable() and a.isChecked():               # (la elegida: su píldora va rellena del acento)
            return mo.de_un_color(vestido.AP.sobre_acento, vestido.AP.acento) if vestido.AP is not None else mo.de_un_color(ui.texto_acento(), ui.ACCENT)
        return mo.con_color(mo.paleta(), color)
    latido = Latido(clave, repinta, lambda: ref_m() is not None and ref_m().isVisible())
    accion._latido, accion._color_dibujo = latido, color
    menu._dibujos.append((accion, latido))                                    # (el menú los guarda: si no, Python los suelta)
    accion.setIcon(QIcon(_Dibujo(latido, colores)))
    accion.setIconVisibleInMenu(True)
    return accion


def pintar_accion(p, accion, r, tinta, elegida=False):
    """El dibujo de esa opción dentro de `r`, para quien pinta el menú entero a mano (piel_ui.menu). Devuelve lo que ocupa: 0 si esa opción no lleva dibujo."""
    lat = getattr(accion, '_latido', None)
    if lat is None:
        return 0.0
    lado = min(30.0, r.height() - 2.0)
    a = 1.0 if accion.isEnabled() else 0.4
    pintar_latido(p, lat, QRectF(r.x(), r.center().y() - lado / 2.0, lado, lado), mo.de_un_color(_nombre(tinta)) if elegida else mo.con_color(mo.paleta(), accion._color_dibujo), a)
    return lado + 10.0


def agregar(menu, clave, texto, fn, elegida=False, lado=30, color=None):
    """menu.agregar con su dibujo; `elegida`: la opción en uso (píldora rellena, sin «✓» delante)."""
    a = menu.agregar(str(texto).replace('✓', '').strip(), fn)
    if elegida:
        a.setCheckable(True)
        a.setChecked(True)
    return en_menu(a, clave, lado, color) if clave else a


class ChipVivo(ui.Chip):
    """Un ui.Chip con su dibujo delante del texto."""

    def __init__(self, texto, color, comando, clave, alto=30, tam=13, color_dibujo=None):
        super().__init__(texto, color, comando, alto=alto, tam=tam)
        self._clave, self._color_dibujo = clave, color_dibujo
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def _lado_dibujo(self):
        return self.height() - 4.0

    def sizeHint(self):
        return super().sizeHint() + QSize(int(self._lado_dibujo()), 0)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        c = ui.QColor(self._color) if self.isEnabled() else ui.QColor('#3A4A66')
        s = mo.piel()
        if s is not None:
            t = s.chip(p, r, _estado(encima=self._h, elegido=1.0 if self._lleno else 0.0, pulsado=1.0 if self.isDown() else 0.0, activo=self.isEnabled()))
            c = ui.QColorReal(t.color) if t is not None else c
        else:
            fondo = ui.mezclar(c, '#0D1627', (0.22 if self._lleno else 0.0) + (0.12 if self._comando else 0.0) * self._h)
            if not self._lleno and self._h < 0.01:
                fondo = Qt.BrushStyle.NoBrush
            p.setPen(QPen(c, 1))
            p.setBrush(fondo)
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        lado = self._lado_dibujo()
        pintar_en(p, self, self._clave, QRectF(7, (self.height() - lado) / 2.0, lado, lado), mo.con_color(mo.paleta(), self._color_dibujo), 1.0 if self.isEnabled() else 0.4)
        p.setPen(c if self.isEnabled() else ui.QColor('#5A6B87'))
        p.setFont(self.font())
        x = 7 + lado + 6
        p.drawText(QRectF(x, 0, self.width() - x - 6, self.height()), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), self.text())
        p.end()


# ------------------------------------------------------------------------------------------------------------------------------ un mosaico de opciones
class Mosaico(QWidget):
    """Unas pocas opciones, cada una con su dibujo encima de su nombre. La pastilla de la elegida viaja estirándose y encaja; la señalada se mueve."""
    elegida = Signal(str)
    repetida = Signal(str)                                                    # (se toca la que ya estaba: volver a oírla)

    def __init__(self, opciones, actual=None, lado=44, tam=12, padre=None, columnas=0, vivos=False):
        """`opciones`: [(valor, nombre, clave del dibujo)]. `columnas`: 0 = todas en una fila. `vivos`: los dibujos, con los colores de los carteles
        (formas llenas que no necesitan contraste de línea fina)."""
        super().__init__(padre)
        self._ops = [(str(v), str(n), c) for v, n, c in opciones]
        self._lado, self._f = int(lado), ui.fuente(tam, peso='medio')
        self._sel = next((i for i, o in enumerate(self._ops) if o[0] == actual), -1)
        self._encima, self._hunde = -1, -1
        self._cols = min(int(columnas) or len(self._ops), len(self._ops))
        self._filas, self._alto = -(-len(self._ops) // self._cols), int(lado) + 36
        self._era, self._vivos = -1, bool(vivos)
        self._de, self._res = None, ui.Resorte(1.0, 380.0, 34.0)              # (de dónde sale la pastilla, y cuánto lleva del viaje)
        self._latidos = [Latido(c, self.update, lambda: _a_la_vista(self)) for _v, _n, c in self._ops]
        self.setFixedHeight(self._filas * self._alto + 6 * (self._filas - 1))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def valor(self):
        return self._ops[self._sel][0] if self._sel >= 0 else None

    def poner(self, valor, animar=True):
        i = next((k for k, o in enumerate(self._ops) if o[0] == str(valor)), -1)
        if i == self._sel:
            return
        de = self._pastilla() if self._sel >= 0 else None
        self._era, self._sel = self._sel, i
        if i >= 0 and animar and de is not None and _a_la_vista(self) and not mov.quieto():
            self._de = de
            self._res.poner(0.0)
            self._res.objetivo = 1.0
            ui.motor_resortes.pedir(self)
            self._latidos[i].vuelta()
        else:
            self._de = None
            self._res.poner(1.0)
            self.update()

    def paso_resorte(self, dt):
        sigue = self._res.paso(dt)
        self.update()
        return sigue

    def _rect(self, i):
        w = (self.width() - 6.0 * (self._cols - 1)) / self._cols
        return QRectF((i % self._cols) * (w + 6.0), (i // self._cols) * (self._alto + 6.0), w, self._alto)

    def _pastilla(self):
        """Dónde está ahora la pastilla: en su sitio, o de camino, estirada en la dirección en que va."""
        b = self._rect(self._sel)
        if self._de is None:
            return b
        x, v = max(0.0, min(1.0, self._res.x)), self._res.v
        a = self._de
        r = QRectF(a.x() + (b.x() - a.x()) * x, a.y() + (b.y() - a.y()) * x, a.width() + (b.width() - a.width()) * x, a.height() + (b.height() - a.height()) * x)
        return estirada(r, (b.x() - a.x()) * v * 0.022)

    def _en(self, punto):
        return next((i for i in range(len(self._ops)) if self._rect(i).contains(punto)), -1)

    def _senala(self, i):
        if i != self._encima:
            if self._encima >= 0:
                self._latidos[self._encima].senalar(False)
            self._encima = i
            if i >= 0:
                self._latidos[i].senalar(True)
            self.update()

    def mouseMoveEvent(self, e):
        self._senala(self._en(e.position()))

    def leaveEvent(self, e):
        self._senala(-1)
        super().leaveEvent(e)

    def hideEvent(self, e):
        self._senala(-1)
        super().hideEvent(e)

    def mousePressEvent(self, e):
        i = self._en(e.position())
        if e.button() == Qt.MouseButton.LeftButton and i >= 0:
            self._latidos[i].pulsar()
            if i != self._sel:
                golpe_en(self, self._rect(i).center(), 64, i)
            self._toma(i)

    def _toma(self, i):
        if i != self._sel:
            self.poner(self._ops[i][0])
            self.elegida.emit(self._ops[i][0])
        elif i >= 0:
            self.repetida.emit(self._ops[i][0])

    def keyPressEvent(self, e):
        paso = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: -self._cols, Qt.Key.Key_Down: self._cols}.get(e.key())
        if paso and 0 <= self._sel + paso < len(self._ops):
            self._toma(self._sel + paso)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        q, n, s = mo.paleta(self), len(self._ops), mo.piel()
        rad = vestido.radio(12.0, self._alto)
        p.setPen(Qt.PenStyle.NoPen)
        viaje, tintas = max(0.0, min(1.0, self._res.x)), [None] * n
        for i in range(n):
            if s is not None:                                                 # cada opción, una tarjeta de la piel; la elegida se enciende mientras la otra se apaga
                elegida = viaje if i == self._sel else 1.0 - viaje if self._de is not None and i == self._era else 0.0
                tintas[i] = ui._piel.superficie(p, self._rect(i), self, n=2, encima=1.0 if i == self._encima else 0.0, elegido=elegida, s=i + 1).color
                continue
            p.setBrush(mo._k(q.c, 0.10 if i == self._encima else 0.05))
            p.drawRoundedRect(self._rect(i), rad, rad)
        if self._sel >= 0 and s is None:
            r = self._pastilla()
            p.setBrush(mo._k(q.a, 0.16))
            p.setPen(QPen(mo._k(q.a), 2.0))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), rad - 1, rad - 1)
        p.setFont(self._f)
        fm = QFontMetricsF(self._f)
        for i, (_v, nombre, _clave) in enumerate(self._ops):
            r, lat, sel = self._rect(i), self._latidos[i], i == self._sel
            p.save()
            p.setClipRect(r)
            lado, sube = (self._lado, 0.0) if s is None else (self._lado - 5.0, 6.0)      # (las tarjetas de una piel tienen canto o borde: el dibujo y el nombre, más arriba)
            tono = q if s is None else mo.segun_tinta(tintas[i], vestido.cara_de(s, 'tarjeta', sel, 2), sel)
            if self._vivos and not tono.uno:
                tono = mo.paleta_cartel(False)
            pintar_latido(p, lat, QRectF(r.center().x() - lado / 2.0, r.top() + 8, lado, lado), tono, 1.0 if sel or self._vivos or i == self._encima else APAGADO)
            p.restore()
            p.setPen(mo._k(str(ui.QColorReal(tintas[i]).name()), 1.0 if sel else 0.82) if s is not None else ui.QColor('#FFFFFF' if sel else '#B8C4D8'))
            p.drawText(QRectF(r.x() + 4, r.bottom() - 26 - sube, r.width() - 8, 20), int(Qt.AlignmentFlag.AlignCenter),
                       fm.elidedText(nombre, Qt.TextElideMode.ElideRight, r.width() - 8))
        if s is not None:                                                     # la palomita de la elegida: salta a su esquina y la otra se recoge
            for i, k in ((self._era, 1.0 - viaje if self._de is not None else 0.0), (self._sel, min(1.15, max(0.0, self._res.x)))):
                if i >= 0 and k > 0.03:
                    r = self._rect(i)
                    mo.insignia(p, r.right() - 14.0, r.top() + 14.0, 8.5 * k)
        if self.hasFocus() and self._sel >= 0:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(mo._k(q.c, 0.6), 1.0, Qt.PenStyle.DotLine))
            p.drawRoundedRect(self._rect(self._sel).adjusted(4, 4, -4, -4), rad - 3, rad - 3)
        p.end()


# ------------------------------------------------------------------------------------------------------------------------------ la física de los controles
def estirada(r, empuje, tope=12.0):
    """La pastilla que viaja: se alarga hacia atrás y se afina un poco; quieta, tal cual. `empuje`: px (con signo) que da su velocidad."""
    e = max(-tope, min(tope, empuje))
    if abs(e) < 0.4:
        return r
    fino = abs(e) * 0.10
    return QRectF(r.x() - max(0.0, e), r.y() + fino, r.width() + abs(e), r.height() - 2 * fino)


def pintar_deslizador(s, res, agarrado):
    """Un QSlider horizontal: el carril lleno hasta el tirador, que crece al señalarlo, se hunde al cogerlo y se estira hacia donde corre.
    `res`: un Resorte cuya x va de 0 (reposo) a 1 (señalado o cogido); su v la pone quien arrastra."""
    op = QStyleOptionSlider()
    s.initStyleOption(op)
    p = QPainter(s)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    w, cy, rad = float(s.width()), s.height() / 2.0, 9.0
    k = (s.value() - s.minimum()) / max(1, s.maximum() - s.minimum())
    if op.upsideDown:
        k = 1.0 - k
    x = rad + k * (w - 2 * rad)
    if vestido.AP is not None:
        q = mo.paleta(s)
        carril, lleno, bola = mo._k(q.c, 0.20), mo._k(q.a), mo._k('#FFFFFF')
    else:
        carril, lleno, bola = ui.QColor('#1C2840'), ui.QColor(ui.ACCENT), ui.QColor('#FFFFFF')
    if not s.isEnabled():
        lleno, bola = carril, ui.QColor('#5A6B87')
    g = 2.6 + 0.8 * res.x
    p.setBrush(carril)
    p.drawRoundedRect(QRectF(2, cy - g, w - 4, 2 * g), g, g)
    p.setBrush(lleno)
    p.drawRoundedRect(QRectF(2, cy - g, max(2 * g, x - 2), 2 * g), g, g)
    r = 7.2 + 1.5 * res.x - (1.3 if agarrado else 0.0)
    if res.x > 0.02 and s.isEnabled() and not vestido.PLANO:
        c = type(lleno)(lleno)
        c.setAlpha(int(58 * min(1.0, res.x)))
        p.setBrush(c)
        p.drawEllipse(QPointF(x, cy), r + 4.5 * res.x, r + 4.5 * res.x)
    p.setBrush(bola)
    p.drawRoundedRect(estirada(QRectF(x - r, cy - r, 2 * r, 2 * r), getattr(s, '_corre', 0.0), 7.0), r, r)
    if agarrado and s.isEnabled():
        p.setBrush(lleno)
        p.drawEllipse(QPointF(x, cy), 2.6, 2.6)
    p.end()


def pintar_casilla(c, res):
    """Un QCheckBox: al marcarlo el cuadro se llena desde el centro, se pasa un poco y el check se dibuja. `res`: un Resorte de 0 a 1."""
    p = QPainter(c)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    v, lado, vivo_ = max(0.0, res.x), 17.0, c.isEnabled()
    cy = c.height() / 2.0
    q = mo.paleta(c)
    m = QPointF(1 + lado / 2, cy)
    rad = vestido.radio(5.0, lado)
    p.setPen(QPen(mo._k(q.c, (0.62 if c.underMouse() else 0.42) if vivo_ else 0.2), 1.5))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(m.x() - lado / 2 + 0.75, m.y() - lado / 2 + 0.75, lado - 1.5, lado - 1.5), rad, rad)
    if v > 0.02:
        s = lado * v
        relleno = mo._k(q.a) if vestido.AP is not None else ui.QColor(ui.ACCENT)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(relleno if vivo_ else mo._k(q.c, 0.25))
        p.drawRoundedRect(QRectF(m.x() - s / 2, m.y() - s / 2, s, s), rad * v, rad * v)
        mo._palomita(p, m.x(), m.y(), lado / 21.0, vestido.AP.sobre_acento if vestido.AP is not None else ui.texto_acento(), 1.0, mov.lim((v - 0.25) / 0.7), 2.2)
    if c.text():
        p.setFont(c.font())
        color = c.palette().color(c.foregroundRole())
        p.setPen(color if vivo_ else ui.QColor('#5A6B87'))
        p.drawText(QRectF(lado + 9, 0, c.width() - lado - 9, c.height()), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), c.text())
    p.end()
