# CineCaptions · By Cinema Productions
# 1_codigo/piel_ui.py — v6.14: lleva la Piel de la apariencia (pieles/) a los controles de Qt: estados suavizados, huecos para sus sombras y la letra que devuelve.
"""
piel_ui.py  (v6.14)
-------------------
El usuario (2026-12-24): «aún no cuadra la interfaz con el estilo escogido». Cada apariencia dibuja SUS piezas en pieles/<clave>.py (contrato: pieles/base.py) y aquí
se las pide cada control. Con las tres de siempre `vestido.PIEL` es None y nada de esto se usa.

    estado(w, …)                 el Estado de un control: encima, pulsado, foco y elegido llegan ya suavizados (un solo temporizador, que se para cuando nada se mueve)
    hueco(r, 'boton')            `r` menos lo que esa pieza se sale (sombra, canto, orejas): se mide una vez dibujándola
    boton · tarjeta · campo …    pintan el control entero
    superficie(p, r, …)          para las páginas que pintan a mano: una tarjeta o ficha dentro de su propio dibujo. Devuelve la Tinta
    Pintor                       pinta por fuera un marco, campo o botón cuyo aspecto venía de una hoja de estilos (vestir(widget, 'tarjeta'))
"""
import itertools
import math
import time
import weakref
from functools import lru_cache

from PySide6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QBitmap, QColor, QFontMetricsF, QImage, QPainter, QPen, QPicture, QPixmap, QRegion
from PySide6.QtWidgets import QAbstractButton, QAbstractScrollArea, QComboBox, QLineEdit, QPushButton, QStyle, QStyleOptionSlider, QVBoxLayout, QWidget

import apariencias as ap
import movimiento as mov
import vestido
from pieles.base import MARGEN, Estado, Tinta, guarda_imagenes
from pieles.recuerdo import anota
from vestido import PIEL

SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing
_T0 = time.perf_counter()
_CUENTA = itertools.count(1)
BLANCO = '#FFFFFF'


def ahora():
    return 0.0 if mov.quieto() else time.perf_counter() - _T0


# ======================================================================================================================== el estado, suavizado
class _Motor(QObject):
    """Un temporizador para todos los controles: solo corre mientras alguno cambia, tiene el ratón encima o lleva una pieza que se mueve sola."""
    TAU = {'encima': mov.ENCIMA / 3000.0, 'pulsado': 0.035, 'foco': mov.ENCIMA / 3000.0, 'elegido': mov.CAMBIA / 3000.0}

    def __init__(self):
        super().__init__()
        self._vivos = weakref.WeakSet()
        self._solas = weakref.WeakSet()
        self._reloj = None
        self._antes = 0.0

    def pedir(self, w):
        self._vivos.add(w)
        self._andar()

    def sola(self, w):
        self._solas.add(w)
        self._andar()

    def _andar(self):
        if self._reloj is None:
            self._reloj = QTimer()
            self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
            self._reloj.timeout.connect(self._tic)
        ms = 16 if self._vivos else 50
        if not self._reloj.isActive():
            self._antes = time.perf_counter()
            self._reloj.start(ms)
        elif self._reloj.interval() != ms:
            self._reloj.setInterval(ms)

    def _tic(self):
        t = time.perf_counter()
        dt, self._antes = min(0.05, t - self._antes), t
        for w in list(self._vivos):
            try:
                quieto = True
                for k, v in w._animo.items():
                    x, meta = v
                    if x != meta:
                        tau = self.TAU[k] * (1.0 if meta > x or k != 'pulsado' else 2.6)
                        x += (meta - x) * (1.0 - math.exp(-dt / tau))
                        v[0] = meta if abs(meta - x) < 0.012 else x
                        quieto = False
                if quieto:
                    self._vivos.discard(w)
                w.update()
            except (RuntimeError, AttributeError):
                self._vivos.discard(w)
        for w in list(self._solas):
            try:
                if w.isVisible() and not w.window().isMinimized():
                    w.update()
                else:
                    self._solas.discard(w)
            except RuntimeError:
                self._solas.discard(w)
        if not self._vivos and not self._solas:
            self._reloj.stop()
        elif not self._vivos:
            self._andar()


MOTOR = _Motor()


def semilla(w):
    s = getattr(w, '_semilla', None)
    if s is None:
        s = w._semilla = next(_CUENTA)
    return s


