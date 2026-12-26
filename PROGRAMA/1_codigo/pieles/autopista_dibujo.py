# CineCaptions · By Cinema Productions
# 1_codigo/pieles/autopista_dibujo.py — v6.14: las formas, los neones y las placas (lo que se pinta una vez por tamaño) de la piel «Autopista».
"""
Ver autopista.py, que explica la idea. Aquí no hay estados: solo trazados, degradados y las funciones `_p_…` que placa() guarda por tamaño.
"""
import math
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient, QTransform

from pieles.base import MARGEN, Piel, color, mezcla, placa

CREMA, ORO, CORAL, MAGENTA, ROSA = '#FFF3DC', '#FFB057', '#FF5A3C', '#D41A64', '#FF3D8B'
NOCHE, ASFALTO, ASFALTO2, CANTO, TINTA = '#170A22', '#2A1436', '#43215A', '#5A2A66', '#23082E'
FILO, GRIS = '#8D6A9C', '#BCA8C4'                          # el borde de lo que se pulsa y la letra de lo apagado
AIRE = Piel.ESCENA_AIRE - MARGEN                           # lo que hay que ensanchar una placa para que quepan las piezas del escenario
INCLINA = 0.27                                             # lo que avanza una pieza por cada px de alto
SIN, REDONDA, PLANA, VIVA = Qt.BrushStyle.NoBrush, Qt.PenJoinStyle.RoundJoin, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin


def corta(u):
    return max(0.0, min(1.0, u))


def tramo(u, a, b):
    return corta((u - a) / (b - a))


def sale(u):
    return 1 - (1 - corta(u)) ** 3


def rebote(u, k=1.9):
    u = corta(u) - 1
    return 1 + (k + 1) * u ** 3 + k * u * u


def tinte(c):
    return c if isinstance(c, (QColor, QBrush)) else QColor(c)


def grad(x0, y0, x1, y1, *paradas):
    g = QLinearGradient(x0, y0, x1, y1)
    for k, c in paradas:
        g.setColorAt(k, QColor(c))
    return QBrush(g)


def trazo(p, s, c, w, cabo=Qt.PenCapStyle.RoundCap, junta=REDONDA):
    p.setBrush(SIN)
    p.setPen(QPen(tinte(c), w, Qt.PenStyle.SolidLine, cabo, junta))
    p.drawPath(s)


def aro(p, c, a, b, col):
    if b > a:
        p.setBrush(SIN)
        p.setPen(QPen(tinte(col), b - a))
        p.drawEllipse(c, (a + b) / 2, (a + b) / 2)


def poli(pts, radio=0.0):
    """Un polígono con las esquinas apenas matadas."""
    s, n = QPainterPath(), len(pts)
    for i, (x, y) in enumerate(pts):
        va = s.lineTo if i else s.moveTo
        if radio <= 0:
            va(x, y)
            continue
        q = []
        for ox, oy in (pts[i - 1], pts[(i + 1) % n]):
            d = math.hypot(ox - x, oy - y) or 1.0
            k = min(radio, d * 0.45) / d
            q.append((x + (ox - x) * k, y + (oy - y) * k))
        va(*q[0])
        s.quadTo(x, y, *q[1])
    s.closeSubpath()
    return s


def linea(*pts):
    s = QPainterPath(QPointF(*pts[0]))
    for q in pts[1:]:
        s.lineTo(*q)
    return s


def letrero(x0, y0, x1, y1, s, radio=2.5):
    """El paralelogramo de lo que se pulsa: arriba va `s` px por delante."""
    return poli(((x0 + s, y0), (x1, y0), (x1 - s, y1), (x0, y1)), radio)


def losa(r):
    """La forma de las superficies: cantos casi vivos y la esquina de delante cortada con la inclinación de los letreros."""
    c = min(26.0, r.height() * 0.2, r.width() * 0.2)
    return poli(((r.x(), r.y()), (r.right() - c * 0.62, r.y()), (r.right(), r.y() + c), (r.right(), r.bottom()), (r.x(), r.bottom())), min(5.0, r.height() * 0.12))


