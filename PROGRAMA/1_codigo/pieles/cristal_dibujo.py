# CineCaptions · By Cinema Productions
# 1_codigo/pieles/cristal_dibujo.py — v6.14: con qué se dibuja la piel de «Cristal»: el material, los bordes, las letras y los objetos sacados de su GO.
"""
Una gema no tiene degradados: tiene CARAS. `_talla()` corta el canto de cada pieza en facetas planas y a cada una le da el tono que le toca por hacia dónde mira, con la luz
del GO (la estrella arriba a la izquierda, blanco quemado abajo, azul a la derecha, ámbar a la izquierda). Al acercar el ratón la pieza se inclina: cada faceta pasa a su otro
tono. Lo elegido se ilumina por dentro y reparte el espectro. La mesa (el centro) es lisa: ahí va el texto. `PAL` son los colores medidos en la gema del GO, por ángulo.
"""
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPainterPathStroker, QPen, QPolygonF, QTransform

from pieles.base import color, mezcla
from pieles.recuerdo import anota

GRAFITO, HAZ, HONDO, HUMO, HIELO, TINTA = '#1F1D1B', '#262321', '#110F0F', '#383431', '#F6F2EC', '#171514'
RUBI, AGUA = '#C0203C', '#86E6C6'
DEST = (('#8A4BE0', 5), ('#4B8BFF', 6), ('#6BDDE0', 6), ('#FFFFFF', 62), ('#FFE27A', 8), ('#FF9A3C', 7), ('#FF5A4E', 6))      # un destello: blanco, y el color solo en las puntas
ESP = ('#FF5148', '#FF9430', '#FFD84D', '#46CE8A', '#4B8BFF', '#A158F0')                       # el espectro, de rojo a violeta
PAL = ('#47A2A3', '#557DC3', '#6E42BD', '#7F5336', '#3A2A22', '#F6F2EC', '#FFFFFF', '#C4C3C1', '#5A4033', '#2A2422', '#8A7A6A', '#D8C65A',
       '#56ADA5', '#4731AD', '#3A3532', '#F6F2EC', '#A9A39C', '#555056', '#293A30', '#6B6560', '#1E1A29', '#7B7E8D', '#3B3F66', '#4E9A86')      # cada 15°, desde la derecha y hacia abajo
#        arriba, ↗,   derecha, ↘,  abajo, ↙,  izquierda, ↖ : cuánta luz le llega a cada lado del canto
OSCURA = (.40, .58, .24, .12, .30, .10, .16, .92)
CLARA = (.80, .98, .52, .30, .42, .36, .66, 1.0)


