# CineCaptions · By Cinema Productions
# 1_codigo/fondos_apariencia.py — v6.14: el fondo de todas las páginas con la apariencia elegida: un lienzo quieto (cacheado) y unas pocas piezas que se mueven.
"""
fondos_apariencia.py  (v6.14)
-----------------------------
Cada apariencia de go_vivo tiene su fondo «hermano» para el resto de las páginas (Estilo, Corrector, Efectos…). Dos capas:

  · el LIENZO: todo lo que no se mueve (rayos, atardecer, papel troquelado, anillos…). Se compone UNA vez por tamaño en el hilo del taller
    (efectos_ui._taller) y luego solo se copia el trozo que haga falta. Lo que costaría dibujar viaja ya hecho en 2_recursos/fondos_estilos (ap_*.jpg / .png);
  · las PIEZAS: de seis a treinta dibujitos ya pintados (sprites) que flotan, caen, brillan o suben. En cada tic se repinta SOLO el rectángulo de cada una (el
    de antes y el de ahora), sin lo que tapan las tarjetas opacas. Al cambiar de página, viajan a su sitio nuevo.

FondoApariencia tiene la misma API que efectos_ui.FondoVivo (que sigue siendo el fondo de las tres apariencias de siempre): crear() da el que toca. Los cielos de
página (proyecto_ui.TarjetaCielo) se vuelven transparentes: hay UN fondo para toda la ventana. Se para si no se ve, si Inicio lo tapa o si se minimiza.
"""
import math
import random
import time

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient, QRegion
from PySide6.QtWidgets import QLabel, QWidget

import apariencias as ap
import movimiento as mov
import vestido
from vestido import col

SIN_PLUMA = Qt.PenStyle.NoPen
SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform


def crear():
    """El fondo de la ventana: el de la apariencia elegida, o el de siempre."""
    if vestido.AP is None:
        import efectos_ui
        return efectos_ui.FondoVivo()
    return FondoApariencia()


def _recurso(nombre):
    from sfx_rules import base_recursos
    return str(base_recursos() / 'fondos_estilos' / nombre)


_T0 = time.perf_counter()                                   # (el reloj de todos los fondos)


# ======================================================================================================================== las piezas
class Pieza:
    """Un dibujito del fondo. `sitios`: {página: (x, y)} en fracción de la ventana ('' = las demás); `flota` = (px, px, periodo s); `gira` = (grados quieta, vaivén,
    periodo); `tam` = escala. `estado(t)` → (cx, cy, giro, escala, opacidad)."""
    __slots__ = ('pm', 'sitios', 'flota', 'gira', 'tam', 'opaca', 'fase', 'x', 'y', 'x0', 'y0', 't0', 'salto', 'caja', 'ancho', 'alto', 'parpadea', 'k', 'k0', 'nombre', 'dx', 'dy', 'vx', 'vy', 'da', 'va', 'cx', 'cy', 'radio', 'base', 'suelta_en', 'golpe', 'sube', 'e')

    def __init__(self, pm, sitios, flota=(3.0, 8.0, 6.0), gira=(0.0, 4.0, 7.0), tam=1.0, opaca=1.0, parpadea=0.0, sube=0.0):
        self.pm, self.sitios = pm, sitios if isinstance(sitios, dict) else {'': sitios}
        self.flota, self.gira, self.tam, self.opaca, self.parpadea, self.sube = flota, gira, tam, opaca, parpadea, sube
        self.fase = random.random() * math.tau
        self.x, self.y = self.x0, self.y0 = self.sitios.get('', next(iter(self.sitios.values())))
        self.t0 = self.salto = -99.0
        self.k = self.k0 = 1.0                                # (el tamaño que le toca en la página; 0 = no está)
        self.nombre = ''                                      # (para que la piel sepa qué pieza es: pieles/<apariencia>_vivo.GESTOS)
        self.dx = self.dy = self.vx = self.vy = self.da = self.va = 0.0                      # lo que la apartan de su sitio (fondo_fisica)
        self.cx = self.cy = self.radio = 0.0
        self.base, self.suelta_en, self.golpe = (0.0, 0.0), -99.0, (-99.0, 0.0)
        self.caja, self.e = QRect(), None                     # (lo que ocupa pintada y cómo va: lo pone el reloj, lo usa el pintado)
        self.ancho, self.alto = pm.width() / pm.devicePixelRatio(), pm.height() / pm.devicePixelRatio()

    @property
    def fija(self):
        """True si vive en un sitio (y entonces va entera a un hueco libre); las que viajan se apagan al acercarse a algo."""
        return type(self) is Pieza and not self.sube and math.hypot(self.ancho, self.alto) * self.tam > 14.0

    def colocar(self, donde, t, retardo=0.0):
        """`donde` = (x, y, tamaño) en la página, o None: se encoge hasta irse."""
        self.x0, self.y0 = self.sitio(t)
        self.k0 = self.talla(t)
        if donde is None:
            self.x, self.y, self.k = self.x0, self.y0, 0.0
        else:
            self.x, self.y, self.k = donde
            if self.k0 < 0.02:                                # (no estaba: nace ya en su sitio)
                self.x0, self.y0 = self.x, self.y
        self.t0 = t + retardo

    def talla(self, t):
        u = (t - self.t0) / 0.62
        return self.k if u >= 1.0 else self.k0 + (self.k - self.k0) * mov.suave(max(0.0, u))

    def ir_a(self, pagina, t, retardo=0.0):
        self.x0, self.y0 = self.sitio(t)
        self.x, self.y = self.sitios.get(pagina) or self.sitios.get('', (self.x, self.y))
        self.t0 = t + retardo

    def sitio(self, t):
        u = (t - self.t0) / 0.62
        if u >= 1.0:
            return self.x, self.y
        k = mov.bota(u) if vestido.PLANO else mov.suave(u)
        return self.x0 + (self.x - self.x0) * k, self.y0 + (self.y - self.y0) * k

    def estado(self, t, w, h, esc):
        fx, fy = self.sitio(t)
        ax, ay, per = self.flota
        a = t * math.tau / per + self.fase
        x, y = fx * w + ax * math.sin(a * 0.7 + 1.0) * esc, fy * h + ay * math.sin(a) * esc
        g0, ga, gp = self.gira
        giro = g0 + (ga * math.sin(t * math.tau / gp + self.fase * 1.7) if ga < 180 else t * ga / gp)
        s, op = self.tam * esc * self.talla(t), self.opaca
        if self.sube:                                         # (las que suben y vuelven a empezar: brasas, polvo)
            u = (fy - (t * self.sube + self.fase * 0.159)) % 1.0
            y = (u * 1.16 - 0.08) * h
            x += 22.0 * esc * math.sin(t * 0.9 + self.fase * 3.0)
            op *= min(1.0, 5.0 * u) * min(1.0, 5.0 * (1.0 - u))
        if self.parpadea:
            op *= 1.0 - self.parpadea * (0.5 + 0.5 * math.sin(a * 1.9))
        q = (t - self.salto) / 0.95
        if 0.0 <= q < 1.0:                                    # un salto: sube, cae y bota
            alza = q / 0.18 if q < 0.18 else mov.caida((q - 0.18) / 0.82)
            y -= 54.0 * esc * mov.sale(alza) if q < 0.18 else 54.0 * esc * alza
            giro += 14.0 * math.sin(q * math.pi * 2.0) * (1.0 - q)
        return x, y, giro, s, op

    def vivo(self, t, w, h, esc):
        """`estado`, con lo que la hayan empujado y el temblor del último golpe."""
        x, y, giro, s, op = self.estado(t, w, h, esc)
        if self.fija:
            self.base, self.radio = (x, y), max(self.ancho, self.alto) * s * 0.5
            x, y, giro = x + self.dx, y + self.dy, giro + self.da
            self.cx, self.cy = x, y
        return x, y, giro, s, op

    def rect(self, e):
        """Lo justo que ocupa, girada como va; vacío si no se ve."""
        x, y, giro, s, op = e
        if op <= 0.01 or s <= 0.01:
            return QRect()
        a, b = self.ancho * s / 2.0, self.alto * s / 2.0
        if giro:
            g = math.radians(giro)
            c, q = abs(math.cos(g)), abs(math.sin(g))
            a, b = a * c + b * q, a * q + b * c
        if self.golpe[1] > 0.05 and time.perf_counter() - _T0 - self.golpe[0] < 0.6:         # (recién chocada: tiembla)
            a, b = a * 1.32, b * 1.32
        return QRect(math.floor(x - a - 2.0), math.floor(y - b - 2.0), int(2.0 * a) + 6, int(2.0 * b) + 6)

    def pintar(self, p, e):
        x, y, giro, s, op = e
        if op <= 0.01 or s <= 0.01:
            return
        p.save()
        p.setOpacity(op)
        p.translate(x, y)
        q, fuerza = time.perf_counter() - _T0 - self.golpe[0], self.golpe[1]
        if 0.0 <= q < 0.5 and fuerza > 0.05:                  # (recién chocada: se aplasta y tiembla)
            b = 0.30 * fuerza * math.exp(-8.0 * q) * math.cos(q * 34.0)
            p.scale(1.0 + b, 1.0 - b)
        if giro:
            p.rotate(giro)
        p.scale(s, s)
        p.drawPixmap(QPointF(-self.ancho / 2.0, -self.alto / 2.0), self.pm)
        p.restore()