def ancha(r, a=AIRE):
    return r.adjusted(-a, -a, a, a)


def halo(p, c, radio, col, a):
    g = QRadialGradient(c, radio)
    for k, f in ((0, 1), (0.25, 0.55), (0.55, 0.16), (1, 0)):
        g.setColorAt(k, color(col, a * f))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawEllipse(c, radio, radio)


def tubo(p, s, pincel, w=1.8, fuerza=1.0):
    """Un tubo de neón: su luz en el aire, en capas finas para que no se vean escalones, y el tubo."""
    op = p.opacity() * fuerza
    for i in range(9):
        p.setOpacity(op * 0.035 * (1 + 0.32 * i))
        trazo(p, s, pincel, w * (8.6 - i * 0.86))
    p.setOpacity(op)
    trazo(p, s, pincel, w)
    p.setOpacity(op / max(0.01, fuerza))


@lru_cache(maxsize=4)
def grano(dpr):
    """Asfalto: un ruido finísimo en píxeles de pantalla, con alguna mica dorada. En baldosas de 256: sin dibujo, la repetición no se nota."""
    x = np.arange(1, 2 * 65536 + 1, dtype=np.uint32) * np.uint32(2654435761)    # (sin numpy.random: cargarlo costaba 17 ms)
    for u, w in ((16, 0x45D9F3B), (15, 0x2C1B3C6D), (16, 0x297A2D39)):
        x = (x ^ (x >> np.uint32(u))) * np.uint32(w)
    v, a = ((x ^ (x >> np.uint32(16))) >> np.uint32(8)).reshape(2, 256, 256) / (1 << 24)
    a = (a * 8).astype(np.uint8)
    q = np.repeat(np.where(v > 0.5, a, 0)[..., None], 4, 2).astype(np.uint8)      # BGRA ya multiplicado: mitad de los granos claros, mitad oscuros
    q[..., 3] = np.where(v > 0.5, a, a * 4)
    q[v > 0.9988] = (28, 60, 84, 84)
    b = QBrush(QImage(q.tobytes(), 256, 256, 1024, QImage.Format.Format_ARGB32_Premultiplied).copy())
    b.setTransform(QTransform.fromScale(1 / dpr, 1 / dpr))
    return b


def poner(p, r, pinta, *datos, a=1.0):
    """Como poner_placa, pero clavada en el píxel (a 125 y 150 % los filos no se emborronan) y con su opacidad."""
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


# ---------------------------------------------------------------- placas (se pintan una vez por tamaño)
def en_grueso(p, r, pinta, *datos):
    """Lo borroso (luces, halos anchos) se pinta a un cuarto de tamaño y se estira: no se nota y cuesta dieciséis veces menos."""
    m = MARGEN
    p.drawImage(QRectF(r.x() - m, r.y() - m, r.width() + 2 * m, r.height() + 2 * m), placa(pinta, round(r.width()), round(r.height()), 0.5, *datos))


