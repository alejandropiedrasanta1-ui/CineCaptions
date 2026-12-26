# CineCaptions · By Cinema Productions
# 1_codigo/pieles/enjambre.py — v6.14: la piel de «Enjambre»: carbón cálido con el contorno hecho de granos de luz que se juntan, saltan y vuelan.
"""
Como en su GO, nada tiene línea: el borde de cada pieza son granos sueltos, apretados y al rojo en una esquina y deshechos en la contraria (donde el carbón también se
desmigaja). Con el ratón encima los granos se juntan alrededor; al pulsar saltan; lo elegido y lo principal son masa de grano encendido, igual que las letras del GO.

Los granos van siempre en tandas: posiciones en numpy y QPainter.drawPointsNp, cinco tonos por calor (`granos`). Los números al azar se sortean una vez (`azar`) y cada
pieza coge un trozo según su semilla: así dos tarjetas no salen iguales y ninguna baila al repintarse.
"""
import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from pieles.base import Piel, Tinta, color, lamina_de_titulo, ruta
from pieles.enjambre_dibujo import (CARBON, CARBON2, CENIZA, CREMA, DENSO, FUEGO, GRIS, GRISES, HOYO, NARANJA, SANGRE, TINTA, _p_anillo, _p_campo, _p_carbon, _p_carta,
                                    _p_cuadro, _p_cupula, _p_elegida, _p_estela, _p_isla, _p_marco, _p_masa, _p_muelle, _p_palabra, _p_tarjeta, _p_tecla, ancha,
                                    bola, corro, corta, grad, granos, halo, letras, perimetro, poner, rebote, sale, tirada, tramo)
from pieles.enjambre_momentos import Momentos


