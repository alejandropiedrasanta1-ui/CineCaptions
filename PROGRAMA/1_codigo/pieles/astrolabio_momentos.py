# CineCaptions · By Cinema Productions
# 1_codigo/pieles/astrolabio_momentos.py — v6.14: lo que se mueve en grande con «Astrolabio vivo»: aros que encajan, el diafragma, la carga y la celebración.
"""
La parte de PielAstrolabio (astrolabio.py) que es movimiento. Los aros son de verdad en tres dimensiones (se inclinan sobre un eje y pasan por detrás y por delante del
esmalte), pero pintados a facetas de color plano: es lo que aguanta 60 cuadros por segundo a pantalla completa, y el latón torneado brilla justo así.
"""
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient, QTransform

from pieles.astrolabio_dibujo import (ESM, GEMAS, GRABADO, HUESO, NADA, NOCHE, ORO, REDONDO, brillo, gema, halo, laton, oro, rombo)
from pieles.base import color, mezcla, placa, poner_placa, ruta
from pieles.trazos import azar, cartel, hora, letra, marcas, sale, salta, tramo

SUAVE = QPainter.RenderHint.Antialiasing
TAU = math.tau


# ---------------------------------------------------------------- piezas de reloj (radio 1, guardadas)
@lru_cache(maxsize=8)
def _circulo(n):
    return [(math.cos(TAU * i / n), math.sin(TAU * i / n)) for i in range(n + 1)]


