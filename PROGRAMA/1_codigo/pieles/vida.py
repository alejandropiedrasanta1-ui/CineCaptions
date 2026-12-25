# CineCaptions · By Cinema Productions
# 1_codigo/pieles/vida.py — v6.14: lo vivo de una piel: qué hace su fondo, cómo se traga un archivo, sus miniescenas y la física de sus controles.
"""
pieles/vida.py  (v6.14)
-----------------------
La segunda mitad del contrato de una piel (la primera, las piezas quietas, está en base.py). Cada `pieles/<apariencia>_vivo.py` define, a nivel de módulo, las que quiera de estas
funciones; `s` es siempre la Piel. `con_vida(piel)` se las pone como métodos; lo que falte sale de aquí, sobrio.

    GESTOS = {'nombre de pieza': [(segundos, f(s, p, z, e, u, azar))]}     una pieza del fondo hace lo suyo. `e` = (x, y, giro, escala, opacidad); z.pm, su dibujo. En u=0 y u=1
                                                                           tiene que estar exactamente como siempre
    PASAN = [(nombre, segundos, ancho(w, h, esc), alto(w, h, esc), f(s, p, r, u, esc, azar))]      algo cruza el hueco `r`; en u=0 y u=1 no se ve
    FISICA = {'pieza': {muelle, freno, bota, peso}, 'casilla': (rigidez, freno), 'interruptor': (rigidez, freno), 'boton': (rigidez, freno)}
    arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u)            un archivo encima de la ventana: `k` 0..1 la escena entra; `cerca` 0..1 abre la boca; `u` None, o 0..1 al tragar
    escena(s, p, r, clave, u, t, v)                                        miniescena cuadrada. u: 0-0,35 nace · hasta 0,8 vive · se va. `v` 0..1 = avance de una descarga
    abre(s, p, r, u)                                                       un menú abriéndose: prepara el pintor (recorte, escala) antes de pintar el panel en `r`
    fila(s, i, n, u) -> (dx, dy, opacidad, giro)                           cada opción de ese menú
    cifra(s, p, r, antes, ahora, u, fuente, tinta, alin)                   un número que cambia
    chispa(s, p, c, u, tam, azar)                                          lo pequeño: una letra escrita en un buscador, una casilla marcada
    tope(s, p, r, f, abajo)                                                el final de una lista: `f` 0..1 lo que se ha tirado de más
"""
import math
from functools import lru_cache, partial

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QTransform

from pieles.base import color, guarda_imagenes

CLAVES = ('guardado', 'copiado', 'descarga', 'sin_conexion', 'no_valido', 'activada', 'actualizacion', 'hecho', 'aviso', 'pregunta')
MALAS = ('sin_conexion', 'no_valido')                       # (las que acaban mal: su coreografía es otra)
NADA = Qt.PenStyle.NoPen


def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def tramo(u, a, b):
    return lim((u - a) / (b - a))


def sale(x):
    return 1 - (1 - lim(x)) ** 3


def entra(x):
    return lim(x) ** 3


def suave(x):
    x = lim(x)
    return x * x * (3 - 2 * x)


def bota(x, vueltas=2.4, freno=6.0):
    """0 → 1 pasándose y volviendo."""
    return 0.0 if x <= 0 else 1.0 if x >= 1.4 else 1 - math.exp(-freno * x) * math.cos(vueltas * math.pi * x)


def parabola(q):
    """Un salto: 0 en los extremos, 1 a la mitad."""
    return 4 * q * (1 - q)


def pm(p, z, x, y, k, giro=0.0, sx=1.0, sy=1.0):
    """El dibujo de una pieza del fondo, a mano (los gestos)."""
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(k * sx, k * sy)
    p.drawPixmap(QPointF(-z.ancho / 2, -z.alto / 2), z.pm)
    p.restore()


