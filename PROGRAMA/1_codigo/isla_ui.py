# CineCaptions · By Cinema Productions
# 1_codigo/isla_ui.py — la «isla dinámica»: el menú de navegación flotante de arriba, los controles de la ventana y el borde.
"""
La isla reemplaza al menú lateral. Es UNA pieza que se pinta sola (sin un botón por cada icono):
  [ marca ]  Inicio · Proyecto · Creativo · Sonido   |  ● Resolve · ⚙ Ajustes · 📌   — y a la derecha, aparte, − ▢ ✕.
Movimiento (todo con resortes de qt_kit, sin curvas fijas):
  * la pastilla de la pagina elegida DESLIZA de un icono al otro (k=340, c=26) y su etiqueta se abre/cierra con ella,
  * el icono bajo el mouse crece un 12 % y el pulsado se encoge a 0,9 (k=620, c=19),
  * el engranaje gira al pasar el mouse, la chincheta se inclina al fijarse, el punto de Resolve respira,
  * la isla ENTRA desde arriba al arrancar (resorte lento) y se vuelve a centrar sola cuando cambia de ancho.
Los controles de la ventana (minimizar, maximizar, cerrar) van DENTRO de la interfaz: la ventana no tiene barra de titulo del sistema;
arrastrar la isla o la franja de arriba mueve la ventana y los bordes la redimensionan (BordesVentana).
"""
import math
import time

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QAbstractScrollArea, QAbstractSlider, QAbstractSpinBox, QComboBox,
                               QFrame, QLabel, QLineEdit, QScrollArea, QTextEdit, QApplication, QWidget)

import opciones_ui
import qt_kit as ui
import vestido
if vestido.AP is not None:
    import piel_ui
from qt_kit import QColor, QColorReal, Resorte, fuente, motor_resortes
from i18n import tr

ALTO = 50                  # alto de la capsula
MARGEN = 16                # aire alrededor para la sombra
H_ITEM = 38
W_ICONO = 40

ICONOS = {
    'marca': 'ph.sparkle-bold',
    'inicio': 'ph.house-bold',
    'nuevo': 'ph.folder-open-bold',
    'editor': 'ph.text-aa-bold',
    'sfx': 'ph.speaker-high-bold',
    'efectos': 'ph.magic-wand-bold',
    'ajustes': 'ph.gear-six-bold',
    'pin': 'ph.push-pin-bold',
    'min': 'ph.minus-bold',
    'max': 'ph.square-bold',
    'restaurar': 'ph.copy-simple-bold',
    'cerrar': 'ph.x-bold',
}
_CACHE_ICONOS = {}


def _pixmap(clave, color, lado):
    k = (clave, color, lado)
    pm = _CACHE_ICONOS.get(k)
    if pm is None:
        ic = ui.icono_linea(ICONOS.get(clave, clave), color, crudo=vestido.PIEL is not None)
        pm = ic.pixmap(QSize(lado, lado)) if ic is not None else QPixmap()
        _CACHE_ICONOS[k] = pm
    return pm


class _Item:
    __slots__ = ('clave', 'tipo', 'texto', 'hover', 'press', 'sel', 'rect', 'ancho_texto', 'extra')

    def __init__(self, clave, tipo, texto=''):
        self.clave = clave
        self.tipo = tipo                         # 'nav' | 'accion' | 'sep'
        self.texto = texto
        self.hover = Resorte(0.0, 420.0, 26.0)
        self.press = Resorte(0.0, 620.0, 34.0)
        self.sel = Resorte(0.0, 340.0, 34.0)      # 1 = pagina elegida (etiqueta abierta)
        self.rect = QRectF()
        self.ancho_texto = 0.0
        self.extra = Resorte(0.0, 160.0, 14.0)    # giro del engranaje / inclinacion de la chincheta


