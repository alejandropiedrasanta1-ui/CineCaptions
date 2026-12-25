# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/enjambre.py — v6.14, «Enjambre»: 42 000 brasas que forman GO, las cifras del %, la figura de cada paso y al final el fotograma del vídeo.
"""
El vuelo entero se calcula en la tarjeta gráfica: cada partícula lleva de dónde sale, a dónde va, cuándo sale y cuánto tarda (VERT_P), y aquí solo se sube su
grupo cuando CAMBIA de forma (una cifra, la figura del paso, el retrato). Entre medias no se toca nada: la figura se mueve sola con el tiempo (`mueve` en el shader).

    grupos      cifras (ND, por casillas: si cambian las unidades solo vuelan las de las unidades) · figura del paso (NF) · bandadas sueltas (NB)
    figuras     0 claqueta · 1 voz · 2 cerebro · 3 «Aa» · 4 altavoz · 5 línea de tiempo · 6 GO · 7 GO estallando · 8 cifras · 9 retrato · 10 bandada
    destinos    al cambiar, cada partícula va a la que le toca por orden espacial (`orden`): por eso es una bandada y no un fundido
Las formas se muestrean de máscaras de Qt al arrancar. Con calidad baja se dibuja solo el principio de cada grupo (van barajados), con puntos más gordos.
"""
import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QImage, QPainter, QPainterPath, QPainterPathStroker, QTransform
from PySide6.QtOpenGL import QOpenGLBuffer, QOpenGLVertexArrayObject

from go_vivo.metal import Letra, Subtitulo, recorte

NOMBRE = 'Enjambre'
BRILLO, UMBRAL, VINETA, GRANO = 0.55, 0.95, 0.30, 0.018
F32 = np.float32
ND, NF, NB = 26000, 12000, 4000                      # cifras, figura del paso, bandadas
NM = ND + NF
SUELO, CENTRO = -.345, .035
ESPERA = .40                                         # el 100 % se lee un momento antes del remolino
VUELTA = 2 * math.pi / .05                           # el tiempo del shader da la vuelta aquí: todas las frecuencias son múltiplos de 0,05 y no se nota
CAMPOS = 28                                          # números por partícula (siete vec4, ver VERT_P)
RET_ALTO, RET_CY = .70, .035                         # el retrato: 9:16

FRAG = r'''
float ez(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
vec3 escena(vec2 uv){
 float hz=-.30, F=uFin-.40, f=ez(0.,1.1,F), mal=ez(.05,.8,uError);
 vec3 brasa=mix(mix(vec3(1.,.20,.05),vec3(1.,.52,.16),uProg),vec3(.9,.10,.04),mal);
 // la sala: una pared en penumbra y un suelo pulido que recibe la luz del enjambre
 vec2 q=uv-vec2(0.,.05); float r=length(q*vec2(.62,1.));
 vec3 c=vec3(.0125,.0060,.0062)+brasa*(.030+.012*uVoz*uTrab+.012*uEncima*(1.-uTrab))*exp(-r*r*7.)*(1.-.75*mal)+vec3(.02,.006,.004)*exp(-r*2.2);
 vec3 su=vec3(.010,.0050,.0050)+brasa*.075*exp(-pow(uv.x*1.35,2.)*2.)*exp(-pow((uv.y+.365)*9.,2.))*(1.-.45*mal);
 su*=1.-.62*exp(-pow(uv.x*2.1,2.)*2.)*exp(-pow((uv.y+.352)*34.,2.))*(1.-mal);                                    // la sombra de contacto
 c=mix(c,su,smoothstep(hz+.012,hz-.05,uv.y)*.92);
 // el golpe: un destello y un anillo que corre por la sala
 if(uClic>0.&&uClic<3.){ float d=length(uv-vec2(.04,.0)); c+=vec3(1.,.55,.22)*2.2*exp(-uClic*13.)*exp(-d*6.)+vec3(1.,.45,.15)*.42*exp(-uClic*5.5)*exp(-pow((d-uClic*1.9)*16.,2.)); }
 if(F>0.) c=c*mix(1.,.80,f)+vec3(1.,.6,.25)*.05*exp(-pow((F-.95)*5.,2.))*exp(-r*r*5.);
 vec3 a=texture(uAntes,vUv).rgb; return c+max(a-c,vec3(0.))*.52; }                                                // la estela: lo que queda del cuadro anterior
'''
ESTELA = .52

