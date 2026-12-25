# CineCaptions · By Cinema Productions
# 1_codigo/pieles/garganta_vivo.py — v6.14: «Garganta», lo vivo: papel que se dobla, se troquela, se rasga y se hace bola; el archivo se vuelve avión. Contrato en vida.py.
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from pieles.base import color, guarda_imagenes, mezcla, ruta
from pieles.garganta_momentos import CREMA, FILO, FUEGO, GRANA, HUESO, MELO, NADA, ROJO, SIN, TERRA, VINO, avion, capa, hueco, muelle, papel
from pieles.vida import MALAS, dibujo_de, en, entra, parabola, pm, sale, suave, suelto, telon, tramo

FISICA = {'pieza': {'muelle': 0.62, 'freno': 1.15, 'bota': 0.32, 'peso': 0.10}, 'casilla': (330.0, 24.0), 'interruptor': (300.0, 27.0), 'boton': (360.0, 26.0)}
SOMBRA = '#1C0407'


# ---------------------------------------------------------------- los recortes del fondo
def _doblada(p, z, x, y, k, giro, cierra, sy=1.0):
    """La pieza doblada por la mitad: el lado derecho se levanta y tapa al izquierdo (`cierra` 0 abierta · 1 doblada)."""
    an, al = z.ancho / 2, z.alto / 2
    p.translate(x, y)
    p.rotate(giro)
    p.scale(k, k * sy)
    c = math.cos(math.pi * cierra)
    p.save()
    p.setClipRect(QRectF(-an, -al, an, 2 * al))
    p.drawPixmap(QPointF(-an, -al), z.pm)
    p.restore()
    p.save()
    p.setTransform(QTransform(c, -.16 * math.sin(math.pi * cierra), 0, 1, 0, 0), True)
    p.setClipRect(QRectF(0, -al * 1.4, an, 2.8 * al))
    p.drawPixmap(QPointF(-an, -al), z.pm)
    p.restore()


def _g_dobla(s, p, z, e, u, azar):
    """Se dobla por la mitad, aletea como una mariposa y se va a dar una vuelta corta."""
    x, y, giro, k, op = e
    v = math.sin(math.pi * u)
    aletea = .5 - .5 * math.cos(u * math.tau * 4)
    d = z.ancho * k
    x += d * .55 * math.sin(u * math.tau) * v
    y -= d * (.55 * v + .12 * math.sin(u * math.tau * 4))
    p.setPen(NADA)
    p.setBrush(color(SOMBRA, .16 * v))
    p.drawEllipse(QPointF(x, y + d * (.55 + .6 * v)), d * .40, d * .07)
    _doblada(p, z, x, y, k, giro + 12 * math.sin(u * math.tau) * v, .62 * aletea * min(1, 8 * u, 8 * (1 - u)))


def _g_acordeon(s, p, z, e, u, azar):
    """La onda se pliega en acordeón, se queda en una varilla y se vuelve a abrir de golpe."""
    x, y, giro, k, op = e
    c = suave(tramo(u, .04, .34)) * (1 - muelle(tramo(u, .46, .86), 2, 6))
    n, an, al = 8, z.ancho, z.alto
    p.translate(x, y - 6 * k * math.sin(math.pi * u))
    p.rotate(giro)
    p.scale(k, k)
    cierra = 1 - .80 * c
    paso = an / n * cierra
    for i in range(n):
        lado = 1 if i % 2 else -1
        p.save()
        p.setTransform(QTransform(cierra, lado * .34 * c, 0, 1, -an * cierra / 2 + i * paso, (al * .10 * c if lado < 0 else 0)), True)
        p.drawPixmap(QPointF(0, -al / 2), z.pm, QRectF(i * an / n * z.pm.devicePixelRatio(), 0, an / n * z.pm.devicePixelRatio(), al * z.pm.devicePixelRatio()))
        p.restore()


