# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/fabrica.py — v6.14: animación del GO «Fábrica de palabras»: letras de globo en 3D que bostezan, se tragan el clic y montan una palabra a saltos.
"""
Todo son actores (`Actor`: una letra inflada o una pieza) con movimientos apuntados (`ir`, `salto`, `caida`) y un gelatinoso automático: el estirón y la inclinación
salen de los golpes, nadie los anima a mano. `Mundo` decide qué hace cada uno según lo que pasa en el GO; mientras un paso dura, su número se repite con variaciones.
La palabra que se monta y la del final son del vídeo del usuario (cualquier letra latina, griega o cirílica se infla al vuelo con mallas.inflar).
"""
import math
import random
import unicodedata
import weakref

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen

from go_vivo import mallas as M
from go_vivo.mallas import golpe, muelle, sua

NOMBRE = 'Fábrica de palabras'
CLARO = False
BRILLO, UMBRAL, VINETA, GRANO = 0.10, 1.2, 0.10, 0.012
FRAG = 'vec3 escena(vec2 uv){ return vec3(0.); }'          # (lo dibuja todo dibujar_gl)
NV = 28                                    # actores a la vez, como mucho
NUM, PEQ, ZN, ZL = .80, .345, -.52, .60    # alto de las cifras y de las letras, y su fondo
G = 15.0
OBTURADOR = 0.009


def lin(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) ** 2.2


TOMATE, AZUL, MENTA, ROSA, VIOLETA, NARANJA, VERDE, SOL, CREMA, TINTA, CIELO, CENIZA = (lin(c) for c in (
    '#FF4A2C', '#2B47FF', '#00B093', '#F7408F', '#6A35FF', '#FA6E10', '#13A858', '#FFC414', '#FFF4E6', '#1A1036', '#1E6BFF', '#3B2F4A'))
POR_PASO = (AZUL, MENTA, ROSA, VIOLETA, NARANJA, VERDE)
# (color, segundo color, dibujo: 0 liso · 1 rayas · 2 lunares)
PALETAS = (((TOMATE, SOL, 1), (SOL, TOMATE, 0), (ROSA, CREMA, 2), (MENTA, CREMA, 0), (NARANJA, CREMA, 1), (CREMA, ROSA, 2), (SOL, NARANJA, 1), (MENTA, SOL, 2)),
           ((MENTA, CREMA, 2), (ROSA, SOL, 1), (SOL, TOMATE, 2), (NARANJA, CREMA, 0), (CREMA, MENTA, 1), (TOMATE, CREMA, 0), (MENTA, CREMA, 1), (ROSA, CREMA, 0)),
           ((SOL, CREMA, 0), (CREMA, TOMATE, 1), (MENTA, SOL, 0), (ROSA, CREMA, 1), (TOMATE, SOL, 2), (MENTA, CREMA, 2), (NARANJA, SOL, 0), (CREMA, MENTA, 2)))
CONFUNDE = {'A': 'E', 'E': 'I', 'I': 'E', 'O': 'U', 'U': 'O', 'S': 'Z', 'Z': 'S', 'N': 'M', 'M': 'N', 'B': 'V', 'V': 'B', 'C': 'K', 'K': 'C', 'T': 'D', 'D': 'T'}


def zona_go(W, H):
    return W / 2, H * .487, min(430, W * .40)


# ---------------------------------------------------------------- GLSL
OBJETO = f'uniform vec4 uM[{NV * 6}]; uniform vec4 uE[{NV}]; uniform int uI; uniform float uLap;' + '''
vec3 lleva(vec3 p,float w){ vec4 q=vec4(p,w); int k=uI*6; vec4 a=mix(uM[k],uM[k+3],uLap),b=mix(uM[k+1],uM[k+4],uLap),c=mix(uM[k+2],uM[k+5],uLap); return vec3(dot(a,q),dot(b,q),dot(c,q)); }
// la O abre y cierra la boca: radios de dentro (y) y de fuera (z)
vec3 deforma(vec3 p,inout vec3 n){ vec4 e=uE[uI]; if(e.w>0.){ float r=max(length(p.xy),1e-4); vec2 d=p.xy/r; float a=(e.z-e.y)/__AN__; float c=clamp(a,.35,1.25); n=normalize(vec3(n.xy/max(a,.1),n.z/c)); p=vec3(d*(e.y+(r-__RI__)*a),p.z*c); } return p; }
'''
LETRA_V = '#version 330 core\nlayout(location=0) in vec3 p; layout(location=1) in vec3 n; uniform mat4 uPV; out vec3 vP; out vec3 vN; out vec3 vL;\n' + OBJETO + '''
void main(){ vec3 m=n; vec3 q=deforma(p,m); vL=p; vP=lleva(q,1.); vec3 A=lleva(vec3(1,0,0),0.),B=lleva(vec3(0,1,0),0.),C=lleva(vec3(0,0,1),0.); vN=cross(B,C)*m.x+cross(C,A)*m.y+cross(A,B)*m.z; gl_Position=uPV*vec4(vP,1.); }'''
SOMBRA_V = '#version 330 core\nlayout(location=0) in vec3 p; layout(location=1) in vec3 n; uniform mat4 uPV; out float vZ;\n' + OBJETO + 'void main(){ vec3 m=n; gl_Position=uPV*vec4(lleva(deforma(p,m),1.),1.); vZ=gl_Position.z*.5+.5; }'
SOMBRA_F = '#version 330 core\nin float vZ; out vec4 o; void main(){ o=vec4(vZ); }'
LUZ = '''
uniform sampler2D uSom; uniform mat4 uL0,uL1; uniform vec3 uD0,uD1,uOjo,uFA,uFB; uniform vec4 uOnda; uniform vec2 uGiroT; uniform float uBlando;
const vec3 EJE=vec3(0.,.86,.51);
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float tapa(mat4 L,float off,vec3 p,float rad){ vec3 s=(L*vec4(p,1.)).xyz*.5+.5; if(s.x<.004||s.x>.996||s.y<.004||s.y>.996) return 1.; float v=0.; float a=h21(gl_FragCoord.xy+uGiroT)*6.283;
 for(int i=0;i<5;i++){ float r=sqrt((float(i)+.5)/5.)*rad*uBlando; vec2 d=vec2(cos(a),sin(a))*r; a+=2.4; v+=step(s.z-.0018,texture(uSom,vec2(clamp(s.x+d.x,.004,.996)*.5+off,s.y+d.y)).r); } return v/5.; }
vec3 fondoEn(vec3 p){ float r=length(p-uOnda.xyz), w=uOnda.w*(1.+.06*sin(atan(p.x-uOnda.x,p.z-uOnda.z+p.y)*7.)/(.4+uOnda.w))-.02; return mix(uFA,uFB,smoothstep(w+.008,w-.008,r)); }
'''
LETRA_F = '#version 330 core\nin vec3 vP; in vec3 vN; in vec3 vL; out vec4 o; uniform int uI;' + f'uniform vec4 uC0[{NV}],uC1[{NV}],uC2[{NV}],uX[{NV}];' + LUZ + '''
void main(){ vec3 V=normalize(uOjo-vP),N=normalize(vN); if(dot(N,V)<0.) N=normalize(N-V*dot(N,V)*1.02);
 vec4 c1=uC1[uI],x=uX[uI]; vec3 pin=c1.rgb; float m=0.;
 if(c1.a>.5&&c1.a<1.5){ float u=(vL.x+vL.y*.75)*4.2; float w=fwidth(u)*.7; m=smoothstep(.25-w,.25+w,abs(fract(u)-.5)); }
 else if(c1.a>1.5){ vec2 g=vL.xy*5.4; g.x+=.5*mod(floor(g.y),2.); vec2 f=fract(g)-.5; float w=fwidth(g.y)*.8; m=smoothstep(.30+w,.30-w,length(f)); }
 pin=mix(pin,uC2[uI].rgb,m); float fr=vL.y+.5+.05*sin(vL.x*11.+x.y*3.)+.03*sin(vL.x*23.); float q=x.x*1.25-.1; float ya=smoothstep(q+.01,q-.01,fr);
 vec3 F=fondoEn(vec3(vP.x,0.,vP.z)); vec3 alb=mix(mix(mix(vec3(.93,.90,.86),F*1.15+.05,x.z),uC0[uI].rgb,uC0[uI].a),pin,ya);
 float s0=tapa(uL0,0.,vP+N*.014,.007), s1=tapa(uL1,.5,vP+N*.016,.016);
 float kd=max(dot(N,uD0)*.86+.14,0.)*s0, dm=min(max(dot(N,uD1),0.)/max(dot(EJE,uD1),.12),2.6)*s1;
 vec3 reb=F*(.09+.34*(.5-.5*N.y)*exp(-max(vP.y,0.)*1.1));
 vec3 c=alb*(vec3(1.,.97,.92)*kd*.71+vec3(.94,.97,1.)*dm*.40+reb*1.15+.03); c+=alb*alb*.05;
 vec3 R=reflect(-V,N); float fz=pow(1.-max(dot(N,V),0.),4.);
 vec3 z=normalize(vec3(-.52,.80,.62)),ax=normalize(cross(vec3(0,1,0),z)),ay=cross(z,ax); vec2 d=abs(vec2(dot(R,ax),dot(R,ay)))-vec2(.20,.13); float caj=smoothstep(.09,-.03,max(d.x,d.y)+.04*length(max(d+.05,0.)))*step(0.,dot(R,z));
 float tira=smoothstep(.10,.02,abs(R.x-.80))*smoothstep(.65,.2,abs(R.y-.15));
 c+=vec3(caj*(.30+.5*fz)*mix(.35,1.,s0)*x.w)+vec3(tira*(.035+.35*fz)*x.w)+mix(F,vec3(1.),.35)*fz*.16; o=vec4(c,0.); }'''
