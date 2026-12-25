# CineCaptions · By Cinema Productions
# 1_codigo/pieles/cristal_vivo.py — v6.14: «Cristal», lo vivo: esquirlas que vuelan y encajan, luz que se parte en colores, y lo que va mal se raja. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from pieles.base import color, guarda_imagenes, mezcla
from pieles.cristal_dibujo import ESP, HIELO, HONDO, HUMO, PAL, RUBI, TINTA, _arcoiris, _brillante, _chaflan, _estrella
from pieles.vida import MALAS, NADA, bota, dibujo_de, en, entra, pm, sale, suave, suelto, telon, tramo

FISICA = {'pieza': {'muelle': 1.5, 'freno': 0.62, 'bota': 0.86, 'peso': 0.0}, 'casilla': (980.0, 40.0), 'interruptor': (820.0, 44.0), 'boton': (900.0, 44.0)}


def _tri(p, c, R, giro, tono, op=1.0, aplasta=1.0):
    """Una esquirla: tres caras planas que se encienden según hacia dónde miran."""
    if R < .6 or op <= .01:
        return
    pts = []
    for i, (a, q) in enumerate(((-90, 1.0), (22, .92), (158, .80))):
        g = math.radians(a + giro)
        pts.append(QPointF(c.x() + math.cos(g) * R * q, c.y() + math.sin(g) * R * q * aplasta))
    m = QPointF(c.x() + math.cos(math.radians(giro + 40)) * R * .16, c.y() + math.sin(math.radians(giro + 40)) * R * .16 * aplasta)
    p.setPen(NADA)
    for i in range(3):
        luz = .5 + .5 * math.cos(math.radians(giro * 2 + i * 120 + tono * 40))
        p.setBrush(color(mezcla(mezcla(PAL[(tono * 5 + i) % len(PAL)], '#1A1817', .30), '#FFFFFF', .62 * luz ** 3), op))
        p.drawPolygon(QPolygonF([pts[i], pts[(i + 1) % 3], m]))


def _espectro(p, camino, sep, op=1.0):
    """Un dibujo con la luz partida: rojo, verde y azul se separan `sep` px y, juntos, dan blanco."""
    if sep > .25:
        m = p.compositionMode()
        p.setCompositionMode(p.CompositionMode.CompositionMode_Screen)
        for c, d in (('#FF2A3C', -1.0), ('#25E86A', 0.0), ('#2F6BFF', 1.0)):
            p.setBrush(color(c, op))
            p.drawPath(camino.translated(d * sep, -d * sep * .30))
        p.setCompositionMode(m)
    else:
        p.setBrush(color(HIELO, op))
        p.drawPath(camino)


# ---------------------------------------------------------------- los destellos del fondo
def _g_prisma(s, p, z, e, u, azar):
    """El destello gira, se afila hasta quedarse en una línea y al volver suelta un arcoíris y una estrella."""
    x, y, giro, k, op = e
    q = suave(u)
    pm(p, z, x, y, k * (1 + .25 * math.sin(math.pi * u)), giro + 180 * q * (0 if u in (0, 1) else 1) - (180 if u >= 1 else 0), 1.0, max(.08, abs(math.cos(math.pi * 2 * q))))
    d = max(z.ancho, z.alto) * k
    a = tramo(u, .42, .86)
    if 0 < a < 1:
        p.save()
        p.translate(x, y)
        p.rotate(-24)
        _arcoiris(p, -d * .5 * sale(a), -4 * k, d * sale(a), 8 * k, .75 * math.sin(math.pi * a))
        p.restore()
        _estrella(p, QPointF(x + d * .34, y - d * .16), d * .32 * math.sin(math.pi * a), 1.0, -12 + 60 * a)


GESTOS = {'destello': [(2.2, _g_prisma)]}


