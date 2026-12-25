# CineCaptions · By Cinema Productions
# 1_codigo/resultado_ui.py — el final de GO: tu línea de tiempo se arma sola, con tus palabras de verdad, en lugar de «¡Listo!» y una frase.
"""
resultado_ui.py  (v6.13)
------------------------
ResultadoGo sustituye a los contadores del final de GO («38 bloques · 142 palabras…»). Se ve LO QUE SE HIZO: el video entra en su pista, los bloques
de este trabajo caen encima (cada uno en su sitio y con su duración real), los sonidos saltan donde los hay y la aguja se pasea por unos cuantos
bloques enseñando arriba lo que dice cada uno, con su palabra principal en grande. Debajo, los números con un icono en vez de su nombre.

    poner(items, bloques)   items = [(valor, etiqueta, 'n' | 't')] (SubtitleApp._go_estadisticas) · bloques = los del último GO
    animar()                empieza; mientras se ve, sigue (se para al ocultarse)
"""
import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QFontMetricsF, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

import movimiento as mov
import qt_kit as ui
from go_motions import CLARO, _c, _pas
from i18n import tr
from motions_inicio import AMBAR, CIELO, VERDE

ROSA = '#FF8AD8'
MAXIMO = 44                               # bloques que se dibujan (con más, cada uno representa a varios)
ARMADO = 1.55                             # lo que tarda en armarse la línea de tiempo
PASEO = 1.6                               # cada cuánto cambia de bloque la aguja