def _p_losa(p, r, nivel, lado, viva, canto):
    """lado 0: el tubo, oro, sube por la izquierda · 1: magenta, por la derecha · 2: solo por abajo, de oro a magenta. viva: la elegida, con el amanecer dentro."""
    f = r.adjusted(0, 0, 0, -canto)
    s, h, w, b = losa(f), f.height(), f.width(), f.bottom()
    p.setClipRect(QRectF(r.x() - MARGEN, b - 12, w + 2 * MARGEN, 40))              # sombra y canto solo asoman por abajo
    for i in range(5):
        p.fillPath(losa(r.adjusted(0, 2, 0, 1.5 + i * 1.7)), color('#0B0312', 0.09))
    p.fillPath(losa(r.adjusted(0, canto, 0, 0)), grad(r.x(), 0, r.right(), 0, *(((0, '#93404F'), (0.5, CANTO), (1, '#3B1A49')) if lado == 0 else ((0, '#3B1A49'), (0.5, CANTO), (1, '#982360')))))
    p.setClipping(False)
    tono = ((0, '#3A1550'), (0.55, '#661A50'), (1, '#84204A')) if viva else ((0, '#4C2763'), (1, '#3A1B4C')) if nivel >= 2 else ((0, '#3B1B4D'), (0.4, '#2A1436'), (1, '#200E2C'))
    p.fillPath(s, grad(0, f.y(), 0, b if viva or nivel >= 2 else f.y() + max(h, 120.0), *tono))
    p.save()                                               # el neón mojando el asfalto: un charco de luz aplastado
    p.setClipRect(f)
    p.translate(f.x() + w * (0.12, 0.88, 0.5)[lado], b)
    p.scale(1.0, min(1.0, h * 0.42 / (w * 0.5)))
    halo(p, QPointF(0, 0), w * 0.5, (ORO, ROSA, CORAL)[lado], 0.24 if viva else 0.17)
    p.restore()
    p.fillPath(s, grano(p.device().devicePixelRatioF()))
    if viva:
        tubo(p, s, grad(f.x(), b, f.right(), f.y(), (0, '#FFD08A'), (0.45, '#FF5D86'), (1, ROSA)), 2.3)
        return trazo(p, s, color(CREMA, 0.9), 1.0)
    if lado == 2:
        q, g = linea((f.x() + 6, b), (f.right() - 6, b)), grad(f.x(), 0, f.right(), 0, (0, color(ORO, 0)), (0.1, ORO), (0.5, CORAL), (0.85, ROSA), (1, color(ROSA, 0)))
    else:
        q, g = _ele(f, lado, min(0.62 * h, 150.0), min(w * 0.66, 520.0))
    tubo(p, q, g, 1.8 if h > 60 else 1.4)


def _ele(f, lado, k, l):
    """El tubo que baja k px por un lado, dobla la esquina y corre l px por abajo, apagándose en las dos puntas."""
    z, col, x, b = (1, ORO, f.x(), f.bottom()) if lado == 0 else (-1, ROSA, f.right(), f.bottom())
    q = linea((x, b - k), (x, b - 6))
    q.quadTo(x, b, x + 6 * z, b)
    q.lineTo(x + l * z, b)
    e = k * k / (k * k + l * l)                            # dónde cae la esquina en un degradado que va de punta a punta
    return q, grad(x, b - k, x + l * z, b, (0, color(col, 0)), (max(0.02, e * 0.9), col), (max(0.5, e), mezcla(col, CORAL, 0.35)), (1, color(col, 0)))


def _p_marco(p, r, lado, viva):
    """Por fuera de un vídeo: el canto de la losa debajo y su neón; el elegido, con el contorno entero encendido."""
    s = losa(r)
    if viva:
        tubo(p, s, grad(r.x(), r.bottom(), r.right(), r.y(), (0, '#FFD08A'), (0.5, '#FF5D86'), (1, ROSA)), 3.2)
        return trazo(p, s, CREMA, 1.5)
    t = QPainterPath()
    t.addRect(r.adjusted(-MARGEN, 0, MARGEN, MARGEN))
    p.save()
    p.setClipPath(t.subtracted(s))
    p.fillPath(s.translated(0, 4), QColor(CANTO))
    p.restore()
    trazo(p, s, '#6A3570', 1.5)
    q, g = _ele(r, lado, r.height() * 0.32, r.width() * 0.8)
    tubo(p, q, g, 1.8)


def _p_raya(p, r):
    """El tubo entero de abajo, para irlo descubriendo al pasar el ratón."""
    tubo(p, linea((r.x() + 5, r.center().y()), (r.right() - 5, r.center().y())), grad(r.x(), 0, r.right(), 0, (0, '#FFD08A'), (0.5, CORAL), (1, ROSA)), 2.2)


def _p_reflejo(p, r, s):
    """El letrero del revés en el suelo mojado: se apaga al alejarse, con dos ondas que lo cortan."""
    x0, x1, y, k = r.x() + 1, r.right() - s - 1, r.bottom() + 0.8, s / max(1.0, r.height())
    l = min(11.5, r.height() * 0.32)
    g = grad(0, y, 0, y + l, (0, color('#FFE9C4', 0.58)), (0.45, color(ORO, 0.26)), (1, color(CORAL, 0)))
    for a, b in ((0, l * 0.38), (l * 0.44, l * 0.66), (l * 0.74, l)):
        p.fillPath(poli(((x0 + a * k, y + a), (x1 + a * k, y + a), (x1 + b * k, y + b), (x0 + b * k, y + b))), g)


