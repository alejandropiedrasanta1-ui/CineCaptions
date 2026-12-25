# CineCaptions · By Cinema Productions
# 1_codigo/pieles/helice_momentos.py — v6.14: lo que se mueve en grande con «Hélice de cine»: el cambio de página, el estallido, la cuenta atrás y la celebración.
"""La parte de PielHelice (helice.py) que solo es movimiento. Colores planos a propósito: a pantalla completa un degradado no cabe en 4 ms."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from pieles.base import color, mezcla, poner_placa, ruta
from pieles.helice_dibujo import (AMAR, AZUL, BASE, BASE2, CREMA, CUADROS, LEJOS, LUZ, NADA, NARAN, TEJA, TINTA, VERDE, pinta_cartel, puntos)
from pieles.trazos import azar, cartel, letra, propia, marcas, sale, salta, tramo


SUAVE = QPainter.RenderHint.Antialiasing
_estira = lambda f: (1.5, 1.3) if f == 'Anton' else (1.9, 0.94)              # (Anton ya es de cartel: se le pide menos)
cifra = lambda s: letra(s, propia('Anton-Regular.ttf'), 1.12)                # las cifras del GO


def _segun_pantalla(p, corre=0.0):
    """A pantalla completa, suavizar los cantos cuesta cuatro veces más y no se ve ni en una pantalla densa (200 %) ni cuando la película pasa a toda velocidad."""
    p.setRenderHint(SUAVE, p.device().devicePixelRatioF() < 1.75 and corre < 0.12)


def _pinta_disco(p, r, piel, fondo):
    piel._disco(p, r.center(), r.width() / 2, None, None, fondo)


class MomentosHelice:
    def _disco(self, p, c, radio, giro, num=None, fondo='#F1DFB6'):
        """La cuenta atrás del proyector: el disco del GO. giro: 0..1 de la aguja; None, sin aguja. (Todo a su tamaño: con p.scale, Qt tarda el triple en curvas.)"""
        R, cero = radio, QPointF(0, 0)
        p.save()
        p.translate(c)
        p.setPen(NADA)
        p.setBrush(QColor(BASE))
        p.drawEllipse(cero, R, R)
        p.setBrush(QColor(fondo))
        p.drawEllipse(cero, R * 0.955, R * 0.955)
        if giro is not None:
            p.setBrush(QColor('#D6BC86'))
            p.drawPie(QRectF(-R * 0.955, -R * 0.955, R * 1.91, R * 1.91), 90 * 16, round(-360 * 16 * giro))
        p.setBrush(QColor('#4A3521'))
        p.drawPath(QTransform.fromScale(R, R).map(marcas(48, 0.83, 0.90, 0.011)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor('#4A3521'), R * 0.020))
        p.drawEllipse(cero, R * 0.78, R * 0.78)
        p.drawEllipse(cero, R * 0.68, R * 0.68)
        p.drawLine(QPointF(-R * 0.95, 0), QPointF(R * 0.95, 0))
        p.drawLine(QPointF(0, -R * 0.95), QPointF(0, R * 0.95))
        if giro is not None:
            a = math.tau * giro
            p.setPen(QPen(QColor(TEJA), R * 0.045))
            p.drawLine(cero, QPointF(R * 0.94 * math.sin(a), -R * 0.94 * math.cos(a)))
        if num:
            p.setPen(NADA)
            p.setBrush(QColor(TINTA))
            k = R * min(1.02, 1.16 / max(0.1, cifra(num).boundingRect().width()))
            p.drawPath(QTransform.fromScale(k, k).map(cifra(num)))
        p.restore()

    def vacio(self, p, r, e):
        """Un proyector trabajando para nadie: los carretes giran, el haz tiembla y en la pared corre la cuenta atrás."""
        k, t = min(r.width() / 330, r.height() / 200), e.t
        p.save()
        p.translate(r.center())
        p.scale(k, k)
        p.setPen(NADA)
        haz = 5 + 1.2 * math.sin(t * 9) + 0.8 * math.sin(t * 23)
        for c, a in ((NARAN, 0.20), (AMAR, 0.62)):                      # el haz
            p.setBrush(color(c, a))
            p.drawPolygon(QPolygonF([QPointF(-22, 13), QPointF(104, -58 - haz if c == NARAN else -54), QPointF(104, 72 + haz if c == NARAN else 68), QPointF(-22, 27)]))
        for i in range(9):                                             # el polvo que se ve en la luz
            u = (azar(i) + t * (0.03 + 0.03 * azar(i + 40))) % 1
            p.setBrush(color(LUZ, 0.9 * math.sin(math.pi * u)))
            p.drawEllipse(QPointF(-10 + 100 * u, 20 + (azar(i + 9) - 0.5) * 96 * u + 3 * math.sin(t + i)), 1.6, 1.6)
        p.setBrush(QColor(BASE2))                                      # patas y cuerpo
        for x in (-104, -44):
            p.drawPolygon(QPolygonF([QPointF(x - 4, 44), QPointF(x + 4, 44), QPointF(x + (10 if x > -60 else -4), 92), QPointF(x + (4 if x > -60 else -10), 92)]))
        p.setBrush(QColor(TEJA))
        p.drawPath(ruta(QRectF(-124, -6, 88, 54), 9))
        p.setBrush(QColor('#A9330F'))
        p.drawPath(ruta(QRectF(-124, 32, 88, 16), 8))
        p.setBrush(QColor(BASE))
        p.drawPath(ruta(QRectF(-40, 7, 20, 26), 4))
        p.drawPath(ruta(QRectF(-114, 6, 34, 22), 5))
        p.setBrush(QColor(AMAR))
        for i in range(3):                                             # la lámpara por la rejilla
            p.drawPath(ruta(QRectF(-109 + i * 9, 10, 4.6, 14), 2.3))
        for x, y, ra, v in ((-108, -46, 34, 1.0), (-48, -34, 24, 1.42)):
            p.setBrush(QColor(BASE))
            p.drawEllipse(QPointF(x, y), ra, ra)
            p.setBrush(QColor(AZUL if ra > 30 else VERDE))
            p.drawEllipse(QPointF(x, y), ra * 0.86, ra * 0.86)
            p.setBrush(QColor(CREMA))
            for i in range(5):
                a = t * 1.3 * v + math.tau * i / 5
                p.drawEllipse(QPointF(x + ra * 0.52 * math.cos(a), y + ra * 0.52 * math.sin(a)), ra * 0.19, ra * 0.19)
            p.setBrush(QColor(AMAR))
            p.drawEllipse(QPointF(x, y), ra * 0.15, ra * 0.15)
        self._disco(p, QPointF(108, 6), 56, t % 1.0, str(3 - int(t) % 3))
        p.restore()

    # ---- los momentos grandes
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.78, 0.55, 2.0

    def _pasada(self, p, W, H, y0, desde, hasta, vel, tonos, dentro=None, canto=0.085):
        """La película de pie llenando W × H (centrada en 0, 0): el fotograma n va a la altura y0 + n·H. vel = lo que corre (fotogramas por cuadro): estira y borra."""
        b, x = W * canto, -W / 2
        ini, fin = max(-H * 1.2, y0 + (desde - 0.5) * H), min(H * 1.2, y0 + (hasta + 0.5) * H)
        if fin <= ini:
            return
        p.setBrush(QColor(BASE))
        p.drawRect(QRectF(x, ini, W, fin - ini))
        n = max(desde, math.ceil((-H * 1.2 - y0) / H))
        g = H * 0.028
        borra = min(0.34, vel * 0.55) * H
        while n <= hasta and y0 + (n - 0.5) * H < H * 1.2:
            c, y = QColor(tonos[n % len(tonos)] if n else CREMA), y0 + (n - 0.5) * H
            v = QRectF(x + b, y + g, W - 2 * b, H - 2 * g)
            if borra > H * 0.03:                                       # el barrido: el color se deshilacha hacia el corte
                f = borra / 9
                for i in range(4):
                    p.setBrush(mezcla(BASE, c, (i + 1) / 5))
                    p.drawRect(QRectF(v.x(), v.y() + f * i, v.width(), f + 1))
                    p.drawRect(QRectF(v.x(), v.bottom() - f * (i + 1) - 1, v.width(), f + 1))
                p.setBrush(c)
                p.drawRect(v.adjusted(0, f * 4, 0, -f * 4))
            else:
                p.setBrush(c)
                p.drawRoundedRect(v, H * 0.035, H * 0.035)
            if not n and dentro:
                p.save()
                p.translate(0, y + H / 2)
                dentro()
                p.restore()
            if n and dentro:                                           # la cuenta atrás, alargada por la velocidad
                k = H * 0.62
                p.save()
                p.setRenderHint(SUAVE, False)
                p.setBrush(QColor(TINTA if tonos[n % len(tonos)] in (AMAR, NARAN, CREMA) else CREMA))
                p.drawPath(QTransform.fromScale(k * 1.15, k * (1 + vel * 0.55)).map(cifra(str(abs(n)))).translated(0, y + H / 2))
                p.restore()
            n += 1
        s = QPainterPath()
        paso, largo = H / 6, H / 6 * min(0.94, 0.44 + vel * 1.2)
        y = ini + ((y0 - ini) % paso) - paso
        while y < fin:
            a, z = max(ini + 4, y + paso / 2 - largo / 2), min(fin - 4, y + paso / 2 + largo / 2)
            if z > a:
                for q in (x + b * 0.29, -x - b * 0.71):
                    s.addRoundedRect(QRectF(q, a, b * 0.42, z - a), b * 0.09, b * 0.09)
            y += paso
        p.setBrush(mezcla(LUZ, NARAN, min(0.55, vel)))
        p.drawPath(s)

    def transicion(self, p, r, u, sentido, titulo, fuente):
        if u <= 0.001 or u >= 0.999:
            return
        W, H, s = r.width(), r.height(), 1 if sentido >= 0 else -1
        N = 6
        if u < 0.45:                                                   # entra corriendo, se pasa de cuadro y se clava
            k = u / 0.45
            y = N * (1 - sale(tramo(k, 0, 0.80)) ** 0.9) - 0.09 * math.sin(math.pi * tramo(k, 0.72, 0.90)) + 0.03 * math.sin(math.pi * tramo(k, 0.88, 1))
            vel, lleno = 0.75 * (1 - tramo(k, 0, 0.74)) ** 1.2, sale(tramo(k, 0.0, 0.70))
        elif u <= 0.55:
            y, vel, lleno = 0.0, 0.0, 1.0
        else:                                                          # coge impulso y se rebobina
            k = (u - 0.55) / 0.45
            y = -0.05 * math.sin(math.pi * tramo(k, 0, 0.26)) + N * tramo(k, 0.14, 1) ** 2.4
            vel, lleno = 0.75 * tramo(k, 0.24, 0.8), 1 - tramo(k, 0.18, 1) ** 1.6
        p.save()
        _segun_pantalla(p, vel)
        p.setClipRect(r, Qt.ClipOperation.IntersectClip)
        p.translate(r.center())
        p.setPen(NADA)
        if lleno < 0.985:                                              # dos tiras más, lejos y al revés: la profundidad antes de que la grande lo tape todo
            for x, ang, z, f in ((-0.35, -13, 0.27, 0.0), (0.37, 10, 0.34, 0.5)):
                p.save()
                p.translate(W * x * s, 0)
                p.rotate(ang * s)
                p.scale(z, z)
                self._pasada(p, W * 0.60, H, -s * (y * 1.6 - 3.0) * H + f * H, -14, 14, vel * 0.7, LEJOS, canto=0.15)
                p.restore()
        z = 0.56 + 0.44 * lleno
        p.rotate((1 - lleno) * 15 * s)
        p.scale(z, z)
        if lleno < 0.98:
            p.setBrush(color('#000000', 0.42))
            a, b = sorted((s * (y - N + 0.5) * H, s * (y + 0.5) * H + s * H * 2))
            p.drawRect(QRectF(-W / 2 + W * 0.035, max(-1.3 * H, a), W, min(1.3 * H, b) - max(-1.3 * H, a)))

        quieto = lleno > 0.9995
        a_lo_ancho, a_lo_alto = round(W * 0.77), round(H * 0.46)

        def dentro():
            giro = tramo(u, 0.26, 0.74)
            self._disco(p, QPointF(0, 0), H * 0.44, giro)
            q = cartel(titulo, fuente.family(), a_lo_ancho, a_lo_alto, *_estira(fuente.family()))
            salto = (1 - tramo(u, 0.33, 0.47)) if u < 0.5 else tramo(u, 0.56, 0.66)
            for c, x, y in ((TEJA, H * 0.011, H * (0.013 + 0.10 * salto)), (TINTA, 0, 0)):      # el mismo nombre dos veces, fuera de registro, como una copia mal tirada
                if quieto:
                    b = q.boundingRect()
                    poner_placa(p, QRectF(x + b.x(), y + b.y(), math.ceil(b.width()), math.ceil(b.height())), pinta_cartel, titulo, fuente.family(), a_lo_ancho, a_lo_alto, c)
                else:                                                  # corriendo no se ve el diente de sierra y cuesta la cuarta parte
                    p.setRenderHint(SUAVE, False)
                    p.setBrush(QColor(c))
                    p.drawPath(q.translated(x, y))
        if s > 0:
            self._pasada(p, W, H, y * H, -N + 1, 3, vel, CUADROS, dentro)
        else:
            self._pasada(p, W, H, -y * H, -3, N - 1, vel, CUADROS, dentro)
        p.restore()

    def golpe(self, p, centro, u, tam, semilla=0):
        """El fogonazo de la lámpara: un aro de cuenta atrás que se abre y fotogramas saliendo disparados."""
        if u <= 0 or u >= 1:
            return
        k, f = sale(u), 1 - tramo(u, 0.35, 1) ** 1.5
        p.save()
        p.translate(centro)
        p.setPen(NADA)
        if u < 0.35:
            p.setBrush(color(LUZ, 0.8 * (1 - u / 0.35)))
            p.drawEllipse(QPointF(0, 0), tam * 0.42 * k, tam * 0.42 * k)
        p.setBrush(Qt.BrushStyle.NoBrush)                              # un lazo de película que se abre girando y se afina hasta romperse
        R, a = tam * (0.14 + 0.42 * k), tam * 0.22 * f * (1 - 0.35 * k)
        if a > 0.8:
            p.setPen(QPen(QColor(BASE), a))
            p.drawEllipse(QPointF(0, 0), R, R)
            for i in range(12):
                p.setPen(QPen(QColor(CUADROS[(i + semilla) % 6]), a * 0.62, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                p.drawArc(QRectF(-R, -R, 2 * R, 2 * R), round(16 * (i * 30 + 2 - 150 * k)), round(16 * 26 * f))
        p.setPen(NADA)
        for i in range(12):
            g = math.tau * (i + azar(i + semilla * 7) * 0.7) / 12
            q = sale(tramo(u, 0.02 + 0.10 * azar(i + 3), 1))
            d, w = tam * (0.10 + (0.56 + 0.26 * azar(i + semilla)) * q), tam * (0.095 + 0.075 * azar(i + 5)) * (1 - tramo(u, 0.5, 1) ** 2)
            p.save()
            p.translate(d * math.cos(g), d * math.sin(g) + tam * 0.10 * u * u)
            p.rotate(360 * (azar(i + 11) - 0.5) * (1 + q))
            p.setBrush(QColor(BASE))
            p.drawRect(QRectF(-w * 0.72, -w / 2, w * 1.44, w))
            p.setBrush(QColor(CUADROS[(i + semilla) % 5]))
            p.drawRect(QRectF(-w * 0.50, -w * 0.40, w, w * 0.80))
            p.restore()
        p.restore()

    def cargando(self, p, r, e, v=None):
        """La cuenta atrás: la aguja barre y la película corre por detrás. Con v, la aguja marca lo que lleva y el número es el tanto por ciento."""
        h = min(r.height(), r.width() * 0.9)
        c, t = r.center(), e.t
        if r.width() > h * 1.5:
            f = QRectF(r.x(), c.y() - h * 0.27, r.width(), h * 0.54)
            p.setPen(NADA)
            p.setBrush(QColor(BASE))
            p.drawPath(ruta(f, 3))
            x, paso = -(t * h * 1.1) % (h * 0.62 * 5) - h * 0.62 * 5, h * 0.62
            i = 0
            while x < f.width():
                a, b = max(2.0, x), min(f.width() - 2, x + paso - h * 0.06)
                if b - a > 1:
                    p.setBrush(QColor(CUADROS[i % 5]))
                    p.drawRoundedRect(QRectF(f.x() + a, f.y() + h * 0.105, b - a, f.height() - h * 0.21), 2, 2)
                x += paso
                i += 1
            p.setBrush(QColor('#CDB078'))
            puntos(p, f.x() + 2, f.right() - 2, (f.y() + h * 0.052, f.bottom() - h * 0.052), h * 0.054, h * 0.056, h * 0.124, -t * h * 1.1)
        u = t % 1.0
        z = 1 + 0.05 * (1 - tramo(u, 0, 0.22)) if v is None else 1.0      # un latido en cada número
        self._disco(p, c, h * 0.475 * z, u if v is None else max(0.0, min(1.0, v)), str(3 - int(t) % 3) if v is None else '%d' % round(v * 100))

    def _helice(self, p, W, H, fase, x0, x1, detras):
        """Media hélice (la de detrás o la de delante): fotogramas entre dos ondas corridas, como la película del GO alrededor de su disco."""
        A, kx, w, paso, med = H * 0.37, W * 0.60 / math.tau, W * 0.066, math.tau / 9, math.pi / 2
        som = 0.58 if detras else 0.0
        fino = p.testRenderHint(SUAVE) and not detras                  # lo caro es suavizar: solo los cantos de color de delante
        curva = lambda a, b, n, d, g: [QPointF(q * kx + d * w, A * math.sin(q + g)) for q in (a + (b - a) * i / n for i in range(n + 1))]
        luz = QPen(mezcla('#F0D9A6', BASE, som), w * 0.13, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.FlatCap)
        luz.setDashPattern([0.95, 1.15])
        luz.setDashOffset(-fase * kx * 1.6 / (w * 0.13))
        medias = []
        for tira in (0, 1):
            g = math.pi * tira + 0.9
            for j in range(-5, 6):                                     # de cresta a cresta: medias vueltas pares delante, impares detrás
                a, b = max(-med + j * math.pi - g, x0 / kx), min(med + j * math.pi - g, x1 / kx)
                if (j % 2 == 1) == detras and b - a > 0.01:
                    medias.append((tira, g, a, b, -med + j * math.pi - g + 0.16, med + j * math.pi - g - 0.16))
        p.setRenderHint(SUAVE, False)
        p.setBrush(QColor(BASE))
        for _, g, a, b, _, _ in medias:
            p.drawPolygon(QPolygonF(curva(a, b, 10, -1, g) + curva(b, a, 10, 1, g)))
        p.setPen(luz)
        for _, g, a, b, c, d in medias:                                # (junto a la cresta la tira está de canto: ahí no se ven)
            if min(b, d) > max(a, c):
                for k in (-0.85, 0.85):
                    p.drawPolyline(QPolygonF(curva(max(a, c), min(b, d), 9, k, g)))
        p.setPen(NADA)
        p.setRenderHint(SUAVE, fino)
        for tira, g, a, b, _, _ in medias:
            i = math.floor((a - fase) / paso)
            while fase + i * paso < b:
                c, d = max(a, fase + (i + 0.06) * paso), min(b, fase + (i + 0.94) * paso)
                if d - c > 0.01:
                    p.setBrush(mezcla(CUADROS[(i + tira * 2) % 6], BASE, som))
                    p.drawPolygon(QPolygonF(curva(c, d, 2, -0.70, g) + curva(d, c, 2, 0.70, g)))
                i += 1

    def logrado(self, p, r, u):
        """La hélice entera del GO cruza la ventana, la cuenta llega a cero y el disco se queda con el visto bueno."""
        if u <= 0 or u >= 1:
            return
        W, H = r.width(), r.height()
        ent, sal = sale(tramo(u, 0, 0.30)), tramo(u, 0.70, 1) ** 2
        p.save()
        _segun_pantalla(p)
        p.setClipRect(r, Qt.ClipOperation.IntersectClip)
        p.fillRect(r, color('#0D0805', 0.66 * tramo(u, 0, 0.12) * (1 - tramo(u, 0.78, 1))))
        p.translate(r.center())
        p.rotate(-9)
        x0, x1, fase = W * (-0.62 + 1.3 * sal), W * (-0.62 + 1.3 * ent), u * 5.2
        p.save()
        self._helice(p, W, H, fase, x0, x1, True)
        p.restore()
        p.save()
        self._helice(p, W, H, fase, x0, x1, False)
        p.restore()
        p.rotate(9)                                                    # (como en el GO, la película nunca pasa por delante de la cuenta)
        z = salta(tramo(u, 0.05, 0.27), 2.2) * (1 - tramo(u, 0.74, 0.90) ** 2)
        R = H * 0.34 * max(0.0, z)
        k = tramo(u, 0.27, 0.50)
        if 0 < k < 1:                                                  # el destello al llegar a cero
            z = R * (1 + 1.1 * sale(k))
            p.setPen(NADA)
            p.setBrush(color(AMAR, 1 - k))
            p.drawPath(QTransform.fromScale(z, z).map(marcas(48, 0.88, 1.0, 0.014)))
        if R > 2:
            g = tramo(u, 0.06, 0.27)                                      # 3, 2, 1… y la lámpara se enciende
            if u > 0.36 and u < 0.74:                                  # ya quieto: la imagen guardada
                d = round(2 * R)
                poner_placa(p, QRectF(-d / 2, -d / 2, d, d), _pinta_disco, self, AMAR)
            else:
                fondo = '#F1DFB6' if g < 1 else mezcla('#FFFFFF', AMAR, tramo(u, 0.27, 0.36))
                self._disco(p, QPointF(0, 0), R, g * 3 % 1 if g < 1 else None, str(3 - int(g * 3)) if g < 1 else None, fondo)
            a, b = tramo(u, 0.27, 0.30), sale(tramo(u, 0.29, 0.36))
            if a > 0:
                q = QPainterPath(QPointF(-R * 0.42, R * 0.02))
                q.lineTo(R * (-0.42 + 0.30 * a), R * (0.02 + 0.32 * a))
                if b > 0:
                    q.lineTo(R * (-0.12 + 0.60 * b), R * (0.34 - 0.72 * b))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(TINTA), R * 0.20, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
                p.drawPath(q)
        p.restore()
