# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/cristal.py — v6.14: «Cristal», la animación del GO en la que la voz entra en una gema como luz blanca y sale en seis colores que son palabras.
"""
Reposo: una gema tallada (42 caras, trazada por rayos con dispersión de verdad) se mece en un estudio a oscuras; GO brilla dentro. Al pulsar, el haz de la voz la
atraviesa y cada paso le saca un color, que se vuelve una palabra-bloque. Al acabar, la talla se abre en esquirlas y se convierte en una pantalla vertical de cristal
con el vídeo del usuario dentro; los seis bloques vuelan hasta ella y se funden en los bloques de sus palabras.

Qué hace cada paso mientras dura:
    timeline  la primera palabra se reescribe una y otra vez       voz      el haz crece y las palabras cambian al ritmo
    ia        la gema gira deprisa y corrige palabras al azar      diseno   los bloques prueban traje: macizo, contorno
    sfx       los bloques saltan como un ecualizador               resolve  una luz los ordena de arriba abajo

La composición está pensada para 16:9 (1920x1080) y se encoge entera (`escala`) en ventanas más estrechas. Lo que cambia con el tiempo se calcula aquí, en Python, y viaja en
uniformes propios (los `m…`) que se mandan en dibujar_gl: el shader los usa en el cuadro siguiente, todos a la vez. Las esquirlas son triángulos de la tarjeta gráfica.
CLARO_ESTUDIO = True devuelve el estudio blanco del vídeo de muestra (y avisa al programa: CLARO).
"""
import math
import random
import re
import sys
import unicodedata

import numpy as np
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QRadialGradient, QVector3D,
                           QVector4D)

import go_vivo

CLARO_ESTUDIO = False
NOMBRE = 'Cristal'
BRILLO, UMBRAL, VINETA, GRANO = (0.42, 4.2, 0.10, 0.012) if CLARO_ESTUDIO else (0.80, 1.35, 0.30, 0.018)
CLARO = CLARO_ESTUDIO

CICLO = 600.0                             # segundos: el ambiente del shader se repite cada diez minutos, sin salto
GEMA_Y, FOCO = 0.055, 2.38                # el centro de la gema (en uv) y el objetivo de la cámara, que está a 9 unidades
MESA = -1.47                              # la altura de la mesa, en unidades de la gema
PANTALLA = 0.86                           # lo que encoge la pantalla final para dejar sitio a los botones
# el espectro: rojo, naranja, amarillo, verde, azul y violeta (los dos últimos, los del logo)
COL = ((228, 52, 58), (250, 121, 24), (255, 193, 30), (24, 168, 104), (42, 98, 219), (134, 46, 196))
FILA_X, FILA_Y = 0.455, (0.325, 0.205, 0.085, -0.035, -0.155, -0.275)
ANCHOS = (0.250, 0.340, 0.200, 0.300, 0.165, 0.280)
ALTO_B = 0.082


# ------------------------------------------------------------------ cuentas
def _lim(x):
    return max(0.0, min(1.0, x))


def _sua(x):
    x = _lim(x)
    return x * x * (3 - 2 * x)


def _sale(x, n=3):
    return 1 - (1 - _lim(x)) ** n