class IslaNav(QWidget):
    """La capsula de navegacion. Emite pagina(clave) y accion(clave, rect_global)."""
    pagina = Signal(str)
    accion = Signal(str, object)

    def __init__(self, padre, paginas):
        super().__init__(padre)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self._fm = QFontMetricsF(fuente(13, peso='medio'))
        self._items = []
        for clave, nombre in paginas:
            it = _Item(clave, 'nav', tr(nombre))
            it.ancho_texto = self._fm.horizontalAdvance(it.texto)
            self._items.append(it)
        self._items.append(_Item('s1', 'sep'))
        self._items.append(_Item('estado', 'accion', tr('Resolve')))
        self._items.append(_Item('ajustes', 'accion', tr('Ajustes')))
        self._items[-1].ancho_texto = self._fm.horizontalAdvance(tr('Ajustes'))
        # v5.97 (el usuario: «elimina esto»): sin el alfiler «Mantener encima de Resolve» en la isla
        self._todos = list(self._items)                 # v5.97: poner_visible oculta páginas (Efectos solo con la Edición PRO)
        self._ocultas = set()
        self._actual = None
        self._pin = False
        self._estado = None                               # el punto de Resolve: 'ok' | 'aviso' | 'error'; None = aún no se sabe (gris)
        self._pulso = 0.0
        self._pastilla = [Resorte(0.0, 380.0, 36.0), Resorte(40.0, 380.0, 36.0)]       # x y ancho de la pastilla
        self._entrada = Resorte(0.0, 90.0, 13.0)          # la isla baja desde arriba al arrancar
        self._entrada.objetivo = 1.0
        self._t0 = time.perf_counter()
        self._hover = None
        self._presionado = None
        self._arrastre = None
        self._tinta = self._tinta_dentro = None           # v6.14: la letra que pide la piel, fuera y dentro de la página elegida
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)   # (v5.82: el normal de Windows redondea a 15,6 ms: 33 → ~47 ms, el punto respiraba a saltos)
        self._reloj.setInterval(66)
        self._reloj.timeout.connect(self._respirar)
        self._reloj.start()
        self._medir()
        motor_resortes.pedir(self)

    # -- API ------------------------------------------------------------------------------------------------------------------
    def marcar(self, clave):
        """La pagina elegida: su pastilla se desliza y su etiqueta se abre; las demas se cierran."""
        self._actual = clave
        for it in self._items:
            if it.tipo == 'nav' or it.clave == 'ajustes':                          # (v6.14: con una apariencia, Ajustes es una página más)
                it.sel.objetivo = 1.0 if it.clave == clave else 0.0
        motor_resortes.pedir(self)

    def asentar(self):
        """La página elegida, ya en su sitio (la ventana se cambió tapada por una transición: momentos.py)."""
        self._entrada.poner(1.0)
        for it in self._items:
            it.sel.poner(it.sel.objetivo)
        self._medir()
        for r in self._pastilla:
            r.poner(r.objetivo)
        self.update()

    def poner_visible(self, clave, si):
        """v5.97: muestra u oculta la página `clave` en la isla (la isla se encoge y se recentra sola)."""
        ocultas = set(self._ocultas)
        if si:
            ocultas.discard(clave)
        else:
            ocultas.add(clave)
        if ocultas == self._ocultas:
            return
        self._ocultas = ocultas
        self._items = [it for it in self._todos if it.clave not in ocultas]
        if self._hover is not None and self._hover not in self._items:
            self._hover = None
        self._medir()
        self.update()
        motor_resortes.pedir(self)

    def poner_pin(self, si):
        self._pin = bool(si)
        for it in self._items:
            if it.clave == 'pin':
                it.extra.objetivo = 1.0 if si else 0.0
        motor_resortes.pedir(self)
        self.update()

    def poner_estado(self, tono):
        """'ok' (verde) | 'aviso' (ámbar) | 'error' (rojo): colocacion.punto_de_conexion."""
        self._estado = tono
        self.update()

    def _color_del_punto(self):
        """El de su estado, que se vea sobre esta isla: la letra que pide la piel dice si es oscura o clara."""
        fondo = None
        if vestido.PIEL is not None and self._tinta is not None:
            fondo = '#E9E4DA' if vestido.ap.luz(QColorReal(self._tinta.color).name()) < 0.35 else '#1A1D2B'
        return QColorReal(vestido.color_de_estado(self._estado, fondo))

    def rect_de(self, clave):
        """El rectangulo (coordenadas de la ventana) de un boton de la isla."""
        for it in self._items:
            if it.clave == clave:
                return QRectF(it.rect.translated(self.pos().x(), self.pos().y()))
        return QRectF()

    # -- geometria --------------------------------------------------------------------------------------------------------------
    def _medir(self):
        """Coloca cada item segun sus resortes y ajusta el ancho de la isla (que se recentra sola)."""
        x = 10.0
        y = MARGEN + (ALTO - H_ITEM) / 2.0
        for it in self._items:
            if it.tipo == 'sep':
                it.rect = QRectF(x + 4, MARGEN + 12, 1, ALTO - 24)
                x += 10
            elif it.tipo == 'marca':
                it.rect = QRectF(x, y, W_ICONO, H_ITEM)
                x += W_ICONO + 2
            else:
                abre = max(0.0, min(1.0, it.sel.x))
                ancho = W_ICONO + abre * (it.ancho_texto + 10)
                it.rect = QRectF(x, y, ancho, H_ITEM)
                x += ancho + 2
        total = int(x + 8)
        if total != self.width() or self.height() != ALTO + 2 * MARGEN:
            self.setFixedSize(total, ALTO + 2 * MARGEN)
        self.reposicionar()
        # la pastilla sigue a la pagina elegida
        for it in self._items:
            if it.clave == self._actual:
                self._pastilla[0].objetivo = it.rect.x()
                self._pastilla[1].objetivo = it.rect.width()
                if self._pastilla[1].x < 4:
                    self._pastilla[0].poner(it.rect.x())
                    self._pastilla[1].poner(it.rect.width())

    def reposicionar(self):
        p = self.parentWidget()
        if p is None:
            return
        e = max(0.0, self._entrada.x)
        x = int((p.width() - self.width()) / 2)
        y = int(-ALTO - MARGEN + (ALTO + MARGEN + 6) * e)       # entra desde arriba y se asienta con 6 px de margen
        if self.pos().x() != x or self.pos().y() != y:
            self.move(x, y)

    def paso_resorte(self, dt):
        sigue = self._entrada.paso(dt)
        for r in self._pastilla:
            sigue = r.paso(dt) or sigue
        for it in self._items:
            for r in (it.hover, it.press, it.sel, it.extra):
                sigue = r.paso(dt) or sigue
        self._medir()
        self.update()
        return sigue

    def _respirar(self):
        # el punto de Resolve respira (muy sutil); solo repinta si la isla se ve
        quieta = not self.isVisible() or self.window().isMinimized()
        ms = 500 if quieta else 66                      # v5.5.7: minimizada, 2 tics por segundo solo para ver si vuelve (v6.14: respira a 15, que no se distingue de 30)
        if self._reloj.interval() != ms:
            self._reloj.setInterval(ms)
        if quieta:
            return
        self._pulso = 0.5 + 0.5 * math.sin((time.perf_counter() - self._t0) * 2.2)
        r = QRectF(self._rect_item('estado'))
        self.update(QRectF(r.left() + W_ICONO / 2.0 - 14.0, r.center().y() - 14.0, 28.0, 28.0).toAlignedRect())        # (solo el punto, no su botón entero)

    def _rect_item(self, clave):
        for it in self._items:
            if it.clave == clave:
                return it.rect
        return QRectF()

    def _item_en(self, pos):
        for it in self._items:
            if it.tipo in ('nav', 'accion') and it.rect.contains(pos):
                return it
        return None

    # -- pintura ----------------------------------------------------------------------------------------------------------------
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        caps = QRectF(0.5 + 2, MARGEN + 0.5, self.width() - 5, ALTO - 1)
        radio = caps.height() / 2.0
        acento = QColor(ui.ACCENT_CLARO)
        # v5.99: la cápsula (sombra, cristal, luces y borde) solo cambia con el tamaño: en un pixmap. En Inicio la isla se repinta con
        # cada cuadro de la escena de detrás (~50 por segundo) y rehacía sus degradados y su recorte cada vez
        dpr = self.devicePixelRatioF()
        clave = (self.width(), self.height(), round(dpr, 3), acento.rgba())
        if vestido.PIEL is not None:                   # v6.14: la cápsula y la elegida las dibuja la piel de la apariencia
            self._tinta = vestido.PIEL.isla(p, caps, piel_ui.estado(self, nivel=0, pieza='isla')) or piel_ui.Tinta(vestido.PIEL.texto)
            self._pintar_contenido(p, _e)
            return
        capsula = getattr(self, '_capsula', None)
        if capsula is None or capsula[0] != clave:
            from PySide6.QtGui import QPixmap
            pm = QPixmap(max(1, int(self.width() * dpr + 0.999)), max(1, int(self.height() * dpr + 0.999)))
            pm.setDevicePixelRatio(dpr)
            pm.fill(Qt.GlobalColor.transparent)
            q = QPainter(pm)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            self._pintar_capsula(q, caps, radio, acento)
            q.end()
            capsula = self._capsula = (clave, pm)
        p.drawPixmap(0, 0, capsula[1])
        self._pintar_contenido(p, _e)

    @staticmethod
    def _pintar_capsula(p, caps, radio, acento):
        # sombra en capas (de afuera hacia adentro)
        p.setPen(Qt.PenStyle.NoPen)
        for grosor, alfa in ((16, 10), (10, 18), (5, 28)):
            p.setBrush(QColor(0, 0, 0, alfa))
            p.drawRoundedRect(caps.adjusted(-grosor / 2, -grosor / 2 + 5, grosor / 2, grosor / 2 + 5), radio + grosor / 2, radio + grosor / 2)
        # el cristal
        g = QLinearGradient(caps.topLeft(), caps.bottomLeft())
        g.setColorAt(0.0, QColor('#141F36'))
        g.setColorAt(1.0, QColor('#0B1220'))
        camino = QPainterPath()
        camino.addRoundedRect(caps, radio, radio)
        p.fillPath(camino, g)
        p.save()
        p.setClipPath(camino)
        ng = QLinearGradient(caps.bottomLeft(), QPointF(caps.left(), caps.bottom() - caps.height() * 0.7))
        ng.setColorAt(0.0, QColor(acento.red(), acento.green(), acento.blue(), 70))
        ng.setColorAt(1.0, QColor(acento.red(), acento.green(), acento.blue(), 0))
        p.fillRect(caps, ng)
        lg = QLinearGradient(caps.topLeft(), caps.topRight())
        lg.setColorAt(0.0, QColor(255, 255, 255, 0))
        lg.setColorAt(0.5, QColor(255, 255, 255, 70))
        lg.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(caps.left() + radio, caps.top(), caps.width() - 2 * radio, 1.2), lg)
        p.restore()
        p.setPen(QPen(QColor(255, 255, 255, 30), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(camino)

    def _pintar_contenido(self, p, _e):
        acento = QColor(ui.ACCENT_CLARO)
        # la pastilla elegida (desliza entre iconos)
        if self._actual is not None and self._pastilla[1].x > 4:
            pa = QRectF(self._pastilla[0].x, MARGEN + (ALTO - H_ITEM) / 2.0, self._pastilla[1].x, H_ITEM)
            piel = vestido.PIEL
            if piel is not None:
                dentro = piel.isla_activa(p, pa, piel_ui.Estado(elegido=1.0, pulsado=max([0.0] + [it.press.x for it in self._items if it.clave == self._actual]), t=piel_ui.ahora(), nivel=1))
                self._tinta_dentro = dentro or self._tinta
                if 'isla_activa' in piel.MUEVE:
                    piel_ui.MOTOR.sola(self)
            for grosor, alfa in ((10, 26), (5, 56)) if piel is None else ():
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(acento.red(), acento.green(), acento.blue(), alfa))
                p.drawRoundedRect(pa.adjusted(-grosor / 2, -grosor / 2, grosor / 2, grosor / 2), H_ITEM / 2 + grosor / 2, H_ITEM / 2 + grosor / 2)
            pg = QLinearGradient(pa.topLeft(), pa.bottomLeft())
            pg.setColorAt(0.0, acento.lighter(125))
            pg.setColorAt(1.0, acento)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(pg))
            if piel is None:
                p.drawRoundedRect(pa, H_ITEM / 2, H_ITEM / 2)
        # los items (v5.82: solo los que tocan lo que se repinta: el punto de Resolve respira 30 veces por segundo y no hace falta rehacer
        # el resto, que Qt recortaría igual)
        zona = QRectF(_e.rect())
        for it in self._items:
            if not zona.intersects(it.rect.adjusted(-6, -6, 6, 6)):
                continue
            if it.tipo == 'sep':
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 34) if vestido.PIEL is None else vestido.col(self._tinta.color, 60))
                p.drawRect(it.rect)
                continue
            r = it.rect
            h = max(0.0, min(1.0, it.hover.x))
            esc = 1.0 + 0.12 * h - 0.10 * max(0.0, it.press.x)
            elegida = it.tipo in ('nav', 'accion') and it.sel.x > 0.5
            if h > 0.02 and not elegida:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, int(26 * h)) if vestido.PIEL is None else vestido.col(self._tinta.color, 34 * h))
                p.drawRoundedRect(r, H_ITEM / 2, H_ITEM / 2)
            color = ui.texto_acento() if elegida else ('#E8EEF8' if h > 0.3 else '#9FB0CC')     # (v5.63: oscuro sobre el acento blanco)
            if it.clave == 'marca':
                color = ui.ACCENT_CLARO
            if vestido.PIEL is not None:
                t = self._tinta_dentro if elegida else self._tinta
                color = QColorReal(t.color).name()
            lado = 20
            cx, cy = r.left() + W_ICONO / 2.0, r.center().y()
            p.save()
            p.translate(cx, cy)
            if it.clave == 'pin':
                p.rotate(-30.0 * (1.0 - max(0.0, min(1.0, it.extra.x))))  # la chincheta se endereza al fijarse
            p.scale(esc, esc)
            if it.clave == 'estado':
                # el punto de Resolve: un halo que respira + el punto
                p.setPen(Qt.PenStyle.NoPen)
                punto = self._color_del_punto()
                c = QColorReal(punto)
                c.setAlpha(int(40 + 50 * self._pulso))
                p.setBrush(c)
                p.drawEllipse(QPointF(0, 0), 8 + 3 * self._pulso, 8 + 3 * self._pulso)
                p.setBrush(punto)
                p.drawEllipse(QPointF(0, 0), 4.6, 4.6)
            else:
                if vestido.PIEL is not None and not elegida:
                    p.setOpacity(0.74 + 0.26 * h)
                if not opciones_ui.pintar_nav(p, self, it.clave, 22, color, acento, it is self._hover, it is self._presionado):      # v6.14: su gesto (motions_opciones)
                    pm = _pixmap(it.clave, color if isinstance(color, str) else color, lado * 2)
                    if not pm.isNull():
                        p.drawPixmap(QRectF(-lado / 2, -lado / 2, lado, lado), pm, QRectF(pm.rect()))
            p.restore()
            if it.tipo in ('nav', 'accion') and it.sel.x > 0.02:
                a = max(0.0, min(1.0, (it.sel.x - 0.15) / 0.85))
                tinta = QColor(ui.texto_acento())                  # (v5.63: oscura sobre el acento blanco)
                if vestido.PIEL is not None:
                    tinta = QColorReal(self._tinta_dentro.color)
                tinta.setAlpha(int(255 * a))
                p.setPen(tinta)
                p.setFont(fuente(13, peso='medio'))
                caja = QRectF(r.left() + W_ICONO - 4, r.top(), r.width() - W_ICONO + 2, r.height())
                p.setClipRect(caja.adjusted(-2, 0, 0, 0))
                p.drawText(caja, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), it.texto)
                p.setClipping(False)
        p.end()

    # -- raton ------------------------------------------------------------------------------------------------------------------
    def mouseMoveEvent(self, e):
        it = self._item_en(e.position())
        if it is not self._hover:
            if self._hover is not None:
                self._hover.hover.objetivo = 0.0
            self._hover = it
            if it is not None:
                it.hover.objetivo = 1.0
                if vestido.PIEL is not None and (it.tipo == 'nav' or it.clave == 'ajustes'):
                    import momentos
                    momentos.preparar(self.window(), it.clave)
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                self.setToolTip(it.texto if it.tipo == 'accion' or it.sel.x < 0.5 else '')
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
                self.setToolTip('')
            motor_resortes.pedir(self)

    def leaveEvent(self, e):
        if self._hover is not None:
            self._hover.hover.objetivo = 0.0
            self._hover = None
            motor_resortes.pedir(self)
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        it = self._item_en(e.position())
        if it is None:
            # el cristal vacio de la isla arrastra la ventana
            h = self.window().windowHandle() if self.window() is not None else None
            if h is not None:
                h.startSystemMove()
            return
        self._presionado = it
        it.press.objetivo = 1.0
        motor_resortes.pedir(self)

    def mouseReleaseEvent(self, e):
        it, self._presionado = self._presionado, None
        if it is None:
            return
        it.press.objetivo = 0.0
        motor_resortes.pedir(self)
        if e.button() == Qt.MouseButton.LeftButton and self._item_en(e.position()) is it:
            if it.tipo == 'nav':
                self.pagina.emit(it.clave)
            elif it.tipo == 'accion':
                self.accion.emit(it.clave, self.rect_de(it.clave))

    def mouseDoubleClickEvent(self, e):
        if self._item_en(e.position()) is None:
            self.accion.emit('maximizar', QRectF())


