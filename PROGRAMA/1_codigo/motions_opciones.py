# CineCaptions · By Cinema Productions
# 1_codigo/motions_opciones.py — la biblioteca: un dibujo animado por opción del programa, que enseña lo que esa opción HACE en el video.
"""
motions_opciones.py  (v6.14)
----------------------------
Pedido (2026-12-24): «agrega más motion graphics a todo y a todas las opciones y páginas» y «en vez de texto motion graphics; menos texto es mejor».

Cada opción es una función pura del tiempo en un lienzo de 48 × 48 con el 0,0 en el centro: `f(p, u, q)`, con u = segundos dentro de su `ciclo` y q = los colores.
Reglas: el último instante es igual que el primero (se repite sin salto) y en `quieto` está el cuadro que mejor la explica (el que se ve en reposo).
Se leen igual en todas: marco vertical = el video · silueta = tú · barras = palabras · acento = lo que cambia.

    dibujar(p, clave, rect, t, q=None, a=1.0)      el dibujo encajado en `rect` (a 28 px o a 200)
    dibujar_quieto(p, clave, rect, q=None, a=1.0)  su cuadro de reposo, ya pintado (un pixmap por tamaño y colores)
    ciclo(clave) · quieto(clave) · CLAVES          sus tiempos y la lista entera
    paleta(widget=None)                            los colores de la apariencia en uso (y los del fondo de la página, si el widget va directamente en él)
    de_un_color(color, hueco=None)                 todo en un color: la isla de navegación, lo que va sobre el botón principal
    con_color(q, color) · de_ese_color(q, color)   la misma paleta con otro color principal (los pinceles del Corrector) · con ese en los tres sitios

Los widgets que las mueven (un solo reloj) están en opciones_ui.py. Sin textos que traducir.
"""
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap

import apariencias as ap
import borde_suave
import movimiento as mov
import vestido

LADO = 48.0
_TODOS = {}                              # clave → (función, ciclo, quieto)
_COLORES = {}
_NADA, _REDONDA, _UNION, _SOLIDA = Qt.PenStyle.NoPen, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin, Qt.PenStyle.SolidLine
_HUECO = Qt.BrushStyle.NoBrush
sale, suave, bota, caida, aplasta = mov.sale, mov.suave, mov.bota, mov.caida, mov.aplasta


def _m(clave, ciclo_, quieto_):
    def guarda(f):
        _TODOS[clave] = (f, float(ciclo_), float(quieto_))
        return f
    return guarda


# ------------------------------------------------------------------------------------------------------------------------------ los colores
class Paleta:
    """a acento · b segundo acento · d tercero · c lo neutro claro · g la silueta (opaca) · f dentro del marco · o tinta sobre el acento · bien · mal
    n tinta sobre lo neutro · p el panel de detrás (los cortes entre dos piezas): el panel puede ser claro, y entonces lo neutro es oscuro"""
    __slots__ = ('a', 'b', 'd', 'c', 'g', 'f', 'o', 'bien', 'mal', 'uno', 'plano', 'n', 'p', 'firma')

    def __init__(self, a, b, d, c, g, f, o, bien, mal, uno=False, plano=False, n=None, p=None):
        self.a, self.b, self.d, self.c, self.g, self.f, self.o, self.bien, self.mal, self.uno, self.plano = a, b, d, c, g, f, o, bien, mal, uno, plano
        self.n, self.p = n or o, p or o
        self.firma = (a, b, d, c, g, f, o, bien, mal, uno, self.n, self.p)


def _hex(c):
    return QColor(c).name().upper()


@lru_cache(maxsize=8)
def _de_la_casa(acento):
    return Paleta(acento, '#FFD166', '#FF8AD8', '#EAF2FF', '#7F8FAE', '#101C33', '#08131F', '#5CF2A8', '#FF6B6B', p='#0D1627')


def piel():
    """La piel de la apariencia en uso (pieles/), o None: con las clásicas, o mientras una apariencia no tenga la suya."""
    if vestido.AP is None:
        return None
    try:
        import pieles
        return pieles.piel()
    except ImportError:
        return None


@lru_cache(maxsize=4)
def _vestida(fondo):
    A, blanco = vestido.AP, '#FFFFFF'
    if fondo:                                                                 # directamente sobre el fondo de la página (que puede ser amarillo)
        t = vestido.tinta_fondo
        return Paleta(_hex(t(A.acento)), _hex(t(A.acento2)), _hex(t(ap.mezcla(A.acento, A.acento2, 0.5))), A.sobre_fondo, ap.mezcla(A.sobre_fondo, A.fondo[0], 0.35),
                      A.panel, A.fondo[0], _hex(t(A.bien)), _hex(t('#E0313F')), plano=A.plano)
    s = piel()
    if s is not None:                                                         # la piel manda: su panel puede ser papel, crema o blanco
        panel, texto = _hex(s.panel), _hex(s.texto)
        claro = ap.luz(panel) > 0.35
        a, b = (c if ap.contraste(c, panel) >= 2.2 else ap.legible(c, panel, 2.6) for c in (_hex(A.acento), _hex(A.acento2)))
        d = ap.mezcla(a, b, 0.5) if ap.contraste(ap.mezcla(a, b, 0.5), panel) >= 2.0 else ap.legible(ap.mezcla(a, b, 0.5), panel, 2.4)
        oscuro = ap.mezcla(texto if claro else panel, '#000000', 0.45)
        o = max((oscuro, '#FFFFFF'), key=lambda c: min(ap.contraste(c, x) for x in (a, b, d)))
        return Paleta(a, b, d, texto, ap.mezcla(panel, texto, 0.55), _hex(s.panel2) if claro else ap.mezcla(panel, '#000000', 0.30), o,
                      ap.legible(_hex(A.bien), panel, 2.4), ap.legible('#E5484D', panel, 2.6), plano=A.plano, n=panel, p=panel)
    c = ap.mezcla(A.panel, blanco, 0.93)
    a = A.acento if ap.contraste(A.acento, A.panel) >= 2.6 else ap.legible(A.acento, A.panel, 3.0)      # (son formas, no letra: el acento de verdad)
    return Paleta(a, A.acento2, vestido.motion('#FF8AD8'), c, ap.mezcla(A.panel, blanco, 0.50), ap.mezcla(A.panel, '#000000', 0.30),
                  ap.mezcla(A.panel, '#000000', 0.45), A.bien, '#FF6B6B', plano=A.plano, p=A.panel)


def paleta(widget=None):
    if vestido.AP is None:
        try:
            import qt_kit
            return _de_la_casa(_hex(qt_kit.ACCENT_CLARO))
        except Exception:
            return _de_la_casa('#5CF2A8')
    return _vestida(bool(widget is not None and vestido.en_fondo(widget)))


def segun_tinta(tinta):
    """Los colores de un dibujo encima de una pieza de la piel, por la tinta que ella devuelve: si esa tinta también se lee sobre el panel, la pieza es del color del
    panel y van todos; si no, es una pieza de color liso (o un fotograma negro) y el dibujo va entero en su tinta."""
    q = paleta()
    if tinta is None:
        return q
    t = _hex(tinta)
    return q if ap.contraste(t, q.p) >= 2.2 else de_un_color(t, '#101010' if ap.luz(t) > 0.4 else '#FFFFFF')


@lru_cache(maxsize=2)
def _de_cartel(lleno):
    """Los colores de los grandes (carteles.py): los de la apariencia tal cual, sin rebajarlos para que se lean sobre el panel: un cartel trae su fondo (`lleno`:
    entonces la escena es oscura y lo neutro, claro) y lo que flota lleva su sombra."""
    q = _vestida(False)
    A = vestido.AP
    a, b = _hex(A.acento), _hex(A.acento2)
    d = next((c for c in (_hex(A.bien or A.acento), ap.mezcla(a, b, 0.5)) if min(ap.contraste(c, x) for x in (a, b)) > 1.12), ap.mezcla(a, '#FFFFFF', 0.45))
    if not lleno:
        a, b, d = (c if ap.contraste(c, q.p) >= 1.25 else ap.legible(c, q.p, 1.6) for c in (a, b, d))
        return Paleta(a, b, d, q.c, q.g, q.f, q.o, q.bien, q.mal, plano=q.plano, n=q.n, p=q.p)
    noche = q.p if ap.luz(q.p) < 0.06 else ap.mezcla(q.c if ap.luz(q.c) < 0.2 else a, '#000000', 0.35)
    claro = ap.mezcla(noche, '#FFFFFF', 0.94)
    return Paleta(a, b, d, claro, ap.mezcla(noche, claro, 0.50), noche, q.o, q.bien, q.mal, plano=q.plano, n=noche, p=q.p)


def paleta_cartel(lleno=True):
    return paleta() if vestido.AP is None else _de_cartel(bool(lleno))


@lru_cache(maxsize=64)
def de_un_color(color, hueco=None):
    return Paleta(color, color, color, color, '#80' + _hex(color)[1:], None, hueco or '#08131F', color, color, uno=True, plano=True)


@lru_cache(maxsize=64)
def _con_color(q, color):
    return Paleta(color, q.b, q.d, q.c, q.g, q.f, q.o, q.bien, q.mal, q.uno, q.plano, q.n, q.p)


def con_color(q, color):
    return _con_color(q, _hex(color)) if color else q


@lru_cache(maxsize=64)
def _de_ese(q, color):
    return Paleta(color, color, color, q.c, q.g, q.f, q.o, q.bien, q.mal, q.uno, q.plano, q.n, q.p)


def de_ese_color(q, color):
    """Los dibujos que cambian de color, ya en el que eligió la persona."""
    return _de_ese(q, _hex(color)) if color else q


def _k(c, a=1.0):
    n = 0 if a <= 0 else 64 if a >= 1 else int(a * 64 + 0.5)
    q = _COLORES.get((c, n))
    if q is None:
        if len(_COLORES) > 6000:
            _COLORES.clear()
        q = QColor(c)
        q.setAlphaF(q.alphaF() * n / 64.0)
        _COLORES[(c, n)] = q
    return q


# ------------------------------------------------------------------------------------------------------------------------------ el lápiz
def _t(u, ini, fin):
    return 0.0 if u <= ini else 1.0 if u >= fin else (u - ini) / (fin - ini)


def _pulso(u, ini, fin):
    """0 → 1 → 0 entre esos dos instantes."""
    x = _t(u, ini, fin)
    return math.sin(math.pi * x) if 0.0 < x < 1.0 else 0.0


class _en:
    """`with _en(p, x, y, k, giro):` dibujar con el 0,0 ahí, a esa escala (k o (kx, ky)) y girado."""
    __slots__ = ('p',)

    def __init__(self, p, x=0.0, y=0.0, k=1.0, giro=0.0):
        self.p = p
        p.save()
        p.translate(x, y)
        if giro:
            p.rotate(giro)
        if k != 1.0:
            p.scale(*(k if isinstance(k, tuple) else (k, k)))

    def __enter__(self):
        return self.p

    def __exit__(self, *_a):
        self.p.restore()


def _b(p, x, y, w, h, c, a=1.0, r=None):
    """Una barra (la palabra de toda la vida); sin `r`, con las puntas redondas."""
    if c is None or a <= 0.01 or w < 0.3 or h < 0.3:
        return
    m = min(w, h) / 2.0
    r = m if r is None or r > m else r
    p.setPen(_NADA)
    p.setBrush(_k(c, a))
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def _bc(p, x, y, w, h, c, a=1.0, r=None):
    _b(p, x - w / 2.0, y - h / 2.0, w, h, c, a, r)


def _pluma(p, c, a, g, estilo=_SOLIDA):
    p.setBrush(_HUECO)
    p.setPen(QPen(_k(c, a), g, estilo, _REDONDA, _UNION))


def _caja(p, x, y, w, h, c, a=1.0, r=4.0, g=2.2):
    if a > 0.01 and w > 0.5 and h > 0.5:
        _pluma(p, c, a, g)
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def _l(p, puntos, c, a=1.0, g=2.6):
    if a > 0.01:
        _pluma(p, c, a, g)
        p.drawPolyline([QPointF(*v) for v in puntos])


def _o(p, x, y, r, c, a=1.0):
    if r > 0.2 and a > 0.01 and c is not None:
        p.setPen(_NADA)
        p.setBrush(_k(c, a))
        p.drawEllipse(QPointF(x, y), r, r)


def _aro(p, x, y, r, c, a=1.0, g=2.2, ry=None):
    if r > 0.2 and a > 0.01:
        _pluma(p, c, a, g)
        p.drawEllipse(QPointF(x, y), r, r if ry is None else ry)


def _arco(p, x, y, r, desde, abre, c, a=1.0, g=2.6):
    if a > 0.01 and abs(abre) > 0.5:
        _pluma(p, c, a, g)
        p.drawArc(QRectF(x - r, y - r, 2 * r, 2 * r), int(desde * 16), int(abre * 16))


def _pol(p, puntos, c, a=1.0, redondo=1.6):
    """Un polígono relleno con las esquinas redondeadas (por el borde)."""
    if a > 0.01:
        p.setPen(QPen(_k(c, a), redondo, _SOLIDA, _REDONDA, _UNION) if redondo and a >= 0.99 else _NADA)
        p.setBrush(_k(c, a))
        p.drawPolygon([QPointF(*v) for v in puntos])


def _camino(*trozos):
    """('m', x, y) ('l', x, y) ('c', …6) ('z',)"""
    s = QPainterPath()
    for t in trozos:
        if t[0] == 'm':
            s.moveTo(t[1], t[2])
        elif t[0] == 'l':
            s.lineTo(t[1], t[2])
        elif t[0] == 'c':
            s.cubicTo(*t[1:])
        else:
            s.closeSubpath()
    return s


def _pinta(p, camino, c, a=1.0):
    if a > 0.01 and c is not None:
        p.setPen(_NADA)
        p.setBrush(_k(c, a))
        p.drawPath(camino)


@lru_cache(maxsize=None)
def _silueta():
    s = _camino(('m', -10, 12), ('l', -10, 8.5), ('c', -10, 3, -6, 0.6, 0, 0.6), ('c', 6, 0.6, 10, 3, 10, 8.5), ('l', 10, 12), ('z',))
    s.addEllipse(QPointF(0, -6.2), 5.4, 5.8)
    return s


_LARGO_SILUETA = 92.0                    # (aprox., de sobra para que el trazo cierre)


def _persona(p, x, y, k, c, a=1.0):
    if a > 0.01 and c is not None:
        with _en(p, x, y, k):
            _pinta(p, _silueta(), c, a)


