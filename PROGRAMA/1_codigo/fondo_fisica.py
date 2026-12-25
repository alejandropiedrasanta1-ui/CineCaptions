# CineCaptions · By Cinema Productions
# 1_codigo/fondo_fisica.py — v6.14: las piezas del fondo son cuerpos: se apartan del ratón, chocan, se cogen y se lanzan; y cada rato pasa algo pequeño.
"""
fondo_fisica.py  (v6.14)
------------------------
El usuario (2026-12-25): «sigue mejorando la interfaz y agrega más motion graphics a todos los estilos». El fondo (fondos_apariencia.FondoApariencia) deja de ser un
adorno que flota:
    Cuerpos     un muelle lleva cada pieza a su sitio; el ratón la empuja al pasar, se coge pulsándola y se lanza; choca con las demás, con los bordes y con lo que hay en la
                página (nunca se mete detrás de un panel). Dormidas no gastan nada: el reloj del fondo vuelve a su paso.
    Sucesos     cada 15-25 s, con la ventana activa y sin nadie escribiendo, o una pieza hace lo suyo (`GESTOS` de la piel) o algo cruza un hueco libre (`PASAN`). Lo dibuja
                pieles/<apariencia>_vivo.py; aquí se decide cuándo y dónde.
"""
import math
import random

from PySide6.QtCore import QPoint, QRect, QRectF
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit, QPlainTextEdit, QTextEdit

MUELLE, FRENO = 24.0, 4.6                                   # (hacia su sitio; un pelín pasado: 0,47 de crítico)
AIRE_RATON, TOPE = 60.0, 2600.0
CADA = (15.0, 25.0)


