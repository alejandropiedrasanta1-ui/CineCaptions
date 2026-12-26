# CineCaptions · By Cinema Productions
# 1_codigo/pieles/astrolabio_escena.py — v6.14: el Escenario de «Astrolabio vivo»: la esfera graduada con su esmalte que respira, el título de esmalte, la cúpula y las teclas.
"""
La parte de PielAstrolabio (astrolabio.py) que va a lo grande en cada página. El metal, el esmalte y las sombras se pintan una vez y se guardan; encima solo giran las marcas
grabadas (la luz se queda quieta, como en un torno de verdad), respira el resplandor y dos aros finos ruedan muy despacio por fuera.
"""
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QConicalGradient, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient, QTransform

from pieles.astrolabio_dibujo import ESM, GRABADO, HUESO, MENTA, NADA, ORO, brillo, capsula, cristal, esmalte, gema, halo, laton, oro, pinta_isla, pinta_tarjeta
from pieles.astrolabio_momentos import anillo, corona, romanos
from pieles.base import Tinta, color, mezcla, poner_placa, ruta
from pieles.trazos import disco_horneado, marcas, marco, renglones, rotulo

TAU = math.tau


def _redondo(c, R):
    return QRectF(c.x() - R, c.y() - R, 2 * R, 2 * R)


def _disco(c, R):
    s = QPainterPath()
    s.addEllipse(_redondo(c, R))
    return s


@lru_cache(maxsize=16)
def _torno(sube, tonos):
    """El brillo de un disco torneado, en una imagen pequeña que luego se estira: el degradado cónico de Qt cuesta diez veces más por punto que una textura."""
    n = 160
    im = QImage(n, n, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    g = QConicalGradient(QPointF(n / 2, n / 2), 0)
    for i in range(49):
        v = brillo(-TAU * i / 48) + sube
        g.setColorAt(i / 48, oro(v) if tonos is None else mezcla(*tonos, max(0.0, min(1.0, v / 100))))
    p = QPainter(im)
    p.fillRect(im.rect(), g)
    p.end()
    return im


def _cono(c, R, sube=0, tonos=None):
    b = QBrush(_torno(sube, tonos))
    b.setTransform(QTransform().translate(c.x() - R * 1.02, c.y() - R * 1.02).scale(R * 2.04 / 160, R * 2.04 / 160))
    return b


def _filo(p, c, R, a, abajo=False):
    """La luz en el canto de un aro: nace y se apaga sola."""
    d = R * (-0.75 if not abajo else 0.75)
    g = QLinearGradient(QPointF(c.x() + d, c.y() + d), c)
    g.setColorAt(0, color('#FFF8E4', a))
    g.setColorAt(1, color('#FFF8E4', 0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(g, 1.1))
    p.drawEllipse(_redondo(c, R))


def _aro(p, c, r0, r1, sube=0.0, tonos=None):
    """Un aro macizo con volumen: brillo de torno, los dos cantos matados y un filo de luz arriba."""
    q = marco(_disco(c, r1), _disco(c, r0))
    p.setPen(NADA)
    p.setBrush(_cono(c, r1, sube, tonos))
    p.drawPath(q)
    g, m = QRadialGradient(c, r1), 1 - r0 / r1
    for i, a in ((0, -0.55), (0.10, -0.22), (0.26, 0.16), (0.50, 0.05), (0.80, -0.06), (0.93, -0.34), (1, -0.70)):          # (menos: sombra; más: luz)
        g.setColorAt(1 - m + m * i, color('#FFF6DC' if a > 0 else '#120803', abs(a)))
    p.setBrush(g)
    p.drawPath(q)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(color('#0A0502', 0.9), 1.4))
    p.drawEllipse(_redondo(c, r1))
    p.drawEllipse(_redondo(c, r0))
    _filo(p, c, r1 - 1.6, 0.85)
    _filo(p, c, r0 + 1.6, 0.55, True)


def _corazon(p, c, R, rayos=60):
    """El esmalte sobre el sol torneado: rayos que se adivinan, luz que sale de dentro y el reflejo del cristal."""
    g = QRadialGradient(QPointF(c.x() + R * 0.16, c.y() + R * 0.26), R * 1.16)
    for i, t in ((0, '#2BD198'), (0.45, '#12966C'), (0.80, '#08543D'), (1, '#032A20')):
        g.setColorAt(i, QColor(t))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R))
    p.setBrush(_cono(c, R, 0, ('#4C02241A', '#4CCFFFEA')))
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)           # (sesenta gajos que se juntan en un punto: suavizarlos cuesta 100 ms y son casi transparentes)
    for i in range(rayos):
        a, b = TAU * i / rayos, TAU * (i + 0.5) / rayos
        p.drawPolygon(QPolygonF([QPointF(c.x() + R * k * math.cos(x), c.y() + R * k * math.sin(x)) for k, x in ((0.06, a), (0.985, a), (0.985, b), (0.06, b))]))
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(1, 7):
        p.setPen(QPen(color(MENTA, 0.10), 0.8))
        p.drawEllipse(_redondo(c, R * i / 7))
    g = QRadialGradient(c, R)
    for i, a in ((0.78, 0.0), (0.93, 0.38), (1, 0.85)):
        g.setColorAt(i, color('#010B08', a))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R))
    cristal(p, _redondo(c, R), R * 0.045, 0.9)


