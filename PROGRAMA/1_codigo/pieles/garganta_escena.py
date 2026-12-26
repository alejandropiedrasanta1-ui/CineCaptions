# CineCaptions · By Cinema Productions
# 1_codigo/pieles/garganta_escena.py — v6.14: «Garganta», las piezas del Escenario (pedestal, cartas, cúpula, teclas, muelle, palabra gigante) y los menús.
import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QImage, QImageReader, QPainter, QPainterPath, QPen, QTransform

from pieles.base import MARGEN, Piel, Tinta, color, lamina_de_titulo, mezcla, poner_placa
from pieles.garganta_momentos import CREMA, FILO, FUEGO, GRANA, HUESO, MELO, NADA, ROJO, VINO, Momentos, avion, capa, corte, lim, papel, sombra, visto
from pieles.nueve import alargada
from pieles.silueta import gorda, sombra_de, tenida

TINTA = '#38100F'
AIRE = Piel.ESCENA_AIRE - MARGEN                           # lo que hay que ensanchar una placa para que quepan estas piezas


def paso(x, n=6):
    return round(lim(x) * n) / n


def dentro(r):
    return r.adjusted(AIRE, AIRE, -AIRE, -AIRE)


def _hojas(p, c, q, hojas, blanda, alfa=.5, semilla=0, luz=HUESO):
    """El túnel con sombras de verdad: primero la luz del fondo y, encima, cada hoja con su agujero, de la más honda a la de delante."""
    p.setPen(NADA)
    p.setBrush(QColor(luz))
    p.drawEllipse(c, q * .97, q * .97)
    for i, (k, tono) in enumerate(hojas):
        s = capa(semilla + i, c.x(), c.y(), q * k, q * k, i * 23, .05)
        fuera = q * (1 if i == len(hojas) - 1 else .975)
        s.addPath(capa(semilla + 9, c.x(), c.y(), fuera, fuera, 0, .03))
        sombra(p, s, blanda * .75, blanda, alfa)
        papel(p, s, tono, 0, FILO if tono != MELO else '#FFF3E2', max(1.2, q * .011))


CAPAS_PEDESTAL = ((.50, CREMA), (.585, MELO), (.67, '#D3694A'), (.755, FUEGO), (.84, ROJO), (.925, GRANA))


def hornear(destino, lado=1128):
    """El túnel del pedestal, a un JPG (2_recursos/pieles/garganta_tunel.jpg): dibujarlo costaba de 30 a 80 ms. Repetirlo si cambia el papel, los colores o las capas."""
    im = QImage(lado, lado, QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(lado / 564)
    im.fill(QColor(GRANA))
    p = QPainter(im)
    p.setRenderHints(p.RenderHint.Antialiasing | p.RenderHint.SmoothPixmapTransform)
    _hojas(p, QPointF(282, 282), 282.0, CAPAS_PEDESTAL, 11.8, .55)
    p.end()
    return im.convertToFormat(QImage.Format.Format_RGB32).save(str(destino), 'JPG', 88)


def _tunel_horneado(lado):
    """El JPG, ya del tamaño que toca (el decodificador lo achica él). None si no está."""
    from sfx_rules import base_recursos
    f = QImageReader(str(base_recursos() / 'pieles' / 'garganta_tunel.jpg'))
    f.setScaledSize(QSize(lado, lado))
    im = f.read()
    return None if im.isNull() else im


def _pedestal(p, r):
    r = dentro(r)
    c, q = r.center(), r.width() / 2
    s = capa(9, c.x(), c.y(), q, q, 0, .03)
    sombra(p, s, q * .07, 22, .6)
    d = p.device().devicePixelRatioF()
    im = _tunel_horneado(round(r.width() * d))
    if im is None:
        return _hojas(p, c, q, CAPAS_PEDESTAL, q * .042, .55)
    b = QBrush(im)
    b.setTransform(QTransform.fromTranslate(r.x() * d, r.y() * d) * QTransform.fromScale(1 / d, 1 / d))
    p.setPen(NADA)
    p.setBrush(b)
    p.drawPath(s)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(FILO), max(1.2, q * .009)))
    p.drawPath(s)
    p.setPen(NADA)


def _cupula(p, r, abre, elegida, activa):
    r = dentro(r)
    c, q = r.center(), r.width() / 2
    sombra(p, capa(9, c.x(), c.y(), q, q, 0, .03), q * .09, 9, .55)
    a = 1 + .045 * abre
    tonos = ('#E3C9B6', '#C9A48F', '#B58D7A', '#A07A6A') if not activa else (MELO, FUEGO, ROJO, FUEGO if elegida else GRANA)          # (apagada: el papel, sin tinta)
    _hojas(p, c, q, tuple(zip((.70 * a, .775 * a, .85 * a, .93), tonos)), max(3.0, q * .045), .5, 3)


