# CineCaptions · By Cinema Productions
# 1_codigo/pieles/enjambre_momentos.py — v6.14: lo que se mueve en grande en «Enjambre»: cambio de página, golpe, carga, celebración y la escena de una pantalla vacía.
"""
La regla para que vaya rápido: lo que ya se ha posado está en una placa; en cada cuadro solo se calculan los granos que vuelan.
"""
import math
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPainterPathStroker, QPen

from pieles.base import MARGEN, color, placa
from pieles.enjambre_dibujo import (CLARO_A_NARANJA, DENSO, FUEGO, NARANJA, _calor_letra, corta, en_grueso, foco, grad, granos, halo, letras, poner, puntos,
                                    sale, suave, tirada, tramo)


def _p_titulo_luz(p, r, titulo, fuente, k):
    s, _, h, *_ = letras(titulo, fuente)
    p.translate(r.width() / 2, r.height() * 0.60)
    halo(p, QPointF(0, -h * k * 0.5), r.width() * 0.52, NARANJA, 0.30, h * k * 1.0)
    p.scale(k, k)
    for g, a in ((34, 0.05), (26, 0.06), (19, 0.08), (13, 0.11), (8, 0.18), (4, 0.4)):
        p.strokePath(s, QPen(color(NARANJA, a), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.BevelJoin))


def _p_titulo(p, r, titulo, fuente, k):
    """Lo macizo de las letras y su luz (los granos van encima, sueltos), con el reflejo en el suelo pulido. Se apoyan al 60 % de `r`."""
    s, w, h, _, x, y, canto = letras(titulo, fuente)
    en_grueso(p, r, _p_titulo_luz, titulo, fuente, k)
    p.translate(r.width() / 2, r.height() * 0.60)
    p.scale(k, k)
    p.save()
    p.scale(1, -0.75)
    p.translate(0, 40)
    p.fillPath(s, grad(0, 0, 0, -h, (0, color('#E8760F', 0.50)), (0.7, color('#8A3F0C', 0.14)), (1, color('#7A360B', 0))))
    p.restore()
    p.fillPath(s, grad(0, -h, 0, 0, *CLARO_A_NARANJA))
    granos(p, x, y, _calor_letra(y, h, canto, tirada(len(x), 2)[2]), DENSO, 1.45 / k)


@lru_cache(maxsize=8)
def _figura(i):
    """Lo que forma el enjambre cuando no hay nada: 0 un vídeo · 1 un subtítulo · 2 una onda. En un cuadro de 2×1,3 centrado, ordenados para que viajen en bandada."""
    s, t = QPainterPath(), QPainterPath()
    if i == 0:
        s.addRoundedRect(QRectF(-100, -64, 200, 128), 22, 22)
        t.moveTo(-22, -36)
        t.lineTo(42, 0)
        t.lineTo(-22, 36)
        t.closeSubpath()
        s = s.subtracted(t)
    elif i == 1:
        s.addRoundedRect(QRectF(-100, -58, 200, 96), 26, 26)
        t.moveTo(-58, 30)
        t.lineTo(-62, 68)
        t.lineTo(-18, 32)
        s = s.united(t)
        for x, y, w in ((-72, -34, 88), (26, -34, 46), (-72, -4, 40), (-22, -4, 94)):
            q = QPainterPath()
            q.addRoundedRect(QRectF(x, y, w, 15), 7, 7)
            s = s.subtracted(q)
    else:
        for j in range(11):
            a = 14 + 50 * abs(math.sin(j * 1.25 + 0.6)) * math.sin(math.pi * (j + 0.8) / 11.6)
            s.addRoundedRect(QRectF(-98 + j * 18, -a, 12, 2 * a), 6, 6)
    x, y, canto = puntos(s, 8000, i)
    o = np.argsort(np.arctan2(y, x) + 0.25 * np.sin(x * 0.05))
    return x[o] / 100, y[o] / 100, canto[o]