def _contorno(p, x, y, k, c, a=1.0, g=2.0, avance=1.0):
    """El borde de la silueta, dibujado hasta `avance` (0..1)."""
    if a <= 0.01 or avance <= 0.01:
        return
    with _en(p, x, y, k):
        pen = QPen(_k(c, a), g / k, _SOLIDA, _REDONDA, _UNION)
        if avance < 1.0:
            pen.setDashPattern([max(0.01, _LARGO_SILUETA * avance * k / g), 1000.0])
        p.setBrush(_HUECO)
        p.setPen(pen)
        p.drawPath(_silueta())


def _marco(p, q, w=27.0, h=43.0, x=0.0, y=0.0, relleno=None, a=1.0):
    """El video: un marco vertical."""
    _b(p, x - w / 2, y - h / 2, w, h, relleno or q.f, a, 5.5)
    _caja(p, x - w / 2, y - h / 2, w, h, q.c, 0.55 * a, 5.5, 2.0)


@lru_cache(maxsize=None)
def _camino_estrella():
    s, c = QPainterPath(QPointF(0, -1)), 0.17
    for (ax, ay), (bx, by) in (((c, -c), (1, 0)), ((c, c), (0, 1)), ((-c, c), (-1, 0)), ((-c, -c), (0, -1))):
        s.cubicTo(QPointF(ax, ay), QPointF(ax, ay), QPointF(bx, by))
    return s


def _estrella(p, x, y, r, c, a=1.0, giro=0.0):
    if r > 0.4 and a > 0.01:
        with _en(p, x, y, r, giro):
            _pinta(p, _camino_estrella(), c, a)


def _cara(p, x, y, r, q, a=1.0, kx=1.0, ky=1.0, guino=0.0, c=None):
    """Un emoji: cara, ojos y sonrisa."""
    if r < 0.5 or a <= 0.01:
        return
    with _en(p, x, y, (kx * r / 9.0, ky * r / 9.0)):
        if q.uno:
            _aro(p, 0, 0, 8.6, q.a, a, 2.6)
            tinta = q.a
        else:
            _o(p, 0, 0, 9, c or '#FFCF33', a)              # (un emoji es amarillo en todas las apariencias: en celeste no lo parecía)
            tinta = '#2B1B06'
        _bc(p, -3.2, -2.0, 2.3, 3.4 - 2.4 * guino, tinta, a)
        _bc(p, 3.2, -2.0, 2.3, 3.4, tinta, a)
        _arco(p, 0, 0.6, 4.4, 200, 140, tinta, a, 1.9)


def _raton(p, x, y, q, k=1.0, a=1.0):
    if a > 0.01:
        with _en(p, x, y, k):
            f = _flecha_raton()
            p.setPen(QPen(_k('#101010', a), 2.0, _SOLIDA, _REDONDA, _UNION))
            p.setBrush(_k('#FFFFFF' if not q.uno else q.c, a))
            p.drawPath(f)


@lru_cache(maxsize=None)
def _flecha_raton():
    return _camino(('m', 0, 0), ('l', 0, 13), ('l', 3.6, 9.8), ('l', 6, 15), ('l', 8.6, 13.8), ('l', 6.3, 8.7), ('l', 11, 8.4), ('z',))


def _palomita(p, x, y, k, c, a=1.0, avance=1.0, g=3.2):
    """El check, dibujándose."""
    if avance <= 0.02 or a <= 0.01:
        return
    A, B, C = (-5.2, 0.4), (-1.6, 4.0), (5.4, -4.2)
    u1, u2 = _t(avance, 0, 0.35), _t(avance, 0.35, 1.0)
    pts = [A, (A[0] + (B[0] - A[0]) * u1, A[1] + (B[1] - A[1]) * u1)]
    if u2 > 0:
        pts.append((B[0] + (C[0] - B[0]) * u2, B[1] + (C[1] - B[1]) * u2))
    _l(p, [(x + k * m, y + k * n) for m, n in pts], c, a, g)


@lru_cache(maxsize=None)
def _letra(texto, tipo='negrita'):
    """Las letras como dibujo: centradas en 0,0 y con 1,0 de alto de mayúscula."""
    try:
        import qt_kit
        titulo, respaldo = qt_kit._FAMILIAS['titulo'], qt_kit._respaldo_cjk()
    except Exception:
        titulo, respaldo = None, []
    f = QFont()
    f.setFamilies((['DM Serif Text', 'Georgia', 'Times New Roman'] if tipo == 'serif' else [titulo or 'Arial']) + respaldo)
    f.setPixelSize(100)
    f.setItalic(tipo == 'serif')
    f.setWeight(QFont.Weight.Normal if tipo == 'serif' else QFont.Weight.ExtraBold)
    alta, s = QPainterPath(), QPainterPath()
    alta.addText(QPointF(0, 0), f, 'H')
    s.addText(QPointF(0, 0), f, texto)
    alto, r = max(1.0, alta.boundingRect().height()), s.boundingRect()
    from PySide6.QtGui import QTransform
    s.setFillRule(Qt.FillRule.WindingFill)                                    # (las variables traen trazos que se pisan: con la otra regla salían agujeros)
    return QTransform().scale(1 / alto, 1 / alto).translate(-r.center().x(), alto / 2.0).map(s)


def _txt(p, texto, x, y, alto, c, a=1.0, tipo='negrita', ky=1.0, giro=0.0):
    if a > 0.01 and alto > 0.3 and abs(ky) > 0.02:
        with _en(p, x, y, (alto, alto * ky), giro):
            _pinta(p, _letra(texto, tipo), c, a)


def _ondulada(p, x, y, w, c, a=1.0, recta=0.0, g=2.4, amp=2.3):
    """La raya roja de la falta: recta = 1, enderezada."""
    n = max(4, int(w / 3.4))
    _l(p, [(x + w * j / n, y + (amp if j % 2 else -amp) * (1 - recta)) for j in range(n + 1)], c, a, g)


def _onda_voz(j):
    return 0.30 + 0.70 * abs(math.sin(j * 1.7 + 0.6) * math.cos(j * 0.63))


def _tres(u, paso, q):
    """(de qué color viene, a cuál va, cuánto lleva) en una vuelta por los tres colores."""
    k, f = int(u / paso) % 3, (u % paso) / paso
    colores = (q.a, q.b, q.d)
    return colores[k], colores[(k + 1) % 3], f


# ------------------------------------------------------------------------------------------------------------------------------ Inicio
@_m('estilo', 3.0, 2.5)
def _estilo(p, u, q):
    """La misma palabra cambia de traje."""
    k, f = int(u) % 3, u % 1.0
    ky = min(bota(f / 0.42), 1.0 - suave(_t(f, 0.86, 1.0)))
    _bc(p, 0, -15.5, (24, 15, 20)[k] * min(1.0, 0.6 + ky * 0.4), 4.2, q.c, 0.5)
    if k == 0:
        _txt(p, 'Aa', 0, 4, 21, q.c, 1, 'negrita', ky)
    elif k == 1:
        _txt(p, 'Aa', 0, 4, 23, q.b, 1, 'serif', ky)
    else:
        _bc(p, 0, 4, 44, 28 * ky, q.a, 1, 6)
        _txt(p, 'Aa', 0, 4, 17, q.o, 1, 'negrita', ky)


@_m('pro', 3.2, 2.1)
def _pro(p, u, q):
    """Tu video, y alrededor van saltando las cosas que la PRO le pone."""
    fin = 1.0 - suave(_t(u, 2.85, 3.15))
    _marco(p, q, 26, 44)
    _persona(p, 0, 5, 1.0, q.g)
    s = bota(_t(u, 0.10, 0.60)) * fin
    _bc(p, 0, 14, 19 * s, 6 * s, q.a, 1, 2)
    s = bota(_t(u, 0.45, 0.95)) * fin
    if s > 0.02:
        with _en(p, 14, -11, s, 9):
            _bc(p, 0, 0, 17, 15, q.b, 1, 4)
            for j, h in enumerate((4, 7, 9.5)):
                _b(p, -5.6 + j * 4.2, 5 - h, 2.8, h, q.o, 0.9, 1)
    s = bota(_t(u, 0.80, 1.30)) * fin
    _estrella(p, -15, -13, 9.5 * s, q.a, 1, 40 * (1 - s))
    s = bota(_t(u, 1.10, 1.60)) * fin
    _cara(p, -15, 9, 6.4 * s, q, 1)


@_m('motions_completo', 3.4, 2.2)
def _motions(p, u, q):
    """El video entero se llena de motion graphics: la persona se queda detrás."""
    fin = 1.0 - _t(u, 3.05, 3.4)
    _marco(p, q, 31, 45)
    _persona(p, 0, 6, 1.15, q.g)
    s = sale(_t(u, 0.35, 0.85))
    if s > 0:
        _b(p, -15.5, 22.5 - 45 * s, 31, 45 * s, q.a, fin, 5.5)
    e = sale(_t(u, 0.75, 1.10))
    _b(p, -10.5, -16.5, 21 * e, 5.4, q.o, fin, 2)
    e = sale(_t(u, 0.90, 1.25))
    _b(p, -10.5, -8.5, 13 * e, 3.8, q.o, 0.6 * fin, 2)
    for j, h in enumerate((8, 13, 10, 20)):
        e = bota(_t(u, 1.05 + j * 0.10, 1.6 + j * 0.10))
        _b(p, -10.5 + j * 5.5, 17 - h * e, 4.2, h * e, q.o if j < 3 else '#FFFFFF' if not q.uno else q.o, fin, 1.6)


def _casa(p, q, u, k=1.0):
    e = 1 - (caida(_t(u, 0.05, 0.75)) if u < 2.2 or u > 8 else suave(_t(u, 2.2, 2.6)))      # (al final el tejado se va por donde vino)
    _b(p, -12 * k, -2 * k, 24 * k, 19 * k, q.c, 0.9, 2)
    _pol(p, [(-17 * k, -1 * k - 26 * k * (1 - e)), (0, -17 * k - 26 * k * (1 - e)), (17 * k, -1 * k - 26 * k * (1 - e))], q.a, 1, 2.6)
    luz = bota(_t(u, 0.75, 1.15)) * (1 - _t(u, 2.05, 2.25) if u < 8 else 1)
    _b(p, -3.6 * k, 6 * k, 7.2 * k, 11 * k, q.n, 1, 1.4)
    _bc(p, -7.4 * k, 4.5 * k, 4.6 * k * luz, 4.6 * k * luz, q.b, 1, 1)
    _bc(p, 7.4 * k, 4.5 * k, 4.6 * k * luz, 4.6 * k * luz, q.b, 1, 1)


@_m('gen_auto', 3.0, 0.62)
def _gen_auto(p, u, q):
    """Mira el video y prueba de qué trata: casa, boda, comida…"""
    _marco(p, q, 33, 45)
    k, f = int(u) % 3, u % 1.0
    s = min(bota(f / 0.4), 1.0 - suave(_t(f, 0.85, 1.0)))
    with _en(p, 0, 2, 0.72 * max(0.01, s)):
        (_casa, _anillos, _plato)[k](p, q, 0.9 if k == 2 else 9.0)
    y = -19 + 38 * suave(_t(f, 0.0, 0.85))
    _bc(p, 0, y, 30, 1.8, q.a, 0.9 * math.sin(math.pi * _t(f, 0.0, 0.85)))


@_m('gen_general', 2.6, 1.0)
def _gen_general(p, u, q):
    """Tú y tus captions, palabra a palabra."""
    _marco(p, q, 31, 45)
    _persona(p, 0, 2, 1.15, q.g)
    k, f = int(u / 0.65) % 4, (u % 0.65) / 0.65
    w = (16, 23, 12, 20)[k]
    _bc(p, 0, 14.5, w * (0.6 + 0.4 * bota(f / 0.6)), 6.4, q.a if k % 2 else q.c, _t(f, 0, 0.15), 2)


@_m('gen_inmobiliaria', 2.6, 1.6)
def _gen_casa(p, u, q):
    """El tejado cae en su sitio y se encienden las ventanas."""
    with _en(p, 0, 2, 1.22):
        _casa(p, q, u)


def _anillos(p, q, u):
    e = bota(_t(u, 0.1, 0.8))
    x = 7.6 + 14 * (1 - e)
    _aro(p, -x, 4, 11, q.c, _t(u, 0.1, 0.3), 3.4)
    _aro(p, x, 4, 11, q.b, _t(u, 0.1, 0.3), 3.4)
    _arco(p, -x, 4, 11, -40, 60, q.c, 1 if e > 0.9 else 0, 3.4)               # (enlazados: un trozo del primero pasa por encima)
    s = bota(_t(u, 0.75, 1.2))
    _pol(p, [(x - 4 * s, -9 - 2.4 * s), (x + 4 * s, -9 - 2.4 * s), (x + 5.8 * s, -9 + 0.4 * s), (x, -9 + 5 * s), (x - 5.8 * s, -9 + 0.4 * s)], q.a, 1 if s > 0.1 else 0, 1)


@_m('gen_boda', 2.6, 1.6)
def _gen_boda(p, u, q):
    """Dos anillos que se enlazan."""
    fin = 1 - _t(u, 2.3, 2.6)
    p.setOpacity(p.opacity() * fin)
    _anillos(p, q, u)
    _estrella(p, -13, -15, 6 * bota(_t(u, 1.0, 1.4)), q.a)


@_m('gen_xv', 2.6, 1.6)
def _gen_xv(p, u, q):
    """La corona de la quinceañera cae y brilla."""
    y = 4 - 34 * (caida(_t(u, 0.05, 0.8)) if u < 2.2 else suave(_t(u, 2.2, 2.6)))
    fin = 1.0
    g = aplasta(_t(u, 0.05, 0.8))
    with _en(p, 0, y + 12, (1 + 0.10 * g, 1 - 0.16 * g)):
        _pol(p, [(-19, -20), (-9.5, -9), (0, -26), (9.5, -9), (19, -20), (15, 2), (-15, 2)], q.b, fin, 2.4)
        _bc(p, 0, -0.5, 30, 3, q.o, 0.35 * fin, 1)
        for x, h in ((-19, -21), (0, -27), (19, -21)):
            _o(p, x, h, 2.8, q.a, fin)
    for k, (x, h) in enumerate(((-14, -17), (13, -15), (0, 1))):
        _estrella(p, x * 1.2, h * 1.05 - 1, 6.5 * _pulso(u, 0.8 + 0.25 * k, 1.7 + 0.25 * k), q.c if k < 2 else q.o, 1, 45)


