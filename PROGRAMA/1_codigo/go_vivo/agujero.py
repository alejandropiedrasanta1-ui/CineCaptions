# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/agujero.py — v6.14: «Agujero negro». Cada rayo de luz se traza curvándose; los vídeos caen en espiral y encienden el disco.
"""
Tres pasadas en la tarjeta gráfica (dibujar_gl):

  1. LEJOS, a la resolución que permita la calidad (de la mitad a entera): el agujero con su disco y las estrellas trazando rayos o, al final, la nebulosa.
  2. CERCA, siempre a resolución completa: las fichas que caen (con filo) y, al final, el anillo de luz con el vídeo dentro.
  3. El brillo, que lo pone el motor.

El GO, el % y los subtítulos van con QPainter. `_Hoyo` guarda lo que tiene inercia: el giro del disco, su temperatura (sube con cada paso: brasa, oro, blanco, azul)
y las fichas que están cayendo. Mientras un paso dure, siguen cayendo fichas a su ritmo.
"""
import math
import threading

import numpy as np
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QImage, QLinearGradient, QPainter, QRadialGradient, QVector2D, QVector4D
from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat

from go_vivo.plano import C, contorno, en, lapiz, letra, lim, mez, muelle, renglon, rr, sua, temb, tr, triangulo

NOMBRE = 'Agujero negro'
CLARO = False
UMBRAL, BRILLO, GRANO, VINETA = 1.1, 0.50, 0.020, 0.40
FRAG = 'vec3 escena(vec2 uv){ return vec3(0.); }'                # (la escena la pone dibujar_gl)

PUNTO, BUM = .34, .54                                            # contado desde el final: ya es un punto · estalla
PERIODO = 2.6                                                    # la textura del disco se renueva cada tanto (si no, el giro la enrollaría sin fin); es la T del shader
BAJA, SUBE = .037, .028                                          # el agujero va algo por debajo del centro (su sombra queda en medio); el anillo final, algo por encima
NF = 6                                                           # fichas a la vez, como mucho

