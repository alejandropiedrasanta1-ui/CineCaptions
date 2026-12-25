# CineCaptions · By Cinema Productions
# 1_codigo/pieles/enjambre_vivo.py — v6.14: «Enjambre de palabras», lo vivo: miles de granos que vuelan juntos, forman cosas, se comen archivos a bocados y, si algo va mal, se caen como arena. Contrato en vida.py.
import math
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainterPath, QPen, QRadialGradient

from pieles.base import color, ruta
from pieles.enjambre_dibujo import CARBON2, CREMA, DENSO, FUEGO, GRISES, NARANJA, ORO, SANGRE, TINTA, granos, halo, puntos, tirada
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, parabola, sale, suave, suelto, telon, tramo

FISICA = {'raton': 1.7, 'casilla': (420.0, 24.0), 'interruptor': (360.0, 26.0), 'boton': (440.0, 28.0)}
TAU = math.tau


def _s(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


@lru_cache(maxsize=24)
def _figura(clave, n):
    """Los granos de un dibujo de lado 100, centrado."""
    return puntos(en(clave, 0, 0, 100), n, 5)


@lru_cache(maxsize=64)
def _letra(txt, fuente, n):
    f = QFont()
    f.fromString(fuente)
    f.setPixelSize(100)
    s = QPainterPath()
    s.addText(0, 0, f, txt)
    b = s.boundingRect()
    if b.isEmpty():
        return None
    x, y, canto = puntos(s.translated(-b.center()), n, 7)
    return x, y, canto


# ---------------------------------------------------------------- la bandada que pasa
def _p_bandada(s, p, r, u, k, azar):
    """Una bandada cruza el hueco como los estorninos: se estira, gira, se aprieta en una bola y se deshace por el otro lado."""
    n = 950
    a, b, c, d, g, g2, g3 = tirada(n, azar % 5)
    W, H = r.width(), r.height()
    q = np.clip(u * 1.28 - .28 * c, 0, 1)                   # unos van delante y otros se rezagan
    ida = 1 if azar % 2 else -1
    x = r.center().x() + ida * W * (.94 * q - .47)
    y = r.center().y() + H * .26 * np.sin(q * 7.2 + .6)
    junta = .30 + .70 * np.abs(np.cos(q * 5.4))
    giro = q * 10
    ox, oy = g * W * .055 * junta, g2 * H * .13 * junta
    x = x + ox * np.cos(giro) - oy * np.sin(giro) * .6 + 3 * k * np.sin(u * 40 + a * TAU)
    y = y + ox * np.sin(giro) * .8 + oy * np.cos(giro) + 3 * k * np.cos(u * 33 + b * TAU)
    x, y = np.clip(x, r.x() + 2, r.right() - 2), np.clip(y, r.y() + 2, r.bottom() - 2)
    calor = np.clip(.42 + .30 * np.sin(q * 12 + g3) + .30 * (d - .4), 0, 1)
    calor[(q <= .004) | (q >= .996)] = -1.0
    vis = min(1, u * 7, (1 - u) * 7)
    halo(p, QPointF(r.center().x() + ida * W * (.94 * u - .47) * .94, r.center().y() + H * .26 * math.sin(u * 7.2 + .6)), 62 * k, NARANJA, .20 * vis)
    granos(p, x, y, calor, FUEGO, 1.7 * k, vis)


def _p_forma(s, p, r, u, k, azar):
    """Los granos sueltos forman un «play», laten dos veces y se dispersan."""
    n = 1100
    a, b, c, d, g, g2, _ = tirada(n, 3 + azar % 4)
    fx, fy, canto = _triangulo(n)
    c0, R = r.center(), min(r.width(), r.height()) * .34
    q = _s((u - .04 - .20 * c) / .24) * (1 - _s((u - .72 - .10 * d) / .16))
    late = 1 + .10 * parabola(tramo(u, .46, .56)) + .10 * parabola(tramo(u, .58, .68))
    w = a * TAU + u * 7
    lejos = R * (1.15 + .35 * b)
    x = c0.x() + (np.cos(w) * lejos) * (1 - q) + fx * R * late * q + g * .7
    y = c0.y() + (np.sin(w) * lejos) * (1 - q) + fy * R * late * q + g2 * .7
    calor = np.clip(.30 + .55 * q + .25 * (d - .5) + .15 * canto, 0, 1)
    vis = min(1, u * 8, (1 - u) * 8)
    halo(p, c0, R * 1.5, NARANJA, .30 * vis * suave(tramo(u, .2, .5)) * (1 - tramo(u, .75, .9)))
    granos(p, x, y, calor, FUEGO, 1.8 * k, vis)


@lru_cache(maxsize=2)
def _triangulo(n):
    s = QPainterPath(QPointF(-55, -78))
    s.quadTo(QPointF(-70, -86), QPointF(-70, -66))
    s.lineTo(-70, 66)
    s.quadTo(QPointF(-70, 86), QPointF(-55, 78))
    s.lineTo(74, 10)
    s.quadTo(QPointF(88, 0), QPointF(74, -10))
    s.closeSubpath()
    x, y, canto = puntos(s, n, 5)
    return x / 100, y / 100, canto


PASAN = [('bandada', 4.2, lambda w, h, k: min(w * .42, 520 * k), lambda w, h, k: 170 * k, _p_bandada), ('bandadita', 3.8, lambda w, h, k: 210 * k, lambda w, h, k: 130 * k, _p_bandada), ('forma', 4.4, lambda w, h, k: 230 * k, lambda w, h, k: 220 * k, _p_forma)]


# ---------------------------------------------------------------- un archivo encima: el panal
def _tarjeta(p, x, y, lado, tipo, ext, giro=0.0):
    c = {'video': NARANJA, 'audio': '#5FC7A6', 'texto': ORO, 'no': '#E5391F'}[tipo]
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150, lado / 150)
    p.setPen(NADA)
    q = QRectF(-75, -50, 150, 100)
    for i in (3, 2, 1):
        p.setBrush(color(c, .10))
        p.drawPath(ruta(q.adjusted(-5 * i, -5 * i, 5 * i, 5 * i), 18 + 5 * i))
    p.setBrush(QColor(CARBON2))
    p.setPen(QPen(QColor(c), 2.6))
    p.drawPath(ruta(q, 18))
    p.setPen(NADA)
    p.setBrush(QColor(CREMA))
    dibujo_de(p, tipo, 0, -2, 46, QColor(CREMA))
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        p.setBrush(QColor(c))
        p.drawPath(ruta(QRectF(20, 32, 64, 27), 9))
        p.setPen(QColor(TINTA if tipo != 'no' else CREMA))
        p.setFont(fuente(16, peso='extra'))
        p.drawText(QRectF(20, 32, 64, 27), int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _noche(p, r, x, y, mal):
    p.fillRect(r, QColor('#0C0603'))
    g = QRadialGradient(QPointF(x, y), max(r.width(), r.height()) * .56)
    for a, c in ((0, '#7A2F08' if not mal else '#5A0E08'), (.35, '#381504' if not mal else '#2A0704'), (1, '#0C0603')):
        g.setColorAt(a, QColor(c))
    p.fillRect(r, g)


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """Un remolino de miles de granos: los más cercanos se van detrás del archivo; al soltarlo se lo comen a bocados y vuelven al corazón, que late. Si no sirve, forman un muro."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    p.save()
    if k < .985:
        p.setOpacity(p.opacity() * suave(k))
    telon(p, r, _noche, round(c.x()), round(c.y()), mal)
    p.restore()
    R, n = radio, 5200
    a, b, h, d, g, g2, g3 = tirada(n, 11)
    tonos = SANGRE if mal else FUEGO
    px, py = pos.x(), pos.y() - 26
    L = math.hypot(r.width(), r.height()) / 2
    llega = float(suave(k))
    # el remolino
    d0 = R * (.62 + 1.9 * h ** 1.7) + (1 - llega) * L * (1.1 + .4 * d)
    vel = 2.6 / (.45 + d0 / R)
    w = a * TAU + t * vel + (1 - llega) * 3
    x, y = c.x() + np.cos(w) * d0 + g * 3, c.y() + np.sin(w) * d0 * .92 + g2 * 3
    calor = np.clip(1.12 - .42 * d0 / R + .22 * (d - .5), .02, 1)
    latido = 0.0
    if mal:                                                 # el muro: se ponen todos entre el archivo y el centro
        q = float(suave(cerca)) * _s((h * -1.0 + 1.05) * 1.6)
        ang = math.atan2(py - c.y(), px - c.x())
        ww = ang + g * .52
        dd = R * (1.02 + .055 * g2 + .06 * np.sin(t * 21 + a * 9))
        x, y = x * (1 - q) + (c.x() + np.cos(ww) * dd) * q, y * (1 - q) + (c.y() + np.sin(ww) * dd) * q
        calor = np.clip(calor + .35 * q, 0, 1)
    elif u is None:                                         # la avanzadilla rodea el archivo
        va = b < .34
        q = float(suave(tramo(cerca, .05, .8))) * va * _s(1.4 - h)
        ww = a * TAU * 3 - t * 3.2
        aa, bb = 104 + 13 * g + 6 * np.sin(t * 6 + d * 9), 74 + 11 * g2
        x, y = x * (1 - q) + (px + np.cos(ww) * aa) * q, y * (1 - q) + (py + np.sin(ww) * bb) * q
        calor = np.clip(calor + .4 * q, 0, 1)
        latido = .06 * math.sin(t * 6) * cerca
    else:                                                   # se lo llevan a trozos
        va = b < .62
        sale_ = .04 + .34 * d + .05 * h
        q = _s((v - sale_) / .30)
        ox, oy = px + (h - .5) * 146, py + (a - .5) * 96
        giro = 3.4 * q + w * 0
        dx, dy = ox - c.x(), oy - c.y()
        e = 1 - q
        xx, yy = c.x() + (dx * np.cos(giro) - dy * np.sin(giro)) * e, c.y() + (dx * np.sin(giro) + dy * np.cos(giro)) * e
        dentro = va & (v < sale_ + .30)
        x, y = np.where(dentro, xx + g * 2, x), np.where(dentro, yy + g2 * 2, y)
        calor = np.where(dentro, np.where(q > .93, -1.0, np.clip(.55 + .45 * q, 0, 1)), calor)
        z = tramo(v, .66, 1)                                # y el corazón revienta en un anillo
        if z > 0:
            f = float(sale(z)) * R * (1.6 + 1.0 * h) * (d < .5)
            x, y = x + np.cos(w) * f, y + np.sin(w) * f
            calor = np.where(d < .5, np.clip(1.0 - z, 0, 1), calor)
        latido = .34 * parabola(tramo(v, .46, .74))
    if u is not None and v < .46:                           # lo que queda del archivo: se va quedando sin trozos
        p.save()
        celdas, nx, ny = QPainterPath(), 9, 6
        for i in range(nx):
            for j in range(ny):
                if v < .04 + .36 * suelto(i * ny + j, 3):
                    celdas.addRect(QRectF(px - 92 + i * 184 / nx, py - 70 + j * 140 / ny, 184 / nx + .4, 140 / ny + .4))
        p.setClipPath(celdas, Qt.ClipOperation.IntersectClip)
        _tarjeta(p, px, py, 150, tipo, ext)
        p.restore()
    nucleo = R * (.52 + .10 * suave(cerca) * (not mal) + latido) * llega
    halo(p, c, nucleo * 3.2, '#E5391F' if mal else NARANJA, .55)
    p.setPen(NADA)
    g_ = QRadialGradient(c, max(1.0, nucleo))
    for a_, co in ((0, '#FFF6E0'), (.45, '#FFC65E'), (.85, '#FF8F2E'), (1, '#C9560E')) if not mal else ((0, '#FFB79A'), (.5, '#E5391F'), (1, '#6E1208')):
        g_.setColorAt(a_, QColor(co))
    p.setBrush(g_)
    p.drawEllipse(c, nucleo, nucleo)
    p.setBrush(QColor(TINTA))
    if mal:
        p.drawPath(en('no_valido', c.x(), c.y(), nucleo * 1.0))
    else:
        q = nucleo * .46                                    # la flecha de «aquí»
        p.save()
        p.translate(c.x(), c.y() + nucleo * .05 * math.sin(t * 5))
        f = QPainterPath(QPointF(-q * .30, -q * .95))
        for z in ((q * .30, -q * .95), (q * .30, -q * .05), (q * .85, -q * .05), (0, q * .95), (-q * .85, -q * .05), (-q * .30, -q * .05)):
            f.lineTo(*z)
        f.closeSubpath()
        p.drawPath(f)
        p.restore()
    granos(p, x, y, calor, tonos, 1.9 * max(.7, R / 172), min(1.0, k * 3))
    if u is None:
        _tarjeta(p, px + (5 * math.sin(t * 26) * cerca if mal else 0), py + 26 * (1 - k), 162 * llega * (1 - .08 * cerca * (not mal)), tipo, ext, 3 * math.sin(t * 2.2))


# ---------------------------------------------------------------- miniescenas
def escena(s, p, r, clave, u, t, v=None):
    """Los granos llegan en espiral y forman el dibujo, que se enciende; al acabar suben como pavesas. Si va mal, se deshace y cae como arena."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    n = 1500
    a, b, h, d, g, g2, _ = tirada(n, 6)
    fx, fy, canto = _figura(clave, n)
    lado = 96 * k / 100
    fuera = tramo(u, .82, 1)
    q = _s((u - .02 - .20 * h) / .26)
    giro = 0.0
    dy = 0.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .7) + suave(tramo((t * .7) % 1, 0, .6)))
    elif clave == 'activada':
        giro = -36 * bota(tramo(u, .46, .64))
    elif clave == 'descarga':
        dy = 6 * k * math.sin(t * 5)
    co, si = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    tx, ty = (fx * co - fy * si) * lado, (fx * si + fy * co) * lado + dy
    w = a * TAU + 5.0 * (1 - q) + t * .5
    lejos = 92 * k * (.72 + .28 * b)
    tiembla = .8 * k
    x = c.x() + np.cos(w) * lejos * (1 - q) + tx * q + g * tiembla * .5 + np.sin(t * 9 + a * TAU) * tiembla * .6 * q
    y = c.y() + np.sin(w) * lejos * (1 - q) + ty * q + g2 * tiembla * .5
    calor = np.clip(.34 + .40 * q + .26 * (d - .5) + .20 * canto, 0, 1)
    tono = SANGRE if mal else FUEGO
    lleno = suave(tramo(u, .30, .44))
    if mal and u > .44:                                     # empieza a soltar arena, y no para
        z = (t * .55 + d * 3) % 1.6
        cae = (h < .55) & (z < 1)
        y = np.where(cae, y + 92 * k * z ** 2, y)
        x = np.where(cae, x + g * 7 * k * z, x)
        calor = np.where(cae, np.clip(calor * (1 - .7 * z), 0, 1), calor)
        lleno *= .62 + .10 * math.sin(t * 11)
    if fuera > 0:
        z = np.clip((fuera * 1.5 - .5 * b), 0, 1)
        y = y - 74 * k * z ** 1.4 * (.5 + d) if not mal else y + 95 * k * z ** 2
        x = x + np.sin(z * 6 + a * TAU) * 15 * k * z
        calor = np.where(z >= 1, -1.0, calor * (1 - .8 * z))
        lleno *= 1 - tramo(fuera, 0, .35)
    hondo = QRadialGradient(c, 100 * k)                     # (un fondo oscuro que se apaga: sobre las palabras del Corrector el dibujo se perdía)
    noche = .86 * suave(tramo(u, .04, .24)) * (1 - tramo(fuera, .3, 1))
    for q_, o_ in ((0, noche), (.72, noche), (1, 0)):
        hondo.setColorAt(q_, color('#0F0704', o_))
    p.setPen(NADA)
    p.setBrush(hondo)
    p.drawEllipse(c, 100 * k, 100 * k)
    halo(p, c, 96 * k, '#E5391F' if mal else NARANJA, .16 + .30 * lleno)
    # alrededor da vueltas la guardia; con descarga, solo llena lo que va
    m = 520
    a2, b2, _h, d2, g3, g4, _ = tirada(m, 14)
    ang = a2 * TAU
    radio = 84 * k + g3 * 2.6 * k
    c2 = np.clip(.35 + .5 * d2, 0, 1)
    vis = suave(tramo(u, .10, .34)) * (1 - tramo(fuera, 0, .8))
    if v is not None:
        c2 = np.where(ang < v * TAU, np.clip(.6 + .4 * d2, 0, 1), -1.0)
        p.setPen(QPen(color(GRISES[1], .8 * vis), 3 * k))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, 84 * k, 84 * k)
        ang = ang - TAU / 4
    else:
        ang = ang * .72 + t * 1.5
        c2 = c2 * (a2 * .9 + .1)
    granos(p, c.x() + np.cos(ang) * radio, c.y() + np.sin(ang) * radio, c2, tono, 1.7 * k * 1.15, vis)
    if lleno > .02:
        p.setPen(NADA)
        p.setBrush(color('#FF5A36' if mal else '#FFB24A', .96 * lleno))
        p.drawPath(en(clave, c.x(), c.y() + dy, 96 * k, giro))
    granos(p, x, y, calor, (SANGRE if mal else DENSO), 1.9 * k)


