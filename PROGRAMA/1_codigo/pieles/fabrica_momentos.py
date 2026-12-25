# CineCaptions · By Cinema Productions
# 1_codigo/pieles/fabrica_momentos.py — v6.14: «Fábrica de palabras», los momentos grandes: globos que se hinchan, caen, rebotan y se van volando. Lo de hinchar, en fabrica_globos.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPainterPathStroker, QPen, QPolygonF, QTransform

from pieles.base import Piel, color, placa, poner_placa
from pieles.fabrica_globos import (AZUL, BLANCO, MENTA, NADA, NOCHE, ROSA, SIN, SOL, TOMATE, circulo, destello, gajos, infla, lim, luces, muelle, pastilla, rotulo, sale, sombra, tono_sombra,
                                   tramo, vaiven)

VIOLETA = '#6A35FF'
CARTELES = (('#EE4630', (BLANCO, SOL, BLANCO, ROSA), (SOL, ROSA)), ('#F4518F', (BLANCO, SOL, BLANCO, NOCHE), (SOL, VIOLETA)), ('#0E9A6C', (BLANCO, SOL, BLANCO, ROSA), (ROSA, SOL)), (VIOLETA, (BLANCO, SOL, BLANCO, ROSA), (ROSA, SOL)))


def _globo(p, r, tono):
    """Un globo de fiesta, con su nudo."""
    w, h = r.width(), r.height()
    c = QPointF(r.center().x(), r.y() + h * .45)
    s = QPainterPath(QPointF(c.x(), r.y()))
    s.cubicTo(QPointF(r.right() + w * .02, r.y()), QPointF(r.right() + w * .02, r.y() + h * .58), QPointF(c.x(), r.y() + h * .91))
    s.cubicTo(QPointF(r.x() - w * .02, r.y() + h * .58), QPointF(r.x() - w * .02, r.y()), QPointF(c.x(), r.y()))
    n = QPainterPath()
    n.addPolygon(QPolygonF([QPointF(c.x(), r.y() + h * .885), QPointF(c.x() + w * .08, r.y() + h * .97), QPointF(c.x() - w * .08, r.y() + h * .97)]))
    n.closeSubpath()
    infla(p, n, tono, w * .05)
    infla(p, s, tono, w * .42)
    destello(p, r.x() + w * .22, r.y() + h * .22, w * .10, w * .09, .95, -50)


def _pelota(p, r):
    c, q = r.center(), r.width() / 2
    gajos(p, c.x(), c.y(), q, 20, (BLANCO, ROSA, BLANCO, NOCHE, BLANCO, SOL), n=12)
    infla(p, circulo(c.x() - q * .1, c.y() - q * .12, q * .17), BLANCO, q * .1)
    luces(p, circulo(c.x(), c.y(), q), q * .85, c.x(), c.y(), q)
    destello(p, c.x() - q * .5, c.y() - q * .5, q * .2, q * .16, .95, -36)


def _bola(p, r, tono):
    c, q = r.center(), r.width() / 2
    infla(p, circulo(c.x(), c.y(), q), tono, q * .75)
    destello(p, c.x() - q * .55, c.y() - q * .54, q * .22, q * .15, .95, -36)


def _bien(p, r):
    """El visto, un globo amarillo retorcido."""
    c, q = r.center(), r.width() / 2
    s = QPainterPath(c + QPointF(-q * .55, q * .05))
    s.lineTo(c + QPointF(-q * .14, q * .44))
    s.lineTo(c + QPointF(q * .60, -q * .42))
    g = QPainterPathStroker()
    g.setWidth(q * .40)
    g.setCapStyle(Qt.PenCapStyle.RoundCap)
    g.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    s = g.createStroke(s).simplified()
    sombra(p, s, q * .08, q * .10, .5)
    infla(p, s, BLANCO, q * .19)
    destello(p, c.x() + q * .36, c.y() - q * .32, q * .16, q * .07, .95, -49)


