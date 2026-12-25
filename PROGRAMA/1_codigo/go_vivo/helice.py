# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/helice.py — v6.14: animación del GO «Hélice de cine»: el vídeo del usuario en dos tiras de película alrededor de la lámpara de un proyector.
"""
Dos tiras de película (mallas de `mallas.py`) enrolladas como ADN alrededor de un disco de luz, que es el botón y la cuenta atrás. La forma de la tira cambia con
cada paso (FORMAS) y se funde de una a otra girando alrededor del disco, nunca por delante del número. Los fotogramas salen de la foto del usuario con varios
encuadres; al cruzar la «puerta» reciben su subtítulo. Nada depende del reloj: la película corre por integración y cada paso puede durar lo que haga falta.
"""
import math
import weakref

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPen

from go_vivo import mallas as M
from go_vivo.mallas import cruz, golpe, muelle, norm, sua

NOMBRE = 'Hélice de cine'
CLARO = False
BRILLO, UMBRAL, VINETA, GRANO = 0.34, 1.25, 0.45, 0.03
D = 2.1                                    # distancia de la cámara: ahí la pantalla mide 1 de alto
ANCHO, LARGO = 0.27, 0.27 * 1.37           # ancho de la película y paso de un fotograma
RADIO = 0.29                               # el disco
MU, TROZOS = 230, 4                        # muestras a lo largo de cada tira · divisiones a lo ancho
OBTURADOR = 0.0055                         # segundos de estela en cada cuadro
HEROE, H_FIN, Y_FIN = 0, 0.735, 0.028      # el fotograma que acaba grande, su alto y su centro (entre los botones de arriba y los de abajo)
PUERTA = (-0.55, 0.55)
VER_100 = 0.18                             # al acabar, este rato se ve el 100 % antes del remate

FRAG = 'vec3 escena(vec2 uv){ return vec3(0.); }'          # (lo dibuja todo dibujar_gl)


def zona_go(W, H):
    return W / 2, H / 2, RADIO * H


# ---------------------------------------------------------------- GLSL
CINTA_V = '''#version 330 core
layout(location=0) in vec4 a0; layout(location=1) in vec3 n0; layout(location=2) in vec3 w0; layout(location=3) in vec3 q0;
layout(location=4) in vec4 a1; layout(location=5) in vec3 n1; layout(location=6) in vec3 w1; layout(location=7) in vec3 q1;
uniform mat4 uPV; uniform float uLap,uA; out vec3 vP; out vec3 vN; out vec2 vS;
void main(){ float v=float(gl_VertexID/2)/__K__.*2.-1.; bool b=(gl_VertexID&1)==1; vec4 a=b?a1:a0; vec3 n=b?n1:n0,w=b?w1:w0,q=b?q1:q0;
 float c=.055*uA; vec3 p=mix(q,a.xyz,uLap)+w*v*uA*.5-n*v*v*c; vP=p; vN=n+w*v*4.*c/uA; vS=vec2(a.w,v); gl_Position=uPV*vec4(p,1.); }'''.replace('__K__', str(TROZOS))
PLATO = '''
const vec3 CALIDA=vec3(1.,.70,.36);
float caja(vec2 p,vec2 b,float r){vec2 d=abs(p)-b+r;return length(max(d,0.))+min(max(d.x,d.y),0.)-r;}
vec3 plato(vec3 r){ vec3 c=vec3(.012,.009,.007);
 c+=vec3(1.,.72,.42)*2.6*smoothstep(.12,.0,caja(vec2(r.x-.55,r.y-.62),vec2(.42,.13),.05))*step(-.4,r.z);
 c+=vec3(.42,.62,1.)*.75*smoothstep(.08,.0,abs(r.x+.72))*smoothstep(.7,.2,abs(r.y));
 c+=vec3(1.,.5,.2)*.5*smoothstep(-.35,-1.,r.y); return c; }
'''
CINTA_F = '''#version 330 core
in vec3 vP; in vec3 vN; in vec2 vS; out vec4 o;
uniform sampler2D uAtlas; uniform vec3 uOjo; uniform float uOff,uPuerta,uTira,uLamp,uCalor,uL,uA,uRecorrido,uOnda,uDentro,uFuera,uFrente,uIA; uniform vec4 uCaras[8]; ''' + PLATO + '''
float h(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
void main(){
 float s=(vS.x-uOff)/uL, fr=floor(s), f=s-fr, av=abs(vS.y); float hw=uA*.5;
 vec2 q=vec2((av-.872)*hw,(fract(f*6.)-.5)/6.*uL); if(caja(q,vec2(.0098,.0128),.0042)<0.) discard;
 vec3 V=normalize(uOjo-vP), N=normalize(vN); if(dot(N,V)<0.) N=-N;
 vec3 l=-vP; float d2=dot(l,l); l/=sqrt(d2); float lad=dot(N,l), I=uLamp*.62/(.10+d2);
 float tr=pow(max(-lad,0.),.6), rf=pow(max(lad,0.),.8);
 vec3 lc=normalize(vec3(.95,1.05,-.9)-vP); float lc1=dot(N,lc); float con=max(-lc1,0.)*.55+max(lc1,0.)*.35;
 vec3 luz=vec3(1.,.83,.62)*I*(tr*1.05+rf*.62)+vec3(1.,.72,.42)*con*uCalor+vec3(.075,.10,.16)*(.25+.75*uCalor);
 float cen=(fr+.5)*uL+uOff-uPuerta;                                         // cuánto hace que este fotograma cruzó la puerta
 float hecho=step(0.,cen)*step(cen,uRecorrido), destello=hecho*exp(-cen/uL*1.9);
 float k=mod(fr+uTira*3.,8.); vec2 t=vec2(vS.y/.72*.5+.5,(f-.5)*uL/(.72*uA*16./9.)+.5);
 float fila=mix(uFuera,uDentro,step(abs(vS.x),uOnda))*hecho;
 vec2 at=vec2((k+clamp(t.x,.005,.995))/8.,(clamp(t.y,.005,.995)+3.-fila)/4.);
 vec2 c0=vec2(vS.y/.72*.5/8.,s*uL/(.72*uA*16./9.)/4.); vec3 im=pow(textureGrad(uAtlas,at,dFdx(c0),dFdy(c0)).rgb,vec3(2.1));
 float m=smoothstep(.09,-.09,caja((t-.5)*vec2(9.,16.),vec2(4.5,8.),.5));
 if(uIA>.01){ vec4 ca=uCaras[int(k+.5)]; vec2 w=(t-ca.xy)*vec2(9.,16.); float an=ca.z*16.*(1.+1.2*(1.-uIA)); float dq=caja(w,vec2(an*.8,an),.35); float esq=step(an*.42,min(abs(w.x)*1.25,abs(w.y))); im+=vec3(1.,.93,.75)*2.2*smoothstep(.16,.07,abs(dq))*esq*uIA; }
 im+=vec3(1.,.75,.35)*1.6*exp(-abs(abs(vS.x)-uOnda)*16.)*uFrente;
 float w=fract(s*2.)*2.; float cod=step(.949,av)*step(av,.981)*step(.2,w)*step(w,.2+.5*h(mod(floor(s*2.),64.)+7.))*step(.35,h(mod(floor(s*26.),512.)+3.));
 vec3 base=vec3(.0085,.0042,.0026)+vec3(1.,.36,.04)*cod*.42;
 vec3 c=mix(base,im*1.25,m)*luz; c+=mix(base*.5,im,m)*vec3(1.,.80,.52)*destello*2.4+vec3(1.,.66,.3)*destello*m*.22;
 vec3 R=reflect(-V,N); float F=.035+.9*pow(1.-max(dot(N,V),0.),4.5);
 c+=plato(R)*F*(1.-.35*m)*1.5*(.3+.7*uCalor); c+=CALIDA*pow(max(dot(R,l),0.),70.)*I*.35; c+=CALIDA*smoothstep(.965,1.,av)*(.05*uCalor+.15*I);
 o=vec4(c,0.); }'''