COMUN = '''
uniform float uFase,uGrado,uLuz,uPulso,uGolpe,uOnda,uInc,uRol,uPasos,uCae,uZo,uQ; uniform vec2 uMedio;
const float RIN=2.7, ROUT=9.6, ROLL=-.21;
float sat(float x){return clamp(x,0.,1.);}
float nubes(vec3 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*ruido3(p); if(float(i)>1.5+3.*uCalidad) return s+a*.5; p=p*2.03+vec3(1.7,9.2,3.1); a*=.5; } return s; }
// la temperatura del disco: de brasa a oro, a blanco y a blanco azulado
vec3 calor(float t){ vec3 c=mix(vec3(.85,.10,.012),vec3(1.,.42,.075),smoothstep(0.,.32,t)); c=mix(c,vec3(1.,.62,.22),smoothstep(.28,.55,t)); c=mix(c,vec3(1.,.84,.60),smoothstep(.55,.85,t)); return mix(c,vec3(.50,.72,1.),smoothstep(.92,1.25,t)); }
// de la pantalla al agujero: el tirón del clic, las ondas de cada paso y el derrumbe del final
vec2 doblar(vec2 uv){
  uv=(uv-uMedio)/uZo; float r=length(uv)+1e-4;
  if(uClic>0.&&uClic<1.6){ float c=uClic, tir=exp(-c*5.5)*sin(min(c*13.,PI*1.5))*smoothstep(0.,.02,c);
    uv*=1.+.55*tir*exp(-r*1.6); float on=r-1.9*c; uv+=uv/r*.075*exp(-pow(on/.10,2.))*exp(-c*1.6)*smoothstep(0.,.05,c); uv=rot(-.5*tir*exp(-r*2.5))*uv; }
  if(uGolpe<2.){ float on=r-1.7*uGolpe; uv+=uv/r*.016*exp(-pow(on/.07,2.))*exp(-uGolpe*2.5); }
  if(uError>0.&&uError<2.){ float on=r-1.2*uError; uv-=uv/r*.05*exp(-pow(on/.12,2.))*exp(-uError*2.5); }
  if(uCae>0.){ float z=pow(uCae,2.6)*4.6-.16*sin(uCae*PI)*(1.-uCae); uv=rot(uCae*uCae*3.)*uv*exp(z); }
  return uv; }
'''
LEJOS = COMUN + '''
// el cielo: estrellas en la dirección en que acaba saliendo el rayo (por eso se ven dobladas)
vec3 cielo(vec3 d){
  vec3 c=vec3(0.);
  for(int k=0;k<3;k++){ if(k==2&&uCalidad<.6) break;
    float e=k==0?34.:k==1?70.:130.; vec3 g=d*e+float(k)*17.3, i=floor(g), f=fract(g)-.5; float h=h31(i);
    if(h>.965){ vec3 o=vec3(h31(i+3.1),h31(i+7.7),h31(i+5.3))-.5; float l=length(f-o*.55); float b=fract(h*917.);
      c+=mix(vec3(1.,.78,.5),vec3(.75,.86,1.),fract(h*331.))*(.25+2.6*b*b*b*b)*exp(-l*l*(k==0?260.:120.))*(.8+.2*sin(uT*3.+h*900.)); } }
  float v=nubes(d*2.6+4.), w=nubes(d*6.+vec3(9.,2.,5.)); float banda=exp(-pow(dot(d,normalize(vec3(.35,.9,.25)))*2.3,2.));
  return c+vec3(.50,.25,.10)*banda*max(v*w-.16,0.)*.16+vec3(.05,.08,.16)*max(v*w-.2,0.)*.10; }
const float DIST=20., FOCO=2.02, T=2.6;
float veta(vec2 q,float tau){ float r=length(q), a=atan(q.y,q.x)-tau*11.44*pow(r,-1.5); return nubes(vec3(r*2.3,cos(a)*2.1,sin(a)*2.1+r*.35)); }
// un cruce con el plano del disco
vec4 disco(vec3 p,vec3 v){
  float r=length(p.xz); if(r<RIN||r>ROUT) return vec4(0.);
  float a=uFase/T, b=fract(a+.5); float n=mix(veta(p.xz,b*T+3.),veta(p.xz,a*T),1.-abs(2.*a-1.));
  float x=(r-RIN)/(ROUT-RIN), borde=smoothstep(0.,.07,x)*(1.-smoothstep(.45,1.,x));
  float d=borde*smoothstep(.22,.74,n+.20*(1.-x)); d*=1.-.6*smoothstep(.10,.0,abs(x-.36+.02*sin(r*3.)))*smoothstep(.7,.3,n);
  vec3 vt=normalize(vec3(-p.z,0.,p.x)); float g=1./(1.+.46*sqrt(RIN/r)*dot(vt,normalize(v)))*sqrt(1.-1./r);
  float em=RIN*RIN/(r*r);
  em*=1.+2.2*exp(-pow((r-RIN-uPulso*15.)/.9,2.))*exp(-uPulso*2.);                                                              // el fogonazo de cada ficha corre por el disco
  em*=1.+1.1*uOnda*sin(r*4.6-mod(uT,6.2831853)*24.);                                                                          // la voz lo ondula
  vec3 c=calor(uGrado+.80*pow(RIN/r,1.3)-.42+(g-.85)*.50)*em*pow(g,2.6)*(.10+5.44*n*n*n)*d*3.5;
  c*=mix(vec3(1.12,.66,.30),vec3(1.),smoothstep(.02,.95,max(c.r,c.b)));                                                       // lo tenue, siempre dorado
  return vec4(c*uLuz,d*.93); }
vec3 agujero(vec2 uv){
  vec2 q=rot(-ROLL-uRol)*uv*(1.+.05*sin(uT*.7)-.10*uTrab);
  vec3 ro=DIST*vec3(0.,sin(uInc),-cos(uInc)), ad=normalize(-ro), de=vec3(1.,0.,0.), ar=cross(ad,de), v=normalize(ad*FOCO+de*q.x+ar*q.y);
  vec3 h=cross(ro,v); float h2=dot(h,h), tr=1.; vec3 col=vec3(0.);
  float b=dot(ro,v), sal=b*b-dot(ro,ro)+196.; vec3 p=sal>0.?ro+v*(-b-sqrt(sal)):ro-v*b;                                       // directo hasta 14 radios
  float rmin=99., largo=.115*90./uPasos; bool dentro=false; vec3 bru=calor(uGrado+.1)*uLuz;
  for(int i=0;i<int(uPasos);i++){
    float r=length(p); rmin=min(rmin,r); if(r<1.02){dentro=true;break;} if(r>14.2&&dot(p,v)>0.) break;
    float dt=max(.045,largo*(r-.75)); dt=min(dt,max(.12,abs(p.y)*.9+.0875*r));
    vec3 a1=-1.5*h2*p/(r*r*r*r*r); v+=a1*dt*.5; vec3 n=p+v*dt; float r2=length(n); v+=-1.5*h2*n/(r2*r2*r2*r2*r2)*dt*.5;
    if(p.y*n.y<0.){ vec4 d=disco(mix(p,n,p.y/(p.y-n.y)),v); col+=tr*d.rgb; tr*=1.-d.a; if(tr<.03) break; }
    float rr=length(n.xz); col+=tr*bru*exp(-abs(n.y)*3.2)*smoothstep(RIN*.8,RIN*1.3,rr)*pow(RIN/max(rr,RIN),2.6)*dt*.030;       // bruma
    p=n; }
  if(!dentro&&tr>.02) col+=tr*(cielo(normalize(v))+uLuz*calor(uGrado+.35)*(.006+.014*uVoz*uTrab)/(abs(rmin-1.5)+.016)*smoothstep(3.2,1.5,rmin));
  return col; }
// lo que deja la supernova
vec3 nebulosa(vec2 uv,float q){
  float r=length(uv); vec3 col=cielo(normalize(vec3(uv*.55,1.)))*smoothstep(.0,.8,q);
  float es=.35+1.15*(1.-exp(-q*2.2)); vec2 s=uv/es; float n=nubes(vec3(s*3.2,q*.06)), m=nubes(vec3(s*7.+n*2.4,q*.08+3.));
  float hilo=pow(1.-abs(2.*m-1.),7.), nube=smoothstep(.30,.82,n)*exp(-pow((length(s)-.42)/.24,2.)), vida=mix(.30,2.2,exp(-q*2.6));
  col+=nube*(calor(.16+.42*(1.-r)*hilo+.10*n+.4*exp(-q*2.5))*(.02+2.6*hilo))*vida;
  col+=vec3(.10,.26,.75)*exp(-pow((r-.70)/.22,2.))*smoothstep(.62,.25,n)*hilo*.50*vida;
  if(q<2.){ float on=exp(-pow((r-2.1*q)/(.008+.030*q),2.))+.35*exp(-max(2.1*q-r,0.)*14.)*step(r,2.1*q); col+=vec3(1.,.62,.24)*on*2.2*exp(-q*3.6)*(.5+n); }     // la onda de choque
  return col+mix(vec3(1.,.93,.84),vec3(1.,.50,.16),smoothstep(.04,.30,q))*(26.*exp(-q*19.)*exp(-r*(1.6+34.*q))+1.6*exp(-q*8.)*exp(-r*r*5.)); }
vec3 escena(vec2 uv){
  if(uQ>=0.) return nebulosa(uv-uMedio,uQ);
  if(uCae>=1.){ float l=length(uv-uMedio), k=sat(uFin/.20-1.7); return vec3(1.,.95,.88)*.0000105*(1.-.35*k)/(l*l*l+.0000012); }          // un punto, y silencio
  vec2 q=doblar(uv); vec3 col=agujero(q);
  if(uCae>0.){ col*=1.+3.*uCae*uCae; col*=1.-smoothstep(.80,1.,uCae)*smoothstep(.0,.02,length(uv-uMedio)); col+=vec3(1.,.95,.88)*.00012*uCae*uCae/(dot(uv-uMedio,uv-uMedio)+.00016); }
  return col; }
'''
CERCA = COMUN + '''
uniform vec4 uFa[6],uFb[6],uFc[6]; uniform float uNF,uR;
// una ficha que cae: en log-polar una espiral es una recta, y la ficha se estira a lo largo
void ficha(vec2 uv,vec4 A,vec4 B,vec4 D,vec3 hot,inout vec3 col){
  float rc=A.x, fc=A.y, S=A.z, lu=length(uv); if(lu<.20) return;
  float sq=mix(.92,.62,smoothstep(.28,.72,lu)), sc=mix(.92,.62,smoothstep(.28,.72,rc*.9));
  vec2 w=rot(-ROLL)*uv; w.y/=sq; float r=length(w); vec2 dir=B.xy;
  for(int n=0;n<2;n++){
    vec2 p=vec2(log(r/rc),mod(atan(w.y,w.x)-fc+PI,2.*PI)-PI); if(n==1){ if(S<3.) break; p.y-=2.*PI; }
    float a=dot(p,dir)+(S-1.)*.05, b=dot(p,vec2(-dir.y,dir.x)); a/=S; b*=pow(S,.60); p=a*dir+b*vec2(-dir.y,dir.x);
    float cc=cos(fc),ss=sin(fc); vec2 s=vec2(cc*p.x-ss*p.y,ss*p.x+cc*p.y); s.y*=sc; s=rot(A.w)*(rot(ROLL)*s)*rc/B.z;
    vec2 t=s/vec2(.75,1.)+.5; if(t.x<0.||t.x>1.||t.y<0.||t.y>1.) continue;
    int ce=int(D.x+.5); vec4 m=textureLod(uTex0,vec2((float(ce%4)+t.x)*.25,1.-(float(ce/4)+1.-t.y)*.5),max(0.,1.4-S*.3)); m.rgb=pow(m.rgb,vec3(2.2));
    float luz=(.52+.55*sat(.5+dot(s,normalize(-uv))*1.1))*mix(1.,1.35,uTrab), quema=smoothstep(.50,.30,rc);
    vec3 c=mix(m.rgb*luz*vec3(1.05,.975,.89),hot*(.10+2.2*dot(m.rgb,vec3(.33)))+m.rgb*.5,quema*.85);
    col=mix(col,c*(1.+1.2*quema),m.a*B.w*smoothstep(.245,.315,lu)*mix(.97,.75,quema)); } }
vec3 anillo(vec2 uv,float q,vec3 col){
  float r=length(uv), a=atan(uv.y,uv.x), ex=1.-exp(-q*4.6), Rr=uR*ex*(1.+.05*exp(-q*5.)*sin(q*22.)), t=mod(uT,628.318);
  float d=abs(r-Rr), br=.7+.5*ruido(vec2(cos(a),sin(a))*2.2+t*.3)+.35*ruido(vec2(cos(a),sin(a))*6.-t*.5);
  vec3 lu=mix(vec3(1.,.44,.10),vec3(1.,.93,.80),exp(-d*60.)); float an=exp(-pow(d/.0042,2.))*5.+.0042/(d+.004)*.9+.030*exp(-d*16.);
  col+=lu*an*br*(1.+.10*sin(t*2.4))*smoothstep(0.,.12,q)*(1.+5.*exp(-q*4.));
  vec2 e=uv-Rr*vec2(cos(1.02),sin(1.02)); float l=length(e);                                                                  // el diamante del eclipse
  float est=.0030/(l*l+.0006)+.0060/(abs(e.x*.78+e.y*.62)*9.+.016+l*.10)*exp(-l*11.)+.0060/(abs(e.x*.62-e.y*.78)*9.+.016+l*.10)*exp(-l*11.);
  col+=vec3(1.,.93,.82)*est*smoothstep(.35,.9,q)*(.85+.15*sin(t*3.1));
  float R2=Rr-.010; if(r<R2&&q>.02){                                                                                          // dentro, el vídeo
    float k=r/R2; vec2 v=uv/uR*.5*(1.-.10*k*k*k*k)*(1.-.05*exp(-q*2.)); v=v/(1.02+.012*sin(t*.8))+.5; vec3 f=pow(texture(uTex1,v).rgb,vec3(2.2));
    float bo=smoothstep(.80,1.,k); f*=1.25; f=mix(f,f*vec3(1.35,1.1,.8)+vec3(.55,.33,.13)*bo*.7,bo); f=mix(f,vec3(7.,5.6,3.9),exp(-max(q-.06,0.)*10.));
    f*=1.-.55*smoothstep(-.12*uR,-.89*uR,uv.y); col=mix(col,f,smoothstep(0.,.004,R2-r)); }
  return col; }
vec3 escena(vec2 uv){
  vec3 col=texture(uTex2,vUv).rgb;
  if(uQ>=0.) return anillo(uv-uMedio,uQ,col);
  if(uCae<1.){ vec2 q=doblar(uv); vec3 hot=calor(uGrado+.32)*uLuz; for(int i=0;i<int(uNF);i++) ficha(q,uFa[i],uFb[i],uFc[i],hot,col); }
  return col; }
'''