def _plato(p, q, u):
    sube = bota(_t(u, 0.25, 0.8)) * (1 - suave(_t(u, 2.1, 2.5)))
    _bc(p, 0, 15, 42, 5, q.c, 0.95)
    for j in (-1, 0, 1):                                                      # la comida, humeando
        h = 9 * _t(sube, 0.5, 1.0)
        _l(p, [(j * 8 + 2.0 * math.sin(u * 7 + j + i * 1.4), 8 - i * h / 4.0) for i in range(5)], q.b, 0.95 * _t(sube, 0.4, 1), 2.6)
    with _en(p, 0, 11 - 13 * sube, 1.0, -13 * sube):
        c = QPainterPath(QPointF(-17, 0))
        c.arcTo(QRectF(-17, -17, 34, 34), 180, -180)
        c.closeSubpath()
        _pinta(p, c, q.a)
        _o(p, 0, -19, 2.8, q.a)


@_m('gen_restaurante', 2.6, 1.4)
def _gen_plato(p, u, q):
    """Se levanta la campana y el plato humea."""
    with _en(p, 0, 4):
        _plato(p, q, u)


@_m('gen_bts', 2.4, 0.35)
def _gen_bts(p, u, q):
    """La claqueta."""
    ab = 24 * (1 - suave(_t(u, 0.45, 0.62))) + 24 * suave(_t(u, 1.6, 2.3))
    _b(p, -20, -6, 40, 24, q.c, 0.95, 4)
    _b(p, -15, 1, 18, 3.4, q.n, 0.55)
    _b(p, -15, 8, 26, 3.4, q.n, 0.35)
    with _en(p, -20, -8, 1, -ab):
        _b(p, 0, -8, 40, 8, q.a, 1, 2)
        for j in range(4):
            _pol(p, [(5 + j * 9.5, -8), (9 + j * 9.5, -8), (6 + j * 9.5, 0), (2 + j * 9.5, 0)], q.o, 0.98, 0)
    s = _t(u, 0.60, 0.95)
    if 0 < s < 1:
        for ang in (-20, 10, 40):
            r = math.radians(ang)
            _l(p, [(15 + 7 * math.cos(r) * (0.4 + s), -12 - 9 * math.sin(r) * (0.4 + s) - 4), (15 + 11 * math.cos(r) * (0.6 + s) * 0.9, -12 - 14 * math.sin(r) * (0.6 + s) - 4)], q.b, 1 - s, 2.4)


@_m('persona_auto', 3.2, 2.3)
def _persona_auto(p, u, q):
    """La IA recorre tu silueta, te recorta y la palabra pasa por DETRÁS."""
    fin = 1 - _t(u, 2.85, 3.2)
    e = sale(_t(u, 1.25, 1.85))
    if e > 0:
        x = -24 - 46 * (1 - e)
        for j in range(4):
            _b(p, x + j * 12.2, -9, 11, 17, q.a, fin, 2.4)
    _persona(p, 0, 9, 1.42, q.g)
    _contorno(p, 0, 9, 1.42, q.b, fin, 2.6, suave(_t(u, 0.10, 1.20)))


@_m('persona_magic', 2.8, 1.0)
def _persona_magic(p, u, q):
    """El pincel de Resolve te pinta entera."""
    fin = 1 - _t(u, 2.4, 2.8)
    v = suave(_t(u, 0.15, 1.75))
    x = -20 + 40 * v
    _persona(p, 0, 9, 1.42, q.g)
    p.save()
    p.setClipRect(QRectF(-24, -24, 24 + x, 48))
    _persona(p, 0, 9, 1.42, q.a, fin)
    p.restore()
    if u < 2.0:
        y = 1 + 11 * math.sin(u * 7.5)
        _aro(p, x, y, 6.6, q.c, _t(u, 0.0, 0.15) * (1 - _t(u, 1.75, 2.0)), 2.4)


@_m('persona_no', 2.8, 1.6)
def _persona_no(p, u, q):
    """Sin recortar: la palabra pasa por DELANTE de ti."""
    fin = 1 - _t(u, 2.5, 2.8)
    _persona(p, 0, 9, 1.42, q.g)
    e = sale(_t(u, 0.20, 0.85))
    x = -24 + 50 * (1 - e)
    for j in range(4):
        _b(p, x + j * 12.2, -9, 11, 17, q.a, fin, 2.4)


@_m('anim_sobria', 2.6, 1.5)
def _anim_sobria(p, u, q):
    """La palabra aparece, tranquila."""
    e = suave(_t(u, 0.10, 0.95)) * (1 - suave(_t(u, 2.15, 2.6)))
    _bc(p, 0, 14, 30, 3, q.c, 0.35)
    _bc(p, 0, 1 + 8 * (1 - e), 32, 13, q.a, e, 4)


@_m('anim_media', 2.2, 1.0)
def _anim_media(p, u, q):
    """La misma palabra, saltando."""
    e = bota(_t(u, 0.08, 0.75)) * (1 - suave(_t(u, 1.95, 2.2)))
    _bc(p, 0, 17, 30, 3, q.c, 0.35)
    _bc(p, 0, 0, 36 * e, 17 * e, q.a, 1, 5)
    v = _t(u, 0.22, 0.60) * (1 - _t(u, 1.8, 2.1))
    for lado in (-1, 1):
        for ang in (-28, 0, 28):
            r = math.radians(ang)
            c, s = math.cos(r) * lado, math.sin(r)
            _l(p, [(c * 21.5, s * 15), (c * (21.5 + 3.4 * v), s * (15 + 4.4 * v))], q.b, 0.95 * v, 2.4)


@_m('anim_espectaculo', 2.4, 1.02)
def _anim_espectaculo(p, u, q):
    """La misma palabra cae, golpea y salta todo."""
    x = _t(u, 0.02, 0.75)
    fin = 1 - _t(u, 2.1, 2.4)
    y, g = -46 * caida(x), aplasta(x)
    toca = _t(u, 0.36, 1.05)
    for j in range(10):
        r = 2 * math.pi * j / 10 + 0.2
        ini, largo = 14 + 3.5 * sale(toca), 6.5
        _l(p, [(math.cos(r) * (ini + 1), math.sin(r) * ini * 0.9), (math.cos(r) * (ini + 1 + largo * 0.7), math.sin(r) * (ini + largo) * 0.9)], q.b if j % 2 else q.d,
           fin if toca > 0 else 0, 3.0)
    s = _t(u, 0.36, 0.85)
    if 0 < s < 1:
        _aro(p, 0, 3, 12 + 16 * sale(s), q.c, 0.9 * (1 - s), 2.6, 8 + 11 * sale(s))
    with _en(p, 0, y, (1 + 0.16 * g, 1 - 0.26 * g), -9 + 26 * caida(x)):
        _bc(p, 0, 0, 35, 19, q.a, fin, 5)
        for j in range(4):
            _bc(p, -11.4 + j * 7.6, 0, 4.8, 10, q.o, 0.85 * fin, 1.5)


@_m('otra_combinacion', 2.7, 0.0)
def _otra(p, u, q):
    """Tres cartas de colores y letras: la de delante pasa atrás y sale otra."""
    n, f = int(u / 0.9) % 3, (u % 0.9) / 0.9
    e = suave(_t(f, 0.12, 0.85))
    sitios = ((0.0, 3.0, 0.0), (8.5, 0.5, 15.0), (-8.5, 0.5, -15.0))
    caras = ((q.a, 'negrita', q.o), (q.b, 'serif', q.o), (q.d, 'negrita', q.o))
    orden = []
    for k in range(3):
        s = (k - n) % 3
        a, b = sitios[s], sitios[(s - 1) % 3]
        x, y, g = (a[i] + (b[i] - a[i]) * e for i in range(3))
        z = -s if e < 0.5 else -((s - 1) % 3)
        if s == 0:
            y -= 9 * math.sin(math.pi * e)
        orden.append((z, k, x, y, g))
    for _z, k, x, y, g in sorted(orden):
        fondo, tipo, tinta = caras[k]
        with _en(p, x, y, 1, g):
            _bc(p, 0, 0, 24, 31, q.p, 0.55, 5.5)
            _bc(p, 0, 0, 22, 29, fondo, 1, 5)
            _txt(p, 'A', 0, -2, 14, tinta, 1, tipo)
            _bc(p, 0, 9.5, 12, 2.6, tinta, 0.5)


@_m('posicion', 2.8, 1.75)
def _posicion(p, u, q):
    """El marcador cae en el segundo del video donde va."""
    fin = 1 - _t(u, 2.5, 2.8)
    _b(p, -23, 7, 46, 14, q.c, 0.22, 4)
    for j in range(5):
        marcado = (j == 1 and u > 0.42) or (j == 3 and u > 1.02)
        _b(p, -21 + j * 8.6, 9, 7.4, 10, q.a if marcado else q.c, (0.95 * fin + 0.3 * (1 - fin)) if marcado else 0.3, 2)
    for x, t0 in ((-8.7, 0.05), (8.5, 0.65)):
        if u > t0:
            v = _t(u, t0, t0 + 0.75)
            y = 5 - 34 * caida(v)
            g = aplasta(v)
            with _en(p, x, y, (1 + 0.14 * g, 1 - 0.18 * g)):
                _pol(p, [(-6.4, -11), (6.4, -11), (0, -0.6)], q.b, fin, 1.4)
                _o(p, 0, -14.4, 7.8, q.b, fin)
                _o(p, 0, -14.4, 3.0, q.o, fin)


@_m('mover', 2.8, 1.55)
def _mover(p, u, q):
    """El caption, arrastrado a otro sitio del cuadro."""
    _marco(p, q, 33, 45)
    e = suave(_t(u, 0.35, 1.15)) * (1 - suave(_t(u, 2.1, 2.7)))
    y = 14 - 20 * e
    _l(p, [(-15, y), (15, y)], q.b, 0.8 * _t(u, 0.2, 0.4) * (1 - _t(u, 2.5, 2.8)), 1.4)
    _bc(p, 0, y, 24, 8, q.a, 1, 2.4)
    _raton(p, 6, y + 1, q, 1.0, _t(u, 0.05, 0.25) * (1 - _t(u, 2.55, 2.8)))


@_m('generar', 2.8, 1.75)
def _generar(p, u, q):
    """Las palabras caen en la línea de tiempo, encima del video."""
    fin = 1 - _t(u, 2.45, 2.75)
    _b(p, -23, 8, 46, 12, q.c, 0.24, 4)
    for j in range(4):
        _b(p, -21 + j * 10.7, 10, 9.6, 8, q.c, 0.28, 2)
    x = -22.0
    for j, w in enumerate((11, 16, 13)):
        t0 = 0.05 + j * 0.30
        if u > t0:
            v = _t(u, t0, t0 + 0.7)
            g = aplasta(v)
            y = -3 - 34 * caida(v)
            _b(p, x - w * 0.06 * g, y + 9 * 0.24 * g, w * (1 + 0.12 * g), 9 * (1 - 0.24 * g), q.b if j == 1 else q.a, fin, 2.6)
        x += w + 2
    v = _t(u, 0.05, 2.3)
    _b(p, -22 + 44 * v, -13, 2.2, 35, q.c, 0.9 * fin * _t(u, 0, 0.1))


# ------------------------------------------------------------------------------------------------------------------------------ Estilo
@_m('solo_captions', 2.6, 1.0)
def _solo(p, u, q):
    """Tu video y su caption: nada más."""
    _gen_general(p, u, q)


@_m('crea_estilo', 3.0, 1.5)
def _crea(p, u, q):
    """Una letra a la que se le tira de los puntos."""
    v = math.sin(2 * math.pi * u / 3.0)
    ancho, alto = 13 + 3.4 * v, 15 - 2.2 * v
    P = [(-ancho, 15), (-1.6, -alto), (1.6, -alto), (ancho, 15)]
    _l(p, [P[0], P[1], P[2], P[3]], q.a, 1, 5.4)
    _l(p, [(-ancho * 0.56, 5), (ancho * 0.56, 5)], q.a, 1, 5.0)
    _l(p, [(-1.6 - 13, -alto - 1.5 + 2 * v), (14.6, -alto - 1.5 - 2 * v)], q.c, 0.55, 1.5)
    for x, y in ((-14.6, -alto - 1.5 + 2 * v), (14.6, -alto - 1.5 - 2 * v)):
        _o(p, x, y, 3.0, q.b)
    for x, y in (P[0], P[3], (0, -alto)):
        _bc(p, x, y, 6.4, 6.4, q.c, 1, 1.4)
        _bc(p, x, y, 3.0, 3.0, q.o, 1, 0.6)


def _hoja(p, x, y, q, c, a=1.0, w=22.0, h=28.0, giro=0.0, lineas=True):
    with _en(p, x, y, 1, giro):
        _bc(p, 0, 0, w + 3, h + 3, q.p if not q.uno else None, 0.6 * a, 5)
        _bc(p, 0, 0, w, h, c, a, 4)
        if lineas:
            _txt(p, 'Aa', 0, -4, 8.4, q.o, a)
            _bc(p, 0, 7, w * 0.56, 2.8, q.o, 0.5 * a)


@_m('duplicar', 2.4, 1.3)
def _duplicar(p, u, q):
    """De una carta salen dos."""
    e = bota(_t(u, 0.15, 0.8)) * (1 - suave(_t(u, 1.95, 2.4)))
    _hoja(p, 7.5 * e, -5 * e, q, q.b, 1, giro=7 * e)
    _hoja(p, -7.5 * e, 5 * e, q, q.a, 1)


def _bandeja(p, q, a=1.0):
    _l(p, [(-19, 6), (-19, 19), (19, 19), (19, 6)], q.c, 0.9 * a, 3.2)


@_m('exportar', 2.4, 0.95)
def _exportar(p, u, q):
    """La carta sale de su caja hacia arriba."""
    e = sale(_t(u, 0.15, 0.85))
    fuera = _t(u, 1.25, 1.65)
    vuelve = suave(_t(u, 1.8, 2.3))
    y = 7 - 16 * e - 22 * fuera * fuera if u < 1.75 else 26 - 19 * vuelve
    a = 1 - fuera if u < 1.75 else vuelve
    p.save()
    p.setClipRect(QRectF(-24, -26, 48, 43))
    _hoja(p, 0, y, q, q.a, a, 21, 23)
    p.restore()
    _bandeja(p, q)


@_m('importar', 2.4, 0.62)
def _importar(p, u, q):
    """La carta cae dentro de su caja."""
    v = _t(u, 0.05, 0.95)
    a = 1 - _t(u, 2.05, 2.35)
    _hoja(p, 0, 4 - 40 * caida(v), q, q.a, a * _t(u, 0.02, 0.15), 21, 23)
    _bandeja(p, q)