DISCO_V = '''#version 330 core
layout(location=0) in vec3 p; layout(location=1) in vec3 n; uniform mat4 uPV; uniform vec4 uPos; uniform vec3 uGiro; out vec3 vP; out vec3 vN; out vec2 vL;
void main(){ float a=uGiro.x,b=uGiro.y; mat3 X=mat3(1,0,0,0,cos(a),sin(a),0,-sin(a),cos(a)), Y=mat3(cos(b),0,-sin(b),0,1,0,sin(b),0,cos(b)); mat3 G=Y*X;
 vL=p.xy; vP=G*(p*uPos.w)+uPos.xyz; vN=G*n; gl_Position=uPV*vec4(vP,1.); }'''
DISCO_F = '''#version 330 core
in vec2 vL; out vec4 o; uniform sampler2D uTxt; uniform vec4 uCifras; uniform float uT,uI,uBarre,uGolpe,uSin,uRojo;
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float ruido(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
// el rótulo: fichas de un atlas de 12 (0-9, %, y la 11 es GO, que ocupa la fila de arriba)
float ficha(vec2 p,float n,float lod){ if(abs(p.x)>.5||abs(p.y)>.5||n<0.) return 0.; vec2 t=vec2((n+.5+p.x)/11.,(p.y+.5)*.5); return textureLod(uTxt,t,lod).a; }
float rotulo(vec2 e,float lod){ if(uCifras.w<0.){ vec2 p=e/vec2(6.67,1.333); if(abs(p.x)>.5||abs(p.y)>.5) return 0.; return textureLod(uTxt,vec2((p.x+.5)*8./11.,.5+(p.y+.5)*.5),lod).a; }
 float n=uCifras.w, a=n>2.5?.80:1.02, w=a*.475; float x0=-(n*w+a*.44*.70)*.5+w*.5; float r=0.;
 for(int i=0;i<3;i++){ if(float(i)<n) r=max(r,ficha((e-vec2(x0+float(i)*w,0.))/vec2(a*.625,a),uCifras[i],lod)); }
 return max(r,ficha((e-vec2(x0+n*w-w*.5+a*.185,a*.21))/(a*.44*vec2(.625*1.5,1.5)),10.,lod)); }
void main(){ float r=length(vL); if(r>1.) discard; float cu=mod(floor(uT*18.),977.); vec2 e=vL+(vec2(h21(vec2(cu,1.)),h21(vec2(cu,2.)))-.5)*.006*(1.-uRojo); float re=length(e);
 vec3 c=mix(vec3(1.,.90,.70),vec3(1.,.60,.24),smoothstep(.15,1.05,r)); float lu=1.45*(1.-.50*r*r);
 float a=atan(e.x,e.y); a=a<0.?a+6.28318:a; float b=uBarre*6.28318; lu*=mix(1.,.60,smoothstep(b+.006,b-.006,a)*(1.-uRojo)); lu+=.5*exp(-abs(a-b)*re*42.)*step(.02,re)*(1.-uRojo);
 float g=max(smoothstep(.011,.004,abs(re-.86)),smoothstep(.011,.004,abs(re-.76))); g=max(g,max(smoothstep(.0075,.002,abs(e.x)),smoothstep(.0075,.002,abs(e.y))));
 g=max(g,smoothstep(.012,.006,abs(fract(a/6.28318*60.)-.5)*re*.105)*step(.88,re)*step(re,.94));
 float tx=rotulo(e,0.)*(1.-uSin), al=rotulo(e,4.5)*(1.-uSin); lu*=1.-.78*g*(1.-smoothstep(.0,.35,al));
 float ray=smoothstep(.0016,.0,abs(e.x-(h21(vec2(floor(cu/3.),5.))-.5)*1.5+.01*sin(e.y*4.+cu)))*step(.55,h21(vec2(floor(cu/3.),9.))); lu*=1.-.35*ray*(1.-uRojo);
 lu*=1.-.45*smoothstep(.86,.90,ruido(e*30.+cu*7.))*step(.55,h21(vec2(cu,4.)))*(1.-uRojo); lu*=.95+.08*h21(vec2(cu,3.))*(1.-uRojo);
 c=mix(c,vec3(1.,.16,.04),uRojo*.85); c*=lu*uI; c+=vec3(1.,.8,.5)*uGolpe*1.4*(1.-r*.5);
 c=mix(c,vec3(.016,.009,.006),tx); c+=vec3(1.,.45,.12)*(1.-tx)*al*.10*(1.-uRojo); c*=mix(1.,.55,smoothstep(.93,1.,r)); o=vec4(c,(1.-tx)*uI*.8); }'''
ARO_F = '''#version 330 core
in vec3 vP; in vec3 vN; in vec2 vL; out vec4 o; uniform vec3 uOjo; uniform float uI,uProg,uArco; ''' + PLATO + '''
void main(){ vec3 V=normalize(uOjo-vP),N=normalize(vN),R=reflect(-V,N); vec3 c=plato(R)*(.16+.65*pow(1.-max(dot(N,V),0.),4.))*vec3(1.,.86,.68)*min(1.,.25+uI)+vec3(.012,.009,.007);
 float rr=length(vL); c+=CALIDA*max(dot(N,-normalize(vec3(vL,1e-4))),0.)*uI*.65+vec3(1.,.86,.66)*.20*smoothstep(.0045,.0015,abs(rr-1.052))*uI;
 float a=atan(vL.x,vL.y)/6.28318; a=a<0.?a+1.:a; float en=smoothstep(uProg+.002,uProg-.002,a)*uArco; c=mix(c,vec3(1.,.33,.04)*1.5,en*smoothstep(.024,.012,abs(rr-1.040))*step(.1,N.z)); o=vec4(c,0.); }'''
HEROE_V = '''#version 330 core
uniform mat4 uPV; uniform vec4 uPos,uCaja; uniform vec2 uGiro; uniform float uCurva; out vec2 vU; out vec3 vP; out vec3 vN;
void main(){ vec2 k=vec2(float(gl_VertexID&1),float(gl_VertexID/2)/16.)*2.-1.; vU=k; vec2 p=uCaja.xy+k*uCaja.zw; vec3 q=vec3(p.x*.28125,p.y*.5,0.)*uPos.w; q.z-=uCurva*p.y*p.y*uPos.w*.3; vec3 n=normalize(vec3(0.,uCurva*p.y*1.2,1.));
 float a=uGiro.x,b=uGiro.y; mat3 G=mat3(cos(b),0,-sin(b),0,1,0,sin(b),0,cos(b))*mat3(1,0,0,0,cos(a),sin(a),0,-sin(a),cos(a)); vP=G*q+uPos.xyz; vN=G*n; gl_Position=uPV*vec4(vP,1.); }'''
