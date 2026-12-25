# CineCaptions · By Cinema Productions
# 1_codigo/pieles/garganta.py — v6.14: la piel de «Garganta»: todo está recortado a mano en papel y apilado por capas, como el túnel del GO. Ver base.py.
"""
Una pieza es una HOJA (garganta_momentos.papel): borde ondulado irregular, fibra, su grosor y una sombra de verdad sobre lo de debajo. Pasar el ratón la levanta, pulsar la
aplasta. Lo elegido abre más capas por detrás. Lo que se rellena o se escribe (campo, interruptor, barra) es lo contrario: un HUECO por el que se ve la capa de abajo.
Tres colores por página (el usuario, 2026-12-24): CREMA las superficies, GRANATE lo que asoma por debajo y los menús, y FUEGO solo lo elegido y el botón principal. `semilla`
cambia el corte del borde, nunca el color. Con sombra y fibra cada hoja es cara: se pinta una vez por tamaño y estado (a pasos de 1/6) con `placa()`.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF, QTransform

from pieles.base import Tinta, color, mezcla, poner_placa, ruta
from pieles.garganta_escena import TINTA, Escena, paso
from pieles.garganta_momentos import CREMA, FILO, FUEGO, GRANA, HUESO, MELO, NADA, ROJO, SIN, TERRA, VINO, capa, corte, hueco, lim, papel, sombra, tunel, visto
from pieles.nueve import alargada

TINTA2 = '#74403A'
MASA, SANGRE, RANURA = '#EFCDB0', '#8C1029', '#CFA58C'     # el papel de las teclas neutras, el del peligro y el fondo de una ranura vacía


def _tarjeta(p, r, semilla, sube, elegida, dentro, ficha):
    amp, radio, onda = (1.5, 15, .8) if ficha else (2.2, 20, 1.15)
    if dentro:                                             # pegada sobre otra hoja: fina, más clara, sin nada por detrás
        amp, radio, onda = 1.2, 13, .8
    s = corte(r.translated(0, -sube), radio, semilla, amp, onda)
    if elegida > 0:                                        # se abren dos hojas más, cada una mayor, con su filo encendido
        for i, (c, k) in enumerate(((GRANA, 8.4), (FUEGO, 5.0))):
            t = corte(r.adjusted(0, 0, 0, 1), radio, semilla + 5 + i, amp + .4, onda, k * elegida)
            sombra(p, t, 1.4, 3.2, .42)
            papel(p, t, c, 1.2, FILO, 1.3)
    elif not dentro:
        t = corte(r.adjusted(1, 2, 1, 4.5), radio, semilla + 5, amp + .6, onda, 1.6)
        sombra(p, t, 2.2, 4.4, .78)
        papel(p, t, GRANA, 1.2, FILO, 1.1)
    if dentro:
        sombra(p, s, 1.4 + .6 * sube, 3.2, .20)
        papel(p, s, HUESO, 1.0, '#FFFFFF', .9)
    else:
        sombra(p, s, 2.5 + 1.6 * sube, 4.5 + sube, .34)
        papel(p, s, CREMA, 1.6, '#FFFFFF', 1.1)


def _zigzag(r):
    """El peligro va cortado con tijeras de zigzag: se nota aunque no se vea el rojo."""
    n, a = max(2, round(r.height() / 5.4)), 3.2
    pts = [QPointF(r.right() - (a if i % 2 else 0), r.y() + r.height() * i / (2 * n)) for i in range(n * 2 + 1)]
    pts += [QPointF(r.x() + (a if i % 2 else 0), r.bottom() - r.height() * i / (2 * n)) for i in range(n * 2 + 1)]
    s = QPainterPath()
    s.addPolygon(QPolygonF(pts))
    s.closeSubpath()
    return s


def _boton(p, r, cara, detras, semilla, sube, hunde, dientes):
    b = r.adjusted(1, 1 - sube + 2 * hunde, -1, -2 - sube + 2 * hunde)
    onda, radio = max(.6, min(1.0, r.height() / 44)), min(12.0, b.height() * .34)
    s = _zigzag(b) if dientes else corte(b, radio, semilla, 1.1, onda)
    if detras:                                             # el principal lleva otra hoja por detrás, que asoma toda alrededor; al pulsar se juntan
        k = 3.4 - 1.8 * hunde + .8 * sube / 1.8
        t = _zigzag(r.adjusted(-1.6, 1.6, 1.6, 2.4)) if dientes else corte(r.adjusted(0, 0, 0, -.5), radio + 2, semilla + 3, 1.3, onda, k)
        sombra(p, t, 2.5, 4.5, .42 * (1 - .5 * hunde))
        papel(p, t, detras, 1.2, FILO if dientes else '#FFFFFF', .9)
    sombra(p, s, (2.2 + 1.3 * sube) * (1 - .75 * hunde), 3.6 + .8 * sube, .40 * (1 - .4 * hunde))
    papel(p, s, cara, 1.5 * (1 - .7 * hunde), FILO if cara in (FUEGO, ROJO) else '#FFFFFF', 1.0)


def _apagado(p, r, semilla):
    p.setPen(NADA)
    p.setBrush(QColor('#DDBFAC'))
    p.drawPath(corte(r.adjusted(1, 1, -1, -2), min(12.0, r.height() * .34), semilla, 1.1, .9))


def _vegetal(p, r, semilla, k, activo):
    """El botón fantasma: papel vegetal, con la línea de «corte por aquí»."""
    p.setPen(NADA)
    p.setBrush(color(HUESO, .80 + .18 * k if activo else .66))
    p.drawPath(corte(r.adjusted(1, 1, -1, -2), min(12.0, r.height() * .34), semilla, .8, .9))
    if activo:
        q = QPen(color(ROJO, .6 + .4 * k), 1.2, Qt.PenStyle.CustomDashLine)
        q.setDashPattern([4, 3])
        p.setPen(q)
        p.setBrush(SIN)
        p.drawPath(corte(r.adjusted(4, 4, -4, -5), min(9.0, r.height() * .26), semilla, .6, .9))


def _capsula(p, r, fondo, hondo):
    hueco(p, ruta(r, min(r.width(), r.height()) / 2), fondo, hondo)


def _riel(p, r):
    hueco(p, corte(r, min(12.0, r.height() * .4), 6, .9, .9), '#EBCFB6', 3.0, '#FFFFFF')


def _casilla(p, r, v, redonda):
    q = r.adjusted(1, 1, -1, -1)
    s = capa(4, q.center().x(), q.center().y(), q.width() / 2, q.width() / 2, 0, .03) if redonda else corte(q, r.width() * .28, 1, .5, .6)
    if v < 1:                                              # vacía: una ventanita al papel limpio
        hueco(p, s, HUESO, r.width() * .14, '#FFFFFF')
        p.setBrush(SIN)
        p.setPen(QPen(QColor('#A4614C'), 1.3))
        p.drawPath(s)
        p.setPen(NADA)
    if v > 0:
        p.setOpacity(v)
        sombra(p, s, 1.2, 2.4, .4)
        papel(p, s, FUEGO, 1.0, FILO, .9)
        p.setOpacity(1)


def _disco(p, r, encendido, sube):
    """La ficha del interruptor: un disco de papel con los aros del túnel."""
    c, q = r.center() - QPointF(0, sube), r.width() / 2
    s = capa(2, c.x(), c.y(), q, q, 0, .02)
    sombra(p, s, 1.8 + sube, 3.0, .5)
    papel(p, s, HUESO, 1.0, '#FFFFFF', .8)
    for k, tono in ((.60, mezcla('#D9B49A', FUEGO, encendido)), (.30, QColor(HUESO))):
        p.setBrush(mezcla(tono, VINO, .4))
        p.drawPath(capa(3, c.x(), c.y(), q * k, q * k, 20, .03))
        p.setBrush(tono)
        p.drawPath(capa(3, c.x(), c.y() + q * .06, q * k * .94, q * k * .9, 20, .03))


def _campo(p, r, foco):
    """Una ventana abierta en la hoja: debajo hay papel limpio para escribir. Con el cursor dentro, el borde se enciende."""
    p.setPen(NADA)
    if foco:
        p.setBrush(mezcla(MASA, FUEGO, foco))
        p.drawPath(corte(r, 11, 4, .9, .9, 1.8 * foco))
    s = corte(r.adjusted(1, 1, -1, -1), 10, 3, .9, .9)
    p.setBrush(mezcla('#B9826A', ROJO, foco))
    p.drawPath(s)
    for i, c in ((1, '#DDB79E'), (2, '#F1DAC6'), (3, HUESO)):
        p.setBrush(QColor(c))
        p.drawPath(s.intersected(s.translated(.4 * i, 1.1 * i)))


def _marco(p, r, semilla, elegido, sube):
    """El paspartú: una hoja con la ventana cortada a mano; el vídeo queda debajo, a la sombra. Elegido: tres hojas."""
    for i, (c, fuera, dentro) in enumerate(((GRANA, 7.8, 1.5), (FUEGO, 5.0, 4.0), (HUESO, .6, 7.5)) if elegido else ((GRANA, 6.0, 3.5), (None, 0, 0), (CREMA, 3.6, 7.0))):
        if c is None:
            continue
        s = corte(r.translated(0, -sube), 15, semilla + i, 1.4, 1.0, fuera)
        s.addPath(corte(r.translated(0, -sube), 15, semilla + i + 7, 1.6, 1.0, -dentro))
        if i != 1:                                         # (la de en medio no la necesita: la tapa la de encima)
            sombra(p, s, 1.6 + .5 * sube, 3.0, .55)
        papel(p, s, c, 1.3, FILO if c in (GRANA, FUEGO) else '#FFFFFF', 1.1)


def _dialogo(p, r):
    """En una ventana suelta no hay sitio fuera: las hojas de debajo asoman por dentro del borde."""
    p.setPen(NADA)
    p.setBrush(QColor(GRANA))
    p.drawPath(ruta(r, 20))
    for i, (c, k) in enumerate(((ROJO, 2.6), (TERRA, 5.4), (CREMA, 8.4))):
        s = corte(r.adjusted(k, k, -k, -k), 20 - k * .4, i + 2, 1.7, 1.2)
        sombra(p, s, 1.6, 4, .42)
        papel(p, s, c, 1.1, FILO if i < 2 else '#FFFFFF', 1.1)


def _lengueta(p, r):
    """La pestaña: una lengüeta de archivador, con los pies abiertos."""
    q, x0, x1, y0, y1 = min(11.0, r.height() * .34), r.x(), r.right(), r.y(), r.bottom()
    s = QPainterPath(QPointF(x0 - 7, y1))
    s.cubicTo(QPointF(x0 + 1, y1), QPointF(x0 + 1, y1 - 4), QPointF(x0 + 2, y0 + q + 3))
    s.quadTo(QPointF(x0 + 3, y0 + .5), QPointF(x0 + q + 5, y0 + .8))
    s.cubicTo(QPointF(x0 + r.width() * .4, y0 - 1.2), QPointF(x0 + r.width() * .6, y0 + 1.6), QPointF(x1 - q - 5, y0 + .2))
    s.quadTo(QPointF(x1 - 2, y0 + .5), QPointF(x1 - 2, y0 + q + 3))
    s.cubicTo(QPointF(x1 - 1, y1 - 4), QPointF(x1 - 1, y1), QPointF(x1 + 7, y1))
    s.closeSubpath()
    sombra(p, s, 1.0, 3.5, .42)
    papel(p, s, FUEGO, 0, FILO, 1.1)


def _tunelito(p, r, semilla, elegido):
    """El hueco de un icono: el túnel del GO en pequeño, con la luz al fondo."""
    c, d = r.center(), min(r.width(), r.height()) / 2
    p.setPen(NADA)
    sombra(p, capa(semilla * 3, c.x(), c.y(), d * 1.02, d * 1.02, 0, .05), 1.0, 2.5, .30)
    tunel(p, c.x(), c.y(), d * .98, semilla * 3, 8, (GRANA, FUEGO if elegido else TERRA, MELO), HUESO, pasos=(1, .87, .75, .635))


def _incision(p, r):
    """Un corte de cúter: la rendija oscura y, debajo, el labio que coge la luz."""
    n, y = max(2, int(r.width() / 26)), r.center().y()
    pts = QPolygonF([QPointF(r.x() + r.width() * i / n, y + .7 * math.sin(i * 1.9)) for i in range(n + 1)])
    for d, c, g in ((1.1, '#FFFFFF', 1.2), (0, mezcla(MELO, ROJO, .35), 1.1)):
        p.setPen(QPen(QColor(c), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPolyline(pts.translated(0, d))


def _esquina(p, r, k):
    """La esquina de la hoja, comida por el túnel: tres capas que bajan."""
    c, hoja = r.topRight(), corte(QRectF(r.right() - 200, r.y(), 200, 200), 20, 0, 0.0)
    p.setPen(NADA)
    for i, (q, col) in enumerate(((1.0, MELO), (.75, TERRA), (.50, GRANA))):
        for d, tono in ((1.8, '#FFFFFF' if not i else FILO), (0, mezcla(col, VINO, .5)), (-2.6, col)):
            m = 1.0 if d < 0 else 0.0
            p.setBrush(QColor(tono))
            p.drawPath(capa(i + 4, c.x() + m, c.y() - 2 * m, k * q + d, k * q + d, 10, .05).intersected(hoja))


class PielGarganta(Escena):
    PANEL, PANEL2, TEXTO, TEXTO2 = CREMA, HUESO, TINTA, TINTA2
    RADIO, RADIO_BOTON = 20.0, 12.0

    # ---- superficies
    def tarjeta(self, p, r, e):
        dentro = e.nivel >= 2
        sube = (1.2 if dentro else 2.5) * paso(e.encima * (1 - e.pulsado))
        ficha = r.height() < 150 and r.width() < 420
        datos = (_tarjeta, e.semilla % (7 if ficha else 3), sube, paso(e.elegido), dentro, ficha)
        poner_placa(p, r, *(datos if ficha else (alargada, *datos)))
        return Tinta(TINTA, 0.0, -sube)

    def dialogo(self, p, r, e):
        poner_placa(p, r, alargada, _dialogo)
        return Tinta(TINTA)

    def recorte_video(self, r):
        return ruta(r, 15)

    def marco_video(self, p, r, e):
        poner_placa(p, r, alargada, _marco, e.semilla % 4, e.elegido > .5, 1.2 * paso(e.encima, 4))

    # ---- controles
    def boton(self, p, r, e):
        s = e.semilla % 5
        if e.tipo == 'fantasma':
            poner_placa(p, r, _vegetal, s, paso(max(e.encima * .7, e.pulsado)), e.activo)
            return Tinta(TINTA if e.activo else '#6B4A44', 0.0, e.pulsado - .5)
        if not e.activo:                                   # apagado: solo la marca que dejó el papel, sin sombra ni grosor
            poner_placa(p, r, _apagado, s)
            return Tinta('#6F4B44', 0.0, -.5)
        cara, detras, tinta = {'primario': (FUEGO, HUESO, HUESO), 'exito': (ROJO, '', HUESO), 'peligro': (HUESO, SANGRE, SANGRE)}.get(e.tipo, (MASA, '', TINTA))
        u, h = paso(e.encima * (1 - e.pulsado)), paso(e.pulsado)
        if e.tipo in ('neutro', ''):
            cara = mezcla(cara, HUESO, .45 * u).name()
        poner_placa(p, r, _boton, cara, detras, s, 1.8 * u, h, e.tipo == 'peligro')
        return Tinta(tinta, 0.0, -.5 - 1.8 * u + 2 * h)

    def chip(self, p, r, e):
        u, h = paso(e.encima), paso(e.pulsado)
        cara, tinta = (FUEGO, HUESO) if e.elegido > .5 else (mezcla(MASA, HUESO, .45 * u).name(), TINTA)
        poner_placa(p, r, _boton, cara, '', e.semilla % 5, 1.2 * u, h, False)
        return Tinta(tinta, 0.0, -.5 - 1.2 * u + 2 * h)

    def interruptor(self, p, r, e):
        """Una ranura en el papel y un disco que se desliza; al encender, por la ranura se ve la capa de fuego."""
        v, h = lim(e.elegido), r.height()
        poner_placa(p, r.adjusted(0, h * .05, 0, -h * .05), _capsula, mezcla(RANURA, FUEGO, paso(v, 8)).name(), h * .2)
        d = h * .92
        poner_placa(p, QRectF(r.x() + h * .03 + (r.width() - d - h * .06) * v, r.center().y() - d / 2, d, d), _disco, paso(v, 4), 1.5 * paso(e.encima, 3) * (1 - paso(e.pulsado, 3)))

    def deslizador(self, p, r, e, v):
        v, h = lim(v), min(26.0, r.height())
        d, y, a = h * .9, r.center().y(), h * .38
        x = r.x() + max(0.0, r.width() - d) * v
        poner_placa(p, QRectF(r.x(), y - a / 2, r.width(), a), _capsula, RANURA, a * .5)
        if v > 0:
            p.setPen(NADA)
            p.setBrush(QColor(ROJO))
            p.drawPath(ruta(QRectF(r.x() + 1, y - a / 2 + 1.6, x + d / 2 - r.x(), a - 2.4), a / 2))
        poner_placa(p, QRectF(x, y - d / 2, d, d), _disco, 0.0, 1.6 * paso(max(e.encima, e.pulsado), 3))

    def campo(self, p, r, e):
        poner_placa(p, r, _campo, paso(e.foco))
        return Tinta(TINTA, 0.0, 1.0)

    def casilla(self, p, r, e):
        d, v = min(r.width(), r.height()), lim(e.elegido)
        poner_placa(p, QRectF(r.x(), r.y(), d, d), _casilla, paso(v), False)
        if v > .05:
            t = QTransform(d * .5 * min(1, v * 1.15), 0, 0, d * .5 * min(1, v * 1.15), r.x() + d / 2, r.y() + d / 2).map(visto())
            p.setPen(NADA)
            for dy, col in ((1.4, color(VINO, .5)), (0, QColor(HUESO))):
                p.setBrush(col)
                p.drawPath(t.translated(0, dy))

    def redonda(self, p, r, e):
        d, v = min(r.width(), r.height()), lim(e.elegido)
        poner_placa(p, QRectF(r.x(), r.y(), d, d), _casilla, paso(v), True)
        if v > .05:
            p.setPen(NADA)
            for dy, col in ((1.2, color(VINO, .5)), (0, QColor(HUESO))):
                p.setBrush(col)
                p.drawPath(capa(1, r.x() + d / 2, r.y() + d / 2 + dy, d * .2 * v, d * .2 * v))

    def riel(self, p, r, e):
        poner_placa(p, r, _riel)
        return Tinta(TINTA2, 0.0, 1.0)

    def opcion(self, p, r, e):
        if e.elegido > .01:
            return self.isla_activa(p, r, e)
        if e.encima > .01:
            p.setPen(NADA)
            p.setBrush(color('#EBCFB6', e.encima))
            p.drawPath(corte(r, min(11.0, r.height() * .34), e.semilla % 5, .9, .9))
        return Tinta(TINTA if e.activo else TINTA2)

    def barra(self, p, r, v):
        self._tira(p, r, v)

    def _tira(self, p, r, v, t=0.0):
        """Una ranura y la tira de papel que asoma por ella, con la punta cortada en onda."""
        vertical = r.height() > r.width() * 1.5
        h = r.width() if vertical else r.height()
        poner_placa(p, r, _capsula, '#D9B49A', min(4.0, h * .3))
        if v <= 0:
            return
        largo = max(h, (r.height() if vertical else r.width()) * v)
        b, s = max(.6, h * .1), QPainterPath()
        q, onda = (h - 2.4 * b) / 2, h * .10 * math.sin(t * 3)
        s.moveTo(q + b, b * 1.4)
        s.lineTo(largo - q - b, b * 1.4)
        s.cubicTo(QPointF(largo - b + onda, b * 1.4), QPointF(largo - b - onda + h * .12, h * .45), QPointF(largo - b - h * .06, h / 2 + b * .2))
        s.cubicTo(QPointF(largo - b - h * .2 + onda, h * .62), QPointF(largo - b - onda, h - b), QPointF(largo - q - b, h - b))
        s.lineTo(q + b, h - b)
        s.arcTo(QRectF(b, b * 1.4, 2 * q, 2 * q), 270, -180)
        s.closeSubpath()
        p.save()
        p.translate(r.x() + (h if vertical else 0), r.y())
        if vertical:
            p.rotate(90)
        p.setPen(NADA)
        if h > 7:
            p.setBrush(color(VINO, .35))
            p.drawPath(s.translated(h * .05, h * .07))
        p.setBrush(QColor(ROJO))
        p.drawPath(s)
        if h > 7:
            p.setPen(QPen(QColor(FILO), min(1.4, h * .07)))
            p.drawLine(QPointF(q + b, b * 1.4 + .5), QPointF(largo - q - b, b * 1.4 + .5))
        p.restore()

    # ---- navegación (la isla, con el muelle, en garganta_escena.py)
    def isla_activa(self, p, r, e):
        u, h = paso(e.encima), paso(e.pulsado)
        poner_placa(p, r, _boton, FUEGO, '', 1, 1.0 * u, h, False)
        return Tinta(HUESO, 0.0, -.5 - u + 2 * h)

    def pestana_activa(self, p, r, e):
        poner_placa(p, r, _lengueta)
        return Tinta(HUESO)

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        poner_placa(p, r, _tunelito, e.semilla % 8, e.elegido > .5)
        return Tinta(FUEGO if e.elegido > .5 else ROJO)

    def separador(self, p, r):
        poner_placa(p, r, _incision)

    def adorno(self, p, r, e):
        k = round(min(56.0, r.height() * .18, r.width() * .18))
        if k >= 24:
            poner_placa(p, QRectF(r.right() - 1.3 * k, r.y(), 1.3 * k, 1.3 * k), _esquina, k)
