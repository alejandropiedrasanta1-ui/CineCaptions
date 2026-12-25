# CineCaptions · By Cinema Productions
# 1_codigo/escenario_ui.py — v6.14: el «Escenario» (propuesta C): la composición de página entera y las piezas sueltas (título, cúpula, teclas, muelle, globo, cartas grandes).
"""
escenario_ui.py  (v6.14)
------------------------
El usuario eligió la propuesta C, «Escenario», entre tres de página entera: un protagonista de pie en su pedestal, las opciones flotando alrededor, la palabra gigante por
delante y el muelle abajo. Todo lo dibuja la piel de la apariencia. Un solo juego de piezas para todas las páginas:

LA COMPOSICIÓN (Efectos y Estilo), en un solo lienzo (escena_lienzo.Escena: lo que hay que saber de sus piezas está allí)
    Escenario(padre)                    pedestal, vídeo, título, letrero, cartas a los lados, teclas junto al vídeo, muelle y cúpula
        .poner_fichas(lista, elegida, animar)    las opciones (escena_lienzo.Ficha). señal elegida(str)
        .elegir(ident)                  la carta vuela al pedestal y la que estaba vuelve a su sitio
        .derecha / .izquierda           [PiezaTecla | PiezaPalanca…]: las teclas junto al vídeo
        .entrada()                      la entrada (0,6 s). Sola al mostrarse; con la transición de página puesta, espera a que acabe
        .repartir(n, ancho, alto)       dónde van n cartas: a los dos lados, al tresbolillo, del mayor tamaño que quepa; si ni así se leen, por páginas
        .sitio = (cx, cy, d)            el pedestal, en unidades de la maqueta (1360×860)

LAS PIEZAS SUELTAS (Corrector y Ajustes), widgets de siempre para una página hecha de widgets
    Titulo(texto, padre)                .poner(px): px, la altura de una letra ancha; las estrechas salen más grandes
    Cupula(boton, padre)                el botón grande; `boton` es el de siempre, que manda en el texto y en si está activo
    Tecla(clave, nombre, al_pulsar, padre)       redonda, con su dibujo de motions_opciones. al_pulsar(tecla)
    Opcion(texto, elegida, al_pulsar, padre, cuantas)   un nombre del muelle; elegida() y cuantas() se preguntan al pintar
    Muelle(padre)                       .fila = [Opcion | Tecla…] · .ancho_natural(esc) · .ordenar(esc). La pastilla de la elegida se desliza
    Globo(padre, [widgets], ancho, al_cerrar)    lo que abre una tecla (Tecla, o una PiezaTecla del lienzo): .alternar(tecla) · .abrir(tecla) · .cerrar()
    CartasGrandes([(cartel, nombre, logo)], actual)     las tres cartas de Ajustes: la elegida viaja al centro. señal elegida(str)
"""
import math

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QFontMetricsF, QPainter, QTransform
from PySide6.QtWidgets import QAbstractButton, QApplication, QSizePolicy, QVBoxLayout, QWidget

import carteles
import motions_opciones as mo
import movimiento as mov
import opciones_ui
import piel_ui
import qt_kit as ui
import vestido
from escena_lienzo import (AIRE, ICONO, PIEL, SUAVE, Escena, Ficha, Foto, Pieza, PiezaCarta, PiezaChapa, PiezaCupula, PiezaFlecha, PiezaGolpe, PiezaInterruptor, PiezaLetrero, PiezaMuelle, PiezaPalanca, PiezaPedestal,  # noqa: F401
                           PiezaTecla, PiezaTexto, PiezaTitulo, PiezaTodo, PiezaVideo, Pose, Vuelo, anillo, atras, atras_mucho, cae, con_teclado, entre, lamina, pinta_cupula, que_llene, que_quepa)
from piel_ui import Estado
from qt_kit import QColorReal, Resorte, tr

ARRANCA = 0.10                                             # el instante de la entrada en el que espera, quieta, a que se abra la transición de página


# ======================================================================================================================== las piezas sueltas
class _ConFoco(QAbstractButton):
    """Recuerda si el foco le llegó con el teclado: solo entonces lo enseña."""

    def focusInEvent(self, e):
        self._foco_teclado = con_teclado(e.reason())
        self.update()
        super().focusInEvent(e)

    def focusOutEvent(self, e):
        self._foco_teclado = False
        self.update()
        super().focusOutEvent(e)


class Titulo(QWidget):
    """El nombre de la página, por delante del video. No estorba al ratón."""

    def __init__(self, texto, padre):
        super().__init__(padre)
        self._texto, self._pm, self._px = texto, None, 56
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def poner(self, px):
        self._px, self._pm = px, None
        self.update()

    def resizeEvent(self, e):
        self._pm = None

    def paintEvent(self, _e):
        if self._pm is None:
            f = que_llene(self._texto, self.width() - 0.8 * self._px, self._px * 0.72)
            self._pm = lamina(self.width(), self.height(), self.devicePixelRatioF(), lambda p: PIEL.titulo(p, QRectF(self.rect()).adjusted(0.36 * self._px, 0.36 * self._px, -0.36 * self._px, -0.36 * self._px), self._texto, f,      # (v6.15: el contorno y la sombra, dentro)
                                                                                               Estado(nivel=0)))
        QPainter(self).drawPixmap(0, 0, self._pm)


