# CineCaptions · By Cinema Productions
# 1_codigo/pieles/agujero_vivo.py — v6.14: «Agujero negro», lo vivo: la gravedad manda; todo se estira, cae en espiral y sale despedido en un anillo. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QRadialGradient, QTransform

from pieles.agujero_dibujo import CREMA, HONDO, HUMO, NARANJA, NEGRO, ORO, TINTA, _agujerito, _creciente, _estela, _tono
from pieles.base import color, mezcla, ruta
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, entra, sale, suave, suelto, telon, tramo

FISICA = {'raton': -1.0, 'pieza': {'muelle': 0.8, 'freno': 0.8, 'bota': 0.5}, 'casilla': (460.0, 26.0), 'interruptor': (380.0, 28.0), 'boton': (460.0, 30.0)}


def _hacia(c, x, y, tira, ancho=1.0):
    """Lo que la marea hace con algo que está en (x, y): lo estira hacia `c` y lo adelgaza de través."""
    a = math.degrees(math.atan2(c.y() - y, c.x() - x))
    q = QTransform().translate(x, y)
    q.rotate(a)
    q.scale(1 + tira, max(.06, ancho / (1 + tira * .85)))
    q.rotate(-a)
    return q


# ---------------------------------------------------------------- algo cae en un agujero pequeño
def _p_cae(s, p, r, u, k, azar):
    """Se abre un agujero diminuto, un fotograma se acerca, da vuelta y media alargándose y desaparece; el anillo se enciende y el agujero se cierra."""
    c, R = r.center(), min(r.width(), r.height()) * .13
    vive = bota(tramo(u, .04, .22), 1.6, 6) * (1 - entra(tramo(u, .88, .99)))
    if vive < .01:
        return
    traga = math.exp(-11 * max(0.0, u - .70)) * (u > .70)
    for i in range(7):
        _estela(p, c, R * (1.7 + .30 * i) * vive, R * (.62 + .11 * i) * vive, u * (26 - i * 2) + i * 1.9, .9 + .1 * i, 2.6 * k * vive, _tono(.85 - .09 * i, .85))
    _agujerito(p, c, R * vive * (1 + .30 * traga), 1.0)
    if traga > .02:
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color(CREMA, traga), 3 * k * traga))
        q = R * (1.1 + 3.0 * (1 - traga))
        p.drawEllipse(c, q, q)
    q = tramo(u, .14, .70)
    if 0 < q < 1:
        a = -2.4 + azar % 3 + math.tau * 1.45 * q ** 1.6
        d = min(r.width(), r.height()) * .44 * (1 - q ** 2.2)
        x, y = c.x() + math.cos(a) * d, c.y() + math.sin(a) * d * .82
        p.save()
        p.setTransform(_hacia(c, x, y, 2.6 * q ** 4), True)
        p.rotate(math.degrees(a) * .4)
        p.setOpacity(p.opacity() * min(1, q * 7))
        w = 25 * k * (1 - .55 * q ** 3)
        p.setPen(NADA)
        p.setBrush(QColor(ORO))
        p.drawRoundedRect(QRectF(-w, -w * .72, 2 * w, w * 1.44), w * .22, w * .22)
        p.setBrush(QColor(TINTA))
        p.drawRoundedRect(QRectF(-w * .66, -w * .56, w * 1.32, w * 1.12), w * .14, w * .14)
        for i in range(4):
            for xx in (-.83, .83):
                p.drawRect(QRectF(xx * w - w * .07, (-.56 + .32 * i) * w, w * .14, w * .17))
        p.setBrush(QColor(ORO))
        dibujo_de(p, 'video', 0, 0, w * .62, QColor(ORO))
        p.restore()


PASAN = [('cae', 4.0, lambda w, h, k: 270 * k, lambda w, h, k: 250 * k, _p_cae), ('caecito', 3.6, lambda w, h, k: 190 * k, lambda w, h, k: 160 * k, lambda s, p, r, u, k, azar: _p_cae(s, p, r, u, k * 0.72, azar))]


