# CineCaptions · By Cinema Productions
# 1_codigo/arrastre_ui.py — al arrastrar un archivo sobre la ventana: el botón se abre, tira de él y, al soltarlo, la ficha entra volando.
"""
arrastre_ui.py  (v6.13)
-----------------------
Antes, arrastrar un video por encima de CineCaptions no enseñaba nada: había que soltarlo y confiar. Ahora la ventana se oscurece, el sitio donde
soltar (el botón de Inicio; en las demás páginas, el centro) se enciende con la ficha de lo que traes —video, audio, subtítulos o «esto no sirve»— y
una corriente de flechas va del ratón hacia él. Al soltarlo, la ficha vuela dentro y arranca lo de siempre.

    de(ventana)                       la capa de esa ventana (se crea la primera vez)
    .entrar(e) .mover(e) .salir()     lo que llega de dragEnter / dragMove / dragLeave
    .soltar(e, luego)                 anima y llama a `luego()` una vez (a los 0,34 s; al momento si no sirve, si algo falla o sin animaciones)

Solo mira la extensión del nombre: nunca toca el disco (el arrastre va en el hilo de la interfaz).
"""
import math
import os
import time

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QPainter, QPainterPath, QPen, QRegion
from PySide6.QtWidgets import QWidget

import motions_inicio as mi
import movimiento as mov
import qt_kit as ui
import vestido
from go_motions import _c, _pas

AUDIO = {'.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg', '.opus', '.wma'}
TEXTO = {'.srt', '.vtt'}
VUELO = 0.34
TRAGA = 0.95                                             # (s) v6.14: con una apariencia, su escena entera al soltar (pieles/vida.py: arrastre); lo de siempre arranca a mitad


def tipo_de(nombre, medios):
    ext = os.path.splitext(nombre)[1].lower()
    if ext in TEXTO:
        return 'texto', ext
    if ext in AUDIO:
        return 'audio', ext
    return ('video' if ext in medios else 'no'), ext


def de(ventana):
    capa = getattr(ventana, '_capa_arrastre', None)
    if capa is None or not ui.vivo(capa):
        capa = ventana._capa_arrastre = Arrastre(ventana)
    return capa