def _carta(p, r, semilla, sube, elegida, hx, hy, hw, hh):
    r = dentro(r)
    s = corte(r, 17, semilla, 1.7, .9)
    for i, (c, k) in enumerate(((GRANA, 9.5), (FUEGO, 5.6)) if elegida else ((GRANA, 2.2 + .5 * sube),)):
        t = corte(r.adjusted(0, 1 if elegida else 3, 0, 1 if elegida else 5 + .6 * sube), 17, semilla + 5 + i, 2.0, .9, k * (elegida or 1))
        if not i:
            sombra(p, t, 7 + .5 * sube, 10, .62)
        papel(p, t, c, 1.4, FILO, 1.2)
    sombra(p, s, 3 + 1.2 * sube, 5 + sube, .34)
    papel(p, s, CREMA, 1.8, '#FFFFFF', 1.2)
    h = corte(QRectF(r.x() + hx, r.y() + hy, hw, hh), 12, semilla + 3, .8, .9, 2.4)                              # el labio de la ventana donde va la imagen
    p.setPen(NADA)
    for d, tono in ((1.2, '#FFFFFF'), (0, mezcla(CREMA, VINO, .55))):
        p.setBrush(QColor(tono))
        p.drawPath(h.translated(0, d))


def _tecla(p, r, semilla, sube, hunde, elegida, activa):
    c, q = r.center(), r.width() / 2
    if elegida:
        t = capa(semilla + 4, c.x(), c.y() + 1, q + 4 * elegida, q + 4 * elegida, 0, .035)
        sombra(p, t, 3, 5, .5)
        papel(p, t, HUESO, 1.4, '#FFFFFF', 1.0)
    s = capa(semilla, c.x(), c.y() - sube + 1.5 * hunde, q, q, 0, .028)
    if activa:
        sombra(p, s, (3 + sube) * (1 - .7 * hunde), 5 + .5 * sube, .5)
    papel(p, s, (FUEGO if elegida > .5 else CREMA) if activa else '#D8BBA8', 1.8 * (1 - .6 * hunde) if activa else 0, FILO if elegida > .5 else '#FFFFFF', 1.2 if activa else 0)


def _barra(p, r, semilla, radio):
    """Un menú: una tira granate con otra clara asomando por debajo."""
    t = corte(r.adjusted(0, 2, 0, 3), radio, semilla + 2, 2.0, 1.1, 2.0)
    sombra(p, t, 2.4, 4.4, .62)
    papel(p, t, MELO, 1.4, '#FFF3E2', 1.1)
    s = corte(r, radio, semilla, 1.5, 1.1)
    sombra(p, s, 1.8, 3.5, .42)
    papel(p, s, GRANA, 1.5, FILO, 1.2)


def _titulo(p, r, texto, letra, cabe=None):
    """La palabra recortada en papel, sobre dos hojas más que siguen su silueta: se lee encima de cualquier video."""
    cabe = cabe or dentro(r).width()
    f = QFont()
    f.fromString(letra)
    s, fm = QPainterPath(), QFontMetricsF(f)
    s.setFillRule(Qt.FillRule.WindingFill)                 # (las letras variables se pisan a sí mismas)
    s.addText(QPointF(-fm.horizontalAdvance(texto) / 2, fm.capHeight() / 2), f, texto)
    z = min(1.0, (cabe + 40) / max(1.0, s.boundingRect().width()))
    s = (QTransform.fromScale(z, z) * QTransform.fromTranslate(r.center().x(), r.center().y())).map(s)
    t = f.pixelSize() * z
    b = s.boundingRect().adjusted(-t * .3, -t * .3, t * .3, t * .3)
    dpr, a = p.device().devicePixelRatioF(), b.topLeft()
    im = gorda([s], b, dpr, 0, HUESO)
    for ancho, tono in ((.18, GRANA), (.10, FUEGO)):
        hoja = gorda([s], b, dpr, t * ancho, tono)
        sombra_de(p, b, hoja, color('#1C0407', .55), t * .05, t * .065)
        filo = tenida(hoja, FILO)                         # el filo encendido: la misma silueta, corrida a un lado y a otro
        for dx, dy in ((-1.1, -.8), (1.1, -.8), (-1.1, .9), (1.1, .9)):
            p.drawImage(a + QPointF(dx, dy), filo)
        p.drawImage(a, hoja)
    sombra_de(p, b, im, color('#1C0407', .6), t * .045, t * .05)
    p.drawImage(a + QPointF(0, t * .022), tenida(im, '#D9A27E'))
    p.drawImage(a, im)