# ---------------------------------------------------------------- los controles
def _frente(p, x, y, n, semilla, u, ancho, a=1.0):
    """Una línea de granos que va por delante de lo que se descubre."""
    q, b, h, d, g, g2, _ = tirada(n, semilla)
    granos(p, x + q * ancho, y + g * 5 + np.sin(q * 19 + u * 30) * 4, np.clip(1 - np.abs(g) * .4 + .2 * (d - .5), 0, 1), FUEGO, 1.7, a)


def abre(s, p, r, u):
    """Un frente de granos baja y va dejando el menú hecho."""
    q = suave(min(1.0, u * 1.18))
    y = r.y() - 14 + (r.height() + 28) * q
    f = QPainterPath(QPointF(r.x() - 20, r.y() - 20))
    f.lineTo(r.right() + 20, r.y() - 20)
    n = 22
    for i in range(n, -1, -1):
        f.lineTo(r.x() - 20 + (r.width() + 40) * i / n, y + 9 * (suelto(i, 4) - .5) * 2 * (1 - q) + 4 * math.sin(i * 1.7 + u * 26) * (1 - q))
    f.closeSubpath()
    if q < .995:
        _frente(p, r.x(), y, 520, 4, u, r.width(), min(1, (1 - q) * 5))
    p.setClipPath(f, Qt.ClipOperation.IntersectClip)