class Cuerpos:
    def __init__(self, fondo):
        self.f, self.despiertas, self.cogida = fondo, False, None
        self._raton, self._vr, self._agarre = None, (0.0, 0.0), (0.0, 0.0)

    # -- el ratón
    def _mira_raton(self, dt):
        """(x, y) en el fondo, o None si no está encima de la ventana; de paso, a qué velocidad va."""
        v = self.f.window()
        g = QCursor.pos()
        q = self.f.mapFromGlobal(g)
        dentro = v.isActiveWindow() and self.f.rect().contains(q)
        if not dentro and self.cogida is None:
            self._raton, self._vr = None, (0.0, 0.0)
            return None
        x, y = float(q.x()), float(q.y())
        if self._raton is not None and dt > 0:
            k = min(1.0, dt * 22.0)
            vx, vy = (x - self._raton[0]) / dt, (y - self._raton[1]) / dt
            self._vr = self._vr[0] + (vx - self._vr[0]) * k, self._vr[1] + (vy - self._vr[1]) * k
        self._raton = x, y
        return self._raton

    def desvia(self, e):
        """Lo que viaja por el fondo (brasas, planetas, estrellas) también nota el ratón: se aparta o, en Agujero, cae hacia él."""
        if self._raton is None or not self.f.fisica['raton']:
            return e
        ax, ay = e[0] - self._raton[0], e[1] - self._raton[1]
        d = math.hypot(ax, ay)
        if d >= 170.0 or d < 0.5:
            return e
        f = (1.0 - d / 170.0) ** 2 * 58.0 * self.f.fisica['raton']
        f = max(f, -d * 0.86)
        return (e[0] + ax / d * f - ay / d * f * 0.35, e[1] + ay / d * f + ax / d * f * 0.35) + tuple(e[2:])

    def pieza_en(self, x, y):
        """La pieza con cuerpo que hay en ese punto (la de encima), o None."""
        for z in reversed(self.f._piezas):
            if z.fija and z.k > 0.3 and z.radio and math.hypot(z.cx - x, z.cy - y) < z.radio * 0.86:
                return z
        return None

    def coger(self, x, y):
        z = self.pieza_en(x, y)
        if z is None:
            return False
        self.cogida, self._agarre, self.despiertas = z, (z.cx - x, z.cy - y), True
        z.suelta_en = -99.0
        return True

    def soltar(self):
        z, self.cogida = self.cogida, None
        if z is not None:
            v = math.hypot(z.vx, z.vy)
            if v > TOPE:
                z.vx, z.vy = z.vx * TOPE / v, z.vy * TOPE / v
            z.suelta_en = self.f._t() + min(1.5, 0.25 + v / 1300.0)      # (lanzada: vuela suelta un rato antes de que su muelle la reclame)
            z.va += (z.vx * 0.10)

    # -- un paso
    def paso(self, dt, t, w, h, esc):
        """Mueve los cuerpos. Devuelve si siguen despiertos."""
        raton = self._mira_raton(dt)
        vivas = [z for z in self.f._piezas if z.fija and z.k > 0.05]
        cerca = raton is not None and any(math.hypot(z.cx - raton[0], z.cy - raton[1]) < z.radio + AIRE_RATON for z in vivas if z.radio)
        if not self.despiertas and not cerca and self.cogida is None:
            return False
        fis = self.f.fisica
        kk, ff, bota = MUELLE * fis['muelle'], FRENO * fis['freno'], fis['bota']
        trozos = max(1, int(math.ceil(dt / 0.012)))
        d = dt / trozos
        vr = math.hypot(*self._vr)
        for _ in range(trozos):
            for z in vivas:
                bx, by = z.base
                x, y = bx + z.dx, by + z.dy
                if z is self.cogida and raton is not None:
                    qx, qy = raton[0] + self._agarre[0], raton[1] + self._agarre[1]
                    z.vx, z.vy = (qx - x) * 20.0, (qy - y) * 20.0
                    z.va += (z.vx * 0.05 - z.va) * min(1.0, d * 9.0)
                elif t < z.suelta_en:
                    r = math.exp(-0.75 * d)
                    z.vx, z.vy = z.vx * r, z.vy * r + fis['peso'] * 900.0 * d
                else:
                    z.vx += (-kk * z.dx - ff * z.vx) * d
                    z.vy += (-kk * z.dy - ff * z.vy) * d
                if raton is not None and z is not self.cogida:
                    ax, ay = x - raton[0], y - raton[1]
                    q = max(1.0, math.hypot(ax, ay))
                    hueco = q - z.radio
                    if hueco < AIRE_RATON:                      # se aparta un poco; si el ratón viene lanzado, la golpea
                        f = (1.0 - max(0.0, hueco) / AIRE_RATON) ** 2
                        z.vx += ax / q * f * 420.0 * d
                        z.vy += ay / q * f * 420.0 * d
                        if hueco < 0 and vr > 420.0:
                            g = min(1.0, d * 16.0)
                            z.vx += (self._vr[0] * 0.75 - z.vx) * g
                            z.vy += (self._vr[1] * 0.75 - z.vy) * g
                            z.va += (ax * self._vr[1] - ay * self._vr[0]) / (q * 14.0) * d * 10.0
                z.dx += z.vx * d
                z.dy += z.vy * d
                z.va += (-9.0 * fis['muelle'] * z.da - 2.6 * z.va) * d
                z.da += z.va * d
                self._paredes(z, w, h, bota)
            self._choques(vivas, bota)
        quieta = not cerca and self.cogida is None and all(abs(z.vx) + abs(z.vy) < 5.0 and abs(z.dx) + abs(z.dy) < 0.8 and abs(z.da) < 0.6 and t > z.suelta_en for z in vivas)
        if quieta:
            for z in vivas:
                z.dx = z.dy = z.vx = z.vy = z.da = z.va = 0.0
        self.despiertas = not quieta
        return self.despiertas

    def _paredes(self, z, w, h, bota):
        """Los bordes de la ventana y lo que hay en la página: rebota."""
        r = z.radio * 0.80
        x, y = z.base[0] + z.dx, z.base[1] + z.dy
        choca = 0.0
        if x < r and z.vx < 0 or x > w - r and z.vx > 0:
            z.dx += (r if x < r else w - r) - x
            choca, z.vx = abs(z.vx), -z.vx * bota
        if y < r and z.vy < 0 or y > h - r and z.vy > 0:
            z.dy += (r if y < r else h - r) - y
            choca, z.vy = max(choca, abs(z.vy)), -z.vy * bota
        x, y = z.base[0] + z.dx, z.base[1] + z.dy
        for a, b, c, e in self.f._ocupado:
            if a - r < x < c + r and b - r < y < e + r:
                sale = ((x - (a - r), -1, 0), ((c + r) - x, 1, 0), (y - (b - r), 0, -1), ((e + r) - y, 0, 1))
                m, sx, sy = min(sale, key=lambda q: q[0])
                if m > 2.2 * r:                                 # (la página acaba de poner un panel encima: su sitio nuevo ya la llevará fuera)
                    continue
                z.dx += sx * m
                z.dy += sy * m
                if sx and z.vx * sx < 0:
                    choca, z.vx = max(choca, abs(z.vx)), -z.vx * bota
                if sy and z.vy * sy < 0:
                    choca, z.vy = max(choca, abs(z.vy)), -z.vy * bota
                x, y = z.base[0] + z.dx, z.base[1] + z.dy
        if choca > 160.0:
            z.va += random.choice((-1, 1)) * choca * 0.16
            z.golpe = self.f._t(), min(1.0, choca / 1400.0)

    def _choques(self, vivas, bota):
        for i, a in enumerate(vivas):
            for b in vivas[i + 1:]:
                ax, ay = a.base[0] + a.dx, a.base[1] + a.dy
                bx, by = b.base[0] + b.dx, b.base[1] + b.dy
                lejos, junto = math.hypot(bx - ax, by - ay), (a.radio + b.radio) * 0.80
                if lejos >= junto or lejos < 0.01:
                    continue
                nx, ny = (bx - ax) / lejos, (by - ay) / lejos
                ma, mb = (0.0 if a is self.cogida else 1.0 / max(1.0, a.radio ** 2)), (0.0 if b is self.cogida else 1.0 / max(1.0, b.radio ** 2))
                suma = ma + mb
                if suma <= 0:
                    continue
                mete = junto - lejos
                a.dx, a.dy = a.dx - nx * mete * ma / suma, a.dy - ny * mete * ma / suma
                b.dx, b.dy = b.dx + nx * mete * mb / suma, b.dy + ny * mete * mb / suma
                v = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
                if v < 0:
                    j = -(1.0 + bota) * v / suma
                    a.vx, a.vy = a.vx - j * ma * nx, a.vy - j * ma * ny
                    b.vx, b.vy = b.vx + j * mb * nx, b.vy + j * mb * ny
                    roce = (b.vx - a.vx) * -ny + (b.vy - a.vy) * nx
                    a.va, b.va = a.va + roce * 0.10, b.va + roce * 0.10
                    if v < -160.0:
                        a.golpe = b.golpe = self.f._t(), min(1.0, -v / 1400.0)