HEROE_F = '''#version 330 core
in vec2 vU; in vec3 vP; in vec3 vN; out vec4 o; uniform sampler2D uCara; uniform vec3 uOjo; uniform float uT,uDest,uRed,uZoom; uniform vec2 uMarcha; ''' + PLATO + '''
void main(){ vec2 q=vU*vec2(.5625,1.); float d=caja(q,vec2(.5625,1.),mix(.02,.085,uRed)); if(d>0.) discard;
 vec2 t=vU*.5/uZoom+.5+vec2(.006*sin(uT*1.7),.004*sin(uT*2.3)); vec3 c=pow(texture(uCara,t).rgb,vec3(2.1))*1.12; c*=1.-.45*smoothstep(-.25,-1.,vU.y);
 vec2 b=vU-vec2(0.,-.90); float ba=smoothstep(.0042,.0,caja(b*vec2(.5625,1.),vec2(.45,.0065),.0065)); c=mix(c,mix(vec3(.55),vec3(1.,.58,.05),step(b.x,uMarcha.x*1.6-.8)),ba*uMarcha.y);
 vec3 V=normalize(uOjo-vP),N=normalize(vN),R=reflect(-V,N); c+=plato(R)*(.03+.5*pow(1.-max(dot(N,V),0.),4.))+vec3(1.,.8,.5)*uDest;
 c=mix(c,vec3(1.,.74,.42)*1.15,smoothstep(-.022,-.006,d)*uRed); o=vec4(c,0.); }'''
PALABRA_F = '''#version 330 core
in vec2 vU; out vec4 o; uniform sampler2D uTxt; uniform float uLuz,uAlfa; void main(){ vec4 k=texture(uTxt,vec2(vU.x*.5+.5,(vU.y*.5+.5)*.5+.5*uLuz)); vec3 c=pow(k.rgb/max(k.a,.001),vec3(2.1))*1.2; o=vec4(c*k.a,k.a)*uAlfa; }'''
FONDO_F = '''#version 330 core
in vec2 vUv; out vec4 o; uniform float uT,uCalor,uAsp; uniform vec2 uCam;
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){ vec2 uv=(vUv-.5)*vec2(uAsp,1.); vec3 c=mix(vec3(.020,.011,.007),vec3(.0035,.0032,.0045),smoothstep(.0,1.05,length(uv-vec2(.25,.12)))); c*=.25+.45*uCalor+.3*uCalor*uCalor;
 for(int i=0;i<11;i++){ float k=float(i); vec2 p=vec2(h21(vec2(k,1.))*2.-1.,h21(vec2(k,2.))-.5)*vec2(.95,.98)+uCam*(.3+.2*h21(vec2(k,5.))); float R=.018+.030*h21(vec2(k,3.)); float d=length(uv-p);
  c+=mix(vec3(1.,.46,.14),vec3(1.,.74,.45),h21(vec2(k,4.)))*smoothstep(R,R*.86,d)*(.55+.6*smoothstep(R*.55,R,d))*.055*(.75+.25*sin(uT*.9+k*2.))*min(1.,uCalor*1.6); }
 o=vec4(c,0.); }'''
COMPONER_F = '''#version 330 core
in vec2 vUv; out vec4 o; uniform sampler2D uA; uniform vec2 uRes; uniform vec3 uLampPos,uAros[5]; uniform float uT,uHaz,uCalor,uRayos;
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float ruido(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*ruido(p);p=mat2(.825,.565,-.565,.825)*p*2.03;a*=.5;}return s;}
void main(){ vec2 uv=(vUv-.5)*vec2(uRes.x/uRes.y,1.); vec3 c=texture(uA,vUv).rgb; vec2 d=uv-uLampPos.xy; float r=length(d);
 // el haz: se marcha hacia la lámpara y se cuenta cuánta se ve (la película hace las sombras)
 float s=0.,j=h21(vUv*uRes+mod(uT*37.,91.)); for(float i=0.;i<uRayos;i++){ vec2 q=uLampPos.xy+d*(1.-(i+j)/uRayos*.92); s+=texture(uA,q*vec2(uRes.y/uRes.x,1.)+.5).a; } s/=uRayos;
 vec2 de=vec2(sin(uT*.043),cos(uT*.031))*2.; float humo=.55+.75*fbm(uv*2.3+de); c+=vec3(1.,.50,.18)*s*humo*uHaz*.40*smoothstep(uLampPos.z*.9,uLampPos.z*1.25,r)/(1.+r*2.2);
 vec2 b=uv-vec2(.98,.62); float a=atan(b.y,b.x); c+=vec3(1.,.62,.30)*.085*uCalor*smoothstep(.62,.0,abs(a+2.45))*(.45+.55*fbm(vec2(a*9.,de.x*1.5)))*exp(-length(b)*.75)*(.6+.8*humo-.4);
 for(int i=0;i<5;i++) if(uAros[i].z>.003) c+=vec3(1.,.76,.44)*uAros[i].z*smoothstep(uAros[i].y,.0,abs(r-uAros[i].x));
 o=vec4(max(c,0.),1.); }'''


# ---------------------------------------------------------------- formas de la tira: cada una da centros y normales de las MU muestras
TH = np.linspace(-1, 1, MU)
C = MU // 2


def helice(j, giro=.42, R=.45, media=.98, vueltas=2.1, incl=24, onda=None):
    """Doble hélice de eje horizontal inclinado. media: lo que ocupa media vuelta."""
    th = TH * vueltas * math.pi
    x = th / math.pi * media
    r = R if onda is None else R * onda(x)
    f, t = -th + j * math.pi + giro, math.radians(incl)
    c, s, cf, sf = math.cos(t), math.sin(t), np.cos(f), np.sin(f)
    N = np.stack([-s * cf, c * cf, sf], -1)
    return np.stack([x * c - r * s * cf, x * s + r * c * cf, r * sf], -1), N


def reposo(e, s, j):
    return helice(j, giro=.10 * math.sin(e['t'] * .8))


def tensa(e, s, j):
    return helice(j, giro=.25, R=.36, media=1.34, vueltas=1.55, incl=20)


def voz(e, s, j):
    t, a = e['t'], .07 + .26 * e['voz']
    return helice(j, giro=.05 + .08 * math.sin(t * 3), R=.455, media=1.02, onda=lambda x: 1 + a * np.maximum(np.sin(np.abs(x) * 11 - t * 15), -.35) * (.35 + np.minimum(np.abs(x) * 1.3, 1)))


def espiral(e, s, j):
    th = TH * 2.25 * math.pi
    f, r = th + j * math.pi + (e['t'] * .55) % (2 * math.pi), .50 * np.exp(.26 * th / math.pi)
    c, q = np.cos(f), np.sin(f)
    return np.stack([c * r, q * r, .24 * th / math.pi - .10], -1), np.stack([-.622 * c, -.622 * q, np.full(MU, .783)], -1)