def _p_halo(p, r, s, col, a):
    """La luz que suelta un letrero encendido alrededor."""
    for i in range(1, 9):
        trazo(p, letrero(r.x(), r.y(), r.right(), r.bottom(), s), color(col, a * (1 - i / 9) ** 1.5), i * 2.5)


def _p_isla(p, r):
    """El pórtico de la autopista: una losa inclinada con dos estelas, oro y magenta, que pasan por debajo."""
    s = min(15.0, r.height() * INCLINA)
    x0, x1, y1 = r.x() - s / 2, r.right() + s / 2, r.bottom() - 3
    for i in range(4):
        p.fillPath(letrero(x0, r.y() + 2, x1, r.bottom() + 1 + i * 1.6, s, 4), color('#0B0312', 0.11))
    p.fillPath(letrero(x0, r.y() + 3, x1, r.bottom(), s, 4), grad(x0, 0, x1, 0, (0, '#93404F'), (0.5, CANTO), (1, '#982360')))
    f = letrero(x0, r.y(), x1, y1, s, 4)
    p.fillPath(f, grad(0, r.y(), 0, y1, (0, '#34184A'), (1, '#1C0C28')))
    p.fillPath(f, grano(p.device().devicePixelRatioF()))
    tubo(p, linea((x0 + 5, y1), (x1 - s - 5, y1)), grad(x0, 0, x1 - s, 0, (0, color(ORO, 0)), (0.12, ORO), (0.5, CORAL), (0.88, ROSA), (1, color(ROSA, 0))), 1.8)


def _p_colinas(p, r, semilla):
    """Las colinas de audio del GO, de pie sobre el neón de abajo de la losa: doce píxeles, por debajo de cualquier contenido."""
    n, g = int(r.width() / 5), grad(0, r.y(), 0, r.bottom(), (0, ORO), (0.45, CORAL), (1, '#7A1F55'))
    for i in range(n):
        u = i / max(1, n - 1)
        h = 1.5 + (r.height() - 1.5) * math.sin(math.pi * u) ** 0.7 * abs(math.sin(i * 0.9 + semilla) * 0.55 + math.sin(i * 0.37 + semilla * 2) * 0.45)
        p.fillRect(QRectF(r.x() + i * 5, r.bottom() - h, 3, h), g)


def sol(p, c, d, tonos, rendijas):
    """El sol ochentero: un disco con rendijas (y0, y1, en radios desde el centro) por donde se ve lo de atrás."""
    s, t = QPainterPath(), QPainterPath()
    s.addEllipse(c, d, d)
    y = -1.0
    for a, b in (*rendijas, (1.0, 1.0)):
        t.addRect(QRectF(c.x() - d, c.y() + y * d, 2 * d, (a - y) * d))
        y = b
    p.fillPath(s.intersected(t), grad(0, c.y() - d, 0, c.y() + d, *tonos))


def _p_sol(p, r, viva):
    """Apagado detrás de un icono; encendido, el de la fila en uso. Las rendijas, solo donde no llega el icono."""
    d = min(r.width(), r.height()) / 2 - 1.5
    if viva:
        halo(p, r.center(), d * 1.45, CORAL, 0.55)
    sol(p, r.center(), d, ((0, '#FFD07A'), (0.5, '#FF8A4A'), (1, '#E0286E')) if viva else ((0, '#A8433F'), (0.5, '#8C2C55'), (1, '#5E2070')), ((0.60, 0.68), (0.80, 0.88)))


@lru_cache(maxsize=24)
def letras(titulo, fuente):
    """El título en trazado de 200 px, centrado y apoyado en y = 0; y su ancho y su alto."""
    f = QFont()
    f.fromString(fuente)
    f.setPixelSize(200)
    s = QPainterPath()
    s.addText(0, 0, f, titulo)
    s.setFillRule(Qt.FillRule.WindingFill)                 # (las letras de Clash se montan sobre sí mismas)
    b = s.boundingRect()
    s.translate(-b.center().x(), 0)
    return s, max(1.0, b.width()), max(1.0, -b.top())


