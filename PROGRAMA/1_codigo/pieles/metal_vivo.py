# CineCaptions · By Cinema Productions
# 1_codigo/pieles/metal_vivo.py — v6.14: «Metal líquido», lo vivo: mercurio que cae, se parte, se vuelve a juntar, traga archivos, se eriza y, si algo va mal, se derrite. Contrato en vida.py.
import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QRadialGradient

from pieles.base import color, guarda_imagenes, mezcla, ruta
from pieles.metal_dibujo import FUNDIDO, LACA, NF, NT, PERLA, ROJO, _bola, _nucleo, _qimagen, _tabla, _u32
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, entra, parabola, pm, sale, suave, suelto, telon, tramo

FISICA = {'pieza': {'muelle': 0.55, 'freno': 0.85, 'bota': 0.55, 'peso': 0.22}, 'casilla': (300.0, 13.0), 'interruptor': (260.0, 15.0), 'boton': (300.0, 14.0)}
BANDAS = ((0.0, '#C2264E', 0, 0), (.018, '#FFFDFA', 0, 0), (.062, '#1B0809', 0, 0), (.115, '#FF7A45', .010, .012), (.165, '#FFB27F', .016, .020), (.20, '#7A1E12', .020, .026), (.27, LACA, .010, .014))
CLARAS = ((0.0, '#B93A18', 0, 0), (.018, '#FFFDFA', 0, 0), (.07, '#C46A50', 0, 0), (.11, '#FFF3EA', .010, .014), (.24, PERLA, .010, .012))


@guarda_imagenes(30)
def _cromo(clave, lado, dpr, cuerpo, bisel):
    """Un dibujo cualquiera, de metal: se mide lo lejos que está cada punto de su borde y se mira en la misma tabla de reflejos que las gotas."""
    m, B = math.ceil(lado * .62), max(3, round(bisel * dpr))
    im = QImage(round(2 * m * dpr), round(2 * m * dpr), QImage.Format.Format_Grayscale8)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.scale(dpr, dpr)
    q.translate(m, m)
    q.fillPath(en(clave, 0, 0, lado), QColor('#FFFFFF'))
    q.end()
    al = np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), im.bytesPerLine())[:, :im.width()].astype(np.float32) / 255
    fuera = (al < .5)
    d2 = np.where(fuera, 0.0, 1e6).astype(np.float32)
    for eje in (0, 1):                                      # distancia al borde: primero por columnas y luego por filas
        d2 = np.min(np.stack([np.roll(d2, i, eje) + i * i for i in range(-B, B + 1)]), axis=0)
    d = np.minimum(np.sqrt(d2), B)
    s = d.copy()
    for _ in range(2):
        for eje in (0, 1):
            s = (np.roll(s, 1, eje) + 2 * s + np.roll(s, -1, eje)) / 4
    gy, gx = np.gradient(s)
    i = np.flatnonzero(al > 0)
    t = np.clip(d.ravel()[i] / B, 0, 1)
    rumbo = np.arctan2(gy.ravel()[i], -gx.ravel()[i])
    v = _tabla(cuerpo, _nucleo(cuerpo), False, False, max(1, min(24, round(NT / B))))[(t * (NT - 1) + .5).astype(np.int32) * NF + (rumbo * (NF / 6.2831853) + NF + .5).astype(np.int32) % NF]
    c = np.stack([(v >> 16) & 255, (v >> 8) & 255, v & 255], 1).astype(np.float32) / 255
    px = np.zeros(al.shape, np.uint32)
    px.ravel()[i] = _u32(c, al.ravel()[i])
    r = _qimagen(px)
    r.setDevicePixelRatio(dpr)
    return r


def _mira(p, clave, lado, cuerpo, base=0):
    b = round(base or lado)
    im = _cromo(clave, b, round(p.device().devicePixelRatioF(), 2), QColor(cuerpo).name(), b * .085)
    return im, im.width() / im.devicePixelRatio() / 2, lado / b


def relieve(p, x, y, clave, lado, cuerpo, giro=0.0, sx=1.0, sy=1.0, base=0):
    if lado < 2:
        return
    im, m, k = _mira(p, clave, lado, cuerpo, base)
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(k * sx, k * sy)
    p.drawImage(QPointF(-m, -m), im)
    p.restore()