@_m('borrar', 2.4, 0.55)
def _borrar(p, u, q):
    """El cubo abre la tapa, se la traga y cierra."""
    ab = bota(_t(u, 0.10, 0.45)) * (1 - suave(_t(u, 1.05, 1.30)))
    v = _t(u, 0.35, 1.05)
    if 0 < v < 1:
        p.save()
        p.setClipRect(QRectF(-24, -26, 48, 27))
        with _en(p, 1, -20 + 34 * v * v, 1, 60 * v):
            _bc(p, 0, 0, 13, 8, q.a, 1, 2.2)
        p.restore()
    g = _pulso(u, 1.25, 1.55)
    with _en(p, 0, 20, (1 + 0.07 * g, 1 - 0.09 * g)):
        _pol(p, [(-13, -22), (13, -22), (10.5, 0), (-10.5, 0)], q.c, 0.98, 3)
        for x in (-4.6, 4.6):
            _l(p, [(x, -16), (x * 0.86, -5)], q.n, 0.6, 2.4)
    with _en(p, 15, -5, 1, 34 * ab):
        _b(p, -31, -4, 32, 4.6, q.mal, 1, 2)
        _b(p, -19.5, -8, 9, 5, q.mal, 1, 2)


@_m('renombrar', 2.6, 1.45)
def _renombrar(p, u, q):
    """Se escribe el nombre, letra a letra."""
    fin = 1 - _t(u, 2.3, 2.55)
    _caja(p, -22, -11, 44, 22, q.c, 0.6, 5, 2.2)
    n = min(3, int(_t(u, 0.15, 1.15) * 3.99))
    x = -16.5
    for j in range(n):
        w = (9, 7, 9)[j]
        s = bota(_t(u, 0.15 + j * 0.25, 0.55 + j * 0.25))
        _bc(p, x + w / 2, 0, w * s, 9 * s, q.a, fin, 2)
        x += w + 2.2
    late = 1.0 if (u * 2.2) % 1.0 < 0.6 else 0.15
    _b(p, (x if u < 2.55 else -16.5) + 0.6, -7, 2.4, 14, q.b, late, 1)


# ------------------------------------------------------------------------------------------------------------------------------ Corrector
def _tres_lineas(p, q, u, cual):
    """El bloque de captions: la línea del pincel, en su color, entra en su sitio."""
    e = bota(_t(u, 0.10, 0.75)) * (1 - suave(_t(u, 2.05, 2.4)))
    apagada = 0.34
    alto_medio = 5 + 11 * e if cual == 1 else 14
    _bc(p, 0, 0, 25 + 17 * e if cual == 1 else 34, alto_medio, q.a if cual == 1 else q.c, 1 if cual == 1 else apagada, 4)
    if cual == 0:
        _bc(p, 0, -14.5 - 12 * (1 - e), 28, 8, q.a, min(1, 0.15 + e), 3)
    else:
        _bc(p, 0, -14.5, 21, 5, q.c, apagada)
    if cual == 2:
        _bc(p, 0, 14.5 + 12 * (1 - e), 28, 8, q.a, min(1, 0.15 + e), 3)
    else:
        _bc(p, 0, 14.5, 25, 5, q.c, apagada)


@_m('pincel_arriba', 2.4, 1.4)
def _p_arriba(p, u, q):
    _tres_lineas(p, q, u, 0)


@_m('pincel_principal', 2.4, 1.4)
def _p_principal(p, u, q):
    _tres_lineas(p, q, u, 1)


@_m('pincel_abajo', 2.4, 1.4)
def _p_abajo(p, u, q):
    _tres_lineas(p, q, u, 2)


@_m('pincel_simple', 2.4, 0.4)
def _p_simple(p, u, q):
    """Una línea y nada más: cada palabra, a su tiempo."""
    x = -22.0
    for j, w in enumerate((12, 17, 11)):
        aqui = suave(_t(u, j * 0.8 - 0.10, j * 0.8 + 0.08)) * (1 - suave(_t(u, j * 0.8 + 0.62, j * 0.8 + 0.80)))
        if j == 0:
            aqui = max(aqui, suave(_t(u, 2.30, 2.48)))
        _b(p, x, -5.5 - 2.5 * aqui, w, 11 + 5 * aqui, q.a if aqui > 0.05 else q.c, 0.36 + 0.64 * aqui, 3)
        x += w + 2


@_m('pincel_emoji', 2.2, 1.0)
def _p_emoji(p, u, q):
    """De la palabra sale su emoji."""
    v = _t(u, 0.10, 0.85)
    fin = 1 - suave(_t(u, 1.9, 2.2))
    s = min(1.0, v * 4) * fin
    y = -8 + 17 * (1 - bota(v))
    _cara(p, 0, y, 11 * s, q, 1, 1 + 0.10 * math.sin(v * 12) * (1 - v), 1 - 0.10 * math.sin(v * 12) * (1 - v))
    _bc(p, 0, 14, 36, 11, q.c, 1, 3.6)


@_m('asistencia', 3.2, 2.2)
def _asistencia(p, u, q):
    """La chispa pasa por la frase: endereza la falta y deja grande la palabra que importa."""
    fin = 1 - suave(_t(u, 2.85, 3.2))
    v = suave(_t(u, 0.10, 1.25))
    xs, ys = -26 + 46 * v, -16 + 2 * math.sin(u * 5)
    e = bota(_t(u, 1.15, 1.75)) * fin
    _b(p, -22, -17, 15, 6, q.c, 0.55)
    _b(p, -4, -17, 11, 6, q.c, 0.55)
    _bc(p, 0, 1, 27 + 17 * e, 7 + 9 * e, q.a if e > 0.02 else q.c, 0.55 + 0.45 * e, 4)
    if e < 0.4:
        recta = _t(xs, -14, 10) if u < 2.6 else 0.0
        _ondulada(p, -13, 8.6, 26, q.bien if recta > 0.9 else q.mal, 1 - e / 0.4, recta, 2.2, 2.0)
    _b(p, -22, 14, 20, 6, q.c, 0.55)
    _b(p, 1, 14, 12, 6, q.c, 0.55)
    a = _t(u, 0.05, 0.25) * fin
    _estrella(p, 16 if u > 1.25 else xs, -14 if u > 1.25 else ys, (9.5 + 1.2 * math.sin(u * 9)), q.b, a)
    if u < 1.3:
        _estrella(p, xs - 10, ys + 9, 4.5, q.b, 0.8 * a)


@_m('mas_herramientas', 2.4, 0.0)
def _mas(p, u, q):
    """El + gira y salen las demás."""
    g = suave(_t(u, 0.05, 0.45))
    for j, (x, y, c) in enumerate(((-11, -11, q.a), (11, -11, q.c), (-11, 11, q.c))):
        s = 1 - _pulso(u, 0.20 + 0.18 * j, 0.62 + 0.18 * j) * 0.55
        with _en(p, x, y, s):
            _bc(p, 0, 0, 17, 17, c, 1 if c == q.a else 0.45, 5)
    with _en(p, 11, 11, 1, 180 * g):
        _l(p, [(-7, 0), (7, 0)], q.b, 1, 3.8)
        _l(p, [(0, -7), (0, 7)], q.b, 1, 3.8)


@_m('marcar_todo', 2.4, 0.62)
def _marcar(p, u, q):
    """El color corre por todas las palabras."""
    for f, fila in enumerate((((-22, 18), (-1, 23)), ((-22, 25), (6, 16)), ((-22, 14), (-5, 21)))):
        for x, w in fila:
            v = _t(u, 0.15 + (x + 22) * 0.013 + f * 0.13, 0.50 + (x + 22) * 0.013 + f * 0.13) * (1 - _t(u, 2.0, 2.4))
            y = -18 + f * 13.5
            _b(p, x, y, w, 9.6, q.c, 0.32, 3)
            _b(p, x, y, w * sale(v), 9.6, q.a, 1, 3)


@_m('sin_puntos', 2.4, 0.60)
def _sin_puntos(p, u, q):
    """El punto y la coma se caen de la palabra."""
    fin = _t(u, 2.05, 2.35)
    for x, t0, texto, giro in ((-3.0, 0.45, ',', 130), (19.5, 0.20, '.', 70)):
        v = _t(u, t0, t0 + 0.75)
        a = 1 - _t(v, 0.55, 1.0) if v < 1 else fin
        k = v if v < 1 else 0.0
        _txt(p, texto, x + 2 * k, 1.5 + 26 * k * k, 20, q.b, a, 'negrita', 1, giro * k)
    _txt(p, 'a', -13.5, 1.5, 20, q.c)
    _txt(p, 'a', 8.5, 1.5, 20, q.c)


@_m('sin_signos', 2.4, 0.62)
def _sin_signos(p, u, q):
    """Los signos se despegan y se van."""
    fin = _t(u, 2.05, 2.35)
    for x, t0, texto, sg in ((-15, 0.20, '¿', -1), (15.5, 0.34, '?', 1)):
        v = _t(u, t0, t0 + 0.80)
        a = 1 - _t(v, 0.5, 1.0) if v < 1 else fin
        k = v if v < 1 else 0.0
        _txt(p, texto, x + 9 * sg * k, -13 * math.sin(math.pi * min(1.0, k * 1.2)) + 20 * k * k, 21, q.b, a, 'negrita', 1, 80 * sg * k)
    _txt(p, 'a', 0, 0, 21, q.c)


@_m('caso', 3.0, 0.5)
def _caso(p, u, q):
    """Aa · AA · aa"""
    k, f = int(u) % 3, u % 1.0
    ky = min(bota(f / 0.4), 1.0 - suave(_t(f, 0.88, 1.0)))
    _txt(p, ('Aa', 'AA', 'aa')[k], 0, 0, 23 if k == 0 else 21, q.a if k == 1 else q.c, 1, 'negrita', ky)
    for j in range(3):
        _o(p, -7 + 7 * j, 20, 2.0, q.a if j == k else q.c, 1 if j == k else 0.35)


@_m('quitar_emojis', 2.2, 0.30)
def _quita_emoji(p, u, q):
    """El emoji se va y la palabra se queda sola."""
    v = _t(u, 0.45, 0.80)
    vuelve = bota(_t(u, 1.65, 2.15))
    s = (1 - v) * (1 + 0.6 * math.sin(math.pi * v)) if v < 1 else vuelve
    _cara(p, -1, -7, 11 * s, q)
    if 0 < v < 1 or 0.8 <= u < 1.15:
        k = _t(u, 0.62, 1.15)
        for j in range(6):
            r = math.pi / 3 * j
            _o(p, -1 + math.cos(r) * (7 + 10 * k), -7 + math.sin(r) * (7 + 10 * k), 2.4 * (1 - k), q.b, 1 - k)
    s = bota(_t(u, 0.0, 0.25)) if u < 0.8 else 0.0
    if u < 0.8 or u > 2.0:
        with _en(p, 10, -15, 1.0 if u > 2.0 or u < 0.45 else 1 - v):
            _o(p, 0, 0, 7.6, q.p)
            _o(p, 0, 0, 6.2, q.mal)
            _l(p, [(-2.3, -2.3), (2.3, 2.3)], q.o, 1, 2.2)
            _l(p, [(2.3, -2.3), (-2.3, 2.3)], q.o, 1, 2.2)
    _bc(p, 0, 14, 36, 11, q.c, 1, 3.6)


@_m('capitalizar', 2.4, 1.3)
def _capitalizar(p, u, q):
    """La primera letra crece."""
    e = bota(_t(u, 0.25, 0.85)) * (1 - suave(_t(u, 1.95, 2.35)))
    _txt(p, 'a', 11, 5, 20, q.c)
    if e < 0.45:
        _txt(p, 'a', -8, 5, 20 * (1 + 0.5 * e), q.a, 1 - _t(e, 0.2, 0.45))
    if e > 0.2:
        _txt(p, 'A', -9, 5 + 7 * (1 - min(1, e)), 24 * (0.6 + 0.4 * e), q.a, _t(e, 0.2, 0.45))
    _l(p, [(-14, -15.5 - 2.4 * e), (-9, -19.5 - 2.4 * e), (-4, -15.5 - 2.4 * e)], q.b, _pulso(u, 0.25, 1.9), 2.8)


@_m('ortografia', 2.8, 0.95)
def _ortografia(p, u, q):
    """La raya roja se endereza y llega el visto bueno."""
    fin = 1 - _t(u, 2.45, 2.8)
    _bc(p, 0, -5, 42, 15, q.c, 0.95, 4)
    for j, w in enumerate((7, 5, 8, 6)):
        _b(p, (-16, -7, 0, 10)[j], -8.5, w, 7, q.n, 0.75, 1.8)
    x = -21 + 42 * suave(_t(u, 0.35, 1.55))
    if u < 2.45:
        if x < 20:
            n = [(-21 + j * 3.5, 11 + (2.6 if j % 2 else -2.6)) for j in range(13)]
            _l(p, [v for v in n if v[0] >= x - 1.8] or [(20, 11), (21, 11)], q.mal, 1, 2.7)
        if x > -20:
            _l(p, [(-21, 11), (x, 11)], q.bien, 1, 2.7)
    else:
        _ondulada(p, -21, 11, 42, q.mal, 1 - fin, 0, 2.7, 2.6)
        _l(p, [(-21, 11), (21, 11)], q.bien, fin, 2.7)
    s = bota(_t(u, 1.5, 1.95)) * fin
    if s > 0.02:
        _o(p, 16, -15, 8.4 * s, q.bien)
        _palomita(p, 16, -15, 0.82 * s, q.o, 1, _t(u, 1.6, 1.95), 2.6)


@_m('colores_letra', 2.7, 0.52)
def _colores_letra(p, u, q):
    """La pintura sube por la letra: un color, otro y otro."""
    viene, va, f = _tres(u, 0.9, q)
    e = suave(_t(f, 0.28, 0.85))
    alto = 32.0
    _txt(p, 'A', 0, 3, alto, viene)
    if e > 0:
        y = 19 - alto * e
        p.save()
        p.setClipRect(QRectF(-24, y, 48, 48))
        _txt(p, 'A', 0, 3, alto, va)
        p.restore()
    g = _t(f, 0.0, 0.30)
    if 0 < g < 1:
        _gota(p, 0, -24 + 14 * g * g, 4.4, va, _t(g, 0.0, 0.25))


def _gota(p, x, y, r, c, a=1.0):
    with _en(p, x, y, r):
        _pinta(p, _camino_gota(), c, a)


