# CineCaptions · By Cinema Productions
# 1_codigo/pieles/autopista.py — v6.14: la piel de «Autopista»: losas de asfalto mojado con tubo de neón, letreros inclinados hacia delante y el sol en el horizonte.
"""
De su GO salen las tres reglas que hacen que todo parezca de la misma carretera:
    asfalto   las superficies son losas violeta con canto, grano y el reflejo de su neón; el tubo corre por abajo y dobla por un lado: solo la elegida lo lleva entero
    crema     lo principal está hecho como las letras del GO: cara crema, hueco oscuro, filo de oro y su reflejo en el suelo
    magenta   lo elegido es neón magenta encendido
Lo que se pulsa va inclinado hacia delante (INCLINA) y deja estela a la izquierda; lo que no, tiene los lados rectos.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from pieles.base import MARGEN, Piel, Tinta, color, lamina_de_titulo, mezcla
from pieles.autopista_dibujo import (ASFALTO, ASFALTO2, CORAL, CREMA, FILO, GRIS, INCLINA, MAGENTA, NOCHE, ORO, PLANA, ROSA, SIN, TINTA, VIVA, _ocaso, _p_carta,
                                     _p_colinas, _p_cupula, _p_halo, _p_isla, _p_losa, _p_marco, _p_ocaso, _p_palabra, _p_raya, _p_reflejo, _p_sol, _p_tecla, ancha, aro, corta,
                                     grad, halo, letrero, linea, losa, poli, poner, rebote, sale, sol, tramo, trazo, tubo)
from pieles.autopista_momentos import Momentos


class PielAutopista(Momentos, Piel):
    PANEL, PANEL2, TEXTO, TEXTO2 = ASFALTO, ASFALTO2, '#FFF0E2', '#DBC0D1'
    RADIO, RADIO_BOTON = 5.0, 2.5
    TITULO_BAJA = 0.62                                     # (el reflejo en el asfalto)
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.80, 0.55, 1.9

    # ---- superficies
    def tarjeta(self, p, r, e):
        canto, el, n = 5 if r.height() > 130 else 4 if r.height() > 60 else 3, corta(e.elegido), min(2, e.nivel)
        if el < 0.99:
            poner(p, r, _p_losa, n, e.semilla % 3, False, canto)
        poner(p, r, _p_losa, n, e.semilla % 3, True, canto, a=el)
        if e.encima > 0.01 and el < 0.99:
            self._pasa(p, r, e.encima, canto)
        return Tinta(self.texto)

    @staticmethod
    def _pasa(p, r, u, canto):
        """Un coche recorre el filo de abajo y lo va encendiendo."""
        x, y = r.x() + 8 + (r.width() - 16) * sale(u), r.bottom() - canto
        p.save()
        p.setClipRect(QRectF(r.x() - MARGEN, y - 12, x - r.x() + MARGEN, 24), Qt.ClipOperation.IntersectClip)
        poner(p, QRectF(r.x(), y - 5, r.width(), 10), _p_raya)
        p.restore()
        halo(p, QPointF(x, y), 11, '#FFE2B0', 0.9 * min(1.0, u * 3))

    def dialogo(self, p, r, e):
        poner(p, r, _p_losa, 1, 2, False, 6)
        return Tinta(self.texto)

    def recorte_video(self, r):
        return losa(r)

    def marco_video(self, p, r, e):
        poner(p, r, _p_marco, e.semilla % 2, False)
        poner(p, r, _p_marco, 0, True, a=max(e.elegido, e.encima * 0.55))

    # ---- controles
    def boton(self, p, r, e):
        h, w, ti, on = r.height(), r.width(), e.tipo or 'neutro', e.activo
        enc, q = (e.encima, e.pulsado) if on else (0.0, 0.0)
        largo = w > h * 1.9 and w > 58                     # los de solo icono no llevan estela: no les cabe
        s0 = min(13.0, h * (INCLINA if largo else 0.2))
        s, canto, est = s0 + (1.5 * enc if largo else 0.0), max(2.0, min(4.0, h * 0.09)), (7.0 if largo else 0.0)
        x0, x1 = r.x() + est, r.right() - (est if ti == 'peligro' else 0.0)
        y0, y1 = r.y() + (canto - 1) * q, r.bottom() - canto + (canto - 1) * q
        cara, lado, luz, tinta = {'primario': (CREMA, '#C96A22', ORO, TINTA), 'exito': ('#FFB54A', '#A3451F', ORO, TINTA), 'peligro': ('#CE1E2A', '#6B0A1E', '#FF4A3D', '#FFFFFF'),
                                  'fantasma': ('#260D30', '', '#E9A8C4', self.texto)}.get(ti, ('#5A2B73', '#2C1240', ROSA, self.texto))
        if not on:                                         # sin corriente: el color se va y no queda ningún tubo encendido
            cara, lado, luz, tinta = mezcla(cara, '#3B2A45', 0.9), '#251531', '#6B5276', GRIS
        cu = QRectF(x0, r.y(), x1 - x0, h - canto)
        if on and ti == 'primario':
            poner(p, cu.translated(0, canto), _p_reflejo, s0)
        if ti != 'fantasma':
            poner(p, cu, _p_halo, s0, luz, 0.17, a=enc)
        for i, (g, a) in enumerate(((2.8, 1.0), (1.4, 0.62)) if largo else ()):    # la estela: dos cortes que se quedan atrás (y se estiran con el ratón encima)
            d = 4.6 * i + 4.6 + enc * (1.4 + 2.2 * i) - 1.6 * q
            p.fillPath(letrero(x0 - d, y0, x0 - d + g + s, y1, s, 0.8), color(luz, a))
            if ti == 'peligro':                            # peligro la lleva a los dos lados, como las bandas de una curva cerrada
                p.fillPath(letrero(x1 - s + d - g, y0, x1 + d, y1, s, 0.8), color(luz, a))
        if ti == 'fantasma':                               # solo un hueco oscuro y la línea discontinua: hay algo, pero no manda
            p.fillPath(letrero(x0, r.y(), x1, r.bottom(), s), color(cara, 0.66 + 0.24 * enc))
            a, b = x0 + 5, x1 - s - 5
            n = max(1, round((b - a) / 26))
            for i in range(n):
                p.fillRect(QRectF(a + i * (b - a) / n, r.bottom() - 2.4, (b - a) / n * (0.5 + 0.5 * enc), 1.6), color(luz, 0.65 + 0.35 * enc))
            return Tinta(tinta, est / 2 + 1.5 * q, q)
        t = Tinta(tinta, 0.0 if ti == 'peligro' else est / 2 + 1.5 * q, (canto - 1) * q - canto / 2)
        p.fillPath(letrero(x0, y0 + canto * (1 - q), x1, r.bottom(), s), QColor(lado))
        if ti == 'primario' and on:                        # como las letras del GO: filo de oro, hueco y cara crema
            for d, dy, ds, c in ((0, 0, 0, '#FFBE62'), (2.0, 1.5, 0.6, '#4A1638'), (4.2, 3.0, 1.4, mezcla(mezcla('#FFEFD0', '#FFFFFF', enc), '#FFD592', q))):
                p.fillPath(letrero(x0 + d, y0 + dy, x1 - d, y1 - dy, s - ds, 2.4 - ds * 0.8), QColor(c))
            return t
        p.fillPath(letrero(x0, y0, x1, y1, s), mezcla(mezcla(cara, '#FFFFFF', 0.10 * enc), lado, 0.22 * q))
        if ti == 'neutro' and on:                          # su tubo, abajo: corto en reposo y de punta a punta con el ratón
            l = (x1 - x0 - s - 7) * (0.42 + 0.58 * enc)
            p.fillRect(QRectF(x0 + 3, y1 - 1.7, l, 2.0), grad(x0, 0, x0 + l + 4, 0, (0, ROSA), (0.55, ROSA), (1, color(ORO, 0.1 + 0.9 * enc))))
        return t

    def chip(self, p, r, e):
        """Una flecha de curva: muesca atrás y punta delante, como los carteles que marcan el giro."""
        k, on, el = min(8.0, r.height() * 0.26, r.width() * 0.12), e.activo, e.elegido if e.activo else 0.0
        f = lambda d=0.0: poli(((r.x() + d, r.y() + d * 0.7), (r.right() - k - d * 0.4, r.y() + d * 0.7), (r.right() - d, r.center().y()), (r.right() - k - d * 0.4, r.bottom() - d * 0.7),
                                (r.x() + d, r.bottom() - d * 0.7), (r.x() + k + d, r.center().y())), 2.0)
        for i in range(6 if el > 0.01 else 0):
            trazo(p, f(), color(ROSA, 0.05 * (1 + i * 0.5) * el), 11 - i * 1.7)
        p.fillPath(f(), mezcla(mezcla('#9A5EAA', '#E07AAE', e.encima), '#FF9CC2', el) if on else QColor('#5B4668'))
        p.fillPath(f(1.5), mezcla(mezcla('#331743', '#552A6E', e.encima), MAGENTA, el) if on else QColor('#2C1B37'))
        return Tinta('#FFFFFF' if el > 0.5 else self.texto if on else GRIS, k * 0.3, e.pulsado if on else 0.0)

    def interruptor(self, p, r, e):
        """Un faro escamoteable en su carril: apagado es cristal oscuro; al cruzar deja la estela de los coches y se enciende."""
        h, on = r.height(), e.activo
        u, s, v = e.elegido, h * INCLINA, e.elegido if on else 0.0
        p.fillPath(letrero(r.x(), r.y() + 1, r.right(), r.bottom() - 1, s, 3), mezcla(mezcla(FILO, '#C79AD2', e.encima), '#FFB46E', v) if on else QColor('#5B4668'))
        p.fillPath(letrero(r.x() + 1.9, r.y() + 2.4, r.right() - 1.9, r.bottom() - 2.4, s * 0.9, 2.2), mezcla(NOCHE, '#6B1450', v))
        kw = h * 0.78 + s * 0.7
        x, y0, y1 = r.x() + 3.6 + (r.width() - kw - 7.2) * u, r.y() + 4.2, r.bottom() - 4.2
        if v > 0.02:                                       # las luces de cola: tres trazos largos, del rosa al oro
            for i, c in enumerate((ROSA, CORAL, ORO)):
                y, a = y0 + (y1 - y0) * (0.18 + 0.32 * i), r.x() + 6 + s * (0.72 - 0.3 * i)
                trazo(p, linea((a, y), (max(a, x + 6), y)), grad(a, 0, x + 8, 0, (0, color(c, 0.25)), (1, c)), 1.9)
            halo(p, QPointF(x + kw / 2, r.center().y()), h * 0.8, '#FFD9A0', 0.75 * v)
        p.fillPath(letrero(x, y0, x + kw, y1, s * 0.7, 2), mezcla('#A487B2', '#FFF6E2', v) if on else QColor('#6F5A7A'))
        for i in (0.36, 0.64):                             # las estrías del cristal
            xx, d = x + kw * i, s * 0.21
            trazo(p, linea((xx + d, y0 + 2.4), (xx - d, y1 - 2.4)), mezcla('#6A4A7C', '#FFC46A', v), 1.1)

    def deslizador(self, p, r, e, v):
        """La carretera en perspectiva: nace fina en el horizonte (izquierda) y se ensancha hacia ti; el mando es el coche y su estela, lo recorrido."""
        v, y, on, a, b = corta(v), r.center().y(), e.activo, r.x() + 2, r.right() - 2
        x, g0, g1 = a + (b - a) * v, 1.6, min(7.0, r.height() * 0.27)
        g = lambda q: g0 + (g1 - g0) * (q - a) / max(1.0, b - a)
        cuna = lambda x1, d: poli(((a - d, y - g0 - d), (x1 + d + g(x1) * 0.4, y - g(x1) - d), (x1 + d - g(x1) * 0.4, y + g(x1) + d), (a - d, y + g0 + d)), 0.8)
        p.fillPath(cuna(b - 2, 1), QColor(FILO))
        p.fillPath(cuna(b - 2, 0), QColor(NOCHE))
        q = a + 6
        while q < b - 6:                                   # la discontinua, que también crece al acercarse
            l = 4 + 13 * (q - a) / (b - a)
            if q > x:
                p.fillRect(QRectF(q, y - g(q) * 0.13, min(l, b - 5 - q), g(q) * 0.26), QColor(self.texto2))
            q += l * 1.8
        if v > 0.004:
            p.fillPath(cuna(x, 0), grad(a, 0, max(a + 1, x), 0, (0, MAGENTA), (0.5, CORAL), (1, '#FFC46A')) if on else QColor('#6F5A7A'))
        k = 7.5 + 1.5 * max(e.encima, e.pulsado)
        s = k * 0.62
        if on:
            halo(p, QPointF(x, y), k * 1.75, '#FFD9A0', 0.5 + 0.4 * e.encima)
        p.fillPath(letrero(x - k - 1.6, y - k - 1.6, x + k + 1.6, y + k + 1.6, s, 3), QColor('#4A1638'))
        p.fillPath(letrero(x - k, y - k, x + k, y + k, s, 2), QColor(CREMA if on else '#A48FAE'))
        trazo(p, linea((x + s * 0.25, y - k * 0.5), (x - s * 0.25, y + k * 0.5)), '#F0A04A' if on else '#6F5A7A', 1.2)

    def campo(self, p, r, e):
        """Un carril hundido: más oscuro que la losa; al escribir se enciende la línea de abajo, de izquierda a derecha."""
        s = min(8.0, r.height() * 0.2) if r.height() < 64 else 0.0
        f = lambda d: letrero(r.x() + d, r.y() + d, r.right() - d, r.bottom() - d, s, 3)
        p.fillPath(f(0), mezcla(mezcla('#80608F', '#B58AC2', e.encima), ORO, e.foco) if e.activo else QColor('#4B3857'))
        p.fillPath(f(1.3), QColor(NOCHE if e.activo else '#24162E'))
        if e.foco > 0.01:
            q = linea((r.x() + 4, r.bottom() - 0.9), (r.x() + 4 + (r.width() - s - 8) * sale(e.foco), r.bottom() - 0.9))
            tubo(p, q, grad(r.x(), 0, r.right(), 0, (0, '#FFD08A'), (0.6, CORAL), (1, ROSA)), 1.9, e.foco)
        return Tinta(self.texto if e.activo else GRIS)

    def casilla(self, p, r, e):
        s, u, k, on = r.height() * 0.2, e.elegido, r.width() / 22, e.activo
        f = lambda d: letrero(r.x() + d, r.y() + d, r.right() - d, r.bottom() - d, s, 2.5 * k)
        p.fillPath(f(0), mezcla(mezcla('#B58AC2', '#F0C4E0', e.encima), '#FF9CC2', u) if on else QColor('#6B5276'))
        p.fillPath(f(1.8 * k), mezcla(NOCHE, MAGENTA if on else '#4B3857', u))
        if u > 0.25:                                       # el visto entra como un acelerón: el trazo largo se estira hacia delante
            z = rebote(tramo(u, 0.25, 1.0))
            q = [(5.6, 11.6), (9.4, 15.4), (9.4 + 7.4 * z, 15.4 - 8.8 * z)]
            trazo(p, linea(*((r.x() + a * k, r.y() + b * k) for a, b in q)), '#FFFFFF' if on else GRIS, 2.7 * k, PLANA, VIVA)

    def redonda(self, p, r, e):
        """Al elegirla sale el sol en ella."""
        c, d, on = r.center(), min(r.width(), r.height()) / 2 - 0.5, e.activo
        for k, col in ((d, mezcla(mezcla('#B58AC2', '#F0C4E0', e.encima), '#FF9CC2', e.elegido) if on else '#6B5276'), (d - 1.7, NOCHE)):
            s = QPainterPath()
            s.addEllipse(c, k, k)
            p.fillPath(s, QColor(col))
        if e.elegido > 0.02:
            k = max(0.5, (d - 3.6) * rebote(e.elegido))
            sol(p, c, k, ((0, '#FFE2A0'), (0.5, '#FF8A4A'), (1, ROSA)) if on else ((0, GRIS), (1, GRIS)), ((0.30, 0.48),))

    def riel(self, p, r, e):
        s = min(9.0, r.height() * INCLINA)
        for d, c in ((0, '#80608F'), (1.3, NOCHE)):
            p.fillPath(letrero(r.x() + d, r.y() + d, r.right() - d, r.bottom() - d, s, 3), QColor(c))
        return Tinta(self.texto2 if e.activo else GRIS)

    def opcion(self, p, r, e):
        s, on = min(9.0, r.height() * INCLINA), e.activo
        if e.elegido > 0.01:
            p.fillPath(letrero(r.x(), r.y() + 1, r.right(), r.bottom() - 1, s), color(MAGENTA, e.elegido))
            return Tinta('#FFFFFF' if e.elegido > 0.5 else self.texto)
        if e.encima > 0.01 and on:                         # el letrero se enciende y su raya de oro lo empuja
            p.fillPath(letrero(r.x(), r.y() + 1, r.right(), r.bottom() - 1, s), color('#6A3585', e.encima))
            p.fillPath(letrero(r.x(), r.y() + 1, r.x() + s + 3.2, r.bottom() - 1, s, 0.8), color(ORO, e.encima))
        return Tinta(self.texto if on else GRIS, 2.0 * e.encima if on else 0.0)

    def barra(self, p, r, v):
        """Un carril de noche: las discontinuas pasan hacia atrás según avanza y lo hecho se queda encendido."""
        v = corta(v)
        p.save()
        if r.height() > r.width():                         # de pie (desplazamiento): la misma, girada
            p.translate(r.right(), r.y())
            p.rotate(90)
            r = QRectF(0, 0, r.height(), r.width())
        h, s = r.height(), min(r.height() * 0.6, 8.0)
        x = r.x() + s + 2 + (r.width() - s - 2) * v
        p.fillPath(letrero(r.x(), r.y(), r.right(), r.bottom(), s, 1.5), QColor(FILO))
        p.fillPath(letrero(r.x() + 1, r.y() + 1, r.right() - 1, r.bottom() - 1, s, 1), QColor(NOCHE))
        q, t = r.x() + s - (v * 160) % 18, max(1.2, h * 0.16)
        while h >= 5 and q < r.right() - s - 2:
            if q > x - 2:
                p.fillRect(QRectF(q, r.center().y() - t / 2, min(9.0, r.right() - s - q), t), QColor(self.texto2))
            q += 18
        if v > 0.003:
            p.fillPath(letrero(r.x(), r.y(), x, r.bottom(), s, 1.5), grad(r.x(), 0, max(r.x() + 1, x), 0, (0, MAGENTA), (0.55, CORAL), (1, '#FFC46A')))
            if v < 0.997 and h >= 5:                       # el faro de delante
                p.fillPath(letrero(x - s - max(3.0, h * 0.35), r.y(), x, r.bottom(), s, 0.6), QColor(CREMA))
        p.restore()

    # ---- navegación
    def isla(self, p, r, e):
        poner(p, r, _p_isla)
        return Tinta(self.texto)

    def isla_activa(self, p, r, e):
        s, on = r.height() * INCLINA, e.activo
        r = r.adjusted(-s * 0.3, 0, s * 0.3, -2)
        if on:
            poner(p, r, _p_halo, s, ROSA, 0.15)
        p.fillPath(letrero(r.x(), r.y(), r.right(), r.bottom(), s), QColor('#FF9CC2' if on else '#6B5276'))
        p.fillPath(letrero(r.x() + 1.6, r.y() + 1.3, r.right() - 1.6, r.bottom() - 1.3, s * 0.96, 1.8), QColor(MAGENTA if on else '#4B3857'))
        return Tinta('#FFFFFF' if on else GRIS, 0.0, -1.0)

    def pestana_activa(self, p, r, e):
        s = min(11.0, r.height() * INCLINA)
        p.fillPath(letrero(r.x(), r.y() + 2, r.right(), r.bottom() - 2, s), grad(0, r.y(), 0, r.bottom(), (0, color('#260D30', 0.66)), (1, color('#5A1148', 0.94))))
        poner(p, QRectF(r.x() - 4, r.bottom() - 7, r.width() - s + 8, 10), _p_raya)
        return Tinta(CREMA)

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        poner(p, r, _p_sol, False)
        poner(p, r, _p_sol, True, a=e.elegido)
        return Tinta(TINTA if e.elegido > 0.5 else CREMA)

    def separador(self, p, r):
        """La línea discontinua, que se alarga al acercarse."""
        x, y = r.x(), r.center().y() - 0.8
        while x < r.right():
            l = 5 + 20 * (x - r.x()) / max(1.0, r.width())
            p.fillRect(QRectF(x, y, min(l, r.right() - x), 1.6), QColor('#8A5A94'))
            x += l * 1.7

    def adorno(self, p, r, e):
        w = min(210.0, r.width() * 0.34)
        poner(p, QRectF(round(r.x() + 30 if e.semilla % 3 == 1 else r.right() - w - 30), round(r.bottom() - 18), round(w), 12), _p_colinas, e.semilla % 7)

    # ---- el escenario
    def pedestal(self, p, r, e):
        """El sol de neón posado en el horizonte: sus rendijas bajan muy despacio, el audio late a los lados y el asfalto lo refleja temblando."""
        poner(p, ancha(r), _p_ocaso)
        k, c, R, y = _ocaso(r)
        for i in range(5):                                 # las rendijas: nacen finas a media altura y engordan al hundirse
            z = ((i + e.t * 0.06) % 5) / 5
            yy = c.y() - R * 0.10 + (y - c.y() + R * 0.10) * z
            g = R * 0.085 * z ** 0.8
            if yy < y:
                a = math.sqrt(max(0.0, R * R - max(abs(yy - c.y()), abs(yy + g - c.y())) ** 2)) - 1
                p.fillRect(QRectF(c.x() - a, yy, 2 * a, min(g, y - yy)), QColor('#7A1A52'))
        n = 44
        for i in range(n):                                 # las colinas de audio, de pie en el horizonte: altas en las orillas y bajas hacia el centro
            u = (i + 0.5) / n * 2 - 1
            a = k * (0.05 + 0.34 * abs(u) ** 1.3 * (0.35 + 0.65 * abs(math.sin(i * 1.3) * 0.6 + math.sin(i * 0.55 + 1) * 0.4)) * (0.90 + 0.10 * math.sin(e.t * 1.3 + i * 0.9)))
            x, g = r.x() - 26 + (i + 0.18) * (r.width() + 52) / n, r.width() / n * 0.64
            if abs(u) > 0.30:
                p.fillRect(QRectF(x, y - a, g, a), QColor('#2A0F3A'))
                p.fillRect(QRectF(x, y - a, g, min(a, k * 0.030)), QColor(ORO if u < 0 else ROSA))
        p.fillRect(QRectF(r.x() - 40, y - 1.2, r.width() + 80, 2.4), grad(r.x() - 40, 0, r.right() + 40, 0, (0, color(ORO, 0)), (0.14, '#FFD08A'), (0.5, CREMA), (0.86, '#FF9CC2'), (1, color(ROSA, 0))))
        for i in range(11):                                # el reflejo del sol: franjas cada vez más cortas, gordas y flojas
            z = i / 11
            yy = y + 5 + (r.bottom() - y - 16) * z ** 1.15
            a = R * (0.99 - 0.55 * z) * (1 + 0.035 * math.sin(e.t * 1.1 + i * 1.7))
            o = 0.62 * (1 - z) ** 0.8
            g = grad(c.x() - a, 0, c.x() + a, 0, (0, color(ORO, 0)), (0.12, color(mezcla('#FFC46A', ROSA, z), o)), (0.88, color(mezcla('#FF8A5A', ROSA, z), o)), (1, color(ROSA, 0)))
            p.fillRect(QRectF(c.x() - a, yy, 2 * a, k * (0.012 + 0.020 * z)), g)

    def carta(self, p, r, e):
        el = corta(e.elegido)
        if el < 0.99:
            poner(p, r, _p_carta, e.semilla % 2, False)
        poner(p, r, _p_carta, 0, True, a=max(el, 0.65 * e.encima))
        return Tinta(CREMA)

    AIRE_NOMBRE = (0, 5, 7)                                            # (el tubo encendido, debajo)

    def hueco_carta(self, r):
        m = max(7.0, r.width() * 0.055)
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(32.0, r.height() * 0.17))

    def cupula(self, p, r, e, lineas, fuente):
        """Hecha como las letras del GO: cara crema, hueco, filo de oro y grosor hacia abajo, con el sol poniéndose dentro. Puesta, se vuelve neón magenta."""
        c, k, on = r.center(), r.width() / 2, e.activo
        q, m = (e.pulsado, e.encima) if on else (0.0, 0.0)
        poner(p, r, _p_cupula, on)
        h = k * 0.055 * q
        c = c - QPointF(0, k * 0.035 - h)
        if on:
            for i in range(6 if m > 0.01 else 0):
                aro(p, c, k * 0.93, k * 0.93 + 4 + i * 2.4, color(ORO, 0.10 * m))
        el, d = corta(e.elegido) if on else 0.0, k * 0.80
        f = lambda a, b: grad(0, c.y() - d, 0, c.y() + d, *((x, mezcla(u, v, el)) for x, u, v in zip((0, 0.62, 1), a, b)))
        s = QPainterPath()
        s.addEllipse(c, d, d)
        p.fillPath(s, f(('#FFFDF6', '#FFEFCF', '#FFC978'), ('#DB2670', '#CA185F', '#9E104A')) if on else QColor('#4A3A55'))
        if on:                                             # las rendijas del sol, por debajo del texto
            for z, g in ((0.60, 0.030), (0.72, 0.045), (0.86, 0.06)):
                a = d * math.sqrt(1 - (z + g / 2) ** 2)
                p.fillRect(QRectF(c.x() - a, c.y() + d * z, 2 * a, d * g), QColor(mezcla('#F0793A', '#FF9CC2', el)))
        p.setPen(QColor(GRIS if not on else '#FFFFFF' if el > 0.5 else TINTA))
        p.setFont(fuente)
        alto = fuente.pixelSize() * 1.0
        for i, l in enumerate(lineas):
            p.drawText(QRectF(r.x(), c.y() - d * 0.06 + (i - len(lineas) / 2) * alto - alto, r.width(), alto * 3), Qt.AlignmentFlag.AlignCenter, l)

    def tecla(self, p, r, e):
        """Un ojo de gato de la carretera: asfalto redondo con su arco de neón, que da la vuelta entera al pasar el ratón; el elegido, encendido."""
        on, el = e.activo, corta(e.elegido) if e.activo else 0.0
        c, k, q = r.center() - QPointF(0, 1.5), r.width() / 2 - 2, 2.0 * e.pulsado if on else 0.0
        if on:
            poner(p, r, _p_tecla, a=el)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mezcla('#160820', '#7A0F3C', el))
        p.drawEllipse(c + QPointF(0, 3.5), k, k)
        c = c + QPointF(0, q)
        p.setBrush(mezcla(mezcla(ASFALTO2, '#6A3585', e.encima), '#FF9CC2', el) if on else QColor('#2C1B37'))
        p.drawEllipse(c, k, k)
        p.setBrush(mezcla(mezcla('#351A47', '#56296E', e.encima), MAGENTA, el) if on else QColor('#33233E'))
        p.drawEllipse(c, k - 1.8, k - 1.8)
        if on and el < 0.99:
            a = 70 + 290 * sale(e.encima)
            p.setBrush(SIN)
            for w, o in ((5.0, 0.16), (1.9, 1.0)):
                p.setPen(QPen(grad(c.x() - k, 0, c.x() + k, 0, (0, color(ORO, o * (1 - el))), (1, color(ROSA, o * (1 - el)))), w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawArc(QRectF(c.x() - k + 0.9, c.y() - k + 0.9, 2 * k - 1.8, 2 * k - 1.8), int(16 * (270 - a / 2)), int(16 * a))
        return Tinta('#FFFFFF' if el > 0.5 else self.texto if on else GRIS, 0.0, q - 1.5)

    def muelle(self, p, r, e):
        poner(p, r, _p_isla)
        return Tinta(self.texto)

    def titulo(self, p, r, texto, fuente, e):
        """Las letras del GO, con un bloque de noche detrás para que se lean sobre cualquier video y su reflejo debajo."""
        poner(p, lamina_de_titulo(r, self.TITULO_BAJA), _p_palabra, texto, fuente.toString(), round(fuente.pixelSize() / 200, 3), round(r.width()))