class PielEnjambre(Momentos, Piel):
    PANEL, PANEL2, TEXTO, TEXTO2 = CARBON, CARBON2, '#FFEBD2', '#D2B69A'
    RADIO, RADIO_BOTON = 18.0, 20.0
    TITULO_BAJA = 0.56
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.90, 0.70, 2.1

    @staticmethod
    def _acuden(p, r, radio, e, tonos=FUEGO, n=2.4):
        """Lo que hace el ratón: granos que vienen de fuera y se aprietan contra el borde; al pulsar, saltan."""
        if e.encima > 0.01 and e.activo:
            k = sale(e.encima) * (1 - 0.8 * e.pulsado)
            granos(p, *corro(r, radio, int(min(2200, perimetro(r) * n)), e.semilla + 21, k, e.pulsado, 1), tonos, 1.0, corta(e.encima * 1.4))

    # ---- superficies
    def tarjeta(self, p, r, e):
        el, n = corta(e.elegido), min(2, e.nivel)
        if el < 0.99:
            poner(p, r, _p_tarjeta, n, e.semilla % 12)
        poner(p, r, _p_elegida, n, e.semilla % 4, a=el)
        if el < 0.99:
            self._acuden(p, r, 18.0, e, n=2.6)
        return Tinta(self.texto)

    def dialogo(self, p, r, e):
        poner(p, r, _p_tarjeta, 1, 2)
        return Tinta(self.texto)

    def recorte_video(self, r):
        return ruta(r, 16.0)

    def marco_video(self, p, r, e):
        poner(p, r, _p_marco, e.semilla % 8, False)
        poner(p, r, _p_marco, 1, True, a=e.elegido)
        self._acuden(p, r, 16.0, e, n=2.8)

    # ---- controles
    def boton(self, p, r, e):
        ti, on, q = e.tipo or 'neutro', e.activo, e.pulsado if e.activo else 0.0
        r = r.adjusted(1.5, 1.0, -1.5, -1.0).adjusted(1.2 * q, 1.0 * q, -1.2 * q, -1.0 * q)
        radio = min(20.0, r.height() / 2)
        if ti == 'fantasma':                               # sin cuerpo: una sombra para que se lea y un puñado de granos posados abajo
            p.fillPath(ruta(r, radio), color(HOYO, 0.62 if on else 0.5))
            u, v, w, _, g, _, _ = tirada(int(r.width() * 1.6), e.semilla)
            x = r.center().x() + (u - 0.5) * (r.width() - radio * 1.6) * (0.4 + 0.6 * v)
            granos(p, x, r.bottom() - 1.4 - np.abs(g) * 1.0, np.clip(0.75 * w + 0.2 * v, 0, 1), FUEGO if on else GRISES, 1.0)
            self._acuden(p, r, radio, e)
            return Tinta(self.texto if on else GRIS, 0.0, q)
        if not on:
            poner(p, r, _p_masa if ti != 'neutro' else _p_carbon, radio, e.semilla % 4, *(('apagado',) if ti != 'neutro' else (True,)))
            return Tinta(GRIS)
        if ti == 'neutro':
            poner(p, r, _p_carbon, radio, e.semilla % 8, False)
            if e.encima > 0.01:
                p.fillPath(ruta(r.adjusted(2, 2, -2, -2), radio - 2), color('#6B3A12', 0.55 * e.encima))
        else:
            poner(p, r, _p_masa, radio, e.semilla % 4, ti)
        self._acuden(p, r, radio, e, SANGRE if ti == 'peligro' else FUEGO, 2.8)
        return Tinta({'neutro': self.texto, 'peligro': '#FFFFFF'}.get(ti, TINTA), 0.0, q)

    def chip(self, p, r, e):
        r = r.adjusted(1, 1, -1, -1)
        radio, el = r.height() / 2, corta(e.elegido)
        if el < 0.99 or not e.activo:
            poner(p, r, _p_carbon, radio, e.semilla % 8, not e.activo)
        if e.activo:
            poner(p, r, _p_masa, radio, e.semilla % 4, 'primario', a=el)
            self._acuden(p, r, radio, e)
        return Tinta(GRIS if not e.activo else TINTA if el > 0.5 else self.texto, 0.0, e.pulsado if e.activo else 0.0)

    def interruptor(self, p, r, e):
        """El puñado cruza volando: se suelta, se estira y se cierra al otro lado, y a su paso el hueco se queda encendido."""
        h, u, on = r.height(), corta(e.elegido), e.activo
        c, d = r.adjusted(1, 1, -1, -1), h / 2 - 4.6
        p.fillPath(ruta(c, h / 2), QColor(HOYO))
        x = r.x() + h / 2 + (r.width() - h) * u
        if u > 0.02 and on:
            g = grad(r.x(), 0, r.right(), 0, (0, color('#C9610F', 0.85 * u)), (max(0.02, 0.9 * u), color('#8A3F0C', 0.9 * u)), (1, color('#3A1A08', 0.9 * u)))
            p.fillPath(ruta(c.adjusted(1.5, 1.5, -1.5, -1.5), h / 2), g)
            a, b, w, _, g, _, _ = tirada(int(r.width() * 5), 9)
            granos(p, r.x() + 5 + a * max(1.0, x - r.x() - 5), r.center().y() + (b - 0.5) * (h - 8), np.clip(0.2 + 0.7 * a * w + 0.1, 0, 1), FUEGO, 1.0, u)
        granos(p, *corro(c, h / 2, int(perimetro(r) * 2.2), 5 + e.semilla % 4, 0.75 + 0.2 * e.encima), FUEGO if on else GRISES, 1.0, 0.62 + 0.38 * max(u, e.encima))
        bola(p, QPointF(x, r.center().y()), d, u if on else 0.0, 1, 4 * u * (1 - u))

    def deslizador(self, p, r, e, v):
        """Un reguero de granos: apretado y al rojo hasta el mando, y luego los pocos que quedan por recorrer."""
        v, y, on, a, b = corta(v), r.center().y(), e.activo, r.x() + 3, r.right() - 3
        x, w = a + (b - a) * v, b - a
        p.fillPath(ruta(QRectF(a - 2, y - 3.5, w + 4, 7), 3.5), QColor(HOYO))
        u, q, z, _, g, _, _ = tirada(int(w * 2), 4)
        granos(p, a + u * w, y + g * 1.1, np.where(a + u * w > x, 0.12 + 0.35 * z, -1.0), FUEGO if on else GRISES, 1.0)
        if v > 0.004:
            p.fillPath(ruta(QRectF(a - 1, y - 2.2, max(4.0, x - a + 1), 4.4), 2.2), grad(a, 0, max(a + 1, x), 0, (0, '#8A3F0C'), (1, '#FF9C34')) if on else QColor(CENIZA))
            u, q, z, _, g, _, _ = tirada(int(w * v * 6) + 1, 6)
            k = u ** 0.8
            granos(p, a + k * (x - a), y + g * (1.2 + 0.9 * k), np.clip(0.25 + 0.55 * k + 0.3 * (z - 0.5), 0, 1), FUEGO if on else GRISES)
        m = max(e.encima, e.pulsado) if on else 0.0
        bola(p, QPointF(x, y), 7.0 + 1.4 * m, 1.0 if on else 0.0, 2)

    def campo(self, p, r, e):
        """Un hueco en el carbón con los granos caídos en el fondo; al escribir se juntan todos alrededor."""
        c, on = r.adjusted(1, 1, -1, -1), e.activo
        poner(p, c, _p_campo, not on)
        if on:
            k = max(sale(e.foco), 0.45 * e.encima)
            if k > 0.01:
                granos(p, *corro(c, 12.0, int(perimetro(c) * 3.0), 31, k, 0.0, 2), FUEGO, 1.0, corta(k * 1.4))
        return Tinta(self.texto if on else GRIS)

    def casilla(self, p, r, e):
        c, u, on, k = r.adjusted(1, 1, -1, -1), corta(e.elegido), e.activo, r.width() / 22
        radio = 6.0 * k
        p.fillPath(ruta(c, radio), QColor(HOYO))
        if u > 0.02:
            m = (c.width() / 2 - 1) * (1 - rebote(u, 1.4))
            p.fillPath(ruta(c.adjusted(m, m, -m, -m), radio), QColor('#F58E22' if on else CENIZA))
        granos(p, *corro(c, radio, int(perimetro(c) * 4.5), 3, 0.92 + 0.06 * e.encima), FUEGO if on else GRISES, 1.0, 0.85 + 0.15 * max(u, e.encima))
        if u > 0.3:
            s = QPainterPath(QPointF(r.x() + 6.0 * k, r.y() + 11.4 * k))
            z = rebote(tramo(u, 0.3, 1.0))
            s.lineTo(r.x() + 9.6 * k, r.y() + 15.0 * k)
            s.lineTo(r.x() + (9.6 + 6.8 * z) * k, r.y() + (15.0 - 8.0 * z) * k)
            p.strokePath(s, QPen(QColor(TINTA), 2.6 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))

    def redonda(self, p, r, e):
        c, u, on = r.adjusted(1, 1, -1, -1), corta(e.elegido), e.activo
        p.fillPath(ruta(c, c.width() / 2), QColor(HOYO))
        granos(p, *corro(c, c.width() / 2, int(perimetro(c) * 4.0), 3, 0.92), FUEGO if on else GRISES, 1.0, 0.85 + 0.15 * max(u, e.encima))
        if u > 0.02:
            bola(p, c.center(), c.width() * 0.27 * rebote(u), 1.0 if on else 0.0, 4, 1 - u)

    def riel(self, p, r, e):
        poner(p, r.adjusted(1, 1, -1, -1), _p_campo, not e.activo)
        return Tinta(self.texto2 if e.activo else GRIS)

    def opcion(self, p, r, e):
        """Una fila de menú: el ratón trae un reguero de granos por la izquierda; la que está en uso es masa encendida."""
        if e.elegido > 0.01:
            return self.isla_activa(p, r, e)
        if e.encima > 0.01 and e.activo:
            k = sale(e.encima)
            p.fillPath(ruta(r, 10.0), color('#5A3214', 0.85 * e.encima))
            u, v, w, _, g, _, _ = tirada(int(r.height() * 9), e.semilla + 2)
            x = r.x() + 2.5 + np.abs(g) * (1.6 + 14 * (1 - k)) + 10 * (1 - k)
            granos(p, x, r.y() + 5 + v * (r.height() - 10), np.clip(1.0 - np.abs(g) * 0.35 - 0.3 * w, 0, 1), FUEGO, 1.0, corta(e.encima * 1.5))
        return Tinta(self.texto if e.activo else GRIS)

    def barra(self, p, r, v):
        """Se va llenando de grano; la cabeza va al blanco y suelta algunos por delante."""
        v = corta(v)
        p.save()
        if r.height() > r.width():                         # de pie (desplazamiento): la misma, girada
            p.translate(r.right(), r.y())
            p.rotate(90)
            r = QRectF(0, 0, r.height(), r.width())
        h, y = r.height(), r.center().y()
        p.fillPath(ruta(r, h / 2), QColor(HOYO))
        u, q, z, _, g, _, _ = tirada(int(r.width() * (1.2 + h * 0.1)), 14)
        l = max(h, r.width() * v)
        x = r.x() + 2 + u * (r.width() - 4)
        granos(p, x, r.y() + 1 + q * (h - 2), np.where(x > r.x() + l * (v > 0), 0.1 + 0.3 * z, -1.0), FUEGO, 1.0)
        if v > 0:
            p.fillPath(ruta(QRectF(r.x(), r.y(), l, h), h / 2), grad(r.x(), 0, r.x() + l, 0, (0, '#7A360B'), (0.5, '#D96F10'), (1, '#FFA840')))
            u, q, z, _, g, _, _ = tirada(int(min(6000, l * (2 + h * 0.3))), 15)
            k = u ** 0.7
            alto = (h - 1.5) * np.sqrt(np.clip(1 - np.maximum(0, (k * l - l + h / 2) / (h / 2)) ** 2, 0, 1))    # que no se salgan de la punta redonda
            granos(p, r.x() + 1.5 + k * max(1.0, l - 3), y + (q - 0.5) * alto, np.clip(0.15 + 0.62 * k + 0.4 * (z - 0.5), 0, 1), FUEGO, 1.0)
            if v < 0.995:
                m = 70 if h >= 6 else 24
                granos(p, r.x() + l + np.abs(tirada(m, 16)[4]) * min(5.0, h * 0.6), y + tirada(m, 17)[4] * h * 0.25, tirada(m, 18)[0] * 0.6 + 0.35, FUEGO, 1.0)
        p.restore()

    # ---- navegación
    def isla(self, p, r, e):
        poner(p, r, _p_isla)
        return Tinta(self.texto)

    def isla_activa(self, p, r, e):
        c = r.adjusted(1, 1, -1, -1)
        poner(p, c, _p_masa, min(20.0, c.height() / 2), e.semilla % 4, 'primario' if e.activo else 'apagado')
        return Tinta(TINTA if e.activo else GRIS)

    def pestana_activa(self, p, r, e):
        p.fillPath(ruta(r.adjusted(0, 2, 0, -2), 12.0), grad(0, r.y(), 0, r.bottom(), (0, color(HOYO, 0.55)), (1, color('#4A220A', 0.85))))
        poner(p, QRectF(r.x() + 6, r.bottom() - 9, r.width() - 12, 8), _p_estela, 0.35)
        return Tinta(CREMA)

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        poner(p, r, _p_cuadro, e.semilla % 8, False)
        poner(p, r, _p_cuadro, e.semilla % 8, True, a=e.elegido)
        return Tinta(TINTA if e.elegido > 0.5 else '#FFBE6A')

    def separador(self, p, r):
        """Un reguero que se va quedando sin granos."""
        u, v, w, _, g, _, _ = tirada(int(r.width() * 1.5), int(r.y()) % 9)
        k = u ** 1.7
        granos(p, r.x() + k * r.width(), r.center().y() + g * 0.55, np.clip(0.50 * (1 - k) + 0.22 * w, 0, 1), FUEGO, 1.0, 0.75)

    def adorno(self, p, r, e):
        w = min(240.0, r.width() * 0.36)
        poner(p, QRectF(round(r.right() - w - 34), round(r.bottom() - 16), round(w), 12), _p_estela, 1.0)

    # ---- el escenario
    def pedestal(self, p, r, e):
        """La O del GO: un anillo macizo de grano encendido que gira muy despacio, con dos cometas dando vueltas por fuera. Dentro, carbón a oscuras para el video."""
        poner(p, ancha(r), _p_anillo)
        c, k = r.center(), r.width() / 2
        a, b, z, _, g, g2, _ = tirada(7000, 3)
        # tres carriles, cada uno a su paso (rígido, para que el dibujo no se enrede con las horas)
        for i, (paso, n) in enumerate(((0.10, 2200), (0.16, 1800), (0.07, 1000))):
            q = slice(i * 2500, i * 2500 + n)
            t = a[q] * 6.2832 + e.t * paso + (0.9 + 0.2 * i) * b[q]
            onda = 0.5 + 0.5 * np.sin(3 * a[q] * 6.2832 + 4.0 * b[q] + i * 2.1)
            d = k * (0.735 + 0.215 * b[q])
            calor = np.where(onda < 0.42, -1.0, np.clip(0.15 + 0.70 * onda * z[q] + 0.80 * np.abs(b[q] - 0.5) * z[q], 0, 1))
            granos(p, c.x() + np.cos(t) * d, c.y() + np.sin(t) * d, calor, DENSO, 1.1 + 0.25 * i)
        for i in range(2):                                 # los cometas: cabeza al blanco y media vuelta de cola que se abre
            m = tirada(1100, 9 + i)
            u = m[0] ** 1.5
            t = e.t * 0.34 + i * 3.45 - u * 2.1
            d = np.minimum(k * 1.03 + 7 * np.sin(t * 3 + i) + m[4] * (1.2 + 13 * u), k + 54)
            granos(p, c.x() + np.cos(t) * d, c.y() + np.sin(t) * d, np.clip(1.02 - 0.85 * u - 0.25 * m[2], 0, 1), FUEGO, 1.15)
            w = e.t * 0.34 + i * 3.45
            d = k * 1.03 + 7 * math.sin(w * 3 + i)
            halo(p, QPointF(c.x() + math.cos(w) * d, c.y() + math.sin(w) * d), 17, '#FFC46A', 0.85)

    def carta(self, p, r, e):
        el = corta(e.elegido)
        if el < 0.99:
            poner(p, r, _p_carta, e.semilla % 4)
        poner(p, r, _p_elegida, 1, 0, 3.6, a=el)           # (poco fondo: abajo va el nombre)
        if el < 0.99:
            self._acuden(p, r, 18.0, e, n=2.8)
        return Tinta(self.texto)

    AIRE_NOMBRE = (0, 5, 6)                                            # (las partículas, debajo)

    def hueco_carta(self, r):
        m = max(7.0, r.width() * 0.06)
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(24.0, r.height() * 0.14))

    def cupula(self, p, r, e, lineas, fuente):
        """Un puñado enorme, del mismo grano que las letras del GO, con su corona de granos en órbita: con el ratón se aprietan, al pulsar saltan."""
        c, k, on = r.center(), r.width() / 2, e.activo
        q, m = (e.pulsado, max(e.encima, e.elegido)) if on else (0.0, 0.0)
        if on:
            halo(p, c, k * 1.3, NARANJA, 0.55 + 0.35 * m)
        poner(p, r, _p_cupula, on)
        a, b, z, _, g, _, _ = tirada(int(k * 16), 12)
        t = a * 6.2832 + e.t * (0.25 + 0.2 * (b > 0.5))
        lejos = 0.5 + 0.5 * np.sin(2 * a * 6.2832 + 1.0)   # la corona también tiene lado apretado y lado suelto
        d = np.minimum(k - 11.5 + np.abs(g) * (1.6 + 8.0 * lejos * (1 - 0.8 * m)) + 14 * q * z, k + 30)
        granos(p, c.x() + np.cos(t) * d, c.y() + np.sin(t) * d, np.clip(1.0 - 0.55 * lejos * (1 - m) - 0.35 * z, 0, 1), FUEGO if on else GRISES, 1.15)
        p.setPen(QColor(TINTA if on else GRIS))
        p.setFont(fuente)
        alto = fuente.pixelSize() * 1.02
        for i, l in enumerate(lineas):
            p.drawText(QRectF(r.x(), c.y() + (i - len(lineas) / 2) * alto - alto + q, r.width(), alto * 3), Qt.AlignmentFlag.AlignCenter, l)

    def tecla(self, p, r, e):
        c, k, el, on = r.adjusted(1.5, 1.5, -1.5, -1.5), r.width() / 2 - 1.5, corta(e.elegido), e.activo
        if el < 0.99 or not on:
            poner(p, c, _p_tecla, e.semilla % 4, not on)
        if on:
            poner(p, c, _p_masa, k, e.semilla % 4, 'primario', a=el)
            self._acuden(p, c, k, e, n=3.0)
        return Tinta(GRIS if not on else TINTA if el > 0.5 else '#FFC98A', 0.0, e.pulsado if on else 0.0)

    def muelle(self, p, r, e):
        poner(p, r, _p_muelle)
        return Tinta(self.texto)

    def titulo(self, p, r, texto, fuente, e):
        """La palabra, escrita con el grano del GO sobre un bloque de carbón: se lee igual sobre el video, sobre el anillo o sobre la página."""
        poner(p, lamina_de_titulo(r, self.TITULO_BAJA), _p_palabra, texto, fuente.toString(), round(fuente.pixelSize() / 200, 3), round(r.width()))
        lw = letras(texto, fuente.toString())[1] * fuente.pixelSize() / 200
        a, b, z, _, g, g2, _ = tirada(260, 4)              # unos pocos no se quedan quietos: suben desde las letras y se apagan
        f = (a + e.t * (0.10 + 0.08 * b)) % 1.0
        x = r.center().x() + (b - 0.5) * min(lw, r.width()) + 8 * np.sin(f * 5 + z * 9)
        granos(p, x, r.center().y() - r.height() * (0.10 + 0.42 * f), np.where(f < 0.03, -1.0, np.clip(0.95 - f, 0, 1)), FUEGO, 1.1, 0.9)