class Arrastre(QWidget):
    def __init__(self, ventana):
        super().__init__(ventana)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)      # el arrastre lo sigue recibiendo la ventana
        self.hide()
        self._k = self._cerca = 0.0
        self._meta = 0.0
        self._tipo, self._ext = 'video', ''
        self._pos = QPointF()
        self._t = 0.0
        self._ult = 0.0
        self._t_suelta = None
        self._region = None
        self._p0 = QPointF()
        self._reloj = QTimer(self)
        self._reloj.setInterval(16)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)

    # -- lo que manda la ventana
    def entrar(self, e):
        v = self.parentWidget()
        rutas = [u.fileName() for u in e.mimeData().urls()]
        medios = getattr(v, 'EXTENSIONES_MEDIO', ())
        tipos = [tipo_de(r, medios) for r in rutas] or [('no', '')]
        orden = ('video', 'audio', 'texto', 'no')
        self._tipo, self._ext = min(tipos, key=lambda x: orden.index(x[0]))
        self._pos = QPointF(e.position())
        self._t_suelta = None
        self._meta = 1.0
        self._invitacion(-60.0)                                     # la ficha de muestra se quita: ahora hay una de verdad
        self.setGeometry(v.rect())
        self.raise_()
        self.show()
        self._ult = time.perf_counter()
        if mov.quieto():
            self._k = 1.0
            self.update()
        else:
            self._reloj.start()

    def mover(self, e):
        self._pos = QPointF(e.position())
        if not self._reloj.isActive():
            self.update()

    def salir(self):
        self._meta = 0.0
        self._invitacion(-2.0)
        if not self._reloj.isActive():
            self._k = 0.0
            self.hide()

    def soltar(self, e, luego):
        vuela = False
        try:
            self._pos = QPointF(e.position())
            vuela = self.isVisible() and self._reloj.isActive() and self._tipo != 'no'
            if vuela:
                self._p0 = QPointF(self._pos)
                self._t_suelta = self._t
            else:
                self.salir()
                if self._tipo == 'no' and vestido.PIEL is not None:           # (no sirve: su miniescena lo cuenta)
                    import vida_ui
                    vida_ui.aviso(self.parentWidget(), 'no_valido')
        except Exception:
            pass
        QTimer.singleShot(int((VUELO if vestido.PIEL is None else TRAGA * 0.72) * 1000) if vuela else 0, luego)

    def _invitacion(self, t):
        try:
            escena = self.parentWidget().escena_go
            escena._t_reposo = escena._t - t
        except Exception:
            pass

    # -- el movimiento
    def _tic(self):
        ahora = time.perf_counter()
        dt = min(0.05, ahora - self._ult)
        self._ult = ahora
        self._t += dt
        if self._t_suelta is not None and self._t - self._t_suelta > (VUELO + 0.10 if vestido.PIEL is None else TRAGA):
            self._meta = 0.0
        self._k += (self._meta - self._k) * min(1.0, dt * (13.0 if self._meta else 16.0))
        c, r, boton = self._destino()
        d = math.hypot(self._pos.x() - c.x(), self._pos.y() - c.y())
        cerca = 1.0 if self._t_suelta is not None else mov.lim(1.0 - (d - r * 0.7) / (r * 1.1))
        self._cerca += (cerca - self._cerca) * min(1.0, dt * 12.0)
        if self._meta == 0.0 and self._k < 0.015:
            self._reloj.stop()
            self._k = 0.0
            self.hide()
            return
        if boton or vestido.PIEL is not None or self._t_suelta is not None or abs(self._meta - self._k) > 0.004:
            self._region = None
            self.update()
        else:                                                # en las demás páginas solo se repinta lo que se mueve (debajo hay una página entera)
            nueva = self._que_se_mueve(c, r)
            self.update(nueva if self._region is None else nueva.united(self._region))
            self._region = nueva

    def _que_se_mueve(self, c, r):
        lado = int(r * 1.32)
        region = QRegion(QRect(int(c.x()) - lado, int(c.y()) - lado, 2 * lado, 2 * lado))
        dx, dy = c.x() - self._pos.x(), c.y() - self._pos.y()
        n = max(1, int(math.hypot(dx, dy) / 30))
        for i in range(n):
            region = region.united(QRect(int(self._pos.x() + dx * i / n) - 26, int(self._pos.y() + dy * i / n) - 26, 52, 52))
        return region

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    def _destino(self):
        """(centro, radio, es_el_boton) de dónde se suelta: el botón GO si se ve; si no, el centro de la ventana."""
        v = self.parentWidget()
        try:
            z = v.go_panel.donde_go()
            if z is not v.go_panel.boton and v._pagina_actual == 'inicio' and z.isVisible():      # v6.14: el GO de una animación grande
                return QPointF(z.mapTo(v, z.rect().center())), max(120.0, min(z.width(), z.height()) * 0.42), True
            b = v.go_panel.boton
            if v._pagina_actual == 'inicio' and b.isVisible():
                return QPointF(b.mapTo(v, b.rect().center())), b.width() * 0.39, True
        except Exception:
            pass
        return QPointF(self.width() / 2.0, self.height() / 2.0), min(150.0, self.height() * 0.20), False

    def paintEvent(self, _e):
        k = self._k
        if k <= 0.004:
            return
        c, r, boton = self._destino()
        if vestido.PIEL is not None:                         # v6.14: la escena de cada apariencia
            p = QPainter(self)
            p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing)
            suelta = self._t_suelta is not None
            vestido.PIEL.arrastre(p, QRectF(self.rect()), c, min(r, self.height() * 0.21), min(1.0, k * 1.004), self._cerca, self._p0 if suelta else self._pos, self._t, self._tipo,
                                  self._ext if len(self._ext) <= 6 else '', min(1.0, (self._t - self._t_suelta) / TRAGA) if suelta else None)
            p.end()
            return
        color = mi.TONO['no'] if self._tipo == 'no' else mi.VERDE
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # la ventana se apaga y el sitio donde soltar queda encendido
        sombra = _c('#02060C', (0.62 if boton else 0.74) * k)
        p.setPen(Qt.PenStyle.NoPen)
        if boton:                                            # (rectángulos lisos y solo el cuadro del botón con su agujero: un tercio de lo que costaba)
            q = QRect(int(c.x() - r * 1.02) - 1, int(c.y() - r * 1.02) - 1, int(r * 2.04) + 3, int(r * 2.04) + 3)
            for trozo in QRegion(self.rect()).subtracted(QRegion(q)):
                p.fillRect(trozo, sombra)
            velo = QPainterPath()
            velo.setFillRule(Qt.FillRule.OddEvenFill)
            velo.addRect(QRectF(q))
            velo.addEllipse(c, r * 1.02, r * 1.02)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.fillPath(velo, sombra)
        else:
            p.fillRect(self.rect(), sombra)
        p.setBrush(_c('#04110F', 0.80 * k))
        hueco = r * (0.74 if boton else 1.16)
        p.drawEllipse(c, hueco, hueco)
        # el aro: gira despacio y se cierra cuando el archivo se acerca
        ra = r * (1.16 - 0.10 * self._cerca + 0.10 * (1 - mov.sale(k)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c(color, (0.10 + 0.14 * self._cerca) * k), 16))
        p.drawEllipse(c, ra, ra)
        trazo = QPen(_c(color, k), 3.0 + 2.0 * self._cerca, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(trazo)
        n = 24
        for i in range(n):
            a0 = (i / n * 360.0 + self._t * 34.0) % 360.0
            p.drawArc(QRectF(c.x() - ra, c.y() - ra, 2 * ra, 2 * ra), int(-a0 * 16), int(-360.0 / n * (0.50 + 0.34 * self._cerca) * 16))
        suelta = None if self._t_suelta is None else self._t - self._t_suelta
        # la corriente de flechas, del ratón al aro
        dx, dy = c.x() - self._pos.x(), c.y() - self._pos.y()
        d = math.hypot(dx, dy)
        if suelta is None and self._tipo != 'no' and d > ra + 40:
            largo = d - ra - 16
            ang = math.degrees(math.atan2(dy, dx))
            cuantas = max(2, min(9, int(largo / 46)))
            for i in range(cuantas):
                u = (i / cuantas + self._t * 0.75 * 46 * 4 / max(largo, 184)) % 1.0
                q = 34 + (largo - 34) * u
                p.save()
                p.translate(self._pos.x() + dx / d * q, self._pos.y() + dy / d * q)
                p.rotate(ang)
                p.setPen(QPen(_c(color, 0.95 * math.sin(math.pi * u) * k), 4.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.setBrush(Qt.BrushStyle.NoBrush)
                s = 6.0 + 4.0 * u
                p.drawPolyline([QPointF(-s * 0.6, -s), QPointF(s * 0.5, 0), QPointF(-s * 0.6, s)])
                p.restore()
        # la ficha de lo que traes: espera en el hueco; al soltarla, vuela dentro
        h = r * 0.62
        w = h * 1.62
        if suelta is None:
            esc = (0.90 + 0.12 * self._cerca + 0.025 * math.sin(self._t * 4.2)) * mov.bota(k * 1.15)
            sacude = 5.0 * math.sin(self._t * 26) * max(0.0, 1.0 - self._t % 1.6 / 0.4) if self._tipo == 'no' else 0.0
            self._ficha(p, c.x() + sacude, c.y(), w, h, esc, 0.0, k)
        else:
            u = mov.lim(suelta / VUELO)
            v = u * u * (2.6 * u - 1.6) if u < 1 else 1.0                       # coge impulso hacia atrás y se lanza
            x = self._p0.x() + (c.x() - self._p0.x()) * v
            y = self._p0.y() + (c.y() - self._p0.y()) * v - 46 * math.sin(math.pi * u)
            if u < 1:
                self._ficha(p, x, y, w, h, 1.0 - 0.30 * u, -10 * math.sin(math.pi * u), 1.0)
            else:
                e = mov.lim((suelta - VUELO) / 0.42)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(_c(mi.VERDE, 1 - e), 1 + 9 * (1 - e)))
                rr = ra * (0.8 + 0.7 * mov.sale(e))
                p.drawEllipse(c, rr, rr)
        p.end()

    def _ficha(self, p, x, y, w, h, esc, giro, a):
        p.save()
        p.translate(x, y)
        p.rotate(giro)
        p.scale(esc, esc)
        mi.ficha(p, w, h, self._tipo, a)
        if self._ext and len(self._ext) <= 6:                                     # el tipo de archivo: un dato, no una explicación
            f = ui.fuente(max(9, int(h * 0.15)), True)
            an = h * 0.17 * len(self._ext) * 0.62 + h * 0.16
            caja = QRectF(w / 2 - an * 0.72, -h / 2 - h * 0.13, an, h * 0.26)
            _pas(p, caja.x(), caja.y(), caja.width(), caja.height(), mi.TONO[self._tipo], a)
            p.setFont(f)
            p.setPen(_c('#04110F', a))
            p.drawText(caja, int(Qt.AlignmentFlag.AlignCenter), self._ext[1:].upper())
        p.restore()