class Cupula(_ConFoco):
    """El botón grande de la página. `boton`: el de siempre, que manda en el texto y en si está activo."""
    AIRE = 0.13

    def __init__(self, boton, padre):
        super().__init__(padre)
        self._b = boton
        boton.installEventFilter(self)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(boton.text())
        self.clicked.connect(self._pulsar)
        self.setEnabled(boton.isEnabled())

    def _pulsar(self):
        import momentos
        momentos.golpe(self, tam=self.width() * 0.8)
        self._b.click()

    def eventFilter(self, o, ev):
        if ev.type() in (QEvent.Type.EnabledChange, QEvent.Type.Paint, QEvent.Type.UpdateRequest):
            self.setEnabled(o.isEnabled())
            self.update()
        return False

    def hitButton(self, pos):
        c = QRectF(self.rect()).center()
        return math.hypot(pos.x() - c.x(), pos.y() - c.y()) <= self.width() * (0.5 - self.AIRE * 0.7)

    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        if not self.isEnabled():
            p.setOpacity(0.45)
        d = self.width() * (1 - 2 * self.AIRE)
        r = QRectF((self.width() - d) / 2, (self.height() - d) / 2 - d * 0.02, d, d)
        e = piel_ui.estado(self, nivel=0, tipo='primario', encima=self.isEnabled() and self.underMouse(), pulsado=self.isDown(), foco=self.hasFocus())
        pinta_cupula(p, r, e, self._b.text())
        if piel_ui._por_teclado(self):
            anillo(p, r, e.foco, True)
        p.end()


class Tecla(_ConFoco):
    """Un botón redondo con solo su dibujo (que se mueve al señalarlo)."""

    def __init__(self, clave, nombre, al_pulsar, padre):
        super().__init__(padre)
        self._clave, self._abierta = clave, False
        self.setAccessibleName(nombre)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.clicked.connect(lambda: al_pulsar(self))

    def abierta(self, si):
        self._abierta = bool(si)
        self.update()

    def caja_en(self, widget):
        return QRect(self.mapTo(widget, QPoint(0, 0)), self.size())

    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        d = self.width() * 0.76
        r = QRectF((self.width() - d) / 2, (self.height() - d) / 2 - d * 0.06, d, d)
        e = piel_ui.estado(self, nivel=1, encima=self.underMouse(), pulsado=self.isDown(), elegido=self._abierta, foco=self.hasFocus())
        t = PIEL.tecla(p, r, e) or piel_ui.Tinta(PIEL.texto)
        k = d * ICONO
        c = r.center() + QPointF(t.dx, t.dy)
        opciones_ui.pintar_en(p, self, self._clave, QRectF(c.x() - k / 2, c.y() - k / 2, k, k), mo.segun_tinta(t.color))
        if piel_ui._por_teclado(self):
            anillo(p, r, e.foco, True)
        p.end()


class Opcion(_ConFoco):
    """Un nombre del muelle: un pincel (y pequeñito cuántas palabras lo llevan) o una pestaña. La pastilla de la elegida la pone el Muelle."""

    def __init__(self, texto, elegida, al_pulsar, padre, cuantas=None):
        super().__init__(padre)
        self._texto, self._elegida, self._cuantas = texto, elegida, cuantas
        self.setAccessibleName(texto)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.clicked.connect(lambda: (al_pulsar(), [w.update() for w in padre.fila]))

    def ancho(self, esc):
        self._f, self._fn = ui.fuente(15.5 * esc, peso='negrita'), ui.fuente(11 * esc, peso='medio')
        return math.ceil(QFontMetricsF(self._f).horizontalAdvance(self._texto) + 44 * esc)

    def caja(self):
        """El hueco de su pastilla."""
        return QRectF(self.rect()).adjusted(3, self.height() * 0.17, -3, -self.height() * 0.17)

    def enterEvent(self, e):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        m = self.parentWidget()
        e = piel_ui.estado(self, nivel=1, encima=self.underMouse(), pulsado=self.isDown(), elegido=self._elegida())
        r, t = self.caja(), m.tinta_pastilla if e.elegido > 0.5 else m.tinta
        tinta, dy = QColorReal(t.color), t.dy if e.elegido > 0.5 else 0.0
        if e.elegido < 0.5 and e.encima > 0.02:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(vestido.col(m.tinta.color, 30 * e.encima))
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        n = self._cuantas() if self._cuantas else 0
        dy += 1.5 * e.pulsado
        p.setPen(tinta)
        p.setFont(self._f)
        p.drawText(r.translated(0, dy - (5 if n else 0)), int(Qt.AlignmentFlag.AlignCenter), self._texto)
        if n:
            tinta.setAlphaF(0.8)
            p.setPen(tinta)
            p.setFont(self._fn)
            p.drawText(QRectF(r.x(), r.center().y() + dy + 5, r.width(), r.height() / 2 - 6), int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop), str(n))
        if piel_ui._por_teclado(self):
            anillo(p, r.adjusted(4, 4, -4, -4), 1.0 if self.hasFocus() else 0.0, True)
        p.end()