@lru_cache(maxsize=None)
def _camino_gota():
    return _camino(('m', 0, -1.7), ('c', 0.7, -0.6, 1, -0.2, 1, 0.3), ('c', 1, 0.9, 0.55, 1.3, 0, 1.3), ('c', -0.55, 1.3, -1, 0.9, -1, 0.3), ('c', -1, -0.2, -0.7, -0.6, 0, -1.7), ('z',))


@_m('tiempos', 3.0, 1.50)
def _tiempos(p, u, q):
    """El bloque se estira hasta casar con lo que suena."""
    fin = suave(_t(u, 2.55, 3.0))
    e1, e2 = sale(_t(u, 0.45, 0.95)) * (1 - fin), sale(_t(u, 1.10, 1.60)) * (1 - fin)
    izq, der = -20 + 9 * e1, 4 + 11 * e2
    for j in range(11):
        x = -21 + j * 4.2
        suena = -12 <= x <= 15
        h = (4 + 13 * _onda_voz(j)) if suena else 3
        _bc(p, x, 12, 2.7, h, q.b if suena else q.c, 1 if suena else 0.35)
    for x, v in ((-11, e1), (15, e2)):
        _l(p, [(x, -18), (x, 21)], q.c, 0.55 * v, 1.4)
    _b(p, izq, -15, der - izq, 13, q.a, 1, 3)
    for x in (izq, der):
        _bc(p, x, -8.5, 4.2, 17, q.c, 1, 2)
    x = izq if u < 1.0 else der
    _raton(p, x - 0.5, -5, q, 0.9, _t(u, 0.2, 0.4) * (1 - _t(u, 1.75, 2.0)))


@_m('poner_efecto', 2.4, 0.95)
def _poner_efecto(p, u, q):
    """Un golpe de luz cruza la palabra y salta."""
    v = _t(u, 0.10, 0.75)
    fin = 1 - _t(u, 2.0, 2.4)
    g = _pulso(u, 0.35, 0.95)
    with _en(p, 0, 3, 1 + 0.10 * g):
        _bc(p, 0, 0, 40, 17, q.a, 1, 5)
        x = -26 + 52 * v
        if 0 < v < 1:
            p.save()
            p.setClipRect(QRectF(-20, -8.5, 40, 17))
            _pol(p, [(x - 3, -9), (x + 6, -9), (x + 1, 9), (x - 8, 9)], q.c, 0.85, 0)
            p.restore()
    for j, (x, y, r) in enumerate(((17, -14, 8.5), (-15, -13, 5.5), (-19, 15, 4.5))):
        s = bota(_t(u, 0.45 + 0.12 * j, 0.95 + 0.12 * j)) * fin
        _estrella(p, x, y, r * s, q.b, 1, 30 * (1 - s))


def _nota(p, x, y, k, c, a=1.0, giro=0.0):
    if a > 0.01 and k > 0.05:
        with _en(p, x, y, k, giro):
            with _en(p, -3.4, 6.4, 1, -20):
                p.setPen(_NADA)
                p.setBrush(_k(c, a))
                p.drawEllipse(QPointF(0, 0), 4.6, 3.5)
            _l(p, [(0.4, 5.6), (0.4, -8), (7.4, -5), (7.4, -1)], c, a, 2.8)


@_m('mis_palabras', 2.6, 1.35)
def _mis_palabras(p, u, q):
    """Cada palabra tuya, con su sonido: la nota salta encima y suena."""
    fin = 1 - _t(u, 2.3, 2.6)
    v = _t(u, 0.05, 0.75)
    _bc(p, 0, 12, 40, 14, q.c, 0.95, 4)
    _b(p, -15, 9, 30 * fin * sale(_t(u, 0.45, 0.95)), 6, q.a, 1, 2)
    _nota(p, -2, -9 - 26 * caida(v), 1.35, q.b, fin * _t(u, 0.03, 0.12), 10 * math.sin(u * 9) * (1 - v))
    for j in range(2):
        s = _t(u, 0.55 + 0.22 * j, 1.25 + 0.22 * j) if u < 1.6 else 1 - _t(u, 1.9, 2.2)
        if s > 0:
            for lado in (0, 180):
                _arco(p, 0, -9, 13.5 + 5 * j, lado - 32, 64, q.a, min(1, s * 1.5) * (0.95 - 0.35 * j), 2.6)


def _tijeras(p, x, y, abre, c, a=1.0, k=1.0):
    """Miran hacia la izquierda."""
    with _en(p, x, y, k):
        for s in (-1, 1):
            with _en(p, 0, 0, 1, s * abre):
                _l(p, [(-14, 0), (3, 0)], c, a, 3.2)
                _aro(p, 8.2, s * 2.2, 4.6, c, a, 2.8)


@_m('cortar', 2.6, 0.50)
def _cortar(p, u, q):
    """Las tijeras cortan y lo de detrás baja a otra línea."""
    e = suave(_t(u, 0.85, 1.30)) * (1 - suave(_t(u, 2.15, 2.6)))
    _b(p, -22, -13, 20, 10, q.a, 1, 3)
    _b(p, 0.5 - 22.5 * e, -13 + 17 * e, 21, 10, q.c, 0.85, 3)
    abre = 24 * abs(math.cos(_t(u, 0.45, 0.85) * math.pi)) if u < 0.9 else 24
    x = 15 if u < 0.85 or u > 2.0 else 15 + 5 * _t(u, 0.85, 1.1)
    a = 1 - _t(u, 0.95, 1.2) if u < 1.5 else _t(u, 2.3, 2.6)
    p.save()
    p.translate(-0.7, 3)
    p.rotate(90)
    p.translate(x - 8, 0)
    _tijeras(p, 0, 0, abre, q.b, a, 0.95)
    p.restore()


@_m('quitar_corte', 2.4, 0.35)
def _quitar_corte(p, u, q):
    """La línea de abajo sube y se junta con la de arriba."""
    e = bota(_t(u, 0.45, 1.05)) * (1 - suave(_t(u, 1.95, 2.4)))
    x, y = -22 + 23 * e, 4 - 11 * e - 7 * math.sin(math.pi * min(1.0, max(0.0, e)))
    _b(p, -22, -8, 21, 11, q.a, 1, 3)
    _b(p, x, y if e < 1 else -8 + (y + 7), 21, 11, q.c, 0.9, 3)
    _l(p, [(9, 14), (9, 3), (5, 7)], q.b, 1 - _t(u, 0.45, 0.8) if u < 1.9 else _t(u, 2.1, 2.4), 2.8)
    _l(p, [(9, 3), (13, 7)], q.b, 1 - _t(u, 0.45, 0.8) if u < 1.9 else _t(u, 2.1, 2.4), 2.8)


@_m('mi_png', 2.4, 1.4)
def _mi_png(p, u, q):
    """Tu imagen cae encima de la palabra."""
    v = _t(u, 0.05, 0.8)
    fin = 1 - _t(u, 2.05, 2.4)
    g = aplasta(v)
    with _en(p, 0, 5 - 40 * caida(v), (1 + 0.08 * g, 1 - 0.14 * g), 8 * caida(v)):
        _b(p, -15, -25, 30, 25, q.a, fin, 4)
        _o(p, 6.5, -18, 3.4, q.b, fin)
        _pol(p, [(-11.5, -4), (-4, -14), (1, -8), (4, -11), (11.5, -4)], q.o, fin, 1.6)
    _bc(p, 0, 14, 38, 11, q.c, 1, 3.6)


@_m('aplicar_correcciones', 2.8, 0.80)
def _aplicar(p, u, q):
    """La palabra arreglada baja a la línea de tiempo y entra en su hueco."""
    fin = 1 - _t(u, 2.45, 2.75)
    _b(p, -23, 4, 46, 16, q.c, 0.22, 4)
    _b(p, -20.5, 7, 11, 10, q.c, 0.55, 2.6)
    _b(p, 9.5, 7, 11, 10, q.c, 0.55, 2.6)
    _caja(p, -7.5, 7, 15, 10, q.c, 0.45, 2.6, 1.6)
    v = _t(u, 1.0, 1.70)
    y = 7 - 24 * (caida(v) if u > 1.0 else 1.0)
    g = aplasta(v)
    s = _pulso(u, 0.35, 0.75)
    k = 1 + 0.10 * s
    _bc(p, 0, y + 5 + 1.6 * g, 15 * k * (1 + 0.14 * g), 10 * k * (1 - 0.22 * g), q.bien if u > 0.45 else q.c, fin * _t(u, 0, 0.15), 2.6)
    if u < 1.0:
        _ondulada(p, -7.5, y + 14, 15, q.bien if u > 0.55 else q.mal, 1 - _t(u, 0.75, 0.95), _t(u, 0.35, 0.6), 2.2, 1.7)
        _palomita(p, 15, y + 4, 0.75, q.bien, _t(u, 0.6, 0.7), _t(u, 0.55, 0.8), 2.8)
    s = _t(u, 1.32, 1.8)
    if 0 < s < 1:
        _caja(p, -7.5 - 7 * s, 7 - 7 * s, 15 + 14 * s, 10 + 14 * s, q.bien, 1 - s, 5, 2.2)


@_m('tamano', 2.4, 1.1)
def _tamano(p, u, q):
    """La letra crece de una a otra."""
    e = 0.5 - 0.5 * math.cos(2 * math.pi * u / 2.4)
    alto = 13 + 18 * e
    _l(p, [(-22, 17), (22, 17)], q.c, 0.4, 2.2)
    _txt(p, 'A', -13, 17 - 6.5, 13, q.c, 0.5)
    _txt(p, 'A', 7, 17 - alto / 2, alto, q.a)


# ------------------------------------------------------------------------------------------------------------------------------ Efectos
@_m('gancho', 2.4, 0.42)
def _gancho(p, u, q):
    """El primer segundo: destello, golpe de zoom y rayos."""
    e = sale(_t(u, 0.10, 0.45)) * (1 - suave(_t(u, 1.7, 2.35)))
    r1 = _t(u, 0.10, 0.70)
    a = (1 - _t(u, 0.45, 1.1)) if u > 0.1 else 0
    for j in range(12):
        r = 2 * math.pi * (j + 0.5) / 12
        ini, fin_ = 17 + 5 * r1, 17 + 5 * r1 + 7 * (1 - 0.4 * r1)
        _l(p, [(math.cos(r) * ini, math.sin(r) * (ini + 5)), (math.cos(r) * fin_, math.sin(r) * (fin_ + 5))], q.b, a, 2.8)
    _marco(p, q, 26, 40)
    _b(p, -13, -20, 26, 40, q.a, 0.95 * a, 5.5)
    p.save()
    p.setClipRect(QRectF(-12, -19, 24, 38))
    _persona(p, 0, 7 + 5 * e, 1.0 + 0.65 * e, q.g if a < 0.4 else q.o)
    p.restore()


@_m('detras', 2.8, 1.6)
def _detras(p, u, q):
    """Las letras grandes suben por detrás de ti."""
    fin = 1 - _t(u, 2.45, 2.8)
    for j in range(4):
        e = bota(_t(u, 0.10 + 0.13 * j, 0.75 + 0.13 * j))
        _b(p, -23.6 + j * 12.0, -13 + 34 * (1 - e), 11, 24, q.a, fin * min(1, e * 2), 2.6)
    _persona(p, 0, 10, 1.32, q.p, 0.9)
    _persona(p, 0, 11, 1.22, q.c if q.uno else ap.mezcla(q.g, q.c, 0.45))


@_m('emojis', 1.8, 0.55)
def _emojis(p, u, q):
    """El emoji salta al lado de tus palabras."""
    v = (u % 0.9) / 0.9
    alto = 4 * v * (1 - v)
    g = max(0.0, 1 - min(v, 1 - v) / 0.12)
    _cara(p, 0, -1.5 - 11.5 * alto + 1.6 * g, 10, q, 1, 1 + 0.14 * g, 1 - 0.18 * g, 1.0 if u > 0.9 and 0.2 < v < 0.75 else 0.0)
    _bc(p, 0, 16, 38 + 2 * g, 9 - 1.4 * g, q.c, 0.95, 3)


@_m('pildora', 2.8, 1.8)
def _pildora(p, u, q):
    """Debajo del caption nace una píldora con su icono y su dato."""
    fin = 1 - suave(_t(u, 2.4, 2.75))
    s, w = bota(_t(u, 0.10, 0.45)) * fin, sale(_t(u, 0.38, 0.85)) * fin
    _bc(p, -5, -15, 22, 6, q.c, 0.5)
    _bc(p, 12, -15, 8, 6, q.c, 0.5)
    ancho = 18 * s + 27 * w
    _bc(p, 0, 4, ancho, 18 * s, q.a, 1)
    x = -ancho / 2 + 9
    _o(p, x, 4, 5.6 * s, q.o)
    _estrella(p, x, 4, 4.2 * s, q.b)
    e = sale(_t(u, 0.70, 1.10)) * fin
    _b(p, x + 9, -1.4, 21 * e, 4.4, q.o, 0.95)
    _b(p, x + 9, 5.4, 13 * e, 3.2, q.o, 0.55)


@_m('kit', 3.0, 1.9)
def _kit(p, u, q):
    """El título y la lista, punto por punto."""
    fin = 1 - _t(u, 2.65, 3.0)
    s = bota(_t(u, 0.05, 0.5)) * fin
    _bc(p, -16, -15, 13 * s, 13 * s, q.b, 1, 3.4)
    _b(p, -6, -18.4, 27 * sale(_t(u, 0.2, 0.55)) * fin, 7, q.c, 0.95, 2.4)
    for j in range(3):
        e = bota(_t(u, 0.45 + 0.28 * j, 1.0 + 0.28 * j)) * fin
        x, y = -22.5 - 20 * (1 - e), -4.5 + j * 9.8
        _b(p, x, y, 45 - 7 * (j % 2), 8.2, q.a, min(1.0, e * 1.6) * (1 if j != 1 else 0.7), 3)
        _o(p, x + 4.8, y + 4.1, 2.1, q.o, min(1.0, e * 1.6))