def _charco(c, rs, dentro, dx=0.0, dy=0.0, sy=1.0):
    """El borde de una masa de metal: `rs` = lo que mide en cada rumbo; `dentro` = cuánto se mete esta banda."""
    n, ps = len(rs), []
    for i, q in enumerate(rs):
        a, q = i * math.tau / n, max(.5, q - dentro)
        ps.append(QPointF(c.x() + dx + math.cos(a) * q, c.y() + dy + math.sin(a) * q * sy))
    s = QPainterPath((ps[-1] + ps[0]) / 2)
    for a, b in zip(ps, ps[1:] + ps[:1]):
        s.quadTo(a, (a + b) / 2)
    return s


def masa(p, c, R, rs, bandas=BANDAS, sy=1.0, brillo=1.0):
    """Metal líquido: el mismo borde repetido hacia dentro, cada banda con su reflejo, y la ventana del estudio arriba a la izquierda."""
    p.setPen(NADA)
    for d, col, x, y in bandas:
        p.setBrush(QColor(col))
        p.drawPath(_charco(c, rs, d * R, x * R, y * R, sy))
    if brillo > .02 and R > 14:
        p.setBrush(color('#FFFFFF', .92 * brillo))
        s = QPainterPath()
        q = QRectF(c.x() - R * .66, c.y() - R * .66 * sy, R * 1.32, R * 1.32 * sy)
        s.arcMoveTo(q, 118)
        s.arcTo(q, 118, 44)
        s.arcTo(q.adjusted(R * .13, R * .13, -R * .13, -R * .13), 158, -36)
        s.closeSubpath()
        p.drawPath(s)
        p.drawEllipse(QPointF(c.x() + math.cos(math.radians(176)) * R * .58, c.y() - math.sin(math.radians(176)) * R * .58 * sy), R * .05, R * .05 * sy)


def _cuello(p, a, b, ra, rb, w):
    """El hilo que une dos gotas que se acaban de separar."""
    d = math.hypot(b.x() - a.x(), b.y() - a.y()) or 1.0
    ux, uy = (b.x() - a.x()) / d, (b.y() - a.y()) / d
    m = QPointF((a.x() * rb + b.x() * ra) / (ra + rb), (a.y() * rb + b.y() * ra) / (ra + rb))
    for g, col in ((1.0, '#FFFDFA'), (.78, LACA)):
        s = QPainterPath(QPointF(a.x() - uy * ra * .50 * g, a.y() + ux * ra * .50 * g))
        s.quadTo(QPointF(m.x() - uy * w * g, m.y() + ux * w * g), QPointF(b.x() - uy * rb * .50 * g, b.y() + ux * rb * .50 * g))
        s.lineTo(QPointF(b.x() + uy * rb * .50 * g, b.y() - ux * rb * .50 * g))
        s.quadTo(QPointF(m.x() + uy * w * g, m.y() - ux * w * g), QPointF(a.x() + uy * ra * .50 * g, a.y() - ux * ra * .50 * g))
        s.closeSubpath()
        p.setPen(NADA)
        p.setBrush(QColor(col))
        p.drawPath(s)


# ---------------------------------------------------------------- las gotas del fondo
def _g_parte(s, p, z, e, u, azar):
    """La gota se parte en dos, bailan una alrededor de la otra y se vuelven a juntar temblando."""
    x, y, giro, k, op = e
    d = z.ancho * k
    lejos = suave(tramo(u, .10, .38)) * (1 - suave(tramo(u, .62, .80)))
    a = u * math.tau * 1.5 + azar
    if lejos < .02:
        w = math.exp(-7 * max(0.0, u - .80)) * math.sin((u - .80) * 70) * .16 if u > .80 else .12 * math.sin(u * 90) * tramo(u, 0, .1)
        pm(p, z, x, y, k, 0, 1 + w, 1 - w)
        return
    f = d * .46 * lejos
    q, w = QPointF(x + math.cos(a) * f, y + math.sin(a) * f * .7), QPointF(x - math.cos(a) * f, y - math.sin(a) * f * .7)
    r1, r2 = d * (.5 - .10 * lejos) * .86, d * (.5 - .16 * lejos) * .74
    if lejos < .82:
        _cuello(p, q, w, r1, r2, d * .20 * (1 - lejos / .82))
    pm(p, z, q.x(), q.y(), k * 2 * r1 / d)
    pm(p, z, w.x(), w.y(), k * 2 * r2 / d)