def columnas(e, s, j):
    th = TH * 2.7 * math.pi
    f = -th + j * math.pi + .10 * math.sin(e['t'] * 1.1)
    c, q = np.cos(f), np.sin(f)
    return np.stack([th / math.pi * .30 + .36 * np.tanh(th * 1.2), .41 * c, .40 * q], -1), np.stack([0 * f, c, q], -1)


def rosa(e, s, j):
    g, th = s.latido, (TH + 1) * 1.55 * math.pi
    f = th + j * math.pi - (e['t'] * .8) % (2 * math.pi)
    c, q, r = np.cos(f), np.sin(f), .415 + .118 * th / math.pi * (1 + .28 * g)
    n = norm(np.stack([-(.40 - .25 * g) * c, -(.40 - .25 * g) * q, np.full(MU, .9)], -1))
    return np.stack([c * r, q * r, .20 - .16 * th / math.pi + .10 * g * np.cos(th)], -1), n


def rieles(e, s, j):
    y, k = TH * 1.6, 1 if j else -1
    return np.stack([k * (.55 + .09 * y) + .012 * np.sin(y * 9 - (e['t'] * 40) % (2 * math.pi)), y, .42 - .60 * y * y], -1), norm(np.stack([np.full(MU, -k * .28), .7 * y, np.ones(MU)], -1))


def suelta(e, s, j):
    """Se desenrolla hacia la cámara: la primera tira pasa derecha por el centro, a un palmo de la lente."""
    return s.suelta if j == 0 else fondo(e, s, j)


def _suelta():
    y = TH * 2.6
    q, g, paso = np.maximum(np.abs(y) - .42, 0), np.sign(y), 5.2 / (MU - 1)
    a = np.minimum(q * 1.55, 2.5)
    Y, Z, k = np.cumsum(np.cos(a)) * paso, np.cumsum(-np.sin(a) * g) * paso, np.clip(q / 1.4, 0, 1)
    P = np.stack([.50 * g * k * k * (3 - 2 * k) + .30 * g * np.maximum(q - 1.0, 0), Y - Y[C] + Y_FIN, 1.13 + Z - Z[C]], -1)
    return P, norm(cruz(np.array([1.0, 0, 0]), norm(np.gradient(P, axis=0))))


def fondo(e, s, j):
    """El reposo del final: las tiras, detrás, en una hélice abierta y tranquila."""
    P, N = helice(j, giro=.30 + .10 * math.sin(e['t'] * .7), R=.44, media=1.02)
    return P * (1.12, 1, 1) + (0, 0, -.42), N


def floja(e, s, j):
    """Error: la película pierde la tensión y se descuelga."""
    P, N = helice(j, giro=.05 + .02 * math.sin(e['t'] * .5), R=.40, media=1.10, incl=6)
    P[:, 1] -= .10 + .16 * np.cos(P[:, 0] * 2.9 + j * 2.4) * np.minimum(np.abs(P[:, 0]) * 1.6, 1)
    return P, N


POR_PASO = (reposo, voz, espiral, columnas, rosa, rieles)
MARCHA = (6.2, 5.6, 3.6, 4.4, 4.8, 15.0)   # fotogramas por segundo en cada paso


def paso_a(x):
    """0 → 1 con salida rápida y un pelo de rebote."""
    return 0.0 if x <= 0 else 1.0 if x >= 1 else 1 - (1 - x) ** 3 + .10 * math.sin(math.pi * x) * math.sin(math.pi * x ** .7) * x


class Cambio:
    """El paso de una forma a otra, con la vuelta que da cada tira apuntada para no saltar a mitad."""

    def __init__(self, forma, t0, dura):
        self.forma, self.t0, self.dura, self.vuelta = forma, t0, dura, [None, None]

    def rodear(self, P, Q, w, j):
        """Mezcla girando alrededor de la lámpara (nunca por delante del número)."""
        a, b = np.unwrap(np.arctan2(P[:, 1], P[:, 0])), np.unwrap(np.arctan2(Q[:, 1], Q[:, 0]))
        d, v = b[C] - a[C], self.vuelta[j]
        d += round(((v or 0.0) - d) / (2 * math.pi)) * 2 * math.pi
        self.vuelta[j] = d
        g = a + (b - b[C] + a[C] + d - a) * w
        ra, rb = np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2), np.sqrt(Q[:, 0] ** 2 + Q[:, 1] ** 2)
        r = ra + (rb - ra) * w
        return np.stack([r * np.cos(g), r * np.sin(g), P[:, 2] + (Q[:, 2] - P[:, 2]) * w], -1)


# ---------------------------------------------------------------- la escena
_vivas = weakref.WeakSet()


