# CineCaptions · By Cinema Productions
# 1_codigo/todo_ui.py — v6.14: «Todo por ti» en la barra lateral de Efectos: el botón grande y la escena animada que cuenta lo que hace la IA.
"""
El usuario (2026-12-24): «agrega un botón en la barra lateral que diga todo por ti, que lo edite por completo con motion graphics que acompañe a los captions; que escoja».
    BotonTodo    arriba del todo de la columna izquierda de Efectos: un vídeo que se monta solo, el nombre en grande y si está puesto.
    EscenaTodo   con él puesto, ocupa el sitio de las opciones (ya no hay nada que elegir): cuatro carteles en bucle, Mira · Escucha · Elige · Edita.
Quien decide es todo_por_ti.py (aquí solo se enciende y se enseña). Un solo reloj: el de opciones_ui, parado si no se ve.
"""
import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

import apariencias as ap
import opciones_ui
import qt_kit as ui
import vestido
from i18n import tr
from qt_kit import QColorReal as QColor

BEAT = 2.1                                                 # lo que dura cada cartel de la escena
PALABRAS = ('Mira', 'Escucha', 'Elige', 'Edita')


# ---- el interruptor de verdad (todo_por_ti.py)
def disponible():
    try:
        import todo_por_ti                                 # noqa: F401
        return True
    except Exception:
        return False


def activo():
    try:
        import todo_por_ti
        return bool(todo_por_ti.activo())
    except Exception:
        return False


def poner(si):
    import todo_por_ti
    todo_por_ti.poner(bool(si))


# ---- curvas
def lim(x):
    return max(0.0, min(1.0, x))


def sale(x):
    return 1.0 - (1.0 - lim(x)) ** 3


def entra(x):
    return lim(x) ** 3


def bota(x, k=1.9):
    x = lim(x) - 1.0
    return x * x * ((k + 1.0) * x + k) + 1.0


def tramo(t, a, d):
    return lim((t - a) / d)


# ---- colores: los de la apariencia (en las de siempre, noche azul y el acento elegido)
class Colores:
    def __init__(self):
        a = vestido.AP
        if a is None:
            self.noche, self.ac, self.ac2, self.crema = '#0C1B33', QColor(ui.ACCENT).name(), '#FFC857', '#EAF2FF'
            self.fondos = (self.noche, '#0E2A3D', '#1A2150', '#0B2B2A')
        else:
            piel = getattr(vestido, 'PIEL', None)
            self.noche, self.ac, self.ac2, self.crema = a.panel, a.acento, a.acento2, '#FFF6E8'
            if a.plano:                                    # las de colores lisos: un color vivo por cartel
                self.fondos = {'plano': ('#2257D6', '#6C35D6', '#DB3A12', '#1B2140'), 'fabrica': ('#3557F2', '#E0447C', '#0F9D7A', '#F0532D')}.get(
                    a.clave, (a.acento, a.panel, a.fondo[-1], a.panel))
            else:
                p = str(getattr(piel, 'panel', None) or a.panel)
                self.fondos = (p, a.fondo[-1], a.panel, a.fondo[0])
        self.piel_ = '#F2BE9C'


def _tinta(fondo):
    return '#FFFFFF' if ap.contraste('#FFFFFF', fondo) >= 3.6 else '#15151A'


def _visible(c, fondo, *otros):
    """`c` si destaca sobre `fondo`; si no, el primero de `otros` que lo haga (o blanco/negro)."""
    for x in (c,) + otros:
        if ap.contraste(x, fondo) >= 2.0:
            return x
    return _tinta(fondo)


def fuente_grande(px):
    propia = vestido.letra(20, 'extra') if vestido.AP is not None else None      # (familia, peso) de los títulos de la apariencia
    f = QFont(propia[0]) if propia else ui.fuente(20, peso='extra')
    if propia:
        f.setWeight(QFont.Weight(propia[1]))
    f.setPixelSize(max(6, int(round(px))))
    return f


# ---- piezas de dibujo (en unidades de su caja)
def _caja(p, r, c, radio, giro=0.0, esc=1.0, a=1.0):
    p.save()
    p.translate(r.center())
    p.rotate(giro)
    p.scale(esc, esc)
    p.setOpacity(p.opacity() * a)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(c))
    p.drawRoundedRect(QRectF(-r.width() / 2, -r.height() / 2, r.width(), r.height()), radio, radio)
    p.restore()


