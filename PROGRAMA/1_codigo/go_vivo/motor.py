# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/motor.py — v6.14: dibuja las animaciones grandes del GO (Ajustes › Apariencia) con la tarjeta gráfica, fuera de la ventana.
"""
Cada animación es un módulo de esta carpeta (plano, agujero, metal, enjambre, autopista, cristal, astrolabio, garganta, helice, fabrica): un shader de fondo, sus
partículas o mallas y lo que pinta QPainter encima. `Motor` la dibuja en una imagen; `Guion` traduce lo que pasa en el GO de verdad (que dura de 30 s a muchos
minutos) al lenguaje de las animaciones: clic, seis pasos, final, error. Se usa desde un hilo (go_vivo_ui): la ventana solo copia la última imagen.

Contrato de un módulo (todo opcional menos NOMBRE y FRAG):
    NOMBRE, FRAG                      GLSL 330: `vec3 escena(vec2 uv)`, uv con 0,0 en el centro, y de -0.5 a 0.5, x según el formato; en HDR
    iniciar(motor)                    una vez, con el contexto activo: letras, texturas, mallas. reiniciar(): al volver al reposo (física, partículas)
    texturas() -> {'uTex0': QImage}   las fijas. foto(motor, imagen): llega (o cambia) el fotograma vertical del vídeo del usuario
    pintar_antes(p, W, H, e)          QPainter que entra en la escena como uCapa y recibe brillo
    puntos(e) -> float32 (N, 7)       partículas aditivas: x, y en uv, tamaño en px de 1080, r, g, b, a
    dibujar_gl(motor, e)              dibujo propio con OpenGL sobre la escena HDR (lienzo ya activo y con el tamaño puesto)
    pintar(p, W, H, e)                QPainter nítido encima del brillo
    BRILLO, UMBRAL, VINETA, GRANO     el acabado. CLARO = True si el fondo es claro (los botones de Inicio cambian de color)
W, H son SIEMPRE 1080 de alto y el ancho del formato real (de 1300 a 2200): el motor escala; nada debe darse por hecho a 1920.

Lo que recibe (`e`):
    t ambiente en segundos, sin fin · dt desde el cuadro anterior · modo 'reposo' | 'trabaja' | 'final' | 'error' · clic, fin, error: segundos desde eso (-9 antes)
    prog 0..1 y pct: el avance REAL, suavizado · paso 0..5.999: el paso en curso más cuánto lleva de SU animación de entrada (dura PASO_S; luego se queda en
    k + 0.999 lo que haga falta: ahí la escena debe seguir viva con `t`) · k paso entero · paso_t segundos en él · clave su nombre · trab 0..1 · voz 0..1
    encima 0..1 (ratón sobre el GO) · raton (x, y) en uv · hay_foto · palabras: hasta 4 palabras del vídeo del usuario, o la de «listo» en su idioma · calidad 0.35..1
Uniformes: uT uProg uPaso uClic uFin uError uVoz uTrab uEncima uRaton(vec2) uCalidad uRes uCapa uAntes uTex0..3
"""
import math
import time

import numpy as np
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QImage, QOffscreenSurface, QOpenGLContext, QPainter, QSurfaceFormat
from PySide6.QtOpenGL import (QOpenGLBuffer, QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat, QOpenGLShader, QOpenGLShaderProgram, QOpenGLTexture,
                              QOpenGLVertexArrayObject)

PASOS = ('timeline', 'voz', 'ia', 'diseno', 'sfx', 'resolve')
PASO_S = 0.77                          # lo que dura la entrada de un paso: si el GO va más rápido, se encolan y se ven igual
CLIC_S = 0.55                          # el golpe del clic se ve entero antes del primer paso
ALTO = 1080
GL = dict(TRI=0x0004, POINTS=0x0000, BLEND=0x0BE2, ONE=1, SRC_A=0x0302, UNA_SRC_A=0x0303, PSIZE=0x8642, T2D=0x0DE1, T0=0x84C0, RGBA16F=0x881A, FLOAT=0x1406)


class SinGrafica(RuntimeError):
    """Este equipo no puede (sin OpenGL 3.3, shader que no compila…): Inicio vuelve a la escena de siempre."""


