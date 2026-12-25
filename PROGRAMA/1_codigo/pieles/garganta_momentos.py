# CineCaptions · By Cinema Productions
# 1_codigo/pieles/garganta_momentos.py — v6.14: «Garganta», el oficio (papel cortado a mano, su fibra, su sombra) y sus momentos grandes. Las piezas, en garganta.py.
import math
import random
from functools import lru_cache

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from pieles.base import Piel, color, luz, mezcla
from pieles.silueta import difumina

VINO, GRANA, ROJO, TERRA, MELO, CREMA, HUESO = '#3A0D12', '#6E1B20', '#8E2A22', '#B5452F', '#E2A27A', '#F6E6D2', '#FFF8EF'
FUEGO = '#C13821'                                          # el acento: lo elegido y el botón principal
FILO = '#FFDDBB'                                           # el canto recién cortado, que en el GO se enciende con la luz del fondo
CAPAS = (GRANA, ROJO, TERRA, MELO)                         # de fuera (cerca) adentro (lejos)
NADA, SIN = Qt.PenStyle.NoPen, Qt.BrushStyle.NoBrush


# ---------------------------------------------------------------- curvas
def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def tramo(u, a, b):
    return lim((u - a) / (b - a))


def sale(x):
    return 1 - (1 - lim(x)) ** 3


def vaiven(x):
    x = lim(x)
    return x * x * (3 - 2 * x)


def muelle(x, vueltas=1.6, freno=5.0):
    """0 → 1 pasándose un poco, como un papel que se asienta."""
    return 0.0 if x <= 0 else 1 - math.exp(-freno * x) * math.cos(vueltas * math.pi * x)


# ---------------------------------------------------------------- el papel
def corte(r, radio, semilla, amp=2.0, onda=1.0, crece=0.0):
    """Un rectángulo recortado a mano. La ondulación se mide desde la esquina de arriba a la izquierda: al estirar la ventana el corte no «baila»."""
    g = random.Random(semilla * 7919 + 13)
    f = [g.uniform(0, math.tau) for _ in range(8)]
    x0, y0, x1, y1 = r.x() - crece, r.y() - crece, r.right() + crece, r.bottom() + crece
    w, h = x1 - x0, y1 - y0
    q = [min(w / 2, h / 2, (radio + crece * .6) * g.uniform(.82, 1.2)) for _ in range(4)]
    paso, v = (20.0, 1) if onda > .85 else (12.0, 2)       # (las ondas caben enteras en nueve.PERIODO: así la hoja se puede alargar sin pintarla otra vez)

    def lado(largo, r0, r1, k):
        """(distancia desde el principio, cuánto se sale) a lo largo de un lado."""
        a, b = r0, largo - r1
        n0, n1 = math.floor(a / paso) + 1, math.ceil(b / paso) - 1
        for s in (a, *(i * paso for i in range(n0, n1 + 1)), b):
            t = s * math.tau / 240 * v
            m = min(1.0, (s - a) / 22, (b - s) / 22)                                     # (en las esquinas, nada)
            yield s, m * amp * (.55 * math.sin(2 * t + f[k]) + .33 * math.sin(3 * t + f[k + 4]) + .26 * math.sin(5 * t - f[k]))

    def esquina(cx, cy, rr, g0):
        return [QPointF(cx + math.cos(math.radians(g0 + d)) * rr, cy + math.sin(math.radians(g0 + d)) * rr) for d in (30, 60)]
    pts = [QPointF(x0 + s, y0 - d) for s, d in lado(w, q[0], q[1], 0)] + esquina(x1 - q[1], y0 + q[1], q[1], -90)
    pts += [QPointF(x1 + d, y0 + s) for s, d in lado(h, q[1], q[2], 1)] + esquina(x1 - q[2], y1 - q[2], q[2], 0)
    pts += [QPointF(x0 + s, y1 + d) for s, d in lado(w, q[3], q[2], 2)][::-1] + esquina(x0 + q[3], y1 - q[3], q[3], 90)
    pts += [QPointF(x0 - d, y0 + s) for s, d in lado(h, q[0], q[3], 3)][::-1] + esquina(x0 + q[0], y0 + q[0], q[0], 180)
    return _suave(pts)


