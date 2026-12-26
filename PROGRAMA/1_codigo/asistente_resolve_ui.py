# CineCaptions · By Cinema Productions
# 1_codigo/asistente_resolve_ui.py — v6.13 (plan K6): la ventana «Conectar con DaVinci Resolve»: los pasos, con un punto verde en los que ya están y un botón en el que falta.
"""Mira sola cada 3 s mientras está abierta (en un hilo) y se para al cerrarla o con un arreglo en marcha. Se abre desde el panel rápido de Ajustes, donde
solo aparece si Resolve no está conectado."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QVBoxLayout

import asistente_resolve as AR
import qt_kit as ui
from i18n import tr
from qt_kit import Boton, Dialogo, Etiqueta, caja_h, caja_v

CADA_MS = 3000


DIBUJOS = {'instalado': 'app_lista', 'abierto': 'app_abierta', 'proyecto': 'proyecto_abierto', 'ordenes': 'conexion', 'scripts': 'menu_scripts', 'puente': 'puente'}


class AsistenteResolve(Dialogo):
    def __init__(self, padre):
        super().__init__(padre, tr('Conectar con DaVinci Resolve'), 560, 470, minimo=(500, 420))
        self._mirando = self._arreglando = False
        self._firma = None
        capa = QVBoxLayout(self)
        capa.setContentsMargins(26, 22, 26, 20)
        capa.setSpacing(14)
        self._titulo = Etiqueta('DaVinci Resolve', 18, peso='medio', color='#FFFFFF', envolver=True)
        capa.addWidget(self._titulo)
        from camino_ui import Camino
        self._camino = Camino()                                # v6.15: los pasos, dibujados; con palabras, solo el que toca
        capa.addWidget(self._camino)
        capa.addStretch(1)
        self._lista, self._cl = caja_v(espacio=12)
        capa.addWidget(self._lista)
        self._aviso = Etiqueta('', 12, color='#E0A030', envolver=True)
        self._aviso.hide()
        capa.addWidget(self._aviso)
        capa.addStretch(1)
        pie, cp = caja_h(espacio=10)
        cp.addStretch(1)
        self._cerrar_btn = Boton(tr('Cerrar'), self.cerrar, tipo='neutro', alto=38, ancho=120, tam=13)
        cp.addWidget(self._cerrar_btn)
        capa.addWidget(pie)
        self._reloj = QTimer(self)
        self._reloj.setInterval(CADA_MS)
        self._reloj.timeout.connect(self.mirar)

    def showEvent(self, e):
        super().showEvent(e)
        self._reloj.start()
        self.mirar()

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    def mirar(self):
        if self._mirando or self._arreglando:
            return
        self._mirando = True

        def fin(d, error):
            if not ui.vivo(self):
                return
            self._mirando = False
            if error is None and d and not self._arreglando:
                self.pintar(d)
        ui.correr_en_hilo(self, AR.hechos, fin)

    def pintar(self, d):
        lista, antes = AR.pasos(d), getattr(self, '_listo', None)
        titulo = AR.resumen(d, lista)
        firma = (titulo, d.get('proyecto'), tuple(lista))
        listo, self._listo = AR.listo(lista), AR.listo(lista)
        if listo and antes is False:                           # (v6.15: acaba de quedar conectado: se celebra)
            import momentos
            momentos.logrado(self)
        if firma == self._firma:                               # (cada 3 s: si nada cambió, no se rehace)
            return
        self._firma = firma
        self._titulo.setText(titulo)
        ui.limpiar_capa(self._cl)
        import opciones_ui
        from PySide6.QtCore import Qt
        self._camino.poner([(DIBUJOS.get(p.clave, 'conexion'), p.estado, p.titulo) for p in lista])
        toca = next((p for p in lista if p.estado == 'mal'), None)
        if toca is None:
            self._cl.addWidget(opciones_ui.MotionOpcion('todo_bien', 260, viva=True), 0, Qt.AlignmentFlag.AlignHCenter)
            if d.get('proyecto'):
                self._cl.addWidget(ui.Elidida(str(d['proyecto']), 20, color='#FFFFFF', alineacion=Qt.AlignmentFlag.AlignHCenter))
        else:
            centro = Qt.AlignmentFlag.AlignHCenter                                   # v6.15: el dibujo del paso, grande y en medio; debajo, su botón
            self._cl.addWidget(opciones_ui.MotionOpcion(DIBUJOS.get(toca.clave, 'conexion'), 215, viva=True), 0, centro)
            if toca.ayuda:
                self._cl.addWidget(Etiqueta(toca.ayuda, 15, color='#DCE6F5', envolver=True, alineacion=centro))
            if toca.accion:
                b = Boton(toca.boton, None, tipo='primario', alto=48, tam=16, negrita=True)
                b.poner_comando(lambda a=toca.accion, bb=b: self._arreglar(a, bb))
                self._cl.addSpacing(10)
                self._cl.addWidget(b, 0, centro)
        self._cerrar_btn.setText(tr('Listo') if AR.listo(lista) else tr('Cerrar'))

    def _arreglar(self, accion, boton):
        if self._arreglando:
            return
        self._arreglando = True
        boton.setEnabled(False)
        self._aviso.hide()

        def fin(r, error):
            if not ui.vivo(self):
                return
            self._arreglando = False
            self._firma = None
            ok, texto = r if r and error is None else (False, str(error or ''))
            if not ok and texto:
                self._aviso.setText(texto)
                self._aviso.show()
            self.mirar()
        ui.correr_en_hilo(self, lambda: AR.arreglar(accion), fin)


def abrir(app):
    actual = getattr(app, '_asistente_resolve', None)
    if actual is not None and ui.vivo(actual):
        actual.traer()
        return actual
    app._asistente_resolve = AsistenteResolve(app)
    app._asistente_resolve.show()
    return app._asistente_resolve
