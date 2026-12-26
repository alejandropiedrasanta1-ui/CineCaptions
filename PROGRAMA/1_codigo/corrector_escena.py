# CineCaptions · By Cinema Productions
# 1_codigo/corrector_escena.py — v6.14: el Corrector con la composición «Escenario»: la hoja de palabras, el móvil en su pedestal, el muelle y la cúpula de Generar.
"""
corrector_escena.py  (v6.14)
----------------------------
El usuario eligió la composición C, «Escenario» (2026-12-24). La lógica del Corrector no cambia: WordTagWindow (script principal) crea sus piezas de siempre y, si hay
piel, montar(ventana) las cambia de sitio:
    · a la izquierda, la hoja con las palabras (palabras_escena)
    · a la derecha, el video sobre el pedestal de la apariencia y el nombre de la página, gigante, por delante
    · abajo, el muelle: los pinceles, y las teclas de asistencia, tamaño, colores y letra, y más herramientas (cada una abre su globo)
    · «Generar», la cúpula; «Aplicar correcciones en DaVinci», encima de ella cuando toca
Los botones de siempre siguen existiendo (guardan su texto, si están activos y lo que hacen): la cúpula y las teclas son su cara nueva.
"""
from PySide6.QtCore import QEvent, QPointF, QRectF, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

import movimiento as mov
import piel_ui
import qt_kit as ui
import vestido
from escena_lienzo import SUAVE, lamina
from escenario_ui import Cupula, Globo, Muelle, Opcion, Tecla, Titulo
from piel_ui import Estado
from qt_kit import tr

PIEL = vestido.PIEL


