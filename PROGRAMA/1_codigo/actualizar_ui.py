# CineCaptions · By Cinema Productions
# 1_codigo/actualizar_ui.py — la ventana de la actualización: el programa nuevo se arma pieza a pieza junto al viejo y, al instalar, lo quita de su sitio.
"""
PanelActualizacion(version_vieja, version_nueva, notas, al_cancelar)
    poner_descarga(hechos, total)   bytes descargados / total (calcula el tiempo que falta con la velocidad de los últimos ~4 s)
    poner_fase(k)                   0 descargar · 1 comprobar · 2 instalar · 3 todo hecho
    terminar(texto)                 el icono nuevo queda en el centro con su ✓ y el botón se apaga

v6.13 (el usuario: «menos texto, motion graphics»; antes: anillo + tres fichas + tres pasos + novedades + una nota). Ahora se ve el viaje:
    descargar   el icono nuevo se arma con piezas que caen y encajan, tantas como lleva la descarga; el viejo espera a su izquierda
    comprobar   una luz lo recorre y le sale el escudo
    instalar    coge impulso, empuja al viejo fuera y se queda con su sitio
De letra solo queda la versión de cada uno, el % y lo que falta. Las novedades están en Ajustes › Notas de la versión.
Todo va pintado en un solo QWidget (sin efectos Qt sobre la página: reglas de rendimiento), con un reloj de 16 ms solo mientras se ve.
"""
import math
import re
import time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QAbstractButton, QVBoxLayout, QWidget

import movimiento as mov
import qt_kit as ui
from go_motions import CLARO, _c, _pas
from i18n import tr
import vestido
from qt_kit import QColor, QColorReal, fuente

VERDE = '#5CF2A8' if vestido.AP is None else vestido.AP.acento_claro      # (v6.14: el acento de la apariencia elegida)
FASES = 3
LADO = 6                                  # el icono son 6 × 6 piezas
ORDEN = [f * LADO + (c * 5 + f * 2) % LADO for f in range(LADO - 1, -1, -1) for c in range(LADO)]        # de abajo arriba, salteadas en cada fila


def novedades(notas, maximo=3):
    """Las novedades en frases cortas: las notas del manifiesto vienen en un párrafo («Tema 2 renovado…: … . Página Sonido…»)."""
    frases = [f.strip(' .') for f in re.split(r'(?<=[.!?])\s+', str(notas or '').strip()) if f.strip(' .')]
    return frases[:maximo]


def _mb(n):
    return f'{n / 1048576:.0f}'


def _tiempo(s):
    if s is None:
        return '—'
    s = max(1, int(round(s)))
    return f'{s} s' if s < 60 else f'{s // 60} min {s % 60:02d} s'


