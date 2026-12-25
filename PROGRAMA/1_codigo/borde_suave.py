# CineCaptions · By Cinema Productions
# 1_codigo/borde_suave.py — v6.15: lo que se sale del hueco de un dibujo animado se desvanece en el borde en vez de verse guillotinado.
"""
pintar(p, hueco, margen, dibuja)     `dibuja(q)` pinta en las mismas coordenadas que `p`; dentro de `margen` (en las del lápiz) se apaga hasta el filo del hueco
sale(clave, dibuja, dura, reposo)    cuánto margen necesita un dibujo cuadrado para no cortarse (0 = nunca se sale), mirándolo una vez a lo largo de su vuelta

Un widget solo pinta dentro de sí: un objeto que entra volando, o que crece al señalarlo, se corta en línea recta en su orilla. (Pedido del usuario, 2026-12-25: «hay animaciones
que se ven mal o se cortan».) Cuesta una imagen del tamaño del hueco por cuadro, y solo mientras se mueve; las máscaras se guardan.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBitmap, QColor, QImage, QLinearGradient, QPainter, QRegion

SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing
_MASCARAS, _SALEN = {}, {}


def _mascara(w, h, m):
    k = (w, h, m)
    im = _MASCARAS.get(k)
    if im is None:
        if len(_MASCARAS) > 60:
            _MASCARAS.clear()
        im = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        im.fill(Qt.GlobalColor.white)
        p = QPainter(im)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        for largo, fin in ((w, QPointF(w, 0)), (h, QPointF(0, h))):
            g, f = QLinearGradient(QPointF(0, 0), fin), min(0.499, m / largo)
            for u in (0.0, 0.25, 0.5, 0.75, 1.0):
                c = QColor(255, 255, 255, round(255 * u * u * (3 - 2 * u)))
                g.setColorAt(f * u, c)
                g.setColorAt(1.0 - f * u, c)
            p.fillRect(im.rect(), g)
        p.end()
        _MASCARAS[k] = im
    return im


def pintar(p, hueco, margen, dibuja):
    r = QRectF(hueco)
    f = max(0.25, math.hypot(p.worldTransform().m11(), p.worldTransform().m12())) * float(p.device().devicePixelRatioF() if p.device() is not None else 1.0)
    w, h = math.ceil(r.width() * f), math.ceil(r.height() * f)
    if margen <= 0 or not (2 <= w <= 2400 and 2 <= h <= 2400):
        dibuja(p)
        return
    im = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    q = QPainter(im)
    q.setRenderHints(SUAVE)
    q.scale(w / r.width(), h / r.height())
    q.translate(-r.topLeft())
    q.save()
    try:
        dibuja(q)
    finally:
        q.restore()
        q.resetTransform()
        q.setOpacity(1.0)
        q.setClipping(False)
        q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        q.drawImage(0, 0, _mascara(w, h, max(1, round(margen * f))))
        q.end()
    p.save()
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawImage(r, im)
    p.restore()


def _ocupa(pinta, lado, aire):
    n = int(lado + 2 * aire)
    im = QImage(n, n, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHints(SUAVE)
    try:
        pinta(p, QRectF(aire, aire, lado, lado))
    finally:
        p.end()
    b = QRegion(QBitmap.fromImage(im.createAlphaMask())).boundingRect()
    return None if b.isEmpty() else min(b.left() - aire, b.top() - aire, aire + lado - b.right() - 1, aire + lado - b.bottom() - 1)


def sale(clave, dibuja, dura, reposo, veces=60):
    """(partes del lado que se apagan, partes que se encoge por cada lado); 0, 0 = no hace falta. `dibuja(p, rect, t)`. Se encoge lo justo para que el cuadro de reposo quede fuera de
    lo que se apaga: quieto se ve entero."""
    if clave not in _SALEN:
        lado, aire, m = 64, 24, (0.0, 0.0)
        try:
            if any((x := _ocupa(lambda p, r: dibuja(p, r, dura * i / veces), lado, aire)) is not None and x < -0.5 for i in range(veces)):
                libre = _ocupa(lambda p, r: dibuja(p, r, reposo), lado, 0)
                libre = (libre if libre is not None else 8) / lado
                m = max(0.05, min(0.12, libre)), max(0.0, 0.05 - libre)
        except Exception:
            pass
        _SALEN[clave] = m
    return _SALEN[clave]
