# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/mallas.py — v6.14: 3D con mallas para «helice» y «fabrica»: cámara, sombras, acumulación de pasadas y letras infladas.
"""
Un cuadro se dibuja varias veces moviendo un pelo la cámara, la lente, la luz y el instante, y se hace la media (`Lienzo`): de una vez salen el borde suave, el
desenfoque de lente, el de movimiento y las sombras blandas. Con menos `calidad` hay menos pasadas y el resto no cambia.
`inflar(letra)` convierte cualquier letra en una malla mullida; las de siempre (A-Z, 0-9, %) ya vienen hechas en 2_recursos/go_vivo/letras3d.npz (`empaquetar`).
"""
import math
import sys

import numpy as np
from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QImage, QPainter, QPainterPath, QPainterPathStroker, QTransform
from PySide6.QtOpenGL import QOpenGLBuffer, QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat, QOpenGLVertexArrayObject

LLENO_V = '#version 330 core\nout vec2 vUv; void main(){ vec2 p=vec2((gl_VertexID<<1)&2, gl_VertexID&2); vUv=p; gl_Position=vec4(p*2.-1.,0.,1.); }'
SUMA_F = '#version 330 core\nin vec2 vUv; out vec4 o; uniform sampler2D uA; uniform float uK; void main(){ o=min(texture(uA,vUv),vec4(60.))*uK; }'
FLOTANTE, TRIANGULOS, TIRA, PROFUNDIDAD, MEZCLA = 0x1406, 0x0004, 0x0005, 0x0B71, 0x0BE2


class Prog:
    """Un programa de sombreado que recuerda dónde está cada uniforme (buscarlo en cada pasada costaba más que dibujar)."""

    def __init__(self, motor, v, f, nombre):
        self.g, self.p, self.loc = motor.g, motor.programa(v, f, nombre), {}
        self.p.bind()

    def usar(self):
        self.p.bind()
        return self

    def _l(self, n):
        x = self.loc.get(n)
        if x is None:
            x = self.loc[n] = self.p.uniformLocation(n)
        return x

    def f(self, n, *v):
        x = self._l(n)
        if x >= 0:
            (self.g.glUniform1f, self.g.glUniform2f, self.g.glUniform3f, self.g.glUniform4f)[len(v) - 1](x, *map(float, v))

    def i(self, n, v):
        x = self._l(n)
        if x >= 0:
            self.g.glUniform1i(x, int(v))

    def m(self, n, a):
        x = self._l(n)
        if x >= 0:
            self.g.glUniformMatrix4fv(x, 1, 0, a.T.ravel().tolist())

    def v(self, n, a):
        """Un vector de vec4 (o vec3): a tiene forma (cuántos, 3 o 4)."""
        x = self._l(n)
        if x >= 0:
            (self.g.glUniform4fv if a.shape[1] == 4 else self.g.glUniform3fv)(x, len(a), np.asarray(a, dtype=np.float32).ravel().tolist())

    def tex(self, n, unidad, tid):
        self.g.glActiveTexture(0x84C0 + unidad)
        self.g.glBindTexture(0x0DE1, tid)
        self.i(n, unidad)


class Malla:
    """Vértices en la tarjeta. attrs = floats de cada atributo; por_copia = que avancen por copia (instancia) y no por vértice."""

    def __init__(self, motor, attrs, por_copia=False, paso=None, desplazos=None):
        self.g, self.ex, self.attrs, self.copia = motor.g, motor.ctx.extraFunctions(), attrs, por_copia
        self.paso, self.des, self.n, self.lista = paso or sum(attrs), desplazos, 0, False
        self.vao = QOpenGLVertexArrayObject()
        self.vao.create()
        self.vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        self.vbo.create()
        if por_copia:
            self.vbo.setUsagePattern(QOpenGLBuffer.UsagePattern.StreamDraw)

    def poner(self, a, prog):
        a = np.ascontiguousarray(a, dtype=np.float32)
        self.n = len(a)
        self.vao.bind()
        self.vbo.bind()
        self.vbo.allocate(a.tobytes(), a.nbytes)
        if not self.lista:
            off = 0
            for k, n in enumerate(self.attrs):
                prog.p.enableAttributeArray(k)
                prog.p.setAttributeBuffer(k, FLOTANTE, (off if self.des is None else self.des[k]) * 4, n, self.paso * 4)
                if self.copia:
                    self.ex.glVertexAttribDivisor(k, 1)
                off += n
            self.lista = True
        self.vao.release()
        self.vbo.release()
        return self

    def dibujar(self):
        self.vao.bind()
        self.g.glDrawArrays(TRIANGULOS, 0, self.n)

    def copias(self, vertices, cuantas):
        self.vao.bind()
        self.ex.glDrawArraysInstanced(TIRA, 0, vertices, cuantas)


