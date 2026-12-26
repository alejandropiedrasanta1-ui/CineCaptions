# CineCaptions · By Cinema Productions
# 1_codigo/pieles/metal.py — v6.14: la piel de «Metal líquido» (el material, en metal_dibujo.py; lo que se mueve en grande, en metal_momentos.py).
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen

from pieles.base import Piel, Tinta, color, mezcla, ruta
from pieles.metal_dibujo import FUNDIDO, LACA, PERLA, POZO, ROJO, _bola, _canal, _curva, _k, _lleno, _pieza, _pon_objeto, _rebote, _relieve
from pieles.metal_momentos import Momentos


class PielMetal(Momentos, Piel):
    PANEL, PANEL2, TEXTO, TEXTO2 = LACA, '#36191A', '#FFF3EC', '#D9B3A4'
    TINTA = '#2B0C06'                                      # la letra sobre perla o metal fundido
    RADIO, RADIO_BOTON = 24.0, 20.0
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.86, 0.60, 2.0

    # ---- superficies: laca oscura con el canto de metal líquido
    def tarjeta(self, p, r, e):
        n, dentro = e.semilla % 2 * 2.1, e.nivel >= 2
        R, b = (16, 6) if dentro else (self.RADIO, min(12.0, r.height() * .16))
        cu = self.PANEL2 if dentro else LACA
        _pieza(p, r, R, b, cu, fase=n, sombra=0.0 if dentro else 0.42, hundida=dentro)
        _pieza(p, r, R, b + 5, mezcla(cu, FUNDIDO, .10), op=e.encima * (1 - e.elegido), fase=n + .8, sombra=0.42)
        _pieza(p, r.adjusted(-2, -2, 2, 2), R + 2, b + 9, '#5E1E12', op=e.elegido, fase=n, sombra=0.5)
        return Tinta(self.TEXTO)

    def dialogo(self, p, r, e):
        _pieza(p, r, 30, 17, LACA, fase=1.3, sombra=0.5)
        return Tinta(self.TEXTO)

    def recorte_video(self, r):
        return ruta(r, 22)

    def marco_video(self, p, r, e):
        _pieza(p, r, 22, 14, LACA, op=1 - e.elegido, fase=e.semilla % 2 * 2.1, hueco=True, sombra=0.42, onda=.05)
        _pieza(p, r.adjusted(-6, -6, 6, 6), 28, 25, LACA, op=e.elegido, fase=.6, hueco=True, sombra=0.5, onda=.05)
        if .01 < e.encima and e.elegido < .99:
            _pieza(p, r.adjusted(-2, -2, 2, 2), 24, 20, LACA, op=e.encima * (1 - e.elegido), hueco=True, sombra=0.5, onda=.05)

    # ---- controles: gotas
    def _color_boton(self, tipo):
        return {'primario': (PERLA, self.TINTA), 'peligro': (ROJO, '#FFFFFF'), 'exito': (FUNDIDO, self.TINTA)}.get(tipo, (LACA, self.TEXTO))

    def boton(self, p, r, e):
        cu, tinta = self._color_boton(e.tipo)
        R, b, f = r.height() / 2, max(4.0, min(13.0, r.height() * .29)), e.semilla % 2 * 1.3
        if e.foco > .01:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color('#FFF3EC', e.foco), 2))
            p.drawPath(ruta(r.adjusted(-4, -4, 4, 4), R + 4))
        if e.tipo == 'fantasma':                           # una película de humo: se lee sobre la pared naranja y sobre la laca
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color('#2A1012', .66 if e.activo else .5))
            p.drawPath(ruta(r, R))
            _pieza(p, r, R, 7, LACA, op=(.35 + .65 * e.encima) if e.activo else .12, fase=f, hueco=True, sombra=0.0, hundida=e.pulsado > .5)
            return Tinta(self.TEXTO if e.activo else '#D8B9AE', 0.0, 1.5 * e.pulsado)
        if not e.activo:                                   # metal frío: sin luces
            cu = {'primario': '#C9A79A', 'exito': '#9C5F48', 'peligro': '#6E3230'}.get(e.tipo, '#3B2423')
            _pieza(p, r, R, b, cu, fase=f, sombra=0.0, mate=True, onda=.1)
            return Tinta('#4A2A22' if e.tipo == 'primario' else '#E8CFC4' if e.tipo in ('exito', 'peligro') else '#B8988E')
        _pieza(p, r, R, b, cu, fase=f)
        _pieza(p, r.adjusted(-1.5, -1.5, 1.5, 1.5), R + 1.5, b * 1.3, mezcla(cu, '#FFFFFF' if cu != LACA else FUNDIDO, .16 if cu != ROJO else .04), op=e.encima * (1 - e.pulsado), fase=f + .9, sombra=0.55)
        _pieza(p, r, R, b * .8, mezcla(cu, '#7A2410' if cu != LACA else '#000000', .16), op=e.pulsado, fase=f, sombra=0.0, hundida=True)
        return Tinta(tinta, 0.0, 1.5 * e.pulsado)

    def chip(self, p, r, e):
        R, b, f = r.height() / 2, r.height() * .22, e.semilla % 2 * 1.7
        _pieza(p, r, R, b, LACA, fase=f, sombra=0.3)
        _pieza(p, r, R, b * 1.4, '#4A1D16', op=e.encima, fase=f, sombra=0.4)
        _pieza(p, r, R, b * 1.2, FUNDIDO, op=e.elegido, fase=f, sombra=0.4)
        return Tinta(self.TINTA if e.elegido > .5 else self.TEXTO)

    def interruptor(self, p, r, e):
        """La gota cruza de un lado a otro del canal y deja detrás un hilo que se afina, se rompe y se recoge."""
        v, h = max(0.0, min(1.0, e.elegido)), r.height()
        _pieza(p, r, h / 2, 6, POZO, sombra=0.0, hundida=True, onda=0.0)
        _pieza(p, r, h / 2, 6, FUNDIDO, op=v, sombra=0.0, hundida=True, onda=0.0)
        d = h - 7 + 1.5 * e.encima
        x0, x1, y = r.x() + h / 2, r.right() - h / 2, r.center().y()
        x, corre = x0 + (x1 - x0) * v, math.sin(math.pi * v)
        if corre > .03:                                    # el hilo, desde donde estaba
            o, g = (x0, corre) if v < .5 else (x0 + (x1 - x0) * (v - .5) * 1.6, 1 - v)
            a, b = d * .30 * g + .4, d * .30
            s = QPainterPath(QPointF(o, y - a))
            s.cubicTo(QPointF((o + x) / 2, y - .7), QPointF((o + x) / 2, y - .7), QPointF(x, y - b))
            s.lineTo(x, y + b)
            s.cubicTo(QPointF((o + x) / 2, y + .7), QPointF((o + x) / 2, y + .7), QPointF(o, y + a))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PERLA))
            p.drawPath(s)
            _bola(p, QPointF(o, y), d * .62 * g, PERLA)
        _bola(p, QPointF(x, y), d, PERLA, 1 + .22 * corre)

    def deslizador(self, p, r, e, v):
        y, x = r.center().y(), r.x() + 9 + (r.width() - 18) * max(0.0, min(1.0, v))
        _canal(p, QRectF(r.x(), y - 4.5, r.width(), 9))
        s = _curva([(x + 2, y - 8), (x - 9, y - 6), (x - 20, y - 3.2), (max(r.x() + 5, x - 34), y - 3)] if x - r.x() > 40 else [(x + 2, y - 5), (r.x() + 5, y - 3)])
        s.lineTo(r.x() + 5, y - 3)                         # el metal fundido sube por la gota: menisco
        s.arcTo(QRectF(r.x() + 2, y - 3, 6, 6), 90, 180)
        s = _curva([(max(r.x() + 5, x - 34), y + 3), (x - 20, y + 3.2), (x - 9, y + 6), (x + 2, y + 8)] if x - r.x() > 40 else [(r.x() + 5, y + 3), (x + 2, y + 5)], s)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(FUNDIDO))
        p.drawPath(s)
        _bola(p, QPointF(x, y), 21 + 4 * e.encima - 2 * e.pulsado, PERLA, 1 + .12 * e.pulsado)

    def campo(self, p, r, e):
        R = min(14.0, r.height() / 2)
        if e.foco > .01:                                   # el metal se levanta alrededor de lo que se escribe
            _pieza(p, r.adjusted(-3, -3, 3, 3), R + 3, 9, FUNDIDO, op=e.foco, sombra=0.35, onda=.1)
        _pieza(p, r, R, 6, POZO, sombra=0.0, hundida=True, onda=.12)
        return Tinta(self.TEXTO if e.activo else '#A98A80')

    def casilla(self, p, r, e):
        _pieza(p, r, 7, 5, POZO, sombra=0.0, hundida=True, onda=0.0)
        if e.encima > .01:
            _pieza(p, r, 7, 6, '#4A1D16', op=e.encima, sombra=0.0, onda=0.0)
        if e.elegido > .02:
            k = _rebote(e.elegido)
            c, d = r.center(), r.width() / 2 * k
            _pieza(p, QRectF(c.x() - d, c.y() - d, 2 * d, 2 * d), 7 * k, 5, PERLA, sombra=0.0, onda=0.0)
            w = r.width()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(self.TINTA), w * .13, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            s = QPainterPath(QPointF(r.x() + w * .29, r.y() + w * .52))
            s.lineTo(r.x() + w * .44, r.y() + w * .67)
            if e.elegido > .5:
                q = min(1.0, (e.elegido - .5) * 2)
                s.lineTo(r.x() + w * (.44 + .28 * q), r.y() + w * (.67 - .32 * q))
            p.drawPath(s)

    def redonda(self, p, r, e):
        """Una opción de varias: un pocillo, y la gota de perla que cae dentro."""
        w, v = r.width(), e.elegido
        _pieza(p, r, w / 2, w * .22, mezcla(POZO, '#5A2018', e.encima), sombra=0.0, hundida=True, onda=0.0)
        if v > .02:
            _bola(p, r.center(), w * .72 * _rebote(v), PERLA)

    def riel(self, p, r, e):
        _pieza(p, r, r.height() / 2, 6, POZO, sombra=0.0, hundida=True, onda=.10)
        return Tinta(self.TEXTO2)

    def barra(self, p, r, v):
        _canal(p, r)
        if v > 0:
            g, v = min(r.width(), r.height()), min(1.0, v)
            i = min(1.6, g * .16)
            q = r.adjusted(i, i, -i, -i - .8)
            if r.width() >= r.height():
                q.setWidth(max(q.height(), q.width() * v))
            else:
                q.setHeight(max(q.width(), q.height() * v))
            _lleno(p, q)

    # ---- navegación
    def isla(self, p, r, e):
        _pieza(p, r, r.height() / 2, min(14.0, r.height() * .29), LACA, fase=.7, sombra=0.5, onda=.3)
        return Tinta(self.TEXTO)

    def isla_activa(self, p, r, e):
        """Una gota de perla que cuelga: su cuello la une al canto de abajo del menú."""
        _pieza(p, r, r.height() / 2, r.height() * .28, PERLA, op=e.elegido, tramo=4000, fase=.4, cuello=5.0, sombra=0.55)
        return Tinta(self.TINTA)

    def pestana_activa(self, p, r, e):
        _pieza(p, r.adjusted(0, 1, 0, -6), (r.height() - 7) / 2, (r.height() - 7) * .27, PERLA, op=e.elegido, tramo=4000, fase=1.1, cuello=6.0, sombra=0.35)
        return Tinta(self.TINTA if e.elegido > .5 else self.TEXTO, 0.0, -2.5)

    # ---- el Escenario: el aro de cromo y las gotas que lo rodean
    def pedestal(self, p, r, e):
        c = r.center()
        if not _pon_objeto(p, 'metal_aro', c, r.width() * 1.125):      # (en la imagen, el aro mide un 89 % del lado: el resto es su sombra y sus salpicaduras)
            _bola(p, c, r.width())
        for i, (a, l, g) in enumerate(((.55, .555, 30), (3.75, .560, 20), (4.05, .575, 11))):      # dos o tres gotas sueltas le dan la vuelta, muy despacio
            a += e.t * (.10 + .02 * i)
            _bola(p, QPointF(c.x() + math.cos(a) * r.width() * l, c.y() + math.sin(a) * r.width() * l), g + 1.5 * math.sin(e.t * 1.3 + i * 2), LACA, 1.10, math.degrees(a) + 90)

    AIRE_NOMBRE = (0, 5, 7)                                            # (el canto de metal, debajo)

    def hueco_carta(self, r):
        m = max(7.0, min(11.0, r.width() * .075))
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(24.0, r.height() * .14))

    def carta(self, p, r, e):
        q = r.adjusted(-2 * e.encima, -2 * e.encima, 2 * e.encima, 2 * e.encima)
        _pieza(p, q, 21, 10 + 4 * round(e.encima), LACA, op=1.0 if e.elegido < .99 else 0.0, sombra=0.5, fase=e.semilla % 2 * 2.1, onda=.10)
        _pieza(p, q, 21, 12, PERLA, op=e.elegido, sombra=0.55, onda=.10)
        return Tinta(self.TINTA if e.elegido > .5 else self.TEXTO)

    def tecla(self, p, r, e):
        R = r.width() / 2
        _pieza(p, r, R, R * .46, '#4A211E', fase=e.semilla % 2 * 2.0, sombra=0.4)
        _pieza(p, r.adjusted(-1.5, -1.5, 1.5, 1.5), R + 1.5, R * .56, '#7A2F20', op=e.encima * (1 - e.pulsado) * (1 - e.elegido), sombra=0.5)
        _pieza(p, r.adjusted(-1, -1, 1, 1), R + 1, R * .50, PERLA, op=e.elegido, fase=1.0, sombra=0.55)
        _pieza(p, r, R, R * .36, '#D9BDAF' if e.elegido > .5 else '#2C1211', op=e.pulsado, sombra=0.0, hundida=True)
        return Tinta(self.TINTA if e.elegido > .5 else PERLA, 0.0, 1.5 * e.pulsado)

    def muelle(self, p, r, e):
        _pieza(p, r, r.height() / 2, min(20.0, r.height() * .24), LACA, fase=2.4, sombra=0.55, onda=.26)
        return Tinta(self.TEXTO)

    def cupula(self, p, r, e, lineas, fuente):
        """La gota del GO, con sus letras de esmalte dentro."""
        c = r.center()
        d = r.width() * (1.06 + .05 * e.encima - .06 * e.pulsado)
        for i in range(5):                                 # su sombra en la pared
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color('#4A0E02', .10))
            p.drawEllipse(c + QPointF(0, d * .035), d * (.455 + .012 * i), d * (.455 + .012 * i))
        if not _pon_objeto(p, 'metal_gota', c, d):
            _bola(p, c, d)
        if e.elegido > .01:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color(PERLA, e.elegido), 3))
            p.drawEllipse(c, d * .5 + 3, d * .5 + 3)
        f = QFont(fuente)
        ancho = max(QFontMetricsF(f).horizontalAdvance(x) for x in lineas)
        f.setPixelSize(max(9, round(min(fuente.pixelSize() * 1.06, fuente.pixelSize() * r.width() * .60 / max(1.0, ancho)))))
        al, y = f.pixelSize() * 1.0, c.y() + 1.5 * e.pulsado
        p.setFont(f)
        p.setPen(QColor('#FFF3EC'))
        for i, x in enumerate(lineas):
            p.drawText(QRectF(r.x(), y + (i - len(lineas) / 2) * al - al, r.width(), al * 3), Qt.AlignmentFlag.AlignCenter, x)

    def titulo(self, p, r, texto, fuente, e):
        """La misma letra que la ola: cromo con su horizonte, sobre laca oscura y con cordón: lo primero que se lee, encima de lo que sea."""
        if not texto:
            return
        k = min(1.5, _k(p))
        im, trozos, ancho = _relieve(texto, fuente.pixelSize(), k, fuente.family(), int(fuente.weight()))
        z = min(1.0, r.width() * 1.06 / (ancho / k)) / k
        x0, y0, h = r.center().x() - ancho * z / 2, r.center().y() - im.height() * z / 2, im.height() * z
        for a, b, x in trozos:
            p.drawImage(QRectF(x0 + x * z, y0, (b - a) * z, h), im, QRectF(a, 0, b - a, im.height()))

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        _pieza(p, r, r.height() * .36, r.height() * .20, '#4A211E', fase=e.semilla % 2 * 1.6, sombra=0.0)
        _pieza(p, r, r.height() * .36, r.height() * .22, FUNDIDO, op=e.elegido, fase=e.semilla % 2 * 1.6, sombra=0.0)
        return Tinta(self.TINTA if e.elegido > .5 else '#FFC2A8')

    def separador(self, p, r):
        """Un hilo de metal: gordo en medio, se afina hasta nada en las puntas."""
        y, h = r.center().y(), max(1.0, r.height() * .55)
        s = QPainterPath(QPointF(r.x(), y))
        s.quadTo(QPointF(r.center().x(), y - h * 1.6), QPointF(r.right(), y))
        s.quadTo(QPointF(r.center().x(), y + h * .4), QPointF(r.x(), y))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color('#FFB496', .55))
        p.drawPath(s)

    def adorno(self, p, r, e):
        """Tres gotas que se escurren por el canto de abajo."""
        for x, y, d in ((-58, 1, 17), (-40, 4.5, 10), (-29, 6, 6)):
            _bola(p, QPointF(r.right() + x, r.bottom() + y), d)