def _persona(p, cx, base, k, piel, ropa, pelo):
    """Busto plano: `base` es el pie; k, el ancho de los hombros."""
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(ropa))
    s = QPainterPath()
    s.moveTo(cx - k / 2, base)
    s.cubicTo(cx - k / 2, base - k * 0.42, cx - k * 0.22, base - k * 0.46, cx, base - k * 0.46)
    s.cubicTo(cx + k * 0.22, base - k * 0.46, cx + k / 2, base - k * 0.42, cx + k / 2, base)
    s.closeSubpath()
    p.drawPath(s)
    p.setBrush(QColor(piel))
    p.drawRoundedRect(QRectF(cx - k * 0.085, base - k * 0.58, k * 0.17, k * 0.2), k * 0.08, k * 0.08)
    p.setBrush(QColor(pelo))
    p.drawEllipse(QPointF(cx, base - k * 0.82), k * 0.225, k * 0.255)
    p.setBrush(QColor(piel))
    p.drawEllipse(QPointF(cx, base - k * 0.77), k * 0.185, k * 0.225)


def _carita(p, x, y, r, c='#FFCF33'):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(c))
    p.drawEllipse(QPointF(x, y), r, r)
    p.setBrush(QColor('#2B1B06'))
    for s in (-1, 1):
        p.drawEllipse(QPointF(x + s * r * 0.34, y - r * 0.16), r * 0.12, r * 0.17)
    p.setPen(QPen(QColor('#2B1B06'), r * 0.15, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(x - r * 0.5, y - r * 0.45, r, r), -30 * 16, -120 * 16)


def _estrella(p, x, y, r, c, giro=0.0):
    if r <= 0.2:
        return
    s = QPainterPath()
    for i in range(8):
        d = r if i % 2 == 0 else r * 0.3
        a = math.radians(giro + i * 45)
        q = QPointF(x + d * math.sin(a), y - d * math.cos(a))
        s.moveTo(q) if i == 0 else s.lineTo(q)
    s.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(c))
    p.drawPath(s)


def _palo(p, r, c):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(c))
    k = min(r.width(), r.height()) / 2
    p.drawRoundedRect(r, k, k)


def video_que_se_monta(p, r, t, q, ropa, vivo=True):
    """Un vídeo vertical que se edita solo en 3,2 s: la persona, el caption que cae palabra a palabra, la gráfica que crece y el emoji que bota."""
    w, h = r.width(), r.height()
    rad = w * 0.13
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#8FC7E8'))
    s = QPainterPath()
    s.addRoundedRect(r, rad, rad)
    p.drawPath(s)
    p.setClipPath(s, Qt.ClipOperation.IntersectClip)
    p.setBrush(QColor('#6FAF7C'))
    p.drawEllipse(QPointF(r.x() + w * 0.2, r.bottom() - h * 0.18), w * 0.62, h * 0.2)
    p.setBrush(QColor('#5B9A6B'))
    p.drawEllipse(QPointF(r.right() - w * 0.05, r.bottom() - h * 0.14), w * 0.6, h * 0.18)
    z = 1.0 + 0.08 * sale(tramo(t, 1.7, 0.35)) - 0.08 * sale(tramo(t, 2.9, 0.3))
    _persona(p, r.center().x(), r.bottom() + h * 0.02, w * 0.86 * z, q.piel_, ropa, '#3A2418')
    y = r.y() + h * 0.775
    for i, (dx, an) in enumerate(((-0.24, 0.30), (0.16, 0.42))):
        k = bota(tramo(t, 0.35 + i * 0.16, 0.34))
        if k > 0.01:
            _caja(p, QRectF(r.center().x() + w * dx - w * an / 2, y, w * an, h * 0.052), '#FFFFFF', h * 0.018, esc=k)
    k = bota(tramo(t, 0.72, 0.4), 2.6)
    if k > 0.01:
        _caja(p, QRectF(r.center().x() - w * 0.38, y + h * 0.066, w * 0.76, h * 0.10), q.ac, h * 0.026, giro=-3 * (2 - k), esc=k)
    p.restore()
    p.save()                                               # (lo de los lados asoma del marco: la edición sale del vídeo)
    k = bota(tramo(t, 1.15, 0.4))
    if k > 0.01:
        c = QRectF(r.right() - w * 0.34, r.y() + h * 0.12, w * 0.56, w * 0.5)
        _caja(p, c, '#FFFFFF', w * 0.08, giro=7 - 10 * (1 - k), esc=k)
        p.translate(c.center())
        p.rotate(7 - 10 * (1 - k))
        p.setPen(Qt.PenStyle.NoPen)
        for i, al in enumerate((0.34, 0.56, 0.86)):
            g = bota(tramo(t, 1.35 + i * 0.1, 0.36))
            p.setBrush(QColor((q.ac2, q.ac, '#2257D6')[i]))
            hh = c.height() * 0.72 * al * max(0.0, g)
            p.drawRoundedRect(QRectF(-c.width() * 0.36 + i * c.width() * 0.26, c.height() * 0.38 - hh, c.width() * 0.19, hh), 2, 2)
    p.restore()
    k = bota(tramo(t, 1.75, 0.45), 3.0)
    if k > 0.01:
        b = abs(math.sin((t - 2.2) * 5.0)) * h * 0.02 if vivo and t > 2.2 else 0.0
        _carita(p, r.x() + w * 0.02, r.y() + h * 0.46 - b, w * 0.2 * k)
    for i, (x, yy, d, c) in enumerate(((-0.10, 0.10, 0.17, q.ac2), (1.12, 0.60, 0.13, '#FFFFFF'), (0.98, 0.02, 0.1, q.ac2))):
        k = bota(tramo(t, 2.05 + i * 0.09, 0.4), 2.4)
        _estrella(p, r.x() + w * x, r.y() + h * yy, w * d * k, c, giro=t * 40)