def _u(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def _rebote(x, s=1.7):
    x = max(0.0, min(1.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x * x


def _azar(*n):
    x = math.sin(sum((v + 1.7) * k for v, k in zip(n, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return x - math.floor(x)


def _k(p):
    return round(p.device().devicePixelRatioF(), 2)


def _cuadra(p, r):
    """`r` en píxeles enteros de pantalla (cantos nítidos al 125 y 150 %); si la pieza va girada, tal cual."""
    t = p.combinedTransform()
    if abs(t.m12()) > 1e-6 or t.m11() <= 0:
        return r
    a, b, i = t.map(r.topLeft()), t.map(r.bottomRight()), t.inverted()[0]
    return QRectF(i.map(QPointF(round(a.x()), round(a.y()))), i.map(QPointF(round(b.x()), round(b.y()))))


def _pol(*pts):
    return QPolygonF([QPointF(*x) for x in pts])


def _ocho(r, c):
    """Las ocho esquinas de un rectángulo achaflanado, desde arriba a la izquierda y en el sentido del reloj."""
    x0, y0, x1, y1 = r.left(), r.top(), r.right(), r.bottom()
    c = max(0.0, min(c, r.width() / 2, r.height() / 2))
    return ((x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c))


def _chaflan(r, c):
    s = QPainterPath()
    s.addPolygon(_pol(*_ocho(r, c)))
    s.closeSubpath()
    return s


def _en(a, b, d):
    """El punto a `d` px de `a` yendo hacia `b`."""
    l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    return a[0] + (b[0] - a[0]) * d / l, a[1] + (b[1] - a[1]) * d / l


def _tono(lado, i, sem, cuerpo, clara, vivo, larga):
    """El color de una faceta: lo que le toca a su lado, un poco de azar suyo y, en alguna de las pequeñas, un trozo de espectro. Las largas, tranquilas."""
    a, b = _azar(lado, i, sem), _azar(i, sem, lado)
    if clara:                                              # cristal encendido (o de color): de su sombra a su brillo
        gris = QColor(cuerpo).hsvSaturationF() < .15
        l = max(.0, min(1.0, CLARA[lado] + (a - .5) * (.16 if larga else .60)))
        c = mezcla(mezcla(cuerpo, '#17110F', .58), mezcla(cuerpo, '#FFFFFF', .9 if gris else .52), l)
        esp = b > .86 and not larga
    else:                                                  # ahumado: el canto largo casi no se ve; brillan las esquinas
        l = max(.02, min(1.0, OSCURA[lado] * (.34 if larga else 1.0) + (a - .5) * (.05 if larga else .42)))
        c = mezcla(mezcla(cuerpo, '#050505', .55), '#FBF8F3', l * .92)
        c = mezcla(c, '#5C76B8' if lado in (1, 2, 3) else '#8A5A3A', .34 if lado in (2, 3, 5, 6) else .08)
        esp = b > .86 - .14 * vivo and not larga
    return mezcla(c, ESP[int(b * 97) % 6], .60) if esp else c


def _facetas(p, r, c, b, cuerpo, sem=0, giro=0.0, clara=False, vivo=0.0, hundida=False, mate=0.0):
    """El canto tallado: ocho lados, cada uno en sus facetas. Las pequeñas van siempre pegadas a las esquinas y la de en medio se alarga: al redimensionar nada salta."""
    O, I = _ocho(r, c), _ocho(r.adjusted(b, b, -b, -b), max(.5, min(c, r.width() / 2, r.height() / 2) - .586 * b))
    p.setPen(Qt.PenStyle.NoPen)
    for s in range(8):
        a, z, ia, iz = O[s], O[(s + 1) % 8], I[s], I[(s + 1) % 8]
        L, Li = math.hypot(z[0] - a[0], z[1] - a[1]), math.hypot(iz[0] - ia[0], iz[1] - ia[1])
        if s % 2:                                          # chaflán: tres triángulos
            m = _en(a, z, L / 2)
            t = ((a, m, ia), (ia, m, iz), (m, z, iz))
        else:                                              # lado: dos triángulos en cada punta y una faceta larga
            d, e = min(L * .22, b * 3.2 + 8), min(Li * .34, b * 6.0 + 14)
            t = ((a, _en(a, z, d), ia), (ia, _en(a, z, d), _en(ia, iz, e)), (_en(a, z, d), _en(z, a, d * 1.7), _en(iz, ia, e * .7), _en(ia, iz, e)),
                 (_en(z, a, d * 1.7), iz, _en(iz, ia, e * .7)), (_en(z, a, d * 1.7), z, iz))
        q = (s + 4) % 8 if hundida else s
        for i, f in enumerate(t):
            larga = s % 2 == 0 and i == 2
            co = _tono(q, i, sem, cuerpo, clara, vivo, larga)
            if giro > .01:
                co = mezcla(co, _tono(q, i, sem + 11, mezcla(cuerpo, '#FFFFFF', .18), clara, 1.0, larga), giro)
            p.setBrush(mezcla(co, cuerpo, mate) if mate else co)
            p.drawPolygon(_pol(*f))
    if not clara and not mate and b >= 2:                  # la arista viva: un pelo de luz arriba y a la izquierda, y otro, cálido, abajo
        for (a, z), c2, o in (((O[7], O[0]), '#FFFFFF', .9), ((O[0], O[1]), '#FFFFFF', .50), ((O[6], O[7]), '#FFE9D2', .26), ((O[4], O[5]), '#FFD9B0', .34), ((O[2], O[3]), '#B9CCFF', .34)):
            p.setBrush(color(c2, o))
            n = .9 if abs(a[0] - z[0]) > abs(a[1] - z[1]) else 0.0
            u = (1 if z[0] > a[0] else -1) if n else 0
            p.drawPolygon(_pol(a, z, (z[0] - .9 * (not n) * (1 if z[1] > a[1] else -1), z[1] + .9 * u), (a[0] - .9 * (not n) * (1 if z[1] > a[1] else -1), a[1] + .9 * u)))


def _gema(p, r, c, b, mesa, cuerpo, sem, giro, clara, vivo, hundida, mate):
    """Todo menos el haz de la mesa. Sin `mesa`, solo el canto (el marco de un vídeo)."""
    p.setPen(Qt.PenStyle.NoPen)
    q, d = r.adjusted(b, b, -b, -b), max(.5, min(c, r.width() / 2, r.height() / 2) - .586 * b)
    s = _chaflan(r, c)
    if not mesa:
        s.addPath(_chaflan(q.adjusted(.5, .5, -.5, -.5), d))
    p.setBrush(QColor(mezcla(cuerpo, '#000000', .30)))     # debajo de las facetas: entre dos se ve una arista, no el fondo
    p.drawPath(s)
    _facetas(p, r, c, b, cuerpo, sem, giro, clara, vivo, hundida, mate)
    if mesa:
        p.setBrush(QColor(mesa))
        p.drawPath(_chaflan(q, d))


@lru_cache(maxsize=240)
@anota
def _placa(w, h, k, *datos):
    m = math.ceil(4 * k)
    im = QImage(w + 2 * m, h + 2 * m, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.translate(m, m)
    q.scale(k, k)
    _gema(q, QRectF(0, 0, w / k, h / k), *datos)
    q.end()
    return im, m


def _talla(p, r, c, b, mesa, corte='', cuerpo='', sem=0, giro=0.0, clara=False, vivo=0.0, hundida=False, mate=0.0, op=1.0):
    """Una pieza tallada: de un tirón si es pequeña; si no, las esquinas (donde está toda la talla) tal cual y los cantos lisos de en medio estirados."""
    if op <= .004 or r.width() < 3 or r.height() < 3:
        return
    r, k = _cuadra(p, r), _k(p)
    d = (c, b, mesa and QColor(mesa).name(), QColor(cuerpo or mesa).name(), sem, round(giro * 8) / 8, clara, round(vivo * 4) / 4, hundida, mate)
    w, h, lado = round(r.width() * k), round(r.height() * k), math.ceil(max((b * 3.2 + 8) * 4.6, (b * 6 + 14) * 3.0) + 2 * c) * k      # (con ese lado, la talla ya no se encoge)
    girada = abs(p.combinedTransform().m12()) > 1e-6
    W, H = (w, h) if girada else (min(w, round(lado)), min(h, round(lado)))
    im, m = _placa(W, H, k, *d)
    p.save()
    p.setOpacity(p.opacity() * op)
    if W == w and H == h:
        p.drawImage(r.adjusted(-m / k, -m / k, m / k, m / k), im, QRectF(im.rect()))
    else:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)   # (así dos trozos vecinos redondean igual y no queda rendija)
        t = []
        for g, G, u0, u1 in ((w, W, r.x(), r.right()), (h, H, r.y(), r.bottom())):
            z = G // 2 - round(6 * k) if g > G else G // 2
            t.append(((0, m + z, u0 - m / k, u0 + z / k), (m + z, m + G - z, u0 + z / k, u1 - z / k), (m + G - z, G + 2 * m, u1 - z / k, u1 + m / k)))
        for i, (x0, x1, u0, u1) in enumerate(t[0]):
            for j, (y0, y1, v0, v1) in enumerate(t[1]):
                if x1 > x0 and y1 > y0 and u1 > u0 and v1 > v0:
                    if i == j == 1:
                        if mesa:
                            p.fillRect(QRectF(u0, v0, u1 - u0, v1 - v0), QColor(mesa))
                    else:
                        p.drawImage(QRectF(u0, v0, u1 - u0, v1 - v0), im, QRectF(x0, y0, x1 - x0, y1 - y0))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if corte and mesa:                                     # la mesa, con el haz del estudio cruzándola: dos tonos casi iguales, canto limpio
        q = r.adjusted(b, b, -b, -b)
        x, s, a = q.x() + q.width() * (.56 + .16 * _azar(sem, 3)), q.height() * .55, min(q.width() * .30, 260.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(corte))
        p.drawPolygon(_pol((x, q.top()), (x + a, q.top()), (x + a + s, q.bottom()), (x + s, q.bottom())).intersected(_pol(*_ocho(q, max(.5, min(c, r.width() / 2, r.height() / 2) - .586 * b)))))
    p.restore()


def _arcoiris(p, x, y, w, h, op=1.0, sesgo=.8):
    """La luz partida: seis piezas planas, inclinadas, una junto a otra; la de cada color algo más ancha hacia el violeta (como en un prisma)."""
    if w < 2 or op <= .01:
        return
    p.setPen(Qt.PenStyle.NoPen)
    t, a = sum(range(8, 14)), x
    for i, c in enumerate(ESP):
        d = w * (8 + i) / t
        p.setBrush(color(c, op))
        p.drawPolygon(_pol((a, y), (a + d + .4, y), (a + d + .4 - h * sesgo, y + h), (a - h * sesgo, y + h)))
        a += d


@lru_cache(maxsize=4)
def _objeto(nombre):
    """La gema del GO, sacada de su shader sin las letras (2_recursos/pieles): el color y, aparte, la transparencia. Se lee una
    vez (unos milisegundos) y se pinta tal cual, a la escala que toque. None si falta el archivo."""
    from sfx_rules import base_recursos
    c, a = (QImage(str(base_recursos() / 'pieles' / (nombre + x))) for x in ('.jpg', '_a.jpg'))
    if c.isNull() or a.isNull():
        return None
    c = c.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    c.setAlphaChannel(a.convertToFormat(QImage.Format.Format_Grayscale8))
    return c


def _pon_objeto(p, nombre, c, d):
    """Lo pinta centrado en `c`, con `d` de lado: la imagen de 640 px o la de 1200, la que baste. False si no está."""
    im = _objeto(nombre + ('_2' if d * _k(p) > 820 else '_1')) or _objeto(nombre + '_1')
    if im is None:
        return False
    p.drawImage(_cuadra(p, QRectF(c.x() - d / 2, c.y() - d / 2, d, d)), im, QRectF(im.rect()))
    return True


def _destello(p, x, y, w, h, op=1.0, sesgo=.8):
    """La luz que devuelve una faceta encendida: blanca, con el color solo en los dos cantos (como las quemadas del GO)."""
    if w < 2 or op <= .01:
        return
    p.setPen(Qt.PenStyle.NoPen)
    a = x
    for c, d in DEST:
        d *= w / 100
        p.setBrush(color(c, op))
        p.drawPolygon(_pol((a, y), (a + d + .3, y), (a + d + .3 - h * sesgo, y + h), (a - h * sesgo, y + h)))
        a += d


def _estrella(p, c, R, op=1.0, giro=-12.0):
    """El destello del GO: cuatro puntas finísimas, dos largas."""
    if R < .6 or op <= .01:
        return
    p.save()
    p.translate(c)
    p.rotate(giro)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color('#FFFFFF', op))
    s = QPainterPath(QPointF(0, -R))
    for x, y in ((R * .72, 0), (0, R), (-R * .72, 0), (0, -R)):
        s.quadTo(QPointF(0, 0), QPointF(x, y))
    p.drawPath(s)
    p.drawEllipse(QPointF(0, 0), R * .13, R * .13)
    p.restore()


def _bloque(q, s, ancho, col):
    """El contorno grueso de una letra, de una pieza y sin huecos (ni el ojo de la «o» ni la boca de la «c»): por ahí no debe asomar el vídeo. Los huecos se buscan
    en pequeño (unir trazos es lento y crece con el tamaño) y se tapan; el borde de fuera es el trazo de verdad."""
    q.strokePath(s, QPen(QColor(col), ancho, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.BevelJoin))
    e = 30 / max(30.0, s.boundingRect().height())
    t, chico = QPainterPathStroker(), QTransform.fromScale(e, e).map(s)
    t.setWidth(ancho * e * .94)
    t.setCurveThreshold(.6)
    b = t.createStroke(chico)
    b.addPath(chico)
    b.setFillRule(Qt.FillRule.WindingFill)
    q.setPen(Qt.PenStyle.NoPen)
    q.setBrush(QColor(col))
    for v in b.simplified().toSubpathPolygons():
        q.drawPolygon(QTransform.fromScale(1 / e, 1 / e).map(v))


def _brillante(p, c, R, ang, luz=1.0, n=8, aplasta=1.0, fondo=True):
    """La gema del GO vista de frente: corona de 16 facetas y mesa. El color sale de hacia dónde mira cada una AHORA: al girar, se encienden y se apagan. Si es
    grande, por la mesa se ven las facetas del fondo y el octógono blanco del centro."""
    if R < 1:
        return
    p.setPen(Qt.PenStyle.NoPen)
    f, grande = 2 * math.pi / n, fondo and R >= 26

    def aro(ra, de=0.0):
        return [(c.x() + math.cos(ang + (i + de) * f) * R * ra, c.y() + math.sin(ang + (i + de) * f) * R * ra * aplasta) for i in range(n)]

    def tono(a, mas, apaga=0.0):
        co = QColor(PAL[int(math.degrees(ang + a * f) % 360 / 15 + mas) % 24])
        gris = mezcla(co, '#5A5550', .75)
        co = co if luz >= 1 else mezcla(mezcla(gris, '#1A1817', .35), gris, luz * 2) if luz < .5 else mezcla(gris, co, luz * 2 - 1)
        return mezcla(co, '#171412', apaga) if apaga else co
    O, T = aro(1.0), aro(.66 if grande else .54, .5)
    p.setBrush(QColor('#0D0C0C'))
    p.drawPolygon(_pol(*O))
    for i in range(n):
        j = (i + 1) % n
        for t, a, mas in (((O[i], O[j], T[i]), i + .5, 5), ((T[i], O[j], T[j]), i + 1.0, 0)):
            p.setBrush(tono(a, mas))
            p.drawPolygon(_pol(*t))
    if grande:
        C, D = aro(.25, .5), aro(.45, 0)
        p.setBrush(QColor('#1D1A18'))
        p.drawPolygon(_pol(*T))
        for i in range(n):
            j = (i + 1) % n
            for t, a, mas, ap in (((T[i], T[j], D[j]), i + 1.0, 9, .45), ((C[i], C[j], D[j]), i + 1.0, 16, .30), ((T[i], D[j], C[i]), i + .7, 0, .10), ((T[i], D[i], C[i]), i + .3, 13, .55)):
                p.setBrush(tono(a, mas, ap))
                p.drawPolygon(_pol(*t))
        T = C
    p.setBrush(QColor(HIELO) if luz >= 1 else mezcla('#8A847D', HIELO, luz))
    p.drawPolygon(_pol(*T))
