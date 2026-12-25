# CineCaptions · By Cinema Productions
# 1_codigo/pieles/helice_vivo.py — v6.14: «Hélice», lo vivo: película que corre, bobinas que giran, cuadros que se clavan en la ventanilla y, si algo va mal, se queman. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient

from pieles.base import color, guarda_imagenes, mezcla
from pieles.helice_dibujo import AMAR, AZUL, BASE, BASE2, CREMA, CUADROS, FILO, LUZ, NARAN, TEJA, TINTA, VERDE, celuloide
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, entra, parabola, pm, sale, suave, suelto, telon, tramo

FISICA = {'pieza': {'muelle': 0.85, 'freno': 0.80, 'bota': 0.46, 'peso': 0.12}, 'casilla': (700.0, 30.0), 'interruptor': (520.0, 34.0), 'boton': (620.0, 34.0)}


def _pelicula(p, r, corre, alto=None, tonos=CUADROS, vertical=False, dibujo=None, borroso=0.0):
    """Un trozo de película en `r` que ha corrido `corre` px: cuadros de color, su raya y las perforaciones a los dos lados. dibujo(i, ventana) pinta dentro de cada cuadro."""
    largo, ancho = (r.height(), r.width()) if vertical else (r.width(), r.height())
    orilla = ancho * .15
    cuadro = alto or ancho * .92
    p.save()
    p.setClipRect(r, Qt.ClipOperation.IntersectClip)
    p.setPen(NADA)
    p.setBrush(QColor(BASE))
    p.drawRect(r)
    n0 = math.floor(-corre / cuadro) - 1
    for i in range(n0, n0 + int(largo / cuadro) + 3):
        a = i * cuadro + corre
        v = QRectF(r.x() + orilla, r.y() + a + cuadro * .05, ancho - 2 * orilla, cuadro * .90) if vertical else QRectF(r.x() + a + cuadro * .05, r.y() + orilla, cuadro * .90, ancho - 2 * orilla)
        p.setBrush(QColor(tonos[i % len(tonos)]))
        p.drawRoundedRect(v, ancho * .05, ancho * .05)
        if borroso > .02:
            p.setBrush(color(BASE, .16 * borroso))
            p.drawRect(v.adjusted(-cuadro * .2, 0, cuadro * .2, 0) if not vertical else v.adjusted(0, -cuadro * .2, 0, cuadro * .2))
        elif dibujo:
            dibujo(i, v)
    p.setPen(NADA)
    p.setBrush(color(LUZ, .92 - .35 * borroso))
    paso, d = cuadro / 4, orilla * .44
    m = corre % paso
    k = int(largo / paso) + 2
    for i in range(-1, k):
        a = i * paso + m + paso * .28
        for b in (orilla * .28, ancho - orilla * .72):
            p.drawRoundedRect(QRectF(r.x() + b, r.y() + a, d, paso * .44) if vertical else QRectF(r.x() + a, r.y() + b, paso * .44, d), 1.6, 1.6)
    p.restore()