# ---------------------------------------------------------------- lo que tiene inercia
# las tres que esperan alrededor: (ángulo, radio, tamaño, celda, giro)
ESPERA = ((.10, .70, .32, 0, -.13), (3.30, .69, .31, 1, .12), (2.72, .62, .19, 3, -.10))
# qué cae en cada paso: vídeos, la voz, las palabras, el estilo, los sonidos y otra vez vídeos
CAEN = ((0, 2, 1), (3, 0, 3), (4, 5, 4), (6, 1, 4), (7, 3, 7), (2, 0, 1))
GRANDES = (0, 1, 2)


class _Hoyo(threading.local):
    """La memoria de la escena; una por hilo, como en Plano."""

    def __init__(self):
        self.W = 1920.0                                          # el ancho del último cuadro (a puntos() no le llega)
        self.imagen, self.palabras, self.sucio = None, (), True
        self.fase = 0.0
        self.rx = self.ry = 0.0
        self.vaciar()

    def vaciar(self):
        self.t = None
        self.grado, self.vel, self.luz = .42, .75, 1.0
        self.fichas = []                                         # [(cuándo sale, cuánto tarda, ángulo, radio, tamaño, celda, giro)]
        self.k, self.sig, self.n, self.trago = -1, 0.0, 0, -9.0
        self.clic = None

    def al_dia(self, e, W):
        t = e['t']
        if self.t == t:
            return
        dt, modo, k = e['dt'], e['modo'], e['k']
        if self.clic is not None and (modo == 'reposo' or abs(t - e['clic'] - self.clic) > .05):      # cancelado, o GO otra vez sin pasar por el reposo
            self.vaciar()
        self.t, self.W = t, W
        meta, vel, luz = (.42 + .05 * e['encima'], .75 + .5 * e['encima'], 1 + .22 * e['encima'])
        if modo in ('trabaja', 'final'):
            meta, vel, luz = .19 + .146 * k + .03 * math.sin(t * .8), 1.25 + .42 * k, 1.0
        elif modo == 'error':
            meta, vel, luz = -.10, .10, .17
        s = 1 - math.exp(-dt * (4.5 if modo != 'error' else 3.2))
        self.grado += (meta - self.grado) * s
        self.vel += (vel - self.vel) * s
        self.luz += (luz - self.luz) * s
        self.fase = (self.fase + dt * self.vel) % PERIODO
        s = 1 - math.exp(-dt * 3)
        self.rx += (e['raton'][0] * (.35 + .65 * e['encima']) - self.rx) * s
        self.ry += (e['raton'][1] * (.35 + .65 * e['encima']) - self.ry) * s
        zo, medio = _medidas(W)
        fuera = medio + .17                                      # justo al otro lado del borde de la ventana
        if modo == 'trabaja':
            if self.clic is None:
                self.clic = t - e['clic']
                for i, (f, r, z, c, g) in enumerate(ESPERA):
                    self.fichas.append((t - e['clic'] + (.04, .16, .30)[i], (1.05, 1.15, 1.25)[i], f + _vaiven(t, i), _radio(r, medio), z, c, g))
            if e['clic'] >= .55:
                if k != self.k:
                    self.k, self.sig = k, max(t, self.sig if self.k < 0 else 0)
                while self.sig <= t:
                    c = CAEN[k][self.n % 3]
                    der = self.n % 2
                    f = (-.20, -.32, -.12)[self.n % 3] if der else (2.62, 2.50, 2.68)[self.n % 3]
                    self.fichas.append((t, 1.32, f, fuera, .40 if c in GRANDES else .27, c, -.13 if der else .12))
                    self.n += 1
                    self.sig = t + (.40 if e['paso_t'] < .3 else 1.0)          # dos seguidas al entrar el paso; luego, una por segundo
        vivas = []
        for f in self.fichas:
            if t < f[0] + f[1]:
                vivas.append(f)
            else:
                self.trago = f[0] + f[1]
        self.fichas = vivas[-NF:]

    def en_vuelo(self, e, W):
        """Las fichas de este cuadro, listas para el shader: [(A, B, D)]."""
        t, (zo, medio) = self.t, _medidas(W)
        if e['modo'] == 'reposo':
            lista = [(1e9, 1.0, f + _vaiven(t, i), _radio(r, medio), z, c, g) for i, (f, r, z, c, g) in enumerate(ESPERA)]
        else:
            lista = self.fichas
        sal = []
        for i, (t0, dur, f0, r0, tam, celda, giro) in enumerate(lista):
            u = (t - t0) / dur
            q = lim(u)
            rc = mez(.285, r0 + .012 * math.sin(t * 1.3 + i * 2) * (1 - q), (1 - q ** 1.30) ** .80)
            fc = f0 + .35 * q + 4.1 * q ** 4
            S = 1 + 9 * q ** 5 + .5 * q * q
            dx, dy = -(.25 + 3 * q * q), .8 + 7 * q * q
            m = math.hypot(dx, dy)
            g = giro + .03 * math.sin(t * 1.1 + i) + 1.1 * q * q * (1 if giro < 0 else -1)
            sal.append(((rc, fc, S, g), (dx / m, dy / m, tam, lim((1 - u) / .05)), (float(celda), 0.0, 0.0, 0.0)))
        return sal


