# CineCaptions · By Cinema Productions
# 1_codigo/pieles/cristal.py — v6.14: la piel de «Cristal» (el material, en cristal_dibujo.py; lo que se mueve en grande, en cristal_momentos.py).
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen

from pieles.base import Piel, Tinta, color, mezcla
from pieles.cristal_dibujo import (AGUA, ESP, GRAFITO, HAZ, HIELO, HONDO, HUMO, RUBI, TINTA, _arcoiris, _brillante, _chaflan, _cuadra, _destello, _estrella,
                                   _facetas, _k, _pol, _pon_objeto, _rebote, _talla, _u)
from pieles.cristal_momentos import Momentos


class PielCristal(Momentos, Piel):
    PANEL, PANEL2, TEXTO, TEXTO2 = GRAFITO, '#312D2A', HIELO, '#B9B2AA'
    RADIO, RADIO_BOTON = 14.0, 9.0
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.90, 0.60, 2.0

    # ---- superficies: cristal ahumado, liso, con el canto tallado
    def tarjeta(self, p, r, e):
        s, n = min(r.width(), r.height()), e.semilla % 2 * 3
        if e.nivel >= 2:                                   # dentro de otra: tallada hacia adentro, casi sin canto
            c, b, m = min(10.0, s * .22), 2.5, self.PANEL2
        else:
            c, b, m = min(16.0, s * .22), min(5.0, s * .07), GRAFITO
        v = e.elegido
        m = mezcla(mezcla(m, '#4A443F', .30 * e.encima), '#3D3733', v)
        _talla(p, r, c, b + (1.5 if v > .5 else 0), m, mezcla(m, '#FFFFFF', .035), HUMO, n, max(e.encima, v), vivo=v, hundida=e.nivel >= 2)
        if v > .01:                                        # encendida: la luz entra por arriba a la izquierda y sale partida por abajo
            w = min(r.width() * .52, 230.0) * v
            _destello(p, r.right() - c - 6 - w, r.bottom() - b - 1.5, w, b + 1.5)
            _estrella(p, QPointF(r.x() + c * .5, r.y() + c * .5), 15 * _rebote(v), v)
        return Tinta(self.TEXTO)

    def dialogo(self, p, r, e):
        _talla(p, r, min(26.0, r.height() * .16), 9, GRAFITO, HAZ, HUMO, 4, .35, vivo=1.0)
        _estrella(p, QPointF(r.x() + 13, r.y() + 13), 13)
        return Tinta(self.TEXTO)

    def recorte_video(self, r):
        return _chaflan(r, min(18.0, min(r.width(), r.height()) * .22))

    def marco_video(self, p, r, e):
        v, r = e.elegido, _cuadra(p, r)
        c, b, f = min(18.0, min(r.width(), r.height()) * .22), 4.0 + 1.5 * e.encima + 4.0 * v, 3.5 * v
        q = r.adjusted(-f, -f, f, f)
        _talla(p, q, c + f * .586, b, '', '', HUMO, e.semilla % 2 * 3, max(v, e.encima), vivo=v)
        if v > .01:
            w = q.width() * .56 * v
            _destello(p, q.right() - c - 4 - w, q.bottom() - b, w, b)
            _estrella(p, QPointF(q.x() + c * .5, q.y() + c * .5), 17 * _rebote(v), v)

    # ---- controles: cada botón, una gema de talla esmeralda
    def boton(self, p, r, e):
        h, n = r.height(), e.semilla % 2
        c, b = min(12.0, h * .28), max(3.0, min(7.5, h * .17))
        if e.foco > .01:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color(ESP[4], e.foco), 2))
            p.drawPath(_chaflan(r.adjusted(-4, -4, 4, 4), c + 2.4))
        cu, tinta = {'primario': (HIELO, TINTA), 'peligro': (RUBI, '#FFFFFF'), 'exito': (AGUA, '#0C2A20')}.get(e.tipo, ('#3E3935', HIELO))
        clara, g, q = e.tipo in ('primario', 'peligro', 'exito'), e.encima, e.pulsado
        if e.tipo == 'fantasma':                           # solo la arista: cristal finísimo sobre lo que haya
            cu = '#191716' if e.activo else '#1E1C1B'
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color(mezcla(cu, '#4A443F', .5 * g), .80))
            r = _cuadra(p, r)
            p.drawPath(_chaflan(r, c))
            if e.activo:
                _facetas(p, r, c, 1.6 + 1.2 * g, HUMO, n, g, hundida=q > .5)
            return Tinta(HIELO if e.activo else '#8C857E', 0.0, q)
        if not e.activo:                                   # sin luz dentro: vidrio mate
            cu = {'primario': '#7B756E', 'peligro': '#5A2A32', 'exito': '#4C6A5F'}.get(e.tipo, '#2B2826')
            _talla(p, r, c, b, cu, '', cu, n, mate=.72)
            return Tinta({'primario': '#151312', 'peligro': '#D3A9AF', 'exito': '#C4DBD2'}.get(e.tipo, '#918A82'))
        m = mezcla(mezcla(cu, '#FFFFFF', .16 * g * (0 if e.tipo == 'peligro' else 1)), '#1B1512', .20 * q)
        _talla(p, r, c, b, m, mezcla(m, '#1B1512' if clara and e.tipo != 'peligro' else '#FFFFFF', .05), cu, n, g * (1 - q), clara, g, q > .5)
        if g > .02 and q < .5:
            _estrella(p, QPointF(r.x() + c * .6, r.y() + c * .5), h * .30 * g, g)
            _destello(p, r.right() - c - r.width() * .34 * g, r.bottom() - b + .5, r.width() * .34 * g, b - .5, g)
        return Tinta(tinta, 0.0, 1.0 * q)

    def chip(self, p, r, e):
        c, b, v = min(9.0, r.height() * .30), 3.0, e.elegido
        m = mezcla('#312D2A', '#4C4641', e.encima)
        _talla(p, r, c, b, m, '', HUMO, e.semilla % 2, e.encima)
        if v > .01:
            _talla(p, r, c, b, HIELO, '', HIELO, e.semilla % 2, 0.0, True, op=v)
            _destello(p, r.right() - c - r.width() * .5 * v, r.bottom() - b, r.width() * .5 * v, b, v)
        return Tinta(TINTA if v > .5 else HIELO)

    def _ranura(self, p, r, c):
        """Un corte en el cristal: hondo, con luz solo en la arista de abajo."""
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#8B847C'))
        p.drawPath(_chaflan(r, c))
        p.setBrush(QColor(HONDO))
        p.drawPath(_chaflan(r.adjusted(.8, .6, -.8, -1.3), max(.5, c - .5)))

    def interruptor(self, p, r, e):
        """La gema rueda al otro lado y, encendida, parte la luz: deja detrás el abanico de colores."""
        r, v, h = _cuadra(p, r), max(0.0, min(1.0, e.elegido)), r.height()
        c = h * .30
        self._ranura(p, r, c)
        R = h / 2 - 1.5 + .8 * e.encima
        x, y = r.x() + h / 2 + (r.width() - h) * v, r.center().y()
        if v > .02:
            q = r.adjusted(2, 2, -2, -2.4)
            p.setPen(Qt.PenStyle.NoPen)
            p.save()
            p.setClipPath(_chaflan(q, c - 1.6))            # el rayo nace en la gema y se abre hacia la izquierda: blanco, con los cantos partidos en color
            a, H = q.top(), q.height()
            for co, g in (('#FF5A4E', 9), ('#FFC04A', 10), (HIELO, 62), ('#58C8E8', 10), ('#7A55EE', 9)):
                p.setBrush(color(co, _u(0, .5, v)))
                p.drawPolygon(_pol((x, y), (q.x() - 1, a), (q.x() - 1, a + H * g / 100 + .3)))
                a += H * g / 100
            p.restore()
        _brillante(p, QPointF(x, y), R, v * math.pi + .39, v)

    def deslizador(self, p, r, e, v):
        """Un rayo blanco entra en la gema: hasta ella, luz; en el último tramo, ya partida."""
        y, R = r.center().y(), 10 + 1.8 * e.encima - e.pulsado
        v = max(0.0, min(1.0, v))
        x = r.x() + 10 + (r.width() - 20) * v
        q = _cuadra(p, QRectF(r.x(), y - 3.5, r.width(), 7))
        self._ranura(p, q, 2.4)
        self._rayo(p, QRectF(q.x() + 1.4, q.y() + 1.4, x - q.x() - 1.4, q.height() - 3), R)
        _brillante(p, QPointF(x, y), R, v * 9.4 + .39, 1.0)

    def _rayo(self, p, r, resto=0.0):
        """La luz de las barras: blanca y, al final, el espectro."""
        w = min(26.0, (r.width() - resto) * .5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(HIELO))
        p.drawRect(QRectF(r.x(), r.y(), max(0.0, r.width() - (resto + w if w > 5 else 0)), r.height()))
        if w > 5:
            _arcoiris(p, r.right() - resto - w, r.y(), w + (resto if resto else 0), r.height(), sesgo=0 if r.height() < 3 else .5)

    def campo(self, p, r, e):
        r, c = _cuadra(p, r), min(9.0, r.height() * .24)
        if e.foco > .01:                                   # la arista se enciende y la luz se parte por abajo
            _talla(p, r.adjusted(-2, -2, 2, 2), c + 1.2, 4, HONDO, '', HIELO, 2, 0.0, True, op=e.foco)
            _destello(p, r.right() - c - r.width() * .5 * e.foco, r.bottom() - 2, r.width() * .5 * e.foco, 4, e.foco)
        else:
            _talla(p, r, c, 2, HONDO, '', HUMO, 1, e.encima, hundida=True)
        return Tinta(HIELO if e.activo else '#8C857E')

    def casilla(self, p, r, e):
        r, v, w = _cuadra(p, r), e.elegido, r.width()
        _talla(p, r, w * .24, 2, HONDO, '', HUMO, 3, .3 + .7 * e.encima, hundida=True)
        if v > .02:
            k = _rebote(v)
            c, d = r.center(), w / 2 * k
            _talla(p, QRectF(c.x() - d, c.y() - d, 2 * d, 2 * d), w * .24 * k, w * .13, HIELO, '', HIELO, 1, 0.0, True)
            _destello(p, r.x() + w * .32, r.bottom() - w * .13, w * .5, w * .13, _u(.5, 1, v))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(TINTA), w * .12, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
            q = _u(.5, 1, v)
            s = QPainterPath(QPointF(r.x() + w * .27, r.y() + w * .50))
            s.lineTo(r.x() + w * .44, r.y() + w * .66)
            s.lineTo(r.x() + w * (.44 + .30 * q), r.y() + w * (.66 - .36 * q))
            p.drawPath(s)

    def redonda(self, p, r, e):
        """Una opción de varias: el engaste vacío, o con su gema puesta."""
        w, v = r.width(), e.elegido
        _talla(p, r, w * .293, 1.6, mezcla(HONDO, '#4C4641', .6 * e.encima), '', HUMO, 2, e.encima, hundida=True)
        if v > .02:
            _brillante(p, r.center(), w * .42 * _rebote(v), .39 + (1 - v) * 2.4)

    def riel(self, p, r, e):
        _talla(p, _cuadra(p, r), min(11.0, r.height() * .28), 2, HONDO, '', HUMO, 1, 0.0, hundida=True)
        return Tinta(self.TEXTO2)

    def barra(self, p, r, v):
        r, g = _cuadra(p, r), min(r.width(), r.height())
        self._ranura(p, r, g * .3)
        if v > 0:
            i, v = max(.8, min(2.0, g * .18)), min(1.0, v)
            q = r.adjusted(i, i, -i, -i - .5)
            if r.width() >= r.height():
                q.setWidth(max(2.0, q.width() * v))
                self._rayo(p, q)
            else:
                q.setHeight(max(2.0, q.height() * v))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(HIELO))
                p.drawPath(_chaflan(q, g * .2))

    # ---- navegación
    def isla(self, p, r, e):
        _talla(p, r, min(15.0, r.height() * .30), min(5.5, r.height() * .12), '#24211F', '#2B2825', HUMO, 2, .25, vivo=.5)
        return Tinta(HIELO)

    def isla_activa(self, p, r, e):
        """La faceta encendida: cristal blanco, y su luz partida debajo."""
        v, c = e.elegido, min(11.0, r.height() * .28)
        _talla(p, r, c, max(3.0, r.height() * .13), HIELO, mezcla(HIELO, TINTA, .05), HIELO, 3, 0.0, True, op=v)
        _destello(p, r.right() - c - r.width() * .46 * v, r.bottom() - r.height() * .13, r.width() * .46 * v, r.height() * .13, v)
        _estrella(p, QPointF(r.x() + c * .5, r.y() + c * .5), 12 * _rebote(v), v)
        return Tinta(TINTA)

    def pestana_activa(self, p, r, e):
        v, c = e.elegido, min(9.0, r.height() * .24)
        _talla(p, r, c, 3, '#34302C', '', HUMO, 1, .4, vivo=1.0, op=v)
        r = _cuadra(p, r)
        w = (r.width() - 2 * c) * v
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color(HIELO, v))
        p.drawRect(QRectF(r.x() + c, r.bottom() - 3, w * .45, 3))
        _destello(p, r.x() + c + w * .45, r.bottom() - 3, w * .55, 3, v, 0)
        return Tinta(HIELO)

    # ---- el Escenario: la gema entera, y lo demás tallado como ella
    def pedestal(self, p, r, e):
        c = r.center()
        if not _pon_objeto(p, 'cristal_gema', c, r.width() * 1.15):    # (en la imagen, la gema mide un 87 % del lado: el resto es su sombra)
            _brillante(p, c, r.width() / 2, .2)
        for i, (x, y, R) in enumerate(((-.405, -.215, 46), (.385, .295, 30), (.30, -.385, 24), (-.34, .345, 34))):       # los destellos de las aristas, por turnos
            q = (e.t * .16 + i * .27 + .12) % 1.0
            _estrella(p, QPointF(c.x() + x * r.width(), c.y() + y * r.width()), R * (.35 + .65 * math.sin(math.pi * q) ** 2), 1.0, -12 + 16 * q)

    AIRE_NOMBRE = (0, 5, 6)                                            # (el bisel, debajo)

    def hueco_carta(self, r):
        m = max(6.0, min(10.0, r.width() * .066))
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(24.0, r.height() * .14))

    def carta(self, p, r, e):
        v, n = e.elegido, e.semilla % 2 * 3
        f = 2.0 * e.encima
        q = r.adjusted(-f, -f, f, f)
        _talla(p, q, 18 + f * .586, 6, mezcla('#262320', '#4A443F', .55 * e.encima), '', HUMO, n, e.encima, vivo=e.encima)
        if v > .01:
            _talla(p, q, 18 + f * .586, 6, HIELO, '', HIELO, n, 0.0, True, op=v)
        g = max(e.encima, v)
        if g > .01:
            w = r.width() * .5 * g
            _destello(p, q.right() - 24 - w, q.bottom() - 6, w, 6, g)
            _estrella(p, QPointF(q.x() + 9, q.y() + 9), 16 * g, g)
        return Tinta(TINTA if v > .5 else HIELO)

    def tecla(self, p, r, e):
        """Una gema de ocho lados con la mesa ancha: ahí va el icono."""
        w, n = r.width(), e.semilla % 2 * 2 + 1
        c, b, v, q = w * .293, w * .115, e.elegido, e.pulsado
        m = mezcla(mezcla('#423D38', '#6A625B', .6 * e.encima), '#1B1512', .35 * q)
        _talla(p, r, c, b, m, mezcla(m, '#FFFFFF', .05), '#4A443F', n, e.encima * (1 - q), vivo=.4, hundida=q > .5)
        if v > .01:
            _talla(p, r.adjusted(-1.5, -1.5, 1.5, 1.5), c + .9, b, HIELO, mezcla(HIELO, TINTA, .05), HIELO, n, 0.0, True, op=v)
            _destello(p, r.x() + w * .42, r.bottom() - b * .85, w * .36 * v, b * .85, v)
        if e.encima > .02 or v > .02:
            _estrella(p, QPointF(r.x() + w * .16, r.y() + w * .16), w * .22 * max(e.encima, v), 1.0)
        return Tinta(TINTA if v > .5 else HIELO, 0.0, q)

    def muelle(self, p, r, e):
        _talla(p, r, min(26.0, r.height() * .30), min(8.0, r.height() * .10), '#24211F', '#2B2825', HUMO, 1, .25, vivo=.6)
        return Tinta(HIELO)

    def cupula(self, p, r, e, lineas, fuente):
        """La gema del GO con la mesa limpia y encendida: el botón más blanco de la página."""
        c, w = r.center(), r.width()
        z = 1 + .04 * e.encima - .05 * e.pulsado
        if not _pon_objeto(p, 'cristal_gema', c, w * 1.20 * z):
            _brillante(p, c, w / 2 * z, .2)
        R = w * .365 * z                                   # la mesa: un octógono con su bisel, en dos caras
        p.setPen(Qt.PenStyle.NoPen)
        O, I = ([(c.x() + math.cos((i + .5) * math.pi / 4 + .06) * R * f, c.y() + math.sin((i + .5) * math.pi / 4 + .06) * R * f) for i in range(8)] for f in (1.0, .90))
        for i in range(8):
            j = (i + 1) % 8
            p.setBrush(QColor(('#8F887F', '#6D675F', '#A9A198', '#D9D2C9', '#FFFFFF', '#FFFFFF', '#E9E3DB', '#B9B1A7')[i]))
            p.drawPolygon(_pol(O[i], O[j], I[j], I[i]))
        p.setBrush(mezcla(HIELO, TINTA, .10 * e.pulsado))
        p.drawPolygon(_pol(*I))
        p.setBrush(mezcla(HIELO, TINTA, .06 + .10 * e.pulsado))
        p.drawPolygon(_pol(I[7], I[0], I[1], I[2]))
        f = QFont(fuente)
        ancho = max(QFontMetricsF(f).horizontalAdvance(x) for x in lineas)
        f.setPixelSize(max(9, round(min(fuente.pixelSize() * 1.0, fuente.pixelSize() * R * 1.52 / max(1.0, ancho)))))
        al = f.pixelSize() * 1.02
        p.setFont(f)
        p.setPen(QColor(TINTA))
        for i, x in enumerate(lineas):
            p.drawText(QRectF(r.x(), c.y() + (i - len(lineas) / 2) * al - al, w, al * 3), Qt.AlignmentFlag.AlignCenter, x)
        _estrella(p, QPointF(c.x() - w * .36, c.y() - w * .29), w * (.13 + .10 * max(e.encima, e.elegido) + .015 * math.sin(e.t * 1.6)), 1.0, -12 + 10 * e.encima)

    def titulo(self, p, r, texto, fuente, e):
        """Letras talladas, con un contorno oscuro de aristas vivas: se leen sobre cualquier video."""
        if not texto:
            return
        k = min(1.5, _k(p))
        im, trozos, ancho = self._letras(texto, fuente.pixelSize(), k, fuente.family(), int(fuente.weight()), True)
        z = min(1.0, r.width() * 1.06 / (ancho / k)) / k
        x0, y0, h = r.center().x() - ancho * z / 2, r.center().y() - im.height() * z / 2, im.height() * z
        for a, b, x in trozos:
            p.drawImage(QRectF(x0 + x * z, y0, (b - a) * z, h), im, QRectF(a, 0, b - a, im.height()))

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        c, b, v, n = r.height() * .24, r.height() * .115, e.elegido, e.semilla % 2
        _talla(p, r, c, b, '#3A3531', '', '#4A443F', n, e.encima, vivo=.6)
        _talla(p, r, c, b, HIELO, '', HIELO, n, 0.0, True, op=v)
        if v > .01:
            _destello(p, r.right() - c - r.width() * .5, r.bottom() - b, r.width() * .5, b, v)
        return Tinta(TINTA if v > .5 else HIELO)

    def separador(self, p, r):
        """Una arista: apenas una línea, con el punto donde la luz la toca."""
        r = _cuadra(p, r)
        h = max(1.0, r.height() * .5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color(HIELO, .13))
        p.drawRect(QRectF(r.x(), r.y(), r.width(), h))
        p.setBrush(color(HIELO, .50))
        p.drawPolygon(_pol((r.x(), r.y()), (r.x() + min(90.0, r.width() * .3), r.y()), (r.x(), r.y() + h)))

    def adorno(self, p, r, e):
        """Un reflejo del espectro que se escapa por el canto de arriba, y el destello de la esquina."""
        w = min(74.0, r.width() * .16)
        _destello(p, r.right() - 40 - w, r.y(), w, min(5.0, r.height() * .05))
        _estrella(p, QPointF(r.x() + 8, r.y() + 8), 11 + 1.5 * math.sin(e.t * 1.3))
