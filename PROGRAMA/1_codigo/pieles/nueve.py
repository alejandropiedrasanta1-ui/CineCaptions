# CineCaptions · By Cinema Productions
# 1_codigo/pieles/nueve.py — v6.14: superficies caras (sombras de verdad, papel, goma hinchada) pintadas en pocas medidas y ajustadas a la que toca (Garganta y Fábrica).
"""
Una tarjeta con sombras de verdad cuesta de 5 a 40 ms según su tamaño, y al estirar la ventana cambia en cada cuadro. Se pinta UNA vez, de LADO px, y las demás salen de ella:

    [ esquina | PERIODO, tantas veces como quepa, estirado lo justo para que cuadre | esquina ]        a lo ancho y luego a lo alto

Lo que se repite (las ondas del borde, la fibra del papel) tiene ese PERIODO, así que no hay costuras; las esquinas nunca se deforman. Menos de 1 ms.
"""
from functools import lru_cache

from PySide6.QtCore import QRectF
from PySide6.QtGui import QImage, QPainter

from pieles.base import MARGEN, placa
from pieles.recuerdo import anota

PERIODO, ESQUINA = 240, 64
LADO = 2 * ESQUINA + PERIODO


@lru_cache(maxsize=10)
@anota
def _molde(pinta, w, h, dpr, *datos):
    im = placa.__wrapped__(pinta, w, h, dpr, *datos)       # (sin pasar por la caché de las placas: estas son grandes y se comparten)
    im.setDevicePixelRatio(1)
    return im


def _alarga(im, largo, alto, dpr):
    """La imagen con otro largo, o con otro alto (en px de pantalla)."""
    n0, otro = (im.height(), im.width()) if alto else (im.width(), im.height())
    if n0 == largo:
        return im
    sal = QImage(*((otro, largo) if alto else (largo, otro)), QImage.Format.Format_ARGB32_Premultiplied)
    sal.fill(0)
    e = round((ESQUINA + MARGEN) * dpr)

    def caja(x, n):
        return QRectF(0, x, otro, n) if alto else QRectF(x, 0, n, otro)
    p = QPainter(sal)
    p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
    medio, t = largo - 2 * e, n0 - 2 * e
    veces = max(1, round(medio / t)) if t >= PERIODO * dpr * .9 else 1                   # (sin nada que se repita, de un tirón)
    p.drawImage(caja(0, e), im, caja(0, e))
    for i in range(veces):
        a, b = e + round(medio * i / veces), e + round(medio * (i + 1) / veces)
        p.drawImage(caja(a, b - a), im, caja(e, t))
    p.drawImage(caja(largo - e, e), im, caja(n0 - e, e))
    p.end()
    return sal


def alargada(p, r, pinta, *datos, lado=LADO):
    """Para usar DENTRO de una placa: poner_placa(p, r, alargada, pinta, …) en vez de poner_placa(p, r, pinta, …)."""
    dpr = round(p.device().devicePixelRatioF(), 2)
    w, h = round(r.width()), round(r.height())
    im = _molde(pinta, lado if w >= lado * .74 else w, lado if h >= lado * .74 else h, dpr, *datos)      # (las pequeñas, exactas: cuestan poco y casi no cambian)
    im = _alarga(im, round((w + 2 * MARGEN) * dpr), False, dpr)
    im = _alarga(im, round((h + 2 * MARGEN) * dpr), True, dpr)
    p.save()
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
    p.drawImage(QRectF(r.x() - MARGEN, r.y() - MARGEN, im.width() / dpr, im.height() / dpr), im, QRectF(im.rect()))
    p.restore()


def lisa(p, r, pinta, *datos):
    """Como `alargada`, para lo que no tiene ondas ni textura (la goma): entre las esquinas todo es igual, así que basta un molde mucho más pequeño."""
    alargada(p, r, pinta, *datos, lado=2 * ESQUINA + 40)