def _g_vuela(s, p, z, e, u, azar):
    """Una corriente la levanta, da la vuelta en el aire enseñando la otra cara y vuelve a caer meciéndose."""
    x, y, giro, k, op = e
    q = tramo(u, .0, .40) if u < .40 else 1 - tramo(u, .40, 1)
    alto = z.alto * k * 1.5 * suave(q)
    mece = math.sin(tramo(u, .40, 1) * math.pi * 3) * (1 - tramo(u, .40, 1))
    vuelta = math.cos(math.pi * 2 * suave(tramo(u, .06, .50)))
    p.setPen(NADA)
    p.setBrush(color(SOMBRA, .18 * suave(q)))
    p.drawEllipse(QPointF(x, y + z.alto * k * .5), z.ancho * k * .4, z.alto * k * .07)
    pm(p, z, x + z.ancho * k * .5 * mece, y - alto, k, giro + 26 * mece, 1.0, vuelta if abs(vuelta) > .04 else .04)


GESTOS = {'onda': [(2.4, _g_acordeon)], 'aro': [(2.8, _g_vuela)], 'mancha': [(3.0, _g_dobla)], 'mancha2': [(2.8, _g_vuela)], 'onda2': [(2.4, _g_acordeon)], 'mancha3': [(2.6, _g_dobla)], 'mancha4': [(2.4, _g_vuela)]}


def _p_avion(s, p, r, u, k, azar):
    """El avión de papel cruza el hueco, hace un rizo a mitad y se pierde a lo lejos."""
    izq = azar % 2
    a = suave(min(1, u * 1.02))
    q = tramo(u, .34, .62)
    W, H = r.width(), r.height()

    def sitio(v):
        x = r.x() + W * (.04 + .92 * v)
        y = r.y() + H * (.80 - .30 * v)
        g = math.tau * tramo(v, .36, .64)
        x += H * .23 * math.sin(g)
        y -= H * .23 * (1 - math.cos(g))
        return (x if not izq else 2 * r.center().x() - x), y
    x, y = sitio(a)
    x2, y2 = sitio(min(1.0, a + .012))
    vis = min(1, u * 9, (1 - u) * 9)
    p.setPen(QPen(color(HUESO, .55 * vis), 1.7 * k, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.RoundCap))
    pluma = p.pen()
    pluma.setDashPattern([3, 4])
    p.setPen(pluma)
    linea = QPainterPath(QPointF(*sitio(max(0.0, a - .30))))
    for i in range(1, 25):
        linea.lineTo(QPointF(*sitio(max(0.0, a - .30 + .30 * i / 25))))
    p.drawPath(linea)
    giro = math.degrees(math.atan2(y2 - y, x2 - x))
    z = (1.55 - .7 * a) * k * vis
    if z > .05:
        avion(p, x, y, z, giro if not izq else 180 - giro, bool(izq), 16 * k * (1 + parabola(q)))


PASAN = [('avion', 3.4, lambda w, h, k: 460 * k, lambda w, h, k: 170 * k, _p_avion), ('avioncito', 3.0, lambda w, h, k: 200 * k, lambda w, h, k: 210 * k, _p_avion)]


# ---------------------------------------------------------------- un archivo encima: el túnel lo aspira
def _hoja(p, x, y, lado, tipo, ext, giro=0.0, dobla=0.0):
    """El archivo: una hoja con la esquina doblada. `dobla` 0..1: se pliega hacia el avión."""
    c = {'video': FUEGO, 'audio': '#2F6B5E', 'texto': '#D98A3C', 'no': VINO}[tipo]
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150, lado / 150 * (1 - .72 * dobla))
    f = QPainterPath(QPointF(-72, -52))
    for q in ((48, -52), (72, -28), (72, 50), (-72, 50)):
        f.lineTo(*q)
    f.closeSubpath()
    p.setPen(NADA)
    p.setBrush(color(SOMBRA, .30))
    p.drawPath(f.translated(5, 13))
    papel(p, f, HUESO, 3)
    p.setBrush(QColor(mezcla(MELO, HUESO, .3)))
    p.drawPolygon(QPolygonF([QPointF(48, -52), QPointF(72, -28), QPointF(48, -28)]))
    v = capa(3, 0, 0, 40, 40, 0, .05)
    hueco(p, v, c, 4)
    p.setBrush(QColor(HUESO))
    dibujo_de(p, tipo, 0, 1, 36, QColor(HUESO))
    p.setPen(NADA)
    if ext:
        from qt_kit import fuente
        q = QRectF(18, 34, 66, 26)
        papel(p, ruta(q, 4), c, 2.5)
        p.setPen(QColor(HUESO))
        p.setFont(fuente(16, peso='extra'))
        p.drawText(q, int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])
    p.restore()