def suelto(i, s=0):
    """Un número entre 0 y 1, siempre el mismo para (i, s)."""
    x = math.sin(i * 127.1 + s * 311.7) * 43758.5453
    return x - math.floor(x)


K = 600.0                                                   # (se dibujan en grande y se reducen: Qt trocea las curvas al unir o restar, y a tamaño 1 salían a picos)
N = lambda x, y: QPointF(x * K, y * K)
R = lambda x, y, w, h: QRectF(x * K, y * K, w * K, h * K)


@lru_cache(maxsize=None)
def glifo(clave):
    """El dibujo de cada caso, de lado 1 y centrado: una sola silueta rellena, para que cada piel la haga en su material."""
    return QTransform().scale(1.0 / K, 1.0 / K).map(_glifo(clave))


def _glifo(clave):
    s = QPainterPath()
    s.setFillRule(Qt.FillRule.WindingFill)
    linea = lambda pts, g: s.addPath(_trazo(pts, g))
    if clave == 'guardado':                                 # el visto dentro de una bandeja: queda a buen recaudo
        linea([(-.42, .10), (-.42, .40), (.42, .40), (.42, .10)], .13)
        linea([(-.24, -.14), (-.05, .08), (.30, -.36)], .15)
    elif clave == 'copiado':                                # dos hojas
        a, b = QPainterPath(), QPainterPath()
        a.addRoundedRect(R(-.42, -.44, .56, .66), .09 * K, .09 * K)
        b.addRoundedRect(R(-.22, -.30, .74, .84), .12 * K, .12 * K)
        s = a.subtracted(b)
        c = QPainterPath()
        c.addRoundedRect(R(-.14, -.22, .56, .66), .09 * K, .09 * K)
        s = s.united(c).subtracted(_trazo([(-.02, .02), (.28, .02)], .085)).subtracted(_trazo([(-.02, .20), (.18, .20)], .085))
    elif clave == 'descarga':
        linea([(0, -.44), (0, .12)], .16)
        linea([(-.25, -.10), (0, .16), (.25, -.10)], .16)
        linea([(-.40, .40), (.40, .40)], .14)
    elif clave == 'sin_conexion':                           # un enchufe suelto
        a = QPainterPath()
        a.addRoundedRect(R(-.44, -.17, .30, .34), .09 * K, .09 * K)
        a.addRoundedRect(R(.16, -.17, .30, .34), .09 * K, .09 * K)
        s.addPath(a)
        linea([(-.16, -.08), (-.03, -.08)], .075)
        linea([(-.16, .08), (-.03, .08)], .075)
        linea([(-.50, 0), (-.44, 0)], .11)
        linea([(.46, 0), (.50, 0)], .11)
        linea([(.03, -.40), (.06, -.27)], .07)
        linea([(-.13, -.38), (-.07, -.27)], .07)
        linea([(.20, -.36), (.15, -.27)], .07)
    elif clave == 'no_valido':                              # un fotograma con su aspa
        a, b = QPainterPath(), QPainterPath()
        a.addRoundedRect(R(-.48, -.38, .96, .76), .12 * K, .12 * K)
        b.addRoundedRect(R(-.29, -.28, .58, .56), .06 * K, .06 * K)
        s = a.subtracted(b)
        for i in range(4):
            for x in (-.385, .385):
                h = QPainterPath()
                h.addRoundedRect(R(x - .035, -.285 + i * .165, .07, .08), .02 * K, .02 * K)
                s = s.subtracted(h)
        s = s.united(_trazo([(-.13, -.13), (.13, .13)], .11)).united(_trazo([(.13, -.13), (-.13, .13)], .11))
    elif clave == 'activada':                               # una llave
        a, b = QPainterPath(), QPainterPath()
        a.addEllipse(N(-.24, 0), .24 * K, .24 * K)
        b.addEllipse(N(-.26, 0), .095 * K, .095 * K)
        s = a.united(_trazo([(-.06, 0), (.44, 0)], .14)).united(_trazo([(.40, 0), (.40, .19)], .13)).united(_trazo([(.20, 0), (.20, .14)], .12)).subtracted(b)
    elif clave == 'actualizacion':                          # dos flechas que se persiguen
        for g in (0, 180):
            a = QPainterPath()
            a.arcMoveTo(R(-.34, -.34, .68, .68), 20 + g)
            a.arcTo(R(-.34, -.34, .68, .68), 20 + g, 125)
            t = QTransform().rotate(-g)
            s.addPath(_gorda(a, .135))
            s.addPath(t.map(_punta(.32, -.12, .23)))
    elif clave == 'hecho':
        linea([(-.34, .02), (-.10, .26), (.36, -.26)], .19)
    elif clave == 'aviso':
        linea([(0, -.38), (0, .08)], .20)
        s.addEllipse(N(0, .36), .115 * K, .115 * K)
    else:                                                   # pregunta
        a = QPainterPath(N(-.22, -.18))
        a.cubicTo(N(-.22, -.46), N(.26, -.46), N(.25, -.17))
        a.cubicTo(N(.25, .02), N(0, -.02), N(0, .15))
        s.addPath(_gorda(a, .17))
        s.addEllipse(N(0, .39), .11 * K, .11 * K)
    return s.simplified()