CICLO_V = '#version 330 core\nlayout(location=0) in vec3 p; layout(location=1) in vec3 n; uniform mat4 uPV; out vec3 vP; out vec3 vN; void main(){ vP=p; vN=n; gl_Position=uPV*vec4(p,1.); }'
CICLO_F = '#version 330 core\nin vec3 vP; in vec3 vN; out vec4 o; uniform vec4 uAros[4]; ' + LUZ + '''
void main(){ vec3 N=normalize(vN); vec3 F=fondoEn(vP); float s0=tapa(uL0,0.,vP+N*.01,.008), s1=tapa(uL1,.5,vP+N*.012,.018);
 float w1=min(max(dot(N,uD1),0.)/max(dot(EJE,uD1),.12),2.6); float v=.50*s0+.50*mix(1.,s1,min(w1*.75,1.));
 vec3 c=mix(pow(F,vec3(1.22))*.34+F*F*.05,F,v); c*=1.+.05*smoothstep(1.8,.0,length(vP.xz-vec2(0.,.2)));
 for(int i=0;i<4;i++){ vec4 a=uAros[i]; if(a.w>0.){ float r=length((vP.xz-a.xy)*vec2(.8,1.)); c=mix(c,min(F*1.5+.10,vec3(1.)),a.w*smoothstep(.035,.02,abs(r-a.z))*step(.5,N.y)); } }
 o=vec4(c,0.); }'''
VENTANA_V = '#version 330 core\nlayout(location=0) in vec3 p; layout(location=1) in vec3 n; uniform mat4 uPV; uniform float uR; out vec2 vU;\n' + OBJETO + 'void main(){ vU=p.xy; gl_Position=uPV*vec4(lleva(vec3(p.xy*uR,-.02),1.),1.); }'
VENTANA_F = '''#version 330 core
in vec2 vU; out vec4 o; uniform sampler2D uCara,uCap; uniform float uT,uLuz,uPop; void main(){ float r=length(vU); if(r>1.) discard;
 vec3 c=pow(texture(uCara,vU*.5/(1.06+.03*sin(uT*.8))+.5+vec2(.006*sin(uT*1.6),.004*sin(uT*2.1))).rgb,vec3(2.2))*1.06; vec2 q=(vU-vec2(0.,-.36))/max(uPop,.01)+vec2(0.,-.36); vec4 k=uPop>.01&&abs(q.x)<1.&&abs(q.y)<1.?texture(uCap,q*.5+.5):vec4(0.);
 c=mix(c,pow(k.rgb/max(k.a,.001),vec3(2.2)),k.a); c*=mix(1.,.45,smoothstep(.80,1.,r+.10*dot(normalize(vU+1e-4),vec2(-.5,.8)))); o=vec4(c+uLuz,0.); }'''
COMPONER_F = '''#version 330 core
in vec2 vUv; out vec4 o; uniform sampler2D uA;
vec3 invAces(vec3 y){ y=clamp(y,0.,.985); vec3 a=2.51-2.43*y,b=.03-.59*y,c=-.14*y; return (-b+sqrt(max(b*b-4.*a*c,0.)))/(2.*a); }
// los colores salen tal cual se eligieron: se deshace la curva de cine del motor
void main(){ vec3 c=texture(uA,vUv).rgb; vec3 k=vec3(.80); c=mix(c,k+(1.-k)*(1.-exp(-(c-k)/(1.-k))),step(k,c)); o=vec4(invAces(c)/.85,1.); }'''


# ---------------------------------------------------------------- actores
class Actor:
    """Una letra de globo. Coordenadas: x, z del suelo e y de su base; esc = alto."""

    def __init__(self, ch, alto, x=0.0, z=0.0, y=0.0, nace=None):
        self.ch, self.x, self.y, self.z, self.esc = ch, x, y, z, alto
        self.rx = self.ry = self.rz = self.pint = self.tinte = 0.0
        self.plano = self.blando = self.brillo = 1.0          # plano < 1: aplastada como una tortita
        self.sq = self.vsq = self.le = self.vle = self.sqx = self.lex = 0.0
        self.ri = self.ro = None
        self.c0, self.c1, self.c2 = (0, 0, 0, 0), (*CREMA, 0), (*CREMA, 0)
        self.nace, self.muere, self.tw, self.meta, self.frec, self.vx = nace, None, [], None, 4.0, 0.0
        self.edad, self.ant, self.M, self.cuerpo = 0, None, None, None

    def pinta(self, c1, c2=CREMA, dibujo=0, p=1.2):
        self.c1, self.c2, self.pint = (*c1, dibujo), (*c2, 0), p
        return self

    def ir(self, que, t0, dura, v, curva=None):
        self.tw.append([que, t0, dura, None, v, curva or sua])
        return self

    def salto(self, t0, dura, h, y1=0.0):
        self.tw.append(['y', t0, dura, None, y1, h])
        return self

    def caida(self, t0, dura, H, rebote=.30, veces=2, y1=0.0):
        """Cae desde y1 + H y rebota."""
        if self.nace is None:
            self.nace = t0
        self.y = y1 + H
        self.tw.append(['y', t0, dura, y1 + H, y1, lambda u: .35 * u + .65 * u * u])
        v, g, t = 1.65 * H / dura, 1.3 * H / dura ** 2, t0 + dura
        for _ in range(veces):
            v *= rebote
            d = 2 * v / g
            self.salto(t, d, v * v / (2 * g), y1)
            t += d
        return self

    def empuja(self, t0, estiron, inclina=0.0):
        self.tw.append(['imp', t0, 0, None, (estiron, inclina), None])
        return self

    def quieto(self, *cuales):
        self.tw = [w for w in self.tw if cuales and w[0] not in cuales]

    def mover(self, t):
        queda = []
        for w in self.tw:
            que, t0, dura, a, b, c = w
            if t < t0:
                queda.append(w)
                continue
            if que == 'imp':
                self.vsq += b[0]
                self.vle += b[1]
                continue
            if a is None:
                a = w[3] = getattr(self, que)
            u = 1.0 if dura <= 0 else min(1.0, (t - t0) / dura)
            setattr(self, que, a + (b - a) * u + 4 * c * u * (1 - u) if isinstance(c, float) else a + (b - a) * c(u))
            if u < 1:
                queda.append(w)
        self.tw = queda


def adelanta(u):
    return 1 - (1 - u) ** 1.7


def recto(u):
    return u


def confunde(ch):
    """La letra equivocada que se parece a esta."""
    b = unicodedata.normalize('NFD', ch)[0]
    return CONFUNDE.get(b, 'O' if b != 'O' else 'U')


def se_infla(ch):
    """¿Se puede hacer un globo con ella? (las escrituras que van unidas, no.)"""
    n = unicodedata.name(ch, '')
    return ch.isdigit() and ch.isascii() or ch.isalpha() and n.startswith(('LATIN', 'GREEK', 'CYRILLIC'))


# ---------------------------------------------------------------- el mundo
_vivos = weakref.WeakSet()


