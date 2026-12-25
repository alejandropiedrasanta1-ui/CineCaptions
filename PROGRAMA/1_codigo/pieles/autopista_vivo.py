# CineCaptions · By Cinema Productions
# 1_codigo/pieles/autopista_vivo.py — v6.14: «Autopista», lo vivo: coches que pasan, carteles de neón que llegan a toda velocidad, un garaje que se abre. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF

from pieles.autopista_dibujo import ASFALTO, ASFALTO2, CORAL, CREMA, INCLINA, MAGENTA, NOCHE, ORO, ROSA, TINTA, letrero, tubo
from pieles.base import color, guarda_imagenes, mezcla
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, entra, parabola, sale, suave, suelto, telon, tramo

FISICA = {'raton': 1.0, 'casilla': (760.0, 36.0), 'interruptor': (640.0, 38.0), 'boton': (700.0, 38.0)}
SOL = (('#FFE9A8', 0), ('#FFB057', .36), ('#FF5A3C', .66), ('#D41A64', 1))


def _sol(p, c, R, corte=True):
    """El sol del horizonte, con sus persianas."""
    g = QLinearGradient(0, c.y() - R, 0, c.y() + R)
    for t, a in SOL:
        g.setColorAt(a, QColor(t))
    m = QPainterPath()
    m.addEllipse(c, R, R)
    if corte:
        q = QPainterPath()
        for i in range(5):
            y = c.y() + R * (.16 + .17 * i)
            q.addRect(QRectF(c.x() - R, y, 2 * R, R * (.025 + .017 * i)))
        m = m.subtracted(q)
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPath(m)