# ---- el botón ------------------------------------------------------------------------------------------------------------------------------
class BotonTodo(QAbstractButton):
    ALTO = 148
    CICLO = 3.6
    QUIETO = 2.7                                           # en reposo, el vídeo ya montado

    def __init__(self, al_cambiar=None, padre=None):
        super().__init__(padre)
        self._al = al_cambiar
        self._si = activo()
        self._u = ui.Resorte(1.0 if self._si else 0.0, 190.0, 19.0)       # apagado → puesto (la luz inunda el botón desde el vídeo)
        self._e = ui.Resorte(0.0, 420.0, 34.0)
        self._b = ui.Resorte(0.0, 700.0, 24.0)
        self._t, self._andando = self.QUIETO, False
        self.setFixedHeight(self.ALTO)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName(tr('Todo por ti'))
        self.clicked.connect(self._pulsado)

    def sizeHint(self):
        return QSize(300, self.ALTO)

    def puesto(self):
        return self._si

    def refrescar(self):
        si = activo()
        if si != self._si:
            self._si = si
            self._u.objetivo = 1.0 if si else 0.0
            ui.motor_resortes.pedir(self)

    def _pulsado(self):
        nuevo = not self._si
        try:
            poner(nuevo)
        except Exception:
            return
        self._si = nuevo
        self._u.objetivo = 1.0 if nuevo else 0.0
        self._t = 0.0
        self._andar()
        ui.motor_resortes.pedir(self)
        if nuevo:
            opciones_ui.golpe_en(self, QPointF(self.ALTO * 0.42, self.height() / 2.0), 190, 5)
        if self._al:
            self._al(nuevo)

    # -- reloj: se mueve con el ratón encima, al pulsarlo y mientras está puesto y a la vista
    def _andar(self):
        if not self._andando:
            self._andando = True
            opciones_ui.reloj().pedir(self)

    def paso(self, dt):
        if not opciones_ui._a_la_vista(self):
            self._andando = False
            return False
        self._t += dt
        if self._t >= self.CICLO:
            if self.underMouse() or self.isDown():
                self._t = 0.0
            else:
                self._t, self._andando = self.QUIETO, False
                self.update()
                return False
        self.update()
        return True

    def paso_resorte(self, dt):
        sigue = False
        for r in (self._u, self._e, self._b):
            sigue = r.paso(dt) or sigue
        self.update()
        return sigue

    def _dedo(self, r, v):
        r.objetivo = v
        ui.motor_resortes.pedir(self)

    def enterEvent(self, e):
        self._dedo(self._e, 1.0)
        if not self._andando:
            self._t = 0.0
            self._andar()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._dedo(self._e, 0.0)
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        self._dedo(self._b, 1.0)
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        self._dedo(self._b, 0.0)
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        q, p = Colores(), QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        u, enc, ab = lim(self._u.x), lim(self._e.x), lim(self._b.x)
        W, H = float(self.width()), float(self.height())
        canto = 7.0
        r = QRectF(1, 2 + 5 * ab, W - 2, H - canto - 3)
        rad = min(vestido.radio(18) if vestido.AP is not None else 18.0, r.height() / 2)
        base = q.fondos[0] if vestido.AP is not None and vestido.AP.clave in ('plano', 'fabrica') else _claro(q.noche, 0.08)
        puesto = q.ac
        p.setPen(Qt.PenStyle.NoPen)                        # el canto: es una tecla (se hunde hasta él)
        p.setBrush(QColor(_oscuro(puesto if u > 0.5 else base, 0.55)))
        p.drawRoundedRect(QRectF(r.x(), 2 + canto, r.width(), r.height()), rad, rad)
        s = QPainterPath()
        s.addRoundedRect(r, rad, rad)
        p.setBrush(QColor(base))
        p.drawPath(s)
        p.save()
        p.setClipPath(s)
        vid = QRectF(r.x() + 26, r.y() + 13, (r.height() - 26) * 0.60, r.height() - 26)
        if u > 0.002:                                      # al ponerlo, el color sale del vídeo e inunda la tecla
            d = sale(u) * (math.hypot(W, H) + 20)
            p.setBrush(QColor(puesto))
            p.drawEllipse(vid.center(), d, d)
        fondo = puesto if u > 0.5 else base
        c = QColor(_visible(q.ac if fondo != puesto else '#FFFFFF', fondo))       # rayos que salen del vídeo
        c.setAlphaF(0.10 + 0.07 * enc)
        p.setBrush(c)
        g0 = self._t / self.CICLO * 60.0
        for i in range(6):
            a = math.radians(g0 + i * 60)
            p.drawPolygon([vid.center(), vid.center() + QPointF(math.cos(a), math.sin(a)) * W, vid.center() + QPointF(math.cos(a + 0.42), math.sin(a + 0.42)) * W])
        p.restore()
        p.save()
        p.translate(vid.center())
        p.rotate(-5 + 3 * enc)
        p.scale(1 + 0.05 * enc, 1 + 0.05 * enc)
        p.translate(-vid.center())
        qv = Colores()
        if fondo == puesto:
            qv.ac = _visible(q.noche, puesto, '#15151A')
        video_que_se_monta(p, vid, self._t, qv, '#FFFFFF' if fondo != puesto else q.noche)
        p.restore()
        tinta = _tinta(fondo)
        x = vid.right() + 36
        ancho = r.right() - x - 14
        nombre = tr('Todo por ti')
        px = 30.0
        f = fuente_grande(px)
        partes = _en_lineas(nombre, f, ancho)
        while px > 15 and (len(partes) > 2 or max(QFontMetricsF(f).horizontalAdvance(z) for z in partes) > ancho):
            px -= 1
            f = fuente_grande(px)
            partes = _en_lineas(nombre, f, ancho)
        fm = QFontMetricsF(f)
        alto = px * 1.02 * len(partes) + 8 + 24
        y = r.center().y() - alto / 2
        p.setFont(f)
        p.setPen(QColor(tinta))
        for z in partes:
            p.drawText(QPointF(x, y + fm.capHeight() + (px - fm.capHeight()) / 2), z)
            y += px * 1.02
        self._etiqueta(p, x, y + 8, ancho, tinta, fondo, u)
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(tinta), 2))
            p.drawRoundedRect(r.adjusted(4, 4, -4, -4), rad - 4, rad - 4)
        p.end()

    def _etiqueta(self, p, x, y, ancho, tinta, fondo, u):
        """La palanca y, a su lado, si está puesto."""
        w, h = 42.0, 22.0
        c = QColor(tinta)
        c.setAlphaF(0.24 + 0.76 * u)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(x, y, w, h), h / 2, h / 2)
        d = h - 6
        p.setBrush(QColor(fondo if u > 0.5 else tinta))
        est = 1 + 0.35 * math.sin(math.pi * lim(self._u.x))
        p.drawRoundedRect(QRectF(x + 3 + (w - d * est - 6) * lim(self._u.x), y + 3, d * est, d), d / 2, d / 2)
        f = ui.fuente(13, peso='negrita')
        p.setFont(f)
        p.setPen(QColor(tinta))
        fm = QFontMetricsF(f)
        p.drawText(QRectF(x + w + 9, y, max(10.0, ancho - w - 9), h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   fm.elidedText(tr('Activado') if self._si else tr('Lo edita la IA'), Qt.TextElideMode.ElideRight, max(10.0, ancho - w - 9)))


def _oscuro(c, k):
    q = QColor(c)
    return QColor.fromRgbF(q.redF() * k, q.greenF() * k, q.blueF() * k).name()


def _claro(c, k):
    q = QColor(c)
    return QColor.fromRgbF(*(x + (1.0 - x) * k for x in (q.redF(), q.greenF(), q.blueF()))).name()


def _en_lineas(texto, f, ancho):
    """En una línea si cabe; si no, en dos lo más parejas posible (nada de una palabra suelta abajo)."""
    fm, w = QFontMetricsF(f), texto.split()
    if fm.horizontalAdvance(texto) <= ancho or len(w) < 2:
        return [texto]
    return min(([' '.join(w[:k]), ' '.join(w[k:])] for k in range(1, len(w))), key=lambda z: max(fm.horizontalAdvance(x) for x in z))


# ---- la escena -----------------------------------------------------------------------------------------------------------------------------
class EscenaTodo(QWidget):
    """Cuatro carteles a sangre, con la palabra gigante. El siguiente entra como un círculo que crece desde la pieza que acaba de pegar el golpe."""

    def __init__(self, padre=None):
        super().__init__(padre)
        self._t, self._andando = 0.0, False
        self._u = ui.Resorte(0.0, 120.0, 18.0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paso(self, dt):
        if not opciones_ui._a_la_vista(self):
            self._andando = False
            return False
        self._t = (self._t + dt) % (BEAT * len(PALABRAS))
        self.update()
        return True

    def paso_resorte(self, dt):
        s = self._u.paso(dt)
        self.update()
        return s

    def showEvent(self, e):
        super().showEvent(e)
        self._t = 0.0
        self._u.poner(0.0)
        self._u.objetivo = 1.0
        ui.motor_resortes.pedir(self)
        if not self._andando:
            self._andando = True
            opciones_ui.reloj().pedir(self)

    def hideEvent(self, e):
        self._andando = False
        super().hideEvent(e)

    def paintEvent(self, _e):
        q, p = Colores(), QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        W, H = float(self.width()), float(self.height())
        r = QRectF(0, 0, W, H)
        k = 0.94 + 0.06 * self._u.x
        p.translate(r.center())
        p.scale(k, k)
        p.translate(-r.center())
        rad = vestido.radio(22) if vestido.AP is not None else 22.0
        s = QPainterPath()
        s.addRoundedRect(r, rad, rad)
        p.setClipPath(s)
        self._pintar(p, r, self._t, q)
        p.end()

    @staticmethod
    def _pintar(p, r, t, q):
        i, v = int(t // BEAT) % 4, t % BEAT
        cartel(p, r, i, v, q)
        c = tramo(v, BEAT - 0.34, 0.34)
        if c > 0:                                          # el siguiente cartel, por el círculo
            j = (i + 1) % 4
            o = QPointF(r.x() + r.width() * (0.30, 0.68, 0.5, 0.5)[i], r.y() + r.height() * 0.45)
            d = entra(c) * math.hypot(r.width(), r.height())
            p.save()
            s = QPainterPath()
            s.addEllipse(o, d, d)
            p.setClipPath(s, Qt.ClipOperation.IntersectClip)
            cartel(p, r, j, 0.0, q)
            p.restore()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(_visible(q.ac2, q.fondos[j], '#FFFFFF')), 10 * (1 - c) + 2))
            p.drawEllipse(o, d, d)


def cartel(p, r, i, v, q):
    fondo = q.fondos[i % len(q.fondos)]
    tinta = _tinta(fondo)
    p.fillRect(r, QColor(fondo))
    W, H = r.width(), r.height()
    c = QColor(tinta)                                      # rayos o anillos grandes, muy suaves, para que el cartel no sea un plano muerto
    c.setAlphaF(0.055)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    o = r.center()
    if i % 2 == 0:
        for k in range(9):
            a = math.radians(k * 40 + v * 9)
            p.drawPolygon([o, o + QPointF(math.cos(a), math.sin(a)) * W, o + QPointF(math.cos(a + 0.33), math.sin(a + 0.33)) * W])
    else:
        for k in (0.75, 0.52, 0.30):
            d = max(W, H) * k * (0.96 + 0.05 * math.sin(v * 2 + k * 9))
            p.drawEllipse(o, d, d)
    arriba = QRectF(r.x(), r.y() + H * 0.05, W, H * 0.57)
    _palabra(p, r, tr(PALABRAS[i]), v, tinta)
    (_mira, _escucha, _elige, _edita)[i](p, arriba, v, q, fondo, tinta)


def _palabra(p, r, texto, v, tinta):
    """La palabra gigante, letra a letra desde abajo; se aplasta un poco al clavarse."""
    W, H = r.width(), r.height()
    px = min(H * 0.33, W * 0.27)
    f = fuente_grande(px)
    while px > 14 and QFontMetricsF(f).horizontalAdvance(texto) > W * 0.86:
        px *= 0.94
        f = fuente_grande(px)
    fm = QFontMetricsF(f)
    x = r.center().x() - fm.horizontalAdvance(texto) / 2
    y = r.bottom() - H * 0.085
    p.save()
    p.setClipRect(QRectF(r.x(), y - px * 1.05, W, px * 1.42), Qt.ClipOperation.IntersectClip)
    p.setFont(f)
    p.setPen(QColor(tinta))
    sal = entra(tramo(v, BEAT - 0.42, 0.34))
    if any(ord(ch) > 0x0590 and ord(ch) < 0x1100 for ch in texto):          # (escrituras que se unen: entera)
        p.drawText(QPointF(x, y + px * 1.4 * (1 - bota(tramo(v, 0.05, 0.42), 1.3)) + px * 1.4 * sal), texto)
        p.restore()
        return
    for n, ch in enumerate(texto):
        k = bota(tramo(v, 0.04 + n * 0.035, 0.40), 1.5)
        s = entra(tramo(v, BEAT - 0.44 + n * 0.012, 0.30))
        an = fm.horizontalAdvance(texto[:n + 1]) - fm.horizontalAdvance(texto[:n])
        p.save()
        p.translate(x + an / 2, y + px * 1.4 * (1 - k) + px * 1.4 * s)
        p.scale(1.0, 1.0 + 0.22 * max(0.0, 1 - k))
        p.drawText(QPointF(-an / 2, 0), ch)
        p.restore()
        x += an
    p.restore()


def _mira(p, r, v, q, fondo, tinta):
    """Los fotogramas pasan; la IA encuadra la cara, y luego lo que lleva en la mano."""
    H, W = r.height(), r.width()
    h = H * 0.92
    w = h * 0.62
    paso = w * 1.16
    corre = 2.0 * (1 - sale(tramo(v, 0.0, 0.8)))
    for k in range(-3, 4):
        x = r.center().x() + (k + corre) * paso
        if abs(x - r.center().x()) > W * 0.62 + w:
            continue
        cerca = lim(1 - abs(k + corre))
        e = 0.78 + 0.22 * cerca
        c = QRectF(x - w * e / 2, r.center().y() - h * e / 2, w * e, h * e)
        p.save()
        p.setOpacity(p.opacity() * (0.45 + 0.55 * cerca))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(('#F6C177', '#8FC7E8', '#F2A7B5', '#A9D8B8')[k % 4]))
        s = QPainterPath()
        s.addRoundedRect(c, w * 0.07, w * 0.07)
        p.drawPath(s)
        p.setClipPath(s, Qt.ClipOperation.IntersectClip)
        _persona(p, c.center().x(), c.bottom(), w * e * 0.84, q.piel_, ('#FFFFFF', '#2B2F45', '#DB5A3A', '#F4D35E')[k % 4], ('#3A2418', '#1D1A22', '#7A4A24', '#2A1A14')[k % 4])
        p.restore()
    c = QRectF(r.center().x() - w / 2, r.center().y() - h / 2, w, h)
    col = QColor(_visible(q.ac2, '#8FC7E8', '#FFFFFF') if ap.contraste(q.ac2, fondo) >= 2 else '#FFFFFF')
    z = tramo(v, 0.62, 0.55)                               # la línea que barre
    if 0 < z < 1:
        b = QColor(col)
        b.setAlphaF(0.30)
        y = c.y() + c.height() * z
        p.fillRect(QRectF(c.x(), max(c.y(), y - h * 0.13), w, min(h * 0.13, y - c.y())), b)
        p.fillRect(QRectF(c.x() - w * 0.05, y - 2, w * 1.1, 4), col)
    k = bota(tramo(v, 0.95, 0.36), 2.4)                    # las esquinas, que se cierran sobre la cara
    if k > 0.01:
        cara = QPointF(c.center().x(), c.bottom() - w * 0.84 * 0.78)
        d = w * 0.25 * (1.9 - 0.9 * k)
        L = d * 0.5
        p.setPen(QPen(col, max(3.0, w * 0.028), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a = cara + QPointF(sx * d, sy * d * 1.12)
                p.drawPolyline([a - QPointF(0, sy * L), a, a - QPointF(sx * L, 0)])
        g = bota(tramo(v, 1.25, 0.3), 2.8)
        if g > 0.01:
            o = cara + QPointF(d, -d * 1.12)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawEllipse(o, w * 0.10 * g, w * 0.10 * g)
            t = _tinta(col.name())
            p.setPen(QPen(QColor(t), w * 0.03, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([o + QPointF(-w * 0.042, 0) * g, o + QPointF(-w * 0.01, w * 0.035) * g, o + QPointF(w * 0.045, -w * 0.035) * g])


def _escucha(p, r, v, q, fondo, tinta):
    """La voz de lado a lado; el pico más alto se convierte en la palabra clave."""
    W, H = r.width(), r.height()
    n = 33
    paso = W * 0.92 / n
    pico = 22
    ac = _visible(q.ac2, fondo, q.ac, '#FFFFFF')
    for k in range(n):
        x = r.x() + W * 0.04 + (k + 0.5) * paso
        a = 0.16 + 0.55 * abs(math.sin(k * 1.7) * math.cos(k * 0.53)) + 0.10 * math.sin(v * 9 + k * 0.9)
        d = math.exp(-((k - pico) / 1.7) ** 2)
        a += d * 0.55 * bota(tramo(v, 0.55, 0.4), 2.2)
        a = max(0.05, a) * sale(tramo(v, 0.02 + abs(k - n / 2) * 0.012, 0.35))
        c = QColor(ac if d > 0.25 and v > 0.55 else tinta)
        if not (d > 0.25 and v > 0.55):
            c.setAlphaF(0.80)
        p.save()
        _palo(p, QRectF(x - paso * 0.30, r.center().y() + H * 0.10 - H * 0.42 * a, paso * 0.60, H * 0.84 * a), c)
        p.restore()
    k = bota(tramo(v, 0.95, 0.42), 2.6)
    if k > 0.01:
        x = r.x() + W * 0.04 + (pico + 0.5) * paso
        an = min(W * 0.34, H * 1.05)
        s = tramo(v, 0.95, 0.42)
        c = QRectF(x - an / 2, r.y() + H * 0.02 + H * 0.16 * (1 - sale(s)), an, H * 0.27)
        _caja(p, c, ac, H * 0.055, giro=-5 + 9 * (1 - k), esc=k)
        p.save()
        p.translate(c.center())
        p.rotate(-5 + 9 * (1 - k))
        p.scale(k, k)
        t = _tinta(ac)
        for j, aa in enumerate((0.30, 0.40)):
            _palo(p, QRectF(-an * 0.40 + j * an * 0.36, -H * 0.028, an * aa, H * 0.056), t)
        p.restore()


def _elige(p, r, v, q, fondo, tinta):
    """El abanico de estilos se baraja y uno salta al frente."""
    H, W = r.height(), r.width()
    h = H * 0.80
    w = h * 0.70
    o = QPointF(r.center().x(), r.center().y() + H * 0.06)
    caras = (('#FFFFFF', '#15151A', 'Inter', True), ('#2257D6', '#FFFFFF', 'Georgia', True), ('#FFC93D', '#15151A', 'Arial', False),
             ('#15151A', '#FFC93D', 'Georgia', True), ('#7B3FE4', '#FFFFFF', 'Arial', False))
    ab = bota(tramo(v, 0.05, 0.5), 1.5) * (1 - 0.35 * sale(tramo(v, 0.95, 0.35)))
    baraja = math.sin(lim(tramo(v, 0.45, 0.55)) * math.pi * 2) * 0.35
    for k in (0, 4, 1, 3, 2):
        d = k - 2
        if k == 2:
            continue
        _carta(p, o + QPointF(d * w * 0.72 * ab + baraja * w * (0.3 if d > 0 else -0.3), abs(d) * h * 0.045 * ab), w, h, caras[k], d * 9 * ab, 0.88, 0.0)
    k = bota(tramo(v, 0.95, 0.42), 2.6)
    ac = _visible(q.ac, fondo, q.ac2, '#FFFFFF')
    _carta(p, o - QPointF(0, h * 0.05 * k), w, h, (ac, _tinta(ac), 'Inter', False), -4 * k * (2 - k), 0.88 + 0.18 * k, k)
    g = bota(tramo(v, 1.2, 0.35), 2.8)
    if g > 0.01:
        c = o + QPointF(w * 0.50, -h * 0.56)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFFFFF'))
        p.drawEllipse(c, h * 0.11 * g, h * 0.11 * g)
        p.setPen(QPen(QColor('#15151A'), h * 0.032, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolyline([c + QPointF(-h * 0.045, 0) * g, c + QPointF(-h * 0.012, h * 0.038) * g, c + QPointF(h * 0.05, -h * 0.04) * g])


def _carta(p, o, w, h, cara, giro, e, brillo):
    c, t, fam, cursiva = cara
    p.save()
    p.translate(o)
    p.rotate(giro)
    p.scale(e, e)
    r = QRectF(-w / 2, -h / 2, w, h)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(0, 0, 0, 46))
    p.drawRoundedRect(r.translated(h * 0.022, h * 0.03), w * 0.10, w * 0.10)
    p.setBrush(QColor(c))
    p.drawRoundedRect(r, w * 0.10, w * 0.10)
    f = fuente_grande(h * 0.34) if fam == 'Inter' else QFont(fam)
    f.setPixelSize(max(6, int(h * 0.34)))
    f.setItalic(cursiva)
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor(t))
    p.drawText(r.adjusted(0, -h * 0.12, 0, -h * 0.12), Qt.AlignmentFlag.AlignCenter, 'Aa')
    for i, an in enumerate((0.62, 0.42)):
        b = QColor(t)
        b.setAlphaF(0.9 if i == 0 else 0.5)
        _palo(p, QRectF(-w * an / 2, h * (0.20 + i * 0.12), w * an, h * 0.055), b)
    p.restore()


def _edita(p, r, v, q, fondo, tinta):
    """El vídeo, montado: las piezas llegan volando a su sitio y al final estalla."""
    H, W = r.height(), r.width()
    h = H * 0.98
    w = h * 0.58
    c = QRectF(r.center().x() - w / 2, r.center().y() - h / 2, w, h)
    g = bota(tramo(v, 1.45, 0.4), 2.4)                     # el estallido final, por detrás
    if g > 0.01:
        p.setPen(QPen(QColor(_visible(q.ac2, fondo, '#FFFFFF')), max(3.0, H * 0.018), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for k in range(14):
            a = math.radians(k * 360 / 14 + 8)
            d = QPointF(math.cos(a), math.sin(a))
            p.drawLine(c.center() + d * h * (0.60 + 0.06 * g), c.center() + d * h * (0.60 + (0.20 if k % 2 else 0.13) * g))
    k = bota(tramo(v, 0.0, 0.4), 1.6)
    p.save()
    p.translate(c.center())
    z = (0.7 + 0.3 * k) * (1 + 0.05 * g)
    p.scale(z, z)
    p.rotate(-3 * g)
    p.translate(-c.center())
    video_que_se_monta(p, c, 0.15 + v * 1.75, q, '#FFFFFF')
    p.restore()
    tira = (('#FFFFFF', 0.30), (q.ac, 0.46), (q.ac2, 0.24), ('#7B3FE4', 0.38), ('#FFFFFF', 0.28), (q.ac, 0.34))    # la línea de tiempo que se llena a los lados
    for lado in (-1, 1):
        x = c.center().x() + lado * (w * 0.5 + W * 0.05)
        for i, (col, an) in enumerate(tira[:3] if lado < 0 else tira[3:]):
            s = sale(tramo(v, 0.25 + i * 0.13 + (0.06 if lado > 0 else 0), 0.45))
            ww = min(W * 0.26, h * 0.62) * (0.55 + an)
            y = c.y() + h * (0.30 + i * 0.17)
            xx = x if lado > 0 else x - ww
            xx += lado * W * 0.5 * (1 - s)
            p.setOpacity(s)
            _palo(p, QRectF(xx, y, ww, h * 0.09), _visible(col, fondo, '#FFFFFF'))
            p.setOpacity(1.0)