VERT_P = r'''#version 330 core
layout(location=0) in vec4 aA;                       // de dónde sale (x, y, z) y de qué figura
layout(location=1) in vec4 aAx;                      // los datos de esa figura
layout(location=2) in vec4 aB;                       // a dónde va y a qué figura
layout(location=3) in vec4 aBx;
layout(location=4) in vec4 aN;                       // la normal de su sitio nuevo y su talla
layout(location=5) in vec4 aR;                       // dos azares, cuándo sale y cuánto tarda
layout(location=6) in vec4 aC;                       // el color de la foto (retrato)
uniform float uT,uReloj,uClic,uFin,uError,uVoz,uProg,uEncima,uPT,uEsc,uK,uTrab,uEspejo,uGordo,uLuz,uGiro,uNor,uTalla; uniform vec2 uRes,uRaton;
out vec4 vC;
const float SUELO=-.345,CENTRO=.035,PI=3.14159265,CAM=1.75;
float ez(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float bote(float t,float a){return t<0.?0.:a*exp(-t*13.)*abs(sin(t*24.));}
vec3 rizo(vec3 p,float k){ vec3 a=p.xyz*k+vec3(uT*.9,1.3-uT*.7,4.1+uT*.5); vec3 s=sin(a),c=cos(a); return vec3(s.z+c.y,s.x+c.z,s.y+c.x); }     // sin divergencia: el aire las lleva en remolinos

// dónde está ahora mismo el punto P de la figura f; b = cuánto brilla
vec3 mueve(vec3 P,float f,vec4 x,out float b){
 b=1.;
 if(f<.5){                                                                                      // claqueta: golpea al llegar y luego cada 2,8 s
  float t=mod(max(uPT-.62,0.),2.8), g=uPT<.62?uPT-.36:(t>1.95?t-1.95:9.); float a=uPT<.62?.16*(1.-ez(.26,.36,uPT)):.13*ez(.7,1.5,t)*(1.-ez(1.86,1.95,t));
  if(x.x>.5){ a+=bote(g,.05); vec2 o=vec2(-.60,CENTRO+.235),q=P.xy-o; P.xy=o+mat2(cos(a),sin(a),-sin(a),cos(a))*q; }
  if(g>0.&&g<8.){ P.y-=.009*exp(-g*12.); b=1.+.9*exp(-g*9.); } }
 else if(f<1.5){                                                                                // la voz: barras que salen de la cifra hacia fuera
  float X=abs(P.x), h=abs(sin(X*17.-uT*13.)*.6+sin(X*41.+P.x*9.-uT*21.)*.4)*(.35+.65*uVoz), en=exp(-pow(X/.62,4.))*.9+.12; bool hueco=X<.47;
  P.y=CENTRO+x.x*((hueco?.172:0.)+x.y*(.016+en*h*(hueco?.17:.24))); b=1.05; }
 else if(f<2.5){
  if(x.x>.5){ float n=floor(uPT*7.)*4.+x.z,u=x.y*17.,i=floor(u); float r=mix(h11(i+n*19.1),h11(i+1.+n*19.1),fract(u))-.5;       // chispas de un hemisferio al otro
   P=vec3(-.50+x.y,CENTRO+(x.z<1.5?1.:-1.)*(.165+.03*mod(x.z,2.)+.050*sin(x.y*PI))+r*.05*min(1.,8.*x.y*(1.-x.y)),.01); b=1.7; }
  else b=1.+1.1*exp(-pow((abs(P.x)-.50-mod(uPT*.9,.5))*14.,2.)); }
 else if(f<3.5) b=x.x>.5?1.15:.9;
 else if(f<4.5){                                                                                // altavoz
  if(x.x<.5){ P.xy=vec2(-.72,CENTRO)+(P.xy-vec2(-.72,CENTRO))*(1.+.07*uVoz); }
  else { float on=exp(-pow(((x.x-1.)/3.+.1-mod(uPT*3.4,1.35))*4.2,2.)),r=.16+.10*x.x+x.z+.022*on; P.xy=vec2(.27,CENTRO)+r*vec2(cos(x.y),sin(x.y)); b=.55+1.5*on; } }
 else if(f<5.5){                                                                                // línea de tiempo: los clips caen y encajan; luego el cabezal pasa y saltan a su paso
  float v=fract(uPT/3.2),X=mix(-.80,.80,v);
  if(x.x<1.5){ float q=clamp((uPT-.02-x.y)/.36,0.,1.),s=(v-(x.z+.80)/1.6)*3.2; if(uPT<.7) s=-1.;
   P.y+=abs(cos(q*2.5*PI))*pow(1.-q,1.6)*.34+(s>0.&&s<.7?.034*exp(-s*6.)*abs(sin(s*13.)):0.); b=.62+1.*exp(-pow((x.z-X)*5.,2.)); }
  else { P.x+=X-aR.x*.012; b=2.4*smoothstep(0.,.05,v)*smoothstep(1.,.95,v); } }
 else if(f<7.5){                                                                                // GO: respira a oleadas y de vez en cuando una ráfaga le levanta plumas
  float ola=sin(P.x*6.5+P.y*3.-uT*4.2),fr=-1.1+mod(uReloj,6.5)*.75,ra=exp(-pow((P.x-fr)*6.,2.))*step(aR.x,.30);
  P+=aN.xyz*(.0085*ola+.010*uEncima)+ra*(vec3(.02,.045,.05)*(.4+aR.y)+.035*rizo(P,6.3));
  if(f>6.5){ vec3 d=P-vec3(.04,CENTRO-.035,.06); float r=length(d)+.02,fz=(1.5*exp(-r*2.1)+.45)*(.45+1.1*aR.y),k=(1.-exp(-3.4*max(uClic,0.)))/3.4;                 // el estallido
   P+=(d/r*fz*vec3(2.3,1.5,1.)+vec3(0.,.30*aR.x,(aR.x-.25)*1.5*exp(-r*2.5))+.8*rizo(P,6.3)*ez(0.,.3,uClic))*k; } }
 else if(f<8.5) P+=aN.xyz*(.0028*sin(P.x*9.+P.y*4.-uT*5.));
 else if(f>9.5){                                                                                // bandadas: cada pájaro sigue a su guía con retraso; de ahí salen las cintas
  float B=P.x,q=uT-P.y*.9,a=uT*(1.15+.20*B)-P.y*.9*(1.15+.20*B)+B*2.1,ab=1.+.5*sin(q*2.6+B),R=min(.72+.10*B,uRes.x/uRes.y*.5-.02);
  P=vec3(R*cos(a)+.10*sin(q*2.3+B),CENTRO+(.16+.07*B)*sin(a+B*1.7)+.06*sin(q*3.1+B*2.),-.10+.48*sin(a))+x.xyz*ab; }
 if(f<5.5||(f>7.5&&f<8.5)) P=vec3(0.,CENTRO,0.)+(P-vec3(0.,CENTRO,0.))*uEsc;                    // ventanas estrechas
 return P; }

vec3 rampa(float x){ x=clamp(x,0.,1.);
 vec3 a=mix(vec3(.10,.006,.004),vec3(.55,.035,.010),clamp(x/.22,0.,1.)); a=mix(a,vec3(1.22,.17,.022),clamp((x-.22)/.23,0.,1.)); a=mix(a,vec3(1.70,.50,.07),clamp((x-.45)/.23,0.,1.));
 a=mix(a,vec3(1.95,.92,.20),clamp((x-.68)/.18,0.,1.)); return mix(a,vec3(2.15,1.42,.52),clamp((x-.86)/.14,0.,1.)); }

void main(){
 float bA,bB,s=clamp((uReloj-aR.z)/aR.w,0.,1.),k=1.-pow(1.-s,3.),F=uFin-.40,esp=0.,br,vuelo; vec3 P;
 bool ret=aB.w>8.5&&aB.w<9.5; float raro=step(aR.x,.18);
 vec3 A=mueve(aA.xyz,aA.w,aAx,bA);
 if(ret){                                                                                       // el final: un embudo y, de abajo arriba, cada una a su sitio
  float g=7.*F+7.5*F*F*min(1.,1.6-F*.3),a=aBx.y+g*(1.25-.55*aBx.x),R=.035+.33*pow(aBx.x,1.35)+(aR.y-.5)*.055;
  vec3 em=vec3(R*cos(a)+.05*sin(aBx.x*5.+uT*6.),SUELO+.015+.66*aBx.x+.012*sin(a*2.),R*sin(a));
  float u=ez(.02+.07*aR.x,.27+.07*aR.x,F); P=mix(A,em,u)+.05*rizo(A,6.3)*sin(PI*u);
  esp=ez(.42+aBx.w,.62+aBx.w,F); vec3 B=aB.xyz;
  if(aBx.z>0.){ float w=aBx.z*pow(sin(uT*1.+B.y*9.+aR.x*1.4),2.)*ez(.9,1.8,F); B+=vec3(sign(B.x)*w*(.075+.04*sin(B.y*23.+uT*1.3)),w*(.03+.09*sin(B.y*11.+uT*.8+B.x*4.)),w*.30*(aR.y-.5)); }   // del filete se escapan unas cuantas y vuelven
  P=mix(P,B,esp); br=1.; vuelo=1.-esp; }
 else {
  vec3 B=mueve(aB.xyz,aB.w,aBx,bB); float am=sin(PI*s),L=length(B-A);
  P=mix(A,B,k)+am*min(L,.5)*((.10+.34*raro)*rizo(mix(A,B,.5),6.3)+vec3(0.,0.,.10+.5*raro));
  br=mix(bA,bB,k); vuelo=aB.w>9.5||(aB.w>6.5&&aB.w<7.5)?1.:am*step(.004,L); }
 if(aB.w>5.5&&aB.w<6.5){ vec2 d=P.xy-uRaton; float r=length(d)+.01,m=exp(-r*r/.0060)*uEncima; P+=vec3(d/r*.030,.10)*m; }                                      // el ratón las aparta
 // si falla: se les va la fuerza, caen y quedan en un montón de rescoldos
 float mal=ez(.05,.85,uError);
 if(uError>0.){ float t=max(0.,uError-.22*aR.x-.05),y=P.y-2.6*t*t; float x=mix(P.x,P.x*.50+.42*(h11(aR.x*917.+aR.y*431.)-.5)*(.35+aR.x),ez(0.,.55,t)), m=SUELO+.008+.165*exp(-x*x*11.)*aR.y*aR.y+.012*aR.x;
  P=vec3(x,max(y,m),mix(P.z,(aR.y-.5)*.22,ez(0.,.5,t))); vuelo=mix(vuelo,0.,mal); }
 P.y=max(P.y,SUELO+(SUELO-P.y)*.45*step(P.y,SUELO));
 // luz, perspectiva y profundidad de campo
 float c=cos(uGiro),q=sin(uGiro); vec3 X=vec3(c*P.x+q*P.z,P.y,-q*P.x+c*P.z),N=vec3(c*aN.x+q*aN.z,aN.y,-q*aN.x+c*aN.z);
 float lam=clamp(dot(N,normalize(vec3(-.42,.72,.55))),0.,1.),contra=clamp(.9-N.z,0.,1.)*clamp(N.x*.8+.2,0.,1.);
 float som=.5+.5*sin(P.x*9.+sin(P.y*13.+uT)*1.5-uT*2.)*cos(P.z*8.+P.y*7.);
 float luz=mix(.13+lam+.35*contra,.30+.45*som,vuelo); bool fig=aB.w<5.5,ave=aB.w>9.5;
 float calor=.24+.22*uProg+luz*.42+vuelo*.07+(aR.y-.5)*.10-(.03+.13*uProg)*vuelo-(fig?.13:0.)-(ave?.10:0.)+.05*uEncima*(1.-uTrab);
 calor=mix(calor,.10+.22*aR.y*aR.y+.05*sin(uT*1.5+aR.x*6.),mal);
 vec3 col=rampa(calor)*(.30+.85*luz)*mix(1.,.62,mal);
 float pe=CAM/max(CAM-X.z,.25),base=(ave?5.6:4.8)*(.82+.42*aR.y)*mix(1.,aN.w,ret?0.:1.)*pe*mix(1.,uEsc,(fig||(aB.w>7.5&&aB.w<8.5))?1.:0.),coc=clamp(abs(X.z-.03)-.055,0.,1.2)*46.*pe,al=ave?.55:fig?.80*br:.84;
 if(ret&&aC.a>0.){ float ll=exp(-pow((F-.42-aBx.w-.24)*9.,2.))*.8; col=mix(col,aC.rgb*(1.+ll),esp); al=mix(al,uNor,esp); base=mix(base,uTalla*(.94+.12*aR.y),esp); coc*=1.-esp; }
 if(ave&&F>0.) al*=mix(1.,smoothstep(.20,.27,abs(X.x*pe)),ez(.4,.8,F))*mix(1.,.8,ez(.4,.8,F));                    // las bandadas pasan por detrás del vídeo
 if(ave) al*=1.-.75*mal;
 base*=uGordo; float ta=base+coc; al*=(base/ta)*(base/ta)*uLuz; vec2 S=X.xy*pe;
 if(uEspejo>.5){ float h=clamp(P.y-SUELO,0.,1.); S.y=(SUELO-(P.y-SUELO)*.55)*pe; float t2=ta*1.5+4.+h*26.; al*=(ta/t2)*(ta/t2)*1.30*mix(1.,.45,esp)*exp(-h*4.2); ta=t2; }     // el suelo pulido: del revés, borroso y perdiéndose
 vC=vec4(col,al); gl_PointSize=max(ta*uK,1.5); if(ta*uK<1.5) vC.a*=ta*uK*ta*uK/2.25; gl_Position=vec4(S.x*2.*uRes.y/uRes.x,S.y*2.,0.,1.); }
'''
FRAG_P = '#version 330 core\nin vec4 vC; out vec4 o; void main(){ vec2 d=gl_PointCoord-.5; float r=dot(d,d)*4.; o=vec4(vC.rgb*vC.a*exp(-r*4.5)*(1.-smoothstep(.64,1.,r)),1.); }'


