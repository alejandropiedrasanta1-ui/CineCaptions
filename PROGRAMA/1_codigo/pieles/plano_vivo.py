# CineCaptions · By Cinema Productions
# 1_codigo/pieles/plano_vivo.py — v6.14: «Plano», lo vivo: el sello estampa, la ficha da la vuelta, el GO abre la boca y se come el archivo. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from pieles.base import color
from pieles.plano_momentos import (AZUL, BLANCO, CANTO, CIAN, MANGO, MORADO, NADA, NARANJA, SIN, TINTA, canteada, destello, domo, entra, lim, liso, muelle, sale, suelta, tramo,
                                   vaiven)
from pieles.vida import MALAS, dibujo_de, en, suelto

ROJO, ROJO_CANTO = '#EE4C24', '#9C2408'
SANGRE, SANGRE_CANTO = '#B80F38', '#6E0721'
FISICA = {'pieza': {'muelle': 1.15, 'freno': 0.72, 'bota': 0.74, 'peso': 0.25}, 'casilla': (640.0, 19.0), 'interruptor': (430.0, 20.0), 'boton': (560.0, 20.0)}


# ---------------------------------------------------------------- el oficio
def _pm(p, z, x, y, s, giro=0.0, sx=1.0, sy=1.0):
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(s * sx, s * sy)
    p.drawPixmap(QPointF(-z.ancho / 2, -z.alto / 2), z.pm)
    p.restore()


def _sombra(p, x, y, an, a=0.14):
    p.setPen(NADA)
    p.setBrush(color(TINTA, a))
    p.drawEllipse(QPointF(x, y), an, an * 0.16)


def _parabola(q):
    return 4 * q * (1 - q)


def sello(p, x, y, k, giro=0.0, sy=1.0):
    """El sello del cajón del GO. (x, y) = el centro de lo que estampa; `k` = 1 a 118 px de ancho."""
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(k * (2 - sy), k * sy)
    p.setPen(NADA)
    for q, c, rad in ((QRectF(-59, -18, 118, 20), CANTO[CIAN], 5), (QRectF(-59, -24, 118, 19), CIAN, 5), (QRectF(-47, -44, 94, 21), TINTA, 6), (QRectF(-10, -80, 20, 37), SANGRE_CANTO, 2)):
        p.setBrush(QColor(c))
        p.drawRoundedRect(q, rad, rad)
    p.setBrush(QColor(ROJO))
    p.drawEllipse(QRectF(-24, -108, 48, 46))
    p.setBrush(color(BLANCO, .6))
    p.drawEllipse(QRectF(-14, -100, 10, 10))
    p.restore()