def _p_gema(s, p, r, u, k, azar):
    """Ocho esquirlas llegan volando, encajan en una gema, un destello la recorre y se vuelve a deshacer."""
    c, R = r.center(), min(r.width(), r.height()) * .27
    junta = suave(tramo(u, .06, .34)) * (1 - entra(tramo(u, .74, .96)))
    vis = min(1, u * 8, (1 - u) * 9)
    if junta > .985:
        ang = .5 + 1.5 * (u - .34)
        _brillante(p, c, R * (1 + .06 * math.exp(-30 * (u - .34))), ang, 1.0, 8)
        q = tramo(u, .40, .66)
        if 0 < q < 1:                                       # el destello que recorre la gema
            p.save()
            m = QPainterPath()
            m.addEllipse(c, R * .97, R * .97)
            p.setClipPath(m, Qt.ClipOperation.IntersectClip)
            _arcoiris(p, c.x() - R * 1.9 + 3.6 * R * q, c.y() - R, R * .42, 2 * R, .62, .5)
            p.restore()
            _estrella(p, QPointF(c.x() + R * .55, c.y() - R * .62), R * .9 * math.sin(math.pi * q), 1.0, 40 * q)
        return
    for i in range(8):
        a = i * math.tau / 8 + .4
        d = R * (.52 + 2.0 * (1 - junta) * (.7 + .6 * suelto(i, azar)))
        _tri(p, QPointF(c.x() + math.cos(a + 1.6 * (1 - junta)) * d, c.y() + math.sin(a + 1.6 * (1 - junta)) * d), R * .52, math.degrees(a) + 90 + 420 * (1 - junta) * (1 if i % 2 else -1), i + azar, vis)


PASAN = [('gema', 3.6, lambda w, h, k: 230 * k, lambda w, h, k: 230 * k, _p_gema), ('gemita', 3.4, lambda w, h, k: 160 * k, lambda w, h, k: 160 * k, _p_gema)]