def _vaiven(t, i):
    return .05 * math.sin(t * .31 + i * 2.1)


def _radio(r, medio):
    return min(r, medio - .15)


H_ = _Hoyo()


def _medidas(W):
    """(escala de la escena, medio ancho de la ventana en medidas de la escena)."""
    zo = lim(W / 1800, .78, 1.0)
    return zo, W / 2160 / zo


def _centro_texto(W):
    """El centro de lo que se ve de la sombra."""
    zo = _medidas(W)[0]
    return W / 2, 540 + BAJA * 1080 - 74 * zo


def zona_go(W, H):
    x, y = _centro_texto(W)
    return x, y, 235 * _medidas(W)[0]


# ---------------------------------------------------------------- texturas: las fichas y el vídeo del final
def _cubre(im, x, y, w, h, cy, zoom=1.0):
    """El trozo de la foto que llena w x h: (dónde pintarla entera)."""
    e = max(w / im.width(), h / im.height()) * zoom
    ww, hh = im.width() * e, im.height() * e
    return QRectF(x + w / 2 - ww / 2, y - lim(hh * cy - h / 2, 0, hh - h), ww, hh)


def _celda(p, k):
    """Una ficha de 384x512 con su margen."""
    p.setPen(Qt.PenStyle.NoPen)
    if k in GRANDES:
        p.fillPath(rr(6, 6, 372, 500, 44), C('FFF3DF'))
        im = H_.imagen
        if im is not None and k != 2:
            p.setClipPath(rr(17, 17, 350, 478, 35))
            p.drawImage(_cubre(im, 17, 17, 350, 478, .42 if k == 0 else .37, 1.0 if k == 0 else 1.45), im)
            p.setClipping(False)
            return
        g = QLinearGradient(0, 17, 0, 495)
        for a, c in zip((0, 1), (('FF9A2B', 'C93A12'), ('FFC864', 'E07A1E'), ('FFE3A8', 'D98A2B'))[k]):
            g.setColorAt(a, C(c))
        p.fillPath(rr(17, 17, 350, 478, 35), g)
        p.fillPath(en(triangulo(84), 186, 256), C('FFF3DF'))
        return
    if k == 3:                                                   # la voz
        p.fillPath(rr(6, 96, 372, 320, 60), C('FFC864'))
        p.setPen(lapiz('2A1503', 24))
        for i, a in enumerate((40, 92, 56, 118, 70, 100, 44)):
            p.drawLine(QPointF(60 + i * 44, 256 - a), QPointF(60 + i * 44, 256 + a))
        return
    if k == 7:                                                   # los sonidos: una nota
        p.fillPath(rr(6, 96, 372, 320, 60), C('FFE3A8'))
        p.setBrush(C('2A1503'))
        p.drawEllipse(QPointF(140, 330), 42, 34)
        p.drawEllipse(QPointF(262, 306), 42, 34)
        p.drawRect(QRectF(162, 170, 20, 160))
        p.drawRect(QRectF(284, 146, 20, 160))
        p.fillPath(en(rr(0, 0, 144, 44, 8), 161, 168, 1, g=-11), C('2A1503'))
        return
    ps = H_.palabras or ('CC',)
    s, fon, tin = {4: (ps[0], 'FFFFFF', '1A0F06'), 5: (ps[1 % len(ps)], 'FFFFFF', '1A0F06'), 6: ('Aa', 'FF7A2E', 'FFFFFF')}[k]
    c, w, h = letra(s, 150)
    e = min(318 / w, 150 / h)
    p.fillPath(rr(6, 126, 372, 260, 66), C(fon))
    p.fillPath(en(c.translated(-w / 2, -h / 2), 192, 256, e), C(tin))