class Lienzo:
    """Donde se suman las pasadas de un cuadro (HDR). `media` es la textura con el resultado."""

    def __init__(self, motor):
        self.motor, self.g, self.tam = motor, motor.g, None
        self.vacio = QOpenGLVertexArrayObject()
        self.vacio.create()
        self.p_suma = Prog(motor, LLENO_V, SUMA_F, 'suma')

    def fbo(self, w, h, formato=0x881A, fondo=False, lineal=True):
        f = QOpenGLFramebufferObjectFormat()
        f.setInternalTextureFormat(formato)
        if fondo:
            f.setAttachment(QOpenGLFramebufferObject.Attachment.Depth)
        b, g, q = QOpenGLFramebufferObject(QSize(w, h), f), self.g, 0x2601 if lineal else 0x2600
        g.glBindTexture(0x0DE1, b.texture())
        for k, v in ((0x2801, q), (0x2800, q), (0x2802, 0x812F), (0x2803, 0x812F)):
            g.glTexParameteri(0x0DE1, k, v)
        return b

    def empezar(self, escala=1.0):
        t = (max(8, int(self.motor.tam[0] * escala)), max(8, int(self.motor.tam[1] * escala)))
        if t != self.tam:
            self.tam, self.paso, self.acum = t, self.fbo(*t, fondo=True), self.fbo(*t)
        self.acum.bind()
        self.g.glViewport(0, 0, *t)
        self.limpiar(fondo=False)

    def limpiar(self, c=0.0, fondo=True):
        self.g.glClearColor(c, c, c, c)
        self.g.glClear(0x4000 | (0x100 if fondo else 0))

    def pasada(self):
        self.paso.bind()
        self.g.glViewport(0, 0, *self.tam)
        self.g.glDisable(MEZCLA)
        self.limpiar()

    def lleno(self):
        self.vacio.bind()
        self.g.glDrawArrays(TRIANGULOS, 0, 3)

    def sumar(self, k):
        g = self.g
        self.acum.bind()
        g.glDisable(PROFUNDIDAD)
        g.glEnable(MEZCLA)
        g.glBlendFunc(1, 1)
        self.p_suma.usar()
        self.p_suma.tex('uA', 0, self.paso.texture())
        self.p_suma.f('uK', k)
        self.lleno()
        g.glDisable(MEZCLA)

    def volver(self):
        """Deja activo el lienzo del motor, listo para componer encima."""
        g, m = self.g, self.motor
        g.glDisable(PROFUNDIDAD)
        g.glDisable(MEZCLA)
        m.esc[m.n % 2].bind()
        g.glViewport(0, 0, *m.tam)

    @property
    def media(self):
        return self.acum.texture()


# ---------------------------------------------------------------- cámara y números
def mirar(ojo, a, arriba=(0.0, 1.0, 0.0)):
    fx, fy, fz = (a[k] - ojo[k] for k in range(3))
    n = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx, fy, fz = fx / n, fy / n, fz / n
    sx, sy, sz = fy * arriba[2] - fz * arriba[1], fz * arriba[0] - fx * arriba[2], fx * arriba[1] - fy * arriba[0]
    n = math.sqrt(sx * sx + sy * sy + sz * sz)
    sx, sy, sz = sx / n, sy / n, sz / n
    ux, uy, uz = sy * fz - sz * fy, sz * fx - sx * fz, sx * fy - sy * fx
    d = lambda x, y, z: -(x * ojo[0] + y * ojo[1] + z * ojo[2])
    return np.array([[sx, sy, sz, d(sx, sy, sz)], [ux, uy, uz, d(ux, uy, uz)], [-fx, -fy, -fz, -d(fx, fy, fz)], [0, 0, 0, 1.0]])


def lente(alto_en_1, asp, cerca, lejos, jx=0.0, jy=0.0, dx=0.0, dy=0.0):
    """Perspectiva. alto_en_1: medio alto visible a distancia 1 · (jx, jy) corre el píxel · (dx, dy) descentra la lente (desenfoque)."""
    f = 1 / alto_en_1
    return np.array([[f / asp, 0, jx + dx * f / asp, 0], [0, f, jy + dy * f, 0], [0, 0, (lejos + cerca) / (cerca - lejos), 2 * lejos * cerca / (cerca - lejos)], [0, 0, -1.0, 0]])