# ---------------------------------------------------------------- de un trazado de Qt a puntos con volumen
ESC = 900                                            # la máscara: píxeles por unidad


def _letras(txt, letra, cap, cx=0., cy=0.):
    """El texto como trazado, con la altura de mayúscula `cap` y el centro en cx, cy."""
    f = letra.fuente(400, txt)
    p = QPainterPath()
    p.addText(0, 0, f, txt)
    ch = QFontMetricsF(f).capHeight()
    return QTransform().translate(cx, cy).scale(cap / ch, -cap / ch).translate(-p.boundingRect().center().x(), ch / 2).map(p)


def _trazo(p, ancho):
    s = QPainterPathStroker()
    s.setWidth(ancho)
    s.setCapStyle(Qt.PenCapStyle.RoundCap)
    s.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return s.createStroke(p)


def _rr(x, y, w, h, r):
    p = QPainterPath()
    p.addRoundedRect(QRectF(x - w / 2, y - h / 2, w, h), r, r)
    return p


def _poli(*pts):
    p = QPainterPath(QPointF(*pts[0]))
    for a in pts[1:]:
        p.lineTo(*a)
    return p


def _mascara(ps, margen):
    """Los trazados pintados en una imagen justa: la máscara 0..1 y la esquina de arriba a la izquierda en unidades."""
    ps = ps if isinstance(ps, list) else [ps]
    b = ps[0].boundingRect()
    for x in ps[1:]:
        b = b.united(x.boundingRect())
    w, h = int(b.width() * ESC) + 2 * margen, int(b.height() * ESC) + 2 * margen
    im = QImage(w, h, QImage.Format.Format_Grayscale8)
    im.fill(0)
    q = QPainter(im)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    x0, y0 = b.left() - margen / ESC, b.bottom() + margen / ESC
    q.scale(ESC, -ESC)
    q.translate(-x0, -y0)
    for x in ps:
        q.fillPath(x, QColor('white'))
    q.end()
    return np.frombuffer(im.constBits(), np.uint8).reshape(h, im.bytesPerLine())[:, :w].astype(F32) / 255, x0, y0


