# CineCaptions · By Cinema Productions
# 1_codigo/pieles/autopista_momentos.py — v6.14: lo que se mueve en grande en «Autopista»: cambio de página, golpe, carga, celebración y la escena de una pantalla vacía.
"""
Siempre la misma carretera: un punto de fuga, el audio como ciudad a los lados y las estelas de los coches (oro a la izquierda, magenta a la derecha, como en el GO).
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath

from pieles.base import MARGEN, color, mezcla, placa
from pieles.autopista_dibujo import (CORAL, CREMA, FILO, MAGENTA, ORO, PLANA, ROSA, VIVA, _p_rotulo, aro, corta, grad, halo, letras, letrero, linea, poli,
                                     rebote, sale, sol, tramo, trazo, tubo)


def _p_titulo(p, r, titulo, fuente, k):
    """El nombre de la página con su reflejo en la carretera. Las letras se apoyan al 62 % de `r`."""
    s, w, h = letras(titulo, fuente)
    p.save()
    p.translate(r.width() / 2, r.height() * 0.62)
    p.scale(k, -0.62 * k)
    p.translate(0, 28)
    p.fillPath(s, grad(0, 0, 0, -h * 0.95, (0, color('#FFC98A', 0.80)), (0.45, color(CORAL, 0.52)), (1, color(MAGENTA, 0))))
    p.restore()
    _p_rotulo(p, r, s, h, r.height() * 0.62, k)


def _p_visto(p, r):
    p.translate(r.center())
    p.scale(r.width() / 2.8, r.width() / 2.8)
    q = linea((-0.95, 0.02), (-0.25, 0.68), (1.05, -0.82))
    for col, g, dy in (('#5A1244', 0.60, 0.15), ('#A02C42', 0.60, 0.08), ('#FFC46A', 0.60, 0.0), ('#4A1638', 0.50, 0.0), ('#FFF6E4', 0.40, 0.0)):
        trazo(p, q.translated(0, dy), col, g, PLANA, VIVA)


def _p_cielo(p, r):
    """El cartel de la transición: cielo a bandas, sol enorme y la tierra violeta. El horizonte, al 56 %."""
    w, h, y, m = r.width(), r.height(), r.height() * 0.56, MARGEN
    p.fillRect(r.adjusted(-m, -m, m, m), QColor('#C04A48'))    # (opaco debajo de todo: entre el cielo y la tierra quedaba media línea transparente)
    p.fillRect(QRectF(-m, -m, w + 2 * m, y + m), grad(0, 0, 0, y, (0, '#1C0B3C'), (0.34, '#5C1250'), (0.68, '#C62A55'), (0.9, '#FF6A3D'), (1, '#FFA24E')))
    d, c = h * 0.36, QPointF(w / 2, y - h * 0.06)
    p.setClipRect(QRectF(-m, -m, w + 2 * m, y + m))
    for i, col in ((1.72, ROSA), (1.42, ROSA), (1.18, ORO)):
        s = QPainterPath()
        s.addEllipse(c, d * i, d * i)
        p.fillPath(s, color(col, 0.16))
    sol(p, c, d, ((0, '#FFF3C8'), (0.42, '#FFC24E'), (0.62, '#FF4F6E'), (1, '#FF4F6E')), ((-0.42, -0.385), (-0.2, -0.145), (0.0, 0.07)))
    p.setClipping(False)
    p.fillRect(QRectF(-m, y, w + 2 * m, h - y + m), grad(0, y, 0, h, (0, '#8E2A4E'), (0.16, '#4A1846'), (1, '#170A24')))
    p.fillPath(poli(((w * 0.5 - 6, y), (w * 0.5 + 6, y), (w * 1.02, h + m), (-w * 0.02, h + m))), grad(0, y, 0, h, (0, '#B5503F'), (0.2, '#35143A'), (1, '#12071C')))
    _lindes(p, QPointF(w / 2, y), w * 0.52, h - y + m, w * 0.005)


def _lindes(p, c, dx, H, g):
    for z, col in ((-1, ORO), (1, ROSA)):                  # los bordes de la carretera: oro a la izquierda, magenta a la derecha
        p.fillPath(poli(((c.x(), c.y()), (c.x() + z * dx + g, c.y() + H), (c.x() + z * dx - g, c.y() + H))), QColor(col))


def _carretera(p, c, w, H, alto, fase, vel, trozos):
    """Lo que se mueve, desde el punto de fuga `c`: el audio como colinas a los lados, las estelas (oro a la izquierda, magenta a la derecha, como en el GO) y la discontinua."""
    for lado in (-1, 1):
        for fila, (dx, cuerpo, luz, sube) in enumerate(((0.92, '#5A1A5E', '#D43A6A', 1.0), (0.66, '#3A1244', ORO, 0.55))):
            for i in range(trozos - 1, -1, -1):
                z = 0.62 + ((i - fase) % trozos) * 0.24
                x, y, g = c.x() + lado * w * dx / z, c.y() + H * 0.40 / z, w * 0.050 / z
                a = (0.12 + 0.30 * abs(math.sin(i * 0.52 + lado + fila)) + 0.12 * abs(math.sin(i * 2.1))) * alto * sube / z
                p.fillRect(QRectF(x - g / 2, y - a, g, a), QColor(cuerpo))
                p.fillRect(QRectF(x - g / 2, y - a, g, a * 0.26), QColor(luz))
    rayo = lambda k, g, a, b, col: p.fillPath(poli([(c.x() + w * k * u + g * u, c.y() + H * u) for g, u in ((-g, a), (g, a), (g, b), (-g, b))]), QColor(col))
    for i, k in enumerate((-0.50, -0.38, -0.25, -0.13, 0.13, 0.25, 0.38, 0.50)):
        z = (i * 0.37 + fase * (0.16 + 0.03 * (i % 4))) % 1.35
        a, b = corta(z - 0.16 - 0.3 * vel) ** 2.2, corta(z) ** 2.2
        if b > a:
            rayo(k, w * (0.004 + 0.003 * (i % 3)), a, b, (ORO, CREMA, '#FFC46A', ORO, ROSA, CORAL, MAGENTA, '#FF8DB8')[i])
    for i in range(5):
        z = ((i + fase * 0.55) % 5) / 5
        rayo(0, w * 0.013, z ** 2.6, corta(z + 0.08 + 0.03 * vel) ** 2.6, CREMA)


class Momentos:
    def vacio(self, p, r, e):
        """Una ventana inclinada a la autopista: el sol asoma por fuera, el audio pasa a los lados y las rayas no paran."""
        w, t = min(r.width(), r.height() * 1.75), e.t
        h = min(r.height(), w / 1.45)
        m = QRectF(r.center().x() - w / 2, r.center().y() - h * 0.30, w, h * 0.80)
        c, s, d = QPointF(m.center().x(), m.y() + m.height() * 0.46), m.height() * 0.28, h * 0.34
        v = letrero(m.x(), m.y(), m.right(), m.bottom(), s, 5)
        p.save()
        p.fillPath(v, grad(0, m.y(), 0, c.y(), (0, '#3B1250'), (0.55, '#B5265A'), (1, '#FF8A45')))
        halo(p, QPointF(c.x(), c.y() - d * 0.38), d * 1.25, ORO, 0.5)
        k = [(0.36 - 0.62 * ((i + t * 0.22) % 3) / 3, 0.10 * (1 - ((i + t * 0.22) % 3) / 3)) for i in range(3)]    # las rendijas suben despacio y se cierran
        sol(p, QPointF(c.x(), c.y() - d * 0.38), d, ((0, '#FFF3C8'), (0.42, '#FFC24E'), (0.7, '#FF4F6E'), (1, '#FF4F6E')), sorted((a, a + b) for a, b in k))
        p.setClipPath(v, Qt.ClipOperation.IntersectClip)
        p.fillRect(QRectF(m.x(), c.y(), w, m.bottom() - c.y()), grad(0, c.y(), 0, m.bottom(), (0, '#8E2A4E'), (0.3, '#40173F'), (1, '#1C0C28')))
        _lindes(p, c, w * 0.37, m.bottom() - c.y(), w * 0.005)
        _carretera(p, c, w * 0.62, m.bottom() - c.y(), h * 0.42, t * 1.6, 0.35, 11)
        p.restore()
        tubo(p, linea((m.x() + 5, m.bottom()), (m.right() - s - 5, m.bottom())), grad(m.x(), 0, m.right() - s, 0, (0, ORO), (0.5, CORAL), (1, ROSA)), 2.0)

    # ---- los momentos grandes
    def transicion(self, p, r, u, sentido, titulo, fuente):
        """Cinco carriles cruzan la ventana y descubren la autopista; el nombre viene del horizonte, frena delante de ti y pasa por encima, y el sol se abre a la página nueva."""
        w, h, fu = r.width(), r.height(), fuente.toString()
        s, lw, lh = letras(titulo, fu)
        k = min(w * 0.86 / lw, h * 0.36 / lh)
        d = round(p.device().devicePixelRatioF(), 2)
        tw, th = math.ceil(lw * k + 50 * k), math.ceil((lh * k + 25 * k) / 0.62)
        rotulo = placa(_p_titulo, tw, th, d, titulo, fu, round(k, 4))    # (se hace en el primer cuadro, cuando aún no hay nada a la vista)
        cielo = placa(_p_cielo, round(w), round(h), d)
        if u <= 0.0 or u >= 1.0:
            return
        c, fin, bandas, R = QPointF(r.x() + w / 2, r.y() + h * 0.56), tramo(u, 0.55, 1.0), [], 0.0
        p.save()
        if u < 0.40:
            ys, tapa = (0.0, 0.25, 0.46, 0.60, 0.77, 1.0), QPainterPath()
            tapa.setFillRule(Qt.FillRule.WindingFill)
            for i, dl in enumerate((0.085, 0.03, 0.0, 0.045, 0.10)):
                a, b, z = r.y() + h * ys[i], r.y() + h * ys[i + 1] + 0.6, tramo(u, dl, dl + 0.27)
                n = (b - a) * 0.42
                x = -n - 40 + (w + n * 2 + 60) * z * z * (3 - 2 * z)
                bandas.append((a, b, n, x, z))
                tapa.addPath(self._banda(r, a, b, n, -n - 60, x, sentido))
            p.setClipPath(tapa, Qt.ClipOperation.IntersectClip)
        elif fin > 0:
            R = 1.12 * math.hypot(w / 2, h * 0.56) * (0.02 + 0.98 * fin ** 2.1)
            tapa = QPainterPath()
            tapa.addRect(r)
            tapa.addEllipse(c, R, R)
            p.setClipPath(tapa, Qt.ClipOperation.IntersectClip)
        p.drawImage(QPointF(r.x() - MARGEN, r.y() - MARGEN), cielo)
        _carretera(p, c, w * 0.96, h * 0.44, h, u * 26.0, 0.2 + 1.1 * math.sin(math.pi * min(1.0, u / 0.9)) ** 2, 12)
        if R:                                              # los anillos del sol, pegados al hueco y cada vez más gordos
            a = R - 1.5
            for col, g in ((CREMA, 0.10), ('#FF8A3C', 0.13), (ROSA, 0.17), ('#7A1F55', 0.20)):
                b = a + R * g + 16 * min(1.0, fin * 6)
                aro(p, c, a - 0.5, b + 0.5, col)
                a = b
        p.restore()
        for (a, b, n, x, z), t in zip(bandas, ((ORO, ROSA), (ROSA, CREMA), (CREMA, ORO), (ORO, CORAL), (ROSA, ORO))):    # el frente de cada carril: faro y dos estelas planas
            m = 150 * math.sin(math.pi * z) + 12
            for col, x0, x1 in ((t[0], x - m, x + 2), (t[1], x, x + m * 0.45), (CREMA, x + m * 0.45, x + m * 0.45 + 9)) if 0 < z < 1 else ():
                p.fillPath(self._banda(r, a, b, n, x0, x1, sentido), QColor(col))
        z = tramo(u, 0.10, 0.44)
        e = 0.035 / (0.035 + (1 - sale(z) ** 1.25)) * (1 + 0.05 * tramo(u, 0.40, 0.56)) * (1 + 7.0 * tramo(fin, 0.0, 0.62) ** 2.1)
        if z <= 0 or fin > 0.62:
            return
        p.save()
        p.translate(c.x(), c.y() + h * (0.115 * min(1.0, e) - 0.20 * max(0.0, e - 1.05)))    # como todo lo que cuelga sobre la carretera: al acercarse, sube y se sale por arriba
        p.scale(e, e)
        x0, y0, corte = -tw / 2 - MARGEN, -th * 0.62 - MARGEN, round((MARGEN + th * 0.62 + (max(4.0, s.boundingRect().bottom()) + 20.5) * k) * d)    # las letras y, aparte, su reflejo, que se queda en el suelo
        for a, b, o in ((0, corte, 1.0), (corte, rotulo.height(), 1 - tramo(fin, 0.0, 0.16))):
            if o > 0:
                p.setOpacity(o)
                p.drawImage(QRectF(x0, y0 + a / d, rotulo.width() / d, (b - a) / d), rotulo, QRectF(0, a, rotulo.width(), b - a))    # (de cerca, borroso: parece velocidad)
        p.restore()

    @staticmethod
    def _banda(r, a, b, n, x0, x1, sentido):
        """Un trozo de carril entre x0 y x1 (inclinado n px), contado desde el lado por el que entra."""
        return poli([(r.x() + x, y) if sentido < 0 else (r.right() - x, y) for x, y in ((x0, a), (x1, a), (x1 + n, b), (x0 + n, b))])

    def golpe(self, p, centro, u, tam, semilla=0):
        """Acelerón: las estelas salen disparadas del punto (oro a un lado, magenta al otro) y dos letreros de neón se abren con ellas."""
        if u <= 0 or u >= 1:
            return
        x, y = centro.x(), centro.y()
        p.save()
        for i, (col, g) in enumerate(((ROSA, 40.0), (ORO, 24.0), (CREMA, 13.0))):
            k, q = sale(tramo(u, 0.05 * i, 0.66 + 0.12 * i)), (1 - tramo(u, 0.05 * i, 0.72 + 0.12 * i)) ** 1.7
            if q > 0.01 and k > 0:
                a, b = tam * (0.74 - 0.20 * i) * k, tam * (0.36 - 0.10 * i) * k
                trazo(p, letrero(x - a, y - b, x + a, y + b, b * 0.6, 0), color(col, min(1.0, q * 4)), g * q * tam / 300, PLANA, VIVA)
        for i in range(26):
            f = (i * 0.618 + semilla * 0.37) % 1.0
            a, k, l = 2 * math.pi * (i + 0.6 * f) / 26, tramo(u, 0.10 * f, 0.72 + 0.28 * f), tam * (0.45 + 0.55 * f)
            d1, d0, ca, sa = l * sale(k), l * sale(tramo(k, 0.22, 1.0)), math.cos(a), math.sin(a) * 0.72    # algo aplastado: es el suelo visto en perspectiva
            g = (2.2 + 6.0 * ((i * 0.77) % 1.0)) * tam / 300 * (1 - k) + 0.6
            if d1 - d0 > 1:
                q = ((d0, 0), (d1, g), (d1 + g, 0), (d1, -g))
                p.fillPath(poli([(x + ca * m - sa * n, y + sa * m + ca * n) for m, n in q]), QColor((CREMA, ORO, CORAL)[i % 3] if ca < 0 else (ROSA, MAGENTA, '#FFD08A')[i % 3]))
        p.restore()

    def cargando(self, p, r, e, v=None):
        """El audio como ciudad y el coche que la recorre: enciende cada barra al pasar."""
        w, h, t = r.width(), r.height(), e.t
        y, s = r.y() + h * 0.66, (t * 0.55) % 1.35 - 0.1 if v is None else corta(v)
        n = max(8, min(44, int(w / 7)))
        for i in range(n):
            k = (i + 0.5) / n
            a = (0.16 + 0.84 * abs(math.sin(i * 1.9) * 0.6 + math.sin(i * 0.7 + 1) * 0.4) * (0.72 + 0.28 * math.sin(t * 5 + i * 1.3))) * h * 0.6
            on = max(0.0, 1 - abs(k - s) * (4 if k < s else 40)) if v is None else float(k <= s)
            p.fillRect(QRectF(r.x() + i * w / n, y - a, w / n * 0.6, a), mezcla('#6B3A80', mezcla(ROSA, ORO, k), on))
        p.fillRect(QRectF(r.x(), y + 1.5, w, 1.4), QColor(FILO))
        x, y2, q = r.x() + w * corta(s), y + min(h * 0.17, 12.0), r.x() - (t * 60) % 24
        while q < r.right():                               # la discontinua pasa siempre: que se vea que está vivo
            a, b = max(r.x(), q), min(r.right(), q + 12)
            if b > a:
                p.fillRect(QRectF(a, y2 - 0.8, b - a, 1.6), QColor(FILO))
            q += 24
        x0 = r.x() if v is not None else max(r.x(), x - w * 0.35)
        if x > x0 + 1:
            p.fillPath(poli(((x0, y2 - 0.6), (x, y2 - 2.6), (x, y2 + 2.6), (x0, y2 + 0.6))), grad(x0, 0, x, 0, (0, color(MAGENTA, 0.9 if v is not None else 0)), (0.6, CORAL), (1, '#FFC46A')))
        if -0.02 < s < 1.02:
            halo(p, QPointF(x, y2), 13, '#FFD9A0', 0.9)
            p.fillPath(letrero(x - 5.5, y2 - 4.5, x + 5.5, y2 + 4.5, 3.4, 1.5), QColor(CREMA))

    def logrado(self, p, r, u):
        """Amanece: el sol sale del borde de abajo, el audio se levanta en ola, las estelas suben a los lados y el visto llega del horizonte; luego se pone todo."""
        if u <= 0 or u >= 1:
            return
        w, h, cx, y, fin = r.width(), r.height(), r.center().x(), r.bottom(), tramo(u, 0.72, 1.0) ** 3
        R = h * 0.60
        c = QPointF(cx, y + R * 1.1 - R * 1.28 * rebote(tramo(u, 0.02, 0.34), 1.3) + R * 1.7 * fin)
        disco = lambda *d: (s := QPainterPath(), [s.addEllipse(c, q, q) for q in d])[0]
        p.save()
        p.setClipRect(r, Qt.ClipOperation.IntersectClip)
        radios = [R] + [max(R, R * k * rebote(tramo(u, 0.05 + 0.035 * i, 0.36 + 0.03 * i), 2.2)) for i, k in enumerate((1.14, 1.33))]    # anillos planos que llegan uno detrás de otro
        s = disco(max(radios) - 1)
        s.addRect(r)
        p.fillPath(s, color('#1C0B2E', 0.74 * sale(tramo(u, 0, 0.16)) * (1 - tramo(u, 0.74, 0.98))))
        for i, col in enumerate(('#F0503F', '#A81D58')):
            aro(p, c, max(radios[:i + 1]) - 1, radios[i + 1], col)
        p.fillPath(disco(R), grad(0, c.y() - R, 0, c.y() + R * 0.5, (0, '#FFF3C8'), (0.5, '#FFC24E'), (1, '#FF5A5A')))
        for i in range(5):                                 # las rendijas bajan sin parar
            k = ((i + u * 5) % 5) / 5
            yy = -0.36 + 1.05 * k
            a = R * math.sqrt(max(0.0, 1 - max(abs(yy), abs(yy + 0.1 * k)) ** 2))
            p.fillRect(QRectF(cx - a, c.y() + R * yy, 2 * a, R * 0.10 * k), QColor('#F0503F'))
        for i in range(18):                                # estelas que suben, como faros que se van
            f = (i * 0.618) % 1.0
            z = tramo(u, 0.12 + 0.30 * f, 0.50 + 0.36 * f)
            d1, d0 = h * (0.2 + 1.25 * sale(z)), h * (0.2 + 1.25 * sale(tramo(z, 0.25, 1.0)))
            if 0 < z < 1 and d1 > d0 + 1:
                a = math.pi * (0.06 + 0.88 * (i + 0.5) / 18)
                g, ca, sa = (3 + 6 * f) * (1 - z) + 1, math.cos(a), -math.sin(a)
                q = [(cx + ca * m - sa * n, y - h * 0.32 + sa * m + ca * n) for m, n in ((d0, 0.3), (d1, g), (d1, -g), (d0, -0.3))]
                p.fillPath(poli(q), QColor((ORO, CREMA, CORAL)[i % 3] if ca < 0 else (ROSA, '#FF8DB8', ORO)[i % 3]))
        n = 40
        for i in range(n):                                 # las colinas de audio, en ola desde el centro
            k = (i + 0.5) / n * 2 - 1
            z = rebote(tramo(u, 0.08 + 0.17 * abs(k), 0.32 + 0.17 * abs(k)), 2.4) * (1 - tramo(u, 0.80 - 0.10 * abs(k), 0.98 - 0.05 * abs(k)) ** 3)
            a = h * (0.05 + 0.36 * abs(k) ** 1.4 * (0.45 + 0.55 * abs(math.sin(i * 1.9) * 0.7 + math.sin(i * 0.8) * 0.3))) * max(0.0, z) * (0.94 + 0.06 * math.sin(u * 40 + i))
            x, g = r.x() + (i + 0.16) * w / n, w / n * 0.68
            p.fillRect(QRectF(x, y - a, g, a), QColor('#3A1244'))
            p.fillRect(QRectF(x, y - a, g, min(a, h * 0.022)), QColor(ORO if k < -0.15 else ROSA if k > 0.15 else CREMA))
        z = tramo(u, 0.14, 0.35)                           # el visto: crema con filo de oro, como el GO
        if z > 0 and fin < 0.98:
            k, yy = h * 0.20 * rebote(z, 2.0) * (1 - 0.25 * fin), y - h * 0.46 + h * 0.9 * fin
            t = round(h * 0.56)
            im, e = placa(_p_visto, t, t, round(p.device().devicePixelRatioF(), 2)), k / (h * 0.20)
            p.translate(cx, yy)
            p.scale(e, e)
            p.drawImage(QPointF(-t / 2 - MARGEN, -t / 2 - MARGEN), im)
        p.restore()