def estado(w, nivel=1, tipo='', activo=None, pieza='', **metas):
    """El Estado de `w` para su piel. `metas`: a dónde va cada valor (encima, pulsado, foco, elegido); lo que se dibuja lo sigue en unas centésimas."""
    a = getattr(w, '_animo', None)
    if a is None:                                                  # (la primera vez se pinta ya como está: una pestaña elegida no «se enciende» al abrir)
        a = w._animo = {k: [float(v), float(v)] if k == 'elegido' else [0.0, float(v)] for k, v in metas.items()}
    corre = False
    quieto = mov.quieto()
    for k, v in metas.items():
        v = float(v)
        par = a.setdefault(k, [v, v])
        par[1] = v
        if quieto or not w.isVisible():
            par[0] = v
        corre = corre or par[0] != v
    if corre:
        MOTOR.pedir(w)
    if pieza and not quieto and pieza in PIEL.MUEVE:
        MOTOR.sola(w)
    v = {k: a[k][0] for k in metas}
    return Estado(encima=v.get('encima', 0.0), pulsado=v.get('pulsado', 0.0), elegido=v.get('elegido', 0.0), foco=v.get('foco', 0.0),
                  activo=w.isEnabled() if activo is None else bool(activo), t=ahora(), semilla=semilla(w), nivel=nivel, tipo=tipo)


def nivel(w):
    """0 si va directamente sobre la página; 1 en un diálogo; 2 dentro de una tarjeta."""
    s = vestido.suelo(w)
    return 0 if s == 'fondo' else 1 if s == 'dialogo' else 2


# ======================================================================================================================== los huecos
_AIRES = {}