def con_nombre(nombres, piezas):
    """Bautiza las piezas, en orden: por ese nombre las conoce su piel (GESTOS)."""
    for n, z in zip(nombres.split(), piezas):
        z.nombre = n
    return piezas


def despejar(e, z, ocupado, w, h):
    """El estado `e` de la pieza `z`, apagándose según se acerca a algo de la página (paneles, vídeos, letras): nunca asoma cortada por detrás."""
    x, y, giro, s, op = e
    r = math.hypot(z.ancho, z.alto) * s / 2.0 if giro else max(z.ancho, z.alto) * s / 2.0
    cerca = 1e9 if r < 9.0 else min(x, y, w - x, h - y) - r + 6.0       # (tampoco cortada por el borde de la ventana)
    for x0, y0, x1, y1 in ocupado:
        dx = x0 - x if x < x0 else x - x1 if x > x1 else 0.0
        dy = y0 - y if y < y0 else y - y1 if y > y1 else 0.0
        if dx < r + 16.0 and dy < r + 16.0:
            cerca = min(cerca, math.hypot(dx, dy) - r)
    return e if cerca >= 14.0 else (x, y, giro, s, op * max(0.0, cerca) / 14.0)


def repartir(piezas, pagina, ocupado, w, h, esc):
    """Cada pieza con sitio propio, entera en el hueco libre más cercano al suyo; la que no cabe en ninguno, no está. Devuelve [(x, y, tamaño)] o None por pieza.
    Todos los sitios de la rejilla a la vez: mirarlos uno a uno costaba 40-70 ms en cada cambio de página."""
    import numpy as np
    puestas, out = [], []
    pagina = 'nuevo' if pagina == 'estilos' else pagina
    lleno = np.array(ocupado, dtype=float).reshape(-1, 4)
    nx, ny = max(2, int(w / 34)), max(2, int(h / 34))
    ix, iy = np.arange(nx + 1) / nx, np.arange(ny + 1) / ny
    for z in piezas:
        sitio = z.sitios.get(pagina) or z.sitios.get('', (z.x, z.y))
        if not z.fija:
            out.append(sitio + (1.0,))
            continue
        mejor = None
        for k in (1.0, 0.8, 0.62):
            r = math.hypot(z.ancho, z.alto) * z.tam * esc * k / 2.0
            mx, my = r + z.flota[0] * esc + 6.0, r + z.flota[1] * esc + 6.0
            if 2 * mx > w or 2 * my > h:
                continue
            x, y = mx + (w - 2 * mx) * ix, my + (h - 2 * my) * iy
            en_x = (x + mx + 8 > lleno[:, :1]) & (x - mx - 8 < lleno[:, 2:3])         # (qué columnas y qué filas de sitios pisa cada rectángulo)
            en_y = (y + my + 8 > lleno[:, 1:2]) & (y - my - 8 < lleno[:, 3:4])
            pisa = (en_x[:, :, None] & en_y[:, None, :]).any(axis=0)                  # (sin multiplicar matrices: eso despierta los hilos de BLAS y, con el equipo cargado, los espera)
            for a, b, c in puestas:
                pisa |= np.hypot(x[:, None] - a, y[None] - b) < r + c + 22.0
            d = np.hypot(x[:, None] - sitio[0] * w, y[None] - sitio[1] * h)
            d[pisa] = np.inf
            i, j = divmod(int(d.argmin()), ny + 1)
            if d[i, j] < np.inf:
                mejor = float(d[i, j]), float(x[i]), float(y[j]), k, r
                break
        if mejor is None or mejor[0] > 0.42 * w:              # (muy lejos de su sitio: mejor que no esté)
            out.append(None)
        else:
            puestas.append((mejor[1], mejor[2], mejor[4]))
            out.append((mejor[1] / w, mejor[2] / h, mejor[3]))
    return out


def sprite(w, h, dpr, dibujar):
    """Un dibujito de w×h (unidades lógicas) pintado una vez: `dibujar(p)` con (0, 0) arriba a la izquierda. Con algo de sobra (×1,25) para que crecer no lo ablande."""
    k = max(1.0, float(dpr)) * 1.25
    pm = QPixmap(int(math.ceil(w * k)), int(math.ceil(h * k)))
    pm.setDevicePixelRatio(k)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHints(SUAVE)
    p.setPen(SIN_PLUMA)
    dibujar(p)
    p.end()
    return pm


def imagen(nombre, ancho, dpr):
    """Un sprite que viaja ya dibujado (PNG con transparencia), a `ancho` px lógicos."""
    img = QImage(_recurso(nombre))
    if img.isNull():
        return sprite(4, 4, 1.0, lambda p: None)
    k = max(1.0, float(dpr)) * 1.15
    if img.width() > ancho * k:
        img = img.scaledToWidth(int(ancho * k), Qt.TransformationMode.SmoothTransformation)
    pm = QPixmap.fromImage(img)
    pm.setDevicePixelRatio(img.width() / float(ancho))
    return pm


# ======================================================================================================================== los motivos
class Motivo:
    """Lo de cada apariencia. `lienzo(p, w, h, pagina)` se pinta en el TALLER (QImage; sin letras ni QPixmap); `piezas(w, h, dpr)` en la interfaz."""
    PLACA = ''                      # la imagen de 2_recursos/fondos_estilos que llena el lienzo ('' = se dibuja)
    SALTA = 0.0                     # cada cuántos segundos salta una pieza (0 = nunca)
    FPS = 24
    VELO = 0.0                      # cuánto se ve la placa detrás de las ventanas secundarias

    def __init__(self, a):
        self.a = a

    def degradado(self, p, w, h, pagina=''):
        cs = self.a.fondo_de(pagina)
        g = QLinearGradient(0, 0, 0, h)
        for i, c in enumerate(cs):
            g.setColorAt(i / max(1, len(cs) - 1), QColor(c))
        p.fillRect(QRectF(0, 0, w, h), g)

    def lienzo(self, p, w, h, pagina=''):
        if self.PLACA:
            img = QImage(_recurso(self.PLACA))
            if not img.isNull():
                k = max(w / img.width(), h / img.height())
                sw, sh = w / k, h / k
                p.drawImage(QRectF(0, 0, w, h), img, QRectF((img.width() - sw) / 2.0, (img.height() - sh) / 2.0, sw, sh))
                return
        self.degradado(p, w, h, pagina)

    def piezas(self, dpr):
        return []

    def dialogo(self, p, w, h):
        """El fondo de una ventana secundaria: oscuro (el del panel) con el lienzo apenas insinuado arriba a la derecha."""
        p.fillRect(QRectF(0, 0, w, h), QColor(vestido.fondo_ventana()))
        if self.PLACA and self.VELO:
            p.save()
            p.setOpacity(self.VELO)
            self.lienzo(p, w, h)
            p.restore()


