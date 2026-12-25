# CineCaptions · By Cinema Productions
# 1_codigo/propuestas_motion.py — v6.14: lo que se mueve en la pantalla de las tres propuestas mientras se graban: planos que caen, la palabra que se escribe y la onda.
"""
Cada propuesta se monta a su manera, y lo que se ve ES el progreso (sin barras): `u` va de 0 a 1.
    dorso(p, r, k)                      el fondo del cartel, quieto
    montaje(p, r, k, t, u, palabra)     k = 0 planos que caen y se apilan · 1 la palabra que se escribe, con las letras que faltan dando vueltas · 2 la onda que se va llenando
    roto(p, r, t)                       esta no salió: el clip partido en dos
    'tres_propuestas'                   el dibujo de su tecla en Efectos (motions_opciones)
Todo son funciones de dibujo: sin estado ni temporizadores. Los colores, los de la apariencia (todo_ui.Colores).
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFontMetricsF, QPainter, QPainterPath, QPen

import motions_opciones as mo
import movimiento as mov
import qt_kit as ui
import todo_ui
from escena_lienzo import lamina
from pieles.base import color, contraste
from qt_kit import QColorReal as QColor

NADA = Qt.PenStyle.NoPen
_Q, _PLACAS = {}, {}


def _colores():
    """Los de la apariencia; y a cada propuesta, un fondo distinto."""
    if not _Q:
        q = _Q['q'] = todo_ui.Colores()
        _Q['vivos'] = [c for c in (q.ac, q.ac2, '#FFFFFF', q.crema)]
    return _Q['q'], _Q['vivos']


def _sobre(fondo, *cs):
    """El primero que se vea bien encima de `fondo`."""
    return next((c for c in cs if contraste(c, fondo) >= 1.9), todo_ui._tinta(fondo))


def _hecha(p, clave, w, h, pinta):
    """La placa (centrada en 0) de algo que se repite cuadro tras cuadro: se dibuja una vez por tamaño y luego solo se copia, girada o aplastada."""
    f = round(p.device().devicePixelRatioF(), 3)
    k = (clave, round(w, 1), round(h, 1), f)
    pm = _PLACAS.pop(k, None)
    if pm is None:
        pm = lamina(w, h, f, lambda q: (q.translate(w / 2, h / 2), pinta(q)))
        while len(_PLACAS) > 90:
            _PLACAS.pop(next(iter(_PLACAS)))
    _PLACAS[k] = pm                                        # (la recién usada, al final)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawPixmap(QRectF(-w / 2, -h / 2, w, h), pm, QRectF(pm.rect()))


def dorso(p, r, k):
    """Lo quieto del cartel: su color con unos rayos o anillos muy suaves. Quien lo use, que lo guarde hecho."""
    q = _colores()[0]
    fondo = q.fondos[k % len(q.fondos)]
    p.fillRect(r, QColor(fondo))
    tinta, o = todo_ui._tinta(fondo), r.center()
    p.setPen(NADA)
    p.setBrush(color(tinta, 0.06))
    R = math.hypot(r.width(), r.height())
    if k % 3 == 2:
        for i in range(3):
            d = (i + 0.6) / 3.0 * R * 0.62
            p.drawEllipse(o, d, d)
    else:
        for i in range(8):
            a = math.radians(i * 45 + 9)
            p.drawPolygon([o, o + QPointF(math.cos(a), math.sin(a)) * R, o + QPointF(math.cos(a + 0.34), math.sin(a + 0.34)) * R])


def montaje(p, r, k, t, u, palabra=''):
    """Lo que se mueve, encima del dorso."""
    q, vivos = _colores()
    fondo = q.fondos[k % len(q.fondos)]
    tinta = todo_ui._tinta(fondo)
    (_planos, _palabra, _onda)[k % 3](p, r, t, mov.lim(u), q, fondo, tinta, [_sobre(fondo, *(vivos[i:] + vivos[:i])) for i in range(len(vivos))], palabra)


# ======================================================================================================================== A · planos que caen
def _plano(p, c, w, h, tono, q, giro=0.0, aplasta=0.0):
    p.save()
    p.translate(c.x(), c.y() + h * 0.10 * aplasta)
    p.rotate(giro)
    p.scale(1.0 + 0.07 * aplasta, 1.0 - 0.18 * aplasta)
    _hecha(p, ('plano', str(tono)), w * 1.04, h * 1.28, lambda l: _tira_de_plano(l, w, h, tono, q))
    p.restore()


def _tira_de_plano(p, w, h, tono, q):
    p.setPen(NADA)
    p.setBrush(QColor(0, 0, 0, 46))
    p.drawRoundedRect(QRectF(-w / 2, -h / 2 + h * 0.10, w, h), h * 0.16, h * 0.16)
    p.setBrush(QColor(tono))
    p.drawRoundedRect(QRectF(-w / 2, -h / 2, w, h), h * 0.16, h * 0.16)
    oscuro = '#15151A' if contraste('#15151A', tono) > 3 else '#FFFFFF'
    n = 7
    p.setBrush(color(oscuro, 0.78))
    for i in range(n):
        x = -w / 2 + w * (i + 0.5) / n
        for y in (-h * 0.39, h * 0.39):
            p.drawRoundedRect(QRectF(x - w * 0.032, y - h * 0.052, w * 0.064, h * 0.104), h * 0.03, h * 0.03)
    p.setBrush(color(oscuro, 0.16))
    for i in range(3):
        z = QRectF(-w / 2 + w * (0.035 + i * 0.32), -h * 0.27, w * 0.29, h * 0.54)
        p.drawRoundedRect(z, h * 0.07, h * 0.07)
        p.save()
        p.setClipRect(z, Qt.ClipOperation.IntersectClip)
        todo_ui._persona(p, z.center().x() + (i - 1) * w * 0.02, z.bottom() + h * 0.02, h * 0.50, q.piel_, '#FFFFFF' if i % 2 else oscuro, '#3A2418')
        p.restore()


def _planos(p, r, t, u, q, fondo, tinta, tonos, _palabra):
    """Tantos planos puestos como lleva grabado; el que toca cae, bota y encaja una y otra vez."""
    n = 5 if r.height() > r.width() else 3
    w, h = r.width() * 0.80, min(r.height() * 0.80 / n, r.width() * 0.34) * 0.90
    paso, y0 = h * 1.10, r.center().y() + (n - 1) / 2 * h * 1.10
    puestos = min(n, int(u * n + 1e-6))
    for i in range(puestos):
        _plano(p, QPointF(r.center().x(), y0 - i * paso), w, h, tonos[i % len(tonos)], q, (-2.2, 1.6, -1.0, 2.4, -1.8)[i % 5])
    if puestos < n:
        v = (t % 1.35) / 1.05
        meta = y0 - puestos * paso
        y = meta - (meta - r.top() + h) * mov.caida(v)
        a = 1.0 if v < 1.0 else 1.0 - (v - 1.0) / 0.286
        p.save()
        p.setOpacity(p.opacity() * max(0.0, a))
        _plano(p, QPointF(r.center().x(), y), w, h, tonos[puestos % len(tonos)], q, 7.0 * mov.caida(v), mov.aplasta(v))
        p.restore()


# ======================================================================================================================== B · la palabra
def _palabra(p, r, t, u, q, fondo, tinta, tonos, palabra):
    """Las letras, en teclas grandes: las que ya están, quietas; la siguiente da vueltas buscando la suya."""
    s = [c for c in (palabra or 'Captions').upper() if not c.isspace()][:10]
    n = len(s)
    cols = max(1, min(n, round(math.sqrt(n * r.width() / r.height() * 1.05)) or 1))
    filas = math.ceil(n / cols)
    l = min(r.width() * 0.88 / cols, r.height() * 0.80 / filas)
    puestas = min(n, int(u * n + 1e-6))
    f = ui.fuente(max(8, l * 0.62), peso='extra')
    for i, c in enumerate(s):
        fila, col = divmod(i, cols)
        en = min(cols, n - fila * cols)
        x = r.center().x() + (col - (en - 1) / 2) * l
        y = r.center().y() + (fila - (filas - 1) / 2) * l
        e, giro, tono, letra, a = 1.0, 0.0, tonos[i % len(tonos)], c, 1.0
        if i == puestas:
            v = (t * 9.0) % 1.0
            letra, giro, e = 'ABCDEFGHIJKLMNÑOPRSTUV'[int(t * 9.0) % 22], 5 * math.sin(t * 21), 0.94 + 0.10 * abs(v - 0.5)
        elif i > puestas:
            tono, a, e = tinta, 0.16, 0.86
        else:
            y -= l * 0.05 * max(0.0, math.sin(t * 2.6 - i * 0.7)) ** 6            # (una ola que las recorre)
        k = l * 0.90
        p.save()
        p.setOpacity(p.opacity() * a)
        p.translate(x, y)
        p.rotate(giro)
        p.scale(e, e)
        _hecha(p, ('tecla', str(tono), letra if i <= puestas else ''), l * 1.08, l * 1.08, lambda z, tono=tono, letra=letra if i <= puestas else '': _tecla(z, l, k, tono, letra, f))
        p.restore()


def _tecla(p, l, k, tono, letra, f):
    p.setPen(NADA)
    p.setBrush(QColor(0, 0, 0, 54))
    p.drawRoundedRect(QRectF(-k / 2, -k / 2 + l * 0.07, k, k), l * 0.18, l * 0.18)
    p.setBrush(QColor(tono))
    p.drawRoundedRect(QRectF(-k / 2, -k / 2, k, k), l * 0.18, l * 0.18)
    if letra:
        p.setFont(f)
        p.setPen(QColor(todo_ui._tinta(tono)))
        p.drawText(QRectF(-k, -k, 2 * k, 2 * k), Qt.AlignmentFlag.AlignCenter, letra)


# ======================================================================================================================== C · la onda
def _onda(p, r, t, u, q, fondo, tinta, tonos, _palabra):
    """La voz entera: lo ya montado, a todo color; el resto espera en gris y un pulso la recorre buscando los golpes."""
    n = 13 if r.height() > r.width() else 21
    w = r.width() * 0.88 / n
    pulso = (t * 0.55) % 1.25
    x0, y = r.center().x() - w * n / 2, r.center().y()
    alto = min(r.height() * 0.62, r.width() * 1.05)
    p.setPen(NADA)
    for j in range(n):
        v = (j + 0.5) / n
        h = alto * (0.16 + 0.84 * mo._onda_voz(j + 2) * math.exp(-((v - 0.5) / 0.46) ** 4))
        h *= (0.86 + 0.14 * math.sin(t * 5.5 + j * 0.9)) * (1.0 + 0.30 * math.exp(-((v - pulso) * 9.0) ** 2))
        lleno = mov.lim((u - j / n) * n)
        for tono, a in ((tinta, 0.24), (tonos[(j // 4) % 2], lleno)):
            if a > 0.01:
                p.setBrush(color(tono, a))
                hh = h if tono == tinta and a == 0.24 else h * (0.4 + 0.6 * lleno)
                p.drawRoundedRect(QRectF(x0 + j * w + w * 0.17, y - hh / 2, w * 0.66, hh), w * 0.33, w * 0.33)
    x = x0 + w * n * u                                     # la aguja, donde va
    p.setBrush(QColor(tinta))
    p.drawRoundedRect(QRectF(x - w * 0.09, y - alto * 0.60, w * 0.18, alto * 1.20), w * 0.09, w * 0.09)
    d = w * (0.42 + 0.06 * math.sin(t * 6))
    p.drawEllipse(QPointF(x, y - alto * 0.60), d, d)


# ======================================================================================================================== esta no salió
def roto(p, r, t):
    q, vivos = _colores()
    p.fillRect(r, QColor(q.noche if contraste(q.noche, '#FFFFFF') > 4.5 else '#1C2033'))
    w, h = r.width() * 0.66, r.width() * 0.44
    c, abre = QPointF(r.center().x(), r.center().y() - r.height() * 0.09), 1.0 + 0.25 * math.sin(t * 1.6)
    zig = [QPointF(0, -h / 2), QPointF(w * 0.05, -h * 0.22), QPointF(-w * 0.05, 0), QPointF(w * 0.06, h * 0.22), QPointF(0, h / 2)]
    for s in (-1, 1):
        p.save()
        p.translate(c.x() + s * w * 0.05 * abre, c.y() + (h * 0.05 if s > 0 else 0))
        p.rotate(s * 7 * abre)
        m = QPainterPath()
        m.addPolygon([QPointF(s * w * 0.6, -h * 0.7)] + [QPointF(z.x(), z.y() * 1.4) for z in zig] + [QPointF(s * w * 0.6, h * 0.7)])
        m.closeSubpath()
        p.setClipPath(m, Qt.ClipOperation.IntersectClip)
        p.setPen(NADA)
        p.setBrush(QColor('#E5484D'))
        p.drawRoundedRect(QRectF(-w / 2, -h / 2, w, h), h * 0.16, h * 0.16)
        p.setBrush(QColor(255, 255, 255, 215))
        for i in range(6):
            for y in (-h * 0.37, h * 0.37):
                p.drawRoundedRect(QRectF(-w / 2 + w * (i + 0.28) / 6, y - h * 0.06, w * 0.075, h * 0.12), h * 0.03, h * 0.03)
        p.restore()


@mo._m('tres_propuestas', 2.8, 1.9)
def _tres(p, u, q):
    """Tres cartas que se abren en abanico."""
    k = mov.bota(mo._t(u, 0.10, 0.90)) * (1.0 - mov.suave(mo._t(u, 2.45, 2.75)))
    for i, c in ((-1, q.d), (1, q.b), (0, q.a)):
        with mo._en(p, i * 11.0 * k, 3.0 - (4.0 if i == 0 else 0.0) * k, 1.0, i * 15.0 * k):
            mo._bc(p, 0, 0, 20, 31, q.p or q.o, 1, 5)
            mo._bc(p, 0, 0, 17.4, 28.4, c, 1, 4)
            if i == 0:
                mo._pol(p, [(-3.6, -5.4), (5.6, 0), (-3.6, 5.4)], q.o, 1, 1.6)


@mo._m('cita', 2.8, 1.4)
def _cita(p, u, q):
    """Unas comillas que saltan y, debajo, un nombre que se escribe."""
    fuera = 1.0 - mov.suave(mo._t(u, 2.35, 2.70))
    for i, x in enumerate((-8.5, 6.5)):
        k = mov.bota(mo._t(u, 0.10 + 0.14 * i, 0.55 + 0.14 * i)) * fuera
        if k > 0.02:
            with mo._en(p, x, -7.0, k):
                mo._o(p, 0, 2.0, 5.6, q.a)
                mo._pol(p, [(-5.3, 2.0), (-3.6, -6.4), (1.0, -8.6), (0.4, -3.0)], q.a)
    mo._b(p, -15.0, 11.0, 30.0 * mov.suave(mo._t(u, 0.70, 1.25)) * fuera, 5.0, q.c)


def nombre_en(texto, ancho, px, peso='negrita'):
    """(fuente, líneas) para que `texto` quepa en `ancho` en tres líneas como mucho."""
    while True:
        f = ui.fuente(px, peso=peso)
        fm, lineas, linea = QFontMetricsF(f), [], ''
        for palabra in str(texto).split():
            prueba = f'{linea} {palabra}'.strip()
            if linea and fm.horizontalAdvance(prueba) > ancho:
                lineas.append(linea)
                linea = palabra
            else:
                linea = prueba
        lineas.append(linea)
        if (len(lineas) <= 3 and max(fm.horizontalAdvance(x) for x in lineas) <= ancho) or px <= 11:
            return f, lineas[:3]
        px -= 0.5