def _dibujada(pinta, w, h):
    """Lo que ocupa de verdad una pieza pintada en un hueco de w×h: (izquierda, arriba, derecha, abajo) que se sale."""
    im = QImage(w + 2 * MARGEN + 12, h + 2 * MARGEN + 12, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    m = MARGEN + 6
    p = QPainter(im)
    p.setRenderHints(SUAVE)
    try:
        pinta(p, QRectF(m, m, w, h))
    finally:
        p.end()
    b = QRegion(QBitmap.fromImage(im.createAlphaMask())).boundingRect()
    return max(0, m - b.left()), max(0, m - b.top()), max(0, b.right() + 1 - m - w), max(0, b.bottom() + 1 - m - h)


def aire(pieza):
    """Cuánto se sale esa pieza por cada lado, en su peor estado (con el ratón, pulsada o elegida)."""
    if pieza not in _AIRES:
        f = {'boton': lambda p, r, e: [PIEL.boton(p, r, _con(e, tipo=t)) for t in ('primario', 'neutro')], 'tarjeta2': lambda p, r, e: PIEL.tarjeta(p, r, _con(e, nivel=2)),
             'riel': PIEL.riel}.get(pieza) or getattr(PIEL, pieza)
        w, h = {'tarjeta': (300, 180), 'tarjeta2': (240, 90), 'dialogo': (420, 300), 'boton': (150, 42), 'chip': (90, 30), 'campo': (200, 42), 'isla': (320, 50), 'interruptor': (42, 24),
                'casilla': (18, 18), 'redonda': (18, 18), 'cuadro_icono': (38, 38), 'isla_activa': (110, 38), 'riel': (240, 36), 'opcion': (180, 34), 'marco_video': (220, 380)}.get(pieza, (160, 40))
        sale = [0, 0, 0, 0]
        for e in (Estado(), Estado(encima=1.0), Estado(pulsado=1.0, encima=1.0), Estado(elegido=1.0), Estado(elegido=1.0, encima=1.0)) + ((Estado(foco=1.0),) if pieza == 'campo' else ()):
            try:
                sale = [max(a, b) for a, b in zip(sale, _dibujada(lambda p, r: f(p, r, e), w, h))]
            except Exception:
                pass
        _AIRES[pieza] = tuple(min(MARGEN, x) for x in sale)
    return _AIRES[pieza]


def _con(e, **k):
    return Estado(**{**e.__dict__, **k})


def hueco(r, pieza):
    """El rectángulo `r` de un control menos lo que la pieza se sale de su sitio. En los controles bajos, lo justo para que siga cabiendo la letra."""
    i, a, d, b = aire(pieza)
    tope = max(1.0, r.height() * (0.17 if r.height() < 60 else 0.5))
    k = min(1.0, tope / max(1.0, a + b))
    return QRectF(r).adjusted(min(i, r.width() * 0.1), a * k, -min(d, r.width() * 0.1), -b * k)


# ======================================================================================================================== los controles
def _pintor(w):
    p = QPainter(w)
    p.setRenderHints(SUAVE)
    return p


def _tenido(pm, color):
    otro = QPixmap(pm)
    q = QPainter(otro)
    q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    q.fillRect(QRectF(0, 0, pm.width() / pm.devicePixelRatio(), pm.height() / pm.devicePixelRatio()), QColor(color))
    q.end()
    return otro


TIPOS = {'primario': 'primario', 'exito': 'exito', 'peligro': 'peligro', 'peligro_fuerte': 'peligro', 'cancelar_go': 'peligro', 'fantasma': 'fantasma'}


def boton(b, tipo=None):
    """Un botón entero (qt_kit.Boton, o cualquier QAbstractButton con texto e icono)."""
    t = TIPOS.get(tipo if tipo is not None else (b.property('tipo') or ''), 'neutro')
    n = nivel(b)
    marcado = b.isCheckable() and b.isChecked()
    e = estado(b, nivel=n, tipo=t, pieza='boton', encima=b.isEnabled() and b.underMouse(), pulsado=b.isDown(), elegido=marcado, foco=b.hasFocus() and _por_teclado(b))
    p = _pintor(b)
    r = hueco(QRectF(b.rect()), 'boton') if t != 'fantasma' else QRectF(b.rect())
    tinta = PIEL.boton(p, r, e) or Tinta(PIEL.texto)
    letra = QColor(tinta.color)
    if t == 'fantasma':                                           # (sin cara propia: la letra que pida lo que tenga debajo)
        modo = vestido.modo_letra(b)
        letra = vestido.en_modo('#C9D6EC', modo) if modo else letra
    _contenido(p, b, r.translated(tinta.dx, tinta.dy), letra, e)
    p.end()


def _por_teclado(w):
    return bool(getattr(w, '_foco_teclado', False))


def _contenido(p, b, r, letra, e, aire_x=10.0):
    """El icono y el texto de un botón, juntos y centrados en `r`. Si no cabe, un punto menos de letra."""
    texto = b.text()
    f = b.font()
    limpio = texto.replace('&&', '&')
    ancho = QFontMetricsF(f).horizontalAdvance(limpio) if texto else 0.0
    ic = b.icon()
    lado = b.iconSize() if not ic.isNull() else QSize(0, 0)
    sep = 8.0 if texto and lado.width() else 0.0
    cabe = max(8.0, r.width() - max(2.0 * PIEL.AIRE_TEXTO, aire_x if r.height() >= 26 else 4.0))
    if ancho > 0 and ancho + lado.width() + sep > cabe:
        f.setPixelSize(max(9, int(f.pixelSize() * max(0.76, (cabe - lado.width() - sep) / ancho))))
        ancho = QFontMetricsF(f).horizontalAdvance(limpio)
    p.setFont(f)
    x = r.center().x() - (ancho + lado.width() + sep) / 2.0
    if lado.width():
        pm = ic.pixmap(lado, p.device().devicePixelRatioF())
        if not pm.isNull() and ic.cacheKey() in vestido.ICONOS_LINEA:
            pm = _tenido(pm, letra)
        p.setOpacity(1.0 if e.activo else 0.6)
        p.drawPixmap(QRectF(x, r.center().y() - lado.height() / 2.0, lado.width(), lado.height()), pm, QRectF(pm.rect()))
        p.setOpacity(1.0)
        x += lado.width() + sep
    if texto:
        p.setPen(letra)
        p.drawText(QRectF(x, r.top(), ancho + 4, r.height()), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextHideMnemonic), texto)


def tarjeta(t):
    """Una qt_kit.Tarjeta."""
    if getattr(t, 'TRANSPARENTE', False):                                  # (solo agrupa: lo que lleva va suelto sobre la página)
        return
    n = 1 if vestido.suelo(t) == 'fondo' else 2
    e = estado(t, nivel=n, activo=not t.property('apagada'), pieza='tarjeta', encima=t._clicable and t.underMouse() and t.isEnabled(), elegido=bool(t.property('elegida')))
    p = _pintor(t)
    r = hueco(QRectF(t.rect()), 'tarjeta' if n == 1 else 'tarjeta2')
    PIEL.tarjeta(p, r, e)
    p.end()


def campo(w, p=None, r=None):
    """El fondo de un campo de texto o de un desplegable. Devuelve la Tinta."""
    propio = p is None
    p = p or _pintor(w)
    e = estado(w, nivel=nivel(w), pieza='campo', encima=w.isEnabled() and w.underMouse(), foco=w.hasFocus())
    tinta = PIEL.campo(p, hueco(QRectF(w.rect()) if r is None else r, 'campo'), e) or Tinta(PIEL.texto)
    if propio:
        p.end()
    return tinta


