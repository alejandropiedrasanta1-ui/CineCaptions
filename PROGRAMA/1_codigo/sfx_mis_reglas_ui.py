# CineCaptions · By Cinema Productions
# 1_codigo/sfx_mis_reglas_ui.py — v6.13 (plan S9): «Mis palabras…» de la página Sonido: qué sonido suena con qué palabras (sfx_mis_reglas.py).
"""DialogoMisPalabras(padre, al_cambiar): la lista de reglas. DialogoMiRegla(padre, regla, idiomas, al_guardar, al_quitar): una (None = nueva)."""
from PySide6.QtWidgets import QPlainTextEdit, QVBoxLayout

import qt_kit as ui
import sfx_mis_reglas
from i18n import tr
from qt_kit import Boton, Combo, Dialogo, Etiqueta, StringVar, caja_h, caja_v

NOMBRES_PRIORIDAD = (('alta', 'Siempre'), ('normal', 'Normal'), ('baja', 'Solo si ahí no suena nada'))


class DialogoMiRegla(Dialogo):
    def __init__(self, padre, regla, idiomas, al_guardar, al_quitar=None):
        super().__init__(padre, tr('Mis palabras'), 560, 470, minimo=(480, 420))
        self._regla = dict(regla or {'id': sfx_mis_reglas.nueva_id(), 'prioridad': 'normal', 'sonido': 'pop'})
        self._listas = {k: list(v) for k, v in (self._regla.get('palabras') or {}).items()}
        self._al_guardar, self._al_quitar = al_guardar, al_quitar
        self._codigos = {tr('Todos los idiomas'): '', **{nombre: codigo for nombre, codigo in idiomas}}
        capa = QVBoxLayout(self)
        capa.setContentsMargins(24, 20, 24, 20)
        capa.setSpacing(12)
        capa.addWidget(Etiqueta(tr('¿Con qué palabras suena?'), 17, peso='medio', color='#FFFFFF'))
        capa.addWidget(Etiqueta(tr('Separadas por comas · «vend*»: vender, vendedor…'), 13,
                                color='#A9B4C8', envolver=True))
        self._idioma = ''
        inicial = next((n for n, c in self._codigos.items() if c == next(iter(self._listas), '')), next(iter(self._codigos)))
        self._idioma = self._codigos[inicial]
        self._v_idioma = StringVar(inicial)
        fila, cf = caja_h(espacio=10)
        cf.addWidget(Etiqueta(tr('Al hablar en'), 13, color='#DCE6F5'))
        cf.addWidget(Combo(list(self._codigos), self._v_idioma, self._cambiar_idioma, ancho=220, alto=34, tam=13), 1)
        capa.addWidget(fila)
        self._caja = QPlainTextEdit()
        self._caja.setPlaceholderText(tr('oferta, descuento, gratis hoy, vend*'))
        self._caja.setPlainText(', '.join(self._listas.get(self._idioma) or []))
        capa.addWidget(self._caja, 1)
        self._sonidos = {tr(n): c for c, n in sfx_mis_reglas.SONIDOS}
        self._v_sonido = StringVar(next(n for n, c in self._sonidos.items() if c == self._regla.get('sonido', 'pop')))
        fila_s, cs = caja_h(espacio=10)
        cs.addWidget(Etiqueta(tr('Suena'), 13, color='#DCE6F5'))
        cs.addWidget(Combo(list(self._sonidos), self._v_sonido, None, ancho=220, alto=34, tam=13), 1)
        capa.addWidget(fila_s)
        nombres = {tr(t): c for c, t in NOMBRES_PRIORIDAD}
        self._prioridades = nombres
        self._v_prioridad = StringVar(next(n for n, c in nombres.items() if c == self._regla.get('prioridad', 'normal')))
        fila_p, cp = caja_h(espacio=10)
        cp.addWidget(Etiqueta(tr('Prioridad'), 13, color='#DCE6F5'))
        cp.addWidget(Combo(list(nombres), self._v_prioridad, None, ancho=220, alto=34, tam=13), 1)
        capa.addWidget(fila_p)
        self._aviso = Etiqueta('', 12, color='#E0A030', envolver=True)
        self._aviso.hide()
        capa.addWidget(self._aviso)
        botones, cb = caja_h(espacio=10)
        if al_quitar is not None:
            cb.addWidget(Boton(tr('Quitar la regla'), self._quitar, tipo='peligro', alto=36, tam=13))
        cb.addStretch(1)
        cb.addWidget(Boton(tr('Cancelar'), self.cerrar, tipo='neutro', alto=36, ancho=104, tam=13))
        cb.addWidget(Boton(tr('Guardar'), self._guardar, tipo='primario', alto=36, ancho=104, tam=13))
        capa.addWidget(botones)
        self._caja.setFocus()

    def _recoger(self):
        lista = sfx_mis_reglas.separar(self._caja.toPlainText())
        if lista:
            self._listas[self._idioma] = lista
        else:
            self._listas.pop(self._idioma, None)

    def _cambiar_idioma(self, nombre=None):
        self._recoger()
        self._idioma = self._codigos.get(nombre or self._v_idioma.get(), '')
        self._caja.setPlainText(', '.join(self._listas.get(self._idioma) or []))

    def _decir(self, texto):
        self._aviso.setText(texto)
        self._aviso.setVisible(bool(texto))

    def _guardar(self):
        self._recoger()
        for lista in self._listas.values():
            for p in lista:
                malo = sfx_mis_reglas.problema(p)
                if malo:
                    self._decir(malo)
                    return
        regla = sfx_mis_reglas.normalizar({**self._regla, 'nombre': '', 'palabras': self._listas, 'prioridad': self._prioridades.get(self._v_prioridad.get(), 'normal'),
                                          'sonido': self._sonidos.get(self._v_sonido.get(), 'pop')})
        if regla is None:
            self._decir(tr('Escribe al menos una palabra.'))
            return
        self._al_guardar(regla)
        self.cerrar()

    def _quitar(self):
        self._al_quitar(self._regla['id'])
        self.cerrar()


