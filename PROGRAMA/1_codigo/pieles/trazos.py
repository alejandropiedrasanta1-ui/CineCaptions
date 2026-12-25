# CineCaptions · By Cinema Productions
# 1_codigo/pieles/trazos.py — v6.14: lo que comparten las pieles de Hélice y Astrolabio: curvas de movimiento, azar fijo, letra de cartel y marcas de esfera.
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QFont, QFontDatabase, QFontMetricsF, QImage, QPainterPath, QPolygonF, QTransform


# ---------------------------------------------------------------- curvas y azar fijo
def tramo(u, a=0.0, b=1.0):
    return max(0.0, min(1.0, (u - a) / (b - a)))


def sale(k):
    return 1 - (1 - k) ** 3


def salta(k, s=1.9):
    """Llega pasándose un poco y vuelve."""
    k -= 1
    return 1 + (s + 1) * k * k * k + s * k * k


def azar(n):
    v = math.sin(n * 12.9898 + 4.1) * 43758.5453
    return v - math.floor(v)


# ---------------------------------------------------------------- formas que se guardan
def _fuente(familia, alto=200):
    """La más negra de la familia; las que solo tienen un grueso (Anton, Instrument Serif), tal cual: engordarlas a la fuerza las emborrona."""
    f = QFont(familia)
    f.setPixelSize(alto)
    f.setWeight(QFont.Weight.Black if len(QFontDatabase.styles(familia)) > 1 or not QFontDatabase.hasFamily(familia) else QFont.Weight.Normal)
    return f


@lru_cache(maxsize=8)
def propia(archivo, si_no='Segoe UI'):
    """La familia de una letra de 2_recursos/fonts (se carga una vez)."""
    from sfx_rules import base_recursos
    f = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(base_recursos() / 'fonts' / archivo)))
    return f[0] if f else si_no


@lru_cache(maxsize=8)
def horneada(nombre):
    """Una imagen de 2_recursos/pieles, o None (entonces se pinta a mano, más despacio)."""
    from sfx_rules import base_recursos
    im = QImage(str(base_recursos() / 'pieles' / (nombre + '.jpg')))
    return None if im.isNull() else im.convertToFormat(QImage.Format.Format_RGB32)


def disco_horneado(p, c, R, nombre):
    """Un disco pintado de antemano, recortado en redondo. False si no está la imagen. (En la imagen, el disco ocupa todo el cuadro.)"""
    im = horneada(nombre)
    if im is None:
        return False
    b, k = QBrush(im), 2 * R / im.width()
    b.setTransform(QTransform().translate(c.x() - R, c.y() - R).scale(k, k))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(b)
    p.drawEllipse(QRectF(c.x() - R + 0.5, c.y() - R + 0.5, 2 * R - 1, 2 * R - 1))
    return True


@lru_cache(maxsize=64)
def letra(s, familia='Segoe UI', estira=0.74):
    """Un número o una palabra como dibujo: 1 de alto, centrado en (0, 0) y estrecho, como las cifras de la cuenta atrás."""
    f = _fuente(familia)
    s_ = QPainterPath()
    s_.setFillRule(Qt.FillRule.WindingFill)                            # (hay letras que se pisan a sí mismas: con la regla normal salen agujeros)
    s_.addText(0, 0, f, s)
    b = s_.boundingRect()
    k = 1 / max(1.0, b.height())
    return QTransform().scale(k * estira, k).translate(-b.center().x(), -b.center().y()).map(s_)


@lru_cache(maxsize=24)
def cartel(s, familia, w, h, alta=1.9, ancha=0.94):
    """El nombre de la página, tan grande como quepa en w × h. alta y ancha: hasta dónde se puede estirar en cada sentido (delgada de cartel de cine, o ancha)."""
    b = letra(s, familia, 1.0).boundingRect()
    kx = w / max(0.1, b.width())
    ky = min(h, kx * alta)
    return QTransform().scale(min(kx, ky * ancha), ky).map(letra(s, familia, 1.0))


@lru_cache(maxsize=32)
def rotulo(s, familia, alto, ancho, estira=0.8):
    """Una palabra centrada en (0, 0) por sus mayúsculas (con o sin rabos, todas las palabras quedan igual de grandes) y encogida solo si no cabe en `ancho`."""
    f = _fuente(familia)
    m, s_ = QFontMetricsF(f), QPainterPath()
    s_.setFillRule(Qt.FillRule.WindingFill)
    s_.addText(0, m.capHeight() / 2, f, s)
    b, k = s_.boundingRect(), alto / max(1.0, m.capHeight())
    kx = min(k * estira, ancho / max(1.0, b.width()))
    return QTransform().scale(kx, min(k, kx / estira * 1.15)).translate(-b.center().x(), 0).map(s_)


