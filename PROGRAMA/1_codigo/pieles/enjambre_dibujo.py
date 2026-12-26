# CineCaptions · By Cinema Productions
# 1_codigo/pieles/enjambre_dibujo.py — v6.14: los granos, el carbón, la masa encendida y las placas de la piel «Enjambre».
"""
Ver enjambre.py, que explica la idea. Lo que manda aquí es `granos` (los que se mueven, por el pintor) y `granos_placa` (los miles que se quedan quietos).
"""
import math
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient, QTransform

from pieles.base import MARGEN, Piel, color, mezcla, placa, ruta

CARBON, CARBON2, HOYO, TINTA = '#1E120A', '#33200F', '#0F0704', '#1A0A02'
CREMA, ORO, NARANJA, BRASA = '#FFF0DC', '#FFD27A', '#FF8F2E', '#B8520C'
CENIZA, GRIS = '#6E5F55', '#B5A598'
FUEGO = ('#7A360B', '#C9610F', '#FF8F2E', '#FFBE5C', '#FFEBB8')      # del más frío al más caliente
DENSO = ('#B24E0B', '#DB6F0E', '#FF9A30', '#FFC569', '#FFF1CC')      # los de una masa: sin los casi apagados, que encima de naranja parecen motas de suciedad
SANGRE = ('#6E1208', '#A8200F', '#E5391F', '#FF7A4A', '#FFD0A8')
GRISES = ('#3E342D', '#5A4D44', '#6E5F55', '#8A7A6E', '#A3958A')
SUAVE, NADA = QPainter.RenderHint.Antialiasing, Qt.PenStyle.NoPen
AIRE = Piel.ESCENA_AIRE - MARGEN                           # lo que hay que ensanchar una placa para que quepan las piezas del escenario
N = 1 << 14


def corta(u):
    return max(0.0, min(1.0, u))


def tramo(u, a, b):
    return corta((u - a) / (b - a))


def sale(u):
    return 1 - (1 - corta(u)) ** 3


def rebote(u, k=1.9):
    u = corta(u) - 1
    return 1 + (k + 1) * u ** 3 + k * u * u


def suave(k):
    k = np.clip(k, 0, 1)
    return k * k * (3 - 2 * k)


def sorteo(n, semilla):
    """n números de 0 a 1 sin numpy.random (cargarlo costaba 17 ms la primera vez): los enteros seguidos, bien batidos."""
    x = np.arange(1, n + 1, dtype=np.uint32) * np.uint32(2654435761) + np.uint32(semilla * 7919 + 1)
    for a, b in ((16, 0x45D9F3B), (15, 0x2C1B3C6D), (16, 0x297A2D39)):
        x = (x ^ (x >> np.uint32(a))) * np.uint32(b)
    return ((x ^ (x >> np.uint32(16))) >> np.uint32(8)).astype(np.float32) / np.float32(1 << 24)


@lru_cache(maxsize=1)
def azar():
    """Las tiradas de siempre: cuatro columnas parejas de 0 a 1 y tres de campana."""
    m = sorteo(10 * N, 26).reshape(10, N)
    c = np.sqrt(-2 * np.log(np.maximum(m[4:7], 1e-6))) * np.cos(6.28318 * m[7:10])
    return np.vstack((m[:4], np.clip(c, -2.6, 2.6)))


def tirada(n, semilla=0):
    i = (semilla * 2617) % max(1, N - n)
    return azar()[:, i:i + n]


def granos(p, x, y, calor, tonos=FUEGO, tam=1.0, a=1.0):
    """Pinta los granos de una vez por tono y grueso. `calor` de 0 a 1, uno por grano (los que bajen de 0 no se pintan)."""
    if a < 0.01 or not len(x):
        return
    t = np.minimum((calor * 5).astype(np.int32), 4)
    t[calor < 0] = -1
    p.save()
    p.setRenderHint(SUAVE, False)                          # cuadraditos de píxel entero: nítidos y diez veces más baratos
    p.setOpacity(p.opacity() * a)
    for i, c in enumerate(tonos):
        k = np.flatnonzero(t == i)
        gordo = k % 4 == 0                                 # uno de cada cuatro, más gordo
        for q, g in ((k[~gordo], 0.7), (k[gordo], 1.3)):
            if len(q):
                p.setPen(QPen(QColor(c), g * tam, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap))
                p.drawPointsNp(x[q].astype(np.float64), y[q].astype(np.float64))
    p.restore()


