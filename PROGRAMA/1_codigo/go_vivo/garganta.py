# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/garganta.py — v6.14: «Garganta»: la voz como espacio, un túnel de láminas de papel cuyo contorno es la onda, a contraluz.
"""
En reposo las láminas respiran y GO está al fondo, contra la luz. Al pulsar, la cámara cae por el hueco de la O. Mientras trabaja viaja sin fin: cada lámina es la voz de
hace un instante, las barras de la onda se pliegan y se vuelven las palabras del vídeo, y cada paso cambia la forma del túnel (flor, círculo, cuadrado, rombo, 16:9 y 9:16).
Al terminar se aplana de golpe y se levanta, como un libro desplegable, el fotograma del usuario (recortado si trae canal alfa; si no, en un marco troquelado) con sus palabras.

Dónde está cada lámina y cada palabra se calcula aquí, en doble precisión: el shader solo las dibuja, así que puede pasar horas viajando. La escena va en un lienzo
propio que encoge con la calidad; GO, la cifra y el subtítulo se componen después, siempre nítidos.
"""
import math
import threading
import unicodedata

import numpy as np
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter, QPainterPath
from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat

from go_vivo import recurso
from go_vivo.motor import CAB, GL, MAIN, VERT, suave

NOMBRE = 'Garganta'
BRILLO, UMBRAL, VINETA, GRANO = 0.24, 1.15, 0.32, 0.020
FRAG = 'vec3 escena(vec2 uv){ return vec3(0.); }'                            # (todo lo dibuja dibujar_gl en su propio lienzo)

LAMINAS, SEPARA = 13, .21
# las formas del túnel (medio ancho, medio alto, esquina, giro) y su lóbulo de flor: el reposo y los seis pasos
FORMAS = ((.50, .50, .50, 0, 0), (.49, .49, .49, 0, .075), (.52, .52, .52, 0, 0), (.45, .45, .07, 0, 0), (.42, .42, .06, math.pi / 4, 0), (.64, .37, .06, 0, 0), (.325, .56, .06, 0, 0))
CERRADA = (.60, .030, .030, 0, 0)                                           # al fallar, la garganta se cierra
LOGO = (.215, .61, .085, 0.0)                                               # sin fotograma, la tarjeta con el logo (medio ancho, alto, esquina, recorte)
RANURAS = 5                                                                 # palabras que pueden ir a la vez por el túnel
ALTURAS = (.215, -.205, -.215, .205, .22, -.21)
FILA_W, FILA_H, ALCANCE = 512, 128, 16                                      # cada palabra, un campo de distancias

_hilo = threading.local()                                                   # el túnel del motor que está dibujando en este hilo

PAPEL = r'''
const vec3 VINO=vec3(.075,.006,.020), GRANA=vec3(.36,.030,.050), CORAL=vec3(.86,.150,.090), MELO=vec3(1.,.42,.22), CREMA=vec3(1.,.80,.58);
float sat(float x){return clamp(x,0.,1.);}
float sua(float x){x=sat(x);return x*x*(3.-2.*x);}
vec3 tono(float x){x=sat(x)*4.; return x<1.?mix(VINO,GRANA,x):x<2.?mix(GRANA,CORAL,x-1.):x<3.?mix(CORAL,MELO,x-2.):mix(MELO,CREMA,x-3.);}
float fibra(vec2 p,float n){ vec2 q=p*324.+n*17.3; return ruido(q)*.45+ruido(q*vec2(.22,1.6)*.7+9.)*.35+ruido(q*.12)*.35; }
'''

