# CineCaptions · By Cinema Productions
# 1_codigo/pieles/helice.py — v6.14: la piel de «Hélice de cine»: todo es película de 35 mm con la lámpara del proyector detrás. Ver base.py.
"""
Una tarjeta es un fotograma encendido (crema, letra negra, como el disco del GO) dentro de su trozo de película; lo elegido es lo mismo con la lámpara a tope
(amarillo). El botón principal es una claqueta que se abre con el ratón y se cierra al pulsar; los demás, trozos de película, una entrada troquelada y cinta de cámara.
Idioma único: oscuro = película sin luz, crema = fotograma, amarillo = elegido, rojo encendido = peligro.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF, QRadialGradient

from pieles.base import MARGEN, Piel, Tinta, color, mezcla, placa, ruta
from pieles.helice_dibujo import (AMAR, BASE, BASE2, CREMA, FILO, LUZ, NADA, NARAN, REDONDO, TEJA, TINTA, VERDE, bocados, cinta, numero, perfos,
                                  pinta_hoja, pinta_isla, pinta_tarjeta, puntos)
from pieles.helice_escena import EscenaHelice
from pieles.helice_momentos import MomentosHelice
from pieles.trazos import marco, tramo


class PielHelice(EscenaHelice, MomentosHelice, Piel):
    PASTILLA = (2, 12, 2, 2)                               # (las perforaciones de arriba: la línea de Inicio se escribía encima)
    PANEL, PANEL2, TEXTO, TEXTO2 = CREMA, '#E7D09C', TINTA, '#614A2D'
    RADIO, RADIO_BOTON = 7.0, 5.0

    # ---- superficies
    def _capas(self, p, r, e, pinta, *datos):
        """La pieza en reposo y, encima, la iluminada con la fuerza que toque: dos imágenes por tamaño y nada que recalcular al pasar el ratón."""
        dpr = round(p.device().devicePixelRatioF(), 2)
        q = QPointF(round((r.x() - MARGEN) * dpr) / dpr, round((r.y() - MARGEN) * dpr) / dpr)
        o = p.opacity()
        for estado, k in ((0, 1.0), (1, e.encima * (1 - e.elegido)), (2, e.elegido)):
            if k > 0.01 and not (estado == 0 and e.elegido > 0.99):
                p.setOpacity(o * k)
                p.drawImage(q, placa(pinta, round(r.width()), round(r.height()), dpr, estado, *datos))
        p.setOpacity(o)

    def tarjeta(self, p, r, e):
        if e.nivel > 1:
            self._capas(p, r, e, pinta_hoja, e.semilla % 2)
        else:
            self._capas(p, r, e, pinta_tarjeta, 'm' if r.height() < 60 else 'h' if r.width() > r.height() * 0.8 else 'v', e.semilla % 5)
        return Tinta(self.texto)

    def dialogo(self, p, r, e):
        self._capas(p, r, e, pinta_tarjeta, 'v', e.semilla % 5)
        return Tinta(self.texto)

    def recorte_video(self, r):
        return ruta(r.adjusted(7, 3, -7, -3) if r.height() > r.width() else r.adjusted(3, 7, -3, -7), 7)

    def marco_video(self, p, r, e):
        """El vídeo es el fotograma; alrededor, su trozo de película."""
        alto, on = r.height() > r.width(), e.elegido
        f = r.adjusted(-7, -5, 7, 5) if alto else r.adjusted(-5, -7, 5, 7)
        v = self.recorte_video(r)
        s = ruta(f, 5)
        p.setPen(NADA)
        if on > 0.01:
            p.setBrush(color(AMAR, 0.20 * on))
            p.drawPath(marco(ruta(f.adjusted(-4, -4, 4, 4), 9), v))
        p.setBrush(QColor(BASE))
        p.drawPath(marco(s, v))
        p.setBrush(mezcla(mezcla('#A98C5C', LUZ, e.encima), AMAR, on))
        if alto:
            p.drawPath(perfos(r.x(), f.y(), f.height() - 44, True))
            p.drawPath(perfos(r.right(), f.y(), f.height(), True))
            numero(p, r.x(), r.bottom() - 32, '%d%s' % (12 + e.semilla % 24, 'A' if e.semilla % 2 else ''), 7.0, giro=90)
        else:
            p.drawPath(perfos(f.x(), r.y(), f.width(), False))
            p.drawPath(perfos(f.x() + 44, r.bottom(), f.width() - 44, False))
            numero(p, r.x() + 6, r.bottom(), '%d%s' % (12 + e.semilla % 24, 'A' if e.semilla % 2 else ''), 7.0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color(FILO, 0.62), 1.0))
        p.drawPath(ruta(f.adjusted(0.5, 0.5, -0.5, -0.5), 5))
        if on > 0.01:
            p.setPen(QPen(color(AMAR, on), 3.0))
            p.drawPath(v)

    # ---- controles
    def boton(self, p, r, e):
        t, on, hi, dn = e.tipo, e.activo, e.encima if e.activo else 0.0, e.pulsado if e.activo else 0.0
        off = lambda c: QColor(c) if on else mezcla('#4C3E2F', c, 0.14)
        p.setPen(NADA)
        if t == 'primario':
            return self._claqueta(p, r, hi, dn, on)
        if t == 'exito':                                               # una entrada verde botella
            q = bocados(r.width(), r.height(), max(2.4, min(4.2, r.height() * 0.095))).translated(r.x(), r.y() + dn)
            p.setBrush(off('#0E3A2F'))
            p.drawPath(q.translated(0, 2.2 * (1 - dn)))
            p.setBrush(off(mezcla(VERDE, '#26765F', hi)))
            p.drawPath(q)
            p.setBrush(color(LUZ, 0.34 if on else 0.14))
            for y in (r.y() + 3.5, r.bottom() - 4.7):
                p.drawRect(QRectF(r.x() + 9, y + dn, r.width() - 18, 1.2))
            return Tinta(LUZ if on else '#CFBE9B', 0, dn)
        if t == 'fantasma':                                            # sobre la página, solo letra; sobre una tarjeta, cinta de cámara
            if e.nivel < 1:
                p.setBrush(color(LUZ, 0.13 * hi + 0.08 * dn))
                p.drawPolygon(cinta(r))
                return Tinta(LUZ if on else '#A8977A', 0, dn)
            p.setBrush(mezcla('#EAD6A8', '#D9BE84', 0.55 * hi + 0.45 * dn) if on else QColor('#DCC99F'))
            p.drawPolygon(cinta(r.adjusted(0, 1, 0, -1)))
            return Tinta(TINTA if on else '#73603F', 0, dn)
        q = r.translated(0, 1.2 * dn)                                  # neutro y peligro: un trozo de película
        rojo = t == 'peligro'
        p.setBrush(color('#000000', 0.34 * (1 - dn)))
        p.drawPath(ruta(r.translated(0, 2.2), 5))
        p.setPen(QPen(color(FILO, (0.55 + 0.45 * hi) if on else 0.25), 1.0))
        p.setBrush(off(mezcla(BASE2, '#443120', hi * (1 - 0.6 * dn))))
        p.drawPath(ruta(q.adjusted(0.5, 0.5, -0.5, -0.5), 5))
        lado = 13.0 if r.width() > 76 else 0.0
        p.setPen(NADA)
        if rojo:                                                       # la luz roja del cuarto oscuro
            p.setBrush(off(mezcla('#C22A1B', '#CF2D1B', hi * (1 - dn))))
            p.drawPath(ruta(q.adjusted(lado or 3, 3, -(lado or 3), -3), 4))
        if lado:
            p.setBrush(mezcla('#FF8A6B' if rojo else '#C3A56E', AMAR if not rojo else LUZ, max(hi * 0.8, dn)) if on else QColor('#7A6A52'))
            n = QPainterPath(perfos(q.x() + 7.2, q.y(), q.height(), True, 10.5, 5.0, 5.6, 1.5))
            n.addPath(perfos(q.right() - 7.2, q.y(), q.height(), True, 10.5, 5.0, 5.6, 1.5))
            p.drawPath(n)
        return Tinta(LUZ if on else '#C6B490', 0, 1.2 * dn)

    def _claqueta(self, p, r, hi, dn, on):
        cuerpo = r.adjusted(0, 3, 0, 0)
        if on:
            p.setBrush(QColor('#9A6F0C'))
            p.drawPath(ruta(cuerpo.translated(0, 2.4), 4))
        c = mezcla(AMAR, '#FFE05A', hi * (1 - dn)) if on else QColor('#5C4D34')
        p.setBrush(c)
        p.drawPath(ruta(cuerpo.translated(0, 1.4 * dn), 4))
        p.save()                                                       # la tablilla: abierta un pelo; el ratón la levanta y al pulsar da el golpe
        ab = (1.6 + 6.4 * hi) * (1 - dn) if on else 0.0
        p.translate(r.x(), r.y() + 3.4 + 1.4 * dn)
        p.rotate(-math.degrees(math.atan2(ab, max(30.0, r.width()))))
        w, h, paso = r.width(), 8.0, 15.0
        p.setBrush(QColor(TINTA) if on else QColor('#3B3025'))
        p.drawRoundedRect(QRectF(0, -h, w, h), 1.6, 1.6)
        s = QPainterPath()
        x = 9.0
        while x < w - 2:
            a, b = min(w - 1.5, x + 7.5), min(w - 1.5, x + 7.5 + 5)
            s.addPolygon(QPolygonF([QPointF(x + 5 if x + 5 < w - 1.5 else w - 1.5, -h + 1.2), QPointF(b, -h + 1.2), QPointF(a, -1.2), QPointF(x, -1.2)]))
            s.closeSubpath()
            x += paso
        p.setBrush(QColor(LUZ) if on else QColor('#8C7C60'))
        p.drawPath(s)
        p.setBrush(QColor(FILO))
        p.drawEllipse(QPointF(4.6, -h / 2), 1.7, 1.7)
        p.restore()
        return Tinta(TINTA if on else '#D6C49C', 0, 1.6 + 1.4 * dn)

    def chip(self, p, r, e):
        """La punta de una tira: dos perforaciones y la palabra."""
        c = mezcla(mezcla(BASE2, '#4A3522', e.encima), AMAR, e.elegido)
        p.setPen(QPen(mezcla(color(FILO, 0.6 + 0.4 * e.encima), '#FFEFA8', e.elegido), 1.0))
        p.setBrush(c if e.activo else QColor('#4C3E2F'))
        p.drawPath(ruta(r.adjusted(0.5, 0.5, -0.5, -0.5), 5))
        perfora = r.width() > 48 and e.tipo != 'palabra'            # (delante de una palabra del Corrector parecían dos puntos)
        if perfora:
            p.setPen(NADA)
            p.setBrush(mezcla(mezcla('#C3A56E', LUZ, e.encima), '#6E5206', e.elegido))
            for y in (r.center().y() - 5.4, r.center().y() + 5.4):
                p.drawRoundedRect(QRectF(r.x() + 5, y - 2.6, 4.6, 5.2), 1.4, 1.4)
        return Tinta(TINTA if e.elegido > 0.5 else LUZ if e.activo else '#C6B490', 1.5 if perfora else 0)

    def interruptor(self, p, r, e):
        """El objetivo cruza y, al otro lado, enciende su haz sobre la pista."""
        k, h = max(0.0, min(1.0, e.elegido)), r.height()
        d = h - 6
        c = QPointF(r.x() + 3 + d / 2 + (r.width() - d - 6) * k, r.center().y())
        s = ruta(r, 6.5)
        p.setPen(NADA)
        p.setBrush(QColor('#3B2A1C') if e.activo else QColor('#7D6B50'))
        p.drawPath(s)
        if k > 0.01:
            a, b = d * 0.5 + 1.2, d * 0.5 + 1.2 + h * 0.2 * k        # el cono: se abre desde el objetivo y a tope llena la pista
            p.save()
            p.setClipPath(s, Qt.ClipOperation.IntersectClip)
            p.setBrush(mezcla('#8A6A1C', AMAR, k))
            p.drawPolygon(QPolygonF([QPointF(c.x(), c.y() - a), QPointF(r.x() - 1, c.y() - b), QPointF(r.x() - 1, c.y() + b), QPointF(c.x(), c.y() + a)]))
            p.restore()
        p.setBrush(QColor(BASE))
        p.drawEllipse(c, d / 2 + 1.2, d / 2 + 1.2)
        p.setBrush(mezcla('#CDB78C', LUZ, max(k, 0.6 * e.encima)))
        p.drawEllipse(c, d / 2 - 0.8, d / 2 - 0.8)
        p.setPen(QPen(color(TINTA, 0.55), 1.0))
        p.drawLine(QPointF(c.x(), c.y() - d / 2 + 2), QPointF(c.x(), c.y() + d / 2 - 2))
        p.drawLine(QPointF(c.x() - d / 2 + 2, c.y()), QPointF(c.x() + d / 2 - 2, c.y()))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, d * 0.27, d * 0.27)

    def _tira(self, p, r, v, corre, paso, perf):
        """Película pasando: lo ya proyectado son fotogramas encendidos; lo que falta, sin revelar. La tira avanza con el valor."""
        p.setPen(NADA)
        p.setBrush(QColor(BASE))
        p.drawPath(ruta(r, 3))
        h, x1 = r.height(), r.x() + r.width() * v
        m = 3.6 if perf else 1.6
        enc, apa = QPainterPath(), QPainterPath()
        x, fin = r.x() + 2 - paso + corre % paso, r.right() - 2
        while x < fin:
            a, b = max(r.x() + 2, x), min(fin, x + paso - 2)
            if b - a > 0.8:
                if a < x1:
                    enc.addRoundedRect(QRectF(a, r.y() + m, min(b, x1) - a, h - 2 * m), 1.3, 1.3)
                if b > x1:
                    apa.addRoundedRect(QRectF(max(a, x1), r.y() + m, b - max(a, x1), h - 2 * m), 1.3, 1.3)
            x += paso
        p.setBrush(QColor('#4A3826'))
        p.drawPath(apa)
        p.setBrush(QColor(AMAR))
        p.drawPath(enc)
        if perf:
            p.setBrush(QColor('#B89A62'))
            puntos(p, r.x() + 2, r.right() - 2, (r.y() + 1.9, r.bottom() - 1.9), 1.7, 2.3, 5.0, corre)

    def deslizador(self, p, r, e, v):
        y, x = r.center().y(), r.x() + r.width() * v
        self._tira(p, QRectF(r.x(), y - 7.5, r.width(), 15), v, r.width() * v, 15.0, True)
        a = 9.0 + 1.2 * e.encima                                       # la ventanilla del proyector, que es el tirador
        p.setBrush(QColor(BASE))
        p.drawPath(ruta(QRectF(x - a + 1, y - 12.4, 2 * a - 2, 24.8), 5))
        p.setBrush(mezcla(CREMA, '#FFFFFF', e.encima))
        p.drawPath(ruta(QRectF(x - a + 3, y - 10.4, 2 * a - 6, 20.8), 3.4))
        p.setBrush(QColor(TEJA))
        p.drawPath(ruta(QRectF(x - 1.1, y - 6.5, 2.2, 13), 1.1))

    def barra(self, p, r, v):
        v = max(0.0, min(1.0, v))
        if r.width() < r.height():                                     # de pie (desplazamiento)
            p.setPen(NADA)
            p.setBrush(QColor(BASE2))
            p.drawPath(ruta(r, 3))
            p.setBrush(QColor(AMAR))
            p.drawPath(ruta(QRectF(r.x() + 1.5, r.y() + 1.5, r.width() - 3, max(0.0, (r.height() - 3) * v)), 2))
            return
        self._tira(p, r, v, r.width() * v, max(9.0, r.height() * 1.25), r.height() >= 13)

    def campo(self, p, r, e):
        """Un hueco de la hoja de cámara; con el cursor dentro, las esquinas del visor lo encuadran."""
        p.setPen(QPen(mezcla('#9A7B4C', TINTA, e.foco), 1.2))
        p.setBrush(mezcla('#FFF7E3', '#FFFFFF', e.foco) if e.activo else QColor('#E2D0A6'))
        p.drawPath(ruta(r.adjusted(0.6, 0.6, -0.6, -0.6), 4))
        if e.foco > 0.01:
            d, n = 3.4 + 7 * (1 - e.foco), min(11.0, r.height() * 0.3)
            q = QPainterPath()
            for sx, x in ((1, r.x() - d), (-1, r.right() + d)):
                for sy, y in ((1, r.y() - d), (-1, r.bottom() + d)):
                    q.moveTo(x + sx * n, y)
                    q.lineTo(x, y)
                    q.lineTo(x, y + sy * n)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color(TEJA, e.foco), 2.6))
            p.drawPath(q)
        return Tinta(TINTA if e.activo else '#6B5836')

    def casilla(self, p, r, e):
        """El hueco y la cruz de lápiz graso con la que se marca la toma buena."""
        p.setPen(QPen(QColor('#3A2A1B'), 1.8))
        p.setBrush(mezcla('#FFF7E3', '#FFFFFF', e.encima))
        p.drawPath(ruta(r.adjusted(0.9, 0.9, -0.9, -0.9), 3.5))
        a, b = tramo(e.elegido, 0, 0.45), tramo(e.elegido, 0.4, 1)
        if a > 0:
            w, x, y = r.width(), r.x(), r.y()
            q = QPainterPath(QPointF(x + w * 0.22, y + w * 0.50))
            q.lineTo(x + w * (0.22 + 0.24 * a), y + w * (0.50 + 0.28 * a))
            if b > 0:
                q.quadTo(QPointF(x + w * (0.46 + 0.14 * b), y + w * (0.78 - 0.46 * b)), QPointF(x + w * (0.46 + 0.62 * b), y + w * (0.78 - 0.88 * b)))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor('#C4310F'), w * 0.17, Qt.PenStyle.SolidLine, REDONDO, Qt.PenJoinStyle.RoundJoin))
            p.drawPath(q)

    # ---- navegación
    def isla(self, p, r, e):
        """El menú es la tira entera; cada página, un fotograma."""
        self._capas(p, r, type(e)(), pinta_isla)
        return Tinta(LUZ)

    def isla_activa(self, p, r, e):
        p.setPen(NADA)
        for d, a in ((7, 0.06), (5, 0.08), (3.2, 0.13), (1.4, 0.30)):
            p.setBrush(color(NARAN, a))
            p.drawPath(ruta(r.adjusted(-d, -d, d, d), 5 + d))
        g = QRadialGradient(r.center(), r.width() * 0.6)
        g.setColorAt(0, QColor('#FFEB8C'))
        g.setColorAt(1, QColor(AMAR))
        p.setBrush(g)
        p.drawPath(ruta(r, 5))
        return Tinta(TINTA)

    def pestana_activa(self, p, r, e):
        k = e.elegido if e.elegido else 1.0
        f = r.adjusted(0, 0, 0, 0)
        p.setPen(NADA)
        p.setBrush(color(BASE, k))
        p.drawPath(ruta(f, 5))
        p.setBrush(color(AMAR, k))
        p.drawPath(ruta(f.adjusted(2, 2, -2, -9), 3.5))
        p.drawPath(perfos(f.x(), f.bottom() - 4.6, f.width(), False, 9.0, 4.4, 4.2, 1.2))
        return Tinta(TINTA, 0, -3.5)

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        """Un fotograma de color con su disco de luz, como los que dan vueltas en el GO."""
        c = AMAR if e.activo else '#8C7A52'                            # (uno solo: tres colores por página)
        w = r.width()
        p.setPen(NADA)
        p.setBrush(QColor(BASE))
        p.drawPath(ruta(r, 5))
        m = w * 0.155
        p.setBrush(mezcla(c, '#FFFFFF', 0.14 * e.encima))
        p.drawPath(ruta(r.adjusted(m, 2, -m, -2), 3.5))
        p.setBrush(QColor('#CDB078'))
        q = perfos(r.x() + m / 2, r.y(), r.height(), True, w * 0.2, w * 0.085, w * 0.085, 1.0)
        q.addPath(perfos(r.right() - m / 2, r.y(), r.height(), True, w * 0.2, w * 0.085, w * 0.085, 1.0))
        p.drawPath(q)
        p.setBrush(QColor(LUZ))
        p.drawEllipse(r.center(), w * 0.315, w * 0.315)
        return Tinta(TINTA)

    def separador(self, p, r):
        """El corte entre dos fotogramas: una línea de puntos troquelada."""
        h = max(1.6, min(2.6, r.height()))
        p.setPen(QPen(color('#8A6A3A', 0.5), h, Qt.PenStyle.CustomDashLine, REDONDO))
        q = p.pen()
        q.setDashPattern([2.0, 3.2])
        p.setPen(q)
        p.drawLine(QPointF(r.x() + 2, r.center().y()), QPointF(r.right() - 2, r.center().y()))

    def adorno(self, p, r, e):
        """El empalme: un trozo de cinta que sujeta la película por la esquina, con la marca del montador."""
        p.save()
        p.translate(r.right() - 9, r.y() + 2)
        p.rotate(38)
        p.setPen(NADA)
        p.setBrush(color(AMAR, 0.94))
        p.drawPolygon(cinta(QRectF(-17, -6, 30, 12)))
        p.setPen(QPen(QColor('#B4300F'), 2.0, Qt.PenStyle.SolidLine, REDONDO))
        for x in (-9, -3, 3):
            p.drawLine(QPointF(x - 1.6, 2.8), QPointF(x + 1.6, -2.8))
        p.restore()