class ControlesVentana(QWidget):
    """Minimizar · maximizar/restaurar · cerrar, dentro de la interfaz, en una capsula pequeña de la esquina de arriba a la derecha."""
    accion = Signal(str)

    def __init__(self, padre):
        super().__init__(padre)
        self.setMouseTracking(True)
        self._claves = ['min', 'max', 'cerrar']
        self._hover = [Resorte(0.0, 420.0, 26.0) for _ in self._claves]
        self._press = [Resorte(0.0, 620.0, 34.0) for _ in self._claves]
        self._maximizada = False
        self._i_hover = -1
        self._i_press = -1
        self.setFixedSize(3 * 36 + 16 + 2 * MARGEN, 40 + 2 * MARGEN)
        self.reposicionar()

    def poner_maximizada(self, si):
        self._maximizada = bool(si)
        self.update()

    def reposicionar(self):
        p = self.parentWidget()
        if p is not None:
            self.move(p.width() - self.width() - 4, 0)

    def _rect(self, i):
        return QRectF(MARGEN + 8 + i * 36, MARGEN + 2, 36, 36)

    def _en(self, pos):
        for i in range(3):
            if self._rect(i).contains(pos):
                return i
        return -1

    def paso_resorte(self, dt):
        sigue = False
        for r in self._hover + self._press:
            sigue = r.paso(dt) or sigue
        self.update()
        return sigue

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        caps = QRectF(MARGEN + 0.5, MARGEN + 0.5, self.width() - 2 * MARGEN - 1, 39)
        radio = caps.height() / 2.0
        p.setPen(Qt.PenStyle.NoPen)
        piel = vestido.PIEL
        tinta = piel.isla(p, caps, piel_ui.estado(self, nivel=0)) or piel_ui.Tinta(piel.texto) if piel is not None else None
        for grosor, alfa in ((12, 10), (6, 22)) if piel is None else ():
            p.setBrush(QColor(0, 0, 0, alfa))
            p.drawRoundedRect(caps.adjusted(-grosor / 2, -grosor / 2 + 4, grosor / 2, grosor / 2 + 4), radio + grosor / 2, radio + grosor / 2)
        g = QLinearGradient(caps.topLeft(), caps.bottomLeft())
        g.setColorAt(0.0, QColor('#141F36'))
        g.setColorAt(1.0, QColor('#0B1220'))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(255, 255, 255, 30), 1.0))
        if piel is None:
            p.drawRoundedRect(caps, radio, radio)
        for i, clave in enumerate(self._claves):
            r = self._rect(i)
            h = max(0.0, min(1.0, self._hover[i].x))
            esc = 1.0 + 0.10 * h - 0.10 * max(0.0, self._press[i].x)
            peligro = clave == 'cerrar'
            if h > 0.02:
                p.setPen(Qt.PenStyle.NoPen)
                if peligro:
                    for grosor, alfa in ((8, 30), (3, 70)):
                        p.setBrush(QColor(239, 68, 68, int(alfa * h)))
                        p.drawEllipse(r.adjusted(2 - grosor / 2, 2 - grosor / 2, -2 + grosor / 2, -2 + grosor / 2))
                    p.setBrush(QColor(239, 68, 68, int(230 * h)))
                else:
                    p.setBrush(QColor(255, 255, 255, int(30 * h)) if piel is None else vestido.col(tinta.color, 40 * h))
                p.drawEllipse(r.adjusted(2, 2, -2, -2))
            nombre = 'restaurar' if (clave == 'max' and self._maximizada) else clave
            color = '#FFFFFF' if (h > 0.3) else '#9FB0CC'
            if piel is not None:
                color = '#FFFFFF' if peligro and h > 0.3 else QColorReal(tinta.color).name()
            pm = _pixmap(nombre, color, 32)
            if not pm.isNull():
                p.save()
                p.translate(r.center())
                p.scale(esc, esc)
                lado = 15
                p.drawPixmap(QRectF(-lado / 2, -lado / 2, lado, lado), pm, QRectF(pm.rect()))
                p.restore()
        p.end()

    def mouseMoveEvent(self, e):
        i = self._en(e.position())
        if i != self._i_hover:
            if self._i_hover >= 0:
                self._hover[self._i_hover].objetivo = 0.0
            self._i_hover = i
            if i >= 0:
                self._hover[i].objetivo = 1.0
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                self.setToolTip({'min': tr('Minimizar'), 'max': tr('Restaurar') if self._maximizada else tr('Maximizar'), 'cerrar': tr('Cerrar')}[self._claves[i]])
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
            motor_resortes.pedir(self)

    def leaveEvent(self, e):
        if self._i_hover >= 0:
            self._hover[self._i_hover].objetivo = 0.0
            self._i_hover = -1
            motor_resortes.pedir(self)
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        i = self._en(e.position())
        if i < 0:
            h = self.window().windowHandle() if self.window() is not None else None
            if h is not None:
                h.startSystemMove()
            return
        self._i_press = i
        self._press[i].objetivo = 1.0
        motor_resortes.pedir(self)

    def mouseReleaseEvent(self, e):
        i, self._i_press = self._i_press, -1
        if i < 0:
            return
        self._press[i].objetivo = 0.0
        motor_resortes.pedir(self)
        if self._en(e.position()) == i:
            self.accion.emit(self._claves[i])


