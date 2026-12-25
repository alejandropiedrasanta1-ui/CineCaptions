# CineCaptions · By Cinema Productions
# 1_codigo/go_motions.py — una animación por paso de GO, en lugar de la lista de textos.
"""
go_motions.py  (v6.13)
----------------------
Pedido (2026-12-24): «sin tanto texto que abruma, en vez de texto motion graphics en la interfaz y sus procesos; menos texto es mejor».

Mientras GO trabaja, el centro del botón ya dice el % y lo que falta. Lo demás (el título «Trabajando…», la lista de seis pasos, los rótulos de la barra)
repetía lo mismo con letras. Ahora, donde iba la lista, se ve lo que está haciendo:

    timeline  los clips entran en su pista          voz      la onda de la voz se vuelve palabras
    ia        una lupa corrige y elige la palabra   diseno   la misma palabra prueba estilos
    sfx       cada palabra hace saltar su sonido    resolve  los bloques caen en la línea de tiempo
    descarga  las piezas llenan su bandeja          corregir la palabra arreglada cae en su sitio (no son pasos de GO: motion_ui)

    dibujar(p, rect, pasos, t, acento, quieto)      lo llama EscenaGo en cada cuadro; `pasos` es su lista (clave, estado, aterrizo)
    pictograma(p, clave, rect, t, color)            el mismo dibujo dentro de cualquier hueco (Ajustes, Corrector…)

Todo es una función del tiempo `t` (segundos): sin estado, sin temporizadores y sin textos que traducir.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

import vestido

ANCHO, ALTO = 400.0, 104.0               # el lienzo de cada animación, con el 0,0 en el centro
CLARO = '#EAF2FF'
COLOR = {'timeline': '#4FD8FF', 'voz': '#5B9BFF', 'ia': '#FFD166', 'diseno': '#C79BFF', 'sfx': '#FF8AD8', 'resolve': '#5CF2A8', 'grabar': '#4FD8FF',
         'descarga': '#5CF2A8', 'corregir': '#4FD8FF'}
CAMBIO = 0.4                             # lo que tarda un paso en dar paso al siguiente


def _c(color, a=1.0):
    c = QColor(vestido.motion(color) if vestido.AP is not None and isinstance(color, str) else color)      # (v6.14: en la familia de la apariencia)
    c.setAlphaF(max(0.0, min(1.0, a)))
    return c


def _lim(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def _sale(x):
    x = 1.0 - _lim(x)
    return 1.0 - x * x * x


def _bota(x):
    """Llega, se pasa un poco y vuelve."""
    x = _lim(x)
    return 1.0 if x >= 1 else 1.0 - math.exp(-6.5 * x) * math.cos(9.5 * x)


def _pas(p, x, y, w, h, color, a=1.0, r=None):
    if w > 0.3 and h > 0.3 and a > 0.004:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_c(color, a))
        r = min(w, h) / 2 if r is None else min(r, w / 2, h / 2)
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def _estrella(p, x, y, r, color, a=1.0):
    if r < 0.4:
        return
    c = r * 0.16
    s = QPainterPath(QPointF(x, y - r))
    for (ax, ay), (bx, by) in (((c, -c), (r, 0)), ((c, c), (0, r)), ((-c, c), (-r, 0)), ((-c, -c), (0, -r))):
        s.cubicTo(QPointF(x + ax, y + ay), QPointF(x + ax, y + ay), QPointF(x + bx, y + by))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(_c(color, a))
    p.drawPath(s)


def _voz(t, j):
    return abs(math.sin(t * 5.1 + j * 0.83) * math.sin(t * 1.9 + j * 0.41))


# ---------------------------------------------------------------------------- los seis pasos
def _timeline(p, t, color):
    """Los clips entran por la izquierda y encajan en su pista; después la aguja la recorre."""
    ciclo = 3.4
    f = t % ciclo
    fuera = _lim((f - ciclo + 0.35) / 0.35)
    _pas(p, -190, -26, 380, 52, color, 0.10 * (1 - fuera) + 0.04, 14)
    x = -184.0
    for i, w in enumerate((92, 64, 118, 82)):
        e = _bota((f - 0.12 - i * 0.22) / 0.75)
        if f > 0.12 + i * 0.22:
            dx = (1 - e) * -120
            a = _lim((f - 0.12 - i * 0.22) / 0.18) * (1 - fuera)
            _pas(p, x + dx, -20, w, 40, color, (0.92 if i % 2 == 0 else 0.62) * a, 9)
            for j in range(int(w // 9) - 1):                                  # la voz de cada clip
                h = 3 + 11 * abs(math.sin(j * 1.7 + i * 2.1) * math.sin(j * 0.6 + i))
                _pas(p, x + dx + 8 + j * 9, -h, 3, 2 * h, '#04121F', 0.45 * a)
        x += w + 4
    u = _lim((f - 1.5) / 1.5)
    if u > 0:
        xa = -184 + 366 * (u * u * (3 - 2 * u))
        a = _lim(u * 8) * (1 - fuera)
        _pas(p, xa - 1.5, -38, 3, 76, CLARO, a)
        _pas(p, xa - 7, -46, 14, 14, CLARO, a, 5)


def _transcribir(p, t, color):
    """La onda corre hacia el centro y sale convertida en palabras."""
    for j in range(24):
        x = -186 + j * 7.6
        lleva = _lim((j + 1) / 5.0) * _lim((24 - j) / 3.0)
        h = (3 + 30 * _voz(t - j * 0.055, j * 0.5)) * (0.45 + 0.55 * lleva)
        _pas(p, x, -h, 3.6, 2 * h, color, 0.30 + 0.62 * lleva)
    anchos = (46, 28, 66, 36, 54, 24, 60)
    total = sum(anchos) + 8 * len(anchos)
    corre = (t * 58.0) % total
    p.save()
    p.setClipRect(QRectF(4, -52, 192, 104))
    for vuelta in (-1, 0, 1):
        x = 4 - total + corre + vuelta * total
        for i, w in enumerate(anchos):
            if -w < x < 200:
                nace = _lim((x + w * 0.35 - 2) / 34.0)
                fin = 1 - _lim((x + w - 150) / 46.0)
                h = 24 * _bota(nace)
                _pas(p, x, -h / 2, w, h, CLARO if i % 3 else color, 0.94 * _lim(nace * 3) * fin, 8)
            x += w + 8
    p.restore()
    brillo = 0.55 + 0.45 * math.sin(t * 7)
    _pas(p, 0, -44, 3, 88, color, 0.5 + 0.4 * brillo)
    _pas(p, -5, -48, 13, 96, color, 0.12 + 0.12 * brillo, 6)


def _ia(p, t, color):
    """Una frase: la chispa pasa, arregla la palabra mal escrita y deja grande la que importa."""
    ciclo = 3.6
    f = t % ciclo
    sale = _lim((f - ciclo + 0.3) / 0.3)
    xs = -176 + 372 * _lim((f - 0.35) / 1.75) - 10                         # por dónde va la chispa
    anchos = (58, 40, 84, 50, 66)
    crece = _bota((f - 2.0) / 0.7) if f > 2.0 else 0.0
    ancho = sum(anchos) + 9 * 4 + 26 * crece
    x = -ancho / 2
    for i, w in enumerate(anchos):
        grande = crece if i == 2 else 0.0
        w2, h = w + 26 * grande, 26 + 22 * grande
        pasada = xs > x + w2 * 0.5 or f > 2.1
        a = _lim((f - i * 0.05) / 0.2) * (1 - sale)
        apaga = 0.42 if crece > 0.3 and i != 2 else 0.9 if pasada else 0.55
        tono = color if i == 2 and grande > 0.02 else CLARO
        _pas(p, x, -h / 2, w2, h, tono, apaga * a, 8 + 4 * grande)
        if i == 1:                                                            # la falta: raya roja que se endereza y se pone verde
            bien = _lim((xs - x - w * 0.3) / 40.0) if f <= 2.1 else 1.0
            linea = QPainterPath(QPointF(x + 2, 22))
            for k in range(1, 13):
                linea.lineTo(QPointF(x + 2 + k * (w - 4) / 12, 22 + (3.2 if k % 2 else -3.2) * (1 - bien)))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_c('#FF6B6B' if bien < 0.5 else '#5CF2A8', a * (1 - 0.8 * _lim((f - 2.0) / 0.4))), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPath(linea)
        x += w2 + 9
    if 0.3 < f < 2.25:
        a = _lim((f - 0.3) / 0.15) * (1 - _lim((f - 2.05) / 0.2))
        _estrella(p, xs, -4 + 4 * math.sin(t * 6), 25 + 3 * math.sin(t * 11), color, a)
        _estrella(p, xs - 20, -26 + 3 * math.sin(t * 5), 9 * (0.7 + 0.3 * math.sin(t * 13)), color, 0.85 * a)
        _estrella(p, xs - 26, 17, 6 * (0.7 + 0.3 * math.cos(t * 12)), CLARO, 0.8 * a)


def _diseno(p, t, color):
    """Tres pantallas: la del centro prueba un estilo tras otro."""
    v = t / 1.05
    n, f = int(v), v - int(v)
    paso = _sale(f / 0.45)
    for k in range(-2, 3):
        pos = k + 1 - paso                                                    # las tarjetas se corren una a la izquierda
        if abs(pos) > 1.9:
            continue
        cerca = 1 - min(1.0, abs(pos))
        w, h = 52 + 10 * cerca, 88 + 14 * cerca
        x = pos * 78
        a = (0.30 + 0.70 * cerca) * (1 - _lim((abs(pos) - 1.2) / 0.6))
        _pas(p, x - w / 2, -h / 2, w, h, '#0B1730', 0.92 * a, 11)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c(color, a * (0.35 + 0.65 * cerca)), 1.4 + 1.2 * cerca))
        p.drawRoundedRect(QRectF(x - w / 2, -h / 2, w, h), 11, 11)
        _pas(p, x - 9, -h * 0.31, 18, 18, CLARO, 0.20 * a)                       # la persona
        _pas(p, x - 15, -h * 0.31 + 20, 30, 20, CLARO, 0.20 * a, 10)
        salta = _bota((f - 0.18) / 0.5) if k == 0 else 1.0
        estilo = (n + k) % 4
        y = h * 0.20
        for j in range(3):
            anc = ((14, 24, 12), (34, 0, 0), (18, 18, 0), (12, 30, 0))[estilo][j]
            if anc <= 0:
                continue
            suma = sum(((14, 24, 12), (34, 0, 0), (18, 18, 0), (12, 30, 0))[estilo][:j]) + 3 * j
            todo = sum(((14, 24, 12), (34, 0, 0), (18, 18, 0), (12, 30, 0))[estilo])
            alto = (9, 17, 12, 13)[estilo]
            tono = ('#5CF2A8' if j == 1 else CLARO, '#FFD166', '#FF8AD8' if j else CLARO, CLARO if j else '#4FD8FF')[estilo]
            _pas(p, x + (-todo / 2 + suma) * salta, y - alto * salta / 2, anc * salta, alto * salta, tono, a, 3.5)


def _sonido(p, t, color):
    """Las palabras cruzan y, al pasar por el centro, cada una hace saltar su sonido."""
    anchos = (44, 30, 58, 36)
    cada = 76.0
    v = t * 82.0
    golpe = 9.0
    for i in range(-4, 5):
        x = i * cada - v % cada
        k = int(v // cada) + i
        w = anchos[k % 4]
        dentro = 1 - _lim((abs(x) - 130) / 60)
        toca = math.exp(-((x / 17.0) ** 2))
        if x <= 0 and -x / 82.0 < golpe:
            golpe = -x / 82.0
        _pas(p, x - w / 2, -36 - 6 * toca, w, 17, color if x <= 3 else CLARO, (0.45 + 0.5 * toca if x <= 3 else 0.75) * dentro, 6)
    for j in range(-10, 11):                                                  # el ecualizador recibe el golpe desde el centro
        llega = golpe - abs(j) * 0.022
        g = math.exp(-5.5 * llega) if llega > 0 else 0.0
        h = 3 + 9 * _voz(t, j) + 30 * g * (1 - abs(j) / 13.0)
        _pas(p, j * 11 - 3, 46 - h, 6, h, color, 0.35 + 0.6 * (1 - abs(j) / 11.0))
    for r in range(2):
        u = _lim((golpe - r * 0.10) / 0.6)
        if 0 < u < 1:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_c(color, 0.6 * (1 - u)), 2.0))
            p.drawEllipse(QPointF(0, -28), 24 + 60 * u, 13 + 26 * u)


def _colocar(p, t, color):
    """Los bloques caen, uno a uno, sobre el video de la línea de tiempo."""
    ciclo = 3.3
    f = t % ciclo
    sale = _lim((f - ciclo + 0.35) / 0.35)
    _pas(p, -190, 14, 380, 30, CLARO, 0.16, 8)
    for i in range(8):
        _pas(p, -186 + i * 47.2, 18, 43, 22, CLARO, 0.10 if i % 2 else 0.17, 5)
    _pas(p, -190, -16, 380, 24, color, 0.09, 8)
    x = -184.0
    for i, w in enumerate((44, 62, 34, 70, 46, 58, 22)):
        s = f - 0.1 - i * 0.22
        if s > 0:
            y = -16 + 3 - 62 * (1 - _bota(s / 0.7)) * (1 if s < 0.7 else 0)
            _pas(p, x, y, w, 18, '#FFD166' if i % 3 == 1 else color, _lim(s / 0.12) * (1 - sale), 6)
            u = _lim(s / 0.45)
            if 0.35 < u < 1:
                _pas(p, x - 4 * u, 9, w + 8 * u, 2.5, color, 0.8 * (1 - u) * (1 - sale))
        x += w + 5
    u = _lim((f - 0.1) / 2.3)
    xa = -186 + 372 * u
    _pas(p, xa - 1.3, -30, 2.6, 78, CLARO, 0.85 * _lim(f / 0.15) * (1 - sale))


def _grabar(p, t, color):
    """El video pasa por el cabezal y sale con sus subtítulos puestos (GO sin editores: un MP4)."""
    cada, v = 74.0, t * 46.0
    for i in range(-3, 5):
        x = i * cada - v % cada
        k = int(v // cada) + i
        a = 1 - _lim((abs(x) - 120) / 70)
        hecho = x < 0
        _pas(p, x - 31, -34, 62, 68, CLARO, (0.26 if hecho else 0.13) * a, 9)
        _pas(p, x - 8, -22, 16, 16, CLARO, 0.34 * a)
        _pas(p, x - 14, -4, 28, 15, CLARO, 0.34 * a, 8)
        if hecho:
            s = _bota(_lim(-x / 26.0))
            w = (40, 28, 46)[k % 3]
            _pas(p, x - w * s / 2, 21 - 5.5 * s, w * s, 11 * s, color if k % 2 else '#FFD166', a, 4)
    _pas(p, -1.6, -50, 3.2, 100, color, 0.95)
    _pas(p, -7, -52, 14, 104, color, 0.16 + 0.08 * math.sin(t * 7), 7)


def _descargar(p, t, color, f=None):
    """Las piezas caen y encajan en su bandeja: tantas como lleva la descarga (`f`, 0..1). Sin `f`, se llena y vuelve a empezar."""
    columnas, filas = 12, 2
    total = columnas * filas
    fuera = 0.0
    if f is None:
        ciclo = 4.6
        f = _lim((t % ciclo) / 3.9)
        fuera = _lim((t % ciclo - ciclo + 0.35) / 0.35)
    n = min(total, int(f * total + 0.001))
    _pas(p, -176, -6, 352, 54, color, 0.10, 12)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(_c(color, 0.45), 1.6))
    p.drawRoundedRect(QRectF(-176, -6, 352, 54), 12, 12)

    def pieza(i, sube=0.0, a=1.0):
        fila, col = divmod(i, columnas)
        tono = (color, '#4FD8FF', color, CLARO, color)[(i * 7) % 5]
        _pas(p, -170 + col * 28.5, 24 - fila * 24 - sube, 26, 19, tono, a * (1 - fuera), 5)

    for i in range(n):
        pieza(i)
    if n < total:                                                             # la que está cayendo ahora
        s = (t % 0.95) / 0.95
        alto = 1.0 - (s / 0.5) ** 2 if s < 0.5 else 0.12 * math.sin((s - 0.5) / 0.3 * math.pi) if s < 0.8 else 0.0
        pieza(n, 78 * max(0.0, alto), _lim(s * 6) * (1 - _lim((s - 0.88) / 0.12)))


def _corregir(p, t, color):
    """La palabra mal escrita se endereza, cae a la línea de tiempo y ocupa el sitio de la vieja."""
    ciclo = 3.0
    f = t % ciclo
    sale = _lim((f - ciclo + 0.3) / 0.3)
    entra = _lim(f / 0.2) * (1 - sale)
    arriba, xs = (54, 74, 40, 62), []
    x = -(sum(arriba) + 27) / 2
    for w in arriba:
        xs.append(x)
        x += w + 9
    _pas(p, -190, 16, 380, 28, color, 0.09, 8)                                # la pista, con el hueco de la palabra
    y0, y1 = -44.0, 20.0
    bien = _bota((f - 0.55) / 0.5) if f > 0.55 else 0.0
    cae = _lim((f - 1.15) / 0.75)
    alto = 1.0 - (cae / 0.5) ** 2 if cae < 0.5 else 0.10 * math.sin((cae - 0.5) / 0.3 * math.pi) if cae < 0.8 else 0.0
    for i, w in enumerate(arriba):
        _pas(p, xs[i], y1, w, 20, color, (0.55 if i != 1 else 0.20 * (1 - _lim((cae - 0.4) / 0.1))) * entra, 6)
        if i != 1:
            _pas(p, xs[i], y0, w, 20, CLARO, 0.55 * entra, 6)
    x, w = xs[1], arriba[1]
    y = y0 if f < 1.15 else y1 + (y0 - y1) * max(0.0, alto)
    k = 1 + 0.12 * math.sin(math.pi * _lim((f - 0.55) / 0.3))
    _pas(p, x + w * (1 - k) / 2, y + 10 * (1 - k), w * k, 20 * k, '#5CF2A8' if bien > 0.3 else CLARO, entra, 6)
    if f < 1.0:                                                               # la raya roja que se endereza
        linea = QPainterPath(QPointF(x + 2, y0 + 27))
        for j in range(1, 13):
            linea.lineTo(QPointF(x + 2 + j * (w - 4) / 12, y0 + 27 + (3.2 if j % 2 else -3.2) * (1 - _lim(bien))))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c('#5CF2A8' if bien > 0.5 else '#FF6B6B', entra * (1 - _lim((f - 0.85) / 0.15))), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPath(linea)
    u = _lim((cae - 0.48) / 0.5)
    if 0 < u < 1:
        _pas(p, x - 7 * u, 43, w + 14 * u, 2.6, '#5CF2A8', 0.9 * (1 - u))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(_c('#5CF2A8', 0.7 * (1 - u)), 2.0))
        p.drawRoundedRect(QRectF(x - 9 * u, y1 - 9 * u, w + 18 * u, 20 + 18 * u), 8, 8)


PASOS = {'timeline': _timeline, 'voz': _transcribir, 'ia': _ia, 'diseno': _diseno, 'sfx': _sonido, 'resolve': _colocar, 'grabar': _grabar, 'descarga': _descargar,
         'corregir': _corregir}


def pictograma(p, clave, rect, t, color=None, a=1.0, fraccion=None):
    """La animación de ese paso, encajada en `rect`. `fraccion` (0..1): cuánto lleva la descarga."""
    f = PASOS.get(clave)
    if f is None or a <= 0.004 or rect.width() < 8:
        return
    k = min(rect.width() / ANCHO, rect.height() / ALTO)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(rect.center())
    p.scale(k, k)
    p.setOpacity(p.opacity() * a)
    if clave == 'descarga':
        f(p, t, color or COLOR[clave], fraccion)
    else:
        f(p, t, color or COLOR[clave])
    p.restore()


def dibujar(p, rect, pasos, t, quieto=False):
    """El paso en curso; al cambiar, el anterior se va hacia arriba y entra el nuevo. Con error no se dibuja nada: manda el consejo."""
    vistos = [s for s in pasos if s.get('aterrizo') is not None and s.get('estado') != 'saltado']
    if not vistos:
        return
    actual = vistos[-1]
    fallo = next((s for s in vistos if s['estado'] == 'error'), None)
    if fallo is not None:
        return                                              # con error manda el consejo: la animación se quita de en medio
    u = _sale((t - actual['aterrizo']) / CAMBIO)
    if len(vistos) > 1 and u < 1:
        pictograma(p, vistos[-2]['clave'], rect.translated(0, -26 * u), t, None, 1 - u)
    pictograma(p, actual['clave'], rect.translated(0, 26 * (1 - u)), 1.62 if quieto else t - actual['aterrizo'] + 0.02, None, u)