def _pinta_dial(p, r):
    """El disco entero, sin lo grabado: aro de las horas, aro de esmalte, rueda dentada y corazón. Está horneado en 2_recursos/pieles (hornear); esto es de donde sale."""
    c, R = r.center(), r.width() / 2
    _aro(p, c, R * 0.955, R, 4)
    _aro(p, c, R * 0.935, R * 0.957, 10, ('#04281D', '#35F0AE'))       # un hilo de esmalte encendido entre los dos latones
    _aro(p, c, R * 0.765, R * 0.937, -2)
    _aro(p, c, R * 0.665, R * 0.768, 0, ('#031A13', '#0F5C46'))
    _corona(p, c, R * 0.675, 96, 6)
    _aro(p, c, R * 0.585, R * 0.632, 8)
    _corazon(p, c, R * 0.588)


def _corona(p, c, R, n, sube):
    """Una rueda dentada con su cerco oscuro (dos rellenos: un trazo alrededor de cada diente cuesta cinco veces más)."""
    p.setPen(NADA)
    for k, b in ((1.0, QBrush(QColor('#0A0502'))), (1 - 1.1 / R, _cono(c, R, sube))):
        p.setBrush(b)
        p.drawPath(QTransform().translate(c.x(), c.y()).scale(R * k, R * k).map(corona(n)))


def hornear(carpeta, lado=1000):
    """Herramienta: vuelve a sacar la imagen del dial si se toca _pinta_dial."""
    im = QImage(lado, lado, QImage.Format.Format_RGB32)
    im.fill(QColor('#8A5A26'))
    p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    p.scale(lado / 564, lado / 564)
    _pinta_dial(p, QRectF(0, 0, 564, 564))
    p.end()
    im.save(str(carpeta) + '/astrolabio_vivo_dial.jpg', 'JPG', 91)


ALAMBRES = ((1.085, 1.150, -0.42, 0.46, 0.05, 'oro'), (1.045, 1.090, 0.66, 0.62, -0.06, 'hilo'))      # los dos aros finos: radios, eje, inclinación, giro y material


def _pinta_detras(p, r, d):
    """El resplandor y la mitad de los alambres que pasa por detrás."""
    c, R = r.center(), r.width() / 2
    g = QRadialGradient(c, R)
    for i, a in ((0.76, 0.46), (0.89, 0.16), (1.0, 0.0)):
        g.setColorAt(i, color(ESM[3], a))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R))
    p.translate(c)
    for r0, r1, eje, k, _, tipo in ALAMBRES:
        anillo(p, r0 * d / 2, r1 * d / 2, eje, k, 0, tipo, mitad=-1)