# ======================================================================================================================== la página
class Escena(QWidget):
    def __init__(self, v):
        super().__init__(v)
        self.v, self._pm, self._ped = v, None, QRectF()
        self._reloj = QTimer(self)
        self._reloj.timeout.connect(self._late)
        v._lienzo_card.setParent(self)
        v.vista_bloque.setParent(self)
        v.vista_bloque.setMinimumHeight(0)
        v.vista_bloque.poner_marco_piel()
        self.titulo = Titulo(tr('Corrector'), self)
        self.muelle = m = Muelle(self)
        if v.modo == v.MODO_MARCAS:
            b = v.brush_btn
            m.fila += [Opcion(x, (lambda x=x: b.get() == x), (lambda x=x: b.boton(x).click()), m, (lambda x=x: b._conteos.get(x))) for x in b._value_list]
            b._var.observar(lambda *_: [w.update() for w in m.fila], m)              # (con las teclas 1 a 5 también se cambia)
        else:
            v.corte_btn.setParent(self)
        self.g_tamano = Globo(self, [v.control_tamano], 300)
        self.g_mas = Globo(self, [v.herr_barra, v._ajustes_extra], 700, lambda: v._poner_editor_minimo(True))
        self.t_mas = Tecla('mas_herramientas', tr('Más herramientas'), self._mas, m)
        teclas = [Tecla('tamano', tr('Tamaño'), self.g_tamano.alternar, m)]
        if v.modo == v.MODO_MARCAS:
            teclas.insert(0, Tecla('asistencia', tr('Asistencia'), lambda _t: v.ia_btn.click() if hasattr(v.ia_btn, 'click') else v._sugerir_con_ia(), m))
            v.tarjeta_colores.setProperty('panel', True)                       # (ya es una tarjeta: el globo no le pone otra debajo)
            v.tarjeta_colores.layout().setContentsMargins(18, 14, 18, 22)
            self.g_colores = Globo(self, [v.tarjeta_colores], 380)
            self.t_colores = Tecla('colores_letra', tr('Colores y letra'), self.g_colores.alternar, m)
            v.tarjeta_colores.installEventFilter(self)
            teclas.append(self.t_colores)
            self.t_colores.setVisible(not v.tarjeta_colores.isHidden())
        m.fila += teclas + [self.t_mas]
        self.cupula = Cupula(v.generar_btn, self)
        # «Aplicar correcciones en DaVinci»: una tecla junto al video; el botón de siempre solo sale debajo del título un momento, para decir cómo fue
        self._texto_retocar = v.retocar_btn.text()
        self.t_retocar = Tecla('aplicar_correcciones', self._texto_retocar, lambda _t: v.retocar_btn.click(), self)
        for w in (v.retocar_btn, v.retocar_motion):
            oculto = w.isHidden()
            w.setParent(self)
            w.installEventFilter(self)
            w.setVisible(not oculto)
        v.generar_btn.setParent(v._piezas_ocultas)

    def _mas(self, tecla):
        if self.g_mas.abierto():
            self.g_mas.cerrar()
        else:
            self.v._poner_editor_minimo(False)
            self.g_mas.abrir(tecla)

    def eventFilter(self, o, ev):
        if o is self.v.retocar_btn and o.text() != getattr(self, '_dicho', self._texto_retocar):        # (cambió lo que dice)
            self._dicho = o.text()
            ui.despues(0, self.colocar, self)
        if ev.type() in (QEvent.Type.ShowToParent, QEvent.Type.HideToParent):
            if o is self.v.tarjeta_colores:
                si = not o.isHidden()
                if self.t_colores.isHidden() == si:
                    self.t_colores.setVisible(si)
                    ui.despues(0, self.colocar, self)
            else:
                ui.despues(0, self.colocar, self)
        return False

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.colocar()

    def _late(self):
        """El pedestal de algunas pieles se mueve solo: otro dibujo, 24 veces por segundo como mucho."""
        if not self.isVisible() or self.window().isMinimized() or mov.quieto():
            self._reloj.stop()
            return
        self._pm = None
        self.update(self._ped.adjusted(-30, -30, 30, 30).toAlignedRect())

    def showEvent(self, e):
        super().showEvent(e)
        self.colocar()
        if piel_ui.se_mueve('pedestal') and not mov.quieto():
            self._reloj.start(42)

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    def colocar(self):
        v, W, H = self.v, self.width(), self.height()
        if W < 200 or H < 200:
            return
        esc = max(0.74, min(1.45, W / 1304.0, H / 770.0))
        col = max(330.0, min(W * 0.375, 700.0))
        alto_m = round(84 * esc)
        y_m = H - alto_m - 2
        self.muelle.setFixedHeight(alto_m)
        esc_m = esc
        while self.muelle.ancho_natural(esc_m) > W - col * 0.62 and esc_m > 0.6:      # (nombres largos en otros idiomas)
            esc_m -= 0.04
        an_m = self.muelle.ancho_natural(esc_m)
        x_hoja, an_hoja = 8, W - col - 24
        self.muelle.setGeometry(round(max(4, x_hoja + (an_hoja - an_m) / 2)), y_m, an_m, alto_m)
        self.muelle.ordenar(esc_m)
        v._lienzo_card.setGeometry(x_hoja, 14, round(an_hoja), y_m - 14 - round(16 * esc))
        # el protagonista
        puede = not v.retocar_btn.isHidden()
        dice = puede and v.retocar_btn.text() != self._texto_retocar
        retoca = dice or not v.retocar_motion.isHidden()
        d_c = min(172.0 * esc, col * 0.42)
        libre = H - d_c - (46 if retoca else 14)
        cx = W - col / 2 - 4
        px = min(60.0 * esc, col * 0.135)
        d = min(col * 0.97, (libre - px * 0.75) / 1.04)
        self._ped = QRectF(cx - d / 2, px * 0.1 + d * 0.05, d, d)
        alto = d * 0.98
        v.vista_bloque.setGeometry(round(cx - alto * 0.32), round(self._ped.center().y() - alto * 0.545), round(alto * 0.64), round(alto))
        y_t = self._ped.bottom() - px * 0.62
        self.titulo.setGeometry(round(cx - col / 2 - 6), round(y_t - px * 0.65), round(col + 12), round(px * 2.3))     # (con aire: la cola de una «р» y su sombra)
        self.titulo.poner(round(px))
        self.titulo.raise_()
        if retoca:
            y = round(y_t + px * 1.45)
            for w in (v.retocar_motion, v.retocar_btn):
                an = min(round(col - 10), w.sizeHint().width() + 10)
                w.setGeometry(round(cx - an / 2), y, an, w.height())
        if not dice:                                            # (en su sitio, pero sin verse: es quien hace el trabajo)
            v.retocar_btn.setGeometry(-400, -80, 300, 36)
        lado = round(max(58.0, d * 0.155) / 0.76)
        self.t_retocar.setVisible(puede)
        self.t_retocar.setGeometry(round(cx + d * 0.375 - lado / 2), round(self._ped.center().y() - lado / 2), lado, lado)
        self.t_retocar.raise_()
        lado = round(d_c / (1 - 2 * Cupula.AIRE))
        self.cupula.setGeometry(round(cx + col * 0.10 - lado / 2), H - lado + round(lado * Cupula.AIRE * 0.8), lado, lado)
        if v.modo != v.MODO_MARCAS:
            v.corte_btn.move(x_hoja, y_m - 4)
        for g in (self.g_tamano, self.g_mas, getattr(self, 'g_colores', None)):
            if g is not None and g.abierto():
                g.cerrar()
        self._pm = None
        self.update()

    def zonas_ocupadas(self):
        """(el fondo de la apariencia no pone piezas detrás de esto)"""
        fijas = [w for w in (self.v._lienzo_card, self.muelle, self.cupula, self.titulo, self.v.retocar_btn) if w.isVisible()]
        return [w.geometry() for w in fijas] + [self._ped.adjusted(-14, -10, 14, 22).toAlignedRect(), self.v.vista_bloque.geometry()]

    def paintEvent(self, ev):
        a = PIEL.ESCENA_AIRE
        zona = self._ped.adjusted(-a, -a, a, a).toAlignedRect()
        if self._ped.isEmpty() or not ev.region().intersects(zona):
            return
        if self._pm is None:                                    # (el video de delante pide repintar a cada cuadro: el pedestal ya va hecho)
            d = self._ped.width()
            self._pm = lamina(d + 2 * a, d + 2 * a, self.devicePixelRatioF(), lambda p: PIEL.pedestal(p, QRectF(a, a, d, d), Estado(nivel=0, t=piel_ui.ahora())))
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        p.drawPixmap(self._ped.topLeft() - QPointF(a, a), self._pm)
        p.end()


def montar(v):
    """`v` = la WordTagWindow recién construida."""
    capa = v.layout()
    while capa.count():
        w = capa.takeAt(0).widget()
        if w is not None:
            w.setParent(v._piezas_ocultas)
    v._avanzado_editor = [v._ajustes_extra]                     # (sin la línea de atajos: menos texto)
    v.atajos_label.hide()
    v.pista_pincel.hide()
    v.pista_pincel.setMaximumHeight(0)
    v._escena = Escena(v)
    capa.setContentsMargins(0, 0, 0, 0)
    capa.addWidget(v._escena, 1)
    v._poner_editor_minimo(True)