class Escena:
    def __init__(self, motor):
        from sfx_rules import base_recursos
        self.m, self.rec = motor, base_recursos()
        self.lienzo = M.Lienzo(motor)
        P = M.Prog
        self.pc, self.pd, self.pa = P(motor, CINTA_V, CINTA_F, 'cinta'), P(motor, DISCO_V, DISCO_F, 'disco'), P(motor, DISCO_V, ARO_F, 'aro')
        self.ph, self.pw = P(motor, HEROE_V, HEROE_F, 'fotograma'), P(motor, HEROE_V, PALABRA_F, 'palabra')
        self.pf, self.pz = P(motor, M.LLENO_V, FONDO_F, 'fondo'), P(motor, M.LLENO_V, COMPONER_F, 'componer')
        # cada trozo de tira es una copia que lee la muestra i y la i+1 del mismo vector (centro, largo recorrido, normal, ancho y centro del cuadro anterior)
        self.tiras = [M.Malla(motor, [4, 3, 3, 3, 4, 3, 3, 3], por_copia=True, paso=13, desplazos=[0, 4, 7, 10, 13, 17, 20, 23]) for _ in range(2)]
        a = np.linspace(0, 2 * np.pi, 97)
        q = [((0, 0, 0, 0, 0, 1), (math.cos(a[i]), math.sin(a[i]), 0, 0, 0, 1), (math.cos(a[i + 1]), math.sin(a[i + 1]), 0, 0, 0, 1)) for i in range(96)]
        self.disco = M.Malla(motor, [3, 3]).poner(np.array(q).reshape(-1, 6), self.pd)
        A, B = np.meshgrid(np.linspace(0, 2 * np.pi, 145), np.linspace(0, 2 * np.pi, 21), indexing='ij')
        R, r = 1.035, .042
        self.aro = M.Malla(motor, [3, 3]).poner(M.triangulos(np.stack([(R + r * np.cos(B)) * np.cos(A), (R + r * np.cos(B)) * np.sin(A), r * 1.5 * np.sin(B), np.cos(B) * np.cos(A), np.cos(B) * np.sin(A), np.sin(B)], -1)), self.pa)
        self.numeros = motor.textura(self._numeros())
        self.suelta = _suelta()
        self.foto, self.atlas, self.cara, self.palabras, self.rot, self.logo = None, None, None, None, [], QImage(str(self.rec / 'logo_cinecaptions.png'))
        self.reiniciar()
        _vivas.add(self)

    def reiniciar(self):
        self.vivas, self.modo, self.k = [Cambio(reposo, -99, 0)], 'reposo', 0
        self.N, self.N0, self.v, self.garra = getattr(self, 'N', 0.0) % 8, None, .32, 0.0
        self.ia = self.calor = self.latido = 0.0
        self.filas, self.onda, self.meta = (1, 1), 99.0, None
        self.antes, self.off_antes = [None, None], None

    # ---- lo que se dibuja una vez
    def _numeros(self):
        """Atlas de cifras: 0-9 y % abajo, GO arriba."""
        im = QImage(11 * 200, 640, QImage.Format.Format_ARGB32_Premultiplied)
        im.fill(0)
        p = QPainter(im)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        ruta = self.rec / 'fonts/Anton-Regular.ttf'
        for i, ch in enumerate('0123456789%'):
            p.save()
            p.translate(i * 200 + 100, 480)
            p.fillPath(M.trazo(ch, M.letra(ruta, 320 if ch != '%' else 213), 190), QColor('black'))
            p.restore()
        p.translate(800, 160)
        p.fillPath(M.trazo('GO', M.letra(ruta, 300), 1500), QColor('black'))
        p.end()
        return im

    def _sin_foto(self, w, h, i=0):
        """Un fotograma de color con el logo, para cuando no hay vídeo."""
        im = QImage(w, h, QImage.Format.Format_RGB32)
        a, b = (('#ffe9c4', '#ffb74a'), ('#23303f', '#0c1219'), ('#ff9a4a', '#e1441c'), ('#fff3dc', '#e9cfa2'), ('#8c2f16', '#3a0f08'), ('#ffd25e', '#f29a18'), ('#2f6b6a', '#12302f'), ('#f7e3bd', '#ff8f3a'))[i % 8]
        g = QLinearGradient(0, 0, w * .4, h)
        g.setColorAt(0, QColor(a))
        g.setColorAt(1, QColor(b))
        p = QPainter(im)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(im.rect(), g)
        if not self.logo.isNull():
            s = w * (.62, .74, .56, .68)[i % 4]
            L = self.logo.scaled(int(s), int(s), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 250, 240, 235))
            c = QPointF(w / 2, h * .42)
            p.drawEllipse(c, s * .62, s * .62)
            p.drawImage(QPointF(c.x() - L.width() / 2, c.y() - L.height() / 2), L)
        p.end()
        return im

    def _palabras(self, e):
        q = [str(x).strip() for x in e['palabras'] if str(x).strip()][:4]
        return tuple(q)

    def _atlas(self, palabras):
        """8 encuadres × 4 filas: limpio, transcrito y dos diseños de subtítulo."""
        cw, ch, n = 264, 468, 8
        im = QImage(cw * n, ch * 4, QImage.Format.Format_RGB32)
        p = QPainter(im)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        # (ancho del recorte, centro x, centro y, tinte): del plano entero al primer plano
        planos = ((1, .5, .5, None), (.62, .5, .36, None), (.80, .44, .42, '#ff8a2a'), (.46, .52, .33, None), (.9, .52, .46, 'bn'), (.70, .56, .40, '#2f8f9a'), (.54, .47, .40, None), (.76, .5, .60, '#e06a30'))
        negra, media = self.rec / 'fonts/Montserrat-Black.ttf', self.rec / 'fonts/Montserrat-SemiBold.ttf'
        for i, (z, cx, cy, tinte) in enumerate(planos):
            if self.foto is None:
                q = self._sin_foto(cw, ch, i)
            else:
                W, H = self.foto.width(), self.foto.height()
                w, h = W * z, H * z
                r = QRectF(min(max(cx * W - w / 2, 0), W - w), min(max(cy * H - h / 2, 0), H - h), w, h)
                q = QImage(cw, ch, QImage.Format.Format_RGB32)
                o = QPainter(q)
                o.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                o.drawImage(QRectF(0, 0, cw, ch), self.foto, r)
                o.end()
                if tinte:
                    q = q.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(QImage.Format.Format_RGB32)
                    if tinte != 'bn':
                        o = QPainter(q)
                        o.setCompositionMode(QPainter.CompositionMode.CompositionMode_Overlay)
                        o.fillRect(q.rect(), QColor(tinte))
                        o.end()
            for fila in range(4):
                p.drawImage(i * cw, fila * ch, q)
            if not palabras:
                continue
            t = palabras[i % len(palabras)]
            for fila, txt, px, ruta in ((1, t, 44, media), (2, t.upper(), 72, negra), (3, t.upper(), 72, negra)):
                c = M.trazo(txt, M.letra(ruta, px, fila > 1), cw * .84)
                b = c.boundingRect()
                col, caja = ('white', None) if fila == 1 else (('#FFD23C', None), ('white', '#E1441C'), ('white', None), ('#14100c', '#FFD23C'))[(i + (fila - 2) * 2 + (fila - 2) * (i // 2 % 2)) % 4]
                p.save()
                p.translate(i * cw + cw / 2, (fila + (.80 if fila == 1 else .77)) * ch)
                p.rotate(0 if fila == 1 else (-3 if i % 2 else 2))
                if caja:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(caja))
                    p.drawRoundedRect(b.adjusted(-12, -13, 12, 13), 11, 11)
                else:
                    p.strokePath(c, QPen(QColor(0, 0, 0, 235), min(8 if fila == 1 else 16, b.height() * .34), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.fillPath(c, QColor(col))
                p.restore()
        p.end()
        return im

    def _rotulos(self, palabras):
        """Las palabras del final: una textura por palabra (blanca abajo, encendida arriba) y su caja dentro del fotograma, en líneas que caben."""
        for x in self.rot:
            x[0].destroy()
        self.rot, lineas, negra = [], [], self.rec / 'fonts/Montserrat-Black.ttf'
        formas = [(t, M.trazo(t.upper(), M.letra(negra, 120, True), 470)) for t in palabras]
        for t, c in formas:
            b = c.boundingRect()
            if lineas and lineas[-1][1] + b.width() + 44 < 470 and len(palabras) > 2:
                lineas[-1][0].append((t, c))
                lineas[-1][1] += b.width() + 44
            else:
                lineas.append([[(t, c)], b.width()])
        for n, (cs, ancho) in enumerate(lineas):
            z, x = min(1.35, 470 / ancho) if len(lineas) < 3 else min(1.0, 470 / ancho), 0.0
            y = (724 if len(lineas) < 3 else 700) + (n - (len(lineas) - 1) / 2) * (140 if len(lineas) < 4 else 118)
            x = 288 - ancho * z / 2
            for t, c in cs:
                b = c.boundingRect()
                w, h = int(b.width() + 44), int(b.height() + 44)
                im = QImage(w * 2, h * 4, QImage.Format.Format_ARGB32_Premultiplied)
                im.fill(0)
                p = QPainter(im)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                for k, col in enumerate(('#FFC928', 'white')):                  # (la textura entra boca abajo: la encendida queda en la mitad de arriba)
                    p.save()
                    p.scale(2, 2)
                    p.translate(w / 2, h / 2 + k * h)
                    p.strokePath(c, QPen(QColor(12, 8, 4, 240), min(24, b.height() * .30), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                    p.fillPath(c, QColor(col))
                    p.restore()
                p.end()
                self.rot.append((self.m.textura(im), (x + b.width() * z / 2) / 288 - 1, 1 - y / 512, w * z / 576, h * z / 1024))
                x += (b.width() + 44) * z

    def poner_foto(self, im):
        if im is None or im.isNull():
            self.foto = None
        else:
            w, h = im.width(), im.height()
            if w * 16 > h * 9:                                                   # (horizontal o ancho: el centro)
                im = im.copy((w - h * 9 // 16) // 2, 0, h * 9 // 16, h)
            else:
                im = im.copy(0, (h - w * 16 // 9) // 2, w, w * 16 // 9)
            self.foto = im.scaled(576, 1024, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.palabras = None

    def _material(self, e):
        q = self._palabras(e)
        if q == self.palabras and self.atlas is not None:
            return
        for x in (self.atlas, self.cara):
            if x is not None:
                x.destroy()
        self.palabras = q
        self.atlas = self.m.textura(self._atlas(q))
        self.cara = self.m.textura(self.foto if self.foto is not None else self._sin_foto(576, 1024, 0))
        self._rotulos(q)

    # ---- lo que pasa
    def _cambiar(self, forma, t, dura):
        if self.vivas[-1].forma is not forma or dura == 0:
            self.vivas = self.vivas[-3:] + [Cambio(forma, t, max(dura, 1e-3))]

    def _pensar(self, e):
        """Pone al día la forma, la película y las luces según lo que hace el GO."""
        t, dt, modo, k = e['t'], e['dt'], e['modo'], e['k']
        if modo != self.modo:
            if modo == 'reposo':
                self.reiniciar()
            elif modo == 'trabaja':
                if self.modo != 'reposo':
                    self.reiniciar()
                self._cambiar(tensa, t, .15)
                self.k, self.pend = -1, [(t + .20, reposo, .50)]
            elif modo == 'final':
                self.pend = [(t + VER_100 + .06, suelta, .42), (t + VER_100 + .46, fondo, .85)]
                n = math.ceil((self.N + 4 - (HEROE * -1 + 7.5)) / 8) * 8 + 7.5 - HEROE
                self.meta = (t, self.N, n)
            elif modo == 'error':
                self.pend = []
                self._cambiar(floja, t, .90)
            self.modo = modo
        if modo == 'trabaja' and k != self.k and e['clic'] > .5:
            if self.k >= 0 or k > 0:
                self.pend = []
                self._cambiar(POR_PASO[k], t, .50)
            self.k = k
            if k >= 1 and self.N0 is None:
                self.N0 = self.N
            if k == 3:
                self.filas = (2, 1)
            elif k > 3 and self.filas[1] < 2:
                self.filas = (2, 2)
        while getattr(self, 'pend', None) and t >= self.pend[0][0]:
            _, f, d = self.pend.pop(0)
            self._cambiar(f, t, d)
        while len(self.vivas) > 1 and t >= self.vivas[1].t0 + self.vivas[1].dura:
            self.vivas.pop(0)
        # la película
        c, pt = e['clic'], e['paso_t']
        if modo == 'reposo':
            v = .32 + 1.1 * e['encima']
        elif modo == 'trabaja':
            v = -3.0 if c < .10 else 17 - 9 * sua(c, .15, .55) if c < .55 else MARCHA[k]
            if k == 5:
                v += 5 * math.sin(t * 1.3) * sua(pt, .8, 1.6)
        else:
            v = .16 if modo == 'final' and e['fin'] > 1.4 else 0.0
        self.v += (v - self.v) * min(1.0, dt * (60 if c < .12 and modo == 'trabaja' else 7 if modo != 'error' else 30))
        if self.meta and e['fin'] < VER_100 + .42:
            t0, a, b = self.meta
            u = min(1.0, (t - t0) / (VER_100 + .40))
            self.N = a + (b - a) * (1 - (1 - u) ** 2)
            self.v = 0.0
        else:
            if self.meta:
                self.N, self.meta = self.meta[2], None
            self.N += self.v * dt
        a_golpes = 1.0 if modo == 'trabaja' and k < 5 and c > .75 else 0.0
        self.garra += (a_golpes - self.garra) * min(1.0, dt * 5)
        # las luces y los gestos propios de cada paso
        q = lambda a, b, r: a + (b - a) * min(1.0, dt * r)
        trab = modo == 'trabaja'
        self.ia = q(self.ia, (1 - .55 * math.exp(-(pt % 1.7) * 5) if pt > .17 else 0.0) if trab and k == 2 else 0.0, 11)
        self.calor = q(self.calor, .62 + .38 * math.sin(t * 2.1) if trab and k == 5 else 0.0, 2.2)
        x = pt / .255
        fza = (1.0, .6, .85, 0.0)[int(x) % 4] if trab and k == 4 else 0.0
        self.latido = q(self.latido, fza * math.exp(-(x % 1) * 3.2), 30)
        if trab and k == 3:
            n = int(pt / 2.4)
            self.filas, self.onda = (2 + n % 2, 1 if n == 0 else 3 - n % 2), max(0.0, pt % 2.4 - .08) * 5.5
        else:
            self.onda = 99.0
            self.filas = (self.filas[0],) * 2

    def _pelicula(self):
        n, g = self.N, math.floor(self.N) + sua((self.N % 1) * 2.0)
        return (n * (1 - self.garra) + g * self.garra) * LARGO

    def _tira(self, e, j):
        """La tira j: centros, normales y ancho de cada muestra, y el largo recorrido (para que el fotograma nunca se estire)."""
        t = e['t']
        P, N = self.vivas[0].forma(e, self, j)
        for c in self.vivas[1:]:
            x = (t - c.t0) / c.dura
            w = paso_a(x)
            Q, N2 = c.forma(e, self, j)
            if c.forma is suelta:
                P = P + (Q - P) * w
            elif c.forma is fondo:
                P = np.concatenate([P[:, :2] + (Q[:, :2] - P[:, :2]) * w, P[:, 2:] + (Q[:, 2:] - P[:, 2:]) * paso_a(x * 1.7)], 1)
            else:
                P = c.rodear(P, Q, w, j)
            w = min(w, 1.0)
            N = N * (1 - w) + N2 * w + 1e-4
        T = np.empty_like(P)
        T[1:-1], T[0], T[-1] = P[2:] - P[:-2], P[1] - P[0], P[-1] - P[-2]
        T = norm(T)
        W = norm(cruz(T, N))
        d = P[1:] - P[:-1]
        s = np.concatenate([[0], np.cumsum(np.sqrt((d * d).sum(1)))])
        Q = self.antes[j] if self.antes[j] is not None else P
        self.antes[j] = P
        o = np.empty((MU, 13), np.float32)
        o[:, :3], o[:, 3], o[:, 4:7], o[:, 7:10], o[:, 10:] = P, s - s[C], cruz(W, T), W, Q
        self.tiras[j].poner(o, self.pc)

    def dibujar(self, e):
        self._material(e)
        self._pensar(e)
        m, g, L, t, cal = self.m, self.m.g, self.lienzo, e['t'], e['calidad']
        cl, fi, er, modo = e['clic'], e['fin'] - VER_100, e['error'], e['modo']
        ff = e['fin']                                                            # (el fogonazo, en cuanto acaba)
        fin, mal, trab = modo == 'final', modo == 'error', modo == 'trabaja'
        asp, enc = m.W / m.H, e['encima']
        # ---- cámara, lámpara y disco
        gol = math.exp(-cl * 5) if cl >= 0 else 0.0
        sac = golpe(cl, 9, 7) + .8 * golpe(ff, 8, 6) + .7 * golpe(er, 11, 9)
        rx, ry = (max(-1.0, min(1.0, v)) * (1 - e['trab']) for v in e['raton'])
        self.rx, self.ry = (a + (b - a) * min(1.0, e['dt'] * 4) for a, b in ((getattr(self, 'rx', 0.0), rx), (getattr(self, 'ry', 0.0), ry)))
        ojo = (.12 * math.sin(t * .55) + .03 * sac + .10 * self.rx, .05 * math.sin(t * .41 + 1) + .02 * sac + .07 * self.ry, D - .10 * gol + (.10 * sua(fi, 0, .2) * (1 - sua(fi, .2, 1.1)) if fin else 0))
        vista, gi = M.mirar(ojo, (0, 0, 0)), .012 * sac
        vista = np.array([[math.cos(gi), -math.sin(gi), 0, 0], [math.sin(gi), math.cos(gi), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]]) @ vista
        asienta = sua(fi, .55, 1.2) if fin else 0.0
        zh = 1.13 - .63 * muelle(fi - .42, 1.15, 4.6) if fin else 0.0
        foco = D - zh if fin and fi > .42 else D - .22 - (sua(fi, 0, .40) * .91 if fin else 0)
        ap = .018 + .007 * asienta
        lat = math.exp(-e['paso_t'] * 7) * (e['k'] > 0) if trab else 0.0
        tic = math.exp(-(e['paso_t'] % 1.54) * 6) * .10 if trab else 0.0
        lamp = (1 + .22 * lat + tic + .55 * self.calor + .30 * self.latido + 1.6 * gol + .16 * enc + (2.2 * math.exp(-ff * 4.5) if fin else 0)) * (.97 + .05 * math.sin(t * 57) * math.sin(t * 23)) * (1 - .22 * asienta)
        rojo, calor_sala = 0.0, 1.0
        if mal:                                                                  # se atasca, parpadea y se queda en ascuas
            q = sua(er, .10, .75)
            lamp *= (1 - q) * (.35 + .65 * (math.sin(er * 46) * math.sin(er * 29) > -.25)) + q * (.30 + .02 * math.sin(t * 1.7))
            rojo, calor_sala = q, 1 - .72 * q
        prensa = (sua(cl, 0, .05) * (1 - sua(cl, .07, .32)) + .25 * golpe(cl - .07, 4, 6)) if cl >= 0 else -.10 * enc
        temb = self.calor * .004
        R = RADIO * (1 + .05 * golpe(cl, 4, 6) + .035 * lat + .03 * self.calor + .03 * self.latido + (.017 * math.sin(t * 2.6) + .035 * enc if modo == 'reposo' else 0)) * (1 + (.62 * muelle(fi - .30, 1.3, 5.5) if fin else 0))
        pos = (temb * math.sin(t * 90), temb * math.cos(t * 77) - (.012 * q if mal else 0), -.30 * sua(fi, .3, .9) if fin else 0.0, R)
        tuerce = (-.16 * self.ry - (.05 * q if mal else 0), .20 * self.rx, 0)
        # ---- tiras
        off = self._pelicula()
        for j in (0, 1):
            self._tira(e, j)
        ant = off if self.off_antes is None else self.off_antes
        self.off_antes = off
        estela = min(1.0, OBTURADOR / max(e['dt'], 1e-3))
        pas = round(5 + (15 if modo != 'reposo' else 9) * max(0.0, cal - .35) / .65)
        L.empezar(1.0 if cal > .55 else .8)
        w, h = L.tam
        n_c, cif = (-1, (0, 0, 0)) if modo == 'reposo' or cl < .02 else (0, None)
        if cif is None:
            tx = str(e['pct'])
            n_c, cif = len(tx), tuple(int(c) for c in tx) + (0,) * (3 - len(tx))
        sinnum = sua(fi, .22, .42) if fin else 0.0
        barre = (t / 3.2) % 1 if modo == 'reposo' else (e['paso_t'] / 1.54) % 1 if trab else .9999
        # ---- lo que no cambia entre pasadas
        q = self.pc.usar()
        q.f('uOjo', *ojo)
        q.f('uLamp', lamp * (1 - .35 * asienta))
        q.f('uCalor', (1.0 - .4 * asienta) * calor_sala)
        q.f('uL', LARGO)
        q.f('uA', ANCHO)
        q.f('uRecorrido', -1.0 if self.N0 is None else min(60.0, (self.N - self.N0) * LARGO))
        q.f('uOnda', self.onda)
        q.f('uDentro', self.filas[0])
        q.f('uFuera', self.filas[1])
        q.f('uFrente', 1.0 if .02 < self.onda < 8 else 0.0)
        q.f('uIA', self.ia)
        q.v('uCaras', CARAS)
        q = self.pd.usar()
        for n, v in (('uT', t % 997), ('uI', lamp * (1 - .28 * asienta)), ('uBarre', barre), ('uGolpe', .8 * gol + .22 * lat), ('uSin', sinnum), ('uRojo', rojo)):
            q.f(n, v)
        q.f('uPos', pos[0], pos[1], pos[2] - .085 * prensa, R * (1 - .015 * prensa))
        q.f('uGiro', *tuerce)
        q.f('uCifras', *cif, n_c)
        q = self.pa.usar()
        q.f('uPos', *pos)
        q.f('uGiro', *tuerce)
        q.f('uOjo', *ojo)
        q.f('uI', lamp)
        q.f('uProg', e['prog'])
        q.f('uArco', (sua(cl, 0, .3) if cl >= 0 else 0) * (1 - sinnum) * (1 - .6 * rojo))
        q = self.pf.usar()
        q.f('uT', t % 6283.185)
        q.f('uCalor', min(1.5, .6 * lamp + .4) * calor_sala)
        q.f('uAsp', asp)
        q.f('uCam', -ojo[0], -ojo[1])
        heroe = fin and fi > .40
        if heroe:
            s = muelle(fi - .42, 1.15, 4.6)
            h0, h1 = .72 * ANCHO * 16 / 9, H_FIN * (D - .50) / D
            hp = (0.0, Y_FIN * (1 - .24 * s), zh, h0 + (h1 - h0) * s)
            hg, curva = (.05 * golpe(fi - .42, 1.6, 3) - .03 * self.ry, .10 * math.sin(t * .9) * asienta + .35 * golpe(fi - .42, 1.1, 3.2) + .12 * self.rx), .10 * golpe(fi - .42, 1.5, 3.5)
            palabras = self._ritmo(fi - .80)
            for q in (self.ph, self.pw):
                q.usar()
                q.f('uPos', *hp)
                q.f('uGiro', *hg)
                q.f('uCurva', curva)
            q = self.ph.usar()
            q.f('uCaja', 0, 0, 1, 1)
            for n, v in (('uT', t % 6283.185), ('uDest', .30 * math.exp(-max(0, fi - .42) * 9)), ('uRed', sua(fi, .42, .8)), ('uZoom', 1.03 + .022 * math.sin(t * .5))):
                q.f(n, v)
            q.f('uOjo', *ojo)
            q.f('uMarcha', ((fi - .8) / 9.0) % 1 if fi > .8 else 0.0, sua(fi, .7, 1.1))
        # ---- las pasadas
        for i in range(pas):
            u, v = M.halton(i + 1, 2), M.halton(i + 1, 3)
            dx, dy = M.en_disco(u, v)
            jx, jy, lap = (M.halton(i + 1, 5) - .5) * 2 / w, (M.halton(i + 1, 7) - .5) * 2 / h, 1 - estela * (i + .5) / pas
            o2 = vista.copy()
            o2[0, 3] -= dx * ap
            o2[1, 3] -= dy * ap
            PV = M.lente(.5 / D, asp, .1, 12, jx, jy, -dx * ap / foco, -dy * ap / foco) @ o2
            L.pasada()
            g.glDisable(M.PROFUNDIDAD)
            self.pf.usar()
            L.lleno()
            g.glEnable(M.PROFUNDIDAD)
            q = self.pc.usar()
            q.m('uPV', PV)
            q.f('uLap', lap)
            q.tex('uAtlas', 0, self.atlas.textureId())
            o_ = ant + (off - ant) * lap
            q.f('uOff', o_ % (8 * LARGO))
            for j in (0, 1):
                q.f('uPuerta', PUERTA[j])
                q.f('uTira', j)
                self.tiras[j].copias(2 * (TROZOS + 1), MU - 1)
            q = self.pd.usar()
            q.m('uPV', PV)
            q.tex('uTxt', 0, self.numeros.textureId())
            self.disco.dibujar()
            q = self.pa.usar()
            q.m('uPV', PV)
            self.aro.dibujar()
            if heroe:
                q = self.ph.usar()
                q.m('uPV', PV)
                q.tex('uCara', 0, self.cara.textureId())
                L.vacio.bind()
                g.glDrawArrays(M.TIRA, 0, 34)
                if palabras:
                    g.glDisable(M.PROFUNDIDAD)
                    g.glEnable(M.MEZCLA)
                    g.glBlendFuncSeparate(1, 0x0303, 0, 1)
                    q = self.pw.usar()
                    q.m('uPV', PV)
                    for tx, x, y, a, b, luz, alfa in palabras:
                        q.tex('uTxt', 0, tx.textureId())
                        q.f('uCaja', x, y, a, b)
                        q.f('uLuz', luz)
                        q.f('uAlfa', alfa)
                        g.glDrawArrays(M.TIRA, 0, 34)
                    g.glDisable(M.MEZCLA)
            L.sumar(1 / pas)
        # ---- componer: el haz, el contraluz y las ondas
        L.volver()
        c = M.lente(.5 / D, asp, .1, 12) @ vista @ np.array([*pos[:3], 1.0])
        rl = R * D / (D - pos[2])
        aros = np.zeros((5, 3))
        if 0 < cl < .7:
            aros[0] = rl + cl * 2.6, .05, 1.1 * math.exp(-cl * 6)
        if fin and ff < .8:
            aros[1] = rl * .6 + ff * 2.4, .07, 1.3 * math.exp(-ff * 5)
        if trab and e['k'] == 4:
            for i in range(3):
                u = e['paso_t'] % .255 + i * .255
                f = (1.0, .6, .85, 0.0)[(int(e['paso_t'] / .255) - i) % 4]
                if u <= e['paso_t']:
                    aros[2 + i] = rl * 1.15 + u * 1.7, .016, .55 * f * math.exp(-u * 5)
        q = self.pz.usar()
        q.tex('uA', 0, L.media)
        q.f('uRes', *m.tam)
        q.f('uT', t % 6283.185)
        q.f('uLampPos', c[0] / c[3] * asp / 2, c[1] / c[3] * .5, rl)
        q.v('uAros', aros)
        q.f('uHaz', (1 + .5 * lat + .9 * self.calor + .5 * self.latido + 2.0 * gol + .25 * enc + (3 * math.exp(-ff * 3.5) if fin else 0)) * (1 - .35 * asienta) * calor_sala)
        q.f('uCalor', calor_sala)
        q.f('uRayos', 10 + round(14 * (cal - .35) / .65))
        L.lleno()

    def _ritmo(self, u):
        """Los subtítulos del final: entran de una en una y luego la voz las va encendiendo, en bucle con una pausa."""
        o, n = [], len(self.rot)
        vuelta = n * .42 + 1.6
        en = int((u % vuelta) / .42)
        for i, (tx, x, y, a, b) in enumerate(self.rot):
            v = u - i * .30
            if v <= 0:
                continue
            k = muelle(v, 3.2, 8.5)
            luz = 1.0 if en == i or (en >= n and i == n - 1) else 0.0
            z = max(.01, .35 + .65 * k) * (1 + (.07 * math.exp(-((u % vuelta) - i * .42) * 7) if en == i and u > n * .3 else 0))
            o.append((tx, x, y - (1 - min(k, 1)) * .10, a * z, b * z, luz, min(1.0, v * 14)))
        return o


# dónde está la cara en cada encuadre (x, y desde abajo, medio alto)
CARAS = np.array([(.50, .66, .12, 0), (.50, .66, .15, 0), (.52, .64, .13, 0), (.48, .62, .18, 0), (.50, .64, .12, 0), (.46, .62, .15, 0), (.53, .66, .17, 0), (.50, .80, .12, 0)])
_az = np.random.default_rng(9)
MOTAS, FASE, TAM = _az.uniform(-1, 1, (300, 3)) * (1.25, .62, 1.0), _az.uniform(0, 6.28, (300, 3)), _az.uniform(.4, 1, 300)


# ---------------------------------------------------------------- contrato
def iniciar(motor):
    motor.helice = Escena(motor)


def reiniciar():
    for x in list(_vivas):
        x.reiniciar()


def foto(motor, im):
    motor.helice.poner_foto(im)


def dibujar_gl(motor, e):
    motor.helice.dibujar(e)


def puntos(e):
    """Polvo en el haz: deriva, y el clic y el final lo empujan hacia fuera."""
    n, t = int(300 * e['calidad']), e['t']
    P = MOTAS[:n] + .05 * np.sin(FASE[:n] + np.array([.5, .7, .4]) * t) + np.array([.02, .012, 0]) * t
    P[:, 0], P[:, 1] = (P[:, 0] + 1.25) % 2.5 - 1.25, (P[:, 1] + .62) % 1.24 - .62
    r = np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2) + .05
    emp = sum(.30 * (1 - math.exp(-u * 5)) * math.exp(-u * 1.2) for u in (e['clic'], e['fin']) if 0 < u < 20)
    P[:, :2] += P[:, :2] * (emp / (1 + r * 2) / r)[:, None]
    k = D / (D - P[:, 2] * .9)
    borr = np.abs(P[:, 2] - .2)
    lum = 1.5 / (1 + borr * 9) ** 1.5 * (1.1 / (1 + 5 * r ** 2)) * (.6 + .4 * np.sin(FASE[:n, 0] + t * 2.3)) * (1 + 1.5 * emp) * (1 - .8 * sua(e['error'], .1, .8) if e['error'] > 0 else 1)
    o = np.empty((n, 7), np.float32)
    o[:, 0], o[:, 1], o[:, 2], o[:, 3], o[:, 4], o[:, 5], o[:, 6] = P[:, 0] * k, P[:, 1] * k, (2.2 + 15 * borr) * TAM[:n] * k, 1.0, .66, .34, lum
    return o
