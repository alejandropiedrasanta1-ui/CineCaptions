# CineCaptions · By Cinema Productions
# 1_codigo/motions_inicio.py — Inicio en reposo: una ficha de video cae, entra en el botón y sale con sus subtítulos (qué hacer, sin leerlo).
"""
motions_inicio.py  (v6.13)
--------------------------
Pedido (2026-12-24): «sin tanto texto que abruma, en vez de texto motion graphics».

    ficha(p, w, h, tipo)              la ficha de un archivo, centrada en 0,0: 'video' · 'audio' · 'texto' (.srt) · 'no' (no sirve)
    subtitulo(p, w, h, s)             los subtítulos que van cambiando sobre la ficha ya hecha (s = segundos desde que sale)
    tira_vacia(p, zona, pista, t)     Efectos sin video: la ficha cae a la izquierda y la tira se llena de sus fotogramas
    invitar(p, c, R, t, quieto)       la vuelta entera alrededor del botón (c = su centro, R = su radio). La pinta EscenaGo en reposo

Funciones puras del tiempo, como go_motions: sin estado, sin temporizadores y sin textos.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPen, QPixmap, QPolygonF

import movimiento as mov
from go_motions import CLARO, _c, _pas

VERDE, AMBAR, ROJO, CIELO = '#5CF2A8', '#FFD166', '#FF6B6B', '#4FD8FF'
TONO = {'video': CIELO, 'audio': '#C79BFF', 'texto': AMBAR, 'no': ROJO}
VUELTA = 10.0                            # segundos de una vuelta entera (la mitad, descanso)
ESPERA = 1.2                             # lo que tarda en salir la primera ficha
GRUPOS = (((.19, 0), (.32, 1), (.15, 0)), ((.50, 1),), ((.27, 0), (.21, 0)), ((.15, 0), (.20, 0), (.30, 1)))


def ficha(p, w, h, tipo='video', a=1.0, borde=None, dentro=True):
    r = h * 0.15
    _pas(p, -w / 2 + 1, -h / 2 + h * 0.07, w - 2, h, '#01040A', 0.38 * a, r)
    _pas(p, -w / 2, -h / 2, w, h, '#122445', a, r)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(_c(borde or TONO[tipo], 0.85 * a), max(1.2, h * 0.026)))
    p.drawRoundedRect(QRectF(-w / 2, -h / 2, w, h), r, r)
    if tipo == 'video':
        lado = h * 0.075                                                    # las perforaciones de la película
        for i in range(7):
            x = -w * 0.41 + i * w * 0.82 / 6 - lado / 2
            _pas(p, x, -h * 0.44, lado, lado, CLARO, 0.20 * a, lado * 0.3)
            _pas(p, x, h * 0.44 - lado, lado, lado, CLARO, 0.20 * a, lado * 0.3)
        _pas(p, -h * 0.14, -h * 0.26, h * 0.28, h * 0.28, CLARO, 0.24 * a)         # la persona
        _pas(p, -h * 0.27, h * 0.05, h * 0.54, h * 0.28, CLARO, 0.24 * a, h * 0.16)
        if dentro:
            _pas(p, -h * 0.23, -h * 0.23, h * 0.46, h * 0.46, CLARO, 0.96 * a)
            p.setBrush(_c('#0B1730', a))
            p.drawPolygon(QPolygonF([QPointF(-h * 0.07, -h * 0.115), QPointF(h * 0.125, 0), QPointF(-h * 0.07, h * 0.115)]))
    elif tipo == 'audio':
        for i, k in enumerate((.25, .55, .9, .45, 1.0, .6, .8, .35, .2)):
            _pas(p, (i - 4) * w * 0.085 - w * 0.02, -h * 0.30 * k, w * 0.04, h * 0.60 * k, TONO[tipo], 0.95 * a)
    elif tipo == 'texto':
        for i, (x, an) in enumerate(((-.34, .22), (-.08, .42), (-.34, .46), (.16, .18), (-.34, .30), (0, .34))):
            _pas(p, x * w, (-0.27 + 0.20 * (i // 2)) * h, an * w, h * 0.13, AMBAR if i % 3 == 1 else CLARO, 0.92 * a)
    else:
        p.setPen(QPen(_c(ROJO, a), h * 0.09, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        d = h * 0.17
        p.drawLine(QPointF(-d, -d), QPointF(d, d))
        p.drawLine(QPointF(d, -d), QPointF(-d, d))


def subtitulo(p, w, h, s, a=1.0, cada=1.0):
    """Las palabras entran una a una con un golpe; la principal, más grande y en color."""
    if s < 0:
        return
    grupo = GRUPOS[int(s // cada) % len(GRUPOS)]
    f = s % cada
    hueco = w * 0.035
    x = -(sum(k for k, _m in grupo) * w + hueco * (len(grupo) - 1)) / 2
    for i, (k, principal) in enumerate(grupo):
        e = mov.bota((f - i * 0.10) / 0.38)
        an, al = k * w, h * (0.25 if principal else 0.17)
        if f > i * 0.10:
            _pas(p, x + an * (1 - e) / 2, h * 0.21 - al * e / 2, an * e, al * e, AMBAR if principal else CLARO, a, al * 0.32)
        x += an + hueco


def _en(p, x, y, esc, giro, pintar):
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    p.scale(*(esc if isinstance(esc, tuple) else (esc, esc)))
    pintar()
    p.restore()


def tira_vacia(p, zona, pista, t, quieto=False):
    """La página Efectos sin video: la ficha cae, bota, y la línea de tiempo se llena con sus fotogramas; después se apaga y vuelve a empezar."""
    ciclo = 5.2
    f = 2.6 if quieto else t % ciclo
    fuera = 1 - mov.lim((f - ciclo + 0.5) / 0.4)
    h = min(zona.height() * 0.56, 72.0)
    w = h * 1.62
    x = f / 0.95
    golpe = mov.aplasta(x) if x < 1 else 0.0
    c = zona.center()
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    _en(p, c.x(), c.y() - mov.caida(x) * zona.height() * 0.62 + h * 0.10 * golpe, (1 + 0.10 * golpe, 1 - 0.18 * golpe), -7 * mov.caida(x),
        lambda: ficha(p, w, h, a=mov.lim(f / 0.15) * fuera))
    hueco, ancho = 5.0, pista.height() * 0.82
    n = max(1, int((pista.width() - 8) // (ancho + hueco)))
    paso = ancho + hueco
    puestos = 0
    for i in range(n):                                                      # los que están llegando, uno a uno; los ya puestos, de una imagen
        s = (f - 1.0 - i * 1.3 / n) / 0.35
        if s >= 1:
            puestos = i + 1
        elif s > 0:
            e = mov.sale(s)
            _fotograma(p, pista.left() + 6 + i * paso, pista.top() + (1 - e) * 8, ancho, pista.height(), i, e * fuera)
    if puestos:
        pm = _tira_hecha(n, paso, ancho, pista.height(), p.device().devicePixelRatioF())
        an = puestos * paso - hueco * 0.5
        dpr = pm.devicePixelRatio()
        p.setOpacity(p.opacity() * fuera)
        p.drawPixmap(QRectF(pista.left() + 6, pista.top(), an, pista.height()), pm, QRectF(0, 0, an * dpr, pista.height() * dpr))
    p.restore()


def _fotograma(p, x, y, w, h, i, a):
    _pas(p, x, y + 5, w, h - 10, '#1D3A66' if i % 2 else '#17305A', 0.85 * a, 6)
    _pas(p, x + w / 2 - 4, y + 11, 8, 8, CLARO, 0.22 * a)
    _pas(p, x + w / 2 - 8, y + 21, 16, 10, CLARO, 0.22 * a, 5)
    if i % 4 != 3:
        _pas(p, x + w * 0.2, y + h - 13, w * (0.6 if i % 3 else 0.42), 4, AMBAR if i % 3 == 1 else CLARO, 0.75 * a, 2)


_TIRA = {}


def _tira_hecha(n, paso, ancho, alto, dpr):
    clave = (n, round(paso, 2), round(alto, 1), round(dpr, 3))
    if clave not in _TIRA:
        _TIRA.clear()
        pm = QPixmap(int(math.ceil(n * paso * dpr)), int(math.ceil(alto * dpr)))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        q = QPainter(pm)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i in range(n):
            _fotograma(q, i * paso, 0, ancho, alto, i, 1.0)
        q.end()
        _TIRA[clave] = pm
    return _TIRA[clave]


def traga(t):
    """Cuántas fichas se ha tragado ya el botón (para que brille justo entonces)."""
    return max(0, int((t - ESPERA - 1.55) // VUELTA) + 1)


def invitar(p, c, R, t, quieto=False, a=1.0):
    """t: segundos en reposo. El botón (un widget encima) tapa la ficha mientras está «dentro»."""
    if t < 0:                                                               # (se está arrastrando un archivo de verdad: arrastre_ui)
        return
    h = R * 0.40
    w = h * 1.62
    lejos = R * 1.24                                                        # donde se posa, a cada lado del botón
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setOpacity(p.opacity() * a)
    if quieto:                                                              # sin movimiento: antes a la izquierda, después a la derecha
        _en(p, c.x() - lejos, c.y(), 1.0, 0, lambda: ficha(p, w, h))
        _en(p, c.x() + lejos, c.y(), 1.0, 0, lambda: (ficha(p, w, h, borde=VERDE, dentro=False), subtitulo(p, w, h, 0.9)))
        p.restore()
        return
    f = (t - ESPERA) % VUELTA if t >= ESPERA else -1.0
    if 0 <= f < 1.62:                                                       # 1 · cae a la izquierda, bota y se lanza al botón
        x = f / 0.95
        alto, golpe = mov.caida(x), mov.aplasta(x) if x < 1 else 0.0
        toma = mov.suave((f - 1.02) / 0.20) * (1 - mov.lim((f - 1.24) / 0.08))          # se encoge hacia atrás antes de saltar
        va = mov.lim((f - 1.24) / 0.34) ** 2.2
        px = c.x() - lejos * (1 - va) - R * 0.10 * toma
        py = c.y() - alto * R * 1.25 - math.sin(va * math.pi) * R * 0.20
        esc = 1.0 - 0.42 * va
        aire = mov.lim(f / 0.12)
        if golpe > 0.02:
            _pas(p, px - w * 0.62, c.y() + h * 0.5 + 3, w * 1.24, 3, CIELO, 0.7 * golpe)
        _en(p, px, py + h * 0.10 * golpe, (esc * (1 + 0.10 * golpe - 0.08 * toma), esc * (1 - 0.18 * golpe + 0.05 * toma)),
            -9 * alto + 14 * va, lambda: ficha(p, w, h, a=aire))
    for k, col in ((0.0, VERDE), (0.13, CIELO)):                            # 2 · el botón se la traga: dos anillos
        u = (f - 1.55 - k) / 0.75
        if 0 < u < 1:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_c(col, 0.85 * (1 - u) ** 1.5), 1.0 + 5.0 * (1 - u)))
            r = R * (0.78 + 0.34 * mov.sale(u))
            p.drawEllipse(c, r, r)
    if 2.0 <= f < 6.6:                                                      # 3 · sale a la derecha con sus subtítulos puestos
        s = f - 2.0
        va = mov.bota(s / 0.62)
        cae = mov.lim((s - 4.15) / 0.40) ** 2
        _en(p, c.x() + lejos * va, c.y() + cae * R * 0.75, 0.55 + 0.45 * mov.sale(s / 0.45), -7 * (1 - mov.sale(s / 0.6)) + 10 * cae,
            lambda: (ficha(p, w, h, a=1 - cae, borde=VERDE, dentro=False), subtitulo(p, w, h, s - 0.42, 1 - cae)))
    p.restore()