def _gorda(camino, grosor):
    from PySide6.QtGui import QPainterPathStroker
    k = QPainterPathStroker()
    k.setWidth(grosor * K)
    k.setCapStyle(Qt.PenCapStyle.RoundCap)
    k.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    k.setCurveThreshold(0.1)
    return k.createStroke(camino)


def _trazo(pts, grosor):
    a = QPainterPath(N(*pts[0]))
    for q in pts[1:]:
        a.lineTo(N(*q))
    return _gorda(a, grosor)


def _punta(x, y, d):
    a = QPainterPath(N(x - d, y - d * .10))
    a.lineTo(N(x + d * .72, y - d * .10))
    a.lineTo(N(x - d * .08, y + d * .95))
    a.closeSubpath()
    return a.united(_gorda(a, .05))


@guarda_imagenes(36)
def _telon(pinta, w, h, dpr, *datos):
    im = QImage(max(1, round(w * dpr)), max(1, round(h * dpr)), QImage.Format.Format_RGB32)
    im.setDevicePixelRatio(dpr)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    pinta(q, QRectF(0, 0, w, h), *datos)
    q.end()
    return im


def telon(p, r, pinta, *datos):
    """El fondo quieto y opaco de una escena a ventana completa: se pinta una vez por tamaño y luego solo se copia. pinta(q, r, *datos)."""
    p.drawImage(r.topLeft(), _telon(pinta, round(r.width()), round(r.height()), round(p.device().devicePixelRatioF(), 2), *datos))


def en(clave, x, y, lado, giro=0.0, sx=1.0, sy=1.0):
    """El dibujo de `clave`, ya en su sitio."""
    return QTransform(lado * sx, 0, 0, lado * sy, x, y).rotate(giro).map(glifo(clave))


# ---------------------------------------------------------------------------------------------------------------- lo de base (sobrio)
GESTOS, PASAN = {}, []
FISICA = {}


def arrastre(s, p, r, c, radio, k, cerca, pos, t, tipo, ext, u):
    """Un círculo de la piel que se abre y se traga el archivo."""
    p.fillRect(r, color(s.a.fondo[-1], 0.86 * k))
    q = radio * (0.9 + 0.12 * cerca) * suave(k)
    p.setPen(NADA)
    p.setBrush(QColor(s.a.acento))
    p.drawEllipse(c, q, q)
    p.setBrush(QColor(s.panel))
    p.drawEllipse(c, q * 0.80, q * 0.80)
    a = pos if u is None else QPointF(pos.x() + (c.x() - pos.x()) * suave(u), pos.y() + (c.y() - pos.y()) * suave(u))
    m = 0.62 * (1.0 if u is None else 1.0 - suave(u))
    if m > 0.02:
        archivo(s, p, a.x(), a.y() - 40 * k, 150 * m, tipo, ext)


