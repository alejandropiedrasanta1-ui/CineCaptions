# CineCaptions · By Cinema Productions
# 1_codigo/pieles/plano_escena.py — v6.14: «Plano», las piezas del Escenario: la cúpula del GO de pedestal, cartas, teclas redondas, muelle y la palabra gigante.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen, QTransform

from pieles.base import MARGEN, Piel, Tinta, color, lamina_de_titulo, mezcla, poner_placa, ruta
from pieles.plano_momentos import AZUL, BLANCO, CANTO, NADA, NARANJA, SIN, TINTA, Momentos, canteada, lim, muelle
from pieles.silueta import gorda, tenida

VIVO = '#EE4C24'                                           # el rojo de la cúpula del GO: solo donde la letra es grande o no hay letra
AIRE = Piel.ESCENA_AIRE - MARGEN                           # lo que hay que ensanchar una placa para que quepan las piezas del escenario


def _disco(p, c, d, cara, canto, alto):
    """Un disco grueso visto de frente: la cara y su canto, barrido hacia abajo."""
    p.setPen(NADA)
    p.setBrush(QColor(canto))
    p.drawEllipse(c + QPointF(0, alto), d / 2, d / 2)
    p.drawRect(QRectF(c.x() - d / 2, c.y(), d, alto))
    p.setBrush(QColor(cara))
    p.drawEllipse(c, d / 2, d / 2)