class Rayos(Motivo):
    """«Plano»: rayos de sol amarillos y las piezas de su GO (la ficha Aa, la onda, el sello, la bola, el triángulo) flotando; de vez en cuando, una salta."""
    SALTA = 4.2
    AZUL, ROJO, MORADO, TURQUESA, TINTA = '#2459D3', '#E5431D', '#7D26BB', '#12CDE0', '#1B2140'

    def _abanico(self, p, cx, cy, largo, color, n=18, giro=3.0):
        p.setRenderHints(SUAVE)
        p.setPen(SIN_PLUMA)
        p.setBrush(QColor(color))
        for i in range(n):
            a0 = math.radians(giro + i * 360.0 / n)
            a1 = a0 + math.radians(180.0 / n)
            p.drawPolygon(QPolygonF([QPointF(cx, cy), QPointF(cx + largo * math.cos(a0), cy + largo * math.sin(a0)),
                                     QPointF(cx + largo * math.cos(a1), cy + largo * math.sin(a1))]))

    def lienzo(self, p, w, h, pagina=''):
        claro, vivo = self.a.fondo[0], self.a.fondo[-1]
        p.fillRect(QRectF(0, 0, w, h), QColor(vivo))
        self._abanico(p, w * 0.5, h * 0.52, math.hypot(w, h), claro)

    def dialogo(self, p, w, h):
        base = vestido.fondo_ventana()
        p.fillRect(QRectF(0, 0, w, h), QColor(base))
        self._abanico(p, w * 1.02, -h * 0.04, math.hypot(w, h) * 1.2, ap.mezcla(base, '#FFFFFF', 0.028), 22)

    # -- dibujos (con su canto duro)
    def _bola(self, color, d):
        def f(p):
            p.setBrush(QColor(ap.mezcla(color, '#000000', 0.26)))
            p.drawEllipse(QRectF(0, 0, d, d))
            c = QPainterPath()
            c.addEllipse(QRectF(0, 0, d, d))
            p.setClipPath(c)
            p.setBrush(QColor(color))
            p.drawEllipse(QRectF(0, -d * 0.09, d, d))
            p.setBrush(col('#FFFFFF', 150))
            p.drawEllipse(QRectF(d * 0.22, d * 0.17, d * 0.19, d * 0.19))
        return d, d, f

    def _ficha(self, color, w, h, r, dentro):
        def f(p):
            p.setBrush(QColor(ap.mezcla(color, '#1B2140', 0.36)))
            p.drawRoundedRect(QRectF(0, 7, w, h), r, r)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(0, 0, w, h), r, r)
            dentro(p, w, h)
        return w, h + 7, f

    def _letras(self, p, w, h):
        fam = vestido._familia()
        q = QFont(fam or 'Arial')
        q.setPixelSize(int(h * 0.56))
        q.setWeight(QFont.Weight.Bold)
        p.setFont(q)
        p.setPen(QColor('#FFFFFF'))
        p.drawText(QRectF(0, -h * 0.02, w, h), int(Qt.AlignmentFlag.AlignCenter), 'Aa')

    def _onda(self, p, w, h):
        altos = (0.18, 0.34, 0.24, 0.52, 0.40, 0.58, 0.30, 0.46, 0.20)
        paso = w * 0.72 / len(altos)
        for i, a in enumerate(altos):
            p.setBrush(QColor(self.ROJO if i in (3, 6) else self.TINTA))
            x = w * 0.14 + paso * (i + 0.5)
            p.drawRoundedRect(QRectF(x - 2.6, h / 2 - h * a / 2, 5.2, h * a), 2.6, 2.6)

    def _triangulo(self, color, d):
        def f(p):
            for dy, c in ((d * 0.10, ap.mezcla(color, '#1B2140', 0.34)), (0.0, color)):
                p.setBrush(QColor(c))
                p.setPen(QPen(QColor(c), d * 0.16, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolygon(QPolygonF([QPointF(d * 0.16, d * 0.14 + dy), QPointF(d * 0.86, d * 0.48 + dy), QPointF(d * 0.16, d * 0.80 + dy)]))
        return d, d * 1.05, f

    def _sello(self, p):
        p.setBrush(QColor(self.TINTA))                                    # placa
        p.setBrush(QColor(ap.mezcla(self.TURQUESA, '#1B2140', 0.35)))
        p.drawRoundedRect(QRectF(0, 88, 118, 20), 5, 5)
        p.setBrush(QColor(self.TURQUESA))
        p.drawRoundedRect(QRectF(0, 82, 118, 19), 5, 5)
        p.setBrush(QColor(self.TINTA))
        p.drawRoundedRect(QRectF(12, 62, 94, 21), 6, 6)
        p.setBrush(QColor(ap.mezcla(self.ROJO, '#1B2140', 0.24)))
        p.drawRect(QRectF(49, 28, 20, 35))
        p.setBrush(QColor(self.ROJO))
        p.drawEllipse(QRectF(35, 0, 48, 46))
        p.setBrush(col('#FFFFFF', 150))
        p.drawEllipse(QRectF(45, 8, 10, 10))

    def _capsula(self, color, w=30, h=11):
        def f(p):
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(0, 0, w, h), h / 2, h / 2)
        return w, h, f

    def _rizo(self, color):
        def f(p):
            c = QPainterPath(QPointF(5, 34))
            for i in range(3):
                x = 5 + i * 15
                c.cubicTo(QPointF(x + 2, 10 - i * 3), QPointF(x + 13, 46 - i * 9), QPointF(x + 15, 26 - i * 7))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(color), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPath(c)
        return 58, 46, f

    def piezas(self, dpr):
        S = lambda t: sprite(t[0], t[1], dpr, t[2])
        aa, onda = S(self._ficha(self.AZUL, 104, 104, 26, self._letras)), S(self._ficha('#FFFFFF', 138, 76, 24, self._onda))
        sello = sprite(118, 108, dpr, self._sello)
        L, R, C = 'nuevo', 'editor', 'caja'
        return con_nombre('aa onda sello bola_grande tri bola_blanca rizo capsula capsula2 bola', [
            Pieza(aa, {'': (0.045, 0.30), L: (0.075, 0.155), R: (0.935, 0.17), C: (0.13, 0.645)}, (3, 9, 6.4), (-9, 5, 8.1)),
            Pieza(onda, {'': (0.955, 0.78), L: (0.905, 0.90), R: (0.045, 0.42), C: (0.80, 0.70)}, (4, 8, 7.2), (7, 4, 9.0)),
            Pieza(sello, {'': (0.05, 0.86), L: (0.085, 0.875), R: (0.955, 0.86), C: (0.5, 1.4)}, (2, 6, 7.9), (-8, 4, 7.0)),
            Pieza(S(self._bola(self.MORADO, 62)), {'': (0.955, 0.24), L: (0.865, 0.135), R: (0.07, 0.80), C: (0.90, 0.085)}, (4, 11, 5.4), (0, 0, 9)),
            Pieza(S(self._triangulo(self.TURQUESA, 58)), {'': (0.93, 0.50), L: (0.965, 0.30), R: (0.965, 0.47), C: (0.13, 0.10)}, (5, 9, 6.1), (12, 10, 6.6)),
            Pieza(S(self._bola('#FFFFFF', 30)), {'': (0.10, 0.60), L: (0.20, 0.09), R: (0.028, 0.23), C: (0.07, 0.36)}, (5, 10, 4.7), (0, 0, 9)),
            Pieza(S(self._rizo(self.AZUL)), {'': (0.885, 0.095), L: (0.965, 0.56), R: (0.10, 0.93), C: (0.90, 0.34)}, (4, 7, 6.8), (10, 9, 7.7)),
            Pieza(S(self._capsula(self.ROJO)), {'': (0.13, 0.13), L: (0.035, 0.42), R: (0.90, 0.955), C: (0.44, 0.03)}, (6, 9, 5.8), (-28, 12, 6.2)),
            Pieza(S(self._capsula(self.MORADO, 26, 10)), {'': (0.80, 0.955), L: (0.025, 0.66), R: (0.20, 0.955), C: (0.93, 0.56)}, (6, 9, 6.6), (34, 14, 7.4)),
            Pieza(S(self._bola(self.ROJO, 24)), {'': (0.22, 0.955), L: (0.79, 0.955), R: (0.985, 0.65), C: (0.50, 0.60)}, (5, 9, 5.1), (0, 0, 9)),
        ])


def _luz(color, d):
    """Una luz redonda: el centro casi blanco y el borde se apaga."""
    def f(p):
        g = QRadialGradient(QPointF(d / 2, d / 2), d / 2)
        g.setColorAt(0.0, col(ap.mezcla(color, '#FFFFFF', 0.72), 255))
        g.setColorAt(0.16, col(ap.mezcla(color, '#FFFFFF', 0.30), 220))
        g.setColorAt(0.42, col(color, 70))
        g.setColorAt(1.0, col(color, 0))
        p.setBrush(g)
        p.drawEllipse(QRectF(0, 0, d, d))
    return f


class Orbita(Pieza):
    """Una pieza que da vueltas por una elipse inclinada: `orbita` = (centro x, centro y en fracción de la ventana; semiejes en fracción del ALTO; grados; periodo s)."""
    __slots__ = ('orbita',)

    def __init__(self, pm, orbita, tam=1.0, opaca=1.0):
        super().__init__(pm, (0.5, 0.5), tam=tam, opaca=opaca)
        self.orbita = orbita

    def estado(self, t, w, h, esc):
        cx, cy, rx, ry, g, per = self.orbita
        a, g = self.fase + t * math.tau / per, math.radians(g)
        x, y = rx * h * math.cos(a), ry * h * math.sin(a)
        cerca = 0.5 + 0.5 * math.sin(a)                       # (por delante, más grande y más viva)
        return cx * w + x * math.cos(g) - y * math.sin(g), cy * h + x * math.sin(g) + y * math.cos(g), 0.0, self.tam * esc * (0.7 + 0.5 * cerca), self.opaca * (0.45 + 0.55 * cerca)


class Cometa(Orbita):
    """Un enjambre con su estela: da la vuelta por una elipse mirando siempre hacia donde va (el dibujo mira a la derecha)."""
    __slots__ = ()

    def estado(self, t, w, h, esc):
        x, y, _g, _s, op = Orbita.estado(self, t, w, h, esc)
        x2, y2 = Orbita.estado(self, t + 0.05, w, h, esc)[:2]
        a = self.fase + t * math.tau / self.orbita[5]
        return x, y, math.degrees(math.atan2(y2 - y, x2 - x)), self.tam * esc * (0.92 + 0.10 * math.sin(a * 3.0)), op


class Carril(Pieza):
    """Un clip que viene del horizonte por su carril: nace pequeño en el punto de fuga y crece hasta salir por abajo."""
    __slots__ = ('dx', 'per')

    def __init__(self, pm, dx, per, fase):
        super().__init__(pm, (0.5, 0.5))
        self.dx, self.per, self.fase = dx, per, fase

    def estado(self, t, w, h, esc):
        u = (t / self.per + self.fase) % 1.0
        k = u ** 2.6
        return (0.5 + self.dx * k) * w, (0.565 + 0.56 * k) * h, 0.0, esc * (0.04 + 1.05 * k), min(1.0, 5.0 * u) * 0.92


def _estrellas(dpr, n, color, zona=lambda x, y: True, d=(5, 11)):
    azar, salen = random.Random(23), []
    dibujos = [sprite(k, k, dpr, _luz(color, k)) for k in d]
    while len(salen) < n:
        x, y = azar.uniform(0.01, 0.99), azar.uniform(0.02, 0.98)
        if zona(x, y):
            salen.append(Pieza(dibujos[len(salen) % len(dibujos)], (x, y), (0.0, 0.0, azar.uniform(2.6, 5.5)), (0.0, 0.0, 9.0), opaca=0.95, parpadea=0.9))
    return salen


class Estrellas(Motivo):
    """«Agujero negro»: su disco de acreción, quieto, y encima chispas de materia que caen dando vueltas y estrellas que titilan."""
    PLACA, FPS, VELO = 'ap_agujero.jpg', 24, 0.16

    def piezas(self, dpr):
        s, m = sprite(26, 26, dpr, _luz('#FFB84A', 26)), sprite(15, 15, dpr, _luz('#FFD98A', 15))
        return ([Orbita(s if i % 3 == 0 else m, (0.5, 0.47, 0.52 + 0.035 * (i % 7), 0.27 + 0.02 * (i % 7), -17.0, -(15.0 + 3.1 * (i % 7)))) for i in range(12)]
                + _estrellas(dpr, 12, '#DCE4FF', lambda x, y: abs(x - 0.5) > 0.36 and abs(y - 0.5) > 0.30))


class Gotas(Motivo):
    """«Metal líquido»: el estudio naranja con sus gotas de cromo flotando, cada una con su sombra blanda en la pared."""
    PLACA, FPS, VELO = 'ap_metal.jpg', 20, 0.07

    def _gota(self, n, d, dpr):
        img = QImage(_recurso('ap_metal_%d.png' % n))
        w, h = d * 1.7, d * 1.85

        def f(p):
            g = QRadialGradient(QPointF(w * 0.56, h * 0.60), d * 0.72)
            for u, a in ((0.0, 92), (0.45, 70), (0.75, 26), (1.0, 0)):
                g.setColorAt(u, col('#8A2408', a))
            p.setBrush(g)
            p.drawEllipse(QPointF(w * 0.56, h * 0.60), d * 0.72, d * 0.72)
            alto = d * img.height() / max(1, img.width())
            p.drawImage(QRectF((w - d) / 2, h * 0.44 - alto / 2, d, alto), img)
        return sprite(w, h, dpr, f)

    def piezas(self, dpr):
        L, R, C = 'nuevo', 'editor', 'caja'
        g = [(3, 150, {'': (0.052, 0.27), L: (0.062, 0.18), R: (0.935, 0.20), C: (0.86, 0.60)}), (1, 104, {'': (0.955, 0.74), L: (0.93, 0.86), R: (0.045, 0.45), C: (0.10, 0.66)}),
             (2, 82, {'': (0.05, 0.82), L: (0.085, 0.86), R: (0.955, 0.80), C: (0.88, 0.09)}), (1, 58, {'': (0.95, 0.30), L: (0.885, 0.13), R: (0.065, 0.82), C: (0.13, 0.10)}),
             (3, 46, {'': (0.925, 0.52), L: (0.965, 0.38), R: (0.965, 0.52), C: (0.94, 0.37)}), (2, 34, {'': (0.10, 0.56), L: (0.21, 0.09), R: (0.03, 0.24), C: (0.07, 0.31)}),
             (1, 28, {'': (0.20, 0.965), L: (0.80, 0.955), R: (0.985, 0.66), C: (0.5, 0.62)})]
        return con_nombre('gota ' * 7, [Pieza(self._gota(n, d, dpr), s, (6.0, 9.0 + d * 0.05, 7.0 + i * 0.9), (0.0, 0.0, 9.0)) for i, (n, d, s) in enumerate(g)])


class Brasas(Motivo):
    """«Enjambre»: las estelas de partículas, quietas, tres enjambres que cruzan la página con su cola y brasas que suben y se apagan."""
    PLACA, FPS, VELO = 'ap_enjambre.jpg', 20, 0.30

    @staticmethod
    def _enjambre(largo, alto, n, semilla):
        azar = random.Random(semilla)

        def f(p):
            for _ in range(n):
                u = azar.random() ** 1.5                                         # 0 = la cabeza (a la derecha), 1 = la punta de la cola
                ancho = alto * (0.05 + 0.40 * u ** 1.2)
                x, y = largo * (0.93 - 0.90 * u), alto / 2.0 + azar.gauss(0.0, 0.42) * ancho + alto * 0.16 * math.sin(u * 3.4)
                r, a = azar.uniform(0.5, 1.5) * (1.15 - 0.5 * u), 255 * (1.0 - u) ** 1.1 * azar.uniform(0.35, 1.0)
                p.setBrush(col(ap.mezcla('#FFD08A', '#D9560F', min(1.0, 0.15 + u)), a))
                p.drawEllipse(QPointF(x, y), r, r)
        return f

    def piezas(self, dpr):
        azar = random.Random(4)
        nubes = [Cometa(sprite(l, a, dpr, self._enjambre(l, a, n, i)), orb, opaca=0.95)
                 for i, (l, a, n, orb) in enumerate(((250, 74, 620, (0.5, 0.50, 0.72, 0.43, -6.0, 21.0)), (190, 58, 430, (0.5, 0.52, 0.66, 0.47, 8.0, -27.0)),
                                                     (150, 48, 300, (0.5, 0.46, 0.76, 0.38, 3.0, 33.0))))]
        d = [sprite(k, k, dpr, _luz(c, k)) for k, c in ((9, '#FF9A3D'), (14, '#FFB04A'), (20, '#FF7A1E'), (7, '#FFD08A'))]
        return nubes + [Pieza(d[i % 4], (azar.random(), azar.random()), (7.0, 0.0, azar.uniform(4, 8)), (0.0, 0.0, 9.0), opaca=0.95, parpadea=0.45, sube=azar.uniform(0.018, 0.05)) for i in range(24)]


class Horizonte(Motivo):
    """«Autopista»: el atardecer con la ciudad de barras y los carriles de la línea de tiempo; los clips vienen del horizonte."""
    PLACA, FPS, VELO = 'ap_autopista.jpg', 24, 0.30

    def _clip(self, color, dx, dpr):
        w, h, sesgo = 150.0, 46.0, -dx * 34.0

        def f(p):
            c = QPainterPath()
            c.addPolygon(QPolygonF([QPointF(62, 10), QPointF(40 + w - 22, 10), QPointF(40 + w + sesgo, 10 + h), QPointF(40 + sesgo, 10 + h)]))
            c.closeSubpath()
            p.setPen(QPen(col(color, 46), 16.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(col(color, 46))
            p.drawPath(c)
            p.setPen(QPen(QColor(ap.mezcla(color, '#FFFFFF', 0.55)), 4.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(QColor(color))
            p.drawPath(c)
        return sprite(w + 80, h + 24, dpr, f)

    def piezas(self, dpr):
        cs = ('#E0246E', '#FF9A3D', '#FFE3B0', '#8A3BD8')
        return ([Carril(self._clip(cs[i % 4], dx, dpr), dx, 9.0 + 1.3 * (i % 3), i * 0.137) for i, dx in enumerate((-0.62, 0.60, -0.40, 0.42, -0.60, 0.62, -0.41, 0.40))]
                + _estrellas(dpr, 9, '#FFE6D0', lambda x, y: y < 0.14))


class Destellos(Motivo):
    """«Cristal»: el estudio a oscuras con la gema y destellos de espectro que se encienden y se apagan por la pared."""
    PLACA, FPS = 'ap_cristal.jpg', 20

    def dialogo(self, p, w, h):                              # (el diamante, a oscuras, parecía una mancha: solo las bandas de luz del estudio)
        super().dialogo(p, w, h)
        p.setRenderHints(SUAVE)
        p.setPen(SIN_PLUMA)
        p.setBrush(col('#FFFFFF', 7))
        for x, a in ((0.12, 0.17), (0.56, 0.24)):
            p.drawPolygon(QPolygonF([QPointF(w * x, 0), QPointF(w * (x + a), 0), QPointF(w * (x + a) + h * 0.45, h), QPointF(w * x + h * 0.45, h)]))

    def _arcoiris(self, w, h, dpr):
        chico = QImage(48, 24, QImage.Format.Format_ARGB32_Premultiplied)
        chico.fill(Qt.GlobalColor.transparent)
        p = QPainter(chico)
        for i in range(48):
            u = i / 47.0
            c = QColor.fromHsvF(0.02 + 0.74 * u, 0.62, 1.0)
            g = QLinearGradient(0, 0, 0, 24)
            for y, a in ((0.0, 0.0), (0.5, 1.0), (1.0, 0.0)):
                c.setAlphaF(a * math.sin(math.pi * u) ** 0.7 * 0.80)
                g.setColorAt(y, c)
            p.fillRect(QRectF(i, 0, 1, 24), g)
        p.end()
        return sprite(w, h, dpr, lambda p: p.drawImage(QRectF(0, 0, w, h), chico))

    def piezas(self, dpr):
        azar = random.Random(9)
        d = [self._arcoiris(118, 44, dpr), self._arcoiris(76, 30, dpr), self._arcoiris(160, 34, dpr)]
        sitios = ((0.05, 0.20), (0.94, 0.30), (0.07, 0.62), (0.95, 0.70), (0.22, 0.07), (0.86, 0.10), (0.12, 0.90), (0.90, 0.93), (0.03, 0.42), (0.975, 0.50), (0.42, 0.96), (0.66, 0.955))
        return con_nombre('destello ' * 12, [Pieza(d[i % 3], s, (10.0, 7.0, azar.uniform(5, 9)), (azar.uniform(-46, 46), 7.0, 11.0), opaca=1.0, parpadea=1.0) for i, s in enumerate(sitios)])


class Constelaciones(Motivo):
    """«Astrolabio vivo»: el mecanismo de bronce; por sus aros corren planetas pequeños y alrededor titilan las estrellas grabadas."""
    PLACA, FPS, VELO = 'ap_astrolabio.jpg', 18, 0.20

    def piezas(self, dpr):
        def planeta(d, c):
            def f(p):
                _luz(c, d)(p)
                g = QRadialGradient(QPointF(d * 0.45, d * 0.43), d * 0.20)
                g.setColorAt(0.0, QColor(ap.mezcla(c, '#FFFFFF', 0.7)))
                g.setColorAt(1.0, QColor(c))
                p.setBrush(g)
                p.drawEllipse(QPointF(d / 2, d / 2), d * 0.17, d * 0.17)
            return sprite(d, d, dpr, f)
        oro, verde, chico = planeta(44, '#E2B36B'), planeta(34, '#2BE3A0'), planeta(24, '#FFE0A6')
        ejes = ((oro, 0.545, 0.50, 20.0, 26.0), (verde, 0.66, 0.40, 16.0, -34.0), (chico, 0.72, 0.60, 0.0, 44.0), (oro, 0.80, 0.52, -12.0, -52.0), (chico, 0.60, 0.46, 40.0, 30.0), (verde, 0.86, 0.66, 8.0, 60.0))
        return con_nombre('planeta ' * 6, [Orbita(pm, (0.5, 0.5, rx, ry, g, per)) for pm, rx, ry, g, per in ejes]) + _estrellas(dpr, 16, '#BFF5DF', lambda x, y: abs(x - 0.5) > 0.30)


class Papel(Motivo):
    """«Garganta»: el túnel de papel troquelado y recortes (la onda de la voz, círculos, virutas) que flotan con su sombra dura."""
    PLACA, FPS, VELO, SALTA = 'ap_garganta.jpg', 20, 0.34, 6.0

    def _recorte(self, w, h, dpr, camino, color):
        def f(p):
            p.translate(4, 4)
            c = camino(w, h)
            p.setBrush(col('#2A0710', 105))
            p.drawPath(c.translated(4.0, 7.0))
            p.setBrush(QColor(ap.mezcla(color, '#7A1F1C', 0.34)))
            p.drawPath(c.translated(0.0, 2.5))
            p.setBrush(QColor(color))
            p.drawPath(c)
        return sprite(w + 14, h + 18, dpr, f)

    @staticmethod
    def _onda(w, h):
        c = QPainterPath()
        c.setFillRule(Qt.FillRule.WindingFill)
        altos = (0.30, 0.62, 0.44, 1.0, 0.70, 0.88, 0.40, 0.66, 0.28)
        paso = w / len(altos)
        for i, a in enumerate(altos):
            c.addRoundedRect(QRectF(i * paso, h / 2 - h * a / 2, paso * 0.62, h * a), paso * 0.31, paso * 0.31)
        return c

    @staticmethod
    def _mancha(w, h, n=9, k=0.09):
        c, ps = QPainterPath(), []
        for i in range(n * 2):
            a, r = i * math.pi / n, 1.0 - k * (0.5 + 0.5 * math.sin(i * 2.7 + 0.8))
            ps.append(QPointF(w / 2 + w / 2 * r * math.cos(a), h / 2 + h / 2 * r * math.sin(a)))
        c.moveTo((ps[-1] + ps[0]) / 2)
        for a, b in zip(ps, ps[1:] + ps[:1]):
            c.quadTo(a, (a + b) / 2)
        return c

    def _aro(self, w, h):
        c = self._mancha(w, h)
        c.addPath(self._mancha(w * 0.52, h * 0.52).translated(w * 0.24, h * 0.24))
        c.setFillRule(Qt.FillRule.OddEvenFill)
        return c

    def piezas(self, dpr):
        L, R, C = 'nuevo', 'editor', 'caja'
        crema, coral, vino, rosa = '#FBE3CC', '#E9735A', '#6E1626', '#F6B49A'
        r = self._recorte
        return con_nombre('onda aro mancha mancha2 onda2 mancha3 mancha4', [Pieza(r(128, 74, dpr, self._onda, crema), {'': (0.05, 0.28), L: (0.068, 0.15), R: (0.94, 0.20), C: (0.80, 0.64)}, (3, 8, 6.6), (-8, 4, 8.0)),
                Pieza(r(104, 104, dpr, self._aro, coral), {'': (0.955, 0.74), L: (0.925, 0.875), R: (0.045, 0.44), C: (0.10, 0.62)}, (4, 8, 7.4), (10, 14, 9.5)),
                Pieza(r(84, 84, dpr, self._mancha, rosa), {'': (0.05, 0.84), L: (0.075, 0.87), R: (0.955, 0.82), C: (0.88, 0.09)}, (3, 7, 8.1), (0, 12, 8.8)),
                Pieza(r(54, 54, dpr, self._mancha, vino), {'': (0.95, 0.27), L: (0.885, 0.12), R: (0.065, 0.82), C: (0.13, 0.10)}, (5, 10, 5.7), (0, 12, 7.1)),
                Pieza(r(62, 38, dpr, self._onda, coral), {'': (0.925, 0.50), L: (0.965, 0.36), R: (0.965, 0.50), C: (0.93, 0.36)}, (5, 9, 6.2), (12, 8, 6.4)),
                Pieza(r(30, 30, dpr, self._mancha, crema), {'': (0.105, 0.58), L: (0.205, 0.09), R: (0.03, 0.24), C: (0.08, 0.38)}, (5, 10, 5.0), (0, 20, 6.0)),
                Pieza(r(26, 26, dpr, self._mancha, coral), {'': (0.20, 0.955), L: (0.80, 0.955), R: (0.985, 0.66), C: (0.52, 0.03)}, (6, 9, 5.4), (0, 20, 6.7))])


class Pelicula(Motivo):
    """«Hélice de cine»: la cinta enrollada en el disco del proyector, trozos de película que flotan y el polvo que cruza la luz."""
    PLACA, FPS, VELO = 'ap_helice.jpg', 20, 0.16
    FOTOGRAMAS = ('#F2CF3A', '#C8431C', '#F6EBD2', '#2B7A6B', '#E98A2B')
    BARRAS = (('#2F63DB', -0.10), ('#10C4D9', 0.12), ('#EA4418', -0.16), ('#8A2BD0', 0.02))

    def _tira(self, n, ancho, dpr, primero):
        """Un trozo de película de `n` fotogramas, cada uno de un color y con la marca, como en su GO."""
        paso, m = ancho * 0.98, 10.0
        alto = paso * n

        def f(p):
            p.setBrush(col('#000000', 70))
            p.drawRoundedRect(QRectF(m + 4, m + 7, ancho, alto), 4, 4)
            p.setBrush(QColor('#17110C'))
            p.drawRoundedRect(QRectF(m, m, ancho, alto), 4, 4)
            for i in range(n * 4):
                for x in (m + ancho * 0.045, m + ancho * 0.875):
                    p.setBrush(col('#E8CF9C', 150 if (i + primero) % 5 else 235))
                    p.drawRoundedRect(QRectF(x, m + (i + 0.28) * paso / 4.0, ancho * 0.08, paso * 0.115), 1.6, 1.6)
            for i in range(n):
                c = QRectF(m + ancho * 0.18, m + i * paso + paso * 0.05, ancho * 0.64, paso * 0.90)
                p.setBrush(QColor(self.FOTOGRAMAS[(i + primero) % len(self.FOTOGRAMAS)]))
                p.drawRoundedRect(c, 4, 4)
                d = c.width() * 0.76
                p.setBrush(QColor('#FBF6EC'))
                p.drawEllipse(c.center(), d / 2, d / 2)
                for k, (color, dx) in enumerate(self.BARRAS):
                    p.setBrush(QColor(color))
                    p.drawRoundedRect(QRectF(c.center().x() + d * (dx - 0.25), c.center().y() + d * (-0.27 + 0.145 * k), d * 0.50, d * 0.10), d * 0.05, d * 0.05)
            g = QLinearGradient(m, m, m + ancho, m + alto)                              # (la luz cálida del proyector, de lado)
            for u, a in ((0.0, 0), (0.45, 26), (1.0, 120)):
                g.setColorAt(u, col('#2A1606', a))
            p.setBrush(g)
            p.drawRoundedRect(QRectF(m, m, ancho, alto), 4, 4)
        return sprite(ancho + 2 * m + 4, alto + 2 * m + 8, dpr, f)

    def piezas(self, dpr):
        azar = random.Random(6)
        L, R, C = 'nuevo', 'editor', 'caja'
        tiras = [Pieza(self._tira(3, 84, dpr, 0), {'': (0.047, 0.34), L: (0.050, 0.235), R: (0.945, 0.27), C: (0.88, 0.14)}, (3, 10, 7.4), (-13, 4, 9.1)),
                 Pieza(self._tira(2, 92, dpr, 3), {'': (0.955, 0.80), L: (0.945, 0.86), R: (0.045, 0.50), C: (0.10, 0.09)}, (4, 9, 8.2), (15, 5, 8.3)),
                 Pieza(self._tira(2, 62, dpr, 1), {'': (0.955, 0.24), L: (0.905, 0.135), R: (0.955, 0.84), C: (0.5, 1.5)}, (4, 11, 6.3), (-22, 6, 7.6)),
                 Pieza(self._tira(1, 64, dpr, 4), {'': (0.055, 0.87), L: (0.085, 0.885), R: (0.050, 0.86), C: (0.5, 1.5)}, (4, 10, 5.7), (18, 9, 6.9))]

        def mota(d, aro):
            def f(p):
                g = QRadialGradient(QPointF(d / 2, d / 2), d / 2)
                for u, a in ((0.0, 60), (0.70, 64), (0.86, 120 if aro else 40), (1.0, 0)):
                    g.setColorAt(u, col('#FFE9BE', a))
                p.setBrush(g)
                p.drawEllipse(QRectF(0, 0, d, d))
            return sprite(d, d, dpr, f)
        d = [mota(26, True), mota(44, True), sprite(10, 10, dpr, _luz('#FFE3A8', 10)), sprite(6, 6, dpr, _luz('#FFF4D8', 6))]
        return con_nombre('tira tira tira cuadro', tiras) + [Pieza(d[(0, 2, 3, 1, 3, 2)[i % 6]], (azar.random(), azar.random()), (12.0, 0.0, azar.uniform(6, 12)), (0.0, 0.0, 9.0), opaca=0.85, parpadea=0.55, sube=azar.uniform(0.007, 0.022))
                for i in range(18)]


class Globos(Motivo):
    """«Fábrica de palabras»: cada página de un color vivo, con las letras infladas del GO y bolas que botan."""
    FPS, SALTA = 24, 3.6

    def lienzo(self, p, w, h, pagina=''):
        self.degradado(p, w, h, pagina)
        c = self.a.fondo_de(pagina)
        g = QRadialGradient(QPointF(w * 0.5, h * 0.40), max(w, h) * 0.62)                      # la luz del estudio, blanda, en el centro
        g.setColorAt(0.0, col(ap.mezcla(c[0], '#FFFFFF', 0.045), 210))
        g.setColorAt(1.0, col(c[0], 0))
        p.fillRect(QRectF(0, 0, w, h), g)

    def dialogo(self, p, w, h):                              # (una ventana es otra página: su color, liso)
        self.lienzo(p, w, h)

    def _letra(self, n, alto, dpr):
        img = QImage(_recurso('ap_fabrica_%d.png' % n))
        w = alto * img.width() / max(1, img.height())
        sombra = QImage(img.size(), QImage.Format.Format_ARGB32_Premultiplied)
        sombra.fill(Qt.GlobalColor.transparent)
        q = QPainter(sombra)
        q.drawImage(0, 0, img)
        q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        q.fillRect(sombra.rect(), col('#0A0F3A', 58))
        q.end()

        def f(p):
            p.drawImage(QRectF(12, 18, w, alto), sombra)
            p.drawImage(QRectF(4, 4, w, alto), img)
        return sprite(w + 20, alto + 26, dpr, f)

    def _bola(self, color, d):
        def f(p):
            p.setBrush(col('#0A0F3A', 58))
            p.drawEllipse(QRectF(8, 12, d, d))
            g = QRadialGradient(QPointF(d * 0.36, d * 0.30), d * 0.86)
            g.setColorAt(0.0, QColor(ap.mezcla(color, '#FFFFFF', 0.55)))
            g.setColorAt(0.30, QColor(color))
            g.setColorAt(1.0, QColor(ap.mezcla(color, '#1A1050', 0.42)))
            p.setBrush(g)
            p.drawEllipse(QRectF(0, 0, d, d))
            p.setBrush(col('#FFFFFF', 190))
            p.drawEllipse(QRectF(d * 0.24, d * 0.15, d * 0.20, d * 0.13))
        return f

    def piezas(self, dpr):
        L, R, C = 'nuevo', 'editor', 'caja'
        b = lambda c, d: sprite(d + 10, d + 14, dpr, self._bola(c, d))
        return con_nombre('letra letra letra letra letra letra bola bola bola', [Pieza(self._letra(3, 136, dpr), {'': (0.047, 0.29), L: (0.070, 0.165), R: (0.937, 0.20), C: (0.84, 0.645)}, (3, 9, 6.2), (-10, 5, 7.9)),
                Pieza(self._letra(5, 122, dpr), {'': (0.955, 0.75), L: (0.925, 0.87), R: (0.045, 0.45), C: (0.11, 0.655)}, (4, 8, 7.0), (8, 5, 8.7)),
                Pieza(self._letra(1, 126, dpr), {'': (0.05, 0.85), L: (0.070, 0.865), R: (0.955, 0.83), C: (0.5, 1.5)}, (2, 7, 7.7), (12, 4, 7.2)),
                Pieza(self._letra(4, 92, dpr), {'': (0.95, 0.25), L: (0.880, 0.125), R: (0.060, 0.83), C: (0.88, 0.09)}, (4, 10, 5.5), (-12, 6, 6.8)),
                Pieza(self._letra(2, 88, dpr), {'': (0.925, 0.50), L: (0.965, 0.38), R: (0.968, 0.52), C: (0.13, 0.10)}, (4, 9, 6.0), (16, 6, 6.5)),
                Pieza(self._letra(6, 74, dpr), {'': (0.105, 0.58), L: (0.205, 0.085), R: (0.03, 0.23), C: (0.93, 0.36)}, (5, 10, 4.9), (-6, 8, 7.0)),
                Pieza(b('#FF5CA0', 34), {'': (0.20, 0.95), L: (0.80, 0.955), R: (0.985, 0.68), C: (0.07, 0.38)}, (5, 9, 5.2), (0, 0, 9)),
                Pieza(b('#FFFFFF', 24), {'': (0.86, 0.085), L: (0.030, 0.42), R: (0.10, 0.955), C: (0.5, 0.03)}, (6, 9, 6.1), (0, 0, 9)),
                Pieza(b('#FFD21F', 28), {'': (0.80, 0.955), L: (0.972, 0.60), R: (0.90, 0.955), C: (0.94, 0.52)}, (6, 9, 5.7), (0, 0, 9))])


MOTIVOS = {'rayos': Rayos, 'estrellas': Estrellas, 'gotas': Gotas, 'brasas': Brasas, 'horizonte': Horizonte, 'destellos': Destellos, 'constelaciones': Constelaciones,
           'papel': Papel, 'pelicula': Pelicula, 'globos': Globos}


def motivo(a=None):
    a = a or vestido.AP
    if _MOTIVO.get('k') != a.clave:
        _MOTIVO.update(k=a.clave, v=MOTIVOS.get(a.motivo, Motivo)(a))
    return _MOTIVO['v']


_MOTIVO = {}
_DIALOGOS = {}


def _componer(m, w, h, dpr, pagina):
    """(En el taller) el lienzo a tamaño real, opaco."""
    img = QImage(int(math.ceil(w * dpr)), int(math.ceil(h * dpr)), QImage.Format.Format_RGB32)
    img.setDevicePixelRatio(dpr)
    p = QPainter(img)
    p.setRenderHints(SUAVE)
    m.lienzo(p, w, h, pagina)
    p.end()
    return img


_CAJA = {}


def en_caja(p, r, t, dpr):
    """El fondo de la apariencia, con sus piezas, dentro del rectángulo `r` de otra ventana (la licencia). Pequeño: el lienzo se guarda por tamaño."""
    clave = (int(r.width()), int(r.height()), round(dpr, 2))
    if _CAJA.get('k') != clave:
        m = motivo()
        random.seed(11)
        _CAJA.update(k=clave, img=_componer(m, clave[0], clave[1], dpr, ''), piezas=m.piezas(dpr))
        random.seed()
        w, h = r.width(), r.height()                         # (el emblema, el nombre y la lista de abajo; las piezas, enteras y en lo que queda libre)
        lleno = [(0.22 * w, 0.17 * h, 0.78 * w, 0.44 * h), (0.06 * w, 0.44 * h, 0.94 * w, 0.565 * h), (0.0, 0.78 * h, w, h)]
        for z, donde in zip(_CAJA['piezas'], repartir(_CAJA['piezas'], 'caja', lleno, w, h, 0.62)):
            z.colocar(donde, -99.0)
    p.save()
    p.setClipRect(r, Qt.ClipOperation.IntersectClip)
    p.drawImage(r, _CAJA['img'])
    p.translate(r.topLeft())
    for z in _CAJA['piezas']:
        e = z.estado(t, r.width(), r.height(), 0.62)
        z.pintar(p, e if z.fija else despejar(e, z, [], r.width(), r.height()))
    if motivo().PLACA and not vestido.AP.fondo_claro:                                # (de medio para abajo van las letras: la placa se apaga hacia el panel)
        g = QLinearGradient(0, 0, 0, r.height())
        for u, a in ((0.0, 0), (0.30, 40), (0.42, 178), (1.0, 196)):
            g.setColorAt(u, col(vestido.fondo_ventana(), a))
        p.fillRect(QRectF(0, 0, r.width(), r.height()), g)
    p.restore()


def lienzo_dialogo(w, h, dpr):
    clave = (w, h, round(dpr, 2))
    img = _DIALOGOS.get(clave)
    if img is None:
        img = QImage(max(1, int(math.ceil(w * dpr))), max(1, int(math.ceil(h * dpr))), QImage.Format.Format_RGB32)
        img.setDevicePixelRatio(dpr)
        p = QPainter(img)
        p.setRenderHints(SUAVE)
        motivo().dialogo(p, w, h)
        p.end()
        while len(_DIALOGOS) > 3:
            _DIALOGOS.pop(next(iter(_DIALOGOS)))
        _DIALOGOS[clave] = img
    return img


# ======================================================================================================================== el widget
class FondoApariencia(QWidget):
    """El escenario de la ventana. Sus hijos (las pantallas) se pintan encima. Misma API que efectos_ui.FondoVivo."""

    def __init__(self, padre=None):
        super().__init__(padre)
        self.setProperty('fondo_de_pagina', True)
        import qt_kit as ui
        import ritmo_ui
        self.m = motivo()
        self._pagina = ''
        self._t0 = _T0
        self._cubierto = False
        self._lienzo = None                       # ((w, h, dpr, página de color), QImage)
        self._antes = None                        # el lienzo de la página anterior mientras el nuevo lo cubre (Fábrica cambia de color)
        self._cambio = -99.0
        self._pedido = None                       # (clave, Future)
        self._bajo = None                         # el lienzo en pequeño: lo que se ve a través del vidrio de las tarjetas
        self._piezas, self._piezas_dpr = [], 0.0
        self._confeti, self._ondas = [], []
        self._salta = 3.0
        self.proveedor_excluidas = None           # (la API de FondoVivo; aquí lo mira él mismo: _lo_que_tapan)
        self._tapan, self._tapan_t = QRegion(), -9.0
        import fondo_fisica
        self.piel = vestido.PIEL
        self.fisica = dict({'muelle': 1.0, 'freno': 1.0, 'bota': 0.6, 'peso': 0.0}, **self.piel.FISICA.get('pieza', {}))
        self.fisica['raton'] = self.piel.FISICA.get('raton', 1.0)
        self.cuerpos, self.sucesos, self._antes_t, self._deprisa = fondo_fisica.Cuerpos(self), fondo_fisica.Sucesos(self), 0.0, False
        self._ocupado, self._reparto = [], None   # lo que hay en la página (las piezas se reparten por lo que queda libre)
        self._movido = -99.0, 0, 0                                                     # (cuándo y a qué tamaño se calcularon los sitios)
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)
        self._ms = int(1000 / self.m.FPS)
        ritmo_ui.ritmo.poner(self._reloj, self._ms)
        self._aviso = QTimer(self)                # mira si el taller terminó el lienzo (solo mientras lo hace)
        self._aviso.setInterval(16)
        self._aviso.timeout.connect(self._recoger)
        ui.Tarjeta.fondo = self

    # -- API de FondoVivo ----------------------------------------------------------------------------------------------------------------
    def poner_intensidad(self, _valor):
        pass

    def tapar_con(self, _widget):
        pass

    def poner_pagina(self, clave):
        if clave == self._pagina:
            return
        antes, self._pagina = self._pagina, clave
        self._ocupado = []                       # (qué hay en la página nueva se mira en cuanto se asienta: _mirar)
        QTimer.singleShot(30, self, self._mirar)
        if self._lienzo is not None and self._clave()[3] != self._lienzo[0][3]:
            self._antes = None if mov.quieto() or self._cubierto else self._lienzo[1]
            self._pedir()
        self.update()

    def asentar(self):
        """Todo en su sitio, sin viaje ni mancha de color: la página se cambió debajo de una transición (momentos.py)."""
        self._antes = None
        self._mirar()
        for z in self._piezas:
            z.t0 = -99.0
        if self._pedido is not None:                      # (el lienzo del color nuevo: se espera, que está tapado)
            try:
                self._pedido[1].result(timeout=0.4)
            except Exception:
                pass
            self._recoger()
        self._antes, self._cambio = None, -99.0

    def poner_cubierto(self, si):
        """Inicio (el GO a página completa) lo tapa entero: ni se pinta ni se mueve."""
        si = bool(si)
        if si != self._cubierto:
            self._cubierto = si
            self._confeti, self._ondas = [], []
            self._andar()
            self.update()

    def explosion(self, x, y, n=70, colores=None):
        if self._cubierto or mov.quieto():
            return
        a, t = self.m.a, self._t()
        colores = colores or [a.acento, a.acento2, a.bien, '#FFFFFF']
        for _ in range(n):
            ang, vel = random.uniform(0, math.tau), random.uniform(180, 620)
            self._confeti.append((t, x, y, math.cos(ang) * vel, math.sin(ang) * vel - random.uniform(80, 260), random.uniform(5, 11), random.uniform(-400, 400),
                                  random.choice(colores), random.uniform(1.1, 2.0)))

    def onda(self, x, y, color=None):
        if not self._cubierto and not mov.quieto():
            self._ondas.append((self._t(), x, y, color or self.m.a.acento))

    def capas_listas(self):
        return self._lienzo is not None and self._lienzo[0] == self._clave()

    def preparador(self):
        import efectos_ui

        def pasos():
            self._pedir()
            yield
            self._asegurar_piezas()
        return efectos_ui._Preparador(pasos())

    def muestra_aurora(self, rect):
        """Lo que se ve a través del vidrio de una tarjeta: (el lienzo en pequeño, la parte que queda debajo)."""
        if self._bajo is None:
            img = self._lienzo[1] if self._lienzo is not None else _componer(self.m, max(8, self.width() // 8), max(8, self.height() // 8), 1.0, self._pagina)
            self._bajo = img.scaled(max(8, self.width() // 24), max(8, self.height() // 24), Qt.AspectRatioMode.IgnoreAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
            self._bajo.setDevicePixelRatio(1.0)
        fx, fy = self._bajo.width() / max(1.0, self.width()), self._bajo.height() / max(1.0, self.height())
        return self._bajo, QRectF(rect.x() * fx, rect.y() * fy, rect.width() * fx, rect.height() * fy)

    # -- el lienzo -----------------------------------------------------------------------------------------------------------------------
    def _t(self):
        return time.perf_counter() - self._t0

    def _clave(self):
        propia = self._pagina if self._pagina in dict(self.m.a.paginas) else ''
        return (self.width(), self.height(), round(self.devicePixelRatioF(), 3), propia)

    def _pedir(self):
        clave = self._clave()
        if clave[0] < 8 or clave[1] < 8 or (self._lienzo is not None and self._lienzo[0] == clave) or (self._pedido is not None and self._pedido[0] == clave):
            return
        import efectos_ui
        self._pedido = (clave, efectos_ui._taller().submit(_componer, self.m, *clave))
        self._aviso.start()

    def _recoger(self):
        if self._pedido is None:
            self._aviso.stop()
            return
        clave, fut = self._pedido
        if not fut.done():
            return
        self._pedido = None
        self._aviso.stop()
        try:
            img = fut.result()
        except Exception:
            return
        if clave != self._clave():
            self._pedir()
            return
        self._lienzo, self._bajo = (clave, img), None
        if self._antes is not None and self._antes.size() != img.size():
            self._antes = None
        self._cambio = self._t()
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._bajo = self._antes = None
        self._tapan_t = -9.0
        self._pedir()

    def showEvent(self, e):
        super().showEvent(e)
        self._pedir()
        self._andar()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._reloj.stop()

    def _andar(self):
        anda = self.isVisible() and not self._cubierto
        if anda and not self._reloj.isActive():
            self._reloj.start()
        elif not anda:
            self._reloj.stop()

    def _asegurar_piezas(self):
        dpr = self.devicePixelRatioF()
        if not self._piezas or abs(dpr - self._piezas_dpr) > 0.01:
            random.seed(11)
            self._piezas, self._piezas_dpr = self.m.piezas(dpr), dpr
            self._movido = -99.0, 0, 0
            random.seed()
            for z in self._piezas:
                z.ir_a(self._pagina, -99.0)
            self._reparto = None
            self._mirar(True)

    def _mirar(self, ya=False):
        """Lo que hay ahora en la página, y con ello el sitio de cada pieza (solo si cambió)."""
        if not self._piezas or not self.isVisible() or self._cubierto:
            return
        lleno = self._que_hay()
        clave = (self._pagina, self.width(), self.height(), tuple(tuple(int(v) // 6 for v in r) for r in lleno))
        self._ocupado = lleno
        if clave == self._reparto:
            return
        self._reparto = clave
        t = self._t()
        for i, (z, donde) in enumerate(zip(self._piezas, repartir(self._piezas, self._pagina, lleno, max(1, self.width()), max(1, self.height()), self._escala()))):
            if not z.fija:
                z.colocar(donde, -99.0)
            elif ya or mov.quieto():
                z.colocar(donde, t)
                z.t0 = -99.0
            else:
                z.colocar(donde, t, 0.018 * i)
        self._movido = -99.0, 0, 0                                                   # (lo próximo que se pinte, ya con el reparto nuevo)
        self.update()

    def _que_hay(self):
        """Los rectángulos (x0, y0, x1, y1) de lo que se ve en la página y en la barra de arriba: paneles, vídeos, botones y letras."""
        import qt_kit as ui
        out, v = [(0, 0, self.width(), 66)], self.window()                     # (la franja del menú de arriba, siempre libre)

        def bajar(w, hondo=0):
            for h in w.children():
                if not isinstance(h, QWidget) or h.isWindow() or not h.isVisible() or h.width() < 6 or h.height() < 6:
                    continue
                if h is self or h.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents) and h.width() * h.height() > 0.5 * v.width() * v.height():
                    continue
                if hasattr(h, 'zonas_ocupadas'):
                    zonas = h.zonas_ocupadas()
                    for r in zonas:
                        poner(h, r)
                    if zonas:
                        continue
                macizo = h.property('panel') or h.property('piel') or isinstance(h, (ui.Tarjeta, ui.MarcoVista)) and not getattr(h, 'TRANSPARENTE', False) or not any(isinstance(x, QWidget) and x.isVisible() for x in h.children())
                if macizo:
                    if isinstance(h, QLabel) and not h.text() and h.pixmap().isNull():
                        continue
                    if type(h) is QWidget:                                    # (un hueco de la rejilla)
                        continue
                    poner(h, h.rect())
                elif hondo < 14:
                    bajar(h, hondo + 1)

        def poner(h, r):
            a = h.mapTo(v, r.topLeft()) - self.mapTo(v, QPoint(0, 0))
            q = QRect(a, r.size()).intersected(self.rect())
            if not q.isEmpty() and q.width() * q.height() < 0.92 * self.width() * self.height():
                out.append((q.left(), q.top(), q.right() + 1, q.bottom() + 1))
        bajar(self)
        for h in v.children():
            if isinstance(h, QWidget) and not h.isWindow() and h.isVisible() and not h.isAncestorOf(self) and h is not self and h.height() < 0.3 * v.height():
                poner(h, h.rect())
        # (los que caben dentro de otro no hacen falta)
        return [r for i, r in enumerate(out) if not any(j != i and o[0] <= r[0] and o[1] <= r[1] and o[2] >= r[2] and o[3] >= r[3] and (o != r or j < i) for j, o in enumerate(out))]

    def _escala(self):
        return max(0.72, min(1.5, min(self.width() / 1360.0, self.height() / 860.0)))

    # -- cada cuadro ---------------------------------------------------------------------------------------------------------------------
    def _tic(self):
        v = self.window()
        if v is not None and v.isMinimized():
            return
        if mov.quieto():
            self._reloj.stop()
            return
        self._asegurar_piezas()
        t, w, h, esc = self._t(), self.width(), self.height(), self._escala()
        if self._antes is not None or t - self._cambio < 0.55:                       # el color nuevo está cubriendo al de antes
            self.update()
            if t - self._cambio >= 0.55:
                self._antes = None
            return
        if self.m.SALTA and t > self._salta and self._piezas:
            self._salta = t + self.m.SALTA * random.uniform(0.7, 1.4)
            random.choice(self._piezas[:6]).salto = t
        dt, self._antes_t = min(0.06, max(0.0, t - self._antes_t)), t
        self._a_paso(self.cuerpos.paso(dt, t, w, h, esc) or self.sucesos.ahora is not None)
        self.sucesos.paso(t, w, h, esc)
        zona = QRegion(self.sucesos.zona(esc))
        self._mover(t, w, h, esc)
        for z in self._piezas:
            r = z.rect(z.e)                                                          # (vacío si no se ve: lo apagado detrás de una tarjeta no se repinta)
            if r.intersects(z.caja):
                zona += r.united(z.caja)
            else:
                zona += r
                zona += z.caja
        for c in self._confeti:
            zona += QRegion(self._caja_confeti(c, t)) + QRegion(self._caja_confeti(c, t - 0.09))
        for o in self._ondas:
            r = 40 + int((t - o[0]) / 0.9 * max(w, h) * 0.4)
            zona += QRegion(QRect(int(o[1]) - r, int(o[2]) - r, 2 * r, 2 * r))
        self._confeti = [c for c in self._confeti if t - c[0] < c[8]]
        self._ondas = [o for o in self._ondas if t - o[0] < 0.9]
        if t - self._tapan_t > 0.5:                                                  # lo que tapan las tarjetas opacas no se repinta
            self._tapan_t, self._tapan = t, self._lo_que_tapan()
            self._mirar()
        zona = zona.intersected(self.rect()).subtracted(self._tapan)
        if not zona.isEmpty():
            self.update(zona)

    def _mover(self, t, w, h, esc):
        """Dónde está cada pieza ahora. Lo pintado usa esto mismo: si la página se repinta por otra cosa (el vídeo), no hay que volver a calcularlo."""
        for z in self._piezas:
            e = z.vivo(t, w, h, esc)
            z.e = e if z.fija else despejar(self.cuerpos.desvia(e), z, self._ocupado, w, h)            # (las que tienen cuerpo ya no se meten detrás de nada)
        self._movido = t, w, h

    def _a_paso(self, deprisa):
        """Con algo empujado, lanzado o pasando, 60 por segundo; en reposo, el paso tranquilo de cada apariencia."""
        if deprisa != self._deprisa:
            self._deprisa = deprisa
            import ritmo_ui
            ritmo_ui.ritmo.poner(self._reloj, 16 if deprisa else self._ms)

    def coger(self, punto):
        """El usuario pulsa en `punto` (del fondo): si hay una pieza, la coge (isla_ui.BordesVentana)."""
        if self._cubierto or mov.quieto() or not self.cuerpos.coger(punto.x(), punto.y()):
            return False
        self._a_paso(True)
        return True

    def _lo_que_tapan(self):
        """La zona de las tarjetas (opacas) y de lo que se declara opaco (vestido.OPACOS: el carrusel) de la pantalla que se ve."""
        import qt_kit as ui
        zona = QRegion()
        for w in list(ui.Tarjeta._vivas) + list(vestido.OPACOS):
            try:
                if w.isVisible() and not getattr(w, 'TRANSPARENTE', False) and w.graphicsEffect() is None and self.isAncestorOf(w):
                    suya = w.region_opaca() if hasattr(w, 'region_opaca') else QRegion(w.rect().adjusted(9, 9, -9, -12))
                    zona += suya.translated(w.mapTo(self, QPoint(0, 0))).intersected(QRect(w.parentWidget().mapTo(self, QPoint(0, 0)), w.parentWidget().size()))
            except RuntimeError:
                pass
        return zona

    @staticmethod
    def _sitio_confeti(c, t):
        u = max(0.0, t - c[0])
        return c[1] + c[3] * u * math.exp(-0.7 * u), c[2] + c[4] * u * math.exp(-0.7 * u) + 310.0 * u * u

    def _caja_confeti(self, c, t):
        x, y = self._sitio_confeti(c, t)
        return QRect(int(x) - 12, int(y) - 12, 24, 24)

    def paintEvent(self, ev):
        if self._cubierto:
            return
        self._asegurar_piezas()
        w, h, t = self.width(), self.height(), self._t()
        p = QPainter(self)
        zona = ev.region()
        if self._lienzo is None:
            p.setRenderHints(SUAVE)
            self.m.degradado(p, w, h, self._pagina)                                  # (el color de la apariencia desde el primer cuadro)
            self._pedir()
        else:
            img = self._lienzo[1]
            if self._lienzo[0][:3] != self._clave()[:3]:                             # (redimensionando: el de antes estirado, hasta que llegue el nuevo)
                p.setRenderHints(SUAVE)
                p.drawImage(QRectF(0, 0, w, h), img)
                self._pedir()
            else:
                u = (t - self._cambio) / 0.5
                if self._antes is not None and u < 1.0:                              # el color nuevo crece desde abajo como una mancha
                    p.drawImage(0, 0, self._antes)
                    c = QPainterPath()
                    r = math.hypot(w, h) * 1.05 * mov.suave(u)
                    c.addEllipse(QPointF(w * 0.5, h * 1.04), r, r)
                    p.setRenderHints(SUAVE)
                    p.setClipPath(c)
                    p.drawImage(0, 0, img)
                    p.setClipping(False)
                else:
                    p.drawImage(0, 0, img)                                           # (a su tamaño real: Qt copia solo el trozo que se repinta)
        p.setRenderHints(SUAVE)
        esc = self._escala()
        if self._movido[0] < 0.0 or self._movido[1:] != (w, h) or zona.boundingRect().contains(self.rect()):
            self._mover(t, w, h, esc)                                                # (si solo se repinta un trozo, cada una se queda donde está pintada: moverla dejaría un resto)
        for z in self._piezas:
            e = z.e
            z.caja = z.rect(e)
            if zona.intersects(z.caja):
                ya = self.sucesos.ahora
                if ya is not None and z in self.sucesos.tapadas:                     # (algo pasa por donde está: se quita de en medio y luego vuelve)
                    q = self.sucesos.encoge(z, t)
                    if q > 0.02:
                        z.pintar(p, (*e[:3], e[3] * q, e[4]))
                    continue
                if ya is not None and ya[4] is z:                                    # (está haciendo lo suyo: la pinta la piel)
                    p.save()
                    ya[0](p, z, e, max(0.0, min(1.0, (t - ya[2]) / ya[3])), ya[5])
                    p.restore()
                else:
                    z.pintar(p, e)
        if self.sucesos.ahora is not None:
            self.sucesos.pintar(p, t, esc)
        for t0, x, y, color in self._ondas:
            u = min(1.0, (t - t0) / 0.9)
            r = 30 + u * max(w, h) * 0.38
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(col(color, 200 * (1 - u) ** 2), 6.0 * (1 - u) + 0.5))
            p.drawEllipse(QPointF(x, y), r, r)
        p.setPen(SIN_PLUMA)
        for c in self._confeti:
            x, y = self._sitio_confeti(c, t)
            p.save()
            p.translate(x, y)
            p.rotate(c[6] * (t - c[0]))
            p.setBrush(col(c[7], 255 * min(1.0, (c[8] - (t - c[0])) / 0.4)))
            p.drawRoundedRect(QRectF(-c[5] / 2, -c[5] / 4, c[5], c[5] / 2), c[5] / 4, c[5] / 4)
            p.restore()
        p.end()