@lru_cache(maxsize=1)
def _tropa():
    """La bandada de la transición: a qué altura va cada uno, cuánto por delante o por detrás del frente (en anchos de ventana), su calor y su desorden."""
    a, b, c, z, g, g2, _ = tirada(9000, 8)
    k = np.log(np.maximum(1e-4, c))
    lejos = np.where(b < 0.24, -k * 0.060, np.where(b < 0.62, k * 0.080, g2 * 0.013))    # exploradores, rezagados y el lomo, apretado
    return a, lejos, np.clip(1.10 * np.exp(-np.abs(lejos) / 0.045) + 0.45 * (z - 0.6), 0, 1), g


def _trazo_visto():
    s = QPainterPath(QPointF(-86, 4))
    s.lineTo(-22, 66)
    s.lineTo(94, -70)
    return s


@lru_cache(maxsize=1)
def _visto():
    pluma = QPen(Qt.GlobalColor.black, 43, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    x, y, canto = puntos(QPainterPathStroker(pluma).createStroke(_trazo_visto()).simplified(), 12000, 5)
    return x / 100, y / 100, canto


def _p_luz(p, r, a):
    p.fillRect(r, foco(r.center(), r.width() / 2, NARANJA, a, r.height() / 2))


def _p_visto(p, r):
    """Lo macizo del visto y su luz. `r` mide 2,9 veces el radio de la figura."""
    p.translate(r.center())
    p.scale(r.width() / 290, r.width() / 290)
    for i in range(16, -1, -1):
        c = color(NARANJA, 0.012 + 0.0045 * (16 - i)) if i else QColor('#F0821A')
        p.strokePath(_trazo_visto(), QPen(c, 42 + 3.4 * i, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    x, y, canto = _visto()
    granos(p, x * 100, y * 100, np.clip(0.18 + 0.45 * canto + 0.45 * tirada(len(x), 6)[2], 0, 1), DENSO, 1.7 * 290 / r.width())


class Momentos:
    def vacio(self, p, r, e):
        """El enjambre no sabe estarse quieto: forma un vídeo, un subtítulo y una onda, y de una figura a otra vuela en bandada. Debajo, su reflejo en el suelo."""
        k = min(r.width() / 2.5, r.height() / 1.9)
        c, t = QPointF(r.center().x(), r.center().y() - k * 0.12), e.t / 3.4
        i, z = int(t) % 3, t % 1.0
        x0, y0, c0 = _figura(i)
        x1, y1, c1 = _figura((i + 1) % 3)
        u, v, w, _, g, g2, _ = tirada(len(x0), 1)
        o = np.arange(len(x0)) / len(x0)
        s = suave((z - 0.58 - 0.16 * o - 0.03 * w) / 0.23)
        vuelo = np.sin(np.pi * s)
        a = 2.4 * s + o * 6.2832
        x = x0 + (x1 - x0) * s + vuelo * (0.55 * np.cos(a) + 0.10 * g) + 0.008 * np.sin(e.t * 2.1 + u * 40)
        y = y0 + (y1 - y0) * s + vuelo * (0.26 * np.sin(a) + 0.10 * g2) + 0.008 * np.cos(e.t * 1.7 + v * 40)
        calor = np.clip(0.28 + 0.30 * (c0 + (c1 - c0) * s) + 0.35 * (w - 0.3) + 0.35 * vuelo, 0, 1)
        halo(p, c, k * 1.25, NARANJA, 0.20, k * 0.85)
        q = slice(0, None, 4)                              # el reflejo: pocos, aplastados y temblando
        granos(p, c.x() + x[q] * k + g[q] * 1.4, c.y() + k * 0.86 - (y[q] - 0.66) * k * 0.18, calor[q] * 0.5, FUEGO, 1.0, 0.45)
        granos(p, c.x() + x * k, c.y() + y * k, calor, FUEGO, 1.0 if k < 130 else 1.4)

    # ---- los momentos grandes
    def transicion(self, p, r, u, sentido, titulo, fuente):
        """La bandada cruza la ventana y la deja a oscuras; de lo que suelta a su paso se hace el nombre; y la misma bandada, al irse, se lo lleva y descubre la página."""
        w, h, fu = r.width(), r.height(), fuente.toString()
        s, lw, lh, lb, tx, ty, canto = letras(titulo, fu)
        k = min(w * 0.84 / lw, h * 0.36 / lh)
        tw, th, d = math.ceil(lw * k + 60 * k), math.ceil(lh * k * 2.6), round(p.device().devicePixelRatioF(), 2)
        macizo = placa(_p_titulo, tw, th, d, titulo, fu, round(k, 4))    # (se hace en el primer cuadro, cuando aún no hay nada a la vista)
        if u <= 0.0 or u >= 1.0:
            return
        sg = -1.0 if sentido >= 0 else 1.0                 # hacia dónde vuela: si la página nueva está a la derecha, la bandada viene de allí
        base, cy = r.x() if sg > 0 else r.right(), r.y() + h * 0.56
        va, viene = tramo(u, 0.56, 1.0), tramo(u, 0.0, 0.44)
        frente = lambda y, z, f: (w + 2 * 0.34 * w) * z - 0.34 * w + 0.13 * w * np.cos((y / h - 0.45) * 3.1) + 0.045 * w * np.sin(y / h * 7.5 + f) + 0.02 * w * np.sin(y / h * 17 - 1.7 * f)
        z1, z0 = viene ** 1.25 if viene < 1 else 1.0, va ** 1.5
        yy = np.linspace(0, h, 26)
        lleva = frente(yy, z1, u * 9) if viene < 1 else np.full(26, w + 40.0)
        deja = frente(yy, z0, 4 + u * 9) if va > 0 else np.full(26, -40.0)
        pts = [(base + sg * a, r.y() + b) for a, b in zip(np.concatenate((lleva, deja[::-1])), np.concatenate((yy, yy[::-1])))]
        tapa = QPainterPath(QPointF(*pts[0]))
        for q in pts[1:]:
            tapa.lineTo(*q)
        tapa.closeSubpath()
        sala = grad(0, r.y(), 0, r.bottom(), (0, '#0A0403'), (0.62, '#160A05'), (0.66, '#2A1206'), (1, '#120805'))
        p.save()
        if viene >= 1 and va <= 0:
            p.fillRect(r.adjusted(-2, -2, 2, 2), sala)         # (con medio píxel de más: en ventanas de ancho impar a 125 % quedaba una rendija)
        else:
            p.fillPath(tapa, sala)
            p.setClipPath(tapa, Qt.ClipOperation.IntersectClip)
        T = p.deviceTransform()                            # clavado en el píxel: así se copia tal cual, sin estirar, y cuesta la quinta parte
        x0, y0 = r.x() + w / 2 - tw / 2 - MARGEN, cy - th * 0.60 - MARGEN
        x0, y0 = (round(x0 * T.m11() + T.dx()) - T.dx()) / T.m11(), (round(y0 * T.m22() + T.dy()) - T.dy()) / T.m22()
        o, an = p.opacity(), macizo.width() // 16
        if viene >= 1:
            p.drawImage(QPointF(x0, y0), macizo)
        for i in range(17 if viene < 1 else 0):            # lo macizo del nombre cuaja por franjas, detrás de los granos que se posan
            x = x0 + i * an / d
            al = tramo(viene - ((sg * (x - base) / w + 0.34) / 1.68) ** 0.8, 0.10, 0.24) if 0 <= x - r.x() <= w else 0.0
            if al > 0:
                p.setOpacity(o * al)
                p.drawImage(QRectF(x, y0, an / d, macizo.height() / d), macizo, QRectF(i * an, 0, an, macizo.height()))
        p.restore()
        paso = (sg * (r.x() + w / 2 + tx * k - base) / w + 0.34) / 1.68    # cuándo le pasa la bandada por encima a cada grano del nombre
        t = 1.45 * min(1.7, max(0.8, h / 860))
        par = np.arange(len(tx)) % 5 < 3                   # vuelan tres de cada cinco: con la prisa no se echan de menos
        if u < 0.56:                                       # llega: sigue volando un poco y se posa (los ya posados están en `macizo`); y al final un brillo recorre la palabra
            j = u / 0.44 - paso ** 0.8 - 0.02
            q = np.flatnonzero(((j > 0) & (j < 0.30) & par) | (np.abs(tx / lw + 0.62 - 6.5 * (u - 0.40)) < 0.035))
        else:                                              # y se va: arranca despacio, se abre y se pierde delante de la bandada
            j = (va - paso ** 0.667 + 0.05) / 0.30
            q = np.flatnonzero((j > 0) & (j < 0.55 + 0.6 * tirada(len(tx), 2)[0]) & par)
        a, b, c, _, g, g2, _ = tirada(len(tx), 2)[:, q]
        X, Y, j, cq = r.x() + w / 2 + tx[q] * k, cy + ty[q] * k, j[q], canto[q]
        if u < 0.56:
            f = (1 - suave(j / (0.17 + 0.10 * c))) ** 1.5
            X, Y = X + sg * (90 - 420 * c) * f + g * 46 * f, Y + (g2 * 90 + 120 * np.sin(paso[q] * 9)) * f
            calor = np.where(j >= 0.30, 0.95, 0.22 + 0.42 * cq + 0.40 * (c - 0.2) - 0.10 * f)
        else:
            X, Y = X + sg * (900 * j ** 1.7 * (0.5 + b)) + g * 60 * j, Y + (g2 * 170 - 110) * j ** 1.3
            calor = 0.22 + 0.42 * cq + 0.40 * (c - 0.2) + 0.15 * np.minimum(j, 0.6)
        granos(p, X, Y, np.clip(calor, 0, 1), DENSO, t)
        for z, fase, en in ((z1, u * 9, viene), (z0, 4 + u * 9, va)):
            if 0 < en < 1:
                self._bandada(p, r, sg, base, lambda y: frente(y, z, fase), math.sin(math.pi * en) ** 0.7)

    @staticmethod
    def _bandada(p, r, sg, base, frente, vel):
        """El frente: miles de granos apretados en su borde, exploradores por delante y rezagados por detrás, y brasas gordas en primer plano."""
        w, h = r.width(), r.height()
        a, lejos, calor, g = _tropa()
        lejos = lejos * w
        y = a * h * 1.06 - h * 0.03
        x = frente(y) + lejos * (0.5 + 0.7 * vel)
        y = y + g * (5 + np.abs(lejos) * 0.14) + 9 * np.sin(x * 0.02)
        for i in range(14):
            f = frente(np.array([h * (i + 0.5) / 14]))[0]
            poner(p, QRectF(base + sg * f - w * 0.09, r.y() + h * (i + 0.5) / 14 - h * 0.14, w * 0.18, h * 0.28), _p_luz, 0.42)
        t = 1.45 * min(1.7, max(0.8, h / 860))
        granos(p, base + sg * x, r.y() + y, calor, FUEGO, t)
        q = slice(0, 500)
        granos(p, base + sg * (x[q] + 60 * vel), r.y() + y[q], np.clip(calor[q] + 0.1, 0, 1), FUEGO, 2.2 * t)
        for i in range(8):                                 # brasas desenfocadas, pegadas a la cámara: van por delante y más deprisa
            z = h * ((i * 0.618) % 1.0)
            halo(p, QPointF(base + sg * (frente(np.array([z]))[0] + (110 + 260 * ((i * 0.37) % 1.0)) * (0.3 + vel)), r.y() + z), (14 + 34 * ((i * 0.77) % 1.0)) * h / 860, '#FFB24A', 0.60)

    def golpe(self, p, centro, u, tam, semilla=0):
        """Se levanta el enjambre: un anillo de granos que se abre girando, se frena y cae como brasas."""
        if u <= 0 or u >= 1:
            return
        a, b, c, d, g, g2, _ = tirada(3600, semilla * 3 + 1)
        z = np.clip((u - 0.07 * c) / (0.66 + 0.27 * d), 0, 1)
        s = 1 - (1 - z) ** 3
        onda = b < 0.5                                     # la mitad es una onda redonda y apretada; la otra, catorce chorros que la atraviesan
        q = np.minimum(tam * 0.95, tam * s * np.where(onda, 0.70 + 0.035 * g * (1 + 2 * z), 0.16 + 0.78 * c))
        t = np.where(onda, a * 6.2832, np.floor(a * 14) * 0.4488 + semilla + 0.055 * g2) + 0.55 * s
        x, y = centro.x() + np.cos(t) * q, centro.y() + np.sin(t) * q * 0.94 + tam * 0.12 * z * z * c
        if u < 0.45:
            halo(p, centro, tam * 0.75 * sale(u / 0.3), NARANJA, 0.85 * (1 - u / 0.45) ** 1.3)
        calor = np.clip(1.20 - 1.0 * z + 0.30 * (d - 0.5), 0, 1)
        calor[(z >= 1) | (z <= 0)] = -1.0
        granos(p, x, y, calor, FUEGO, (1.2 + 1.1 * (1 - u)) * max(0.6, tam / 300))

    def cargando(self, p, r, e, v=None):
        """Sin saber cuánto falta, un cometa que da vueltas en ocho; sabiéndolo, granos que llueven y van llenando la barra."""
        t, c, w, h = e.t, r.center(), r.width(), r.height()
        if v is None:
            u, b, z, _, g, g2, _ = tirada(int(min(1500, 500 + w * 2)), 12)
            rx, ry = min(w * 0.46, h * 1.5), h * 0.36
            k = 1 - u ** 1.6                               # 1 = cabeza
            a = t * 2.6 - (1 - k) * 2.5
            d = (0.4 + 3.4 * (1 - k)) * min(1.6, h / 60)
            hx, hy = c.x() + rx * math.sin(t * 2.6), c.y() + ry * math.sin(t * 5.2) * 0.9
            halo(p, QPointF(hx, hy), min(20.0, h * 0.28), NARANJA, 0.6)
            return granos(p, c.x() + rx * np.sin(a) + g * d, c.y() + ry * np.sin(2 * a) * 0.9 + g2 * d, np.clip(k ** 1.5 * 1.1 - 0.25 * z, 0, 1), FUEGO, 1.1)
        v, m = corta(v), min(14.0, max(8.0, h * 0.24))
        q = QRectF(r.x(), min(r.bottom() - m, c.y() + h * 0.12), w, m)
        self.barra(p, q, v)
        a, b, z, _, g, _, _ = tirada(90, 13)
        f = (a + t * (0.7 + 0.5 * b)) % 1.0                # los que van llegando: caen en arco hacia la cabeza
        x1 = q.x() + max(m, w * v)
        granos(p, np.clip(x1 - m * 0.4 + (1 - f) * (18 + 40 * z) + g * 2, r.x(), r.right()), q.center().y() - (1 - f ** 2) * h * 0.52 * (0.4 + 0.6 * b), np.clip(0.3 + 0.7 * f, 0, 1), FUEGO, 1.1)

    def logrado(self, p, r, u):
        """De los cuatro costados acude el enjambre y forma un visto enorme; late, revienta en fuegos y las brasas caen."""
        if u <= 0 or u >= 1:
            return
        w, h = r.width(), r.height()
        c, k = QPointF(r.x() + w / 2, r.y() + h * 0.48), h * 0.30
        x0, y0, canto = _visto()
        a, b, z, _, g, g2, g3 = tirada(len(x0), 6)
        p.fillRect(r, color('#0A0403', 0.80 * sale(u / 0.14) * (1 - tramo(u, 0.74, 0.99))))
        late = 1 + 0.10 * math.exp(-((u - 0.37) / 0.035) ** 2)
        lejos = 0.66 * math.hypot(w, h)
        t = 1.9 * min(1.7, max(0.8, h / 860))
        m = tramo(u, 0.24, 0.35) * (1 - tramo(u, 0.60, 0.645))
        halo(p, c, h * 0.52, NARANJA, 0.46 * m + 0.5 * math.exp(-((u - 0.625) / 0.03) ** 2))
        for i in range(2):                                 # dos anillos de granos que se abren con el latido
            n = tramo(u, 0.345 + 0.05 * i, 0.66 + 0.05 * i)
            if 0 < n < 1:
                j = tirada(2600, 20 + i)
                d = h * (0.28 + 0.55 * sale(n)) * (1 + 0.035 * j[4] * (1 + n))
                granos(p, c.x() + np.cos(j[0] * 6.2832) * d, c.y() + np.sin(j[0] * 6.2832) * d, np.clip(1 - n + 0.3 * (j[2] - 0.5), 0, 1), FUEGO, 1.6, 1 - n ** 3)
        if m > 0.01:
            lado = round(2.9 * k)
            im, o = placa(_p_visto, lado, lado, round(p.device().devicePixelRatioF(), 2)), p.opacity()
            p.save()
            p.translate(c)
            if late > 1.002:                               # (sin latido no se estira: se copia tal cual)
                p.scale(late, late)
            p.setOpacity(o * m)
            p.drawImage(QPointF(-lado / 2 - MARGEN, -lado / 2 - MARGEN), im)
            p.restore()
        if u < 0.36:                                       # siete cometas entran en remolino; cada grano sabe en qué cola va y a cuánto de la cabeza
            n, cola = np.floor(a * 7), b ** 1.4
            f = (1 - suave((u - 0.02 - 0.105 * cola - 0.012 * n) / 0.235)) ** 1.25
            q = np.flatnonzero(f < 1)
            f, n, cola, z = f[q], n[q], cola[q], z[q]
            giro, llega, ancho = n * 0.8976 + 2.6 * f, k * late * (1 - f) ** 4, h * 0.045 * np.minimum(1, 5 * f) * (0.12 + cola)    # hasta el final van en fila; solo entonces se reparten
            X, Y = x0[q] * llega + np.cos(giro) * lejos * f + g[q] * ancho, y0[q] * llega + np.sin(giro) * lejos * f * 0.85 + g2[q] * ancho
            granos(p, c.x() + X, c.y() + Y, np.clip(0.26 + 0.36 * canto[q] + 0.45 * (z - 0.25) + (0.42 - 0.85 * cola) * np.minimum(1, 3 * f), 0, 1), FUEGO, t)
            for i in range(7):                             # las cabezas
                q = (1 - float(suave((u - 0.02 - 0.012 * i) / 0.235))) ** 1.25
                if 0.06 < q < 1:
                    halo(p, c + QPointF(math.cos(i * 0.8976 + 2.6 * q) * lejos * q, math.sin(i * 0.8976 + 2.6 * q) * lejos * q * 0.85), h * 0.05, '#FFB24A', 0.85)
        elif u > 0.59:                                     # y revienta: salen hacia fuera, se frenan y caen
            s = np.clip((u - 0.60 - 0.03 * z) / 0.36, 0, 1)
            q = np.flatnonzero(s <= 0.62 + 0.38 * b)
            s, b, z = s[q], b[q], z[q]
            t1, d = np.arctan2(y0[q], x0[q]) + 0.5 * g3[q], h * (1 - (1 - s) ** 3)
            X, Y = x0[q] * k + np.cos(t1) * d * (0.12 + 0.62 * b), y0[q] * k + np.sin(t1) * d * (0.10 + 0.50 * b) + h * 0.42 * s * s * (0.4 + z)
            granos(p, c.x() + X, c.y() + Y, np.clip(0.26 + 0.36 * canto[q] + 0.45 * (z - 0.25) - 0.9 * np.maximum(0, s - 0.25), 0, 1), FUEGO, t)
