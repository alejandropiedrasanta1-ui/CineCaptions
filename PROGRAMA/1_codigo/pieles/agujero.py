# CineCaptions · By Cinema Productions
# 1_codigo/pieles/agujero.py — v6.14: la piel de «Agujero negro» (el material, en agujero_dibujo.py; lo que se mueve en grande, en agujero_momentos.py).
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen

from pieles.base import MARGEN, Piel, Tinta, color, mezcla, ruta
from pieles.agujero_dibujo import (CREMA, HONDO, HUMO, NEGRO, ORO, TINTA, _agujerito, _bloque, _creciente, _cuadra, _estela, _k, _pieza, _pon_objeto, _rebote,
                                   _tono, _u)
from pieles.agujero_momentos import Momentos


class PielAgujero(Momentos, Piel):
    PANEL, PANEL2, TEXTO, TEXTO2 = NEGRO, HUMO, CREMA, '#CBB391'
    RADIO, RADIO_BOTON = 20.0, 20.0
    TITULO_BAJA = 0.48
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.92, 0.62, 2.1

    # ---- superficies: negro que se traga la luz, con el disco asomando por el borde
    def tarjeta(self, p, r, e):
        n, f, v = min(self.RADIO, r.height() * .3), e.semilla % 2 * 2.3, e.elegido
        if e.nivel >= 2:                                   # dentro de otra: solo el anillo de fotones
            _pieza(p, r, min(14.0, n), mezcla(HUMO, '#5A3512', .30 * e.encima), .30 + .22 * round(e.encima), ancho=.8, op=1 - v, fase=f)
            _pieza(p, r, min(14.0, n), '#33200F', .95, ancho=2.4, op=v, fase=f)
            return Tinta(self.TEXTO)
        _pieza(p, r, n, NEGRO, .50, op=1 - v, fase=f)
        _pieza(p, r, n, '#1A110A', .86, ancho=4.4, op=e.encima * (1 - v), fase=f + .8)
        _pieza(p, r, n, '#2A1A0C', 1.25, ancho=6.0, op=v, fase=f)
        return Tinta(self.TEXTO)

    def dialogo(self, p, r, e):
        _pieza(p, r, 26, NEGRO, .95, ancho=5.0, fase=1.1)
        return Tinta(self.TEXTO)

    def recorte_video(self, r):
        return ruta(r, min(22.0, min(r.width(), r.height()) * .3))

    def marco_video(self, p, r, e):
        """El disco rodea la imagen; el anillo de fotones, justo en su canto."""
        r, v, R = _cuadra(p, r), e.elegido, min(22.0, min(r.width(), r.height()) * .3)
        p.save()
        q = QPainterPath()
        q.addRect(r.adjusted(-MARGEN, -MARGEN, MARGEN, MARGEN))
        q.addPath(ruta(r.adjusted(.4, .4, -.4, -.4), R))
        p.setClipPath(q, Qt.ClipOperation.IntersectClip)
        _pieza(p, r, R, HONDO, .62 + .3 * round(e.encima), op=1 - v, ancho=3.4 + round(e.encima))
        _pieza(p, r, R, HONDO, 1.35, op=v, ancho=7.0)
        p.restore()

    # ---- controles
    def _estilo(self, tipo):
        return {'primario': ('fuego', TINTA), 'peligro': ('sangre', '#FFFFFF'), 'exito': ('hielo', '#04122E')}.get(tipo, ('', self.TEXTO))

    def boton(self, p, r, e):
        mac, tinta = self._estilo(e.tipo)
        R, f, q, g = r.height() / 2, e.semilla % 2 * 1.9, e.pulsado, e.encima
        if e.foco > .01:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color('#9DDCFF', e.foco), 2))
            p.drawPath(ruta(r.adjusted(-5, -5, 5, 5), R + 5))
        if not e.activo:                                   # sin gas que lo alimente: brasa apagada
            c = {'primario': '#8A6F47', 'peligro': '#4A1A14', 'exito': '#33425E'}.get(e.tipo, '#17110D')
            p.setPen(QPen(color('#6E5A42', .8 if e.tipo == 'neutro' else .4), 1))
            p.setBrush(QColor(c) if e.tipo != 'fantasma' else color('#120C08', .86))
            p.drawPath(ruta(r.adjusted(.5, .5, -.5, -.5), R))
            return Tinta({'primario': '#14100A', 'peligro': '#D9A59B', 'exito': '#B9C8E2'}.get(e.tipo, '#A39380'))
        if e.tipo == 'fantasma':
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color(mezcla('#0B0807', '#4A2C10', .6 * g), .78))
            p.drawPath(ruta(r, R))
            p.setBrush(Qt.BrushStyle.NoBrush)
            z = QLinearGradient(r.topLeft(), r.topRight())
            z.setColorAt(0, _tono(.80, .55 + .45 * g))
            z.setColorAt(1, _tono(.25, .40 + .45 * g))
            p.setPen(QPen(z, 1.0 + .6 * g))
            p.drawPath(ruta(r.adjusted(.5, .5, -.5, -.5), R))
            return Tinta(self.TEXTO, 0.0, q)
        if not mac:
            _pieza(p, r, R, '#17100B', .60, fase=f)
            _pieza(p, r, R, '#2B1B0E', 1.05, ancho=5.0, op=g * (1 - q), fase=f + .7)
            _pieza(p, r, R, HONDO, .85, ancho=1.2, op=q, fase=f)
            return Tinta(tinta, 0.0, 1.5 * q)
        _pieza(p, r, R, ORO, .70 if e.tipo == 'primario' else .34, mac, 3.0, fase=f)
        _pieza(p, r.adjusted(-1, -1, 1, 1), R + 1, ORO, 1.25 if e.tipo == 'primario' else .8, mac, 6.0, op=g * (1 - q), fase=f + .7)
        if q > .01:                                        # se lo traga: oscurece desde el borde
            p.setPen(QPen(color(HONDO, .55 * q), 3))
            p.setBrush(color(HONDO, .16 * q))
            p.drawPath(ruta(r.adjusted(1.5, 1.5, -1.5, -1.5), R - 1.5))
        return Tinta(tinta, 0.0, 1.5 * q)

    def chip(self, p, r, e):
        R = r.height() / 2
        _pieza(p, r, R, '#17100B', .42, ancho=1.6)
        _pieza(p, r, R, '#2E1D0F', .85, ancho=3.0, op=e.encima)
        _pieza(p, r, R, ORO, .9, 'fuego', 3.4, op=e.elegido)
        return Tinta(TINTA if e.elegido > .5 else self.TEXTO)

    def interruptor(self, p, r, e):
        """Un planeta y su órbita: apagado, roca con un filo de luz; encendido, ha caído al otro lado y arde, con la estela del camino."""
        r, v, h = _cuadra(p, r), max(0.0, min(1.0, e.elegido)), r.height()
        _pieza(p, r, h / 2, '#0F0A07', .34 + .5 * round(v), ancho=1.0 + 2.2 * round(v))
        x, y = r.x() + h / 2 + (r.width() - h) * v, r.center().y() - math.sin(math.pi * v) * h * .10
        a, b = (r.width() - h) / 2 + 1, h * .14
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color('#8A6A44', .75), 1))
        p.drawEllipse(r.center(), a, b)                    # la órbita
        if v > .02:
            L = x - r.x() - h * .30
            for t, g in ((.24, .62), (.50, .40), (.86, .17)):
                s = QPainterPath(QPointF(x, y - h * g / 2))
                s.quadTo(QPointF(x - L * .5, r.center().y() - h * g * .44), QPointF(x - L, r.center().y()))
                s.quadTo(QPointF(x - L * .5, r.center().y() + h * g * .44), QPointF(x, y + h * g / 2))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(_tono(t, _u(0, .4, v)))
                p.drawPath(s)
        R = h / 2 - 4 + e.encima
        c = QPointF(x, y)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mezcla('#6A543E', _tono(.99), v))
        p.drawEllipse(c, R, R)
        s = QPainterPath()                                 # la noche del planeta: lo que no mira a la luz
        s.addEllipse(c, R, R)
        z = QPainterPath()
        z.addEllipse(c + QPointF(-R * (.42 + 1.2 * v), -R * .20), R * 1.02, R * 1.02)
        p.setBrush(color('#2A1F17', 1 - v))
        p.drawPath(s.subtracted(z))
        if v > .3:
            _creciente(p, c, R * 1.22, R * .30, _tono(.62, _u(.3, 1, v)))

    def deslizador(self, p, r, e, v):
        """El camino de luz se curva y cae en el agujero que lo mueve."""
        y, R = r.center().y(), 9.5 + 1.8 * e.encima - .8 * e.pulsado
        v = max(0.0, min(1.0, v))
        x, x0 = r.x() + 11 + (r.width() - 22) * v, r.x() + 1
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#4A3825'))
        p.drawPath(ruta(QRectF(r.x(), y - 2.5, r.width(), 5), 2.5))
        p.setBrush(QColor('#150E09'))
        p.drawPath(ruta(QRectF(r.x() + .8, y - 1.7, r.width() - 1.6, 3.4), 1.7))
        L = x - x0
        if L > R:
            for t, g, s in ((.30, 1.0, 1), (.62, .66, -1), (.95, .34, 1)):
                c = QPainterPath(QPointF(x0, y - 2.4 * g))
                c.cubicTo(QPointF(x - min(L, 46), y - 2.4 * g), QPointF(x - R * 1.6, y - 2.4 * g), QPointF(x, y - R * 1.35 * g))
                c.lineTo(x, y + R * 1.35 * g)
                c.cubicTo(QPointF(x - R * 1.6, y + 2.4 * g), QPointF(x - min(L, 46), y + 2.4 * g), QPointF(x0, y + 2.4 * g))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(_tono(t))
                p.drawPath(c)
        _agujerito(p, QPointF(x, y), R)

    def campo(self, p, r, e):
        R = min(13.0, r.height() * .34)
        _pieza(p, r, R, HONDO, .34 + .2 * round(e.encima), ancho=.9)
        _pieza(p, r, R, HONDO, 1.15, ancho=4.6, op=e.foco)
        return Tinta(self.TEXTO if e.activo else '#8E7F6C')

    def casilla(self, p, r, e):
        w, v, R = r.width(), e.elegido, r.width() * .30
        _pieza(p, r, R, HONDO, .62 + .4 * round(e.encima), ancho=1.0)
        if v > .02:
            k = _rebote(v)
            c, d = r.center(), w / 2 * k
            _pieza(p, QRectF(c.x() - d, c.y() - d, 2 * d, 2 * d), R * k, ORO, .8, 'fuego', 1.6)
            q = _u(.5, 1, v)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(TINTA), w * .13, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            s = QPainterPath(QPointF(r.x() + w * .28, r.y() + w * .52))
            s.lineTo(r.x() + w * .44, r.y() + w * .68)
            s.lineTo(r.x() + w * (.44 + .29 * q), r.y() + w * (.68 - .36 * q))
            p.drawPath(s)

    def redonda(self, p, r, e):
        """Una opción de varias: el agujero, apagado o con su disco."""
        w, v = r.width(), e.elegido
        _pieza(p, r.adjusted(1, 1, -1, -1), w / 2, HONDO, .55 + .3 * round(e.encima), ancho=.9)
        if v > .02:
            _agujerito(p, r.center(), w * .36 * _rebote(v))

    def barra(self, p, r, v):
        g, v = min(r.width(), r.height()), max(0.0, min(1.0, v))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#4A3825'))
        p.drawPath(ruta(r, g / 2))
        i = min(1.0, g * .14)
        p.setBrush(QColor('#120B07'))
        p.drawPath(ruta(r.adjusted(i, i, -i, -i), g / 2))
        if v <= 0:
            return
        acostada = r.width() >= r.height()
        L = max(g, (r.width() if acostada else r.height()) * v)
        q = QRectF(r.x(), r.y(), L, g) if acostada else QRectF(r.x(), r.y(), g, L)
        z = QLinearGradient(q.topLeft(), q.topRight() if acostada else q.bottomLeft())
        for a, t in ((0, .16), (.55, .44), (.88, .72), (1, .98)):      # de brasa a blanco: el frente es lo más caliente
            z.setColorAt(a, _tono(t))
        p.setBrush(z)
        p.drawPath(ruta(q.adjusted(i, i, -i, -i), g / 2))
        if acostada and g >= 6 and L > g * 3:              # una hebra más clara, por dentro
            p.setBrush(color(CREMA, .55))
            p.drawPath(ruta(QRectF(q.x() + g, q.y() + g * .28, L - g * 1.8, max(.8, g * .12)), 1))

    # ---- navegación
    def isla(self, p, r, e):
        _pieza(p, r, r.height() / 2, NEGRO, .80, ancho=4.2, fase=.6)
        return Tinta(self.TEXTO)

    def isla_activa(self, p, r, e):
        _pieza(p, r, r.height() / 2, ORO, .85, 'fuego', 2.6, op=e.elegido, fase=.4)
        return Tinta(TINTA)

    def riel(self, p, r, e):
        _pieza(p, r, r.height() / 2, HONDO, .36, ancho=.9)
        return Tinta(self.TEXTO2)

    def pestana_activa(self, p, r, e):
        """La pestaña cae en su órbita: una elipse de luz debajo, gorda por la izquierda."""
        v, c = e.elegido, r.center()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color(NEGRO, .82 * v))
        p.drawPath(ruta(r.adjusted(0, 0, 0, -1), 12))
        w, y = r.width() * .5 * v, r.bottom() - 3.0
        for t, g in ((.26, 5.0), (.55, 3.2), (.96, 1.4)):
            s = QPainterPath(QPointF(c.x() - w, y))
            s.cubicTo(QPointF(c.x() - w * .80, y - g * .9), QPointF(c.x() - w * .30, y - g * .5), QPointF(c.x() + w, y))
            s.cubicTo(QPointF(c.x() - w * .30, y + g * .6), QPointF(c.x() - w * .80, y + g * .9), QPointF(c.x() - w, y))
            p.setBrush(_tono(t, v))
            p.drawPath(s)
        return Tinta(self.TEXTO, 0.0, -1.5)

    # ---- el Escenario
    def pedestal(self, p, r, e):
        d, c = r.width() * 1.20, r.center()
        if not _pon_objeto(p, 'agujero_disco', c, d):
            _agujerito(p, c, r.width() * .42)
        for i in range(5):                                 # chispas en órbita, sobre el plano del disco: rápidas dentro, lentas fuera
            q = .40 + .036 * i
            a = e.t * (.55 - .07 * i) + i * 2.4
            _estela(p, c, r.width() * q, r.width() * q * .60, a, .55, 3.4 - .4 * i, _tono(.95 - .10 * i, .9), -11)

    def hueco_carta(self, r):
        m = max(5.0, min(8.0, r.width() * .05))
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(24.0, r.height() * .14))

    def carta(self, p, r, e):
        v, g = e.elegido, 2.0 * e.encima
        q, f = r.adjusted(-g, -g, g, g), e.semilla % 2 * 2.3
        _pieza(p, q, 20, NEGRO, .72, ancho=3.4, op=1 - max(v, .999 * (e.encima > .99)), fase=f)
        _pieza(p, q, 20, '#20140B', 1.15, ancho=5.6, op=e.encima * (1 - v), fase=f)
        _pieza(p, q, 20, ORO, 1.25, 'fuego', 6.0, op=v, fase=f)
        return Tinta(TINTA if v > .5 else self.TEXTO)

    def tecla(self, p, r, e):
        R, v, q = r.width() / 2, e.elegido, e.pulsado
        _pieza(p, r, R, '#17100B', .66, ancho=2.4, fase=e.semilla % 2 * 1.7)
        _pieza(p, r, R, '#38230F', 1.15, ancho=4.6, op=e.encima * (1 - q) * (1 - v))
        _pieza(p, r.adjusted(-1.5, -1.5, 1.5, 1.5), R + 1.5, ORO, 1.2, 'fuego', 5.4, op=v)
        _pieza(p, r, R, HONDO, 1.0, ancho=1.2, op=q * (1 - v))
        return Tinta(TINTA if v > .5 else self.TEXTO, 0.0, 1.5 * q)

    def muelle(self, p, r, e):
        _pieza(p, r, r.height() / 2, NEGRO, .95, ancho=5.0, fase=1.9)
        return Tinta(self.TEXTO)

    def cupula(self, p, r, e, lineas, fuente):
        """El GO en pequeño: el disco encendido y, en lo negro, su nombre en oro."""
        c, w = r.center(), r.width()
        z = 1 + .05 * e.encima - .05 * e.pulsado
        d = w * 1.42
        p.save()
        p.translate(c)
        p.scale(z, z)
        o = QPointF(0, 0)
        if not _pon_objeto(p, 'agujero_mini', o, d):
            _agujerito(p, o, w * .42)
        p.setPen(QPen(_tono(.86), 1.6))                    # el horizonte, liso: ahí va el texto
        p.setBrush(QColor('#040302'))
        p.drawEllipse(o, w * .325, w * .325)
        _creciente(p, o, w * .335, w * (.030 + .012 * max(e.encima, e.elegido)), _tono(.98))
        a = e.t * .9
        for i in range(3):
            _estela(p, o, w * (.43 + .05 * i), w * (.36 + .03 * i), a * (1 - .22 * i) + i * 2.1, .8, 3.2 - .6 * i, _tono(.96 - .1 * i), -10)
        f = QFont(fuente)
        ancho = max(QFontMetricsF(f).horizontalAdvance(x) for x in lineas)
        f.setPixelSize(max(9, round(min(fuente.pixelSize() * .96, fuente.pixelSize() * w * .53 / max(1.0, ancho)))))
        al = f.pixelSize() * 1.02
        g = QLinearGradient(0, -al, 0, al)
        g.setColorAt(.15, QColor('#FFFFFF'))
        g.setColorAt(.95, QColor(ORO))
        p.setFont(f)
        p.setPen(QPen(g, 1))
        for i, x in enumerate(lineas):
            p.drawText(QRectF(-w / 2, (i - len(lineas) / 2) * al - al + e.pulsado, w, al * 3), Qt.AlignmentFlag.AlignCenter, x)
        p.restore()

    @staticmethod
    @lru_cache(maxsize=12)
    def _letras(texto, alto, k, familia, peso, entera=False):
        """Letras como las del GO, de blanco a oro, sobre su propio horizonte negro y con el anillo de fotones alrededor (blanco a la izquierda, brasa a la derecha).
        En tres capas (anillo, negro y cara): así una letra no pisa a la de al lado."""
        f = QFont(familia)
        f.setPixelSize(max(4, round(alto * k)))
        f.setWeight(QFont.Weight(peso))
        fm, m, x, z = QFontMetricsF(f), round(alto * k * .24) + 3, 0, []
        junta = entera or any(0x590 <= ord(c) < 0x3000 for c in texto)       # (el árabe y el hindi van enlazados: de una pieza)
        for i, c in enumerate([texto] if junta else texto):
            s = QPainterPath()
            s.addText(QPointF(0, 0), f, c)
            s.setFillRule(Qt.FillRule.WindingFill)
            b = s.boundingRect()
            w = math.ceil(b.width()) + 2 * m
            z.append((s, b, x, x + w, (0.0 if junta else fm.horizontalAdvance(texto[:i]) + i * alto * k * .035) + b.x() - m))
            x += w
        y0, y1 = min(q[1].top() for q in z), max(q[1].bottom() for q in z)
        capas = [QImage(max(1, x), max(1, math.ceil(y1 - y0)) + 2 * m, QImage.Format.Format_ARGB32_Premultiplied) for _ in range(3)]
        aro, negro, cara = qs = [(im.fill(Qt.GlobalColor.transparent), QPainter(im))[1] for im in capas]
        for q in qs:
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
        x0, x1 = min(v[4] for v in z), max(v[4] + v[3] - v[2] for v in z)
        for s, b, a0, _, dx in z:
            s = s.translated(a0 + m - b.x(), m - y0)
            t = max(0.0, min(1.0, (dx - x0) / max(1.0, x1 - x0)))      # dónde cae en la palabra: el Doppler la recorre entera
            for g, c in ((.34, _tono(.30 - .12 * t, .45)), (.26, _tono(.92 - .52 * t))):       # (lo que asome por dentro lo tapa luego el bloque negro)
                if len(z) == 1:                            # la palabra entera: el Doppler, en un degradado
                    c = QLinearGradient(m, 0, x - m, 0)
                    for v, u in ((0, .95), (.45, .66), (1, .34)):
                        c.setColorAt(v, _tono(u if g < .3 else u * .34, 1.0 if g < .3 else .45))
                aro.strokePath(s, QPen(c, alto * k * g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            _bloque(negro, s, alto * k * .215, '#050302')
            g = QLinearGradient(0, m, 0, m + y1 - y0)
            for a, c in ((.10, '#FFFFFF'), (.50, '#FFE9BE'), (.95, '#FFB341')):
                g.setColorAt(a, QColor(c))
            cara.fillPath(s, g)
        for q in qs:
            q.end()
        if not entera:                                     # y una cuarta con las tres juntas, para cuando vuelan sueltas
            capas.append(QImage(capas[0]))
            q = QPainter(capas[3])
            q.drawImage(0, 0, capas[1])
            q.drawImage(0, 0, capas[2])
            q.end()
        return capas, [(v[2], v[3], v[4] - x0) for v in z], x1 - x0

    def titulo(self, p, r, texto, fuente, e):
        if not texto:
            return
        k = min(1.5, _k(p))
        capas, trozos, ancho = self._letras(texto, fuente.pixelSize(), k, fuente.family(), int(fuente.weight()), True)
        z = min(1.0, r.width() * 1.06 / (ancho / k)) / k
        H = capas[0].height()
        for im in capas:
            for a, b, x in trozos:
                p.drawImage(QRectF(r.center().x() + (x - ancho / 2) * z, r.center().y() - H * z / 2, (b - a) * z, H * z), im, QRectF(a, 0, b - a, H))

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        v = e.elegido
        _pieza(p, r, r.width() / 2, '#1E140C', .55 + .3 * round(e.encima), ancho=1.4, fase=e.semilla % 2 * 2.0)
        _pieza(p, r, r.width() / 2, ORO, .9, 'fuego', 2.6, op=v)
        return Tinta(TINTA if v > .5 else ORO)

    def separador(self, p, r):
        z = QLinearGradient(r.topLeft(), r.topRight())
        z.setColorAt(0, color('#FFD79A', .55))
        z.setColorAt(1, color('#8A3A12', .22))
        p.fillRect(QRectF(r.x(), r.y(), r.width(), max(1.0, r.height() * .5)), z)

    def adorno(self, p, r, e):
        """Tres chispas que dan la vuelta a la esquina de arriba, atrapadas por la pieza."""
        c = QPointF(r.right() - 34, r.y() + 30)
        for i in range(3):
            _estela(p, c, 17 + 4 * i, 13 + 3 * i, e.t * (.8 - .15 * i) + i * 2.2, 1.5, 2.4 - .4 * i, _tono(.95 - .22 * i), -14)
        p.setPen(QPen(_tono(.80), 1.1))
        p.setBrush(QColor(HONDO))
        p.drawEllipse(c, 6.5, 6.5)