class Escena(Momentos):
    TITULO_BAJA = 0.72                                     # (las hojas de papel de debajo, con su sombra)

    def pedestal(self, p, r, e):
        """El cañón del GO, sin letras, con la luz al fondo; un avión de papel da la vuelta por el borde muy despacio."""
        poner_placa(p, r.adjusted(-AIRE, -AIRE, AIRE, AIRE), _pedestal)
        q, a = r.width() / 2, e.t * .11 - 2.5
        x, y = r.center().x() + math.cos(a) * q * .86, r.center().y() + math.sin(a) * q * .86
        avion(p, x, y, q * .0042, math.degrees(a) + 90, sombra=q * .05)

    def carta(self, p, r, e):
        h, sube = self.hueco_carta(r), 4.0 * paso(e.encima * (1 - e.pulsado), 4)
        poner_placa(p, r.adjusted(-AIRE, -AIRE, AIRE, AIRE), _carta, e.semilla % 7, sube, paso(e.elegido, 4), round(h.x() - r.x(), 1), round(h.y() - r.y(), 1), round(h.width(), 1), round(h.height(), 1))
        if e.elegido > .3:
            self._ficha(p, QPointF(r.right() - 7, r.y() + 7), 13 * e.elegido)
        return Tinta(TINTA, 0.0, 0.0)

    def _ficha(self, p, c, q):
        """El redondel del «este es el tuyo»."""
        p.setPen(NADA)
        for dy, k, tono in ((2, 1, color('#1C0407', .3)), (0, 1, QColor(HUESO)), (0, .82, QColor(GRANA))):
            p.setBrush(tono)
            p.drawPath(capa(2, c.x(), c.y() + dy, q * k, q * k))
        p.setBrush(QColor(HUESO))
        p.drawPath(QTransform(q * .72, 0, 0, q * .72, c.x(), c.y()).map(visto()))

    AIRE_NOMBRE = (5, 5, 2)                                            # (el marco de la foto, encima)

    def hueco_carta(self, r):
        m = max(7.0, r.width() * .07)
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(24.0, r.height() * .13))

    def cupula(self, p, r, e, lineas, fuente):
        """El GO en pequeño: el túnel con la luz al fondo y las letras oscuras sobre ella. Con el ratón, el túnel se abre."""
        poner_placa(p, r.adjusted(-AIRE, -AIRE, AIRE, AIRE), _cupula, paso(e.encima) - 1.6 * paso(e.pulsado), e.elegido > .5, e.activo)
        d = min(r.width(), r.height())
        f = QFont(fuente)
        fm = QFontMetricsF(f)
        ancho = max(1.0, *(fm.horizontalAdvance(t) for t in lineas))
        f.setPixelSize(max(8, int(min(1.0, d * (.56 if len(lineas) < 3 else .5) / ancho) * f.pixelSize())))
        fila = f.pixelSize() * .98
        p.setFont(f)
        p.setPen(QColor(TINTA if e.activo else '#74403A'))
        for i, t in enumerate(lineas):
            p.drawText(QRectF(r.x(), r.center().y() + (i - (len(lineas) - 1) / 2) * fila - fila, r.width(), 2 * fila), Qt.AlignmentFlag.AlignCenter, t)
        p.setPen(NADA)
        if e.elegido > .3:
            self._ficha(p, r.center() + QPointF(d * .36, -d * .36), d * .085 * e.elegido)

    def tecla(self, p, r, e):
        u, h, v = paso(e.encima * (1 - e.pulsado)), paso(e.pulsado), paso(e.elegido)
        poner_placa(p, r, _tecla, e.semilla % 6, 2.5 * u + v, h, v, e.activo)
        return Tinta((HUESO if v > .5 else ROJO) if e.activo else '#74403A', 0.0, 1.5 * h - 2.5 * u - v)

    def muelle(self, p, r, e):
        poner_placa(p, r, alargada, _barra, 3, min(r.height() * .46, 34.0))
        return Tinta(HUESO)

    def isla(self, p, r, e):
        poner_placa(p, r, alargada, _barra, e.semilla % 3, r.height() * .46)
        return Tinta(HUESO)

    def titulo(self, p, r, texto, fuente, e):
        poner_placa(p, lamina_de_titulo(r, self.TITULO_BAJA), _titulo, texto, fuente.toString(), round(r.width()))
