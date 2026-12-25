# CineCaptions · By Cinema Productions
# 1_codigo/pieles/plano.py — v6.14: la piel de «Plano»: todo son teclas de color liso con su canto grueso por debajo, como el botón GO. Ver base.py.
"""
Ni un degradado: cada pieza es una CARA y, debajo, el CANTO del mismo color más oscuro. Pulsar es bajar la cara hasta su canto.
Tres colores por página (el usuario, 2026-12-24: con cada panel de un color la página era «un batiburrillo»): BLANCO las superficies, AZUL los cantos, iconos y rellenos, y
ROJO solo lo elegido y el botón principal. `semilla` cambia la forma o el giro, nunca el color. Los momentos grandes sí van a todo color.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF, QTransform

from pieles.base import Tinta, color, mezcla, poner_placa, ruta
from pieles.plano_escena import Escena, _disco
from pieles.plano_momentos import AZUL, BLANCO, CANTO, MANGO, NADA, NARANJA, SIN, TINTA, _forma, canteada, destello, domo, lim, muelle, suelta

CLARO, CLARO2, VACIO, VACIO2 = '#E8EFFD', '#B4C3EF', '#C3CDEE', '#95A4D8'                       # el azul muy aclarado (nivel 2, teclas neutras) y el carril de lo apagado
SANGRE = '#B80F38'


def _puntos(p, r, c):
    """Una hilera de puntos gordos."""
    p.setPen(NADA)
    p.setBrush(QColor(c))
    d, n = max(2.0, min(3.0, r.height())), max(1, int(r.width() / 8.5))
    for i in range(n + 1):
        p.drawEllipse(QPointF(r.x() + d / 2 + (r.width() - d) * i / n, r.center().y()), d / 2, d / 2)


def _sol(p, r, k):
    """La esquina con el sol del GO y su bola (`r` es la tarjeta entera recortada a su esquina de arriba a la derecha)."""
    s, c = QPainterPath(), r.topRight()
    s.addEllipse(c, k, k)
    s = s.intersected(ruta(r.adjusted(-60, 0, 0, 60), 20))                               # (con caminos y no con recortes: el recorte de Qt deja el filo dentado)
    p.setPen(NADA)
    p.setBrush(QColor(MANGO))
    p.drawPath(s)
    p.setBrush(QColor('#FF9F2E'))
    for i in range(5):
        a, b, q = math.radians(94 + i * 20), math.radians(104 + i * 20), QPainterPath()
        q.addPolygon(QPolygonF([c, c + QPointF(math.cos(a), math.sin(a)) * k * 1.2, c + QPointF(math.cos(b), math.sin(b)) * k * 1.2, c]))
        p.drawPath(s.intersected(q))
    suelta(p, 'bola', r.right() - k * 1.02, r.y() + k * .42, k * .25, AZUL)


def _marco(p, r, tuerce, elegido):
    """El marco de vídeo: blanco y torcido, o derecho y naranja."""
    s = ruta(r.adjusted(-5, -5, 5, 5), 20)
    s.addPath(ruta(r.adjusted(5, 5, -5, -5), 11))
    c = r.center()
    s = (QTransform.fromTranslate(-c.x(), -c.y()) * QTransform().rotate(tuerce) * QTransform.fromTranslate(c.x(), c.y())).map(s)
    p.setPen(NADA)
    if elegido > .5:                                       # un filo blanco por fuera: sobre el pedestal rojo se perdía
        p.setBrush(QColor(BLANCO))
        p.drawPath(ruta(r.adjusted(-7.5, -7.5, 7.5, 13), 22) - ruta(r.adjusted(5, 5, -5, -5), 11))
    p.setBrush(mezcla('#A5B3E8', CANTO[NARANJA], elegido))
    p.drawPath(s.translated(0, 5.5))
    p.setBrush(mezcla(BLANCO, NARANJA, elegido))
    p.drawPath(s)


class PielPlano(Escena):
    PANEL, PANEL2, TEXTO, TEXTO2 = BLANCO, CLARO, TINTA, '#4A5379'
    RADIO, RADIO_BOTON = 20.0, 13.0

    # ---- superficies
    def tarjeta(self, p, r, e):
        ficha = r.height() < 150 and r.width() < 420
        if e.nivel >= 2:                                   # dentro de otra: lisa y muy clara, sin canto
            g, radio, cara, canto = 0.0, 14.0, CLARO, CLARO
        else:
            g, radio, cara, canto = (6.0, 16.0, BLANCO, AZUL) if ficha else (9.0, self.RADIO, BLANCO, AZUL)
        radio = min(radio, r.height() / 2, r.width() / 2)
        sube = (3.0 * e.encima * (1 - e.pulsado) - (g - 1.5) * e.pulsado) if g else 0.0
        p.setPen(NADA)
        if g:                                              # la sombra lisa que cae en la página
            p.setBrush(color(TINTA, 0.13))
            p.drawPath(ruta(QRectF(r.x() + 3, r.bottom() - 2 * radio, r.width() - 1, 2 * radio + g + 4.5), radio))
        if e.elegido > 0.01:                               # la elegida: el marco rojo con su canto, y la chapa del visto
            k = 6.0 * e.elegido
            canteada(p, r.adjusted(-k, -k, k, k + 7), radio + k, NARANJA, CANTO[NARANJA], 7)
            p.setBrush(QColor(BLANCO))
            p.drawPath(ruta(r, radio))
            if g == 0:
                p.setBrush(QColor(cara))
                p.drawPath(ruta(r.adjusted(2, 2, -2, -2), radio - 2))
            if min(r.width(), r.height()) > 50:
                self._visto(p, QPointF(r.right() - 7, r.y() + 7), 12.5 * muelle(e.elegido * 1.1) if e.elegido < 1 else 12.5)
            return Tinta(TINTA)
        if not g and e.encima:
            cara = mezcla(CLARO, '#D5E1FC', e.encima)
        canteada(p, r.adjusted(0, -sube, 0, g), radio, cara, canto, g + sube)
        return Tinta(TINTA, 0.0, -sube)

    def dialogo(self, p, r, e):
        """El canto va por dentro: en una ventana suelta no hay sitio fuera."""
        canteada(p, r, min(24.0, r.height() / 2), BLANCO, AZUL, min(10.0, r.height() * .1))
        return Tinta(TINTA)

    def recorte_video(self, r):
        return ruta(r, 15)

    def marco_video(self, p, r, e):
        """Un marco blanco grueso, un pelín torcido; el elegido se pone derecho y naranja."""
        k, u = round(e.elegido * 8) / 8, round(e.encima * 6) / 6                     # (a pasos, para que la caché sirva también mientras se mueve)
        tuerce = math.degrees(2.2 / max(40.0, r.width() / 2, r.height() / 2)) * (1 if e.semilla % 2 else -1) * (1 - k) * (1 - 2 * u)
        poner_placa(p, r, _marco, round(tuerce, 3), k)
        if e.elegido > 0.02 and min(r.width(), r.height()) > 60:
            self._visto(p, QPointF(r.right() - 3, r.y() + 3), 13 * e.elegido)

    # ---- controles
    def boton(self, p, r, e):
        radio, g = min(self.RADIO_BOTON * max(1.0, r.height() / 40), r.height() / 2), max(2.5, min(8.0, r.height() * 0.145))
        if e.tipo == 'fantasma':
            k = e.encima if e.activo else 0
            p.setPen(NADA)
            p.setBrush(color(TINTA, 0.34 + 0.16 * k + 0.2 * e.pulsado) if e.activo else color(TINTA, 0.10))
            s = ruta(r.adjusted(0, 0, 0, -1), radio)
            s.addPath(ruta(r.adjusted(2, 2, -2, -3), radio - 2))
            p.drawPath(s)                                  # solo el filo: nada compite con las teclas
            if k or e.pulsado:
                p.setBrush(color(TINTA, 0.09 * k + 0.07 * e.pulsado))
                p.drawPath(ruta(r.adjusted(2, 2, -2, -3), radio - 2))
            return Tinta(TINTA if e.activo else '#4B5378', 0.0, 1.0 * e.pulsado)
        if not e.activo:                                   # apagado: la tecla ya hundida y sin color
            canteada(p, r.adjusted(0, g, 0, 0), radio, '#D9DFF1', '', 0)
            return Tinta('#5A628A', 0.0, g / 2)
        sube = 2.5 * e.encima * (1 - e.pulsado)
        if e.tipo == 'primario':                           # la cúpula del GO: base blanca, cuerpo rojo de canto alto y el brillo en arco
            a, radio = max(2.0, min(6.0, r.height() * .1)), min(r.height() / 2, 30.0)                      # (redondo del todo: también se distingue por la forma)
            canteada(p, r.adjusted(-a, a * .3, a, a * 1.8), radio + a, BLANCO, '#AFBDEB', a)
            f = canteada(p, r.adjusted(0, -sube, 0, 0), radio, NARANJA, CANTO[NARANJA], g * 1.1 + sube, .86 * e.pulsado)
            destello(p, f, radio, '#FFB59E', max(1.8, r.height() * .06), r.height() * .115)
            return Tinta(BLANCO, 0.0, f.center().y() - r.center().y())
        cara, canto, tinta = {'exito': (AZUL, CANTO[AZUL], BLANCO), 'peligro': (BLANCO, SANGRE, SANGRE)}.get(e.tipo, (CLARO, CLARO2, TINTA))
        if tinta != BLANCO:
            cara = mezcla(cara, '#D5E1FC' if tinta == TINTA else '#FFE3EA', e.encima)
        f = canteada(p, r.adjusted(0, -sube, 0, 0), radio, SANGRE if tinta == SANGRE else cara, canto, g + sube, 0.86 * e.pulsado)
        if e.tipo == 'peligro':                            # blanco con filo de sangre y el canto a rayas de «cuidado»: el rojo macizo es solo del principal
            p.setBrush(cara)
            p.drawPath(ruta(f.adjusted(1.8, 1.8, -1.8, -1.8), radio - 1.8))
            if e.pulsado < .6:
                p.setBrush(QColor('#FFC9D5'))
                alto, n = r.bottom() - f.bottom(), int((r.width() - 2 * radio) / 14)
                for i in range(n):
                    x = r.x() + radio + (r.width() - 2 * radio - n * 14) / 2 + i * 14
                    p.drawConvexPolygon(QPolygonF([QPointF(x + 4, r.bottom()), QPointF(x + 9.5, r.bottom()), QPointF(x + 9.5 + alto, f.bottom()), QPointF(x + 4 + alto, f.bottom())]))
        return Tinta(tinta, 0.0, f.center().y() - r.center().y())

    def chip(self, p, r, e):
        g = max(2.0, r.height() * .1)
        cara, canto = (NARANJA, CANTO[NARANJA]) if e.elegido > 0.5 else (mezcla(CLARO, '#D5E1FC', e.encima).name(), CLARO2)
        f = canteada(p, r.adjusted(0, -e.encima, 0, 0), r.height() / 2, cara, canto, g + e.encima, e.pulsado * .8)
        return Tinta(BLANCO if e.elegido > 0.5 else TINTA, 0.0, f.center().y() - r.center().y())

    def interruptor(self, p, r, e):
        """Un carril con su canto y, encima, un botón blanco que corre estirándose. Encendido, rojo."""
        v, h = lim(e.elegido), r.height()
        canteada(p, r, h / 2, mezcla(VACIO, NARANJA, v), mezcla(VACIO2, CANTO[NARANJA], v), h * .1)
        d, estira = h * .74, math.sin(math.pi * v) * h * .3
        a = h * .08
        x = r.x() + a + d / 2 + estira / 2 + (r.width() - d - 2 * a - estira) * v
        domo(p, x, r.center().y() - h * (.09 + .04 * e.encima - .06 * e.pulsado), d, BLANCO, mezcla('#8292CC', '#7E1D06', v), h * (.10 + .04 * e.encima - .06 * e.pulsado), estira, False)

    def deslizador(self, p, r, e, v):
        v, h = lim(v), min(26.0, r.height())
        y, d = r.center().y(), h * .88
        x, a = r.x() + d / 2 + max(0.0, r.width() - d) * v, h * .4
        canteada(p, QRectF(r.x(), y - a / 2, r.width(), a), a / 2, VACIO, VACIO2, a * .2)
        if v > 0:
            canteada(p, QRectF(r.x(), y - a / 2, x - r.x(), a), a / 2, AZUL, CANTO[AZUL], a * .2)
        k = 1 + .1 * e.encima - .04 * e.pulsado
        domo(p, x, y - h * .05 + h * .05 * e.pulsado, d * k, BLANCO, AZUL, h * (.13 - .07 * e.pulsado), 0, False)
        p.setBrush(QColor(AZUL))
        p.drawEllipse(QPointF(x, y - h * .05 + h * .05 * e.pulsado), d * .16, d * .16)

    def campo(self, p, r, e):
        """Un hueco: la sombra lisa va arriba, al revés que en las teclas."""
        radio = min(self.RADIO_BOTON, r.height() / 2)
        p.setPen(NADA)
        p.setBrush(mezcla('#9FB0E6', AZUL, e.foco))
        p.drawPath(ruta(r.adjusted(-e.foco, -e.foco, e.foco, e.foco), radio + e.foco))
        p.setBrush(QColor(BLANCO))
        p.drawPath(ruta(r.adjusted(2 + .5 * e.foco, 5, -2 - .5 * e.foco, -2 - .5 * e.foco), radio - 2))
        return Tinta(TINTA, 0.0, 1.5)

    def casilla(self, p, r, e):
        v, d = lim(e.elegido), min(r.width(), r.height())
        f = canteada(p, r, d * .28, mezcla(BLANCO, NARANJA, v), mezcla('#8296DE', CANTO[NARANJA], v), d * .13, e.pulsado)
        if v < .99:                                        # vacía: un hueco blanco con filo
            p.setBrush(mezcla('#8296DE', NARANJA, v))
            p.drawPath(ruta(f, d * .28))
            p.setBrush(mezcla(BLANCO, NARANJA, v))
            p.drawPath(ruta(f.adjusted(d * .1, d * .1, -d * .1, -d * .1), d * .2))
        if v > .05:
            c, k = f.center(), d * .62 * muelle(v, 2.0, 4.0) if v < 1 else d * .62
            p.setBrush(SIN)
            p.setPen(QPen(QColor(BLANCO), d * .16, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([c + QPointF(-k * .42, k * .02), c + QPointF(-k * .1, k * .32), c + QPointF(k * .44, -k * .3)])

    def barra(self, p, r, v):
        vertical = r.height() > r.width() * 1.5
        h = r.width() if vertical else r.height()
        canteada(p, r, h / 2, VACIO, VACIO2, 0 if h < 5 else h * .2)
        if v > 0:
            t = QRectF(r.x(), r.y(), r.width(), max(h, r.height() * v)) if vertical else QRectF(r.x(), r.y(), max(h, r.width() * v), r.height())
            canteada(p, t, h / 2, AZUL, CANTO[AZUL], 0 if h < 5 else h * .24)

    # ---- navegación
    def isla(self, p, r, e):
        g = max(2.0, min(6.0, r.height() * .12))
        p.setPen(NADA)
        p.setBrush(color(TINTA, .13))
        p.drawPath(ruta(r.adjusted(3, 6, 3, 5), r.height() / 2))
        f = canteada(p, r, r.height() / 2, TINTA, CANTO[TINTA], g)
        return Tinta(BLANCO, 0.0, f.center().y() - r.center().y())

    def isla_activa(self, p, r, e):
        """La tecla roja, encajada en la cara azul noche (que queda un poco por encima del centro)."""
        g = max(2.0, r.height() * .11)
        t = r.translated(0, -r.height() * .08)
        f = canteada(p, t.adjusted(0, -e.encima, 0, 0), r.height() / 2, NARANJA, CANTO[NARANJA], g, e.pulsado * .8)
        destello(p, f, r.height() / 2, '#FFB59E', 2.0, r.height() * .12)
        return Tinta(BLANCO, 0.0, f.center().y() - r.center().y())

    def pestana_activa(self, p, r, e):
        k = lim(e.elegido if e.elegido else 1.0)
        f = canteada(p, r.adjusted(r.width() * .1 * (1 - k), 0, -r.width() * .1 * (1 - k), 0), min(12.0, r.height() / 2), NARANJA, CANTO[NARANJA], max(2.0, r.height() * .12))
        return Tinta(BLANCO, 0.0, f.center().y() - r.center().y())

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        """Azul siempre (rojo si está en uso); cada fila, una pieza distinta del cajón: ficha, bola, flor…"""
        i, d = e.semilla, min(r.width(), r.height())
        c, v = QColor(AZUL), lim(e.elegido)
        tipo, giro = ('ficha', 'bola', 'flor', 'ficha')[i % 4], (-7, 0, 11, 6)[i % 4] * (1 - e.encima)
        s = QTransform(d * .96, 0, 0, d * .96, r.center().x(), r.center().y() - d * .04).rotate(giro).map(_forma(tipo))
        p.setPen(NADA)
        p.setBrush(mezcla(CANTO[AZUL], CANTO[NARANJA], v))
        p.drawPath(s.translated(0, d * .1))
        p.setBrush(mezcla(c, NARANJA, v))
        p.drawPath(s)
        return Tinta(BLANCO, 0.0, -d * .04)

    def separador(self, p, r):
        """Una hilera de puntos gordos, lisa."""
        poner_placa(p, r, _puntos, '#B4C3EF')

    def adorno(self, p, r, e):
        """El sol del GO asomando por la esquina, con su bola."""
        k = round(min(62.0, r.height() * .2, r.width() * .2))
        if k >= 24:
            poner_placa(p, QRectF(r.right() - 1.4 * k, r.y(), 1.4 * k, 1.4 * k), _sol, k)

    # ---- controles de elegir
    def redonda(self, p, r, e):
        d, v = min(r.width(), r.height()), lim(e.elegido)
        c = r.center() - QPointF(0, d * .05)
        _disco(p, c, d * .9, mezcla('#8296DE', NARANJA, v), mezcla('#6679C0', CANTO[NARANJA], v), d * .1)
        p.setBrush(QColor(BLANCO))
        p.drawEllipse(c, d * (.33 - .15 * v), d * (.33 - .15 * v))

    def riel(self, p, r, e):
        """Un carril hundido: la sombra lisa, arriba."""
        radio = r.height() / 2
        p.setPen(NADA)
        p.setBrush(QColor(CLARO2))
        p.drawPath(ruta(r, radio))
        p.setBrush(QColor('#DDE6FB'))
        p.drawPath(ruta(r.adjusted(0, 2.5, 0, 0), radio))
        return Tinta(self.texto2, 0.0, 1.0)

    def opcion(self, p, r, e):
        if e.elegido > .01:
            return self.isla_activa(p, r, e)
        if e.encima > .01:
            p.setPen(NADA)
            p.setBrush(color('#C9D7FA', e.encima))
            p.drawPath(ruta(r, self.RADIO_BOTON))
        return Tinta(TINTA if e.activo else '#5A628A')