def _suave(pts):
    s, n = QPainterPath(), len(pts)
    s.moveTo((pts[-1] + pts[0]) / 2)
    for i in range(n):
        s.quadTo(pts[i], (pts[i] + pts[(i + 1) % n]) / 2)
    s.closeSubpath()
    return s


@lru_cache(maxsize=24)
def anillo(semilla, amp=.045):
    """El borde ondulado de una capa del túnel, de radio 1: los mismos 6, 11 y 18 lóbulos del GO."""
    f, n, pts = (semilla * 1.7, semilla * 2.9 + 1, semilla * .8 + 2), 48, []
    for i in range(n):
        a = i * math.tau / n
        q = 1 + amp * (.52 * math.sin(6 * a + f[0]) + .34 * math.sin(11 * a - f[1]) + .2 * math.sin(18 * a + f[2]))
        pts.append(QPointF(math.cos(a) * q, math.sin(a) * q))
    return _suave(pts)


def capa(semilla, x, y, rx, ry, giro=0.0, amp=.045):
    t = QTransform()
    t.translate(x, y)
    t.scale(rx, ry)
    t.rotate(giro)
    return t.map(anillo(semilla, amp))


@lru_cache(maxsize=4)
def _hebras(dpr):
    """La fibra del papel, transparente: hebras cortas casi horizontales, claras y oscuras, que casan por los bordes. Una sola loseta para todos los colores."""
    n = 240                                                # (= nueve.PERIODO)
    im = QImage(round(n * dpr), round(n * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    p, g = QPainter(im), random.Random(5)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for tono, alfa, cuantas in (('#FFFFFF', .13, 380), (VINO, .06, 420)):
        p.setPen(QPen(color(tono, alfa), .6))
        rayas = []
        for _ in range(cuantas):
            x, y, l, d = g.uniform(0, n), g.uniform(2, n - 2), g.uniform(3, 14), g.uniform(-1.0, 1.0)
            rayas += [QLineF(x + i, y, x + i + l, y + d) for i in ((0, -n) if x + l > n else (0,))]
        p.drawLines(rayas)
    p.end()
    return im


@lru_cache(maxsize=40)
def fibra(c, dpr):
    """La loseta de papel de ese color. En los oscuros la fibra va más floja: clara sobre rojo se comía el texto y parecía madera."""
    h = _hebras(dpr)
    im = QImage(h.size(), QImage.Format.Format_RGB32)
    im.setDevicePixelRatio(dpr)
    im.fill(QColor(c))
    p = QPainter(im)
    p.setOpacity(1.0 if luz(c) > .4 else .34)
    p.drawImage(0, 0, h)
    p.end()
    return im


def brocha(p, c):
    return QBrush(fibra(QColor(c).name(), round(p.device().devicePixelRatioF(), 2)))      # (Qt ya tiene en cuenta la escala de la loseta)


def sombra(p, s, dy=4.0, blanda=7.0, alfa=.42):
    """La sombra de verdad de un recorte: pintada en pequeño y ampliada dos veces, que la difumina."""
    b = s.boundingRect().adjusted(-blanda * 2, -blanda * 2, blanda * 2, blanda * 2)
    k = 2.2 / blanda
    im = QImage(max(2, math.ceil(b.width() * k)), max(2, math.ceil(b.height() * k)), QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.scale(im.width() / b.width(), im.height() / b.height())
    q.translate(-b.x(), -b.y())
    q.fillPath(s, color('#1C0407', alfa))
    q.end()
    im = difumina(im)
    p.drawImage(b.translated(0, dy), im, QRectF(im.rect()))


def papel(p, s, cara, grueso=1.8, filo=FILO, brillo=1.1):
    """Una hoja: su grosor por debajo, la cara con fibra y el canto encendido."""
    p.setPen(NADA)
    if grueso:
        p.setBrush(mezcla(cara, '#7A2A18', .5))
        p.drawPath(s.translated(0, grueso))
    p.setBrush(brocha(p, cara))
    p.drawPath(s)
    if brillo:
        p.setBrush(SIN)
        p.setPen(QPen(color(filo, .95), brillo))
        p.drawPath(s)
        p.setPen(NADA)


def hueco(p, s, fondo, hondo=3.0, filo=FILO):
    """Un agujero en el papel: se ve la capa de debajo, con la sombra que echa el borde de arriba."""
    p.setPen(NADA)
    p.setBrush(color(filo, .9))
    p.drawPath(s.translated(0, 1.1))
    p.setBrush(mezcla(fondo, VINO, .55))
    p.drawPath(s)
    for i in (1, 2, 3):                                    # a pasos, cada vez más claro
        p.setBrush(mezcla(fondo, VINO, .55 - .55 * i / 3))
        p.drawPath(s.intersected(s.translated(0, hondo * i / 3)))


def tunel(p, x, y, radio, semilla=0, giro=0.0, capas=CAPAS, centro=HUESO, ry=1.0, pasos=(1, .845, .69, .535, .38)):
    """El cañón del GO en un círculo: de fuera adentro, cada capa con su filo, su cara y la sombra que le cae de la de encima."""
    n = len(capas)
    p.setPen(NADA)
    f, fina = max(.6, radio * .022), p.device().devicePixelRatioF() >= 1.5 and radio > 120
    for i, c in enumerate((*capas, centro)):
        q = radio * pasos[i]
        if q < 1:
            continue
        g, amp = giro * (1 if i % 2 else -1), round(.045 + .012 * i / n, 3)
        for col, dq, dy in ((FILO, f, 0), (mezcla(c, VINO, .5 if i < n else .3), 0, 0), (mezcla(c, VINO, .2 if i < n else .12), -radio * .025, radio * .022), (c, -radio * .05, radio * .045)):
            p.setBrush(QColor(col))
            p.setRenderHint(p.RenderHint.Antialiasing, not fina or col in (FILO, c))
            p.drawPath(capa(semilla + i, x, y + dy, q + dq, (q + dq) * ry, g, amp))
    p.setRenderHint(p.RenderHint.Antialiasing, True)


@lru_cache(maxsize=2)
def calado(texto, letra, ancho, alto, dpr):
    """La palabra recortada en la hoja: por las letras se ve el fondo rojo, con la sombra que echa el papel de arriba y el filo de abajo encendido."""
    f = QFont()
    f.fromString(letra)
    f.setPixelSize(200)
    s = QPainterPath()
    s.addText(0, 0, f, texto)
    s.setFillRule(Qt.FillRule.WindingFill)
    b = s.boundingRect()
    z = min(ancho / max(1.0, b.width()), alto / max(1.0, b.height()))
    s = (QTransform.fromTranslate(-b.center().x(), -b.center().y()) * QTransform.fromScale(z, z)).map(s)
    w, h, hondo = b.width() * z + 12, b.height() * z + 12, max(5.0, 16 * z)
    im = QImage(round(w * dpr), round(h * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(w / 2, h / 2)
    p.fillPath(s, QColor(FUEGO))
    velo = QImage(im.size(), im.format())                  # la misma letra, para sacar de ella la sombra desplazada
    velo.setDevicePixelRatio(dpr)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
    for i, a in ((3, .34), (2, .42), (1, .55)):            # la sombra del papel, a pasos: todo menos la letra corrida hacia abajo
        velo.fill(color('#2A060A', a))
        q = QPainter(velo)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        q.translate(w / 2 + hondo * .2 * i / 3, h / 2 + hondo * i / 3)
        q.fillPath(s, QColor('#000000'))
        q.end()
        p.drawImage(QPointF(-w / 2, -h / 2), velo)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOver)
    p.fillPath(s.translated(0, 2.2), QColor('#FFFFFF'))
    p.end()
    return im


def avion(p, x, y, z, giro, espejo=False, sombra=9.0):
    """El avión de papel: sus cuatro pliegues y la sombra que deja caer."""
    g = QTransform()
    g.translate(x, y)
    g.scale(-z if espejo else z, z)
    g.rotate(giro)
    p.setPen(NADA)
    for pts, c, d in ((((28, 0), (-26, -19), (-15, 0)), '#1C0407', sombra), (((28, 0), (-26, -19), (-16, -1)), HUESO, 0), (((28, 0), (-16, -1), (-18, 14)), '#D9A27E', 0), (((28, 0), (-16, -1), (-27, 8)), '#F3DCC4', 0)):
        p.setBrush(color(c, .25 if d else 1))
        p.drawPolygon(g.map(QPolygonF([QPointF(*v) for v in pts])).translated(d * .4, d))


class Momentos(Piel):
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.9, 0.65, 2.2
    # (tamaño del agujero ya cerrado, color) de cada hoja del túnel, de la de delante a la del fondo; la del fondo se cierra del todo y lleva la palabra
    HOJAS = ((1.24, GRANA), (1.09, ROJO), (.96, TERRA), (.84, MELO), (0.0, CREMA))

    def _hoja(self, p, r, i, k, delante=9.0, quieta=True, im=None):
        """Una hoja que tapa la ventana menos su agujero ondulado de tamaño k (1 = la elipse que toca los lados). `delante`: el agujero de la de encima, que tapa todo lo
        demás. Moviéndose va sin suavizar y solo se pinta el aro que se ve: cuesta la cuarta parte, y a esa velocidad no se nota."""
        if k > 1.56 or k > delante + .02:
            return
        c, w, h = r.center(), r.width() / 2, r.height() / 2
        m, giro, s = min(w, h), (k - self.HOJAS[i][0]) * (26 if i % 2 else -26), None
        p.setPen(NADA)

        def aro(a, b):
            t = capa(i + 1, c.x(), c.y(), max(.5, w * a), max(.5, h * a), giro)
            if b < 1.5:
                t.addPath(capa(i + 1, c.x(), c.y(), w * b, h * b, giro))
            else:
                t.addRect(r.adjusted(-2, -2, 2, 2))
            return t
        if k > .02:                                        # la sombra, a pasos, sobre lo que haya detrás
            p.setRenderHint(p.RenderHint.Antialiasing, False)
            p.setBrush(color('#1C0407', .17))
            for d in (.075, .042):
                t = capa(i + 1, c.x(), c.y() + m * d * .7, max(.5, w * (k - d * .55)), max(.5, h * (k - d * .55)), giro)
                t.addPath(capa(i + 1, c.x(), c.y(), w * (k + .02), h * (k + .02), giro))
                p.drawPath(t)
            p.setRenderHint(p.RenderHint.Antialiasing, quieta)
            p.setBrush(QColor(FILO if i < 4 else '#FFFFFF'))
            p.drawPath(aro(k, 9.0 if quieta else k + .04))
            p.setBrush(QColor(self.HOJAS[i][1]))
            s = aro(k + .022, 9.0 if quieta else max(k + .05, delante + .12))
            p.drawPath(s)
            p.setRenderHint(p.RenderHint.Antialiasing, True)
        else:
            p.fillRect(r.adjusted(-1, -1, 1, 1), QColor(self.HOJAS[i][1]))
        if im is not None:                                 # la palabra es parte de la hoja: donde ya no hay hoja, no hay letra
            p.save()
            if s is not None:
                p.setClipPath(s, Qt.ClipOperation.IntersectClip)
            z = 2 * im.devicePixelRatio()
            p.drawImage(QPointF(round(c.x() - im.width() / z), round(c.y() - im.height() / z)), im)
            p.restore()

    @lru_cache(maxsize=1)
    def _foto(self, w, h, dpr, titulo, letra):
        """El túnel cerrado y quieto: así, mientras se cambia la página, el cuadro no cuesta nada."""
        im = QImage(round(w * dpr), round(h * dpr), QImage.Format.Format_RGB32)
        im.setDevicePixelRatio(dpr)
        p, r = QPainter(im), QRectF(0, 0, w, h)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i in (4, 3, 2, 1, 0):
            self._hoja(p, r, i, self.HOJAS[i][0], im=self._titulo(r, dpr, titulo, letra) if i == 4 else None)
        p.end()
        return im

    def _titulo(self, r, dpr, titulo, letra):
        return calado(titulo, letra, round(r.width() * .74), round(r.height() * .36), dpr)

    def transicion(self, p, r, u, sentido, titulo, fuente):
        """Las hojas del túnel se cierran una tras otra; la última lleva el nombre calado. Al salir se atraviesa: se abren de dentro afuera."""
        if u <= 0.0 or u >= 1.0:
            return
        dpr, letra = round(p.device().devicePixelRatioF(), 2), fuente.toString()
        im = self._titulo(r, dpr, titulo, letra)           # (se pinta en el primer cuadro, cuando aún no se mueve nada)
        p.save()
        p.setClipRect(r)
        if .44 <= u <= .555:
            p.drawImage(r.topLeft(), self._foto(math.ceil(r.width()), math.ceil(r.height()), dpr, titulo, letra))
        else:
            ks, quietas = [], []
            for i in range(5):
                fin = self.HOJAS[i][0]
                if u < .5:
                    q = tramo(u, .03 * i, .03 * i + (.27 if i < 4 else .30))
                    ks.append(1.6 + (fin - 1.6) * (1.0 if q >= 1 else muelle(q * 1.2) if i < 4 else vaiven(q)))
                else:
                    a = (.556, .66, .70, .74, .78)[4 - i]
                    q = tramo(u, a, a + .215)
                    ks.append(fin + (1.6 - fin) * q * (.4 + .6 * q))
                quietas.append(dpr < 1.5 and (q >= .8 if u < .5 else q <= 0))
            for i in (4, 3, 2, 1, 0):
                self._hoja(p, r, i, ks[i], ks[i - 1] if i else 9.0, quietas[i], im if i == 4 else None)
        q = tramo(u, .20, .86)
        if 0 < q < 1:                                      # un avión de papel la atraviesa, hacia donde se va
            w, h, a = r.width(), r.height(), q + .10 * math.sin(q * math.tau)              # (corre, se queda un momento delante de la palabra y se va)
            avion(p, r.center().x() + sentido * w * (a - .5) * 1.25, r.center().y() + h * (.30 - .52 * a - .16 * math.sin(a * math.pi)), min(w, h) * (.0016 + .0030 * a), (-20 - 14 * math.cos(a * math.pi)), sentido < 0, min(w, h) * .05)
        if u > .97:
            Momentos._foto.cache_clear()                   # (son varios megas: no se quedan)
        p.restore()

    def golpe(self, p, centro, u, tam, semilla=0):
        """El papel se abre en ondas desde donde se pulsó y saltan recortes."""
        if u <= 0 or u >= 1:
            return
        p.save()
        p.setPen(NADA)
        x, y = centro.x(), centro.y()
        for i, c in enumerate((GRANA, FUEGO, MELO, HUESO)):
            a, b = sale(tramo(u, .05 * i, .62 + .06 * i)), sale(tramo(u, .10 + .05 * i, .74 + .07 * i))
            q, q2 = tam * (.80 - .13 * i) * a, tam * (.80 - .13 * i) * b
            if a <= 0 or b >= .985:
                continue
            for dy, col, fuera, dentro in ((tam * .03, color('#1C0407', .28 * (1 - b)), q, q2), (0, FILO, q, q2), (0, c, q, q2 * 1.03 + 1.2)):
                s = capa(semilla % 5 + i, x, y + dy, fuera, fuera, -25 * u, .06)
                s.addPath(capa(semilla % 5 + i, x, y + dy, min(dentro, fuera), min(dentro, fuera), -25 * u, .06))
                p.setBrush(QColor(col))
                p.drawPath(s)
        for i in range(12):
            a, d = i * 2.39996 + semilla, tam * (.5 + .42 * ((i * 37 + semilla) % 11) / 10) * sale(u * 1.1)
            self._recorte(p, x + math.cos(a) * d, y + math.sin(a) * d * .9 + tam * .25 * u * u, tam * (.07 + .05 * (i % 3)) * min(1, u * 8) * (1 - tramo(u, .6, 1) ** 2), i, u * 5 + i)
        p.restore()

    def _recorte(self, p, x, y, lado, i, fase):
        """Un trozo de papel que cae dando vueltas: cambia de cara al girar."""
        if lado < .6:
            return
        c, gira = (MELO, FUEGO, CREMA, ROJO, '#F2B04B')[i % 5], math.cos(fase * 1.7)
        t = QTransform()
        t.translate(x, y)
        t.rotate(fase * 47)
        t.scale(lado, lado * (.25 + .75 * abs(gira)))
        q = t.map(QPolygonF([QPointF(-.6, -.42), QPointF(.1, -.52), QPointF(.62, -.3), QPointF(.5, .4), QPointF(-.1, .5), QPointF(-.56, .34)]))
        p.setPen(NADA)
        p.setBrush(color('#1C0407', .22))
        p.drawConvexPolygon(q.translated(lado * .12, lado * .3))
        p.setBrush(QColor(c) if gira > 0 else mezcla(c, VINO, .3))
        p.drawConvexPolygon(q)

    def cargando(self, p, r, e, v=None):
        if v is not None:
            h = min(26.0, r.height() * .5)
            return self._tira(p, QRectF(r.x(), r.center().y() - h / 2, r.width(), h), lim(v), e.t)
        q, n, c = min(r.width(), r.height()) * .5, 5, r.center()                          # el túnel, que no deja de entrar
        vuelta, f = divmod(e.t * .6, 1.0)
        p.setPen(NADA)
        p.setBrush(color('#1C0407', .18))
        p.drawEllipse(c + QPointF(0, q * .06), q * 1.03, q * 1.03)
        for j in range(n + 1):                             # de la hoja más grande a la más chica; al llegar una al centro, otra sale por fuera
            k = (1 - (j - 1 + f) / n if j else 1.0) ** 1.2
            if k <= .06:
                continue
            i = int(j - 1 - vuelta) % 4
            col = (GRANA, FUEGO, MELO, ROJO)[i]
            for tono, dq, dy in ((FILO, 1, 0), (mezcla(col, VINO, .45), .955, 0), (col, .89, .05)):
                p.setBrush(QColor(tono))
                p.drawPath(capa(i, c.x(), c.y() + q * k * dy, q * k * dq, q * k * dq, 40 * (1 - k)))
        p.setBrush(QColor(HUESO))
        p.drawEllipse(c, q * .1, q * .1)

    def logrado(self, p, r, u):
        """En medio de la ventana se abre el túnel, sube la luz del fondo, asoma el visto recortado y salen volando los papeles."""
        if u <= 0 or u >= 1:
            return
        p.save()
        p.setClipRect(r)
        c, m = r.center(), min(r.width(), r.height())
        fin = tramo(u, .74, .97)
        fin = fin * fin * (2.6 * fin - 1.6)                # (coge aire antes de cerrarse)
        abre = [muelle(tramo(u, .035 * i, .035 * i + .34) * 1.2) * max(0.0, 1 - fin) for i in range(5)]
        if abre[0] > .02:
            p.setPen(NADA)
            for d, a in ((1.075, .14), (1.03, .22)):               # la sombra del labio de la página
                p.setBrush(color('#1C0407', a))
                p.drawPath(capa(0, c.x(), c.y() + m * .012, m * .45 * abre[0] * d, m * .45 * abre[0] * d, 22 * u))
            tunel(p, c.x(), c.y(), m * .44, 0, -22 * u, (GRANA, ROJO, FUEGO, MELO), pasos=[(1 - .125 * i) * abre[i] for i in range(5)])
        for i in range(28):
            q = tramo(u, .12 + (i % 6) * .014, .95)
            if 0 < q < 1:
                a, v0 = i * 2.39996, .5 + .62 * ((i * 53) % 17) / 16
                self._recorte(p, c.x() + math.cos(a) * v0 * m * 1.05 * sale(q * .95) + m * .03 * math.sin(q * 14 + i), c.y() + math.sin(a) * v0 * m * .66 * sale(q * .95) + m * .62 * q * q,
                              m * (.028 + .03 * (i % 4) / 3) * (1 - tramo(q, .8, 1) ** 2), i, q * 9 + i)
        k = muelle(tramo(u, .16, .42) * 1.3) * max(0.0, 1 - fin * 1.15)
        if k > .02:                                        # el visto, de cartón, flotando sobre la luz
            t = QTransform()
            t.translate(c.x(), c.y() + m * .004)
            t.rotate(-24 * (1 - k))
            t.scale(m * .185 * k, m * .185 * k)
            s = t.map(visto())
            p.setPen(NADA)
            for d, a in ((.045, .13), (.032, .16), (.019, .2)):
                p.setBrush(color('#5A1519', a))
                p.drawPath(s.translated(m * d * .25, m * d * k))
            for d, col in ((.008, GRANA), (0, FUEGO)):
                p.setBrush(QColor(col))
                p.drawPath(s.translated(0, m * d))
        p.restore()

    def vacio(self, p, r, e):
        """Un avión de papel que entra y sale del túnel."""
        k, t = min(r.width() / 330, r.height() / 210), e.t
        if k < .12:
            return
        p.save()
        p.translate(r.center())
        p.scale(k, k)
        p.setPen(NADA)
        giro = 3 * math.sin(t * .4)
        for d, a in ((1.05, .10), (1.02, .14)):
            p.setBrush(color('#1C0407', a))
            p.drawPath(capa(3, 0, 3, 98 * d, 90 * d, giro))
        tunel(p, 0, 0, 96, 3, giro, (GRANA, ROJO, FUEGO, MELO), ry=.92, pasos=[1 - .148 * i + .012 * math.sin(t * 1.3 - i * .9) for i in range(5)])

        def sitio(a):                                      # un ocho tumbado: por delante es grande; por detrás, pequeño
            return QPointF(126 * math.cos(a), 40 * math.sin(a * 2) - 6)
        a = t * .85
        x, z = sitio(a), 1.12 - .52 * (.5 - .5 * math.sin(a))
        q = QPen(color(GRANA, .75), 2.2, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.RoundCap)
        q.setDashPattern([.1, 3.6])
        p.setPen(q)
        p.setBrush(SIN)
        p.drawPolyline(QPolygonF([sitio(a - .11 * i) for i in range(3, 13)]))
        p.setPen(NADA)
        dx, dy = -math.sin(a) * 126, 80 * math.cos(a * 2)
        avion(p, x.x(), x.y(), z, math.degrees(math.atan2(dy, abs(dx) + 30)) * .7, dx < 0)
        p.restore()


@lru_cache(maxsize=1)
def visto():
    s = QPainterPath()
    s.addPolygon(QPolygonF([QPointF(-.62, .02), QPointF(-.40, -.20), QPointF(-.14, .07), QPointF(.42, -.52), QPointF(.64, -.29), QPointF(-.13, .50)]))
    s.closeSubpath()
    return s
