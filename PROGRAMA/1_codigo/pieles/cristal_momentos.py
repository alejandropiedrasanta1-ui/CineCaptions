# CineCaptions · By Cinema Productions
# 1_codigo/pieles/cristal_momentos.py — v6.14: lo que se mueve en grande en «Cristal»: la ventana que se talla en facetas, las esquirlas, el premio y la gema.
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPolygonF

from pieles.base import color, mezcla
from pieles.cristal_dibujo import ESP, HIELO, PAL, TINTA, _arcoiris, _azar, _bloque, _brillante, _cuadra, _destello, _estrella, _k, _ocho, _pol, _rebote, _u


class Momentos:
    def vacio(self, p, r, e):
        """El GO en pequeño: un rayo blanco entra en la gema, que gira despacio, y sale abierto en colores."""
        t, k = e.t, min(r.width() / 340, r.height() / 210)
        c, R = QPointF(r.center().x() - 6 * k, r.center().y() - 6 * k), 66 * k
        p.setPen(Qt.PenStyle.NoPen)
        a0 = -.46 + .05 * math.sin(t * .7)                 # el rayo entra desde arriba a la izquierda…
        L = 175 * k
        x, y = c.x() - math.cos(a0) * L, c.y() + math.sin(a0) * L
        p.setBrush(color(HIELO, .92))
        p.drawPolygon(_pol((x, y - 2.2 * k), (x, y + 2.2 * k), (c.x(), c.y() + 5 * k), (c.x(), c.y() - 5 * k)))
        for i, co in enumerate(ESP):                       # …y sale por la derecha en abanico; cada color respira a su aire
            a = .02 + i * .105 + .025 * math.sin(t * .7)
            g = L * (.92 + .10 * math.sin(t * 1.1 + i * 1.3))
            p.setBrush(QColor(co))
            p.drawPolygon(_pol((c.x(), c.y()), (c.x() + math.cos(a) * g, c.y() + math.sin(a) * g), (c.x() + math.cos(a + .108) * g, c.y() + math.sin(a + .108) * g)))
        s = r.bottom() - 9 * k                             # su reflejo en la mesa negra
        p.save()
        p.setOpacity(p.opacity() * .55)
        _brillante(p, QPointF(c.x(), s), R * .92, -t * .22, .35, aplasta=.13, fondo=False)
        p.restore()
        y = 3 * k * math.sin(t * 1.2)
        _brillante(p, QPointF(c.x(), c.y() + y), R, t * .22)
        q = t % 2.6 / 2.6                                  # el destello salta de una arista a otra
        i = int(t / 2.6)
        a = -2.4 + 1.9 * _azar(i, 5)
        _estrella(p, QPointF(c.x() + math.cos(a) * R * .95, c.y() + y + math.sin(a) * R * .95), 30 * k * math.sin(math.pi * min(1.0, q * 2)), 1.0, -12 + 30 * q)

    def cargando(self, p, r, e, v=None):
        y, R = r.center().y(), min(17.0, r.height() * .34)
        q = _cuadra(p, QRectF(r.x(), y - 5, r.width(), 10))
        self._ranura(p, q, 3)
        d = r.width() - 2 * R
        if v is None:                                      # la gema rueda de punta a punta y arrastra su espectro
            f = e.t * 1.9
            x, s = r.x() + R + d * (.5 - .5 * math.cos(f)), math.sin(f)
            w = min(d * .55, 90.0) * abs(s)
            x0 = max(q.x() + 2, min(q.right() - 2, x - math.copysign(w, s)))
            if abs(x - x0) > 6:
                p.save()
                if s < 0:
                    p.translate(2 * x, 0)
                    p.scale(-1, 1)
                    x0 = 2 * x - x0
                _arcoiris(p, x0, q.y() + 2, x - x0, q.height() - 4.5, sesgo=.5)
                p.restore()
            _brillante(p, QPointF(x, y), R, (x - r.x()) / R)
            return
        x = r.x() + R + d * max(0.0, min(1.0, v))
        self._rayo(p, QRectF(q.x() + 2, q.y() + 2, x - q.x() - 2, q.height() - 4.5), R * .8)
        _brillante(p, QPointF(x, y), R * (1 + .04 * math.sin(e.t * 4)), e.t * 1.2)

    # ---- los momentos grandes
    @staticmethod
    @lru_cache(maxsize=4)
    def _corte(W, H):
        """La ventana entera, tallada: la mesa en el centro y, alrededor, 56 facetas (dos coronas). Cada una con su centro, su rumbo, su color y su turno."""
        n, cx, cy, z = 14, W / 2, H / 2, []
        mesa = _ocho(QRectF(W * .07, H * .27, W * .86, H * .46), H * .10)
        a0 = [math.atan2((y - cy) / H, (x - cx) / W) for x, y in mesa]
        A = sorted(a0 + [(-math.pi / 2) - .30, (-math.pi / 2) + .34, (math.pi / 2) - .36, (math.pi / 2) + .28, .0, math.pi - .001])

        def borde(a):                                      # el punto de la mesa en ese rumbo
            for i in range(8):
                (x0, y0), (x1, y1) = mesa[i], mesa[(i + 1) % 8]
                dx, dy = math.cos(a) * W, math.sin(a) * H
                det = dx * (y0 - y1) - dy * (x0 - x1)
                if abs(det) > 1e-9:
                    s = (dx * (y0 - cy) - dy * (x0 - cx)) / det
                    q = ((x0 - cx) * (y0 - y1) - (y0 - cy) * (x0 - x1)) / det
                    if -1e-6 <= s <= 1 + 1e-6 and q > 0:
                        return cx + dx * q, cy + dy * q
            return cx, cy
        a1 = [(A[i] + (A[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0))) / 2 for i in range(n)]
        I = [borde(a) for a in A]
        M = [(cx + math.cos(a) * W * .505, cy + math.sin(a) * H * .54) for a in a1]
        F = [(cx + math.cos(a) * W * .86, cy + math.sin(a) * H * .86) for a in A]
        for i in range(n):
            j = (i + 1) % n
            for c, t in ((0, (I[i], I[j], M[i])), (0, (I[j], M[i], M[j])), (1, (M[i], M[j], F[j])), (1, (F[i], F[j], M[i]))):
                x, y = sum(q[0] for q in t) / 3, sum(q[1] for q in t) / 3
                g = math.atan2((y - cy) / H, (x - cx) / W)
                h = _azar(len(z), 9)
                co = PAL[int(math.degrees(g) % 360 / 15 + h * 5) % 24]
                if co in ('#FFFFFF', HIELO) and abs(math.sin(g)) < .3:
                    co = PAL[0]                        # (una faceta blanca en punta a media altura parecería una flecha)
                co = mezcla(co, '#1A1817', (.80 if h < .5 else .42 if h < .72 else 0.0)).name()
                z.append((t, x, y, g, co, c, _azar(len(z), 4)))
        return mesa, z

    def _vuela(self, p, W, H, u, sentido):
        """Las facetas: llegan girando desde fuera y encajan con un destello; luego se abren y se van en el mismo sentido. En vuelo van sin suavizar (56 polígonos
        enormes suavizados serían 15 ms; a esa velocidad no se ve) y, encajadas, se pone la imagen ya suavizada."""
        mesa, z = self._corte(W, H)
        cierra, k = u < .5, _k(p)
        if k < 1.6:
            im = self._encajada(round(W * k), round(H * k), k)     # (se prepara en el primer cuadro, cuando aún no se ve nada)
            if .435 < u < .557:
                p.drawImage(QRectF(0, 0, im.width() / k, im.height() / k), im, QRectF(im.rect()))
                return mesa
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for t, cx, cy, g, co, corona, h in z:
            giro = (g * sentido / (2 * math.pi)) % 1.0     # el turno corre alrededor de la ventana
            if cierra:
                k = (u - .03 * h - .09 * giro - (0 if corona else .04)) / .27
                if k <= 0:
                    continue
                e, k = _rebote(k, 1.1), min(1.0, k)
                v, a, s = (1 - e) * 330, (1 - e) * 1.9 * sentido, max(0.0, .45 + .55 * e)
                brillo = max(0.0, 1 - abs(k - .90) / .10) * (.4 + .6 * h)
            else:
                k = max(0.0, (u - .557 - .04 * h - .13 * giro - (.03 if corona else 0)) / .23)
                if k >= 1:
                    continue
                e = k * k
                v, a, s, brillo = e * 420, -e * 2.3 * sentido, 1 - .75 * e * e, max(0.0, 1 - abs(k - .12) / .12)
            dx, dy, ca, sa = math.cos(g) * v, math.sin(g) * v, math.cos(a), math.sin(a)
            f = abs(math.cos(a * .8))                      # vista de canto a medio giro: se estrecha
            q = []
            for x, y in t:
                x, y = (x - cx) * s * f * 1.004, (y - cy) * s * 1.004
                q.append(QPointF(cx + dx + x * ca - y * sa, cy + dy + x * sa + y * ca))
            c1 = mezcla(co, '#FFFFFF', brillo * .85) if brillo > .02 else QColor(co)
            p.setBrush(c1)
            p.drawPolygon(QPolygonF(q))
            p.setBrush(mezcla(c1, '#FFFFFF', .08 + .30 * brillo))  # dentro, otra cara: cada faceta deja ver la de atrás
            p.drawPolygon(QPolygonF([q[0], (q[0] + q[1]) / 2, q[0] * .3 + q[1] * .3 + q[2] * .4, q[2]]))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        return mesa

    @classmethod
    @lru_cache(maxsize=1)
    def _encajada(cls, w, h, k):
        im = QImage(w, h, QImage.Format.Format_RGB32)
        im.fill(QColor('#161413'))
        q = QPainter(im)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        q.setPen(Qt.PenStyle.NoPen)
        q.scale(k, k)
        for t, _, _, _, co, _, _ in cls._corte(w / k, h / k)[1]:
            a, b, c = (QPointF(*v) for v in t)
            q.setBrush(QColor(co))
            q.drawPolygon(QPolygonF([a, b, c]))
            q.setBrush(mezcla(co, '#FFFFFF', .08))
            q.drawPolygon(QPolygonF([a, (a + b) / 2, a * .3 + b * .3 + c * .4, c]))
        q.end()
        return im

    @staticmethod
    @lru_cache(maxsize=12)
    def _letras(texto, alto, k, familia, peso, contorno=False):
        """Cada letra, tallada: caras planas de blanco a perla que la cruzan en diagonal, su sombra y un hilo de dispersión (rojo a un lado, azul al otro)."""
        f = QFont(familia)
        f.setPixelSize(max(4, round(alto * k)))
        f.setWeight(QFont.Weight(peso))
        fm, d, m, x, z = QFontMetricsF(f), max(1.0, alto * k * .022), round(alto * k * (.16 if contorno else .12)) + 2, 0, []
        junta = any(0x590 <= ord(c) < 0x3000 for c in texto)       # (el árabe y el hindi van enlazados: de una pieza)
        for i, c in enumerate([texto] if junta else texto):
            s = QPainterPath()
            s.addText(QPointF(0, 0), f, c)
            s.setFillRule(Qt.FillRule.WindingFill)
            b = s.boundingRect()
            w = math.ceil(b.width()) + 2 * m
            z.append((s, b, x, x + w, (0.0 if junta else fm.horizontalAdvance(texto[:i]) + i * d * (1.6 if contorno else 0)) + b.x() - m))
            x += w
        y0, y1 = min(q[1].top() for q in z), max(q[1].bottom() for q in z)
        im = QImage(max(1, x), max(1, math.ceil(y1 - y0)) + 2 * m, QImage.Format.Format_ARGB32_Premultiplied)
        im.fill(Qt.GlobalColor.transparent)
        q = QPainter(im)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        h = im.height()
        for s, b, a0, a1, _ in z:
            s = s.translated(a0 + m - b.x(), m - y0)
            if contorno:
                _bloque(q, s, alto * k * .19, '#131110')
            for dx, dy, co in ((3.2, 3.2, '#070606'), (2.2, 2.2, '#070606'), (-.45, -.15, ESP[0]), (.45, .15, ESP[4])):
                q.fillPath(s.translated(dx * d, dy * d), QColor(co))
            q.fillPath(s, QColor(HIELO))
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            q.save()
            q.setClipPath(s)
            q.setPen(Qt.PenStyle.NoPen)
            for px, an, co in ((.30, .16, '#D9D2CA'), (.62, .10, '#FFFFFF'), (.80, .30, '#BDB5AC')):
                g = a0 + (a1 - a0) * px
                q.setBrush(QColor(co))
                q.drawPolygon(_pol((g + h * .32, 0), (g + h * .32 + (a1 - a0) * an, 0), (g - h * .10 + (a1 - a0) * an, h), (g - h * .10, h)))
            q.restore()
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        q.end()
        x0, x1 = min(q[4] for q in z), max(q[4] + q[3] - q[2] for q in z)
        return im, [(q[2], q[3], q[4] - x0) for q in z], x1 - x0

    def transicion(self, p, r, u, sentido, titulo, fuente):
        if u <= 0 or u >= 1:
            return
        W, H = r.width(), r.height()
        p.save()
        p.translate(r.topLeft())
        p.setPen(Qt.PenStyle.NoPen)
        if .435 < u < .56:                                 # con todo encajado, un suelo liso debajo: ni una rendija
            p.fillRect(QRectF(0, 0, W, H), QColor('#161413'))
        mesa = self._vuela(p, W, H, u, sentido)
        k = _rebote((u - .20) / .20, 1.3) if u < .5 else 1 - _u(.68, .83, u)
        if k > .05:                                        # la mesa, donde va el nombre, se cierra como una tapa
            q = [((x - W / 2) * (.9 + .1 * k) * 1.002 + W / 2, (y - H / 2) * k * 1.002 + H / 2) for x, y in mesa]
            p.setBrush(QColor('#1C1A18'))
            p.drawPolygon(_pol(*q))
            x, a, h = W * (.12 + .55 * u), W * .16, H * .23 * k
            p.setBrush(QColor('#292623'))
            p.drawPolygon(_pol((x, H / 2 - h), (x + a, H / 2 - h), (x + a + h * .9, H / 2 + h), (x + h * .9, H / 2 + h)))
            _destello(p, W * .42, H / 2 + h - 6, W * .44 * _u(.34, .46, u) * k, 8)
        self._nombre(p, W, H, u, titulo, fuente, sentido)
        if .30 < u < .62:
            q = math.sin(math.pi * (u - .30) / .32)
            _estrella(p, QPointF(W * .07 + H * .05, H * .27 + H * .05), 150 * q, 1.0, -12 + 60 * (u - .30))
        p.restore()

    def _nombre(self, p, W, H, u, titulo, fuente, sentido):
        k = min(1.25, _k(p))
        f = QFont(fuente)
        f.setPixelSize(100)
        alto = min(H * .34, W * .76 / max(.1, QFontMetricsF(f).horizontalAdvance(titulo) / 100))
        im, trozos, ancho = self._letras(titulo, alto, k, fuente.family(), int(fuente.weight()))
        h, n = im.height() / k, len(trozos)
        x0, y0 = W / 2 - ancho / k / 2, H / 2 - h / 2
        for i, (a, b, z) in enumerate(trozos):             # cada letra gira sobre su eje, como una faceta más
            j = i if sentido > 0 else n - 1 - i
            q, s = (u - .24 - .10 * j / n) / .16, max(0.0, (u - .57 - .08 * j / n) / .12)
            if q <= 0 or s >= 1:
                continue
            g = _rebote(q, 2.4) * (1 - s * s)
            w = (b - a) / k
            p.drawImage(QRectF(x0 + z / k + w * (1 - g) / 2, y0 + (1 - min(1.0, q)) * 60 * (1 if i % 2 else -1), w * g, h), im, QRectF(a, 0, b - a, im.height()))

    def golpe(self, p, centro, u, tam, semilla=0):
        """Esquirlas: la luz revienta y doce facetas salen girando, cada una de un color del espectro."""
        if u <= 0 or u >= 1:
            return
        a, p0 = 1 - (1 - u) ** 3, centro
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(12):                                # los rayos, finos, que se despegan del centro
            g = math.radians(i * 30 + 9 + semilla * 13)
            r0, r1 = tam * .95 * _u(.10, .95, u), tam * (.45 + .55 * _azar(i, semilla)) * a
            if r1 > r0:
                w = .045 * (1 - u)
                p.setBrush(QColor(ESP[i % 6] if i % 2 else '#FFFFFF'))
                p.drawPolygon(_pol((p0.x() + math.cos(g - w) * r1, p0.y() + math.sin(g - w) * r1), (p0.x() + math.cos(g + w) * r1, p0.y() + math.sin(g + w) * r1),
                                   (p0.x() + math.cos(g) * r0, p0.y() + math.sin(g) * r0)))
        for i in range(14):
            h, q = _azar(i, semilla, 2), _azar(i, 7, semilla)
            g, d = math.radians(i * 360 / 14 + 20 * h), tam * (.30 + .62 * h) * a
            s, gi = tam * (.07 + .09 * q) * (1 - u) ** .7, u * (4 + 5 * q) * (1 if i % 2 else -1)
            x, y, f = p0.x() + math.cos(g) * d, p0.y() + math.sin(g) * d + tam * .12 * u * u, abs(math.cos(gi * 1.3)) * .8 + .2
            t = [(x + math.cos(gi + j) * s * l * f, y + math.sin(gi + j) * s * l) for j, l in ((0, 1.25), (2.2, .8), (3.9, 1.0))]
            p.setBrush(QColor(ESP[i % 6] if i % 3 else HIELO))
            p.drawPolygon(_pol(*t))
            p.setBrush(QColor('#FFFFFF' if i % 3 else '#A9A39C'))
            p.drawPolygon(_pol(t[0], t[1], ((t[0][0] + t[2][0]) / 2, (t[0][1] + t[2][1]) / 2)))
        _estrella(p, centro, tam * .55 * math.sin(math.pi * min(1.0, u * 2.2)), 1.0, -12 + 40 * u)

    def logrado(self, p, r, u):
        """La gema se arma en el aire, revienta en rayos de colores con el visto tallado en la mesa, y se deshace en esquirlas."""
        if u <= 0 or u >= 1:
            return
        c, S = r.center(), min(r.width(), r.height())
        fin, R = _u(.76, .96, u), S * .25
        p.setPen(Qt.PenStyle.NoPen)
        a = _rebote((u - .17) / .22, 1.2) * (1 - _u(.70, .92, u))
        if a > .01:                                        # 16 rayos planos, desiguales, que giran despacio (salen de debajo de la gema: lo tapado no se pinta)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, _k(p) < 1.75)
            for i in range(16):
                g = i * math.pi / 8 + u * .9
                l = R * .8 + S * (.36 + .34 * _azar(i, 3)) * a * (1.4 if i % 4 == 0 else 1)
                w, w0 = .075 + .07 * _azar(i, 8), R * .8
                p.setBrush(QColor(HIELO if i % 4 == 0 else ESP[(i * 5) % 6]))
                p.drawPolygon(_pol(*((c.x() + math.cos(g + v) * d, c.y() + math.sin(g + v) * d) for v, d in ((-w, w0), (-w, l), (w, l), (w, w0)))))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        n, f, gi = 8, math.pi / 4, -.6 * (1 - _u(0, .3, u)) + .25 * u
        g = 1 - fin
        for i in range(n):                                 # las 16 facetas llegan de fuera, encajan y al final vuelan
            for j in (0, 1):
                k = _rebote((u - .012 * ((i * 5) % 8) - .02 * j) / .15, 1.6)
                b = gi + (i + (.5 if j == 0 else 1.0)) * f
                v = (1 - k) * S * .9 + fin ** 2 * S * (.7 + .4 * _azar(i, j))
                o = QPointF(c.x() + math.cos(b) * v, c.y() + math.sin(b) * v)
                q = lambda an, ra: (o.x() + math.cos(an) * ra * g, o.y() + math.sin(an) * ra * g)
                a0 = gi + i * f + (1 - k) * 2 + fin * 3 * (1 if i % 2 else -1)
                t = (q(a0, R), q(a0 + f, R), q(a0 + f / 2, R * .62)) if j == 0 else (q(a0 + f / 2, R * .62), q(a0 + f, R), q(a0 + 1.5 * f, R * .62))
                p.setBrush(QColor(PAL[int(math.degrees(b) % 360 / 15 + (0 if j else 5)) % 24]))
                p.drawPolygon(_pol(*t))
        k = _rebote((u - .10) / .12, 1.6) * (1 - fin)
        if k > .01:
            T = [(c.x() + math.cos(gi + (i + .5) * f) * R * .63 * k, c.y() + math.sin(gi + (i + .5) * f) * R * .63 * k) for i in range(8)]
            p.setBrush(QColor(HIELO))
            p.drawPolygon(_pol(*T))
            p.setBrush(QColor('#DDD6CE'))
            p.drawPolygon(_pol(T[7], T[0], T[1], T[2]))
            q = _u(.20, .33, u)
            if q > 0:
                s, w = R * .52 * k, R * .125 * k           # el visto: dos caras, una en luz y otra en sombra
                A, B, C = (c.x() - s * .78, c.y() + s * .02), (c.x() - s * .18, c.y() + s * .60), (c.x() + s * .86, c.y() - s * .62)
                m1, m2 = min(1.0, q * 2.5), max(0.0, (q - .4) / .6)
                p.setBrush(QColor('#4A443F'))
                b1 = (A[0] + (B[0] - A[0]) * m1, A[1] + (B[1] - A[1]) * m1)
                p.drawPolygon(_pol((A[0] - w * .1, A[1] + w * .7), (A[0] + w, A[1] - w * .7), (b1[0] + w * .2, b1[1] - w * .55), (b1[0], b1[1] + w * 1.25)))
                p.setBrush(QColor(TINTA))
                c1 = (B[0] + (C[0] - B[0]) * m2, B[1] + (C[1] - B[1]) * m2)
                if m2 > 0:
                    p.drawPolygon(_pol((B[0], B[1] + w * 1.25), (B[0] + w * .2, B[1] - w * .55), (c1[0] - w * .5, c1[1] - w * .8), (c1[0] + w * .8, c1[1] + w * .25)))
        for i, (x, y, t0) in enumerate(((-.62, -.70, .24), (.74, -.40, .34), (.50, .78, .44), (-.80, .34, .54))):
            q = (u - t0) / .20
            if 0 < q < 1:
                _estrella(p, QPointF(c.x() + x * R, c.y() + y * R), S * .13 * math.sin(math.pi * q), 1.0, -12 + 50 * q)