def _borroso(a, r):
    """Tres pasadas de caja: casi una gaussiana."""
    for _ in range(3):
        for _ in (0, 1):
            c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)), mode='edge'), axis=1, dtype=np.float64)
            a = ((c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)).astype(F32).T
    return a


def _reparte(m, n, azar):
    """n puntos por igual (panal con un poco de temblor) dentro de la máscara."""
    s = math.sqrt(float(m.sum()) / n / .866) * .992
    for _ in range(12):
        f, c = np.arange(0, m.shape[0], s * .866), np.arange(0, m.shape[1], s)
        X, Y = np.meshgrid(c, f)
        X = (X + (np.arange(len(f)) % 2)[:, None] * s * .5 + azar.normal(0, .16 * s, X.shape)).ravel()
        Y = (Y + azar.normal(0, .16 * s, Y.shape)).ravel()
        d = m[np.clip(Y, 0, m.shape[0] - 1).astype(int), np.clip(X, 0, m.shape[1] - 1).astype(int)] > .5
        X, Y = X[d], Y[d]
        if len(X) >= n:
            i = azar.permutation(len(X))[:n]
            return X[i], Y[i]
        s *= .985
    i = azar.integers(0, len(X), n)
    return X[i], Y[i]


def forma(p, n, grueso=.05, cantos=.24, almohada=9, semilla=3):
    """(3, n) puntos, (3, n) normales y la talla de punto que la cubre: cara abombada y cantos. `p`: trazado, lista de trazados o (máscara, x0, y0)."""
    azar = np.random.default_rng(semilla)
    m, x0, y0 = p if isinstance(p, tuple) else _mascara(p, 3 * almohada + 4)
    b = _borroso(m, almohada)
    gy, gx = np.gradient(b)
    nc = int(n * cantos)
    x, y = _reparte(m, n - nc, azar)
    if nc:
        by, bx = np.nonzero((m > .5) & (np.abs(_borroso(m, 2) - .62) < .16))
        i = azar.integers(0, len(bx), nc)
        x, y = np.concatenate([x, bx[i] + azar.random(nc) - .5]), np.concatenate([y, by[i] + azar.random(nc) - .5])
    ix, iy = np.clip(x, 0, m.shape[1] - 1).astype(int), np.clip(y, 0, m.shape[0] - 1).astype(int)
    h, g1, g2 = b[iy, ix], gx[iy, ix], gy[iy, ix]
    alto = np.sqrt(np.clip((h - .42) / .58, 0, 1))
    z, g, caida = grueso * (.35 + .65 * alto), np.hypot(g1, g2) + 1e-6, 1 - alto
    nn = np.stack([-g1 / g * caida, g2 / g * caida, np.sqrt(np.clip(1 - caida ** 2, .02, 1))])
    if nc:
        z[-nc:] = azar.uniform(-grueso, grueso * .45, nc)
        nn[:, -nc:] = -g1[-nc:] / g[-nc:], g2[-nc:] / g[-nc:], np.full(nc, .12)
    talla = min(1.45, max(.62, math.sqrt(float(m.sum()) / (n - nc)) * 1080 / ESC / 2.35))
    return np.stack([x0 + x / ESC, y0 - y / ESC, z]).astype(F32), nn.astype(F32), talla


def orden(P):
    """Orden espacial: franjas por x y, dentro de cada una, por y. Dos nubes en el mismo orden se corresponden casi sin cruces."""
    n = P.shape[1]
    c = np.empty(n, np.int32)
    c[np.argsort(P[0], kind='stable')] = np.arange(n) * max(8, int(math.sqrt(n) * .8)) // n
    return np.lexsort((P[1], c))