def _g_bota(s, p, z, e, u, azar):
    """Se descuelga, se estira como una lágrima, bota y vuelve a su sitio."""
    x, y, giro, k, op = e
    d = z.alto * k
    cuelga, sube = entra(tramo(u, .10, .34)), sale(tramo(u, .38, .72))
    plas = math.exp(-((u - .36) / .045) ** 2)
    tiembla = math.exp(-6 * max(0.0, u - .72)) * math.sin((u - .72) * 62) * .14 * (u > .72)
    yy = y + d * .9 * (cuelga if u < .36 else 1 - sube)
    est = .34 * parabola(tramo(u, .12, .36)) + .20 * parabola(tramo(u, .38, .66))
    pm(p, z, x, yy + d * .20 * plas, k, 0, (1 - est * .55) * (1 + .55 * plas) + tiembla, (1 + est) * (1 - .42 * plas) - tiembla)


GESTOS = {'gota': [(3.4, _g_parte), (2.4, _g_bota)]}


def _p_salpica(s, p, r, u, k, azar):
    """Cae una gota, se rompe en nueve al chocar, y las nueve ruedan de vuelta y se hacen una otra vez."""
    cx, suelo, D = r.center().x(), r.bottom() - 16 * k, 54 * k
    if u < .20:
        q = entra(tramo(u, .02, .20))
        _bola(p, QPointF(cx, r.y() + 20 * k + (suelo - D / 2 - r.y() - 20 * k) * q), D * min(1, u * 14), LACA, 1 + .35 * q, 90)
        return
    vuelve = suave(tramo(u, .50, .74))
    p.setPen(NADA)
    if u < .46:
        for i in range(2):
            q = sale(tramo(u, .20 + .04 * i, .46))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color(PERLA, (1 - q) * .9), 3 * k * (1 - q) + .5))
            p.drawEllipse(QPointF(cx, suelo), D * (.5 + 1.6 * q), D * (.12 + .36 * q))
            p.setPen(NADA)
    if vuelve < .97:
        for i in range(9):
            lado = -1 if i % 2 else 1
            lejos = (.35 + .65 * suelto(i, azar)) * (r.width() * .5 - 20 * k)
            q = sale(tramo(u, .20, .46))
            h = parabola(min(1, tramo(u, .20, .40 + .05 * suelto(i, 2)))) * D * (.7 + 1.2 * suelto(i, 5)) + parabola(tramo(u, .40, .50)) * D * .22
            w = D * (.20 + .16 * suelto(i, 7))
            x = cx + lado * lejos * q * (1 - vuelve)
            v = .5 * abs(math.cos(math.pi * tramo(u, .20, .42))) * (u < .42)
            _bola(p, QPointF(x, suelo - w / 2 - h), w, (LACA, LACA, FUNDIDO, PERLA)[i % 4], 1 + v, -60 * lado)
    crece = suave(tramo(u, .56, .76)) * (1 - entra(tramo(u, .90, .99)))
    if crece > .02:
        t_ = math.exp(-7 * max(0.0, u - .76)) * math.sin((u - .76) * 70) * .24 * (u > .76)
        d = D * crece
        p.save()
        p.translate(cx, suelo)
        p.scale(1 + t_, 1 - t_)
        _bola(p, QPointF(0, -d / 2), d, LACA)
        p.restore()


PASAN = [('salpica', 3.8, lambda w, h, k: 250 * k, lambda w, h, k: 200 * k, _p_salpica), ('salpiquita', 3.4, lambda w, h, k: 190 * k, lambda w, h, k: 150 * k, _p_salpica)]