class Sucesos:
    """Lo pequeño que pasa solo. `ahora` = (función que pinta, rectángulo que ocupa, cuándo empezó, cuánto dura, la pieza que lo hace o None)."""

    def __init__(self, fondo):
        self.f, self.ahora, self._ultimo = fondo, None, None
        self._cuando = 9.0
        self.tapadas = ()                                    # las piezas que se apartan (se encogen) mientras algo pasa por donde están

    def _se_puede(self):
        v = self.f.window()
        foco = QApplication.focusWidget()
        return (v.isActiveWindow() and QApplication.activeModalWidget() is None and QApplication.activePopupWidget() is None and getattr(v, '_transicion', None) is None
                and self.f.cuerpos.cogida is None and not (isinstance(foco, (QLineEdit, QPlainTextEdit, QTextEdit)) or isinstance(foco, QComboBox) and foco.isEditable()))

    def paso(self, t, w, h, esc):
        if self.ahora is not None:
            if t - self.ahora[2] >= self.ahora[3]:
                self.ahora = None
            return
        if t < self._cuando:
            return
        self._cuando = t + random.uniform(*CADA)
        if self._se_puede():
            self.empezar(t, w, h, esc)

    def empezar(self, t, w, h, esc, cual=None):
        """Escoge algo que quepa ahora en la página y que no sea lo último que pasó."""
        piel, f = self.f.piel, self.f
        puede = []
        for z in f._piezas:
            for n, (dura, fn) in enumerate(piel.GESTOS.get(z.nombre, ())):
                if z.k > 0.5 and abs(z.dx) + abs(z.dy) < 4.0 and (z.fija or self._a_la_vista(z, t, dura, w, h, esc)):
                    puede.append((z.nombre + str(n), dura, fn, z, None))
        for nombre, dura, an, al, fn in piel.PASAN:
            r = self._hueco(an(w, h, esc), al(w, h, esc), w, h)
            if r is not None:
                puede.append((nombre, dura, fn, None, r))
        puede = [x for x in puede if (x[0] == cual if cual else x[0] != self._ultimo)] or (puede if not cual else [])
        if not puede:
            return False
        nombre, dura, fn, z, r = random.choice(puede)
        self._ultimo = nombre
        self.ahora = fn, r, t, dura, z, random.randrange(1000)
        self.tapadas = () if r is None else tuple(x for x in f._piezas if x.fija and x.k > 0.05 and r.intersects(QRectF(x.caja)))
        return True

    def _a_la_vista(self, z, t, dura, w, h, esc):
        """Lo que da vueltas (un planeta) solo hace lo suyo si va a estar entero, y con sitio alrededor, de principio a fin."""
        from fondos_apariencia import despejar
        for q in (0.0, 0.5, 1.0):
            e = z.vivo(t + dura * q, w, h, esc)
            if despejar((e[0], e[1], 1.0, e[3] * 2.4, 1.0), z, self.f._ocupado, w, h)[4] < 0.9 or e[4] < 0.5:
                return False
        return True

    def encoge(self, z, t):
        """Cuánto se ve de una pieza tapada: se encoge al empezar y vuelve a salir al acabar."""
        u = (t - self.ahora[2]) / self.ahora[3]
        a, b = max(0.0, 1.0 - u / 0.07), max(0.0, min(1.0, (u - 0.92) / 0.08))
        return a * a if u < 0.5 else 1.0 + 2.7 * (b - 1.0) ** 3 + 1.7 * (b - 1.0) ** 2

    def _hueco(self, an, al, w, h):
        """Un rectángulo an×al sin nada de la página dentro, al azar entre los que haya (o None). Las piezas que flotan sí pueden estar: se apartan solas."""
        if an > w or al > h:
            return None
        libres = []
        nx, ny = max(1, int((w - an) / 28)), max(1, int((h - al) / 28))
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = (w - an) * i / nx, (h - al) * j / ny
                if not any(x + an > a and x < c and y + al > b and y < e for a, b, c, e in self.f._ocupado):
                    libres.append((x, y))
        if not libres:
            return None
        x, y = random.choice(libres)
        return QRectF(x, y, an, al)

    def zona(self, esc):
        """Lo que hay que repintar mientras pasa."""
        if self.ahora is None:
            return QRect()
        _fn, r, _t0, _d, z, _s = self.ahora
        if z is not None:
            m = max(z.ancho, z.alto) * z.tam * z.k * esc * 1.5 + 30
            c = QPoint(int(z.cx), int(z.cy)) if z.fija else z.caja.center()
            return QRect(int(c.x() - m), int(c.y() - m), int(2 * m), int(2 * m))
        todo = r.adjusted(-6, -6, 6, 6).toAlignedRect()
        for x in self.tapadas:
            todo = todo.united(x.caja.adjusted(-10, -10, 10, 10))
        return todo

    def pintar(self, p, t, esc):
        """Lo que cruza un hueco (los gestos de una pieza los pinta el fondo en su turno)."""
        fn, r, t0, dura, z, s = self.ahora
        if z is None:
            p.save()
            p.setClipRect(r.adjusted(-5, -5, 5, 5))
            fn(p, r, max(0.0, min(1.0, (t - t0) / dura)), esc, s)
            p.restore()

