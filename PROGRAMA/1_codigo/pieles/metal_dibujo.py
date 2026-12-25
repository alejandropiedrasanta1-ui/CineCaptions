# CineCaptions · By Cinema Productions
# 1_codigo/pieles/metal_dibujo.py — v6.14: con qué se dibuja la piel de «Metal líquido»: el material, los bordes, las letras y los objetos sacados de su GO.
"""
El cromo no es un degradado: `_reflejos()` es el mapa de entorno de go_vivo/metal.py (techo de luz, tiras a los lados, horizonte negro, rebote naranja del suelo y canto
iridiscente) pasado UNA vez a una tabla [inclinación, rumbo]. Cada pieza calcula hacia dónde mira cada punto de su borde y lee ahí su color: por eso el blanco se pega al canto
de arriba, dobla en las esquinas y abajo se vuelve naranja, sea una tarjeta, un interruptor a medio cruzar o una letra. El centro es laca lisa: ahí va el texto.
Las piezas se guardan como losetas (esquinas + un tramo que se estira): redimensionar no recalcula nada.
"""
import math
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPainterPathStroker, QPen

from pieles.base import MARGEN, ruta
from pieles.recuerdo import anota

F = np.float32
LACA, POZO, PERLA, FUNDIDO, ROJO = '#220E0F', '#120607', '#FFE9DD', '#FF8148', '#C4161C'
OSCUROS = {LACA.lower(), POZO.lower(), '#2b0f10'}          # en estos el canto se funde con el cuerpo, como en la gota del GO; en los demás, el color empieza de golpe
NT, NF = 96, 240                                          # la tabla: del canto (0) al centro (1) × todos los rumbos


