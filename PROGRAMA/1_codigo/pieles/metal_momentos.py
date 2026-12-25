# CineCaptions · By Cinema Productions
# 1_codigo/pieles/metal_momentos.py — v6.14: lo que se mueve en grande en «Metal líquido»: la ola que cambia de página, la salpicadura, el premio y la gota curiosa.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen

from pieles.base import color
from pieles.metal_dibujo import FUNDIDO, LACA, PERLA, POZO, _bola, _curva, _k, _mancha, _pieza, _rebote, _relieve, _u


class Momentos:
    def vacio(self, p, r, e):
        """Una gota curiosa: descansa en su charco, respira, parpadea y sigue con la mirada la gotita que le cae encima."""
        t, k = e.t, min(r.width() / 340, r.height() / 210)
        cx, suelo = r.center().x(), r.bottom() - 26 * k
        c = t % 3.2 / 3.2                                  # la gotita: cuelga, cae y el golpe la aplasta
        golpe = math.exp(-(c - .58) * 9) * math.sin((c - .58) * 46) if c > .58 else 0.0
        p.setPen(Qt.PenStyle.NoPen)
        for co, y, a, b in (('#C2264E', 3, 134, 18.5), ('#FF7A45', 2, 132, 17), ('#FFB27F', 1, 128, 14.5), ('#FFFDFA', -1, 126, 14), (POZO, 1, 122, 12)):
            p.setBrush(QColor(co))
            p.drawEllipse(QPointF(cx, suelo + y * k), (a + 9 * golpe) * k, b * k)
        for i in range(2):                                 # ondas en el charco
            q = c - .58 - i * .08
            if 0 < q < .34:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(color('#FFC9B0', .7 * (1 - q / .34)), 1.6 * k))
                p.drawEllipse(QPointF(cx, suelo + 1 * k), (52 + 200 * q) * k, (6 + 16 * q) * k)
        d = 124 * k
        al = 1 + .025 * math.sin(t * 1.9) - .16 * golpe
        p.save()
        p.translate(cx, suelo + 3 * k)
        p.scale(1 / al ** .8, al)
        _bola(p, QPointF(0, -d * .47), d, '#2B0F10')
        mira = (math.sin(t * .8) * 7 * k, -9 * k * _u(.25, .5, c) * (c < .58))
        ojo = 0.12 if (t * .37) % 1 > .955 or 0 < c - .58 < .07 else 1.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PERLA))
        for s in (-1, 1):
            p.drawRoundedRect(QRectF(s * 13 * k - 4.5 * k + mira[0], -d * .47 - 9 * k * ojo + mira[1], 9 * k, 18 * k * ojo), 4.5 * k, 4.5 * k * min(1, ojo * 2))
        p.restore()
        y0, y1 = r.y() + 4 * k, suelo - d * .94
        if c < .58:
            cae = max(0.0, (c - .34) / .24) ** 2
            g = 17 * k * _rebote(min(1.0, c / .26))
            _bola(p, QPointF(cx, y0 + (y1 - y0) * cae), g, FUNDIDO, 1 + .5 * cae, 90)
        elif c < .86:
            q = (c - .58) / .28
            for i, a in enumerate((-150, -118, -62, -30)):
                v = (58 + 16 * (i % 2)) * k
                _bola(p, QPointF(cx + math.cos(math.radians(a)) * v * q * 1.5, y1 + math.sin(math.radians(a)) * v * q * 1.6 + 120 * k * q * q), 9 * k * (1 - q), FUNDIDO)
        _bola(p, QPointF(cx + 148 * k, suelo + 6 * k), (20 + 1.5 * math.sin(t * 2.3)) * k, '#2B0F10')
        _bola(p, QPointF(cx - 150 * k, suelo + 9 * k), 12 * k, '#2B0F10')

    def cargando(self, p, r, e, v=None):
        y, h = r.center().y(), min(18.0, r.height() * .3)
        if v is not None:                                  # el canal se llena; el frente es una gota que empuja
            q = QRectF(r.x(), y - h / 2, r.width(), h)
            _pieza(p, q, h / 2, 5, POZO, sombra=0.0, hundida=True, onda=0.0)
            w = max(h - 4, (r.width() - 4) * max(0.0, min(1.0, v)))
            _pieza(p, QRectF(r.x() + 2, y - h / 2 + 2, w, h - 4), h / 2 - 2, (h - 4) * .4, FUNDIDO, sombra=0.0, fase=round(e.t * 6) % 12 * .52, onda=.35)
            _bola(p, QPointF(r.x() + 2 + w - h / 2 + 2, y), h * (1.25 + .08 * math.sin(e.t * 5)), PERLA)
            return
        a, D = r.width() / 2 - h, min(26.0, r.height() * .42)
        for i in (4, 3, 2, 1, 0):                          # una gota va y viene; las de detrás la persiguen y se funden con ella al dar la vuelta
            f = e.t * 2.6 - i * .30
            x, vel = math.sin(f + .25 * math.sin(2 * f)), abs(math.cos(f))
            _bola(p, QPointF(r.center().x() + a * x, y + math.sin(f * 2) * 5), D * (1 - .16 * i), FUNDIDO if i else PERLA, 1 + .30 * vel)

    # ---- los momentos grandes
    BANDAS = ((0, '#C2264E'), (7, '#FFFDFA'), (46, '#1B0809'), (66, '#FF7A45'), (112, '#FFB27F'), (138, '#B93A18'), (190, '#3A1213'), (236, LACA))

    def _ola(self, p, W, H, x, u, lado):
        """El frente de la ola: el mismo borde repetido hacia dentro, cada banda con su grosor según hacia dónde mire (así se ve el cromo doblar)."""
        n, bordes = 17, []
        for o, _ in self.BANDAS:
            pts = []
            for i in range(n):
                q = i / (n - 1)
                lobo = 150 * math.sin(q * 5.2 + 1.1 - u * 5) + 74 * math.sin(q * 11.5 + u * 9) + 130 * (q - .5) ** 2 * 4
                cara = 1 + .75 * math.sin(q * 8.3 + 2.2 - u * 6 + o * .008)
                pts.append((x + lobo * (1 - o / 420) + o * cara * 1.25, -20 + (H + 40) * q))
            bordes.append(pts)
        p.setPen(Qt.PenStyle.NoPen)
        for i, (o, c) in enumerate(self.BANDAS):
            s = _curva(bordes[i])
            if i + 1 < len(bordes):
                s = _curva([(a + 3, b) for a, b in reversed(bordes[i + 1])], s)
            else:
                s.lineTo(W + 700, H + 20)
                s.lineTo(W + 700, -20)
            s.closeSubpath()
            p.setBrush(QColor(c))
            p.drawPath(s)

    def _titulo(self, p, r, u, titulo, fuente):
        """El nombre en relieve: cada letra sale del metal, rebota y, al escurrirse, se estira y cae."""
        k = min(1.25, _k(p))
        f = QFont(fuente)
        f.setPixelSize(100)
        alto = min(r.height() * .34, r.width() * .78 / max(.1, QFontMetricsF(f).horizontalAdvance(titulo) / 100))
        im, trozos, ancho = _relieve(titulo, alto, k, fuente.family(), int(fuente.weight()))
        h, n = im.height() / k, len(trozos)
        x0, y0 = r.center().x() - ancho / k / 2, r.center().y() - h / 2
        for i, (c0, c1, z0) in enumerate(trozos):
            q = (u - .20 - .13 * i / n) / .22
            if q <= 0 or c1 <= c0:
                continue
            q = _rebote(q, 2.2)
            z = max(0.0, (u - .60 - .06 * ((i * 5) % n) / n) / .30)
            sy, dy = q * (1 + 1.1 * z), h * .62 * (1 - q) + z * z * r.height() * 1.25
            sx, w = 1 + .35 * (1 - q) - .25 * min(1.0, z), (c1 - c0) / k
            p.drawImage(QRectF(x0 + z0 / k + w * (1 - sx) / 2, y0 + h * .82 - h * .82 * sy + dy, w * sx, h * sy), im, QRectF(c0, 0, c1 - c0, im.height()))

    def transicion(self, p, r, u, sentido, titulo, fuente):
        if u <= 0 or u >= 1:
            return
        W, H = r.width(), r.height()
        p.save()
        p.translate(r.topLeft())
        p.setPen(Qt.PenStyle.NoPen)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, _k(p) < 1.75 or .48 < u < .55)      # (al 200 % y en marcha, el suavizado no se ve y cuesta el doble)
        if u < .55:                                        # entra: la ola cruza la ventana y la inunda
            k = u / .43
            k = k * k * (3 - 2 * k) if k < 1 else 1.0
            x = W + 260 - (W + 1000) * k
            p.save()
            if sentido < 0:
                p.translate(W, 0)
                p.scale(-1, 1)
            for i, (q, y, d) in enumerate(((.10, .22, 74), (.16, .55, 46), (.05, .80, 96), (.22, .68, 26), (.20, .33, 22), (.13, .93, 34))):
                g = _u(.02 + i * .012, .16, u)             # las gotas que se le adelantan
                _bola(p, QPointF(x - 90 - q * 1500 * (.4 + k), H * y + 60 * math.sin(u * 9 + i)), d * g, LACA, 1.28)
            if k < 1:
                self._ola(p, W, H, x, u, 1)
            else:
                p.fillRect(QRectF(-1, -1, W + 2, H + 2), QColor(LACA))
            p.restore()
        else:                                              # sale: se escurre hacia abajo, a chorros
            k = (u - .55) / .45
            self._chorros(p, W, H, k, sentido)
        g = _rebote((u - .39) / .10, 2.0) if u < .55 else 1 - _u(.55, .61, u)
        if g > .01 and u < .61:                            # llena, la ventana entera es una gota: techo de luz arriba, suelo naranja abajo
            p.setRenderHint(QPainter.RenderHint.Antialiasing, .47 < u < .552)      # (líneas casi horizontales de lado a lado: suavizarlas en marcha triplica el cuadro)
            self._canto(p, W, H, g, u)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._titulo(p, QRectF(0, 0, W, H), u, titulo, fuente)
        p.restore()

    def _canto(self, p, W, H, g, u):
        """El canto de la gota-ventana, en aros (solo se pinta el borde, no la ventana entera seis veces)."""
        t, w, z = u * 7, 22 * g, []
        for ar, de, ab, iz in ((5, 7, 5, 5), (58, 17, 7, 13), (66, 25, 12, 21), (68, 27, 34, 23), (72, 30, 60, 26)):
            for mas in (0, .8):                            # (cada aro pisa un pelo al siguiente: sin rendija)
                a, d, b, i, R = ar * g + mas, W - de * g - mas, H - ab * g - mas, iz * g + mas, 110 * g + .1
                s = QPainterPath(QPointF(i, a + R))
                s.quadTo(i, a, i + R, a)
                s.cubicTo(W * .34, a + w * math.sin(t + 1), W * .60, a - w * 1.3 * math.sin(t + 2.4), d - R, a)
                s.quadTo(d, a, d, a + R)
                s.lineTo(d, b - R)
                s.quadTo(d, b, d - R, b)
                s.cubicTo(W * .66, b - w * 1.5 * math.sin(t + .3), W * .36, b + w * math.sin(t + 2), i + R, b)
                s.quadTo(i, b, i, b - R)
                s.closeSubpath()
                z.append(s)
        fuera = QPainterPath()
        fuera.addRect(QRectF(-1, -1, W + 2, H + 2))
        for co, s, d in zip(('#C2264E', '#FFFDFA', '#1B0809', '#FF7A45', '#FFB27F'), [fuera] + z[0::2], z[1::2]):
            q = QPainterPath(s)
            q.addPath(d)
            p.setBrush(QColor(co))
            p.drawPath(q)

    def _chorros(self, p, W, H, k, sentido):
        n, z = 22, []
        for i in range(n):
            q = i / (n - 1)
            lag = .5 + .5 * math.sin(q * 17 + 1) * math.sin(q * 7.3 + 2)       # unos bajan antes; otros se quedan colgando
            c = max(0.0, k * 1.35 - .22 * lag - .10 * (q if sentido > 0 else 1 - q))
            z.append((-20 + (W + 40) * q, -260 + (H + 520) * c ** 2.1))
        p.setPen(Qt.PenStyle.NoPen)
        for i, (o, c) in enumerate(self.BANDAS):
            a = [(x, y + o * (.85 + .45 * math.sin(x * .009 + o * .02 + k * 5))) for x, y in z]
            s = _curva(a)
            if i + 1 < len(self.BANDAS):
                o2 = self.BANDAS[i + 1][0]
                s = _curva([(x, y + 3 + o2 * (.85 + .45 * math.sin(x * .009 + o2 * .02 + k * 5))) for x, y in reversed(z)], s)
            else:
                s.lineTo(W + 20, H + 900)
                s.lineTo(-20, H + 900)
            s.closeSubpath()
            p.setBrush(QColor(c))
            p.drawPath(s)
        for i in range(9):                                 # y las gotas que quedaban arriba, detrás
            q, d = (i * .37 + .08) % 1, 18 + (i * 29) % 50
            y = -80 + (H + 400) * max(0.0, k * 1.25 - .16 - .05 * (i % 4)) ** 2.3
            _bola(p, QPointF(W * q, y - 90 - (i * 53) % 120), d, LACA, 1.35, 90)

    def golpe(self, p, centro, u, tam, semilla=0):
        if u <= 0 or u >= 1:
            return
        a, f, g = 1 - (1 - u) ** 3, 1 - u, semilla * .7
        R, H = tam * .66 * (.25 + .75 * a), tam * .66 * _u(.03, .95, u) ** .8 * 1.12        # la corona se abre y se vacía por dentro: el texto se vuelve a ver enseguida
        for q, co in ((1.0, '#C2264E'), (.965, '#FFFDFA'), (.87, '#1B0809'), (.80, '#FF7A45'), (.66, '#FFB27F'), (.55, '#B93A18')):
            if R * q * .84 > H:
                _mancha(p, centro, R * q, co, 9, .12 * f + .03, g, H)
        for i in range(16):
            an = math.radians(i * 22.5 + (semilla * 37 + i * 53) % 17)
            v = .72 + .28 * ((semilla * 7 + i * 11) % 10) / 9
            q = min(1.0, u * 1.25)
            c = QPointF(centro.x() + math.cos(an) * tam * v * (1 - (1 - q) ** 2.4), centro.y() + math.sin(an) * tam * v * (1 - (1 - q) ** 2.4) + tam * .10 * q * q)
            _bola(p, c, tam * (.055 + .06 * ((i * 7 + semilla) % 5) / 4) * (1 - q) ** .6, (LACA, PERLA, FUNDIDO)[i % 3], 1 + .9 * f, math.degrees(an))

    def logrado(self, p, r, u):
        if u <= 0 or u >= 1:
            return
        c, S = r.center(), min(r.width(), r.height())
        cae, fin = min(1.0, u / .13), _u(.80, .97, u)
        p.setPen(Qt.PenStyle.NoPen)
        if u > .12:                                        # discos lisos que se abren detrás, uno tras otro
            for i, (co, g) in enumerate((('#FFB27F', .60), ('#FFFDFA', .50), ('#FF6A34', .43), ('#C93A14', .33))):
                q = _rebote((u - .12 - i * .028) / .24, 1.2) * (1 - _u(.70 + (3 - i) * .03, .90 + (3 - i) * .02, u))
                if q > 0:
                    _mancha(p, c, S * g * q, co, 5 + i, .05, u * 1.4 * (-1) ** i + i)
        if u < .13:
            _bola(p, QPointF(c.x(), r.y() - 80 + (c.y() - r.y() + 80) * cae * cae), S * .13, LACA, 1 + .55 * cae, 90)
            return
        q = (u - .13) / .87                                # la corona: 30 gotas por el aire, con su peso
        for i in range(30):
            an = math.radians(-90 + (i - 14.5) * 9.5 + (i * 37) % 11)
            v = S * (1.05 + .75 * ((i * 13) % 10) / 9)
            t = q * 1.9
            _bola(p, QPointF(c.x() + math.cos(an) * v * t * .9, c.y() + math.sin(an) * v * t + S * 1.15 * t * t), S * (.020 + .042 * ((i * 7) % 6) / 5) * (1 - fin),
                  (LACA, PERLA, FUNDIDO)[i % 3], 1.25, math.degrees(an))
        g = _rebote((u - .13) / .20, 2.6) * (1 - fin)
        if g > .01:                                        # la medalla: la gota se rehace, enorme, con su señal en relieve
            to = .10 * math.exp(-(u - .13) * 16) * math.sin((u - .13) * 60)
            d = S * .46 * g
            _bola(p, c, d, '#2B0F10', 1 + to)
            q = _rebote((u - .24) / .16, 2.4)
            if q > 0:
                k = min(1.25, _k(p))
                im = _relieve('', S * .30, k, '', 0)[0]
                w, h = im.width() / k * g * q, im.height() / k * g * q
                p.drawImage(QRectF(c.x() - w / 2, c.y() - h / 2, w, h), im, QRectF(im.rect()))