# ---------------------------------------------------------------- las figuras de los pasos: puntos, normales, datos para `mueve` y talla
def _junta(*partes):
    """[(P, N, talla, datos (4,) o (4, n))…] → una sola figura."""
    P, N, X, K = [], [], [], []
    for p, n, k, x in partes:
        x = np.asarray(x, F32)
        P.append(p), N.append(n), X.append(np.repeat(x[:, None], p.shape[1], 1) if x.ndim == 1 else x), K.append(np.full(p.shape[1], k, F32))
    return np.concatenate(P, 1), np.concatenate(N, 1), np.concatenate(X, 1), np.concatenate(K)


def _claqueta():
    C, n2 = CENTRO, 4800
    marco, rayas = _rr(0, C + .270, 1.20, .070, .014), QPainterPath()
    for i in range(-1, 8):
        x = -.66 + i * .19
        rayas.addPolygon([QPointF(x, C + .235), QPointF(x + .095, C + .235), QPointF(x + .155, C + .305), QPointF(x + .06, C + .305)])
    return _junta((*forma([_trazo(_rr(0, C - .030, 1.20, .48, .05), .017), _trazo(_poli((-.59, C + .145), (.59, C + .145)), .010)], NF - n2, .018, 0, 5), (0, 0, 0, 0)),
                  (*forma([rayas.intersected(marco), _trazo(marco, .009)], n2, .018, 0, 5), (1, 0, 0, 0)))


def _voz():
    azar, k = np.random.default_rng(5), 61
    bx = np.linspace(-.80, .80, k)[np.arange(NF) % k]
    a, r = azar.random(NF) * 6.283, np.sqrt(azar.random(NF)) * .0052
    lado, u = np.where(azar.random(NF) < .5, -1, 1), azar.random(NF)
    P = np.stack([bx + np.cos(a) * r, CENTRO + lado * (np.where(np.abs(bx) < .47, .172, 0) + u * .09), np.sin(a) * .0052]).astype(F32)      # (la altura la pone `mueve`; aquí, para ordenar)
    N = np.stack([np.cos(a), np.zeros(NF), np.abs(np.sin(a)) + .4]).astype(F32)
    return _junta((P, N, 1., np.stack([lado, u, np.zeros(NF), np.zeros(NF)])))