# ---------------------------------------------------------------- las piezas del fondo hacen lo suyo
def _g_sello(s, p, z, e, u, azar):
    """Coge impulso, salta, estampa un visto en el suelo y vuelve a posarse encima."""
    x, y, giro, k, op = e
    alto, suelo = z.alto * k, y + z.alto * k * .42
    a, b, c = tramo(u, 0, .10), tramo(u, .10, .30), tramo(u, .30, .37)
    marca = muelle(tramo(u, .37, .62)) * (1 - entra(tramo(u, .84, .97)))
    if marca > .01:                                         # lo estampado
        _sombra(p, x, suelo + alto * .02, alto * .40 * marca, .10)
        suelta(p, 'flor', x, suelo - alto * .20, alto * .66 * marca, (NARANJA, AZUL, MORADO)[azar % 3], -8 + 6 * math.sin(u * 20) * (1 - marca), .10)
        p.setBrush(QColor(BLANCO))
        p.drawPath(en('hecho', x, suelo - alto * .20, alto * .36 * marca, -8))
    if u < .37:                                             # sube agachándose y cae recto
        sube = sale(b) - entra(c)
        _sombra(p, x, suelo + 3, alto * .5 * (1 - .35 * sube))
        _pm(p, z, x, y - alto * .95 * sube, k, giro * (1 - sale(b)), 1 + .16 * a * (1 - b) , 1 - .20 * a * (1 - b) + .10 * entra(c))
        return
    for i in range(7):                                      # el golpe: rayas en el suelo y piezas que saltan
        q = tramo(u, .37, .60)
        if 0 < q < 1:
            g = math.pi * (1 + (i + .5) / 7)
            d = QPointF(math.cos(g), math.sin(g) * .72) * alto
            p.setPen(QPen(QColor(TINTA), 3.2 * k * (1 - q), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            o = QPointF(x, suelo - alto * .1)
            p.drawLine(o + d * (.45 + .35 * sale(q)), o + d * (.48 + .5 * sale(min(1, q * 1.4))))
    w = tramo(u, .42, .60)                                  # se levanta hacia un lado, mira lo que ha hecho y vuelve
    v = vaiven(tramo(u, .80, .97))
    lado = sale(w) * (1 - v)
    plof = math.exp(-26 * max(0.0, u - .37)) * .30 + math.exp(-60 * max(0.0, u - .97)) * .10 * (u > .97)
    _pm(p, z, x + alto * .78 * lado * (1 if azar % 2 else -1), y - alto * (.30 * _parabola(w) + .34 * _parabola(tramo(u, .80, .97))), k, giro * (1 - lado) + (18 if azar % 2 else -18) * lado, 1 + plof, 1 - plof)


def _g_vuelta(s, p, z, e, u, azar):
    """La ficha salta y da una vuelta entera: por detrás lleva un play."""
    x, y, giro, k, op = e
    q = vaiven(tramo(u, .08, .72))
    fase = math.cos(q * math.tau)
    y -= z.alto * k * .55 * _parabola(tramo(u, .06, .74))
    plof = .16 * math.sin(tramo(u, .74, 1) * math.pi * 3) * (1 - tramo(u, .74, 1)) + .12 * math.sin(math.pi * tramo(u, 0, .08))
    if fase >= 0:
        _pm(p, z, x, y, k, giro, max(.03, fase) * (1 + plof), 1 - plof)
    else:
        p.translate(x, y)
        p.rotate(giro)
        suelta(p, 'ficha', 0, -3 * k, 104 * k, NARANJA, 0, .07, sx=max(.03, -fase), dentro='play')


def _g_onda(s, p, z, e, u, azar):
    """El audio suena: las barras bailan y la ficha lleva el compás."""
    x, y, giro, k, op = e
    v = math.sin(math.pi * min(1, u * 6) / 2) * (1 - entra(tramo(u, .80, 1)))
    golpe_ = abs(math.sin(u * math.pi * 7)) ** 3 * v
    p.translate(x, y - 9 * k * golpe_)
    p.rotate(giro + 5 * math.sin(u * math.pi * 7) * v)
    p.scale(k * (1 + .05 * golpe_), k * (1 - .06 * golpe_))
    canteada(p, QRectF(-69, -41.5, 138, 83), 24, BLANCO, '#AEB3C4', 7)
    altos = (.18, .34, .24, .52, .40, .58, .30, .46, .20)
    for i, a in enumerate(altos):
        a = a + v * (.42 * abs(math.sin(u * 31 + i * 1.7)) - .10)
        p.setBrush(QColor(NARANJA if i in (3, 6) else TINTA))
        p.drawRoundedRect(QRectF(-49.7 + 11.04 * (i + .5) - 2.6, -3.5 - 38 * a, 5.2, 76 * a), 2.6, 2.6)
    for i in range(3):                                      # y suelta notas
        q = tramo(u, .10 + i * .20, .55 + i * .20)
        if 0 < q < 1:
            suelta(p, ('bola', 'tri', 'cruz')[i], -30 + 34 * i + 12 * math.sin(q * 6), -48 - 60 * sale(q), 19 * math.sin(math.pi * q) ** .5, (CIAN, MANGO, MORADO)[i], q * 160)


def _g_brincos(s, p, z, e, u, azar):
    """Tres botes, cada uno más bajo, girando lo justo para acabar como estaba."""
    x, y, giro, k, op = e
    d, tramos = max(z.ancho, z.alto) * k, ((0, .10, 0), (.10, .52, 1.25), (.52, .78, .55), (.78, .94, .18))
    alto = vuelta = 0.0
    for a, b, h in tramos:
        if a <= u < b:
            alto = h * _parabola((u - a) / (b - a))
    vuelta = 360 * vaiven(tramo(u, .10, .78)) if z.nombre == 'tri' else 0
    plof = 0.0
    for a in (.52, .78, .94):
        plof += .26 * math.exp(-26 * (u - a)) * (u >= a) * (1.1 - a)
    plof += .22 * math.sin(math.pi * tramo(u, 0, .10))
    _sombra(p, x, y + d * .62, d * .46 * (1 - .4 * min(1, alto)), .13 * min(1, 12 * u, 12 * (1 - u)))
    _pm(p, z, x, y - d * alto + d * .3 * plof, k, giro + vuelta, 1 + plof, 1 - plof)


def _g_capsula(s, p, z, e, u, azar):
    """Se parte en dos, suelta confeti y se vuelve a cerrar."""
    x, y, giro, k, op = e
    abre_ = muelle(tramo(u, .08, .34), 2, 6) * (1 - vaiven(tramo(u, .70, .92)))
    p.translate(x, y)
    p.rotate(giro)
    an, al = z.ancho * k, z.alto * k
    for i in range(9):
        q = tramo(u, .12 + .02 * (i % 4), .74)
        if 0 < q < 1:
            g = -math.pi * (.15 + .7 * suelto(i, azar))
            d = an * (.9 + 1.0 * suelto(i, azar + 3)) * sale(q)
            suelta(p, ('bola', 'tri', 'cruz', 'ficha')[i % 4], math.cos(g) * d, math.sin(g) * d + an * 1.2 * q * q, an * .30 * math.sin(math.pi * q) ** .4, (MANGO, CIAN, AZUL, MORADO, BLANCO)[i % 5], 220 * q)
    for lado in (-1, 1):
        p.save()
        p.translate(lado * an * .42 * abre_, -al * .2 * abre_)
        p.rotate(lado * 24 * abre_)
        p.setClipRect(QRectF(0 if lado > 0 else -an, -al * 2, an, al * 4))
        p.scale(k, k)
        p.drawPixmap(QPointF(-z.ancho / 2, -z.alto / 2), z.pm)
        p.restore()


def _g_rizo(s, p, z, e, u, azar):
    """El rizo se encoge y se estira como una oruga: avanza y vuelve."""
    x, y, giro, k, op = e
    v = math.sin(math.pi * u)
    paso_ = math.sin(u * math.pi * 6)
    _pm(p, z, x + z.ancho * k * .9 * math.sin(math.tau * u) * v, y - 6 * k * abs(paso_) * v, k, giro + 10 * paso_ * v, 1 + .34 * paso_ * v, 1 - .26 * paso_ * v)


GESTOS = {'sello': [(2.8, _g_sello)], 'aa': [(1.9, _g_vuelta)], 'onda': [(2.6, _g_onda)], 'tri': [(1.9, _g_brincos)], 'bola_grande': [(2.0, _g_brincos)], 'bola': [(1.7, _g_brincos)],
          'rizo': [(2.2, _g_rizo)], 'capsula': [(2.0, _g_capsula)], 'capsula2': [(2.0, _g_capsula)]}


def _p_salto(s, p, r, u, k, azar):
    """Una bola aparece, salta de ficha en ficha hundiéndolas y se zambulle."""
    n = 4
    paso_, suelo = r.width() / n, r.bottom() - 20 * k
    d = 42 * k
    for i in range(n):
        q = muelle(tramo(u, .02 + i * .05, .30 + i * .05)) * (1 - entra(tramo(u, .84 + i * .02, .94 + i * .02)))
        pisa = math.exp(-13 * max(0.0, u - (.26 + i * .17))) * math.cos((u - (.26 + i * .17)) * 46) if u > .26 + i * .17 else 0.0
        if q > .01:
            suelta(p, 'ficha', r.x() + paso_ * (i + .5), suelo - (24 - 15 * pisa) * k * q, 56 * k * q, (AZUL, BLANCO, MORADO, CIAN)[(i + azar) % 4], 0, .13, 1 + .1 * pisa, 1 - .16 * pisa, dentro=('play', 'onda', 'sub', 'play')[i])
    v = (u - .26) / .17
    if u < .26:
        q = tramo(u, .10, .26)
        x, y = r.x() + paso_ * .5, suelo - 58 * k - d / 2 - 90 * k * (1 - entra(q))
        lado = d * muelle(tramo(u, .08, .22))
    else:
        i = min(n, int(v))
        q = v - int(v)
        x, y = r.x() + paso_ * (min(i, n - 1) + .5 + (q if i < n - 1 else .42 * min(1.0, v - n + 1))), suelo - 58 * k - d / 2 - 66 * k * _parabola(q if i < n else 0)
        lado = d * (1 - entra(tramo(u, .84, .94)))
    if lado > 1:
        suelta(p, 'bola', x, y, lado, NARANJA)


PASAN = [('salto', 3.6, lambda w, h, k: 330 * k, lambda w, h, k: 190 * k, _p_salto), ('saltito', 3.2, lambda w, h, k: 210 * k, lambda w, h, k: 150 * k, lambda s, p, r, u, k, azar: _p_salto(s, p, r, u, k * 0.64, azar))]


# ---------------------------------------------------------------- un archivo encima: el GO tiene hambre
def _archivo(p, x, y, lado, tipo, ext, giro=0.0):
    c = {'video': AZUL, 'audio': BLANCO, 'texto': MORADO, 'no': SANGRE}[tipo]
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150, lado / 150)
    f = canteada(p, QRectF(-75, -50, 150, 108), 24, c, CANTO.get(c, SANGRE_CANTO), 10)
    tinta = QColor(TINTA if c == BLANCO else BLANCO)
    p.setBrush(tinta)
    dibujo_de(p, tipo, 0, -1, 50, tinta)
    p.setPen(NADA)
    if c != BLANCO:
        destello(p, f, 24, color(BLANCO, .75), 4, 9)
    if ext:
        from qt_kit import fuente
        q = canteada(p, QRectF(16, 34, 74, 34), 12, MANGO, CANTO[MANGO], 5)
        p.setPen(QColor(TINTA))
        p.setFont(fuente(17, peso='extra'))
        p.drawText(q, int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    mal = tipo == 'no'
    lejos = math.hypot(max(c.x() - r.x(), r.right() - c.x()), max(c.y() - r.y(), r.bottom() - c.y()))
    q = vaiven(k)
    fondo, gajo = (TINTA, '#252C52') if mal else (AZUL, '#2F67E9')
    p.setPen(NADA)
    if q < .985:                                            # el color entra como una mancha redonda desde la boca
        m = QPainterPath()
        m.addEllipse(c, lejos * q, lejos * q)
        p.setClipPath(m)
    p.fillRect(r, QColor(fondo))
    for i in range(12):                                     # el sol del GO, girando
        a, b = math.radians(t * 9 + i * 30), math.radians(t * 9 + i * 30 + 15)
        liso(p, [c, c + QPointF(math.cos(a), math.sin(a)) * lejos * 1.2, c + QPointF(math.cos(b), math.sin(b)) * lejos * 1.2], gajo)
    p.setClipping(False)
    v = 0.0 if u is None else u
    traga = tramo(v, .52, .70)
    masca = math.sin(tramo(v, .70, 1) * math.pi * 3) * (1 - tramo(v, .70, 1)) if u is not None else 0.0
    R = radio * muelle(min(1.0, k * 1.05), 1.6, 6) * (1 + .05 * cerca)
    if R < 4:
        return
    niega = R * .05 * math.sin(t * 17) * cerca if mal else 0.0
    x, y = c.x() + niega, c.y() + R * .02 * math.sin(t * 2.4)
    abre_ = 0.0 if mal else lim(.16 + .84 * cerca) * (1 - traga)
    sx, sy = 1 + .10 * traga * (1 - tramo(v, .70, 1)) + .07 * masca, 1 - .10 * traga * (1 - tramo(v, .70, 1)) - .07 * masca + .05 * abre_
    _sombra(p, c.x(), c.y() + R * 1.32, R * 1.05, .28)
    domo(p, x, y + R * .10, R * 2.34, BLANCO, '#A5B3E8', R * .15, brillo=False)
    p.save()
    p.translate(x, y)
    p.scale(sx, sy)
    domo(p, 0, 0, R * 2.0, SANGRE if mal else ROJO, SANGRE_CANTO if mal else ROJO_CANTO, R * .15, brillo=False)
    destello(p, QRectF(-R, -R, 2 * R, 2 * R), R, '#FFC2AE', R * .055, R * .13)
    # la boca
    p.setPen(NADA)
    if mal:
        p.setBrush(SIN)
        p.setPen(QPen(QColor(TINTA), R * .10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        m = QPainterPath(QPointF(-R * .40, R * .40))
        for i in range(1, 6):
            m.lineTo(-R * .40 + i * R * .16, R * (.40 - (.10 if i % 2 else 0)))
        p.drawPath(m)
    elif abre_ > .02:
        an, al = R * (.40 + .24 * abre_), R * (.10 + .44 * abre_)
        m = QPainterPath()
        m.addRoundedRect(QRectF(-an, R * .10, 2 * an, 2 * al * .86), an * .72, min(al * .80, an * .72))
        p.setBrush(QColor(TINTA))
        p.drawPath(m)
        p.save()
        p.setClipPath(m, Qt.ClipOperation.IntersectClip)
        p.setBrush(QColor('#FF6FA8'))                      # la lengua sale a recibirlo
        p.drawEllipse(QPointF(0, R * .10 + al * 1.72 + R * .03 * math.sin(t * 5)), an * .62, al * .62)
        p.setBrush(QColor(BLANCO))
        p.drawRoundedRect(QRectF(-an * .74, R * .04, an * 1.48, R * .06 + al * .24), R * .05, R * .05)
        p.restore()
    else:
        p.setBrush(SIN)
        p.setPen(QPen(QColor(TINTA), R * .09, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(-R * .42, R * .02, R * .84, R * .50), 200 * 16, 140 * 16)
    # los ojos siguen al archivo
    p.setPen(NADA)
    dx, dy = pos.x() - x, pos.y() - y
    d = max(1.0, math.hypot(dx, dy))
    m = min(1.0, d / R)
    cierra = .14 if traga > .2 and v < .92 else .30 if mal else 1.0 if (t * .37) % 1 > .04 else .14
    for lado in (-1, 1):
        o = QPointF(lado * R * .30, -R * .30)
        p.setBrush(QColor(BLANCO))
        p.drawEllipse(o, R * .20, R * .235 * cierra)
        if cierra > .2:
            w = o + QPointF(dx / d * R * .085 * m, dy / d * R * .10 * m * cierra)
            p.setBrush(QColor(TINTA))
            p.drawEllipse(w, R * .105, R * .125 * min(1, cierra * 1.6))
            p.setBrush(QColor(BLANCO))
            p.drawEllipse(w + QPointF(R * .035, -R * .045 * cierra), R * .032, R * .032 * cierra)
        if mal:
            p.setPen(QPen(QColor(TINTA), R * .07, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(o + QPointF(lado * R * .20, -R * .26), o + QPointF(-lado * R * .16, -R * .13))
            p.setPen(NADA)
    p.restore()
    boca = QPointF(x, y + R * .42)
    if u is None and not mal:                               # migas que van del archivo a la boca
        for i in range(8):
            q = (t * .85 + i / 8) % 1.0
            g = QPointF(pos.x() + (boca.x() - pos.x()) * vaiven(q), pos.y() + (boca.y() - pos.y()) * vaiven(q) - 46 * _parabola(q) * (1 if i % 2 else -.6))
            suelta(p, ('bola', 'tri', 'cruz', 'ficha')[i % 4], g.x(), g.y(), 26 * math.sin(math.pi * q) * k, (MANGO, CIAN, BLANCO, MORADO)[i % 4], t * 90 + i * 40)
    if u is None:
        _archivo(p, pos.x(), pos.y() - 26 * k, 168 * muelle(k) * (1 - .10 * cerca), tipo, ext, 5 * math.sin(t * 3.1) + (0 if not mal else 4 * math.sin(t * 17) * cerca))
    elif v < .60:
        q = entra(tramo(v, 0, .58) * .5 + .5 * tramo(v, 0, .58) ** .5)
        _archivo(p, pos.x() + (boca.x() - pos.x()) * q, pos.y() - 26 + (boca.y() - pos.y() + 26) * q - 70 * _parabola(q), 151 * (1 - .72 * q), tipo, ext, 200 * q * (1 if pos.x() < c.x() else -1))
    if traga > 0:
        for i in range(14):
            q = tramo(v, .56 + .01 * (i % 5), 1.0)
            g = i * 2.399
            a = QPointF(math.cos(g), math.sin(g)) * R * (1.0 + .9 * sale(q) * (.7 + .5 * suelto(i)))
            suelta(p, ('ficha', 'bola', 'tri', 'cruz', 'medio')[i % 5], c.x() + a.x(), c.y() + a.y() + R * .5 * q * q, R * .24 * math.sin(math.pi * min(1, q * 1.02)) ** .5 if q < 1 else 0, (MANGO, CIAN, BLANCO, MORADO, NARANJA)[i % 5], 300 * q)


# ---------------------------------------------------------------- las miniescenas: todo se estampa
def escena(s, p, r, clave, u, t, v=None):
    """El sello cae y estampa el dibujo en una pegatina; si es malo, rebota y se va dando tumbos."""
    mal = clave in MALAS
    k = min(r.width(), r.height()) / 200.0
    cx, cy = r.center().x(), r.center().y() + 14 * k
    sale_ = entra(tramo(u, .84, 1))
    d = 132 * k * muelle(tramo(u, 0, .17), 1.8, 6) * (1 - sale_)
    if d < 1:
        return
    pega = tramo(u, .19, .25)                               # el instante en que el sello toca
    plof = math.exp(-20 * max(0.0, u - .25)) * math.cos((u - .25) * 60) * .16 * (u > .25)
    cara, gajo, canto = (SANGRE, '#CB1E49', SANGRE_CANTO) if mal else (AZUL, '#3B6FEB', CANTO[AZUL]) if clave != 'aviso' else (MORADO, '#9340D4', CANTO[MORADO])
    p.save()
    p.translate(cx, cy + d * .5 * plof)
    p.rotate(26 * sale_ + (3.2 * math.sin(t * 34) * math.exp(-9 * max(0.0, u - .25)) if mal and u > .25 else 0))
    p.scale(1 + plof, 1 - plof)
    domo(p, 0, 0, d, BLANCO, '#A5B3E8', d * .085, brillo=False)
    q = d * .84
    p.setPen(NADA)
    p.setBrush(QColor(cara))
    p.drawEllipse(QPointF(0, 0), q / 2, q / 2)
    m = QPainterPath()
    m.addEllipse(QPointF(0, 0), q / 2 - .5, q / 2 - .5)
    p.save()
    p.setClipPath(m, Qt.ClipOperation.IntersectClip)
    p.setBrush(QColor(gajo))
    for i in range(9):
        a, b = math.radians(t * 14 + i * 40), math.radians(t * 14 + i * 40 + 20)
        p.drawConvexPolygon([QPointF(0, 0), QPointF(math.cos(a), math.sin(a)) * q, QPointF(math.cos(b), math.sin(b)) * q])
    p.restore()
    if v is not None:                                       # lo que lleva bajado: el filo se llena de mango
        p.setBrush(SIN)
        p.setPen(QPen(QColor(MANGO), d * .075, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(-d * .46, -d * .46, d * .92, d * .92), 90 * 16, -round(max(.004, min(1, v)) * 360 * 16))
        p.setPen(NADA)
    if u >= .25:                                            # el dibujo: cara blanca y su canto
        x = y = giro = 0.0
        vive = max(0.0, t)
        if clave == 'descarga':
            q = (vive * .9) % 1.0
            y = -d * .07 * _parabola(min(1, q * 1.6)) if q < .62 else 0.0
        elif clave == 'actualizacion':
            q = vive * .8
            giro = 180 * (int(q) + muelle(q % 1.0, 1.6, 7))
        elif clave == 'activada':
            giro = -38 * muelle(tramo(u, .34, .54), 2, 6)
        elif clave == 'sin_conexion':
            x = d * .03 * math.sin(vive * 21) * (int(vive * 1.3) % 2 == 0)
        elif clave == 'pregunta':
            giro = 11 * math.sin(vive * 2.6)
        elif clave == 'aviso':
            y = -d * .07 * abs(math.sin(vive * 4.4)) * (int(vive * .7) % 2 == 0)
        else:
            y = -d * .05 * _parabola(tramo((vive * .55) % 1.0, 0, .3))
        lado = d * .56 * (1 + .25 * math.exp(-16 * (u - .25)) if u > .25 else 1.25)
        p.setBrush(QColor(canto))
        p.drawPath(en(clave, x, y + d * .035, lado, giro))
        p.setBrush(QColor(BLANCO))
        p.drawPath(en(clave, x, y - d * .012, lado, giro))
    p.restore()
    # el sello
    base = cy + d * .10
    if u < .25:
        q = tramo(u, .05, .25)
        sello(p, cx, base - 150 * k * (1 - entra(q)) - 6 * k, k * .92 * muelle(tramo(u, .03, .16)), -14 * (1 - sale(q)))
    elif u < .62:
        q = tramo(u, .29, .58)
        if mal:                                             # rebota y se va rodando
            sello(p, cx + 120 * k * q, base - 6 * k - 96 * k * _parabola(min(1, q * .92)) + 60 * k * q * q, k * .92 * (1 - entra(tramo(q, .55, 1))), 250 * q, 1 - .2 * math.exp(-30 * (u - .25)))
        else:
            sello(p, cx, base - 6 * k - 170 * k * entra(q), k * .92 * (1 - entra(tramo(q, .4, 1))), 16 * q, 1 - .22 * math.exp(-34 * (u - .25)))
    q = tramo(u, .25, .66)
    if 0 < q < 1:
        for i in range(10):
            g = i * 2.399 + (0 if mal else .4)
            a = d * (.52 + (.22 + .16 * suelto(i, 2)) * sale(q))
            suelta(p, ('tri', 'cruz')[i % 2] if mal else ('ficha', 'bola', 'tri', 'cruz', 'medio')[i % 5], cx + math.cos(g) * a, cy + math.sin(g) * a + 34 * k * q * q, 22 * k * math.sin(math.pi * q) ** .5,
                   (TINTA, SANGRE)[i % 2] if mal else (MANGO, CIAN, NARANJA, MORADO, BLANCO)[i % 5], 190 * q)


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """El menú cae de su botón y rebota sobre su canto."""
    k = muelle(min(1.0, u * 1.05), 1.7, 6.5) if u < 1 else 1.0
    p.setOpacity(p.opacity() * min(1.0, u * 6))
    p.translate(r.center().x(), r.y())
    p.scale(1 + .10 * (1 - k), max(.05, k))
    p.translate(-r.center().x(), -r.y())


def fila(s, i, n, u):
    q = tramo(u, .12 + .045 * min(i, 9), .62 + .045 * min(i, 9))
    b = muelle(q, 1.9, 6) if q < 1 else 1.0
    return 0.0, -30.0 * (1 - b), min(1.0, q * 5), (5.0 if i % 2 else -5.0) * (1 - b)


def una_cifra(s, p, r, a, b, u, i, tinta):
    """La vieja salta y se cae de lado; la nueva entra botando desde arriba."""
    c, h = r.center(), r.height()
    al = int(Qt.AlignmentFlag.AlignCenter)
    p.setPen(QColor(tinta))
    for t_, vieja in ((a, True), (b, False)):
        q = tramo(u, 0, .55) if vieja else muelle(tramo(u, .22, 1), 2, 6)
        p.save()
        p.translate(c.x() + (h * .35 * q if vieja else 0), c.y() + (-h * .8 * _parabola(q * .75) + h * 1.1 * q * q if vieja else -h * 1.05 * (1 - q)))
        p.rotate(70 * q if vieja else 0)
        p.setOpacity(p.opacity() * (1 - q if vieja else min(1.0, u * 3)))
        p.drawText(QRectF(-r.width(), -h / 2, 2 * r.width(), h), al, t_)
        p.restore()


def chispa(s, p, c, u, tam, azar=0):
    """Salta una pieza del cajón, da una voltereta y cae."""
    for i in range(3):
        q = tramo(u, .05 * i, 1)
        if not 0 < q < 1:
            continue
        x = c.x() + tam * (1.1 * (suelto(i, azar) - .5) + (i - 1) * .55) * sale(q)
        y = c.y() - tam * (1.0 + .5 * suelto(i, azar + 5)) * _parabola(q * .62) + tam * .5 * q * q
        suelta(p, ('ficha', 'bola', 'tri', 'cruz', 'medio')[(i + azar) % 5], x, y, tam * .42 * math.sin(math.pi * q) ** .45, (NARANJA, AZUL, CIAN, MORADO, MANGO)[(i * 2 + azar) % 5], 260 * q * (1 if i % 2 else -1))


def tope(s, p, r, f, abajo):
    """Unas teclas asoman por el borde y empujan de vuelta."""
    n = max(3, int(r.width() / 74))
    an = r.width() / n
    for i in range(n):
        h = r.height() * f * (.45 + .55 * abs(math.sin(i * 1.9 + 1)))
        c = (AZUL, CIAN, MORADO, NARANJA, MANGO)[i % 5]
        y = r.bottom() - h if abajo else r.y() - 26
        if h > 1.5:
            canteada(p, QRectF(r.x() + i * an + 3, y, an - 6, h + 26), 11, c, CANTO[c], 6)