# ---------------------------------------------------------------- un archivo encima: el horizonte se abre
def _capsula(p, tipo, ext, lado):
    c = {'video': NARANJA, 'audio': '#5B8CFF', 'texto': ORO, 'no': '#C4261A'}[tipo]
    p.save()
    p.scale(lado / 150, lado / 150)
    q = QRectF(-75, -50, 150, 100)
    f = ruta(q, 26)
    p.setPen(NADA)
    for i in (3, 2, 1):
        p.setBrush(color(c, .12))
        p.drawPath(ruta(q.adjusted(-5 * i, -5 * i, 5 * i, 5 * i), 26 + 5 * i))
    p.setBrush(QColor(NEGRO))
    p.setPen(QPen(QColor(c), 3.4))
    p.drawPath(f)
    p.setPen(NADA)
    p.setBrush(QColor(CREMA))
    dibujo_de(p, tipo, 0, -2, 46, QColor(CREMA))
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        q = QRectF(20, 32, 64, 27)
        p.setBrush(QColor(c))
        p.drawPath(ruta(q, 13))
        p.setPen(QColor(TINTA if c != '#C4261A' else CREMA))
        p.setFont(fuente(16, peso='extra'))
        p.drawText(q, int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _cielo(p, r, x, y, R, mal):
    """El espacio curvado: arcos de luz que rodean el hueco y estrellas estiradas."""
    p.fillRect(r, QColor('#080504'))
    L = math.hypot(r.width(), r.height())
    g = QRadialGradient(QPointF(x, y), L * .46)
    for a, c in ((0, '#5A1E06' if not mal else '#4A0808'), (.35, '#2A0F05' if not mal else '#240505'), (1, '#080504')):
        g.setColorAt(a, QColor(c))
    p.fillRect(r, g)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(46):
        q = R * (1.7 + 4.6 * suelto(i, 1) ** 1.3)
        p.setPen(QPen(_tono(.75 - .6 * suelto(i, 1), .20 + .30 * suelto(i, 2), 'fuego' if not mal else 'sangre'), 1.0 + 2.2 * suelto(i, 3), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.save()
        p.translate(x, y)
        p.rotate(-14)
        p.drawArc(QRectF(-q, -q * .62, 2 * q, 1.24 * q), round(5760 * suelto(i, 4)), round(160 + 1100 * suelto(i, 5)))
        p.restore()
    p.setPen(NADA)
    for i in range(150):
        a, q = math.tau * suelto(i, 6), L * .52 * suelto(i, 7) ** .6
        p.setBrush(color(CREMA, .15 + .6 * suelto(i, 8) ** 3))
        w = .6 + 1.3 * suelto(i, 9) ** 4
        p.drawEllipse(QPointF(x + math.cos(a) * q, y + math.sin(a) * q), w, w)


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """La gravedad: el agujero crece al acercar el archivo, que se estira hacia él; al soltarlo cae en espiral y sale un anillo. Lo que no sirve, lo repele."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    q0, L = suave(k), math.hypot(r.width(), r.height())
    p.save()
    if k < .985:                                            # la oscuridad se cierra desde fuera, como un iris
        m = QPainterPath()
        m.setFillRule(Qt.FillRule.OddEvenFill)
        m.addRect(r)
        d = L * .56 * (1 - q0)
        m.addEllipse(c, d, d)
        p.setClipPath(m)
    telon(p, r, _cielo, round(c.x()), round(c.y()), round(radio), mal)
    p.restore()
    traga = math.exp(-7 * max(0.0, v - .60)) * (v > .60)
    abre_ = .50 + .34 * suave(cerca) * (not mal) + .26 * traga
    R = radio * abre_ * (bota(k, 1.5, 6) if k < 1 else 1.0)
    if R < 2:
        return
    late = 1 + .012 * math.sin(t * 3)
    rampa = 'sangre' if mal else 'fuego'
    for i in range(16):                                     # el disco, girando más deprisa por dentro
        q = 1.42 + .13 * i
        _estela(p, c, R * q * late, R * q * .40, -t * (3.4 - .13 * i) * (1 + 1.2 * cerca * (not mal)) + i * 2.17, 1.5 + .5 * suelto(i), R * (.075 - .0028 * i), _tono(.92 - .046 * i, .85, rampa))
    p.setPen(NADA)
    for i in (3, 2, 1):
        p.setBrush(_tono(.45, .13, rampa))
        p.drawEllipse(c, R * (1 + .12 * i), R * (1 + .12 * i))
    _creciente(p, c, R * 1.10, R * .52, _tono(.70, 1.0, rampa), 196)
    _creciente(p, c, R * 1.05, R * .30, _tono(.95, 1.0, rampa), 196)
    p.setBrush(QColor(HONDO))
    p.setPen(QPen(_tono(.98, 1.0, rampa), max(1.2, R * .035)))
    p.drawEllipse(c, R * .94, R * .94)
    p.save()                                                # el disco pasa también por delante
    p.setClipRect(QRectF(r.x(), c.y(), r.width(), r.height()))
    for i in range(7):
        q = 1.36 + .10 * i
        _estela(p, c, R * q, R * q * .22, -t * (4.4 - .2 * i) + i * 1.3, 1.7, R * .085 * (1 - .06 * i), _tono(.97 - .05 * i, .92, rampa))
    p.restore()
    if u is None:
        x, y = pos.x(), pos.y() - 26 * k
        d = math.hypot(c.x() - x, c.y() - y)
        if mal:                                             # lo empuja hacia fuera con un chorro
            f = cerca * radio * (.55 + .06 * math.sin(t * 22))
            x, y = x + (x - c.x()) / max(1, d) * f, y + (y - c.y()) / max(1, d) * f
            p.setPen(QPen(_tono(.6, .55 * cerca, rampa), R * .05, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for i in range(6):
                q = (t * 2.6 + i / 6) % 1
                a = math.atan2(y - c.y(), x - c.x()) + (i - 2.5) * .12
                p.drawLine(QPointF(c.x() + math.cos(a) * R * (1.1 + 1.2 * q), c.y() + math.sin(a) * R * (1.1 + 1.2 * q)), QPointF(c.x() + math.cos(a) * R * (1.25 + 1.2 * q), c.y() + math.sin(a) * R * (1.25 + 1.2 * q)))
            p.setPen(NADA)
        else:                                               # le arranca hilos de luz que caen dentro
            for i in range(9):
                q = (t * .8 + i / 9) % 1
                a0, d0 = math.atan2(y - c.y(), x - c.x()), d
                a, e = a0 + 2.6 * q * q, d0 + (R * .95 - d0) * q ** .8
                p.setBrush(_tono(.55 + .4 * q, .9 * min(1, q * 5) * k))
                w = R * .045 * (1 - .5 * q)
                p.drawEllipse(QPointF(c.x() + math.cos(a) * e, c.y() + math.sin(a) * e), w * (1 + 1.4 * q), w)
        p.save()
        p.setTransform(_hacia(c, x, y, .34 * suave(cerca) * (0 if mal else 1) * (1 + .10 * math.sin(t * 7))), True)
        p.rotate(3 * math.sin(t * 2.1))
        _capsula(p, tipo, ext, 162 * suave(k))
        p.restore()
    elif v < .62:
        q = tramo(v, 0, .60)
        x0, y0 = pos.x() - c.x(), pos.y() - 26 - c.y()
        a = math.atan2(y0, x0) + math.tau * 1.15 * q ** 1.7
        d = math.hypot(x0, y0) + radio * .9 * math.sin(math.pi * min(1, q * 1.3)) * (math.hypot(x0, y0) < radio * 1.2)
        d *= 1 - q ** 2.6
        x, y = c.x() + math.cos(a) * d, c.y() + math.sin(a) * d
        p.save()
        p.setTransform(_hacia(c, x, y, .30 + 3.4 * q ** 3), True)
        _capsula(p, tipo, ext if q < .5 else '', 146 * (1 - .84 * q ** 2))
        p.restore()
    if traga > .02:
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in range(3):
            q = sale(tramo(v, .60 + .04 * i, 1.0))
            p.setPen(QPen(_tono(.95 - .2 * i, (1 - q) * .95), radio * .10 * (1 - q) + .6))
            p.drawEllipse(c, R * (1 + 3.2 * q), R * (1 + 3.2 * q))


# ---------------------------------------------------------------- miniescenas
def escena(s, p, r, clave, u, t, v=None):
    """Del agujero sale el dibujo, fino como un hilo, y se ensancha hasta su forma; al acabar, vuelve a caer. Si va mal, se desgarra en tiras."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    fuera = tramo(u, .80, 1)
    vive = bota(tramo(u, 0, .22), 1.6, 6) * (1 - entra(tramo(fuera, .55, 1)))
    if vive < .01:
        return
    R, rampa = 66 * k * vive, 'sangre' if mal else 'fuego'
    p.setPen(NADA)
    g = QRadialGradient(c, R * 1.5)
    g.setColorAt(0, QColor(HONDO))
    g.setColorAt(.66, QColor(NEGRO))
    g.setColorAt(.68, _tono(.35, .55, rampa))
    g.setColorAt(1, _tono(.2, 0, rampa))
    p.setBrush(g)
    p.drawEllipse(c, R * 1.5, R * 1.5)
    vuelta = t * (2.0 if u < .8 else 2.0 + 4 * fuera)
    for i in range(9):
        q = 1.06 + .045 * i
        _estela(p, c, R * q, R * q, -vuelta * (1.5 - .08 * i) + i * 2.3, 1.1 + .8 * suelto(i), 5.2 * k * (1 - .07 * i), _tono(.95 - .08 * i, .9, rampa))
    _creciente(p, c, R * 1.02, R * .20, _tono(.96, 1, rampa), 196 + 20 * math.sin(t * .7))
    if v is not None:
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(CREMA), 6 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(c.x() - R * 1.22, c.y() - R * 1.22, 2.44 * R, 2.44 * R), 90 * 16, -round(max(.004, min(1, v)) * 5760))
        p.setPen(NADA)
    q = tramo(u, .14, .40) if u < .80 else 1 - tramo(fuera, 0, .6)
    if q <= .02:
        return
    ancho = bota(q, 1.8, 6) if u < .8 else suave(q)
    giro = y = 0.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .7) + suave(tramo((t * .7) % 1, 0, .6)))
    elif clave == 'activada':
        giro = -36 * bota(tramo(u, .44, .62))
    elif clave == 'descarga':                               # cae una y otra vez en el agujero
        y = 8 * k * math.sin(t * 4.4)
    elif clave == 'pregunta':
        giro = 7 * math.sin(t * 2)
    f = en(clave, c.x(), c.y() + y, 84 * k, giro + 150 * (1 - q), max(.03, ancho), 1 + 1.3 * (1 - min(1, ancho)))
    cara = '#FF9A8A' if mal else CREMA
    if not mal:
        p.setBrush(color(NARANJA, .45))
        p.drawPath(f.translated(0, 3 * k))
        p.setBrush(QColor(cara))
        p.drawPath(f)
        return
    n = 7                                                   # desgarrado: cada franja se va por su lado y vuelve
    b = f.boundingRect().adjusted(-60 * k, -4, 60 * k, 4)
    sep = tramo(u, .42, .62)
    for i in range(n):
        x = 11 * k * sep * math.sin(t * 3.1 + i * 2.1) * (1.4 if i % 2 else 1)
        p.save()
        p.setClipRect(QRectF(b.x(), b.y() + b.height() * i / n, b.width(), b.height() / n + .4), Qt.ClipOperation.IntersectClip)
        p.setBrush(QColor(cara))
        p.drawPath(f.translated(x, 0))
        p.restore()


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """El panel sale de un punto dando un cuarto de vuelta, estirado, y se asienta."""
    q = bota(min(1.0, u * 1.1), 1.4, 6.5)
    p.setOpacity(p.opacity() * min(1.0, u * 4))
    a = QPointF(r.x() + r.width() * .18, r.y() + 6)
    p.translate(a)
    p.rotate(-34 * (1 - q))
    p.scale(max(.02, q), max(.02, q * (1 + .5 * (1 - q))))
    p.translate(-a)