# ---------------------------------------------------------------- un archivo encima: la masa que traga
def _lingote(p, x, y, lado, tipo, ext, giro=0.0, sx=1.0, sy=1.0):
    c = {'video': ROJO, 'audio': '#2C4FB8', 'texto': '#B96A12', 'no': '#4A4346'}[tipo]
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150 * sx, lado / 150 * sy)
    p.setPen(NADA)
    p.setBrush(color('#4A0E02', .32))
    p.drawPath(ruta(QRectF(-72, -40, 144, 100), 34))
    for d, col, dx, dy in ((0, '#7A1420', 0, 0), (1.6, '#FFFDFA', 0, 0), (6.5, '#1B0809', 0, 0), (10.0, mezcla(c, '#FFFFFF', .45), .6, .8), (13.0, c, 1.0, 1.4)):
        p.setBrush(QColor(col))
        p.drawPath(ruta(QRectF(-75 + d + dx, -52 + d + dy, 150 - 2 * d, 104 - 2 * d), max(4, 34 - d)))
    p.setBrush(color('#FFFFFF', .85))
    p.drawPath(ruta(QRectF(-46, -36, 44, 5), 2.5))
    p.drawEllipse(QPointF(7, -33.5), 2.6, 2.6)
    p.setBrush(QColor('#FFFFFF'))
    dibujo_de(p, tipo, 0, 2, 44, QColor('#FFFFFF'))
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        p.setBrush(QColor(LACA))
        p.drawPath(ruta(QRectF(20, 32, 64, 27), 13.5))
        p.setPen(QColor(PERLA))
        p.setFont(fuente(16, peso='extra'))
        p.drawText(QRectF(20, 32, 64, 27), int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _fragua(p, r, x, y, mal):
    a, b, c = ('#FF6A3C', '#E63A1E', '#A81C14') if not mal else ('#7E2A28', '#561418', '#2C090C')
    g = QRadialGradient(QPointF(x, y), max(r.width(), r.height()) * .62)
    for q, t in ((0, a), (.5, b), (1, c)):
        g.setColorAt(q, QColor(t))
    p.fillRect(r, g)
    p.setPen(NADA)                                          # vetas del metal fundido
    for i in range(16):
        yy, w = r.y() + r.height() * (i + .5) / 16, 5 + 12 * suelto(i, 2)
        s = QPainterPath(QPointF(r.x() - 10, yy))
        n = 42
        for lado in (0, 1):
            for j in (range(n + 1) if not lado else range(n, -1, -1)):
                xx = r.x() - 10 + (r.width() + 20) * j / n
                s.lineTo(xx, yy + 16 * math.sin(j * .30 + i * 1.3) + 7 * math.sin(j * .71 + i) + lado * w * (.25 + .75 * math.sin(j * .23 + i * 2) ** 2))
        p.setBrush(color('#FFFFFF' if i % 3 else '#5A0A10', .07 if i % 3 else .10))
        p.drawPath(s)


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """El metal inunda la ventana; la gota del centro alarga un brazo hacia el archivo, lo envuelve, se lo traga y tiembla. Si no sirve, se eriza de púas."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    W, H, n = r.width(), r.height(), 72
    p.save()
    if k < .985:                                            # sube como una marea, con su canto de cromo
        q = suave(k)
        y0, m = r.bottom() + 40 - (H + 80) * q, []
        for j in range(27):
            m.append(QPointF(r.x() - 20 + (W + 40) * j / 26, y0 + 26 * math.sin(j * .62 + t * 5) + 12 * math.sin(j * 1.4 - t * 7)))
        for d, col in ((0, '#C2264E'), (3, '#FFFDFA'), (12, '#1B0809'), (22, '#FFB27F'), (30, None)):
            f = QPainterPath(m[0] + QPointF(0, d))
            for a, b in zip(m[1:], m[2:] + m[-1:]):
                f.quadTo(a + QPointF(0, d), (a + b) / 2 + QPointF(0, d))
            f.lineTo(r.right() + 20, r.bottom() + 20)
            f.lineTo(r.x() - 20, r.bottom() + 20)
            f.closeSubpath()
            if col:
                p.setPen(NADA)
                p.setBrush(QColor(col))
                p.drawPath(f)
            else:
                p.setClipPath(f)
    telon(p, r, _fragua, round(c.x()), round(c.y()), mal)
    p.restore()
    R = radio * (bota(tramo(k, .2, 1), 1.8, 5) if k < 1 else 1.0)
    if R < 4:
        return
    a0, d0 = math.atan2(pos.y() - 26 - c.y(), pos.x() - c.x()), math.hypot(pos.x() - c.x(), pos.y() - 26 - c.y())
    traga, digiere = suave(tramo(v, .0, .34)), tramo(v, .44, 1)
    gordo = 1 + (.16 * parabola(tramo(v, .30, .62)) if u is not None else 0) + .10 * math.exp(-6 * digiere) * math.sin(digiere * 34) * (digiere > 0)
    rs = []
    alcance = max(0.0, d0 - R * .35) if u is not None else min(max(0.0, d0 - R), R * 1.5) * (.10 + .74 * suave(cerca))
    if mal:
        alcance = 0.0
    if u is not None:
        alcance *= 1 - suave(tramo(v, .20, .46))
    for i in range(n if not mal else 96):
        a = i * math.tau / (n if not mal else 96)
        q = R * gordo * (1 + .020 * math.sin(a * 3 + t * 2.3) + .014 * math.sin(a * 5 - t * 3.1))
        da = (a - a0 + math.pi) % math.tau - math.pi
        if alcance > 1:
            ancho = .55 - .22 * min(1, alcance / (R * 1.6))
            q += alcance * math.exp(-(da / ancho) ** 2)
        if mal:                                             # ferrofluido: púas, más largas hacia el archivo
            q += R * (.06 + .52 * suave(cerca) * math.exp(-(da / 1.15) ** 2)) * (max(0.0, math.cos(a * 16)) ** 2.2) * (1 + .12 * math.sin(t * 17 + i))
        rs.append(q)
    p.setPen(NADA)
    p.setBrush(color('#4A0E02', .34))
    p.drawPath(_charco(c + QPointF(0, R * .13), rs, -R * .02))
    if u is not None and v < .40:                           # el archivo, ya dentro del brazo que se cierra encima
        q = suave(tramo(v, .10, .40))
        _lingote(p, pos.x() + (c.x() - pos.x()) * q, pos.y() - 26 + (c.y() - pos.y() + 26) * q, 146 * (1 - .45 * q), tipo, ext if v < .15 else '', 0, 1, 1)
        p.save()
        p.setOpacity(p.opacity() * min(1.0, .35 + 2.4 * traga))
        masa(p, c, R, rs, brillo=1 - .5 * traga)
        p.restore()
        if v < .30:
            q2 = 1 - tramo(v, .10, .30)
            _lingote(p, pos.x() + (c.x() - pos.x()) * q, pos.y() - 26 + (c.y() - pos.y() + 26) * q, 146 * (1 - .45 * q) * (.4 + .6 * q2), tipo, '', 0, 1, 1)
    else:
        masa(p, c, R, rs)
    if u is not None and .34 < v < .80:                     # el bulto que aún se mueve dentro, y desaparece
        q = parabola(tramo(v, .34, .80))
        o = QPointF(c.x() + R * .16 * math.sin(v * 38), c.y() + R * .12 * math.cos(v * 31))
        for d, col in ((.40, '#FF7A45'), (.35, '#1B0809'), (.30, LACA)):
            p.setBrush(QColor(col))
            p.drawEllipse(o, R * d * q, R * d * .8 * q)
    if v > .56:                                             # relame: gotas que saltan y vuelven a caer dentro
        for i in range(9):
            q = tramo(v, .56 + .012 * i, .92 + .008 * i)
            if 0 < q < 1:
                a = -math.pi / 2 + (i - 4) * .34
                x = c.x() + math.cos(a) * R * (.9 + .75 * parabola(q))
                y = c.y() + math.sin(a) * R * (.85 + 1.0 * parabola(q))
                _bola(p, QPointF(x, y), R * (.13 + .10 * suelto(i)) * min(1, 6 * q, 6 * (1 - q)), (LACA, PERLA, FUNDIDO)[i % 3], 1.25, math.degrees(a))
    if u is None:
        for i in range(5):                                  # gotitas que orbitan
            a = t * (1.1 + .2 * i) + i * 1.9
            _bola(p, QPointF(c.x() + math.cos(a) * R * (1.45 + .12 * i), c.y() + math.sin(a) * R * (1.2 + .10 * i)), R * (.10 + .03 * (i % 3)) * k, (LACA, PERLA)[i % 2], 1.2, math.degrees(a) + 90)
        q = suave(cerca) * (not mal)
        _lingote(p, pos.x() + (6 * math.sin(t * 25) * cerca if mal else 0), pos.y() - 26 * k, 164 * suave(k) * (1 - .10 * q), tipo, ext, 3 * math.sin(t * 2.2), 1 + .03 * math.sin(t * 5), 1 - .03 * math.sin(t * 5))


# ---------------------------------------------------------------- miniescenas
def _derrite(p, x, y, clave, lado, cuerpo, q, t, base):
    """El dibujo se escurre: cada tira se alarga lo suyo, como cera."""
    im, m, k = _mira(p, clave, lado, cuerpo, base)
    dpr, n = im.devicePixelRatio(), 26
    w = 2 * m / n
    p.save()
    p.translate(x, y)
    p.scale(k, k)
    for i in range(n):
        largo = 1 + q * (.10 + .85 * (.5 + .5 * math.sin(i * 1.1 + 2)) * (.5 + .5 * math.sin(i * .47)))
        p.drawImage(QRectF(-m + i * w, -m, w + .4, 2 * m * largo), im, QRectF(i * w * dpr, 0, w * dpr, 2 * m * dpr))
    p.restore()


def escena(s, p, r, clave, u, t, v=None):
    """Cae una gota, se abre en charco y de él brota el dibujo, ya de metal; al acabar vuelve a ser gota y se va. Si va mal, se derrite."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    fuera = tramo(u, .84, 1)
    if u < .10:
        q = entra(u / .10)
        _bola(p, QPointF(c.x(), c.y() - 110 * k * (1 - q)), 40 * k, LACA, 1.35, 90)
        return
    abre_ = bota(tramo(u, .10, .34), 1.9, 5.5) * (1 - entra(fuera))
    R = 74 * k * abre_
    if fuera > .55:
        q = tramo(fuera, .55, 1)
        _bola(p, QPointF(c.x(), c.y() - 26 * k * parabola(q) + 100 * k * q * q), 34 * k * (1 - q * .4), LACA, 1 + .3 * q, 90, 1 - q ** 3)
    if R < 4:
        return
    n = 60
    ola = .030 + .10 * math.exp(-9 * tramo(u, .10, 1))
    rs = [R * (1 + ola * math.sin(i * math.tau / n * 3 + t * 2.1) + ola * .6 * math.sin(i * math.tau / n * 5 - t * 2.9)) for i in range(n)]
    p.setPen(NADA)
    p.setBrush(color('#4A0E02', .30))
    p.drawPath(_charco(c + QPointF(0, 8 * k), rs, 0))
    masa(p, c, R, rs, brillo=.85)
    if u < .40:
        for i in range(7):                                  # la corona de la salpicadura
            q = tramo(u, .10, .34 + .01 * i)
            if 0 < q < 1:
                a = i * math.tau / 7 + .3
                d = 82 * k * (.4 + .75 * sale(q))
                _bola(p, QPointF(c.x() + math.cos(a) * d, c.y() + math.sin(a) * d * .8 - 30 * k * parabola(q) + 10 * k), 15 * k * (1 - q) ** .5, (LACA, PERLA, FUNDIDO)[i % 3], 1.3, math.degrees(a))
    if v is not None:                                       # lo bajado: gotas que se van sumando alrededor
        m = 16
        for i in range(m):
            f = max(0.0, min(1.0, v * m - i))
            a = math.radians(-90 + 360 * i / m)
            _bola(p, QPointF(c.x() + math.cos(a) * R * 1.20, c.y() + math.sin(a) * R * 1.20), (6 + 9 * bota(f, 1.5, 6)) * k * abre_, FUNDIDO if f > 0 else LACA)
    q = tramo(u, .24, .44)
    if q <= 0:
        return
    b = bota(q, 2.0, 5.5) * (1 - suave(tramo(fuera, 0, .6)))
    giro = y = 0.0
    sx = sy = 1.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .7) + bota(tramo((t * .7) % 1, 0, .8), 1.4, 5.5))
    elif clave == 'activada':
        giro = -36 * bota(tramo(u, .48, .68), 2.2, 5)
    elif clave == 'descarga':
        w = .10 * math.sin(t * 6)
        sx, sy, y = 1 - w, 1 + w, 5 * k * math.sin(t * 6)
    else:
        w = .035 * math.sin(t * 3.4)
        sx, sy = 1 + w, 1 - w
    cara, lado = ('#FF5A4A' if mal else '#FFC9A8' if clave != 'aviso' else '#FFB347'), 88 * k
    if mal and u > .46:
        g = suave(tramo(u, .46, .80))
        _derrite(p, c.x(), c.y() - 8 * k * g, clave, lado * max(.02, b), cara, g, t, round(lado))
        for i in range(3):
            q = (t * .55 + i / 3) % 1
            _bola(p, QPointF(c.x() + (i - 1) * 24 * k, c.y() + 34 * k + 52 * k * entra(q)), 11 * k * min(1, 5 * q) * g * (1 - fuera), cara, 1 + .5 * q, 90, 1 - q ** 4)
        return
    relieve(p, c.x(), c.y() + y + 20 * k * (1 - min(1, b)), clave, lado, cara, giro, max(.02, b) * sx, max(.02, b) * sy, round(lado))


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """El menú cae como una gota: primero estrecho y largo, luego se ensancha y tiembla."""
    a, b = bota(min(1.0, u * 1.05), 1.8, 6), bota(tramo(u, .08, 1), 2.4, 6)
    w, h = r.width() * (.24 + .76 * b) + 30, r.height() * a * (1 + .10 * (1 - min(1, b))) + 24
    q = QRectF(r.center().x() - w / 2, r.y() - 12, w, max(4.0, h))
    p.setClipPath(ruta(q, min(w, h) / 2 * (1 - .82 * suave(u)) + 6), Qt.ClipOperation.IntersectClip)


