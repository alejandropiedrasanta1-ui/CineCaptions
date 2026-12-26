# CineCaptions · By Cinema Productions
# 1_codigo/pieles/fabrica_escena.py — v6.14: «Fábrica de palabras», las piezas del Escenario (flotador, cartas-cojín, pelota, teclas, tubo, letras globo) y los menús.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPen

from pieles.base import MARGEN, Piel, Tinta, color, lamina_de_titulo, mezcla, poner_placa
from pieles.fabrica_globos import BLANCO, NADA, NOCHE, ROSA, SIN, SOL, TINTA, circulo, destello, foco, gajos, infla, letras, luces, pastilla, paso, sombra
from pieles.fabrica_momentos import Momentos
from pieles.nueve import lisa
from pieles.silueta import gorda, sombra_de, tenida

AIRE = Piel.ESCENA_AIRE - MARGEN                           # lo que hay que ensanchar una placa para que quepan estas piezas
HUECO = .56                                                # el agujero del flotador, en partes de su radio


def dentro(r):
    return r.adjusted(AIRE, AIRE, -AIRE, -AIRE)


def _aro(r):
    s = circulo(r.center().x(), r.center().y(), r.width() / 2)
    s.addEllipse(r.center(), r.width() / 2 * HUECO, r.width() / 2 * HUECO)
    return s


def _suelo(p, r):
    r = dentro(r)
    sombra(p, _aro(r), r.width() * .045, r.width() * .035, .5)