def fila(s, i, n, u):
    q = sale(tramo(u, .14 + .05 * min(i, 9), .60 + .05 * min(i, 9)))
    a = 2.6 * (1 - q)
    d = 60.0 * (1 - q)
    return -math.cos(a) * d, -math.sin(a) * d, q, -30.0 * (1 - q)


def una_cifra(s, p, r, a, b, u, i, tinta):
    """La vieja se afila y cae al centro; la nueva sale de un hilo de luz."""
    al, c, h = int(Qt.AlignmentFlag.AlignCenter), r.center(), r.height()
    for txt, q, vieja in ((a, 1 - suave(tramo(u, 0, .5)), True), (b, bota(tramo(u, .34, 1), 1.7, 6), False)):
        if q < .03:
            continue
        p.save()
        p.translate(c.x(), c.y() + (h * .5 * (1 - q) if vieja else 0))
        p.scale(max(.03, q), 1 + 1.1 * (1 - min(1, q)))
        p.setPen(mezcla(NARANJA, tinta, min(1, q)))
        p.drawText(QRectF(-2 * r.width(), -h / 2, 4 * r.width(), h), al, txt)
        p.restore()


def chispa(s, p, c, u, tam, azar=0):
    """Unas estelas que caen en espiral a un punto y un anillo que sale."""
    q = suave(tramo(u, 0, .6))
    for i in range(5):
        _estela(p, c, tam * (1.25 - 1.15 * q), tam * (1.0 - .92 * q), i * math.tau / 5 + 5 * q + azar, .9, tam * .12 * (1 - .5 * q) * (u < .62), _tono(.6 + .35 * q, 1 - .3 * q))
    a = tramo(u, .5, 1)
    if 0 < a < 1:
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color(ORO, 1 - a), tam * .10 * (1 - a) + .5))
        p.drawEllipse(c, tam * 1.1 * sale(a), tam * 1.1 * sale(a))


def tope(s, p, r, f, abajo):
    """El borde se comba y se enciende, como la luz alrededor del agujero."""
    p.setPen(NADA)
    for i, (t_, q) in enumerate(((.30, 1.0), (.62, .62), (.95, .24))):
        h = r.height() * f * q
        p.setBrush(_tono(t_, .55 + .15 * i))
        p.drawEllipse(QRectF(r.x() - r.width() * .10, (r.bottom() - h) if abajo else r.y() - h, r.width() * 1.2, 2 * h))
    h = r.height() * f * .12
    p.setBrush(QColor(HUMO))
    p.drawEllipse(QRectF(r.x() - r.width() * .10, (r.bottom() - h) if abajo else r.y() - h, r.width() * 1.2, 2 * h))