def _s(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def _u(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def _rebote(x, s=1.9):
    x = max(0.0, min(1.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x * x


@lru_cache(maxsize=2)
def _reflejos(mate=False):
    """El estudio, visto en una gota: color de pantalla para cada inclinación (t) y rumbo (0 = derecha, 90 = arriba)."""
    t = np.linspace(0, 1, NT, dtype=F)[:, None]
    g = np.linspace(0, 2 * math.pi, NF, endpoint=False, dtype=F)[None]
    s = (1 - t) ** 1.25
    nz = np.sqrt(np.maximum(1 - s * s, 0))
    x, y, z = 2 * nz * s * np.cos(g), 2 * nz * s * np.sin(g), np.broadcast_to(1 - 2 * nz * nz, (NT, NF))
    w = np.array([1.35, .17, .052], F)                     # la pared naranja, en luz
    c = w * (.30 + .82 * _s(-.75, .55, y))[..., None]
    c += (np.array([.035, .008, .010], F) - c) * _s(.10, -.42, z)[..., None]
    c *= ((1 - .86 * np.exp(-((y + .02) * 7) ** 2) * _s(.95, .2, z)) * (1 - .84 * _s(.62, .97, z)))[..., None]
    iy, ix = 1 / np.maximum(np.abs(y), .02), 1 / np.maximum(np.abs(x), .02)

    def luz(donde, col, a, b, ca, cb, ma, mb, bl, f=1.0):
        k = donde * _s(ma + bl, ma - bl, np.abs(a - ca)) * _s(mb + bl, mb - bl, np.abs(b - cb)) * f
        c[:] += k[..., None] * np.array(col, F)
    a, b = x * iy, z * iy
    luz(y > .02, (5.2, 5.0, 4.8), a, b, -.35, .10, 1.15, .52, .06, (.72 + .28 * np.sin(a * 2)) * (.45 + .65 * _s(-.45, .5, b)))
    luz(y > .02, (2.6, 2.34, 2.1), a, b, 1.75, .25, .22, .8, .05)
    luz(y < -.02, w * 1.7, a, b, .2, .3, 1.4, .32, .25)
    a, b = y * ix, z * ix
    luz(x < -.02, (3.4, 3.2, 3.0), a, b, -.15, -.10, .95, .13, .03)
    luz(x > .02, (1.9, 2.25, 2.6), a, b, -.1, -.02, .8, .055, .02)
    luz(x > .02, (1.2, 1.45, 1.7), a, b, -.1, .20, .8, .03, .02)
    fil = .5 + .5 * np.cos(6.2832 * (np.array([0, .36, .62], F) + (1.05 * nz + .20 * np.cos(g) + .12 * np.sin(g))[..., None]))
    k = (.55 * _s(1, .30, nz))[..., None]                  # la película irisada, solo en el canto
    c = c * (.72 + .28 * (1 - nz) ** 3)[..., None] * (1 - k + k * (.45 + 1.1 * fil)) + fil * fil * (.34 * _s(.62, .05, nz))[..., None]
    c = c * .85
    c = np.clip(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0, 1) ** (1 / 2.2)
    return (c * .30 + np.array([.30, .17, .15], F) * .5 if mate else c).astype(F)


def _rgb(c):
    return np.array(QColor(c).getRgbF()[:3], F)


def _u32(rgb, al=1.0):
    """Color de 0 a 1 y su alfa → el píxel ya multiplicado de Qt."""
    c = (np.clip(rgb, 0, 1) * np.asarray(al, F)[..., None] * 255 + .5).astype(np.uint32)
    return (np.asarray(np.asarray(al, F) * 255 + .5).astype(np.uint32) << 24) | (c[..., 0] << 16) | (c[..., 1] << 8) | c[..., 2]


@lru_cache(maxsize=80)
def _tabla(cuerpo, nucleo, hueco=False, mate=False, paso=1):
    """Los reflejos ya mezclados con el color del cuerpo (que empieza en `nucleo`), en píxeles de Qt: pintar una pieza es solo leer aquí. `paso`: cuántas filas de la
    tabla caben en un píxel; se promedian y los cantos de las luces salen suaves sin pintar al doble."""
    t = np.linspace(0, 1, NT, dtype=F)[:, None]
    c, q = _reflejos(mate), _s(nucleo[0], nucleo[1], t)[..., None]
    al = 1 - _s(.52, .60, t) if hueco else np.ones_like(t)
    c = np.concatenate(((c + (_rgb(cuerpo) - c) * q) * al[..., None], np.broadcast_to(al[..., None], (NT, NF, 1))), axis=2)
    if paso > 1:
        z = np.cumsum(np.concatenate((np.repeat(c[:1], paso // 2 + 1, 0), c, np.repeat(c[-1:], paso - paso // 2 - 1, 0))), axis=0, dtype=np.float64)
        c = ((z[paso:] - z[:-paso]) / paso).astype(F)
    c = (np.roll(c, 1, 1) + 2 * c + np.roll(c, -1, 1)) * F(63.75) + F(.5)
    c = np.clip(c, 0, 255).astype(np.uint32)
    return ((c[..., 3] << 24) | (c[..., 0] << 16) | (c[..., 1] << 8) | c[..., 2]).ravel()


@lru_cache(maxsize=16)
def _tabla_sombra(fuerza):
    a = np.linspace(0, 1, 256, dtype=F)                    # 0 = pegada a la pieza, 1 = a 12 px
    return _u32(np.broadcast_to(_rgb('#4A0E02'), (256, 3)), fuerza * np.exp(-(a * 2) ** 2) * (1 - a))


def _qimagen(px):
    return QImage(px.data, px.shape[1], px.shape[0], px.shape[1] * 4, QImage.Format.Format_ARGB32_Premultiplied).copy()


def _tapar(px, i, al):
    """Suaviza el canto: multiplica esos píxeles por su cobertura y devuelve lo que pesan."""
    v = px[i]
    a = (al * 256).astype(np.uint32)
    return (((v & 0xFF00FF) * a >> 8) & 0xFF00FF) | (((v >> 8 & 0xFF00FF) * a) & 0xFF00FF00)


def _nucleo(cuerpo, bola=False):
    return (.56, .92) if cuerpo in OSCUROS else (.34, .44) if bola else (.44, .54)


@lru_cache(maxsize=220)
@anota
def _gota(w, h, radio, bisel, k, cuerpo, fase=0, sombra=0.4, onda=0.16, hueco=False, mate=False, hundida=False, cuello=0.0, bola=False):
    """Una gota de w×h px (de imagen, `k` por punto) con su margen. `onda`: cuánto ondula el metal; `cuello`: el que la une por debajo a lo que tenga al lado."""
    m = round(MARGEN * k)
    x, y = np.arange(w + 2 * m, dtype=F) + F(.5 - m - w / 2), np.arange(h + 2 * m, dtype=F) + F(.5 - m - h / 2)
    qx, qy = np.abs(x) - F(w / 2 - radio), np.abs(y) - F(h / 2 - radio)
    mx, my = np.maximum(qx, 0), np.maximum(qy, 0)
    l = np.sqrt((mx * mx)[None] + (my * my)[:, None])
    d = l + np.minimum(np.maximum(qx[None], qy[:, None]), 0) - F(radio)
    if cuello:                                             # otra gotita que asoma por debajo, fundida con la grande (unión suave de distancias)
        cy, z = F(h / 2 + cuello * k - 4 * k), F(9 * k)
        l2 = np.sqrt((x * F(.62))[None] ** 2 + (y - cy)[:, None] ** 2) + F(1e-3)
        d2 = l2 - F(5 * k)
        fu = np.clip(F(.5) + F(.5) * (d2 - d) / z, 0, 1)
        d = d2 + (d - d2) * fu - z * fu * (1 - fu)
    if sombra:
        y2 = np.maximum(np.abs(y - F(4 * k)) - F(h / 2 - radio), 0)
        a = np.sqrt((mx * mx)[None] + (y2 * y2)[:, None]) + F(3 * k - radio)
        px = _tabla_sombra(sombra)[np.clip(a * F(255 / (12.5 * k)), 0, 255).astype(np.uint8)]
    else:
        px = np.zeros(d.shape, np.uint32)
    px[d <= -.5] = 0 if hueco else _u32(_rgb(cuerpo))
    i = np.flatnonzero((d < .5) & (d > -bisel * (1 + 1.5 * onda)))
    fi, co = np.divmod(i, d.shape[1])
    di, qa, qb, xi, yi = d.ravel()[i], qx[co], qy[fi], x[co], y[fi]
    esq = (qa > 0) & (qb > 0)
    gx, gy = np.where(esq, np.maximum(qa, 0), qa > qb) * np.sign(xi), np.where(esq, np.maximum(qb, 0), qa <= qb) * np.sign(yi)
    if cuello:                                             # (con el cuello, hacia dónde cae el borde se mide en el propio campo)
        gy, gx = (v.ravel()[i] for v in np.gradient(d))
    b = bisel * (1 + onda * (np.sin((xi + yi * .6) * F(.055 / k) + fase) + .5 * np.sin((xi - yi) * F(.09 / k) + fase * 2.1 + 1))) if onda else bisel
    t = np.clip(-di / b, 0, 1)
    if cuello:                                             # por dentro del cuello, naranja liso: ahí el borde no apunta a ningún lado
        d2 = (yi > h / 2 - k) & (t > .24)
        t, gx, gy = np.where(d2, F(.24), t), np.where(d2, F(0), gx), np.where(d2, F(1), gy)
    rumbo = np.arctan2(gy if hundida else -gy, -gx if hundida else gx)
    v = _tabla(cuerpo, _nucleo(cuerpo, bola), hueco, mate, max(1, min(24, round(NT / bisel))))[(t * (NT - 1) + .5).astype(np.int32) * NF + (rumbo * F(NF / 6.2831853) + NF + .5).astype(np.int32) % NF]
    j = np.flatnonzero(di > -.5)
    al, z = .5 - di[j], px.ravel()
    v[j] = _tapar(v, j, al) + _tapar(z, i[j], 1 - al)
    z[i] = v
    return _qimagen(z.reshape(d.shape))


def _k(p):
    return round(p.device().devicePixelRatioF(), 2)


def _cuadra(p, r):
    """`r` en píxeles enteros de pantalla (cantos nítidos al 125 y 150 %); si la pieza va girada, tal cual."""
    t = p.combinedTransform()
    if abs(t.m12()) > 1e-6 or t.m11() <= 0:
        return r
    a, b = t.map(r.topLeft()), t.map(r.bottomRight())
    i = t.inverted()[0]
    return QRectF(i.map(QPointF(round(a.x()), round(a.y()))), i.map(QPointF(round(b.x()), round(b.y()))))


def _pieza(p, r, radio, bisel, cuerpo, op=1.0, tramo=44, **mas):
    """Pinta una gota del tamaño de `r`: las esquinas tal cual, los tramos de en medio estirados y el centro liso."""
    if op <= 0.004 or r.width() < 2 or r.height() < 2:
        return
    r, k = _cuadra(p, r), _k(p)
    radio = min(radio, r.width() / 2, r.height() / 2)
    c = math.ceil(max(radio, bisel) * k) + 1
    w, h, m = round(r.width() * k), round(r.height() * k), round(MARGEN * k)
    v = round(tramo * k)
    W, H = min(w, 2 * c + v) if h > 2 * c + 2 else min(w, 2 * c + 3 * v), min(h, 2 * c + v)
    if abs(p.combinedTransform().m12()) > 1e-6:            # girada (las cartas del Escenario): de una pieza, que los trozos sueltos enseñarían la junta
        W, H = w, h
    im = _gota(W, H, round(radio * k, 1), max(.1, round(bisel * k, 1)), k, QColor(cuerpo).name(), **mas)      # (una pieza que aún no tiene ancho pedía un canto de 0: división por cero al pintar)
    p.save()
    p.setOpacity(p.opacity() * op)
    if W == w and H == h:
        p.drawImage(QRectF(r.x() - m / k, r.y() - m / k, r.width() + 2 * m / k, r.height() + 2 * m / k), im, QRectF(im.rect()))
    else:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)   # (así dos trozos vecinos redondean igual y no queda rendija)
        cx, cy = min(c, W // 2), min(c, H // 2)
        X = ((0, m + cx, r.x() - m / k, r.x() + cx / k), (m + cx, m + W - cx, r.x() + cx / k, r.right() - cx / k), (m + W - cx, W + 2 * m, r.right() - cx / k, r.right() + m / k))
        Y = ((0, m + cy, r.y() - m / k, r.y() + cy / k), (m + cy, m + H - cy, r.y() + cy / k, r.bottom() - cy / k), (m + H - cy, H + 2 * m, r.bottom() - cy / k, r.bottom() + m / k))
        for i, (x0, x1, u0, u1) in enumerate(X):
            for j, (y0, y1, v0, v1) in enumerate(Y):
                if x1 > x0 and y1 > y0 and u1 > u0 and v1 > v0:
                    if i == j == 1:
                        if not mas.get('hueco'):
                            p.fillRect(QRectF(u0, v0, u1 - u0, v1 - v0), QColor(cuerpo))
                    else:
                        p.drawImage(QRectF(u0, v0, u1 - u0, v1 - v0), im, QRectF(x0, y0, x1 - x0, y1 - y0))
    p.restore()


def _bola(p, c, d, cuerpo=LACA, estira=1.0, ang=0.0, op=1.0):
    """Una gota redonda de mercurio (bola de cromo de verdad); `estira` la alarga en la dirección `ang` sin que cambie de volumen."""
    if d < 0.8 or op <= 0.004:
        return
    k = _k(p)
    n = next((x for x in (16, 32, 64, 128, 256) if x >= d * k * .8), 512)
    im = _gota(n, n, n / 2, n / 2, n / 30.0, QColor(cuerpo).name(), 0, 0.0, 0.0, bola=True)
    m = (im.width() - n) / 2
    p.save()
    p.setOpacity(p.opacity() * op)
    p.translate(c)
    if estira != 1.0:
        p.rotate(ang)
        p.scale(estira, 1 / estira ** .7)
        p.rotate(-ang)
    p.drawImage(QRectF(-d / 2 - 1, -d / 2 - 1, d + 2, d + 2), im, QRectF(m - n / d, m - n / d, n + 2 * n / d, n + 2 * n / d))
    p.restore()


def _visto(a):
    s = QPainterPath(QPointF(0, a * .42))
    s.lineTo(a * .32, a * .74)
    s.lineTo(a * .92, a * .08)
    t = QPainterPathStroker()
    t.setWidth(a * .24)
    t.setCapStyle(Qt.PenCapStyle.RoundCap)
    t.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return t.createStroke(s).simplified()


@lru_cache(maxsize=12)
def _relieve(texto, alto, k, familia, peso):
    """Letras (o el visto) de cromo: la cara refleja el estudio, con su horizonte, sobre laca oscura y con un cordón que coge los mismos reflejos. Devuelve la imagen y, de cada letra,
    (dónde empieza y acaba en la imagen, dónde va en la palabra); y lo que mide la palabra."""
    b = max(2, round(alto * k * .040))
    s, sitios, m = [], [0.0], 2 * b + 2
    if familia:
        f = QFont(familia)
        f.setPixelSize(max(4, round(alto * k)))
        f.setWeight(QFont.Weight(peso))
        fm = QFontMetricsF(f)
        junta = any(0x590 <= ord(c) < 0x3000 for c in texto)       # (el árabe y el hindi van enlazados: de una pieza)
        for i, c in enumerate([texto] if junta else texto):
            s.append(QPainterPath())
            s[-1].addText(QPointF(0, 0), f, c)
            s[-1].setFillRule(Qt.FillRule.WindingFill)     # (hay letras hechas de trozos que se pisan)
            sitios.append(fm.horizontalAdvance(texto[:i + 1]) + b * 2.0 * (i + 1))
    else:
        s, sitios = [_visto(alto * k)], [0.0, alto * k]
    cajas = [x.boundingRect() for x in s]
    y0, y1 = min(c.top() for c in cajas), max(c.bottom() for c in cajas)
    trozos, x = [], 0
    for c, z in zip(cajas, sitios):
        w = math.ceil(c.width()) + 2 * m
        trozos.append((x, x + w, z + c.x() - m))
        x += w
    im = QImage(max(1, x), max(1, math.ceil(y1 - y0)) + 2 * m, QImage.Format.Format_Grayscale8)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.setPen(QPen(QColor('#FFFFFF'), b * 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    q.setBrush(QColor('#FFFFFF'))
    for t, c, g in zip(trozos, cajas, s):
        g = g.translated(t[0] + m - c.x(), m - y0)
        q.drawPath(g)
        for y in g.toSubpathPolygons():                    # (cada contorno, relleno: los ojos de las letras quedan cerrados, oscuros)
            s2 = QPainterPath()
            s2.addPolygon(y)
            q.fillPath(s2, q.brush())
    q.end()
    a = np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), im.bytesPerLine())[:, :im.width()]
    h = a.astype(F) * F(1 / 255 / (2 * b + 1) ** 4)
    for _ in range(2):                                     # el desenfoque (dos cajas) hace de altura: el cordón sube redondo desde el borde
        z = np.cumsum(np.pad(h, ((b + 1, b), (0, 0))), axis=0, dtype=F)
        h = z[2 * b + 1:] - z[:-2 * b - 1]
        z = np.cumsum(np.pad(h, ((0, 0), (b + 1, b))), axis=1, dtype=F)
        h = z[:, 2 * b + 1:] - z[:, :-2 * b - 1]
    px = (a > 252).astype(np.uint32).ravel() * _u32(_rgb('#1B0809'))
    i = np.flatnonzero((a > 2) & (h < .80))
    r, w = h.ravel(), h.shape[1]
    gx, gy = r[np.minimum(i + 1, r.size - 1)] - r[i - 1], r[np.minimum(i + w, r.size - 1)] - r[i - w]
    t = np.clip((r[i] - F(.36)) * F(1.32), 0, 1)           # (el blanco del techo se lleva medio cordón)
    v = _tabla('#1b0809', (.46, .53), paso=max(1, min(24, round(NT / (b * 4)))))[(t * (NT - 1)).astype(np.int32) * NF + (np.arctan2(gy, -gx) * F(NF / 6.2831853) + NF).astype(np.int32) % NF]
    px[i] = _tapar(v, slice(None), a.ravel()[i] * F(1 / 255))
    im = _qimagen(px.reshape(a.shape))
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.setPen(Qt.PenStyle.NoPen)
    alt = im.height() - 2 * m
    for t, c, g in zip(trozos, cajas, s):                  # la cara: el cielo del estudio, el horizonte (una ola que cruza la palabra) y el suelo naranja que vuelve a aclararse
        q.save()
        q.setClipPath(g.translated(t[0] + m - c.x(), m - y0))
        z = QLinearGradient(0, m, 0, m + alt)
        for x, y in ((0, '#FFFFFF'), (.30, '#FFF3EC'), (.56, '#FFD0B8'), (.62, '#D9552A'), (.74, '#FF8A50'), (.90, '#FFDCC8'), (1, '#FFFFFF')):
            z.setColorAt(x, QColor(y))
        q.fillRect(QRectF(t[0], 0, t[1] - t[0], im.height()), z)
        ola = [(t[0] + (t[1] - t[0]) * i / 4, m + alt * (.555 + .045 * math.sin((t[2] + (t[1] - t[0]) * i / 4) / max(1.0, alto * k) * 2.6 + .6))) for i in range(5)]
        o = _curva([(x, y + alt * (.062 + .02 * math.sin(x * .02))) for x, y in reversed(ola)], _curva(ola))
        o.closeSubpath()
        q.setBrush(QColor('#8E2A14'))                      # (granate, no negro: la letra no se parte en dos)
        q.drawPath(o)
        q.restore()
    q.end()
    x0, x1 = min(t[2] for t in trozos), max(t[2] + t[1] - t[0] for t in trozos)
    return im, [(a, b, z - x0) for a, b, z in trozos], x1 - x0


def _curva(pts, s=None, cerrada=False):
    """Una línea suave por esos puntos (Catmull-Rom)."""
    s = s or QPainterPath(QPointF(*pts[0]))
    s.lineTo(QPointF(*pts[0]))
    z = len(pts) - 1
    for i in range(z):
        a, b, c, d = pts[(i - 1) % z if cerrada else max(0, i - 1)], pts[i], pts[i + 1], pts[(i + 2) % z if cerrada else min(z, i + 2)]
        s.cubicTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1])
    return s


@lru_cache(maxsize=4)
def _objeto(nombre):
    """El objeto del GO, sacado de su shader sin las letras (2_recursos/pieles): el color y, aparte, la transparencia. Se lee una
    vez (unos milisegundos) y se pinta tal cual, a la escala que toque. None si falta el archivo."""
    from sfx_rules import base_recursos
    c, a = (QImage(str(base_recursos() / 'pieles' / (nombre + x))) for x in ('.jpg', '_a.jpg'))
    if c.isNull() or a.isNull():
        return None
    c = c.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    c.setAlphaChannel(a.convertToFormat(QImage.Format.Format_Grayscale8))
    return c


def _pon_objeto(p, nombre, c, d):
    """Lo pinta centrado en `c`, con `d` de lado: la imagen de 640 px o la de 1200, la que baste. False si no está."""
    im = _objeto(nombre + ('_2' if d * _k(p) > 820 else '_1')) or _objeto(nombre + '_1')
    if im is None:
        return False
    p.drawImage(_cuadra(p, QRectF(c.x() - d / 2, c.y() - d / 2, d, d)), im, QRectF(im.rect()))
    return True


def _canal(p, r):
    """Un surco fino: hondo, con el labio de abajo cogiendo luz (para lo que mide menos de 14 px: ahí el cromo entero sería ruido)."""
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#FFC2A6'))
    p.drawPath(ruta(r, 99))
    p.setBrush(QColor(POZO))
    p.drawPath(ruta(r.adjusted(0, -.4, 0, -1.2), 99))


def _lleno(p, r):
    """El metal fundido dentro de un surco, con su línea de luz arriba."""
    h = r.height()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(FUNDIDO))
    p.drawPath(ruta(r, h))
    if r.width() > h * 1.6 and h > 3.5:
        p.setBrush(QColor('#FFF3EC'))
        p.drawPath(ruta(QRectF(r.x() + h * .4, r.y() + h * .16, r.width() - h * .8, max(1.0, h * .16)), h))


def _mancha(p, c, R, col, lobulos=9, hondo=.10, giro=0.0, hueco=0.0):
    """Un charco visto desde arriba: círculo de lóbulos blandos; `hueco`, el agujero que se abre en medio."""
    if R <= 0.5:
        return
    n, pts = lobulos * 6, []
    for i in range(n + 1):
        a, z = i / n * 6.28319 + giro, i / 6 * 6.28319
        q = R * (1 + hondo * (math.sin(z) + .25 * math.sin(2 * z + 1.57)) + hondo * .6 * math.sin(i / n * 6.28319 * 3 + lobulos))
        pts.append((c.x() + math.cos(a) * q, c.y() + math.sin(a) * q))
    s = _curva(pts, None, True)
    s.closeSubpath()
    if hueco > .5:
        s.addEllipse(c, hueco, hueco)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(col))
    p.drawPath(s)