ESCENA = PAPEL + r'''
uniform vec4 uLam[13],uFor[13],uFas[13],uCen[13],uPal[5],uPal2[5],uFig,uOnda; uniform vec3 uLuz,uFoco; uniform vec2 uVivo;
uniform float uFinal,uQ,uCa,uFondo,uZoom,uNoche,uVozT,uRayos,uCal,uGoS; uniform int uCero;

float hueco(vec2 p,int i){
 vec4 S=uFor[i]; p=rot(S.w)*(p-uCen[i].xy); float a=atan(p.y,p.x); vec2 q=abs(p)-S.xy+S.z; float d=length(max(q,0.))+min(max(q.x,q.y),0.)-S.z;
 if(uCen[i].w!=0.) d-=uCen[i].w*cos(5.*a+uFas[i].w);
 return d-uLam[i].w*(sin(a*6.+uFas[i].x)*.52+sin(a*11.-uFas[i].y)*.34+sin(a*18.+uFas[i].z)*.20); }

// ---- palabras de papel que nacen de la onda: barras -> letras
float amort(float x){return 1.-exp(-7.*x)*cos(11.*x);}
vec4 palabra(vec2 uv,out float zw){
 zw=99.; vec4 r=vec4(0.); int NS=uCal<.6?4:7; const float alt=.250, larg=1.;
 for(int w=uCero;w<5;w++){ vec4 W=uPal[w],V=uPal2[w]; float lado=W.y; if(V.x<.004||lado*uv.x<-.02) continue; float zc=W.x; vec3 U=vec3(.5234,0.,-lado*.8521), N=vec3(-lado*.8521,0.,-.5234);
  vec3 C=vec3(lado*.300,W.w,zc), rd=vec3(uv,1.); float dn=dot(rd,N); if(abs(dn)<1e-3) continue; float af=0.,ac=0.; vec3 cf=vec3(0.),cc=vec3(0.);
  for(int s=0;s<NS;s++){ float prof=float(s)*.0455/float(NS); float t=dot(C-N*prof,N)/dn; if(t<.12) continue; vec3 P=rd*t-(C-N*prof); vec2 l=vec2(dot(P,U)/larg+.5,P.y/alt+.5); if(l.x<.01||l.x>.99||l.y<.02||l.y>.98) continue;
   float xr=(l.x-.5)/max(V.w*.5,.05); // -1..1 a lo largo de la palabra
   float av=sat((1.62-zc)*1.7-.42*(xr*.5+.5))*V.y; float m=0.,pli=1.; if(av>0.){ m=amort(av*1.2); pli=mix(.12,1.,amort(max(av*1.25-.02,0.))); }
   vec2 lt=vec2(l.x,.5+(l.y-.5)/max(pli,.05)); float dL=lt.y<.01||lt.y>.99?-.2:(textureLod(uTex0,vec2(lt.x,1.-(W.z+1.-clamp(lt.y,.01,.99))/4.),0.).r-.5)*.25;
   const float cel=.036; float ix=floor(l.x/cel); float hb=.05+.30*abs(sin(V.z-ix*.61)*sin(V.z*.41-ix*.23+1.))*(1.-.5*xr*xr)+.04*uVozT; vec2 qb=vec2(mod(l.x,cel)-cel*.5,l.y-.5)*vec2(4.,1.); qb=abs(qb)-vec2(.040,hb); float dB=-(length(max(qb,0.))+min(max(qb.x,qb.y),0.)-.02); if(abs(xr)>1.02) dB=-.2;
   // (el canto es el máximo de las capas, no la suma: sumando, los bordes salen dentados)
   float d=mix(dB,dL,sat(m)); float px=1.3*t/uRes.y/alt/max(abs(dn),.25); float a=smoothstep(-px,px,d)*V.x; float lz=sat(1.25-zc*.10); if(a>.01) zw=min(zw,t+.001);
   if(s==0){ af=a; if(a>.01){ cf=mix(CREMA*1.02,MELO*1.15,mod(W.z,2.)*.75)*(.62+.40*sat(l.y))*(.9+.2*fibra(l*vec2(4.,1.)*.25,W.z)); cf*=mix(.55,1.,sat(pli))*lz*(.65+.45*smoothstep(.0,.05,d)); } if(a>.98) break; }
   else if(a>ac+.02){ ac=a; cc=mix(CORAL*.85,GRANA*.8,float(s)/float(NS))*(1.-.5*smoothstep(px*3.,px,d))*lz; if(a>.98) break; } }
  if(max(af,ac)>.01){ r=vec4(cc*ac*(1.-af)+cf*af,ac+af-ac*af); if(r.a>.5) break; }
 }
 return r; }

// ---- lo que se levanta al final: el recorte de la persona o una tarjeta (uFig: medio ancho, alto, esquina, 1 = recorte)
float figura(vec2 l){
 if(uFig.w>.5){ vec2 k0=vec2(l.x/.80+.5,l.y/.68), k=clamp(k0,vec2(.012),vec2(.988)); return (textureLod(uTex1,k,0.).a-.5)*.2+length((k0-k)*vec2(.80,.68)); }
 vec2 q=abs(l-vec2(0.,uFig.y*.5))-vec2(uFig.x,uFig.y*.5)+uFig.z; return length(max(q,0.))+min(max(q.x,q.y),0.)-uFig.z; }
vec3 retrato(vec2 l){ vec2 k=uFig.w>.5?vec2(l.x/.80+.5,l.y/.68):vec2(l.x/uFig.x*.5+.5,l.y/uFig.y); return pow(textureLod(uTex1,k,max(0.,log2(800./(uFig.y*uRes.y)))).rgb,vec3(2.2)); }
// un papel con bisagra en y=yb: tumbado hacia la cámara (fi>0) o de pie (0)
vec2 dePie(vec2 uv,float zj,float yb,float fi){ float s=.62*sin(fi),c=cos(fi); float v=(zj*uv.y-yb)/max(c+uv.y*s,.02); return vec2((zj-v*s)*uv.x,v); }

vec3 escena(vec2 uv){
 float f=uFinal,q=sat(uQ); uv*=uZoom; vec3 col=vec3(0.); float T=1.,r=length(uv);
 float zw=99.; vec4 pw=vec4(0.); if(uVivo.x>.004&&abs(uv.y)>.04) pw=palabra(uv,zw)*uVivo.x; bool puesto=pw.a<.004;
 float dPrev=-1.,zPrev=.3,th=mix(.045,.011,q);
 for(int i=uCero;i<13;i++){
  vec4 A=uLam[i]; float z=A.x; if(z<=0.) break; float prof=uCen[i].z;
  vec2 p=uv*z; float d=hueco(p,i), d2=hueco(uv*(z+th),i), px=1.1*z/uRes.y;
  if(!puesto&&zw<z){ col+=T*pw.rgb; T*=1.-pw.a; puesto=true; }
  float aF=smoothstep(-px,px,d), aP=smoothstep(-px,px,d2)*(1.-aF);
  if(aF+aP>.002){
   vec3 base=tono(A.z); float fb=uCal<.6?.55:fibra(p-uCen[i].xy,A.y); float som=smoothstep(0.,mix(.20,.055,q),-dPrev*z/zPrev);
   float amb=mix(.42+.62*prof,.95,q); vec3 cF=base*amb*(.86+.28*fb)*mix(.20,1.,som);
   cF+=mix(CORAL*vec3(1.,.8,.8),uLuz,.20+.35*prof)*uFondo*exp(-max(d,0.)*mix(19.,46.,q))*mix(.10+.34*prof,.06,q)*(.8+.4*fb);   // el papel deja pasar la luz junto al corte
   cF+=mix(MELO,CREMA,q)*uFondo*smoothstep(.0055,.0,abs(d-.004))*mix(.06+.30*prof,.16+.25*sat(dot(normalize(p+1e-4),vec2(.6,-.7))),q);
   float gr=sat(-d/max(d2-d,1e-4));                                         // el canto, más claro hacia el fondo
   vec3 cP=mix(mix(tono(A.z+.16)*(.55+.75*gr),uLuz*(.80+.35*gr),(.10+.62*prof)*(.45+.55*gr))*uFondo,mix(base,CREMA,.45)*(.62+.35*sat(-p.y+.3)),q);
   col+=T*(aF*cF+aP*cP); T*=(1.-aF)*(1.-aP); }
  dPrev=d; zPrev=z; if(T<.004) break; }
 if(!puesto){ col+=T*pw.rgb; T*=1.-pw.a; }
 // ---- la luz del fondo
 vec2 ce=uv-uFoco.xy; vec3 bg=mix(uLuz*1.15,mix(vec3(1.,.88,.70)*1.5,vec3(1.,.52,.24)*1.35,uCa),exp(-dot(ce,ce)*60.))*uFondo;
 if(q>0.){ float fb=fibra(uv,3.); vec3 bf=mix(MELO*.98,CREMA*1.12,smoothstep(.42,.05,length(uv-vec2(.0,.08))))*(.92+.14*fb); bf*=mix(.45,1.,smoothstep(0.,.07,-dPrev)); bg=mix(bg,bf,q); }
 col+=T*bg;
 // rayos: la luz pasa entre las letras de GO
 if(q<.98&&uRayos>.004){ float s=0.,w=1.,wt=0.; int N=uCal<.6?6:16; float j=h21(gl_FragCoord.xy); for(int i=0;i<N;i++){ float k=(float(i)+j)/float(N); vec2 b=uv*mix(1.,.10,k); float en=smoothstep(.02,-.02,length(b-uFoco.xy)-uFoco.z); vec2 cu=b/uGoS/vec2(.44,.22)+.5; float go=uCa<.3&&cu.x>0.&&cu.x<1.&&cu.y>0.&&cu.y<1.?smoothstep(.48,.52,texture(uTex2,cu).r):0.; s+=en*(1.-go)*w; wt+=w; w*=pow(.95,16./float(N)); } s/=wt; col+=vec3(1.,.36,.15)*s*s*uRayos*exp(-r*1.6)*(1.-q); }
 col*=1.-uNoche*.55;
 // ---- el desplegable
 if(f>.28){
  const float yb=-.292; const float OF[4]=float[4](.075,.046,.016,0.);
  for(int j=0;j<4;j++){ float fj=float(j), x=(f-.30-fj*.075)/.75; if(x<=0.) continue; float le=1.-exp(-5.2*x)*cos(8.5*x); float fi=(1.-le)*1.40+.012*uVivo.y*fj; float zj=.985-.022*fj; vec2 l=dePie(uv,zj,yb,fi); float of=OF[j]; if(uFig.w<.5&&j<3) of+=.0045*sin(atan(l.y-uFig.y*.5,l.x)*(j==2?44.:26.)+fj*2.); float d=max(figura(l)-of,-l.y);
   vec2 ls=dePie(uv+vec2(-.012,.020),zj,yb,fi); float ds=max(figura(ls)-of,-ls.y-.02); col*=1.-.50*smoothstep(.040,-.030,ds)*sat(x*4.);
   float px=1.4/uRes.y, a=smoothstep(px,-px,d); if(j==3&&uFig.w>.5) a=smoothstep(.004,-.004,figura(l))*step(0.,l.y);
   vec3 cc; float fb=fibra(l,fj*5.); if(j<3){ cc=(j==0?GRANA*1.25:j==1?CORAL*1.05:CREMA*1.12)*(.90+.18*fb); cc+=CREMA*.25*smoothstep(.004,.0,abs(d+.003)); }
   else { cc=retrato(l); cc=mix(vec3(dot(cc,vec3(.3,.6,.1))),cc,1.10)*vec3(1.04,.97,.92)*(.95+.09*fb); cc+=vec3(1.,.50,.28)*.12*smoothstep(-.030,0.,d); }
   cc*=mix(1.,.30,sat(abs(fi)*.75)); col=mix(col,cc,a); }
  // la orilla: ondas de papel, de lado a lado, que sujetan la figura y el subtítulo
  for(int j=0;j<5;j++){ float fj=float(j), x=(f-.42-fj*.07)/.6; if(x<=0.) continue; float le=1.-exp(-5.5*x)*cos(9.*x); float yo=mix(-.66,j<3?-.108-.021*fj:-.300-.052*(fj-2.)*1.35,le); vec2 p=uv*(.96-.012*fj); float am=j<3?1.:.55; float on=am*(.020*sin(p.x*(13.+3.*fj)+fj*2.+uOnda.x)+.012*sin(p.x*37.-fj*3.-uOnda.y)*(.6+.8*uOnda.z));
   float d=p.y-yo-on; col*=1.-(j<3?.42:.20)*smoothstep(.052,.0,d)*sat(x*4.)*step(0.,d);
   float a=smoothstep(.0014,-.0014,d), fb=fibra(p,fj*3.+1.); vec3 cc=(j==0?MELO*.95:j==1?CORAL*.85:GRANA*(j==2?.62:j==3?.50:.38))*(.88+.22*fb); cc+=mix(CREMA,MELO,.5)*(j<3?.40:.05)*smoothstep(.005,.0,abs(d+.002)); col=mix(col,cc,a); }
 }
 // la caída: fogonazo cálido
 return col+vec3(1.,.55,.32)*uOnda.w*exp(-r*2.5); }
void main(){ vec2 uv=(vUv-.5)*vec2(uRes.x/uRes.y,1.); oCol=vec4(max(escena(uv),0.),1.); }
'''

