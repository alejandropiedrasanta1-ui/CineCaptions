# CineCaptions · By Cinema Productions
# 1_codigo/sonido_caracter_ui.py — v6.14: el carácter del sonido (Suave · Normal · Cine): sus tres dibujos y el selector que lo guarda y lo deja oír.
"""
sonido_caracter_ui.py  (v6.14)
------------------------------
Vale para todo el vídeo, no para una sección: por eso está siempre a la vista en Efectos (una tecla del muelle; en las tres apariencias clásicas, al lado de la tira de tu vídeo).
Qué hace cada carácter lo decide sonido_frases (preferencia `sonido_caracter`; sin ella, 'normal').

    actual()                       'suave' | 'normal' | 'cine'
    DIBUJO[actual()]               su dibujo en motions_opciones: la misma onda con menos o más cuerpo; en Cine, un golpe grave que se expande
    SelectorCaracter(al_cambiar)   las tres opciones. Al elegir una, se guarda y suena su muestra; otro clic en ella la para (y otro más la repite)
"""
import math

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

import motions_opciones as mo
import opciones_ui
import qt_kit as ui
from i18n import tr

CARACTERES = (('suave', 'Suave'), ('normal', 'Normal'), ('cine', 'Cine'))
DIBUJO = {'suave': 'caracter_suave', 'normal': 'caracter_normal', 'cine': 'caracter_cine'}


def actual():
    import ajustes_ui
    v = str(ajustes_ui.leer_prefs().get('sonido_caracter') or '')
    return v if v in DIBUJO else 'normal'


# ======================================================================================================================== los dibujos
def _onda(p, u, q, cuerpo, grueso, empuje=0.0, a=1.0):
    """Nueve barras que respiran: `cuerpo` es lo altas que llegan; `empuje`, el golpe que las estira."""
    for j in range(-4, 5):
        forma = math.exp(-(j / 2.7) ** 2) * (0.72 + 0.28 * math.cos(j * 2.1))
        h = 3.0 + 34.0 * cuerpo * forma * (0.80 + 0.20 * math.sin(u * 2.0 * math.pi / 1.3 + j * 0.9)) * (1.0 + empuje)
        mo._bc(p, j * 5.2, 0, grueso, min(44.0, h), q.a, a * (0.62 + 0.38 * forma), grueso / 2.0)


@mo._m('caracter_suave', 2.6, 0.65)
def _suave(p, u, q):
    """Poca cosa y fina."""
    _onda(p, u, q, 0.26, 2.4, a=0.85)


@mo._m('caracter_normal', 2.6, 0.65)
def _normal(p, u, q):
    _onda(p, u, q, 0.68, 3.4)


@mo._m('caracter_cine', 2.6, 0.62)
def _cine(p, u, q):
    """Un golpe grave en el centro: la onda se estira y dos anillos se abren."""
    v = u - 0.30
    for espera, g in ((0.0, 5.0), (0.16, 3.0)):
        k = mo._t(v, espera, espera + 0.95)
        if 0.0 < k < 1.0:
            mo._aro(p, 0, 0, 5 + 18 * (1 - (1 - k) ** 3), q.b, 1 - k, g * (1 - k) + 0.6)
    golpe = math.exp(-3.4 * v) if v > 0 else 0.0
    _onda(p, u, q, 1.02, 4.2, 0.45 * golpe)


# ======================================================================================================================== el selector
class _Tres(opciones_ui.Mosaico):
    """El Mosaico de siempre, que además dice cuándo se vuelve a tocar la que ya está puesta."""
    otra_vez = Signal(str)
    suena = -1

    def _toma(self, i):
        if i == self._sel:
            self.otra_vez.emit(self._ops[i][0])
        else:
            super()._toma(i)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter) and self._sel >= 0:
            self._toma(self._sel)
        else:
            super().keyPressEvent(e)

    def _senala(self, i):
        super()._senala(i)
        self.sonar(self.suena)

    def sonar(self, i):
        """La que está sonando no deja de moverse."""
        antes, self.suena = self.suena, i
        if antes != i and antes >= 0 and antes != self._encima:
            self._latidos[antes].senalar(False)
        if i >= 0:
            self._latidos[i].senalar(True)


class SelectorCaracter(QWidget):
    def __init__(self, al_cambiar=None, padre=None, lado=46, tam=12):
        super().__init__(padre)
        self._al, self._turno, self._rep, self._hechas = al_cambiar, 0, None, {}
        c = QVBoxLayout(self)
        c.setContentsMargins(0, 0, 0, 0)
        self.tres = _Tres([(k, tr(n), DIBUJO[k]) for k, n in CARACTERES], actual(), lado=lado, tam=tam)
        self.tres.setAccessibleName(tr('Carácter del sonido'))
        self.tres.elegida.connect(self._elige)
        self.tres.otra_vez.connect(self._otra_vez)
        c.addWidget(self.tres)
        self._fin = QTimer(self)
        self._fin.setSingleShot(True)
        self._fin.timeout.connect(lambda: self.tres.sonar(-1))

    def refrescar(self):
        self.tres.poner(actual(), False)

    def _elige(self, k):
        import ajustes_ui
        ajustes_ui.guardar_prefs({'sonido_caracter': k})
        if self._al is not None:
            self._al(k)
        self.tocar(k)

    def _otra_vez(self, k):
        self.callar() if self.tres.suena >= 0 else self.tocar(k)

    def tocar(self, k):
        """La muestra de ese carácter en el estilo en uso: se prepara y empieza a sonar en un hilo."""
        self.callar()
        self._turno += 1
        turno = self._turno
        self.tres.sonar(next(i for i, (c, _n) in enumerate(CARACTERES) if c == k))
        if self._rep is None:
            import sfx_audio
            self._rep = sfx_audio.Reproductor()

        def trabajo():
            audio, hz = self._muestra(k)
            if audio is None or turno != self._turno:                       # (se paró, o se eligió otra, mientras se preparaba)
                return 0.0
            self._rep.reproducir(audio)
            if turno != self._turno:                       # (o justo ahora)
                self._rep.detener()
            return len(audio) / float(hz or 48000)

        def fin(segundos, error):
            if turno == self._turno:
                if error is not None or not segundos:
                    self.tres.sonar(-1)
                else:
                    self._fin.start(int(segundos * 1000))
        ui.correr_en_hilo(self, trabajo, fin)

    def _muestra(self, k):
        """(audio, frecuencia) de ese carácter con el estilo en uso; hecha una vez. En un hilo: la primera de la sesión lee la biblioteca de sonidos y tarda."""
        import edicion_pro
        import sfx_audio
        import sonido_frases
        clave = (k, edicion_pro._estilo_go(edicion_pro._prefs()) or 'Kinetic')
        if clave not in self._hechas:
            ruta = sonido_frases.muestra(*clave)
            if not ruta:
                return None, 0
            self._hechas[clave] = sfx_audio.cargar(ruta)
        return self._hechas[clave]

    def preparar(self):
        """Se acaba de abrir: la de ahora se va haciendo, y con ella la biblioteca queda leída para las otras dos."""
        ui.correr_en_hilo(self, lambda: self._muestra(actual()), lambda *_a: None)

    def callar(self):
        self._turno += 1
        self._fin.stop()
        self.tres.sonar(-1)
        if self._rep is not None:
            self._rep.detener()

    def hideEvent(self, e):
        if self.tres.suena >= 0:
            self.callar()
        super().hideEvent(e)
