# CineCaptions · By Cinema Productions
# 1_codigo/pieles/silueta.py — v6.14: difuminar barato, y los contornos y sombras de una palabra gigante sacados de su imagen (Plano, Garganta y Fábrica).
"""
Trazar con pluma gruesa la palabra de una página es lo caro (son miles de curvas que se pisan) y hacía falta varias veces: el filo, el canto, la sombra… Aquí cada contorno se
traza UNA vez, a una imagen, y lo demás se saca de ella: teñirla, correrla, o achicarla y ampliarla para la sombra.
"""
import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen

MODO = QPainter.CompositionMode


def difumina(im):
    """Achicarla y volverla a ampliar, con el pintor (suaviza igual que QImage.scaled y tarda la cuarta parte)."""
    for w, h in ((im.width() * 2 // 3, im.height() * 2 // 3), (im.width(), im.height())):
        sal = QImage(max(1, w), max(1, h), QImage.Format.Format_ARGB32_Premultiplied)
        sal.fill(0)
        p = QPainter(sal)
        p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
        p.setCompositionMode(MODO.CompositionMode_Source)
        p.drawImage(QRectF(sal.rect()), im, QRectF(im.rect()))
        p.end()
        im = sal
    return im


def lienzo(r, dpr):
    """(imagen vacía que cubre `r`, su pintor ya colocado en las coordenadas de siempre). Al acabar, end()."""
    im = QImage(math.ceil(r.width() * dpr), math.ceil(r.height() * dpr), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHints(p.RenderHint.Antialiasing | p.RenderHint.SmoothPixmapTransform)
    p.translate(-r.x(), -r.y())
    return im, p


def tenida(im, tono):
    """La misma silueta, toda de ese color."""
    sal = im.copy()
    p = QPainter(sal)
    p.setCompositionMode(MODO.CompositionMode_SourceIn)
    p.fillRect(QRectF(0, 0, sal.width(), sal.height()), QColor(tono))
    p.end()
    return sal


def gorda(caminos, r, dpr, px, tono):
    """Las siluetas, `px` más gordas por todos lados y del color `tono`, en una imagen que cubre `r`."""
    im, p = lienzo(r, dpr)
    p.setBrush(QColor(tono))
    p.setPen(QPen(QColor(tono), 2 * px, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin) if px else Qt.PenStyle.NoPen)
    for s in caminos:
        p.drawPath(s)
    p.end()
    return im


def sombra_de(p, r, im, tono, dy, blanda):
    """Estampa en `r` la sombra difuminada de esa silueta."""
    k = 2.2 / max(1.0, blanda) / im.devicePixelRatio()
    x = im.scaled(max(2, round(im.width() * k)), max(2, round(im.height() * k)), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    x.setDevicePixelRatio(1)
    x = difumina(tenida(x, tono))
    p.drawImage(r.translated(0, dy), x, QRectF(x.rect()))
