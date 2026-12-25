# CineCaptions · By Cinema Productions
# 1_codigo/pieles/fabrica_vivo.py — v6.14: «Fábrica de palabras», lo vivo: goma que se infla, se achucha, se escapa pedorreando y revienta. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QRadialGradient

from pieles.base import color, guarda_imagenes, mezcla
from pieles.fabrica_globos import BLANCO, MENTA, ROSA, SIN, SOL, TINTA, TOMATE, circulo, destello, gajos, infla, luces, pastilla
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, entra, parabola, pm, sale, suave, suelto, telon, tramo

VIOLETA, CELESTE, MARINO = '#6A35FF', '#3FA2FF', '#1C2CA8'
FISICA = {'pieza': {'muelle': 0.72, 'freno': 0.42, 'bota': 0.92, 'peso': 0.18}, 'casilla': (420.0, 11.0), 'interruptor': (330.0, 13.0), 'boton': (400.0, 12.0)}


@guarda_imagenes(40)
def _goma(forma, lado, cara, dpr, tonos=None, giro=0):
    """Una pieza hinchada, centrada en su imagen: 'bola', 'aro', 'cojin' o un dibujo de vida.glifo. Hincharla cuesta; luego solo se estira y se achucha."""
    m = math.ceil(lado * .72)
    im = QImage(round(2 * m * dpr), round(2 * m * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    q.translate(m, m)
    if forma == 'bola':
        s = circulo(0, 0, lado / 2)
        infla(q, s, cara, lado * .30, (lambda z: gajos(z, 0, 0, lado / 2, giro, tonos)) if tonos else None)
        destello(q, -lado * .30, -lado * .29, lado * .15, lado * .075, .95, -34)
    elif forma == 'aro':
        s = circulo(0, 0, lado / 2)
        s.addEllipse(QPointF(0, 0), lado * .26, lado * .26)
        gajos(q, 0, 0, lado / 2, giro, tonos, lado * .26, 10)
        luces(q, s, lado * .14, 0, 0, lado / 2)
    elif forma == 'cojin':
        infla(q, pastilla(QRectF(-lado / 2, -lado * .34, lado, lado * .68), lado * .20), cara, lado * .13)
        destello(q, -lado * .38, -lado * .235, lado * .20, lado * .040)
    else:
        infla(q, en(forma, 0, 0, lado), cara, lado * .085)
    q.end()
    return im


def pon(p, x, y, forma, lado, cara, giro=0.0, sx=1.0, sy=1.0, base=0, tonos=None, gira=0):
    if lado < 1.5 or sx < .02 or sy < .02:
        return
    b = round(base or lado)
    im = _goma(forma, b, cara, round(p.device().devicePixelRatioF(), 2), tonos, gira)
    m = im.width() / im.devicePixelRatio() / 2
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / b * sx, lado / b * sy)
    p.drawImage(QPointF(-m, -m), im)
    p.restore()


def _sombra(p, x, y, an, a=.26):
    g = QRadialGradient(QPointF(0, 0), an)
    g.setColorAt(0, color('#050A3A', a))
    g.setColorAt(1, color('#050A3A', 0))
    p.save()
    p.translate(x, y)
    p.scale(1, .22)
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(QPointF(0, 0), an, an)
    p.restore()


def _jirones(p, c, R, q, tonos, n=14, azar=0):
    """Lo que queda de un globo al reventar."""
    p.setPen(NADA)
    for i in range(n):
        a, d = i * 2.399 + azar, R * (.4 + 1.9 * sale(q) * (.55 + .6 * suelto(i, azar)))
        w = R * (.16 + .16 * suelto(i, azar + 4)) * (1 - q) ** .6
        p.save()
        p.translate(c.x() + math.cos(a) * d, c.y() + math.sin(a) * d + R * 1.3 * q * q)
        p.rotate(300 * q * (1 if i % 2 else -1) + i * 50)
        s = QPainterPath(QPointF(-w, 0))
        s.cubicTo(QPointF(-w * .5, -w * 1.1), QPointF(w * .4, -w * .7), QPointF(w, -w * .1))
        s.cubicTo(QPointF(w * .4, w * .1), QPointF(w * .1, w * .9), QPointF(-w, 0))
        p.setBrush(QColor(tonos[i % len(tonos)]))
        p.drawPath(s)
        p.restore()


# ---------------------------------------------------------------- las letras y las bolas del fondo
def _g_hincha(s, p, z, e, u, azar):
    """Alguien le da a la bomba: tres soplidos, cada uno la deja más gorda, y se desinfla de golpe temblando."""
    x, y, giro, k, op = e
    gordo = 0.0
    for i in range(3):
        gordo += .13 * bota(tramo(u, .06 + .15 * i, .26 + .15 * i), 3, 5)
    suelta_ = tramo(u, .60, 1)
    if suelta_ > 0:
        gordo = .39 * math.exp(-7 * suelta_) * math.cos(suelta_ * 34) * (1 - suelta_)
    pm(p, z, x, y - z.alto * k * gordo * .35, k * (1 + gordo), giro + 8 * math.sin(u * 40) * max(0.0, gordo), 1 + .10 * math.sin(u * 48) * max(0, gordo), 1 - .10 * math.sin(u * 48) * max(0, gordo))


def _g_bota(s, p, z, e, u, azar):
    """Rebota como una pelota de playa: se aplasta mucho en el suelo y sale disparada."""
    x, y, giro, k, op = e
    d = z.alto * k
    alto, plof = 0.0, 0.0
    for a, b, h in ((.08, .42, 1.5), (.42, .68, .9), (.68, .86, .42), (.86, .98, .14)):
        if a <= u < b:
            alto = h * parabola((u - a) / (b - a))
    for a, f in ((.08, .20), (.42, .42), (.68, .28), (.86, .16), (.98, .06)):
        plof += f * math.exp(-((u - a) / .028) ** 2)
    _sombra(p, x, y + d * .56, d * .5 * (1 - .28 * min(1.4, alto)), .30 * min(1, 14 * u, 14 * (1 - u)))
    pm(p, z, x, y - d * alto + d * .30 * plof, k, giro * (1 - min(1, alto)) + 360 * suave(tramo(u, .08, .68)) * (1 if azar % 2 else -1) * (z.nombre == 'bola'), 1 + .7 * plof, 1 - plof)


GESTOS = {'letra': [(2.6, _g_hincha), (2.4, _g_bota)], 'bola': [(2.4, _g_bota)]}


def _p_globo(s, p, r, u, k, azar):
    """Un globo se infla desde la nada, sube bamboleándose con su cordel… y revienta en confeti."""
    tono = ((TOMATE, '#FF8A5C'), (ROSA, '#FFC2DC'), (SOL, '#FFF0A0'), (MENTA, '#8FF0CC'))[azar % 4]
    q = tramo(u, .0, .80)
    crece = 0.0
    for i in range(3):
        crece += .335 * bota(tramo(q, .02 + .12 * i, .20 + .12 * i), 2.6, 5)
    sube = suave(tramo(q, .42, 1))
    lado = 66 * k * min(1.08, crece)
    x = r.center().x() + 20 * k * math.sin(q * 11) * sube
    y = r.bottom() - 52 * k - (r.height() - 118 * k) * sube
    if u < .80:
        hilo = QPainterPath(QPointF(x, y + lado * .60))
        for i in range(1, 9):
            hilo.lineTo(x + 6 * k * math.sin(i * 1.1 - q * 26) * (i / 8), y + lado * .60 + i * 6.5 * k * min(1, crece))
        p.setBrush(SIN)
        p.setPen(QPen(color(BLANCO, .9), 1.8 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPath(hilo)
        p.setPen(NADA)
        p.setBrush(mezcla(tono[0], TINTA, .22))
        p.drawPolygon([QPointF(x - lado * .10, y + lado * .66), QPointF(x + lado * .10, y + lado * .66), QPointF(x, y + lado * .52)])
        pon(p, x, y, 'bola', lado, tono[0], 6 * math.sin(q * 11), 1.0, 1.14, round(66 * k))
    else:
        w = tramo(u, .80, 1)
        c = QPointF(r.center().x() + 20 * k * math.sin(11), r.bottom() - 52 * k - (r.height() - 118 * k))
        _jirones(p, c, 34 * k, w, (tono[0], tono[1], BLANCO), 12, azar)


PASAN = [('globo', 4.4, lambda w, h, k: 170 * k, lambda w, h, k: 330 * k, _p_globo), ('globito', 3.8, lambda w, h, k: 150 * k, lambda w, h, k: 220 * k, _p_globo)]


# ---------------------------------------------------------------- un archivo encima: el flotador se lo traga
def _cojin(p, x, y, lado, tipo, ext, giro=0.0, sx=1.0, sy=1.0, base=164):
    c = {'video': TOMATE, 'audio': MENTA, 'texto': SOL, 'no': '#5B6390'}[tipo]
    pon(p, x, y, 'cojin', lado, c, giro, sx, sy, base)
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150 * sx, lado / 150 * sy)
    t = QColor(TINTA if c == SOL else BLANCO)
    p.setPen(NADA)
    p.setBrush(t)
    dibujo_de(p, tipo, 0, 2, 44, t)
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        p.setBrush(QColor(BLANCO))
        p.drawRoundedRect(QRectF(20, 30, 62, 27), 13.5, 13.5)
        p.setPen(QColor(TINTA))
        p.setFont(fuente(16, peso='extra'))
        p.drawText(QRectF(20, 30, 62, 27), int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _pared(p, r, x, y, mal):
    """El estudio: color liso con lunares cada vez más grandes hacia fuera."""
    a, b = ('#3557F2', '#4467FF') if not mal else ('#3A3F63', '#454B72')
    p.fillRect(r, QColor(a))
    g = QRadialGradient(QPointF(x, y), max(r.width(), r.height()) * .55)
    g.setColorAt(0, color('#FFFFFF', .20))
    g.setColorAt(1, color('#FFFFFF', 0))
    p.fillRect(r, g)
    p.setPen(NADA)
    p.setBrush(QColor(b))
    L = math.hypot(r.width(), r.height()) / 2
    for j in range(1, 13):
        d = L * (j / 12) ** 1.35 * 1.1 + 60
        m = max(8, int(9 + j * 2.2))
        for i in range(m):
            w = math.tau * (i + .5 * (j % 2)) / m
            p.drawEllipse(QPointF(x + math.cos(w) * d, y + math.sin(w) * d), 3 + 1.9 * j, 3 + 1.9 * j)


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """Un flotador enorme gira en medio: se ensancha al acercarle el archivo, se lo traga, se le hincha la barriga y lo eructa en pelotas. Si no sirve, se desinfla."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    q0 = suave(k)
    if k > .985:
        telon(p, r, _pared, round(c.x()), round(c.y()), mal)
    else:                                                   # la página se tapa con goterones que se inflan
        m = QPainterPath()
        m.setFillRule(Qt.FillRule.WindingFill)
        L = math.hypot(r.width(), r.height()) / 2
        for i in range(9):
            a = i * math.tau / 8
            q = bota(tramo(k, .03 * i, .72 + .03 * i), 1.6, 6)
            o = c if i == 8 else c + QPointF(math.cos(a), math.sin(a)) * L * .72
            m.addEllipse(o, L * .62 * q, L * .62 * q)
        p.save()
        p.setClipPath(m)
        telon(p, r, _pared, round(c.x()), round(c.y()), mal)
        p.restore()
    R = radio * 1.22 * bota(k, 1.8, 5) if k < 1 else radio * 1.22
    if R < 4:
        return
    traga = tramo(v, .50, .66)
    panza = parabola(tramo(v, .52, .84)) if u is not None else 0.0
    tiembla = math.exp(-6 * max(0.0, v - .80)) * math.sin((v - .80) * 60) * (v > .80)
    base = round(radio * 2.44)
    y = c.y() + 5 * math.sin(t * 2)
    _sombra(p, c.x(), c.y() + R * 1.22, R * 1.0)
    if mal:                                                 # desinflado: se arruga y se cae hacia los lados
        blando = suave(cerca)
        sx, sy = 1 + .16 * blando + .02 * math.sin(t * 8) * blando, 1 - .34 * blando
        pon(p, c.x(), y + R * .32 * blando, 'aro', 2 * R, BLANCO, 5 * math.sin(t * 3) * blando, sx, sy, base, ('#8C93B8', '#B9BFDC'))
        p.setPen(QPen(color('#3A3F63', .55 * blando), R * .03, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(SIN)
        for i in range(7):
            a = i * math.tau / 7 + .3
            o = QPointF(c.x() + math.cos(a) * R * .76 * sx, y + R * .32 * blando + math.sin(a) * R * .76 * sy)
            p.drawArc(QRectF(o.x() - R * .12, o.y() - R * .06, R * .24, R * .14), 20 * 16, 140 * 16)
        for i in range(5):                                  # el aire que se le escapa
            q = (t * 1.5 + i / 5) % 1
            p.setPen(QPen(color(BLANCO, .8 * blando * (1 - q)), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            w = QPointF(c.x() + R * (1.12 + .7 * q), y + R * (.25 - .1 * i * q))
            p.drawLine(w, w + QPointF(R * .14 * (1 - q), -2))
        p.setPen(NADA)
    else:
        abre_ = 1 + .20 * suave(cerca) * (1 - traga) - .16 * panza + .10 * tiembla
        gira = t * (14 + 50 * cerca)
        dentro = R * .52 * abre_
        p.setPen(NADA)                                      # el fondo del agujero
        g = QRadialGradient(QPointF(c.x(), y + R * .08), dentro * 1.05)
        g.setColorAt(0, QColor('#0B1450'))
        g.setColorAt(1, QColor('#1C2CA8'))
        p.setBrush(g)
        p.drawEllipse(QPointF(c.x(), y), dentro * 1.06, dentro * 1.06)
        for i in range(3):                                  # remolino que tira
            q = (t * .9 + i / 3) % 1
            p.setBrush(SIN)
            p.setPen(QPen(color(CELESTE, .7 * math.sin(math.pi * q) * (.4 + .6 * cerca)), 4 * (1 - q) + 1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            w = dentro * (1 - .85 * q)
            p.drawArc(QRectF(c.x() - w, y - w, 2 * w, 2 * w), round((t * 160 + i * 120) * 16) % 5760, 200 * 16)
        p.setPen(NADA)
        pon(p, c.x(), y, 'aro', 2 * R, BLANCO, gira, abre_ * (1 + .05 * math.sin(t * 7) * cerca + .09 * tiembla), abre_ * (1 - .05 * math.sin(t * 7) * cerca - .09 * tiembla), base, (BLANCO, ROSA))
        if panza > .02:                                     # la barriga: el agujero se cierra de lo lleno que está
            pon(p, c.x(), y, 'bola', R * 1.30 * panza, ROSA, 0, 1 + .06 * math.sin(v * 70), 1 - .06 * math.sin(v * 70), round(radio * 1.6))
    if u is None:
        a = math.sin(t * 5)
        _cojin(p, pos.x() + (5 * math.sin(t * 24) * cerca if mal else 0), pos.y() - 26 * k, 164 * q0 * (1 - .10 * cerca * (not mal)), tipo, ext, 4 * math.sin(t * 2.4), 1 + .03 * a, 1 - .03 * a)
    elif v < .56:
        q = tramo(v, 0, .54)
        a = entra(q) ** .8
        x1, y1 = pos.x() + (c.x() - pos.x()) * a, pos.y() - 26 + (y - pos.y() + 26) * a - R * .9 * parabola(a)
        hunde = tramo(q, .8, 1)
        _cojin(p, x1, y1, 146 * (1 - .46 * a), tipo, ext if q < .7 else '', 300 * a * (1 if pos.x() < c.x() else -1), 1 - .3 * hunde, 1 + .25 * hunde)
    if v > .76:                                             # ¡burp!
        q = tramo(v, .76, 1)
        for i in range(11):
            a, d = i * 2.399, R * (.3 + 1.6 * sale(q) * (.6 + .4 * suelto(i)))
            pon(p, c.x() + math.cos(a) * d, y + math.sin(a) * d + R * .9 * q * q, 'bola', R * .24 * math.sin(math.pi * min(1, q * 1.02)) ** .5, (SOL, TOMATE, MENTA, BLANCO, VIOLETA)[i % 5], 200 * q, 1, 1, 48)


# ---------------------------------------------------------------- miniescenas: globos con forma
def escena(s, p, r, clave, u, t, v=None):
    """El dibujo se hincha en tres soplidos dentro de su flotador; al irse se suelta y sale pedorreando. Si va mal, revienta."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    R, fuera = 78 * k, tramo(u, .82, 1)
    crece = bota(tramo(u, 0, .20), 2.0, 5)
    x, y = c.x(), c.y() + 3 * k * math.sin(t * 2.2)
    if fuera > 0:                                           # se escapa en zigzag
        x += 90 * k * math.sin(fuera * 13) * fuera * .5
        y -= 120 * k * entra(fuera)
    esc = crece * (1 - .85 * suave(fuera))
    if esc < .02:
        return
    _sombra(p, c.x(), c.y() + 84 * k, 58 * k * esc, .30 * (1 - fuera))
    tonos = (BLANCO, ROSA) if not mal else ('#8C93B8', '#5B6390')
    if clave == 'aviso':
        tonos = (BLANCO, SOL)
    plof = .07 * math.sin(t * 3.1) if fuera <= 0 else .22 * math.sin(fuera * 60)
    p.setPen(NADA)
    p.setBrush(QColor(MARINO if not mal else '#2B2F52'))
    p.drawEllipse(QPointF(x, y), R * .66 * esc, R * .66 * esc)
    revienta = tramo(u, .46, .62) if mal else 0.0
    pon(p, x, y, 'aro', 2 * R * esc, BLANCO, t * 16, 1 + .4 * plof, 1 - .4 * plof, round(156 * k), tonos)
    if v is not None:                                       # lo bajado: una pelota rueda por el flotador y deja su rastro
        total = max(0.0, min(1.0, v))
        p.setBrush(SIN)
        p.setPen(QPen(QColor(SOL), 9 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        w = R * .76 * esc
        p.drawArc(QRectF(x - w, y - w, 2 * w, 2 * w), 90 * 16, -round(max(.004, total) * 5760))
        a = math.radians(-90 + 360 * total)
        p.setPen(NADA)
        pon(p, x + math.cos(a) * w, y + math.sin(a) * w, 'bola', 27 * k * esc, TOMATE, 360 * total * 3, 1, 1, round(27 * k))
    gordo = 0.0
    for i in range(3):
        gordo += .335 * bota(tramo(u, .14 + .07 * i, .26 + .07 * i), 2.6, 5)
    if gordo < .03:
        return
    giro = dy = 0.0
    sx = sy = 1.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .7) + bota(tramo((t * .7) % 1, 0, .8), 2, 5))
    elif clave == 'activada':
        giro = -36 * bota(tramo(u, .46, .66), 2.6, 5)
    elif clave == 'descarga':
        q = (t * 1.05) % 1
        dy = -14 * k * parabola(min(1, q * 1.5))
        ap = .24 * math.exp(-((q - .69) / .05) ** 2)
        sx, sy = 1 + ap, 1 - ap
    else:
        sx, sy = 1 + .05 * math.sin(t * 4), 1 - .05 * math.sin(t * 4)
    lado, tono = 84 * k * gordo * (1 - .7 * fuera), (SOL if clave != 'aviso' else TOMATE) if not mal else '#C7CCE8'
    if revienta <= 0:
        gordo_ = 1 + (.28 * tramo(u, .38, .46) if mal else 0)
        pon(p, x + (1.6 * k * math.sin(t * 70) * tramo(u, .36, .46) if mal else 0), y + dy, clave, lado * gordo_, tono, giro, sx, sy, round(84 * k))
    else:                                                   # ¡pum! y lo que queda, arrugado en el fondo
        if revienta < 1:
            _jirones(p, QPointF(x, y), 40 * k, revienta, (tono, BLANCO, '#8C93B8'), 14)
            p.setPen(QPen(color(BLANCO, 1 - revienta), 3.4 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for i in range(9):
                a = i * math.tau / 9
                d = QPointF(math.cos(a), math.sin(a)) * R
                p.drawLine(c + d * (.35 + .5 * sale(revienta)), c + d * (.45 + .62 * sale(revienta)))
            p.setPen(NADA)
        q = bota(tramo(u, .50, .66), 2, 6) * (1 - fuera)
        p.setBrush(color(tono, .95 * min(1, q)))
        p.drawPath(en(clave, x, y + 8 * k * abs(math.sin(t * 2)) * .3, 62 * k * q, 7 * math.sin(t * 2.3), 1.0, .80))


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """El menú se infla: pasa de largo, tiembla y se asienta."""
    q = bota(min(1.0, u), 2.6, 6)
    a = QPointF(r.center().x(), r.y() + r.height() * .25)
    p.translate(a)
    p.scale(max(.02, q * (1 + .10 * math.sin(u * 22) * (1 - u))), max(.02, q * (1 - .10 * math.sin(u * 22) * (1 - u))))
    p.translate(-a)


def fila(s, i, n, u):
    q = tramo(u, .16 + .05 * min(i, 9), .74 + .05 * min(i, 9))
    b = bota(q, 2.6, 5.5) if q < 1 else 1.0
    return 0.0, 20.0 * (1 - b), min(1.0, q * 4), 7.0 * (1 - b) * (1 if i % 2 else -1)


def una_cifra(s, p, r, a, b, u, i, tinta):
    """La vieja se aplasta contra el suelo; la nueva se hincha desde abajo, pasándose."""
    al, c, h = int(Qt.AlignmentFlag.AlignCenter), r.center(), r.height()
    p.setPen(QColor(tinta))
    q1, q2 = 1 - entra(tramo(u, 0, .34)), bota(tramo(u, .28, 1), 2.4, 5.5)
    for txt, q in ((a, q1), (b, q2)):
        if q < .04 or (txt == a and u > .34):
            continue
        p.save()
        p.translate(c.x(), c.y() + h * .32)
        p.scale(1 + .5 * (1 - min(1, q)) - .3 * max(0, q - 1), q)
        p.drawText(QRectF(-2 * r.width(), -h * .82, 4 * r.width(), h), al, txt)
        p.restore()


def chispa(s, p, c, u, tam, azar=0):
    """Burbujas de chicle: crecen, suben y hacen pop."""
    for i in range(3):
        q = tramo(u, .10 * i, .74 + .10 * i)
        if not 0 < q < 1:
            continue
        x = c.x() + tam * ((i - 1) * .75 + .20 * math.sin(q * 8 + i + azar))
        y = c.y() - tam * 1.25 * sale(q)
        if q < .82:
            pon(p, x, y, 'bola', tam * (.34 + .16 * i % 2) * bota(q * 1.5, 2, 6), (ROSA, SOL, TOMATE, MENTA, VIOLETA)[(i + azar) % 5], 0, 1, 1, 26)
        else:
            w = (q - .82) / .18
            p.setPen(QPen(color((ROSA, SOL, TOMATE, MENTA, VIOLETA)[(i + azar) % 5], 1 - w), 1.6))
            for j in range(6):
                d = QPointF(math.cos(j * math.tau / 6), math.sin(j * math.tau / 6)) * tam * .28
                p.drawLine(QPointF(x, y) + d * (.7 + .5 * w), QPointF(x, y) + d * (1.0 + .7 * w))


def tope(s, p, r, f, abajo):
    """Pelotas que asoman por el borde y se achuchan unas a otras."""
    n = max(4, int(r.width() / 58))
    w = r.width() / n
    for i in range(n):
        h = r.height() * f * (.55 + .45 * suelto(i, 3))
        y = r.bottom() - h + w * .5 if abajo else r.y() + h - w * .5
        pon(p, r.x() + w * (i + .5), y, 'bola', w * 1.02, (ROSA, SOL, TOMATE, MENTA, VIOLETA)[i % 5], i * 40, 1 + .12 * f, 1 - .12 * f, 58)
