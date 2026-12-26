# CineCaptions · By Cinema Productions
# 1_codigo/ajustes_escena.py — v6.14: Ajustes con la composición «Escenario»: una página más, con sus tres cartas grandes y las pestañas en el muelle.
"""
ajustes_escena.py  (v6.14)
--------------------------
El usuario eligió la composición C, «Escenario» (2026-12-24). Con piel, la VentanaAjustes de siempre (ajustes_ui: sus páginas, su borrador, Aplicar y Listo) deja de ser un
panel flotante y ocupa la ventana como una página más, con el menú de arriba a la vista:
    montar(v)        recoloca sus piezas: título gigante, la página elegida, el muelle con las pestañas y la cúpula «Listo»; Cancelar y Aplicar salen cuando hay algo que aplicar
    CartasDestino    con qué trabaja GO: tres cartas; la elegida viaja al centro y crece
    CapaPagina       lo que hace de CapaModal: tapa la ventana entera, sin velo
    _Relevo          (v6.15) de una pestaña a otra: la hoja de antes sale lanzada y la nueva llega por el otro lado; el título cambia con ella (titulo_vivo.py)
"""
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QPainter, QPixmap, QRegion
from PySide6.QtWidgets import QVBoxLayout, QWidget

import movimiento as mov
import opciones_ui
import piel_ui
import qt_kit as ui
import titulo_vivo
from escena_lienzo import SUAVE, que_quepa
from escenario_ui import CartasGrandes, Cupula, Muelle, Opcion
from qt_kit import tr

CartasDestino = CartasGrandes            # (con qué trabaja GO: ajustes_ui._pag_general)


class CapaPagina(QWidget):
    """La ventana entera para `panel`; la isla, el logotipo y los botones de la ventana se quedan por encima."""

    def __init__(self, app, panel):
        super().__init__(app)
        import ajustes_ui
        ajustes_ui.CapaModal.abiertas.add(self)
        self.app, self._panel = app, panel
        panel.setParent(self)
        app.installEventFilter(self)
        self._ajustar()
        self.show()
        self.raise_()
        for n in ('isla', 'ctrl_ventana', 'marca_cinema', 'registro_flotante', 'marco_ventana'):
            w = getattr(app, n, None)
            if w is not None and w.parentWidget() is app:
                w.raise_()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()

    def _ajustar(self):
        self.setGeometry(self.app.rect())
        self._panel.setGeometry(self.rect())

    def eventFilter(self, o, ev):
        if o is self.app and ev.type() == QEvent.Type.Resize:
            self._ajustar()
        return False

    def mousePressEvent(self, e):
        e.accept()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self._panel.cerrar()
            e.accept()
            return
        super().keyPressEvent(e)

    def cerrar(self):
        self.app.removeEventFilter(self)
        self.hide()
        self.deleteLater()


class _Hoja(QWidget):
    """Donde va la página elegida: sobre una hoja de la piel, menos las cartas de General, que van sueltas."""

    def __init__(self, padre):
        super().__init__(padre)
        self.lisa = True
        c = QVBoxLayout(self)
        c.setContentsMargins(0, 0, 0, 0)

    def poner_lisa(self, si):
        self.lisa = si
        self.setProperty('panel', None if si else True)
        self.layout().setContentsMargins(*((0, 0, 0, 0) if si else (14, 14, 14, 24)))
        self.update()

    def paintEvent(self, _e):
        if not self.lisa:
            p = QPainter(self)
            p.setRenderHints(SUAVE)
            piel_ui.superficie(p, self.rect(), self, n=1)
            p.end()