def _cerebro():
    azar, n2 = np.random.default_rng(11), 2200         # pliegues de verdad: ruido filtrado en banda, que hace laberintos
    w, h = int(.44 * ESC), int(.64 * ESC)
    X, Y = np.meshgrid(.44 + np.arange(w) / ESC, CENTRO + .32 - np.arange(h) / ESC)
    x, y = X - .652, Y - CENTRO
    rx = np.where(x > 0, .180, .148)
    dentro = np.hypot(x / rx, y / .275) < .97 + .035 * np.abs(np.sin(np.arctan2(y / .275, x / rx) * 5.5 + .4))
    u = azar.normal(0, 1, (h, w)).astype(F32)
    b1, b2 = _borroso(u, 15), _borroso(u, 25)
    v = b1 / b1.std() - b2 / b2.std() * .92
    m = (dentro & (np.abs(v) > .30 * v.std())).astype(F32)
    p, n, k = forma((m, .44, CENTRO + .32), (NF - n2) // 2, .034, .10, 6)
    q, o = p * np.array([[-1], [1], [1]], F32), n * np.array([[-1], [1], [1]], F32)          # el otro hemisferio, en espejo
    c = np.stack([np.ones(n2), azar.random(n2), azar.integers(0, 4, n2), np.zeros(n2)])
    return _junta((p, n, k, (0, 0, 0, 0)), (q, o, k, (0, 0, 0, 0)), (np.stack([c[1] - .5, CENTRO + np.where(c[2] < 1.5, .2, -.2), np.zeros(n2)]).astype(F32), np.tile(np.array([[0], [0], [1]], F32), (1, n2)), .9, c))


def _aa():
    """La caja de texto con sus tiradores y una A y una a que van cambiando de letra: tres versiones de la misma figura."""
    n2, C = 4600, CENTRO
    tira = [_rr(x, y, .034, .034, .004) for x in (-.49, 0, .49) for y in (C - .19, C + .19)] + [_rr(x, C, .034, .034, .004) for x in (-.49, .49)]
    caja = (*forma([_trazo(_rr(0, C, .98, .38, .001), .008)] + tira, NF - n2, .012, 0, 4), (0, 0, 0, 0))
    out = []
    for archivo, cap in (('InstrumentSerif-Regular.ttf', .30), ('Yellowtail-Regular.ttf', .27), ('Poppins-ExtraBold.ttf', .26)):
        le = Letra(_fuentes() / archivo)
        out.append(_junta(caja, *((*forma(_letras(c, le, cap, x, C), n2 // 2, .03, 0, 7), (1, 0, 0, 0)) for c, x in (('A', -.685), ('a', .685)))))
    return out


def _altavoz():
    azar, C, n1 = np.random.default_rng(9), CENTRO, 4300
    c = _poli((-.84, C + .072), (-.745, C + .072), (-.60, C + .185), (-.60, C - .185), (-.745, C - .072), (-.84, C - .072), (-.84, C + .072))
    n2 = NF - n1
    cual = azar.choice(3, n2, p=np.array([.26, .36, .46]) / 1.08)
    an = azar.uniform(-.74, .74, n2)
    gr = azar.uniform(-1, 1, n2) * .0125 * np.sqrt(np.clip(1 - np.clip(np.abs(an) - .70, 0, 1) * 8, 0, 1))
    R = .26 + .10 * cual + gr
    P = np.stack([.27 + R * np.cos(an), C + R * np.sin(an), np.sqrt(np.clip(.0125 ** 2 - gr ** 2, 0, 1))]).astype(F32)
    return _junta((*forma([c, _trazo(c, .024)], n1, .04, .2, 9), (0, 0, 0, 0)), (P, np.stack([gr / .0125, np.zeros(n2), np.ones(n2)]).astype(F32), 1., np.stack([cual + 1, an, gr, np.zeros(n2)])))


def _pista():
    azar, C, n2 = np.random.default_rng(4), CENTRO, 1100
    clips = [(x, C + y, w) for y, li in ((.290, ((-.62, .36), (-.16, .50), (.34, .44), (.72, .22))), (.214, ((-.50, .56), (.04, .46), (.52, .44))), (-.225, ((-.66, .28), (-.22, .54), (.27, .38), (.66, .30))))
             for x, w in li]
    tot, cae, partes, quedan = sum(w for _, _, w in clips), azar.permutation(len(clips)) / len(clips) * .24, [], NF - n2
    for i, (x, y, w) in enumerate(clips):
        n = quedan if i == len(clips) - 1 else int((NF - n2) * w / tot)
        quedan -= n
        partes.append((*forma(_rr(x, y, w - .02, .054, .013), n, .022, .2, 5), (1, cae[i], x, 0)))
    cab = azar.random(n2) < .30
    px = np.where(cab, azar.uniform(-.022, .022, n2), azar.uniform(-.003, .003, n2))
    py = np.where(cab, C + .366 - azar.random(n2) * .036 * (1 - np.abs(px) / .024), C - .27 + azar.random(n2) * .61)
    partes.append((np.stack([px, py, np.full(n2, .05)]).astype(F32), np.tile(np.array([[0], [0], [1]], F32), (1, n2)), .9, (2, 0, 0, 0)))
    return _junta(*partes)


def _fuentes():
    from sfx_rules import base_recursos
    return base_recursos() / 'fonts'


# ---------------------------------------------------------------- el retrato
def _luz(c):
    """Color de pantalla → el que, tras el acabado del motor, se ve igual."""
    y = np.clip(c, 0, .87) ** 2.2
    a, b = 2.51 - 2.43 * y, .03 - .59 * y
    return (-b + np.sqrt(b * b + .56 * a * y)) / (2 * a) / .85


def _muestra(im, n, w, h, cy, r):
    """n puntos en panal sobre un rectángulo de esquinas redondas, cada uno con el color de la imagen: puntos, colores y la separación."""
    im = im.convertToFormat(QImage.Format.Format_RGB888)
    iw, ih = im.width(), im.height()
    a = np.frombuffer(im.constBits(), np.uint8).reshape(ih, im.bytesPerLine())[:, :iw * 3].reshape(ih, iw, 3).astype(F32) / 255
    s = math.sqrt(w * h / n / .866) * .99
    while True:
        gx, gy = np.arange(s / 2, w, s), np.arange(s / 2, h, s * .866)
        X, Y = np.meshgrid(gx, gy)
        X, Y = (X + (np.arange(len(gy)) % 2)[:, None] * s * .5).ravel(), Y.ravel()
        dx, dy = np.abs(X - w / 2) - w / 2 + r, np.abs(Y - h / 2) - h / 2 + r
        ok = (np.hypot(np.clip(dx, 0, 9), np.clip(dy, 0, 9)) < r) & (X < w)
        if ok.sum() <= n:
            break
        s *= 1.002
    i = np.r_[np.nonzero(ok)[0], np.random.default_rng(1).choice(np.nonzero(ok)[0], n - int(ok.sum()))]           # (las pocas que sobran, repetidas)
    X, Y = X[i], Y[i]
    c = a[np.clip(Y / h * ih, 0, ih - 1).astype(int), np.clip(X / w * iw, 0, iw - 1).astype(int)]
    rx, ry = (X / w - .5) / .38, (Y / h - .40) / .30
    return np.stack([X - w / 2, cy + h / 2 - Y, .055 * np.exp(-(rx ** 2 + ry ** 2))]).astype(F32), _luz(c).T.astype(F32), s


def _retrato(im, n=NM):
    """El fotograma (o, sin él, el logo) hecho de puntos y un filete de oro alrededor: puntos, colores, separación y cuánto se escapa cada uno."""
    nb, w = int(n * .063), RET_ALTO * 9 / 16
    if im is not None:
        a, c, s = _muestra(im, n - nb, w, RET_ALTO, RET_CY, .035)
    else:
        from sfx_rules import base_recursos
        logo = QImage(str(base_recursos() / 'logo_cinecaptions.png'))
        a, c, s = _muestra(logo if not logo.isNull() else QImage(8, 8, QImage.Format.Format_RGB32), n - nb, .27, .27, RET_CY + .10, .058)
        c = c * .62
    b, _, _ = forma(_trazo(_rr(0, RET_CY, w + .014, RET_ALTO + .014, .042), .0045), nb, .004, 0, 2)
    azar = np.random.default_rng(2)
    sue = np.r_[np.zeros(n - nb), (azar.random(nb) < .27) * (.25 + azar.random(nb) ** 2)]
    return np.concatenate([a, b], 1), np.concatenate([c, np.tile(np.array([[1.9], [.85], [.20]], F32), (1, nb))], 1), s, sue.astype(F32)


# ---------------------------------------------------------------- el módulo
class _E:
    """Lo que hay en la tarjeta y en qué está el enjambre."""
    formas = None                                    # (se calculan una vez por sesión)
    datos = vao = vbo = prog = letra = sub = ret = imagen = None
    modo, base, k, version, vista, pct, t_cifra, t_fig, t_letra, nuevo, clic, cal = '', 0., -1, 0, None, -1, 0., 0., 0., True, -9., 1.


S = _E
CASILLAS = {1: ((0, 18000), (18000, ND)), 2: ((0, 8800), (8800, 17600), (17600, ND)), 3: ((0, 4600), (4600, 11600), (11600, 18600), (18600, ND))}      # qué partículas hacen cada signo


def _signo(ch, n):
    """Un signo suelto (centrado en 0) hecho con n puntos."""
    k = (ch, n)
    if k not in S.formas:
        S.formas[k] = forma(_letras(ch, S.letra, .27, 0, CENTRO), n, .050, .24, 9, 3 + ord(ch))
    return S.formas[k]


def _preparar():
    if S.formas is None:
        S.formas = {'go': forma(_letras('GO', S.letra, .40, 0, CENTRO + .01), NM, .075, .30, 13), 0: _claqueta(), 1: _voz(), 2: _cerebro(), 4: _altavoz(), 5: _pista()}
        S.formas.update({(3, i): f for i, f in enumerate(_aa())})
        f = S.letra.fuente(400, '0')
        fm = QFontMetricsF(f)
        S.formas['ancho'] = {ch: fm.horizontalAdvance(ch) / fm.capHeight() * .27 for ch in '0123456789%'}
        for ch in '0123456789':
            _signo(ch, CASILLAS[2][0][1])
        _signo('%', ND - CASILLAS[2][2][0])


def iniciar(motor):
    S.letra = Letra(_fuentes() / 'Inter-Black.ttf')
    S.sub = Subtitulo(S.letra, 352, 210, 104, '#FFF4DF', '#FFC23C', QColor(12, 4, 2, 34))
    _preparar()
    S.ret, S.imagen = None, None
    S.prog = motor.programa(VERT_P, FRAG_P, NOMBRE)
    azar = np.random.default_rng(7)
    D = np.zeros((NM + NB, CAMPOS), F32)
    D[:, 20:22] = azar.random((NM + NB, 2))
    i, g = np.arange(NM, NM + NB), azar.normal(0, 1, (NB, 3))
    cola = azar.random(NB) ** 1.4 * .95                  # las bandadas no cambian nunca: guía, retraso y desvío de cada pájaro
    D[i, 0], D[i, 1], D[i, 3] = azar.integers(0, 3, NB), cola, 10
    D[i, 4:7] = g * np.array([.035, .024, .05]) * (.35 + cola)[:, None]
    D[i, 8:16], D[i, 16:20], D[i, 22:24] = D[i, 0:8], (0, .3, .9, 1), (-9, 1)
    S.datos = D
    S.vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
    S.vbo.create()
    S.vbo.bind()
    S.vbo.allocate(D.tobytes(), D.nbytes)
    S.vao = QOpenGLVertexArrayObject()
    S.vao.create()
    S.vao.bind()
    S.prog.bind()
    for j in range(7):
        S.prog.enableAttributeArray(j)
        S.prog.setAttributeBuffer(j, 0x1406, j * 16, 4, CAMPOS * 4)
    S.vao.release()
    S.vbo.release()
    reiniciar()


def reiniciar():
    S.modo, S.k, S.version, S.vista, S.nuevo = '', -1, 0, None, True


def foto(motor, imagen):
    S.imagen, S.ret = None if imagen is None or imagen.isNull() else recorte(imagen, 540, 960), None
    if S.k > 0:
        _revela(S.cal)
    if S.modo == 'final':
        S.modo = 'otra foto'


def zona_go(W, H):
    return W / 2, H / 2 - CENTRO * H, 330


def _sube(a, b):
    S.vbo.bind()
    S.vbo.write(a * CAMPOS * 4, S.datos[a:b].tobytes(), (b - a) * CAMPOS * 4)
    S.vbo.release()


def _manda(a, b, P, N, X, talla, figura, reloj, sale=.05, tarda=.30, sitio=None):
    """Las partículas a:b salen de donde están hacia la forma P, cada una a la que le toca; `sale` y `tarda` en segundos (sale 0 y tarda 0: ya están allí)."""
    D = S.datos[a:b]
    if sitio is None:
        o, d = orden(D[:, 8:11].T), orden(P)
        d = d[np.argsort(np.arange(b - a) // 14 + D[:, 20] * .99)]                     # barajado de cerca: con menos calidad el primer tramo sigue cubriendo toda la forma
        sitio = np.empty(b - a, np.int64)
        sitio[o] = d
    if tarda:
        D[:, 0:8] = D[:, 8:16]
        D[:, 22], D[:, 23] = reloj + sale * D[:, 21], tarda * (.85 + .3 * D[:, 21] + .35 * (D[:, 20] < .18))
    else:
        D[:, 22], D[:, 23] = -9, 1
    D[:, 8:11], D[:, 11], D[:, 16:19] = P[:, sitio].T, figura, N[:, sitio].T
    D[:, 12:16] = 0 if X is None else X[:, sitio].T
    D[:, 19] = talla if np.isscalar(talla) else talla[sitio]
    if not tarda:
        D[:, 0:8] = D[:, 8:16]
    _sube(a, b)
    return sitio


def _cifras(n, reloj, primera):
    """Pone el número n: solo vuelan las casillas cuyo signo cambia."""
    s = f'{n}%'
    cas = CASILLAS[len(s) - 1]
    k = .88 if len(s) == 4 else 1.                        # (el 100 %, algo menor: cabe donde las demás)
    an = [k * S.formas['ancho']['0'] * (.72 if ch == '1' and len(s) == 4 else 1.) for ch in s[:-1]] + [k * S.formas['ancho']['%']]
    x = -sum(an) / 2
    vista = {}
    for ch, w, (a, b) in zip(s, an, cas):
        vista[(a, b)] = (ch, round(x, 4))
        if S.vista is None or S.vista.get((a, b)) != vista[(a, b)]:
            P, N, talla = _signo(ch, b - a)
            P = P * k + np.array([[x + w / 2], [CENTRO * (1 - k)], [0]], F32)
            _manda(a, b, P, N, None, talla * k, 8, reloj, .06, .34 if primera else .27)
        x += w
    S.vista = vista


def _avanza(e, cal):
    """Mira en qué está el GO y, si toca otra forma, la manda."""
    if S.nuevo:
        S.base, S.nuevo = e['t'], False
    reloj, c, fin = e['t'] - S.base, e['clic'], e['fin'] - ESPERA
    if 0 <= c < S.clic and S.modo != 'go':               # otro GO sin haber pasado por el reposo
        S.modo, S.vista, S.k = '', None, -1
    S.clic = c
    if S.modo != 'final':
        S.cal = cal
    if e['modo'] == 'reposo':
        if S.modo != 'go':
            P, N, talla = S.formas['go']
            _manda(0, NM, P, N, None, talla, 6, reloj, 0, 0, np.random.default_rng(1).permutation(NM))
            S.modo, S.vista, S.k = 'go', None, -1
        return reloj
    if S.modo in ('', 'go'):
        if S.modo == '':
            P, N, talla = S.formas['go']
            _manda(0, NM, P, N, None, talla, 6, reloj, 0, 0, np.random.default_rng(1).permutation(NM))
        S.datos[:NM, 3] = S.datos[:NM, 11] = 7                                       # el mismo GO, estallando
        _sube(0, NM)
        S.modo = 'estalla'
    if S.modo == 'estalla' and c > .20:
        S.modo, S.t_cifra = 'trabaja', -9.
    if S.modo == 'trabaja' and e['modo'] != 'error':
        if S.vista is None or (e['pct'] != S.pct and (reloj - S.t_cifra > .42 or e['modo'] == 'final')):        # (como mucho dos cambios por segundo: siempre se puede leer)
            _cifras(e['pct'], reloj, S.vista is None)
            S.pct, S.t_cifra = e['pct'], reloj
        k = e['k']
        if k != S.k:
            S.k, S.version, S.t_fig, S.t_letra = k, 0, reloj, reloj
            if k:
                _revela(cal)
            f = S.formas[(3, 0) if k == 3 else k]
            _manda(ND, NM, *f, k, reloj, .05, .26)
        elif k == 3 and reloj - S.t_letra > 1.5:
            S.version, S.t_letra = (S.version + 1) % 3, reloj
            _manda(ND, NM, *S.formas[(3, S.version)], 3, reloj, .10, .34)
    if fin >= 0 and S.vista is not None and (S.modo in ('trabaja', 'estalla', 'otra foto') or S.modo == 'final' and abs(cal - S.cal) > .08):
        _final(cal, S.modo in ('otra foto', 'final'))
        S.modo = 'final'
    return reloj


def _final(cal, ya):
    """El embudo y el retrato: altura y ángulo de cada una en el remolino según dónde está; luego su punto de la foto, por filas."""
    D, az = S.datos[:NM], S.datos[:NM, 20:22].T
    ven = np.zeros(NM, bool)                             # las que se dibujan con esta calidad: la foto se reparte entre ellas, sin huecos
    for a, b in _tramos()[:-1]:
        ven[a:a + int((b - a) * cal)] = True
    P, C, _, sue = _revela(cal)
    n = P.shape[1]
    if not ya:
        Q = D[:, 8:11].T
        h = np.empty(NM, F32)
        h[np.argsort(Q[1] + (az[1] - .5) * .5)] = np.arange(NM) / NM
        D[:, 0:8] = D[:, 8:16]
        D[:, 12], D[:, 13] = h, np.arctan2(Q[2], Q[0]) + (az[0] - .5) * 2.4
    o, d = orden(np.stack([D[ven, 12], np.cos(D[ven, 13]) * (.1 + D[ven, 12])])), orden(P[[1, 0]])
    sitio = np.random.default_rng(3).integers(0, n, NM)
    sitio[np.nonzero(ven)[0][o]] = d
    D[:, 8:11], D[:, 11] = P[:, sitio].T, 9
    D[:, 14], D[:, 15] = sue[sitio], .40 * np.clip((P[1, sitio] - RET_CY) / RET_ALTO + .5, 0, 1) + .07 * az[1]
    D[:, 16:20], D[:, 22:24] = (0, 0, 1, 1), (-9, 1)
    D[:, 24:27], D[:, 27] = C[:, sitio].T, 1
    S.cal = cal
    _sube(0, NM)


def _revela(cal):
    """El retrato con tantos puntos como partículas se dibujan (con el 100 % puesto). Se calcula antes del final, para que no dé un tirón."""
    n = sum(int((b - a) * cal) for a, b in (*CASILLAS[3], (ND, NM)))
    if S.ret is None or S.ret[0].shape[1] != n:
        S.ret = _retrato(S.imagen, n)
    return S.ret


def _tramos():
    """Los grupos que se dibujan, cada uno barajado: con menos calidad basta con el principio de cada uno."""
    return [*(CASILLAS[len(S.vista) - 1] if S.vista else ((0, ND),)), (ND, NM), (NM, NM + NB)]


def _giro(t, f):
    """La vuelta de todo el conjunto: así se le ve el volumen."""
    return .20 * math.sin(t * .8) * (1 - _ez(0, .5, f)) - .14 * _ez(.6, 1.6, f) * math.cos((f - 2.) * .9)


def _ez(a, b, x):
    x = max(0., min(1., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def dibujar_gl(motor, e):
    g, q = motor.g, S.prog
    f, cal = e['fin'] - ESPERA, max(.30, min(1., e['calidad']))
    reloj = _avanza(e, cal)
    if S.modo == 'final':
        cal = S.cal
    en_go = e['trab'] <= 0 and e['modo'] == 'reposo'
    giro = _giro(e['t'], f) * (1. if en_go else .55) * (1 - _ez(0, .8, e['error']))
    px = S.ret[2] * 1080 if S.ret else 3.                                            # la separación de los puntos del retrato
    talla = px * 1.95
    motor.vao.release()
    S.vao.bind()
    q.bind()
    motor.uniformes(q, uT=e['t'] % VUELTA, uReloj=reloj, uClic=e['clic'], uFin=e['fin'], uError=e['error'], uVoz=e['voz'], uProg=e['prog'], uEncima=e['encima'], uPT=reloj - S.t_fig,
                    uEsc=min(1., (motor.W / motor.H / 2 - .055) / .86), uK=motor.k, uTrab=e['trab'], uGordo=1 / math.sqrt(cal), uGiro=giro, uNor=px * px * .88 / (.1745 * talla * talla), uTalla=talla * math.sqrt(cal),
                    uLuz=1. if motor.n == 0 else 1 - ESTELA, uRaton=e['raton'], uRes=(motor.tam[0], motor.tam[1]), uEspejo=0.)
    g.glEnable(0x0BE2)
    g.glBlendFunc(1, 1)
    g.glEnable(0x8642)
    tramos = _tramos()
    for a, b in tramos:
        g.glDrawArrays(0, a, int((b - a) * cal))
    motor.uniformes(q, uEspejo=1.)
    for a, b in tramos[:-1]:
        g.glDrawArrays(0, a, int((b - a) * cal * .32))
    g.glDisable(0x0BE2)
    S.vao.release()


def pintar(p, W, H, e):
    f = e['fin'] - ESPERA
    S.sub.preparar(e['palabras'])
    if f > 1.08:
        g = _giro(e['t'], f)
        p.save()
        p.translate(W / 2 + math.sin(g) * .05 * H, H / 2 + (.205 if S.imagen is not None else .15) * H)
        p.scale(math.cos(g), 1)
        S.sub.pintar(p, e['palabras'], f - 1.08)
        p.restore()