def _hojas(p, r, x, y, R, hojas):
    """Las tres hojas ya en su sitio, con la sombra que cada una echa en la de debajo."""
    p.fillRect(r, QColor(hojas[-1][0]))
    p.setPen(NADA)
    for i in range(len(hojas) - 1, -1, -1):
        debajo, borde = hojas[i - 1][0] if i else mezcla(hojas[0][0], VINO, .7), R * hojas[i][1]
        for col, dq, dy in ((color(FILO, .9), 1.2, 0), (mezcla(debajo, VINO, .55), 0, 0), (mezcla(debajo, VINO, .28), 0, R * .03), (debajo, 0, R * .06)):
            p.setBrush(QColor(col))
            p.drawPath(capa(2 + i, x, y, borde + dq, borde + dq, 0, .05).intersected(capa(2 + i, x, y, borde + dq, borde + dq, 0, .05).translated(0, dy)) if dy else capa(2 + i, x, y, borde + dq, borde + dq, 0, .05))


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """Hojas troqueladas que entran por los bordes y dejan, en el centro, la garganta: se abre al acercarle el archivo; al soltarlo, avión y adentro."""
    mal = tipo == 'no'
    v = 0.0 if u is None else u
    lejos = math.hypot(r.width(), r.height()) * .56
    hojas = ((TERRA, .94), (ROJO, 1.55), (GRANA, 2.30)) if not mal else (('#5A181D', .94), ('#4A1419', 1.55), (VINO, 2.30))      # (la de arriba, con el agujero más grande)
    traga = tramo(v, .50, .74)
    abre_ = 0.0 if mal else (.46 + .54 * suave(cerca)) * (1 - .86 * suave(traga)) + .54 * muelle(tramo(v, .78, 1), 2, 6) * (u is not None)
    R = radio * 1.10
    if k > .985:
        telon(p, r, _hojas, round(c.x()), round(c.y()), round(R), hojas)
    else:
        for i, (cara, q) in enumerate(hojas):
            a = suave(tramo(k, .10 * i, .72 + .12 * i))
            borde = R * q + max(0.0, lejos * 1.10 - R * q) * (1 - a)
            if a <= .001 or borde > lejos * 1.04:
                continue
            f = QPainterPath()
            f.setFillRule(Qt.FillRule.OddEvenFill)
            f.addRect(r)
            f.addPath(capa(2 + i, c.x(), c.y(), borde, borde, 0, .05))
            p.setPen(QPen(color(FILO, .9), 1.6))
            p.setBrush(QColor(cara))
            p.drawPath(f)
    q0 = suave(tramo(k, .35, 1))
    if q0 <= .01:
        return
    R *= q0
    # la garganta: anillos que se abren y, al tragar, se cierran uno tras otro
    caras = (MELO, '#C9764F', TERRA, ROJO, GRANA, VINO) if not mal else ('#6A2A26', '#561E1E', '#451618', '#381013', '#2C0B0F', '#1F070A')
    p.setPen(NADA)
    n = len(caras)
    for i, cara in enumerate(caras):
        ola = suave(tramo(v, .50 + .035 * i, .62 + .035 * i)) * (1 - tramo(v, .72 + .03 * i, .92 + .012 * i)) if u is not None else 0.0
        ancho = R * (1.0 - (i / n) * (1.02 - .66 * abre_)) * (1 - .30 * ola) + R * .018 * math.sin(t * 3 - i * .8)
        if ancho < 2:
            continue
        f = capa(i, c.x(), c.y(), ancho, ancho, t * (8 if i % 2 else -7), .06)
        p.setBrush(color(FILO, .95))
        p.drawPath(f)
        g = capa(i, c.x(), c.y() + R * .012, ancho - 1.6, ancho - 1.6, t * (8 if i % 2 else -7), .06)
        p.setBrush(QColor(mezcla(cara, VINO, .42)))
        p.drawPath(g)
        p.setBrush(QColor(cara))
        p.drawPath(capa(i, c.x(), c.y() + R * .055, ancho * .985, ancho * .985, t * (8 if i % 2 else -7), .06))
    if mal:                                                 # cosida: no entra nada
        p.save()
        p.translate(c.x() + R * .03 * math.sin(t * 17) * cerca, c.y())
        p.setPen(QPen(QColor(HUESO), R * .06, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for i in range(-2, 3):
            x = i * R * .24
            for a, b in ((-1, 1), (1, -1)):
                p.drawLine(QPointF(x - R * .085 * a, -R * .12), QPointF(x - R * .085 * b, R * .12))
        p.setPen(QPen(color(SOMBRA, .7), R * .02))
        p.drawLine(QPointF(-R * .7, 0), QPointF(R * .7, 0))
        p.restore()
    elif u is None:                                         # el aire que tira: virutas en espiral hacia dentro
        for i in range(14):
            q = (t * .55 + i / 14) % 1.0
            a, d = i * 2.4 + 5.5 * q * q + t * .4, R * (1.9 - 1.85 * suave(q))
            s._recorte(p, c.x() + math.cos(a) * d, c.y() + math.sin(a) * d, R * .10 * (1 - .75 * q) * min(1, q * 6) * (.5 + .5 * cerca), i, t * 3 + i)
    if u is None:
        tira = suave(cerca) * (0 if mal else 1)
        x = pos.x() + (c.x() - pos.x()) * .06 * tira
        _hoja(p, x, pos.y() - 26 * k, 164 * suave(k) * (1 - .12 * tira), tipo, ext, 4 * math.sin(t * 2.6) + (5 * math.sin(t * 19) * cerca if mal else 0), .10 * tira * (1 + math.sin(t * 9)))
    elif v < .62:
        d = suave(tramo(v, 0, .20))
        if d < 1:                                           # se pliega…
            _hoja(p, pos.x(), pos.y() - 26, 144 * (1 - .25 * d), tipo, '' if d > .3 else ext, -20 * d, d)
        else:                                               # …y sale volando adentro
            q = tramo(v, .20, .62)
            lado = 1 if pos.x() < c.x() else -1
            g = math.pi * 1.6 * q * lado
            x0, y0 = pos.x() - c.x(), pos.y() - 26 - c.y()
            d = 1 - entra(q) * .98
            x = c.x() + (x0 * math.cos(g) - y0 * math.sin(g)) * d
            y = c.y() + (x0 * math.sin(g) + y0 * math.cos(g)) * d - R * .5 * parabola(q)
            avion(p, x, y, 2.3 * (1 - .88 * q) * radio / 172 + .10, math.degrees(math.atan2(c.y() - y, c.x() - x)), False, 26 * (1 - q))
    if traga > 0:
        for i in range(16):                                 # eructa virutas
            q = tramo(v, .70 + .008 * (i % 6), 1.0)
            if 0 < q < 1:
                a, d = i * 2.4, R * (.3 + 1.3 * sale(q) * (.6 + .4 * suelto(i)))
                s._recorte(p, c.x() + math.cos(a) * d, c.y() + math.sin(a) * d + R * .6 * q * q, R * .17 * (1 - q) ** .5, i, q * 9 + i)


# ---------------------------------------------------------------- miniescenas: troquel
@guarda_imagenes(24)
def _recortada(que, i, R, cara, dpr):
    """Una hoja redonda (con su sombra) o el hueco de un dibujo, ya cortados: rehacer la sombra de dentro en cada cuadro costaba 8 ms."""
    m = math.ceil(R * 1.12 + 10)
    im = QImage(round(2 * m * dpr), round(2 * m * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.translate(m, m)
    q.setPen(NADA)
    if que == 'hoja':
        f = capa(i, 0, 0, R, R, 0, .05)
        q.setBrush(color(SOMBRA, .26))
        q.drawPath(f.translated(0, R * .065))
        papel(q, f, cara, R * .024, brillo=1.0)
    else:
        hueco(q, en(que, 0, 0, R * 2), cara, R * .09)
    q.end()
    return im


def _pega(p, x, y, im, giro=0.0, k=1.0):
    m = im.width() / im.devicePixelRatio() / 2
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(k, k)
    p.drawImage(QPointF(-m, -m), im)
    p.restore()


def escena(s, p, r, clave, u, t, v=None):
    """Caen hojas una sobre otra, el troquel corta el dibujo y la pieza cortada se suelta; si va mal, la hoja se rasga por la mitad."""
    mal = clave in MALAS
    k = min(r.width(), r.height()) / 200.0
    c, dpr = r.center(), round(p.device().devicePixelRatioF(), 2)
    fuera = suave(tramo(u, .84, 1))
    if fuera >= 1:
        return
    tonos = ((GRANA, 92), (ROJO, 82), (TERRA, 73), (MELO, 64)) if not mal else ((VINO, 92), ('#4A1419', 82), (GRANA, 73), ('#8A4A44', 64))
    for i, (cara, q) in enumerate(tonos):
        a = tramo(u, .025 * i, .16 + .035 * i)
        if a <= 0:
            continue
        b = muelle(a, 1.7, 6) * (1 - suave(tramo(fuera, .10 * (3 - i), .6 + .1 * (3 - i))))
        if b < .02:
            continue
        x, y = c.x() + 60 * k * (1 - min(1, b)) * (1 if i % 2 else -1), c.y() - 90 * k * (1 - min(1, b)) + 26 * k * fuera
        _pega(p, x, y, _recortada('hoja', i + 4, round(q * k), cara, dpr), 40 * (1 - b), q * k * b / max(1, round(q * k)))
    if v is not None:                                       # lo bajado: el filo de la hoja se va encendiendo
        p.setBrush(SIN)
        p.setPen(QPen(color(HUESO, 1 - fuera), 6 * k, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        p.drawArc(QRectF(c.x() - 78 * k, c.y() - 78 * k, 156 * k, 156 * k), 90 * 16, -round(max(.004, min(1, v)) * 5760))
        p.setPen(NADA)
    q = tramo(u, .20, .36)
    if q <= 0:
        return
    giro, y, lado = 0.0, 0.0, 88 * k
    if clave == 'actualizacion':
        giro = 180 * (int(t * .7) + suave(tramo((t * .7) % 1, 0, .6)))
    elif clave == 'activada':
        giro = -36 * suave(tramo(u, .42, .58))
    elif clave == 'descarga':
        y = 5 * k * math.sin(t * 5)
    elif clave == 'pregunta':
        giro = 8 * math.sin(t * 2.2)
    corte_ = en(clave, c.x(), c.y() + y, lado, giro)
    quedan = 1 - fuera
    if q < 1:                                               # el troquel: una raya que recorre el dibujo
        p.setBrush(SIN)
        lapiz = QPen(QColor(HUESO), 2.4 * k, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.RoundCap)
        largo = 60.0
        lapiz.setDashPattern([largo * q, 4000])
        p.setPen(lapiz)
        p.drawPath(corte_)
        p.setPen(NADA)
        return
    if quedan > .02:
        if fuera > 0:
            corte_ = en(clave, c.x(), c.y() + y + 26 * k * fuera, lado * quedan, giro)
        if not mal:
            _pega(p, c.x(), c.y() + y + 26 * k * fuera, _recortada(clave, 0, round(lado / 2), FUEGO if clave != 'aviso' else '#D98A3C', dpr), giro, lado / 2 * quedan / max(1, round(lado / 2)))
        else:                                               # rasgada: las dos mitades se separan
            sep = 13 * k * muelle(tramo(u, .38, .60), 2, 5) + 1.2 * k * math.sin(t * 5)
            for lado_ in (-1, 1):
                p.save()
                zig = QPainterPath(QPointF(c.x() + lado_ * 120 * k, c.y() - 110 * k))
                for j in range(12):
                    zig.lineTo(c.x() + (7 if j % 2 else -7) * k, c.y() - 110 * k + j * 20 * k)
                zig.lineTo(c.x() + lado_ * 120 * k, c.y() + 110 * k)
                zig.closeSubpath()
                p.translate(lado_ * sep, abs(sep) * .35 * (lado_ > 0))
                p.translate(c)
                p.rotate(lado_ * sep / k * .5)
                p.translate(-c)
                p.setClipPath(zig, Qt.ClipOperation.IntersectClip)
                _pega(p, c.x(), c.y(), _recortada('hoja', 9, round(66 * k), CREMA, dpr), 0, quedan)
                _pega(p, c.x(), c.y() + 26 * k * fuera, _recortada(clave, 0, round(lado / 2), FUEGO, dpr), giro, quedan)
                p.restore()
    if not mal:
        a = tramo(u, .36, .70)                              # el trozo recortado se desprende y cae meciéndose
        if 0 < a < 1:
            f = en(clave, c.x() + 34 * k * math.sin(a * 7), c.y() + 120 * k * entra(a) - 16 * k * parabola(min(1, a * 2)), lado, giro + 40 * a, 1, max(.12, abs(math.cos(a * 6))))
            p.setOpacity(p.opacity() * (1 - entra(a)))
            p.setBrush(color(SOMBRA, .25))
            p.drawPath(f.translated(4 * k, 8 * k))
            papel(p, f, HUESO, 1.6 * k)


# ---------------------------------------------------------------- los controles
def abre(s, p, r, u):
    """Un acordeón: el menú se despliega por dobleces, cada uno con su sombra."""
    n = 5
    q = suave(min(1.0, u * 1.25))
    f = QPainterPath()
    y, alto = r.y() - 14, (r.height() + 28) / n
    for i in range(n):
        h = alto * suave(tramo(q, i * .12, .52 + i * .12))
        f.addRect(QRectF(r.x() - 20, y, r.width() + 40, h + .6))
        y += h
    p.setClipPath(f.simplified(), Qt.ClipOperation.IntersectClip)
    p.translate(0, (y - (r.bottom() + 14)) * .22)


def fila(s, i, n, u):
    q = suave(tramo(u, .10 + .07 * min(i, 8), .50 + .07 * min(i, 8)))
    return 7.0 * (1 - q) * (1 if i % 2 else -1), -16.0 * (1 - q), q, 0.0


def una_cifra(s, p, r, a, b, u, i, tinta):
    """Una hoja de calendario: la mitad de arriba cae y descubre la nueva."""
    c, h, al = r.center(), r.height(), int(Qt.AlignmentFlag.AlignCenter)
    caja = QRectF(-r.width(), -h / 2, 2 * r.width(), h)
    q = suave(u)
    p.setPen(QColor(tinta))
    p.translate(c)

    def media(txt, arriba, sy=1.0, op=1.0):
        p.save()
        p.scale(1, max(.02, sy))
        p.setClipRect(QRectF(caja.x(), -h / 2 if arriba else 0, caja.width(), h / 2), Qt.ClipOperation.IntersectClip)
        p.setOpacity(p.opacity() * op)
        p.drawText(caja, al, txt)
        p.restore()
    media(b, True, 1, .35 + .65 * q)
    media(a, False, 1, 1 - q)
    if q < .5:
        media(a, True, 1 - 2 * q)
    else:
        media(b, False, 2 * q - 1)


def chispa(s, p, c, u, tam, azar=0):
    """Un par de virutas que se desprenden y bajan meciéndose."""
    for i in range(3):
        q = tramo(u, .06 * i, 1)
        if 0 < q < 1:
            x = c.x() + tam * ((i - 1) * .7 * sale(q) + .28 * math.sin(q * 9 + i + azar))
            s._recorte(p, x, c.y() - tam * .75 * parabola(q * .55) + tam * .95 * q * q, tam * .36 * (1 - q) ** .4 * min(1, q * 9), i + azar, q * 7 + i)


def tope(s, p, r, f, abajo):
    """Tres hojas de borde rasgado asoman, cada una más corta que la de detrás."""
    for i, (cara, q) in enumerate(((GRANA, 1.0), (FUEGO, .72), (MELO, .44))):
        h = r.height() * f * q
        if h < 1:
            continue
        g, n = QPainterPath(), 22
        y = r.bottom() - h if abajo else r.y() + h
        g.moveTo(r.x() - 4, r.bottom() + 6 if abajo else r.y() - 6)
        for j in range(n + 1):
            g.lineTo(r.x() + r.width() * j / n, y + 5 * (suelto(j, i) - .5) * min(1, f * 3))
        g.lineTo(r.right() + 4, r.bottom() + 6 if abajo else r.y() - 6)
        g.closeSubpath()
        p.setPen(QPen(color(FILO, .8), 1))
        p.setBrush(QColor(cara))
        p.drawPath(g)
