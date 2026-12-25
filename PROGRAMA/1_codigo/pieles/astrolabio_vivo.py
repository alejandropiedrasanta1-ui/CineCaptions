# CineCaptions · By Cinema Productions
# 1_codigo/pieles/astrolabio_vivo.py — v6.14: «Astrolabio vivo», lo vivo: aros que se inclinan y encajan, una aguja que va destapando el dibujo, engranajes, un eclipse. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient, QTransform

from pieles.astrolabio_dibujo import ESM, GEMAS, GRABADO, HUESO, NOCHE, ORO, gema, oro, rombo
from pieles.astrolabio_momentos import anillo, corona, sol
from pieles.base import color, guarda_imagenes, mezcla
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, entra, sale, suave, suelto, telon, tramo

RUBI = '#C02638'
FISICA = {'pieza': {'muelle': 0.9, 'freno': 0.9}, 'raton': 0.5, 'casilla': (820.0, 22.0), 'interruptor': (560.0, 26.0), 'boton': (760.0, 30.0)}


def tic(u, n=1.0):
    """Un paso de escape: va deprisa, se pasa un pelo y clava."""
    u = max(0.0, min(1.0, u))
    return 1 - math.exp(-9 * u) * math.cos(17 * u) if u < 1 else 1.0


@guarda_imagenes(36)
def _pieza(que, R, dpr, tono=''):
    """Lo que solo gira o se inclina: una corona graduada, una rueda dentada o el esmalte del centro, ya torneados."""
    m = math.ceil(R * 1.08 + 3)
    im = QImage(round(2 * m * dpr), round(2 * m * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(m, m)
    p.setPen(NADA)
    if que == 'corazon':
        p.setBrush(QColor('#0D0703'))
        p.drawPath(QTransform.fromScale(R * 1.07, R * 1.07).map(corona(72)))
        p.setBrush(oro(56))
        p.drawPath(QTransform.fromScale(R * 1.055, R * 1.055).map(corona(72)))
        anillo(p, R * .93, R * 1.005, 0, 1, 0, 'liso', n=32)
        sol(p, R * .935, 0)
        g = QRadialGradient(QPointF(-R * .3, -R * .4), R * 1.6)
        for a, c in ((0, mezcla(tono or ESM[2], '#FFFFFF', .12)), (.5, QColor(tono or ESM[1])), (1, mezcla(tono or ESM[0], '#000000', .35))):
            g.setColorAt(a, color(c.name(), .80))
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), R * .935, R * .935)
        p.setPen(QPen(color(HUESO, .30), max(1.0, R * .02)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(-R * .82, -R * .82, R * 1.64, R * 1.64), 105 * 16, 50 * 16)
    elif que == 'rueda':
        s = QTransform.fromScale(R * 1.02, R * 1.02).map(corona(24))
        p.setBrush(QColor('#1A0F06'))
        p.drawPath(s.translated(0, R * .05))
        g = QLinearGradient(-R, -R, R, R)
        g.setColorAt(0, oro(88))
        g.setColorAt(.5, oro(46))
        g.setColorAt(1, oro(24))
        p.setBrush(g)
        p.drawPath(s)
        p.setBrush(QColor(GRABADO))
        for i in range(5):
            a = i * math.tau / 5
            p.drawEllipse(QPointF(math.cos(a) * R * .56, math.sin(a) * R * .56), R * .20, R * .20)
        gema(p, 0, 0, R * .13, GEMAS[3])
    p.end()
    return im


def pon(p, que, c, R, giro=0.0, sy=1.0, eje=0.0, tono='', base=0):
    if R < 3:
        return
    b = round(base or R)
    im = _pieza(que, b, round(p.device().devicePixelRatioF(), 2), tono)
    m = im.width() / im.devicePixelRatio() / 2
    p.save()
    p.translate(c)
    p.rotate(eje)
    p.scale(R / b, R / b * max(.02, abs(sy)))
    p.rotate(giro - eje)
    p.drawImage(QPointF(-m, -m), im)
    p.restore()


def aro(p, c, r0, r1, eje, cos_, giro, tipo, mitad=0, n=36):
    p.save()
    p.translate(c)
    anillo(p, r0, r1, eje, cos_, giro, tipo, mitad, n)
    p.restore()


def aguja(p, c, R, grados, tono=ORO[3], grueso=1.0):
    """Una manecilla «breguet», con su contrapeso."""
    p.save()
    p.translate(c)
    p.rotate(grados)
    p.setPen(NADA)
    for d, col in ((R * .035, color('#000000', .45)), (0, QColor(tono))):
        p.setBrush(col)
        w = R * .028 * grueso
        f = QPainterPath(QPointF(-w, R * .22))
        for q in ((-w, -R * .56), (-w * 2.6, -R * .66), (0, -R), (w * 2.6, -R * .66), (w, -R * .56), (w, R * .22)):
            f.lineTo(*q)
        f.closeSubpath()
        f.addEllipse(QPointF(0, R * .25), w * 2.6, w * 2.6)
        f.setFillRule(Qt.FillRule.WindingFill)
        p.drawPath(f.translated(d, d))
    p.restore()


# ---------------------------------------------------------------- los planetas del fondo y el eclipse
def _g_luna(s, p, z, e, u, azar):
    """Al planeta le sale una luna que da dos vueltas dentro de un aro graduado."""
    x, y, giro, k, op = e
    R = max(16.0, z.ancho * k * .62)
    abre_ = tic(tramo(u, 0, .22)) * (1 - entra(tramo(u, .84, 1)))
    if abre_ > .05:
        aro(p, QPointF(x, y), R * 1.25 * abre_, R * 1.55 * abre_, -24, .34, u * 6, 'oro', -1, 24)
    p.save()
    p.translate(x, y)
    p.scale(k, k)
    p.drawPixmap(QPointF(-z.ancho / 2, -z.alto / 2), z.pm)
    p.restore()
    if abre_ > .05:
        aro(p, QPointF(x, y), R * 1.25 * abre_, R * 1.55 * abre_, -24, .34, u * 6, 'oro', 1, 24)
        a, g = u * math.tau * 2, math.radians(-24)
        mx, my = math.cos(a) * R * 1.95 * abre_, math.sin(a) * R * 1.95 * .34 * abre_
        gema(p, x + mx * math.cos(g) - my * math.sin(g), y + mx * math.sin(g) + my * math.cos(g), max(1.4, R * .12 * (1 + .3 * math.sin(a))), GEMAS[azar % 5])


GESTOS = {'planeta': [(3.4, _g_luna)]}


def _p_eclipse(s, p, r, u, k, azar):
    """Sobre un arco graduado, el sol avanza a pasos de reloj, la luna lo alcanza y, justo al taparlo, se enciende la corona."""
    vis = min(1, u * 8, (1 - u) * 8)
    p.setOpacity(p.opacity() * vis)
    R = min(r.width() * .47, r.height() * .82)
    c = QPointF(r.center().x(), r.bottom() - 12 * k)
    hecho = suave(tramo(u, 0, .16))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(ORO[2]), 2.0 * k))
    p.drawArc(QRectF(c.x() - R, c.y() - R, 2 * R, 2 * R), 180 * 16, -round(180 * 16 * hecho))
    p.setPen(QPen(QColor(ORO[1]), 1.3 * k))
    for i in range(37):
        if i / 36 <= hecho:
            a = math.pi - math.pi * i / 36
            l = (11 if i % 6 == 0 else 6) * k
            d = QPointF(math.cos(a), -math.sin(a))
            p.drawLine(c + d * (R + 3 * k), c + d * (R + 3 * k + l))
    pasos = 9
    q = tramo(u, .12, .56) * pasos
    q = min(1.0, (int(q) + tic(min(1.0, (q - int(q)) * 1.6))) / pasos)
    a = math.pi * (1 - .5 * q)
    so = c + QPointF(math.cos(a), -math.sin(a)) * R * .80
    if u > .70:
        a = math.pi * .5 * (1 - suave(tramo(u, .70, .95)))
        so = c + QPointF(math.cos(a), -math.sin(a)) * R * .80
    ds = 17 * k
    p.setPen(QPen(color(ORO[2], .5), 1.2 * k))
    p.drawLine(c, so)
    p.setPen(NADA)
    ecl = math.exp(-((u - .63) / .055) ** 2)
    if ecl > .02:
        for i in range(24):
            w = i * math.tau / 24
            l = ds * (1.5 + (1.3 if i % 2 else .7) * ecl)
            f = QPointF(math.cos(w), math.sin(w))
            n = QPointF(-f.y(), f.x()) * ds * .07
            p.setBrush(color(ORO[4], .9 * ecl))
            p.drawPolygon(QPolygonF([so + f * ds * 1.02 + n, so + f * l, so + f * ds * 1.02 - n]))
    gema(p, so.x(), so.y(), ds * .66, '#F0B23C')
    if .30 < u < .95:                                       # la luna entra por el otro lado
        lu = so + QPointF((1 - 2 * tramo(u, .42, .84)) * ds * 6.0, -(1 - 2 * tramo(u, .42, .84)) ** 2 * ds * 1.2)
        p.setOpacity(p.opacity() * min(1, (u - .30) * 12, (.95 - u) * 12))
        p.setBrush(QColor(ORO[1]))
        p.drawEllipse(lu, ds * 1.06, ds * 1.06)
        p.setBrush(QColor(NOCHE))
        p.drawEllipse(lu, ds * .98, ds * .98)