def fila(s, i, n, u):
    q = tramo(u, .18 + .06 * min(i, 8), .72 + .06 * min(i, 8))
    b = bota(q, 1.8, 6) if q < 1 else 1.0
    return 0.0, -18.0 * (1 - b), min(1.0, q * 3), 0.0


def una_cifra(s, p, r, a, b, u, i, tinta):
    """La vieja se estira hacia abajo como una gota que se descuelga; la nueva baja detrás y se asienta temblando."""
    al, c, h = int(Qt.AlignmentFlag.AlignCenter), r.center(), r.height()
    caja = QRectF(-2 * r.width(), 0, 4 * r.width(), h)
    q = entra(tramo(u, 0, .50))
    if q < 1:
        p.save()
        p.translate(c.x(), r.y() + h * .55 * q)
        p.scale(1 - .72 * q, 1 + .75 * q)
        p.setPen(color(tinta, 1 - q ** 2))
        p.drawText(caja, al, a)
        p.restore()
    q = bota(tramo(u, .30, 1), 2.0, 5.5)
    if u > .30:
        p.translate(c.x(), r.y() - h * .55 * (1 - min(1, q)))
        p.scale(max(.05, 1.5 - .5 * q if q < 1 else 2 - q), max(.05, q))
        p.setPen(color(tinta, min(1, (u - .30) * 6)))
        p.drawText(caja, al, b)


