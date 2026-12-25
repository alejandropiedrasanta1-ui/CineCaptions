# CineCaptions · By Cinema Productions
# 1_codigo/pieles/agujero_momentos.py — v6.14: lo que se mueve en grande en «Agujero negro»: el horizonte que se traga la ventana y estalla, la onda y el premio.
import math
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainterPath, QPen, QRegion

from pieles.base import ruta
from pieles.agujero_dibujo import F, HONDO, ORO, _agujerito, _calor, _creciente, _estela, _k, _objeto, _pon_objeto, _rebote, _tono, _u


class Momentos:
    def vacio(self, p, r, e):
        """El agujero espera algo que tragar: unas fichas de vídeo dan vueltas, se estiran y desaparecen en él."""
        t, k = e.t, min(r.width() / 340, r.height() / 210)
        c = r.center()
        if not _pon_objeto(p, 'agujero_disco', c, 300 * k):
            _agujerito(p, c, 60 * k)
        for i in range(5):                                 # cada ficha cae en espiral; cuanto más cerca, más rápida y más estirada
            q = (t * .085 + i / 5) % 1.0
            s = (1 - q) ** .8
            a = i * 1.257 + 7.5 * q ** 2.2 + t * .15
            R = (34 + 128 * s) * k
            x, y = c.x() + math.cos(a) * R * 1.04, c.y() + math.sin(a) * R * .58 - math.cos(a) * R * .16
            if math.sin(a) < -.1 and R < 66 * k:           # por detrás, tapada
                continue
            p.save()
            p.translate(x, y)
            p.rotate(math.degrees(a) + 90 + 24 * math.sin(t * .8 + i))
            es = 1 + 1.6 * _u(.45, 1, q)
            p.scale(es * (.35 + .65 * s), (.35 + .65 * s) / es ** .7)
            p.setOpacity(p.opacity() * min(1.0, q * 7) * (1 - _u(.90, 1, q)))
            w, h = 40 * k, 28 * k
            p.setPen(QPen(QColor('#FFF1D9'), 1.6))
            p.setBrush(QColor(('#FF9A3C', '#FFC861', '#E8541E')[i % 3]))
            p.drawPath(ruta(QRectF(-w / 2, -h / 2, w, h), 6 * k))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#FFFFFF'))
            s2 = QPainterPath(QPointF(-4 * k, -6 * k))
            s2.lineTo(7 * k, 0)
            s2.lineTo(-4 * k, 6 * k)
            s2.closeSubpath()
            p.drawPath(s2)
            p.restore()

    def cargando(self, p, r, e, v=None):
        c, t = r.center(), e.t
        if v is None:                                      # un agujero con el disco dando vueltas: ocho hebras que se persiguen
            R = min(r.height() * .30, 26.0)
            a = min(r.width() * .48, R * 3.4)
            for i in range(8):
                q = i / 8
                _estela(p, c, a * (1 - .42 * q), R * (1.25 - .35 * q), t * (2.2 + 1.8 * q) + i * 2.4, 1.5, (4.4 - 2.2 * q) * R / 24, _tono(.30 + .68 * q), -9)
            p.setPen(QPen(_tono(.92), 1.5))
            p.setBrush(QColor(HONDO))
            p.drawEllipse(c, R * .62, R * .62)
            _creciente(p, c, R * .68, R * .16, _tono(.99), 180 + 14 * math.sin(t * 2))
            return
        h = min(12.0, r.height() * .22)
        self.barra(p, QRectF(r.x(), c.y() - h / 2, r.width(), h), v)
        x = r.x() + max(h, r.width() * max(0.0, min(1.0, v))) - h * .3
        R = h * (1.05 + .06 * math.sin(t * 5))
        for i in range(3):
            _estela(p, QPointF(x, c.y()), R * (1.9 + .35 * i), R * (.95 + .2 * i), t * (3 - .5 * i) + i * 2.1, 1.3, h * .20, _tono(.95 - .2 * i), -12)
        _agujerito(p, QPointF(x, c.y()), R)

    # ---- los momentos grandes
    @staticmethod
    @lru_cache(maxsize=2)
    def _remolino(n):
        """El disco visto de frente, para tragarse la ventana: n×n px, hebras en espiral, blanco por la izquierda. Se pinta muy ampliado: con poco basta."""
        x = ((np.arange(n, dtype=F) + .5) / n * 2 - 1)
        X, Y = np.broadcast_to(x[None], (n, n)), np.broadcast_to(x[:, None], (n, n))
        R = np.sqrt(X * X + Y * Y) + F(1e-4)
        a = np.arctan2(Y, X)
        s = R * 46 + a + .8 * np.sin(a * 2 + R * 6)
        h = np.clip((.5 + .5 * np.sin(s)) * (.55 + .45 * np.sin(s * 2 + R * 23 + 1.3 * np.sin(a * 3))) + .22 * np.sin(a * 5 + R * 60), 0, 1)
        dop = .28 + .95 * ((1 - X / R) / 2) ** 1.6
        z = np.clip((R - .44) / .035, 0, 1) * np.clip((1 - R) / .42, 0, 1) ** .9
        luz = np.clip((.22 + 1.15 * h) * z * dop * 1.35, 0, 1)
        c = _calor(np.clip(.10 + .92 * dop * (1.25 - R) * (.6 + .5 * h) + .15 * np.exp(-((R - .47) / .03) ** 2), 0, 1)) * luz[..., None]
        px = (np.concatenate((c[..., ::-1], luz[..., None]), -1) * 255 + .5).astype(np.uint8)
        px[..., :3] = np.minimum(px[..., :3], px[..., 3:])
        return QImage(px.data, n, n, n * 4, QImage.Format.Format_ARGB32_Premultiplied).copy()

    def transicion(self, p, r, u, sentido, titulo, fuente):
        if u <= 0 or u >= 1:
            return
        W, H, c = r.width(), r.height(), r.center()
        L = math.hypot(W, H) / 2
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        im = self._remolino(320)
        _objeto('agujero_disco_1')
        if u < .55:
            k = min(1.0, u / .42)
            R = L * 1.06 * (.10 * _u(0, .25, k) + .90 * k ** 3.2)       # el horizonte: nace, duda, y se lo come todo
            for i in range(26):                            # lo que hay alrededor se estira en espiral hacia el centro
                q = k * 1.55 - (i * .37 % 1) * .55
                if 0 < q < 1:
                    s = 1 - q ** 1.7
                    a = i * 2.399 + sentido * (q ** 2 * 3.4 + .5)
                    b = (R + (L * 1.15 - R) * s)
                    _estela(p, c, b, b * .82, a, (.30 + .75 * q) * sentido, 4 + 15 * (i * .61 % 1) * (1 - .5 * q), _tono(.25 + .7 * (i * .73 % 1)), 0)
            if R > 3 and u < .385:                         # su disco, girando (lo que va a tapar el negro no se pinta)
                d = R / .445 * 2
                p.save()
                p.setOpacity(p.opacity() * (1 - _u(.355, .385, u)))
                self._sin_centro(p, r, R * .69, R * .69)
                p.translate(c)
                p.rotate(sentido * u * 200)
                p.drawImage(QRectF(-d / 2, -d / 2, d, d), im, QRectF(im.rect()))
                p.restore()
            p.setBrush(QColor(HONDO))
            if k >= 1:
                p.fillRect(r.adjusted(-1, -1, 1, 1), QColor(HONDO))
            else:
                p.drawEllipse(c, R, R)
            self._disco_nombre(p, r, u, im, 0)
        else:                                              # estalla: del centro sale un hueco con el frente ardiendo
            k = (u - .55) / .45
            R = L * 1.14 * (1 - (1 - k) ** 1.55) * _u(0, .10, k)
            s = QPainterPath()
            s.addRect(r.adjusted(-1, -1, 1, 1))
            s.addEllipse(c, R, R)
            p.setBrush(QColor(HONDO))
            p.drawPath(s)
            self._disco_nombre(p, r, u, im, R)
            p.setPen(Qt.PenStyle.NoPen)
            g = 90 * (1 - k) ** .7 + 6
            for z, t in ((1.0, .22), (.62, .46), (.34, .74), (.14, .99)):
                _creciente(p, c, R + g * z * .55, g * z, _tono(t), 180 + 60 * k * sentido)
            for i in range(22):                            # y lo que se había tragado, fuera a toda velocidad
                a, h = i * 2.399, .5 + .5 * math.sin(i * 7.1)
                q = R * (.82 + .42 * h) + 40
                w = (2.5 + 7 * h) * (1 - k)
                l = (60 + 170 * h) * (1 - k * .6)
                x, y = math.cos(a), math.sin(a)
                z = QPainterPath(QPointF(c.x() + x * (q - l), c.y() + y * (q - l)))
                z.lineTo(c.x() + x * q - y * w, c.y() + y * q + x * w)
                z.lineTo(c.x() + x * (q + w * 2), c.y() + y * (q + w * 2))
                z.lineTo(c.x() + x * q + y * w, c.y() + y * q - x * w)
                p.setBrush(_tono(.35 + .6 * h))
                p.drawPath(z)
        self._nombre(p, r, u, sentido, titulo, fuente)
        p.restore()

    @staticmethod
    def _sin_centro(p, r, a, b):
        """Recorta a la ventana menos un rectángulo central de semilados a, b (ahí solo hay negro)."""
        c, t = r.center(), r.toAlignedRect()
        p.setClipRegion(QRegion(t) - QRegion(QRectF(c.x() - a, c.y() - b, 2 * a, 2 * b).toRect()))

    def _disco_nombre(self, p, r, u, im, hueco):
        """El disco del GO, ensanchado para abrazar el nombre. Al estallar, solo sobre lo negro: el hueco que se abre enseña ya la página nueva."""
        g, fin = _rebote((u - .30) / .17, 1.5), max(0.0, (u - .555) / .05)
        if u < .375 or fin >= 1:
            return
        z, c = (1.7 - .7 * g) * (1 + .4 * fin * fin), r.center()
        a, b, im = r.width() * 1.42 * z, r.height() * 1.62 * z, _objeto('agujero_disco_1') or im
        p.save()
        if hueco > 0 and u > .55:
            s = QPainterPath()
            s.addRect(r)
            s.addEllipse(c, hueco, hueco)
            p.setClipPath(s)
        else:
            p.setClipRect(r)
        p.setOpacity(p.opacity() * _u(.375, .445, u) * (1 - fin))
        p.drawImage(QRectF(c.x() - a / 2, c.y() - b / 2, a, b), im, QRectF(im.rect()))
        p.restore()

    def _nombre(self, p, r, u, sentido, titulo, fuente):
        """El nombre, delante del disco; al estallar, cada letra se estira hacia fuera (espaguetización)."""
        W, H, c, fin = r.width(), r.height(), r.center(), max(0.0, (u - .555) / .20)
        if fin >= 1:
            return
        k = min(1.25, _k(p))
        f = QFont(fuente)
        f.setPixelSize(100)
        alto = min(H * .30, W * .66 / max(.1, QFontMetricsF(f).horizontalAdvance(titulo) / 100))
        capas, trozos, ancho = self._letras(titulo, alto, k, fuente.family(), int(fuente.weight()))      # (se preparan en el primer cuadro, cuando aún no se ve nada)
        h, n, v, sitio = capas[0].height() / k, len(trozos), fin * fin, []
        for i, (a, b, x) in enumerate(trozos):
            q = (u - .27 - .10 * (i if sentido > 0 else n - 1 - i) / n) / .15
            if q > 0:
                q, w, x = _rebote(q, 1.8), (b - a) / k, x / k - ancho / k / 2
                dx, dy = (x + w / 2) / max(1.0, ancho / k / 2), (.5 - (i * .618 % 1)) * 1.4
                sx, sy = max(.02, q) * (1 + 2.2 * v * abs(dx)) * w, max(.02, q) * (1 + 2.0 * v * abs(dy)) * (1 - .5 * v) * h
                sitio.append((a, b, c.x() + (x + w / 2) * (.55 + .45 * q) + dx * v * W * .9, c.y() + dy * v * H * .9, (1 - q) * -40 * sentido + v * 30 * dx, sx, sy))
        t, o = p.transform(), p.opacity()
        p.setOpacity(o * (1 - _u(.6, 1, fin)))
        for im in capas[:3] if fin <= .35 else capas[3:]:   # (ya sueltas, cada letra va de una pieza)
            for a, b, x, y, g, sx, sy in sitio:
                if abs(g) > .05:
                    p.translate(x, y)
                    p.rotate(g)
                    p.translate(-x, -y)
                p.drawImage(QRectF(x - sx / 2, y - sy / 2, sx, sy), im, QRectF(a, 0, b - a, im.height()))
                p.setTransform(t)
        p.setOpacity(o)

    def golpe(self, p, centro, u, tam, semilla=0):
        """Una onda de gravedad: aros que engordan por la izquierda, de brasa a blanco, y gas que sale despedido en curva."""
        if u <= 0 or u >= 1:
            return
        a, f = 1 - (1 - u) ** 3, 1 - u
        for i in range(12):
            h = .5 + .5 * math.sin(i * 5.3 + semilla)
            R = tam * (.25 + .72 * h) * a
            _estela(p, centro, R, R * .86, i * 2.399 + semilla + 1.5 * a, (.9 * f + .06), tam * (.018 + .034 * h) * f ** .6, _tono(.35 + .62 * h), 0)
        for z, t, d in ((1.0, .22, 0.0), (.60, .50, .03), (.30, .80, .05), (.11, 1.0, .06)):
            _creciente(p, centro, tam * .80 * a * (1 - d), tam * .24 * z * f ** 1.4, _tono(t), 180 + 40 * u)
        if u < .45:                                        # el parpadeo del horizonte, en el centro
            q = math.sin(math.pi * u / .45)
            _agujerito(p, centro, tam * .15 * q)

    def logrado(self, p, r, u):
        """El agujero se abre en mitad de la ventana, con el visto en oro; el gas lo rodea; al final se derrumba en un punto y revienta."""
        if u <= 0 or u >= 1:
            return
        c, S = r.center(), min(r.width(), r.height())
        cae = _u(.70, .84, u)
        g = _rebote(u / .24, 1.5) * (1 - cae)
        if g > .02:
            for i in range(20):                            # cometas: vienen de fuera y se quedan en órbita
                h, q = i * .618 % 1, _u(0, .34, u - .006 * i)
                R = S * (.44 + .26 * h + 1.0 * (1 - q)) * (1 - cae)
                _estela(p, c, R, R * .50, i * 2.399 + u * (7 - 3 * h), .5 + .5 * h, S * (.006 + .010 * (1 - h)), _tono(.40 + .55 * h), -12)
            _pon_objeto(p, 'agujero_disco', c, S * 1.04 * g)
            R = S * .185 * g
            p.setPen(QPen(_tono(.9), 2))
            p.setBrush(QColor('#040302'))
            p.drawEllipse(c, R, R)
            _creciente(p, c, R * 1.05, R * .14, _tono(1.0))
            q = _u(.16, .30, u)
            if q > 0:
                A, B, C = (-.46, .04), (-.12, .38), (.52, -.36)
                s = QPainterPath(QPointF(c.x() + A[0] * R, c.y() + A[1] * R))
                m = min(1.0, q * 2.6)
                s.lineTo(c.x() + (A[0] + (B[0] - A[0]) * m) * R, c.y() + (A[1] + (B[1] - A[1]) * m) * R)
                if q > .385:
                    m = (q - .385) / .615
                    s.lineTo(c.x() + (B[0] + (C[0] - B[0]) * m) * R, c.y() + (B[1] + (C[1] - B[1]) * m) * R)
                z = QLinearGradient(0, c.y() - R * .4, 0, c.y() + R * .4)
                z.setColorAt(0, QColor('#FFFFFF'))
                z.setColorAt(1, QColor(ORO))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(z, R * .25, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPath(s)
        if u > .82:                                        # el rebote: una onda que limpia la ventana
            self.golpe(p, c, min(.999, (u - .82) / .18), S * .95, 3)