def _arco(p, c, q, grosor, tono):
    """El brillo del GO a lo grande: el arco y su punto, arriba a la izquierda."""
    p.setBrush(SIN)
    p.setPen(QPen(QColor(tono), grosor, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    caja = QRectF(c.x() - q, c.y() - q, 2 * q, 2 * q)
    p.drawArc(caja, 124 * 16, 32 * 16)
    p.drawArc(caja, 113 * 16, 3 * 16)
    p.setPen(NADA)


def _pedestal(p, r):
    r = r.adjusted(AIRE, AIRE, -AIRE, -AIRE)
    d, c = r.width(), r.center() - QPointF(0, r.width() * .02)
    p.setPen(NADA)
    p.setBrush(color(TINTA, .13))
    p.drawEllipse(c + QPointF(d * .018, d * .075), d * .5, d * .5)
    _disco(p, c, d, BLANCO, '#B9C5EE', d * .05)
    p.setBrush(QColor('#DCE4F8'))                          # el escalón de la base, donde encaja la cúpula
    p.drawEllipse(c + QPointF(0, d * .004), d * .438, d * .438)
    _disco(p, c - QPointF(0, d * .018), d * .845, VIVO, '#A82A0C', d * .045)
    _arco(p, c - QPointF(0, d * .018), d * .375, d * .017, '#FFB49E')


def _titulo(p, r, texto, letra, cabe=None):
    """La palabra: blanca, con un contorno de tinta tan grueso como un bloque y su canto. Un pelín torcida, como un sello."""
    cabe = cabe or r.width() - 2 * AIRE
    f = QFont()
    f.fromString(letra)
    s = QPainterPath()
    s.setFillRule(Qt.FillRule.WindingFill)                 # (las letras variables se pisan a sí mismas)
    fm = QFontMetricsF(f)
    s.addText(QPointF(-fm.horizontalAdvance(texto) / 2, fm.capHeight() / 2), f, texto)
    z = min(1.0, (cabe + 40) / max(1.0, s.boundingRect().width()))
    s = (QTransform().rotate(-2.2) * QTransform.fromScale(z, z)).map(s)
    t = f.pixelSize() * z
    b = s.boundingRect().adjusted(-t * .2, -t * .2, t * .2, t * .24)
    dpr, a = p.device().devicePixelRatioF(), b.topLeft()
    im, bloque = gorda([s], b, dpr, 0, BLANCO), gorda([s], b, dpr, t * .118, TINTA)
    p.translate(r.center())
    canto = tenida(bloque, CANTO[TINTA])
    for dy in (.085, .055, .028):
        p.drawImage(a + QPointF(0, t * dy), canto)
    p.drawImage(a, bloque)
    p.drawImage(a + QPointF(0, t * .035), tenida(im, '#AFBDEB'))
    p.drawImage(a, im)


class Escena(Momentos):
    TITULO_BAJA = 0.64                                     # (la palabra va torcida: un lado baja más)

    def _visto(self, p, c, d):
        """La chapa de «este es el tuyo», en la esquina."""
        p.setPen(NADA)
        for q, k in ((d, BLANCO), (d - 2.2, AZUL)):
            p.setBrush(QColor(k))
            p.drawEllipse(c, q, q)
        d -= 1.5
        p.setBrush(SIN)
        p.setPen(QPen(QColor(BLANCO), d * .27, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolyline([c + QPointF(-d * .42, d * .04), c + QPointF(-d * .1, d * .36), c + QPointF(d * .44, -d * .3)])
        p.setPen(NADA)

    def pedestal(self, p, r, e):
        """La cúpula del GO, sin letras, en su base blanca; por el borde de la base corren despacio unas luces de feria."""
        poner_placa(p, r.adjusted(-AIRE, -AIRE, AIRE, AIRE), _pedestal)
        d, c, n = r.width(), r.center() - QPointF(0, r.width() * .02), 40
        p.setPen(NADA)
        for i in range(n):
            a = i * math.tau / n
            v = max(0.0, 1 - ((e.t * 1.6 - i) % (n / 4)) / 4.0)                         # cuatro estelas dando la vuelta
            p.setBrush(mezcla('#CBD6F5', AZUL, v))
            p.drawEllipse(c + QPointF(math.cos(a), math.sin(a)) * d * .469, d * (.0075 + .0035 * v), d * (.0075 + .0035 * v))

    def carta(self, p, r, e):
        """Una opción flotando: aquí sí se alternan el blanco y el azul (así la eligió el usuario). La elegida, roja entera."""
        azul, v = e.semilla % 2 == 0, lim(e.elegido)
        cara, canto = mezcla(AZUL if azul else BLANCO, NARANJA, v), mezcla(CANTO[AZUL] if azul else '#BAC6EF', CANTO[NARANJA], v)
        g = 9.0 + 4.0 * e.encima * (1 - e.pulsado) + 2.0 * v - 6.0 * e.pulsado                # (la cara no se mueve, que la imagen la pone la página: crece el canto)
        radio = min(20.0, r.width() * .16)
        p.setPen(NADA)
        p.setBrush(color(TINTA, .13))
        p.drawPath(ruta(QRectF(r.x() + 4, r.bottom() - 3 * radio, r.width(), 3 * radio + g + 5), radio))
        canteada(p, r.adjusted(0, 0, 0, g), radio, cara, canto, g)
        if v > .02:
            self._visto(p, QPointF(r.right() - 6, r.y() + 6), 14 * min(1.0, muelle(v * 1.1)))
        return Tinta(BLANCO if azul or v > .5 else TINTA)

    def hueco_carta(self, r):
        m = max(5.0, r.width() * .06)
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(24.0, r.height() * .14))

    def cupula(self, p, r, e, lineas, fuente):
        """El hermano pequeño del GO. Puesto: la base se vuelve azul y lleva la chapa."""
        d, v = min(r.width(), r.height()), lim(e.elegido)
        c, alto, h = r.center() - QPointF(0, d * .035), d * .075, e.pulsado * .8 - .25 * e.encima * (1 - e.pulsado)
        p.setPen(NADA)
        p.setBrush(color(TINTA, .16))
        p.drawEllipse(c + QPointF(d * .02, d * .115), d * .5, d * .5)
        _disco(p, c, d, mezcla(BLANCO, AZUL, v), mezcla('#B9C5EE', CANTO[AZUL], v), d * .065)
        grande = fuente.pixelSize() >= 24
        x = c - QPointF(0, d * .035 - alto * h)
        _disco(p, x, d * .82, VIVO if grande and e.activo else NARANJA if e.activo else '#737DA6', '#A82A0C' if e.activo else '#535C82', alto * (1 - h))
        _arco(p, x, d * .345, max(2.0, d * .026), '#FFB49E' if e.activo else '#A9B1D0')
        f = QFont(fuente)
        fm = QFontMetricsF(f)
        ancho = max(1.0, *(fm.horizontalAdvance(t) for t in lineas))
        f.setPixelSize(max(8, int(min(1.0, d * (.66 if len(lineas) < 3 else .6) / ancho) * f.pixelSize())))
        fila = f.pixelSize() * .98
        p.setFont(f)
        p.setPen(QColor(BLANCO))
        for i, t in enumerate(lineas):
            p.drawText(QRectF(r.x(), x.y() + (i - (len(lineas) - 1) / 2) * fila - fila, r.width(), 2 * fila), Qt.AlignmentFlag.AlignCenter, t)
        p.setPen(NADA)
        if v > .02:
            self._visto(p, c + QPointF(d * .36, -d * .36), d * .085 * v)

    def tecla(self, p, r, e):
        """Una tecla redonda: blanca; la elegida, roja y más alta, con su brillo."""
        d, v = min(r.width(), r.height()), lim(e.elegido)
        g = d * .11
        y = g * (.85 * e.pulsado - .45 * e.encima * (1 - e.pulsado) - .25 * v)
        c = r.center() + QPointF(0, y)
        p.setPen(NADA)
        p.setBrush(color(TINTA, .15))
        p.drawEllipse(r.center() + QPointF(d * .03, g * 1.45), d / 2, d / 2)
        _disco(p, c, d, mezcla(BLANCO, NARANJA, v) if e.activo else '#D9DFF1', mezcla('#A3B2E6', CANTO[NARANJA], v) if e.activo else '#D9DFF1', g - y)
        if v > .5:
            _arco(p, c, d * .40, max(1.8, d * .04), '#FFB59E')
        return Tinta(BLANCO if v > .5 else TINTA if e.activo else '#5A628A', 0.0, y)

    def muelle(self, p, r, e):
        g, radio = max(4.0, min(10.0, r.height() * .11)), min(r.height() / 2, 40.0)
        p.setPen(NADA)
        p.setBrush(color(TINTA, .14))
        p.drawPath(ruta(r.adjusted(4, 10, 4, 7), radio))
        f = canteada(p, r, radio, TINTA, CANTO[TINTA], g)
        return Tinta(BLANCO, 0.0, f.center().y() - r.center().y())

    def titulo(self, p, r, texto, fuente, e):
        poner_placa(p, lamina_de_titulo(r, self.TITULO_BAJA), _titulo, texto, fuente.toString(), round(r.width()))