def chispa(s, p, c, u, tam, azar=0):
    """Tres gotas saltan y caen."""
    for i in range(4):
        q = tramo(u, .05 * i, 1)
        if 0 < q < 1:
            x = c.x() + tam * (i - 1.5) * .72 * sale(q)
            y = c.y() - tam * 1.15 * parabola(min(1, q * .72)) + tam * .5 * q * q
            _bola(p, QPointF(x, y), tam * (.24 + .10 * ((i + azar) % 2)) * (1 - q) ** .35 * min(1, q * 8), (LACA, FUNDIDO, PERLA)[(i + azar) % 3], 1.25, 90 - 40 * (i - 1.5))


def tope(s, p, r, f, abajo):
    """El metal se amontona en el borde y ondula."""
    h = r.height() * f * .9
    for d, col in ((0, '#C2264E'), (2.0, '#FFFDFA'), (6.0, '#1B0809'), (10.0, FUNDIDO)):
        m, n = [], 18
        for j in range(n + 1):
            y = max(0.0, h * (.72 + .28 * math.sin(j * .9 + f * 9)) * math.sin(math.pi * (.08 + .84 * j / n)) ** .6 - d * min(1, h / 16))
            m.append(QPointF(r.x() - 6 + (r.width() + 12) * j / n, r.bottom() + 2 - y if abajo else r.y() - 2 + y))
        s_ = QPainterPath(QPointF(m[0].x(), r.bottom() + 4 if abajo else r.y() - 4))
        s_.lineTo(m[0])
        for a, b in zip(m[1:], m[2:] + m[-1:]):
            s_.quadTo(a, (a + b) / 2)
        s_.lineTo(m[-1].x(), r.bottom() + 4 if abajo else r.y() - 4)
        s_.closeSubpath()
        p.setPen(NADA)
        p.setBrush(QColor(col))
        p.drawPath(s_)