def desplegable(c):
    """Un QComboBox cerrado: el campo, su texto y la flecha."""
    p = _pintor(c)
    r = hueco(QRectF(c.rect()), 'campo')
    tinta = campo(c, p)
    color = QColor(tinta.color)
    if not c.isEnabled():
        color.setAlphaF(0.55)
    if not c.isEditable():
        p.setFont(c.font())
        p.setPen(color)
        t = QFontMetricsF(c.font()).elidedText(c.currentText(), Qt.TextElideMode.ElideRight, r.width() - 40)
        p.drawText(r.adjusted(12 + tinta.dx, tinta.dy, -26, tinta.dy), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), t)
    x, y = r.right() - 15.0, r.center().y() + tinta.dy
    p.setPen(QPen(color, 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline([QPointF(x - 4, y - 2), QPointF(x, y + 2.4), QPointF(x + 4, y - 2)])
    p.end()


def marca(b, redonda=False):
    """Una casilla (o redonda) con su texto."""
    p = _pintor(b)
    h = b.height()
    lado = 18.0
    e = estado(b, nivel=nivel(b), pieza='casilla', encima=b.isEnabled() and b.underMouse(), pulsado=b.isDown(), elegido=b.isChecked())
    r = QRectF(3.0, (h - lado) / 2.0, lado, lado)
    if not e.activo:
        p.setOpacity(0.5)
    lleno = getattr(getattr(b, '_res', None), 'x', None)
    p.save()
    if lleno is not None and not mov.quieto():
        e.elegido = max(0.0, min(1.0, lleno))
        k = 1.0 + max(0.0, lleno - 1.0) * 1.4 - 0.10 * e.pulsado             # (se llena, se pasa un poco y encaja)
        p.translate(r.center())
        p.scale(k, k)
        p.translate(-r.center())
    (PIEL.redonda if redonda else PIEL.casilla)(p, r, e)
    p.restore()
    p.setOpacity(1.0)
    p.setFont(b.font())
    p.setPen(QColor(tinta_de(b, '#E8F1FF' if e.activo else '#5A6B87')))
    p.drawText(QRectF(r.right() + 9, 0, b.width() - r.right() - 9, h), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextHideMnemonic), b.text())
    p.end()


def interruptor(w, pos, texto):
    p = _pintor(w)
    e = estado(w, nivel=nivel(w), encima=w.isEnabled() and w.underMouse(), pulsado=w.isDown())
    e.elegido = pos
    r = QRectF(1.0, (w.height() - 22) / 2.0, 40.0, 22.0)
    v = min(1.0, abs(getattr(getattr(w, '_res', None), 'v', 0.0)) * 0.09)            # (la física: se estira hacia donde corre y, al llegar, encaja)
    if v > 0.02 and not mov.quieto():
        ancla = r.left() + 11 if pos > 0.5 else r.right() - 11
        p.translate(ancla, r.center().y())
        p.scale(1.0 + 0.07 * v, 1.0 - 0.09 * v)
        p.translate(-ancla, -r.center().y())
    if not e.activo:
        p.setOpacity(0.5)
    PIEL.interruptor(p, hueco(r, 'interruptor') if w.height() <= 24 else r, e)
    p.setOpacity(1.0)
    p.resetTransform()
    if texto:
        p.setFont(w.font())
        p.setPen(QColor(tinta_de(w, w._color if e.activo else '#5A6B87')))
        p.drawText(QRectF(r.right() + 12, 0, w.width() - r.right() - 12, w.height()), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), texto)
    p.end()


def deslizador(s):
    """Un QSlider horizontal."""
    p = _pintor(s)
    e = estado(s, nivel=nivel(s), pieza='deslizador', encima=s.isEnabled() and s.underMouse(), pulsado=s.isSliderDown())
    if not e.activo:
        p.setOpacity(0.5)
    n = max(1, s.maximum() - s.minimum())
    PIEL.deslizador(p, QRectF(s.rect()).adjusted(9, 0, -9, 0), e, (s.sliderPosition() - s.minimum()) / n)
    p.end()