def coche(p, x, y, k, sentido=1, t=0.0, freno=0.0):
    """Un deportivo de perfil, de noche: la silueta, su línea de neón y las luces. (x, y) = el suelo, en el centro; k = 1 a 150 px."""
    p.save()
    p.translate(x, y)
    p.scale(k * sentido, k)
    p.rotate(-1.6 + 3.0 * freno)
    f = QPainterPath(QPointF(-75, -14))
    f.cubicTo(QPointF(-76, -27), QPointF(-60, -30), QPointF(-44, -31))
    f.cubicTo(QPointF(-28, -46), QPointF(2, -49), QPointF(20, -33))
    f.cubicTo(QPointF(44, -31), QPointF(70, -26), QPointF(76, -13))
    f.lineTo(74, -6)
    f.lineTo(-73, -6)
    f.closeSubpath()
    p.setPen(NADA)
    p.setBrush(QColor(TINTA))
    p.drawPath(f)
    g = QLinearGradient(-75, 0, 76, 0)
    g.setColorAt(0, QColor(MAGENTA))
    g.setColorAt(1, QColor(ORO))
    lin = QPainterPath(QPointF(-73, -15))
    lin.cubicTo(QPointF(-70, -28), QPointF(-56, -30), QPointF(-43, -31))
    lin.cubicTo(QPointF(-28, -46), QPointF(2, -49), QPointF(20, -33))
    lin.cubicTo(QPointF(44, -31), QPointF(68, -26), QPointF(75, -13))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(g, 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawPath(lin)
    p.setPen(NADA)
    v = QPainterPath(QPointF(-30, -32))
    v.cubicTo(QPointF(-18, -42), QPointF(0, -43), QPointF(12, -33))
    v.closeSubpath()
    p.setBrush(QColor('#5C2A6E'))
    p.drawPath(v)
    for wx in (-45, 46):
        p.setBrush(QColor(NOCHE))
        p.drawEllipse(QPointF(wx, -6), 13, 13)
        p.setBrush(QColor(CREMA))
        p.drawEllipse(QPointF(wx, -6), 6.5, 6.5)
        p.setPen(QPen(QColor(NOCHE), 2))
        for i in range(3):
            a = t * 22 + i * math.pi / 3
            p.drawLine(QPointF(wx + math.cos(a) * 6, -6 + math.sin(a) * 6), QPointF(wx - math.cos(a) * 6, -6 - math.sin(a) * 6))
        p.setPen(NADA)
    p.setBrush(QColor(CREMA))
    p.drawRoundedRect(QRectF(66, -20, 9, 5), 2, 2)
    p.setBrush(QColor(ROSA))
    p.drawRoundedRect(QRectF(-75, -22, 7, 6), 2, 2)
    p.restore()


def _raya(p, x0, x1, y, w, c, a):
    """Luz en movimiento: se apaga hacia la cola (x0)."""
    g = QLinearGradient(x0, 0, x1, 0)
    g.setColorAt(0, color(c, 0))
    g.setColorAt(1, color(c, a))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawRoundedRect(QRectF(min(x0, x1), y - w / 2, abs(x1 - x0), w), w / 2, w / 2)


def _p_coche(s, p, r, u, k, azar):
    """Pasa un coche: sus faros lo anuncian, cruza dejando luz y el aire levanta polvo."""
    d = 1 if azar % 2 else -1
    q = .5 + .5 * (u * 2 - 1) * (.55 + .45 * abs(u * 2 - 1))       # (acelera al salir)
    x = r.x() + r.width() * (q if d > 0 else 1 - q)
    y = r.bottom() - 13 * k
    vis = min(1, u * 9, (1 - u) * 9)
    p.setOpacity(p.opacity() * vis)
    p.setPen(QPen(color(ORO, .35), 1.6 * k, Qt.PenStyle.DashLine))
    p.drawLine(QPointF(max(r.x(), x - 230 * k), y + 7 * k), QPointF(min(r.right(), x + 230 * k), y + 7 * k))
    for i, (c, h) in enumerate(((ROSA, 19), (MAGENTA, 13), (CORAL, 25))):
        _raya(p, x - d * (150 + 60 * i + 90 * u) * k, x - d * 66 * k, y - h * k, (3.4 - .7 * i) * k, c, .9)
    g = QLinearGradient(x + d * 70 * k, 0, x + d * 210 * k, 0)
    g.setColorAt(0, color('#FFE9A8', .55))
    g.setColorAt(1, color('#FFE9A8', 0))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawPolygon(QPolygonF([QPointF(x + d * 70 * k, y - 20 * k), QPointF(x + d * 210 * k, y - 34 * k), QPointF(x + d * 210 * k, y + 9 * k), QPointF(x + d * 70 * k, y - 13 * k)]))
    coche(p, x, y + 1.2 * k * math.sin(u * 60), .92 * k, d, u * 3)


PASAN = [('coche', 2.6, lambda w, h, k: min(w * .42, 520 * k), lambda w, h, k: 76 * k, _p_coche), ('cochecito', 2.4, lambda w, h, k: 230 * k, lambda w, h, k: 70 * k, _p_coche)]


# ---------------------------------------------------------------- un archivo encima: el garaje
def _matricula(p, x, y, lado, tipo, ext, giro=0.0):
    c = {'video': MAGENTA, 'audio': '#5B6CFF', 'texto': CORAL, 'no': '#8E1020'}[tipo]
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150, lado / 150)
    f = letrero(-75, -50, 75, 50, 26, 9)
    p.setPen(NADA)
    p.setBrush(color('#000000', .4))
    p.drawPath(f.translated(-6, 11))
    p.setBrush(QColor(ASFALTO2))
    p.drawPath(f.translated(-4, 6))
    p.setBrush(QColor(c))
    p.drawPath(f)
    tubo(p, letrero(-67, -42, 67, 42, 22, 6), QPen(QColor(CREMA)).brush(), 3.0)
    p.setPen(NADA)
    p.setBrush(QColor(CREMA))
    dibujo_de(p, tipo, 0, -2, 44, QColor(CREMA))
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        p.setBrush(QColor(ORO))
        p.drawPath(letrero(16, 30, 86, 58, 8, 4))
        p.setPen(QColor(TINTA))
        p.setFont(fuente(16, peso='extra'))
        p.drawText(QRectF(16, 30, 70, 28), int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _carretera(p, r, x, y, R, mal):
    """La noche, el horizonte a la altura de la boca y la rejilla del suelo que viene hacia ti."""
    hor = y + R * .62
    g = QLinearGradient(0, r.y(), 0, hor)
    for a, c in ((0, '#170A22'), (.55, '#4A1546' if not mal else '#3A0C1C'), (1, '#C22A5C' if not mal else '#7A0E22')):
        g.setColorAt(a, QColor(c))
    p.fillRect(QRectF(r.x(), r.y(), r.width(), hor - r.y() + 1), g)
    g = QLinearGradient(0, hor, 0, r.bottom())
    g.setColorAt(0, QColor('#5A1E4E'))
    g.setColorAt(.5, QColor(ASFALTO))
    g.setColorAt(1, QColor(NOCHE))
    p.fillRect(QRectF(r.x(), hor, r.width(), r.bottom() - hor), g)
    p.setPen(NADA)
    for i in range(26):                                     # la ciudad
        w = r.width() / 26
        h = R * (.10 + .55 * suelto(i, 3) * (.3 + abs(i - 12.5) / 13))
        p.setBrush(QColor('#2A1030'))
        p.drawRect(QRectF(r.x() + i * w, hor - h, w - 2, h))
        p.setBrush(color(ORO, .7))
        for j in range(3):
            if suelto(i, 9 + j) > .55:
                p.drawRect(QRectF(r.x() + i * w + w * (.2 + .25 * j), hor - h * .7, 3, 3))
    p.setClipRect(QRectF(r.x(), hor, r.width(), r.bottom() - hor))
    for i in range(-14, 15):
        p.setPen(QPen(color(ROSA, .55), 1.6))
        p.drawLine(QPointF(x + i * R * .12, hor), QPointF(x + i * R * 1.5, r.bottom() + 40))


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """La autopista de noche acaba en un garaje: la persiana sube al acercarle el archivo, entra derrapando y se cierra de golpe. Si no sirve, baja la barrera."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    R, H = radio, r.height()
    p.save()
    if k < .985:                                            # entra en bandas inclinadas, una tras otra
        m, n = QPainterPath(), 6
        for i in range(n):
            q = suave(tramo(k, .07 * i, .58 + .07 * i))
            w, y0, y1 = r.width() * 1.3, r.y() + H * i / n, r.y() + H * (i + 1) / n + 1
            x = r.x() - w * (1 - q) * 1.05 if i % 2 else r.right() - r.width() * 1.15 * q
            m.addPolygon(QPolygonF([QPointF(x, y0), QPointF(x + w, y0), QPointF(x + w - INCLINA * H / n, y1), QPointF(x - INCLINA * H / n, y1)]))
        p.setClipPath(m)
    telon(p, r, _carretera, round(c.x()), round(c.y()), round(R), mal)
    p.restore()
    if k < .3:
        return
    q0 = bota(tramo(k, .3, 1), 1.5, 6)
    hor = c.y() + R * .62
    p.save()                                                # las rayas del suelo corren hacia el garaje
    p.setPen(NADA)
    for i in range(9):
        q = 1 - (t * (1.1 + 1.6 * cerca) + i / 9) % 1.0
        y = hor + (r.bottom() - hor) * q ** 2.2
        w = R * (.02 + .16 * q ** 2.2)
        h = (r.bottom() - hor) * .11 * q ** 1.7
        p.setBrush(color(CREMA, .85 * min(1, 5 * q) * k))
        p.drawPolygon(QPolygonF([QPointF(c.x() - w * .8, y), QPointF(c.x() + w * .8, y), QPointF(c.x() + w, y + h), QPointF(c.x() - w, y + h)]))
    p.restore()
    if not mal:
        _sol(p, QPointF(c.x(), c.y() - R * .20), R * 1.62 * q0)
    cierra = entra(tramo(v, .56, .66))
    golpe_ = math.exp(-14 * max(0.0, v - .66)) * (v > .66)
    abre_ = (0.0 if mal else .12 + .88 * suave(cerca)) * (1 - cierra)
    an, al = R * 1.30 * q0, R * 1.62 * q0
    x, y = c.x(), hor + R * .10 * golpe_ * math.sin(v * 90)
    casa = QRectF(x - an, y - al, 2 * an, al)
    p.setPen(NADA)
    p.setBrush(QColor(NOCHE))
    p.drawPolygon(QPolygonF([QPointF(casa.x() - R * .16, y), QPointF(casa.x(), casa.y() - R * .22), QPointF(casa.right() + R * .10, casa.y() - R * .22), QPointF(casa.right() + R * .16, y)]))
    hueco_ = QRectF(casa.x() + R * .14, casa.y() + R * .16, 2 * an - R * .28, al - R * .16)
    g = QLinearGradient(0, hueco_.y(), 0, hueco_.bottom())
    g.setColorAt(0, QColor('#FFE9A8'))
    g.setColorAt(1, QColor(CORAL))
    p.setBrush(g if not mal else QColor('#2A0A14'))
    p.drawRect(hueco_)
    n, baja = 8, hueco_.height() * (1 - abre_)              # la persiana
    paso = hueco_.height() / n
    p.save()
    p.setClipRect(hueco_)
    for i in range(n):
        yy = hueco_.y() + baja - paso * (n - i)
        p.setBrush(mezcla(ASFALTO2, '#8D6A9C' if not mal else '#7A1024', .25 + .20 * (i % 2)))
        p.drawRect(QRectF(hueco_.x(), yy, hueco_.width(), paso + .5))
        p.setBrush(color(CREMA, .20))
        p.drawRect(QRectF(hueco_.x(), yy, hueco_.width(), 1.6))
    p.restore()
    tubo(p, letrero(hueco_.x(), hueco_.y(), hueco_.right(), hueco_.bottom(), 0, 6), QPen(QColor(ROSA if not mal else '#FF3040')).brush(), R * .035, .7 + .3 * math.sin(t * 9) * (1 if mal else .2))
    if mal:                                                 # la barrera, con sus luces
        g = 4 * math.sin(t * 15) * cerca
        p.save()
        p.translate(casa.x() - R * .20, y - R * .46)
        p.rotate(-62 * (1 - suave(cerca * 1.3)) + g)
        largo = 2 * an + R * .52
        p.setPen(NADA)
        p.setBrush(QColor(CREMA))
        p.drawRoundedRect(QRectF(0, -R * .075, largo, R * .15), 4, 4)
        p.setBrush(QColor('#E0203A'))
        for i in range(7):
            xx = largo * (i + .15) / 7
            p.drawPolygon(QPolygonF([QPointF(xx, -R * .075), QPointF(xx + largo / 14, -R * .075), QPointF(xx + largo / 14 - R * .06, R * .075), QPointF(xx - R * .06, R * .075)]))
        p.restore()
        for i in (-1, 1):
            p.setPen(NADA)
            p.setBrush(QColor('#FF3040' if (int(t * 5) % 2 == 0) == (i > 0) else '#5A1020'))
            p.drawEllipse(QPointF(x + i * an * .82, casa.y() - R * .06), R * .075, R * .075)
    boca = QPointF(x, y - R * .30)
    if u is None:
        px, py = pos.x(), pos.y() - 26 * k
        if not mal:                                         # el viento de la velocidad le pasa por los lados
            for i in range(7):
                q = (t * 2.2 + i / 7) % 1
                yy = py - 46 + i * 15
                _raya(p, px - 60 - 150 * q, px - 60 - 150 * q + 60, yy, 2.4, (ROSA, ORO, CREMA)[i % 3], .75 * math.sin(math.pi * q) * k)
        _matricula(p, px + (2 * math.sin(t * 40) if not mal else 5 * math.sin(t * 25) * cerca), py, 162 * suave(k) * (1 - .10 * cerca), tipo, ext, -3 + 2 * math.sin(t * 3))
    elif v < .62:
        q = tramo(v, 0, .58)
        a = suave(q)
        lado = 1 if pos.x() < c.x() else -1
        xx = pos.x() + (boca.x() - pos.x()) * a
        yy = pos.y() - 26 + (boca.y() - pos.y() + 26) * a + R * .5 * parabola(a)
        for i in (-1, 1):                                   # derrapa: dos marcas de luz
            m = QPainterPath(QPointF(pos.x() + i * 26, pos.y() + 20))
            m.quadTo(QPointF((pos.x() + boca.x()) / 2 + i * 20, max(pos.y(), boca.y()) + R * .55), QPointF(xx + i * 26 * (1 - .7 * a), yy + 30 * (1 - .7 * a)))
            tubo(p, m, QPen(QColor(ROSA if i < 0 else ORO)).brush(), 3.2, 1 - .4 * a)
        _matricula(p, xx, yy, 146 * (1 - .66 * a), tipo, ext, lado * 26 * math.sin(math.pi * q))
    if golpe_ > .02:                                        # el portazo levanta polvo y chispas
        for i in range(16):
            q = tramo(v, .66, 1)
            a = -math.pi * (.05 + .9 * suelto(i, 2))
            d = R * (.5 + 1.5 * suelto(i, 3)) * sale(q)
            w = QPointF(x + (suelto(i) - .5) * 2 * an + math.cos(a) * d * .6, y + math.sin(a) * d * .5 + R * .7 * q * q)
            p.setPen(QPen(color((ORO, ROSA, CREMA)[i % 3], 1 - q), 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(w, w + QPointF(math.cos(a), math.sin(a)) * 13 * (1 - q))


# ---------------------------------------------------------------- miniescenas: un cartel de carretera
@guarda_imagenes(30)
def _neon(clave, lado, tono, brillo, esc, dpr):
    """El dibujo con su luz alrededor, centrado en la imagen. Trazar tres halos anchos sobre un dibujo con curvas en cada cuadro costaba más de 100 ms."""
    m, e = math.ceil(lado * .5 + 26), max(.25, esc) * dpr
    im = QImage(math.ceil(2 * m * e), math.ceil(2 * m * e), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(e)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.translate(m, m)
    f = en(clave, 0, 0, lado, 0)
    for i in (3, 2, 1):
        q.setPen(QPen(color(brillo, .13), 5.0 * i, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        q.setBrush(Qt.BrushStyle.NoBrush)
        q.drawPath(f)
    q.setPen(NADA)
    q.setBrush(QColor(tono))
    q.drawPath(f)
    q.end()
    return im


def escena(s, p, r, clave, u, t, v=None):
    """Un cartel de neón llega desde el horizonte a toda velocidad, frena cabeceando y se enciende; si va mal, parpadea, suelta chispas y se queda colgando de un lado."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    q, fuera = tramo(u, 0, .22), tramo(u, .82, 1)
    if q <= 0 or fuera >= 1:
        return
    esc = (.05 + .95 * entra(q) ** .8) * (1 + .9 * entra(fuera))
    frena = 9 * math.exp(-13 * max(0.0, u - .22)) * math.sin((u - .22) * 62) * (u > .22)
    vis = min(1, q * 4) * (1 - fuera)
    p.save()
    p.setOpacity(p.opacity() * vis)
    p.translate(c.x() - 150 * k * entra(fuera), c.y() - 26 * k * (1 - entra(q)))
    p.scale(esc * k, esc * k)
    cuelga = 0.0
    if mal:                                                 # se le suelta un lado
        cuelga = 15 * bota(tramo(u, .44, .62), 2.6, 4) + 1.4 * math.sin(t * 2.2)
        p.translate(-66, -52)
        p.rotate(cuelga)
        p.translate(66, 52)
    p.rotate(frena)
    f = letrero(-84, -58, 84, 58, 30, 10)
    p.setPen(NADA)
    p.setBrush(QColor(NOCHE))
    p.drawPath(f.translated(-5, 8))
    g = QLinearGradient(-84, 0, 84, 0)
    g.setColorAt(0, QColor(ASFALTO))
    g.setColorAt(1, QColor(ASFALTO2))
    p.setBrush(g)
    p.drawPath(f)
    luz_ = tramo(u, .24, .36)
    parpadea = 1.0 if luz_ >= 1 else (1.0 if int(u * 170) % 3 else .15) * luz_
    if mal and luz_ >= 1:
        parpadea = .22 if (math.sin(t * 13) + math.sin(t * 29) > .9) else 1.0
    tono, filo = ('#FF3C4E', '#FF3C4E') if mal else (CREMA, ORO if clave != 'aviso' else CORAL)
    m = letrero(-76, -50, 76, 50, 26, 7)
    tubo(p, m, QPen(color(mezcla(ASFALTO2, filo, .25 + .75 * parpadea), 1)).brush(), 3.0, parpadea)
    if v is not None:                                       # lo bajado: una barra de luces que se van encendiendo
        for i in range(12):
            p.setPen(NADA)
            p.setBrush(color(ORO if i / 12 < v else FILO_APAGADO, 1))
            p.drawPath(letrero(-62 + i * 10.4, 34, -54 + i * 10.4, 43, 2.4, 1))
    giro = x = y = 0.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .8) + bota(tramo((t * .8) % 1, 0, .7), 1.6, 6))
    elif clave == 'activada':
        giro = -36 * bota(tramo(u, .44, .62))
    elif clave == 'descarga':
        y = -7 + 14 * ((t * 1.3) % 1) - 4
    elif clave in ('guardado', 'hecho', 'copiado'):
        x = -46 * (1 - sale(tramo(u, .24, .40)))
    lado, yy = 74 if v is None else 62, y - (6 if v is not None else 0)
    p.setPen(NADA)
    if parpadea > .5:
        im = _neon(clave, lado, tono, ROSA if not mal else '#FF3040', round(k, 2), round(p.device().devicePixelRatioF(), 2))
        m = im.width() / im.devicePixelRatio() / 2
        p.save()
        p.translate(x, yy)
        p.rotate(giro)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(QPointF(-m, -m), im)
        p.restore()
    else:
        p.setBrush(mezcla(mezcla(ASFALTO2, '#8D6A9C', .4), tono, parpadea))
        p.drawPath(en(clave, x, yy, lado, giro))
    if mal and u > .44:                                     # el cable suelto chisporrotea
        for i in range(6):
            q2 = (t * 1.7 + i / 6) % 1
            a = math.pi * (.15 + .7 * suelto(i + int(t * 1.7), 3))
            w = QPointF(76 + math.cos(a) * 30 * q2, -50 + 46 * q2 * q2 + math.sin(a) * 8)
            p.setPen(QPen(color(ORO, 1 - q2), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(w, w + QPointF(4 * math.cos(a), 6))
    p.restore()
    if q < 1:                                               # las rayas de la llegada
        for i in range(10):
            a = i * math.tau / 10 + .3
            d = 26 + 84 * q
            p.setPen(QPen(color((ROSA, ORO, CREMA)[i % 3], .8 * (1 - q)), 2.4 * k))
            p.drawLine(c + QPointF(math.cos(a), math.sin(a) * .7) * d * .6 * k, c + QPointF(math.cos(a), math.sin(a) * .7) * d * k)


FILO_APAGADO = '#6A4476'


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """El menú se arma con lamas inclinadas que entran por los dos lados, como el panel de un aeropuerto."""
    n = 6
    m = QPainterPath()
    h = (r.height() + 30) / n
    for i in range(n):
        q = sale(tramo(u, .05 * i, .46 + .05 * i))
        y = r.y() - 15 + i * h
        w = (r.width() + 60) * q
        x = r.x() - 30 if i % 2 == 0 else r.right() + 30 - w
        m.addPolygon(QPolygonF([QPointF(x + INCLINA * h, y), QPointF(x + w + INCLINA * h, y), QPointF(x + w, y + h + .6), QPointF(x, y + h + .6)]))
    m.setFillRule(Qt.FillRule.WindingFill)
    p.setClipPath(m, Qt.ClipOperation.IntersectClip)


def fila(s, i, n, u):
    q = bota(tramo(u, .10 + .045 * min(i, 9), .66 + .045 * min(i, 9)), 1.5, 6)
    return (90.0 if i % 2 else -90.0) * (1 - q), 0.0, min(1.0, q * 1.4), 0.0


def una_cifra(s, p, r, a, b, u, i, tinta):
    """Pasan de largo: la vieja sale por la izquierda dejando estela, la nueva entra por la derecha y frena."""
    al, w = int(Qt.AlignmentFlag.AlignCenter), r.width()
    d = r.adjusted(-w, 0, w, 0)
    p.setClipRect(r.adjusted(-w * .22, 0, w * .22, 0), Qt.ClipOperation.IntersectClip)
    for txt, x, op in ((a, -1.6 * entra(tramo(u, 0, .45)), 1 - tramo(u, .2, .45)), (b, 1.6 * (1 - bota(tramo(u, .25, 1), 1.4, 6)), tramo(u, .25, .45))):
        for j in (3, 2, 1, 0):
            o = op * (1 if j == 0 else .16)
            if o > .02 and (j == 0 or abs(x) > .06):
                p.setPen(color(tinta if j == 0 else ROSA, o))
                p.drawText(d.translated(w * x + w * .14 * j, 0), al, txt)


def chispa(s, p, c, u, tam, azar=0):
    """Rayas de luz que salen disparadas hacia un lado, como al rozar el asfalto."""
    for i in range(6):
        a = math.radians(-26 + 11 * i + 5 * suelto(i, azar)) + math.pi
        q = sale(tramo(u, .03 * i, 1))
        w = c + QPointF(math.cos(a), math.sin(a) - .25) * tam * (1.7 * q * (.6 + .5 * suelto(i, azar + 2)))
        p.setPen(QPen(color((ORO, ROSA, CREMA)[i % 3], 1 - u), max(1.0, tam * .085 * (1 - u) + .4), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(w, w + QPointF(math.cos(a), math.sin(a)) * tam * .42 * (1 - q) + QPointF(.1, 0))


def tope(s, p, r, f, abajo):
    """La ciudad del horizonte se levanta como un ecualizador."""
    n = max(8, int(r.width() / 17))
    w = r.width() / n
    g = QLinearGradient(0, r.bottom() if abajo else r.y(), 0, r.y() if abajo else r.bottom())
    g.setColorAt(0, QColor(MAGENTA))
    g.setColorAt(1, QColor(ORO))
    p.setPen(NADA)
    p.setBrush(g)
    for i in range(n):
        h = r.height() * f * (.20 + .80 * abs(math.sin(i * 1.7) * math.sin(i * .37 + 1)))
        p.drawRect(QRectF(r.x() + i * w + 1, r.bottom() - h if abajo else r.y(), w - 2.5, h))