class Muelle(QWidget):
    """La barra de abajo. Coloca a sus hijos (nombres y teclas) en fila, centrados; la pastilla de la elegida se desliza y se estira hasta la nueva."""

    def __init__(self, padre):
        super().__init__(padre)
        self.setProperty('panel', True)
        self.tinta = self.tinta_pastilla = piel_ui.Tinta(PIEL.texto)
        self._pm, self.fila = None, []
        self._x, self._w, self._puesta = Resorte(0.0, 300.0, 25.0), Resorte(0.0, 420.0, 34.0), False

    def ancho_natural(self, esc):
        self._anchos = [w.ancho(esc) if isinstance(w, Opcion) else round(62 * esc) for w in self.fila if not w.isHidden()]
        return sum(self._anchos) + round(56 * esc)

    def ordenar(self, esc):
        x = round(28 * esc)
        for w, an in zip([w for w in self.fila if not w.isHidden()], self._anchos):
            if isinstance(w, Opcion):
                w.setGeometry(x, 0, an, self.height())
            else:
                w.setGeometry(x, (self.height() - an) // 2 - 2, an, an)
            x += an
        self._pm, self._puesta = None, False
        self.update()

    def resizeEvent(self, e):
        self._pm = None

    def paso_resorte(self, dt):
        a, b = self._x.paso(dt), self._w.paso(dt)
        self.update()
        return a or b

    def _pastilla(self, p):
        w = next((w for w in self.fila if isinstance(w, Opcion) and not w.isHidden() and w._elegida()), None)
        if w is None:
            self._puesta = False
            return
        r = w.caja().translated(w.x(), w.y())
        if not self._puesta or mov.quieto() or not self.isVisible():
            self._x.poner(r.center().x())
            self._w.poner(r.width())
            self._puesta = True
        elif abs(self._x.objetivo - r.center().x()) > 0.5 or abs(self._w.objetivo - r.width()) > 0.5:
            self._x.objetivo, self._w.objetivo = r.center().x(), r.width()
            ui.motor_resortes.pedir(self)
        est = min(0.35, abs(self._x.v) / 2600.0)
        an, al = self._w.x * (1 + est), r.height() * (1 - 0.35 * est)
        caja = QRectF(self._x.x - an / 2, r.center().y() - al / 2, an, al)
        self.tinta_pastilla = PIEL.isla_activa(p, caja, Estado(elegido=1.0, nivel=1, semilla=1, t=piel_ui.ahora())) or self.tinta

    def paintEvent(self, _e):
        if self._pm is None:
            def pinta(p):
                self.tinta = PIEL.muelle(p, piel_ui.hueco(QRectF(self.rect()), 'isla'), Estado(nivel=0)) or piel_ui.Tinta(PIEL.texto)
            self._pm = lamina(self.width(), self.height(), self.devicePixelRatioF(), pinta)
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        p.drawPixmap(0, 0, self._pm)
        self._pastilla(p)
        p.end()


class _FotoGlobo(QWidget):
    """El globo mientras sale de su tecla (o vuelve a ella): una foto que crece."""

    def __init__(self, padre, pm, caja, desde, abre, fin, espera=0.0):
        super().__init__(padre)
        self._pm, self._c, self._o, self._abre, self._fin, self._t = pm, QRectF(caja), QPointF(desde), abre, fin, -espera
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setGeometry(caja.united(QRect(desde, desde).adjusted(-6, -6, 6, 6)).adjusted(-24, -24, 24, 24))
        self.show()
        self.raise_()
        ui.motor_resortes.pedir(self)

    queda = False

    def quitar(self):
        self.hide()
        self.deleteLater()

    def paso_resorte(self, dt):
        self._t += dt
        if self._t >= (0.20 if self._abre else 0.12):
            fin, self._fin = self._fin, None
            if fin:
                fin()
            if not self.queda:
                self.quitar()
            self.update()
            return False
        self.update()
        return True

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        p.translate(-self.x(), -self.y())
        u = max(0.0, min(1.0, self._t / (0.20 if self._abre else 0.12)))
        k = atras(u, 1.6) if self._abre else 1.0 - cae(u)
        e = max(0.02, 0.10 + 0.90 * k)
        c = QPointF(entre(self._o.x(), self._c.center().x(), k), entre(self._o.y(), self._c.center().y(), k))
        p.setOpacity(min(1.0, u * 5) if self._abre else 1.0 - 0.6 * u)
        w, h = self._c.width() * e, self._c.height() * e
        p.drawPixmap(QRectF(c.x() - w / 2, c.y() - h / 2, w, h), self._pm, QRectF(self._pm.rect()))
        p.end()


class Globo(QWidget):
    """Lo que abre una tecla: una tarjeta que sale de ella, encima (o al lado, si la tecla no está abajo). Se cierra al tocar fuera, con Esc o con la misma tecla."""

    trozos = None                                          # varias tarjetas en vez de una: cada una entra y sale por su cuenta

    def _vuela(self, c, abre, fin):
        """Las fotos que salen de la tecla (o vuelven a ella). La última en llegar llama a `fin`."""
        padre, g, pm = self.parentWidget(), self.geometry(), self.grab()      # (la foto entera primero: es lo que coloca lo de dentro)
        if not self.trozos:
            return _FotoGlobo(padre, pm, g, c, abre, fin)
        f = pm.devicePixelRatio()
        fotos = []

        def ultima():
            if fin:
                fin()
            for f in fotos:
                f.quitar()
        for i, t in enumerate(self.trozos):
            r = t.rect().translated(t.mapTo(self, t.rect().topLeft()))
            fotos.append(_FotoGlobo(padre, pm.copy(QRect(round(r.x() * f), round(r.y() * f), round(r.width() * f), round(r.height() * f))), r.translated(g.topLeft()), c, abre, ultima if i == len(self.trozos) - 1 else None, 0.055 * i if abre else 0.0))
            fotos[-1].queda = abre                         # (la que llega antes espera ahí a las demás)
        return fotos[-1]

    def __init__(self, padre, dentro, ancho=0, al_cerrar=None):
        super().__init__(padre)
        self.tecla, self._ancho, self._al_cerrar, self._dentro, self._foto = None, ancho, al_cerrar, dentro, None
        c = QVBoxLayout(self)
        solo = len(dentro) == 1 and dentro[0].property('panel')               # (ya es una tarjeta)
        c.setContentsMargins(*((0, 0, 0, 0) if solo else (22, 20, 22, 24)))
        c.setSpacing(12)
        for w in dentro:
            c.addWidget(w)
        if not solo:
            piel_ui.vestir(self, 'dialogo')
        self.hide()

    def abierto(self):
        return self.tecla is not None

    def alternar(self, tecla):
        self.cerrar() if self.abierto() else self.abrir(tecla)

    def _alto(self, an):
        c = self.layout()
        return max(c.heightForWidth(an) if c.hasHeightForWidth() else self.sizeHint().height(), c.minimumSize().height() if not c.hasHeightForWidth() else 0)

    def abrir(self, tecla):
        self.tecla = tecla
        padre = self.parentWidget()
        an = min(self._ancho or self.sizeHint().width(), padre.width() - 24)
        self.setFixedWidth(an)
        self.layout().activate()
        al, r = self._alto(an), tecla.caja_en(padre)
        c = r.center()
        if c.y() > padre.height() * 0.7:                                       # (del muelle: encima)
            x, y = c.x() - an // 2, r.top() - al - 14
        else:                                                                  # (junto al vídeo: hacia fuera)
            x, y = (r.right() + 16 if c.x() >= padre.width() / 2 else r.left() - 16 - an), c.y() - al // 2
        self.setGeometry(max(12, min(padre.width() - an - 12, x)), max(8, min(padre.height() - al - 12, y)), an, al)
        tecla.abierta(True)
        QApplication.instance().installEventFilter(self)
        if mov.quieto() or not padre.isVisible():
            self._puesto()
        else:
            self._foto = self._vuela(c, True, self._puesto)

    def _puesto(self):
        self._foto = None
        if self.tecla is None:
            return
        self.show()
        self.raise_()
        t = getattr(self.tecla, 'toque', self.tecla)
        if getattr(t, 'teclado', False) or piel_ui._por_teclado(t):            # (abierto con el teclado: el foco, dentro)
            h = next((w for w in self.findChildren(QWidget) if w.focusPolicy() & Qt.FocusPolicy.TabFocus and w.isVisible()), None)
            if h is not None:
                h.setFocus(Qt.FocusReason.TabFocusReason)

    def ajustar(self):
        """Lo de dentro cambió de alto."""
        if self.isVisible():
            self.layout().activate()
            g = self.geometry()
            g.setHeight(self._alto(g.width()))
            self.setGeometry(g)

    def cerrar(self):
        t, self.tecla = self.tecla, None
        if t is None:
            return
        QApplication.instance().removeEventFilter(self)
        t.abierta(False)
        if self.isVisible() and not mov.quieto() and self.parentWidget().isVisible():
            self._vuela(t.caja_en(self.parentWidget()).center(), False, None)
        f = QApplication.focusWidget()
        dentro = f is not None and self.isAncestorOf(f)
        self.hide()
        if dentro:
            getattr(t, 'toque', t).setFocus(Qt.FocusReason.OtherFocusReason)
        if self._al_cerrar:
            self._al_cerrar()

    def hideEvent(self, e):
        if self.tecla is None:
            QApplication.instance().removeEventFilter(self)
        super().hideEvent(e)

    def eventFilter(self, o, ev):
        t = ev.type()
        if self.tecla is None or t not in (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress):
            return False
        if t == QEvent.Type.MouseButtonPress and isinstance(o, QWidget):
            if o.window() is self.window() and o is not self and not self.isAncestorOf(o) and o is not getattr(self.tecla, 'toque', self.tecla):
                self.cerrar()
        elif t == QEvent.Type.KeyPress and ev.key() == Qt.Key.Key_Escape:
            self.cerrar()
            return True
        return False


class _Fila:
    """Lo que espera ajustes_ui de cada opción: elegir(si)."""

    def __init__(self, cartas, clave):
        self.cartas, self.clave = cartas, clave

    def elegir(self, si, animar=True):
        if si:
            self.cartas.poner(self.clave)


class CartasGrandes(QWidget):
    """Con qué trabaja GO, en Ajustes: tres cartas; la elegida viaja al centro y crece."""
    elegida = Signal(str)

    def __init__(self, cartas, actual):
        """`cartas`: [(clave del cartel, nombre, logotipo o None)]."""
        super().__init__()
        self._cartas, self._actual = cartas, actual
        n = len(cartas)
        self._lugar = [Resorte(float(self._meta(i)), 150.0, 19.0) for i in range(n)]       # -1 izquierda · 0 centro · 1 derecha
        self._sobre = [Resorte(0.0, 320.0, 24.0) for _ in range(n)]
        self._latidos = [opciones_ui.Latido(c[0], self.update, lambda: opciones_ui._a_la_vista(self), carteles, 1.0) for c in cartas]
        self._hover = self._baja = -1
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(260)

    def fila(self, clave):
        return _Fila(self, clave)

    def _i(self, clave):
        return next(i for i, c in enumerate(self._cartas) if c[0] == clave)

    def _meta(self, i):
        d = (i - self._i(self._actual)) % len(self._cartas)
        return {0: 0, 1: 1}.get(d, -1)

    def poner(self, clave):
        if clave == self._actual:
            return
        self._actual = clave
        for i, r in enumerate(self._lugar):
            r.objetivo = float(self._meta(i))
        self._latidos[self._i(clave)].desde(0.10)
        if mov.quieto():
            for r in self._lugar:
                r.poner(r.objetivo)
        ui.motor_resortes.pedir(self)
        self.update()
        if self.isVisible():
            import momentos
            momentos.golpe(self, self._caja(0.0, 0.0)[0].center(), 230, self._i(clave))

    def paso_resorte(self, dt):
        sigue = False
        for r in self._lugar + self._sobre:
            sigue = r.paso(dt) or sigue
        self.update()
        return sigue

    def _caja(self, x, sobre):
        """(rectángulo, giro, cuánto de centro) de una carta en el lugar `x`."""
        W, H = float(self.width()), float(self.height())
        centro = max(0.0, 1.0 - abs(x))
        alto = min(H - 44.0, W * 0.42) * (0.84 + 0.16 * centro)
        ancho = alto * 0.80
        paso = min(alto * 1.02, (W - alto) / 2.0)
        cy = H / 2.0 + (1.0 - centro) * 10.0 - 12.0 * sobre - 4.0
        return QRectF(W / 2.0 + paso * x - ancho / 2.0, cy - alto / 2.0, ancho, alto), 5.0 * x * (1.0 - 0.6 * sobre), centro

    def _en(self, pos):
        for i in sorted(range(len(self._cartas)), key=lambda k: abs(self._lugar[k].x)):
            r, giro, _c = self._caja(self._lugar[i].x, 0.0)
            c = r.center()
            t = QTransform().translate(c.x(), c.y()).rotate(-giro).translate(-c.x(), -c.y())
            if r.contains(t.map(QPointF(pos))):
                return i
        return -1

    def _senalar(self, i):
        if i != self._hover:
            self._hover = i
            for k, r in enumerate(self._sobre):
                r.objetivo = 1.0 if k == i else 0.0
                self._latidos[k].senalar(k == i)
            ui.motor_resortes.pedir(self)
            self.setCursor(Qt.CursorShape.PointingHandCursor if i >= 0 else Qt.CursorShape.ArrowCursor)

    def mouseMoveEvent(self, e):
        self._senalar(self._en(e.position()))

    def leaveEvent(self, e):
        self._senalar(-1)

    def hideEvent(self, e):
        self._senalar(-1)
        super().hideEvent(e)

    def mousePressEvent(self, e):
        self._baja = self._en(e.position()) if e.button() == Qt.MouseButton.LeftButton else -1
        self.update()

    def mouseReleaseEvent(self, e):
        i, self._baja = self._baja, -1
        self.update()
        if i >= 0 and self._en(e.position()) == i:
            self.elegida.emit(self._cartas[i][0])

    def keyPressEvent(self, e):
        pasa = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1}.get(e.key())
        if pasa is None:
            return super().keyPressEvent(e)
        self.elegida.emit(self._cartas[(self._i(self._actual) + pasa) % len(self._cartas)][0])

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        for i in sorted(range(len(self._cartas)), key=lambda k: -abs(self._lugar[k].x)):      # (la del centro, por delante)
            clave, nombre, logo = self._cartas[i]
            sobre = max(0.0, min(1.0, self._sobre[i].x))
            r, giro, centro = self._caja(self._lugar[i].x, sobre)
            p.save()
            c = r.center()
            p.translate(c)
            p.rotate(giro)
            k = 0.98 if self._baja == i else 1.0
            p.scale(k, k)
            q = QRectF(-r.width() / 2, -r.height() / 2, r.width(), r.height())
            el = max(0.0, min(1.0, centro * 1.6 - 0.6)) if clave == self._actual else 0.0
            t = PIEL.carta(p, q, Estado(elegido=el, encima=sobre, pulsado=1.0 if self._baja == i else 0.0, semilla=i, nivel=0, t=piel_ui.ahora())) or piel_ui.Tinta(PIEL.texto)
            h = PIEL.hueco_carta(q)
            alto_n = max(54.0, q.height() * 0.17)                      # (el nombre, a lo grande: el dibujo le cede sitio)
            h.setBottom(min(h.bottom(), q.bottom() - alto_n))
            carteles.cartel(p, clave, h.translated(t.dx, t.dy), self._latidos[i].t, None, max(6.0, min(18.0, h.width() * 0.05)), 1.0)
            pie = QRectF(q.x() + 14, h.bottom(), q.width() - 28, q.bottom() - h.bottom() - 4).translated(t.dx, t.dy)
            f = que_quepa(nombre, round(q.width() * 0.105), pie.width() - 12 - (44 if logo is not None else 0))
            an = QFontMetricsF(f).horizontalAdvance(nombre) + (44 if logo is not None else 0)
            x = pie.center().x() - an / 2
            if logo is not None:
                p.drawPixmap(QRectF(x, pie.center().y() - 17, 34, 34), logo, QRectF(logo.rect()))
                x += 44
            p.setFont(f)
            p.setPen(QColorReal(t.color))
            p.drawText(QRectF(x, pie.y(), pie.right() - x + 12, pie.height()), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), nombre)
            p.restore()
        p.end()