def selector(w, valores, rect, sel, elegido, encima):
    """Un selector de opciones seguidas: el riel, la elegida (en `sel`, que se desliza) y los textos. `rect(i)` = el hueco de cada una."""
    p = _pintor(w)
    e = estado(w, nivel=nivel(w), pieza='isla_activa')
    fuera = PIEL.riel(p, hueco(QRectF(w.rect()), 'riel'), e) or Tinta(PIEL.texto2)
    dentro = fuera
    if elegido >= 0:
        if not mov.quieto() and hasattr(w, '_res'):
            import opciones_ui
            sel = opciones_ui.estirada(sel, w._res.v * 1.5)
        dentro = PIEL.isla_activa(p, sel, Estado(elegido=1.0, activo=e.activo, t=e.t, semilla=e.semilla, nivel=2)) or fuera
    p.setFont(w.font())
    for i, v in enumerate(valores):
        t = dentro if i == elegido else fuera
        c = QColor(t.color)
        if i == encima and i != elegido:
            c = QColor(PIEL.texto)
        if not e.activo:
            c.setAlphaF(0.5)
        p.setPen(c)
        p.drawText(rect(i).translated(t.dx if i == elegido else 0, t.dy if i == elegido else 0), int(Qt.AlignmentFlag.AlignCenter), v)
    p.end()


def ficha(w, texto, color, comando, punto=None, estrella=None, lleno=False):
    """Un qt_kit.Chip: la ficha de la piel con su punto y su texto. El color propio (un rol, un estado) se queda en el punto y en la letra si se lee."""
    p = _pintor(w)
    e = estado(w, nivel=nivel(w), pieza='chip', encima=bool(comando) and w.isEnabled() and w.underMouse(), pulsado=w.isDown(), elegido=1.0 if lleno else 0.0)
    r = hueco(QRectF(w.rect()), 'chip')
    tinta = PIEL.chip(p, r, e) or Tinta(PIEL.texto)
    r = r.translated(tinta.dx, tinta.dy)
    x = r.x() + 12.0
    if estrella:
        p.setPen(QColor(estrella))
        p.setFont(w.font())
        p.drawText(QRectF(x - 2, r.y(), 16, r.height()), int(Qt.AlignmentFlag.AlignVCenter), '★')
        x += 16
    if punto is not None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(punto))
        p.drawEllipse(QRectF(x, r.center().y() - 4, 8, 8))
        x += 14
    c = QColor(tinta.color)
    if not e.activo:
        c.setAlphaF(0.55)
    p.setPen(c)
    f = w.font()
    p.setFont(f)
    p.drawText(QRectF(x, r.y(), r.right() - x - 4, r.height()), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), texto)
    p.end()


ABRE_MENU = 0.42


def menu(m):
    """Un QMenu de qt_kit: su panel y una pieza `opcion` por entrada. Al abrirse, el panel y cada fila entran a su manera (pieles/vida.py: abre, fila)."""
    p = _pintor(m)
    u = 1.0
    if not mov.quieto():
        t0 = getattr(m, '_abierto_en', None)
        u = 1.0 if t0 is None else min(1.0, (ahora() - t0) / ABRE_MENU)
    r = hueco(QRectF(m.rect()), 'dialogo')
    e = Estado(t=ahora(), semilla=semilla(m), nivel=1)
    p.save()
    if u < 1.0:
        PIEL.abre(p, r, u)
    PIEL.dialogo(p, r, e)                                               # (es una ventanita: la misma pieza, así su letra es la del panel)
    activa, filas = m.activeAction(), m.actions()
    for i, a in enumerate(filas):
        g = QRectF(m.actionGeometry(a))
        p.save()
        if u < 1.0:
            _entra(p, g, i, len(filas), u)
        if a.isSeparator():
            PIEL.separador(p, QRectF(g.x() + 14, g.center().y() - 1, g.width() - 28, 3))
        else:
            e = Estado(encima=1.0 if a is activa and a.isEnabled() else 0.0, elegido=1.0 if a.isCheckable() and a.isChecked() else 0.0, activo=a.isEnabled(), t=ahora(), semilla=i, nivel=2)
            _fila_menu(p, g.adjusted(8, 2, -8, -2), e, a.text().replace('&&', '&'), m.font(), a)
        p.restore()
    p.restore()
    p.end()


def _entra(p, g, i, n, u):
    dx, dy, op, giro = PIEL.fila(i, n, u)
    p.setOpacity(p.opacity() * max(0.0, min(1.0, op)))
    p.translate(g.center() + QPointF(dx, dy))
    p.rotate(giro)
    p.translate(-g.center())


def _fila_menu(p, r, e, texto, fuente_, accion=None):
    tinta = PIEL.opcion(p, r, e) or Tinta(PIEL.texto)
    c = QColor(tinta.color)
    if not e.activo:
        c.setAlphaF(0.5)
    p.setFont(fuente_)
    dibujo = 0.0
    if hasattr(accion, '_latido'):                                       # (la opción lleva su dibujo: opciones_ui.en_menu)
        import opciones_ui
        dibujo = opciones_ui.pintar_accion(p, accion, r.adjusted(9 + tinta.dx, tinta.dy, 0, tinta.dy), c, e.elegido > 0.5)
    p.setPen(c)
    p.drawText(r.adjusted(14 + dibujo + tinta.dx, tinta.dy, -8, tinta.dy), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), texto)