def _p_rotulo(p, r, s, h, base, k):
    """Las letras del GO dentro de una placa, apoyadas en y = `base`: tres capas de grosor hacia abajo, filo de oro, hueco y cara crema.
    Trazar un contorno grueso es lo caro: se traza una vez como máscara y se tiñe de cada color."""
    d, m = p.device().devicePixelRatioF(), MARGEN

    def mascara(g):
        im = QImage(p.device().size(), QImage.Format.Format_ARGB32_Premultiplied)
        im.setDevicePixelRatio(d)
        im.fill(Qt.GlobalColor.transparent)
        q = QPainter(im)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        q.translate(m + r.width() / 2, m + base)
        q.scale(k, k)
        q.strokePath(s, QPen(Qt.GlobalColor.black, g, Qt.PenStyle.SolidLine, PLANA, REDONDA))
        q.fillPath(s, QColor('#000000'))
        q.end()
        return im

    def tinta(im, c):
        q = QPainter(im)
        q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        q.fillRect(QRectF(0, 0, r.width() + 2 * m, r.height() + 2 * m), QColor(c))
        q.end()
        return im

    gordo = mascara(13)
    for dy, c in ((13.0, '#5A1244'), (8.5, '#A02C42'), (4.0, '#DB6A2E'), (0.0, '#FFC46A')):
        p.drawImage(QPointF(-m, -m + dy * k), tinta(gordo, c))
    p.drawImage(QPointF(-m, -m), tinta(mascara(7), '#4A1638'))
    p.save()
    p.translate(r.width() / 2, base)
    p.scale(k, k)
    p.fillPath(s, grad(0, -h, 0, 0, (0, '#FFFBF0'), (0.62, '#FFF0D2'), (1, '#FFCF8C')))
    p.restore()


def _p_palabra(p, r, texto, fuente, k, cabe=None):
    """La palabra de la página, centrada en `r` (si no cabe, se encoge), con el bloque oscuro macizo: sin huecos por donde se cuele el video."""
    s, w, h = letras(texto, fuente)
    k = min(k, ((cabe or r.width() - 2 * AIRE) + 20) / (w + 40))
    base = r.height() / 2 + h * k / 2
    p.save()
    p.translate(r.width() / 2, base)
    p.save()
    p.scale(k, -0.60 * k)
    p.translate(0, 26)
    p.fillPath(s, grad(0, 0, 0, -h * 1.02, (0, color('#FFC98A', 0.90)), (0.55, color(CORAL, 0.70)), (1, color(MAGENTA, 0))))
    p.restore()
    p.scale(k, k)
    p.setPen(QPen(QColor('#1B0828'), 48, Qt.PenStyle.SolidLine, PLANA, REDONDA))
    p.setBrush(QColor('#1B0828'))
    for q in s.toSubpathPolygons():                        # cada contorno, relleno: macizo
        p.drawPolygon(q)
    p.restore()
    _p_rotulo(p, r, s, h, base, k)


def _ocaso(r):
    """(medio lado, centro del sol, su radio, altura del horizonte) del pedestal."""
    k = r.width() / 2
    return k, QPointF(r.center().x(), r.y() + k), k, r.y() + k * 1.41


def _p_ocaso_luz(p, r):
    k, c, R, y = _ocaso(ancha(r, -AIRE))
    m = MARGEN
    p.save()
    p.setClipRect(QRectF(-m, -m, r.width() + 2 * m, y + m))
    halo(p, c, k + 56, '#FF7A3C', 0.95)
    for i in range(12):
        aro(p, c, k + 16 - 1.5 - i * 1.5, k + 16 + 1.5 + i * 1.5, color(ROSA, 0.065))
    p.restore()
    s = QPainterPath()                                     # el charco: la luz del sol aplastada sobre el asfalto
    s.addRect(QRectF(-m, y, r.width() + 2 * m, r.bottom() - y + m))
    g = QRadialGradient(QPointF(0, 0), k + 50)
    for q, a in ((0, 0.75), (0.4, 0.46), (0.75, 0.16), (1, 0)):
        g.setColorAt(q, color(mezcla(CORAL, MAGENTA, q), a))
    b = QBrush(g)
    b.setTransform(QTransform.fromTranslate(c.x(), y).scale(1.0, (r.bottom() - y) / (k + 50)))
    p.fillPath(s, b)


