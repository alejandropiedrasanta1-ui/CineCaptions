# CineCaptions · By Cinema Productions
# 1_codigo/tiempos_onda_ui.py — v6.13 (plan C11): la ventana «Ajustar tiempos» del Editor Creativo: la onda de la voz con cada palabra encima; se arrastran
# sus bordes (o la palabra entera) y se oye el tramo. Los cálculos: tiempos_onda.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

import motions_opciones as mo
import movimiento as mov
import qt_kit as ui
import registro
import tiempos_onda as TO
from i18n import tr
from qt_kit import Boton, Dialogo, caja_h
import vestido
if vestido.AP is not None:              # v6.14: con una apariencia que viste, los colores de este módulo también pasan por el traductor de la casa
    QColor = ui.QColor

AGARRE = 13                             # a cuántos píxeles de un borde se agarra
BARRA = 3
PIE = 30                                # el renglón de los segundos, debajo de las asas


class OndaPalabras(QWidget):
    """Las barras de la voz y, encima, las palabras del tramo. La elegida, en color, es la que se arrastra; un clic en otra la elige.
    v6.15: se explica sola: al llegar a una palabra sus dos asas se abren y se cierran con sus flechas; al escucharla, la aguja la recorre y las barras saltan."""

    def __init__(self, al_cambiar, al_elegir):
        super().__init__()
        self.setMinimumSize(420, 190)
        self.setMouseTracking(True)
        self._al_cambiar, self._al_elegir = al_cambiar, al_elegir
        self.palabras, self.i, self.t0, self.t1 = [], 0, 0.0, 1.0
        self._u, self._aguja, self._dura, self._buscando = 9.0, None, 0.0, False      # (el aviso de las asas; por dónde va lo que suena)
        self._sobre, self._asas = None, {'ini': ui.Resorte(0.0, 420.0, 22.0), 'fin': ui.Resorte(0.0, 420.0, 22.0)}
        self._audio = self._picos = None
        self._agarre = None                 # ('ini' | 'fin' | 'todo', diferencia con el cursor)

    def poner(self, palabras, i, t0, t1):
        self.palabras, self.i, self.t0, self.t1 = palabras, i, t0, t1
        self._audio = self._picos = self._aguja = None
        self._u, self._buscando = 0.0, True
        self._mover()

    def poner_audio(self, audio):
        """None = el video no tiene sonido que leer: se queda en puntos."""
        self._audio, self._picos, self._buscando = audio, None, False
        self.update()

    def suena(self, dura):
        self._aguja, self._dura = 0.0, max(0.05, dura)
        self._mover()

    def _mover(self):
        if mov.quieto():
            self._u, self._aguja = 9.0, None
        else:
            ui.motor_resortes.pedir(self)
        self.update()

    def paso_resorte(self, dt):
        self._u += dt
        if self._aguja is not None:
            self._aguja = self._aguja + dt if self._aguja + dt < self._dura + 0.12 else None
        vivas = [r.paso(dt) for r in self._asas.values()]
        self.update()
        return any(vivas) or self._u < 1.7 or self._aguja is not None or (self._buscando and self.isVisible())

    def _senala(self, que):
        que = que if que in self._asas else None
        if que != self._sobre:
            self._sobre = que
            for k, r in self._asas.items():
                r.objetivo = 1.0 if k == que else 0.0
            ui.motor_resortes.pedir(self)

    def leaveEvent(self, e):
        self._senala(None)
        super().leaveEvent(e)

    def _x(self, t):
        return (t - self.t0) / max(1e-6, self.t1 - self.t0) * self.width()

    def _t(self, x):
        return self.t0 + x / max(1, self.width()) * (self.t1 - self.t0)

    def _caja(self, k):
        p = self.palabras[k]
        a, b = self._x(float(p['start'])), self._x(float(p['end']))
        return QRectF(a, 34, max(2.0, b - a), self.height() - 34 - PIE)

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
        q, tenue = mo.paleta_cartel(False), QColor('#5B6B8C')
        n = max(1, self.width() // (BARRA + 1))
        if self._audio is not None and (self._picos is None or len(self._picos) != n):
            self._picos = TO.picos(self._audio, n)
        elegida = self._caja(self.i) if self.palabras else QRectF()
        for k in self._visibles() if self.palabras else ():
            r, mia = self._caja(k).adjusted(1, 1, -1, -1), k == self.i
            p.setBrush(mo._k(q.a, 0.26) if mia else QColor(120, 150, 200, 24))
            p.setPen(QPen(mo._k(q.a), 3.0) if mia else Qt.PenStyle.NoPen)
            p.drawRoundedRect(r, 12, 12)
        p.setPen(Qt.PenStyle.NoPen)
        medio, alto = elegida.center().y() if self.palabras else self.height() / 2.0, (self.height() - 54 - PIE) / 2.0
        aguja = None if self._aguja is None else elegida.left() + elegida.width() * min(1.0, self._aguja / self._dura)
        if self._picos is not None:
            for j, v in enumerate(self._picos):
                x = j * (BARRA + 1)
                dentro = elegida.left() <= x <= elegida.right()
                salta = 0.55 * math.exp(-((x - aguja) / 16.0) ** 2) if aguja is not None and dentro else 0.0
                p.setBrush(mo._k(q.c) if dentro else tenue)
                h = max(1.0, min(1.0, float(v) * (1 + salta)) * alto)
                p.drawRoundedRect(QRectF(x, medio - h, BARRA, 2 * h), 1.2, 1.2)
        else:                                                                 # sin onda todavía (una ola la busca) o el video no trae sonido (puntos)
            for j in range(0, self.width() // 12):
                h = 1.8 + (9.0 * max(0.0, math.sin(self._u * 5.0 - j * 0.32)) ** 3 if self._buscando and not mov.quieto() else 0.0)
                p.setBrush(tenue)
                p.drawRoundedRect(QRectF(4 + j * 12, medio - h, 3.6, 2 * h), 1.8, 1.8)
        fuente = ui.fuente(14, peso='medio')
        p.setFont(fuente)
        fm = QFontMetricsF(fuente)
        for k in self._visibles() if self.palabras else ():
            r = self._caja(k)
            p.setPen(QColor('#FFFFFF') if k == self.i else QColor('#8FA2C2'))
            texto = str(self.palabras[k].get('word') or '').strip()
            if k != self.i:
                texto = fm.elidedText(texto, Qt.TextElideMode.ElideRight, max(14.0, r.width()))
            ancho = fm.horizontalAdvance(texto) + 2
            p.drawText(QRectF(min(max(0.0, r.center().x() - ancho / 2), self.width() - ancho), 6, ancho, 22), Qt.AlignmentFlag.AlignCenter, texto)
        if self.palabras:
            self._pintar_asas(p, elegida, q, fuente, fm)
            if aguja is not None:
                p.setPen(QPen(mo._k(q.b), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(aguja, elegida.top() + 4), QPointF(aguja, elegida.bottom() - 4))
        p.end()

    def _pintar_asas(self, p, r, q, fuente, fm):
        """Las dos asas, con su flecha; y debajo de cada una, su segundo."""
        aviso = mo._pulso(self._u, 0.35, 0.80) + 0.6 * mo._pulso(self._u, 0.80, 1.20)       # (se abren solas al llegar: «esto se arrastra»)
        w = self.palabras[self.i]
        textos = [f"{float(w[k]):.2f}" for k in ('start', 'end')]
        anchos = [fm.horizontalAdvance(s) + 4 for s in textos]
        hueco = max(0.0, (anchos[0] + anchos[1]) / 2.0 + 8 - r.width()) / 2.0
        for que, x, s, texto, ancho in (('ini', r.left(), -1, textos[0], anchos[0]), ('fin', r.right(), 1, textos[1], anchos[1])):
            cogida = self._agarre is not None and self._agarre[0] in (que, 'todo')
            k = max(self._asas[que].x, 1.0 if cogida else 0.0)
            c, rad = QPointF(x + s * 7.0 * aviso, r.center().y()), 10.0 + 2.6 * k + 1.6 * aviso
            p.setPen(QPen(mo._k(q.p), 2.4))
            p.setBrush(mo._k(q.a))
            p.drawEllipse(c, rad, rad)
            p.setPen(QPen(mo._k(q.o), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            for m in (-1, 1):
                d = 2.2 + 1.2 * max(k, aviso)
                p.drawPolyline([QPointF(c.x() + m * d, c.y() - 3.4), QPointF(c.x() + m * (d + 3.2), c.y()), QPointF(c.x() + m * d, c.y() + 3.4)])
            p.setFont(fuente)
            p.setPen(QColor('#FFFFFF') if k > 0.4 else QColor('#8FA2C2'))
            xx = min(max(0.0, x + s * hueco - ancho / 2.0), self.width() - ancho)
            p.drawText(QRectF(xx, self.height() - PIE + 5, ancho, 22), Qt.AlignmentFlag.AlignCenter, texto)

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
            self._senala(que)
            self.setCursor({'ini': Qt.CursorShape.SizeHorCursor, 'fin': Qt.CursorShape.SizeHorCursor, 'todo': Qt.CursorShape.OpenHandCursor}.get(que, Qt.CursorShape.ArrowCursor))
            return
        que, dif = self._agarre
        mover = {'ini': TO.mover_inicio, 'fin': TO.mover_fin, 'todo': TO.mover_palabra}[que]
        mover(self.palabras, self.i, min(max(self._t(x), self.t0), self.t1) + dif)
        self.update()
        self._al_cambiar()

    def mouseReleaseEvent(self, _e):
        self._agarre = None
        self.update()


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
        self._onda = OndaPalabras(self._cambio, self._ir)
        capa.addWidget(self._onda, 1)
        fila, cf = caja_h(espacio=10)
        self._ant = Boton('‹', lambda: self._ir(self._i - 1), tipo='neutro', alto=38, ancho=46, tam=20)
        self._sig = Boton('›', lambda: self._ir(self._i + 1), tipo='neutro', alto=38, ancho=46, tam=20)
        self._ant.setAccessibleName(tr('Anterior'))
        self._sig.setAccessibleName(tr('Siguiente'))
        import opciones_ui
        self._oir_btn = opciones_ui.en_boton(Boton(tr('Escuchar'), self._oir, tipo='neutro', alto=38, tam=13), 'sonido', 22)
        for b in (self._ant, self._oir_btn, self._sig):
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
                self._onda.poner_audio(None)
                return
            self._audio = (audio, t0)
            self._onda.poner_audio(audio)
            self._oir_btn.setEnabled(True)
        ui.correr_en_hilo(self, lambda: TO.onda(self._video, copia, t0, t1), fin)

    def _cambio(self):
        p = self._palabras[self._i]
        self._onda.setAccessibleDescription(tr('Empieza en {a} s · acaba en {b} s · dura {c} s', a=f"{float(p['start']):.2f}", b=f"{float(p['end']):.2f}",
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
            self._onda.suena((b - a) / sfx_audio.SAMPLE_RATE)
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