def _perro(p, r, parte):
    """El perro de globos, por partes para poder menearlas: 0 cuerpo y patas · 1 cabeza · 2 cola."""
    k = r.width() / 300

    def salchicha(x0, y0, x1, y1, g, tono=ROSA, brillo=True):
        a, largo = math.degrees(math.atan2(y1 - y0, x1 - x0)), math.hypot(x1 - x0, y1 - y0)
        m = QTransform()
        m.translate(r.x() + x0 * k, r.y() + y0 * k)
        m.rotate(a)
        s = m.map(pastilla(QRectF(-g * k / 2, -g * k / 2, (largo + g) * k, g * k), g * k / 2))
        infla(p, s, tono, g * k * .46)
        if brillo:
            destello(p, r.x() + (x0 + (x1 - x0) * .28) * k + (g * .22 * math.sin(math.radians(a)) - g * .06) * k, r.y() + (y0 + (y1 - y0) * .28) * k - g * .24 * abs(math.cos(math.radians(a))) * k, g * .34 * k, g * .13 * k, .9, a if abs(a) < 90 else a - 180)
    lejos = '#E4558F'
    if parte == 0:
        salchicha(206, 122, 216, 166, 26, lejos, False)
        salchicha(126, 122, 134, 166, 26, lejos, False)
        salchicha(122, 108, 200, 108, 46)
        salchicha(196, 124, 190, 170, 28)
        salchicha(110, 124, 104, 170, 28)
    elif parte == 1:
        salchicha(98, 50, 118, 18, 22, lejos, False)
        salchicha(108, 98, 94, 62, 26)
        salchicha(80, 60, 44, 70, 30)
        salchicha(86, 48, 72, 14, 23)
        infla(p, circulo(r.x() + 25 * k, r.y() + 75 * k, 7.5 * k), NOCHE, 5 * k, luces=.7)
    else:
        salchicha(214, 96, 238, 60, 16)
        infla(p, circulo(r.x() + 243 * k, r.y() + 51 * k, 10.5 * k), ROSA, 8 * k)


def bolita(p, x, y, q, tono, sx=1.0, sy=1.0):
    """Una bola pequeña y barata, para cuando hay muchas: sombra propia, cara y brillo."""
    if q < .6:
        return
    p.setPen(NADA)
    p.setBrush(tono_sombra(tono))
    p.drawEllipse(QPointF(x, y), q * sx, q * sy)
    p.setBrush(QColor(tono))
    p.drawEllipse(QPointF(x - q * .10 * sx, y - q * .13 * sy), q * .87 * sx, q * .85 * sy)
    p.setBrush(color('#FFFFFF', .9))
    p.drawEllipse(QPointF(x - q * .40 * sx, y - q * .44 * sy), q * .22 * sx, q * .17 * sy)


def bote(q, botes=((0, 1.0), (.46, .42), (.74, .16))):
    """La altura de algo que se suelta: 1 → 0 y dos rebotes. Devuelve (altura, cuánto hace que tocó el suelo)."""
    if q < .34:
        return 1 - (q / .34) ** 2, -1.0
    q = (q - .34) / .66
    for (a, h), b in zip(((0.0, .30), (.46, .10), (.76, .025)), (.46, .76, 1.0)):
        if q < b:
            z = (q - a) / (b - a)
            return h * 4 * z * (1 - z), (q - a)
    return 0.0, 1.0