def _pinta_esfera(p, r):
    c, R = r.center(), r.width() / 2
    p.setPen(NADA)
    p.setBrush(color('#000000', 0.40))
    p.drawEllipse(_redondo(c + QPointF(0, R * 0.032), R))
    if not disco_horneado(p, c, R, 'astrolabio_vivo_dial'):
        _pinta_dial(p, r)


def _pinta_aliento(p, r):
    c, R = r.center(), r.width() / 2
    g = QRadialGradient(QPointF(c.x() + R * 0.1, c.y() + R * 0.2), R)
    for i, a in ((0, 0.75), (0.5, 0.42), (1, 0.0)):
        g.setColorAt(i, color('#6BFFCB', a))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R))


@lru_cache(maxsize=8)
def _grabado(R):
    """Lo grabado en el aro de las horas y en el de esmalte, a su tamaño (rotarlo es lo único que se hace en cada cuadro)."""
    T = QTransform.fromScale(R, R)
    a = QPainterPath(marcas(96, 0.905, 0.925, 0.0018))
    a.setFillRule(Qt.FillRule.WindingFill)
    a.addPath(marcas(24, 0.890, 0.925, 0.0036))
    a.addPath(marcas(12, 0.778, 0.788, 0.012))
    a.addPath(romanos(0.838, 0.072)[1])
    b = QPainterPath(marcas(60, 0.735, 0.757, 0.0024))
    b.setFillRule(Qt.FillRule.WindingFill)
    b.addPath(marcas(12, 0.688, 0.757, 0.0034))
    return T.map(a), T.map(b)


def _pinta_titulo(p, r, texto, familia):
    """Esmalte tabicado: la letra es esmalte claro dentro de un tabique ancho de latón, con un contorno de noche que la separa de cualquier video. La letra es fina: se
    engorda un poco por dentro y el tabique hace el resto."""
    a = r.height() / 1.62                                              # (la placa trae aire de más alrededor)
    q = rotulo(texto, familia, a * 0.86, r.width() - 60, 1.06).translated(r.center() + QPointF(0, a * 0.02))
    b = q.boundingRect()
    junta = lambda t, w: QPen(t, a * w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(junta(QColor('#020C09'), 0.255))
    p.setBrush(QColor('#020C09'))
    p.drawPath(q.translated(0, a * 0.026))
    g = QLinearGradient(b.topLeft(), QPointF(b.x() + b.height() * 0.55, b.bottom()))
    g.setSpread(QLinearGradient.Spread.ReflectSpread)
    for i, v in ((0, 98), (0.30, 84), (0.55, 46), (0.78, 34), (1, 70)):
        g.setColorAt(i, oro(v))
    p.setPen(junta(g, 0.160))
    p.drawPath(q)
    p.setPen(junta(QColor('#03150F'), 0.066))
    p.drawPath(q)
    g = QLinearGradient(b.topLeft(), b.bottomLeft())
    for i, t in ((0, '#FBFFFD'), (0.45, '#DDFFF0'), (0.75, '#8BF5CD'), (1, '#3FD6A2')):
        g.setColorAt(i, QColor(t))
    p.setPen(junta(g, 0.030))
    p.setBrush(g)
    p.drawPath(q)


def _pinta_cupula(p, r, estado):
    """El corazón del GO engastado: aro dentado, aro liso y cabujón. estado: 0 normal, 1 encendida, 2 apagada."""
    c, R = r.center(), r.width() / 2
    p.setPen(NADA)
    if estado < 2:
        for d, a in ((13, 0.05), (10, 0.07), (7, 0.10), (3.5, 0.15)):
            p.setBrush(color(ESM[3], a * (1 + 1.3 * estado)))
            p.drawEllipse(_redondo(c, R + d))
    p.setBrush(color('#000000', 0.45))
    p.drawEllipse(_redondo(c + QPointF(0, R * 0.05), R))
    _corona(p, c, R, 80, 12 if estado == 1 else 4)
    _aro(p, c, R * 0.80, R * 0.93, 2)
    _corazon(p, c, R * 0.80, 48)
    g = QRadialGradient(c, R * 0.80)                                   # el fondo de la letra: más hondo, para que se lea
    for i, a in ((0, 0.62), (0.62, 0.50), (0.95, 0.0)):
        g.setColorAt(i, color('#04402E', a * (0.95 if estado == 1 else 1)))
    p.setPen(NADA)
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R * 0.80))
    if estado == 2:
        p.setBrush(color('#17241F', 0.62))
        p.drawEllipse(_redondo(c, R))