def renglones(p, c, ancho, alto, lineas, fuente, tono, sombra=None, crece=1.0):
    """Unas líneas de texto centradas en c, encogidas hasta que quepan en ancho × alto (hay doce idiomas) y agrandadas, si sobra sitio, hasta `crece`."""
    f = _fuente(fuente.family(), fuente.pixelSize())
    if f.weight() != QFont.Weight.Normal:
        f.setWeight(fuente.weight())
    m = QFontMetricsF(f)
    k = min(crece, ancho / max(1.0, max(m.horizontalAdvance(x) for x in lineas)), alto / max(1.0, len(lineas) * fuente.pixelSize() * 0.98))
    f.setPixelSize(max(7, int(fuente.pixelSize() * k)))
    h = f.pixelSize() * 0.98
    p.setFont(f)
    for d, q in ((1.6, sombra), (0.0, tono)):
        if q is not None:
            p.setPen(q)
            for i, x in enumerate(lineas):
                y = c.y() + (i - (len(lineas) - 1) / 2) * h + d
                p.drawText(QRectF(c.x() - ancho, y - h, 2 * ancho, 2 * h), Qt.AlignmentFlag.AlignCenter, x)


_GLIFOS = {                                                            # las tres letras de las horas, a buril: así no hace falta ninguna fuente
    'I': (0.50, ((-0.10, -0.5, 0.10, -0.5, 0.10, 0.5, -0.10, 0.5), (-0.23, -0.5, 0.23, -0.5, 0.23, -0.43, -0.23, -0.43), (-0.23, 0.43, 0.23, 0.43, 0.23, 0.5, -0.23, 0.5))),
    'V': (0.86, ((-0.34, -0.5, -0.12, -0.5, 0.08, 0.5, -0.02, 0.5), (0.24, -0.5, 0.32, -0.5, 0.07, 0.5, 0.0, 0.5), (-0.44, -0.5, -0.02, -0.5, -0.02, -0.43, -0.44, -0.43),
                 (0.12, -0.5, 0.43, -0.5, 0.43, -0.43, 0.12, -0.43))),
    'X': (0.92, ((-0.36, -0.5, -0.13, -0.5, 0.36, 0.5, 0.13, 0.5), (0.24, -0.5, 0.32, -0.5, -0.24, 0.5, -0.32, 0.5), (-0.45, -0.5, -0.04, -0.5, -0.04, -0.43, -0.45, -0.43),
                 (0.13, -0.5, 0.43, -0.5, 0.43, -0.43, 0.13, -0.43), (-0.43, 0.43, -0.13, 0.43, -0.13, 0.5, -0.43, 0.5), (0.04, 0.43, 0.45, 0.43, 0.45, 0.5, 0.04, 0.5)))}


@lru_cache(maxsize=12)
def hora(s):
    """Una hora en números romanos: 1 de alto, centrada."""
    q, x = QPainterPath(), -sum(_GLIFOS[z][0] for z in s) / 2
    q.setFillRule(Qt.FillRule.WindingFill)
    for z in s:
        a, trazos = _GLIFOS[z]
        for t in trazos:
            q.addPolygon(QPolygonF([QPointF(x + a / 2 + t[i], t[i + 1]) for i in range(0, 8, 2)]))
            q.closeSubpath()
        x += a
    return q


@lru_cache(maxsize=12)
def marcas(n, a, b, ancho):
    """Un aro de n rayitas entre los radios a y b (en unidades del disco), en un solo dibujo."""
    s = QPainterPath()
    for i in range(n):
        x, y = math.sin(math.tau * i / n), -math.cos(math.tau * i / n)
        s.addPolygon(QPolygonF([QPointF(x * a - y * ancho, y * a + x * ancho), QPointF(x * b - y * ancho, y * b + x * ancho),
                                QPointF(x * b + y * ancho, y * b - x * ancho), QPointF(x * a + y * ancho, y * a - x * ancho)]))
        s.closeSubpath()
    return s


def marco(fuera, dentro):
    """Lo que hay entre las dos formas (par-impar: restar rutas de verdad cuesta diez veces más)."""
    s = QPainterPath(fuera)
    s.setFillRule(Qt.FillRule.OddEvenFill)
    s.addPath(dentro)
    return s