def orto(r, t, c, l):
    return np.array([[1 / r, 0, 0, 0], [0, 1 / t, 0, 0], [0, 0, -2 / (l - c), -(l + c) / (l - c)], [0, 0, 0, 1.0]])


def halton(i, b):
    f, r = 1.0, 0.0
    while i > 0:
        f /= b
        r += f * (i % b)
        i //= b
    return r


def en_disco(a, b):
    r, q = math.sqrt(a), 2 * math.pi * b
    return r * math.cos(q), r * math.sin(q)


def sua(x, a=0.0, b=1.0):
    x = (x - a) / (b - a)
    x = 0.0 if x < 0 else 1.0 if x > 1 else x
    return x * x * (3 - 2 * x)


def muelle(t, frec=2.6, freno=5.0):
    """0 → 1 pasándose un poco."""
    return 0.0 if t <= 0 else 1 - math.exp(-freno * t) * math.cos(2 * math.pi * frec * t)


def golpe(t, frec=4.0, freno=6.0):
    """Un temblor que se apaga."""
    return 0.0 if t <= 0 or freno * t > 30 else math.exp(-freno * t) * math.sin(2 * math.pi * frec * t)


def norm(a):
    return a / np.maximum(np.sqrt((a * a).sum(-1, keepdims=True)), 1e-9)


def cruz(a, b):
    r = np.empty(np.broadcast_shapes(a.shape, b.shape))
    r[..., 0] = a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1]
    r[..., 1] = a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2]
    r[..., 2] = a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    return r


def triangulos(P):
    """Rejilla (n, m, …) → lista de triángulos."""
    a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    return np.stack([a, b, c, a, c, d], 2).reshape(-1, P.shape[-1]).astype(np.float32)


def cajita(w, h, d, r):
    """Caja de cantos redondos (medios lados w, h, d), con sus normales."""
    A, B = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(-np.pi / 2, np.pi / 2, 25), indexing='ij')
    n = np.stack([np.cos(B) * np.cos(A), np.sin(B), np.cos(B) * np.sin(A)], -1)
    return triangulos(np.concatenate([n * r + np.where(np.abs(n) < 1e-6, 0, np.sign(n)) * (np.array([w, h, d]) - r), n], -1))


# ---------------------------------------------------------------- letras y rótulos
_familias = {}
# las suplentes de otros alfabetos: solo se piden si hacen falta (con ellas puestas, Qt repasa todas las letras instaladas: más de un segundo)
SUPLENTES = ('Helvetica Neue', 'Arial Unicode MS') if sys.platform == 'darwin' else ('Segoe UI', 'Arial')


def letra(ruta, px, gorda=False):
    """Una letra de archivo a ese tamaño, (`gorda`: que lo sea también la suplente de otro alfabeto)."""
    fam = _familias.get(str(ruta))
    if fam is None:
        i = QFontDatabase.addApplicationFont(str(ruta))
        fam = _familias[str(ruta)] = (QFontDatabase.applicationFontFamilies(i) or ['Arial'])[0]
    f = QFont(fam)
    f.setPixelSize(max(1, int(px)))
    if gorda:
        f.setWeight(QFont.Weight.Black)
    return f


def con_suplentes(f, txt):
    m = QFontMetrics(f)
    if all(c.isspace() or m.inFontUcs4(ord(c)) for c in txt):
        return f
    g = QFont(f)
    g.setFamilies([f.family(), *SUPLENTES])
    return g


def trazo(txt, f, ancho=None):
    """El contorno de un texto centrado en (0, 0); si no cabe en `ancho`, se encoge."""
    c = QPainterPath()
    c.addText(0, 0, con_suplentes(f, txt), txt)
    b = c.boundingRect()
    e = 1.0 if not ancho or b.width() <= ancho else ancho / b.width()
    return QTransform.fromScale(e, e).map(c.translated(-b.center().x(), -b.center().y()))


# ---------------------------------------------------------------- letras infladas
N, BORDE, FINO = 34, 6, 3                  # celdas en el alto de la mayúscula · margen · el contorno va FINO veces más fino que la malla