def suave(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Guion:
    """El GO de verdad → lo que entienden las animaciones. empezar() · paso(clave) · avance(f) · terminar(ok) · reposo(); `estado(ahora)` da el `e` del cuadro."""

    def __init__(self, palabras=('Listo',)):
        self.palabras, self.hay_foto, self.calidad = list(palabras), False, 1.0
        self.encima, self._encima, self.raton = 0.0, 0.0, (0.0, 0.0)
        self._t0 = self._ant = None
        self.reposo()

    def reposo(self):
        self.modo, self._clic, self._fin, self._err = 'reposo', None, None, None
        self._k, self._k_t, self._cola, self._meta, self._prog, self._acaba = 0, None, [], 0.0, 0.0, None

    def empezar(self):
        self.reposo()
        self.modo, self._clic = 'trabaja', True

    def paso(self, clave):
        if clave in PASOS and self.modo == 'trabaja':
            i = PASOS.index(clave)
            ultimo = self._cola[-1] if self._cola else self._k
            self._cola += [j for j in range(ultimo + 1, i + 1)]          # (los que GO se salta también se ven pasar)

    def avance(self, f):
        self._meta = max(self._meta, min(1.0, float(f)))

    def terminar(self, ok=True):
        self._acaba = 'final' if ok else 'error'
        if ok:
            self._meta = 1.0
            self._cola += [j for j in range((self._cola[-1] if self._cola else self._k) + 1, 6)]

    def estado(self, ahora=None):
        a = time.perf_counter() if ahora is None else ahora
        if self._t0 is None:
            self._t0 = self._ant = a
        dt, self._ant = min(0.1, max(0.0, a - self._ant)), a
        t = a - self._t0
        self._encima += (self.encima - self._encima) * min(1.0, dt * 9)
        if self._clic is True:
            self._clic = t
        clic = t - self._clic if self._clic is not None else -9.0
        fin = err = -9.0
        paso = 0.0
        if self.modo in ('trabaja', 'final', 'error') and self._clic is not None:
            if self._k_t is None and clic >= CLIC_S:
                self._k_t = t
            en = t - self._k_t if self._k_t is not None else 0.0
            if self._cola and en >= PASO_S and self.modo == 'trabaja':
                self._k, self._k_t, en = self._cola.pop(0), t, 0.0
            paso = self._k + min(0.999, en / PASO_S)
            ritmo = 5.5 if self._acaba else 3.0
            self._prog += (self._meta - self._prog) * min(1.0, dt * ritmo) + (0.25 * dt if self._acaba == 'final' else 0.0)
            self._prog = min(self._prog, self._meta)
            if self.modo == 'trabaja' and self._acaba == 'error':
                self.modo, self._err = 'error', t
            elif self.modo == 'trabaja' and self._acaba == 'final' and not self._cola and en >= PASO_S and self._prog > 0.995:
                self.modo, self._fin, self._prog = 'final', t, 1.0
            fin = t - self._fin if self._fin is not None else -9.0
            err = t - self._err if self._err is not None else -9.0
        voz = abs(math.sin(t * 9.1) * math.sin(t * 3.3 + 1) * 0.75 + 0.25 * math.sin(t * 21.0)) ** 0.8
        trab = 0.0 if self._clic is None else suave(clic / 0.6) * (1 - suave(max(fin, err) / 0.5))
        return {'t': t, 'dt': dt, 'modo': self.modo, 'clic': clic, 'fin': fin, 'error': err, 'prog': self._prog, 'pct': int(self._prog * 100 + 1e-6), 'paso': paso, 'k': self._k,
                'paso_t': t - self._k_t if self._k_t is not None else 0.0, 'clave': PASOS[self._k], 'trab': trab, 'voz': voz, 'encima': self._encima, 'raton': self.raton,
                'hay_foto': self.hay_foto, 'palabras': self.palabras, 'calidad': self.calidad}


VERT = '#version 330 core\nout vec2 vUv; void main(){ vec2 p=vec2((gl_VertexID<<1)&2, gl_VertexID&2); vUv=p; gl_Position=vec4(p*2.-1.,0.,1.); }'
CAB = '''#version 330 core
in vec2 vUv; out vec4 oCol;
uniform float uT,uProg,uPaso,uClic,uFin,uError,uVoz,uTrab,uEncima,uCalidad; uniform vec2 uRes,uRaton; uniform sampler2D uCapa,uAntes,uTex0,uTex1,uTex2,uTex3;
#define PI 3.14159265
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float ruido(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float ruido3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*ruido(p);p=rot(.6)*p*2.03;a*=.5;}return s;}
float fbm3(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*ruido3(p);p=p*2.03+vec3(1.7,9.2,3.1);a*=.5;}return s;}
vec3 pal(float t,vec3 a,vec3 b,vec3 c,vec3 d){return a+b*cos(6.28318*(c*t+d));}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
'''
MAIN = '\nvoid main(){ vec2 uv=(vUv-.5)*vec2(uRes.x/uRes.y,1.); oCol=vec4(max(escena(uv),0.),1.); }'
PASO_BRILLO = '''#version 330 core
in vec2 vUv; out vec4 oCol; uniform sampler2D uA; uniform vec2 uDir; uniform float uUmbral;
void main(){ vec3 s=vec3(0.); float w=0.; for(int i=-6;i<=6;i++){ float g=exp(-float(i*i)/14.); vec3 c=texture(uA,vUv+uDir*float(i)).rgb; if(uUmbral>0.){ float l=max(c.r,max(c.g,c.b)); c*=smoothstep(uUmbral*.6,uUmbral*1.6,l); c=min(c,vec3(24.)); } s+=c*g; w+=g; } oCol=vec4(s/w,1.); }'''
FINAL = '''#version 330 core
in vec2 vUv; out vec4 oCol; uniform sampler2D uA,uB1,uB2,uB3; uniform float uBrillo,uVineta,uGrano,uT; uniform vec2 uRes;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){ vec2 d=vUv-.5; float ca=.0016*dot(d,d)*4.; vec3 c=vec3(texture(uA,vUv+d*ca).r,texture(uA,vUv).g,texture(uA,vUv-d*ca).b);
 c+=uBrillo*(texture(uB1,vUv).rgb*.5+texture(uB2,vUv).rgb*.35+texture(uB3,vUv).rgb*.3);
 c=pow(aces(c*.85),vec3(1./2.2)); c*=1.-uVineta*smoothstep(.25,.95,length(d*vec2(1.25,1.))); c+=(h(vUv*uRes+uT*61.)-.5)*uGrano; oCol=vec4(c,1.); }'''
PUNTOS_V = '''#version 330 core
layout(location=0) in vec2 a; layout(location=1) in float s; layout(location=2) in vec4 c; uniform vec2 uRes; out vec4 vC;
void main(){ vC=c; gl_PointSize=max(s,1.); gl_Position=vec4(a.x*2.*uRes.y/uRes.x,a.y*2.,0.,1.); }'''
PUNTOS_F = '#version 330 core\nin vec4 vC; out vec4 o; void main(){ vec2 d=gl_PointCoord-.5; float r=length(d)*2.; float g=exp(-r*r*4.5)*(1.-smoothstep(.8,1.,r)); o=vec4(vC.rgb*vC.a*g,1.); }'


class Motor:
    """Motor(modulo, ancho, alto).cuadro(e) → QImage. Se crea y se usa SIEMPRE en el mismo hilo; `superficie` (QOffscreenSurface) la crea antes el hilo de la ventana."""

    def __init__(self, mod, ancho, alto, superficie=None):
        self.mod = mod
        f = formato()
        self.sup = superficie or crear_superficie()
        for intento in range(3):                            # (v6.15: con la tarjeta llena o el controlador ocupado, el primer contexto puede no salir en un equipo que sí puede)
            self.ctx = QOpenGLContext()
            self.ctx.setFormat(f)
            if self.ctx.create() and self.ctx.makeCurrent(self.sup) and self.ctx.format().version() >= (3, 3):
                break
            time.sleep(0.15 * (intento + 1))
        else:
            raise SinGrafica('sin OpenGL 3.3')
        self.g = self.ctx.functions()
        self.vao = QOpenGLVertexArrayObject()
        self.vao.create()
        self.vao.bind()
        self.p_esc = self.programa(VERT, CAB + mod.FRAG + MAIN, mod.NOMBRE)
        self.p_bri, self.p_fin, self.p_pun = (self.programa(VERT, PASO_BRILLO, 'brillo'), self.programa(VERT, FINAL, 'final'), self.programa(PUNTOS_V, PUNTOS_F, 'puntos'))
        self.vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        self.vbo.create()
        self.n = 0
        self.tam = None
        self.medir(ancho, alto)
        if hasattr(mod, 'iniciar'):
            mod.iniciar(self)
        self.tex = {k: self.textura(im) for k, im in (mod.texturas() if hasattr(mod, 'texturas') else {}).items()}

    def medir(self, ancho, alto):
        """El tamaño de la imagen que sale (px reales). Se puede cambiar en marcha."""
        ancho, alto = max(320, int(ancho)) & ~1, max(200, int(alto)) & ~1
        if self.tam == (ancho, alto):
            return
        self.tam = (ancho, alto)
        self.W, self.H, self.k = ALTO * ancho / alto, ALTO, alto / ALTO          # (el lienzo de las animaciones mide siempre 1080 de alto)
        hdr = QOpenGLFramebufferObjectFormat()
        hdr.setInternalTextureFormat(GL['RGBA16F'])
        self.esc = [QOpenGLFramebufferObject(QSize(ancho, alto), hdr) for _ in range(2)]
        self.bri = [[QOpenGLFramebufferObject(QSize(max(8, ancho // d), max(8, alto // d)), hdr) for _ in range(2)] for d in (2, 6, 18)]
        for x in self.esc + [y for z in self.bri for y in z]:
            self._lineal(x.texture())
            x.bind()
            self.g.glClearColor(0, 0, 0, 1)
            self.g.glClear(0x4000)
            x.release()
        self.fin = QOpenGLFramebufferObject(QSize(ancho, alto))

    def programa(self, v, f, nombre):
        p = QOpenGLShaderProgram()
        for tipo, src in ((QOpenGLShader.ShaderTypeBit.Vertex, v), (QOpenGLShader.ShaderTypeBit.Fragment, f)):
            if not p.addShaderFromSourceCode(tipo, src):
                raise SinGrafica(f'{nombre}: {p.log()[:1500]} (las líneas de FRAG empiezan en la {CAB.count(chr(10)) + 1})')
        if not p.link():
            raise SinGrafica(f'{nombre}: {p.log()[:600]}')
        return p

    def _lineal(self, tid):
        self.g.glBindTexture(GL['T2D'], tid)
        for k, v in ((0x2801, 0x2601), (0x2800, 0x2601), (0x2802, 0x812F), (0x2803, 0x812F)):
            self.g.glTexParameteri(GL['T2D'], k, v)

    def textura(self, im, mapas=True):
        """QImage → QOpenGLTexture (derecha, con la primera fila arriba en y=1)."""
        t = QOpenGLTexture(im.convertToFormat(QImage.Format.Format_RGBA8888).flipped(Qt.Orientation.Vertical),
                           QOpenGLTexture.MipMapGeneration.GenerateMipMaps if mapas else QOpenGLTexture.MipMapGeneration.DontGenerateMipMaps)
        t.setMinMagFilters(QOpenGLTexture.Filter.LinearMipMapLinear if mapas else QOpenGLTexture.Filter.Linear, QOpenGLTexture.Filter.Linear)
        t.setWrapMode(QOpenGLTexture.WrapMode.ClampToEdge)
        return t

    def poner(self, prog, nombre, unidad, tid):
        self.g.glActiveTexture(GL['T0'] + unidad)
        self.g.glBindTexture(GL['T2D'], tid)
        prog.setUniformValue1i(prog.uniformLocation(nombre), unidad)

    def uniformes(self, p, **k):
        for n, v in k.items():
            loc = p.uniformLocation(n)
            if loc >= 0:
                p.setUniformValue(loc, float(v[0]), float(v[1])) if isinstance(v, (tuple, list)) else p.setUniformValue1f(loc, float(v))

    def _de_estado(self, p, e):
        self.uniformes(p, uT=e['t'], uProg=e['prog'], uPaso=e['paso'], uClic=e['clic'], uFin=e['fin'], uError=e['error'], uVoz=e['voz'], uTrab=e['trab'],
                       uEncima=e['encima'], uCalidad=e['calidad'], uRaton=e['raton'], uRes=(self.tam[0], self.tam[1]))

    def _pintor(self, im):
        p = QPainter(im)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        p.scale(self.k, self.k)
        return p

    def foto(self, im):
        if hasattr(self.mod, 'foto'):
            self.ctx.makeCurrent(self.sup)
            self.mod.foto(self, im)

    def cuadro(self, e):
        self.ctx.makeCurrent(self.sup)
        g, m, (w, h) = self.g, self.mod, self.tam
        capa = None
        if hasattr(m, 'pintar_antes'):
            im = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
            im.fill(Qt.GlobalColor.transparent)
            p = self._pintor(im)
            m.pintar_antes(p, self.W, self.H, e)
            p.end()
            capa = self.textura(im, mapas=False)
        A, B = self.esc[self.n % 2], self.esc[(self.n + 1) % 2]
        self.vao.bind()
        g.glDisable(GL['BLEND'])
        A.bind()
        g.glViewport(0, 0, w, h)
        p = self.p_esc
        p.bind()
        self._de_estado(p, e)
        self.poner(p, 'uAntes', 0, B.texture())
        if capa is not None:
            self.poner(p, 'uCapa', 1, capa.textureId())
        for i, (k, tx) in enumerate(self.tex.items()):
            self.poner(p, k, 2 + i, tx.textureId())
        g.glDrawArrays(GL['TRI'], 0, 3)
        if hasattr(m, 'dibujar_gl'):
            m.dibujar_gl(self, e)
            self.vao.bind()
            A.bind()
            g.glViewport(0, 0, w, h)
            g.glDisable(0x0B71)
        if hasattr(m, 'puntos'):
            self._puntos(m.puntos(e))
        A.release()
        if capa is not None:
            capa.destroy()
        self._acabado(A, e['t'])
        im = self.fin.toImage().convertToFormat(QImage.Format.Format_RGB32)
        self.n += 1
        if hasattr(m, 'pintar'):
            q = self._pintor(im)
            m.pintar(q, self.W, self.H, e)
            q.end()
        return im

    def _puntos(self, datos):
        g = self.g
        a = np.ascontiguousarray(datos, dtype=np.float32)
        if not len(a):
            return
        a = a.copy()
        a[:, 2] *= self.k
        g.glEnable(GL['BLEND'])
        g.glBlendFunc(GL['ONE'], GL['ONE'])
        g.glEnable(GL['PSIZE'])
        q = self.p_pun
        q.bind()
        self.uniformes(q, uRes=(self.tam[0], self.tam[1]))
        self.vbo.bind()
        self.vbo.allocate(a.tobytes(), a.nbytes)
        for loc, off, n in ((0, 0, 2), (1, 8, 1), (2, 12, 4)):
            q.enableAttributeArray(loc)
            q.setAttributeBuffer(loc, GL['FLOAT'], off, n, 28)
        g.glDrawArrays(GL['POINTS'], 0, len(a))
        for loc in (0, 1, 2):
            q.disableAttributeArray(loc)
        self.vbo.release()
        g.glDisable(GL['BLEND'])

    def _acabado(self, A, t):
        g, m, (w, h) = self.g, self.mod, self.tam
        brillo, b, fuente = getattr(m, 'BRILLO', 0.9), self.p_bri, A.texture()
        if brillo > 0:
            b.bind()
            for i, (x, y) in enumerate(self.bri):
                ww, hh = x.width(), x.height()
                g.glViewport(0, 0, ww, hh)
                x.bind()
                self.uniformes(b, uDir=(1.0 / ww, 0.0), uUmbral=getattr(m, 'UMBRAL', 0.9) if i == 0 else 0.0)
                self.poner(b, 'uA', 0, fuente)
                g.glDrawArrays(GL['TRI'], 0, 3)
                y.bind()
                self.uniformes(b, uDir=(0.0, 1.0 / hh), uUmbral=0.0)
                self.poner(b, 'uA', 0, x.texture())
                g.glDrawArrays(GL['TRI'], 0, 3)
                fuente = y.texture()
        self.fin.bind()
        g.glViewport(0, 0, w, h)
        f = self.p_fin
        f.bind()
        self.poner(f, 'uA', 0, A.texture())
        for i in range(3):
            self.poner(f, f'uB{i + 1}', 1 + i, self.bri[i][1].texture())
        self.uniformes(f, uBrillo=brillo, uVineta=getattr(m, 'VINETA', 0.35), uGrano=getattr(m, 'GRANO', 0.02), uT=t % 97.0, uRes=(w, h))
        g.glDrawArrays(GL['TRI'], 0, 3)

    def cerrar(self):
        """Suelta lo de la tarjeta gráfica (en el mismo hilo)."""
        try:
            self.ctx.makeCurrent(self.sup)
            for t in self.tex.values():
                t.destroy()
            self.tex, self.esc, self.bri, self.fin = {}, [], [], None
            self.vbo.destroy()
            self.vao.destroy()
            self.ctx.doneCurrent()
        except Exception:
            pass


def formato():
    f = QSurfaceFormat()
    f.setVersion(3, 3)
    f.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)              # (en Mac, sin esto da OpenGL 2.1)
    return f


def crear_superficie():
    """En el hilo de la ventana (lo exige Qt)."""
    s = QOffscreenSurface()
    s.setFormat(formato())
    s.create()
    return s