def fila(s, i, n, u):
    q = sale(tramo(u, .12 + .075 * min(i, 8), .52 + .075 * min(i, 8)))
    return 9.0 * (suelto(i, 2) - .5) * (1 - q), 10.0 * (1 - q), q, 0.0


def una_cifra(s, p, r, a, b, u, i, tinta):
    """La vieja se deshace en granos que giran y forman la nueva."""
    al, h, f = int(Qt.AlignmentFlag.AlignCenter), r.height(), p.font().toString()
    d = r.adjusted(-r.width(), 0, r.width(), 0)
    for txt, op in ((a, 1 - tramo(u, 0, .28)), (b, tramo(u, .70, 1))):
        if op > .01:
            p.setPen(color(tinta, op))
            p.drawText(d, al, txt)
    n, z = 420, p.font().pixelSize() / 100.0
    A, B = _letra(a, f, n), _letra(b, f, n)
    if not .04 < u < .97 or A is None or B is None:
        return
    r1, r2, o, _d, g, g2, _ = tirada(n, 21)
    q = _s((u - .06 - .30 * o) / .52)
    x = (A[0] * (1 - q) + B[0] * q) * z + g * 6 * z * 14 * q * (1 - q) * 4 * .25
    y = (A[1] * (1 - q) + B[1] * q) * z - np.sin(q * math.pi) * h * .16 * (r1 - .3)
    granos(p, r.center().x() + x, r.center().y() + y, np.clip(.35 + .5 * r2, 0, 1), DENSO, max(1.0, 2.0 * z * 2), min(1, u * 9, (1 - u) * 5))