def _luz_aro(p, r):
    r = dentro(r)
    c, q = r.center(), r.width() / 2
    luces(p, _aro(r), q * .235, c.x(), c.y(), q)
    m = q * .895                                           # el reflejo largo que recorre la goma por arriba, y su punto
    p.setBrush(SIN)
    for g, a in ((q * .060, .28), (q * .034, .95)):
        p.setPen(QPen(color('#FFFFFF', a), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(c.x() - m, c.y() - m, 2 * m, 2 * m), 127 * 16, 27 * 16)
        p.drawArc(QRectF(c.x() - m, c.y() - m, 2 * m, 2 * m), 119 * 16, 2 * 16)
        p.drawArc(QRectF(c.x() - m, c.y() - m, 2 * m, 2 * m), 322 * 16, 9 * 16)
    p.setPen(NADA)


def _carta(p, r, cara, sube, hx, hy, hw, hh):
    r = dentro(r)
    s = pastilla(r.adjusted(-.5 * sube, 0, .5 * sube, .4 * sube), 24)
    sombra(p, s, 7 + sube, 8 + sube, .48)
    infla(p, s, cara, 13)
    destello(p, r.x() + 17, r.y() + 4.4, 20, 3.4)
    q = QRectF(r.x() + hx, r.y() + hy, hw, hh)                             # la ventana, hundida en la goma
    p.setPen(NADA)
    for d, tono in ((2.6, color('#FFFFFF', .9)), (1.6, mezcla(cara, '#101A5C', .42))):
        p.setBrush(tono)
        p.drawPath(pastilla(q.adjusted(-d, -d + (.8 if d > 2 else 0), d, d), 14 + d))


def _tubo_grande(p, r, radio):
    s = pastilla(r, radio)
    sombra(p, s, 5, 7, .45)
    infla(p, s, NOCHE, min(radio, r.height() / 2) * .62, luces=.62)
    destello(p, r.x() + radio * .62, r.y() + r.height() * .13, 18, max(2.6, min(4.0, r.height() * .06)), .85)              # (dentro de nueve.ESQUINA)


def _tecla(p, r, cara, sube, hunde, activa):
    c, q = r.center() - QPointF(0, sube - 2 * hunde), r.width() / 2 * (1 + .02 * sube)
    s = circulo(c.x(), c.y(), q * (1 + .03 * hunde), q * (1 - .05 * hunde))
    if not activa:
        p.setPen(NADA)
        p.setBrush(QColor('#BBC5EE'))
        p.drawPath(s)
        return
    sombra(p, s, (q * .17 + sube) * (1 - .6 * hunde), q * .24, .5)
    infla(p, s, cara, q * .74)
    destello(p, c.x() - q * .55, c.y() - q * .56, q * .24, q * .17, .95, -36)


def _tapa(p, r, tono):
    """El centro de la pelota: un globo amarillo donde va el texto."""
    r = dentro(r)
    c, q = r.center(), r.width() / 2
    s = circulo(c.x(), c.y(), q)
    sombra(p, s, q * .06, q * .10, .42)
    infla(p, s, tono, q * .55)
    p.setBrush(SIN)
    p.setPen(QPen(color('#FFFFFF', .95), q * .065, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    m = q * .82
    p.drawArc(QRectF(c.x() - m, c.y() - m, 2 * m, 2 * m), 126 * 16, 30 * 16)
    p.drawArc(QRectF(c.x() - m, c.y() - m, 2 * m, 2 * m), 113 * 16, 2 * 16)
    p.setPen(NADA)


def _luz_bola(p, r):
    r = dentro(r)
    c, q = r.center(), r.width() / 2
    luces(p, circulo(c.x(), c.y(), q), q * .42, c.x(), c.y(), q)


def _sombra_bola(p, r):
    r = dentro(r)
    sombra(p, circulo(r.center().x(), r.center().y(), r.width() / 2), r.width() * .07, r.width() * .07, .5)


def _visto(p, r):
    """La chapa de «este es el tuyo»: un globito rosa con el visto."""
    c, q = r.center(), r.width() / 2
    s = circulo(c.x(), c.y(), q)
    sombra(p, s, 2.5, 3.5, .5)
    infla(p, s, NOCHE, q * .7, luces=.6)
    p.setBrush(SIN)
    p.setPen(QPen(QColor('#FFFFFF'), q * .27, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline([c + QPointF(-q * .42, q * .04), c + QPointF(-q * .1, q * .36), c + QPointF(q * .44, -q * .30)])
    p.setPen(NADA)


def _titulo(p, r, texto, letra, cabe=None):
    """Las letras globo del GO, cada una con su bamboleo, encima de una goma oscura que sigue su silueta: se leen sobre cualquier video."""
    cabe = cabe or dentro(r).width()
    f = QFont()
    f.fromString(letra)
    todas = letras(texto, f)
    ancho = max(s.boundingRect().right() for s, _ in todas) - min(s.boundingRect().x() for s, _ in todas)
    if ancho > cabe + 30:
        f.setPixelSize(max(12, int(f.pixelSize() * (cabe + 30) / ancho)))
        todas = letras(texto, f)
    t, b = f.pixelSize(), QRectF()
    for s, _ in todas:
        b = b.united(s.boundingRect())
    b = b.adjusted(-t * .2, -t * .2, t * .2, t * .2)
    dpr, a, finas = p.device().devicePixelRatioF(), b.topLeft(), [s for s, _ in letras(texto, f, gordas=False)]
    im, goma = gorda(finas, b, dpr, t * .031, NOCHE), gorda(finas, b, dpr, t * .135, NOCHE)
    p.translate(r.center())
    sombra_de(p, b, goma, color('#050A3A', .55), t * .08, t * .08)
    for d, tono in ((QPointF(0, t * .022), '#101C78'), (QPointF(-t * .008, -t * .014), '#7F92F5'), (QPointF(0, 0), NOCHE)):       # la goma de debajo: su canto, su luz y su cara
        p.drawImage(a + d, tenida(goma, tono))
    sombra_de(p, b, im, color('#050A3A', .6), t * .045, t * .05)
    for s, _ in todas:
        infla(p, s, BLANCO, t * .15)
        foco(p, s, t)


class Escena(Momentos):
    MUEVE = ()
    TITULO_BAJA = 0.80                                     # (la cola de la «j», con su goma y su sombra)

    def pedestal(self, p, r, e):
        """El flotador: la goma a rayas blancas y rosas da la vuelta muy despacio; las luces y la sombra se quedan quietas."""
        grande, c, q = r.adjusted(-AIRE, -AIRE, AIRE, AIRE), r.center(), r.width() / 2
        poner_placa(p, grande, _suelo)
        gajos(p, c.x(), c.y(), q, 8 + e.t * 1.6, (BLANCO, ROSA), q * HUECO, 12)
        a = math.radians(-(8 + e.t * 1.6) - 105)           # la válvula, que va con la goma
        poner_placa(p, QRectF(c.x() + math.cos(a) * q * .78 - q * .055, c.y() + math.sin(a) * q * .78 - q * .055, q * .11, q * .11), _pitorro)
        poner_placa(p, grande, _luz_aro)

    def carta(self, p, r, e):
        """Un cojín con su ventana; se alternan el blanco y el rosa, y el elegido es amarillo."""
        h, sube = self.hueco_carta(r), 3.0 * paso(e.encima * (1 - e.pulsado), 3)
        cara = SOL if e.elegido > .5 else (BLANCO, ROSA)[e.semilla % 2]
        poner_placa(p, r.adjusted(-AIRE, -AIRE, AIRE, AIRE), _carta, cara, round(sube, 1), round(h.x() - r.x(), 1), round(h.y() - r.y(), 1), round(h.width(), 1), round(h.height(), 1))
        if e.elegido > .3:
            d = round(28 * min(1.0, e.elegido))
            poner_placa(p, QRectF(r.right() - d * .72, r.y() - d * .28, d, d), _visto)
        return Tinta(TINTA)

    AIRE_NOMBRE = (4, 5, 3)                                            # (el marco de la foto, encima)

    def hueco_carta(self, r):
        m = max(8.0, r.width() * .085)
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(25.0, r.height() * .13))

    def cupula(self, p, r, e, lineas, fuente):
        """Una pelota de playa: los gajos giran (y más con el ratón encima) alrededor de la tapa amarilla con el texto. Al pulsar se aplasta."""
        d, c = min(r.width(), r.height()), r.center()
        h = e.pulsado
        p.save()
        p.translate(c.x(), c.y() + d * .03 * h)
        p.scale(1 + .03 * h + .015 * e.encima, 1 - .06 * h + .015 * e.encima)
        b = QRectF(-d / 2, -d / 2, d, d)
        g = b.adjusted(-AIRE, -AIRE, AIRE, AIRE)
        poner_placa(p, g, _sombra_bola)
        otros = (ROSA, NOCHE) if e.activo else ('#CDD4F2', '#AEB9E6')
        gajos(p, 0, 0, d / 2, 12 + e.t * 5 * e.activo + 40 * e.encima, (BLANCO, otros[0], BLANCO, otros[1]), n=12)
        poner_placa(p, g, _luz_bola)
        t = QRectF(-d * .36, -d * .36, d * .72, d * .72)
        poner_placa(p, t.adjusted(-AIRE, -AIRE, AIRE, AIRE), _tapa, SOL if e.activo else '#D9DFF8')
        f = QFont(fuente)
        fm = QFontMetricsF(f)
        ancho = max(1.0, *(fm.horizontalAdvance(x) for x in lineas))
        f.setPixelSize(max(8, int(min(1.0, d * (.56 if len(lineas) < 3 else .5) / ancho) * f.pixelSize())))
        fila = f.pixelSize() * 1.02
        p.setFont(f)
        p.setPen(QColor(TINTA if e.activo else '#545E92'))
        for i, x in enumerate(lineas):
            p.drawText(QRectF(-d / 2, d * .015 + (i - (len(lineas) - 1) / 2) * fila - fila, d, 2 * fila), Qt.AlignmentFlag.AlignCenter, x)
        p.setPen(NADA)
        if e.elegido > .3:
            poner_placa(p, QRectF(d * .27, -d * .47, d * .19, d * .19), _visto)
        p.restore()

    def tecla(self, p, r, e):
        u, h, v = paso(e.encima * (1 - e.pulsado), 3), paso(e.pulsado, 3), e.elegido > .5
        sube = 2.0 * u + (1.5 if v else 0.0)
        poner_placa(p, r, _tecla, SOL if v else BLANCO, round(sube, 1), h, e.activo)
        return Tinta(TINTA if v else NOCHE if e.activo else '#5A66A0', 0.0, 2 * h - sube)

    def muelle(self, p, r, e):
        poner_placa(p, r, lisa, _tubo_grande, min(r.height() / 2, 44.0))
        return Tinta('#FFFFFF')

    def isla(self, p, r, e):
        poner_placa(p, r, lisa, _tubo_grande, r.height() / 2)
        return Tinta('#FFFFFF')

    def titulo(self, p, r, texto, fuente, e):
        poner_placa(p, lamina_de_titulo(r, self.TITULO_BAJA), _titulo, texto, fuente.toString(), round(r.width()))


def _pitorro(p, r):
    c, q = r.center(), r.width() / 2
    s = circulo(c.x(), c.y(), q)
    sombra(p, s, 1.5, 2.5, .4)
    infla(p, s, BLANCO, q * .5)
    infla(p, circulo(c.x(), c.y(), q * .52), NOCHE, q * .3, luces=.6)