def _borra(a, s):
    r = int(s * 3) + 1
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s))
    k = (k / k.sum()).astype(np.float32)
    for _ in (0, 1):
        q = np.pad(a, ((r, r), (0, 0)))
        a = sum(k[i] * q[i:i + len(a)] for i in range(2 * r + 1)).T
    return a


def _mascara(ch, f):
    """La letra como imagen [x, y] con y hacia arriba, y su alto respecto a la mayúscula."""
    c = QPainterPath()
    c.addText(0, 0, con_suplentes(f, ch), ch)
    if ch == '4':                          # (el de la tipografía, al inflarlo, se cierra en un bulto: este va abierto por arriba y se lee)
        q = QPainterPath(QPointF(.27, -.87))
        q.lineTo(.13, -.40)
        q.lineTo(.84, -.40)
        q.moveTo(.63, -.87)
        q.lineTo(.63, -.13)
        t = QPainterPathStroker()
        t.setWidth(.235)
        t.setCapStyle(Qt.PenCapStyle.RoundCap)
        t.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        c = QTransform.fromScale(700, 700).map(t.createStroke(q).simplified())
    b, r = c.boundingRect(), QPainterPath()
    r.addText(0, 0, f, 'H')
    e = N * FINO / r.boundingRect().height() * 2
    w, h = ((int(v * e / 2 / FINO) + 2 * BORDE + 2) * FINO for v in (b.width(), b.height()))
    im = QImage(w * 2, h * 2, QImage.Format.Format_Grayscale8)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(w, h)
    p.scale(e, e)
    p.translate(-b.center().x(), -b.center().y())
    p.fillPath(c, QColor('white'))
    p.end()
    a = np.frombuffer(im.constBits(), np.uint8).reshape(h * 2, im.bytesPerLine())[:, :w * 2].reshape(h, 2, w, 2).mean((1, 3)) / 255
    return a[::-1].T.astype(np.float32)


def _poisson(dentro, h, u, veces):
    """Infla: ∇²u = -4 dentro de la letra y 0 en el borde (como una tela que se llena de aire)."""
    D, U = np.pad(dentro, 1).astype(np.float32), np.pad(u, 1).astype(np.float32)
    M, k = D[1:-1, 1:-1] * .25, np.float32(4 * h * h)
    for _ in range(veces):
        U[1:-1, 1:-1] = (U[:-2, 1:-1] + U[2:, 1:-1] + U[1:-1, :-2] + U[1:-1, 2:] + k) * M
    return U[1:-1, 1:-1]


def _red(F):
    """Superficie F = 0: un vértice por celda cortada y un cuadrado por arista que cambia de signo."""
    s, (nx, ny, nz) = F > 0, F.shape
    S, C = np.zeros((nx - 1, ny - 1, nz - 1, 3)), np.zeros((nx - 1, ny - 1, nz - 1))
    v = lambda o: F[o[0]:nx - 1 + o[0], o[1]:ny - 1 + o[1], o[2]:nz - 1 + o[2]]
    for a in ((i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)):
        for ax in range(3):
            if a[ax]:
                continue
            b = list(a)
            b[ax] = 1
            fa, fb = v(a), v(b)
            cr = (fa > 0) != (fb > 0)
            t = np.where(cr, fa / np.where(fa == fb, 1, fa - fb), 0)
            for q in range(3):
                S[..., q] += np.where(cr, a[q] + (t if q == ax else 0), 0)
            C += cr
    act = C > 0
    idx = -np.ones(C.shape, int)
    idx[act] = np.arange(act.sum())
    V, Q = np.argwhere(act) + S[act] / C[act][:, None], []
    for ax in range(3):
        o, o2 = [slice(None)] * 3, [slice(None)] * 3
        o[ax], o2[ax] = slice(0, -1), slice(1, None)
        cr = np.argwhere(s[tuple(o)] != s[tuple(o2)])
        u, w = [q for q in range(3) if q != ax]
        cr = cr[(cr[:, u] > 0) & (cr[:, w] > 0) & (cr[:, u] < F.shape[u] - 1) & (cr[:, w] < F.shape[w] - 1)]
        cel = lambda du, dw: idx[tuple((cr - [du * (q == u) + dw * (q == w) for q in range(3)]).T)]
        Q.append(np.stack([cel(0, 0), cel(1, 0), cel(1, 1), cel(0, 1)], 1))
    return V, np.concatenate(Q)