class Mundo:
    def __init__(self, motor):
        from go_vivo import recurso
        from sfx_rules import base_recursos
        self.m, self.rec = motor, base_recursos()
        self.ruta = self.rec / 'fonts/Montserrat-Black.ttf'
        self.lienzo = M.Lienzo(motor)
        base = M.desempaquetar(recurso('letras3d.npz'))
        o = base['O']
        r = np.hypot(o[np.abs(o[:, 2]) < .02, 0], o[np.abs(o[:, 2]) < .02, 1])
        self.RI, self.RO = float(np.percentile(r, 1)), float(np.percentile(r, 99))
        base['caja'] = M.cajita(.80, .039, .135, .039)
        base['aguja'] = np.concatenate([M.cajita(.017, .29, .017, .016), M.cajita(.052, .052, .052, .052) + np.array([0, .30, 0, 0, 0, 0], np.float32)])
        f = lambda s: s.replace('__AN__', f'{self.RO - self.RI:.4f}').replace('__RI__', f'{self.RI:.4f}')
        P = M.Prog
        self.pl, self.ps = P(motor, f(LETRA_V), LETRA_F, 'letras'), P(motor, f(SOMBRA_V), SOMBRA_F, 'sombra')
        self.pc, self.pv, self.pz = P(motor, CICLO_V, CICLO_F, 'suelo'), P(motor, f(VENTANA_V), VENTANA_F, 'ventana'), P(motor, M.LLENO_V, COMPONER_F, 'componer')
        self.donde, self.caja, n = {}, {}, 0
        for c, v in base.items():
            self.donde[c] = (0, n, len(v))
            self.caja[c] = (v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max())
            n += len(v)
        self.mallas = [M.Malla(motor, [3, 3]).poner(np.concatenate(list(base.values())), self.pl)]
        self.puntas = {c: self._puntas(v) for c, v in base.items() if len(c) == 1}
        pf = [(0, z, 0, 1, 0) for z in np.linspace(4, -1.7, 12)] + [(1.3 - 1.3 * math.cos(q), -1.7 - 1.3 * math.sin(q), 0, math.cos(q), math.sin(q)) for q in np.linspace(.05, math.pi / 2, 20)] + [(7, -3.0, 0, 0, 1)]
        self.suelo = M.Malla(motor, [3, 3]).poner(M.triangulos(np.array([[(x, y, z, a, b, c) for x in (-9, 9)] for y, z, a, b, c in pf])), self.pc)
        a = np.linspace(0, 2 * np.pi, 97)
        q = [((0, 0, 0, 0, 0, 1), (math.cos(a[i]), math.sin(a[i]), 0, 0, 0, 1), (math.cos(a[i + 1]), math.sin(a[i + 1]), 0, 0, 0, 1)) for i in range(96)]
        self.disco = M.Malla(motor, [3, 3]).poner(np.array(q).reshape(-1, 6), self.pv)
        self.som, self.som_t, self.luces_n = None, 0, None
        self.foto, self.cara, self.cap, self.cap_k, self.vistas, self.faltan = None, None, None, None, None, []
        self.azar = random.Random(4)
        self.reiniciar()
        _vivos.add(self)

    def reiniciar(self):
        self.modo, self.k, self.t0 = 'reposo', -1, 0.0
        self.actores, self.pal = [], []
        self.G, self.O = Actor('G', .90, -.52), Actor('O', .90, .55)
        self.O.ri, self.O.ro = self.RI * .8, self.RO
        self.actores += [self.G, self.O]
        self.fa, self.fb, self.onda_t, self.onda_o = TOMATE, TOMATE, -99.0, (0, .4, 0)
        self.U = self.D = self.C = self.P = None                   # cifras: unidades, decenas, centena y %
        self.visto, self.cae, self.cambio_t = 0, None, 0.0
        self.cuerpos, self.viento, self.prox, self.vuelta, self.beat = [], 0.0, 0.0, 0, -1
        self.ondas, self.sacudidas, self.ventana, self.final, self.bandeja, self.aguja = [], [], None, None, None, None
        self.cam, self.dentro = None, False

    # ---- letras
    def _puntas(self, v):
        """Seis círculos que rellenan la letra, para que choque."""
        p = v[v[:, 2] > .55 * v[:, 2].max()][::7, :2]
        e = [p[np.argmax(p[:, 0] + p[:, 1])]]
        while len(e) < 6:
            e.append(p[np.argmax(np.min([((p - q) ** 2).sum(1) for q in e], 0))])
        return np.array(e)

    def _glifo(self, ch):
        """Asegura la malla de esa letra (si no venía hecha, se infla ahora)."""
        if ch in self.donde:
            return ch
        try:
            v = M.suelta(*M.inflar(ch, M.letra(self.ruta, 1000, True)))
            if len(v) < 60:
                raise ValueError(ch)
            self.donde[ch] = (len(self.mallas), 0, len(v))
            self.caja[ch] = (v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max())
            self.puntas[ch] = self._puntas(v)
            self.mallas.append(M.Malla(self.m, [3, 3]).poner(v, self.pl))
        except Exception:
            self.donde[ch], self.caja[ch], self.puntas[ch] = self.donde['O'], self.caja['O'], self.puntas['O']
        return ch

    def _palabras(self, e):
        """(todas, las que se pueden inflar, la que se monta mientras trabaja)."""
        q = tuple(str(x).strip() for x in e['palabras'] if str(x).strip())[:4]
        if q != self.vistas:
            todas = [unicodedata.normalize('NFC', x.upper()) for x in q]
            limpias = [''.join(c for c in x if c.isalnum()) for x in todas]
            buenas = [x for x in limpias if 1 <= len(x) <= 8 and all(map(se_infla, x))]
            n = len(todas)
            self.trazos = [M.trazo(x, M.letra(self.ruta, 96 if n < 3 else 74, True), 430 if i < n - 1 or n == 1 else 390) for i, x in enumerate(todas)] if len(buenas) < n else []
            cortas = sorted((x for x in buenas if 3 <= len(x) <= 7), key=len)
            self.vistas, self.buenas = q, buenas if len(buenas) == len(todas) else []
            self.montar = cortas[-1] if cortas else 'VIDEO'
            self.faltan = [c for c in dict.fromkeys(''.join(self.buenas) + self.montar) if c not in self.donde]
        if self.faltan and self.modo == 'reposo':              # (una por cuadro: que no se note)
            self._glifo(self.faltan.pop(0))

    def ancho(self, ch, alto=1.0):
        c = self.caja[ch]
        return (c[1] - c[0]) * alto

    def fila(self, chs, alto, hueco, cx=0.0):
        w = [self.ancho(self._glifo(c), alto) for c in chs]
        x, o = cx - (sum(w) + hueco * (len(w) - 1)) / 2, []
        for q in w:
            o.append(x + q / 2)
            x += q + hueco
        return o

    def cabe(self, chs, alto, sitio, hueco=.035):
        w = sum(self.ancho(self._glifo(c)) for c in chs)
        return min(alto, max(.12, (sitio - hueco * (len(chs) - 1)) / max(w, .1)))

    def poner(self, *a):
        self.actores += a
        return a[0]

    def color(self, t, c, o=(0, 0, .4)):
        self.fa, self.fb, self.onda_t, self.onda_o = self.fb, c, t, o

    # ---- reposo: la G y la O
    def _go(self, e):
        t, g, o, enc = e['t'], self.G, self.O, e['encima']
        u = t % 9.4
        pu = lambda a, b, c, d: sua(u, a, b) * (1 - sua(u, c, d))
        rx, ry = (max(-1.0, min(1.0, v)) for v in e['raton'])
        q = min(1.0, e['dt'] * 5)
        g.x = -.52 + .08 * pu(.6, .8, .9, 1.2) - .10 * pu(1.4, 1.6, 1.7, 2.0)
        o.x = .55 + .11 * pu(.72, .85, .95, 1.3) - .10 * pu(1.3, 1.5, 1.6, 1.9)
        boca = max(pu(4.0, 4.5, 5.3, 5.7), enc)
        g.lex = .15 * pu(.55, .8, .9, 1.2) - .19 * pu(1.44, 1.6, 1.7, 2.05) - .10 * pu(4.2, 4.6, 5.2, 5.6) + .06 * enc
        o.lex = .17 * pu(.75, .9, 1.0, 1.35) - .20 * pu(1.28, 1.5, 1.6, 1.95) + .07 * pu(4.1, 4.5, 5.2, 5.6)
        g.sqx = .016 * math.sin(t * 1.9) + .13 * pu(6.4, 6.9, 7.3, 7.7)
        o.sqx = .016 * math.sin(t * 1.9 + 1.3) + .15 * boca
        o.ri, o.ro = self.RI * (.80 + .72 * boca), self.RO * (1 + .025 * boca)
        for a in (g, o):                                       # miran al ratón
            a.ry += (.38 * rx * (.4 + .6 * enc) - a.ry) * q
            a.rx += (-.22 * ry * (.4 + .6 * enc) - .10 * boca * (a is o) - a.rx) * q
        if enc > .5 and not self.dentro:
            g.salto(t, .30, .10)
            o.salto(t + .07, .34, .14)
        self.dentro = enc > .5 if enc > .5 or enc < .2 else self.dentro
        if u - e['dt'] < 8.2 <= u and enc < .2:
            g.salto(t, .30, .09)
            o.salto(t + .12, .30, .11)

    # ---- el clic
    def _empezar(self, t):
        g, o = self.G, self.O
        for a, s in ((g, -1), (o, 1)):
            a.quieto()
            a.y = 0.0
            a.sqx = a.lex = 0.0
            a.salto(t + .10, .19, .30).ir('x', t + .10, .19, s * 1.42, recto).ir('z', t + .10, .19, .55, recto).ir('rz', t + .10, .45, -s * 2.4, recto)
            a.salto(t + .29, .26, .40).ir('x', t + .29, .26, s * (1.2 + 1.7 * self.asp), recto)
            a.muere = t + .56
        o.empuja(t, -9.5).ir('ri', t, .05, self.RI * .02).ir('ro', t, .03, self.RO * 1.06).ir('ro', t + .06, .08, self.RO)
        g.empuja(t + .02, -6, -3)
        self.color(t + .01, POR_PASO[0], (o.x, .45, 0))
        self.ondas.append((t, o.x, 0.0))
        self.sacudidas.append((t, .020))
        self.U, self.P = Actor('0', NUM, .0, ZN), Actor('%', NUM * .72, .6, ZN)
        self.U.caida(t + .02, .20, 1.35)
        self.P.caida(t + .05, .24, 1.4)
        self.poner(self.U, self.P)
        self._colocar(True)

    # ---- las cifras
    def _colocar(self, ya=False):
        """A dónde va cada cifra según el número que se ve."""
        n, z = self.visto, .655 / NUM if self.visto >= 100 else 1.0
        q = [(self.C, '1')] if n >= 100 else []
        q += [(self.D, None)] if n >= 10 else []
        q += [(self.U, '0'), (self.P, '%')]
        w = [self.ancho(c or (self.D.ch if self.D else '0'), NUM * z * (.72 if c == '%' else 1)) for _, c in q]
        x = -(sum(w) + .035 * (len(w) - 1)) / 2
        for (a, c), p in zip(q, w):
            if a is not None:
                a.meta, a.frec = x + p / 2, 4.2
                if ya:
                    a.x = a.meta
                e = NUM * z * (.72 if c == '%' else 1)
                if abs(a.esc - e) > .001 and not any(k[0] == 'esc' for k in a.tw):
                    a.ir('esc', self.t, .30, e, lambda u: muelle(u * .9, 1.4, 5) if u < 1 else 1.0)
            x += p + .035

    def _cifras(self, t, pct):
        if self.U is None:
            return
        if self.cae:
            fin, nueva, a, uno = self.cae
            if t >= fin:
                if self.D is not None:
                    self.D.muere = t
                self.D, self.cae, self.cambio_t = a, None, t
                if uno is not None:
                    self.C = uno
                self.visto = pct if pct // 10 == nueva else nueva * 10
                self.U.ch = str(self.visto % 10)
                self._colocar()
                for b in (self.U, self.P):
                    b.empuja(t, -1.6, 1.3)
        elif pct // 10 != self.visto // 10 and t - self.t0 > .22:
            nueva = pct // 10
            z = .655 if nueva == 10 else NUM
            a = Actor(str(nueva % 10), z, (self.D.x if self.D else self.U.x - .55), ZN).caida(t, .13, 1.0, .22, 1)
            uno = None
            if nueva == 10:
                uno = self.poner(Actor('1', z, -.95, ZN).caida(t, .15, 1.1, .25, 1))
            self.poner(a)
            if self.D is not None:                             # la nueva aplasta a la vieja
                self.D.ir('plano', t + .075, .055, .07, recto)
            self.cae = (t + .13, nueva, a, uno)
        elif pct != self.visto:
            self.visto, self.cambio_t = pct, t
            self.U.ch = str(pct % 10)
            s = 1 if pct % 2 else -1
            self.U.empuja(t, -.7 * s if s > 0 else .45, .3 * s)
            self._colocar()
        elif t - self.cambio_t > 2.6 and self.modo == 'trabaja' and self.k != 4:      # esperando: una se despereza
            self.cambio_t = t - .4
            a = self.azar.choice([x for x in (self.U, self.D, self.P) if x is not None])
            a.empuja(t, -2.2).salto(t + .09, .26, .07)

    # ---- la física del montón
    def _cuerpo(self, a, x, y, vx=0.0, vy=0.0):
        a.cuerpo = [x, y, self.azar.uniform(-1.3, 1.3), vx, vy, self.azar.uniform(-5, 5)]
        a.x, a.y, a.rz, a.blando, a.meta = x, y - self._medio(a) * a.esc, a.cuerpo[2], .5, None
        self.cuerpos.append(a)

    def _medio(self, a):
        return -self.caja[a.ch][2]

    def _fisica(self, t, dt):
        """Cuerpos blandos hechos de círculos: caen, ruedan, se apilan y el viento se los lleva."""
        c = self.cuerpos
        n = len(c)
        if not n or dt <= 0:
            return
        loc = np.array([self.puntas[a.ch] for a in c]) * np.array([a.esc for a in c])[:, None, None]
        s = np.array([a.cuerpo for a in c])
        x, y, r, vx, vy, w = (s[:, i].copy() for i in range(6))
        rad, inercia, quien, borde = .155 * c[0].esc, .165 * c[0].esc ** 2, np.repeat(np.arange(n), 6), self.borde
        otro = (quien[:, None] != quien[None]).astype(float)
        pasos = max(1, min(24, math.ceil(dt * 480)))
        h, vi = dt / pasos, self.viento
        sopla = vi * (6 + 17 * abs(math.sin(t * 2.3)) * (.4 + self.voz))
        for _ in range(pasos):
            co, se = np.cos(r)[:, None], np.sin(r)[:, None]
            rx, ry = loc[:, :, 0] * co - loc[:, :, 1] * se, loc[:, :, 0] * se + loc[:, :, 1] * co
            px, py = (x[:, None] + rx).ravel(), (y[:, None] + ry).ravel()
            wx, wy = (vx[:, None] - w[:, None] * ry).ravel(), (vy[:, None] + w[:, None] * rx).ravel()
            pen = np.maximum(rad - py, 0)
            fn = np.maximum(pen * 3200 - 20 * wy, 0) * (pen > 0)
            fx, fy = -.55 * fn * np.tanh(wx / .12), fn
            dx, dy = px[:, None] - px[None], py[:, None] - py[None]
            d2 = dx * dx + dy * dy
            toca = (d2 < 4 * rad * rad) * otro
            if toca.any():
                d = np.sqrt(d2) + 1e-6
                nx, ny = dx / d, dy / d
                a1, a2 = wx[:, None] - wx[None], wy[:, None] - wy[None]
                f = np.maximum((2 * rad - d) * 2400 - 11 * (a1 * nx + a2 * ny), 0) * toca
                ft = -.35 * f * np.tanh((a2 * nx - a1 * ny) / .2)
                fx, fy = fx + (f * nx - ft * ny).sum(1), fy + (f * ny + ft * nx).sum(1)
            fx, fy = fx.reshape(n, 6), fy.reshape(n, 6)
            pared = 0 if vi > .5 else 260 * (np.maximum(x - borde + .28, 0) + np.minimum(x + borde - .28, 0))
            vx += (fx.sum(1) + sopla - pared - .9 * vi * vx) * h
            vy += (fy.sum(1) - G * (1 - .35 * vi)) * h
            w += ((rx * fy - ry * fx).sum(1) - vi * .10) / inercia * h
            w *= 1 - 1.4 * h
            x, y, r = x + vx * h, y + vy * h, r + w * h
        for i, a in enumerate(c):
            a.cuerpo = [x[i], y[i], r[i], vx[i], vy[i], w[i]]
            a.x, a.y, a.rz = x[i], y[i] - self._medio(a) * a.esc, r[i]
        if vi > .5:                                            # el viento da la vuelta: lo que sale por la derecha entra por la izquierda
            for a in list(c):
                if a.cuerpo[0] > borde + .35:
                    if a in self.pal or self.k == 1:
                        a.cuerpo = [-borde - .3, self.azar.uniform(.18, .55), self.azar.uniform(-1, 1), 1.6, self.azar.uniform(.5, 2.2), self.azar.uniform(-6, 0)]
                        a.x, a.y, a.rz, a.edad = a.cuerpo[0], a.cuerpo[1] - self._medio(a) * a.esc, a.cuerpo[2], 0
                    else:
                        self.cuerpos.remove(a)
                        a.muere = t
                elif a.cuerpo[1] < .24 and abs(a.cuerpo[4]) < .5 and self.azar.random() < dt * 2.6:
                    a.cuerpo[4] += self.azar.uniform(1.6, 3.0)
                    a.cuerpo[5] -= self.azar.uniform(2, 7)

    # ---- los seis números
    def _paso(self, k, t):
        o = ((0, 0, .5), (-self.borde, .3, .5), (.4, 0, .6), (-.6, 0, .6), (0, 0, .4), (-1.0, 0, .6))[k]
        if k:
            self.color(t, POR_PASO[k], o)
        self.prox, self.vuelta, self.beat = t, 0, -1
        if k >= 2:
            self._ordenar(t)
        if k < 5 and self.bandeja:
            self.bandeja = None

    def _lluvia(self, t):
        """Paso 0 (traer el timeline): llueven letras y se amontonan; cada tanto el suelo las lanza otra vez."""
        if not self.pal:
            p = self.montar
            j = next((i for i in range(len(p) - 1, 0, -1) if unicodedata.normalize('NFD', p[i])[0] in 'AEIOU'), len(p) // 2)
            mala = confunde(p[j])
            self.escrita, self.malo = p[:j] + mala + p[j + 1:], j
            self.alto = self.cabe(p, PEQ, 2 * self.borde - .5)
            sobra = [c for c in ''.join(self.buenas) + 'AES' if c in self.donde][:9 - len(p)] if len(p) < 9 else []
            todas = [Actor(self._glifo(c), self.alto, 0, ZL + .03 * (i % 3 - 1), nace=t) for i, c in enumerate(list(self.escrita) + sobra[:3])]
            orden = list(range(len(todas)))
            self.azar.shuffle(orden)
            for n, i in enumerate(orden):
                a = todas[i]
                a.tinte = .42
                self._cuerpo(a, (n + .5) / len(todas) * 2 * (self.borde - .35) - self.borde + .35, 1.35 + .15 * i, 0, -4.4)
            self.pal = todas[:len(p)]
            self.poner(*todas)
            self.prox = t + 2.7
        elif t >= self.prox:
            self.prox = t + 2.5 + self.azar.random()
            for a in self.cuerpos:
                a.cuerpo[4] += self.azar.uniform(4.4, 6.0)
                a.cuerpo[5] += self.azar.uniform(-7, 7)
            self._bum(t, 0.0, .010)

    def _bum(self, t, x=0.0, fuerza=.010):
        self.ondas.append((t, x, ZL - .1))
        self.sacudidas.append((t, fuerza))

    def _ordenar(self, t):
        """Del montón (o de donde estén) a su sitio en la palabra."""
        if not self.pal:
            self._lluvia(t)
        if not any(a.cuerpo for a in self.pal):
            return
        x = self.fila(self.escrita, self.alto, .035)
        for j, a in enumerate(self.pal):
            if a.cuerpo is None:
                continue
            self.cuerpos.remove(a)
            a.cuerpo, a.blando, t0 = None, 1.0, t + .018 * j
            a.y = max(a.y, 0.0)
            a.salto(t0, .27, .40).ir('x', t0, .27, x[j], recto).ir('rz', t0, .27, 2 * math.pi * round(a.rz / (2 * math.pi) - .3), adelanta).ir('z', t0, .27, ZL)
        self.prox, self.corrige = t + .38, self.malo

    def _sitio(self, hueco=.035, frec=4.5):
        for a, x in zip(self.pal, self.fila([a.ch for a in self.pal], self.alto, hueco)):
            a.meta, a.frec = x, frec

    def _corregir(self, t, j):
        """Cae la letra buena y aplasta a la mala."""
        mala, ch = self.pal[j], self.montar[j]
        buena = Actor(self._glifo(ch), self.alto, mala.x, ZL)
        buena.caida(t, .17, 1.3, .26, 2)
        buena.tinte, buena.c0, buena.c1, buena.c2, buena.pint = .42, mala.c0, mala.c1, mala.c2, mala.pint
        for i, a in enumerate(self.pal):
            if i != j:
                s = -1 if i < j else 1
                a.empuja(t + .175, -2.2, 2.6 * s)
        mala.ir('plano', t + .145, .035, .09, recto).ir('esc', t + .15, .04, self.alto * 1.2).ir('z', t + .21, .42, 2.9, adelanta).ir('x', t + .21, .42, mala.x + .5, adelanta)
        mala.muere, mala.meta = t + .66, None
        self.pal[j] = self.poner(buena)
        self.sacudidas.append((t + .17, .010))
        self.colocar_en = t + .17

    def _ia(self, t):
        """Paso 2 (la IA): una letra está mal; cae la buena. En la espera, otra se equivoca y se corrige."""
        if t < self.prox:
            return
        if self.corrige is not None:
            self._corregir(t, self.corrige)
            self.corrige, self.prox = None, t + 2.3
            self.cambia = None
        elif self.cambia is None:
            j = self.azar.choice([i for i in range(len(self.pal)) if i != getattr(self, 'ultima', -1)])
            self.cambia, self.ultima, self.prox = j, j, t + .16
            self.pal[j].empuja(t, -2.5).salto(t + .06, .30, .16).ir('ry', t + .06, .30, self.pal[j].ry + 2 * math.pi, adelanta)
        else:                                                  # a media vuelta, otra letra
            a, self.corrige, self.cambia, self.prox = self.pal[self.cambia], self.cambia, None, t + .62
            a.ch = self._glifo(confunde(a.ch))
            self._sitio()

    def _diseno(self, t):
        """Paso 3 (el diseño): cada letra salta, gira y cae pintada; en la espera, cambian de ropa."""
        if t < self.prox + .06:
            return
        for j, a in enumerate(self.pal):
            t0, c = t + .065 * j, PALETAS[self.vuelta % 3][j % 8]
            a.quieto('imp')
            a.y = 0.0
            if a.pint > .5:
                a.c0 = (*a.c1[:3], 1.0)
            a.pint = 0.0
            a.c1, a.c2 = (*c[0], c[2]), (*c[1], 0)
            a.empuja(t0, -2.5).salto(t0 + .05, .34, .25).ir('ry', t0 + .05, .34, 2 * math.pi, adelanta).ir('ry', t0 + .42, 0, 0.0).ir('pint', t0 + .10, .20, 1.2, recto)
        self.vuelta += 1
        self.prox = t + 2.6

    def _sonido(self, t):
        """Paso 4 (los sonidos): todas saltan con el ritmo; el cuarto tiempo descansan."""
        n = int((t - self.t0) / .255)
        if n == self.beat:
            return
        self.beat = n
        f = (.20, .30, .42, 0)[n % 4]
        if n and (n - 1) % 4 < 3:
            self._bum(t, 0.0, .005 + .004 * ((n - 1) % 4))
        if not f:
            return
        for j, a in enumerate(self.pal):
            a.quieto('imp', 'pint')
            a.y, s = 0.0, 1 if (j + n) % 2 else -1
            a.salto(t, .24, f * (1.25 if s > 0 else .8)).empuja(t, 0, 2.2 * s)
            if n % 4 == 2:
                a.ry = 0.0
                a.ir('ry', t, .24, 2 * math.pi * (1 if n % 8 < 4 else -1)).ir('ry', t + .245, 0, 0.0)
        for i, a in enumerate((self.D, self.U, self.P, self.C)):
            if a is not None and not self.cae:
                a.quieto('esc', 'plano', 'imp')
                a.y = 0.0
                a.salto(t, .24, f * .45 * (1.2 if i == 2 else 1))

    def _pista(self, t):
        """Paso 5 (colocar): encajan en una pista y el cabezal pasa por ellas."""
        if self.bandeja is None:
            self.ancho_p = sum(self.ancho(a.ch, self.alto) for a in self.pal) + .34
            self.bandeja = Actor('caja', 1.0, 0, ZL, -.35, nace=t).pinta(CREMA)
            self.bandeja.blando, self.bandeja.largo = 0.0, self.ancho_p / 1.6
            self.bandeja.ir('y', t, .16, 0.0, lambda u: 1 - (1 - u) ** 3 * math.cos(u * 5))
            self.aguja = Actor('aguja', 1.0, -self.ancho_p / 2, ZL + .17, 1.7, nace=t).pinta(TINTA)
            self.aguja.blando = 0.0
            self.poner(self.bandeja, self.aguja)
            for a in self.pal:
                a.quieto('imp', 'pint')
                a.ry = 0.0
                a.ir('y', t, .14, .078)
            self._sitio(-.004, 5.5)
            self.prox = t + .18
        elif t >= self.prox:
            u, w = 1.5, self.ancho_p
            self.aguja.quieto()
            self.aguja.x = -w / 2
            self.aguja.y = max(self.aguja.y, .001)
            self.aguja.ir('y', t - .001, .10, 0.0).ir('x', t + .10, u, w / 2, recto).ir('y', t + .14 + u, .22, .34).ir('x', t + .34 + u, .34, -w / 2).ir('y', t + .70 + u, .14, 0.0, lambda q: q * q)
            for a, x in zip(self.pal, self.fila([a.ch for a in self.pal], self.alto, -.004)):
                a.salto(t + .10 + u * (x + w / 2) / w - .03, .18, .13, .078)
            self.prox = t + .86 + u

    # ---- final, error
    def _final(self, t):
        q = [a for a in (self.D, self.U, self.P, self.C) if a is not None] + self.pal
        for n, a in enumerate(self.actores):
            if a in q:
                t0 = t + .07 + .016 * q.index(a)
                a.quieto('plano')
                a.meta = None
                a.empuja(t, -5).ir('y', t0, .38, 2.7, lambda u: 1.5 * u - .5 * u * u).ir('rz', t0, .38, a.rz + (-1) ** n * 1.8, recto).ir('x', t0, .38, a.x * 1.7, recto)
                a.muere = t0 + .38
            else:
                if a is self.aguja:
                    a.quieto()
                    a.ir('y', t + .04, .22, 2.6)
                elif a is self.bandeja:
                    a.ir('y', t + .02, .14, -.4)
                a.muere = t + .30
        self.cuerpos, self.viento, self.pal = [], 0.0, []
        self.U = self.D = self.C = self.P = self.cae = None
        self.color(t + .07, CIELO, (0, 0, .6))
        self.lista = [(t + .16 + .78 * i, p) for i, p in enumerate(self.buenas)]
        t1 = t + .62 + (.10 if self.buenas else -.2)
        sola = not self.buenas
        o = Actor('O', .62 if sola else .52, 0, 0.0 if sola else -.36).caida(t1, .26, 1.7, .32, 2).pinta(CREMA)
        o.ri, o.ro = self.RI * .8, self.RO
        ri = self.RI * .02
        o.ir('ri', t1 + .40, .10, ri).empuja(t1 + .42, -3.4)
        t2 = t1 + .52
        abre = lambda u: muelle(u * 1.1, 2.3, 6.0) if u < 1 else 1.0
        o.ir('esc', t2, 1.1, 1.32 if sola else 1.06, abre).ir('ri', t2, 1.1, .442, abre).ir('ro', t2, 1.1, .545, abre).ir('rx', t2, .4, -.34)
        self.ondas.append((t1 + .26, 0.0, -.3))
        self.sacudidas += [(t1 + .26, .014), (t2, .010)]
        self.poner(o)
        self.ventana, self.final = (o, t2), t

    def _remate(self, t):
        """La palabra del usuario en letras de globo, delante de la ventana; las que haya, una tras otra, y la última se queda."""
        if self.lista and t >= self.lista[0][0]:
            _, p = self.lista.pop(0)
            for a in self.pal:
                a.quieto()
                a.ir('esc', t, .13, .02).ir('y', t, .13, .1)
                a.muere = t + .13
            alto, self.tanda = self.cabe(p, .43, 2 * self.borde - .42, .02), getattr(self, 'tanda', 0) + 1
            self.pal = []
            for j, (c, x) in enumerate(zip(p, self.fila(p, alto, .02))):
                a = Actor(self._glifo(c), alto, x, ZL - .05).caida(t + .05 * j, .24, 1.6, .30, 2)
                q = PALETAS[(self.tanda + 2) % 3][j % 8]
                a.pinta(*q)
                a.rz = (-1) ** j * .9
                a.ir('rz', t + .05 * j, .23, 0.0).ir('rx', t, .1, -.10)
                self.pal.append(a)
            self.poner(*self.pal) if self.pal else None
            self.prox = t + 2.6
        elif self.pal and not self.lista and t >= self.prox:
            for j, a in enumerate(self.pal):
                a.empuja(t + .07 * j, -1.8).salto(t + .06 + .07 * j, .26, .10)
            self.prox = t + 3.6

    def _error(self, t, pct):
        """Se desinflan: caen, pierden el aire y ahí se quedan."""
        if self.U is not None and pct // 10 == self.visto // 10:
            self.U.ch = str(pct % 10)
        self.color(t, CENIZA, (0, .2, .2))
        self.cuerpos, self.viento, self.cae = [], 0.0, None
        for n, a in enumerate(self.actores):
            a.quieto()
            a.meta, a.cuerpo, a.muere = None, None, a.muere if a.plano < .5 or a.muere else None
            if a is self.aguja:
                a.ir('rz', t + .05, .35, -1.45, lambda u: u * u).ir('y', t + .05, .35, -.25, lambda u: u * u)
                continue
            if a.y > 0:
                a.ir('y', t, .10 + .22 * math.sqrt(a.y), .078 if self.bandeja and a in self.pal else 0.0, lambda u: u * u)
            if a is self.bandeja:
                continue
            q = self.azar.random()
            grande = a in (self.U, self.D, self.C, self.P)
            a.ir('plano', t + .10 + .12 * q, .62, (.50 if grande else .32) + .08 * q, lambda u: 1 - (1 - u) ** 2 * (.7 + .3 * math.cos(u * 22)))
            a.ir('lex', t + .12, .6, (q - .5) * .5).ir('rz', t, .3, 2 * math.pi * round(a.rz / (2 * math.pi)) + (q - .5) * .2).ir('ry', t, .2, 0.0)
            a.ir('brillo', t + .1, .5, .25).ir('tinte', t + .1, .5, .12 if grande else .5)
            if a.pint > .5:
                a.c0 = (*(np.array(a.c1[:3]) * .45 + .05), 1.0)
                a.ir('pint', t + .1, .5, 0.0)

    # ---- un cuadro del mundo
    def avanzar(self, e):
        t, dt, modo, k = e['t'], e['dt'], e['modo'], e['k']
        self.t, self.voz, self.asp = t, e['voz'], self.m.W / self.m.H
        self._palabras(e)
        if modo != self.modo or (modo == 'trabaja' and e['clic'] < self.clic_a):
            if modo == 'reposo' or (modo == 'trabaja' and (self.modo != 'reposo' or self.k >= 0)):
                self.reiniciar()
            self.modo = modo
            if modo == 'trabaja':
                while self.faltan:
                    self._glifo(self.faltan.pop(0))
                self.t0 = t
                self._empezar(t)
            elif modo == 'final':                              # (primero cae el 100 %; luego saltan todas)
                self.acaba = t + .50
                if self.U is None:
                    self._final(t)
            elif modo == 'error':
                self._error(t, e['pct'])
        self.clic_a = e['clic']
        if modo == 'reposo':
            self._go(e)
        elif modo == 'trabaja':
            if e['clic'] > .28 and k != self.k:
                if self.k >= 0 or k > 0:
                    self.t0 = t
                    self._paso(k, t)
                self.k = k
            if self.k >= 0:
                (self._lluvia, self._nada, self._ia, self._diseno, self._sonido, self._pista)[self.k](t)
            self._cifras(t, e['pct'])
        elif modo == 'final':
            if self.final is None:
                self._cifras(t, e['pct'])
                if t >= self.acaba:
                    self._final(t)
            else:
                self._remate(t)
        elif self.U is not None and e['pct'] // 10 == self.visto // 10:
            self.U.ch = str(e['pct'] % 10)
        if getattr(self, 'colocar_en', None) and t >= self.colocar_en:
            self.colocar_en = None
            self._sitio()
        sopla = 1.0 if modo == 'trabaja' and self.k == 1 else 0.0
        self.viento += (sopla - self.viento) * min(1.0, dt * (9 if self.k == 1 else 4))
        if self.k > 1 and self.cuerpos:
            self.viento = max(self.viento, .8)
        self._fisica(t, dt)
        aire = self.viento * (self.k == 1) * (.05 + .13 * e['voz'])
        vivos = []
        for a in self.actores:
            if a.muere is not None and t >= a.muere:
                if a in self.cuerpos:
                    self.cuerpos.remove(a)
                continue
            vivos.append(a)
            if a.nace is None or t >= a.nace:
                a.mover(t)
                if self.U is not None and modo == 'trabaja' and a in (self.U, self.D, self.P, self.C):
                    a.lex = aire
        self.actores = vivos
        self._gelatina(dt)

    def _nada(self, t):
        if not self.pal:
            self._lluvia(t)

    def _gelatina(self, dt):
        """El estirón y la inclinación, de los golpes y los arranques."""
        if dt <= 0:
            return
        n = max(1, min(12, math.ceil(dt * 240)))
        h, w, wl = dt / n, 2 * math.pi * 3.7, 2 * math.pi * 3.0
        for a in self.actores:
            if a.nace is not None and self.t < a.nace:
                continue
            if a.meta is not None and not any(q[0] == 'x' for q in a.tw):
                wx = 2 * math.pi * a.frec
                for _ in range(n):
                    a.vx += (wx * wx * (a.meta - a.x) - .88 * wx * a.vx) * h
                    a.x += a.vx * h
            else:
                a.vx = 0.0
            if a.ant is None or a.edad == 0:
                a.ant = (a.x, a.y, 0.0, 0.0)
            vx, vy = (a.x - a.ant[0]) / dt, (a.y - a.ant[1]) / dt
            dx, dy = (vx - a.ant[2], vy - a.ant[3]) if a.edad > 1 else (0.0, 0.0)
            a.ant = (a.x, a.y, vx, vy)
            a.edad += 1
            es = .55 / math.sqrt(max(a.esc, .05)) * a.blando
            a.vsq -= 2.5 * es * max(-60 * dt, min(10.0, dy))
            a.vle -= 1.1 * min(es * 2, 1) * max(-3.0, min(3.0, dx))
            for _ in range(n):
                a.vsq += (-w * w * a.sq - .46 * w * a.vsq) * h
                a.sq += a.vsq * h
                if a.sq < -.46:
                    a.sq, a.vsq = -.46, abs(a.vsq) * .55
                a.vle += (-wl * wl * a.le - .5 * wl * a.vle) * h
                a.le += a.vle * h
            a.sq, a.le = min(a.sq, .45), max(-.5, min(.5, a.le))

    def _matrices(self, vis):
        """(n, 3, 4): base en el suelo, inclinación desde la base, estirón que conserva el volumen y giro sobre el centro."""
        q = np.array([(a.x, a.y, a.z, a.esc, a.rx, a.ry, a.rz, max(.2, min(1.7, 1 + a.sq + a.sqx)), max(.03, a.plano), a.le + a.lex, -self.caja[a.ch][2], getattr(a, 'largo', 1.0)) for a in vis])
        x, y, z, e, rx, ry, rz, sq, pl, le, me, la = q.T
        an, sy = np.minimum(sq ** -.5 * pl ** -.10, 1.38), sq * pl
        cx, sx, cy, s_, cz, sz, cl, sl = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz), np.cos(le), -np.sin(le)
        r1 = np.stack([sx * s_, cx, -sx * cy])
        r0, r2 = np.stack([cy, 0 * cy, s_]), np.stack([-cx * s_, sx, cx * cy])
        f0, f1, f2 = (cz * r0 - sz * r1) * an * e, (sz * r0 + cz * r1) * sy * e, r2 * an * e
        f0[0] *= la
        b = sy * e * me
        m = np.empty((len(vis), 3, 4))
        m[:, 0, :3], m[:, 1, :3], m[:, 2, :3] = (cl * f0 - sl * f1).T, (sl * f0 + cl * f1).T, f2.T
        m[:, 0, 3], m[:, 1, 3], m[:, 2, 3] = x - sl * b, y + cl * b, z
        return m

    # ---- cámara y luz
    def _camara(self, e):
        t, modo = e['t'], e['modo']
        # (cuánto se ve, a qué altura se mira, desde dónde): el escenario queda entre los botones de arriba y los de abajo
        meta = (1.00, .43, 2.35) if modo == 'reposo' else (.96, .30, 2.80) if self.final is None else (.98, .40, 2.45) if self.buenas else (.98, .62, 2.60)
        if self.cam is None:
            self.cam = list(meta)
        q = min(1.0, e['dt'] * (6 if self.final is None else 3.2))
        self.cam = [a + (b - a) * q for a, b in zip(self.cam, meta)]
        tem = 0.0
        self.sacudidas = [s for s in self.sacudidas if t - s[0] < 1.0]
        for t0, a in self.sacudidas:
            tem += a * golpe(t - t0, 8, 9)
        ab, mi, al = self.cam
        ab *= max(1.0, 1.52 / self.asp) + .015 * math.exp(-max(0, e['clic']) * 6) * (e['clic'] >= 0)
        self.borde = ab * .90 * self.asp                       # hasta dónde se ve en el plano de las letras
        return (.22 * math.sin(t * .5) * e['trab'] + .10 * math.sin(t * .37), al, 5.9), (0, mi + tem, 0), ab

    def _luces(self, n):
        """Una ventana grande y un cielo suave, repartidos entre las pasadas: sombras blandas y de contacto."""
        if self.luces_n == n:
            return self.luces
        o, eje = [], np.array([0, .86, .51])
        d = np.array([-.52, .95, .62]) / np.linalg.norm([-.52, .95, .62])
        lx = np.cross((0, 1, 0), d)
        lx /= np.linalg.norm(lx)
        ly, ex, ey = np.cross(d, lx), np.array([1.0, 0, 0]), np.cross(eje, [1.0, 0, 0])
        for s in range(n):
            a, b = M.en_disco(M.halton(s + 1, 2), M.halton(s + 1, 3))
            d0 = d + (lx * a + ly * b) * .17
            a, b = M.en_disco(M.halton(s + 1, 5), M.halton(s + 1, 7))
            d1 = ex * a * .97 + ey * b * .97 + eje * math.sqrt(1 - .94 * (a * a + b * b))
            d0, d1 = d0 / np.linalg.norm(d0), d1 / np.linalg.norm(d1)
            o.append((d0, d1, [M.orto(2.5, 1.75, -4, 5) @ M.mirar(np.array([0, .55, .1]) + v, (0, .55, .1), (0, 1, 0) if abs(v[1]) < .97 else (0, 0, 1)) for v in (d0, d1)]))
        self.luces, self.luces_n = o, n
        return o

    # ---- la ventana
    def poner_foto(self, im):
        self.foto = None if im is None or im.isNull() else im
        if self.cara is not None:
            self.cara.destroy()
            self.cara = None

    def _cara(self):
        """Lo que se ve por la ventana: el vídeo del usuario (cuadrado, a la altura de la cara) o el logo."""
        if self.cara is None:
            im = QImage(640, 640, QImage.Format.Format_RGB32)
            im.fill(QColor('#FFF4E6'))
            p = QPainter(im)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            if self.foto is not None:
                w, h = self.foto.width(), self.foto.height()
                q = min(w, h)
                p.drawImage(QRectF(0, 0, 640, 640), self.foto, QRectF((w - q) / 2, max(0.0, min(h - q, h * .385 - q / 2)), q, q))
            else:
                g = QImage(str(self.rec / 'logo_cinecaptions.png')).scaled(330, 330, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                p.drawImage(QPointF(320 - g.width() / 2, 292 - g.height() / 2), g)
            p.end()
            self.cara = self.m.textura(im)
        return self.cara

    def _rotulo(self, hasta, luz):
        """Los subtítulos dentro de la ventana, cuando las palabras no se pueden inflar: hasta la palabra `hasta`, con `luz` encendida."""
        if self.cap_k != (self.vistas, hasta, luz):
            im = QImage(640, 640, QImage.Format.Format_ARGB32_Premultiplied)
            im.fill(0)
            q = QPainter(im)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            k = len(self.trazos)
            for i, c in enumerate(self.trazos[:hasta + 1]):
                q.save()
                q.translate(320, 452 + (i - (k - 1) / 2) * (112 if k < 3 else 84))
                q.strokePath(c, QPen(QColor('#1A1036'), min(22, c.boundingRect().height() * .32), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                q.fillPath(c, QColor('#FFD21F' if i == luz else 'white'))
                q.restore()
            q.end()
            if self.cap is not None:
                self.cap.destroy()
            self.cap, self.cap_k = self.m.textura(im), (self.vistas, hasta, luz)
        return self.cap

    def _subtitulos(self, v):
        """v = segundos desde que se abrió la ventana: entran de una en una y luego la voz las va encendiendo, en bucle con una pausa."""
        n = len(self.trazos)
        if self.buenas or not n or v <= 0:
            return self._rotulo(-1, -1)
        if v < n * .42 + 1.6:
            k = min(n - 1, int(v / .42))
            return self._rotulo(k, k)
        return self._rotulo(n - 1, min(n - 1, int(((v - n * .42 - 1.6) % (n * .42 + 1.8)) / .42)))

    # ---- dibujar
    def dibujar(self, e):
        self.asp = self.m.W / self.m.H
        ojo, mira, alto = self._camara(e)
        self.avanzar(e)
        g, L, t, cal = self.m.g, self.lienzo, e['t'], e['calidad']
        vis = [a for a in self.actores if a.nace is None or t >= a.nace][:NV]
        n = len(vis)
        MM = self._matrices(vis)
        U, E, C0, C1, C2, X = (np.zeros((NV * 6, 4), np.float32), *(np.zeros((NV, 4), np.float32) for _ in range(5)))
        for k, a in enumerate(vis):
            U[k * 6:k * 6 + 3] = MM[k] if a.M is None or a.edad < 2 else a.M
            U[k * 6 + 3:k * 6 + 6] = a.M = MM[k]
            if a.ri is not None:
                E[k] = 0, a.ri, max(a.ro, a.ri + .098), 1
            C0[k], C1[k], C2[k], X[k] = a.c0, a.c1, a.c2, (a.pint, k, a.tinte, a.brillo)
        pas = round(5 + 8 * max(0.0, cal - .35) / .65)
        estela = min(1.0, OBTURADOR / max(e['dt'], 1e-3))
        L.empezar(1.0 if cal > .55 else .8)
        w, h = L.tam
        lado = 1024 if cal > .7 else 640
        if self.som is None or self.som_t != lado:
            self.som, self.som_t = L.fbo(lado * 2, lado, 0x822E, True, False), lado
        vista = M.mirar(ojo, mira)
        dist = math.dist(ojo, mira)
        u = t - self.onda_t
        ps, pl, pc = self.ps, self.pl, self.pc
        for q in (ps, pl):
            q.usar()
            q.v('uM', U)
            q.v('uE', E)
        for nom, v in (('uC0', C0), ('uC1', C1), ('uC2', C2), ('uX', X)):
            pl.v(nom, v)
        self.ondas = [a for a in self.ondas if t - a[0] < .55][-4:]
        aros = np.zeros((4, 4), np.float32)
        for k, (t0, x, z) in enumerate(self.ondas):
            if t > t0:
                aros[k] = x, z, .25 + 3.6 * (t - t0), .75 * (1 - (t - t0) / .55) ** 1.5
        for q in (pl, pc):
            q.usar()
            q.f('uOjo', *ojo)
            q.f('uFA', *self.fa)
            q.f('uFB', *self.fb)
            q.f('uOnda', *self.onda_o, 99 if u > 1.2 else 15 * max(u, 0) ** 1.12)
            q.f('uBlando', 1.0 + 1.1 * (13 - pas) / 8)
            q.i('uSom', 0)
        pc.v('uAros', aros)
        dib = [(k, *self.donde[a.ch]) for k, a in enumerate(vis)]
        ls, ll = ps._l('uI'), pl._l('uI')
        cara = None
        if self.ventana and t >= self.ventana[1] and self.ventana[0] in vis:
            o, t2 = self.ventana
            cara, io, pv, v = self._cara(), vis.index(o), self.pv, t - t2 - .45
            cap = self._subtitulos(v)
            pv.usar()
            pv.v('uM', U)
            pv.v('uE', E)
            pv.f('uT', t % 6283.185)
            pv.f('uR', E[io][1] * 1.10)
            pv.f('uLuz', .5 * math.exp(-(t - t2) * 17))
            pv.f('uPop', 0.0 if self.buenas or v <= 0 else max(.01, .3 + .7 * muelle(v, 3.0, 7.5)))
            pv.i('uI', io)
        for s, (d0, d1, LL) in enumerate(self._luces(pas)):
            lap = 1 - estela * (s + .5) / pas
            # sombras: las dos luces, en las dos mitades del mismo mapa
            self.som.bind()
            g.glDisable(M.MEZCLA)
            g.glEnable(M.PROFUNDIDAD)
            g.glViewport(0, 0, lado * 2, lado)
            L.limpiar(9.0)
            ps.usar()
            ps.f('uLap', lap)
            for k in (0, 1):
                g.glViewport(k * lado, 0, lado, lado)
                ps.m('uPV', LL[k])
                self._letras(dib, ls)
            jx, jy = (M.halton(s + 1, 2) - .5) * 2 / w, (M.halton(s + 1, 3) - .5) * 2 / h
            ax, ay = M.en_disco(M.halton(s + 1, 11), M.halton(s + 1, 13))
            ax, ay = ax * .035, ay * .035
            v2 = vista.copy()
            v2[0, 3] -= ax
            v2[1, 3] -= ay
            PV = M.lente(alto / dist, self.asp, .5, 30, jx, jy, -ax / dist, -ay / dist) @ v2
            L.pasada()
            g.glEnable(M.PROFUNDIDAD)
            for q in (pc, pl):
                q.usar()
                q.tex('uSom', 0, self.som.texture())
                q.m('uPV', PV)
                q.m('uL0', LL[0])
                q.m('uL1', LL[1])
                q.f('uD0', *d0)
                q.f('uD1', *d1)
                q.f('uGiroT', s * 17.3, s * 5.1)
                if q is pc:
                    self.suelo.dibujar()
                else:
                    q.f('uLap', lap)
                    self._letras(dib, ll)
            if cara is not None:
                pv.usar()
                pv.tex('uCara', 0, cara.textureId())
                pv.tex('uCap', 1, cap.textureId())
                pv.m('uPV', PV)
                pv.f('uLap', lap)
                self.disco.dibujar()
            L.sumar(1 / pas)
        L.volver()
        self.pz.usar()
        self.pz.tex('uA', 0, L.media)
        L.lleno()

    def _letras(self, dib, loc):
        g, puesta = self.m.g, -1
        for k, malla, ini, n in dib:
            if malla != puesta:
                self.mallas[malla].vao.bind()
                puesta = malla
            g.glUniform1i(loc, k)
            g.glDrawArrays(M.TRIANGULOS, ini, n)


# ---------------------------------------------------------------- contrato
def iniciar(motor):
    motor.fabrica = Mundo(motor)


def reiniciar():
    for x in list(_vivos):
        x.reiniciar()


def foto(motor, im):
    motor.fabrica.poner_foto(im)


def dibujar_gl(motor, e):
    motor.fabrica.dibujar(e)


def pintar(p, W, H, e):
    """El soplido de la voz: trazos de viento, como en un tebeo."""
    if e['modo'] != 'trabaja' or e['k'] != 1:
        return
    for j, (y, l, r) in enumerate(((690, 560, 46), (800, 720, 60), (600, 480, 38), (750, 520, 44))):
        u = ((e['paso_t'] - .02 - j * .29) % 1.45) / .52
        if not 0 < u < 1 or e['paso_t'] < .02 + j * .29:
            continue
        x = -300 + (W + 700) * u
        c = QPainterPath(QPointF(x - l, y + 14))
        c.cubicTo(x - l * .6, y - 26, x - l * .3, y + 26, x, y)
        c.arcTo(QRectF(x - r, y - 2 * r, 2 * r, 2 * r), -90, 250 * min(1, u * 2.2))
        p.setPen(QPen(QColor(255, 250, 240, 235), 22 * math.sin(math.pi * u) ** .6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(c)