def _lamina():
    at = QImage(384 * 4, 1024, QImage.Format.Format_ARGB32)
    at.fill(0x00FFF3DF)
    p = QPainter(at)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    for k in range(8):
        p.save()
        p.translate(384 * (k % 4), 512 * (k // 4))
        _celda(p, k)
        p.restore()
    p.end()
    return at


def _retrato():
    """Lo que se ve dentro del anillo: el fotograma del usuario o, si no lo hay, el logo."""
    v = QImage(900, 900, QImage.Format.Format_RGB32)
    v.fill(0xFF0B0603)
    p = QPainter(v)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    im = H_.imagen
    if im is not None:
        p.drawImage(_cubre(im, 0, 0, 900, 900, .40 if im.height() > im.width() else .5, 1.02), im)
    else:
        from sfx_rules import base_recursos
        g = QRadialGradient(450, 400, 520)
        g.setColorAt(0, C('6B3A12'))
        g.setColorAt(1, C('0B0603'))
        p.fillRect(0, 0, 900, 900, g)
        logo = QImage(str(base_recursos() / 'logo_cinecaptions.png'))
        if not logo.isNull():
            p.drawImage(QRectF(260, 190, 380, 380), logo)
    p.end()
    return v


# ---------------------------------------------------------------- motor
def iniciar(motor):
    from go_vivo.motor import CAB, MAIN, VERT
    motor._agujero = {'lejos': motor.programa(VERT, CAB + LEJOS + MAIN, NOMBRE + ' (lejos)'), 'cerca': motor.programa(VERT, CAB + CERCA + MAIN, NOMBRE + ' (cerca)'),
                      'loc': {}, 'lienzo': None, 'tam': None, 'lamina': None, 'retrato': None}
    H_.__init__()


def reiniciar():
    H_.vaciar()


def foto(motor, im):
    H_.imagen = im.convertToFormat(QImage.Format.Format_RGB32) if im is not None and not im.isNull() else None
    H_.sucio = True


def _texturas(motor, P, e):
    ps = tuple(x.strip() for x in e['palabras'] if x.strip())[:4]
    if ps != H_.palabras or H_.sucio or P['lamina'] is None:
        H_.palabras = ps
        if P['lamina'] is not None:
            P['lamina'].destroy()
        P['lamina'] = motor.textura(_lamina())
    if H_.sucio or P['retrato'] is None:
        if P['retrato'] is not None:
            P['retrato'].destroy()
        P['retrato'] = motor.textura(_retrato())
    H_.sucio = False


def _lienzo(motor, P, e):
    """Donde se trazan los rayos: a resolución entera con calidad 1, a la mitad con la mínima."""
    esc = round((.5 + .5 * lim((e['calidad'] - .35) / .65)) * 10) / 10
    tam = max(160, int(motor.tam[0] * esc)), max(90, int(motor.tam[1] * esc))
    if P['tam'] != tam:
        f = QOpenGLFramebufferObjectFormat()
        f.setInternalTextureFormat(0x881A)                       # RGBA16F
        P['lienzo'], P['tam'] = QOpenGLFramebufferObject(QSize(*tam), f), tam
        motor._lineal(P['lienzo'].texture())
    return P['lienzo']


def _derrumbe(e):
    return lim(e['fin'] / PUNTO) if e['fin'] > 0 else 0.0


def dibujar_gl(motor, e):
    from go_vivo.motor import GL
    g, P, W = motor.g, motor._agujero, motor.W
    H_.al_dia(e, W)
    _texturas(motor, P, e)
    lz = _lienzo(motor, P, e)
    zo, _ = _medidas(W)
    t, cae = H_.t, _derrumbe(e)
    q = e['fin'] - BUM if e['fin'] >= BUM else -1.0
    fijos = dict(uFase=H_.fase, uGrado=H_.grado, uLuz=H_.luz, uPulso=min(5.0, max(0.0, t - H_.trago)), uGolpe=e['paso_t'] if e['modo'] == 'trabaja' and e['k'] > 0 else 9.0,
                 uOnda=e['voz'] if e['modo'] == 'trabaja' and e['k'] == 1 else 0.0, uInc=.335 + .03 * math.sin(t * .45) + .16 * H_.ry, uRol=.10 * H_.rx, uZo=zo, uCae=cae, uQ=q,
                 uPasos=46 + 44 * lim((e['calidad'] - .35) / .65), uMedio=(0.0, SUBE if q >= 0 else mez(-BAJA, SUBE, sua(cae))))
    lz.bind()
    g.glViewport(0, 0, *P['tam'])
    p = P['lejos']
    p.bind()
    motor._de_estado(p, e)
    motor.uniformes(p, uRes=(P['tam'][0], P['tam'][1]), **fijos)
    g.glDrawArrays(GL['TRI'], 0, 3)
    motor.esc[motor.n % 2].bind()                                # y ahora, a resolución entera
    g.glViewport(0, 0, *motor.tam)
    p = P['cerca']
    p.bind()
    motor._de_estado(p, e)
    fs = H_.en_vuelo(e, W) if cae < 1 else []

    def v4(nombre, v):
        loc = P['loc'].get(nombre)
        if loc is None:
            loc = P['loc'][nombre] = p.uniformLocation(nombre)
        p.setUniformValue(loc, QVector4D(*v))
    for i, (a, b, c) in enumerate(fs):
        v4(f'uFa[{i}]', a)
        v4(f'uFb[{i}]', b)
        v4(f'uFc[{i}]', c)
    motor.uniformes(p, uNF=len(fs), uR=_radio_anillo(W), **fijos)
    motor.poner(p, 'uTex0', 2, P['lamina'].textureId())
    motor.poner(p, 'uTex1', 3, P['retrato'].textureId())
    motor.poner(p, 'uTex2', 4, lz.texture())
    g.glDrawArrays(GL['TRI'], 0, 3)


def _radio_anillo(W):
    return min(.345, W / 2160 - .13)


# ---------------------------------------------------------------- polvo
_r = np.random.default_rng(5)
N1, N2 = 1300, 2200
P1 = dict(f=_r.random(N1) * 2 * np.pi, d=_r.uniform(1.1, 2.3, N1), o=_r.random(N1), r=_r.uniform(.75, 1.25, N1), s=_r.uniform(1.6, 5.0, N1), c=_r.random(N1)[:, None])
P2 = dict(f=_r.random(N2) * 2 * np.pi, v=_r.uniform(.05, 1.0, N2) ** .7, s=_r.uniform(1.8, 7.5, N2), c=_r.random(N2)[:, None], o=_r.random(N2))
VACIO = np.zeros((0, 7), np.float32)


def puntos(e):
    t, fin, cal = e['t'], e['fin'], e['calidad']
    if (e['modo'] == 'trabaja' or 0 <= fin < PUNTO or (e['modo'] == 'error' and e['trab'] > .01)) and e['clic'] > 0:      # polvo que cae en espiral
        n = int(N1 * cal)
        zo, _ = _medidas(H_.W)
        u = (e['clic'] / P1['d'][:n] + P1['o'][:n]) % 1.0
        r = .20 + (P1['r'][:n] - .20) * (1 - u ** 1.7) ** .85
        f = P1['f'][:n] + .8 * u + 4.2 * u ** 3
        x, y = r * np.cos(f), r * np.sin(f) * .78
        c, s = math.cos(-.21), math.sin(-.21)
        x, y = c * x + s * y, -s * x + c * y
        a = lim(e['clic'] / .6) * (e['trab'] if fin < 0 else 1.0) * np.clip(u * 5, 0, 1) * (.10 + .9 * u ** 2) * np.clip((1 - u) * 14, 0, 1)
        dy = -BAJA
        if fin >= 0:
            z = _derrumbe(e)
            k = math.exp(-z ** 2.6 * 4.6)
            x, y, a, dy = x * k, y * k, a + .3 * (1 - k), mez(-BAJA, SUBE, sua(z))
        else:
            a = a * np.clip((np.hypot(x, y) - .245) * 30, 0, 1)
        k = P1['c'][:n]
        col = np.array([[1, .55, .18]]) * (1 - k) + np.array([[1, .93, .8]]) * k
        return np.column_stack((x * zo, y * zo + dy, P1['s'][:n] * (1 + 1.2 * u), col * 2.2, a))
    if fin >= BUM:                                               # las chispas de la supernova, que se quedan titilando
        q, n = fin - BUM, int(N2 * cal)
        v = P2['v'][:n]
        r = .02 + 1.25 * v * (1 - math.exp(-q * 3.2)) + .10 * (1 - math.exp(-q * .12)) * v
        ti = .55 + .45 * np.sin((t % 628.3) * (3 + 5 * P2['o'][:n]) + P2['o'][:n] * 40)
        a = (math.exp(-q * 1.5) * 1.6 + .22) * ti * min(1.0, q * 9) * np.clip((r - _radio_anillo(H_.W) - .025) * 26, 0, 1)
        k = P2['c'][:n]
        col = np.array([[1, .50, .15]]) * (1 - k) + np.array([[1, .94, .84]]) * k
        return np.column_stack((r * np.cos(P2['f'][:n]), r * np.sin(P2['f'][:n]) + SUBE, P2['s'][:n], col * 1.7, a))
    return VACIO


# ---------------------------------------------------------------- lo nítido de encima
def _oro(y0, y1, apagado=0.0):
    g = QLinearGradient(0, y0, 0, y1)
    for a, vivo, frio in ((0, 'FFFFFF', 'C9A79B'), (.55, 'FFF1D6', 'A87C6C'), (1, 'FFC46B', '8A4A34')):
        c, d = C(vivo), C(frio)
        c.setRgbF(mez(c.redF(), d.redF(), apagado), mez(c.greenF(), d.greenF(), apagado), mez(c.blueF(), d.blueF(), apagado))
        g.setColorAt(a, c)
    return g


def rotulo(p, palabras, q, W):
    """Las palabras del usuario sobre el vídeo: la última, grande y en oro."""
    *antes, fuerte = palabras
    maximo, base = min(1120, W - 130), 812
    if antes:
        px = 112
        anchos = [renglon(s, px)[1] for s in antes]
        total = sum(anchos) + 32 * (len(antes) - 1)
        k = min(1.0, maximo / total)
        x = -total / 2
        for i, (s, w) in enumerate(zip(antes, anchos)):
            t0 = .48 + .14 * i
            a = muelle(q - t0, 2.5, 6.5) * k
            if a > 0:
                c = renglon(s, px)[0].translated(-w / 2, 0)
                X, Y = W / 2 + (x + w / 2) * k, 706 - 36 * abs(temb(q - t0, 1.7, 6))
                p.fillPath(en(contorno(s, px, 24).translated(-w / 2, 0), X, Y + 7, a), C('120803', .92))
                p.fillPath(en(c, X, Y, a), C('FFFFFF'))
            x += w + 32
    t0 = .54 + .14 * len(antes)
    a = muelle(q - t0, 2.5, 6.5)
    if a <= 0:
        return
    c, w, ar, ab = renglon(fuerte, 208)
    k = min(1.0, maximo / w, 168 / (ab - ar))
    Y = base - 36 * abs(temb(q - t0, 1.7, 6))
    c, borde = c.translated(-w / 2, -(ar + ab) / 2), contorno(fuerte, 208, 26).translated(-w / 2, -(ar + ab) / 2)
    m = (ab - ar) / 2 * k
    g = QLinearGradient(0, Y - m, 0, Y + m)
    g.setColorAt(0, C('FFE7B0'))
    g.setColorAt(.5, C('FFC244'))
    g.setColorAt(1, C('FF9A2B'))
    p.fillPath(en(borde, W / 2, Y + 9, a * k), C('120803', .92))
    p.fillPath(en(c, W / 2, Y + 9, a * k), C('120803'))
    p.fillPath(en(c, W / 2, Y, a * k), g)


def pintar(p, W, H, e):
    t, q, zo = e['t'], e['clic'], _medidas(W)[0]
    cx, cy = _centro_texto(W)
    p.setPen(Qt.PenStyle.NoPen)
    if e['modo'] == 'reposo' or q < .26:                         # GO, en la sombra
        k = (1 + .015 * math.sin(t * 1.9)) * (1 + .07 * e['encima'])
        if q > 0:
            k *= 1 - .12 * sua(q / .03) + .20 * sua(tr(q, .03, .09)) - 1.1 * sua(tr(q, .09, .25)) ** 1.5
        if k > .01:
            c, w, h = letra('GO', 250)
            p.fillPath(en(c.translated(-w / 2, -h / 2), cx, cy, k * zo, g=60 * sua(tr(q, .09, .25))), _oro(cy - h / 2 * zo, cy + h / 2 * zo))
    if e['modo'] != 'reposo' and q > .20 and e['fin'] < PUNTO:   # el tanto por ciento
        k = muelle(q - .20, 2.4, 7) * (1 + .07 * temb(e['paso_t'], 2.6, 7))
        if e['modo'] == 'trabaja' and e['k'] == 1:
            k *= 1 + .02 * e['voz']
        g, y, frio = 0.0, cy, 0.0
        if e['fin'] > 0:                                         # cae con el agujero
            z = _derrumbe(e)
            k *= math.exp(-(z ** 2.6 * 4.6 - .16 * math.sin(z * math.pi) * (1 - z))) * (1 - sua((z - .82) / .18))
            g, y = -math.degrees(z * z * 3), mez(cy, 540 - SUBE * 1080 * sua(z), sua(z * 3))
        if e['modo'] == 'error':
            frio = sua(e['error'] / .6)
            k *= 1 - .06 * muelle(e['error'], 1.6, 5)
        c, w, h = letra(str(e['pct']), 272)
        h0 = letra('0', 272)[2]
        c2, w2, _ = letra('%', 92)
        ancho = w + 12 + w2
        k *= min(1.0, 490 / ancho) * zo
        p.fillPath(en(c.translated(-ancho / 2, -h0 / 2), cx, y, k, g=g), _oro(y - h0 / 2 * k, y + h0 / 2 * k, frio))
        p.fillPath(en(c2.translated(-ancho / 2 + w + 12, -h0 / 2), cx, y, k, g=g), C('FFC46B') if not frio else C('A8705C'))
    if e['fin'] > BUM:
        rotulo(p, [x.strip() for x in e['palabras'] if x.strip()][:4] or ['Listo'], e['fin'] - BUM, W)