def inflar(ch, f, alto=.80):
    """(vértices, normales, cuadrados) de una letra mullida; la mayúscula mide 1 y está centrada en el origen."""
    m = _borra(_mascara(ch, f), 1.55 * FINO)
    d, g = m - .40, np.hypot(*np.gradient(m)) + 1e-4
    dist, den = np.clip(d / g, -9 * FINO, 9 * FINO) / FINO, d > 0
    c = den[FINO // 2::FINO, FINO // 2::FINO]
    u = np.kron(_poisson(c, 1.0, np.zeros(c.shape), 1100), np.ones((FINO, FINO), np.float32))
    u = _poisson(den, 1 / FINO, _borra(u, FINO) * den, 220) * alto ** 2
    # pegado al borde, u = pendiente · distancia, con la distancia por debajo de la celda: contorno limpio
    zona = ((dist > .3) & (dist < 1.3)) * 1.0
    pend = np.clip(_borra(zona * u / np.maximum(dist, .3), FINO * 1.1) / np.maximum(_borra(zona, FINO * 1.1), 1e-3), 3, 11)
    k = np.clip((dist - .35) / 1.0, 0, 1)
    k = k * k * (3 - 2 * k)
    u = _borra(u * k + pend * dist * (1 - .10 * np.maximum(dist, 0)) * (1 - k), 1.4)
    U = u[FINO // 2::FINO, FINO // 2::FINO]
    (nx, ny), (fx, fy), nz = U.shape, u.shape, int(math.sqrt(max(U.max(), 1))) + 3
    z = np.arange(-nz, nz + 1) + .013
    V, Q = _red(U[:, :, None] - z[None, None] ** 2)
    V = V + [0, 0, -nz + .013]

    def en(p):
        x, y = np.clip(p[:, 0] * FINO + FINO // 2, 0, fx - 1.001), np.clip(p[:, 1] * FINO + FINO // 2, 0, fy - 1.001)
        i, j = x.astype(int), y.astype(int)
        a, b = x - i, y - j
        return (u[i, j] * (1 - a) + u[i + 1, j] * a) * (1 - b) + (u[i, j + 1] * (1 - a) + u[i + 1, j + 1] * a) * b

    def cuesta(p, h):
        return np.stack([(en(p + [h, 0, 0]) - en(p - [h, 0, 0])) / (2 * h), (en(p + [0, h, 0]) - en(p - [0, h, 0])) / (2 * h), -2 * p[:, 2]], 1)
    for _ in range(5):
        G = cuesta(V, .5)
        V = V - np.clip((en(V) - V[:, 2] ** 2) / np.maximum((G * G).sum(1), 5.0), -.06, .06)[:, None] * G
    L = norm(-cuesta(V, .8))
    for _ in range(2):                     # normales suavizadas con las vecinas
        A, s = np.zeros_like(L), L[Q].sum(1)
        for k in range(4):
            for q in range(3):
                A[:, q] += np.bincount(Q[:, k], s[:, q], len(L))
        L = norm(A)
    return ((V - [(nx - 1) / 2, (ny - 1) / 2, 0]) / N).astype(np.float32), L.astype(np.float32), Q


def suelta(V, L, Q):
    """Vértices sueltos (posición y normal) listos para la tarjeta."""
    T = Q[:, [0, 1, 2, 0, 2, 3]].reshape(-1)
    return np.concatenate([V[T], L[T]], 1).astype(np.float32)


def empaquetar(letras, f, destino):
    """Herramienta: infla y guarda en pequeño (posición en 16 bits, normal en 8, y los cuadrados en 16)."""
    o = {}
    for ch in letras:
        V, L, Q = inflar(ch, f)
        k = f'{ord(ch):x}'
        o[k + 'v'], o[k + 'n'] = np.round(V * 20000).astype(np.int16), np.round(L * 127).astype(np.int8)
        orden = np.argsort(Q.min(1))
        o[k + 'q'] = np.diff(Q[orden].astype(np.int32), axis=0, prepend=0).astype(np.int16)
    np.savez_compressed(destino, **o)


def desempaquetar(ruta):
    """{letra: vértices sueltos} del archivo."""
    o = {}
    with np.load(ruta) as z:
        for k in z.files:
            if k.endswith('v'):
                k = k[:-1]
                o[chr(int(k, 16))] = suelta(z[k + 'v'] / np.float32(20000), norm(z[k + 'n'].astype(np.float32)), np.cumsum(z[k + 'q'].astype(np.int32), axis=0))
    return o