@guarda_imagenes(24)
def _bobina(R, dpr, llena):
    """Una bobina de proyector: plato con cinco ventanas y la película enrollada. Trazar sus aros en cada cuadro era lo más caro de la escena."""
    m = math.ceil(R + 3)
    im = QImage(round(2 * m * dpr), round(2 * m * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(m, m)
    p.setPen(NADA)
    p.setBrush(QColor(BASE))
    p.drawEllipse(QPointF(0, 0), R, R)
    p.setPen(QPen(QColor(FILO), max(1.2, R * .035)))
    p.setBrush(QColor(BASE2))
    p.drawEllipse(QPointF(0, 0), R * .97, R * .97)
    p.setPen(QPen(mezcla(BASE2, FILO, .5), max(.6, R * .012)))
    for i in range(4):
        q = R * (.52 + .10 * i) * (.8 + .2 * llena)
        p.drawEllipse(QPointF(0, 0), q, q)
    p.setPen(QPen(QColor(FILO), max(.8, R * .02)))
    for i in range(5):
        p.rotate(72)
        p.setBrush(QColor(BASE))
        p.drawEllipse(QPointF(0, -R * .60), R * .215, R * .215)
        p.setBrush(color(NARAN, .55))
        p.drawEllipse(QPointF(0, -R * .60), R * .10, R * .10)
    p.setBrush(QColor(AMAR))
    p.drawEllipse(QPointF(0, 0), R * .20, R * .20)
    p.setPen(NADA)
    p.setBrush(QColor(TINTA))
    for i in range(3):
        p.rotate(120)
        p.drawRoundedRect(QRectF(-R * .03, -R * .17, R * .06, R * .09), 1, 1)
    p.drawEllipse(QPointF(0, 0), R * .06, R * .06)
    p.end()
    return im


def bobina(p, c, R, giro, llena=1.0):
    if R < 3:
        return
    b = max(4, round(R / 8) * 8)
    im = _bobina(b, round(p.device().devicePixelRatioF(), 2), round(llena * 4) / 4)
    m = im.width() / im.devicePixelRatio() / 2
    p.save()
    p.translate(c)
    p.rotate(giro)
    p.scale(R / b, R / b)
    p.drawImage(QPointF(-m, -m), im)
    p.restore()


def _quema(p, v, q, t=0.0):
    """La película se quema en la ventanilla: un agujero de luz con el borde ámbar y negro que crece a trompicones."""
    if q <= .01:
        return
    p.save()
    m = QPainterPath()
    m.addRoundedRect(v, v.width() * .05, v.width() * .05)
    p.setClipPath(m, Qt.ClipOperation.IntersectClip)
    c, R = QPointF(v.x() + v.width() * .58, v.y() + v.height() * .46), max(v.width(), v.height()) * .74 * q
    for cara, d in (('#3A1606', 1.0), ('#0C0502', .90), ('#7A2C08', .80), (NARAN, .72), (AMAR, .66), (LUZ, .60)):
        f, n = QPainterPath(), 26
        for i in range(n + 1):
            a = i * math.tau / n
            w = R * d * (1 + .13 * math.sin(a * 3 + 1) + .09 * math.sin(a * 7 + 2.2) + .025 * math.sin(a * 5 + t * 9))
            w = QPointF(c.x() + math.cos(a) * w, c.y() + math.sin(a) * w)
            f.lineTo(w) if i else f.moveTo(w)
        p.setPen(NADA)
        p.setBrush(QColor(cara))
        p.drawPath(f)
    p.restore()


# ---------------------------------------------------------------- los trozos de película del fondo
def _g_ondea(s, p, z, e, u, azar):
    """El trozo de película ondea como una cinta a la que le da el aire."""
    x, y, giro, k, op = e
    v = math.sin(math.pi * u) ** .7
    n, d = 14, z.pm.devicePixelRatio()
    p.translate(x, y)
    p.rotate(giro + 10 * math.sin(u * math.tau) * v)
    p.scale(k, k)
    al = z.alto / n
    for i in range(n):
        a = i / n * 5.0 - u * 21
        p.drawPixmap(QRectF(-z.ancho / 2 * (1 + .10 * math.cos(a) * v) + z.ancho * .13 * math.sin(a) * v, -z.alto / 2 + i * al, z.ancho * (1 + .10 * math.cos(a) * v), al + .7), z.pm, QRectF(0, i * al * d, z.ancho * d, al * d))


def _g_salto(s, p, z, e, u, azar):
    """El cuadro salta como cuando la película patina: tres sacudidas y vuelve a encajar."""
    x, y, giro, k, op = e
    dy = 0.0
    for i in range(4):
        a = .10 + .19 * i
        dy += z.alto * k * .34 * (1 - tramo(u, a + .05, a + .17)) * (u >= a) * (u < a + .17) * (.9 ** i) * (1 if i % 2 else -1)
    q = suave(tramo(u, .05, .95))
    pm(p, z, x, y + dy, k, giro + (360 * q if azar % 2 else 0) + dy * .5, 1, 1)


GESTOS = {'tira': [(2.8, _g_ondea), (2.2, _g_salto)], 'cuadro': [(2.0, _g_salto)]}


def _p_bobina(s, p, r, u, k, azar):
    """Una bobina cruza rodando y deja la película tendida; al volver, la recoge."""
    R = 40 * k
    q = suave(tramo(u, .05, .48)) if u < .5 else 1 - suave(tramo(u, .54, .95))
    vis = min(1, u * 10, (1 - u) * 10)
    p.setOpacity(p.opacity() * vis)
    x = r.x() + R * 1.1 + (r.width() - 2.3 * R) * q
    suelo = r.bottom() - 8 * k
    al = 34 * k
    largo = x - r.x() - R * .5
    if largo > 6:
        _pelicula(p, QRectF(r.x() + R * .5, suelo - al, largo, al), 0.0)
    p.setPen(NADA)
    p.setBrush(color('#000000', .30))
    p.drawEllipse(QPointF(x, suelo + 3 * k), R * .9, 4 * k)
    bobina(p, QPointF(x, suelo - R * .98), R * (1.0 - .10 * q), math.degrees((x - r.x()) / R), 1 - .5 * q)


PASAN = [('bobina', 4.6, lambda w, h, k: min(w * .40, 480 * k), lambda w, h, k: 100 * k, _p_bobina), ('bobinita', 3.8, lambda w, h, k: 210 * k, lambda w, h, k: 96 * k, _p_bobina)]


# ---------------------------------------------------------------- un archivo encima: la ventanilla del proyector
def _fotograma(p, x, y, lado, tipo, ext, giro=0.0, quema=0.0, t=0.0):
    c = {'video': AMAR, 'audio': VERDE, 'texto': NARAN, 'no': TEJA}[tipo]
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150, lado / 150)
    f = QRectF(-78, -58, 156, 116)
    p.setPen(NADA)
    p.setBrush(color('#000000', .40))
    p.drawRoundedRect(f.translated(3, 10), 6, 6)
    celuloide(p, f, 6)
    p.setPen(NADA)
    p.setBrush(QColor(LUZ))
    for i in range(6):
        for yy in (-50, 42):
            p.drawRoundedRect(QRectF(-70 + i * 25, yy, 13, 8.5), 2, 2)
    v = QRectF(-66, -36, 132, 72)
    p.setBrush(QColor(c))
    p.drawRoundedRect(v, 7, 7)
    tinta = QColor(LUZ if c in (VERDE, TEJA) else TINTA)
    p.setBrush(tinta)
    dibujo_de(p, tipo, 0, 0, 44, tinta)
    _quema(p, v, quema, t)
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        p.setBrush(QColor(CREMA))
        p.drawRect(QRectF(24, 38, 62, 26))
        p.setPen(QColor(TINTA))
        p.setFont(fuente(19, peso='extra'))
        p.drawText(QRectF(24, 38, 62, 26), int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _cabina(p, r, x, y, R, mal):
    """La cabina a oscuras: el cono de luz de la lámpara y motas de polvo."""
    p.fillRect(r, QColor('#120B06'))
    g = QRadialGradient(QPointF(x, y), max(r.width(), r.height()) * .62)
    for a, c in ((0, '#8A5220' if not mal else '#6E2413'), (.35, '#4A2A12' if not mal else '#3A130B'), (1, '#120B06')):
        g.setColorAt(a, QColor(c))
    p.fillRect(r, g)
    p.setPen(NADA)
    for i in range(7):                                      # haces
        a = i * math.tau / 7 + .25
        L = math.hypot(r.width(), r.height())
        p.setBrush(color(LUZ, .035))
        p.drawPolygon(QPolygonF([QPointF(x, y), QPointF(x + math.cos(a) * L, y + math.sin(a) * L), QPointF(x + math.cos(a + .30) * L, y + math.sin(a + .30) * L)]))
    for i in range(70):
        w = 1 + 2.6 * suelto(i, 3) ** 3
        p.setBrush(color(LUZ, .10 + .30 * suelto(i, 4)))
        p.drawEllipse(QPointF(r.x() + r.width() * suelto(i, 1), r.y() + r.height() * suelto(i, 2)), w, w)


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """El proyector: la película pasa por la ventanilla y el obturador se abre al acercar el archivo; al soltarlo se vuelve un cuadro más y todo echa a correr. Si no sirve, se quema."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    p.save()
    if k < .985:                                            # la cabina se cierra como las cortinillas de una claqueta: por franjas
        m, n = QPainterPath(), 9
        for i in range(n):
            q = suave(tramo(k, .05 * abs(i - 4), .62 + .05 * abs(i - 4)))
            m.addRect(QRectF(r.x() + r.width() * i / n, r.y() if i % 2 else r.bottom() - r.height() * q, r.width() / n + 1, r.height() * q))
        p.setClipPath(m)
    telon(p, r, _cabina, round(c.x()), round(c.y()), round(radio), mal)
    p.restore()
    q0 = bota(k, 1.5, 6) if k < 1 else 1.0
    R = radio * q0
    if R < 4:
        return
    lanza = entra(tramo(v, .56, .80)) if u is not None else 0.0
    if u is None:
        corre = t * 46 * (1 - .75 * cerca) if not mal else 8 * math.sin(t * 23) * cerca
    else:
        corre = 40 + R * 7 * lanza
    al = R * 1.30
    banda = QRectF(r.x() - 6, c.y() - al / 2, r.width() + 12, al)
    cuadro = al * 1.02
    fase = (c.x() - r.x() + 6 - cuadro / 2) % cuadro
    # las bobinas y la película que va de una a otra
    B = R * .92
    xb = min(r.width() * .40, R * 3.0)
    giro = -math.degrees(corre / B)
    p.setPen(NADA)
    p.setBrush(color('#000000', .30))
    p.drawRect(banda.translated(0, R * .10))
    _pelicula(p, banda, fase + corre, cuadro, tuple(mezcla(x, BASE, .52).name() for x in CUADROS), borroso=min(1.0, lanza * 3) * (lanza < 1))
    for lado in (-1, 1):
        o = QPointF(c.x() + lado * xb, c.y() - R * 1.36)
        p.setBrush(color('#000000', .28))
        p.setPen(NADA)
        p.drawEllipse(o + QPointF(0, R * .10), B, B)
        bobina(p, o, B, giro + 20 * lado, .5 + .5 * lado)
    # la ventanilla con su cuenta atrás
    L = R * 1.12
    marco_ = QRectF(c.x() - L, c.y() - L, 2 * L, 2 * L)
    p.setPen(QPen(QColor(FILO), R * .035))
    p.setBrush(QColor(BASE))
    p.drawRoundedRect(marco_, R * .16, R * .16)
    v_ = marco_.adjusted(R * .12, R * .12, -R * .12, -R * .12)
    luz_ = QRadialGradient(c, L * 1.1)
    for a, x in ((0, LUZ), (.6, CREMA), (1, '#D9B878')):
        luz_.setColorAt(a, QColor(x if not mal else mezcla(x, '#7A2C08', .35)))
    p.setPen(NADA)
    p.setBrush(luz_)
    p.drawRoundedRect(v_, R * .10, R * .10)
    p.save()
    m = QPainterPath()
    m.addRoundedRect(v_, R * .10, R * .10)
    p.setClipPath(m, Qt.ClipOperation.IntersectClip)
    vuelta = (t * .55) % 1.0
    p.setBrush(color(TINTA, .16))                           # la aguja que barre
    p.drawPie(QRectF(c.x() - L * 2, c.y() - L * 2, 4 * L, 4 * L), 90 * 16, -round(vuelta * 5760))
    p.setPen(QPen(color(TINTA, .80), R * .028))
    p.drawLine(QPointF(v_.x(), c.y()), QPointF(v_.right(), c.y()))
    p.drawLine(QPointF(c.x(), v_.y()), QPointF(c.x(), v_.bottom()))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for q in (.82, .70):
        p.drawEllipse(c, R * q, R * q)
    a = math.radians(-90 + 360 * vuelta)
    p.drawLine(c, c + QPointF(math.cos(a), math.sin(a)) * L * 1.5)
    p.setPen(NADA)
    # el obturador: dos medias lunas que se abren al acercarlo
    abre_ = 0.0 if mal else suave(cerca) * (1 - suave(tramo(v, .50, .57))) if u is None or v < .60 else 0.0
    corta_ = parabola((v * 16) % 1) if u is not None and .58 < v < .84 else 0.0
    for lado in (-1, 1):
        d = L * (.30 + .72 * max(abre_, corta_))
        q = QPainterPath()
        q.addRect(QRectF(c.x() - L * 1.2, c.y() + lado * d if lado > 0 else c.y() - d - L * 2, L * 2.4, L * 2))
        q = q.subtracted(_luna(c, d * 1.05))
        p.setBrush(color(BASE, .94))
        p.drawPath(q)
    if mal:
        _quema(p, v_, .30 + .62 * cerca + .05 * math.sin(t * 6), t)
    p.restore()
    if u is None:
        _fotograma(p, pos.x() + (4 * math.sin(t * 27) * cerca if mal else 0), pos.y() - 26 * k, 164 * suave(k) * (1 - .10 * cerca * (not mal)), tipo, ext, 3 * math.sin(t * 2.3), .55 * cerca if mal else 0, t)
    elif v < .60:
        q = suave(tramo(v, 0, .46))
        clava = math.exp(-16 * max(0.0, v - .46)) * math.sin((v - .46) * 90) * (v > .46)
        _fotograma(p, pos.x() + (c.x() - pos.x()) * q, pos.y() - 26 + (c.y() - pos.y() + 26) * q - R * .5 * parabola(q) + 5 * clava, 146 + (R * 1.9 - 146) * q, tipo, ext if q < .8 else '', 12 * parabola(q) * (1 if pos.x() < c.x() else -1))
    else:                                                   # sale disparado con el resto de la película
        x = c.x() + r.width() * .8 * lanza
        if x < r.right() + R:
            _fotograma(p, x, c.y(), R * 1.9, tipo, '')
    if v > .80:                                             # «FIN»: el fogonazo de la cola
        q = tramo(v, .80, 1)
        p.setPen(NADA)
        p.setBrush(color(LUZ, .75 * (1 - q)))
        p.drawEllipse(c, R * (1 + 1.2 * sale(q)), R * (1 + 1.2 * sale(q)))
        for i in range(12):
            a, d = i * 2.399, R * (1.0 + 1.4 * sale(q) * (.6 + .4 * suelto(i)))
            w = QPointF(c.x() + math.cos(a) * d, c.y() + math.sin(a) * d + R * .7 * q * q)
            p.save()
            p.translate(w)
            p.rotate(340 * q + i * 40)
            z = R * .11 * (1 - q) ** .5
            p.setBrush(QColor(CUADROS[i % 6]))
            p.drawRoundedRect(QRectF(-z, -z * .75, 2 * z, 1.5 * z), 2, 2)
            p.restore()


def _luna(c, d):
    m = QPainterPath()
    m.addEllipse(c, d, d)
    return m


# ---------------------------------------------------------------- miniescenas: la película para en su cuadro
def escena(s, p, r, clave, u, t, v=None):
    """La película pasa a toda velocidad por la ventanilla, frena dando un tirón y se clava en el cuadro que toca; al acabar, sigue corriendo. Si va mal, se quema."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    fuera = tramo(u, .84, 1)
    sale_ = bota(tramo(u, 0, .14), 1.6, 6) * (1 - suave(tramo(fuera, .35, 1)))
    if sale_ < .02:
        return
    an, al = 120 * k, 164 * k * min(1.05, sale_)
    f = QRectF(c.x() - an / 2, c.y() - al / 2, an, al)
    p.setPen(NADA)
    p.setBrush(color('#000000', .34))
    p.drawRoundedRect(f.adjusted(-6 * k, -4 * k, 6 * k, 14 * k), 10 * k, 10 * k)
    p.setPen(QPen(QColor(FILO), 2 * k))
    p.setBrush(QColor(BASE2))
    p.drawRoundedRect(f.adjusted(-7 * k, -7 * k, 7 * k, 7 * k), 11 * k, 11 * k)
    cuadro = 112 * k
    q = tramo(u, .02, .30)
    frena = (1 - sale(q)) * cuadro * 9 + cuadro * .10 * math.exp(-15 * max(0.0, u - .30)) * math.sin((u - .30) * 80) * (u > .30)
    corre = -frena + entra(fuera) * cuadro * 6 + (c.y() - cuadro / 2 - f.y())
    rapido = max(1 - sale(q) if q < 1 else 0.0, entra(fuera))
    centro = CREMA if not mal else '#E9C9A0'
    if clave == 'aviso':
        centro = AMAR
    giro = y = 0.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .8) + suave(tramo((t * .8) % 1, 0, .45)))
    elif clave == 'activada':
        giro = -36 * bota(tramo(u, .44, .60))
    elif clave == 'descarga':
        y = 7 * k * math.floor(((t * 1.5) % 1) * 5) / 4 - 3 * k
    tiembla = .8 * k * (suelto(int(t * 12), 5) - .5)        # (el pulso del proyector)

    def dibujo(i, v_):
        if i != 0:
            return
        p.setBrush(QColor(centro))
        p.drawRoundedRect(v_, an * .05, an * .05)
        p.setBrush(QColor(TINTA))
        p.drawPath(en(clave, v_.center().x() + tiembla, v_.center().y() + y, 66 * k, giro))
    _pelicula(p, f, corre, cuadro, CUADROS, True, dibujo, 1.0 if rapido > .06 else 0.0)
    if mal and u > .40 and fuera < .5:
        _quema(p, QRectF(f.x() + an * .15, c.y() - cuadro * .45, an * .70, cuadro * .90), (.62 * suave(tramo(u, .40, .62)) + .02 * math.sin(t * 7)) * (1 - tramo(fuera, 0, .5)), t)
        p.setPen(NADA)
        for i in range(5):                                  # y echa humo
            w = (t * .5 + i / 5) % 1
            p.setBrush(color('#CDB79A', .26 * math.sin(math.pi * w)))
            d = 6 * k + 15 * k * w
            p.drawEllipse(QPointF(c.x() + 10 * k + 12 * k * math.sin(w * 6 + i), c.y() - 10 * k - 74 * k * w), d, d)
    if v is not None:                                       # lo bajado: las perforaciones de un lado se van encendiendo
        n = 12
        for i in range(n):
            p.setPen(NADA)
            p.setBrush(QColor(AMAR if (n - 1 - i) / n < v else '#5A4630'))
            p.drawRoundedRect(QRectF(f.right() + 11 * k, f.y() + 4 * k + i * (al - 8 * k) / n, 9 * k, (al - 8 * k) / n - 4 * k), 2, 2)


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """El menú baja como la película por la ventanilla: a tirones, cuadro a cuadro."""
    n = 5
    q = tramo(u, 0, .86) * n
    i = min(n, int(q))
    h = (i + suave(tramo(q - i, 0, .55))) / n if i < n else 1.0
    p.setClipRect(QRectF(r.x() - 20, r.y() - 16, r.width() + 40, (r.height() + 32) * h), Qt.ClipOperation.IntersectClip)
    p.translate(0, -(r.height() + 20) * (1 - h))