def menu_en(p, r, textos, elegida, u):
    """Un menú pintado en `r` a medio abrir (para las pruebas y las láminas)."""
    from qt_kit import fuente
    p.save()
    if u < 1.0:
        PIEL.abre(p, r, u)
    PIEL.dialogo(p, r, Estado(nivel=1))
    al = (r.height() - 16) / len(textos)
    for i, t in enumerate(textos):
        g = QRectF(r.x(), r.y() + 8 + i * al, r.width(), al)
        p.save()
        if u < 1.0:
            _entra(p, g, i, len(textos), u)
        _fila_menu(p, g.adjusted(8, 2, -8, -2), Estado(elegido=float(i == elegida), semilla=i, nivel=2), t, fuente(13))
        p.restore()
    p.restore()


def barra(w, r, v, indeterminada=False):
    p = _pintor(w)
    if indeterminada:
        PIEL.cargando(p, QRectF(w.rect()), Estado(t=ahora(), semilla=semilla(w), nivel=nivel(w)), None)
    else:
        PIEL.barra(p, r, max(0.0, min(1.0, v)))
    p.end()


def separador(w, vertical=False):
    p = _pintor(w)
    if vertical:
        p.translate(w.width(), 0)
        p.rotate(90)
        PIEL.separador(p, QRectF(0, 0, w.height(), w.width()))
    else:
        PIEL.separador(p, QRectF(w.rect()))
    p.end()


# ---------------------------------------------------------------------------------------------------------------- para las páginas que pintan a mano
def superficie(p, r, w=None, n=2, encima=0.0, elegido=0.0, activo=True, s=None, pieza='tarjeta', tipo=''):
    """Una tarjeta, ficha, botón… dentro de un dibujo propio (`r` ya es el hueco del que no se puede salir). Devuelve la Tinta."""
    p.save()
    e = Estado(encima=float(encima), elegido=float(elegido), activo=bool(activo), t=ahora(), semilla=s if s is not None else semilla(w) if w is not None else 0, nivel=n, tipo=tipo)
    t = getattr(PIEL, pieza)(p, hueco(QRectF(r), pieza if pieza != 'tarjeta' or n < 2 else 'tarjeta2'), e)
    p.restore()
    return t or Tinta(PIEL.texto)


def dibujar_boton(p, r, tipo='neutro', encima=0.0, pulsado=0.0, elegido=0.0, activo=True, s=0, n=2):
    p.save()
    t = PIEL.boton(p, hueco(QRectF(r), 'boton'), Estado(encima=float(encima), pulsado=float(pulsado), elegido=float(elegido), activo=bool(activo), t=ahora(), semilla=s, nivel=n, tipo=tipo))
    p.restore()
    return t or Tinta(PIEL.texto)


@lru_cache(maxsize=None)
def se_mueve(pieza):
    """¿Cambia esa pieza sola con e.t? Se mira dibujándola en pequeño en dos momentos: así una que está quieta no se repinta nunca."""
    if pieza in PIEL.MUEVE:
        return True
    r, fotos = QRectF(40, 40, 160, 160), []
    from qt_kit import fuente
    for t in (0.0, 0.83, 2.1):
        im = QImage(240, 240, QImage.Format.Format_ARGB32_Premultiplied)
        im.fill(Qt.GlobalColor.transparent)
        p = QPainter(im)
        p.setRenderHints(SUAVE)
        e = Estado(t=t, nivel=0)
        PIEL.cupula(p, r, e, ['A'], fuente(30)) if pieza == 'cupula' else PIEL.titulo(p, r, 'A', fuente(60), e) if pieza == 'titulo' else getattr(PIEL, pieza)(p, r, e)
        p.end()
        fotos.append(im)
    return any(f != fotos[0] for f in fotos[1:])


def recorte(r):
    """La forma con que se recorta un vídeo o un póster dentro de `r` (que incluye el sitio de su marco)."""
    return PIEL.recorte_video(hueco(QRectF(r), 'marco_video'))


def marco(p, r, elegido=0.0, encima=0.0, s=0):
    """El marco de un vídeo o un póster ya pintado (sin recorte puesto)."""
    p.save()
    p.setOpacity(1.0)
    PIEL.marco_video(p, hueco(QRectF(r), 'marco_video'), Estado(elegido=float(elegido), encima=float(encima), t=ahora(), semilla=s, nivel=2))
    p.restore()