# la escena (que puede venir pequeña) al lienzo del motor y, encima, en papel grueso y nítido: GO, la cifra y el subtítulo
COMPONER = PAPEL + r'''
uniform sampler2D uEscena,uGoT,uCifra,uSub; uniform vec2 uPx; uniform vec4 uGo,uNum,uCaja[4]; uniform float uPop[4]; uniform float uFino,uHaySub,uLod; uniform int uNS;     // (el nivel de las texturas va a mano: dentro de estos bucles la tarjeta no sabe calcularlo)
vec3 cara(vec3 c,vec2 uv){return c*(.90+.16*fibra(uv,8.));}
vec3 escena(vec2 uv){ vec3 c=texture(uEscena,vUv).rgb;
 if(uFino>0.){ vec3 m=(texture(uEscena,vUv+vec2(uPx.x,0.)).rgb+texture(uEscena,vUv-vec2(uPx.x,0.)).rgb+texture(uEscena,vUv+vec2(0.,uPx.y)).rgb+texture(uEscena,vUv-vec2(0.,uPx.y)).rgb)*.25; c=max(c+(c-m)*uFino,0.); }
 // GO, a contraluz: uGo = desplazamiento, escala, centro de la O, visible
 if(uGo.w>.5){ float s=uGo.y, px=.5/(uRes.y*s*.22)*4., a0=0.,al=0.; vec3 cc=vec3(0.); for(int i=0;i<uNS;i++){ float k=float(i)/float(uNS-1); vec2 g=vec2((uv.x*(1.+k*.045)-uGo.x)/s+uGo.z,uv.y*(1.+k*.045)/s)/vec2(.44,.22)+.5; if(g.x<0.||g.x>1.||g.y<0.||g.y>1.) continue; float a=smoothstep(.5-px,.5+px,textureLod(uGoT,g,0.).r); if(i==0){ a0=a; if(a>.98) break; } else al=max(al,a); } c=mix(c,mix(vec3(1.5,.60,.27),CORAL,.3),al); c=mix(c,cara(vec3(.032,.0016,.0065),uv),a0); }
 // la cifra: uNum = x, y, escala, giro
 if(uNum.z>.01){ vec2 q=rot(uNum.w)*(uv-uNum.xy)/uNum.z; if(abs(q.x)<.40&&abs(q.y)<.23){ const vec2 R=vec2(.7111,.3556); vec2 k0=q/R+.5; float so=textureLod(uCifra,k0+vec2(-.008,.045),4.6).a, so2=textureLod(uCifra,k0+vec2(-.004,.022),2.8).a; c*=(1.-.62*so)*(1.-.35*so2);
   float a0=0.,al=0.,ks=0.; vec3 cc=vec3(0.); for(int i=0;i<uNS;i++){ float k=float(i)/float(uNS-1); vec2 g=(q*(1.+k*.05)+vec2(0.,.024*k))/R+.5; if(g.x<0.||g.x>1.||g.y<0.||g.y>1.) continue; float a=textureLod(uCifra,g,uLod).a; if(i==0){ a0=a; if(a>.004) cc=cara(vec3(1.,.868,.70)*1.12*(.80+.26*smoothstep(.45,.98,textureLod(uCifra,g,2.6).a)),uv)*(.90+.35*sat(q.y*1.6+.35)); if(a>.98) break; } else if(a>al+.02){ al=a; ks=k; } } c=mix(c,mix(CORAL,GRANA*.9,ks)*(.75+.5*sat(-q.y*2.+.4)),al); c=mix(c,cc,a0); } }
 // el subtítulo: cada palabra se levanta desde su línea (uCaja = x0, x1, línea de base, alto)
 if(uHaySub>.5&&uv.y<-.06){ const vec2 O=vec2(-.66,-.40), R=vec2(1.32,.33); for(int w=0;w<4;w++){ vec4 b=uCaja[w]; float r=uPop[w]; if(r<=.02||uv.x<b.x-.03||uv.x>b.y+.03||uv.y<b.z-b.w*.45||uv.y>b.z+b.w*1.35) continue;
   vec2 e=vec2(.75+.25*r,r), ce=vec2((b.x+b.y)*.5,b.z); vec2 q=(uv-ce)/e+ce; vec4 so=textureLod(uSub,(q+vec2(-.004,.010)-O)/R,2.6); if(q.x>b.x-.02&&q.x<b.y+.02) c*=1.-.55*so.a*sat(r);
   float a0=0.,al=0.,ks=0.; vec3 cc=vec3(0.); for(int i=0;i<uNS;i++){ float k=float(i)/float(uNS-1); vec2 g=(uv+vec2(.004*k,.0125*k)-ce)/e+ce; if(g.x<b.x-.004||g.x>b.y+.004) continue; vec4 t=textureLod(uSub,(g-O)/R,uLod); if(i==0){ a0=t.a; if(t.a>.004) cc=cara(pow(t.rgb,vec3(2.2))*1.30,uv); if(t.a>.98) break; } else if(t.a>al+.02){ al=t.a; ks=k; } } c=mix(c,mix(CORAL*.9,VINO*1.6,ks),al); c=mix(c,cc,a0); } }
 return c; }
'''


