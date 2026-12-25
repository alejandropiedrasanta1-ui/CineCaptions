# CineCaptions · By Cinema Productions
# 1_codigo/tiempos_onda_ui.py — v6.13 (plan C11): la ventana «Ajustar tiempos» del Editor Creativo: la onda de la voz con cada palabra encima; se arrastran
# sus bordes (o la palabra entera) y se oye el tramo. Los cálculos: tiempos_onda.py.
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

import qt_kit as ui
import registro
import tiempos_onda as TO
from i18n import tr
from qt_kit import Boton, Dialogo, Etiqueta, caja_h
import vestido
if vestido.AP is not None:              # v6.14: con una apariencia que viste, los colores de este módulo también pasan por el traductor de la casa
    QColor = ui.QColor

AGARRE = 8                              # a cuántos píxeles de un borde se agarra
BARRA = 3


class OndaPalabras(QWidget):
    """Las barras de la voz y, encima, las palabras del tramo. La elegida, en verde, es la que se arrastra; un clic en otra la elige."""

    def __init__(self, al_cambiar, al_elegir):
        super().__init__()
        self.setMinimumSize(420, 190)
        self.setMouseTracking(True)
        self._al_cambiar, self._al_elegir = al_cambiar, al_elegir
        self.palabras, self.i, self.t0, self.t1 = [], 0, 0.0, 1.0
        self._audio = self._picos = None
        self._agarre = None                 # ('ini' | 'fin' | 'todo', diferencia con el cursor)

    def poner(self, palabras, i, t0, t1):
        self.palabras, self.i, self.t0, self.t1 = palabras, i, t0, t1
        self._audio = self._picos = None
        self.update()

    def poner_audio(self, audio):
        self._audio, self._picos = audio, None
        self.update()

    def _x(self, t):
        return (t - self.t0) / max(1e-6, self.t1 - self.t0) * self.width()

    def _t(self, x):
        return self.t0 + x / max(1, self.width()) * (self.t1 - self.t0)

    def _caja(self, k):
        p = self.palabras[k]
        a, b = self._x(float(p['start'])), self._x(float(p['end']))
        return QRectF(a, 34, max(2.0, b - a), self.height() - 44)

    def _visibles(self):
        return [k for k, p in enumerate(self.palabras) if float(p['end']) > self.t0 and float(p['start']) < self.t1]

    def _que_hay(self, x):
        """(qué, palabra) bajo el cursor: los bordes de la elegida mandan; luego su cuerpo; luego otra palabra."""
        r = self._caja(self.i)
        for lado, borde in (('ini', r.left()), ('fin', r.right())):
            dentro = min(AGARRE, r.width() / 3)
            if (borde - AGARRE <= x <= borde + dentro) if lado == 'ini' else (borde - dentro <= x <= borde + AGARRE):
                return lado, self.i
        if r.left() <= x <= r.right():
            return 'todo', self.i
        return 'otra', next((k for k in self._visibles() if self._caja(k).left() <= x <= self._caja(k).right()), None)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#0A0F1E'))
        p.drawRoundedRect(QRectF(self.rect()), 12, 12)
        n = max(1, self.width() // (BARRA + 1))
        if self._audio is not None and (self._picos is None or len(self._picos) != n):
            self._picos = TO.picos(self._audio, n)
        elegida = self._caja(self.i) if self.palabras else QRectF()
        for k in self._visibles() if self.palabras else ():
            r = self._caja(k)
            mia = k == self.i
            p.setBrush(QColor(52, 211, 153, 46) if mia else QColor(120, 150, 200, 24))
            p.setPen(QPen(QColor('#34D399') if mia else QColor(120, 150, 200, 90), 1.6 if mia else 1.0))
            p.drawRoundedRect(r, 6, 6)
        p.setPen(Qt.PenStyle.NoPen)
        medio, alto = 34 + (self.height() - 44) / 2.0, (self.height() - 64) / 2.0
        for j, v in enumerate(self._picos if self._picos is not None else ()):
            x = j * (BARRA + 1)
            p.setBrush(QColor('#7EE0A8') if elegida.left() <= x <= elegida.right() else QColor('#5B6B8C'))
            h = max(1.0, float(v) * alto)
            p.drawRoundedRect(QRectF(x, medio - h, BARRA, 2 * h), 1.2, 1.2)
        fuente = ui.fuente(13, peso='medio')
        p.setFont(fuente)
        fm = QFontMetricsF(fuente)
        for k in self._visibles() if self.palabras else ():
            r = self._caja(k)
            p.setPen(QColor('#FFFFFF') if k == self.i else QColor('#8FA2C2'))
            texto = str(self.palabras[k].get('word') or '').strip()
            if k != self.i:
                texto = fm.elidedText(texto, Qt.TextElideMode.ElideRight, max(14.0, r.width()))
            ancho = fm.horizontalAdvance(texto) + 2
            p.drawText(QRectF(min(max(0.0, r.center().x() - ancho / 2), self.width() - ancho), 8, ancho, 22), Qt.AlignmentFlag.AlignCenter, texto)
        if self.palabras:                                       # las asas de la elegida
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#34D399'))
            for x in (elegida.left(), elegida.right()):
                p.drawRoundedRect(QRectF(x - 2.5, elegida.center().y() - 18, 5, 36), 2.5, 2.5)
        p.end()

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton or not self.palabras:
            return
        x = e.position().x()
        que, k = self._que_hay(x)
        if que == 'otra':
            if k is not None:
                self._al_elegir(k)
            return
        p = self.palabras[self.i]
        self._agarre = (que, float(p['end' if que == 'fin' else 'start']) - self._t(x))

    def mouseMoveEvent(self, e):
        x = e.position().x()
        if self._agarre is None:
            que = self._que_hay(x)[0] if self.palabras else 'otra'
            self.setCursor({'ini': Qt.CursorShape.SizeHorCursor, 'fin': Qt.CursorShape.SizeHorCursor, 'todo': Qt.CursorShape.OpenHandCursor}.get(que, Qt.CursorShape.ArrowCursor))
            return
        que, dif = self._agarre
        mover = {'ini': TO.mover_inicio, 'fin': TO.mover_fin, 'todo': TO.mover_palabra}[que]
        mover(self.palabras, self.i, min(max(self._t(x), self.t0), self.t1) + dif)
        self.update()
        self._al_cambiar()

    def mouseReleaseEvent(self, _e):
        self._agarre = None


class AjustarTiempos(Dialogo):
    """`al_guardar(palabras)` recibe la lista con los tiempos nuevos; la del editor no se toca hasta entonces."""

    def __init__(self, padre, palabras, idx, video, al_guardar):
        super().__init__(padre, tr('Ajustar tiempos'), 760, 380, minimo=(560, 340))
        self._palabras = [dict(p) for p in palabras]
        self._video, self._al_guardar = video, al_guardar
        self._i, self._pedido, self._audio, self._repro = idx, 0, None, None
        capa = QVBoxLayout(self)
        capa.setContentsMargins(24, 20, 24, 18)
        capa.setSpacing(12)
        capa.addWidget(Etiqueta(tr('Arrastra los bordes'), 14, color='#DCE6F5', envolver=True))
        self._onda = OndaPalabras(self._cambio, self._ir)
        capa.addWidget(self._onda, 1)
        self._tiempos = Etiqueta('', 13, color='#A9B4C8')
        capa.addWidget(self._tiempos)
        fila, cf = caja_h(espacio=10)
        self._ant = Boton(tr('Anterior'), lambda: self._ir(self._i - 1), tipo='neutro', alto=38, tam=13)
        self._sig = Boton(tr('Siguiente'), lambda: self._ir(self._i + 1), tipo='neutro', alto=38, tam=13)
        import opciones_ui
        self._oir_btn = opciones_ui.en_boton(Boton(tr('Escuchar'), self._oir, tipo='neutro', alto=38, tam=13), 'sonido', 22)
        for b in (self._ant, self._sig, self._oir_btn):
            cf.addWidget(b)
        cf.addStretch(1)
        cf.addWidget(Boton(tr('Cancelar'), self.cerrar, tipo='neutro', alto=38, ancho=104, tam=13))
        cf.addWidget(Boton(tr('Guardar'), self._guardar, tipo='primario', alto=38, ancho=110, tam=13))
        capa.addWidget(fila)
        self._ir(idx)

    def _ir(self, i):
        if not 0 <= i < len(self._palabras):
            return
        self._i = i
        t0, t1 = TO.tramo(self._palabras, i)
        self._onda.poner(self._palabras, i, t0, t1)
        self._ant.setEnabled(i > 0)
        self._sig.setEnabled(i + 1 < len(self._palabras))
        self._cambio()
        self._audio = None
        self._oir_btn.setEnabled(False)
        self._pedido += 1
        pedido, copia = self._pedido, [dict(p) for p in self._palabras[max(0, i - 40):i + 40]]

        def fin(audio, error):
            if not ui.vivo(self) or pedido != self._pedido:
                return
            if error is not None or audio is None:
                registro.aviso(tr('Ajustar tiempos: no pude leer el sonido del video ({e}).', e=error), 'creativo')
                self._tiempos.setText(tr('No pude leer el sonido del video: puedes ajustar los tiempos sin la onda.'))
                return
            self._audio = (audio, t0)
            self._onda.poner_audio(audio)
            self._oir_btn.setEnabled(True)
        ui.correr_en_hilo(self, lambda: TO.onda(self._video, copia, t0, t1), fin)

    def _cambio(self):
        p = self._palabras[self._i]
        self._tiempos.setText(tr('Empieza en {a} s · acaba en {b} s · dura {c} s', a=f"{float(p['start']):.2f}", b=f"{float(p['end']):.2f}",
                                 c=f"{float(p['end']) - float(p['start']):.2f}"))

    def _oir(self):
        if self._audio is None:
            return
        import sfx_audio
        audio, t0 = self._audio
        p = self._palabras[self._i]
        a, b = (int((float(p[k]) - t0) * sfx_audio.SAMPLE_RATE) for k in ('start', 'end'))
        if self._repro is None:
            self._repro = sfx_audio.Reproductor()
        try:
            self._repro.reproducir(audio[max(0, a):max(a + 1, b)])
        except Exception as e:
            registro.aviso(tr('No pude reproducir: {e}', e=e), 'creativo')

    def _guardar(self):
        self._al_guardar(self._palabras)
        self.cerrar()

    def closeEvent(self, e):
        self._pedido += 1
        if self._repro is not None:
            self._repro.detener()
        super().closeEvent(e)