@_m('ritmo', 3.0, 0.42)
def _ritmo(p, u, q):
    """La voz con silencios: se quitan y todo se junta."""
    e = sale(_t(u, 0.65, 1.15)) * (1 - suave(_t(u, 2.5, 3.0)))
    for g in (-1, 0, 1):
        cx = g * (17.6 - 6.4 * e)
        for j in range(3):
            h = 8 + 21 * _onda_voz(g * 3 + j + 4)
            _bc(p, cx + (j - 1) * 3.75, 0, 2.7, h, q.a, 1)
    a = (1 - _t(e, 0.2, 0.8))
    for lado in (-1, 1):
        x = lado * 8.8
        _bc(p, x, 0, 4.6 * (1 - e) + 0.4, 26, q.mal, 0.40 * a, 2)
        empuja = 1.6 * math.sin(u * 14) if u < 0.65 else 0.0
        _l(p, [(x - 5.0 + empuja, -21.5), (x - 1.8 + empuja, -18.8), (x - 5.0 + empuja, -16.1)], q.mal, a, 2.2)
        _l(p, [(x + 5.0 - empuja, -21.5), (x + 1.8 - empuja, -18.8), (x + 5.0 - empuja, -16.1)], q.mal, a, 2.2)
    s = _t(u, 1.05, 1.6)
    if 0 < s < 1:
        _caja(p, -17 - 5 * s, -16 - 4 * s, 34 + 10 * s, 32 + 8 * s, q.a, 1 - s, 7, 2.2)


@_m('ritmo_igual', 3.0, 1.45)
def _ritmo_igual(p, u, q):
    """La aguja pasa por todo, también por los silencios: no se quita nada."""
    x = -23.5 + 47 * _t(u, 0.05, 2.9)
    for g in (-1, 0, 1):
        for j in range(3):
            xj = g * 17.6 + (j - 1) * 3.75
            h = 8 + 21 * _onda_voz(g * 3 + j + 4)
            _bc(p, xj, 0, 2.7, h, q.c, 0.4)
            _bc(p, xj, 0, 2.7, h, q.a, 1 - _t(u, 2.75, 3.0) if xj < x else 0)
    for lado in (-1, 1):
        for j in (-1, 0, 1):
            _o(p, lado * 8.8 + j * 2.1, 0, 0.9, q.c, 0.9 if lado * 8.8 < x else 0.4)
    a = min(_t(u, 0.0, 0.15), 1 - _t(u, 2.85, 3.0))
    _b(p, x - 1, -21, 2, 42, q.b, a)
    _o(p, x, -21, 3.0, q.b, a)


def _cuarto(p, x, y, r, c, a=1.0):
    """Una luz que entra por una esquina."""
    if a > 0.01 and r > 0.5:
        for k, al in ((1.0, 0.35), (0.72, 0.5), (0.45, 0.95)):
            _o(p, x, y, r * k, c, a * al)


@_m('color_luz', 2.7, 0.42)
def _color_luz(p, u, q):
    """La luz de la intro cambia de color."""
    viene, va, f = _tres(u, 0.9, q)
    _marco(p, q, 33, 45)
    p.save()
    p.setClipRect(QRectF(-15.4, -21.4, 30.8, 42.8))
    e = suave(_t(f, 0.05, 0.75))
    _cuarto(p, 15, -21, 33 * (1 - 0.3 * e), viene, 1 - _t(f, 0.35, 0.75))
    _cuarto(p, 15, -21, 33 * e, va)
    _persona(p, -2, 13, 1.25, q.f, 0.55)
    _persona(p, -2, 14, 1.25, q.g)
    p.restore()


@_m('segundo_color', 2.6, 1.5)
def _segundo(p, u, q):
    """A la primera luz se le suma otra por la otra esquina."""
    e = bota(_t(u, 0.15, 0.85)) * (1 - suave(_t(u, 2.1, 2.6)))
    _marco(p, q, 33, 45)
    p.save()
    p.setClipRect(QRectF(-15.4, -21.4, 30.8, 42.8))
    _cuarto(p, 15, -21, 25, q.a, 0.9)
    _cuarto(p, -15, 21, 30 * e, q.b)
    _persona(p, 0, 9, 1.05, q.f, 0.55)
    _persona(p, 0, 10, 1.05, q.g)
    p.restore()


@_m('color_efecto', 2.7, 0.40)
def _color_efecto(p, u, q):
    """El aura de tu silueta cambia de color."""
    viene, va, f = _tres(u, 0.9, q)
    e = suave(_t(f, 0.1, 0.7))
    g = 9 + 2.5 * math.sin(math.pi * f)
    _contorno(p, 0, 9, 1.25, viene, 1 - e, g)
    _contorno(p, 0, 9, 1.25, va, 1, g, e)
    _persona(p, 0, 9, 1.25, ap.mezcla(q.g, q.o, 0.35) if not q.uno else q.o)


@_m('brillo_chispas', 2.4, 0.9)
def _brillo(p, u, q):
    """Las chispas y el brillo del emoji."""
    _aro(p, 0, 2, 15.5 + 1.8 * math.sin(2 * math.pi * u / 2.4), q.a, 0.6, 2.4)
    _cara(p, 0, 2, 11.5, q)
    for j, (x, y, r) in enumerate(((-16, -14, 8.5), (17, -10, 7.0), (13, 18, 5.5))):
        v = 0.5 + 0.5 * math.sin(2 * math.pi * (u / 2.4 + j / 3.0))
        _estrella(p, x, y, r * (0.45 + 0.55 * v), q.a, 1, 45 * v)


def _pildora_color(p, q, u, cual):
    viene, va, f = _tres(u, 0.9, q)
    e = suave(_t(f, 0.12, 0.70))
    if cual == 'fondo':
        _bc(p, 0, 0, 46, 24, viene, 1, 9)
        p.save()
        p.setClipRect(QRectF(-23, -12, 46 * e, 24))
        _bc(p, 0, 0, 46, 24, va, 1, 9)
        p.restore()
    else:
        _bc(p, 0, 0, 46, 24, q.f if not q.uno else None, 1, 9)
        _caja(p, -23, -12, 46, 24, q.c, 0.5, 9, 2.0)
    s = 1 + 0.5 * _pulso(f, 0.1, 0.7) if cual == 'acento' else 1
    _o(p, -12, 0, 6 * s, (va if e > 0.5 else viene) if cual == 'acento' else q.o if cual == 'fondo' else q.c, 1 if cual == 'acento' else 0.55)
    if cual == 'texto':
        ky = abs(math.cos(math.pi * e))
        _txt(p, 'Aa', 7.5, 0, 13, va if e > 0.5 else viene, 1, 'negrita', max(0.05, ky))
    else:
        tinta = q.o if cual == 'fondo' else q.c
        _b(p, -2, -5.4, 18, 4.4, tinta, 0.85)
        _b(p, -2, 2.2, 12, 3.6, tinta, 0.5)


@_m('color_fondo', 2.7, 0.36)
def _color_fondo(p, u, q):
    """El fondo de la píldora se tiñe."""
    _pildora_color(p, q, u, 'fondo')


@_m('color_texto', 2.7, 0.0)
def _color_texto(p, u, q):
    """La letra cambia de color."""
    _pildora_color(p, q, u, 'texto')


@_m('color_acento', 2.7, 0.0)
def _color_acento(p, u, q):
    """El detalle cambia de color; lo demás, igual."""
    _pildora_color(p, q, u, 'acento')


@_m('sonido_intro', 2.6, 1.25)
def _sonido_intro(p, u, q):
    """El sonido sube y sube, y acaba en golpe."""
    v = _t(u, 0.05, 1.0)
    fin = 1 - suave(_t(u, 2.2, 2.6))
    for j in range(8):
        lleva = _t(v * 9.0, j, j + 1.4)
        h = (4 + 0.62 * (j + 1) ** 1.85) * (0.88 + 0.12 * math.sin(u * 13 + j * 1.3)) if u < 2.2 else 4 + 0.62 * (j + 1) ** 1.85
        _b(p, -23 + j * 4.7, 20 - h * lleva * fin - 1.5, 3.4, h * lleva * fin + 1.5, q.a, 0.45 + 0.55 * j / 7.0, 1.6)
    s = bota(_t(u, 0.95, 1.45)) * fin
    _estrella(p, 17, -11, 9.5 * s, q.b, 1, 45 * (1 - s))
    k = _t(u, 0.98, 1.55)
    if 0 < k < 1:
        _aro(p, 17, -11, 6 + 12 * k, q.b, 1 - k, 2.2)


def _altavoz(p, q, c, a=1.0):
    _pol(p, [(-20, -6), (-13, -6), (-4, -14), (-4, 14), (-13, 6), (-20, 6)], c, a, 3)


@_m('sonido', 1.8, 0.75)
def _sonido(p, u, q):
    """El altavoz suelta sus ondas."""
    _altavoz(p, q, q.c)
    for j in range(3):
        v = _t(u, 0.10 + 0.22 * j, 0.40 + 0.22 * j) * (1 - _t(u, 1.25 + 0.1 * j, 1.65 + 0.05 * j))
        _arco(p, -3, 0, 8.5 + 6.6 * j, -48, 96, q.a, v * (1 - 0.18 * j), 3.4)


@_m('sin_sonido', 2.0, 0.9)
def _sin_sonido(p, u, q):
    """El altavoz, tachado."""
    fin = 1 - _t(u, 1.7, 2.0)
    _altavoz(p, q, q.c, 0.55)
    _l(p, [(5, -7), (5 + 14 * _t(u, 0.10, 0.30), -7 + 14 * _t(u, 0.10, 0.30))], q.mal, fin if u > 0.1 else 0, 3.6)
    _l(p, [(19, -7), (19 - 14 * _t(u, 0.30, 0.50), -7 + 14 * _t(u, 0.30, 0.50))], q.mal, fin if u > 0.3 else 0, 3.6)


@_m('zoom', 2.6, 1.3)
def _zoom(p, u, q):
    """El encuadre se cierra sobre tu cara."""
    e = suave(_t(u, 0.15, 0.85)) * (1 - suave(_t(u, 1.95, 2.55)))
    _b(p, -23, -18, 46, 36, q.f, 1, 5)
    p.save()
    p.setClipRect(QRectF(-23, -18, 46, 36))
    k = 0.85 + 1.15 * e
    _persona(p, 0, 7 * k - 1.0 * e, k, q.g)
    p.restore()
    dx, dy = 22 - 7 * e, 17 - 4.5 * e
    for sx in (-1, 1):
        for sy in (-1, 1):
            _l(p, [(sx * dx, sy * (dy - 7)), (sx * dx, sy * dy), (sx * (dx - 7), sy * dy)], q.a, 1, 3.0)


def _donde(p, q, u, cual):
    """En qué parte del cuadro sale el emoji."""
    _marco(p, q, 33, 45)
    _persona(p, 0, -1, 0.95, q.g)
    lado = cual == 'junto'
    _bc(p, -4 if lado else 0, 14, 16 if lado else 22, 6.4, q.c, 0.95, 2)
    x, y = {'junto': (9.5, 13.5), 'encima': (0, 5.0), 'cabeza': (10.5, -12.5)}[cual]
    v = _t(u, 0.05, 0.75)
    s = min(1.0, v * 5) * (1 - suave(_t(u, 1.6, 1.9)))
    _cara(p, x, y - 10 * (1 - bota(v)) if v < 1 else y, 6.4 * s, q)


@_m('donde_junto', 2.0, 1.2)
def _d_junto(p, u, q):
    _donde(p, q, u, 'junto')


@_m('donde_encima', 2.0, 1.2)
def _d_encima(p, u, q):
    _donde(p, q, u, 'encima')


@_m('donde_cabeza', 2.0, 1.2)
def _d_cabeza(p, u, q):
    _donde(p, q, u, 'cabeza')


@_m('donde_auto', 3.0, 0.72)
def _d_auto(p, u, q):
    """El emoji va buscando el mejor sitio."""
    _marco(p, q, 33, 45)
    _persona(p, 0, -1, 0.95, q.g)
    _bc(p, -3, 14, 17, 6.4, q.c, 0.95, 2)
    sitios = ((10.5, 13.0), (0.0, 4.5), (10.5, -12.5))
    k, f = int(u) % 3, u % 1.0
    e = suave(_t(f, 0.62, 1.0))
    (x0, y0), (x1, y1) = sitios[k], sitios[(k + 1) % 3]
    for x, y in sitios:
        _aro(p, x, y, 5.0, q.b, 0.55, 1.5)
    _cara(p, x0 + (x1 - x0) * e, y0 + (y1 - y0) * e - 8 * math.sin(math.pi * e), 6.2, q)


def _fuerza(p, q, u, n):
    """Cuánto se mueve el emoji: 1, 2 o 3."""
    w = 2 * math.pi * u / 1.6 * 2
    alto = (1.6, 5.0, 9.5)[n - 1]
    y = -abs(math.sin(w / 2)) * alto + alto * 0.35
    g = max(0.0, 1 - abs(math.sin(w / 2)) / 0.3) * (0.0, 0.08, 0.18)[n - 1]
    _cara(p, 0, y, 10, q, 1, 1 + g, 1 - g)
    for j in range(3):
        for lado in (0, 180):
            _arco(p, 0, 0, 13.5 + 4.4 * j, lado - 26, 52, q.a if j < n else q.c, 1 if j < n else 0.16, 2.6)


@_m('fuerza_suave', 1.6, 0.4)
def _f1(p, u, q):
    _fuerza(p, q, u, 1)


@_m('fuerza_media', 1.6, 0.4)
def _f2(p, u, q):
    _fuerza(p, q, u, 2)


@_m('fuerza_fuerte', 1.6, 0.4)
def _f3(p, u, q):
    _fuerza(p, q, u, 3)


@_m('ver_otra_vez', 1.8, 0.0)
def _otra_vez(p, u, q):
    """La flecha da la vuelta y vuelve a empezar."""
    g = 360 * suave(_t(u, 0.05, 0.95))
    with _en(p, 0, 0, 1, g):
        _arco(p, 0, 0, 18, 60, 290, q.a, 1, 3.8)
        _pol(p, [(4.5, -22.5), (4.5, -10.5), (13.5, -16.5)], q.a, 1, 1.6)
    s = 1 + 0.25 * _pulso(u, 0.85, 1.3)
    _pol(p, [(-4.5 * s, -7 * s), (-4.5 * s, 7 * s), (7.5 * s, 0)], q.c, 1, 2.4)


@_m('usar', 2.0, 1.2)
def _usar(p, u, q):
    """El visto bueno."""
    s = 1 - 0.22 * _pulso(u, 0.0, 0.25) + 0.12 * _pulso(u, 0.2, 0.5)
    _o(p, 0, 0, 19 * s, q.a)
    _palomita(p, 0, 0.6, 1.75, q.o, 1 if u < 1.7 else 1 - _t(u, 1.7, 1.85), _t(u, 0.15, 0.50) if u < 1.85 else 0, 5.0)
    if u >= 1.85:
        _palomita(p, 0, 0.6, 1.75, q.o, 0, 0, 5.0)
    k = _t(u, 0.18, 0.7)
    if 0 < k < 1:
        _aro(p, 0, 0, 19 + 5 * k, q.a, 1 - k, 2.4)


