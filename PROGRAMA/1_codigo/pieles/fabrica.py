# CineCaptions · By Cinema Productions
# 1_codigo/pieles/fabrica.py — v6.14: la piel de «Fábrica de palabras»: todo es goma hinchada, como las letras globo del GO. Ver base.py.
"""
Las piezas se HINCHAN (fabrica_globos.infla): volumen hacia los bordes, el reflejo de la ventana arriba a la izquierda, la luz que rebota del suelo y su sombra de contacto.
Pasar el ratón las hincha un poco más; pulsar las aplasta: se ensanchan, bajan y pierden sombra. Lo que se rellena (interruptor, barra) es un canal con una pelota o un tubo.
Tres colores por página (el usuario, 2026-12-24): BLANCO las superficies, NOCHE los menús y SOL solo lo elegido y el botón principal; el ROSA, para los detalles (rayas, barras).
`semilla` cambia la forma o las rayas, nunca el color. Hinchar cuesta: se pinta una vez por tamaño y estado (a pasos de 1/6) con `placa()`.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from pieles.base import Tinta, color, mezcla, poner_placa, ruta
from pieles.fabrica_escena import Escena
from pieles.fabrica_globos import BLANCO, NADA, NOCHE, ROSA, SIN, SOL, TINTA, circulo, destello, gajos, infla, lim, luces, pastilla, paso, sombra
from pieles.nueve import lisa

NUBE, CANAL = '#DDE3FF', '#C3CDF6'                         # la goma de las teclas neutras y el fondo de un canal vacío


def _cojin(p, r, sube, elegido, dentro, ficha):
    radio, gordo = (22, 16) if ficha else (32, 24)
    if dentro:                                             # dentro de otra: apenas hinchada
        s = pastilla(r, 18)
        infla(p, s, '#E6EAFF', 9, luces=.8)
        return
    if elegido:                                            # la elegida, metida en un flotador amarillo
        s = pastilla(r.adjusted(-8 * elegido, -8 * elegido, 8 * elegido, 8 * elegido), radio + 7)
        sombra(p, s, 3, 5, .45)
        s.addPath(pastilla(r.adjusted(5, 5, -5, -5), radio - 4))
        infla(p, s, SOL, 9)
        destello(p, r.x() + radio * .6, r.y() - 3.5 * elegido, 26, 4.2)
        r = r.adjusted(3, 3, -3, -3)
    s = pastilla(r.adjusted(-.6 * sube, -sube, .6 * sube, 0), radio)
    if not elegido:
        sombra(p, s, 5 + sube, 7 + .6 * sube, .42)
    infla(p, s, BLANCO, gordo, luces=1.0)


def _boton(p, r, cara, sube, hunde, gordo):
    b = r.adjusted(1 - 1.2 * sube - 2.0 * hunde, 1 - 1.4 * sube + 4.0 * hunde, -1 + 1.2 * sube + 2.0 * hunde, -2 + .4 * sube)
    s = pastilla(b, b.height() * .5)
    sombra(p, s, (3.5 + sube) * (1 - .7 * hunde), 4.5 + sube, .45)
    infla(p, s, cara, b.height() * gordo * (1 - .25 * hunde))
    destello(p, b.x() + b.height() * .46, b.y() + b.height() * .165, min(b.width() * .16, b.height() * .6), b.height() * .095, .92 * (1 - .35 * hunde))


def _picos(p, r, sube, hunde):
    """El peligro: un globo rojo atado con cinta de rayas; también se distingue sin ver el color."""
    b = r.adjusted(1 - sube - 2 * hunde, 1 - 1.4 * sube + 4 * hunde, -1 + sube + 2 * hunde, -2)
    s = pastilla(b, b.height() * .32)
    sombra(p, s, 3.5 * (1 - .7 * hunde), 4.5, .45)
    x0, x1 = b.x() + b.height() * .10, b.right() - b.height() * .10

    def cinta(q):
        q.setPen(QPen(QColor('#FFFFFF'), 3.2))
        for x in (x0, x0 + 6.4, x1, x1 - 6.4):
            q.drawLine(QPointF(x - 3, b.bottom() + 2), QPointF(x + 3, b.y() - 2))
        q.setPen(NADA)
    infla(p, s, '#D3291A', b.height() * .34, cinta, .8)


def _deshinchado(p, r):
    """Apagado: el globo sin aire. Plano, sin brillo, con sus dos arrugas."""
    s = pastilla(r.adjusted(1, 2, -1, -1), r.height() * .44)
    p.setPen(NADA)
    p.setBrush(QColor('#CDD4F2'))
    p.drawPath(s)
    p.setBrush(SIN)
    p.setPen(QPen(QColor('#B3BDE6'), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    h = r.height()
    for x, d in ((r.x() + h * .26, 1), (r.right() - h * .26, -1)):
        q = QPainterPath(QPointF(x, r.center().y() - h * .16))
        q.quadTo(QPointF(x + d * h * .10, r.center().y()), QPointF(x, r.center().y() + h * .18))
        p.drawPath(q)
    p.setPen(NADA)


def _transparente(p, r, k, activo):
    """El botón fantasma: una pompa, solo el filo y los brillos; con el ratón se llena."""
    b = r.adjusted(1, 1, -1, -1)
    p.setPen(NADA)
    p.setBrush(color('#FFFFFF', .84 + .12 * k if activo else .60))
    p.drawPath(pastilla(b, b.height() / 2))
    if activo:
        p.setBrush(SIN)
        p.setPen(QPen(color(NOCHE, .38 + .4 * k), 1.6))
        p.drawPath(pastilla(b.adjusted(1.2, 1.2, -1.2, -1.2), b.height() / 2))
        p.setPen(NADA)


def _canal(p, r, tono, hondo):
    """Un canal en la goma: la sombra le cae de arriba."""
    s = ruta(r, min(r.width(), r.height()) / 2)
    p.setPen(NADA)
    p.setBrush(color('#FFFFFF', .9))
    p.drawPath(s.translated(0, 1.2))
    for i in range(4):
        p.setBrush(mezcla(mezcla(tono, '#101A5C', .34), tono, i / 3))
        p.drawPath(s.intersected(s.translated(0, hondo * i / 3)) if i else s)


def _tubo(p, r, cara):
    s = pastilla(r, r.height() / 2)
    infla(p, s, cara, r.height() * .46)
    if r.height() > 7:
        destello(p, r.x() + r.height() * .5, r.y() + r.height() * .27, max(2.0, min(r.width() - r.height() * 1.6, r.height() * 1.8)), max(1.2, r.height() * .13), .9)


def _bola(p, r, cara, sube, gordo=.42):
    c, q = r.center(), r.width() / 2
    s = circulo(c.x(), c.y() - sube, q)
    sombra(p, s, q * .20 + sube, q * .28 + 1.5, .48)
    infla(p, s, cara, q * 2 * gordo)
    destello(p, c.x() - q * .52, c.y() - q * .50 - sube, q * .26, q * .19, .95, -36)


def _luz_pelota(p, r):
    c, q = r.center(), r.width() / 2
    luces(p, circulo(c.x(), c.y(), q), q * .85, c.x(), c.y(), q)
    destello(p, c.x() - q * .5, c.y() - q * .48, q * .24, q * .2, .95, -36)


def _sombra_bola(p, r):
    sombra(p, circulo(r.center().x(), r.center().y(), r.width() / 2), r.width() * .09, r.width() * .13 + 1, .5)


def _campo(p, r, foco):
    entero, r = r, r.adjusted(2.6 * foco, 2.6 * foco, -2.6 * foco, -2.6 * foco)      # (v6.15: el aro del foco, por dentro de su sitio: fuera, el campo lo cortaba y quedaban cuatro esquinas)
    s = ruta(r, min(15.0, r.height() / 2))
    p.setPen(NADA)
    if foco:
        q = pastilla(entero, min(17.0, entero.height() / 2))
        infla(p, q, SOL, 6)
    for i, c in enumerate(('#8F9CDD', '#B9C4F2', '#DCE2FC', '#FFFFFF')):
        p.setBrush(QColor(c))
        p.drawPath(s.intersected(s.translated(0, 1.1 * i)).intersected(ruta(r.adjusted(1.3, 0, -1.3, -1.3), min(14.0, r.height() / 2))) if i else s)


def _casilla(p, r, v, redonda):
    d = r.width()
    s = circulo(r.center().x(), r.center().y(), d / 2 - .5) if redonda else pastilla(r.adjusted(.5, .5, -.5, -.5), d * .32)
    if v < 1:
        p.setPen(NADA)
        for i, c in enumerate(('#7C8AD6', '#B4BFF0', '#FFFFFF')):
            p.setBrush(QColor(c))
            p.drawPath(s if not i else (circulo(r.center().x(), r.center().y() + .6 * i, d / 2 - 2.0) if redonda else pastilla(r.adjusted(2.0, 1.4 + i, -2.0, -1.6), d * .24)))
    if v > 0:
        p.setOpacity(v)
        sombra(p, s, 1.5, 2.5, .4)
        infla(p, s, SOL, d * .36)
        p.setOpacity(1)


def _marco(p, r, elegido, sube):
    """Un flotador alrededor del vídeo: blanco, o amarillo si es el elegido."""
    s = pastilla(r.adjusted(-6.6 - .5 * sube, -6.6 - .5 * sube, 6.6 + .5 * sube, 6.6 + .5 * sube), 25)
    s.addPath(pastilla(r.adjusted(6, 6, -6, -6), 13))
    sombra(p, s, 2.2 + .6 * sube, 3.2, .55)
    infla(p, s, SOL if elegido else BLANCO, 11)
    destello(p, r.x() + 14, r.y() - 2.6, 30, 3.8)


def _tarjeta_ventana(p, r):
    """El fondo de una ventana suelta: hinchado hacia dentro, hasta el mismo borde."""
    infla(p, pastilla(r, 24), BLANCO, 20)


def _figura(p, r, forma, tono, sube):
    """El globito de detrás de un icono: bola, cojín, nube o flor."""
    c, d = r.center() - QPointF(0, sube), min(r.width(), r.height())
    if forma == 1:
        s = pastilla(QRectF(c.x() - d * .47, c.y() - d * .47, d * .94, d * .94), d * .34)
    elif forma == 2:                                       # una flor de seis lóbulos, soldada
        s = circulo(c.x(), c.y(), d * .36)
        for i in range(6):
            s = s.united(circulo(c.x() + math.cos(i * math.pi / 3) * d * .29, c.y() + math.sin(i * math.pi / 3) * d * .29, d * .205))
    else:
        s = circulo(c.x(), c.y(), d * .48)
    sombra(p, s, d * .07, d * .1, .4)
    infla(p, s, tono, d * .26)
    destello(p, c.x() - d * .25, c.y() - d * .28, d * .10, d * .08, .9, -32)


def _soldadura(p, r):
    """La costura entre dos cámaras de aire."""
    y = r.center().y()
    for dy, c, g in ((-.4, '#B9C4F2', 1.7), (1.1, '#FFFFFF', 1.3)):
        p.setPen(QPen(QColor(c), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(r.x() + 2, y + dy), QPointF(r.right() - 2, y + dy))
    p.setPen(NADA)


def _valvula(p, r):
    """La válvula para hincharla: el aro, el pitorro y su tapón rosa."""
    c, d = r.center(), r.width()
    s = circulo(c.x(), c.y(), d * .46)
    infla(p, s, '#E9ECFF', d * .16)
    p.setPen(NADA)
    p.setBrush(QColor('#A9B5EC'))
    p.drawEllipse(c, d * .27, d * .27)
    s = circulo(c.x(), c.y() - d * .03, d * .215)
    sombra(p, s, 1.6, 2.5, .5)
    infla(p, s, ROSA, d * .17)
    destello(p, c.x() - d * .10, c.y() - d * .12, d * .07, d * .06, .95, -30)


class PielFabrica(Escena):
    PANEL, PANEL2, TEXTO, TEXTO2 = BLANCO, '#E6EAFF', TINTA, '#49538A'
    RADIO, RADIO_BOTON = 30.0, 18.0

    # ---- superficies
    def tarjeta(self, p, r, e):
        dentro, ficha = e.nivel >= 2, r.height() < 150 and r.width() < 420
        sube = 0.0 if dentro else 3.0 * paso(e.encima, 3) * (1 - e.pulsado)
        datos = (_cojin, round(sube, 1), paso(e.elegido, 4), dentro, ficha)
        poner_placa(p, r, *(datos if ficha else (lisa, *datos)))
        if dentro and e.encima > .02:
            p.setPen(NADA)
            p.setBrush(color(SOL, .22 * e.encima))
            p.drawPath(pastilla(r.adjusted(2, 2, -2, -2), 16))
        return Tinta(TINTA, 0.0, -.5 * sube)

    def dialogo(self, p, r, e):
        poner_placa(p, r, lisa, _tarjeta_ventana)
        return Tinta(TINTA)

    def recorte_video(self, r):
        return ruta(r, 18)

    def marco_video(self, p, r, e):
        poner_placa(p, r, lisa, _marco, e.elegido > .5, round(1.2 * paso(e.encima, 3), 1))

    # ---- controles
    def boton(self, p, r, e):
        if e.tipo == 'fantasma':
            poner_placa(p, r, _transparente, paso(max(e.encima * .7, e.pulsado)), e.activo)
            return Tinta(TINTA if e.activo else '#4F598C', 0.0, e.pulsado)
        if not e.activo:
            poner_placa(p, r, _deshinchado)
            return Tinta('#545E92', 0.0, .5)
        u, h = paso(e.encima * (1 - e.pulsado)), paso(e.pulsado)
        if e.tipo == 'peligro':
            poner_placa(p, r, _picos, u, h)
            return Tinta('#FFFFFF', 0.0, -.5 - .7 * u + 2.0 * h)
        cara, tinta, gordo = {'primario': (SOL, TINTA, .44), 'exito': (NOCHE, '#FFFFFF', .34)}.get(e.tipo, (NUBE, TINTA, .34))
        poner_placa(p, r, _boton, cara, u, h, gordo)
        return Tinta(tinta, 0.0, -.5 - .7 * u + 2.0 * h)

    def chip(self, p, r, e):
        u, h = paso(e.encima), paso(e.pulsado)
        poner_placa(p, r, _boton, SOL if e.elegido > .5 else NUBE, .7 * u, h, .34)
        return Tinta(TINTA, 0.0, -.5 - .5 * u + 2 * h)

    def _rueda(self, p, x, y, d, giro, gira=True):
        """Una pelota de playa de verdad: los gajos giran y las luces se quedan quietas."""
        r = QRectF(x - d / 2, y - d / 2, d, d)
        poner_placa(p, r, _sombra_bola)
        gajos(p, x, y, d / 2, giro, (BLANCO, ROSA, BLANCO, NOCHE), n=8)
        p.setBrush(QColor(BLANCO))
        p.drawEllipse(QPointF(x, y), d * .10, d * .10)
        poner_placa(p, r, _luz_pelota)

    def interruptor(self, p, r, e):
        """Un canal por el que rueda una pelota; al otro lado, el canal se enciende."""
        v, h = lim(e.elegido), r.height()
        poner_placa(p, r.adjusted(0, h * .06, 0, -h * .06), _canal, mezcla(CANAL, SOL, paso(v, 8)).name(), h * .2)
        d = round(h * .94)
        x0, x1 = r.x() + d / 2, r.right() - d / 2
        self._rueda(p, x0 + (x1 - x0) * v, r.center().y() - h * .03 - h * .06 * e.encima, d, -(x1 - x0) * v / (d / 2) * 57.3 - 12)

    def deslizador(self, p, r, e, v):
        v, h = lim(v), min(26.0, r.height())
        d, y, a = round(h * .92), r.center().y(), h * .42
        x = r.x() + d / 2 + max(0.0, r.width() - d) * v
        poner_placa(p, QRectF(r.x(), y - a / 2, r.width(), a), _canal, CANAL, a * .3)
        self._tira(p, QRectF(r.x(), y - a / 2, max(a, x - r.x()), a))
        self._rueda(p, x, y - h * .05 * max(e.encima, e.pulsado), d, -(x - r.x()) / (d / 2) * 57.3)

    def _tira(self, p, r):
        """El tubo rosa que llena un canal: dos cabos redondos y el medio estirado, para que no haya que hincharlo en cada píxel."""
        h = r.height()
        if h < 5 or r.width() < h * 1.2:
            p.setPen(NADA)
            p.setBrush(QColor(ROSA))
            p.drawPath(ruta(r, h / 2))
            return
        w = max(math.ceil(h * 1.4), int(r.width()))
        poner_placa(p, QRectF(r.x(), r.y(), w, h), lisa if w > 170 else _tubo, *((_tubo,) if w > 170 else ()), ROSA)

    def campo(self, p, r, e):
        poner_placa(p, r, _campo, paso(e.foco))
        return Tinta(TINTA, 0.0, 1.0)

    def casilla(self, p, r, e):
        d, v = min(r.width(), r.height()), lim(e.elegido)
        poner_placa(p, QRectF(r.x(), r.y(), d, d), _casilla, paso(v), False)
        if v > .05:
            k, c = d * min(1.0, v * 1.15), r.topLeft() + QPointF(d / 2, d / 2)
            p.setBrush(SIN)
            p.setPen(QPen(QColor(TINTA), d * .15, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([c + QPointF(-k * .24, k * .02), c + QPointF(-k * .05, k * .20), c + QPointF(k * .26, -k * .18)])
            p.setPen(NADA)

    def redonda(self, p, r, e):
        d, v = min(r.width(), r.height()), lim(e.elegido)
        poner_placa(p, QRectF(r.x(), r.y(), d, d), _casilla, paso(v), True)
        if v > .05:
            p.setPen(NADA)
            p.setBrush(QColor(TINTA))
            p.drawEllipse(r.topLeft() + QPointF(d / 2, d / 2), d * .17 * v, d * .17 * v)

    def riel(self, p, r, e):
        poner_placa(p, r, _canal, '#DCE2FC', 2.5)
        return Tinta(self.texto2, 0.0, 1.0)

    def opcion(self, p, r, e):
        if e.elegido > .01:
            return self.isla_activa(p, r, e)
        if e.encima > .01:
            p.setPen(NADA)
            p.setBrush(color('#D3DBFF', e.encima))
            p.drawPath(pastilla(r, self.RADIO_BOTON))
        return Tinta(TINTA if e.activo else self.texto2)

    def barra(self, p, r, v):
        """Un canal que se va llenando con un tubo que se hincha."""
        if r.height() > r.width() * 1.5:                   # de pie (la de desplazarse): el mismo dibujo, girado
            p.save()
            p.translate(r.right(), r.y())
            p.rotate(90)
            self.barra(p, QRectF(0, 0, r.height(), r.width()), v)
            p.restore()
            return
        poner_placa(p, r, _canal, CANAL, r.height() * .3)
        if v > 0:
            self._tira(p, QRectF(r.x(), r.y(), max(r.height(), r.width() * v), r.height()))

    # ---- navegación (la isla, con el muelle, en fabrica_escena.py)
    def isla_activa(self, p, r, e):
        u, h = paso(e.encima), paso(e.pulsado)
        poner_placa(p, r, _boton, SOL, .7 * u, h, .42)
        return Tinta(TINTA, 0.0, -.5 - .5 * u + 2 * h)

    def pestana_activa(self, p, r, e):
        poner_placa(p, r, _boton, SOL, 0.0, 0.0, .36)
        return Tinta(TINTA, 0.0, -.5)

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        elegido = e.elegido > .5
        poner_placa(p, r, _figura, e.semilla % 3, SOL if elegido else NOCHE, round(1.5 * paso(e.encima, 3), 1))
        return Tinta(TINTA if elegido else '#FFFFFF', 0.0, -1.5 * paso(e.encima, 3))

    def separador(self, p, r):
        poner_placa(p, r, _soldadura)

    def adorno(self, p, r, e):
        d = round(min(34.0, r.height() * .12))
        if d >= 16:
            poner_placa(p, QRectF(r.right() - d - 16, r.y() + 14, d, d), _valvula)