class _Relevo(QWidget):
    """Tapa la banda de la hoja mientras se cambia de pestaña. Son dos fotos: debajo no se repinta nada."""
    SALE, ESPERA, DURA = 0.20, 0.07, 0.50

    def __init__(self, pag, sentido, hacer):
        super().__init__(pag)
        self.pag, self.s, self.t = pag, sentido, 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.a, self.ra = self._foto()
        hacer()
        self.b, self.rb = self._foto()
        self.setGeometry(QRect(0, 0, pag.width(), pag.height()).intersected(self.ra.united(self.rb).adjusted(-pag.width(), -26, pag.width(), 26)))
        self.show()
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.raise_()
        for w in (pag.titulo._vivo, pag.muelle, pag.cupula):
            if w is not None:
                w.raise_()
        opciones_ui.reloj().pedir(self)

    def _foto(self):
        h, f = self.pag.hoja, self.pag.devicePixelRatioF()
        pm = QPixmap(max(1, round(h.width() * f)), max(1, round(h.height() * f)))
        pm.setDevicePixelRatio(f)
        pm.fill(Qt.GlobalColor.transparent)
        h.render(pm, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
        return pm, h.geometry()

    def paso(self, dt):
        self.t += min(dt, 0.034)
        if self.t >= self.DURA:
            self.quitar()
            return False
        self.update()
        return True

    def quitar(self):
        if self.pag._relevo is self:
            self.pag._relevo = None
        self.hide()
        self.deleteLater()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        p.translate(-self.x(), -self.y())
        self.pag.pintar_fondo(p)
        W, u, v = self.pag.width(), mov.lim(self.t / self.SALE), mov.lim((self.t - self.ESPERA) / (self.DURA - self.ESPERA))
        if u < 1.0:
            self._pone(p, self.a, self.ra, -self.s * W * u * u, -self.s * 7.0 * u)
        if v > 0.0:
            k = titulo_vivo._atras(v, 1.15)
            self._pone(p, self.b, self.rb, self.s * W * (1.0 - k), self.s * 7.0 * (1.0 - k))
        p.end()

    @staticmethod
    def _pone(p, pm, r, dx, giro):
        c = r.center()
        p.save()
        p.translate(c.x() + 1 + dx, c.y() + 1)
        p.rotate(giro)
        p.drawPixmap(QPointF(-r.width() / 2.0, -r.height() / 2.0), pm)
        p.restore()


class _Pagina(QWidget):
    """Coloca las piezas (se pone dentro de la VentanaAjustes, a su tamaño)."""

    def __init__(self, v, listo):
        super().__init__(v)
        self.v = v
        self.setProperty('fondo_de_pagina', True)
        self.titulo = ui.Etiqueta(tr('Ajustes'), 60, peso='extra', color='#FFFFFF', alineacion=Qt.AlignmentFlag.AlignCenter)
        self.titulo.setParent(self)
        self._relevo = None
        titulo_vivo.vivir(self.titulo, self)
        self.hoja = _Hoja(self)
        self.hoja.layout().addWidget(v.pila)
        self.muelle = Muelle(self)
        v.pestanas.setParent(self)
        v.pestanas.hide()
        self.muelle.fila = [Opcion(n, (lambda k=k: v.pestanas._sel == k), (lambda k=k: v.pestanas.elegir(k)), self.muelle) for k, n in enumerate(v.pestanas._nombres)]
        listo.setParent(self)
        listo.hide()
        self.cupula = Cupula(listo, self)
        self.pie = QWidget(self)
        self.pie.setLayout(QVBoxLayout())
        v.pila.currentChanged.connect(lambda _k: self.colocar())

    def relevar(self, k, hacer):
        """`hacer` pone la pestaña `k`. False: no hay relevo (sin animaciones, o aún no se ve) y lo hace quien llama."""
        antes = self.v.pila.currentIndex()
        if self._relevo is not None:
            self._relevo.quitar()
        if k == antes or mov.quieto() or not self.isVisible() or self.window().isMinimized():
            return False
        self._relevo = _Relevo(self, 1 if k > antes else -1, hacer)
        return True

    def paintEvent(self, ev):
        p = QPainter(self)
        self.pintar_fondo(p)
        p.end()

    def pintar_fondo(self, p):
        import fondos_apariencia
        fondo = getattr(self.v.app, 'fondo', None)
        hecho = getattr(fondo, '_lienzo', None)
        if hecho is not None and hecho[0][:3] == (self.width(), self.height(), round(self.devicePixelRatioF(), 2)):
            p.drawImage(0, 0, hecho[1])                                    # (el lienzo de la página, que ya estaba hecho)
        else:
            p.drawImage(QPointF(0, 0), fondos_apariencia.lienzo_dialogo(self.width(), self.height(), self.devicePixelRatioF()))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.colocar()

    def showEvent(self, e):
        super().showEvent(e)
        self.colocar()

    def colocar(self):
        W, H = self.width(), self.height()
        if W < 200 or H < 200:
            return
        esc = max(0.72, min(1.4, W / 1360.0, H / 860.0))
        general = self.v.pila.currentIndex() == 0
        px = round((92 if general else 74) * esc)
        self.titulo.setText(tr('Ajustes') if general else self.v.pestanas._nombres[self.v.pila.currentIndex()])
        self.titulo.setFont(que_quepa(self.titulo.text(), px, W * 0.8))
        y = round(80 * max(esc, 0.94))
        self.titulo.setGeometry(0, y, W, round(px * 1.22))
        alto_m = round(84 * esc)
        an_m = self.muelle.ancho_natural(esc)
        self.muelle.setGeometry(round((W - an_m) / 2), H - alto_m - 18, an_m, alto_m)
        self.muelle.ordenar(esc)
        d = round(118 * esc / (1 - 2 * Cupula.AIRE))                      # (pegada al muelle y casi de su alto: la página se queda con el sitio)
        self.cupula.setGeometry(self.muelle.x() + an_m + round(2 * esc), H - 18 - alto_m // 2 - d // 2, d, d)
        self.hoja.poner_lisa(general)
        arriba = self.titulo.geometry().bottom() + round((2 if general else 10) * esc)
        margen = round(26 * esc) if general else max(24, round((W - (1290 if self.v.pila.currentIndex() == 2 else 1090) * max(esc, 1.0)) / 2))      # (Tutoriales: el video y su lista, a lo ancho)
        abajo = H - alto_m - 18 - round((12 if general else 26) * esc)
        self.hoja.setGeometry(margen, arriba, W - 2 * margen, abajo - arriba)
        self.pie.setGeometry(round(20 * esc), H - alto_m - 18, max(120, self.muelle.x() - round(34 * esc)), alto_m)
        self.update()


def montar(v, listo, cancelar):
    """`v` = la VentanaAjustes recién construida; `listo` y `cancelar`, sus botones de abajo."""
    capa = v.layout()
    while capa.count():
        w = capa.takeAt(0).widget()
        if w is not None:
            w.setParent(v)
            w.hide()
    v.pila.show()
    v.setProperty('piel', 'nada')                                         # (ya no es un panel flotante)
    v.setStyleSheet('')
    v._pagina = g = _Pagina(v, listo)
    capa.addWidget(g, 1)
    c = g.pie.layout()
    c.setContentsMargins(0, 0, 0, 0)
    c.setSpacing(4)
    linea, cl = ui.caja_h(espacio=10)
    cl.addWidget(v.estado)
    cl.addWidget(v.reiniciar_btn)
    cl.addStretch(1)
    c.addWidget(linea)
    botones, cb = ui.caja_h(espacio=10)
    for b in (cancelar, v.aplicar_btn):
        b.setMinimumWidth(0)
        b.setMaximumWidth(140)
        cb.addWidget(b)
    cb.addStretch(1)
    c.addWidget(botones)
    g.cambios = botones
    botones.setVisible(False)