def archivo(s, p, x, y, lado, tipo, ext, giro=0.0):
    """La ficha del archivo que se arrastra, con las piezas de la piel. Los tipos: video, audio, texto y no."""
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(lado / 150.0, lado / 150.0)
    from pieles.base import Estado
    q = QRectF(-75, -50, 150, 100)
    tinta = s.tarjeta(p, q, Estado(nivel=1, semilla=1))
    c = QColor(tinta.color if tinta else s.texto)
    p.setPen(NADA)
    p.setBrush(c)
    dibujo_de(p, tipo, 0, -4, 46, c)
    if ext:
        etiqueta(s, p, QRectF(18, 26, 50, 20), ext)
    p.restore()


def dibujo_de(p, tipo, x, y, lado, c):
    """Lo que lleva dentro: play, onda, renglones o aspa."""
    if tipo == 'video':
        t = QPainterPath(QPointF(x - lado * .30, y - lado * .40))
        t.lineTo(x + lado * .44, y)
        t.lineTo(x - lado * .30, y + lado * .40)
        t.closeSubpath()
        p.setPen(QPen(c, lado * .12, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(t)
        p.setPen(NADA)
    elif tipo == 'audio':
        for i, h in enumerate((.3, .7, 1.0, .5, .8, .35)):
            p.drawRoundedRect(QRectF(x - lado * .48 + i * lado * .17, y - lado * h / 2, lado * .10, lado * h), lado * .05, lado * .05)
    elif tipo == 'texto':
        for i, a in enumerate((1.0, .72, .86)):
            p.drawRoundedRect(QRectF(x - lado * a / 2, y - lado * .36 + i * lado * .28, lado * a, lado * .15), lado * .07, lado * .07)
    else:
        p.drawPath(QTransform(lado / K, 0, 0, lado / K, x, y).map(_trazo([(-.26, -.26), (.26, .26)], .2).united(_trazo([(.26, -.26), (-.26, .26)], .2))))


def etiqueta(s, p, r, ext):
    from qt_kit import fuente
    p.setPen(NADA)
    p.setBrush(QColor(s.a.acento))
    p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
    p.setPen(QColor(s.sobre(s.a.acento)))
    p.setFont(fuente(r.height() * .58, True))
    p.drawText(r, int(Qt.AlignmentFlag.AlignCenter), ext.lstrip('.').upper()[:5])


def escena(s, p, r, clave, u, t, v=None):
    k = suave(tramo(u, 0, .3)) * (1 - suave(tramo(u, .82, 1)))
    d = min(r.width(), r.height()) * 0.78 * k
    if d < 2:
        return
    p.setPen(NADA)
    p.setBrush(QColor(s.a.acento if clave not in MALAS else '#C4103C'))
    p.drawEllipse(r.center(), d / 2, d / 2)
    p.setBrush(QColor(s.sobre(s.a.acento) if clave not in MALAS else '#FFFFFF'))
    p.drawPath(en(clave, r.center().x(), r.center().y(), d * .52))


def abre(s, p, r, u):
    k = sale(u)
    p.setOpacity(p.opacity() * k)
    p.translate(0, -10 * (1 - k))


def fila(s, i, n, u):
    k = sale(tramo(u, .10 + .05 * min(i, 8), .55 + .05 * min(i, 8)))
    return 0.0, -8 * (1 - k), k, 0.0


def cifra(s, p, r, antes, ahora, u, fuente, tinta, alin):
    """Cada cifra que cambia sube y deja sitio a la nueva."""
    p.setFont(fuente)
    fm = QFontMetricsF(fuente)
    an = fm.horizontalAdvance(ahora)
    x = r.x() if alin & int(Qt.AlignmentFlag.AlignLeft) else r.right() - an if alin & int(Qt.AlignmentFlag.AlignRight) else r.center().x() - an / 2
    antes = antes.rjust(len(ahora))[-len(ahora):]
    k = suave(u)
    for i, c in enumerate(ahora):
        w = fm.horizontalAdvance(c)
        q = QRectF(x, r.y(), w + 2, r.height())
        if antes[i] == c or u >= 1:
            p.setPen(QColor(tinta))
            p.drawText(q, int(Qt.AlignmentFlag.AlignVCenter), c)
        else:
            p.save()
            s.una_cifra(p, q, antes[i], c, u, i, tinta) if hasattr(s, 'una_cifra') else _rueda(p, q, antes[i], c, k, tinta)
            p.restore()
        x += w


def _rueda(p, q, a, b, k, tinta):
    p.save()
    p.setClipRect(q.adjusted(-2, 0, 2, 0), Qt.ClipOperation.IntersectClip)
    p.setPen(QColor(tinta))
    p.drawText(q.translated(0, -q.height() * k), int(Qt.AlignmentFlag.AlignVCenter), a)
    p.drawText(q.translated(0, q.height() * (1 - k)), int(Qt.AlignmentFlag.AlignVCenter), b)
    p.restore()


def chispa(s, p, c, u, tam, azar=0):
    p.setPen(QPen(color(s.a.acento, 1 - u), max(1.0, tam * .07), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for i in range(6):
        a = i * math.tau / 6 + azar
        d = QPointF(math.cos(a), math.sin(a)) * tam
        p.drawLine(c + d * (.25 + .5 * sale(u)), c + d * (.35 + .6 * sale(u)))


def tope(s, p, r, f, abajo):
    a = r.height() * .9 * f
    q = QRectF(r.x() - r.width() * .1, r.bottom() - a if abajo else r.y() - a, r.width() * 1.2, 2 * a)
    p.setPen(NADA)
    p.setBrush(color(s.a.acento, .22 * f))
    p.drawEllipse(q)


# ---------------------------------------------------------------------------------------------------------------- ponerlo
METODOS = ('arrastre', 'escena', 'abre', 'fila', 'cifra', 'una_cifra', 'chispa', 'tope')


def con_vida(piel):
    """Le pone a la piel lo de su módulo _vivo (o lo sobrio de aquí)."""
    m = _modulo(piel.a.clave)
    piel.GESTOS = {k: [(d, partial(f, piel)) for d, f in v] for k, v in getattr(m, 'GESTOS', GESTOS).items()}
    piel.PASAN = [(n, d, a, b, partial(f, piel)) for n, d, a, b, f in getattr(m, 'PASAN', PASAN)]
    piel.FISICA = dict(getattr(m, 'FISICA', FISICA))
    for n in METODOS:
        f = getattr(m, n, None) or globals().get(n)
        if f is not None:
            setattr(piel, n, partial(f, piel))
    return piel


def _modulo(c):
    # (imports escritos, para que PyInstaller los vea)
    try:
        if c == 'plano':
            from pieles import plano_vivo as m
        elif c == 'agujero':
            from pieles import agujero_vivo as m
        elif c == 'metal':
            from pieles import metal_vivo as m
        elif c == 'enjambre':
            from pieles import enjambre_vivo as m
        elif c == 'autopista':
            from pieles import autopista_vivo as m
        elif c == 'cristal':
            from pieles import cristal_vivo as m
        elif c == 'astrolabio_vivo':
            from pieles import astrolabio_vivo as m
        elif c == 'garganta':
            from pieles import garganta_vivo as m
        elif c == 'helice':
            from pieles import helice_vivo as m
        elif c == 'fabrica':
            from pieles import fabrica_vivo as m
        else:
            return None
        return m
    except ImportError:
        return None
