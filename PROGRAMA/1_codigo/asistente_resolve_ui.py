# CineCaptions · By Cinema Productions
# 1_codigo/asistente_resolve_ui.py — v6.13 (plan K6): la ventana «Conectar con DaVinci Resolve»: los pasos, con un punto verde en los que ya están y un botón en el que falta.
"""Mira sola cada 3 s mientras está abierta (en un hilo) y se para al cerrarla o con un arreglo en marcha. Se abre desde el panel rápido de Ajustes, donde
solo aparece si Resolve no está conectado."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QVBoxLayout

import asistente_resolve as AR
import qt_kit as ui
from i18n import tr
from qt_kit import Boton, Dialogo, Etiqueta, Punto, caja_h, caja_v

CADA_MS = 3000


class AsistenteResolve(Dialogo):
    def __init__(self, padre):
        super().__init__(padre, tr('Conectar con DaVinci Resolve'), 560, 470, minimo=(500, 420))
        self._mirando = self._arreglando = False
        self._firma = None
        capa = QVBoxLayout(self)
        capa.setContentsMargins(26, 22, 26, 20)
        capa.setSpacing(14)
        self._titulo = Etiqueta(tr('Mirando cómo está DaVinci Resolve…'), 18, peso='medio', color='#FFFFFF', envolver=True)
        capa.addWidget(self._titulo)
        from motion_ui import MotionVivo
        from PySide6.QtCore import Qt
        capa.addWidget(MotionVivo('resolve', activa=True), 0, Qt.AlignmentFlag.AlignHCenter)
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
        lista = AR.pasos(d)
        titulo = AR.resumen(d, lista)
        firma = (titulo, tuple(lista))
        if firma == self._firma:                               # (cada 3 s: si nada cambió, no se rehace)
            return
        self._firma = firma
        self._titulo.setText(titulo)
        ui.limpiar_capa(self._cl)
        for p in lista:
            fila, cf = caja_h(espacio=12)
            cf.addWidget(Punto({'bien': ui.VERDE, 'mal': ui.AMBAR}.get(p.estado, ui.TEXT_MUTED), 11))
            textos, ct = caja_v(espacio=3)
            ct.addWidget(Etiqueta(p.titulo, 14, peso='medio', color='#8FA2C2' if p.estado == 'espera' else '#FFFFFF'))
            if p.estado == 'mal' and p.ayuda:
                ct.addWidget(Etiqueta(p.ayuda, 13, color='#A9B4C8', envolver=True))
            cf.addWidget(textos, 1)
            if p.accion:
                b = Boton(p.boton, None, tipo='primario', alto=34, tam=13)
                b.poner_comando(lambda a=p.accion, bb=b: self._arreglar(a, bb))
                cf.addWidget(b)
            self._cl.addWidget(fila)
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