def fila(s, i, n, u):
    return 0.0, 0.0, 1.0, 0.0


def una_cifra(s, p, r, a, b, u, i, tinta):
    """La tira de números corre hacia arriba, borrosa, y frena en el que toca."""
    al, h = int(Qt.AlignmentFlag.AlignCenter), r.height()
    p.setClipRect(r.adjusted(-3, 0, 3, 0), Qt.ClipOperation.IntersectClip)
    n = 5 + i
    q = bota(min(1.0, tramo(u, 0, .72 + .09 * i)), 1.2, 6) if u < 1 else 1.0
    d = r.adjusted(-r.width(), 0, r.width(), 0)
    corre = q * n
    rapido = tramo(1 - q, .1, .5)
    for j in range(n + 1):
        y = (j - corre) * h
        if abs(y) < h * 1.1:
            txt = a if j == 0 else b if j == n else str((ord(b[0]) + j * 3) % 10)
            p.setPen(color(tinta, 1 - .45 * rapido))
            p.drawText(d.translated(0, y), al, txt)
            if rapido > .05:
                p.setPen(color(tinta, .20))
                p.drawText(d.translated(0, y - h * .16), al, txt)


def chispa(s, p, c, u, tam, azar=0):
    """Perforaciones recién troqueladas: saltan y caen girando."""
    p.setPen(NADA)
    for i in range(5):
        q = tramo(u, .03 * i, 1)
        if not 0 < q < 1:
            continue
        x = c.x() + tam * 1.3 * (suelto(i, azar) - .5) * 2 * sale(q)
        y = c.y() - tam * 1.1 * parabola(q * .6) + tam * .9 * q * q
        w = tam * .19 * (1 - q) ** .4
        p.save()
        p.translate(x, y)
        p.rotate(420 * q * (1 if i % 2 else -1))
        p.setBrush(QColor((AMAR, NARAN, TEJA, VERDE, AZUL)[(i + azar) % 5]))
        p.drawRoundedRect(QRectF(-w, -w * 1.35, 2 * w, 2.7 * w), w * .5, w * .5)
        p.restore()


def tope(s, p, r, f, abajo):
    """Asoma el canto de una película, con sus perforaciones corriendo."""
    h = r.height() * f * .8
    q = QRectF(r.x() - 4, r.bottom() - h if abajo else r.y(), r.width() + 8, h)
    p.setPen(NADA)
    p.setBrush(QColor(BASE))
    p.drawRect(q)
    if h > 5:
        p.setBrush(QColor(AMAR))
        p.drawPath(_agujeros(q, f))


def _agujeros(q, f):
    m = QPainterPath()
    n = int(q.width() / 20)
    for i in range(n + 1):
        m.addRoundedRect(QRectF(q.x() + i * 20 + 40 * f % 20, q.center().y() - q.height() * .24, 11, q.height() * .48), 2.4, 2.4)
    return m