@lru_cache(maxsize=24)
def _media(n, a, b, ancho):
    """Las marcas de media esfera (la de delante, y > 0): como se repiten cada paso, girar es correrlas menos de una."""
    s = QPainterPath()
    s.setFillRule(Qt.FillRule.WindingFill)
    for i in range(n // 2):
        x, y, k = math.cos(TAU * i / n), math.sin(TAU * i / n), 1.0 if i % 5 else 1.7
        d = a if i % 5 else a - (b - a) * 0.55
        s.addPolygon(QPolygonF([QPointF(x * d - y * ancho * k, y * d + x * ancho * k), QPointF(x * b - y * ancho * k, y * b + x * ancho * k),
                                QPointF(x * b + y * ancho * k, y * b - x * ancho * k), QPointF(x * d + y * ancho * k, y * d - x * ancho * k)]))
        s.closeSubpath()
    return s


@lru_cache(maxsize=8)
def romanos(radio, alto):
    """Las doce horas, cada una en su sitio mirando hacia fuera."""
    f, todas = [], QPainterPath()
    for i, s in enumerate(('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        f.append(QTransform().rotate(30 * i).translate(0, -radio).scale(alto, alto).map(hora(s)))
        todas.addPath(f[-1])
    return f, todas


@lru_cache(maxsize=4)
def corona(n):
    """Una rueda dentada de dientes finos (hueca: lo de dentro lo tapa el esmalte)."""
    q = []
    for i in range(n):
        for d, r in ((0.10, 0.955), (0.32, 1.0), (0.62, 1.0), (0.84, 0.955)):
            a = TAU * (i + d) / n
            q.append(QPointF(r * math.cos(a), r * math.sin(a)))
    s = QPainterPath()
    s.addPolygon(QPolygonF(q))
    s.closeSubpath()
    s.addPolygon(QPolygonF([QPointF(0.90 * x, 0.90 * y) for x, y in _circulo(96)]))
    return s


@lru_cache(maxsize=96)
def _facetas(razon, n):
    """Las facetas de un aro de radio 1 (razon = radio de dentro): el cerco oscuro de cada mitad, las caras y su bisel. Guardadas: animar un aro es solo girar y escalar."""
    k = max(2, 80 // n)                                                # (trozos de arco por faceta: el canto sale redondo aunque haya pocas)
    cs, g = _circulo(n * k), 1 - razon
    a, b, m = razon + g * 0.07, 1 - g * 0.07, razon + g * 0.24
    arco = lambda d, i, j: [QPointF(d * x, d * y) for x, y in cs[i:j + 1]]
    banda = lambda d0, d1, i, j: QPolygonF(arco(d1, i, j) + arco(d0, i, j)[::-1])
    cerco = {q: banda(razon, 1, *z) for q, z in ((0, (0, k * n)), (1, (0, k * n // 2)), (-1, (k * n // 2, k * n)))}
    return cerco, [banda(m, b, k * i, k * i + k) for i in range(n)], [banda(a, m, 2 * k * i, 2 * k * i + 2 * k) for i in range(n // 2)]


BRILLO = tuple(brillo(math.radians(i)) for i in range(360))            # (calculado una vez: se consulta cientos de veces por cuadro)


@lru_cache(maxsize=1024)
def _pincel(que, v):
    """Los colores de las facetas, ya hechos pincel."""
    if que == 'oro':
        return QBrush(oro(v))
    if que == 'esmalte':
        return QBrush(mezcla('#04231A', ESM[1], v / 90))
    return QBrush(mezcla('#064A36' if que else '#075B42', '#12946B', v / 118))     # los rayos del corazón, alternos


def anillo(p, r0, r1, eje, c, giro, tipo, mitad=0, n=36):
    """Un aro graduado entre los radios r0 y r1, inclinado sobre `eje` (c = coseno de la inclinación). tipo: 'oro', 'horas' o 'esmalte'; sin marcas, 'liso' e 'hilo'.
    mitad: 0 entero, 1 delante, -1 detrás."""
    if r1 < 2 or abs(c) < 0.012:
        return
    if tipo in ('esmalte', 'hilo'):                                    # (oscuro y casi liso: con la mitad de facetas basta)
        n = 16
    if c < 0 and mitad:                                                # vuelto del revés: lo de delante es la otra mitad
        mitad = -mitad
    cerco, caras, biseles = _facetas(round(r0 / r1, 2 if r1 < 320 else 3), n)
    p.save()
    p.setPen(NADA)
    p.rotate(math.degrees(eje))
    p.scale(r1, r1 * c)
    p.setBrush(QColor('#0D0703'))
    p.drawPolygon(cerco[mitad])
    tumbo, q = 360 * 9 + math.degrees(eje + (1 - abs(c)) * 1.4), 'esmalte' if tipo in ('esmalte', 'hilo') else 'oro'
    for i in range(*{0: (0, n), 1: (0, n // 2), -1: (n // 2, n)}[mitad]):         # la cara y, por dentro, su bisel (con la luz al revés)
        v = BRILLO[int((i + 0.5) * 360 / n + tumbo) % 360]
        p.setBrush(_pincel(q, v))
        p.drawPolygon(caras[i])
        if not i % 2:
            p.setBrush(_pincel('oro', max(16, 96 - v)))
            p.drawPolygon(biseles[i // 2])
    if tipo not in ('liso', 'hilo'):
        g, k = 1 - r0 / r1, 90 if r1 > 150 else 60
        p.setBrush(oro(82) if tipo == 'esmalte' else QColor(GRABADO))
        s = _media(k, round(1 - 0.36 * g, 2), round(1 - 0.13 * g, 2), 0.0022 if k == 90 else 0.0036)
        d = math.degrees(giro) % (360 / k * 5)
        for q in {0: (0, 180), 1: (0,), -1: (180,)}[mitad]:
            p.drawPath(QTransform().rotate(d + q).map(s))
        if tipo == 'horas' and g * r1 > 26:
            p.setBrush(QColor('#0A5A41'))
            T, (horas, todas) = QTransform().rotate(math.degrees(giro)), romanos(round(1 - 0.545 * g, 2), round(0.30 * g, 2))
            for i, q in enumerate(horas) if mitad else ((0, todas),):
                if not mitad or (math.sin(TAU * i / 12 - TAU / 4 + giro) >= 0) == (mitad > 0):
                    p.drawPath(T.map(q))
    p.restore()


@lru_cache(maxsize=4)
def _gajos(n):
    cs = _circulo(n * 2)
    return [QPolygonF([QPointF(0, 0)] + [QPointF(*q) for q in cs[2 * i:2 * i + 3]]) for i in range(n)]


def sol(p, R, giro, n=48):
    """El corazón: esmalte sobre un torneado de rayos, con la misma lengua de luz que el latón."""
    p.save()
    p.setPen(NADA)
    p.rotate(math.degrees(giro))
    p.scale(R, R)
    o = 360 * 9 + math.degrees(giro)
    for i, q in enumerate(_gajos(n)):
        p.setBrush(_pincel(i % 2, BRILLO[int((i + 0.5) * 360 / n + o) % 360]))
        p.drawPolygon(q)
    p.restore()


def _pinta_titulo(p, r, s, familia, w, h):
    """El nombre, en latón claro incrustado: sombra honda debajo y la cara con la luz de arriba."""
    q = cartel(s, familia, w, h, 1.35, 1.2)
    q = q.translated(-q.boundingRect().topLeft())
    d = max(2.0, h * 0.030)
    p.setPen(QPen(QColor('#02110C'), d * 1.1 + h * 0.022, Qt.PenStyle.SolidLine, REDONDO, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor('#02110C'))
    p.drawPath(q.translated(d * 0.5, d * 0.9))
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    for i, c in ((0, '#FFFDF4'), (0.45, '#FFEFC6'), (0.52, '#F3CB7E'), (1, '#FFE3A6')):
        g.setColorAt(i, QColor(c))
    p.setPen(QPen(g, h * 0.022, Qt.PenStyle.SolidLine, REDONDO, Qt.PenJoinStyle.RoundJoin))       # (la letra de esta apariencia es fina: se engorda)
    p.setBrush(g)
    p.drawPath(q)


def _pinta_reloj(p, r, R1):
    """Los cinco aros ya encajados alrededor del esmalte (la celebración, quieta)."""
    p.translate(r.center())
    for i in range(4, -1, -1):
        anillo(p, *_aro(i, R1), 0, 1, 0.13 * i, ('esmalte', 'oro', 'esmalte', 'horas', 'oro')[i])
    p.setPen(NADA)
    p.setBrush(oro(50))
    p.drawPath(QTransform.fromScale(R1 * 0.53, R1 * 0.53).map(corona(64)))
    sol(p, R1 * 0.49, 0)
    laton(p, lambda d: ruta(QRectF(-R1 * 0.5 + d, -R1 * 0.5 + d, R1 - 2 * d, R1 - 2 * d), 9999), QRectF(-R1 * 0.5, -R1 * 0.5, R1, R1), R1 * 0.032)


def _aro(i, R):
    b = (0.50, 0.60, 0.70, 0.78, 0.93, 1.0)
    return R * b[i], R * b[i + 1] + 1


def _pinta_esfera(p, r, _):
    """El aro de la carga."""
    R = r.width() / 2
    forma = lambda d: ruta(r.adjusted(d, d, -d, -d), 9999)
    p.setPen(NADA)
    p.setBrush(QColor('#05140F'))
    p.drawPath(forma(1))
    laton(p, forma, r, max(3.0, R * 0.17))
    p.setPen(NADA)
    p.setBrush(QColor(GRABADO))
    p.translate(r.center())
    p.drawPath(QTransform.fromScale(R, R).map(marcas(36 if R > 26 else 24, 0.86, 0.94, 0.010 if R > 26 else 0.016)))


class MomentosAstrolabio:
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.86, 0.62, 2.1

    def transicion(self, p, r, u, sentido, titulo, fuente):
        """Los aros salen del centro dando vueltas, cada uno a lo suyo, y encajan hasta tapar la ventana; luego se cierra un diafragma sobre el nombre y se abre."""
        if u <= 0.001 or u >= 0.999:
            return
        W, H, s = r.width(), r.height(), 1 if sentido >= 0 else -1
        D, R0 = math.hypot(W, H) / 2, min(0.60 * H, 0.42 * W)
        radio = lambda i: R0 + (D * 1.03 - R0) * (0, 0.30, 0.44, 0.78, 1.0)[i]
        tipos = ('horas', 'esmalte', 'oro', 'esmalte')
        p.save()
        p.setClipRect(r, Qt.ClipOperation.IntersectClip)
        p.translate(r.center())
        p.setRenderHint(SUAVE, False)                                  # (a pantalla completa y girando: no se ve y cuesta cuatro veces más)
        p.setPen(NADA)
        if u <= 0.55:
            k = min(1.0, u / 0.45)
            if k < 0.92:                                               # (después lo tapan los aros: montan unos sobre otros sin rendija)
                p.fillRect(QRectF(-W / 2, -H / 2, W, H), color(NOCHE, 0.72 * tramo(k, 0, 0.45)))
            aros = []
            for i in range(4):
                a = tramo(k, 0.035 * i, 0.60 + 0.085 * i)
                if a > 0:
                    g = 1 if i % 2 else -1
                    z = 0.16 + 0.84 * salta(sale(a) ** 0.85, 1.0)
                    aros.append((radio(i) * z * 0.99, radio(i + 1) * z * 1.004, (0.5 + 1.1 * i) * s + g * (1 - a) * 1.6, math.cos((1 - a) ** 1.6 * (1.30 + 0.22 * i)) if a < 1 else 1.0,
                                 g * s * (1 - sale(a)) * 5.0 + 0.2 * i, tipos[i]))
            for a in reversed(aros):
                anillo(p, *a, mitad=0 if a[3] > 0.999 else -1)
            z = max(0.0, salta(tramo(k, 0.06, 0.80), 0.9)) if k < 0.80 else 1.0      # (siempre por dentro de los aros, como en el GO)
            self._corazon(p, R0 * z, s * (1 - sale(tramo(k, 0, 0.9))) * 2.6, k > 0.9)
            for a in reversed(aros):
                if a[3] <= 0.999:
                    anillo(p, *a, mitad=1)
            self._nombre(p, R0, H, salta(tramo(k, 0.34, 0.86), 1.3), titulo, fuente, k > 0.94)
            f = tramo(k, 0.84, 1)
            if 0 < f < 1:                                              # el chasquido al encajar
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(mezcla(ESM[4], ESM[3], f), 1 + 14 * (1 - f)))
                p.drawEllipse(QPointF(0, 0), R0 * (1 + 0.55 * sale(f)), R0 * (1 + 0.55 * sale(f)))
        else:
            k = (u - 0.55) / 0.45
            hoyo = D * 1.16 * tramo(k, 0.26, 1) ** 1.9
            Rb = R0 * 1.13 * sale(tramo(k, 0, 0.26)) if k < 0.26 else hoyo + R0 * (1.13 - 0.60 * tramo(k, 0.26, 0.9))
            f = max(1.0, Rb / R0 / 1.13)
            for i in range(3, -1, -1):
                if (radio(i) * f - 3) < D:
                    anillo(p, radio(i) * f * 0.99, radio(i + 1) * f * 1.004, (0.5 + 1.1 * i) * s, 1.0, (1 if i % 2 else -1) * -s * 2.6 * k * k + 0.2 * i, tipos[i])
            if k < 0.27:
                self._corazon(p, R0, -s * 0.9 * k * k, True)
                self._nombre(p, R0, H, 1.0, titulo, fuente, True)
            self._diafragma(p, hoyo, Rb, s * (0.4 + 1.5 * k))
        p.restore()

    def _corazon(self, p, R, giro, quieto):
        if R < 3:
            return
        p.setPen(NADA)
        p.setBrush(QColor('#0D0703'))
        p.drawPath(QTransform().rotate(-math.degrees(giro) * 0.7).scale(R * 1.058, R * 1.058).map(corona(90)))
        p.setBrush(oro(56))
        p.drawPath(QTransform().rotate(-math.degrees(giro) * 0.7).scale(R * 1.050, R * 1.050).map(corona(90)))
        anillo(p, R * 0.955, R * 1.005, 0, 1, 0, 'liso', n=32)
        sol(p, R * 0.957, giro)

    def _nombre(self, p, R, H, z, titulo, fuente, quieto):
        w, h = round(R * 1.62), round(min(H * 0.34, R * 0.56))
        q = cartel(titulo, fuente.family(), w, h, 1.35, 1.2)
        b = q.boundingRect()
        if z <= 0.02:
            return
        if quieto:
            poner_placa(p, QRectF(-math.ceil(b.width()) / 2, -math.ceil(b.height()) / 2, math.ceil(b.width()), math.ceil(b.height())), _pinta_titulo, titulo, fuente.family(), w, h)
        else:
            d, T = h * 0.030, QTransform.fromScale(z, z)
            for c, x, y in (('#02110C', d * 0.8, d * 1.3), ('#FBE0A4', 0, 0)):
                p.setPen(QPen(QColor(c), h * 0.022 * z))
                p.setBrush(QColor(c))
                p.drawPath(T.map(q).translated(x, y))
            p.setPen(NADA)
        a = R * 0.50 * z                                               # la regla de debajo, con su rombo
        y = max(b.height() / 2 + R * 0.11, R * 0.34) * z
        p.setBrush(oro(74))
        p.drawRect(QRectF(-a, y - R * 0.004, a * 0.88, R * 0.008))
        p.drawRect(QRectF(a * 0.12, y - R * 0.004, a * 0.88, R * 0.008))
        p.drawPolygon(rombo(0, y, R * 0.034 * z, R * 0.022 * z))

    def _diafragma(self, p, h, R, giro):
        """Nueve hojas de latón alrededor de un hueco de radio h: el obturador que cierra el GO."""
        n, pt = 9, lambda a, d: QPointF(d * math.cos(a), d * math.sin(a))
        V, E = [], []
        for i in range(n):
            a = giro + TAU * i / n
            t = a - math.pi / n + math.pi / 2
            dot = h * math.cos(a - t)
            L = -dot + math.sqrt(max(0.0, dot * dot - h * h + R * R))
            v, d = pt(a, h), pt(t, L)
            V.append(v)
            E.append(v + d)
        for i in range(n):
            j = (i + 1) % n
            v = brillo(giro + TAU * (i + 0.5) / n + 0.6)
            p.setPen(NADA)
            p.setBrush(oro(max(10, v * 0.92)))
            p.drawPolygon(QPolygonF([V[i], V[j], E[j], E[i]]))
            q = E[i] + (E[j] - E[i]) * 0.10                            # el bisel de cada hoja: donde coge la luz
            p.setBrush(oro(min(100, v + 34)))
            p.drawPolygon(QPolygonF([V[i], E[i], q, V[i] + (V[j] - V[i]) * 0.05]))
            p.setPen(QPen(QColor('#1A0E05'), 2.4))
            p.drawLine(V[i], E[i])
        if h > 2:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(ESM[3]), min(9.0, 2 + h * 0.03)))
            p.drawPolygon(QPolygonF(V))

    def golpe(self, p, centro, u, tam, semilla=0):
        """Un destello de cuatro puntas, tres aros que se abren rodando y las gemas que saltan del engaste."""
        if u <= 0 or u >= 1:
            return
        k, f = sale(u), 1 - tramo(u, 0.30, 1) ** 1.6
        p.save()
        p.setRenderHint(SUAVE, p.device().devicePixelRatioF() < 1.75)
        p.translate(centro)
        e = [(tam * (0.10 + (0.50 + 0.17 * i) * k), i) for i in range(3)]
        arg = lambda R, i: (R * (1 - 0.20 * f), R, semilla + 1.1 * i + (1.8 - 0.5 * i) * k, math.cos(1.25 - (1.15 + 0.10 * i) * k), 3 * k, ('oro', 'esmalte', 'oro')[i])
        for R, i in reversed(e):
            if f > 0.03:
                anillo(p, *arg(R, i), mitad=-1)
        z = tam * 0.62 * math.sin(math.pi * min(1.0, u / 0.55)) if u < 0.55 else 0
        if z > 1:                                                      # el destello
            p.save()
            p.rotate(45 * k)
            for c, a, b in ((ESM[3], 1.0, 0.13), ('#FFFFFF', 0.62, 0.085)):
                p.setPen(NADA)
                p.setBrush(QColor(c))
                q = [QPointF(z * (a if i % 2 == 0 else b) * math.cos(TAU * i / 8), z * (a if i % 2 == 0 else b) * math.sin(TAU * i / 8)) for i in range(8)]
                p.drawPolygon(QPolygonF(q))
            p.restore()
        for R, i in reversed(e):
            if f > 0.03:
                anillo(p, *arg(R, i), mitad=1)
        for i in range(12):
            a = TAU * (i + 0.6 * azar(i + semilla * 5)) / 12
            q = sale(tramo(u, 0.06 * azar(i + 2), 1))
            d, w = tam * (0.12 + (0.55 + 0.30 * azar(i + semilla)) * q), tam * (0.034 + 0.030 * azar(i + 7)) * (1 - tramo(u, 0.45, 1) ** 2)
            if w < 0.4:
                continue
            x, y = d * math.cos(a), d * math.sin(a)
            p.setPen(QPen(oro(88), max(0.8, w * 0.22)))
            p.setBrush(QColor(GEMAS[(i + semilla) % 5]))
            p.drawPolygon(rombo(x, y, w * abs(math.cos(6 * u + i)) + 0.4, w * 1.35))
        p.restore()

    def cargando(self, p, r, e, v=None):
        """Un reloj de laboratorio: la aguja de esmalte recorre la esfera y, dentro, dos aros ruedan alrededor de la gema (o el tanto por ciento)."""
        t, c = e.t, r.center()
        h = 2 * (min(r.height(), r.width() * 0.9) // 2)
        R = h / 2
        if r.width() > h * 1.5:                                        # la regla que pasa por detrás
            w, paso = r.width() / 2, 7.0
            for i in range(int(w / paso) * 2 + 2):
                x = (i * paso + t * 16) % (2 * w) - w
                if abs(x) < R:
                    continue
                n = round((x - t * 16) / paso) % 5
                p.fillRect(QRectF(c.x() + x - 0.6, c.y() - (5.5 if not n else 3.0), 1.2, 11 if not n else 6), color(ORO[2], 0.95 * min(1.0, 3 * (1 - abs(x) / w))))
        poner_placa(p, QRectF(round(c.x() - R), round(c.y() - R), h, h), _pinta_esfera, 0)
        p.save()
        p.translate(round(c.x() - R) + R, round(c.y() - R) + R)
        a, g = R * 0.72, max(2.4, R * 0.13)
        q = QRectF(-a, -a, 2 * a, 2 * a)
        p.setBrush(Qt.BrushStyle.NoBrush)
        fin = max(0.004, min(1.0, v)) if v is not None else (t * 0.55) % 1.0
        if v is None:                                                  # una cola que se apaga
            for i in range(5):
                p.setPen(QPen(color(ESM[3], (1 - i / 5) ** 1.4), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                p.drawArc(q, round((90 - 360 * fin + 26 * i) * 16), 27 * 16)
        else:
            p.setPen(QPen(QColor('#0B3A2C'), g))
            p.drawEllipse(QPointF(0, 0), a, a)
            p.setPen(QPen(QColor(ESM[3]), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            p.drawArc(q, 90 * 16, round(-360 * 16 * fin))
        x, y = math.sin(TAU * fin), -math.cos(TAU * fin)
        p.setPen(QPen(QColor('#120A03'), 0.8))
        p.setBrush(oro(94))
        x, y, a, b = x * R, y * R, 0.56, 0.10
        p.drawPolygon(QPolygonF([QPointF(x * 0.98, y * 0.98), QPointF(x * a - y * b, y * a + x * b), QPointF(x * a + y * b, y * a - x * b)]))
        if v is None:
            b, lat = R * 0.44, 0.5 + 0.5 * math.sin(t * 4)
            p.setBrush(Qt.BrushStyle.NoBrush)
            for i, (vel, eje) in enumerate(((1.7, 28), (-1.25, -50))):
                p.save()
                p.rotate(eje + 20 * math.sin(t * 0.7 + i))
                p.setPen(QPen(oro(78 - 24 * i), max(1.3, R * 0.055)))
                p.drawEllipse(QPointF(0, 0), b, max(0.6, b * abs(math.cos(t * vel + i))))
                p.restore()
            gema(p, 0, 0, R * (0.13 + 0.03 * lat), ESM[3], 1 + lat)
        else:
            s = letra('%d' % round(max(0.0, min(1.0, v)) * 100), estira=0.86)
            k = min(R * 0.50, R * 0.98 / max(0.1, s.boundingRect().width()))
            p.setPen(NADA)
            p.setBrush(QColor('#FFFFFF'))
            p.drawPath(QTransform.fromScale(k, k).map(s))
        p.restore()

    def vacio(self, p, r, e):
        """Una esfera armilar en su pie, girando sola bajo las estrellas: el sol y la luna corren por el aro de fuera."""
        k, t = min(r.width() / 300, r.height() / 200), e.t
        p.save()
        p.translate(r.center().x(), r.center().y() - 12 * k)
        p.scale(k, k)
        est = [(-138, -52), (-112, -78), (-100, -40), (-128, -8), (104, -70), (132, -46), (118, -14), (142, 6), (-92, 34), (96, 40)]
        p.setPen(QPen(color(ORO[2], 0.35), 0.9))
        for a, b in ((0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (6, 7)):
            p.drawLine(QPointF(*est[a]), QPointF(*est[b]))
        p.setPen(NADA)
        for i, (x, y) in enumerate(est):
            z = 1.5 + 1.5 * abs(math.sin(t * 1.3 + i * 1.7))
            p.setBrush(color(HUESO, 0.95))
            q = [(z * (0.42 if j % 2 else 1.5), TAU * j / 8) for j in range(8)]
            p.drawPolygon(QPolygonF([QPointF(x + a * math.cos(b), y + a * math.sin(b)) for a, b in q]))
        g = QLinearGradient(QPointF(-40, 0), QPointF(40, 0))           # el pie
        for i, n in ((0, 40), (0.28, 94), (0.55, 52), (1, 16)):
            g.setColorAt(i, oro(n))
        p.setPen(QPen(QColor('#120A03'), 1.0))
        p.setBrush(g)
        p.drawPath(ruta(QRectF(-5, 74, 10, 26), 2))
        p.drawPath(ruta(QRectF(-10, 80, 20, 5), 2.5))
        p.drawPolygon(QPolygonF([QPointF(-13, 98), QPointF(13, 98), QPointF(36, 108), QPointF(-36, 108)]))
        p.drawPath(ruta(QRectF(-40, 107, 80, 6), 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for w, c in ((7.0, '#120A03'), (5.2, oro(60)), (1.4, oro(96))):
            p.setPen(QPen(QColor(c), w, Qt.PenStyle.SolidLine, REDONDO))
            p.drawArc(QRectF(-84, -84, 168, 168), 200 * 16, 140 * 16)
        aros = [(70, 80, 0.32 + 0.10 * math.sin(t * 0.4), 0.30 + 0.12 * math.sin(t * 0.5), t * 0.6, 'oro'), (57, 66, -0.9 + t * 0.22, math.cos(0.9 + t * 0.45), -t * 0.5, 'esmalte'),
                (45, 53, 1.3 - t * 0.30, math.cos(2.0 - t * 0.62), t * 0.8, 'oro')]
        R, eje, c = 75, aros[0][2], aros[0][3]
        astros = []
        for a, tono in ((t * 0.7, None), (t * 0.7 + math.pi, '#DDE9E2')):
            x, y = R * math.cos(a), R * math.sin(a) * c
            astros.append((math.sin(a) > 0, x * math.cos(eje) - y * math.sin(eje), x * math.sin(eje) + y * math.cos(eje), tono))
        for delante in (False, True):
            for a in aros if not delante else reversed(aros):
                anillo(p, *a, mitad=1 if delante else -1, n=36)
            for d, x, y, tono in astros:
                if d == delante:
                    p.setPen(QPen(QColor('#120A03'), 1.0))
                    p.setBrush(QColor(tono or ORO[3]))
                    p.drawEllipse(QPointF(x, y), 7.5 if not tono else 5.5, 7.5 if not tono else 5.5)
                    if tono:
                        p.setPen(NADA)
                        p.setBrush(QColor('#6F8C88'))
                        p.drawEllipse(QPointF(x + 1.7, y - 0.8), 3.5, 3.5)
            if not delante:                                            # el plasma del GO
                lat = 0.5 + 0.5 * math.sin(t * 2)
                g = QRadialGradient(QPointF(-8, -9), 44)
                for i, q in ((0, '#D5FFEE'), (0.30, ESM[3]), (0.75, '#0C7A57'), (1, ESM[0])):
                    g.setColorAt(i, QColor(q))
                halo(p, lambda d: ruta(QRectF(-29 + d, -29 + d, 58 - 2 * d, 58 - 2 * d), 999), ESM[3], 0.20 + 0.14 * lat, 5, 2.4)
                p.setPen(QPen(oro(70), 2.2))
                p.setBrush(g)
                p.drawEllipse(QPointF(0, 0), 29, 29)
                p.setBrush(Qt.BrushStyle.NoBrush)
                for i in range(4):
                    p.setPen(QPen(color('#E6FFF5', 0.50 - 0.08 * i), 1.5, Qt.PenStyle.SolidLine, REDONDO))
                    b = 7 + 5 * i
                    p.drawArc(QRectF(-b, -b * 0.9, 2 * b, 1.8 * b), round((t * (70 - 12 * i) + 95 * i) % 360 * 16), (110 - 12 * i) * 16)
        p.restore()

    def logrado(self, p, r, u):
        """Los cinco aros caen en su sitio uno tras otro, el esmalte se enciende con el visto bueno y el latón echa rayos por toda la ventana."""
        if u <= 0 or u >= 1:
            return
        W, H, R1 = r.width(), r.height(), 2 * round(min(r.height() * 0.42, r.width() * 0.40) / 2)
        out = tramo(u, 0.74, 1)
        if u < 0.04:                                                   # el reloj ya encajado se pinta ahora, que aún no se ve nada: después sería un tirón
            placa(_pinta_reloj, 2 * R1, 2 * R1, round(p.device().devicePixelRatioF(), 2), R1)
        p.save()
        p.setClipRect(r, Qt.ClipOperation.IntersectClip)
        p.fillRect(r, color('#020B09', 0.78 * tramo(u, 0, 0.12) * (1 - tramo(u, 0.80, 1))))
        p.translate(r.center())
        p.setPen(NADA)
        f = sale(tramo(u, 0.27, 0.42)) * (1 - tramo(u, 0.66, 0.77) ** 1.5)
        p.setRenderHint(SUAVE, False)
        if f > 0.01:                                                   # los rayos: largos y cortos, girando despacio
            L, g = math.hypot(W, H) / 2, u * 0.7
            p.setBrush(color('#0C4E3A', 0.85 * f))
            for i in range(12):
                a = TAU * i / 12 + g
                p.drawPolygon(QPolygonF([QPointF(0, 0)] + [QPointF(L * 1.1 * f * math.cos(b), L * 1.1 * f * math.sin(b)) for b in (a - 0.10, a + 0.10)]))
            for i in range(24):                                        # los de latón, en punta y partidos por la luz, como los de un sol grabado
                a, d = TAU * i / 24 - g, (0.98 if i % 2 else 0.72) * L * f
                x, y, b = math.cos(a), math.sin(a), R1 * (0.050 if i % 2 else 0.034)
                if d < R1:
                    continue
                for k, v in ((1, 40), (-1, 84)):
                    p.setBrush(oro(v))
                    p.drawPolygon(QPolygonF([QPointF(x * R1 * 0.9, y * R1 * 0.9), QPointF(x * R1 * 0.9 - y * b * k, y * R1 * 0.9 + x * b * k), QPointF(x * d, y * d)]))
        tipos = ('esmalte', 'oro', 'esmalte', 'horas', 'oro')
        if 0.275 < u < 0.74:
            poner_placa(p, QRectF(-R1, -R1, 2 * R1, 2 * R1), _pinta_reloj, R1)
        else:
            aros = []
            for i in range(5):
                a = tramo(u, 0.012 * i, 0.16 + 0.03 * i) if u < 0.5 else 1 - tramo(out, 0.07 * (4 - i), 0.72 + 0.07 * (4 - i))
                if a > 0:
                    r0, r1 = _aro(i, R1)
                    z = (0.20 + 0.80 * salta(sale(a) ** 0.8, 1.2)) if u < 0.5 else a ** 0.7
                    aros.append((r0 * z, r1 * z, 0.7 * i + (1 - a) * 2.4, math.cos((1 - a) ** 1.4 * (1.25 + 0.15 * i)) if a < 1 else 1.0, 0.13 * i + (1 - a) * 4, tipos[i]))
            for a in reversed(aros):
                anillo(p, *a, mitad=0 if a[3] > 0.999 else -1)
            z = salta(tramo(u, 0.02, 0.24), 1.2) if u < 0.5 else 1 - sale(tramo(out, 0, 0.62))
            if z > 0.02:
                p.setPen(NADA)
                p.setBrush(oro(50))
                p.drawPath(QTransform.fromScale(R1 * 0.53 * z, R1 * 0.53 * z).map(corona(64)))
                sol(p, R1 * 0.49 * z, 3 * (1 - sale(tramo(u, 0, 0.28))) if u < 0.5 else 0)
            for a in reversed(aros):
                if a[3] <= 0.999:
                    anillo(p, *a, mitad=1)
        p.setRenderHint(SUAVE, True)
        z = R1 * (1 - sale(tramo(out, 0, 0.62)))
        a, b = tramo(u, 0.26, 0.30), sale(tramo(u, 0.29, 0.36))
        if a > 0 and z > 2:                                            # el visto bueno, incrustado
            q = QPainterPath(QPointF(-z * 0.25, z * 0.01))
            q.lineTo(z * (-0.25 + 0.18 * a), z * (0.01 + 0.19 * a))
            if b > 0:
                q.lineTo(z * (-0.07 + 0.34 * b), z * (0.20 - 0.40 * b))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for c, w, d in (('#02110C', 0.125, 0.012), ('#FFF3D6', 0.095, 0)):
                p.setPen(QPen(QColor(c), z * w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
                p.drawPath(q.translated(0, z * d))
        k = tramo(u, 0.28, 0.62)
        if 0 < k < 1:                                                  # chispas de latón y gemas
            for i in range(22):
                a = TAU * (i + azar(i)) / 22
                d = R1 * (0.9 + (0.45 + 0.75 * azar(i + 9)) * sale(k))
                w = H * (0.008 + 0.010 * azar(i + 4)) * (1 - k ** 2)
                p.setPen(QPen(oro(90), max(0.8, w * 0.25)))
                p.setBrush(QColor(GEMAS[i % 5] if i % 2 else ORO[3]))
                p.drawPolygon(rombo(d * math.cos(a), d * math.sin(a) + H * 0.10 * k * k, w * abs(math.cos(9 * u + i)) + 0.5, w * 1.5))
        p.restore()