@_m('elegir_video', 2.6, 1.1)
def _elegir_video(p, u, q):
    """El video cae en su marco."""
    v = _t(u, 0.10, 0.85)
    fin = 1 - _t(u, 2.25, 2.6)
    _caja(p, -22, -15, 44, 32, q.c, 0.4, 5, 2.0)
    with _en(p, 0, 1 - 42 * caida(v), 1, 10 * caida(v)):
        _bc(p, 0, 0, 38, 26, q.a, fin, 4)
        s = 1 + 0.25 * _pulso(u, 0.8, 1.3)
        _pol(p, [(-4 * s, -6.4 * s), (-4 * s, 6.4 * s), (6.8 * s, 0)], q.o, fin, 2.2)


# ------------------------------------------------------------------------------------------------------------------------------ Ajustes y ventanas
def _mini_interruptor(p, x, y, v, q):
    _bc(p, x, y, 30, 15, q.c, 0.30)
    _bc(p, x, y, 30, 15, q.a, v)
    _o(p, x - 7.5 + 15 * v, y, 5.4, q.c if v < 0.5 or q.uno else q.o)


@_m('general', 2.6, 1.0)
def _general(p, u, q):
    """Interruptores: uno se enciende y otro se apaga."""
    e = suave(_t(u, 0.15, 0.55)) * (1 - suave(_t(u, 1.75, 2.15)))
    _mini_interruptor(p, 0, -10, 1 - e, q)
    _mini_interruptor(p, 0, 10, e, q)


@_m('apariencia', 2.7, 0.40)
def _apariencia(p, u, q):
    """La ventana del programa se viste de otro color."""
    viene, va, f = _tres(u, 0.9, q)
    e = suave(_t(f, 0.05, 0.80))

    def ventana(c):
        _bc(p, 0, 0, 46, 36, c, 1, 6)
        _bc(p, 0, -12.6, 17, 5.4, q.o, 0.85)
        _b(p, -18, -5.5, 14, 18, q.o, 0.85, 3)
        _b(p, 0, -5.5, 18, 8, q.o, 0.45, 2.6)
        _b(p, 0, 5.2, 18, 7.3, q.o, 0.45, 2.6)
    ventana(viene)
    if e > 0:
        p.save()
        p.setClipRect(QRectF(-24, -24, 48 * e, 48))
        ventana(va)
        p.restore()
        x = -24 + 48 * e
        _l(p, [(x, -21), (x, 21)], q.c, math.sin(math.pi * e), 2.6)


@_m('tutoriales', 2.8, 0.0)
def _tutoriales(p, u, q):
    """Se le da al play y la clase avanza."""
    toca = _pulso(u, 0.35, 0.65)
    v = _t(u, 0.55, 2.35)
    fin = 1 - _t(u, 2.45, 2.75)
    _b(p, -23, -18, 46, 31, q.f if not q.uno else None, 1, 5)
    _caja(p, -23, -18, 46, 31, q.c, 0.6, 5, 2.2)
    s = 1 - 0.18 * toca
    a = 1 - _t(u, 0.55, 0.8) if u < 2.4 else 1 - fin
    _o(p, 0, -2.5, 10 * s, q.a, a)
    _pol(p, [(-3 * s, -7.3 * s), (-3 * s, 2.3 * s), (5.4 * s, -2.5)], q.o, a, 1.6)
    if 0.6 < u < 2.7:
        for j, (x, w) in enumerate(((-15, 30), (-15, 21), (-15, 26))):
            _b(p, x, -11 + 7 * j, w * sale(_t(v, 0.05 + 0.25 * j, 0.35 + 0.25 * j)), 3.8, q.c if j else q.b, fin)
    _b(p, -23, 18, 46, 4, q.c, 0.28)
    _b(p, -23, 18, 46 * v * fin, 4, q.a)
    lejos = 1 - suave(_t(u, 0.05, 0.40)) if u < 1.6 else 1.0
    _raton(p, 3 + 12 * lejos, 1 + 8 * lejos, q, 0.95, 1 - _t(u, 0.8, 1.1) if u < 2 else _t(u, 2.5, 2.8))


@_m('ayuda', 2.8, 1.9)
def _ayuda(p, u, q):
    """Preguntas y te contestan."""
    fin = 1 - suave(_t(u, 2.45, 2.8))
    s = bota(_t(u, 0.05, 0.5)) * fin
    if s > 0.02:
        with _en(p, -21, -4, s):
            _b(p, 0, -17, 27, 19, q.c, 1, 6)
            _pol(p, [(4, 0), (12, 0), (3, 7)], q.c, 1, 1.4)
            _txt(p, '?', 13.5, -7.5, 11.5, q.n)
    s = bota(_t(u, 0.85, 1.35)) * fin
    if s > 0.02:
        with _en(p, 22, 14, s):
            _b(p, -29, -14, 29, 19, q.p, 1 if not q.uno else 0, 7)
            _b(p, -28, -13, 28, 18, q.a, 1, 6)
            _pol(p, [(-12, 3), (-4, 3), (-3, 10)], q.a, 1, 1.4)
            _palomita(p, -14, -4, 0.95, q.o, 1, _t(u, 1.2, 1.6), 3.2)


@_m('licencia', 2.8, 0.62)
def _licencia(p, u, q):
    """La llave entra, gira y el candado se abre."""
    fin = suave(_t(u, 2.35, 2.75))
    entra = suave(_t(u, 0.10, 0.70)) * (1 - fin)
    gira = suave(_t(u, 0.75, 1.05)) * (1 - fin)
    ab = bota(_t(u, 1.05, 1.5)) * (1 - fin)
    with _en(p, -8.5, -3, 1, 0):
        _l(p, [(-0.0, -1 - 6 * ab), (0, -8 - 6 * ab)], q.c, 0.9, 4.2)
        c = QPainterPath(QPointF(0, -8 - 6 * ab))
        c.cubicTo(QPointF(0, -19 - 6 * ab), QPointF(17, -19 - 6 * ab), QPointF(17, -8 - 6 * ab))
        _pluma(p, q.c, 0.9, 4.2)
        p.drawPath(c)
        _l(p, [(17, -8 - 6 * ab), (17, -1 - (6 * ab if ab > 0.02 else 0))], q.c, 0.9, 4.2)
    _bc(p, 0, 9, 32, 25, q.a, 1, 6)
    _o(p, 0, 9, 5.4, q.o)
    x = 22 * (1 - entra)
    with _en(p, x, 9, 1, 90 * gira):
        _b(p, 0, -1.8, 17, 3.6, q.b, 1, 1.4)
        _aro(p, 20, 0, 5.0, q.b, 1, 3.4)
        _b(p, 2.5, 0, 3, 5.4, q.b, 1, 1)


@lru_cache(maxsize=1)
def _signo_idioma():
    """文, si el equipo tiene una letra que lo traiga; si no, Ж (la trae Inter)."""
    try:
        import qt_kit
        from PySide6.QtGui import QFontDatabase, QFontMetrics
        hay = set(QFontDatabase.families())
        if any(f in hay and QFontMetrics(QFont(f)).inFont('文') for f in qt_kit._respaldo_cjk()):
            return '文'
    except Exception:
        pass
    return 'Ж'


@_m('idioma', 2.6, 0.55)
def _idioma(p, u, q):
    """La letra se da la vuelta y es de otro idioma."""
    e = suave(_t(u, 0.75, 1.15)) - suave(_t(u, 2.15, 2.55))
    k = math.cos(math.pi * e)
    _b(p, -23, -19, 27, 25, q.c, 0.95, 6)
    _pol(p, [(-17, 4), (-9, 4), (-18, 11)], q.c, 0.95, 0)
    _txt(p, 'A', -9.5, -6.5, 13, q.n)
    with _en(p, 9, 7, (max(0.04, abs(k)), 1)):
        _bc(p, 0, 0, 30, 28, q.p, 1 if not q.uno else 0, 7)
        _bc(p, 0, 0, 28, 26, q.a, 1, 6)
        _txt(p, _signo_idioma() if k > 0 else 'Ñ', 0, -0.4, 14 if k > 0 else 13, q.o)


@_m('actualizar', 2.6, 0.50)
def _actualizar(p, u, q):
    """Lo nuevo baja, entra y queda puesto."""
    v = _t(u, 0.10, 0.85)
    e = 34 * caida(v)
    fin = 1 - _t(u, 2.2, 2.55)
    a = (1 - _t(u, 0.95, 1.15)) if u < 2.2 else 1 - fin
    y = 4 - e if u < 2.2 else -30
    _l(p, [(0, y - 18), (0, y + 1)], q.a, a, 4.4)
    _l(p, [(-7.5, y - 6), (0, y + 1.6), (7.5, y - 6)], q.a, a, 4.4)
    _bandeja(p, q)
    _palomita(p, 0, 1, 1.5, q.bien, fin if u > 1.05 else 0, _t(u, 1.05, 1.4), 4.4)


@_m('conexion', 2.6, 1.3)
def _conexion(p, u, q):
    """El enchufe entra y pasa la corriente."""
    e = sale(_t(u, 0.15, 0.6)) * (1 - suave(_t(u, 2.1, 2.55)))
    d = 7.5 * (1 - e)
    with _en(p, 0, 0, 1, -45):
        _b(p, -3 - d - 11, -9, 11, 18, q.c, 0.95, 4)
        _l(p, [(-14 - d, 0), (-24 - d, 0)], q.c, 0.95, 4.2)
        for y in (-4.4, 4.4):
            _l(p, [(-2 - d, y), (3.0 - d, y)], q.c, 0.95, 3.2)
        _b(p, 0 + d, -9, 11, 18, q.a, 1, 4)
        _l(p, [(11 + d, 0), (24 + d, 0)], q.a, 1, 4.2)
    s = _t(u, 0.55, 1.1)
    if 0 < s < 1:
        for ang in (20, 45, 70, 200, 225, 250):
            r = math.radians(ang)
            _l(p, [(math.cos(r) * (13 + 4 * s), -math.sin(r) * (13 + 4 * s)), (math.cos(r) * (17 + 7 * s), -math.sin(r) * (17 + 7 * s))], q.b, 1 - s, 2.6)


@_m('carpeta', 2.4, 1.1)
def _carpeta(p, u, q):
    """La carpeta se abre y asoma lo que guarda."""
    e = bota(_t(u, 0.10, 0.65)) * (1 - suave(_t(u, 1.95, 2.35)))
    _pol(p, [(-20, 14), (-20, -13), (-7, -13), (-3, -8), (18, -8), (18, 14)], q.c, 0.55 if not q.uno else 0.35, 0)
    _b(p, -12, 6 - 21 * e, 24, 20, q.b, 1, 3)
    _pol(p, [(-9 + 2, 15 - 21 * e - 4), (-9 + 2, 21 - 21 * e - 4), (0, 18 - 21 * e - 4)], q.o, _t(e, 0.3, 0.8), 1)
    _pol(p, [(-20 + 1 * e, 16), (-22 + 6 * e, -3 + 5 * e), (20 + 3 * e, -3 + 5 * e), (18 + 1 * e, 16)], q.a, 1, 3)


@_m('copiar', 2.2, 1.2)
def _copiar(p, u, q):
    """Una hoja se queda y otra igual sale de ella."""
    e = bota(_t(u, 0.10, 0.65)) * (1 - suave(_t(u, 1.8, 2.2)))
    for x, y, c in ((-6, -5, q.c), (-6 + 13 * e, -5 + 10 * e, q.a)):
        _bc(p, x, y, 27, 33, q.p, 1 if not q.uno else 0, 5)
        _bc(p, x, y, 24, 30, c, 1, 4)
        for j, w in enumerate((14, 14, 9)):
            _b(p, x - 7.5, y - 8.5 + j * 7, w, 3, q.n if c == q.c else q.o, 0.7)


@_m('enviar', 2.4, 0.0)
def _enviar(p, u, q):
    """El avión de papel despega y vuelve a por otro."""
    v = _t(u, 0.10, 0.75)
    w = sale(_t(u, 1.05, 1.75))
    if u < 0.9:
        x, y, a = 34 * v * v, -34 * v * v, 1 - _t(v, 0.7, 1.0)
    else:
        x, y, a = -30 * (1 - w), 30 * (1 - w), _t(u, 1.05, 1.25)
    for j in range(3):
        _l(p, [(x - 12 - 5 * j, y + 18 - 5 * j), (x - 17 - 5 * j, y + 23 - 5 * j)], q.b, _pulso(u, 0.05, 0.6) * a, 2.6)
    with _en(p, x, y):
        _pol(p, [(-19, -3), (19, -18), (5, 18), (-2, 4)], q.a, a, 2.4)
        _l(p, [(-2, 4), (12, -11)], q.o, a, 2.4)


@_m('buscar', 2.6, 1.35)
def _buscar(p, u, q):
    """La lupa recorre las líneas y encuentra una."""
    v = suave(_t(u, 0.10, 0.95))
    fin = 1 - _t(u, 2.2, 2.6)
    halla = _t(u, 0.95, 1.15) * fin
    for j, w in enumerate((30, 38, 24, 34)):
        _b(p, -21, -19 + j * 10.4, w, 5.6, q.a if j == 1 and halla > 0 else q.c, max(0.38, halla) if j == 1 else 0.38)
    x = -14 + 24 * v * fin
    y = 10 - 15 * math.sin(math.pi * 0.5 * v) * fin + (5 * math.sin(math.pi * v) if v < 1 else 0)
    _o(p, x, y, 9.6, q.f if not q.uno else None, 0.35)
    _aro(p, x, y, 9.6, q.b, 1, 3.2)
    _l(p, [(x + 7.2, y + 7.2), (x + 13, y + 13)], q.b, 1, 4.4)


@_m('favorito', 2.0, 0.9)
def _favorito(p, u, q):
    """La estrella se llena."""
    e = bota(_t(u, 0.15, 0.65)) * (1 - suave(_t(u, 1.6, 2.0)))
    pts = [(math.sin(math.pi * j / 5) * (19 if j % 2 == 0 else 8.6), 2 - math.cos(math.pi * j / 5) * (19 if j % 2 == 0 else 8.6)) for j in range(10)]
    _l(p, pts + [pts[0]], q.b, 1, 2.8)
    if e > 0.03:
        with _en(p, 0, 2, e):
            _pol(p, [(x, y - 2) for x, y in pts], q.b, 1, 2.6)


