# CineCaptions · By Cinema Productions
# 1_codigo/pieles/fabrica_globos.py — v6.14: «Fábrica de palabras», el oficio: hinchar una silueta (volumen, reflejo, sombra de contacto), pelotas de playa y letras globo.
import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPainterPathStroker, QTransform

from pieles.base import color, mezcla
from pieles.silueta import difumina

BLANCO, SOL, ROSA, NOCHE, TINTA, TOMATE, AZUL, MENTA = '#F3F4FF', '#FFD21F', '#FF6FAE', '#2336B4', '#141C4A', '#E0311D', '#3557F2', '#14B07C'
NADA, SIN = Qt.PenStyle.NoPen, Qt.BrushStyle.NoBrush
MODO = QPainter.CompositionMode


# ---------------------------------------------------------------- curvas
def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def tramo(u, a, b):
    return lim((u - a) / (b - a))


def sale(x):
    return 1 - (1 - lim(x)) ** 3


def vaiven(x):
    x = lim(x)
    return x * x * (3 - 2 * x)


def muelle(x, vueltas=2.4, freno=5.0):
    """0 → 1 pasándose y temblando, como la goma."""
    return 0.0 if x <= 0 else 1 - math.exp(-freno * x) * math.cos(vueltas * math.pi * x)


def paso(x, n=6):
    return round(lim(x) * n) / n