# ---------------------------------------------------------------- un archivo encima: la gema se abre
def _placa_archivo(p, x, y, lado, tipo, ext, giro=0.0, sep=0.0):
    c = {'video': '#4B8BFF', 'audio': '#46CE8A', 'texto': '#A158F0', 'no': RUBI}[tipo]
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150, lado / 150)
    p.setPen(NADA)
    q = QRectF(-75, -50, 150, 100)
    f = _chaflan(q, 20)
    p.setBrush(color('#000000', .35))
    p.drawPath(f.translated(0, 9))
    g = QLinearGradient(q.topLeft(), q.bottomRight())
    for a, t in ((0, '#6B6660'), (.32, '#2B2826'), (.33, '#4A4642'), (.70, '#1C1A19'), (.71, '#34302D'), (1, '#121111')):
        g.setColorAt(a, QColor(t))
    p.setBrush(g)
    p.drawPath(f)
    p.setPen(QPen(color('#FFFFFF', .75), 1.4))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(f)
    p.setPen(NADA)
    _arcoiris(p, -52, -50, 34, 5, .95, 0)
    _arcoiris(p, 20, 45, 44, 5, .95, 0)
    p.setBrush(QColor(HIELO))
    dibujo_de(p, tipo, 0, -2, 46, QColor(HIELO))
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        q = QRectF(22, 32, 62, 25)
        p.setBrush(QColor(c))
        p.drawPath(_chaflan(q, 6))
        p.setPen(QColor(s_tinta(c)))
        p.setFont(fuente(15, peso='extra'))
        p.drawText(q, int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def s_tinta(c):
    from pieles.base import luz
    return TINTA if luz(c) > .30 else '#FFFFFF'


def _telon_cristal(p, r, x, y, mal):
    """Grafito tallado: facetas enormes que salen del centro."""
    p.fillRect(r, QColor('#151413' if not mal else '#1B0A0D'))
    p.setPen(NADA)
    L, n = math.hypot(r.width(), r.height()), 14
    for i in range(n):
        a, b = i * math.tau / n + .12, (i + 1) * math.tau / n + .12
        m = (a + b) / 2 + .07 * (suelto(i) - .5)
        q = L * (.26 + .20 * suelto(i, 4))
        w = QPointF(x + math.cos(m) * q, y + math.sin(m) * q)
        for j, (g, d) in enumerate(((a, 1), (b, 1))):
            p.setBrush(mezcla('#161514' if not mal else '#1D0B0F', '#3A3734' if not mal else '#4A1620', suelto(i * 2 + j, 7) ** 1.5))
            p.drawPolygon(QPolygonF([QPointF(x, y), QPointF(x + math.cos(g) * L * d, y + math.sin(g) * L * d), w]))
        p.setBrush(mezcla('#121110' if not mal else '#16080B', '#2C2A28' if not mal else '#341018', suelto(i, 9)))
        p.drawPolygon(QPolygonF([w, QPointF(x + math.cos(a) * L, y + math.sin(a) * L), QPointF(x + math.cos(b) * L, y + math.sin(b) * L)]))


@guarda_imagenes(40)
def _gema_hecha(R, dpr, luz_, gajo):
    """La gema grande (o uno de sus ocho gajos, con la punta en el centro de la imagen), una vez por tamaño: tallarla en cada cuadro costaba diez veces más."""
    m = math.ceil(R * 1.06)
    im = QImage(round(2 * m * dpr), round(2 * m * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.translate(m, m)
    if gajo >= 0:
        w = QPainterPath(QPointF(0, 0))
        for a in (gajo, gajo + 1):
            w.lineTo(math.cos(a * math.pi / 4) * R * 1.3, math.sin(a * math.pi / 4) * R * 1.3)
        w.closeSubpath()
        q.setClipPath(w)
    _brillante(q, QPointF(0, 0), R, 0.0, luz_, 8)
    q.end()
    return im


def _gema(p, x, y, R, ang, luz_=1.0, gajo=-1, base=0):
    """`base`: el radio al que se talla (y de ahí se estira)."""
    im = _gema_hecha(round(base or R), round(p.device().devicePixelRatioF(), 2), luz_, gajo)
    m = im.width() / im.devicePixelRatio() / 2
    p.save()
    p.translate(x, y)
    p.rotate(math.degrees(ang))
    p.scale(R / round(base or R), R / round(base or R))
    p.drawImage(QPointF(-m, -m), im)
    p.restore()


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """El archivo es un rayo de luz: la gema se abre en ocho gajos para recibirlo, lo parte en colores y se cierra con un destello."""
    mal, v = tipo == 'no', 0.0 if u is None else u
    q0 = suave(k)
    if k > .985:
        telon(p, r, _telon_cristal, round(c.x()), round(c.y()), mal)
    else:                                                   # el telón entra en cuñas, como un obturador
        L = math.hypot(r.width(), r.height())
        m = QPainterPath()
        m.setFillRule(Qt.FillRule.WindingFill)
        for i in range(10):
            a = i * math.tau / 10
            q = suave(tramo(k, .04 * (i % 5), .62 + .08 * (i % 5)))
            w = math.tau / 10 * q + 0.012 * (q > 0.9)          # (casi cerradas se montan un pelo: si no, quedaba una raya entre dos cuñas)
            m.addPolygon(QPolygonF([c, c + QPointF(math.cos(a), math.sin(a)) * L, c + QPointF(math.cos(a + w), math.sin(a + w)) * L]))
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)       # (recortar una ventana entera con el borde suavizado costaba 25 ms)
        p.setClipPath(m)
        telon(p, r, _telon_cristal, round(c.x()), round(c.y()), mal)
        p.restore()
    cierra = suave(tramo(v, .46, .60))
    abre_ = (0.0 if mal else .10 + .90 * suave(cerca)) * (1 - cierra)
    R = radio * 1.02 * q0
    if R < 3:
        return
    boca = QPointF(c.x(), c.y())
    ang = t * .35
    # la luz del archivo entra en la gema y sale partida por el otro lado
    if not mal:
        d = QPointF(boca.x() - pos.x(), boca.y() - pos.y())
        largo = max(1.0, math.hypot(d.x(), d.y()))
        n = QPointF(-d.y() / largo, d.x() / largo)
        op = (.20 + .60 * cerca) * q0 * (1 - tramo(v, .5, .62))
        if op > .02 and largo > R * .3:
            p.setPen(NADA)
            p.setBrush(color('#FFFFFF', op * .75))
            p.drawPolygon(QPolygonF([pos + n * 5, pos - n * 5, boca - n * 11, boca + n * 11]))
            sale_ = d / largo
            for i, tono in enumerate(ESP):
                a = math.radians((i - 2.5) * 8.5)
                e1 = QPointF(sale_.x() * math.cos(a) - sale_.y() * math.sin(a), sale_.x() * math.sin(a) + sale_.y() * math.cos(a))
                a2 = a + math.radians(8.7)
                e2 = QPointF(sale_.x() * math.cos(a2) - sale_.y() * math.sin(a2), sale_.x() * math.sin(a2) + sale_.y() * math.cos(a2))
                f = radio * 3.4
                g = QLinearGradient(boca, boca + sale_ * f)
                g.setColorAt(0, color(tono, op))
                g.setColorAt(1, color(tono, 0))
                p.setBrush(g)
                p.drawPolygon(QPolygonF([boca, boca + e1 * f, boca + e2 * f]))
    destello_ = math.exp(-9 * max(0.0, v - .60)) * (v > .60)
    if abre_ < .02:
        rompe = mal * cerca
        x = c.x() + R * .03 * math.sin(t * 31) * rompe
        _gema(p, x, c.y(), R * (1 + .10 * destello_), ang, .45 if mal else 1.0, -1, radio * 1.02)
        if mal:                                             # rajada
            p.setPen(QPen(color(RUBI, .95), R * .035, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for i in range(5):
                a = i * math.tau / 5 + .6
                g, w = QPainterPath(QPointF(x, c.y())), QPointF(x, c.y())
                for j in range(1, 4):
                    a += (.55 if j % 2 else -.62) * (suelto(i, j) + .3)
                    w = QPointF(x + math.cos(i * math.tau / 5 + .6) * R * .30 * j + math.sin(a * 5) * R * .06, c.y() + math.sin(i * math.tau / 5 + .6) * R * .30 * j + math.cos(a * 5) * R * .06)
                    g.lineTo(w)
                p.drawPath(g)
            p.setPen(NADA)
    else:                                                   # ocho gajos que se apartan y dejan ver la luz de dentro
        p.setPen(NADA)
        for q, o in ((1.0, .20), (.72, .35), (.44, .95)):
            p.setBrush(color('#FFFFFF', o * abre_))
            p.drawEllipse(boca, R * .62 * q * (.35 + .65 * abre_), R * .62 * q * (.35 + .65 * abre_))
        for i in range(8):
            a = ang + (i + .5) * math.tau / 8
            d = R * .62 * abre_ * (1 + .05 * math.sin(t * 4 + i))
            _gema(p, c.x() + math.cos(a) * d, c.y() + math.sin(a) * d, R, ang + math.radians(16) * abre_ * (1 if i % 2 else -1), 1.0, i, radio * 1.02)
    if u is None:
        _placa_archivo(p, pos.x(), pos.y() - 26 * k, 164 * q0 * (1 - .10 * cerca * (not mal)), tipo, ext, 3 * math.sin(t * 2.2) + (5 * math.sin(t * 23) * cerca if mal else 0))
    elif v < .52:
        q = entra(tramo(v, 0, .50))
        _placa_archivo(p, pos.x() + (boca.x() - pos.x()) * q, pos.y() - 26 + (boca.y() - pos.y() + 26) * q, 148 * (1 - .80 * q), tipo, ext, 90 * q * (1 if pos.x() < c.x() else -1))
    if destello_ > .01:
        _estrella(p, c, R * 3.4 * bota(tramo(v, .58, .86), 1.4, 7), destello_ ** .4, -12 + 50 * (v - .6))
        for i in range(12):
            a, q = i * 2.399, sale(tramo(v, .60, 1))
            d = R * (1.05 + 1.0 * q * (.6 + .5 * suelto(i)))
            _tri(p, QPointF(c.x() + math.cos(a) * d, c.y() + math.sin(a) * d), R * .20 * (1 - tramo(v, .72, 1)), 300 * q + i * 40, i)


# ---------------------------------------------------------------- miniescenas: encajan esquirlas
def escena(s, p, r, clave, u, t, v=None):
    """Diez esquirlas vuelan y encajan en una placa tallada; el dibujo llega partido en tres colores que se juntan. Si va mal, la placa se raja y se cae a trozos."""
    mal, k, c = clave in MALAS, min(r.width(), r.height()) / 200.0, r.center()
    R, fuera = 70 * k, suave(tramo(u, .84, 1))
    junta = suave(tramo(u, 0, .22))
    n = 10
    esquinas = [QPointF(math.cos((i + .5) * math.tau / n) * R, math.sin((i + .5) * math.tau / n) * R) for i in range(n)]
    abierta = (1 - junta) + fuera
    cuerpo, luz_ = ('#4A0F1A', '#A92038') if mal else ('#23201E', '#8E8A84')
    p.setPen(NADA)
    for i in range(n):
        a = (i + 1) * math.tau / n
        d = (R * 1.15 * abierta * (.6 + .9 * suelto(i, 2))) + (R * .10 * bota(tramo(u, .40, .58), 2, 6) * (1 + suelto(i)) if mal else 0)
        cae = R * 1.5 * entra(tramo(u, .82, 1)) * suelto(i, 3) if mal else 0.0
        q = QTransform().translate(c.x() + math.cos(a) * d, c.y() + math.sin(a) * d + cae)
        q.rotate((160 * abierta + (7 if mal and u > .40 else 0)) * (1 if i % 2 else -1))
        w = 1 - fuera * .5
        q.scale(w, w)
        brillo = .5 + .5 * math.sin(a * 2 + t * 1.6)
        p.setBrush(color(mezcla(cuerpo, luz_, .15 + .55 * brillo ** 3), 1 - fuera ** 2))
        g = q.map(QPolygonF([QPointF(0, 0), esquinas[i], esquinas[(i + 1) % n]]))
        p.drawPolygon(g)
        p.setBrush(color(mezcla(cuerpo, '#FFFFFF', .28 + .50 * (1 - brillo) ** 2), (1 - fuera ** 2) * .85))      # su canto
        e1, e2 = esquinas[i], esquinas[(i + 1) % n]
        p.drawPolygon(q.map(QPolygonF([e1, e2, e2 * .90, e1 * .90])))
    if junta >= 1 and fuera <= 0:
        q = tramo((t * .28) % 1, 0, .5)                     # cada poco, un destello le cruza el canto
        if 0 < q < 1:
            a = q * math.tau
            _estrella(p, c + QPointF(math.cos(a), math.sin(a)) * R * .95, 17 * k * math.sin(math.pi * q), 1.0, 90 * q)
    if v is not None:                                       # lo bajado: el canto se enciende con el espectro
        p.setBrush(Qt.BrushStyle.NoBrush)
        total = max(.004, min(1, v))
        for i in range(24):
            if i / 24 < total:
                p.setPen(QPen(QColor(ESP[int(i / 4) % 6]), 6 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                p.drawArc(QRectF(c.x() - R * 1.10, c.y() - R * 1.10, 2.2 * R, 2.2 * R), round((90 - i * 15) * 16), -round(15 * 16 * min(1, (total - i / 24) * 24)))
        p.setPen(NADA)
    q = tramo(u, .16, .36)
    if q <= 0 or fuera >= 1:
        return
    giro = y = 0.0
    if clave == 'actualizacion':
        giro = 180 * (int(t * .8) + suave(tramo((t * .8) % 1, 0, .45)))
    elif clave == 'activada':
        giro = -36 * bota(tramo(u, .42, .60))
    elif clave == 'descarga':
        y = 7 * k * suave(tramo((t * 1.1) % 1, 0, .4)) * (1 - tramo((t * 1.1) % 1, .4, 1))
    late = .9 * k * max(0.0, math.sin(t * 1.9)) ** 8 * 3
    camino = en(clave, c.x(), c.y() + y, 84 * k * (1 + .5 * (1 - sale(q))) * (1 - .4 * fuera), giro)
    _espectro(p, camino, 26 * k * (1 - sale(q)) + late + 20 * k * fuera, 1 - fuera)
    if mal and u > .40:                                     # la raja lo cruza
        p.setPen(QPen(QColor(HONDO), 3.4 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
        g = QPainterPath(c + QPointF(-14 * k, -R * .92))
        for j, x in enumerate((10, -9, 13, -6, 8)):
            g.lineTo(c + QPointF(x * k, R * (-.60 + .36 * j)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setOpacity(p.opacity() * (1 - fuera))
        p.drawPath(g)


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """Se talla en diagonal: una línea de luz cruza el panel y deja detrás el cristal."""
    q = suave(min(1.0, u * 1.35)) * (r.width() + r.height() + 40) - 20
    f = QPolygonF([QPointF(r.x() - 20, r.y() - 20), QPointF(r.x() + q, r.y() - 20), QPointF(r.x() - 20, r.y() + q)])
    if u < .74:
        p.setPen(QPen(color('#FFFFFF', .9 * (1 - u)), 2))
        p.drawLine(QPointF(max(r.x(), r.x() + q - r.height() - 20), min(r.bottom(), r.y() + q - 20)), QPointF(min(r.right(), r.x() + q - 20), max(r.y(), r.y() + q - r.width() - 20)))
    m = QPainterPath()
    m.addPolygon(f)
    p.setClipPath(m, Qt.ClipOperation.IntersectClip)


def fila(s, i, n, u):
    q = sale(tramo(u, .16 + .06 * min(i, 8), .50 + .06 * min(i, 8)))
    return -26.0 * (1 - q), 0.0, q, 0.0


def una_cifra(s, p, r, a, b, u, i, tinta):
    """La vieja se parte en tres colores que se van; la nueva llega partida y se junta."""
    al, q = int(Qt.AlignmentFlag.AlignCenter), suave(u)
    d = r.adjusted(-r.width(), 0, r.width(), 0)
    for txt, sep, op in ((a, q, 1 - q), (b, 1 - q, q)):
        if op < .02:
            continue
        x = r.height() * .42 * sep
        for c, m in ((ESP[0], -1), (ESP[4], 1), (tinta, 0)):
            p.setPen(color(c, op * (.8 if m else 1)))
            p.drawText(d.translated(m * x, 0), al, txt)


def chispa(s, p, c, u, tam, azar=0):
    _estrella(p, c, tam * .95 * math.sin(math.pi * min(1, u * 1.25)), 1.0, -12 + 70 * u)
    for i in range(4):
        q = sale(u)
        a = i * math.tau / 4 + azar
        _tri(p, QPointF(c.x() + math.cos(a) * tam * 1.05 * q, c.y() + math.sin(a) * tam * 1.05 * q), tam * .26 * (1 - u) * min(1, u * 8), 260 * u + i * 70, i + azar)


def tope(s, p, r, f, abajo):
    """Crecen cristales en el borde."""
    n = max(5, int(r.width() / 38))
    p.setPen(NADA)
    for i in range(n):
        h = r.height() * f * (.35 + .65 * suelto(i, 3))
        x, w = r.x() + r.width() * (i + .5) / n, r.width() / n * .62
        base, d = (r.bottom() + 2, -1) if abajo else (r.y() - 2, 1)
        punta = QPointF(x + w * .35 * (suelto(i, 5) - .5), base + d * h)
        for lado, t in ((-1, .22), (1, .60)):
            p.setBrush(color(mezcla(HUMO, '#FFFFFF', t * (.5 + .5 * suelto(i, 8))), .95))
            p.drawPolygon(QPolygonF([QPointF(x + lado * w, base), punta, QPointF(x, base)]))
