# CineCaptions · By Cinema Productions
# 1_codigo/pieles/plano_momentos.py — v6.14: «Plano», el oficio (cara, canto, piezas sueltas, letra gigante) y sus momentos grandes. Las piezas, en plano.py.
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from pieles.base import Piel, color, mezcla, ruta

AZUL, NARANJA, MORADO, CIAN, MANGO, BLANCO, TINTA = '#2257D6', '#DB3A12', '#7E27BD', '#12D3E3', '#FFC93D', '#FFFFFF', '#1B2140'
CANTO = {AZUL: '#173C97', NARANJA: '#9C2408', MORADO: '#531481', CIAN: '#0795A6', MANGO: '#DB8E12', BLANCO: '#BCC6EE', TINTA: '#0B0F22'}
VIVOS = (AZUL, CIAN, MORADO, BLANCO, NARANJA, MANGO)
NADA, SIN = Qt.PenStyle.NoPen, Qt.BrushStyle.NoBrush


# ---------------------------------------------------------------- curvas
def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def tramo(u, a, b):
    return lim((u - a) / (b - a))


def sale(x):
    return 1 - (1 - lim(x)) ** 4


def entra(x):
    return lim(x) ** 3


def vaiven(x):
    x = lim(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def muelle(x, vueltas=2.2, freno=6.0):
    """0 → 1 pasándose y volviendo."""
    return 0.0 if x <= 0 else 1 - math.exp(-freno * x) * math.cos(vueltas * math.tau * x * 0.5)


# ---------------------------------------------------------------- el oficio: cara, canto y destello
def canteada(p, r, radio, cara, canto, alto, baja=0.0):
    """La cara sobre su canto, las dos dentro de `r`. `baja`: 0 arriba, 1 hundida hasta el canto."""
    y = alto * baja
    f = QRectF(r.x(), r.y() + y, r.width(), r.height() - alto)
    radio = min(radio, f.height() / 2, f.width() / 2)
    p.setPen(NADA)
    if alto - y > 0.2:                                     # (empieza un pelín más abajo que la cara, para que no asome por arriba)
        p.setBrush(QColor(canto))
        p.drawRoundedRect(QRectF(f.x(), f.y() + min(1.0, alto - y), f.width(), r.bottom() - f.y() - min(1.0, alto - y)), radio, radio)
    p.setBrush(QColor(cara))
    p.drawRoundedRect(f, radio, radio)
    return f


def domo(p, x, y, d, cara, canto, alto, estira=0.0, brillo=True):
    """El botón GO en pequeño: un disco sobre su canto redondo. (x, y) es el centro de la cara; `estira`, lo que se alarga al correr."""
    e = QRectF(x - (d + estira) / 2, y - d / 2, d + estira, d)
    p.setPen(NADA)
    p.setBrush(QColor(canto))
    p.drawRoundedRect(e.adjusted(0, min(.6, alto), 0, alto), d / 2, d / 2)
    p.setBrush(QColor(cara))
    p.drawRoundedRect(e, d / 2, d / 2)
    if brillo:
        p.setBrush(color(BLANCO, 0.85))
        p.drawEllipse(QPointF(e.x() + d * .3, e.y() + d * .27), d * .085, d * .085)


def liso(p, pts, c):
    """Un polígono enorme y barato: relleno sin suavizar y los filos repasados con una línea de 1 px (los gajos suavizados costaban 10 veces más)."""
    q = QPolygonF(pts)
    p.setRenderHint(p.RenderHint.Antialiasing, False)
    p.setPen(NADA)
    p.setBrush(QColor(c))
    p.drawConvexPolygon(q)
    p.setRenderHint(p.RenderHint.Antialiasing, True)
    p.setPen(QPen(QColor(c), 0))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        p.drawLine(a, b)
    p.setPen(NADA)


def destello(p, f, radio, c, grosor=2.4, aire=4.5):
    """El brillo del GO: una raya redonda en la esquina y un punto detrás. Nunca llega al texto."""
    d = 2 * (min(radio, f.height() / 2) - aire)
    if d < 5:
        return
    caja = QRectF(f.x() + aire, f.y() + aire, d, d)
    p.setBrush(SIN)
    p.setPen(QPen(QColor(c), grosor, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(caja, 122 * 16, 46 * 16)
    p.drawArc(caja, 92 * 16, 6 * 16)
    p.setPen(NADA)


@lru_cache(maxsize=None)
def _forma(tipo):
    """Las piezas sueltas del GO, de lado 1 y centradas."""
    s = QPainterPath()
    if tipo == 'bola':
        s.addEllipse(QRectF(-.5, -.5, 1, 1))
    elif tipo == 'tri':
        s = _redonda([(-.02, -.5), (.5, .42), (-.5, .42)], .13)
    elif tipo == 'medio':
        s.moveTo(-.55, .27)
        s.arcTo(QRectF(-.55, -.28, 1.1, 1.1), 180, -180)
        s.closeSubpath()
    elif tipo == 'cruz':
        s = _redonda([(-.17, -.5), (.17, -.5), (.17, -.17), (.5, -.17), (.5, .17), (.17, .17), (.17, .5), (-.17, .5), (-.17, .17), (-.5, .17), (-.5, -.17), (-.17, -.17)], .06)
    elif tipo == 'flor':
        s.addPolygon(QPolygonF([QPointF((.465 + .035 * math.cos(10 * a)) * math.cos(a), (.465 + .035 * math.cos(10 * a)) * math.sin(a)) for a in (i * math.tau / 160 for i in range(160))]))
        s.closeSubpath()
    elif tipo == 'play':
        s = _redonda([(-.34, -.42), (.44, 0), (-.34, .42)], .12)
    else:                                                  # la ficha
        s.addRoundedRect(QRectF(-.5, -.5, 1, 1), .22, .22)
    return s


def _redonda(pts, radio):
    """Un polígono con las esquinas redondeadas."""
    s, n = QPainterPath(), len(pts)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
        da, dc = math.hypot(ax - bx, ay - by), math.hypot(cx - bx, cy - by)
        a = QPointF(bx + (ax - bx) * min(radio, da / 2) / da, by + (ay - by) * min(radio, da / 2) / da)
        s.lineTo(a) if i else s.moveTo(a)
        s.quadTo(QPointF(bx, by), QPointF(bx + (cx - bx) * min(radio, dc / 2) / dc, by + (cy - by) * min(radio, dc / 2) / dc))
    s.closeSubpath()
    return s


def suelta(p, tipo, x, y, lado, c, giro=0.0, canto=0.11, sx=1.0, sy=1.0, dentro='', filo=0.0):
    """Una pieza suelta con su canto (siempre hacia abajo, gire lo que gire)."""
    if lado < 0.7:
        return
    s = QTransform(lado * sx, 0, 0, lado * sy, x, y).rotate(giro).map(_forma(tipo))
    if filo:                                               # de pegatina: con filo blanco se ve sobre cualquier tarjeta
        p.setBrush(QColor(BLANCO))
        p.setPen(QPen(QColor(BLANCO), 2 * filo, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(s)
        p.drawPath(s.translated(0, lado * canto))
    p.setPen(NADA)
    if canto and lado > 6:
        p.setBrush(QColor(CANTO.get(c) or mezcla(c, TINTA, 0.4)))
        for k in (1.0, 0.5) if 40 < lado < 340 else (1.0,):
            p.drawPath(s.translated(0, lado * canto * k))
    p.setBrush(QColor(c))
    p.drawPath(s)
    if tipo == 'bola' and lado > 18:
        p.setBrush(color(BLANCO, 0.8))
        p.drawEllipse(QPointF(x - lado * .17 * sx, y - lado * .2 * sy), lado * .085, lado * .085)
    if dentro:
        t = QTransform(lado * sx, 0, 0, lado * sy, x, y).rotate(giro)
        p.setBrush(QColor(BLANCO if c != BLANCO else TINTA))
        if dentro == 'play':
            p.drawPath(QTransform(.46, 0, 0, .46, .03, 0).map(_forma('play')) * t)
        elif dentro == 'onda':
            for i, h in enumerate((.2, .46, .62, .34, .5, .22)):
                p.setBrush(QColor(NARANJA if i in (2, 4) else TINTA))
                p.drawPath(t.map(ruta(QRectF(-.36 + i * .13, -h / 2, .075, h), .037)))
        else:                                              # dos renglones de subtítulo
            for y0, a0 in ((-.12, .62), (.1, .4)):
                p.drawPath(t.map(ruta(QRectF(-a0 / 2, y0 - .06, a0, .13), .065)))


def rayos(p, centro, radio, c, n=11, giro=0.0):
    """El sol del fondo del GO: gajos de un solo color."""
    for i in range(n):
        a, b = math.radians(giro + i * 360.0 / n), math.radians(giro + (i + 0.5) * 360.0 / n)
        liso(p, [centro, centro + QPointF(math.cos(a), math.sin(a)) * radio, centro + QPointF(math.cos(b), math.sin(b)) * radio], c)


@lru_cache(maxsize=2)
def rotulo(texto, letra, ancho, alto, dpr, cara, canto):
    """La palabra gigante, un poco torcida y con su canto, ya pintada (la letra a mano costaba 3 ms por cuadro): la imagen, con el centro de la cara en su centro."""
    f = QFont()
    f.fromString(letra)
    f.setPixelSize(200)
    s = QPainterPath()
    s.addText(0, 0, f, texto)
    s.setFillRule(Qt.FillRule.WindingFill)                 # (las letras variables traen trazos que se pisan)
    b = s.boundingRect()
    z = min(ancho / max(1.0, b.width()), alto / max(1.0, b.height()))
    s = (QTransform.fromTranslate(-b.center().x(), -b.center().y()) * QTransform().rotate(-3.4) * QTransform.fromScale(z, z)).map(s)
    b, hondo = s.boundingRect(), 27 * z
    s.translate(-b.center())
    w, h = b.width() + 8, b.height() + 2 * hondo + 8
    im = QImage(round(w * dpr), round(h * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(0)

    def encima(pinta):
        p = QPainter(im)
        p.setRenderHint(p.RenderHint.Antialiasing)
        p.setPen(NADA)
        pinta(p)
        p.end()

    def letras(c):
        def pinta(p):
            p.translate(im.width() / 2, im.height() / 2)
            p.scale(dpr, dpr)
            p.setBrush(QColor(c))
            p.drawPath(s)
        return pinta
    encima(letras(canto))
    hecho, total = 0, round(hondo * dpr)                   # el canto: la letra barrida hacia abajo, doblando el largo en cada pasada
    while hecho < total:
        k = min(max(2, hecho), total - hecho)
        copia = im.copy()
        encima(lambda p: p.drawImage(0, k, copia))
        hecho += k
    encima(letras(cara))
    im.setDevicePixelRatio(dpr)
    return im


class Momentos(Piel):
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.86, 0.6, 2.0

    def vacio(self, p, r, e):
        """El botón GO, con ojos, esperando: respira, parpadea, mira y de vez en cuando hace saltar las piezas de su alrededor."""
        k = min(r.width() / 340, r.height() / 210)
        if k < 0.12:
            return
        t = e.t
        p.save()
        p.translate(r.center().x() - 170 * k, r.center().y() - 105 * k)
        p.scale(k, k)
        ciclo = t % 3.6
        p.setPen(NADA)
        p.setBrush(QColor(MANGO))
        p.drawEllipse(QPointF(170, 108), 103, 103)
        rayos(p, QPointF(170, 108), 103, '#FFD978', 11, 5 * t)
        plof = math.exp(-7 * ciclo) * math.sin(ciclo * 17) if ciclo < 1 else 0.0        # se aplasta y tiembla al empezar cada ciclo
        for i, (tipo, x, y, d, c, giro, dentro) in enumerate((('ficha', 48, 66, 62, AZUL, -9, 'play'), ('ficha', 293, 58, 54, TINTA, 8, 'sub'), ('ficha', 296, 138, 58, BLANCO, -6, 'onda'),
                                                              ('bola', 40, 140, 27, NARANJA, 0, ''), ('tri', 60, 190, 25, NARANJA, 12, ''), ('cruz', 274, 194, 24, AZUL, 20, ''), ('flor', 104, 18, 24, AZUL, -20, ''))):
            q = tramo(ciclo, .05 + i * .05, .85 + i * .05)
            y -= 34 * math.sin(math.pi * q) * (q < 1) + 2.5 * math.sin(t * 1.5 + i * 2)
            suelta(p, tipo, x, y, d, c, giro + 26 * math.sin(math.pi * q) * (1 if i % 2 else -1), dentro=dentro)
        sx, sy = 1 + .10 * plof, 1 - .13 * plof + .012 * math.sin(t * 2.1)
        p.setPen(NADA)
        for y, w, h, g, c1, c2 in ((124, 86, 58, 14, BLANCO, '#A5B3E8'), (112 - 20 * sy, 66 * sx, 46 * sy, 26 * sy, '#EE4C24', CANTO[NARANJA])):
            s = QPainterPath()
            s.setFillRule(Qt.FillRule.WindingFill)
            s.addEllipse(QPointF(170, y + g), w, h)
            s.addRect(QRectF(170 - w, y, 2 * w, g))
            p.setBrush(QColor(c2))
            p.drawPath(s)
            p.setBrush(QColor(c1))
            p.drawEllipse(QPointF(170, y), w, h)
        cara = QRectF(170 - 66 * sx, 112 - 66 * sy, 132 * sx, 92 * sy)
        destello(p, cara.adjusted(4, 0, 0, 0), 46, '#FFC2AE', 5, 9)
        mira, cierra = 5 * math.sin(t * .9) + 2 * math.sin(t * 2.3), 1.0 if (t * .41) % 1 > .035 else .12
        for s in (-1, 1):
            o = QPointF(170 + s * 22 * sx, cara.y() + 45 * sy)
            p.setBrush(QColor(BLANCO))
            p.drawEllipse(o, 14.5, 17 * cierra)
            if cierra > .5:
                p.setBrush(QColor(TINTA))
                p.drawEllipse(o + QPointF(mira, 2.5), 7, 8.5)
                p.setBrush(QColor(BLANCO))
                p.drawEllipse(o + QPointF(mira + 2.4, -.8), 2.2, 2.2)
        p.restore()

    def _datos(self, r, dpr, titulo, letra):
        base, raya, cara, canto = ((AZUL, '#1F4CB8', MANGO, '#B3650A'), (NARANJA, '#C62F0A', BLANCO, '#7A1A04'), (MORADO, '#6E1CA9', MANGO, '#B3650A'))[sum(map(ord, titulo)) % 3]
        return rotulo(titulo, letra, round(r.width() * .88), round(r.height() * .42), dpr, cara, canto), base, raya, cara

    def _cartel(self, p, r, u, im, base, raya, cara):
        """El cartel ya puesto: sol girando, piezas que saltan al caer el sello y la palabra."""
        c, m = r.center(), min(r.width(), r.height())
        p.fillRect(r.adjusted(-1, -1, 1, 1), QColor(base))
        rayos(p, c, math.hypot(r.width(), r.height()) * .52, raya, 11, 40 * u)
        g = u - .32                                        # el golpe del sello

        def piezas(lista):
            for i, (tipo, x, y, lado, col, dentro) in enumerate(lista):
                k = muelle((g - .007 * i) / .26, 2.0, 5.5)
                if k > 0:
                    suelta(p, tipo, c.x() + x * r.width() * k, c.y() + y * r.height() * k, lado * m * min(1.1, k), BLANCO if col == base else col, (1 - k) * 200 + (-13, 10)[i % 2] + 30 * g, dentro=dentro)
        if g > 0:
            q, q2 = sale(g / .22), sale(tramo(g, .02, .2))
            if q2 < .99:                                     # la onda: un aro liso que se vacía
                s = QPainterPath()
                s.addEllipse(c, m * q, m * q * .8)
                s.addEllipse(c, m * q2, m * q2 * .8)
                p.setPen(NADA)
                p.setBrush(QColor(BLANCO if cara == MANGO else MANGO))
                p.drawPath(s)
            piezas((('ficha', -.36, -.31, .37, AZUL, 'play'), ('bola', .37, -.32, .27, CIAN, ''), ('medio', -.05, -.37, .22, NARANJA, ''), ('tri', -.15, .37, .23, MANGO, ''), ('ficha', .16, -.40, .10, MANGO, ''),
                    ('cruz', -.31, .40, .11, CIAN, ''), ('bola', .47, .06, .06, BLANCO, ''), ('flor', .10, .41, .13, AZUL, '')))
        self._palabra(p, c, u, im)
        if g > 0:                                          # y dos por delante de la palabra
            piezas((('ficha', .33, .33, .31, BLANCO, 'onda'), ('bola', -.43, .21, .13, NARANJA, '')))

    def _palabra(self, p, c, u, im):
        """Cae de frente como un sello, se aplasta y tiembla."""
        k, g = tramo(u, .17, .32), u - .32
        if k > 0:
            w, h = im.width() / im.devicePixelRatio(), im.height() / im.devicePixelRatio()
            z = 1 + 1.3 * (1 - k * k)
            b = math.exp(-13 * g) * math.cos(g * 44) if g > 0 else 0.0
            p.save()
            p.translate(round(c.x()), round(c.y()))
            if k < 1:
                p.rotate(-9 * (1 - k * k))
            if abs(b) > .004 or k < 1:
                p.scale(z * (1 + .16 * b), z * (1 - .26 * b))
            p.drawImage(QPointF(-round(w / 2), -round(h / 2)), im)
            p.restore()

    @lru_cache(maxsize=1)
    def _foto(self, w, h, dpr, titulo, letra):
        """El cartel quieto, para cortarlo en lonchas (pintarlo cinco veces por cuadro no daba tiempo)."""
        im = QImage(round(w * dpr), round(h * dpr), QImage.Format.Format_RGB32)
        im.setDevicePixelRatio(dpr)
        p = QPainter(im)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self._cartel(p, QRectF(0, 0, w, h), .5, *self._datos(QRectF(0, 0, w, h), dpr, titulo, letra))
        p.end()
        return im

    def transicion(self, p, r, u, sentido, titulo, fuente):
        """Barren cuatro bandas inclinadas en cascada, cae el nombre como un sello y el cartel se va en lonchas."""
        if u <= 0.0 or u >= 1.0:
            return
        dpr, letra = round(p.device().devicePixelRatioF(), 2), fuente.toString()
        datos = self._datos(r, dpr, titulo, letra)         # (la palabra se pinta en el primer cuadro, cuando aún no se mueve nada)
        base = datos[1]
        p.save()
        p.setClipRect(r)
        p.setPen(NADA)
        w, h = r.width(), r.height()
        if u < .33:
            cae, paso = h * .24, .035
            bordes = [vaiven(tramo(u, i * paso, i * paso + .175)) for i in range(4)]
            if bordes[-1] >= 1:
                self._cartel(p, r, u, *datos)
            else:
                x = [r.x() - cae + (w + 2 * cae) * b for b in bordes] + [r.x() - 2 * cae]                       # por dónde va el frente de cada banda (de izquierda a derecha)
                p.save()
                if sentido > 0:                            # a una página de la derecha: el cartel entra por la derecha
                    p.translate(2 * r.center().x(), 0)
                    p.scale(-1, 1)
                for i, c in enumerate([v for v in (CIAN, MANGO, MORADO, NARANJA, AZUL) if v != base][:3] + [base]):
                    a, b = x[i + 1] - 2, x[i]
                    if b - a < 2.5:
                        continue
                    g = min(b - a, 16.0)                   # el canto de la banda, en su frente
                    for x0, x1, k in ((a, b - g, c), (b - g - .5, b, CANTO[c])):
                        liso(p, [QPointF(x0 + cae / 2, r.y()), QPointF(x1 + cae / 2, r.y()), QPointF(x1 - cae / 2, r.bottom()), QPointF(x0 - cae / 2, r.bottom())], k)
                    m = h * .12 * math.sin(math.pi * lim(bordes[i] * 1.0))
                    if m > 2:                              # una bola empuja cada banda
                        p.setBrush(QColor(c))
                        p.drawEllipse(QPointF(b + cae * (.34 - .23 * i), r.y() + h * (.16 + .23 * i)), m, m)
                p.restore()
                self._palabra(p, r.center(), u, datos[0])
        elif u < .5:
            self._cartel(p, r, u, *datos)
        else:
            im, n = self._foto(math.ceil(w), math.ceil(h), dpr, titulo, letra), 5
            if u <= .556:
                p.drawImage(r.topLeft(), im)               # (entera: ni una rendija entre lonchas)
                n = 0
            for i in range(n):
                k = entra(tramo(u, .556 + .035 * ((i * 2) % n), .84 + .035 * ((i * 2) % n)))
                if k < 1:
                    y0, y1 = round(h * i / n), round(h * (i + 1) / n)
                    dx, g = w * 1.04 * k * (-sentido if i % 2 == 0 else sentido), min(14.0, 90 * k)                # se van una a cada lado, y se les ve el canto
                    p.drawImage(QPointF(r.x() + dx, r.y() + y0), im, QRectF(0, y0 * dpr, im.width(), (y1 - y0) * dpr))
                    p.fillRect(QRectF(r.x() + dx, r.y() + y1 - g, w, g), QColor(CANTO[base]))
            if u > .97:
                Momentos._foto.cache_clear()              # (son varios megas: no se quedan)
        p.restore()

    def golpe(self, p, centro, u, tam, semilla=0):
        """Un disco que se vacía, rayas que salen disparadas y piezas del cajón que caen."""
        if u <= 0 or u >= 1:
            return
        p.save()
        p.setPen(NADA)
        a, b = sale(u * 1.6), sale(tramo(u, .13, .85))
        for k, c0 in ((.62, NARANJA), (.46, BLANCO)):
            if b < .975:
                s = QPainterPath()
                s.addEllipse(centro, tam * k * a, tam * k * a)
                s.addEllipse(centro, tam * k * a * min(1, b * 1.02), tam * k * a * min(1, b * 1.02))
                p.setBrush(QColor(c0))
                p.drawPath(s)
        p.setPen(QPen(QColor(MANGO), max(.5, tam * .035 * (1 - u)), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for i in range(12):
            d = QPointF(math.cos(i * math.tau / 12 + semilla), math.sin(i * math.tau / 12 + semilla))
            p.drawLine(centro + d * tam * (.2 + .72 * sale(tramo(u, .12, .9))), centro + d * tam * (.2 + .76 * sale(u * 1.25)))
        for i in range(9):
            g = (i * 2.399 + semilla * 1.7)
            d = tam * (.55 + .30 * ((i * 37 + semilla) % 7) / 6) * sale(u * 1.05)
            lado = tam * (.13 + .07 * (i % 3)) * min(1, u * 9) * (1 - entra(tramo(u, .55, 1)))
            suelta(p, ('ficha', 'bola', 'tri', 'cruz', 'medio')[i % 5], centro.x() + math.cos(g) * d, centro.y() + math.sin(g) * d + tam * .22 * u * u, lado, (AZUL, CIAN, MORADO, NARANJA, MANGO)[(i + semilla) % 5], u * 320 * (1 if i % 2 else -1) + i * 40)
        p.restore()

    def cargando(self, p, r, e, v=None):
        if v is None:                                      # tres pegatinas que saltan por turnos y se aplastan al caer
            d = min(r.height() * .42, r.width() * .16)
            suelo = r.center().y() + d * .95
            for i, (tipo, c) in enumerate((('ficha', AZUL), ('bola', NARANJA), ('tri', MANGO))):
                q = (e.t * 1.15 - i * .17) % 1.0
                salto = 4 * (q / .56) * (1 - q / .56) if q < .56 else 0.0
                plof = math.exp(-14 * (q - .56)) * math.cos((q - .56) * 34) if q >= .56 else -.25 * abs(math.cos(math.pi * q / .56))
                sx, sy = 1 + .22 * plof, 1 - .26 * plof
                x = r.center().x() + (i - 1) * d * 1.5
                p.setPen(NADA)
                p.setBrush(color(TINTA, .14))
                p.drawEllipse(QPointF(x, suelo + d * .1), d * (.52 - .2 * salto), d * .09)
                suelta(p, tipo, x, suelo - d * .55 * sy - salto * d * .95, d, c, (q / .56 if q < .56 else 1) * (90 if tipo == 'ficha' else 0 if tipo == 'bola' else 120) - (120 if tipo == 'tri' else 0), sx=sx, sy=sy, filo=d * .07)
            return
        v, h = lim(v), min(24.0, r.height() * .5)
        a = QRectF(r.x(), r.center().y() - h / 2, r.width(), h)
        canteada(p, a, h / 2, '#C3CDEE', '#95A4D8', h * .16)
        t = QRectF(a.x(), a.y(), max(h, h + (a.width() - h) * v), h)
        f = canteada(p, t, h / 2, AZUL, CANTO[AZUL], h * .16)
        p.save()
        p.setClipRect(QRectF(f.x() + h * .3, f.y(), max(0.0, f.width() - h * .6), f.height()))
        p.setBrush(QColor('#4B7BEA'))
        x = f.x() - h * 1.6 + (e.t * h * 1.6) % (h * 1.3)
        while x < f.right() + h:
            p.drawConvexPolygon(QPolygonF([QPointF(x, f.bottom()), QPointF(x + h * .5, f.bottom()), QPointF(x + h * 1.2, f.y()), QPointF(x + h * .7, f.y())]))
            x += h * 1.3
        p.restore()
        d = h * 1.5                                        # el botón GO empuja la barra
        x, y = t.right() - h / 2, a.center().y() - 1.2 * abs(math.sin(e.t * 5))
        domo(p, x, y - d * .03, d, BLANCO, '#8D9BD0', d * .09, 0, False)
        domo(p, x, y - d * .09, d * .68, NARANJA, CANTO[NARANJA], d * .12)

    def logrado(self, p, r, u):
        """Un sello enorme: el sol gira detrás, cae la chapa, el visto se escribe y llueven piezas."""
        if u <= 0 or u >= 1:
            return
        p.save()
        p.setClipRect(r)
        c, m = r.center(), min(r.width(), r.height())
        fin = entra(tramo(u, .74, .97))
        sol = muelle(u / .3, 1.6, 5) * (1 - fin)
        if sol > .01:
            for k, b, dy in ((.45, '#A5B3E8', .022), (.45, BLANCO, 0), (.415, MANGO, 0)):
                p.setPen(NADA)
                p.setBrush(QColor(b))
                p.drawEllipse(c + QPointF(0, dy * m), m * k * sol, m * k * sol)
            rayos(p, c, m * .415 * sol, '#FFAE2B', 13, u * 70)
        for i in range(26):                                # confeti: sale del centro, da vueltas de canto y cae
            q = tramo(u, .10 + (i % 5) * .012, .94)
            if not 0 < q < 1:
                continue
            a, v0 = i * 2.39996, .55 + .55 * ((i * 53) % 17) / 16
            x = c.x() + math.cos(a) * v0 * m * 1.05 * sale(q * .9)
            y = c.y() + math.sin(a) * v0 * m * .62 * sale(q * .9) - m * .16 * math.sin(math.pi * min(1, q * 1.6)) + m * .95 * q * q
            suelta(p, ('ficha', 'bola', 'tri', 'cruz', 'medio', 'ficha')[i % 6], x, y, m * (.04 + .036 * (i % 4) / 3) * (1 - entra(tramo(q, .8, 1))), VIVOS[i % 6], q * 700 * (1 if i % 2 else -1), sx=.35 + .65 * abs(math.cos(q * 9 + i)))
        k = tramo(u, .08, .2)
        if k > 0 and fin < 1:
            g = u - .2
            b = math.exp(-10 * g) * math.cos(g * 46) if g > 0 else 0.0
            d = m * .57 * (1 + 1.1 * (1 - k * k)) * (1 - fin) * (1 + .12 * math.sin(math.pi * tramo(u, .66, .78)))
            suelta(p, 'flor', c.x(), c.y() - m * .012, d, NARANJA, -14 * (1 - k) + 10 * u + 200 * fin, .075, 1 + .13 * b, 1 - .2 * b)
            p.setPen(NADA)
            p.setBrush(QColor('#C62F0A'))
            p.drawEllipse(c + QPointF(0, -m * .012), d * .345, d * .345 * (1 - .2 * b))
            v = sale(tramo(u, .22, .36))
            if v > 0:                                      # el visto, escrito de un trazo, con su canto
                a, q, z = QPointF(-.19, .02), QPointF(-.05, .15), QPointF(.21, -.14)
                fin1, fin2 = min(1.0, v / .35), tramo(v, .35, 1)
                pts = [a, a + (q - a) * fin1] + ([q + (z - q) * fin2] if fin2 > 0 else [])
                for dy, col in ((.035, CANTO[NARANJA]), (0, BLANCO)):
                    p.setBrush(SIN)
                    p.setPen(QPen(QColor(col), d * .095, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                    p.drawPolyline([c + QPointF(x.x() * d, (x.y() + dy) * d - m * .012) for x in pts])
        p.restore()