class DialogoMisPalabras(Dialogo):
    def __init__(self, padre, al_cambiar=None):
        super().__init__(padre, tr('Mis palabras'), 600, 460, minimo=(500, 360))
        self._al_cambiar = al_cambiar or (lambda: None)
        capa = QVBoxLayout(self)
        capa.setContentsMargins(24, 20, 24, 20)
        capa.setSpacing(12)
        import opciones_ui
        from PySide6.QtCore import Qt
        self._cartel = opciones_ui.Cartel('mis_palabras', 330, 190, viva=True)
        capa.addWidget(self._cartel, 0, Qt.AlignmentFlag.AlignCenter)      # v6.14: cada palabra, con su sonido
        self._lista = ui.Desplazable()
        capa.addWidget(self._lista, 1)
        fila, cf = caja_h(espacio=10)
        cf.addWidget(opciones_ui.en_boton(Boton(tr('Añadir palabras'), lambda: self._editar(None), tipo='primario', alto=38, tam=13), 'mis_palabras', 24))
        cf.addStretch(1)
        cf.addWidget(Boton(tr('Cerrar'), self.cerrar, tipo='neutro', alto=38, ancho=110, tam=13))
        capa.addWidget(fila)
        self._pintar()

    def _pintar(self):
        ui.limpiar_capa(self._lista.capa)
        reglas = sfx_mis_reglas.leer()
        self._lista.setVisible(bool(reglas))                                 # (v6.15: sin ninguna, el dibujo en medio y nada más)
        self.layout().setStretchFactor(self._cartel, 0 if reglas else 1)
        self._cartel.setFixedSize(*((330, 190) if reglas else (460, 300)))
        nombres = dict(sfx_mis_reglas.SONIDOS)
        for r in reglas:
            fila, cf = caja_h(espacio=12)
            textos, ct = caja_v(espacio=2)
            ct.addWidget(ui.Elidida(', '.join(p for v in r['palabras'].values() for p in v), 14, color='#FFFFFF'))
            ct.addWidget(Etiqueta(tr(nombres[r['sonido']]), 12, color='#8FA2C2'))
            cf.addWidget(textos, 1)
            cf.addWidget(Boton(tr('Cambiar'), lambda _=False, rr=r: self._editar(rr), tipo='neutro', alto=32, tam=12))
            self._lista.capa.addWidget(fila)
        self._lista.capa.addStretch(1)

    def _editar(self, regla):
        import i18n

        def guardar(nueva):
            sfx_mis_reglas.guardar(nueva)
            self._pintar()
            self._al_cambiar()

        def quitar(id_):
            sfx_mis_reglas.quitar(id_)
            self._pintar()
            self._al_cambiar()
        self._ventana = DialogoMiRegla(self, regla, [(n, c[:2]) for c, n in i18n.IDIOMAS_UI.items()], guardar, quitar if regla else None)
        self._ventana.show()