def _p_ocaso(p, r):
    """Lo que no se mueve: la luz del cielo, el disco, el arco de neón que lo rodea y, debajo del horizonte, el asfalto encendido."""
    k, c, R, y = _ocaso(ancha(r, -AIRE))
    m = MARGEN
    en_grueso(p, r, _p_ocaso_luz)
    p.setClipRect(QRectF(-m, -m, r.width() + 2 * m, y + m))
    s = QPainterPath()
    s.addEllipse(c, R, R)
    p.fillPath(s, grad(0, c.y() - R, 0, y, (0, '#FFF6D2'), (0.38, '#FFC95A'), (0.66, '#FF7A4A'), (1, '#E0286E')))
    aro(p, c, R - 2.2, R, color('#FFFBEA', 0.8))
    aro(p, c, k + 13, k + 19, ROSA)
    aro(p, c, k + 14.9, k + 17.1, '#FFE1EC')


def _p_carta(p, r, lado, viva):
    """Una carta contra el cielo del atardecer: filo claro por todo el contorno para despegarla y el neón de abajo a plena luz, de oro a magenta."""
    f = r.adjusted(0, 0, 0, -5)
    s, b = losa(f), f.bottom()
    p.fillPath(losa(r.adjusted(0, 3, 0, 5)), color('#0B0312', 0.45))
    p.fillPath(losa(r.adjusted(0, 5, 0, 0)), grad(r.x(), 0, r.right(), 0, (0, '#C2603C'), (0.5, '#A8324E'), (1, '#B0246A')))
    p.fillPath(s, grad(0, f.y(), 0, b, (0, '#4A1D5E'), (0.6, '#5F1A4F'), (0.85, '#5C1743'), (1, '#6E1A44')) if viva else grad(0, f.y(), 0, b, (0, '#4A2660'), (0.80, '#301745'), (1, '#4E1C49')))
    p.fillPath(s, grano(p.device().devicePixelRatioF()))
    if viva:
        tubo(p, s, grad(f.x(), b, f.right(), f.y(), (0, '#FFD08A'), (0.45, '#FF5D86'), (1, ROSA)), 3.0)
        return trazo(p, s, CREMA, 1.3)
    trazo(p, s, grad(0, f.y(), 0, b, (0, '#9A5EAA'), (1, '#E07A8E')), 1.3)
    if lado == 0:
        q = linea((f.x(), b - 46), (f.x(), b), (f.right() - 8, b))
    else:
        q = linea((f.x() + 8, b), (f.right(), b), (f.right(), b - 46))
    tubo(p, q, grad(f.x(), 0, f.right(), 0, (0, '#FFC46A'), (0.5, '#FF7A4A'), (1, '#FF4F9A')), 3.0)
    trazo(p, q, color(CREMA, 0.85), 1.1)


def _p_cupula(p, r, viva):
    c, k = r.center(), r.width() / 2
    if viva:
        for i in range(8):
            aro(p, c, k * 0.93, k * 0.93 + 3 + i * 1.9, color(ROSA, 0.075))
    colores = ('#5A1244', '#C96A22', '#FFBE62', '#4A1638') if viva else ('#1F1029', '#251531', '#6B5276', '#2C1B37')    # sombra, grosor, filo y hueco
    for d, dy, col in zip((0.93, 0.93, 0.93, 0.865), (0.045, 0.02, -0.035, -0.035), colores):
        s = QPainterPath()
        s.addEllipse(c + QPointF(0, k * dy), k * d, k * d)
        p.fillPath(s, QColor(col))


def _p_tecla(p, r):
    halo(p, r.center(), r.width() / 2 + 11, ROSA, 0.75)