# ---------------------------------------------------------------- letras y texturas
_familias = {}


def _letra(px, peso=700, txt=''):
    if 'clash' not in _familias:
        i = QFontDatabase.addApplicationFont(str(recurso('clash.ttf')))
        _familias['clash'] = (QFontDatabase.applicationFontFamilies(i) or ['Arial'])[0]
    f = QFont(_familias['clash'])
    f.setWeight(QFont.Weight(peso))
    f.setPixelSize(max(6, int(px)))
    if not _propia(txt, f):                                                 # otro alfabeto: la suplente (nombrarla siempre cuesta 2 s al arrancar)
        f.setFamilies(['Segoe UI', 'Arial'])
        f.setWeight(QFont.Weight.Black if peso > 650 else QFont.Weight.Bold)

    return f


def _propia(txt, f=None):
    """¿Tiene nuestra letra todos los signos de este texto?"""
    f = QFont(f or _letra(20))
    f.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)                   # (sin esto, la pregunta carga todas las letras del equipo: 3 s)
    m = QFontMetricsF(f)
    return all(m.inFontUcs4(ord(ch)) for ch in txt if not ch.isspace())


def _lienzo(w, h):
    im = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    return im, p


def _pixeles(im):
    """Copia (h, w, 4) de una imagen de 32 bits (la memoria de Qt no sobrevive a la imagen)."""
    w, h = im.width(), im.height()
    return np.frombuffer(im.constBits(), np.uint8).reshape(h, im.bytesPerLine())[:, :w * 4].reshape(h, w, 4).copy()


def _alfa(im):
    return _pixeles(im)[:, :, 3]


def _distancia(dentro, R):
    """Distancia con signo en px (positiva dentro), exacta hasta R: el mínimo por filas y luego por columnas."""
    def lejos(sem):
        g = np.where(sem, np.float32(0), np.float32(1e6))
        for eje in (0, 1):
            q = np.pad(g, [(R, R) if i == eje else (0, 0) for i in (0, 1)], constant_values=np.float32(1e6))
            n, h = g.shape[eje], g.copy()
            for d in range(1, R + 1):
                for s in (R + d, R - d):
                    np.minimum(h, (q[s:s + n] if eje == 0 else q[:, s:s + n]) + np.float32(d * d), out=h)
            g = h
        return np.minimum(np.sqrt(g), R)
    return lejos(~dentro) - lejos(dentro)