def grad(x0, y0, x1, y1, *paradas):
    g = QLinearGradient(x0, y0, x1, y1)
    for k, c in paradas:
        g.setColorAt(k, QColor(c))
    return QBrush(g)


def foco(c, radio, col, a, ry=None):
    """Luz que se apaga desde `c`, como relleno (ovalada si se da `ry`)."""
    g = QRadialGradient(QPointF(0, 0), radio)
    for k, f in ((0, 1), (0.2, 0.66), (0.45, 0.27), (0.72, 0.07), (1, 0)):
        g.setColorAt(k, color(col, a * f))
    b = QBrush(g)
    b.setTransform(QTransform.fromTranslate(c.x(), c.y()).scale(1.0, (ry or radio) / radio))
    return b


@lru_cache(maxsize=16)
def _mancha(col):
    im = QImage(192, 192, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.fillRect(im.rect(), foco(QPointF(96, 96), 96, col, 1.0))
    p.end()
    return im


def halo(p, c, radio, col, a, ry=None):
    """Una luz redonda. Es una estampa estirada: pintar el degradado cada vez salía cinco veces más caro."""
    if a < 0.01:
        return
    ry, o = ry or radio, p.opacity()
    p.setOpacity(o * corta(a))
    p.drawImage(QRectF(c.x() - radio, c.y() - ry, 2 * radio, 2 * ry), _mancha(QColor(col).name()))
    p.setOpacity(o)


@lru_cache(maxsize=96)
def _contorno(w, h, radio):
    """El borde de una pieza como recorrido de 0 a 1: (recorrido, x, y, normal x, normal y, largo). Las esquinas caen en (_ESQ)."""
    radio = min(radio, w / 2, h / 2)
    a = np.radians(np.concatenate([np.linspace(-90, 0, 8) + 90 * i for i in range(4)] + [[-90.0]]))
    cx = np.repeat([w - radio, w - radio, radio, radio, w - radio], [8, 8, 8, 8, 1])
    cy = np.repeat([radio, h - radio, h - radio, radio, radio], [8, 8, 8, 8, 1])
    x, y = cx + radio * np.cos(a), cy + radio * np.sin(a)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    return *(z.astype(np.float32) for z in (s / s[-1], x, y, np.cos(a), np.sin(a))), s[-1]


def corro(r, radio, n, semilla=0, junta=0.0, salto=0.0, esquina=None):
    """n granos alrededor de `r`: x, y, calor. junta 0 = apretados en una esquina y sueltos en la contraria; 1 = todos pegados al borde. salto = cuánto han brincado."""
    s0, px, py, nx, ny, _ = _contorno(round(r.width(), 1), round(r.height(), 1), radio)
    u, v, w, _, g, _, _ = tirada(n, semilla)
    d = 0.5 * u ** (1.9 - 0.75 * junta)
    s = (s0[8 * ((semilla if esquina is None else esquina) % 4) + 4] + np.where(v < 0.5, d, -d)) % 1.0
    lejos = 2 * d
    sep = (g * 0.42 + 0.35) * (0.9 + 8.5 * lejos ** 1.4 * (1 - 0.88 * junta)) + salto * w * 8.0
    sep = np.clip(sep, -5.0, 12.0)
    i = np.minimum(np.searchsorted(s0, s, 'right') - 1, len(s0) - 2)    # en qué tramo cae cada uno (una vez, y no una por columna)
    t = (s - s0[i]) / np.maximum(1e-6, s0[i + 1] - s0[i])
    f = lambda z: z[i] + (z[i + 1] - z[i]) * t
    return r.x() + f(px) + f(nx) * sep, r.y() + f(py) + f(ny) * sep, np.clip(1.02 - lejos * (0.86 - 0.4 * junta) - 0.30 * w + 0.06 * g, 0.0, 1.0)


def perimetro(r):
    return 2 * (r.width() + r.height())


# ---------------------------------------------------------------- placas (se pintan una vez por tamaño)
def poner(p, r, pinta, *datos, a=1.0):
    """Como poner_placa, pero clavada en el píxel (a 125 y 150 % los granos no se emborronan) y con su opacidad."""
    if a < 0.01:
        return
    im = placa(pinta, round(r.width()), round(r.height()), round(p.device().devicePixelRatioF(), 2), *datos)
    x, y, t = r.x() - MARGEN, r.y() - MARGEN, p.deviceTransform()
    if t.m11() > 0 and not t.m12():
        x, y = (round(x * t.m11() + t.dx()) - t.dx()) / t.m11(), (round(y * t.m22() + t.dy()) - t.dy()) / t.m22()
    o = p.opacity()
    p.setOpacity(o * a)
    p.drawImage(QPointF(x, y), im)
    p.setOpacity(o)


def granos_placa(p, r, x, y, calor, tonos, tam):
    """Como `granos`, para las placas grandes con miles: los píxeles se escriben de golpe en una imagen, cuatro veces más rápido que pedírselos al pintor."""
    d, m = p.device().devicePixelRatioF(), MARGEN
    w, h = round((r.width() + 2 * m) * d), round((r.height() + 2 * m) * d)
    a = np.zeros((h + 4) * w, np.uint32)
    i = np.clip((y + m) * d, 0, h - 1).astype(np.int32) * w + np.clip((x + m) * d, 0, w - 5).astype(np.int32)
    t = np.array([QColor(c).rgba() for c in tonos], np.uint32)[np.clip(calor * 5, 0, 4).astype(np.int32)]
    gordo = np.arange(len(i)) % 4 == 0
    for q, g in ((~gordo, 0.7), (gordo, 1.3)):
        k = max(1, min(5, round(g * tam * d)))
        for j in range(k * k):
            a[i[q] + j // k * w + j % k] = t[q]
    im = QImage(a.data, w, h, w * 4, QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(d)
    p.drawImage(QPointF(-m, -m), im)


def ancha(r, a=AIRE):
    return r.adjusted(-a, -a, a, a)


def en_grueso(p, r, pinta, *datos):
    """Lo borroso (luces, halos anchos) se pinta a un cuarto de tamaño y se estira: no se nota y cuesta dieciséis veces menos."""
    m = MARGEN
    p.drawImage(QRectF(r.x() - m, r.y() - m, r.width() + 2 * m, r.height() + 2 * m), placa(pinta, round(r.width()), round(r.height()), 0.5, *datos))


def _carbon(p, r, radio, relleno, semilla, brillo, esquina=None, tonos=FUEGO, densidad=1.6, migas=1.0):
    """Un trozo de carbón: el cuerpo, la luz de su esquina al rojo, el borde de granos y, en la esquina contraria, el canto comido."""
    e = (semilla if esquina is None else esquina) % 4
    s, w, h, m = ruta(r, radio), r.width(), r.height(), min(radio, r.height() / 2, r.width() / 2) * 0.3
    if brillo > 0:                                         # el resplandor corre por el canto y se pierde a media pieza
        c = QPointF(r.right() - m if e in (0, 1) else r.x() + m, r.y() + m if e in (0, 3) else r.bottom() - m)
        for i in range(1, 9):
            p.strokePath(s, QPen(foco(c, min(w * 0.85, 520.0), tonos[2], 0.17 * (1 - i / 9) ** 1.4, min(h * 1.1, 380.0)), i * 2.6))
    p.fillPath(s, relleno)
    if brillo > 0:
        p.fillPath(s, foco(c, min(w * 0.62, 420.0), tonos[2], brillo, min(h * 0.75, 260.0)))
    if migas > 0:                                          # el canto se deshace: se comen granos por dentro y quedan migas de carbón por fuera
        x, y, q = corro(r, radio, int(perimetro(r) * 2.2 * migas), semilla + 11, 0.25, 0.0, e + 2)
        q = np.where(q > 0.42, 0.5, -1.0)
        p.save()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        granos(p, x[::2], y[::2], q[::2], ('#000000',) * 5, 1.2)
        p.restore()
        granos(p, x[1::2], y[1::2], q[1::2], (mezcla(CARBON2, tonos[0], 0.3),) * 5, 1.0)
    granos(p, *corro(r, radio, int(perimetro(r) * densidad), semilla, 0.0, 0.0, e), tonos)


def _p_tarjeta(p, r, nivel, semilla):
    base = grad(0, r.y(), 0, r.bottom(), (0, '#25160C'), (1, '#170D07')) if nivel < 2 else grad(0, r.y(), 0, r.bottom(), (0, '#3A2513'), (1, '#2D1B0D'))
    _carbon(p, r, 18.0, base, semilla, 0.20)


def _masa(p, r, radio, semilla, base, claros, tonos, n, dentro):
    """Masa de grano encendido, como las letras del GO: relleno, granos por todo el cuerpo (suaves donde va la letra) y el canto al blanco."""
    p.fillPath(ruta(r, radio), base)
    u, v, w, z, *_ = tirada(n, semilla + 5)
    x, y = r.x() + u * r.width(), r.y() + v * r.height()
    m = min(radio, r.width() / 2, r.height() / 2)
    dx, dy = np.maximum(np.maximum(r.x() + m - x, x - r.right() + m), 0), np.maximum(np.maximum(r.y() + m - y, y - r.bottom() + m), 0)
    canto = np.minimum(np.minimum(np.minimum(x - r.x(), r.right() - x), np.minimum(y - r.y(), r.bottom() - y)), m - np.hypot(dx, dy) if m > 0 else 99)
    granos(p, x, y, np.where(canto < 0.8, -1.0, w), claros)
    borde = np.exp(-np.maximum(canto, 0) / dentro)
    granos(p, x, y, np.where((canto < 0.6) | (borde < z * 0.9 + 0.1), -1.0, np.clip(borde * 0.55 + 0.45 * w, 0, 1)), tonos)


def _p_masa(p, r, radio, semilla, tipo):
    base, claros, tonos = {'primario': ('#F58E22', ('#E97F18', '#F28A20', '#FF9C34', '#FFA840', '#FFB24E'), FUEGO),
                           'exito': ('#FFD27A', ('#F6C263', '#FFCB6E', '#FFD68A', '#FFDE9C', '#FFE6B0'), ('#D98A1E', '#F0A93C', '#FFC96A', '#FFE2A4', '#FFF6DC')),
                           'peligro': ('#B51F0E', ('#A3190A', '#AC1C0C', '#BA2210', '#C02613', '#C62A16'), SANGRE),
                           'apagado': ('#3A2F28', ('#352B24', '#392E27', '#3E332C', '#42372F', '#463A32'), GRISES)}[tipo]
    if tipo != 'apagado':                                  # la luz que suelta
        for i in range(1, 8):
            p.strokePath(ruta(r, radio), QPen(color(tonos[2], 0.085 * (1 - i / 8) ** 1.3), i * 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    _masa(p, r, radio, semilla, QColor(base), claros, DENSO if tipo == 'primario' else tonos, int(min(16000, r.width() * r.height() * 0.55)), 3.0)
    granos(p, *corro(r, radio, int(perimetro(r) * (2.4 if tipo != 'apagado' else 0.7)), semilla, 0.35, 0.0, 0), tonos)


def _p_elegida(p, r, nivel, semilla, tope=9.0):
    """La tarjeta en uso: el grano llena el canto entero y se mete hacia dentro; el centro queda oscuro para que mande el texto."""
    s = ruta(r, 18.0)
    for i in range(1, 8):
        p.strokePath(s, QPen(color(NARANJA, 0.075 * (1 - i / 8) ** 1.3), i * 3.4))
    p.fillPath(s, grad(0, r.y(), 0, r.bottom(), (0, '#42200A'), (1, '#331706')))
    n = int(min(15000, perimetro(r) * 13))
    s0, px, py, nx, ny, _ = _contorno(round(r.width(), 1), round(r.height(), 1), 18.0)
    u, v, w, *_ = tirada(n, semilla)
    hondo = min(tope, min(r.width(), r.height()) * 0.075)
    d = -np.log(np.maximum(v, 1e-3)) * hondo               # apretados en el canto, cada vez más sueltos hacia dentro
    f = lambda z: np.interp(u, s0, z)
    granos(p, r.x() + f(px) - f(nx) * d, r.y() + f(py) - f(ny) * d, np.where(d > 3.0 * hondo, -1.0, np.clip(1.0 - 0.26 * d / hondo - 0.35 * w, 0, 1)))
    granos(p, *corro(r, 18.0, int(perimetro(r) * 3.0), semilla, 0.75))


def _p_marco(p, r, semilla, viva):
    """Alrededor de un vídeo: solo granos (por fuera y un pelo por dentro); en el elegido, un cerco apretado y con luz."""
    if viva:
        for i in range(1, 9):
            p.strokePath(ruta(r, 16.0), QPen(color(NARANJA, 0.10 * (1 - i / 9) ** 1.3), i * 3.0))
        p.strokePath(ruta(r, 16.0), QPen(QColor('#E0780F'), 2.6))
        granos(p, *corro(r, 16.0, int(perimetro(r) * 4.0), semilla, 0.85))
        return granos(p, *corro(r, 16.0, int(perimetro(r) * 2.4), semilla + 3, 0.2))
    p.strokePath(ruta(r, 16.0), QPen(QColor('#2D1B0D'), 2.0))
    granos(p, *corro(r, 16.0, int(perimetro(r) * 2.4), semilla))


def _p_isla(p, r):
    _carbon(p, r, r.height() / 2, grad(0, r.y(), 0, r.bottom(), (0, '#2A190D'), (1, '#170D07')), 2, 0.22, 2, densidad=2.6)


def _p_estela(p, r, curva):
    """Un cometa de granos que corre por `r` de izquierda a derecha: cola suelta, cabeza al blanco (los del fondo de la página, en pequeño)."""
    n = int(r.width() * 9)
    u, v, w, _, g, g2, _ = tirada(n, 7)
    k = u ** 0.62
    y = r.bottom() - 2 - (r.height() - 5) * curva * (1 - k) ** 2 + g * (0.5 + 2.6 * (1 - k))
    halo(p, QPointF(r.right() - 5, r.bottom() - 2), 9, NARANJA, 0.45)
    granos(p, r.x() + k * (r.width() - 5) + g2, np.clip(y, r.y(), r.bottom() + 2), np.clip(k ** 1.6 * 1.05 - 0.3 * w, 0, 1), FUEGO, 1.0)


def bola(p, c, d, calor, semilla=0, estira=0.0, tonos=FUEGO):
    """El puñado: una bola de grano apretado. Al cruzar (`estira`) se deshace a lo largo y vuelve a cerrarse."""
    k = 1 - 0.45 * estira
    p.setPen(NADA)
    if calor > 0.05:
        halo(p, c, d * 1.7, tonos[2], 0.55 * calor)
    p.setBrush(mezcla('#7D6B5E', '#FFB24A', calor))
    p.drawEllipse(c, d * k, d * k)
    n = int(40 + d * d * 2.6)
    u, v, w, _, g, g2, _ = tirada(n, semilla + 3)
    q = np.sqrt(u) * d * 1.06
    x, y = c.x() + np.cos(v * 6.2832) * q * (1 + 1.5 * estira) + g * 3 * estira, c.y() + np.sin(v * 6.2832) * q * (1 - 0.25 * estira)
    granos(p, x, y, np.clip(0.42 + 0.5 * w + 0.12 * (u - 0.5), 0, 1) if calor > 0.5 else np.clip(0.2 + 0.8 * w, 0, 1), tonos if calor > 0.5 else GRISES)


@lru_cache(maxsize=24)
def letras(titulo, fuente):
    """El título en trazado de 200 px, centrado en x = 0 y apoyado en y = 0, y sus granos: 9 000 puntos (cuatro de cada diez, del canto), ordenados al azar."""
    f = QFont()
    f.fromString(fuente)
    f.setPixelSize(200)
    s = QPainterPath()
    s.addText(0, 0, f, titulo)
    s.setFillRule(Qt.FillRule.WindingFill)
    b = s.boundingRect()
    s.translate(-b.center().x(), 0)
    return s, max(1.0, b.width()), max(1.0, -b.top()), max(0.0, b.bottom()), *puntos(s, 9000)


CLARO_A_NARANJA = ((0, '#FFF0CC'), (0.38, '#FFC865'), (1, '#EC7A14'))


def _calor_letra(y, h, canto, z):
    """Los granos de una letra: casi blancos arriba y naranjas abajo (así el título no se confunde con el anillo del pedestal), con el canto encendido."""
    return np.clip(0.62 * np.clip(-y / h, 0, 1) + 0.34 * canto + 0.42 * z - 0.02, 0, 1)


def puntos(s, n, semilla=3):
    """n puntos repartidos por dentro de un trazado: x, y, y si es del canto."""
    b = s.boundingRect().adjusted(-2, -2, 2, 2)
    k = min(1.0, 1100 / max(1.0, b.width()))
    im = QImage(math.ceil(b.width() * k), math.ceil(b.height() * k), QImage.Format.Format_Grayscale8)
    im.fill(0)
    p = QPainter(im)
    p.scale(k, k)
    p.translate(-b.x(), -b.y())
    p.fillPath(s, QColor('#FFFFFF'))
    p.end()
    m = np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), im.bytesPerLine())[:, :im.width()] > 127
    d = m.copy()
    for eje in (0, 1):
        for paso in (-3, 3):
            d &= np.roll(m, paso, eje)
    q = []
    for j, (mascara, cuantos) in enumerate(((m & ~d, int(n * 0.42)), (d if d.any() else m, n - int(n * 0.42)))):
        i = np.flatnonzero(mascara)
        i = i[(sorteo(cuantos, semilla + 40 * j) * len(i)).astype(np.int32)] if len(i) else np.zeros(cuantos, np.int64)
        q.append(np.vstack((i % m.shape[1] + sorteo(cuantos, semilla + 9 + j), i // m.shape[1] + sorteo(cuantos, semilla + 19 + j))))
    canto = np.concatenate((np.ones(q[0].shape[1]), np.zeros(q[1].shape[1])))
    i = np.argsort(sorteo(len(canto), semilla + 77))
    x, y = np.hstack(q)[:, i] / k
    return (x + b.x()).astype(np.float32), (y + b.y()).astype(np.float32), canto[i].astype(np.float32)


def _p_carbon(p, r, radio, semilla, apagado):
    """El cuerpo de un botón neutro o de una ficha."""
    if apagado:
        return _carbon(p, r, radio, QColor('#2A211B'), semilla, 0.0, None, GRISES, 1.4, 0.7)
    _carbon(p, r, radio, grad(0, r.y(), 0, r.bottom(), (0, '#4A2D17'), (1, '#38210F')), semilla, 0.26, None, FUEGO, 2.4, 0.7)


def _p_campo(p, r, apagado):
    s = ruta(r, 12.0)
    p.fillPath(s, QColor('#1C1511' if apagado else HOYO))
    granos(p, *corro(r, 12.0, int(perimetro(r) * 1.6), 6, 0.9, 0.0, 2), GRISES if apagado else FUEGO, 1.0, 0.5)
    u, v, w, _, g, _, _ = tirada(int(r.width() * 2), 19)    # los que han caído al fondo
    k = u ** 1.4
    granos(p, r.x() + 10 + k * max(1.0, r.width() - 20), r.bottom() - 1.4 - np.abs(g) * 0.9, np.clip(0.75 * (1 - k) + 0.25 * w, 0, 1), GRISES if apagado else FUEGO, 1.0)


def _p_cuadro(p, r, semilla, viva):
    if viva:
        return _p_masa(p, r, 13.0 if r.width() > 30 else r.width() * 0.32, semilla % 4, 'primario')
    _carbon(p, r, 13.0 if r.width() > 30 else r.width() * 0.32, QColor('#3E2512'), semilla, 0.26, None, FUEGO, 3.0, 0.8)


# ---------------------------------------------------------------- placas del escenario
def _p_anillo_luz(p, r):
    r = ancha(r, -AIRE)
    c, k = r.center(), r.width() / 2
    halo(p, c, k + 58, NARANJA, 0.80)
    cuerpo = QRadialGradient(c, k * 0.955)                 # redondo como las letras del GO: hondo en medio, encendido en los dos cantos; dentro, a oscuras
    for q, col in ((0, '#0C0604'), (0.55, '#120805'), (0.69, '#2C1407'), (0.755, '#6B2E08'), (0.766, '#FFB34A'), (0.80, '#EE8519'), (0.875, '#CF620E'), (0.95, '#EE8519'), (1, '#FFC25C')):
        cuerpo.setColorAt(q, QColor(col))
    s = QPainterPath()
    s.addEllipse(c, k * 0.955, k * 0.955)
    p.fillPath(s, QBrush(cuerpo))
    aro = QPainterPath(s)
    aro.addEllipse(c, k * 0.73, k * 0.73)
    p.fillPath(aro, grad(r.x(), r.y(), r.right(), r.bottom(), (0, color('#FFD27A', 0.28)), (0.45, color('#FFD27A', 0)), (1, color('#5A2204', 0.45))))
    for i in range(1, 8):                                  # la luz de los dos cantos
        for d in (0.955, 0.73):
            p.setPen(QPen(color('#FFB64A', 0.10 * (1 - i / 8)), i * 3.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, k * d, k * d)


def _p_anillo(p, r):
    en_grueso(p, r, _p_anillo_luz)
    c, k = r.center(), r.width() / 2 - AIRE
    a, b, z, y, g1, *_ = tirada(14000, 1)
    t = a * 6.2832
    d = 0.73 + 0.225 * b                                   # el cuerpo del anillo: grano por todas partes, más caliente hacia los cantos
    canto = np.abs(b - 0.5) * 2
    granos_placa(p, r, c.x() + np.cos(t) * k * d, c.y() + np.sin(t) * k * d, np.clip(0.02 + 0.72 * z + 0.40 * canto ** 3, 0, 1), DENSO, 1.25)
    q = slice(0, 5500)                                     # los dos cantos al blanco, y lo que se cae hacia dentro y hacia fuera
    dentro = z[q] < 0.4
    d = np.where(dentro, 0.73 * k - np.abs(g1[q]) * (0.6 + 20 * y[q] ** 3), np.minimum(0.955 * k + np.abs(g1[q]) * (0.7 + 22 * y[q] ** 3), k + 52))
    granos_placa(p, r, c.x() + np.cos(t[q]) * d, c.y() + np.sin(t[q]) * d, np.clip(1.05 - 0.75 * y[q] - 0.25 * b[q], 0, 1), FUEGO, 1.05)


def _p_cupula(p, r, viva):
    """Una bola de grano: clara en el centro, donde va el texto, honda hacia el canto y el canto encendido."""
    c, k = r.center(), r.width() / 2 - 11
    if not viva:
        return _p_masa(p, r.adjusted(11, 11, -11, -11), k, 1, 'apagado')
    g = QRadialGradient(c, k)
    for q, col in ((0, '#FFA63C'), (0.62, '#FB982E'), (0.86, '#DD720F'), (0.955, '#F6962A'), (1, '#FFD27E')):
        g.setColorAt(q, QColor(col))
    s = QPainterPath()
    s.addEllipse(c, k, k)
    p.fillPath(s, QBrush(g))
    a, b, z, y, *_ = tirada(9000, 6)
    t, d = a * 6.2832, np.sqrt(b)
    x, yy = c.x() + np.cos(t) * d * k, c.y() + np.sin(t) * d * k
    dentro = d < 0.70                                      # bajo el texto, solo granos claros
    granos(p, x, yy, np.where(dentro, z, -1.0), ('#F28F24', '#F99A30', '#FFA63E', '#FFB04C', '#FFBC5E'), 1.1)
    granos(p, x, yy, np.where(dentro, -1.0, np.clip(0.75 * z + 0.45 * np.maximum(0, d - 0.86) / 0.14, 0, 1)), DENSO, 1.15)


def _p_carta(p, r, semilla):
    """De lejos tiene que verse el cerco: canto apretado y brillante por los cuatro lados, y unos cuantos que se escapan por la esquina suelta."""
    s = ruta(r, 18.0)
    for i in range(1, 8):
        p.strokePath(s, QPen(color(NARANJA, 0.085 * (1 - i / 8) ** 1.2), i * 3.2))
    _carbon(p, r, 18.0, QColor('#2A190D'), semilla, 0.26, None, FUEGO, 2.4, 0.5)
    n = int(perimetro(r) * 4.2)
    x, y, q = corro(r, 18.0, n, semilla + 40, 0.80)
    granos(p, x, y, np.clip(q + 0.12, 0, 1), FUEGO, 1.3)
    granos(p, *corro(r, 18.0, 150, semilla + 50, 0.0, 0.9, semilla + 2), FUEGO, 1.5)


def _p_tecla(p, r, semilla, apagada):
    if apagada:
        return _carbon(p, r, r.width() / 2, QColor('#2A211B'), semilla, 0.0, None, GRISES, 1.6, 0.6)
    _carbon(p, r, r.width() / 2, QColor('#38220F'), semilla, 0.26, None, FUEGO, 3.2, 0.5)


def _p_muelle(p, r):
    _carbon(p, r, r.height() / 2, QColor('#1E120A'), 2, 0.24, 2, densidad=2.8)


def _p_palabra_luz(p, r, texto, fuente, k):
    s, _, h, *_ = letras(texto, fuente)
    p.translate(r.width() / 2, r.height() / 2 + h * k / 2)
    p.scale(k, k)
    for g, a in ((24, 0.10), (15, 0.15), (8, 0.30)):
        p.strokePath(s, QPen(color(NARANJA, a), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.BevelJoin))


def _p_palabra(p, r, texto, fuente, k, cabe=None):
    """Bloque de carbón, luz, macizo y grano. Las letras, centradas en `r`; si no caben, se encogen."""
    s, w, h, _, x, y, canto = letras(texto, fuente)
    k = min(k, ((cabe or r.width() - 2 * AIRE) + 20) / (w + 40))
    p.save()
    p.translate(r.width() / 2, r.height() / 2 + h * k / 2)
    p.scale(k, k)
    p.setPen(QPen(QColor('#0C0503'), 42, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor('#0C0503'))
    for q in s.toSubpathPolygons():                        # cada contorno, relleno: macizo, sin huecos por donde se cuele el video
        p.drawPolygon(q)
    p.restore()
    en_grueso(p, r, _p_palabra_luz, texto, fuente, k)
    p.translate(r.width() / 2, r.height() / 2 + h * k / 2)
    p.scale(k, k)
    p.fillPath(s, grad(0, -h, 0, 0, *CLARO_A_NARANJA))
    z = tirada(len(x), 5)
    granos(p, x, y, _calor_letra(y, h, canto, z[2]), DENSO, 1.0 / k)
    q = np.flatnonzero((canto > 0) & (z[0] < 0.35))        # los que se sueltan por los bordes
    granos(p, x[q] + z[4][q] * 7, y[q] + z[5][q] * 7, np.clip(0.9 - 0.7 * z[1][q], 0, 1), FUEGO, 0.9 / k)