class MarcaCinema(QWidget):
    """La marca «CINEMA PRODUCTIONS» (blanca, fondo transparente) en la esquina de arriba a la izquierda de Inicio, a la altura de la isla.
    No recibe el ratón (arrastrar la franja de arriba sigue moviendo la ventana) y se oculta si la ventana es tan estrecha que chocaría con la isla."""
    ALTO_LOGO = 26
    MARGEN_X = 28

    def __init__(self, padre, ruta):
        super().__init__(padre)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._origen = QPixmap(str(ruta)) if ruta else QPixmap()
        self._pm = None
        self._dpr = 0.0
        self._en_inicio = False
        self._oscura = False
        self.hide()

    def _sobre_claro(self):
        """v6.14: ¿detrás hay un fondo claro? La animación de la apariencia, si es clara; sin tarjeta gráfica que la mueva, queda la escena oscura de siempre."""
        if vestido.AP is None or not vestido.AP.fondo_claro:
            return False
        go = getattr(self.window(), 'go_panel', None)
        return go is None or getattr(go, 'viva', None) is not None

    def _preparar(self):
        dpr = max(1.0, float(self.devicePixelRatioF()))
        oscura = self._sobre_claro()
        if self._pm is None or abs(dpr - self._dpr) > 0.01 or oscura != self._oscura:
            self._dpr, self._oscura = dpr, oscura
            if self._origen.isNull():
                self._pm = QPixmap()
            else:
                self._pm = self._origen.scaledToHeight(int(round(self.ALTO_LOGO * dpr)), Qt.TransformationMode.SmoothTransformation)
                self._pm.setDevicePixelRatio(dpr)
                if self._oscura:                       # v6.14: sobre amarillo, naranja o blanco, la marca en la tinta de la página
                    q = QPainter(self._pm)
                    q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                    q.fillRect(self._pm.rect(), QColor(vestido.AP.sobre_fondo))
                    q.end()
            self.setFixedSize(int(round(self._pm.width() / dpr)), int(round(self._pm.height() / dpr))) if not self._pm.isNull() else self.setFixedSize(1, 1)

    def poner_en_inicio(self, si):
        self._en_inicio = bool(si)
        self.reposicionar()

    def reposicionar(self, isla=None):
        p = self.parentWidget()
        if p is None:
            return
        self._preparar()
        isla = isla if isla is not None else getattr(p, 'isla', None)
        if self._pm is None or self._pm.isNull() or not self._en_inicio:
            self.hide()
            return
        # la isla ENTRA animada y se recentra con resorte: se usa su sitio de REPOSO (centrada, asentada a 6 px), no su posición de este instante
        y = int(6 + isla.height() / 2 - self.height() / 2) if isla is not None else 22
        x = self.MARGEN_X
        if isla is not None and x + self.width() + 24 > (p.width() - isla.width()) / 2 + MARGEN:         # no cabe junto a la isla: se oculta
            self.hide()
            return
        self.move(x, max(8, y))
        self.show()
        self.raise_()

    def paintEvent(self, _e):
        if vestido.AP is not None and self._pm is not None and self._sobre_claro() != self._oscura:
            self._preparar()                           # (la animación se rindió y volvió la escena oscura, o al revés)
        if self._pm is None or self._pm.isNull():
            return
        p = QPainter(self)
        p.setOpacity(0.92)
        p.drawPixmap(0, 0, self._pm)