PASAN = [('eclipse', 5.0, lambda w, h, k: 300 * k, lambda w, h, k: 190 * k, _p_eclipse), ('eclipsito', 4.6, lambda w, h, k: 200 * k, lambda w, h, k: 128 * k, _p_eclipse)]


# ---------------------------------------------------------------- un archivo encima: el mecanismo
def _medalla(p, x, y, lado, tipo, ext, giro=0.0, sx=1.0):
    c = {'video': ESM[1], 'audio': '#1F5FA8', 'texto': '#A8641A', 'no': '#7A1420'}[tipo]
    from pieles.astrolabio_dibujo import cartela
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150 * sx, lado / 150)
    q = QRectF(-75, -50, 150, 100)
    p.setPen(NADA)
    p.setBrush(color('#000000', .45))
    p.drawPath(cartela(q, 16).translated(2, 9))
    g = QLinearGradient(q.topLeft(), q.bottomRight())
    for a, v in ((0, 96), (.3, 60), (.55, 34), (.8, 70), (1, 26)):
        g.setColorAt(a, oro(v))
    p.setBrush(g)
    p.drawPath(cartela(q, 16))
    p.setBrush(QColor('#120A04'))
    p.drawPath(cartela(q, 16, 6.5))
    g = QLinearGradient(q.topLeft(), q.bottomLeft())
    g.setColorAt(0, mezcla(c, '#000000', .30))
    g.setColorAt(1, mezcla(c, '#FFFFFF', .10))
    p.setBrush(g)
    p.drawPath(cartela(q, 16, 8.5))
    p.setBrush(QColor(HUESO))
    dibujo_de(p, tipo, 0, -1, 44, QColor(HUESO))
    p.setPen(NADA)
    for xx, yy in ((-75 + 8, -50 + 8), (75 - 8, -50 + 8), (-75 + 8, 50 - 8)):
        gema(p, xx, yy, 3.0, GEMAS[0] if tipo != 'no' else RUBI)
    if ext:
        from qt_kit import fuente
        p.setBrush(QColor(ORO[3]))
        p.drawPath(cartela(QRectF(18, 30, 68, 28), 6))
        p.setPen(QColor(GRABADO))
        p.setFont(fuente(16, peso='extra'))
        p.drawText(QRectF(18, 30, 68, 28), int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _boveda(p, r, x, y, R, mal):
    """La noche grabada: círculos, meridianos y constelaciones en latón apagado."""
    p.fillRect(r, QColor('#03100D' if not mal else '#12050A'))
    L = math.hypot(r.width(), r.height()) / 2
    g = QRadialGradient(QPointF(x, y), L)
    g.setColorAt(0, QColor('#125845' if not mal else '#5A1220'))
    g.setColorAt(.5, QColor('#08261E' if not mal else '#2A0A12'))
    g.setColorAt(1, QColor('#03100D' if not mal else '#12050A'))
    p.fillRect(r, g)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(1, 9):
        q = R * (1.5 + .62 * i)
        p.setPen(QPen(color(ORO[1], .42 - .035 * i), 1.2))
        p.drawEllipse(QPointF(x, y), q, q)
        for j in range(72):
            a, l = j * math.tau / 72, 9 if j % 6 == 0 else 4
            d = QPointF(math.cos(a), math.sin(a))
            if i % 2:
                p.drawLine(QPointF(x, y) + d * q, QPointF(x, y) + d * (q + l))
    p.setPen(NADA)
    ant = None
    for i in range(46):
        a, q = math.tau * suelto(i, 1), R * 1.7 + (L - R) * suelto(i, 2)
        w = QPointF(x + math.cos(a) * q, y + math.sin(a) * q)
        z = 1.4 + 2.6 * suelto(i, 3) ** 3
        p.setPen(NADA)
        p.setBrush(color(HUESO, .30 + .55 * suelto(i, 4)))
        p.drawPolygon(rombo(w.x(), w.y(), z, z * 1.5))
        if ant is not None and i % 3:
            p.setPen(QPen(color(ORO[2], .22), 1))
            if math.hypot(w.x() - ant.x(), w.y() - ant.y()) < R * 2.2:
                p.drawLine(ant, w)
        ant = w


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """Una esfera armilar: los aros se alinean al acercar el archivo, que cruza por el centro; encajan uno a uno con su clic y la gema se enciende. Si no sirve, se atasca."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    p.save()
    if k < .985:                                            # la noche se abre como una esfera de reloj: por sectores
        m = QPainterPath(c)
        L = math.hypot(r.width(), r.height())
        q = suave(k)
        m.arcTo(QRectF(c.x() - L, c.y() - L, 2 * L, 2 * L), 90, -359.9 * q)
        m.closeSubpath()
        p.setClipPath(m)
    telon(p, r, _boveda, round(c.x()), round(c.y()), round(radio), mal)
    p.restore()
    if k < .985 and k > .02:
        aguja(p, c, math.hypot(r.width(), r.height()) * .55, 360 * suave(k), ORO[3], .5)
    R = radio * (tic(tramo(k, .15, 1)) if k < 1 else 1.0)
    if R < 6:
        return
    plano = suave(cerca) * (.72 if not mal else .12)
    atasco = 0.0
    if mal:
        atasco = 3.0 * math.sin(t * 34) * cerca
    encaja = [tic(tramo(v, .46 + .10 * i, .62 + .10 * i)) for i in range(3)] if u is not None else [0, 0, 0]
    aros = []
    for i, (q0, q1, tipo_, n, eje, vel) in enumerate(((1.50, 1.74, 'horas', 24, -26, .5), (1.20, 1.40, 'oro', 26, 38, -.8), (.94, 1.10, 'esmalte', 18, 95, 1.2))):
        base = .5 + .5 * math.sin(t * (.7 + .22 * i) + i * 2.1)         # se bambolean mientras esperan
        cos_ = .30 + .42 * base
        cos_ += (1 - cos_) * max(plano, encaja[i])
        giro = t * vel * (1 - .8 * plano) * (0 if mal and cerca > .5 else 1) + math.radians(atasco * (1 if i % 2 else -1)) + 1.4 * encaja[i]
        aros.append((R * q0 * (1 + .05 * math.exp(-8 * tramo(v, .46 + .10 * i, 1)) * (encaja[i] > 0)), R * q1, eje + t * 6 * (1 - plano), cos_, giro, tipo_, n))
    for r0, r1, eje, cos_, giro, tipo_, n in aros:
        aro(p, c, r0, r1, eje, cos_, giro, tipo_, -1, n)
    late = 1 + .04 * math.sin(t * 4) * cerca + .10 * math.exp(-7 * tramo(v, .42, 1)) * math.sin(tramo(v, .42, 1) * 30) * (v > .42)
    if not mal:
        p.setPen(NADA)
        g = QRadialGradient(c, R * 1.5)
        g.setColorAt(0, color(ESM[3], .10 + .45 * cerca))
        g.setColorAt(1, color(ESM[3], 0))
        p.setBrush(g)
        p.drawEllipse(c, R * 1.5, R * 1.5)
    pon(p, 'corazon', c, R * .78 * late, t * 14 * (0 if mal and cerca > .5 else 1) + atasco * 2, 1, 0, '' if not mal else '#6E101C', round(radio * .78))
    # el centro: un diafragma de seis hojas que deja pasar el archivo
    ab = (.18 + .82 * suave(cerca)) * (1 - suave(tramo(v, .34, .46))) if not mal else .10 * (1 - cerca)
    p.setPen(NADA)
    p.setBrush(QColor('#020807' if not mal else '#14040A'))
    p.drawEllipse(c, R * .52, R * .52)
    if ab > .05 and not mal:
        g = QRadialGradient(c, R * .52)
        g.setColorAt(0, color(ESM[4], .95 * ab))
        g.setColorAt(.6, color(ESM[3], .55 * ab))
        g.setColorAt(1, color(ESM[2], .25))
        p.setBrush(g)
        p.drawEllipse(c, R * .52, R * .52)
    p.save()
    m = QPainterPath()
    m.addEllipse(c, R * .52, R * .52)
    p.setClipPath(m, Qt.ClipOperation.IntersectClip)
    for i in range(6):
        p.save()
        p.translate(c)
        p.rotate(60 * i + 50 * ab)
        p.translate(R * .52 * ab, 0)
        p.setPen(QPen(QColor(ORO[0]), 1.4))
        p.setBrush(oro(30 + 9 * (i % 3) + 24 * (i in (4, 5))))
        p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(R * .9, -R * .52), QPointF(R * .9, R * .52)]))
        p.restore()
    p.restore()
    for r0, r1, eje, cos_, giro, tipo_, n in aros[::-1]:
        aro(p, c, r0, r1, eje, cos_, giro, tipo_, 1, n)
    if u is not None and v > .44 or mal:                    # la gema que sentencia
        q = tic(tramo(v, .44, .60)) if not mal else 1.0
        gema(p, c.x(), c.y(), R * .20 * q, GEMAS[0] if not mal else RUBI, 1.0 if not mal else .5 + .5 * math.sin(t * 12))
    for i, lado in enumerate((-1, 1)):                      # dos ruedas que mueven todo el invento
        o = QPointF(c.x() + lado * R * 2.12, c.y() + R * .92)
        pon(p, 'rueda', o, R * .46, lado * (t * 34 * (1 + 2 * cerca) if not (mal and cerca > .5) else atasco * 3), 1, 0, '', round(radio * .46))
    if u is None:
        _medalla(p, pos.x() + (atasco * 1.5 if mal else 0), pos.y() - 26 * k, 164 * suave(k) * (1 - .10 * cerca * (not mal)), tipo, ext, 3 * math.sin(t * 1.9))
    elif v < .42:                                           # gira como una moneda y pasa por el diafragma
        q = suave(tramo(v, 0, .40))
        x, y = pos.x() + (c.x() - pos.x()) * q, pos.y() - 26 + (c.y() - pos.y() + 26) * q
        _medalla(p, x, y, 146 * (1 - .80 * q), tipo, ext if q < .2 else '', 0, math.cos(q * math.tau * 1.5) or .02)
    if v > .74:                                             # rayos de latón
        q = tramo(v, .74, 1)
        p.setPen(NADA)
        for i in range(24):
            a = i * math.tau / 24
            d, w = QPointF(math.cos(a), math.sin(a)), R * (1.85 + (.9 if i % 2 else .5) * sale(q))
            p.setBrush(color(ORO[3 + i % 2], 1 - q))
            z = c + d * w
            p.drawPolygon(rombo(z.x(), z.y(), R * .045, R * .075))


# ---------------------------------------------------------------- miniescenas: la esfera del reloj
def escena(s, p, r, clave, u, t, v=None):
    """La esfera llega de canto y se pone de frente; la aguja da una vuelta y va destapando el dibujo, de oro. Si va mal, la aguja se atasca y salta un aro."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    fuera = suave(tramo(u, .84, 1))
    llega = tic(tramo(u, 0, .26))
    cos_ = max(.02, abs(llega)) * (1 - fuera)
    if cos_ < .03:
        return
    R, eje = 62 * k, -24
    cojo = suave(tramo(u, .52, .70)) if mal else 0.0        # el aro se sale de su sitio
    p.setPen(NADA)
    p.setBrush(color('#000000', .30))
    p.drawEllipse(QPointF(c.x(), c.y() + 7 * k), R * 1.35, R * 1.35 * cos_)
    o = c + QPointF(10 * k * cojo, 15 * k * cojo)
    ca = cos_ * (1 - .46 * cojo * (1 + .16 * math.sin(t * 9) * (1 - tramo(u, .60, .84))))
    if cojo > .02:
        aro(p, o, R * 1.12, R * 1.40, eje + 60 * cojo, ca, t * .1, 'horas', -1, 24)
    pon(p, 'corazon', c, R * 1.04, t * 9 if not mal else 0, cos_, eje, '' if not mal else '#6E101C', round(R * 1.04))
    if cojo > .02:
        aro(p, o, R * 1.12, R * 1.40, eje + 60 * cojo, ca, t * .1, 'horas', 1, 24)
    else:
        aro(p, c, R * 1.12, R * 1.40, eje, cos_ * .999, (t * .35 if not mal else 0) + 2.2 * (1 - llega), 'horas', 0, 24)
    if v is not None:                                       # lo bajado: una vuelta de esmeraldas
        for i in range(12):
            a = math.radians(-90 + 30 * i)
            f = max(0.0, min(1.0, v * 12 - i))
            if f > 0 and cos_ > .9:
                gema(p, c.x() + math.cos(a) * R * 1.26, c.y() + math.sin(a) * R * 1.26, 5.2 * k * tic(f), GEMAS[0])
    if u < .20 or fuera > .6:
        return
    da = tramo(u, .22, .46)
    vuelta = suave(da) if not mal else .62 * suave(tramo(da, 0, .8)) + .022 * math.sin(t * 40) * (da > .8) * (1 - cojo)
    giro = y = 0.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .9) + tic(min(1.0, ((t * .9) % 1) * 1.5)))
    elif clave == 'activada':
        giro = -36 * tic(tramo(u, .50, .66))
    elif clave == 'descarga':
        y = 5 * k * (tic(min(1.0, ((t * 1.6) % 1) * 2)) - .5)
    f = en(clave, c.x(), c.y() + y, 82 * k * (1 - fuera), giro, 1, cos_)
    p.save()
    p.setPen(NADA)
    p.setBrush(color('#03130E' if not mal else '#1C0408', .55))         # grabado…
    p.drawPath(f)
    m = QPainterPath(c)
    m.arcTo(QRectF(c.x() - R * 2, c.y() - R * 2, 4 * R, 4 * R), 90, -359.99 * min(1.0, vuelta))
    m.closeSubpath()
    if vuelta < 1:
        p.setClipPath(m, Qt.ClipOperation.IntersectClip)    # …y, por donde pasó la aguja, relleno de oro
    g = QLinearGradient(c.x() - 40 * k, c.y() - 40 * k, c.x() + 40 * k, c.y() + 40 * k)
    q = .5 + .5 * math.sin(t * 1.6)
    for a, b in ((0, 98), (.25 + .4 * q, 72), (.35 + .4 * q, 99), (1, 66)):
        g.setColorAt(a, oro(b) if not mal else mezcla('#FF8A7A', '#FFD9CF', b / 100 - .5))
    p.setBrush(color('#241304', .8))
    p.drawPath(f.translated(1.4 * k, 2.4 * k))
    p.setBrush(g)
    p.drawPath(f)
    p.restore()
    if vuelta < .999 and fuera <= 0:
        caida = 118 * bota(tramo(u, .56, .84), 3.0, 3.2) * cojo         # (la aguja suelta se queda colgando)
        aguja(p, c, R * .96, 360 * vuelta * (1 - cojo) + (62 + caida) * cojo + 360 * vuelta * cojo * .1, ORO[4] if not mal else '#FF9A8A', 1.3)
        gema(p, c.x(), c.y(), 4.4 * k, GEMAS[3] if not mal else RUBI)


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """Se destapa como una esfera: la aguja da la vuelta desde las doce."""
    q = suave(min(1.0, u * 1.2))
    if q >= .999:
        return
    c = QPointF(r.center().x(), r.y() + 6)
    L = math.hypot(r.width(), r.height()) + 40
    m = QPainterPath(c)
    m.arcTo(QRectF(c.x() - L, c.y() - L, 2 * L, 2 * L), 180, 180 * q)
    m.closeSubpath()
    m.addRect(QRectF(r.x() - 20, r.y() - 20, (r.width() + 40), 26 * q))
    m.setFillRule(Qt.FillRule.WindingFill)
    a = math.radians(180 - 180 * q)
    p.setPen(QPen(QColor(ORO[3]), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    l = min(L, (r.height() - 6) / max(.05, math.sin(a)), (r.width() / 2) / max(.05, abs(math.cos(a))))
    p.drawLine(c, c + QPointF(math.cos(a), math.sin(a)) * l)
    p.setClipPath(m, Qt.ClipOperation.IntersectClip)


def fila(s, i, n, u):
    q = tramo(u, .16 + .075 * min(i, 8), .56 + .075 * min(i, 8))
    return 0.0, 0.0, min(1.0, q * 2.2), -9.0 * (1 - tic(q))


def una_cifra(s, p, r, a, b, u, i, tinta):
    """Una rueda de números: gira un diente y clava."""
    al, h = int(Qt.AlignmentFlag.AlignCenter), r.height()
    q, R = tic(tramo(u, .05 * i, .80 + .05 * i)) if u < 1 else 1.0, h * 1.9
    p.setClipRect(r.adjusted(-h * .14, -h * .06, h * .14, h * .06), Qt.ClipOperation.IntersectClip)
    p.translate(r.center().x(), r.center().y() + R)
    p.setPen(QColor(tinta))
    for txt, g in ((a, -38 * q), (b, 38 * (1 - q))):
        if abs(g) < 37.9:
            p.save()
            p.rotate(g)
            p.translate(0, -R)
            p.drawText(QRectF(-2 * r.width(), -h / 2, 4 * r.width(), h), al, txt)
            p.restore()


def chispa(s, p, c, u, tam, azar=0):
    """Se abre un aro de marcas, como la corona de un reloj al darle cuerda, y salen rombos de oro."""
    q = sale(u)
    p.setPen(QPen(color(ORO[3], 1 - u), max(1.0, tam * .07)))
    for i in range(12):
        a = i * math.tau / 12 + .5 * q
        d = QPointF(math.cos(a), math.sin(a))
        p.drawLine(c + d * tam * (.35 + .55 * q), c + d * tam * (.35 + .55 * q + (.26 if i % 3 == 0 else .14) * (1 - u)))
    p.setPen(NADA)
    for i in range(4):
        a = i * math.tau / 4 + azar - 1.2 * q
        w = c + QPointF(math.cos(a), math.sin(a)) * tam * 1.15 * q
        z = tam * .15 * (1 - u) * min(1, u * 9)
        p.setBrush(QColor((ORO[4], GEMAS[0])[i % 2]))
        p.drawPolygon(rombo(w.x(), w.y(), z, z * 1.5))


def tope(s, p, r, f, abajo):
    """Asoma el canto de una rueda graduada, que gira lo que se empuja."""
    h, R = r.height() * f * .85, r.width() * .85
    if h < 1:
        return
    c = QPointF(r.center().x(), r.bottom() - h + R if abajo else r.y() + h - R)
    lado = -1 if abajo else 1
    p.setPen(NADA)
    for d, col in ((0, oro(78)), (1.6, oro(44)), (h * .55, QColor(GRABADO))):
        p.setBrush(col)
        p.drawEllipse(c, R - d, R - d)
    p.setPen(QPen(oro(92), 1.4))
    w = math.asin(min(1.0, r.width() / 2 / R))
    n = 40
    for i in range(-n, n + 1):
        a = w * (i + 3 * f) / n
        if abs(a) < w:
            e = QPointF(math.sin(a), lado * math.cos(a))
            p.drawLine(c + e * (R - 3), c + e * (R - 3 - h * (.40 if i % 5 == 0 else .22)))
