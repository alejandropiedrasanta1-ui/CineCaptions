# CineCaptions · By Cinema Productions
# 1_codigo/sfx_mis_reglas_ui.py — v6.13 (plan S9): «Mis palabras…» de la página Sonido: qué sonido suena con qué palabras (sfx_mis_reglas.py).
"""DialogoMisPalabras(padre, al_cambiar): la lista de reglas. DialogoMiRegla(padre, regla, idiomas, al_guardar, al_quitar): una (None = nueva)."""
from PySide6.QtWidgets import QVBoxLayout

import qt_kit as ui
import sfx_mis_reglas
from i18n import tr
from qt_kit import Boton, Combo, Dialogo, Etiqueta, StringVar, caja_h, caja_v

PRIORIDADES = (('alta', 'Siempre', 'fuerza_fuerte'), ('normal', 'Normal', 'fuerza_media'), ('baja', 'En huecos', 'fuerza_suave'))   # (baja: solo si ahí no suena nada)
_REP = {}


def _audio_de(sonido):
    """El primero de los archivos que GO usaría para ese sonido, a un volumen parejo y sin el silencio de delante (tarda: en un hilo)."""
    import numpy as np
    import sfx_audio
    import sonido_skill
    lib = sonido_skill.biblioteca()
    archivos = sonido_skill.pools_de(sonido_skill.catalogo(lib), lib).get(sonido) or []
    if not archivos:
        return None
    y, sr = sfx_audio.cargar(lib / archivos[0])
    pico = float(np.abs(y).max()) if len(y) else 0.0
    if pico <= 0.0:
        return None
    ini = max(0, int(np.argmax(np.abs(y) > pico * 0.05)) - int(0.02 * sr))
    y = y[ini:ini + int(2.2 * sr)] * (0.6 / pico)
    fin = min(len(y), int(0.15 * sr))
    y[len(y) - fin:] *= np.linspace(1.0, 0.0, fin)
    return y


class DialogoMiRegla(Dialogo):
    """v6.15: sin instrucciones. Cada palabra es una ficha, cada sonido un dibujo que se oye al tocarlo, y el cartel dice la última palabra puesta."""

    def __init__(self, padre, regla, idiomas, al_guardar, al_quitar=None):
        super().__init__(padre, tr('Mis palabras'), 700, 610, minimo=(600, 550))
        import fichas_ui
        import opciones_ui
        from PySide6.QtCore import Qt
        self._regla = dict(regla or {'id': sfx_mis_reglas.nueva_id(), 'prioridad': 'normal', 'sonido': 'pop'})
        self._listas = {k: list(v) for k, v in (self._regla.get('palabras') or {}).items()}
        self._al_guardar, self._al_quitar = al_guardar, al_quitar
        self._codigos = {tr('Todos los idiomas'): '', **{nombre: codigo for nombre, codigo in idiomas}}
        capa = QVBoxLayout(self)
        capa.setContentsMargins(24, 18, 24, 18)
        capa.setSpacing(12)
        self._idioma = next(iter(self._listas), '')
        inicial = next((n for n, c in self._codigos.items() if c == self._idioma), next(iter(self._codigos)))
        self._idioma = self._codigos[inicial]
        lista = self._listas.get(self._idioma) or []
        self._cartel = opciones_ui.Cartel('palabra_suena', 380, 150, viva=True, vacia=False, palabra=lista[0] if lista else '')
        capa.addWidget(self._cartel, 0, Qt.AlignmentFlag.AlignCenter)
        self._v_idioma = StringVar(inicial)
        self._fichas = fichas_ui.Fichas(lista, self._cambio, tr('Escribe una palabra'), sfx_mis_reglas.separar)
        self._fichas.al_escribir = self._cambio
        capa.addWidget(fichas_ui.con_marco(self._fichas, 92), 1)
        self._m_sonido = opciones_ui.Mosaico([(c, tr(n), 'snd_' + c) for c, n in sfx_mis_reglas.SONIDOS], self._regla.get('sonido', 'pop'), 36, 11, columnas=8, vivos=True)
        self._m_sonido.elegida.connect(self._oir)
        self._m_sonido.repetida.connect(self._oir)
        capa.addWidget(self._m_sonido)
        fila, cf = caja_h(espacio=16)
        cf.addWidget(Combo(list(self._codigos), self._v_idioma, self._cambiar_idioma, ancho=210, alto=38, tam=13), 0, Qt.AlignmentFlag.AlignVCenter)
        self._m_prioridad = opciones_ui.Mosaico([(c, tr(n), d) for c, n, d in PRIORIDADES], self._regla.get('prioridad', 'normal'), 28, 11, vivos=True)
        cf.addWidget(self._m_prioridad, 1)
        capa.addWidget(fila)
        self._aviso = Etiqueta('', 12, color='#E0A030', envolver=True)
        self._aviso.hide()
        capa.addWidget(self._aviso)
        botones, cb = caja_h(espacio=10)
        if al_quitar is not None:
            cb.addWidget(Boton(tr('Quitar'), self._quitar, tipo='peligro', alto=38, tam=13))
        cb.addStretch(1)
        cb.addWidget(Boton(tr('Cancelar'), self.cerrar, tipo='neutro', alto=38, ancho=110, tam=13))
        self._b_guardar = Boton(tr('Guardar'), self._guardar, tipo='primario', alto=38, ancho=120, tam=13)
        cb.addWidget(self._b_guardar)
        capa.addWidget(botones)
        self._cambio()
        self._fichas.setFocus()

    def _cambio(self):
        """Después de cada palabra: el cartel dice la última y «Guardar» se enciende en cuanto hay alguna."""
        lista = self._fichas.lista()
        self._cartel.poner(palabra=lista[-1] if lista else self._fichas.a_medias())
        self._decir('')
        self._b_guardar.setEnabled(bool(lista or self._fichas.a_medias() or any(v for k, v in self._listas.items() if k != self._idioma)))

    def _oir(self, sonido):
        import sfx_audio
        if 'r' not in _REP:
            _REP['r'] = sfx_audio.Reproductor()
        rep = _REP['r']

        def listo(y, error):
            if y is not None and not error and self._m_sonido.valor() == sonido:
                rep.reproducir(y)
        ui.correr_en_hilo(self, lambda: _audio_de(sonido), listo)

    def _recoger(self):
        self._fichas.confirmar()
        lista = self._fichas.lista()
        if lista:
            self._listas[self._idioma] = lista
        else:
            self._listas.pop(self._idioma, None)

    def _cambiar_idioma(self, nombre=None):
        self._recoger()
        self._idioma = self._codigos.get(nombre or self._v_idioma.get(), '')
        self._fichas.poner(self._listas.get(self._idioma) or [])
        self._cambio()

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
        regla = sfx_mis_reglas.normalizar({**self._regla, 'nombre': '', 'palabras': self._listas, 'prioridad': self._m_prioridad.valor() or 'normal',
                                          'sonido': self._m_sonido.valor() or 'pop'})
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
            import vida_ui
            vida_ui.aviso(self, 'guardado')

        def quitar(id_):
            sfx_mis_reglas.quitar(id_)
            self._pintar()
            self._al_cambiar()
        self._ventana = DialogoMiRegla(self, regla, [(n, c[:2]) for c, n in i18n.IDIOMAS_UI.items()], guardar, quitar if regla else None)
        self._ventana.show()