def chispa(s, p, c, u, tam, azar=0):
    """Luciérnagas: salen, dan media vuelta alrededor y se apagan."""
    n = 90
    a, b, h, d, g, g2, _ = tirada(n, azar % 7)
    w = a * TAU + 3.2 * u
    q = tam * (.25 + 1.05 * float(sale(u)) * (.45 + .55 * b))
    calor = np.clip(1.1 - u * (.7 + .5 * d), 0, 1)
    calor[u > .55 + .45 * h] = -1.0
    halo(p, c, tam * 1.2, NARANJA, .30 * (1 - u))
    granos(p, c.x() + np.cos(w) * q, c.y() + np.sin(w) * q * .8 - tam * .35 * u, calor, FUEGO, max(1.0, tam * .055))


def tope(s, p, r, f, abajo):
    """Los granos se amontonan en el borde como arena."""
    n = int(min(1500, r.width() * 3.2))
    a, b, h, d, g, g2, _ = tirada(n, 17)
    alto = r.height() * f * (.55 + .45 * np.sin(a * 11 + 1) * np.sin(a * 4.3))
    y = b ** 1.8 * alto
    granos(p, r.x() + a * r.width(), (r.bottom() - 1 - y) if abajo else (r.y() + 1 + y), np.clip(1 - b * .8 + .2 * (d - .5), 0, 1), DENSO, 1.9)