def _alisar(a, veces, n):
    for _ in range(veces):
        for eje in (0, 1):
            q = np.pad(a, [(n // 2, n // 2) if i == eje else (0, 0) for i in (0, 1)], mode='edge')
            a = sum(np.take(q, range(i, i + a.shape[eje]), axis=eje) for i in range(n)) / n
    return a


def _campo(im, R, ancho=3):
    """Un dibujo (su alfa) como campo de distancias en gris: 0,5 es el borde. `ancho`: cuánto se alisa el contorno."""
    return (np.clip(_alisar(np.clip(_distancia(_alfa(im) > 127, R) / R * .5 + .5, 0, 1), 2, ancho), 0, 1) * 255 + .5).astype(np.uint8)


def _gris(a):
    h, w = a.shape
    a = np.ascontiguousarray(a)
    return QImage(a.data, w, h, w, QImage.Format.Format_Grayscale8).copy()


def _dibujo_go():
    """GO como campo de distancias (se acerca tanto que una imagen normal se vería borrosa). 0,44 x 0,22 del alto. Devuelve (imagen, dónde cae el centro de la O)."""
    im, p = _lienzo(512, 256)
    f = _letra(236 / 1080 * 256 / .22)
    path, o = QPainterPath(), QPainterPath()
    path.addText(QPointF(0, 0), f, 'GO')
    o.addText(QPointF(QFontMetricsF(f).horizontalAdvance('G'), 0), f, 'O')
    c = path.boundingRect().center()
    p.translate(256 - c.x(), 128 - c.y())
    p.fillPath(path, QColor(255, 255, 255))
    p.end()
    return _gris(_campo(im, 20, 5)), (o.boundingRect().center().x() - c.x()) / 256 * .22


def _dibujo_cifra(txt):
    """El % con números de ancho fijo (no bailan). 768x384 = 0,711 x 0,356 del alto."""
    im, p = _lienzo(768, 384)
    k, path, x = 384 / 1080 / .3556, QPainterPath(), 0.0
    px = (300 if len(txt) < 3 else 246) * k
    f = _letra(px)
    m = QFontMetricsF(f)
    ancho = max(m.horizontalAdvance(d) for d in '0123456789') * .95
    for d in txt:
        path.addText(QPointF(x + (ancho - m.horizontalAdvance(d)) / 2, 0), f, d)
        x += ancho
    path.addText(QPointF(x + px * .02, -px * .365), _letra(px * .42, 600), '%')
    b = path.boundingRect()
    p.translate(384 - b.center().x(), 192 - b.center().y())
    p.fillPath(path, QColor(255, 255, 255))
    p.end()
    return im


def _fila_palabra(txt):
    """Una palabra del túnel (campo de distancias de 512x128) y lo que ocupa de ancho (0..1)."""
    im, p = _lienzo(FILA_W, FILA_H)
    px = 95.0
    largo = QFontMetricsF(_letra(px, 700, txt)).horizontalAdvance(txt)
    f = _letra(px * min(1.0, 470 / max(1.0, largo)), 700, txt)
    path = QPainterPath()
    path.addText(QPointF(0, 0), f, txt)
    b = path.boundingRect()
    p.translate(FILA_W / 2 - b.center().x(), FILA_H / 2 + QFontMetricsF(f).xHeight() / 2)
    p.fillPath(path, QColor(255, 255, 255))
    p.end()
    return _campo(im, ALCANCE), b.width() / FILA_W


def _limpias(palabras):
    return [str(q).strip() for q in palabras if str(q).strip()][:4] or ['✓']


def _dibujo_subtitulo(palabras):
    """El subtítulo del final (1,32 x 0,33 del alto, desde x=-0,66 y=-0,40) y la caja de cada palabra: (x0, x1, línea de base, alto)."""
    pal, k = _limpias(palabras), 1.0
    W, H, u = 1426, 356, 1080.0
    im, p = _lienzo(W, H)
    cajas, techo = [], None
    uno = len(pal) == 1
    lineas = [(pal, 164, -.300)] if uno else [(pal[:-1], 92, -.224), (pal[-1:], 144, -.330)]
    for n, (grupo, px, base) in reversed(list(enumerate(lineas))):          # (de abajo arriba: la primera línea se apoya en lo que mida la segunda)
        junto = ''.join(grupo)
        px *= 1.0 if _propia(junto) else .78                                # (chino, árabe…: sus letras son más altas que nuestras mayúsculas)
        largo = QFontMetricsF(_letra(px, 700, junto)).horizontalAdvance(' '.join(grupo))
        f = _letra(px * min(1.0, 1120 / max(1.0, largo)), 700, junto)
        m = QFontMetricsF(f)
        hueco, anchos = m.horizontalAdvance(' ') * 1.25, [m.horizontalAdvance(q) for q in grupo]
        x = -(sum(anchos) + hueco * (len(grupo) - 1)) / 2
        if n == 0 and techo is not None:
            base = max(base, techo + (m.descent() * .55 + 14) / u)
        orden = list(range(len(grupo)))
        if any(unicodedata.bidirectional(ch) in ('R', 'AL') for ch in junto):
            orden.reverse()                                                 # árabe y hebreo: la primera, a la derecha
        sitio = {}
        for i in orden:
            sitio[i] = x
            x += anchos[i] + hueco
        for i, q in enumerate(grupo):
            path = QPainterPath()
            path.addText(QPointF(W / 2 + sitio[i] * k, H - (base + .40) * u), f, q)
            p.fillPath(path, QColor(255, 170, 138) if n == len(lineas) - 1 else QColor(255, 240, 220))
            techo = max(techo or -1.0, base - path.boundingRect().top() / u - (H - (base + .40) * u) / -u)
            cajas.append((n, i, (sitio[i] / u, (sitio[i] + anchos[i]) / u, base, m.capHeight() / u)))
    p.end()
    return im, [c for _, _, c in sorted(cajas, key=lambda q: q[:2])]





def _vacia():
    im = QImage(4, 4, QImage.Format.Format_RGBA8888)
    im.fill(QColor(0, 0, 0, 0))
    return im


def texturas():
    go, _familias['o'] = _dibujo_go()
    _dibujo_cifra('100')                                                    # (deja cargados los dos tamaños: si no, la cifra esperaría a la letra suplente)
    return {'uTex0': _vacia(), 'uTex1': _logo(), 'uTex2': go, 'cifra': _dibujo_cifra('0'), 'sub': _vacia()}


def _logo():
    from sfx_rules import base_recursos
    im = QImage(str(base_recursos() / 'logo_cinecaptions.png'))
    if im.isNull():
        return _vacia()
    q, p = _lienzo(512, 726)                                                # (arriba en la tarjeta: la orilla tapa la parte de abajo)
    p.fillRect(QRectF(0, 0, 512, 726), QColor(255, 236, 214))
    p.drawImage(QRectF(41, 41, 430, 430), im)
    p.end()
    return q


def _cambiar(motor, nombre, im, mapas=True):
    vieja = motor.tex.get(nombre)
    motor.tex[nombre] = motor.textura(im, mapas=mapas)
    if vieja is not None:
        vieja.destroy()


def foto(motor, im):
    """El fotograma del usuario. Con canal alfa de verdad: el recorte de la persona; si no, una tarjeta de 9:16 (o de 4:5 si el vídeo es horizontal)."""
    if im is None or im.isNull():
        return
    m = _tunel(motor)
    if im.hasAlphaChannel():
        im = im.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        ch = im.scaled(QSize(96, max(8, 96 * im.height() // im.width())), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        a = _alfa(ch) > 127
        if .03 < a.mean() < .93:
            m.figura = (.40, .68, 0.0, 1.0)
            _cambiar(motor, 'uTex1', _recorte(im, a, im.width() / 96))
            return
    w, h = im.width(), im.height()
    prop = .5625 if h > w * 1.2 else .8
    cw, ch = (int(h * prop), h) if w > h * prop else (w, int(w / prop))
    alto = .675 if prop < .7 else .64
    m.figura = (alto * prop / 2, alto, .030, 0.0)
    _cambiar(motor, 'uTex1', im.copy((w - cw) // 2, int((h - ch) * .4), cw, ch).scaled(QSize(int(864 * prop), 864), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))


def _recorte(im, a, k):
    """La persona, encuadrada de la cabeza hacia abajo en 640x544 (0,80 x 0,68), con la distancia a su silueta en el alfa."""
    fil, col = np.where(a.any(1))[0], np.where(a.any(0))[0]
    y0, y1, x0, x1 = fil[0], fil[-1] + 1, col[0], col[-1] + 1
    alto = min(y1 - y0, (x1 - x0) * 1.12) * 1.10
    cab = a[y0:y0 + max(2, int(alto * .3))]
    cx = float((cab.sum(0) * np.arange(a.shape[1])).sum() / max(1, cab.sum())) + .5
    cx = .5 * cx + .25 * (x0 + x1)
    ancho = alto * .80 / .68
    img, p = _lienzo(640, 544)
    p.drawImage(QRectF(0, 0, 640, 544), im, QRectF((cx - ancho / 2) * k, (y0 - alto * .10) * k, ancho * k, alto * k))
    p.end()
    ch, p = _lienzo(160, 136)
    p.drawImage(QRectF(0, 0, 160, 136), img)
    p.end()
    # (en uTex1.a: 0,5 en el borde y ±0,1 del alto a cada lado; negativo dentro, por eso se da la vuelta)
    d = np.clip(.5 - _distancia(_alfa(ch) > 127, 20) / 40, 0, 1)
    d = _alisar(np.repeat(np.repeat(d, 4, 0), 4, 1), 2, 7)
    rgba = img.convertToFormat(QImage.Format.Format_RGBA8888)
    px = _pixeles(rgba)
    px[:, :, 3] = np.clip(d * 255 + .5, 0, 255)
    return QImage(px.data, 640, 544, 2560, QImage.Format.Format_RGBA8888).copy()


# ---------------------------------------------------------------- el viaje
def _muelle(x):
    return 0.0 if x <= 0 else 1.0 if x > 3 else 1 - math.exp(-7 * x) * math.cos(11 * x)


def _rebote(x):
    return 0.0 if x <= 0 else 1.0 if x > 2.5 else 1 - math.exp(-6.5 * x) * math.cos(9.5 * x)


def _voz(t):
    return abs(math.sin(t * 9.1) * math.sin(t * 3.3 + 1) * .75 + .25 * math.sin(t * 21.0)) ** .8


def _hoja(n):
    """Un tono propio y siempre el mismo para la lámina n (se repite cada 16)."""
    v = math.sin((n % 16) * 127.1 + 3.7) * 43758.5453
    return v - math.floor(v)


class _Tunel:
    """El estado del viaje de un motor: por dónde va la cámara, qué forma tiene cada tramo y qué palabras pasan."""

    def __init__(self):
        self.lienzo = self.medida = self.p_esc = self.p_com = None
        self.sitios = {}
        self.figura = LOGO
        self.cifra, self.cajas = '0', []
        self.pal_de, self.filas, self.anchos, self.taller = None, None, [0.6] * 4, []
        self.reiniciar()

    def reiniciar(self):
        self.modo, self.cam, self.vel, self.sube, self.encima, self.mira = 'reposo', 0.0, .10, 0.0, 0.0, [0.0, 0.0]
        self.formas = []                                                    # (cuándo empezó, a qué forma)
        self.ranuras, self.sig_z, self.turno = [None] * RANURAS, None, 0
        self.k = -1

    def avanzar(self, e):
        if e['modo'] == 'reposo' and self.modo != 'reposo':
            self.reiniciar()
        t, dt, c, f, er = e['t'], e['dt'], e['clic'], e['fin'], e['error']
        self.modo = e['modo']
        ir = lambda v, obj, r: v + (obj - v) * (1 - math.exp(-dt * r))
        self.encima = ir(self.encima, e['encima'], 7)
        for i in (0, 1):
            self.mira[i] = ir(self.mira[i], max(-.7, min(.7, e['raton'][i])) * (.4 + .6 * e['encima']), 4)
        if self.modo == 'trabaja':
            if not self.formas and c >= 0:
                self.formas, self.k = [(t, 1)], 0
            if e['k'] != self.k:                                            # cada paso, otra forma: viaja de la cámara al fondo
                self.formas, self.k = (self.formas + [(t, e['k'] + 1)])[-4:], e['k']
            # la caída, y luego un crucero que empuja la voz (más calmado si la espera es larga); cada paso da un tirón
            obj = (.46 + .34 * e['voz']) * (1 - .35 * suave((e['paso_t'] - 5) / 8)) + 3.1 * math.exp(-((c - .27) / .17) ** 2) + (.75 * math.exp(-e['paso_t'] * 3.5) if e['k'] else 0)
            self.vel = ir(self.vel, obj, 9)
        else:
            self.vel = ir(self.vel, .10 * (1 + .8 * self.encima) if self.modo == 'reposo' else 0.0, 3 if self.modo == 'reposo' else 14)
        self.cam += dt * self.vel
        self.sube = ir(self.sube, 0.0 if self.modo == 'reposo' else 1.0, 3.6)
        if self.modo == 'trabaja' and c > .45:
            self._palabras(e)

    def _palabras(self, e):
        """Las palabras (o solo la onda, si aún no se sabe qué dice) van naciendo al fondo, a un lado y al otro."""
        for i, r in enumerate(self.ranuras):
            if r and r['z'] - self.cam < .02:
                self.ranuras[i] = None
        if self.sig_z is None:
            self.sig_z = self.cam + 1.35
        while self.sig_z - self.cam < 2.65 and None in self.ranuras:
            n = self.turno
            self.ranuras[self.ranuras.index(None)] = {'z': self.sig_z, 'lado': -1 if n % 2 == 0 else 1, 'y': ALTURAS[n % len(ALTURAS)], 'n': n, 't': e['t'], 'letras': None, 'fila': 0}
            self.turno, self.sig_z = n + 1, self.sig_z + .60
        hay = self.filas is not None and len(self.pal_de) > 1 and e['k'] >= 1
        for r in self.ranuras:
            if r and r['letras'] is None and r['z'] - self.cam < 1.66:
                r['letras'], r['fila'] = hay, r['n'] % len(self.pal_de) if hay else 0

    def preparar(self, motor, e):
        """Los dibujos que dependen de las palabras, en cuanto se saben: una fila por cuadro (5 ms cada una), para que no se note."""
        if not e['hay_foto'] and self.figura is not LOGO:                   # otro GO sin fotograma: que no salga el del vídeo anterior
            self.figura = LOGO
            _cambiar(motor, 'uTex1', _logo())
        pal = _limpias(e['palabras'])
        if pal != self.pal_de:
            self.pal_de, self.taller = pal, list(range(len(pal)))
            self.nuevas, self.medidas = np.zeros((FILA_H * 4, FILA_W), np.uint8), [0.6] * 4
            im, self.cajas = _dibujo_subtitulo(pal)
            _cambiar(motor, 'sub', im)
        elif self.taller:
            i = self.taller.pop(0)
            self.nuevas[i * FILA_H:(i + 1) * FILA_H], self.medidas[i] = _fila_palabra(pal[i])
            if not self.taller:
                self.filas, self.anchos = self.nuevas, self.medidas
                _cambiar(motor, 'uTex0', _gris(self.filas))

    # -- lo que recibe el shader
    def _forma(self, t, z):
        """La forma del tramo a la distancia z: el cambio le llega un poco más tarde cuanto más al fondo."""
        tt, antes, act, desde = t - (z - .45) * .13, 0, 0, -99.0
        for t0, a in self.formas:
            if t0 <= tt:
                antes, act, desde = act, a, t0
        A, B, x = FORMAS[antes], FORMAS[act], _muelle((tt - desde) / .62)
        S = [a + (b - a) * x for a, b in zip(A, B)]
        if act == 5:                                                        # (el rombo se endereza mientras se estira)
            S[3] = A[3] * (1 - x)
        S[2] = min(S[2], S[0], S[1])
        return S

    def uniformes(self, motor, e):
        t, c, f, er, P = e['t'], e['clic'], e['fin'], e['error'], self.p_esc
        v4 = lambda n, *a: P.setUniformValue(self._sitio(P, n), *[float(x) for x in a])
        mal = suave(er / .55) if er >= 0 else 0.0
        cierra = _muelle(er / .75) if er >= 0 else 0.0
        q = 0.0
        if f > .10:
            x = 17 * (f - .10)
            q = 1 - math.exp(-x) * (1 + x) if x < 40 else 1.0
            if .30 < f < 1.6:
                q += .10 * math.exp(-(f - .30) * 9) * math.sin((f - .30) * 30)
        ql, w = max(0.0, min(1.0, q)), suave(c / .5) if c > 0 else 0.0
        fondo = 2.15 + .95 * self.sube * (1 if self.modo != 'reposo' else 0)
        self.fondo, self.q = fondo, ql
        n0 = math.ceil((self.cam + .42) / SEPARA)
        oy = lambda n, a, b: (n * a + t * b) % math.tau
        cen = (0.0, 0.0)
        for i in range(LAMINAS):
            n = n0 + i
            z = n * SEPARA - self.cam
            if z > fondo and ql < .01:
                v4(f'uLam[{i}]', 0, 0, 0, 0)
                break
            prof = max(0.0, min(1.0, (z - .42) / (fondo - .42)))
            S = self._forma(t, z)
            ond = _voz(t - (z - .4) * .20)                                  # cada lámina es la voz de hace un instante
            ola = .013 + (.012 + .012 * self.encima) * math.sin(t * 1.9 - i * .7)
            amp = ola + ((.014 + (.066 if e['k'] < 2 else .044 if e['k'] < 5 else .030) * ond) - ola) * w
            res = 1 + (.030 + .018 * self.encima) * math.sin(t * 1.9 - n * .55) if c < 0 else 1 + .055 * (ond - .4) * e['trab'] + .10 * math.exp(-min(50, (c * 5.5 - (fondo - z) * 1.6) ** 2 * 2))
            S[0], S[1], S[2] = S[0] * res, S[1] * res, S[2] * res
            if mal > 0:                                                     # se cierra la garganta, de la cámara al fondo
                k = max(0.0, cierra - .25 * (1 - mal) * prof)
                S = [a + (b - a) * k for a, b in zip(S, CERRADA)]
                S[1] = max(.004, S[1])
                S[2] = max(.0, min(S[2], S[0], S[1]))
                amp = amp * (1 - mal) + .0010 * mal
            j = 12 - i
            if q:
                S = [a + (b - a) * q for a, b in zip(S, (.236 + j * .056, .418 + j * .047, .045 + j * .020, 0, 0))]
                amp = amp * (1 - ql) + .0014 * ql
                z = z + (1 + .012 * i - z) * q
            d = (n * SEPARA - self.cam - .4) * (1 - ql)
            cen = (.030 * d * math.sin(t * .7 + d * .8) + .055 * d * self.mira[0] * (1 - .6 * w), .030 * d * math.cos(t * .6 + d * .9) + .055 * d * self.mira[1] * (1 - .6 * w))
            tono = (.16 + .56 * prof) * (1 - ql) + (.17 + .70 * i / 12) * ql + .09 * (_hoja(n) - .5)
            tono += (.17 if n % 4 == 0 else -.07 if n % 4 == 3 else 0) * (1 - ql) * min(1.0, prof * 3)
            v4(f'uLam[{i}]', z, n % 16, tono, amp)
            v4(f'uFor[{i}]', *S[:4])
            v4(f'uFas[{i}]', oy(n, .42, .9), oy(n, .55, 1.3), oy(n, .70, 1.9), oy(n, .16, .6))
            v4(f'uCen[{i}]', *cen, prof, S[4])
        for i, r in enumerate(self.ranuras):
            if r is None or r['z'] - self.cam > 2.7:
                v4(f'uPal2[{i}]', 0, 0, 0, 0)
                continue
            v4(f'uPal[{i}]', r['z'] - self.cam, r['lado'], r['fila'], r['y'])
            v4(f'uPal2[{i}]', suave((t - r['t']) / .35), 1.0 if r['letras'] else 0.0, (t * 4.1 + r['n'] * 2.3) % (200 * math.pi), self.anchos[r['fila']] if r['letras'] else .62)
        vt = e['voz'] * e['trab']
        ca = suave(c / .35) * (1 - ql) if c > 0 else 0.0
        # en reposo la luz es crema (GO a contraluz); al trabajar se vuelve ámbar y manda la cifra; al fallar, una brasa
        crema, ambar = 1.45 * (1 + .10 * self.encima + .04 * math.sin(t * 1.9)), 1.05 + .35 * e['voz']
        luz = [a * crema + (b * ambar - a * crema) * ca for a, b in zip((1., .66, .40), (1., .40, .17))]
        if mal:
            luz = [a + (b - a) * mal for a, b in zip(luz, (.80 + .06 * math.sin(t * 1.3), .11, .06))]
        P.setUniformValue(self._sitio(P, 'uLuz'), *[float(x) for x in luz])
        P.setUniformValue(self._sitio(P, 'uFoco'), cen[0] / fondo, cen[1] / fondo, .44 / fondo)
        v4('uFig', *self.figura)
        v4('uOnda', t * .9 % math.tau, t * 1.3 % math.tau, _voz(t), .35 * math.exp(-c * 7) if c > 0 else 0.0)
        zoom = 1.0
        if 0 < c < 2:
            zoom += .05 * math.exp(-c * 7) * math.sin(c * 24)
        if .30 < f < 2.3:
            zoom += .045 * math.exp(-(f - .30) * 8) * math.cos((f - .30) * 26)
        if f > 0:
            zoom *= 1 + .06 * suave(f / .1) * (1 - ql)
        if er >= 0:
            zoom += .03 * math.exp(-er * 6) * math.sin(er * 30)
        P.setUniformValue(self._sitio(P, 'uVivo'), 1 - suave(f / .12) if f > 0 else (1 - mal), math.sin(t * .9))
        motor.uniformes(P, uFinal=min(f, 60.0), uQ=q, uCa=ca, uFondo=1 - .55 * mal, uZoom=zoom, uNoche=mal, uVozT=vt, uRayos=(.40 + .16 * vt) * (1 - mal), uCal=e['calidad'], uGoS=self.go(e)[1])

    def _sitio(self, prog, n):
        q = self.sitios.get(n)
        if q is None:
            q = self.sitios[n] = prog.uniformLocation(n)
        return q

    # -- lo que va delante
    def go(self, e):
        """(desplazamiento, escala, visible): GO al fondo y, tras el clic, la cámara cayendo por el hueco de la O."""
        t, c = e['t'], e['clic']
        s, b, o = 1 + .018 * math.sin(t * 1.9) + .07 * self.encima, 0.0, _familias['o']
        if c >= .40:
            return 0.0, 1.0, False
        if c > -.08:
            s *= 1 - .13 * suave((c + .08) / .10)
        if c > .05:
            b, s = suave((c - .05) / .16), s / max(.02, 1 - .985 * suave((c - .05) / .33))
        return o * (1 - b), s, True

    def numero(self, motor, e):
        """(x, y, escala, giro) de la cifra."""
        c, f, er, t = e['clic'], e['fin'], e['error'], e['t']
        if c < .10 or f > .22:
            return 0.0, 0.0, 0.0, 0.0
        txt = str(e['pct'])
        if txt != self.cifra:
            self.cifra = txt
            _cambiar(motor, 'cifra', _dibujo_cifra(txt))
        s, x, y, a = _rebote((c - .10) / .62), 0.0, 0.0, 0.0
        if c < .40:                                                         # mientras cae, la cifra viaja dentro del hueco de la O
            x, s = self.go(e)[0], min(s, .22 / max(.02, 1 - .985 * suave((c - .05) / .33)))
        if e['k'] and e['paso_t'] < 1.2:
            s += .085 * math.exp(-e['paso_t'] * 8) * math.cos(e['paso_t'] * 20)
        s *= 1 + .03 * e['voz'] * e['trab']
        if f > 0:
            s *= 1 + .10 * suave(f / .08) - 1.10 * suave((f - .06) / .15)
        if er >= 0:                                                         # sin voz que la sostenga, se cae
            y, a = -2.2 * max(0.0, er - .10) ** 2 + .035 * suave(er / .10), .9 * max(0.0, er - .06) ** 1.4
            if er > 1.0:
                s = 0.0
        return x, y, max(0.0, s), a


def _tunel(motor):
    m = getattr(motor, 'garganta', None)
    if m is None:
        m = motor.garganta = _Tunel()
        m.p_esc = motor.programa(VERT, CAB + ESCENA, NOMBRE)
        m.p_com = motor.programa(VERT, CAB + COMPONER + MAIN, NOMBRE + ' (letras)')
    _hilo.m = m
    return m


def iniciar(motor):
    _letra(20)
    _tunel(motor)


def reiniciar():
    m = getattr(_hilo, 'm', None)
    if m is not None:
        m.reiniciar()


def zona_go(W, H):
    return W / 2, H / 2, 225.0


def dibujar_gl(motor, e):
    g, m = motor.g, _tunel(motor)
    m.avanzar(e)
    m.preparar(motor, e)
    q = suave((e['fin'] - .5) / .8)                                         # al final manda el papel: casi sin resplandor
    globals().update(BRILLO=.24 - .14 * q, UMBRAL=1.15 + 1.2 * q, VINETA=.32 + .12 * q)
    esc = min(1.0, .30 + .75 * e['calidad'])                                # con poca calidad, el lienzo del túnel encoge
    w, h = max(64, int(motor.tam[0] * esc)), max(64, int(motor.tam[1] * esc))
    if m.medida != (w, h):
        fmt = QOpenGLFramebufferObjectFormat()
        fmt.setInternalTextureFormat(GL['RGBA16F'])
        m.lienzo, m.medida = QOpenGLFramebufferObject(QSize(w, h), fmt), (w, h)
        motor._lineal(m.lienzo.texture())
    x, y, talla, giro = m.numero(motor, e)
    m.lienzo.bind()
    g.glViewport(0, 0, w, h)
    p = m.p_esc
    p.bind()
    motor.uniformes(p, uRes=(w, h))
    m.uniformes(motor, e)
    for i in range(3):
        motor.poner(p, f'uTex{i}', i, motor.tex[f'uTex{i}'].textureId())
    g.glDrawArrays(GL['TRI'], 0, 3)
    motor.esc[motor.n % 2].bind()
    g.glViewport(0, 0, *motor.tam)
    p = m.p_com
    p.bind()
    motor.poner(p, 'uEscena', 0, m.lienzo.texture())
    for i, (n, k) in enumerate((('uGoT', 'uTex2'), ('uCifra', 'cifra'), ('uSub', 'sub'))):
        motor.poner(p, n, i + 1, motor.tex[k].textureId())
    s = lambda n: p.uniformLocation(n)
    dx, ge, se_ve = m.go(e)
    p.setUniformValue(s('uGo'), float(dx), float(ge), float(_familias['o'] if e['clic'] > .05 else 0), 1.0 if se_ve else 0.0)
    if e['clic'] <= .05:
        p.setUniformValue(s('uGo'), 0.0, float(ge), 0.0, 1.0)
    p.setUniformValue(s('uNum'), float(x), float(y), float(talla), float(giro))
    p.setUniformValue1i(s('uNS'), 12 if e['calidad'] > .6 else 6)
    f = e['fin']
    for i in range(4):
        hay = f > .85 and i < len(m.cajas)
        p.setUniformValue(s(f'uCaja[{i}]'), *([float(v) for v in m.cajas[i]] if hay else (9.0, 9.0, 9.0, 0.1)))
        p.setUniformValue1f(s(f'uPop[{i}]'), max(0.0, _rebote((f - .90 - .17 * i) / .6)) if hay else 0.0)
    motor.uniformes(p, uRes=motor.tam, uPx=(1 / w, 1 / h), uFino=.35 if esc < .95 else 0.0, uLod=max(0.0, math.log2(1080 / motor.tam[1])), uHaySub=1.0 if f > .85 else 0.0)
    g.glDrawArrays(GL['TRI'], 0, 3)


# ---------------------------------------------------------------- motas de polvo a contraluz y recortes de papel
_r = np.random.default_rng(3)
_MOTAS = np.column_stack([_r.uniform(0, 2.2, 130), _r.uniform(-.42, .42, 130), _r.uniform(-.42, .42, 130)])
_r = np.random.default_rng(12)
_RECORTES = [(_r.uniform(0, math.tau), _r.uniform(.6, 1.7), _r.uniform(0, 360), _r.uniform(-420, 420), _r.uniform(9, 20), _r.uniform(16, 40), _r.uniform(5, 11)) for _ in range(46)]
_COLORES = (QColor(255, 226, 190), QColor(255, 150, 104), QColor(226, 74, 58), QColor(120, 18, 40))


def puntos(e):
    m, t = _hilo.m, e['t']
    M = _MOTAS[:int(130 * e['calidad'])]
    z0 = M[:, 0]
    z = (z0 - m.cam) % 2.2 + .28
    x, y = M[:, 1] + .03 * np.sin((t * .8) % math.tau + z0 * 9), M[:, 2] + .03 * np.cos((t * .7) % math.tau + z0 * 7)
    al = np.clip((z - .28) * 3, 0, 1) * np.clip((2.45 - z) * 2, 0, 1) * (.30 + .25 * np.sin((t * 2) % math.tau + z0 * 40))
    al = al * (1 - .8 * suave(e['fin'] / .3)) * (1 - .8 * suave(e['error'] / .5))
    return np.column_stack([x / z, y / z, np.clip(5.5 / z, 2, 16), np.tile([1., .62, .38], (len(M), 1)), al * .55]).astype(np.float32)


def pintar(p, W, H, e):
    y = e['fin'] - .28
    if not 0 < y < 1.9:                                                     # los recortes que saltan con el golpe: se van y no vuelven
        return
    p.setPen(Qt.PenStyle.NoPen)
    p.setOpacity(1 - suave((y - 1.1) / .7))
    fr = (1 - math.exp(-2.6 * y)) / 2.6
    for i, (a, v, an, gi, w, h, om) in enumerate(_RECORTES[:int(46 * (.4 + .6 * e['calidad']))]):
        p.save()
        p.translate(W / 2 + H * (.30 * math.cos(a) + math.cos(a) * v * fr + .03 * math.sin(y * 5 + i)), H / 2 - H * (.42 * math.sin(a) + math.sin(a) * v * fr * .8 + .12 * y - .42 * y * y))
        p.rotate(an + gi * y)
        p.scale(1, math.cos(y * om + i))
        p.setBrush(_COLORES[i % 4])
        p.drawRect(QRectF(-w / 2, -h / 2, w, h))
        p.restore()