@_m('regalo', 2.6, 1.0)
def _regalo(p, u, q):
    """La tapa salta y sale la sorpresa."""
    e = bota(_t(u, 0.20, 0.75)) * (1 - suave(_t(u, 2.05, 2.5)))
    _estrella(p, 0, 2 - 15 * e, 10 * min(1, e * 1.3), q.b, _t(e, 0.05, 0.3), 45 * e)
    _estrella(p, -13, 0 - 13 * e, 5.5 * e, q.d, _t(e, 0.05, 0.3))
    _estrella(p, 13, 1 - 11 * e, 5 * e, q.d, _t(e, 0.05, 0.3))
    _b(p, -16, 1, 32, 20, q.a, 1, 3.4)
    _b(p, -2.6, 1, 5.2, 20, q.o, 0.6, 0.6)
    with _en(p, 18, 0, 1, 28 * e):
        _b(p, -37, -8 - 4 * e, 38, 8, q.a, 1, 2.6)
        _b(p, -20.6, -8 - 4 * e, 5.2, 8, q.o, 0.6, 0.6)


@_m('guia', 3.0, 1.75)
def _guia(p, u, q):
    """El punto recorre el camino, parada a parada."""
    P = [(-18, 14), (-6, -8), (7, 8), (19, -13)]
    v = suave(_t(u, 0.15, 1.9)) * 3.0
    fin = 1 - _t(u, 2.6, 3.0)
    _l(p, P, q.c, 0.32, 3.0)
    k = min(2, int(v))
    f = min(1.0, v - k)
    x, y = P[k][0] + (P[k + 1][0] - P[k][0]) * f, P[k][1] + (P[k + 1][1] - P[k][1]) * f
    _l(p, P[:k + 1] + [(x, y)], q.a, fin, 3.4)
    for j, (px, py) in enumerate(P):
        hecho = v >= j - 0.02 if j else True
        s = 1 + 0.5 * max(0.0, 1 - abs(v - j) / 0.35) if hecho else 1
        _o(p, px, py, 4.6 * s, q.p if not q.uno else None)
        _o(p, px, py, 3.7 * s, q.c, 0.45)
        _o(p, px, py, 3.7 * s, q.a, (fin if j else 1) if hecho else 0)
    if fin > 0.02:
        _o(p, x, y, 5.4, q.b, fin * _t(u, 0.0, 0.15))


@_m('web', 2.4, 0.0)
def _web(p, u, q):
    """El globo gira."""
    v = u / 2.4
    _aro(p, 0, 0, 19, q.c, 0.95, 3.0)
    _l(p, [(-18, 0), (18, 0)], q.c, 0.5, 2.2)
    for j in range(4):
        r = math.pi * ((v + j / 4.0) % 1.0)
        x = 19 * math.cos(r)
        c = QPainterPath(QPointF(0, -19))
        c.cubicTo(QPointF(x * 1.33, -11), QPointF(x * 1.33, 11), QPointF(0, 19))
        _pluma(p, q.a, 0.35 + 0.65 * math.sin(r), 2.4)
        p.drawPath(c)


@_m('abrir_ventana', 2.4, 1.2)
def _abrir_ventana(p, u, q):
    """La ventana del editor se abre desde su icono."""
    e = bota(_t(u, 0.20, 0.75)) * (1 - suave(_t(u, 1.95, 2.35)))
    _bc(p, 0, 19, 26, 7, q.c, 0.30)
    _bc(p, 0, 19, 7, 5 + 2 * _pulso(u, 0.0, 0.3), q.a, 1, 2)
    if e > 0.02:
        with _en(p, 0, 14 - 17 * e, e):
            _bc(p, 0, 0, 44, 29, q.a, 1, 5)
            _b(p, -18, -10.5, 23, 13, q.o, 0.85, 2)
            _b(p, 8, -10.5, 10, 13, q.o, 0.45, 2)
            _b(p, -18, 5.4, 15, 5, q.b, 1, 1.6)
            _b(p, -1.5, 5.4, 19.5, 5, q.o, 0.55, 1.6)


@_m('atajos', 2.0, 0.0)
def _atajos(p, u, q):
    """Una tecla que se pulsa."""
    for x, letra, t0 in ((-11.5, 'A', 0.15), (11.5, '1', 0.75)):
        g = _pulso(u, t0, t0 + 0.4)
        _bc(p, x, 4, 20, 22, q.c, 0.35, 5)
        _bc(p, x, -1 + 4 * g, 20, 21, q.a if g > 0.2 else q.c, 1, 5)
        _txt(p, letra, x, -1 + 4 * g, 9.4, q.n)


@_m('musica', 2.4, 0.6)
def _musica(p, u, q):
    """La música baja cuando hablas y vuelve a subir."""
    habla = suave(_t(u, 0.7, 1.0)) * (1 - suave(_t(u, 1.7, 2.1)))
    for j in range(9):
        h = (7 + 17 * abs(math.sin(j * 1.3 + 2 * math.pi * u / 2.4))) * (1 - 0.72 * habla)
        _b(p, -22 + j * 5, 20 - h, 3.6, h, q.a, 0.9, 1.4)
    _nota(p, 0, -13, 1.2, q.b, 1 - habla)
    if habla > 0.01:
        for j in range(4):
            _bc(p, -9 + j * 6, -12, 3.6, 5 + 11 * _onda_voz(j + int(u * 9)) * habla, q.c, habla)


# ------------------------------------------------------------------------------------------------------------------------------ la isla: de línea y de un color
@_m('nav_inicio', 1.1, 0.0)
def _nav_inicio(p, u, q):
    """La casa salta, abre la puerta y dentro está el play."""
    x = _t(u, 0.0, 0.55)
    salto = 4 * x * (1 - x)
    g = _pulso(u, 0.48, 0.72)
    with _en(p, 0, 18 - 6 * salto, (1 + 0.06 * g, 1 - 0.09 * g)):
        _l(p, [(-19, -18), (0, -35), (19, -18)], q.a, 1, 4.2)
        _l(p, [(-14, -22), (-14, 0), (14, 0), (14, -22)], q.a, 1, 4.2)
        v = _pulso(u, 0.15, 1.05)
        if v > 0.02:
            _pol(p, [(-4 * v, -9 - 6.5 * v), (-4 * v, -9 + 6.5 * v), (7 * v, -9)], q.a, 1, 2)
        if v < 0.98:
            _l(p, [(0, -1), (0, -9 + 8 * v)], q.a, 1 - v, 4.2)


@_m('nav_estilo', 1.1, 0.0)
def _nav_estilo(p, u, q):
    """El carrusel de estilos corre una carta."""
    e = suave(_t(u, 0.05, 0.65))
    for j in range(-2, 3):
        pos = j - e + (1 if e >= 1 else 0)
        if u >= 0.65:
            pos = j
        c = max(0.0, 1 - abs(pos))
        a = 1 - _t(abs(pos), 1.05, 1.7)
        w, h = 7 + 12 * c, 24 + 11 * c
        _caja(p, pos * 17.5 - w / 2, -h / 2, w, h, q.a, a, 2.5 + 1.8 * c, 4.0)
        if c > 0.3:
            _l(p, [(pos * 17.5 - 3.2 * c, 8), (pos * 17.5 + 3.2 * c, 8)], q.a, _t(c, 0.3, 0.9), 3.8)


@_m('nav_corrector', 1.3, 0.0)
def _nav_corrector(p, u, q):
    """La falta se endereza bajo la palabra."""
    v = _t(u, 0.10, 0.55) * (1 - _t(u, 1.0, 1.3))
    g = _pulso(u, 0.05, 0.45)
    _txt(p, 'A', -8.5, -5 - 3 * g, 25, q.a)
    _txt(p, 'a', 12.5, -5 - 3 * _pulso(u, 0.15, 0.55), 25, q.a)
    _ondulada(p, -20, 17, 40, q.a, 1, v, 3.6, 2.8)


@_m('nav_efectos', 1.2, 0.0)
def _nav_efectos(p, u, q):
    """La varita da un golpe y saltan las chispas."""
    g = -26 * _pulso(u, 0.0, 0.32) + 14 * _pulso(u, 0.28, 0.6)
    with _en(p, -17, 18, 1, g):
        _l(p, [(0, 0), (23, -23)], q.a, 1, 5.4)
        _l(p, [(16, -23), (23, -16)], q.a, 1, 0.1)
    v = _pulso(u, 0.30, 1.1)
    _estrella(p, 14, -14, 9 + 5 * v, q.a, 1, 60 * v)
    _estrella(p, -9, -14, 5 + 3.4 * _pulso(u, 0.38, 1.1), q.a)
    _estrella(p, 16, 10, 5 + 3.4 * _pulso(u, 0.46, 1.2), q.a)


@lru_cache(maxsize=1)
def _engranaje():
    s, n = QPainterPath(), 8
    for j in range(n * 4):
        r = 2 * math.pi * (j - 0.5) / (n * 4)
        largo = 20.5 if j % 4 in (0, 1) else 15.6
        pt = QPointF(math.cos(r) * largo, math.sin(r) * largo)
        s.moveTo(pt) if j == 0 else s.lineTo(pt)
    s.closeSubpath()
    return s


@_m('nav_ajustes', 1.1, 0.0)
def _nav_ajustes(p, u, q):
    """El engranaje avanza un diente y encaja."""
    with _en(p, 0, 0, 1, 90 * bota(_t(u, 0.0, 0.95)) if u < 1.1 else 0):
        _pluma(p, q.a, 1, 4.0)
        p.drawPath(_engranaje())
        _aro(p, 0, 0, 6.6, q.a, 1, 4.0)


@_m('nav_registro', 1.3, 0.0)
def _nav_registro(p, u, q):
    """La lista se escribe otra vez, línea a línea."""
    for j in range(3):
        v = 1 - _pulso(u, 0.0, 0.2) if u < 0.1 else sale(_t(u, 0.12 + 0.18 * j, 0.5 + 0.18 * j)) if u < 1.2 else 1
        y = -13 + j * 13
        _o(p, -17, y, 3.0 * (0.4 + 0.6 * v), q.a)
        _l(p, [(-7, y), (-7 + 25 * max(0.02, v), y)], q.a, 1, 4.2)


CLAVES = tuple(_TODOS)
GENERO = {'auto': 'gen_auto', 'general': 'gen_general', 'inmobiliaria': 'gen_inmobiliaria', 'boda': 'gen_boda', 'xv': 'gen_xv', 'restaurante': 'gen_restaurante',
          'bts': 'gen_bts'}
PERSONA = {'auto': 'persona_auto', 'ia': 'persona_auto', 'fino': 'persona_auto', 'magic': 'persona_magic', 'no': 'persona_no'}
DENSIDAD = {'sobria': 'anim_sobria', 'media': 'anim_media', 'espectaculo': 'anim_espectaculo'}
SECCION = {'gancho': 'gancho', 'detras': 'detras', 'emoji': 'emojis', 'pildora': 'pildora', 'motions_completo': 'motions_completo', 'kit': 'kit', 'ritmo': 'ritmo'}
HUECO = {('gancho', 'acento'): 'color_luz', ('gancho', 'acento2'): 'segundo_color', ('detras', 'acento'): 'color_efecto', ('emoji', 'acento'): 'brillo_chispas',
         'fondo': 'color_fondo', 'texto': 'color_texto', 'acento': 'color_acento', 'acento2': 'segundo_color', 'sonido': 'sonido_intro', 'zoom': 'zoom'}
DONDE = {'auto': 'donde_auto', 'lado': 'donde_junto', 'encima': 'donde_encima', 'cabeza': 'donde_cabeza'}
FUERZA = {'suave': 'fuerza_suave', 'media': 'fuerza_media', 'fuerte': 'fuerza_fuerte'}


def ciclo(clave):
    return _TODOS[clave][1]


def quieto(clave):
    return _TODOS[clave][2]


_QUIETOS = {}                            # (clave, píxeles, colores) → el cuadro quieto ya pintado


def dibujar_quieto(p, clave, rect, q=None, a=1.0):
    """El cuadro de reposo, ya pintado en un pixmap (la isla y los chips de Inicio se repintan con cada cuadro de la escena de detrás: así no se vuelven a
    dibujar). Nítido: a los píxeles de la pantalla y en píxeles enteros."""
    if clave not in _TODOS or a <= 0.01:
        return False
    q, r, m = q or paleta(), QRectF(rect), p.worldTransform()
    lado, dpr = min(r.width(), r.height()), float(p.device().devicePixelRatioF())
    px = int(round(lado * m.m11() * dpr))
    if m.m12() or m.m21() or not 8 <= px <= 260:
        return dibujar(p, clave, r, _TODOS[clave][2], q, a)
    k = (clave, px, q.firma)
    pm = _QUIETOS.get(k)
    if pm is None:
        if len(_QUIETOS) > 500:
            _QUIETOS.clear()
        pm = QPixmap(px, px)
        pm.fill(Qt.GlobalColor.transparent)
        l = QPainter(pm)
        dibujar(l, clave, QRectF(0, 0, px, px), _TODOS[clave][2], q)
        l.end()
        _QUIETOS[k] = pm
    c, f = r.center(), m.m11() * dpr
    if pm.devicePixelRatio() != f:
        pm.setDevicePixelRatio(f)
    x, y = c.x() - lado / 2.0, c.y() - lado / 2.0
    o = p.deviceTransform().map(QPointF(x, y))
    en = QPointF(x + (round(o.x()) - o.x()) / f, y + (round(o.y()) - o.y()) / f)
    if a >= 0.995:
        p.drawPixmap(en, pm)
    else:
        antes = p.opacity()
        p.setOpacity(antes * a)
        p.drawPixmap(en, pm)
        p.setOpacity(antes)
    return True


def dibujar(p, clave, rect, t, q=None, a=1.0, entero=False):
    """`t`: segundos (de cualquier tamaño: se repite solo). Lo que se sale de `rect` se desvanece en su borde (borde_suave), salvo con `entero`."""
    de = _TODOS.get(clave)
    if de is None or a <= 0.01:
        return False
    f, dura, _quieto = de
    r = QRectF(rect)
    if not entero:
        m = borde_suave.sale(clave, lambda l, z, u: dibujar(l, clave, z, u, q, 1.0, True), dura, _quieto)
        if m[0]:
            lado = min(r.width(), r.height())
            e = m[1] * lado
            borde_suave.pintar(p, r, m[0] * lado, lambda l: dibujar(l, clave, r.adjusted(e, e, -e, -e), t, q, a, True))
            return True
    k = min(r.width(), r.height()) / LADO
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(r.center())
    p.scale(k, k)
    if a < 1.0:
        p.setOpacity(p.opacity() * a)
    f(p, t % dura, q or paleta())
    p.restore()
    return True


import motions_mas  # noqa: E402,F401  (v6.15: los del Registro, el asistente, Ayuda y Tutoriales se apuntan aquí)