class MarcoVentana(QWidget):
    """El borde de 1 px de la ventana sin barra de titulo (no recibe el raton)."""
    def __init__(self, padre):
        super().__init__(padre)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)

    def paintEvent(self, _e):
        w = self.window()
        if w is not None and (w.isMaximized() or w.isFullScreen()):
            return
        r = _e.rect()                      # (v5.82: cubre la ventana entera y entra en cada repintado: si no toca el borde, nada que pintar)
        if r.left() > 1 and r.top() > 1 and r.right() < self.width() - 2 and r.bottom() < self.height() - 2:
            return
        p = QPainter(self)
        p.setPen(QPen(QColor(255, 255, 255, 36) if vestido.AP is None else vestido.col(vestido.AP.sobre_fondo, 60), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        p.end()


class BordesVentana(QObject):
    """Arrastrar la franja de arriba mueve la ventana; los bordes (6 px) la redimensionan. Un filtro global de eventos del raton
    (sin widgets extra encima del contenido)."""
    FRANJA = 8          # alto de la franja de arrastre arriba
    GROSOR = 6

    def __init__(self, ventana, al_cerrar_paneles=None):
        super().__init__(ventana)
        self._v = ventana
        self._al_clic_fuera = al_cerrar_paneles
        self._ini = None
        QApplication.instance().installEventFilter(self)

    def _bordes(self, pos_global):
        v = self._v
        if v.isMaximized() or v.isFullScreen():
            return Qt.Edge(0)
        p = v.mapFromGlobal(pos_global.toPoint())
        b = Qt.Edge(0)
        if p.x() <= self.GROSOR:
            b |= Qt.Edge.LeftEdge
        if p.x() >= v.width() - self.GROSOR:
            b |= Qt.Edge.RightEdge
        if p.y() <= self.GROSOR:
            b |= Qt.Edge.TopEdge
        if p.y() >= v.height() - self.GROSOR:
            b |= Qt.Edge.BottomEdge
        return b

    # -- mantener pulsado en cualquier zona «vacía» y arrastrar mueve la ventana ---------------------------------------------
    _INTERACTIVOS = (QAbstractButton, QAbstractItemView, QAbstractSlider, QAbstractSpinBox, QComboBox, QLineEdit, QTextEdit)

    @classmethod
    def _arrastrable(cls, w):
        """True si pulsar en `w` no hace nada propio: ni el ni sus madres son botones, campos, listas o widgets con su propio
        mousePressEvent (lienzos, ondas, tarjetas clicables…). Un widget puede vetarse con la propiedad `no_arrastrar`."""
        n = 0
        while w is not None and n < 40:
            if w.property('no_arrastrar') or isinstance(w, cls._INTERACTIVOS):
                return False
            if isinstance(w, QAbstractScrollArea) and not isinstance(w, QScrollArea):
                return False
            if w.cursor().shape() != Qt.CursorShape.ArrowCursor and not isinstance(w, (QFrame, QLabel)):
                return False
            if getattr(w, '_clicable', False):
                return False
            for k in type(w).__mro__:
                if k.__module__.startswith('PySide6') or k.__name__ == 'Tarjeta':
                    break
                if any(m in k.__dict__ for m in ('mousePressEvent', 'mouseMoveEvent', 'mouseReleaseEvent')):
                    return False
            if w.cursor().shape() in (Qt.CursorShape.PointingHandCursor, Qt.CursorShape.IBeamCursor):
                return False
            if w.isWindow():
                break
            w = w.parentWidget()
            n += 1
        return True

    def _mano(self, cerrada):
        """v6.14: el cursor sobre una pieza del fondo: mano abierta (False), cerrada (True) o la flecha (None)."""
        if cerrada != getattr(self, '_mano_puesta', None):
            self._mano_puesta = cerrada
            f = self._v.fondo
            f.unsetCursor() if cerrada is None else f.setCursor(Qt.CursorShape.ClosedHandCursor if cerrada else Qt.CursorShape.OpenHandCursor)

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseButtonRelease:
            self._ini = None
            cuerpos = getattr(getattr(self._v, 'fondo', None), 'cuerpos', None)                  # v6.14: tenía cogida una pieza del fondo: la lanza
            if cuerpos is not None and cuerpos.cogida is not None:
                cuerpos.soltar()
                self._mano(None)
                return True
            return False
        if t not in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress):
            return False
        try:
            if not isinstance(obj, QWidget) or obj.window() is not self._v:
                return False
            g = ev.globalPosition()
            if t == QEvent.Type.MouseMove and getattr(self, '_ini', None) is not None:
                if ev.buttons() & Qt.MouseButton.LeftButton:
                    if (g - self._ini).manhattanLength() >= 8:
                        self._ini = None
                        h = self._v.windowHandle()
                        if h is not None and not self._v.isMaximized():
                            h.startSystemMove()
                            return True
                else:
                    self._ini = None
            if t == QEvent.Type.MouseButtonPress and self._al_clic_fuera is not None:
                self._al_clic_fuera(obj)
            b = self._bordes(g)
            if t == QEvent.Type.MouseMove:
                if ev.buttons() == Qt.MouseButton.NoButton:
                    cur = {Qt.Edge.LeftEdge: Qt.CursorShape.SizeHorCursor, Qt.Edge.RightEdge: Qt.CursorShape.SizeHorCursor,
                           Qt.Edge.TopEdge: Qt.CursorShape.SizeVerCursor, Qt.Edge.BottomEdge: Qt.CursorShape.SizeVerCursor,
                           Qt.Edge.LeftEdge | Qt.Edge.TopEdge: Qt.CursorShape.SizeFDiagCursor,
                           Qt.Edge.RightEdge | Qt.Edge.BottomEdge: Qt.CursorShape.SizeFDiagCursor,
                           Qt.Edge.RightEdge | Qt.Edge.TopEdge: Qt.CursorShape.SizeBDiagCursor,
                           Qt.Edge.LeftEdge | Qt.Edge.BottomEdge: Qt.CursorShape.SizeBDiagCursor}.get(b)
                    if cur is not None:
                        if not getattr(self, '_cursor_puesto', False):
                            QApplication.setOverrideCursor(cur)
                            self._cursor_puesto = True
                        else:
                            QApplication.changeOverrideCursor(cur)
                    elif getattr(self, '_cursor_puesto', False):
                        QApplication.restoreOverrideCursor()
                        self._cursor_puesto = False
                    if vestido.PIEL is not None:
                        f = self._v.fondo
                        q = f.mapFromGlobal(g.toPoint())
                        self._mano(False if not isinstance(obj, self._INTERACTIVOS) and not f._cubierto and f.cuerpos.pieza_en(q.x(), q.y()) is not None else None)
                elif vestido.PIEL is not None and self._v.fondo.cuerpos.cogida is not None:
                    return True
                return False
            # clic
            if ev.button() != Qt.MouseButton.LeftButton:
                return False
            h = self._v.windowHandle()
            if h is None:
                return False
            if int(b.value if hasattr(b, 'value') else b):
                h.startSystemResize(b)
                return True
            p = self._v.mapFromGlobal(g.toPoint())
            if p.y() <= self.FRANJA and not self._v.isMaximized():
                h.startSystemMove()
                return True
            if vestido.PIEL is not None and not isinstance(obj, self._INTERACTIVOS) and self._v.fondo.coger(self._v.fondo.mapFrom(self._v, p)):
                self._mano(True)
                return True
            self._ini = g if (not self._v.isMaximized() and self._arrastrable(obj)) else None
        except Exception:
            return False
        return False