class Momentos(Piel):
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 1.0, 0.6, 2.4

    def _sprite(self, p, pinta, x, y, w, h, giro=0.0, sx=1.0, sy=1.0, *datos, base=160):
        """Un globo ya hinchado, puesto con su giro y su aplaste (siempre sale de la misma imagen, de `base` px)."""
        im = placa(pinta, base, round(base * h / w), round(p.device().devicePixelRatioF(), 2), *datos)
        self._poner(p, im, x, y, w / base * sx, w / base * sy, giro)

    @staticmethod
    def _poner(p, im, x, y, sx, sy, giro):
        """Quieta y a su tamaño, se copia tal cual (barato); moviéndose, girada o aplastada, y sin suavizar si la pantalla es fina: no da tiempo a verlo y cuesta la tercera parte."""
        d = im.devicePixelRatio()
        w, h = im.width() / d, im.height() / d
        if abs(sx - 1) < .004 and abs(sy - 1) < .004 and abs(giro) < .3:
            p.drawImage(QPointF(round((x - w / 2) * d) / d, round((y - h / 2) * d) / d), im)
            return
        p.save()
        p.setRenderHint(p.RenderHint.SmoothPixmapTransform, d < 1.5)
        p.translate(x, y)
        p.rotate(giro)
        p.scale(sx, sy)
        p.drawImage(QPointF(-w / 2, -h / 2), im)
        p.restore()

    def _globazo(self, p, x, y, q, tono, r):
        """Un globo gigantesco: si ya tapa la ventana, un color liso (como el fondo del GO)."""
        lejos = max(math.hypot(a - x, b - y) for a in (r.x(), r.right()) for b in (r.y(), r.bottom()))
        if q >= lejos * 1.18:
            p.fillRect(r.adjusted(-1, -1, 1, 1), QColor(tono))
            return
        p.setPen(NADA)
        p.setRenderHint(p.RenderHint.Antialiasing, q < 520)                              # (enorme y creciendo a toda prisa: suavizar su filo no se ve y cuesta 2 ms)
        p.setBrush(tono_sombra(tono))
        p.drawEllipse(QPointF(x, y), q, q)
        p.setBrush(QColor(tono))
        p.drawEllipse(QPointF(x - q * .035, y - q * .05), q * .955, q * .945)
        p.setRenderHint(p.RenderHint.Antialiasing, True)
        if q > lejos:                                      # (el brillo ya quedaría fuera)
            return
        p.setBrush(SIN)
        p.setPen(QPen(color('#FFFFFF', .92), q * .05, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        m = q * .80
        p.drawArc(QRectF(x - m, y - m, 2 * m, 2 * m), 122 * 16, 26 * 16)
        p.drawArc(QRectF(x - m, y - m, 2 * m, 2 * m), 111 * 16, 1 * 16)
        p.setPen(NADA)

    def transicion(self, p, r, u, sentido, titulo, fuente):
        """Tres globos se hinchan uno dentro de otro hasta llenarlo todo; caen las letras, se apretujan y rebotan. Al salir saltan fuera, el globo se deshincha y se va botando."""
        if u <= 0.0 or u >= 1.0:
            return
        base, tonos, antes = CARTELES[sum(map(ord, titulo)) % 4]
        c, w, h, m = r.center(), r.width(), r.height(), min(r.width(), r.height())
        dpr = round(p.device().devicePixelRatioF(), 2)
        piezas = rotulo(titulo, fuente.toString(), round(w * .93), round(h * .44), dpr, tonos)            # (en el primer cuadro, aún quieto)
        diag, n = math.hypot(w, h), len(piezas)
        p.save()
        p.setClipRect(r)
        if u < .56:
            y0 = r.bottom() + m * .1
            for i, tono in enumerate((*antes, base)):
                q = tramo(u, .055 * i, .055 * i + .27)
                if q > 0 and (i == 2 or tramo(u, .055 * (i + 1), .055 * (i + 1) + .27) < 1):
                    self._globazo(p, c.x() + (1 - i) * w * .22 * sentido, y0, diag * 1.42 * (.04 + .96 * vaiven(q) ** 1.15), tono, r)
        else:
            q = tramo(u, .575, .80)                        # se deshincha hasta ser una pelota…
            z = tramo(u, .78, 1.0)                         # …que se va botando
            tam = m * .085 + (diag * .75 - m * .085) * (1 - vaiven(q)) ** 1.6
            suelo = r.bottom() - m * .085
            x = c.x() - sentido * w * (.62 * z ** 1.2)
            y = c.y() + (suelo - c.y()) * vaiven(q) ** 2 - abs(math.sin(z * math.pi * 2)) * m * .26 * (1 - .45 * z)
            self._globazo(p, x, y, tam, base, r)
        n = len(piezas)
        # (x, y, tamaño, qué es) de los globos que se amontonan: los de atrás, por encima de la palabra; los de delante, abajo y a medias fuera
        atras = ((-.41, -.33, .30, SOL), (.42, -.30, .36, None), (-.10, -.40, .20, None), (.16, -.37, .27, ROSA))
        delante = ((-.44, .40, .40, None), (-.21, .45, .28, ROSA), (.01, .43, .34, SOL), (.24, .46, .27, None), (.45, .39, .42, BLANCO))

        def monton(lista, ini):
            for i, (x, y, tam, tono) in enumerate(lista):
                q = tramo(u, ini + .022 * ((i * 3) % 5), ini + .022 * ((i * 3) % 5) + .24)
                f = tramo(u, .565 + .018 * i, .80 + .018 * i)
                if q <= 0 or f >= 1:
                    continue
                alto, hace = bote(q)
                plof = math.exp(-9 * hace) * math.cos(hace * 28) * .13 if hace >= 0 else -.07
                px, tam = c.x() + x * w * (1 + 1.1 * f), round(tam * m / 8) * 8.0
                py = c.y() + y * h - alto * h * 1.1 - h * .8 * math.sin(math.pi * lim(f * .6)) + h * 1.3 * f * f
                self._sprite(p, _pelota if tono is None else _bola, px, py, tam, tam, (70 * (1 - q) + 220 * f) * (-1) ** i if tono is None else 0, 1 + plof, 1 - plof, *(() if tono is None else (tono,)), base=round(tam))
        monton(atras, .13)
        for i, (im, x, y, a, b) in enumerate(piezas):
            q = tramo(u, .16 + .09 * i / max(1, n), .16 + .09 * i / max(1, n) + .22)
            if q <= 0:
                continue
            alto, hace = bote(q)
            plof = math.exp(-9 * hace) * math.cos(hace * 30) * .20 if hace >= 0 else -.10        # se estira al caer y se aplasta al tocar
            f = tramo(u, .555 + .10 * i / max(1, n), .84 + .10 * i / max(1, n))
            if f >= 1:
                continue
            agacha = math.sin(math.pi * lim(f / .22)) * .22 if f < .22 else -.08
            f = max(0.0, (f - .22) / .78)
            plof = plof if f <= 0 and agacha == 0 else plof + agacha
            sx, sy = 1 + plof, 1 - plof
            px = c.x() + x + (x * .9 + sentido * w * .06) * f
            py = c.y() + y - h * .03 - alto * h * .95 - h * .75 * math.sin(math.pi * lim(f * .62)) + h * 1.15 * f * f + b * (1 - sy) / 2
            suelo = c.y() + b * .5 + h * .012
            if alto < .5 and u < .64:                      # la sombra de contacto, que se encoge al subir
                k = (1 - alto * 1.6) * (1 - tramo(u, .57, .63))
                p.setPen(NADA)
                for z, al in ((1.0, .10), (.78, .13)):
                    p.setBrush(color('#2A0716', al * lim(k)))
                    p.drawEllipse(QPointF(c.x() + x + a * .06, suelo + y * .4), a * .52 * z * lim(k + .2), h * .022 * z)
            self._poner(p, im, px, py, sx, sy, math.sin(i * 1.9 + .6) * 14 * (1 - min(1.0, q * 1.5)) + (40 * (-1) ** i) * f)
        monton(delante, .19)
        p.restore()

    def golpe(self, p, centro, u, tam, semilla=0):
        """¡Pum! Un globo que revienta: el estallido, los trozos de goma y las bolas que llevaba dentro."""
        if u <= 0 or u >= 1:
            return
        p.save()
        p.translate(centro)
        p.setPen(NADA)
        a = sale(u * 2.4)
        b = tramo(u, .16, .46)
        if b < 1:
            for k, tono in ((1.0, SOL), (.72, '#FFFFFF')):
                s = QPainterPath()
                for vuelta, z in ((1, 1.0), (-1, vaiven(b) * 1.02)):
                    pts = [QPointF(math.cos(i * math.pi / 11 + .2 * semilla) * tam * .62 * k * a * z * (1 if i % 2 else .70), math.sin(i * math.pi / 11 + .2 * semilla) * tam * .62 * k * a * z * (1 if i % 2 else .70)) for i in range(22)]
                    s.addPolygon(QPolygonF(pts))
                    s.closeSubpath()
                p.setBrush(QColor(tono))
                p.drawPath(s)
        for i in range(14):
            g = i * 2.39996 + semilla
            d = tam * (.50 + .42 * ((i * 37 + semilla) % 11) / 10) * sale(u * 1.15)
            x, y, z = math.cos(g) * d, math.sin(g) * d + tam * .45 * u * u, min(1, u * 9) * (1 - tramo(u, .62, 1) ** 2)
            if i % 3:
                bolita(p, x, y, tam * (.045 + .035 * (i % 4) / 3) * z, (ROSA, SOL, BLANCO, AZUL, MENTA)[i % 5])
            else:                                          # un trozo de goma, enroscado
                p.save()
                p.translate(x, y)
                p.rotate(g * 57 + 500 * u)
                q = tam * .085 * z
                s = QPainterPath(QPointF(-q, 0))
                s.quadTo(QPointF(0, -q * 1.3), QPointF(q, -q * .1))
                s.quadTo(QPointF(q * .1, -q * .3), QPointF(-q, 0))
                p.setBrush(QColor(ROSA))
                p.drawPath(s)
                p.restore()
        p.restore()

    def cargando(self, p, r, e, v=None):
        if v is not None:
            h = min(26.0, r.height() * .5)
            q = QRectF(r.x(), r.center().y() - h / 2, r.width(), h)
            self.barra(p, q, .0)
            d = round(h * 1.3)
            x = q.x() + h * .5 + (q.width() - h) * lim(v)
            self._tira(p, QRectF(q.x(), q.y(), max(h, x - q.x()), h))
            self._rueda(p, x, q.center().y() - h * .10 - 1.5 * abs(math.sin(e.t * 5)), d, -e.t * 90)
            return
        d = min(r.height() * .40, r.width() * .17)         # tres bolas que botan por turnos
        suelo = r.center().y() + d * 1.05
        for i, tono in enumerate((ROSA, SOL, NOCHE)):
            q = (e.t * 1.1 - i * .16) % 1.0
            salto = 4 * (q / .60) * (1 - q / .60) if q < .60 else 0.0
            plof = math.exp(-13 * (q - .60)) * math.cos((q - .60) * 32) if q >= .60 else -.30 * abs(math.cos(math.pi * q / .60))
            sx, sy = 1 + .24 * plof, 1 - .24 * plof
            x = r.center().x() + (i - 1) * d * 1.45
            p.setPen(NADA)
            p.setBrush(color('#0A1050', .18 - .09 * salto))
            p.drawEllipse(QPointF(x, suelo), d * (.50 - .16 * salto), d * .09)
            bolita(p, x, suelo - d * .5 * sy - salto * d * 1.05, d * .5, tono, sx, sy)

    def logrado(self, p, r, u):
        """Suben los globos de fiesta y, en medio, se hincha de golpe un flotador con el visto."""
        if u <= 0 or u >= 1:
            return
        p.save()
        p.setClipRect(r)
        c, w, h, m = r.center(), r.width(), r.height(), min(r.width(), r.height())
        tonos = (ROSA, SOL, BLANCO, TOMATE, MENTA, SOL, ROSA)

        def globos(lista, delante):
            for i in lista:
                q = tramo(u, .02 + (i % 5) * .035, .78 + (i % 4) * .06)
                if not 0 < q < 1:
                    continue
                tam = m * (.13 + .06 * ((i * 7) % 5) / 4) * (1.25 if delante else 1.0)
                x = r.x() + w * ((.05, .95, .17, .84)[i % 4] if delante else (i * .381 + .07) % 1.0) + math.sin(u * 9 + i * 1.7) * m * .02
                y = r.bottom() + tam - (h + 2.6 * tam) * (q + .10 * math.sin(q * math.pi))
                giro = 7 * math.sin(u * 8 + i * 2.1)
                p.setBrush(SIN)
                p.setPen(QPen(color('#FFFFFF', .8), max(1.0, m * .0022)))
                s = QPainterPath(QPointF(x, y + tam * .55))
                s.cubicTo(QPointF(x + tam * .16 * math.sin(u * 11 + i), y + tam * .85), QPointF(x - tam * .16 * math.sin(u * 11 + i), y + tam * 1.1), QPointF(x + tam * .06, y + tam * 1.4))
                p.drawPath(s)
                self._sprite(p, _globo, x, y, tam, tam * 1.22, giro, 1, 1, tonos[i % 7])
        globos(range(0, 9), False)
        fin = tramo(u, .74, .95)
        fin = fin * fin * (2.8 * fin - 1.8)
        k = muelle(tramo(u, .06, .50) * 1.5) * max(0.0, 1 - fin)
        if k > .03:
            q = m * .33 * k
            p.setPen(NADA)
            for z, a in ((1.06, .10), (1.02, .16)):
                p.setBrush(color('#050A3A', a))
                p.drawEllipse(c + QPointF(0, m * .03), q * z, q * z)
            gajos(p, c.x(), c.y(), q, 60 * u, (BLANCO, ROSA), 0, 12)
            self._sprite(p, _luz_medalla, c.x(), c.y(), 2 * q, 2 * q, 0, base=440)
            b = muelle(tramo(u, .17, .58) * 1.5) * max(0.0, 1 - fin * 1.2)
            if b > .03:
                self._sprite(p, _bien, c.x(), c.y() - m * .01, m * .34 * b, m * .34 * b, -30 * (1 - b), base=300)
        for i in range(24):                                # las bolas saltan del centro, caen y rebotan abajo
            t0 = .12 + .16 * ((i * 29) % 13) / 12
            q = tramo(u, t0, t0 + .62)
            if 0 < q < 1:
                a, suelo = ((i * 53) % 17) / 16, h * .48
                y = -h * (.95 + .75 * a) * q + h * (2.2 + .5 * ((i * 11) % 7) / 6) * q * q - h * .04
                if y > suelo:                              # (el rebote: lo que se pasaría del suelo, hacia arriba)
                    y = suelo - (y - suelo) * .42
                bolita(p, c.x() + w * .56 * ((i * .618) % 1.0 - .5) * 1.9 * q ** .8, c.y() + y, m * (.013 + .014 * (i % 4) / 3) * (1 - tramo(q, .85, 1)), (SOL, ROSA, BLANCO, MENTA, TOMATE)[i % 5])
        globos(range(9, 13), True)
        p.restore()

    def vacio(self, p, r, e):
        """Un perro de globos que menea la cola delante de su pelota."""
        k = min(r.width() / 300, r.height() / 200)
        if k < .12:
            return
        t, w = e.t, round(300 * k)
        k = w / 300
        q = QRectF(r.center().x() - 150 * k, r.center().y() - 100 * k, w, round(200 * k))

        def pieza(parte, px, py, giro):
            p.save()
            p.translate(q.x() + px * k, q.y() + py * k)
            p.rotate(giro)
            p.translate(-px * k, -py * k)
            poner_placa(p, QRectF(0, 0, q.width(), q.height()), _perro, parte)
            p.restore()
        p.setPen(NADA)
        for z, a in ((1.0, .10), (.8, .12)):
            p.setBrush(color('#0A1050', a))
            p.drawEllipse(QPointF(q.x() + 158 * k, q.y() + 186 * k), 82 * k * z, 7 * k * z)
        ganas = .5 + .5 * math.sin(t * .9)                 # a ratos la menea más
        pieza(2, 212, 100, 13 * math.sin(t * 9) * ganas)
        pieza(0, 0, 0, 0)
        pieza(1, 108, 96, 3.5 * math.sin(t * 1.7) - 2)
        f = (t * .62) % 1.0
        salto = 4 * f * (1 - f)
        plof = max(0.0, 1 - min(f, 1 - f) * 12) * .16
        p.setPen(NADA)
        p.setBrush(color('#0A1050', .20 - .10 * salto))
        p.drawEllipse(QPointF(q.x() + 30 * k, q.y() + 186 * k), (22 - 7 * salto) * k, 5 * k)
        d = 40 * k
        self._sprite(p, _pelota, q.x() + 30 * k, q.y() + (186 - 20 * (1 - plof) - 52 * salto) * k, d, d, t * 30, 1 + plof, 1 - plof)


def _luz_medalla(p, r):
    c, q = r.center(), r.width() / 2
    luces(p, circulo(c.x(), c.y(), q), q * .55, c.x(), c.y(), q)
    infla(p, circulo(c.x(), c.y(), q * .70), SOL, q * .20)
    destello(p, c.x() - q * .52, c.y() - q * .30, q * .12, q * .06, .95, -52)