def _suave(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def medidas(W, H):
    """(lado del icono, su centro): con piel, más arriba: debajo de las cifras va la miniescena."""
    return min(138.0, W * 0.27, H * 0.46), H * (0.40 if vestido.PIEL is None else 0.31)


class _Lienzo(QWidget):
    """El viejo, el nuevo que se arma y lo que pasa entre los dos."""

    def __init__(self, panel):
        super().__init__(panel)
        self.p = panel
        self._f_pct, self._f_ver, self._f_chico = fuente(38 if vestido.PIEL is None else 64, peso='extra'), fuente(14, True), fuente(12)
        self._icono = None                                                    # (lado en px, el nuevo, el viejo apagado)
        self._cae = [None] * (LADO * LADO)                                      # cuándo empezó a caer cada pieza
        self._ultima = -9.0

    def _iconos(self, s):
        px = max(8, int(round(s * self.devicePixelRatioF())))
        if self._icono is None or self._icono[0] != px:
            im = QImage()
            try:
                import sfx_rules
                im = QImage(str(sfx_rules.base_recursos() / 'logo_cinecaptions.png'))
            except Exception:
                pass
            if im.isNull():                                                   # sin el archivo: las cuatro barras del logo, dibujadas
                im = QImage(512, 512, QImage.Format.Format_ARGB32_Premultiplied)
                im.fill(Qt.GlobalColor.transparent)
                q = QPainter(im)
                q.setRenderHint(QPainter.RenderHint.Antialiasing)
                _pas(q, 2, 2, 508, 508, '#FFFFFF', 1.0, 110)
                for i, col in enumerate(('#2F63DB', '#10D9EE', '#EA4418', '#8A2BD0')):
                    _pas(q, 52 if i % 2 == 0 else 125, 90 + i * 88, 335, 67, col)
                q.end()
            im = im.scaled(px, px, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
            im = im.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            viejo = im.copy()
            q = QPainter(viejo)
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            q.fillRect(viejo.rect(), QColorReal(38, 52, 82, 176))
            q.end()
            self._icono = (px, QPixmap.fromImage(im), QPixmap.fromImage(viejo))
        return self._icono

    def _soltar_piezas(self, t):
        """Las piezas que tocan según la descarga, de una en una (si llega todo de golpe, caen en cascada)."""
        P = self.p
        n = LADO * LADO
        deben = n if P._fase >= 1 or P._fin else min(n, int(P._descargado() * n))
        caidas = sum(1 for c in self._cae if c is not None)
        if caidas < deben and t - self._ultima > (0.028 if deben - caidas > 3 else 0.09):
            self._cae[ORDEN[caidas]] = t
            self._ultima = t

    def armado(self, t):
        return all(c is not None for c in self._cae) and t - self._ultima > 0.6

    def paintEvent(self, _e):
        P = self.p
        t = P._t
        self._soltar_piezas(t)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        W, H = float(self.width()), float(self.height())
        s, cy = medidas(W, H)
        xa, xb, xc = W / 2 - s * 1.12, W / 2 + s * 1.12, W / 2
        px, nuevo, viejo = self._iconos(s)
        ti = None if P._t_inst is None else t - P._t_inst                      # segundos desde que empieza a instalar
        # la luz de fondo, donde está el nuevo
        x = xb
        choque = 0.0
        if ti is not None:
            toma = mov.suave(ti / 0.20) * (1 - mov.lim((ti - 0.22) / 0.08))
            va = mov.lim((ti - 0.22) / 0.26) ** 2
            x = xb + 14 * toma + (xa + s - xb) * va
            if ti > 0.48:
                x = xa + s + (xc - xa - s) * mov.sale((ti - 0.48) / 0.40)
                choque = ti - 0.48
        halo = QRadialGradient(QPointF(x, cy), s * 1.25)
        halo.setColorAt(0.0, _c(VERDE, 0.24 if P._fin else 0.10 + 0.10 * P._prog))
        halo.setColorAt(1.0, _c(VERDE, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QPointF(x, cy), s * 1.25, s * 1.25)
        # el viejo: cae a su sitio al abrir; al instalar, el nuevo lo saca de ahí
        entra = t / 0.60
        if choque <= 0 or choque < 0.75:
            u = choque
            p.save()
            p.translate(xa - 230 * u, cy - 60 * (0.0 if P.quieto else mov.caida(entra)) + 620 * u * u - 90 * u)
            p.rotate(-70 * u)
            p.setOpacity(mov.lim(t / 0.15) * (1 - mov.lim((u - 0.35) / 0.4)))
            p.drawPixmap(QRectF(-s / 2, -s / 2, s, s), viejo, QRectF(viejo.rect()))
            self._version(p, 0, s / 2 + 24, P._vieja, ui.TEXT_MUTED)
            p.restore()
        # del viejo al nuevo
        if ti is None:
            a = mov.lim((t - 0.3) / 0.3)
            for i in range(3):
                k = (t * 0.9 - i * 0.20) % 1.0
                p.setPen(QPen(_c(VERDE, 0.9 * a * math.sin(math.pi * k)), 4.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.setBrush(Qt.BrushStyle.NoBrush)
                q = xc + (i - 1) * 17 + 5 * k
                p.drawPolyline([QPointF(q - 4, cy - 8), QPointF(q + 4, cy), QPointF(q - 4, cy + 8)])
        # el nuevo
        golpe = mov.lim(1 - choque / 0.18) if choque > 0 else 0.0
        p.save()
        p.translate(x, cy)
        p.scale(1 - 0.10 * golpe, 1 + 0.07 * golpe)
        armado = self.armado(t)
        if not armado:
            trazo = QPen(_c(VERDE, 0.55 * mov.lim((t - 0.15) / 0.3)), 1.8)
            trazo.setDashPattern([5, 4])
            trazo.setDashOffset(-t * 7)
            p.setPen(trazo)
            p.setBrush(_c(CLARO, 0.03))
            p.drawRoundedRect(QRectF(-s / 2, -s / 2, s, s), s * 0.22, s * 0.22)
            lado = s / LADO
            for i, t0 in enumerate(self._cae):
                if t0 is not None:
                    f, c = divmod(i, LADO)
                    k = (t - t0) / 0.55
                    p.setOpacity(mov.lim(k * 6))
                    y = -s / 2 + f * lado - (0.0 if P.quieto else mov.caida(k)) * (s * 0.85 + f * lado)
                    corte = QRectF(c * px / LADO, f * px / LADO, px / LADO, px / LADO)
                    p.drawPixmap(QRectF(-s / 2 + c * lado, y, lado + 0.4, lado + 0.4), nuevo, corte)
            p.setOpacity(1.0)
        else:
            p.drawPixmap(QRectF(-s / 2, -s / 2, s, s), nuevo, QRectF(nuevo.rect()))
        self._version(p, 0, s / 2 + 24, P._nueva, VERDE)
        # comprobar: la luz que lo recorre y el escudo
        if P._fase == 1 and armado:
            k = 0.5 + 0.5 * math.sin(t * 3.4)
            luz = QLinearGradient(0, -s / 2 + s * k - 16, 0, -s / 2 + s * k + 16)
            luz.setColorAt(0.0, _c(VERDE, 0.0))
            luz.setColorAt(0.5, _c(VERDE, 0.65))
            luz.setColorAt(1.0, _c(VERDE, 0.0))
            corte = QPainterPath()
            corte.addRoundedRect(QRectF(-s / 2, -s / 2, s, s), s * 0.22, s * 0.22)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(luz)
            p.drawPath(corte)
        p.restore()
        # instalando: un aro que gira a su alrededor · terminado: dos ondas y la palomita
        if choque > 0.35 and not P._fin:
            r = s * 0.86
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_c(VERDE, 0.14), 4.0))
            p.drawEllipse(QPointF(x, cy), r, r)
            p.setPen(QPen(_c(VERDE, 0.95 * mov.lim((choque - 0.35) / 0.2)), 4.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(QRectF(x - r, cy - r, 2 * r, 2 * r), int(-(t * 260) % 360) * 16, int((70 + 40 * math.sin(t * 3)) * 16))
        if P._fin:
            tf = t - (P._t_fin or 0.0)
            for i in range(2):
                u = (tf - 0.12 * i) / 0.8
                if 0 < u < 1:
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(_c(VERDE, (1 - u) ** 1.5), 1 + 6 * (1 - u)))
                    r = s * (0.55 + 0.75 * mov.sale(u))
                    p.drawEllipse(QPointF(x, cy), r, r)
            k = mov.bota(tf / 0.5)
            p.save()
            p.translate(x + s * 0.44, cy - s * 0.44)
            p.scale(k, k)
            _pas(p, -19, -19, 38, 38, '#0A1424')
            _pas(p, -16, -16, 32, 32, VERDE)
            p.setPen(QPen(_c('#04110F' if vestido.AP is None else vestido.AP.sobre_acento), 4.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolyline([QPointF(-6.5, 0.5), QPointF(-2, 5), QPointF(7, -5)])
            p.restore()
        # las cifras
        a = mov.lim((t - 0.2) / 0.3) * (1.0 if not P._fin else 1 - mov.lim((t - (P._t_fin or 0.0)) / 0.2))
        yb = cy + s / 2 + 50
        if a > 0:
            if vestido.PIEL is not None:                   # (v6.14: las cifras se relevan como las mueve la piel)
                if getattr(self, '_cifras', None) is None:
                    import vida_ui
                    self._cifras = vida_ui.Cifras(self, 0.38)
                self._cifras.pintar(p, QRectF(0, yb - 14, W, 74), f'{round(P._prog * 100)}%', self._f_pct, _c(ui.TEXT_COLOR, a), int(Qt.AlignmentFlag.AlignCenter))
            else:
                p.setFont(self._f_pct)
                p.setPen(_c(ui.TEXT_COLOR, a))
                p.drawText(QRectF(0, yb, W, 46), int(Qt.AlignmentFlag.AlignCenter), f'{round(P._prog * 100)}%')
            if P._fase == 0 and P._total:
                dato = f'{_mb(P._ver_hechos)} / {_mb(P._total)} MB' + (f'  ·  {_tiempo(P._quedan)}' if P._quedan is not None else '')
                p.setFont(self._f_chico)
                p.setPen(_c(ui.TEXT_MUTED, a))
                p.drawText(QRectF(0, yb + (46 if vestido.PIEL is None else 58), W, 20), int(Qt.AlignmentFlag.AlignCenter), dato)
        p.end()

    def _version(self, p, cx, cy, texto, color):
        if texto:
            p.setFont(self._f_ver)
            w = QFontMetricsF(self._f_ver).horizontalAdvance(texto) + 22
            _pas(p, cx - w / 2, cy - 12, w, 24, color, 0.16)
            p.setPen(_c(color))
            p.drawText(QRectF(cx - w / 2, cy - 12, w, 24), int(Qt.AlignmentFlag.AlignCenter), texto)


class BotonPildora(QAbstractButton):
    """Botón en forma de píldora pintado a mano: verde en reposo y rojo con halo al pasar el ratón o pulsar (vas a cancelar), icono + texto,
    encoge un poco al pulsar y se atenúa apagado. Se anima con el reloj del panel (avanzar(dt)), sin efectos Qt."""

    def __init__(self, texto, icono=None, comando=None, padre=None):
        super().__init__(padre)
        self.setText(str(texto))
        self._icono = icono
        self._f = fuente(13, True)
        self._hover = 0.0
        self._pulsado = 0.0
        self._pix = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        fm = QFontMetricsF(self._f)
        self.setFixedSize(int(fm.horizontalAdvance(self.text()) + (60 if icono else 40)), 40)
        if comando:
            self.clicked.connect(comando)

    def avanzar(self, dt):
        meta_h = 1.0 if (self.underMouse() and self.isEnabled()) else 0.0
        meta_p = 1.0 if self.isDown() else 0.0
        antes = (self._hover, self._pulsado)
        self._hover += (meta_h - self._hover) * min(1.0, dt * 12.0)
        self._pulsado += (meta_p - self._pulsado) * min(1.0, dt * 22.0)
        if abs(antes[0] - self._hover) > 0.002 or abs(antes[1] - self._pulsado) > 0.002:
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        h, k = self._hover, self._pulsado
        if not self.isEnabled():
            p.setOpacity(0.38)
        esc = 1.0 - 0.035 * k
        p.translate(self.width() / 2.0, self.height() / 2.0)
        p.scale(esc, esc)
        p.translate(-self.width() / 2.0, -self.height() / 2.0)
        r = QRectF(self.rect()).adjusted(3.5, 3.5, -3.5, -3.5)
        radio = r.height() / 2.0
        if vestido.PIEL is not None:                                 # (v6.14: el botón de la piel; al señalarlo, el de peligro)
            import piel_ui
            t = piel_ui.dibujar_boton(p, self.rect(), 'peligro' if h > 0.5 else 'neutro', h, k)
            p.setFont(self._f)
            p.setPen(QColorReal(t.color))
            p.drawText(piel_ui.hueco(QRectF(self.rect()), 'boton').translated(t.dx, t.dy), int(Qt.AlignmentFlag.AlignCenter), self.text())
            p.end()
            return
        # v5.49 (pedido: «el botón en verde y rojo al cancelar»): VERDE en reposo y ROJO con el ratón encima / al pulsar (= vas a cancelar)
        rojo = max(h, k)
        def mezcla(a, b):
            return QColor(*(int(a[i] + (b[i] - a[i]) * rojo) for i in range(3)))
        halo = mezcla((36, 209, 143), (255, 92, 92))
        for i, alfa in enumerate((16, 26)):                          # halo suave alrededor (más fuerte en rojo)
            d = 3.0 - i * 1.5
            p.setPen(QPen(QColor(halo.red(), halo.green(), halo.blue(), int(alfa * (0.45 + 0.55 * rojo))), 1.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(-d, -d, d, d), radio + d, radio + d)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, mezcla((18, 64, 50), (92, 26, 32)))
        g.setColorAt(1.0, mezcla((11, 40, 33), (60, 16, 22)))
        borde = mezcla((36, 209, 143), (255, 107, 107))
        p.setPen(QPen(borde, 1.2))
        p.setBrush(g)
        p.drawRoundedRect(r, radio, radio)
        brillo = QLinearGradient(r.topLeft(), QPointF(r.left(), r.center().y()))   # luz arriba (aspecto de cristal)
        brillo.setColorAt(0.0, QColor(255, 255, 255, 22 + int(14 * h)))
        brillo.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(brillo)
        p.drawRoundedRect(r.adjusted(1, 1, -1, -r.height() / 2.0), radio - 1, radio - 1)
        color_txt = mezcla((214, 255, 236), (255, 228, 228))
        fm = QFontMetricsF(self._f)
        ancho_txt = fm.horizontalAdvance(self.text())
        lado = 15
        total = ancho_txt + ((lado + 8) if self._icono else 0)
        x = r.center().x() - total / 2.0
        if self._icono:
            if self._pix is None:
                ic = ui.icono_linea(self._icono, '#E8F1FF')
                self._pix = ic.pixmap(lado, lado) if ic is not None else False
            if self._pix:
                p.setOpacity(p.opacity() * (0.75 + 0.25 * h))
                p.drawPixmap(QPointF(x, r.center().y() - lado / 2.0), self._pix)
                p.setOpacity(0.38 if not self.isEnabled() else 1.0)
            x += lado + 8
        p.setFont(self._f)
        p.setPen(color_txt)
        p.drawText(QRectF(x, r.top(), ancho_txt + 2, r.height()), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self.text())
        p.end()


class BotonCerrar(QAbstractButton):
    """La ✕ de la esquina (v5.49, pedido: «quita la barra de título, deja metida la X»): un círculo que se enciende al pasar el ratón."""

    def __init__(self, comando=None, padre=None):
        super().__init__(padre)
        self._hover = 0.0
        self.setFixedSize(32, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        if comando:
            self.clicked.connect(comando)

    def avanzar(self, dt):
        meta = 1.0 if self.underMouse() else 0.0
        antes = self._hover
        self._hover += (meta - self._hover) * min(1.0, dt * 12.0)
        if abs(antes - self._hover) > 0.002:
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        h = self._hover
        c = QPointF(self.width() / 2.0, self.height() / 2.0)
        p.setPen(QPen(QColor(int(255 * h + 255 * (1 - h)), int(107 * h + 255 * (1 - h)), int(107 * h + 255 * (1 - h)), int(18 + 70 * h)), 1.0))
        p.setBrush(QColor(int(255 * h + 255 * (1 - h)), int(92 * h + 255 * (1 - h)), int(92 * h + 255 * (1 - h)), int(8 + 30 * h)))
        p.drawEllipse(c, 14.0, 14.0)
        d = 4.6
        p.setPen(QPen(QColor(int(141 + 114 * h), int(155 - 45 * h), int(181 - 71 * h)), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(c.x() - d, c.y() - d), QPointF(c.x() + d, c.y() + d))
        p.drawLine(QPointF(c.x() + d, c.y() - d), QPointF(c.x() - d, c.y() + d))
        p.end()


class PanelActualizacion(QWidget):
    """sin_marco=True: la ventana va SIN la barra de título de Windows; el panel pinta su fondo con esquinas redondeadas, lleva la ✕ dentro
    y se arrastra desde cualquier parte que no sea un botón."""

    def __init__(self, version_vieja, version_nueva, notas='', al_cancelar=None, padre=None, sin_marco=False):
        super().__init__(padre)
        self._sin_marco = sin_marco
        self._arrastre = None
        self._vieja, self._nueva = str(version_vieja or ''), str(version_nueva or '')
        self._hechos = self._total = 0
        self._ver_hechos = 0.0                               # lo que se ENSEÑA: sube suave hacia el valor real
        self._vel = 0.0
        self._quedan = None
        self._muestras = []
        self._fase = 0
        self._t_inst = None                                  # cuándo empezó a instalarse (en el reloj del panel)
        self._fin = self._acabado = False
        self._t = 0.0
        self._t_fin = None
        self._prog = 0.0
        self._ult = time.perf_counter()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 16)                     # el lienzo llega al borde: el viejo sale por la ventana, no por un margen
        v.setSpacing(0)
        self.lienzo = _Lienzo(self)
        v.addWidget(self.lienzo, 1)
        self.boton = BotonPildora(tr('Cancelar'), 'ph.x', al_cancelar)
        politica = self.boton.sizePolicy()
        politica.setRetainSizeWhenHidden(True)
        self.boton.setSizePolicy(politica)
        v.addWidget(self.boton, 0, Qt.AlignmentFlag.AlignHCenter)
        self._escena = None
        if vestido.PIEL is not None:                         # v6.14: debajo de las cifras, la miniescena de la piel: baja, instala, lista
            import vida_ui
            self._escena = vida_ui.EscenaViva('descarga', 168, self)
        self.cerrar = BotonCerrar(al_cancelar, self) if sin_marco else None
        self._reloj = ui.QTimer(self)
        self.quieto = mov.quieto()
        self._reloj.setInterval(120 if self.quieto else 16)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)
        self.setMinimumSize(480, 400)

    def resizeEvent(self, e):
        if self.cerrar is not None:
            self.cerrar.move(self.width() - self.cerrar.width() - 12, 12)
        super().resizeEvent(e)
        if self._escena is not None:
            s, cy = medidas(self.width(), self.height() - 16 - self.boton.height())
            arriba, abajo = int(cy + s / 2 + 134), self.height() - 66                   # (entre las cifras y el botón; si no cabe, no está)
            lado = max(84, min(168, abajo - arriba))
            a = self._escena.AIRE = 44
            self._escena.setFixedSize(lado + 2 * a, lado + 2 * a)
            self._escena.setVisible(abajo - arriba >= 84)
            self._escena.move((self.width() - lado) // 2 - a, (arriba + abajo - lado) // 2 - a)

    def _contar(self):
        """La miniescena sigue lo que de verdad pasa: baja · instala · lista."""
        if self._escena is not None and self._escena.isVisible():
            self._escena.poner('hecho' if self._acabado else 'actualizacion' if self._fase > 0 else 'descarga')
            self._escena.valor(self._prog if self._fase == 0 and not self._acabado else None)

    def paintEvent(self, _e):
        if not self._sin_marco and vestido.PIEL is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, QColor('#0A1020'))
        g.setColorAt(1.0, QColor(ui.BG_COLOR))
        p.setPen(QPen(QColor('#24304A'), 1.0))
        p.setBrush(g)
        if vestido.PIEL is not None:                   # (v6.14: la pieza `dialogo` de la piel)
            import piel_ui
            if not self._sin_marco:                    # (con el marco del sistema: la página de la apariencia, y encima la pieza)
                p.fillRect(self.rect(), QColorReal(vestido.fondo_ventana()))
                r = r.adjusted(6, 6, -6, -6)
            vestido.PIEL.dialogo(p, piel_ui.hueco(r, 'dialogo'), piel_ui.Estado(t=self._t, nivel=1))
            p.end()
            return
        p.drawRoundedRect(r, 14, 14)
        p.end()

    def mousePressEvent(self, e):
        if self._sin_marco and e.button() == Qt.MouseButton.LeftButton:
            self._arrastre = e.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._arrastre is not None and e.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(e.globalPosition().toPoint() - self._arrastre)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        self._arrastre = None
        super().mouseReleaseEvent(e)

    def showEvent(self, e):
        self._ult = time.perf_counter()
        self._reloj.start()
        super().showEvent(e)

    def hideEvent(self, e):
        self._reloj.stop()
        super().hideEvent(e)

    def poner_descarga(self, hechos, total):
        ahora = time.perf_counter()
        self._hechos, self._total = int(hechos or 0), int(total or 0)
        self._muestras.append((ahora, self._hechos))
        while len(self._muestras) > 2 and ahora - self._muestras[0][0] > 4.0:          # la velocidad de los últimos ~4 s
            self._muestras.pop(0)
        (t0, b0), (t1, b1) = self._muestras[0], self._muestras[-1]
        if t1 - t0 > 0.4 and b1 > b0:
            vel = (b1 - b0) / (t1 - t0)
            self._vel = vel if not self._vel else self._vel * 0.7 + vel * 0.3
            self._quedan = (self._total - self._hechos) / self._vel if self._total and self._vel else None

    def poner_fase(self, k):
        self._fase = max(self._fase, max(0, min(FASES, int(k))))

    def terminar(self, _texto=''):
        self.poner_fase(FASES)
        self._acabado = True                                 # la palomita sale cuando el nuevo ya está en su sitio (_tic)
        self.boton.setEnabled(False)

    def _descargado(self):
        return (self._ver_hechos / self._total) if self._total else 0.0

    def _meta(self):
        if self._acabado:
            return 1.0
        descarga = (self._hechos / self._total) if self._total else 0.0
        return min(0.99, (0.9 * descarga) if self._fase == 0 else (0.92 if self._fase == 1 else 0.97))

    def _tic(self):
        self._contar()
        ahora = time.perf_counter()
        dt = min(0.2 if self.quieto else 0.05, ahora - self._ult)
        self._ult = ahora
        self._t += dt
        k = min(1.0, dt * 5.0)
        self._prog += (self._meta() - self._prog) * k
        self._ver_hechos += (self._hechos - self._ver_hechos) * k
        # lo que se ve va por su orden aunque lo de verdad corra más: primero se arma, luego empuja al viejo y al final la palomita
        if self._fase >= 2 and self._t_inst is None and self.lienzo.armado(self._t):
            self._t_inst = self._t
        if self._acabado and self._t_inst is not None and self._t - self._t_inst > 1.0 and not self._fin:
            self._fin = True
            self._t_fin = self._t
            self.boton.hide()
        self.lienzo.update()
        self.boton.avanzar(dt)
        if self.cerrar is not None:
            self.cerrar.avanzar(dt)