@guarda_imagenes(48)
@anota
def marco_hecho(w, h, elegido, encima, s, dpr):
    """El marco ya pintado en una imagen: para dibujarlo girado o en perspectiva (el carrusel), donde los recortes de la piel no valen, y sin repetir su coste."""
    im = QImage(max(1, math.ceil(w * dpr)), max(1, math.ceil(h * dpr)), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHints(SUAVE)
    marco(p, QRectF(0, 0, w, h), elegido, encima, s)
    p.end()
    return im


def tinta_de(w, c):
    """El color de letra `c` (el de siempre, pensado para la tarjeta oscura) según lo que `w` tenga debajo."""
    return vestido.tinta(w, c)


def tinta_de_superficie(w):
    """El color de letra que pide la tarjeta `w`, sin pintarla (se le pregunta a la piel dibujando en un QPicture: no gasta píxeles)."""
    clave = (w.width(), w.height(), bool(w.property('elegida')))
    guardada = getattr(w, '_tinta_piel', None)
    if guardada is None or guardada[0] != clave:
        n = 1 if vestido.suelo(w) == 'fondo' or w.isWindow() else 2
        t = None
        try:
            hoja = QPicture()
            p = QPainter(hoja)
            pieza = w.property('pieza')                                     # (una barra que es la pieza `isla`…)
            t = getattr(PIEL, pieza)(p, QRectF(w.rect()), Estado(nivel=0)) if pieza else PIEL.tarjeta(p, hueco(QRectF(w.rect()), 'tarjeta' if n == 1 else 'tarjeta2'), Estado(elegido=float(clave[2]), semilla=semilla(w), nivel=n))
            p.end()
        except Exception:
            pass
        guardada = w._tinta_piel = (clave, QColor(t.color).name() if t is not None else None)
    return guardada[1]


def _dentro(it):
    """Los widgets de un trozo de una composición (un widget, o una fila)."""
    if it is None:
        return []
    if it.widget() is not None:
        return [it.widget()]
    l = it.layout()
    return [w for k in range(l.count()) for w in _dentro(l.itemAt(k))] if l is not None else []


def _titulo_de(ws):
    """El rótulo de arriba de una ventana, si lo tiene."""
    from qt_kit import Etiqueta
    rotulos = [x for w in ws for x in ([w] if isinstance(w, Etiqueta) else w.findChildren(Etiqueta)) if x.text() and (x.font().pixelSize() >= 17 or x.font().weight() >= 600)]
    return max(rotulos, key=lambda x: x.font().pixelSize(), default=None)


def escenario_de(d):
    """v6.14 («Escenario»): una ventana suelta es una página pequeña: el título, gigante, y los botones de abajo van sobre el fondo de la apariencia; en medio, UNA hoja
    con lo demás. Se decide al enseñarla por primera vez, mirando su composición (primera fila con título, última fila con botones)."""
    if hasattr(d, '_escena'):
        return
    d._escena = None
    l = d.layout()
    if not isinstance(l, QVBoxLayout) or l.count() < 2:
        return
    cosas = [k for k in range(l.count()) if any(not w.isHidden() for w in _dentro(l.itemAt(k)))]
    if len(cosas) < 2:
        return
    from qt_kit import Etiqueta
    arriba = _dentro(l.itemAt(cosas[0]))
    t = _titulo_de(arriba)
    crece = 0
    if t is None:
        if d.width() < 380 or d.height() < 320 or not d.windowTitle():
            return
        t = Etiqueta(d.windowTitle(), 20, peso='extra', color='#FFFFFF')       # (sin rótulo dentro: el de la ventana)
        l.insertWidget(0, t)
        t.show()
        arriba, crece, cosas = [t], 30, [0] + [k + 1 for k in cosas]
    from qt_kit import fuente
    grande = fuente(40, peso='extra')                                        # (la letra de los títulos de la apariencia, aunque el rótulo de siempre fuera pequeño)
    otros = sum(w.sizeHint().width() + 8 for w in arriba if w is not t and not w.isHidden())
    if any(w.isAncestorOf(t) for w in arriba):                           # (la fila lo lleva dentro: lo que ocupan los demás)
        otros -= t.sizeHint().width()
    ancho = d.width() - l.contentsMargins().left() - l.contentsMargins().right() - max(0, otros) - 14
    grande.setPixelSize(max(t.font().pixelSize(), min(46, round(d.width() * 0.075))))
    while grande.pixelSize() > t.font().pixelSize() and QFontMetricsF(grande).horizontalAdvance(t.text()) > ancho:
        grande.setPixelSize(grande.pixelSize() - 1)
    crece += round((grande.pixelSize() - t.font().pixelSize()) * 1.25)
    t.setFont(grande)
    t.setMinimumHeight(round(grande.pixelSize() * 1.24))
    abajo = _dentro(l.itemAt(cosas[-1])) if len(cosas) > 2 else []
    if not any(isinstance(x, QPushButton) for w in abajo for x in [w] + w.findChildren(QPushButton)) or any(w.height() > 110 and w.isVisible() for w in abajo):
        abajo = []
    for w in arriba + abajo:
        w.setProperty('fondo_de_pagina', True)
        for x in ([w] if isinstance(w, Etiqueta) else w.findChildren(Etiqueta)):
            x.mirar_suelo()
    ultima = cosas[-1]
    if abajo:
        l.insertSpacing(ultima, 12)
        ultima += 1
    l.insertSpacing(cosas[0] + 1, 14)                                       # (aire entre el borde de la hoja y lo primero que lleva)
    d._escena = cosas[0], ultima + 1 if abajo else None
    crece += 26 if abajo else 14
    if crece:
        alto = d.height() + crece + 8
        if d.minimumHeight() == d.maximumHeight():
            d.setFixedHeight(alto)
        else:
            d.resize(d.width(), alto)


def dialogo(d):
    """El fondo de una ventana suelta: el de la página, y encima la hoja (pieza `dialogo` de la piel)."""
    import fondos_apariencia
    p = _pintor(d)
    p.drawImage(QPointF(0, 0), fondos_apariencia.lienzo_dialogo(d.width(), d.height(), d.devicePixelRatioF()))
    r = QRectF(d.rect()).adjusted(6, 6, -6, -6)
    par = getattr(d, '_escena', None)
    if par is not None:
        l = d.layout()
        m = l.contentsMargins()
        a, b = l.itemAt(par[0]).geometry(), l.itemAt(par[1]).geometry() if par[1] is not None else None
        x = max(4.0, min(m.left(), m.right()) - 20.0)
        r = QRectF(x, a.bottom() + 5.0, d.width() - 2 * x, 10)
        r.setBottom(b.top() - 6.0 if b is not None else d.height() - 8.0)
    if r != getattr(d, '_hoja_en', None):                                    # v6.15: la hoja ha cambiado de sitio y quizá solo se repinta un trozo: entera, o queda la de antes a medias
        d._hoja_en = r
        d.update()
    if r.height() > 30:
        PIEL.dialogo(p, hueco(r, 'dialogo'), Estado(t=ahora(), semilla=semilla(d), nivel=1))
    p.end()


# ======================================================================================================================== lo que venía de una hoja de estilos
class Pintor(QObject):
    """Pinta por fuera un marco, un campo o un botón que no es de qt_kit: su Paint se cambia por la pieza (y, en los campos, sigue con el texto de Qt)."""

    def eventFilter(self, o, ev):
        t = ev.type()
        if t == QEvent.Type.Paint:
            pieza = o.property('piel')
            try:
                if pieza == 'boton':
                    boton(o, o.property('piel_tipo') or 'neutro')
                    return True
                if pieza == 'desplegable':
                    desplegable(o)
                    return True
                if pieza == 'campo':
                    campo(o)
                    return not isinstance(o, QLineEdit)                       # (el QLineEdit pinta después su letra, sin fondo)
                if pieza == 'nada':
                    return True
                p = _pintor(o)
                if pieza == 'dialogo':
                    r, e = hueco(QRectF(o.rect()), 'dialogo'), Estado(t=ahora(), semilla=semilla(o), nivel=1)
                    PIEL.dialogo(p, r, e)
                    p.end()
                    return True
                n = 1 if vestido.suelo(o) == 'fondo' or o.isWindow() else 2
                e = estado(o, nivel=n, encima=bool(o.property('clicable')) and o.underMouse(), elegido=bool(o.property('elegida')))
                PIEL.tarjeta(p, hueco(QRectF(o.rect()), 'tarjeta' if n == 1 else 'tarjeta2'), e)
                p.end()
                return True
            except RuntimeError:
                return False
        elif t in (QEvent.Type.Enter, QEvent.Type.Leave, QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            o.update()
        return False


PINTOR = Pintor()


def vestir(w, pieza, tipo=''):
    """`w` se pinta con esa pieza ('tarjeta', 'campo', 'boton', 'desplegable') en vez de con su hoja de estilos."""
    if w.property('piel') is None:
        w.installEventFilter(PINTOR)
    w.setProperty('piel', pieza)
    if tipo:
        w.setProperty('piel_tipo', tipo)