# ---------------------------------------------------------------- hinchar
def _mancha(s, b, blanda, dx, dy, tono, fuera):
    """La silueta (o todo menos ella, si `fuera`) en ese tono, corrida y difuminada: pintada en pequeño y ampliada."""
    k = min(1.0, 2.4 / max(1.0, blanda))
    im = QImage(max(2, math.ceil(b.width() * k)), max(2, math.ceil(b.height() * k)), QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(tono if fuera else 0)
    q = QPainter(im)
    q.setRenderHint(q.RenderHint.Antialiasing)
    q.scale(im.width() / b.width(), im.height() / b.height())
    q.translate(dx - b.x(), dy - b.y())
    if fuera:
        q.setCompositionMode(MODO.CompositionMode_DestinationOut)
    q.fillPath(s, QColor('#000000') if fuera else tono)
    q.end()
    return difumina(im)


def sombra(p, s, dy=5.0, blanda=8.0, alfa=.38, dx=0.0):
    """La sombra que deja en el suelo, difuminada."""
    b = s.boundingRect().adjusted(-2 * blanda, -2 * blanda, 2 * blanda, 2 * blanda)
    im = _mancha(s, b, blanda, 0, 0, color('#050A3A', alfa), False)
    p.drawImage(b.translated(dx, dy), im, QRectF(im.rect()))


def _volumen(s, b, capas, dpr):
    """Las luces y sombras de una goma hinchada, todas juntas en UNA imagen pequeña (así solo se amplía una vez): cada una es «todo menos la silueta», corrida y difuminada."""
    k = min(dpr, 2.4 / max(.5, min(x[0] for x in capas)))
    w, h = max(2, math.ceil(b.width() * k)), max(2, math.ceil(b.height() * k))
    todo = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    todo.fill(0)
    p = QPainter(todo)
    p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
    for blanda, dx, dy, tono in capas:
        t = _mancha(s, b, blanda, dx, dy, tono, True)
        p.drawImage(QRectF(0, 0, w, h), t, QRectF(t.rect()))
    p.end()
    return todo


def tono_sombra(c):
    """En qué se oscurece cada color: el blanco se tiñe del azul de la página, los demás bajan hacia su vecino más cálido."""
    c = QColor(c)
    if c.saturationF() < .12:
        return QColor('#7F8FE6')
    return mezcla(c, {True: '#C04A00', False: '#0C1250'}[c.hue() in range(20, 70)], .52)


def infla(p, s, cara, gordo, dibujo=None, luces=1.0):
    """Hincha una silueta `s`. `gordo`: el radio de la goma en px (hasta dónde se redondea hacia dentro). `dibujo(q)`: rayas o lunares, pintados antes de dar el volumen."""
    dpr = p.device().devicePixelRatioF()
    r = s.boundingRect().adjusted(-1.5, -1.5, 1.5, 1.5)
    x0, y0 = math.floor(r.x() * dpr) / dpr, math.floor(r.y() * dpr) / dpr
    im = QImage(math.ceil((r.right() - x0) * dpr), math.ceil((r.bottom() - y0) * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHints(q.RenderHint.Antialiasing | q.RenderHint.SmoothPixmapTransform)
    q.translate(-x0, -y0)
    q.fillPath(s, QColor(cara))
    q.setCompositionMode(MODO.CompositionMode_SourceAtop)
    if dibujo:
        dibujo(q)
    g, b = gordo, s.boundingRect().adjusted(-gordo, -gordo, gordo, gordo)
    oscuro = tono_sombra(cara)
    claro = QColor('#FFFFFF')
    t = _volumen(s, b, ((g * .95, -g * .16, -g * .50, color(oscuro, .80)),                # el lado de abajo, en sombra
                        (g * .30, 0, -g * .07, color(mezcla(cara, '#FFFFFF', .45), .62)),        # y en su filo, la luz que rebota del suelo
                        (g * .30, g * .26, g * .34, color(claro, .92 * luces)),                  # el reflejo de la ventana, arriba a la izquierda…
                        (g * .17, g * .05, g * .07, color(mezcla(cara, oscuro, .35), .95))), dpr)        # …que no llega al borde: la goma se da la vuelta
    q.drawImage(b, t, QRectF(t.rect()))
    q.end()
    p.drawImage(QPointF(x0, y0), im)


def destello(p, x, y, largo, alto, alfa=.95, giro=0.0, punto=True):
    """El foco que se refleja en la goma: una pastilla blanca con el borde blando y, detrás, su punto."""
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.setPen(NADA)
    for d, a in ((alto * .28, .30), (0, 1.0)):
        p.setBrush(color('#FFFFFF', alfa * a))
        p.drawRoundedRect(QRectF(-d, -alto / 2 - d, largo + 2 * d, alto + 2 * d), alto / 2 + d, alto / 2 + d)
        if punto:
            p.drawEllipse(QPointF(largo + alto * 1.25, 0), alto / 2 + d * .8, alto / 2 + d * .8)
    p.restore()


def foco(p, s, t, alfa=.96):
    """El destello de una letra: se busca el punto de la silueta más arriba y a la izquierda y se pone un poco hacia dentro, si cae en la goma."""
    pts = [q for pol in s.toFillPolygons() for q in pol]
    b = s.boundingRect()
    a = min(pts, key=lambda q: (q.x() - b.x()) * .55 + (q.y() - b.y()))
    for d in (.10, .13, .085):
        x, y = a.x() + t * d * 1.0, a.y() + t * d
        if s.contains(QPointF(x, y)) and s.contains(QPointF(x + t * .10, y - t * .02)):
            return destello(p, x, y, t * .10, t * .042, alfa, -14, s.contains(QPointF(x + t * .19, y - t * .04)))


def pastilla(r, radio):
    s = QPainterPath()
    radio = min(radio, r.width() / 2, r.height() / 2)
    s.addRoundedRect(r, radio, radio)
    return s


def circulo(x, y, q, q2=None):
    s = QPainterPath()
    s.addEllipse(QPointF(x, y), q, q2 or q)
    return s


# ---------------------------------------------------------------- la pelota de playa
def gajos(p, x, y, q, giro, tonos, hueco=0.0, n=8):
    """Los gajos de una pelota vista de frente (o de un flotador, con `hueco`): sin volumen, para que puedan girar por debajo de las luces."""
    p.setPen(NADA)
    p.setBrush(QColor(tonos[0]))
    s = circulo(x, y, q)
    if hueco:
        s.addEllipse(QPointF(x, y), hueco, hueco)
    p.drawPath(s)
    fuera, dentro = QRectF(x - q, y - q, 2 * q, 2 * q), QRectF(x - hueco, y - hueco, 2 * hueco, 2 * hueco)
    for i in range(n):
        if tonos[i % len(tonos)] == tonos[0]:
            continue
        a, d = giro + i * 360.0 / n, 360.0 / n
        s = QPainterPath()
        s.arcMoveTo(fuera, a)
        s.arcTo(fuera, a, d)
        if hueco:
            s.arcTo(dentro, a + d, -d)
        else:
            s.lineTo(x, y)
        s.closeSubpath()
        p.setBrush(QColor(tonos[i % len(tonos)]))
        p.drawPath(s)


def luces(p, s, gordo, x, y, q):
    """Solo el volumen de una pelota o de un flotador (transparente): va encima de los gajos, quieto, mientras ellos giran."""
    dpr = p.device().devicePixelRatioF()
    r = s.boundingRect().adjusted(-1, -1, 1, 1)
    im = QImage(math.ceil(r.width() * dpr), math.ceil(r.height() * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    k = QPainter(im)
    k.setRenderHints(k.RenderHint.Antialiasing | k.RenderHint.SmoothPixmapTransform)
    k.translate(-r.x(), -r.y())
    g, b = gordo, s.boundingRect().adjusted(-gordo, -gordo, gordo, gordo)
    t = _volumen(s, b, ((g * .95, -g * .16, -g * .46, color('#1A1F78', .50)), (g * .34, 0, -g * .06, color('#FFFFFF', .30)), (g * .42, g * .30, g * .38, color('#FFFFFF', .72)),
                        (g * .15, g * .04, g * .05, color('#2A2F8C', .22))), dpr)
    k.drawImage(b, t, QRectF(t.rect()))
    k.setCompositionMode(MODO.CompositionMode_DestinationIn)
    velo = QImage(im.size(), im.format())
    velo.setDevicePixelRatio(dpr)
    velo.fill(0)
    v = QPainter(velo)
    v.setRenderHint(v.RenderHint.Antialiasing)
    v.translate(-r.x(), -r.y())
    v.fillPath(s, QColor('#000000'))
    v.end()
    k.drawImage(r.topLeft(), velo)
    k.end()
    p.drawImage(r.topLeft(), im)


# ---------------------------------------------------------------- las letras globo
def _gorda(s, grueso):
    """La letra, engordada y redondeada hasta parecer un globo."""
    g = QPainterPathStroker()
    g.setWidth(grueso)
    g.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    g.setCapStyle(Qt.PenCapStyle.RoundCap)
    o = g.createStroke(s)
    o.addPath(s)
    o.setFillRule(Qt.FillRule.WindingFill)
    return o


def letras(texto, f, baila=True, aire=.045, gordas=True):
    """[(silueta centrada en su sitio, centro x)] de cada letra; en los alfabetos que se escriben unidos o con marcas, la palabra entera de una pieza."""
    fm, t = QFontMetricsF(f), f.pixelSize()
    grueso = t * (.012 if any(0x3400 <= ord(c) < 0xA000 for c in texto) else .062)      # (los signos chinos, de muchos trazos, casi nada: sus huecos se cerraban)
    if not all(ord(c) < 0x250 or 0x370 <= ord(c) < 0x530 or 0x3040 <= ord(c) < 0xD7B0 for c in texto):
        s = QPainterPath()
        s.setFillRule(Qt.FillRule.WindingFill)
        s.addText(QPointF(-fm.horizontalAdvance(texto) / 2, fm.capHeight() / 2), f, texto)
        return [(_gorda(s, grueso) if gordas else s, 0.0)]
    aire = t * aire
    total = fm.horizontalAdvance(texto) + aire * (len(texto) - 1)
    x, sal = -total / 2, []
    for i, c in enumerate(texto):
        ancho = fm.horizontalAdvance(texto[:i + 1]) - fm.horizontalAdvance(texto[:i])
        if c.strip():
            s = QPainterPath()
            s.setFillRule(Qt.FillRule.WindingFill)
            s.addText(QPointF(-ancho / 2, fm.capHeight() / 2), f, c)
            m = QTransform()
            m.translate(x + ancho / 2, (math.sin(i * 2.3 + 1) * t * .028) if baila else 0.0)
            m.rotate(math.sin(i * 1.9 + .6) * 4.2 if baila else 0.0)
            sal.append((m.map(_gorda(s, grueso) if gordas else s), x + ancho / 2))
        x += ancho + aire
    return sal


@lru_cache(maxsize=4)
def rotulo(texto, letra, ancho, alto, dpr, tonos):
    """Las letras globo de la transición, cada una en su imagen: (imágenes, centros, ancho total)."""
    f = QFont()
    f.fromString(letra)
    f.setPixelSize(200)
    todas = letras(texto, f, False, -.02)
    caja = QRectF()
    for s, _ in todas:
        caja = caja.united(s.boundingRect())
    f.setPixelSize(max(12, int(200 * min(ancho / max(1.0, caja.width()), alto / max(1.0, caja.height())))))
    alza = QTransform.fromScale(1.0, max(1.0, min(1.45, alto / max(1.0, caja.height() * f.pixelSize() / 200))))           # las palabras largas, con letras más altas
    sal, t, d = [], f.pixelSize(), dpr
    for i, (s, x) in enumerate(letras(texto, f, False, -.02)):
        s = (alza * QTransform().rotate(math.sin(i * 1.9 + .6) * 3.6)).map(s)
        b = s.boundingRect().adjusted(-3, -3, 3, 3)
        b.setSize(QSizeF(math.ceil(b.width()), math.ceil(b.height())))
        im = QImage(math.ceil(b.width() * d), math.ceil(b.height() * d), QImage.Format.Format_ARGB32_Premultiplied)
        im.setDevicePixelRatio(d)
        im.fill(0)
        q = QPainter(im)
        q.setRenderHints(q.RenderHint.Antialiasing | q.RenderHint.SmoothPixmapTransform)
        q.translate(-b.x(), -b.y())
        infla(q, s, tonos[i % len(tonos)], t * .15)
        foco(q, s, t)
        q.end()
        sal.append((im, b.center().x(), b.center().y(), b.width(), b.height()))
    return sal