class ResultadoGo(QWidget):
    ANCHO, ALTO = 640, 158

    def __init__(self, padre=None):
        super().__init__(padre)
        self._items, self._piezas, self._muestras = [], [], []
        self._t0 = 0.0
        self._iconos, self._fijas = {}, {}
        self.setFixedSize(self.ANCHO, self.ALTO)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)

    # -- lo que se enseña
    def poner(self, items, bloques=None):
        self._items = [i for i in (items or []) if i[0]]
        self._piezas, self._muestras = self._preparar(bloques or [])
        self._fijas = {}
        self.setFixedHeight(self.ALTO if self._muestras else self.ALTO - 48)

    @staticmethod
    def _preparar(bloques):
        """([(x 0..1, ancho 0..1, principal, suena)], [(x del centro, [(texto, es_principal)])])"""
        limpios = []
        for b in bloques:
            try:
                ini, fin = float(b.get('start') or 0), float(b.get('end') or 0)
            except (TypeError, ValueError):
                continue
            lineas = [(' '.join(str(li.get('text') or '').split()), li.get('role') == 'main') for li in (b.get('lines') or [])]
            lineas = [x for x in lineas if x[0]]
            if lineas and fin > ini:
                limpios.append((ini, fin, lineas, bool(b.get('sfx'))))
        if not limpios:                                                   # sin datos (un GO viejo): una línea de tiempo de muestra
            anchos = (5, 7, 4, 8, 5, 6, 4, 7, 5, 6)
            x, total, piezas = 0.0, float(sum(anchos)), []
            for i, an in enumerate(anchos):
                piezas.append((x / total, an / total, i % 3 == 1, i % 3 == 1))
                x += an
            return piezas, []
        limpios.sort(key=lambda b: b[0])
        cero, total = limpios[0][0], max(b[1] for b in limpios) - limpios[0][0]
        paso = max(1, math.ceil(len(limpios) / MAXIMO))
        piezas = []
        for i in range(0, len(limpios), paso):
            grupo = limpios[i:i + paso]
            piezas.append(((grupo[0][0] - cero) / total, (grupo[-1][1] - grupo[0][0]) / total,
                           any(m for g in grupo for _t, m in g[2]) and (i // paso) % 3 == 1, any(g[3] for g in grupo)))
        con = [b for b in limpios if any(m for _t, m in b[2])] or limpios
        n = min(6, len(con))
        muestras = [con[int((i + 0.5) * len(con) / n)] for i in range(n)]
        return piezas, [(((b[0] + b[1]) / 2 - cero) / total, b[2]) for b in muestras]

    def animar(self):
        self._t0 = time.perf_counter()
        self._reloj.stop()
        if not mov.quieto() and self.isVisible():
            self._reloj.start(16)
        self.update()

    def _tic(self):
        if self._reloj.interval() == 16 and time.perf_counter() - self._t0 > ARMADO + 0.6:
            self._reloj.setInterval(33)                                   # ya está armada: la aguja va despacio
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        if not mov.quieto() and self._piezas:
            self._reloj.start(16)

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    # -- el dibujo
    def _icono(self, etiqueta):
        nombre = {tr('bloques'): 'ph.closed-captioning', tr('palabras'): 'ph.text-aa', tr('duración'): 'ph.timer', tr('efectos'): 'ph.music-notes',
                  tr('emojis'): 'ph.smiley'}.get(etiqueta, 'ph.check')
        if nombre not in self._iconos:
            ic = ui.icono_linea(nombre, '#8FA9C9')
            self._iconos[nombre] = ic.pixmap(17, 17) if ic is not None else None
        return self._iconos[nombre]

    def paintEvent(self, _e):
        if not self._piezas:
            return
        t = ARMADO + 0.7 if mov.quieto() else time.perf_counter() - self._t0
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        W = float(self.width())
        p.setOpacity(mov.sale(t / 0.35))
        p.drawPixmap(0, 0, self._fija('velo', self._pinta_velo))            # penumbra: se lee sobre los aros de la escena
        p.setOpacity(1.0)
        y = 0.0
        x0, ancho = 40.0, W - 80.0
        k = int(max(0.0, t - ARMADO) // PASEO)
        if self._muestras:
            y = 48.0
            if t > ARMADO - 0.1:
                self._frase(p, W / 2, 22.0, self._muestras[k % len(self._muestras)][1], max(0.0, t - ARMADO) - k * PASEO, ancho)
        # las pistas
        abre = mov.sale(t / 0.30)
        for yy, h, a in ((y, 22, 0.07), (y + 26, 24, 0.10)):
            _pas(p, x0 + ancho * (1 - abre) / 2, yy, ancho * abre, h, CLARO, a, 6)
        va = mov.sale((t - 0.10) / 0.42)                                   # el video entra por la izquierda
        if va > 0:
            onda = self._fija('onda', self._pinta_onda)
            dpr = onda.devicePixelRatio()
            p.drawPixmap(QRectF(x0, y + 26, ancho * va, 24), onda, QRectF(x0 * dpr, 0, ancho * va * dpr, 24 * dpr))
        xa = None
        if t > ARMADO and self._muestras:
            hacia = self._muestras[k % len(self._muestras)][0]
            desde = self._muestras[(k - 1) % len(self._muestras)][0] if k else 0.0
            xa = x0 + ancho * (desde + (hacia - desde) * mov.suave((t - ARMADO - k * PASEO) / 0.34))
        reparto = (ARMADO - 0.35 - 0.62) / max(1, len(self._piezas) - 1)   # los bloques caen, uno detrás de otro
        puestas = t > ARMADO + 0.5
        if puestas:                                                         # ya está todo en su sitio: una imagen y, encima, solo el bloque de la aguja
            p.drawPixmap(QPointF(0, y), self._fija('bloques', self._pinta_bloques))
        for i, (px, pw, fuerte, suena) in enumerate(self._piezas):
            if puestas and not (xa is not None and x0 + px * ancho - 1 <= xa <= x0 + px * ancho + max(3.0, pw * ancho - 2.0) + 1):
                continue
            s = t - 0.35 - i * reparto
            if s <= 0:
                continue
            an = max(3.0, pw * ancho - 2.0)
            x = x0 + px * ancho
            alto = mov.caida(s / 0.62)
            encima = xa is not None and x - 1 <= xa <= x + an + 1
            _pas(p, x, y + 2 - 40 * alto, an, 18, AMBAR if fuerte else VERDE, mov.lim(s / 0.10) * (1.0 if encima else 0.80), 5)
            if encima:
                _pas(p, x - 1.5, y + 0.5, an + 3, 21, CLARO, 0.28, 6)
            if suena and s > 0.28:                                         # su sonido salta al aterrizar
                b = mov.bota((s - 0.28) / 0.45)
                _pas(p, x + an / 2 - 3 * b, y + 58 - 3 * b, 6 * b, 6 * b, ROSA, 0.95)
        if xa is not None:
            a = mov.lim((t - ARMADO) / 0.15)
            _pas(p, xa - 1.2, y - 6, 2.4, 70, CLARO, a)
            _pas(p, xa - 5, y - 11, 10, 10, CLARO, a, 3.5)
        self._numeros(p, W, y + 74, t)
        p.end()

    def _fija(self, clave, pintar):
        """Lo que no se mueve, dibujado una vez (por tamaño y escala de la pantalla)."""
        dpr = self.devicePixelRatioF()
        if self._fijas.get('de') != (self.height(), dpr):
            self._fijas = {'de': (self.height(), dpr)}
        if clave not in self._fijas:
            pm = QPixmap(int(math.ceil(self.width() * dpr)), int(math.ceil(self.height() * dpr)))
            pm.setDevicePixelRatio(dpr)
            pm.fill(Qt.GlobalColor.transparent)
            q = QPainter(pm)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            pintar(q, 40.0, self.width() - 80.0)
            q.end()
            self._fijas[clave] = pm
        return self._fijas[clave]

    def _pinta_velo(self, q, _x0, _ancho):
        velo = QRadialGradient(QPointF(0, 0), 1.0)
        for pos, a in ((0.0, 190), (0.62, 120), (1.0, 0)):
            velo.setColorAt(pos, ui.QColorReal(3, 9, 18, a))
        q.setPen(Qt.PenStyle.NoPen)
        q.setBrush(velo)
        q.translate(self.width() / 2, self.height() / 2)
        q.scale(self.width() / 2, self.height() / 2 + 4)
        q.drawEllipse(QPointF(0, 0), 1.0, 1.0)

    def _pinta_onda(self, q, x0, ancho):
        _pas(q, x0, 0, ancho, 24, CIELO, 0.30, 6)
        for j in range(int(ancho / 7)):
            h = 2.0 + 7.5 * abs(math.sin(j * 1.13) * math.sin(j * 0.31 + 0.6))
            _pas(q, x0 + 4 + j * 7, 12 - h, 2.6, 2 * h, CIELO, 0.62)

    def _pinta_bloques(self, q, x0, ancho):
        for px, pw, fuerte, suena in self._piezas:
            an = max(3.0, pw * ancho - 2.0)
            _pas(q, x0 + px * ancho, 2, an, 18, AMBAR if fuerte else VERDE, 0.80, 5)
            if suena:
                _pas(q, x0 + px * ancho + an / 2 - 3, 55, 6, 6, ROSA, 0.95)

    def _frase(self, p, cx, cy, lineas, s, ancho):
        """Lo que dice ese bloque; la principal, grande y en color (así queda en el video)."""
        trozos = []
        for texto, fuerte in lineas[:4]:
            f = ui.fuente(29 if fuerte else 19, peso='extra' if fuerte else 'medio')
            trozos.append((texto, fuerte, f, QFontMetricsF(f).horizontalAdvance(texto)))
        total = sum(x[3] for x in trozos) + 10 * (len(trozos) - 1)
        esc = min(1.0, ancho / max(1.0, total))
        sale = 1 - mov.lim((s - PASEO + 0.14) / 0.14)
        p.save()
        p.translate(cx, cy)
        p.scale(esc, esc)
        x = -total / 2
        for i, (texto, fuerte, f, w) in enumerate(trozos):
            u = (s - 0.05 - i * 0.07) / (0.42 if fuerte else 0.24)
            if u > 0 or mov.quieto():
                e = 1.0 if mov.quieto() else mov.bota(u) if fuerte else mov.sale(u)
                p.save()
                p.translate(x + w / 2, (1 - e) * 10)
                if fuerte:
                    p.scale(0.6 + 0.4 * e, 0.6 + 0.4 * e)
                p.setFont(f)
                p.setPen(_c(AMBAR if fuerte else CLARO, mov.lim(u * 3 if not mov.quieto() else 1.0) * sale))
                p.drawText(QRectF(-w / 2 - 6, -22, w + 12, 44), int(Qt.AlignmentFlag.AlignCenter), texto)
                p.restore()
            x += w + 10
        p.restore()

    def _numeros(self, p, W, y, t):
        f = ui.fuente(17, True)
        fm = QFontMetricsF(f)
        fichas = []
        for i, (valor, etiqueta, formato) in enumerate(self._items):
            e = mov.sale((t - 0.40 - 0.09 * i) / 0.9)
            v = valor * e
            texto = f'{int(round(v)) // 60}:{int(round(v)) % 60:02d}' if formato == 't' else str(int(round(v)))
            final = f'{int(round(valor)) // 60}:{int(round(valor)) % 60:02d}' if formato == 't' else str(int(round(valor)))
            fichas.append((texto, self._icono(etiqueta), fm.horizontalAdvance(final), mov.lim((t - 0.35 - 0.09 * i) / 0.2)))
        total = sum(24 + w for _t, _i, w, _a in fichas) + 34 * (len(fichas) - 1)
        x = (W - total) / 2
        p.setFont(f)
        for texto, icono, w, a in fichas:
            p.setOpacity(a)
            if icono is not None:
                p.drawPixmap(QPointF(x, y + 3), icono)
            p.setPen(_c(CLARO, 1.0))
            p.drawText(QRectF(x + 24, y, w + 8, 24), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), texto)
            x += 24 + w + 34
        p.setOpacity(1.0)