def _bota(x, s=1.9):
    x = _lim(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x * x


def _planos():
    """Las 42 caras de la talla (A) y de la pantalla (B): normal y distancia. Al acabar, una se mezcla en la otra (y la luz se refracta de verdad en cada forma intermedia)."""
    g2 = .19                                                    # medio grueso de la pantalla
    A, B = [(0, 0, 1, .52)], [(0, 0, 1, g2)]
    W, H, ch = .90, 1.44, .24                                   # la pantalla: medio ancho, medio alto y el chaflán de las esquinas

    def cara(az, r0, z0, r1, z1):
        n = (z1 - z0, r0 - r1) if z1 > z0 else (z0 - z1, r1 - r0)
        L = math.hypot(*n)
        nr, nz = n[0] / L, n[1] / L
        return nr * math.cos(az), nr * math.sin(az), nz, nr * r0 + nz * z0

    def sop(az, W, H, ch):                                       # soporte de un rectángulo achaflanado
        c, s = abs(math.cos(az)), abs(math.sin(az))
        return max(W * c + (H - ch) * s, (W - ch) * c + H * s)
    for desv, r0, z0, r1, z1 in ((0, 1.10, .04, .77, .52), (.5, .945, .33, .79, .52), (.5, 1.125, .04, .95, .33), (0, 1.10, .02, .28, -.86), (.5, 1.13, .01, .34, -.82)):
        for k in range(8):
            az = (k + desv) * math.pi / 4
            A.append(cara(az, r0, z0, r1, z1))
            extra = .03 if desv else 0.0
            s0, s1 = sop(az, W, H, ch) + extra, sop(az, W - .15, H - .15, ch * .72) + extra
            B.append(cara(az, s0, .015 if z1 > 0 else -.015, s1, g2 if z1 > 0 else -g2))
    A.append((0, 0, -1, .86))
    B.append((0, 0, -1, g2))
    return A, B





_A, _B = _planos()
FRAG = (('' if CLARO_ESTUDIO else '#define NOCHE\n') + f'const int NP={len(_A)}; uniform vec4 mPl[{len(_A)}];\n'
        + f"const vec3 CO[6]=vec3[6]({','.join('vec3(%.4f,%.4f,%.4f)' % tuple((v / 255) ** 2.2 for v in c) for c in COL)});\n"
        + f"const float FY[6]=float[6]({','.join('%.4f' % y for y in FILA_Y)}); const float FX={FILA_X},GY={GEMA_Y},FO={FOCO},MESA={MESA};\n" + '''
uniform float mT,mEsc,mM,mE,mZ,mBar,mGO,mEnc,mHaz,mCab,mVoz,mTrab,mVid,mZoom,mFl,mBrasa,mLuz,mCal,mTodas,mGiro,mBarre,mAncho; uniform vec3 mR0,mR1,mR2,mPos,mA,mC; uniform vec3 mTr[6]; uniform vec4 mRa[6],mBl[6],mBe[6],mPa[4],mPe[4]; uniform vec4 mCh[3];
const vec3 PESO[6]=vec3[6](vec3(.50,.0,.04),vec3(.36,.14,.0),vec3(.14,.36,.0),vec3(.0,.36,.12),vec3(.0,.14,.36),vec3(.0,.0,.48)); const vec3 PES3[3]=vec3[3](vec3(1.,.0,.0),vec3(.0,1.,.0),vec3(.0,.0,1.));
mat3 gR;
float sua(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 invAces(vec3 y){y=clamp(y,0.,.97);vec3 a=2.43*y-2.51,b=.59*y-.03,c=.14*y;return (-b-sqrt(max(b*b-4.*a*c,0.)))/(2.*a)/.85;}
vec3 espectro(float x){ x=clamp(x,0.,1.)*5.; int i=int(floor(x)); return mix(CO[clamp(i,0,5)],CO[clamp(i+1,0,5)],sua(fract(x))); }
// un color de pantalla (el del vídeo, el esmalte), en la moneda de cada estudio
vec3 fiel(vec3 c){
#ifdef NOCHE
 return invAces(c);
#else
 return c;
#endif
}
vec3 fondo(vec2 uv){
#ifdef NOCHE
 float r=length((uv-vec2(.0,.06))*vec2(.74,1.)); vec3 c=mix(vec3(.052,.045,.042),vec3(.0065,.0060,.0068),smoothstep(.02,.86,r)); vec2 q=rot(.52)*uv; c+=vec3(.017,.0135,.0105)*smoothstep(.0,.06,sin(q.x*7.5+.6)+.30)*smoothstep(-.75,.2,q.y+.2)*smoothstep(1.,.25,r); return c*mLuz;
#else
 float r=length((uv-vec2(.0,.10))*vec2(.72,1.)); vec3 c=mix(vec3(.972,.962,.948),vec3(.775,.752,.735),smoothstep(.06,.98,r)); float osc=.115*mTrab*smoothstep(.05,.9,r)+.05*mTrab; vec2 q=rot(.52)*uv; c+=.022*smoothstep(.0,.05,sin(q.x*7.5+.6)+.35)*smoothstep(-.75,.1,q.y+.3)*vec3(1.,.985,.95); return lin((c-osc)*mix(.8,1.,mLuz));
#endif
}
// el arcoíris que reparte un cristal por la pared: cada cara, una mancha; giran con la gema y se encienden color a color
vec3 manchas(vec3 c,vec2 uv){ vec2 q=uv-vec2(0.,GY); int n=mCal>.6?12:6;
 for(int j=0;j<n;j++){ float s=float(j); vec3 h=vec3(h11(s*3.7+1.),h11(s*7.1+4.),h11(s*1.9+8.)); float th=s*2.399+mGiro*(j%2==0?1.:2.)+.25*sin(mT*~.35~+s),R=mix(.44,.94,h.y);
  vec2 k=vec2(cos(th),sin(th)*.62)*R,r=normalize(k),d=q-k; float u=dot(d,r)/mix(.075,.150,h.z),v=dot(d,vec2(-r.y,r.x)); if(abs(u)>1.) continue; float an=mix(.022,.050,h.x)*(1.+.45*u);
  float m=smoothstep(1.,.55,abs(u))*smoothstep(an,an*.12,abs(v)); if(m<.003) continue; m*=1.-mTrab*smoothstep(-.12,-.24,uv.x)*smoothstep(.0,-.10,uv.y); float on=mix(clamp(mRa[j%6].x*1.2,0.,1.),1.,mTodas); m*=mix(j<5?.42:.0,1.,on)*mLuz;
  vec3 e=espectro(u*.5+.5);
#ifdef NOCHE
  c+=e*m*.095;
#else
  c=mix(c,c*.42+e*.80,m*.50);
#endif
 } return c; }
// el plató que ve el cristal
vec3 plato(vec3 d){
 float y=d.y,az=atan(d.x,-d.z),v=smoothstep(.75,.45,abs(y-.1)); vec3 c;
#ifdef NOCHE
 c=mix(vec3(.016,.014,.016),vec3(.075,.064,.058),smoothstep(-.6,.7,y)); c+=vec3(.05,.10,.24)*exp(-pow((az+1.9)/.42,2.))*v+vec3(.34,.145,.045)*exp(-pow((az-2.1)/.40,2.))*v;      // relleno frío a un lado, cálido al otro
 c+=vec3(3.4,3.25,3.05)*smoothstep(.10,.05,abs(abs(az)-1.42))*smoothstep(.85,.6,abs(y))+vec3(1.5,1.42,1.32)*smoothstep(.07,.03,abs(abs(az)-.62))*smoothstep(.6,.4,abs(y-.1));                    // tiras de luz
 c+=vec3(3.6,3.4,3.1)*smoothstep(.80,.90,y)*smoothstep(.55,.3,abs(d.x-.1))*smoothstep(.02,.05,abs(d.x-.08))+vec3(1.9,1.75,1.6)*smoothstep(.16,.10,abs(d.x+.42))*smoothstep(.34,.26,abs(d.y-.42))*step(0.,d.z);
 c+=vec3(.55,.48,.42)*smoothstep(.5,.0,length(vec2(az*.8,y-.02)))*step(d.z,0.);                                                                                                                  // el halo de la pared
#else
 c=mix(vec3(.50,.485,.47),vec3(.93,.92,.91),smoothstep(-.7,.55,y)); c*=mix(1.,.62,smoothstep(.0,.9,d.z)); c=mix(c,vec3(.035,.035,.05),v*smoothstep(.17,.10,abs(abs(az)-.98))); c=mix(c,vec3(.05,.05,.07),v*smoothstep(.22,.12,abs(abs(az)-2.15)));
 c+=vec3(1.7)*smoothstep(.10,.05,abs(abs(az)-1.42))*smoothstep(.85,.6,abs(y)); c+=vec3(1.5,1.47,1.43)*smoothstep(.80,.90,y)*smoothstep(.55,.3,abs(d.x-.1))*smoothstep(.02,.05,abs(d.x-.08)); c+=vec3(1.7)*smoothstep(.16,.10,abs(d.x+.42))*smoothstep(.34,.26,abs(d.y-.42))*step(0.,d.z);
 c=mix(c,vec3(.09,.09,.12),smoothstep(-.70,-.86,y)*.8); c*=1.-.13*mTrab;
#endif
 return c*mix(.12,1.,mLuz)*(1.+.25*mEnc); }

bool entra(vec3 o,vec3 d,out float t,out vec3 n){ n=vec3(0.); t=0.; vec3 m=o-d*dot(o,d); if(dot(m,m)>(mM==0.?1.45:3.4)) return false; float a=-1e9,b=1e9; for(int i=0;i<NP;i++){ vec4 p=mPl[i]; float k=dot(p.xyz,d),s=(p.w-dot(p.xyz,o))/k; if(k<0.){ if(s>a){a=s;n=p.xyz;} } else b=min(b,s); } n=normalize(n); t=a; return a>0.&&a<b; }
float sale(vec3 o,vec3 d,out vec3 n){ float b=1e9; int j=0; for(int i=0;i<NP;i++){ vec4 p=mPl[i]; float k=dot(p.xyz,d),s=k>1e-5?(p.w-dot(p.xyz,o))/k:1e9; if(s<b){b=s;j=i;} } n=normalize(mPl[j].xyz); return max(b,0.); }
float fres(float c,float n){ float f=(n-1.)/(n+1.); f*=f; return f+(1.-f)*pow(1.-clamp(c,0.,1.),5.); }
float dseg(vec3 o,vec3 d,float T,vec3 a,vec3 b){ vec3 u=b-a,w=o-a; float B=dot(d,u),C=dot(u,u),D=dot(d,w),E=dot(u,w),q=max(C-B*B,1e-5),s=clamp((B*E-C*D)/q,0.,T),t=clamp((E+s*B)/C,0.,1.); s=clamp(t*B-D,0.,T); return length(o+d*s-a-u*t); }
// lo que vive dentro del cristal: GO; al final, el vídeo
vec4 dentro(vec2 q,float lod){
 vec4 r=vec4(0.);
 if(mGO>.001){ vec2 g=q/vec2(1.70,.85)+.5; if(g.x>0.&&g.x<1.&&g.y>0.&&g.y<1.){ float a=textureLod(uTex0,g,1.2+lod).a*smoothstep(-.12,.12,q.x-mBar)*mGO;
#ifdef NOCHE
   r=vec4(vec3(1.55,1.32,1.06)*(1.+.55*mEnc+.10*sin(mT*~1.3~)),a);
#else
   r=vec4(lin(vec3(.075,.07,.10)),a);
#endif
 } }
 if(mVid>0.){ vec2 h=vec2(.76,1.30),g=q/h*.5+.5; if(max(abs(q.x)-h.x,abs(q.y)-h.y)<0.) r=vec4(fiel(mix(lin(textureLod(uTex1,(g-.5)/mZoom+.5,.4+lod).rgb),vec3(.95),1.-mVid)),mVid); }
 return r; }
vec3 gema(vec3 o,vec3 d,float t,vec3 n,vec2 uv){
 vec3 p=o+d*t; float F=fres(-dot(d,n),1.55); vec3 rw=gR*reflect(d,n),col=vec3(0.),velo=vec3(0.); float va=0.; int nl=mCal>.7?6:3,nb=mCal>.5?4:3;
 for(int i=0;i<nl;i++){
  int k6=nl==6?i:i*2+(i==2?1:0); float ior=1.485+.030*float(k6); vec3 q=p,e=refract(d,n,1./ior),ac=vec3(0.); float tr=1.;
  for(int b=0;b<nb;b++){
   vec3 m; float s=sale(q,e,m);
   if(abs(e.z)>1e-4){ float k=(mZ-q.z)/e.z; if(k>1e-4&&k<s){ vec4 w=dentro((q+e*k).xy,0.); if(b>0&&mVid<=0.) w.a*=.22; ac+=tr*w.rgb*w.a; tr*=1.-w.a; if(tr<.02) break; } }
   if(mHaz>.01){ float g=exp(-pow(dseg(q,e,s,mA,mC)/.055,2.))*mHaz*tr*.34*6./float(nl); velo+=vec3(1.25)*g; va+=g; for(int r=0;r<(nl==6?1:2);r++){ int u=nl==6?i:i*2+r; float h=exp(-pow(dseg(q,e,s,mC,mTr[u])/.05,2.))*mRa[u].x*tr; velo+=CO[u]*h; va+=h; } }
   if(mBrasa>.001) ac+=tr*vec3(.9,.035,.012)*mBrasa*exp(-pow(dseg(q,e,s,vec3(-.25,0.,0.),vec3(.25,0.,0.))/.34,2.));
   q+=e*s; tr*=exp(-s*.055); vec3 r=refract(e,-m,ior); float f=1.; if(dot(r,r)>.1){ f=fres(dot(e,m),ior); ac+=tr*(1.-f)*plato(gR*r); }
   tr*=f; if(tr<.03) break; e=reflect(e,-m); q+=e*1e-4; }
#ifdef NOCHE
  ac+=tr*vec3(.05,.046,.046)*mLuz;
#else
  ac+=tr*vec3(.42,.42,.45);
#endif
  col+=ac*(nl==6?PESO[i]:PES3[i]); }
 vec3 re=plato(rw); float g=smoothstep(-.9,.9,sin(rw.y*7.+rw.x*3.)); va=min(va,1.);
#ifdef NOCHE
 col=col*(1.-F)+F*min(re,vec3(1.1+1.4*g)); col=col*(1.-va*.6)+velo*2.1; float x=dot(uv-vec2(0.,GY),vec2(.86,-.5)); col+=vec3(1.,.93,.85)*(.42*smoothstep(.055,.0,abs(x-mBarre))+.35*smoothstep(.012,.0,abs(x-mBarre+.085)));
 float lu=max(col.r,max(col.g,col.b)); if(lu>1.1) col*=(1.1+(lu-1.1)/(1.+1.1*(lu-1.1)))/lu;
#else
 col=col*(1.-F)+F*min(re,vec3(.55+.55*g)); float x=dot(uv-vec2(0.,GY),vec2(.86,-.5)); col+=.55*smoothstep(.055,.0,abs(x-mBarre))+.4*smoothstep(.012,.0,abs(x-mBarre+.085)); col=velo+col*(1.-va);
 float lu=max(col.r,max(col.g,col.b)); if(lu>.74) col*=(.74+(lu-.74)/(1.+3.4*(lu-.74)))/lu;
#endif
 return col; }
// la mesa: un rayo de vuelta hacia la luz que atraviesa la gema da su sombra y sus cáusticas (varias longitudes de onda)
vec3 mesa(vec3 w,vec3 base){
 vec3 L=normalize(vec3(-.30,1.,-.50)),o=transpose(gR)*w/mE,l=transpose(gR)*L,c=base; vec3 n,ca=vec3(0.); float t,gr=0.,blob=length((w.xz-vec2(.34,.62)*1.4)/vec2(1.35,1.0)); c*=1.-.20*exp(-blob*blob*1.3);
 if(!entra(o,l,t,n)) return c; vec3 p=o+l*t; int nl=mCal>.7?6:3;
 for(int i=0;i<nl;i++){ int k6=nl==6?i:i*2; float x=float(k6)-2.5,ior=1.50+.040*x; vec3 q=p,e=refract(l,n,1./ior),l2=normalize(l+transpose(gR)*vec3(.05,0.,.03)*x*mod(float(i),2.)),tr=vec3(.96),su=vec3(0.);
  for(int b=0;b<(mCal>.5?3:2);b++){ vec3 m; float s=sale(q,e,m); if(b==0) gr=max(gr,s); if(mVid>0.&&abs(e.z)>1e-4){ float k=(mZ-q.z)/e.z; if(k>1e-4&&k<s){ vec4 v=dentro((q+e*k).xy,5.); tr*=mix(vec3(1.),v.rgb*1.3+.10,v.a); } }
   q+=e*s; vec3 r=refract(e,-m,ior); if(dot(r,r)>.1){ float f=fres(dot(e,m),ior),k=max(dot(r,l2),0.); su+=tr*(1.-f)*(2.4*pow(k,70.)+.70*pow(k,7.)); tr*=f; } e=reflect(e,-m); q+=e*1e-4; if(tr.g<.04) break; }
  ca+=su*(nl==6?PESO[i]:PES3[i]); }
#ifdef NOCHE
 return mix(c,base*.55+ca*vec3(.105,.096,.085)*mLuz,smoothstep(.02,.95,gr));
#else
 return mix(c,base*(.73+ca*.55),smoothstep(.02,.95,gr));
#endif
}
float cajar(vec2 p,vec2 b,float r){ vec2 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }
// un bloque de esmalte: b = centro y medidas, e = giro, destello, color 0..5 (o -1: gris), traje (0 macizo, 1 contorno); de c0 a c1 si es un degradado
vec3 bloque(vec3 c,vec2 uv,vec4 b,vec4 e,vec3 c0,vec3 c1,float halo){
 if(b.z<.004||b.w<.004) return c; vec2 p=rot(e.x)*(uv-b.xy),h=b.zw*.5; if(max(abs(p.x)-h.x,abs(p.y)-h.y)>.15) return c; float r=min(min(h.x,h.y),b.w*.27),s=cajar(p,h,r),px=1.2/uRes.y/mEsc; float x=clamp(p.x/b.z+.5,0.,1.),y=clamp(p.y/b.w+.5,0.,1.); vec3 k=mix(c0,c1,sua(x));
 float so=cajar(p+vec2(0.,.013),h,r); vec3 kk=k*(.80+.42*y); float dent=smoothstep(px,-px,s),bor=smoothstep(.0045+px,.0025,abs(s+.0038)); float rell=mix(1.,.10,e.w);
#ifdef NOCHE
 c*=1.-.55*exp(-max(so,0.)*46.); c+=pow(k,vec3(1.25))*halo*(.40+.8*e.y)*exp(-max(s,0.)*mix(36.,22.,min(e.y,1.)))*smoothstep(.15,.03,s)*(1.-dent)*mix(.12,1.,mLuz); c=mix(c,fiel(min(kk*mix(.42,1.,mLuz)+e.y*.55,.93)),dent*max(rell,bor*e.w)); c+=(k*.35+.10)*bor*mix(.2,1.,y)*dent*mix(.3,1.,mLuz);
#else
 c=mix(c,c*k*.6+k*.05,.34*exp(-max(so,0.)*34.)*(1.-dent)); c=mix(c,min(kk+e.y*.9,.9),dent*max(rell,bor*e.w)); c=mix(c,vec3(.95),bor*dent*.42*y);
#endif
 return c; }
vec3 chispa(vec2 q,float t){ if(t<=0.||t>=.55) return vec3(0.); float a=sin(t/.55*PI); a*=a; q=rot(t*.9)*q; float s=.0009/(abs(q.x)+.0010)*exp(-abs(q.y)*(46.-18.*a))+.0009/(abs(q.y)+.0010)*exp(-abs(q.x)*(46.-18.*a)); return vec3(1.7,1.6,1.45)*a*(s+exp(-dot(q,q)*3500.)); }
vec3 escena(vec2 uv0){
 vec2 uv=uv0/mEsc,s=uv-vec2(0.,GY); gR=mat3(mR0,mR1,mR2); float pit=.115; vec3 d=normalize(vec3(s,-FO)); d.yz=mat2(cos(pit),-sin(pit),sin(pit),cos(pit))*d.yz; vec3 o=vec3(0.,9.*sin(pit),9.*cos(pit))-mPos; vec3 c=fondo(uv);
 if(d.y<-.002){ float Y=MESA-mPos.y,t=(Y-o.y)/d.y; vec3 w=o+d*t; float k=smoothstep(-7.,1.,w.z);
#ifdef NOCHE
  c=mix(c,mesa(w,c*mix(1.,.62,k)),k); float y0=.5+(-.352)*mEsc,yr=2.*y0-vUv.y; if(yr>y0&&mCal>.4){ float a=(yr-y0); vec3 r=vec3(0.); for(int i=-1;i<=1;i++) r+=texture(uAntes,vec2(vUv.x+float(i)*(.0012+.010*a),yr+float(i)*.35*a*.06)).rgb; c+=min(r/3.,vec3(1.))*.17*exp(-a*8.)*smoothstep(0.,.03,a); }
#else
  c=mix(c,mesa(w,c*mix(1.,1.035,k)),k);
#endif
 }
 c=manchas(c,uv);
 // el haz de la voz, por la izquierda
 if(mHaz>.002){ vec2 a=vec2(-mAncho/mEsc-.12,GY+.115),b=vec2(-.02,GY),ab=b-a; float L=length(ab); vec2 u=ab/L,q=uv-a; float x=dot(q,u),y=dot(q,vec2(-u.y,u.x)),xx=x-L,ca=mCab*(L+.2);
  float on=pow(ruido(vec2(xx*44.-mod(mT*30.,4096.),1.)),1.6)*(.25+1.1*ruido(vec2(xx*8.-mod(mT*5.5,4096.),7.))),h=(.0075+(.012+.050*mVoz)*on*smoothstep(0.,.25,x)*smoothstep(-.10,-.42,xx))*mHaz,m=smoothstep(ca,ca-.05,x)*step(xx,-.03),nu=smoothstep(h+.0022,h-.0012,abs(y))*m;
#ifdef NOCHE
  float hs=(.006+.016*mVoz*smoothstep(-.10,-.50,xx))*mHaz; c+=vec3(1.,.95,.88)*(2.7*nu+(.30*exp(-max(abs(y)-hs,0.)*46.)+.070*exp(-max(abs(y)-hs,0.)*9.))*m)*min(mHaz*1.5,1.);
#else
  c*=1.-.17*exp(-pow(max(abs(y)-h,0.)/.045,1.2))*m; c=mix(c,vec3(2.3),nu); c+=.10*exp(-abs(y)/.02)*m;
#endif
 }
 // los seis colores, por la derecha: x cabeza, y cola, z pulso que lleva la palabra nueva
 for(int i=0;i<6;i++){ if(mRa[i].x<=0.||mRa[i].y>=1.) continue; vec2 a=vec2(.06,GY),b=vec2(FX+.02,FY[i]),ab=b-a; float L=length(ab); vec2 u=ab/L,q=uv-a; float x=dot(q,u)/L,y=abs(dot(q,vec2(-u.y,u.x))); if(x<0.||x>1.03||y>.16) continue;
  float w=mix(.0035,.034,pow(clamp(x,0.,1.),1.25)),v=step(x,mRa[i].x*1.02)*step(mRa[i].y,x),m=smoothstep(w+.0015,w-.0015,y)*v,pul=smoothstep(.55,1.,.5+.5*sin(x*17.-mT*~22.~+float(i)*1.7))*(.4+mVoz),pz=mRa[i].z>0.?exp(-pow((x-mRa[i].z)/.07,2.)):0.,nu=pow(1.-clamp(y/w,0.,1.),3.);
#ifdef NOCHE
  c+=pow(CO[i],vec3(1.25))*((.66+.75*nu+.55*pul+2.4*pz)*m*mix(1.25,.75,x)+.22*exp(-max(y-w,0.)*34.)*v)*mRa[i].w;
#else
  c=mix(c,mix(CO[i],vec3(1.),.10+.16*pul+.21*nu+.5*pz),m*mix(.98,.90,x)); c=mix(c,CO[i],.20*exp(-max(y-w,0.)/.012)*v);
#endif
 }
 // la gema (con calidad de sobra, dos muestras por píxel: las aristas no dientan)
 vec3 go=transpose(gR)*o/mE,n,cg=vec3(0.); float t; int na=mCal>.85?2:1;
 for(int i=0;i<na;i++){ vec3 gd=normalize(vec3(s+(na==1?vec2(0.):vec2(.25,-.25)*(i==0?1.:-1.)/(uRes.y*mEsc)),-FO)); gd.yz=mat2(cos(pit),-sin(pit),sin(pit),cos(pit))*gd.yz; gd=transpose(gR)*gd; cg+=(entra(go,gd,t,n)?gema(go,gd,t,n,uv):c)/float(na); }
 c=cg;
 float r=length(s),an=atan(s.y,s.x); c+=mFl*vec3(1.,.95,.88)*(exp(-r*r*34.)*1.5+1.4*pow(abs(cos(an*4.+.5)),60.)*exp(-r*5.)+.8*pow(abs(cos(an*3.+1.3)),160.)*exp(-r*3.4));
 for(int i=0;i<3;i++) c+=chispa(uv-mCh[i].xy,mCh[i].z)*mCh[i].w;
 for(int i=0;i<6;i++){ vec3 k=mix(vec3(.16),CO[i],mBe[i].z); c=bloque(c,uv,mBl[i],mBe[i],k,k,1.); }
 for(int i=0;i<4;i++) if(mPa[i].z>.004){ c=bloque(c,uv,mPa[i],vec4(0.,mPe[i].z,1.,0.),espectro(mPe[i].x)*vec3(.94,.86,.9),espectro(mPe[i].y)*vec3(.94,.86,.9),.30); vec2 l=(uv-mPa[i].xy)/mPa[i].zw+.5; if(l.x>0.&&l.x<1.&&l.y>0.&&l.y<1.){ vec4 k=textureLod(uTex2,vec2(l.x,(3.-float(i)+l.y)*.25),.8); c=mix(c,fiel(lin(k.rgb)*.80),k.a*mPe[i].w); } }
#ifdef NOCHE
 return c;
#else
 return invAces(min(c,vec3(.965)))+max(c-.965,0.)*3.;
#endif
}
''')
FRAG = re.sub(r'~([\d.]+)~', lambda m: '%.7f' % (max(1, round(float(m.group(1)) * CICLO / (2 * math.pi))) * 2 * math.pi / CICLO), FRAG)      # frecuencias que cuadran con el ciclo

ESQ_V = '''#version 330 core
layout(location=0) in vec4 a; layout(location=1) in vec4 b; layout(location=2) in vec4 c; uniform vec2 uRes; out vec2 vT; out vec3 vB; out float vL; out vec4 vC;
void main(){ vT=a.zw; vB=b.xyz; vL=b.w; vC=c; gl_Position=vec4(a.x*2.*uRes.y/uRes.x,a.y*2.,0.,1.); }'''
ESQ_F = '''#version 330 core
in vec2 vT; in vec3 vB; in float vL; in vec4 vC; out vec4 o; uniform sampler2D uFoto; uniform float uClaro;
void main(){ vec3 k=pow(texture(uFoto,1.-abs(1.-mod(vT,2.))).rgb,vec3(2.2)); float m=min(vB.x,min(vB.y,vB.z)),w=fwidth(m); float g=smoothstep(.15,.95,vB.x)*vL; k=mix(k*(.45+.75*vL),vec3(1.25,1.2,1.12),g*.75); float e=smoothstep(w*2.2,w*.8,m);
 k=mix(k,mix(vC.rgb*2.2,vec3(2.0,1.95,1.85),step(vB.y,vB.x)),e*.85); o=vec4(k*mix(1.,1.4,uClaro),vC.a*mix(.86,1.,e)*smoothstep(0.,w*.9,m)); }'''


# ------------------------------------------------------------------ letras e imágenes
# Letras suplentes, solo si la palabra trae otro alfabeto: nombrar otra familia justo después de cargar la nuestra hace que Qt repase todas las del equipo (2-3 s la primera vez)
SUPLENTES = ['Helvetica Neue', 'Arial'] if sys.platform == 'darwin' else ['Segoe UI', 'Arial'] if sys.platform == 'win32' else ['Arial']
_f = {'n': SUPLENTES[0]}


def _fuente(px, peso=700, texto=''):
    f = QFont()
    f.setFamilies([_f['n']] + (SUPLENTES if any(ord(x) > 0x24F for x in texto) else []))
    f.setPixelSize(max(1, int(px)))
    f.setWeight(QFont.Weight.Bold)
    f.setVariableAxis(QFont.Tag('wght'), peso)
    return f


def _pintor(im):
    p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    return p


def _letrero():
    """GO, como máscara: vive en un plano dentro de la gema."""
    im = QImage(1024, 512, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    p = _pintor(im)
    cam = QPainterPath()
    cam.addText(0, 0, _fuente(900), 'GO')
    b = cam.boundingRect()
    e = min(750 / b.width(), 450 / b.height())
    p.translate(512, 256)
    p.scale(e, e)
    p.translate(-b.center())
    p.fillPath(cam, QColor(255, 255, 255))
    p.end()
    return im


def _vertical(im):
    """La foto, recortada al centro en 9:16 (puede llegar apaisada)."""
    w, h = im.width(), im.height()
    if w * 16 > h * 9:
        a = h * 9 // 16
        im = im.copy((w - a) // 2, 0, a, h)
    else:
        a = w * 16 // 9
        im = im.copy(0, (h - a) // 3, w, a)
    return im.scaled(576, 1024, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB32)


def _sin_foto():
    """Sin fotograma del usuario: el logo sobre los seis colores."""
    from sfx_rules import base_recursos
    im = QImage(576, 1024, QImage.Format.Format_RGB32)
    p = _pintor(im)
    g = QLinearGradient(0, 0, 0, 1024)
    g.setColorAt(0, QColor(46, 42, 46))
    g.setColorAt(1, QColor(20, 18, 22))
    p.fillRect(im.rect(), QBrush(g))
    for i, c in enumerate(COL):
        r = QRadialGradient(288 + 250 * math.cos(i * math.pi / 3 - 2.2), 380 + 250 * math.sin(i * math.pi / 3 - 2.2), 330)
        r.setColorAt(0, QColor(*c, 120))
        r.setColorAt(1, QColor(*c, 0))
        p.fillRect(im.rect(), QBrush(r))
    logo = QImage(str(base_recursos() / 'logo_cinecaptions.png'))
    if not logo.isNull():
        p.drawImage(QRectF(163, 255, 250, 250), logo)
    p.end()
    return im


def _al_reves(palabras):
    """¿Se leen de derecha a izquierda? (árabe, hebreo…)"""
    return any(unicodedata.bidirectional(x) in ('R', 'AL') for t in palabras for x in t)


def repartir(razones, ancho, alto, tope, hueco, al_reves=False):
    """Palabras (ancho/alto de cada una) en las líneas que las dejen más grandes. Devuelve (x, y, w, h) con el 0,0 en el centro del grupo e y hacia arriba."""
    n, mejor = len(razones), None
    for corte in range(1 << (n - 1)):
        lineas, act = [], [0]
        for i in range(1, n):
            if corte >> (i - 1) & 1:
                lineas.append(act)
                act = []
            act.append(i)
        lineas.append(act)
        h = min([tope, alto / (len(lineas) * 1.14)] + [(ancho - hueco * (len(li) - 1)) / sum(razones[i] for i in li) for li in lineas])
        if mejor is None or h > mejor[0] * 1.02:
            mejor = (h, lineas)
    h, lineas = mejor
    sale, y = [None] * n, (len(lineas) - 1) * h * 1.14 / 2
    for li in lineas:
        x = -(sum(razones[i] * h for i in li) + hueco * (len(li) - 1)) / 2
        for i in (li[::-1] if al_reves else li):
            sale[i] = (x + razones[i] * h / 2, y, razones[i] * h, h)
            x += razones[i] * h + hueco
        y -= h * 1.14
    return sale


def _atlas_palabras(palabras):
    """Las letras de cada palabra (en blanco, con una sombra para el amarillo), en una fila de 1024x256. Devuelve la imagen y la proporción de cada bloque."""
    im = QImage(1024, 1024, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(QColor(255, 255, 255, 0))
    p = _pintor(im)
    razones = []
    for i, t in enumerate(palabras):
        px = 150
        w = QFontMetricsF(_fuente(px, texto=t)).horizontalAdvance(t) + 96
        razon = min(5.2, max(1.0, w / 216))                                  # (una palabra larguísima encoge su letra)
        k = min(1.0, (razon * 256 - 70) / max(1.0, w - 96) / 1.16)
        p.save()
        p.translate(512, i * 256 + 128)
        p.scale(1024 / (razon * 256), 1)
        r = QRectF(-razon * 128 - 60, -132, razon * 256 + 120, 244)
        p.setFont(_fuente(px * 1.16 * k, texto=t))
        for d in (9, 6, 3):
            p.setPen(QColor(20, 8, 20, 46))
            p.drawText(r.translated(0, d), Qt.AlignmentFlag.AlignCenter, t)
        p.setPen(QColor(255, 255, 255))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, t)
        p.restore()
        razones.append(razon)
    p.end()
    return im, razones


# ------------------------------------------------------------------ la pieza
NADA4 = (0.0, 0.0, 0.0, 0.0)
_RAYO = [(FILA_X - .05, y - GEMA_Y, 0.0) for y in FILA_Y]
_RAYO = [tuple(1.7 * v / math.hypot(*r) for v in r) for r in _RAYO]


class _Gema:
    """El estado que avanza con `dt` (el GO manda): giro, palabras que se reescriben, caída del error; y lo que de él necesita el shader."""

    def __init__(self):
        self.motor, self.loc, self.puesto, self.p_esq = None, {}, {}, None
        self.foto = False
        self.palabras, self.sitios, self.numero, self.forma = None, [], (None, None, None), None
        self.rx = self.ry = 0.0
        self.az = random.Random(7)
        self.cero()

    def cero(self):
        self.ang, self.ang0 = 0.0, None
        self.pasos = [-1.0] * 6
        self.ancho = list(ANCHOS)                         # el ancho de cada palabra ahora
        self.nueva = [9.0] * 6                            # segundos desde que se reescribió
        self.espera, self.pulso = 2.0, None               # cuándo toca la próxima, y el pulso (rayo, cuánto lleva) que la trae
        self.caen = None

    def manda(self, **k):
        """Uniformes propios: solo lo que cambia. Los nombres con __ son casillas (mRa__3 → mRa[3])."""
        p = self.motor.p_esc
        p.bind()
        for n, v in k.items():
            if '__' in n:
                n = n.replace('__', '[') + ']'
            if self.puesto.get(n) == v:
                continue
            self.puesto[n] = v
            if n not in self.loc:
                self.loc[n] = p.uniformLocation(n)
            if self.loc[n] < 0:
                continue
            if not isinstance(v, tuple):
                p.setUniformValue1f(self.loc[n], float(v))
            elif len(v) == 3:
                p.setUniformValue(self.loc[n], QVector3D(*v))
            else:
                p.setUniformValue(self.loc[n], QVector4D(*v))

    def cambia_textura(self, nombre, im):
        vieja = self.motor.tex.get(nombre)
        self.motor.tex[nombre] = self.motor.textura(im)
        if vieja is not None:
            vieja.destroy()

    # --- el tiempo
    def avanza(self, e):
        dt, c, f, er, k = e['dt'], e['clic'], e['fin'], e['error'], e['k']
        trabaja = e['modo'] == 'trabaja'
        if (e['modo'] == 'reposo' and self.pasos[0] >= 0) or (0 <= c < .1 and self.pasos[0] >= 0):
            self.cero()
        self.rx += (e['raton'][0] - self.rx) * min(1, dt * 3)
        self.ry += (e['raton'][1] - self.ry) * min(1, dt * 3)
        if trabaja:
            for i in range(6):
                if self.pasos[i] < 0 and (k > i or (k == i and e['paso'] > i)):
                    self.pasos[i] = 0.0
                    self.espera = 1.5
                elif self.pasos[i] >= 0:
                    self.pasos[i] = min(99.0, self.pasos[i] + dt)
            if c > .5:
                self.ang += dt * (.62 if k == 2 else .20) * _sua((c - .5) / 1.0)
            self.reescribe(dt, k)
        elif f >= 0 or er >= 0:
            self.pulso = None
        self.nueva = [min(9.0, x + dt) for x in self.nueva]
        if f >= 0 and self.ang0 is None:
            self.ang0 = self.giro(e)
        if er >= 0 and self.caen is None:
            self.caen = [i for i in range(6) if self.pasos[i] > .15]

    def reescribe(self, dt, k):
        """La acción que se repite mientras un paso espera: un pulso baja por un rayo y su palabra cambia por otra."""
        vivos = [i for i in range(6) if self.pasos[i] > 1.0]
        if self.pulso is not None:
            i, x = self.pulso
            x += dt / .42
            if x >= 1:
                self.nueva[i], self.pulso = 0.0, None
                self.ancho[i] = self.az.choice([w for w in (.15, .19, .23, .27, .31, .345) if abs(w - self.ancho[i]) > .05])
            else:
                self.pulso = (i, x)
            return
        self.espera -= dt
        if self.espera <= 0 and vivos and self.pasos[k] > 1.0:
            self.espera = {0: 1.7, 1: .75, 2: .55, 3: 2.4, 4: 2.2, 5: 1.6}[k]
            self.pulso = (k if k in vivos and k != 2 and self.az.random() < .6 else self.az.choice(vivos), 0.0)

    def giro(self, e):
        """El ángulo de la gema: en reposo se mece y mira al ratón; en cada paso, un golpe de 60 grados."""
        t, c, f = e['t'] % CICLO, e['clic'], e['fin']
        q = 2 * math.pi / CICLO
        w = lambda x: round(x / q) * q
        mece = .34 * math.sin(t * w(1.15)) + .34 * self.rx * (.35 + .65 * e['encima'])
        if c < 0:
            return mece
        if self.ang0 is not None:                                                    # al acabar, de frente por el camino más corto hacia delante
            meta = 2 * math.pi * math.ceil((self.ang0 - .4) / (2 * math.pi))
            return self.ang0 + (meta - self.ang0) * _bota(f / .75, .9) + (.115 * math.sin((f - .7) * .9) + .12 * self.rx) * _sua((f - .6) / 1.2)
        a = mece * (1 - _sua(c / .5)) + self.ang + .16 * math.exp(-c * 4.5) * math.sin(c * 21)
        return a + sum(_bota(x / .48, 1.3) * math.pi / 3 for x in self.pasos if x >= 0)

    # --- lo que ve el shader
    def bloques(self, e):
        """Los seis bloques y, al final, los de las palabras. Rectángulos en uv: centro, ancho, alto."""
        t, f, er, k = e['t'] % CICLO, e['fin'], e['error'], e['k']
        n = len(self.sitios)
        bl, be, pa, pe = [NADA4] * 6, [NADA4] * 6, [NADA4] * 4, [NADA4] * 4
        piso = -.337
        for i in range(6):
            a = self.pasos[i] - .20 if f < 0 else 9.0
            if a <= 0:
                continue
            g, v = _bota(a / .42, 2.6), self.nueva[i]
            w = self.ancho[i] * g * (1 if v > .5 else .04 + .96 * _bota(v / .40, 2.4))
            h = ALTO_B * (1 + .55 * math.exp(-a * 11) * math.cos(a * 22) + .30 * math.exp(-v * 11) * math.cos(v * 22) * (v < 2))
            y, luz, traje, giro, viva = FILA_Y[i], math.exp(-a * 7) + .55 * math.exp(-v * 6) * (v < 3), 0.0, 0.0, 1.0
            w += .010 * e['voz'] * e['trab'] * math.sin(t * 13 + i * 2) * _lim(a * 2)
            if e['modo'] == 'trabaja' and self.pasos[k] > .8:
                s = _sua((self.pasos[k] - .8) / .5)
                if k == 4:                                                              # ecualizador
                    u = abs(math.sin(self.pasos[4] * 5.2 + i * 1.1)) ** 2 * s
                    w, h, luz = w * (1 + .16 * u), h * (1 + .10 * u), luz + .16 * u
                elif k == 5:                                                            # una luz los ordena de arriba abajo
                    u = math.exp(-(((self.pasos[5] * 1.15) % 1.6 - i * .16) / .11) ** 2) * s
                    w, luz = w * (1 + .07 * u), luz + .34 * u
                elif k == 3:                                                            # prueban traje
                    traje = _sua(4 * math.sin(self.pasos[3] * 1.35 - i * .55) - 1.2) * s
            if er >= 0:                                                                 # se quedan sin color y se amontonan sobre la mesa
                debajo = sum(1 for j in self.caen or [] if j > i)
                suelo = piso + ALTO_B / 2 + debajo * (ALTO_B + .002)
                q = max(0, er - .05 * debajo)
                cae = y - 2.6 * q * q
                if cae < suelo:
                    q2 = q - math.sqrt(max(0, y - suelo) / 2.6)
                    cae = suelo + .035 * abs(math.sin(q2 * 11)) * math.exp(-q2 * 7)
                y, giro, viva, luz = cae, math.radians((-3.2, 2.4, -1.5, 2.8, -2.2, 0)[i]) * _sua(er / .6), 1 - _sua(er / .45), 0
            x = FILA_X + w / 2
            if f >= 0 and n:
                j = min(n - 1, i * n // 6)                                              # cada palabra se arma con los colores que le tocan
                mios = [q for q in range(6) if min(n - 1, q * n // 6) == j]
                px, py, pw, ph = self.sitios[j]
                parte = pw / len(mios)
                dx, dy, dw = px - pw / 2 + parte * (mios.index(i) + .5), py, parte
                d = f - .16 - .055 * i
                llega = max(.16 + .055 * q + .46 for q in mios)
                if d > 0:
                    u = _lim(d / .46)
                    s = _sua(u) * .35 + _sale(u) * .65
                    x, y = x + (dx - x) * s, y + (dy - y) * s + math.sin(math.pi * s) * (.20 - .035 * i)
                    w, h, giro = w + (dw - w) * s, h + (ph - h) * s, math.radians(math.sin(math.pi * u) * (14 - 5 * i))
                if f >= llega:
                    g = f - llega
                    if i == mios[0]:
                        habla = max(0, 1 - abs(((f - 1.7) % 4.6 - j * .26) / .20)) if f > 1.7 else 0            # la voz recorre la frase
                        gg = (1 + .17 * math.exp(-g * 9) * math.cos(g * 26)) * (1 + .055 * habla)
                        pa[j] = (px, py + .004 * habla, pw * gg, ph * gg)
                        pe[j] = (mios[0] / 5, mios[-1] / 5, .8 * math.exp(-g * 11) + .05 * habla, _lim(g / .12))
                    continue
            bl[i], be[i] = (x, y, w, h), (giro, luz, viva, traje)
        return bl, be, pa, pe

    def envia(self, e):
        self.ahora = e['t']
        self.avanza(e)
        t, c, f, er = e['t'] % CICLO, e['clic'], e['fin'], e['error']
        q = 2 * math.pi / CICLO
        w = lambda x: round(x / q) * q
        medio = self.motor.tam[0] / self.motor.tam[1] / 2
        estrecho = min(1.0, medio / .889)                                              # (en ventanas estrechas encoge solo mientras hay palabras a los lados)
        self.escala = 1 + (estrecho - 1) * (_sua(c / .5) if c > 0 else 0.0) * (1 - _sua((f - .12) / .7) if f > 0 else 1.0)
        # la gema: giro, tamaño y, si falla, la caída sobre la mesa
        a = self.giro(e)
        bx = -.10 + .05 * math.sin(t * w(.8)) - .22 * self.ry * (.35 + .65 * e['encima']) + (.07 * _sua(f / .6) if f > 0 else 0)
        bz = .04 * math.sin(t * w(.6)) * (1 - _sua(f / .3) if f > 0 else 1)
        m, tam, pos = 0.0, 1.0, 0.0
        if c > 0:
            tam -= .075 * math.exp(-c * 7) * math.cos(c * 24)
        tam += .004 * e['voz'] * e['trab'] + .020 * e['encima'] * (c < 0)
        if f > 0:
            m = _bota((f - .10) / .62, 1.5) if f > .10 else 0.0
            tam += (-.06 * math.sin(f / .10 * 1.57) if f < .10 else -.06 * math.exp(-(f - .10) * 9)) + (.030 * math.exp(-(f - .84) * 7) * math.cos((f - .84) * 24) if f > .84 else 0)
            tam *= 1 + (PANTALLA - 1) * _lim(m)
        if er >= 0:
            fondo_ = MESA + 1.06                                                       # donde se apoya
            pos = -2.4 * er * er
            if pos < fondo_:
                q2 = er - math.sqrt(-fondo_ / 2.4)
                pos = fondo_ + .16 * abs(math.sin(q2 * 10)) * math.exp(-q2 * 6.5)
            s = _bota(er / .7, 1.2)
            bz, bx = bz + .42 * s, bx * (1 - _sua(er)) + .10 * s
        ca, sa, cb, sb, cz, sz = math.cos(a), math.sin(a), math.cos(bx), math.sin(bx), math.cos(bz), math.sin(bz)
        ry_rz = ((ca * cz, -ca * sz, sa), (sz, cz, 0.0), (-sa * cz, sa * sz, ca))
        R = (ry_rz[0], tuple(cb * ry_rz[1][j] - sb * ry_rz[2][j] for j in range(3)), tuple(sb * ry_rz[1][j] + cb * ry_rz[2][j] for j in range(3)))
        inv = lambda v: tuple(sum(R[i][j] * v[i] for i in range(3)) for j in range(3))                      # del mundo a la gema (traspuesta)
        haz = _sua((c - .10) / .14) if c > 0 else 0.0
        if f > 0:
            haz *= 1 - _sua(f / .18)
        if er >= 0:
            haz *= (1 - _sua(er / .22)) * (.4 + .6 * (math.sin(er * 80) > 0))
        luz = 1.0 if er < 0 else .28 + .72 * (1 - _sua(er / .6))
        fl = .5 * math.exp(-((c - .20) / .05) ** 2) if c > 0 else 0.0
        if f > 0:
            fl += .80 * math.exp(-((f - .15) / .055) ** 2)
        ch = [NADA4] * 3                                                                 # chispas en las aristas
        if c < 0:
            for i, (x, y, cada, d) in enumerate(((-.165, .235, 5.0, .6), (.215, .17, 6.0, 3.1), (-.05, -.235, 7.5, 5.0))):
                ch[i] = (x, y, (t - d) % cada if t > d else -1.0, .9 + .6 * e['encima'])
        elif e['modo'] == 'trabaja' and self.pasos[0] >= 0:
            x = self.pasos[e['k']]
            z = int(x / 2.1) if x > 0 else 0
            ch[0] = (-.05 + .12 * math.sin(e['k'] * 2.4 + z * 1.7), .27 - .05 * abs(math.cos(e['k'] * 3 + z)), x % 2.1 - .10, 1.1)
        elif f > 0:
            hw, hh = .238 * PANTALLA, .381 * PANTALLA
            ch[0], ch[1] = (hw * .94, GEMA_Y + hh * .95, f - .98, 1.4), (-hw * .95, GEMA_Y - hh * .82, (f - 2.2) % 6.0 if f > 2.2 else -1.0, 1.2)
        barre = -9.0
        if f > .7:
            z = f - .86
            barre = (z if z < 3 else (z - 3) % 9.0) * 1.1 - .55                          # el brillo que cruza el cristal, cada nueve segundos
        bl, be, pa, pe = self.bloques(e)
        nombres = {}
        if m != self.forma:
            self.forma = m
            nombres = {f'mPl__{i}': tuple(x + (y - x) * m for x, y in zip(_A[i], _B[i])) for i in range(len(_A))}
        for i in range(6):
            x = self.pasos[i]
            cab = 1 - (1 - _lim((x - .05) / .24)) ** 2.4 if x > .05 else 0.0
            cola = _sua(f / .26) if f > 0 else _sua(er / .30) if er > 0 else 0.0
            nombres[f'mRa__{i}'] = (cab, cola, self.pulso[1] * 1.05 if self.pulso and self.pulso[0] == i else -1.0, 1.0)
            nombres[f'mTr__{i}'] = inv(_RAYO[i])
            nombres[f'mBl__{i}'], nombres[f'mBe__{i}'] = bl[i], be[i]
        for i in range(4):
            nombres[f'mPa__{i}'], nombres[f'mPe__{i}'] = pa[i], pe[i]
        for i in range(3):
            nombres[f'mCh__{i}'] = ch[i]
        self.manda(mT=t, mEsc=self.escala, mAncho=medio, mM=m, mE=tam, mZ=.36 + (.02 - .36) * _lim(m), mBar=-3.0 if c < 0 else -1.2 + 2.5 * _sua((c - .16) / .34), mGO=1.0 if c < .7 else 0.0,
                   mEnc=e['encima'] if c < 0 else 0.0, mHaz=haz, mCab=_lim((c - .09) / .15) if c > 0 else 0.0, mVoz=e['voz'] * (1.25 if e['k'] == 1 else 1.0), mTrab=e['trab'], mVid=_sua((f - .20) / .22) if f > 0 else 0.0,
                   mZoom=1 + .05 * math.exp(-max(f, 0) * 1.2), mFl=fl, mBrasa=(.55 + .45 * math.exp(-er * 2)) * _sua(er / .3) * (.8 + .2 * math.sin(t * w(1.7))) if er > 0 else 0.0, mLuz=luz, mCal=e['calidad'],
                   mTodas=_sua((f - .2) / .5) if f > 0 else 0.0, mGiro=(a * .16) % (2 * math.pi) if c > 0 else a * .16, mBarre=barre, mR0=tuple(R[i][0] for i in range(3)), mR1=tuple(R[i][1] for i in range(3)),
                   mR2=tuple(R[i][2] for i in range(3)), mPos=(0.0, pos, 0.0), mA=inv((-1.5, .30, 0.0)), mC=inv((.10, -.02, .1)), **nombres)

    def pon_palabras(self, palabras):
        palabras = [str(x).strip()[:24] for x in palabras if str(x).strip()][:4] or ['✓']
        if palabras == self.palabras:
            return
        self.palabras = palabras
        im, razones = _atlas_palabras(palabras)
        self.cambia_textura('uTex2', im)
        ancho = 2 * .201 * PANTALLA
        self.sitios = [(x, GEMA_Y - .165 * PANTALLA + y, w, h) for x, y, w, h in repartir(razones, ancho * .88, ancho * .62, ancho * .27, ancho * .026, _al_reves(palabras))]

    # --- las esquirlas: triángulos que salen de la talla girando y vuelven al borde de la pantalla con su trozo de vídeo
    def esquirlas(self, e):
        f = e['fin']
        if not .11 < f < 1.05:
            return None
        n = 34 if e['calidad'] > .6 else 16
        i = np.arange(n, dtype=np.float32)
        az = lambda k: np.modf(np.abs(np.sin(i * 127.1 + k * 311.7) * 43758.5453))[0]
        d = f - .11 - .05 * az(1)
        a = 2 * np.pi * (i + .6 * az(2)) / n
        ex, ey = np.cos(a), np.sin(a)
        sal = lambda x: 1 - (1 - np.clip(x, 0, 1)) ** 3
        hw, hh = .222 * PANTALLA, .365 * PANTALLA
        R = .20 + (.24 + .20 * az(3)) * sal(d / .42)
        v = np.clip((d - .30 - .12 * az(4)) / .36, 0, 1)
        s = v * v * (2.4 * v - 1.4)                                                      # toma impulso hacia fuera antes de volver
        k = 1 / np.maximum(np.abs(ex) / hw, np.abs(ey) / hh)
        x, y = ex * R * 1.30 + (ex * k - ex * R * 1.30) * s, GEMA_Y + ey * R * .68 + (ey * k - ey * R * .68) * s
        tam = (.046 + .064 * az(5)) * sal(d / .10) * (1 - .55 * s)
        giro, vuelco = a + (3 + 5 * az(6)) * d * (1 - s), (5 + 7 * az(7)) * d * (1 - s) + az(8) * 6 * (1 - s)
        cv, alfa = np.cos(vuelco), np.clip(d / .05, 0, 1) * (1 - np.clip((v - .86) / .14, 0, 1))
        col = np.array(COL, np.float32)[np.arange(n) % 6] / 255.0
        sale = np.zeros((n, 3, 12), np.float32)
        for j in range(3):
            b = j * 2.09 + az(9 + j) * .7
            u, w = np.cos(b) * tam, np.sin(b) * tam * cv
            px, py = u * np.cos(giro) - w * np.sin(giro), u * np.sin(giro) + w * np.cos(giro)
            sale[:, j, 0], sale[:, j, 1] = (x + px) * self.escala, (y + py) * self.escala
            sale[:, j, 2] = .5 + (px + x * .55) / (2 * hw)
            sale[:, j, 3] = .5 + (py + (y - GEMA_Y) * .55) / (2 * hh)
            sale[:, j, 4 + j] = 1.0
        sale[:, :, 7] = np.abs(cv)[:, None]
        sale[:, :, 8:11] = (col ** 2.2)[:, None, :]
        sale[:, :, 11] = alfa[:, None]
        return sale[d > 0].reshape(-1, 12)

    def dibuja_esquirlas(self, e):
        a = self.esquirlas(e)
        if a is None or not len(a):
            return
        m, g = self.motor, self.motor.g
        if self.p_esq is None:
            self.p_esq = m.programa(ESQ_V, ESQ_F, 'esquirlas')
        a = np.ascontiguousarray(a, np.float32)
        p = self.p_esq
        g.glEnable(0x0BE2)                                                               # BLEND: SRC_ALPHA, ONE_MINUS_SRC_ALPHA
        g.glBlendFunc(0x0302, 0x0303)
        p.bind()
        m.uniformes(p, uRes=(m.tam[0], m.tam[1]), uClaro=1.0 if CLARO_ESTUDIO else 0.0)
        m.poner(p, 'uFoto', 0, m.tex['uTex1'].textureId())
        m.vbo.bind()
        m.vbo.allocate(a.tobytes(), a.nbytes)
        for loc in range(3):
            p.enableAttributeArray(loc)
            p.setAttributeBuffer(loc, 0x1406, loc * 16, 4, 48)
        g.glDrawArrays(0x0004, 0, len(a))
        for loc in range(3):
            p.disableAttributeArray(loc)
        m.vbo.release()
        g.glDisable(0x0BE2)


_g = _Gema()


# ------------------------------------------------------------------ el contrato con motor.py
def iniciar(motor):
    familias = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(go_vivo.recurso('clash.ttf'))))
    if familias:
        _f['n'] = familias[0]
    _g.__init__()
    _g.motor = motor
    from go_vivo.motor import Guion
    _g.envia(Guion().estado(0.0))


def texturas():
    im = QImage(8, 8, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    return {'uTex0': _letrero(), 'uTex1': _sin_foto(), 'uTex2': im}


def foto(motor, imagen):
    """El fotograma del usuario, dentro del cristal (None o vacío: vuelve el logo)."""
    if imagen is None or imagen.isNull():
        if _g.foto:
            _g.cambia_textura('uTex1', _sin_foto())
        _g.foto = False
        return
    _g.cambia_textura('uTex1', _vertical(imagen))
    _g.foto = True


def reiniciar():
    _g.cero()
    if _g.motor is not None:
        from go_vivo.motor import Guion
        _g.motor.ctx.makeCurrent(_g.motor.sup)
        _g.envia(dict(Guion().estado(0.0), t=_g.ahora))                             # (en el mismo instante del ambiente: el primer cuadro del reposo ya cuadra)


def zona_go(W, H):
    return W / 2, 540 - GEMA_Y * 1080, 310.0


def dibujar_gl(motor, e):
    """Las esquirlas de la apertura; y deja en el shader el estado del cuadro siguiente."""
    if _g.foto and not e['hay_foto']:
        foto(motor, None)
    _g.dibuja_esquirlas(e)
    _g.pon_palabras(e['palabras'])
    _g.envia(e)


def _sprite(pct, k):
    """El número ya pintado a la escala de la pantalla: solo se rehace cuando cambia."""
    if _g.numero[:2] == (pct, k):
        return _g.numero[2]
    cam = QPainterPath()
    cam.addText(0, 0, _fuente(286, 660), str(pct))
    cam.addText(cam.boundingRect().right() + 12, -114, _fuente(108, 600), '%')
    b = cam.boundingRect()
    caja = QRectF(b.x() - 6, b.y() - 6, b.width() + 12, b.height() + 12)
    im = QImage(int(caja.width() * k) + 1, int(caja.height() * k) + 1, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    m = _pintor(im)
    m.scale(k, k)
    m.translate(-caja.topLeft())
    if CLARO_ESTUDIO:
        m.fillPath(cam, QColor(22, 21, 28))
    else:
        g = QLinearGradient(0, -205, 0, 0)
        g.setColorAt(0, QColor(255, 252, 246))
        g.setColorAt(1, QColor(226, 214, 200))
        m.fillPath(cam, QBrush(g))
    m.end()
    _g.numero = (pct, k, (im, caja))
    return _g.numero[2]


def pintar(p, W, H, e):
    """El porcentaje, limpio, abajo a la izquierda de la gema."""
    c, f, er = e['clic'], e['fin'], e['error']
    if c <= .12 or f >= .5:
        return
    s = getattr(_g, 'escala', 1.0)
    p.translate(W / 2, H / 2)
    p.scale(s, s)
    ent, sal = _bota((c - .12) / .45, 1.5), _sua((f - .12) / .34)
    u = e['paso'] - e['k']
    late = 1 + .045 * math.exp(-u * 7) * (e['k'] > 0) + (.07 * math.exp(-f * 6) if f > 0 else 0)
    im, caja = _sprite(e['pct'], p.transform().m11())
    p.translate(-898, 350 + (1 - ent) * 300 + sal * 60)
    p.scale(late * (1 - .12 * sal), late * (1 - .12 * sal))
    p.setOpacity(_lim(ent) * (1 - sal) * (1 - .6 * _sua(er / .6) if er > 0 else 1))
    p.drawImage(caja, im)