# ======================================================================================================================== la composición C
class Escenario(Escena):
    elegida = Signal(str)

    MINIMA = 78.0                                          # (px) una carta más estrecha ya no se lee: por páginas
    PROPORCION = 196.0 / 136.0

    def __init__(self, padre=None):
        super().__init__(padre)
        self.sitio = (680.0, 404.0, 564.0)
        self.pedestal, self.video, self.letrero, self.titulo, self.muelle = PiezaPedestal(self), PiezaVideo(self), PiezaLetrero(self), PiezaTitulo(self), PiezaMuelle(self)
        self.cupula = None
        self.izquierda, self.derecha, self.cartas = [], [], []
        self._fichas, self._elegida, self._pag, self._pags, self._flechas = [], None, 0, 1, None
        self.con_cartas = True
        self.colocar = self._colocar

    # -- dónde va cada cosa
    def x(self, v):
        """Una x de la maqueta (centrada: el ancho que sobre queda a los lados)."""
        return self.width() / 2 + (v - 680.0) * self.k

    def y(self, v):
        """Una y de la maqueta (el alto que sobre, repartido por encima del muelle)."""
        return v * self.k + max(0.0, self.height() - 860.0 * self.k) * 0.42

    def px(self, v):
        d = self.devicePixelRatioF()
        return round(v * d) / d

    def _colocar(self, W, H):
        k, (cx, cy, d) = self.k, self.sitio
        crece = min(1.14, max(1.0, (660 * k - 92) / (552 * k))) if W > 1420 * k else 1.0      # (en una ventana ancha y alta sobra sitio bajo el menú, que no crece)
        cx, cy, d = self.px(self.x(cx)), self.px(self.y(cy) - d * k * (crece - 1) * 0.432), d * k * crece
        self.pedestal.r = QRectF(cx - d / 2, cy - d / 2, d, d)
        w, h = self.px(d * 0.4965), self.px(d * 0.862)
        abajo = self.px(cy - d * 0.525) + h
        ar = max(self.px(cy - d * 0.525), 88.0)            # (nunca debajo del menú, que no encoge con la ventana)
        self.video.r = QRectF(self.px(cx - w / 2), ar, w, abajo - ar)
        # la palabra llena unos 560 de ancho; las estrechas y las cortas crecen hacia arriba, con el pie siempre en el mismo sitio
        alto = d * 0.205
        self.titulo.r = QRectF(cx - d * 0.45, cy + d * 0.432 - alto, d * 0.90, alto)
        self._colocar_letrero()
        dt = max(42.0, 60 * k)
        for lado, teclas in ((1, self.derecha), (-1, self.izquierda)):
            vis = [z for z in teclas if z.visible]
            paso = max(dt * 1.14, min(80 * k, 222 * k / max(1, len(vis) - 1)))
            x = cx + lado * max(d * 0.3227, w / 2 + dt * 0.68)
            for i, z in enumerate(vis):
                y = cy - d * 0.078 + (i - (len(vis) - 1) / 2) * paso
                a, b = (dt, dt) if not isinstance(z, PiezaPalanca) else (dt * 0.84, dt * 0.84 * 24 / 42)
                z.r = QRectF(x - a / 2, y - b / 2, a, b)
        self._colocar_muelle(W, H)
        self._colocar_cartas(W, H)

    def _colocar_letrero(self):
        r = self.video.r
        w, h = min(self.letrero.ancho(), r.width() * 0.9), max(26.0, 32 * self.k)
        self.letrero.r = QRectF(self.px(r.center().x() - w / 2), self.px(r.y() + 14 * self.k), w, h)

    def _colocar_muelle(self, W, H):
        """Tantas teclas y nombres como lleve, y la cúpula montada en su extremo derecho."""
        k, m = max(self.k, 0.70), self.muelle
        vis = [z for z in m.teclas if z.visible]
        cup = self.cupula if self.cupula is not None and self.cupula.visible else None
        while True:
            a = [z.ancho(k) if hasattr(z, 'ancho') else 62 * k for z in vis]
            aparte = 18 * k * sum(bool(getattr(z, 'aparte', False)) for z in vis)
            total = 20 * k + sum(a) + aparte + 16 * k * max(0, len(a) - 1) + (20 * k if cup is None else 252 * k)
            if total <= W - 40 or k < 0.5:
                break
            k *= 0.96
        h, self.k_muelle = 88 * k, k
        m.r = QRectF(self.px((W - total) / 2), self.px(H - 30 * self.k - h), total, h)
        x, alto = m.r.x() + 20 * k, 62 * k
        for z, w in zip(vis, a):
            x += 18 * k if getattr(z, 'aparte', False) else 0.0
            z.r = QRectF(x, m.r.y() + (h - alto) / 2 - 2 * k, w, alto)
            if hasattr(z, 'ancho'):
                z.muelle = m
            else:
                z.sube = 7 * k
            x += w + 16 * k
        if cup is not None:
            d = 190 * k
            cup.r = QRectF(m.r.right() - 20 * k - d, H - 30 * self.k - d, d, d)

    # -- las cartas
    def zonas_cartas(self, W, H):
        """Los dos huecos a los lados del pedestal."""
        k, r = self.k, self.pedestal.r
        m, aire, a, b = max(26.0, 50 * k), 26 * k, max(90.0, 106 * k), self.y(674)
        return QRectF(m, a, max(0.0, r.left() - aire - m), b - a), QRectF(r.right() + aire, a, max(0.0, W - m - r.right() - aire), b - a)

    def _en_lado(self, z, n, espejo):
        """n cartas en `z`: (ancho, [(centro, giro, color)]), con las columnas que las dejen más grandes."""
        if n <= 0 or z.width() < 40:
            return 0.0, []
        mejor, tope = None, (172 if n > 2 else 206) * self.k
        for cols in range(1, min(4, n) + 1):
            filas = math.ceil(n / cols)
            baja = 0.30 if cols > 1 else 0.0               # el tresbolillo: la columna de dentro, más abajo
            w = min(tope, z.width() / cols / 1.185, z.height() / (filas + baja) / (self.PROPORCION * 1.10))
            if mejor is None or w > mejor[0] + 0.5:
                mejor = (w, cols, filas, baja)
        w, cols, filas, baja = mejor
        h = w * self.PROPORCION
        cw, ch = min(z.width() / cols, w * 1.40), min(z.height() / (filas + baja), h * 1.24)
        x0, y0 = z.center().x() - cw * cols / 2, z.y() + (z.height() - ch * (filas + baja)) * 0.5
        out = []
        for i in range(n):
            f, c = divmod(i, cols)
            fuera = cols - 1 - c if espejo else c          # 0: la columna de fuera
            faltan = cols * filas - n if f == filas - 1 else 0
            x = x0 + cw * (c + 0.5 + (faltan if espejo and cols == 2 else faltan / 2.0)) + (6 if f % 2 == 0 else -5) * self.k * (-1 if espejo else 1) * (1 if fuera == 0 else -1)
            cae = 1 - fuera % 2 if espejo and cols == 2 else fuera % 2                 # (v6.15: a la derecha cae la de fuera: la de dentro tropezaba con la cúpula y le tapaba el nombre)
            y = y0 + ch * (f + 0.5) + ch * baja * (cae if faltan == 0 else 1.0)
            g = ((8.0, 6.0, 7.0) if fuera % 2 == 0 else (5.0, 5.5, 4.5))[f % 3]
            out.append((QPointF(x, y), g * (-1 if (f + fuera) % 2 == 0 else 1) * (-1 if espejo else 1), 1 - fuera % 2 if espejo else fuera % 2))
        return w, out

    def repartir(self, n, W, H):
        a, b = self.zonas_cartas(W, H)
        w1, l1 = self._en_lado(a, (n + 1) // 2, False)
        w2, l2 = self._en_lado(b, n // 2, True)
        return (min(w1, w2) if l2 else w1), l1 + l2

    def _colocar_cartas(self, W, H):
        vis = self.con_cartas and bool(self.cartas)
        n, pags, w, sitios = len(self.cartas), 1, 0.0, []
        if vis:
            w, sitios = self.repartir(n, W, H)
            while w < self.MINIMA and pags < 4 and n > 2 * pags:
                pags += 1
                w, sitios = self.repartir(math.ceil(n / pags), W, H)
        self._pags, self._pag = pags, min(self._pag, pags - 1)
        por = math.ceil(n / pags) if n else 0
        for i, z in enumerate(self.cartas):
            j = i - self._pag * por
            en = vis and 0 <= j < min(por, len(sitios))
            if en:
                c, g, col = sitios[j]
                h = w * self.PROPORCION
                z.r, z.giro = QRectF(c.x() - w / 2, c.y() - h / 2, w, h), g
                if z.semilla != col:
                    z.semilla = col
                    z._pm.clear()
            if not z.viajando():
                z.visible = en
        if pags > 1 and self._flechas is None:
            self._flechas = [PiezaFlecha(self, -1, tr('Anterior'), lambda: self.pasar_pagina(-1)), PiezaFlecha(self, 1, tr('Siguiente'), lambda: self.pasar_pagina(1))]
        for i, z in enumerate(self._flechas or []):
            z.visible = pags > 1 and vis
            d, c = max(40.0, 46 * self.k), self.zonas_cartas(W, H)[i].center().x()
            z.r = QRectF(min(c - d / 2, self.muelle.r.left() - d - 12) if i == 0 else max(c - d / 2, self.muelle.r.right() + 12), self.muelle.r.center().y() - d / 2, d, d)
            z.colocada()

    def pasar_pagina(self, s):
        self._recoger(self.cartas)
        self._pag = (self._pag + s) % self._pags
        ui.despues(150 if not mov.quieto() else 0, self._abanico, self)

    # -- las opciones
    def ficha(self, ident):
        return next((o for o in self._fichas if o.id == ident), None)

    def poner_fichas(self, fichas, elegida, animar=True):
        """Las opciones de una sección. Con `animar`: las de antes se recogen detrás del vídeo y las nuevas salen de ahí."""
        viejas, self.cartas = self.cartas, []
        animar = animar and self.isVisible() and not mov.quieto()
        self._fichas, self._elegida, self._pag = list(fichas), elegida, 0
        op = self.ficha(elegida) or (self._fichas[0] if self._fichas else None)
        self._elegida = op.id if op is not None else None
        if animar:
            self._recoger(viejas, True)
            self._relevo(op)
        else:
            for z in viejas:
                z.quitar()
            self.video.poner(op)
        self._rotular(op)
        self.cartas = [PiezaCarta(self, o, i, lambda c=o.id: self.elegir(c)) for i, o in enumerate(self._en_sus_sitios())]
        if self.tamano:
            self._colocar_cartas(float(self.width()), float(self.height()))
        if animar:
            for z in self.cartas:
                z.visible = False
            self._abanico(0.13)
        for z in self.cartas + (self._flechas or []):
            z.colocada()
        self._tabular()

    def _rotular(self, op):
        self.letrero.texto = op.nombre if op is not None else ''
        if self.tamano:
            self.letrero.ensucia()
            self._colocar_letrero()
            self.letrero.colocada()

    def _en_sus_sitios(self):
        """Cada opción tiene siempre el mismo sitio; la primera («Automático») ocupa el que deja libre la elegida."""
        return [self._fichas[0] if o.id == self._elegida else o for o in self._fichas[1:]]

    def _tabular(self):
        self.orden_tab(self.muelle.teclas, self.cartas, self._flechas or [], self.izquierda, self.derecha, [self.cupula])

    def _detras(self, g=0.0, e=0.4):
        c = self.video.r.center()
        return Pose(c.x(), c.y() + 30 * self.k, e, g, 0.0)

    def _recoger(self, cartas, quitar=False):
        for i, z in enumerate([c for c in cartas if c.visible]):
            z.senalar(False)
            z.irse(self._detras(z.giro * 3), 0.010 * i, 0.19, cae, al_acabar=z.quitar if quitar else None)
        if quitar:
            for z in cartas:
                if not z.viajando():
                    z.quitar()

    def _abanico(self, espera=0.0, dura=0.42):
        """Salen de detrás del vídeo, cada una a su sitio."""
        self._colocar_cartas(float(self.width()), float(self.height()))
        por, i = max(1, math.ceil(len(self.cartas) / max(1, self._pags))), 0
        for j, z in enumerate(self.cartas):
            if self.con_cartas and j // por == self._pag and not z.r.isEmpty():
                z._viaje = None
                z.visible = True
                z.venir(self._detras((-1 if i % 2 else 1) * 46), espera + 0.022 * i, dura, atras, (0.0, -46 * self.k))
                z.colocada()
                i += 1

    def _relevo(self, op):
        """El vídeo de antes cae y el nuevo salta a su sitio; el pedestal acusa el golpe."""
        v = self.video
        if v.op is not None and v.visible and not v.r.isEmpty():
            pm, caja = v.foto(v.op, v._img)
            f, c = Foto(self, pm, v.r, 29, caja), v.r.center()
            f.irse(Pose(c.x() - 80 * self.k, c.y() + v.r.height() * 0.42, 0.5, -18, 0.0), 0.0, 0.24, cae, al_acabar=f.quitar)
        v.poner(op)
        v.visible = self.pedestal.visible                  # (con el escenario tapado, sigue sin verse)
        c = v.r.center()
        v.venir(Pose(c.x() + 70 * self.k, c.y() - v.r.height() * 0.32, 0.70, 12, 0.0), 0.09, 0.38, atras)
        self.pedestal.fiesta(1.5)
        ui.despues(240, lambda: self.pedestal.bota(-1.0), self)

    def _asentar_vuelos(self):
        for z in [x for x in self.piezas if isinstance(x, Vuelo)]:
            z.aparcar()

    def elegir(self, ident, avisar=True):
        """La carta vuela al pedestal y la que estaba vuelve a su sitio."""
        if ident == self._elegida or self.ficha(ident) is None:
            return
        self._asentar_vuelos()
        v, k = self.video, self.k
        op, antes, por = self.ficha(ident), self.ficha(self._elegida), {z.op.id: z for z in self.cartas}
        carta = por.get(ident)
        vuela = not mov.quieto() and self.isVisible() and carta is not None and carta.visible and v.visible and not v.r.isEmpty()
        foto, poses = v.foto(antes, v._img) if vuela and antes is not None else None, {}
        if vuela:
            poses = {i: (z.r.center(), z.pose(), z.visible) for i, z in por.items()}
            q, w, h = carta.pose(), carta.r.width(), carta.r.height()
            sale = (QRectF(q.x - w * q.e / 2, q.y - h * q.e / 2, w * q.e, h * q.e), q.g, carta.cara(QRectF(-w / 2, -h / 2, w, h), 1.0))
        foco = carta is not None and carta.toque is not None and carta.toque.hasFocus()
        self._elegida = ident
        self._rotular(op)
        nuevas = self._en_sus_sitios()                     # quién va ahora en cada sitio
        self.cartas = [por.pop(o.id, None) or PiezaCarta(self, o, i, lambda c=o.id: self.elegir(c)) for i, o in enumerate(nuevas)]
        self._colocar_cartas(float(self.width()), float(self.height()))
        for z in self.cartas:
            z.colocada()
            if z.op.id in poses and z.visible:             # («Automático» se muda al hueco que queda)
                c0, q0, vis = poses[z.op.id]
                if vis and (c0 - z.r.center()).manhattanLength() > 2:
                    z.venir(Pose(q0.x, q0.y, q0.e, q0.g), 0.03, 0.46, atras, (0.0, -60 * k))
        if foco and self.cartas:                           # (la que tenía el foco está en el pedestal: sigue la que ocupa su hueco)
            z = next((z for z in self.cartas if z.op.id not in poses), self.cartas[0])
            z.toque.setFocus(Qt.FocusReason.OtherFocusReason)
        for z in por.values():
            z.quitar()
        if not vuela:
            v.poner(op)
        else:
            vuelve = next((z for z in self.cartas if z.op.id == antes.id), None) if antes is not None else None
            if vuelve is not None and vuelve.visible:
                w, h = vuelve.r.width(), vuelve.r.height()
                llega_a = (QRectF(vuelve.r), vuelve.giro, lambda: vuelve.cara(QRectF(-w / 2, -h / 2, w, h)))
                vuelve.visible = False
                vuelve.ensucia()
                Vuelo(self, (QRectF(v.r), 0.0, foto), llega_a, 0.44, (0.0, 70 * k), lambda: (vuelve.ver(self.con_cartas), vuelve.bota(-0.6)), 35)
            v.poner(op)
            v.visible = False
            v.ensucia()

            def llega():
                v.visible = self.pedestal.visible
                v.ensucia()
                v.bota(-0.55)
                self.pedestal.bota(-1.0)
                self.pedestal.fiesta(1.4)
                self.al_llegar()
            Vuelo(self, sale, (QRectF(v.r), 0.0, lambda: v.foto(op)), 0.40, (0.0, -60 * k), llega, 36)
        self._tabular()
        if avisar:
            self.elegida.emit(ident)

    def al_llegar(self):
        """La opción acaba de encajar en el marco: el golpe de la piel, por detrás."""
        PiezaGolpe(self, self.video.r.center(), self.pedestal.r.width() * 0.62, 3)

    # -- la entrada
    def showEvent(self, e):
        super().showEvent(e)
        self.hornear()                                     # (con la transición de página delante, o antes del primer cuadro)
        self.entrada()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.video.parar()
        for z in self.cartas:
            z.senalar(False)

    def entrada(self):
        """0,6 s: el pedestal crece y rebota, el vídeo se planta, las cartas salen en abanico de detrás, la palabra cae letra a letra y sube el muelle."""
        if mov.quieto() or not self.isVisible() or self.pedestal.r.isEmpty():
            return
        k, t0, c = self.k, -ARRANCA, self.pedestal.r.center()
        self._flote = 0.0
        self.pedestal.venir(Pose(c.x(), c.y() + 120 * k, 0.12, -30, 1.0), t0, 0.46, atras_mucho)
        self.pedestal.fiesta(1.6)
        if self.video.visible:
            q = self.video.r.center()
            self.video.venir(Pose(q.x(), q.y() + 330 * k, 0.35, -14, 0.0), t0 + 0.10, 0.42, atras)
        for i, z in enumerate([z for z in self.cartas if z.visible]):
            z.venir(self._detras((-1 if i % 2 else 1) * 60, 0.3), t0 + 0.24 + 0.020 * i, 0.44, atras, (0.0, -60 * k))
        q = self.letrero.r.center()
        self.letrero.venir(Pose(q.x(), q.y() + 24 * k, 0.0, 0, 0.0), t0 + 0.46, 0.26, atras_mucho)
        self.titulo.estampar(t0 + 0.30)
        q = self.muelle.r.center()
        self.muelle.venir(Pose(q.x(), q.y() + 190 * k, 0.86, 0, 1.0), t0 + 0.20, 0.38, atras)
        for i, z in enumerate([z for z in self.muelle.teclas if z.visible]):
            q = z.r.center()
            z.venir(Pose(q.x(), q.y() + 110 * k, 0.2, 0, 0.0), t0 + 0.32 + 0.022 * i, 0.30, atras_mucho)
        if self.cupula is not None and self.cupula.visible:
            q = self.cupula.r.center()
            self.cupula.venir(Pose(q.x(), q.y() + 60 * k, 0.0, -25, 1.0), t0 + 0.38, 0.40, atras_mucho)
        for teclas in (self.izquierda, self.derecha):
            for i, z in enumerate([z for z in teclas if z.visible]):
                q = z.r.center()
                z.venir(Pose(entre(q.x(), c.x(), 0.5), q.y(), 0.1, 0, 0.0), t0 + 0.42 + 0.03 * i, 0.30, atras_mucho)

    def en_reposo(self, dt):
        if not self.viajan():
            self.video.tic(dt)
        for z in self.cartas:
            if z.v['encima'].objetivo > 0.5:
                z.tic(dt)

    def zonas_ocupadas(self):
        """Lo que el fondo deja libre de adornos. Los lados, enteros y siempre los mismos: si cambiaran con cada sección, el fondo repartiría sus piezas (40-70 ms) en mitad del cambio."""
        fijas = [self.pedestal, self.video, self.titulo, self.muelle] + ([self.cupula] if self.cupula is not None else [])
        z = [x.r.toAlignedRect() for x in fijas if not x.r.isEmpty()]      # (también el vídeo mientras una carta vuela a su sitio: esconderlo un momento ya era un reparto)
        return z + [x.toAlignedRect() for x in self.zonas_cartas(float(self.width()), float(self.height()))] if self.con_cartas and not self.pedestal.r.isEmpty() else z