def _pinta_tecla(p, r, estado):
    """Una corona de reloj: canto moleteado y esmalte dentro; encendida, esmeralda."""
    c, R = r.center(), r.width() / 2
    if estado:
        halo(p, lambda d: ruta(_redondo(c, R - d), 999), ESM[3] if estado > 1 else ORO[2], 0.34 if estado > 1 else 0.16, 4, 2.4)
    p.setPen(NADA)
    p.setBrush(color('#000000', 0.50))
    p.drawEllipse(_redondo(c + QPointF(0, R * 0.09), R))
    _corona(p, c, R, 56 if R > 20 else 32, 6 if estado else 0)
    p.setPen(QPen(color(GRABADO, 0.65), 1.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(_redondo(c, R * 0.885))
    g = QRadialGradient(QPointF(c.x() + R * 0.14, c.y() + R * 0.30), R * 0.98)
    for i, t in zip((0, 0.6, 1), {0: ('#1D4A3C', '#123229', '#081A15'), 1: ('#276350', '#17443A', '#0A231C'), 2: ('#12916A', '#0B7050', '#053B2B')}[estado]):
        g.setColorAt(i, QColor(t))
    p.setPen(QPen(QColor('#0A0502'), 1.3))
    p.setBrush(g)
    p.drawEllipse(_redondo(c, R * 0.81))
    cristal(p, _redondo(c, R * 0.81), R * 0.075, 0.55 + 0.35 * (estado > 1))


class EscenaAstrolabio:
    def pedestal(self, p, r, e):
        """El astrolabio del GO de frente: las horas y la escala de esmalte giran al revés una de otra, el corazón respira y dos aros ruedan por fuera."""
        d, t = 4 * round(r.width() / 4), e.t                           # (de cuatro en cuatro: al mover la ventana no se rehace a cada píxel)
        c = QPointF(round(r.center().x()), round(r.center().y()))
        R, o = d / 2, p.opacity()
        poner_placa(p, _redondo(c, 2 * round(d * 0.295)), _pinta_detras, d)
        poner_placa(p, _redondo(c, R), _pinta_esfera)
        p.setOpacity(o * (0.34 + 0.30 * math.sin(t * 1.1)))
        poner_placa(p, _redondo(c, 2 * round(R * 0.294)), _pinta_aliento)
        p.setOpacity(o)
        horas, escala = _grabado(R)
        p.save()
        p.translate(c)
        p.setPen(NADA)
        g = math.degrees(t * 0.030)
        p.setBrush(QColor('#0B4A36'))
        p.drawPath(QTransform().rotate(g).map(horas))
        p.setBrush(oro(86))
        p.drawPath(QTransform().rotate(-g * 1.7).map(escala))
        for r0, r1, eje, k, v, tipo in reversed(ALAMBRES):
            anillo(p, r0 * R, r1 * R, eje, k, v * t, tipo, mitad=1, n=24)
        p.restore()

    def carta(self, p, r, e):
        self._capas(p, r, e, pinta_tarjeta, False, 0)
        return Tinta(self.texto)

    AIRE_NOMBRE = (0, 5, 5)                                            # (el latón, debajo)

    def hueco_carta(self, r):
        pie = max(26.0, r.height() * 0.15)
        return QRectF(r.x() + 6, r.y() + 6, r.width() - 12, r.height() - pie - 8)

    def cupula(self, p, r, e, lineas, fuente):
        c, R, hi = QPointF(round(r.center().x()), round(r.center().y())), 2 * round(r.width() / 4), max(e.encima, e.elegido) if e.activo else 0.0
        q, o = _redondo(c, R), p.opacity()
        for estado, k in ((0 if e.activo else 2, 1.0), (1, hi)):
            if k > 0.01:
                p.setOpacity(o * k)
                poner_placa(p, q, _pinta_cupula, estado)
        p.setOpacity(o)
        p.setPen(NADA)
        p.setBrush(QColor(GRABADO))
        p.drawPath(QTransform().translate(c.x(), c.y()).rotate(e.t * 5).scale(R, R).map(marcas(48, 0.845, 0.895, 0.0070)))
        if e.activo:                                                   # el índice: una gema que da la vuelta
            a = TAU * (e.t * 0.06 % 1.0)
            gema(p, c.x() + R * 0.866 * math.sin(a), c.y() - R * 0.866 * math.cos(a), R * 0.036, ESM[3], 1.5)
        if e.pulsado > 0.01:
            p.setPen(NADA)
            p.setBrush(color('#00140D', 0.40 * e.pulsado))
            p.drawEllipse(_redondo(c, R * 0.80))
        renglones(p, c + QPointF(0, 2 * e.pulsado), R * 1.22, R * 0.98, lineas, fuente, QColor('#FFFFFF' if e.activo else '#A9BAB2'), color('#01120C', 0.75), 1.5)

    def tecla(self, p, r, e):
        dn = 1.6 * e.pulsado
        self._capas(p, r.translated(0, dn), e, _pinta_tecla)
        return Tinta('#FFFFFF' if e.elegido > 0.5 else HUESO, 0.0, dn)

    def muelle(self, p, r, e):
        self._capas(p, r, type(e)(), pinta_isla)
        return Tinta('#E9EFE2')

    def titulo(self, p, r, texto, fuente, e):
        a = round(r.height() * 0.31)
        poner_placa(p, QRectF(round(r.x()) - 30, round(r.y()) - a, r.width() + 60, r.height() + 2 * a), _pinta_titulo, texto, fuente.family())

    # ---- las pequeñas que vinieron con él
    def redonda(self, p, r, e):
        """La casilla redonda: un engaste vacío, o con su cabujón."""
        c, R = r.center(), r.width() / 2
        p.setPen(NADA)
        p.setBrush(QColor('#123A2E' if e.encima > 0.5 else '#05140F'))
        p.drawEllipse(_redondo(c, R - 1))
        laton(p, lambda d: ruta(_redondo(c, R - d), 999), r, max(2.0, R * 0.2), max(e.encima, 0.6 * e.elegido))
        if e.elegido > 0.02:
            gema(p, c.x(), c.y(), R * 0.42 * e.elegido, ESM[3], 1.4)

    def riel(self, p, r, e):
        """Un selector: la ranura por la que corre el cabujón."""
        poner_placa(p, r, _pinta_riel, 0)
        return Tinta('#BFD8CC')

    def opcion(self, p, r, e):
        if e.elegido > 0.01:
            o = p.opacity()
            p.setOpacity(o * e.elegido)
            poner_placa(p, r, _pinta_opcion, 0)
            p.setOpacity(o)
        elif e.encima > 0.01:
            p.setPen(NADA)
            p.setBrush(color(ESM[2], 0.32 * e.encima))
            p.drawPath(ruta(r, 999))
        return Tinta('#FFFFFF' if e.elegido > 0.5 else self.texto if e.activo else '#8FA39A')


def _pinta_riel(p, r, _):
    forma = lambda d: capsula(r, d)
    p.setPen(NADA)
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    g.setColorAt(0, QColor('#030D0A'))
    g.setColorAt(1, QColor('#0C2A21'))
    p.setBrush(g)
    p.drawPath(forma(1))
    laton(p, forma, r, 1.6)


def _pinta_opcion(p, r, _):
    forma = lambda d: capsula(r, d)
    esmalte(p, forma(1), r, ESM[:3], 0.3)
    laton(p, forma, r, 1.8, 0.4)
