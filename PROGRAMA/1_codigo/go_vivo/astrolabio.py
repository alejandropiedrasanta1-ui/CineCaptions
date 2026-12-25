# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/astrolabio.py — v6.14: «Astrolabio vivo»: el GO de bronce de siempre, trazado por rayos, con un corazón de plasma dentro del cristal.
"""
Seis aros giran alrededor del cristal, uno por paso. El del paso en curso baja y tiembla (de vez en cuando el plasma lo tienta con un arco y casi encaja) y, al empezar el
siguiente, encaja con un golpe; el del último, al terminar. Entonces se cierra un diafragma de nueve hojas, estalla la onda y al abrirse está el vídeo con sus palabras.

El movimiento (inercias, golpes, postura) se calcula aquí, en doble precisión, y el shader solo recibe el resultado: así aguanta horas sin temblar. La escena se dibuja en
un lienzo propio que encoge con la calidad; la cifra se compone después, siempre nítida.
"""
import math
import random
import threading
import unicodedata

import numpy as np
from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat

from go_vivo import recurso
from go_vivo.motor import CAB, GL, MAIN, VERT, suave

NOMBRE = 'Astrolabio vivo'
BRILLO, UMBRAL, VINETA, GRANO = 0.58, 1.05, 0.42, 0.022
FRAG = 'vec3 escena(vec2 uv){ return vec3(0.); }'                            # (todo lo dibuja dibujar_gl en su propio lienzo)

ESCALA = 0.88                                                               # del mecanismo a la pantalla: deja sitio al menú y a los botones
RADIOS = (.321, .349, .376, .404, .432, .458)                               # los aros, de dentro afuera
RADIOS_FIN = (.4035, .4125, .4240, .4345, .4470, .4580)                     # recogidos como el barril de un objetivo
ANCHOS = (.008, .016, .007, .017, .007, .015)
CAIDAS = (.50, .64, .55, .72, .62, .76)                                     # lo inclinado que va cada aro suelto
RITMOS = (1.24, -.90, 1.04, -.72, .86, -.60)                                # rad/s de su balanceo
GOLPES = (2.5, .65, 4.3, 1.35, 3.55, 5.45)                                  # por dónde encaja cada uno
ENCAJE_S = 0.20
COLORES = ((.10, 1., .48), (.08, .72, 1.), (.56, .30, 1.), (1., .40, .05), (1., .18, .50), (.12, 1., .50))
ROJO = (1., .10, .04)
VERDE = QColor(92, 255, 166)

_hilo = threading.local()                                                   # el mecanismo del motor que está dibujando en este hilo

ESCENA = r'''
uniform vec3 uBi[3],uM[18]; uniform vec4 uAro[6],uGol[6],uRayo[4],uOla,uPos; uniform vec3 uCol,uFuego,uChispa; uniform vec2 uRayoI[4];
uniform float uGiro,uHund,uAp,uAb,uF,uCl,uLat,uAv,uGema,uPasoK,uVid,uZoom,uDial,uCal,uSube,uEnc,uRojo,uTalla; uniform int uCero;
const float WA[6]=float[6](.0080,.0160,.0070,.0170,.0070,.0150);
const float HA[6]=float[6](.0100,.0070,.0110,.0080,.0120,.0090);
float sat(float x){return clamp(x,0.,1.);}
float sua(float x){x=sat(x);return x*x*(3.-2.*x);}
vec3 colPaso(float i){int k=int(clamp(i,0.,5.));return vec3[6](vec3(.10,1.,.48),vec3(.08,.72,1.),vec3(.56,.30,1.),vec3(1.,.40,.05),vec3(1.,.18,.50),vec3(.12,1.,.50))[k];}
vec3 aCuerpo(vec3 p){return vec3(dot(uBi[0],p),dot(uBi[1],p),dot(uBi[2],p));}
vec3 delCuerpo(vec3 q){return q.x*uBi[0]+q.y*uBi[1]+q.z*uBi[2];}
vec3 aAro(int k,vec3 p){return vec3(dot(uM[k*3],p),dot(uM[k*3+1],p),dot(uM[k*3+2],p));}
vec3 delAro(int k,vec3 q){return q.x*uM[k*3]+q.y*uM[k*3+1]+q.z*uM[k*3+2];}

float caja(vec2 q,float r){q+=r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
// dientes de verdad: un trapecio por diente, doblando el ángulo
float diente(float r,float ph,float N,float R,float s){ float a=(mod(ph+PI,2.*PI)-PI)/N; vec2 q=vec2(r*cos(a)-R,abs(r*sin(a))); q.y+=s*q.x*.32; return caja(vec2(abs(q.x)-.0062,q.y-.0040),.0012); }
// el tren de engranajes: sol de 90 dientes, seis satélites de 12 y corona de 114 (engranan de verdad)
float ruedas(vec3 p,out float id){
 float r=length(p.xy),a=atan(p.y,p.x); id=7.;
 float d2=min(r-.2285,diente(r,90.*a-uGiro,90.,.2325,1.)); d2=max(d2,.205-r);
 float d=caja(vec2(d2,abs(p.z+.004)-.0150),.0022);
 float e2=min(.2985-r,diente(r,114.*a+uGiro,114.,.2945,-1.)); e2=max(e2,r-.3085);
 float e=caja(vec2(e2,abs(p.z+.006)-.0190),.0022); if(e<d){d=e;id=8.;}
 float i=floor(a/(PI/3.)+.5)*PI/3.; vec2 q=vec2(p.x*cos(i)+p.y*sin(i),-p.x*sin(i)+p.y*cos(i))-vec2(.2635,0.);
 float rr=length(q),aa=atan(q.y,q.x);
 float g2=min(rr-.0272,diente(rr,12.*aa+PI+uGiro,12.,.0310,1.));
 float ag=aa+uGiro/12.; ag=mod(ag,PI*.4)-PI*.2; g2=max(g2,.0048-length(rr*vec2(cos(ag),sin(ag))-vec2(.0190,0.)));
 float g=caja(vec2(g2,abs(p.z+.009)-.0110),.0018); if(g<d){d=g;id=9.;}
 float ge=length(vec3(q,(p.z-.001)*1.5))-.0105; if(ge<d){d=ge;id=10.;}
 float pl=max(r-.300,p.z+.030); if(pl<d){d=pl;id=11.;}
 float bi=length(vec2(r-.2075,(p.z-.012)*.8))-.0085; if(bi<d){d=bi;id=12.;}
 return d;
}
float mapa(vec3 p,out float id){
 float d=1e3; id=0.; vec3 q; float e, lp=length(p);
 for(int k=uCero;k<6;k++){ if(abs(lp-uAro[k].x)-.020-abs(uAro[k].y)>d) continue; q=aAro(k,p); q.z-=uAro[k].y; float r=abs(length(q.xy)-uAro[k].x), x=min(r/WA[k],1.); e=caja(vec2(r-WA[k],abs(q.z)+.0028*x*x-HA[k]),.0026); if(e<d){d=e;id=float(k)+1.;} }
 if(uF<.30){ q=aCuerpo(p); float b=max(length(q.xy)-.312,abs(q.z+.005)-.034); if(b>.012){ if(b<d){d=b;} } else { float i2; e=ruedas(q,i2); if(e<d){d=e;id=i2;} } }
 return d;
}
float mapa1(vec3 p){float i;return mapa(p,i);}
// (bucles con límites que el compilador no conoce: si los desenrolla, el shader tarda segundos en compilar)
vec3 normal(vec3 p){float h=.0007/max(uCal,.5); vec3 n=vec3(0.); for(int i=uCero;i<4;i++){ vec3 e=.5773*(2.*vec3(float(((i+3)>>1)&1),float((i>>1)&1),float(i&1))-1.); n+=e*mapa1(p+e*h); } return normalize(n);}

// el estudio de luces que se refleja en el metal
float panel(vec3 d,vec3 L,vec3 U,vec2 s,float b){ float k=dot(d,L); if(k<=0.) return 0.; vec3 V=cross(L,U); vec2 q=abs(vec2(dot(d,V),dot(d,U))/k)-s; return smoothstep(b,-b,q.x)*smoothstep(b,-b,q.y); }
const vec3 LUZ=vec3(-.6203,.6203,.4802);
vec3 entorno(vec3 d,float ro){
 vec3 c=mix(vec3(.006,.014,.015),vec3(.030,.060,.062),smoothstep(-.5,1.,d.y));
 float b=.05+ro*.7;
 c+=vec3(1.,.86,.66)*2.6*panel(d,LUZ,normalize(vec3(.4,.75,-.45)),vec2(.36,.17),b);
 c+=vec3(1.,.80,.56)*.50*panel(d,normalize(vec3(-.16,.30,.93)),normalize(vec3(.25,.93,-.35)),vec2(.40,.045),b*.6);
 c+=vec3(1.,.74,.48)*.055*sat(d.z);
 c+=vec3(.30,1.,.82)*1.3*panel(d,normalize(vec3(.92,-.05,.30)),vec3(0,1,0),vec2(.12,.9),b*.8);
 c+=vec3(1.,.55,.25)*.75*panel(d,normalize(vec3(.1,-.85,.5)),normalize(vec3(0,.5,.85)),vec2(.8,.12),b);
 c+=vec3(1.,.9,.75)*2.2*panel(d,normalize(vec3(.35,.90,-.25)),vec3(1,0,0),vec2(.3,.7),b);
 return c;
}
float sombra(vec3 p,vec3 l){ if(uCal<.6) return .8; float r=1.,t=.012; for(int i=uCero;i<12;i++){ float h=mapa1(p+l*t); r=min(r,11.*h/t); t+=clamp(h,.012,.08); if(r<.01||t>.5) break; } return sat(r); }
float oclus(vec3 p,vec3 n){ int N=uCal<.6?1:3; float o=0.,s=1.; for(int i=uCero;i<N;i++){ if(N==1){ o=(.022-mapa1(p+n*.022))*3.; break; } float h=.006+.020*float(i); o+=(h-mapa1(p+n*h))*s; s*=.72; } return sat(1.-10.*o); }

vec3 estrellas(vec2 p){
 vec3 c=vec3(0.); for(int k=0;k<3;k++){ float e=14.+17.*float(k); vec2 g=p*e+float(k)*7.3, i=floor(g), f=fract(g)-.5; float h=h21(i); if(h>.86){ vec2 o=(h22(i+3.1)-.5)*.7; float d=length(f-o)/e; float tw=.6+.4*sin((h>.93?uOla.x:uOla.y)+h*140.); c+=mix(vec3(.75,1.,.95),vec3(1.,.82,.55),h22(i).x)*tw*pow((h-.86)*7.1,3.)*(1.1e-6/(d*d+.5e-6))*1.2; } } return c; }
vec3 fondo(vec2 uv){
 float r=length(uv); vec2 w=uv*1.5+uOla.zw; float n=uCal<.6?ruido(w*2.+4.)*.6+ruido(w*4.3)*.3:fbm(w+fbm(w*1.7+4.)*.9);
 vec3 c=mix(vec3(.0025,.0075,.0095),vec3(.008,.036,.036),smoothstep(.25,.85,n))*mix(vec3(1.),vec3(1.5,.55,.45),uRojo);
 c+=vec3(.05,.030,.012)*pow(sat(1.-length(uv-vec2(-.95,.62))*.75),2.)*(.7+.6*n);
 c+=estrellas(uv)*.55*(1.-.6*uRojo);
 // la esfera de reloj del Inicio de siempre, gigante y fuera de foco
 float a=atan(uv.y,uv.x)+uDial; float g=smoothstep(.014,.0,abs(r-.70))+.8*smoothstep(.012,.0,abs(r-.80)); g+=.55*smoothstep(.70,.715,r)*smoothstep(.80,.785,r)*smoothstep(.75,.98,cos(a*60.)); c+=vec3(.22,.13,.055)*g*.17*(.4+.6*sat(-uv.x*.8+uv.y+.4));
 return c; }

vec3 plasma(vec2 q,vec3 rd,float txt){ // q en -1..1 dentro del cristal
 float r2=dot(q,q); if(r2>1.) return vec3(0.); int N=int(mix(8.,24.,sat((uCal-.35)/.6))); float zz=sqrt(1.-r2); vec3 p=vec3(q,zz),d=normalize(vec3(rd.xy*.5-q*.22,-1.)); float st=2.*zz/float(N); vec3 s=vec3(0.); float T=1.;
 p+=d*st*(.25+.5*h21(gl_FragCoord.xy));
 float imp=uF>0.?sua((uF-.09)/.17):0.; mat2 g2=rot(uPos.w);
 for(int i=uCero;i<N;i++){ float r=length(p); vec3 w=p; w.xy=rot(1.9*(1.-r)+uPos.z)*w.xy; w.xz=g2*w.xz; vec3 k=w*(2.5+imp*2.); float n=ruido3(k+vec3(uPos.xy,0.)); n=ruido3(k*1.5+n*1.9+vec3(uPos.yx,3.))*.62+(uCal<.6?.19:ruido3(k*3.4+n*2.4-vec3(uPos.xy*1.4,0.))*.38);
  float f=1.-abs(2.*n-1.); f=pow(f,uFuego.y); float cap=smoothstep(.22,.80,r)*smoothstep(1.02,.90,r); float den=f*(cap*1.15+.10)+.35*pow(sat(n-.45),2.)*cap;
  float cal=f*f; vec3 co=mix(uCol*uCol*uCol*.30,uCol,sat(cal*1.25)); co=mix(co,vec3(1.),sat(cal*cal*1.3-.45)*.9*(1.-uRojo));
  s+=T*co*den*st*(uFuego.x+imp*10.); T*=exp(-den*st*1.4); p+=d*st; }
 return s*(1.-.90*txt); }

float rayo(vec2 p,vec2 a,vec2 b,float s){ vec2 d=b-a; float l=length(d); vec2 t=d/l,n=vec2(-t.y,t.x); vec2 q=vec2(dot(p-a,t),dot(p-a,n)); float x=q.x/l; if(x<-.12||x>1.12||abs(q.y)>.12) return 0.; float e=sin(sat(x)*PI); float o=(ruido(vec2(x*7.+s,s*3.1))-.5)*.085+(ruido(vec2(x*23.-s,s*1.7))-.5)*.030+(ruido(vec2(x*60.,s*5.))-.5)*.010; float dd=abs(q.y-o*e)+max(0.,max(-x,x-1.))*l; return .0011/(dd+.0006)*smoothstep(.10,.0,dd); }

vec3 bronce(vec3 p,vec3 n,vec3 rd,float ro,vec3 F0,float oc,float so,vec3 T,float an){
 vec3 rf=reflect(rd,n); float fr=pow(1.-sat(dot(n,-rd)),5.); vec3 F=F0+(1.-F0)*fr*.6;
 vec3 re=entorno(rf,ro);
 // un rebote de verdad: los aros se reflejan unos en otros
 if(uCal>.75){ float t=.012,i2=0.; bool to=false; for(int i=uCero;i<18;i++){ float d=mapa(p+rf*t,i2); if(d<.0015){to=true;break;} t+=max(d,.004); if(t>.7) break; } if(to) re=mix(vec3(.16,.075,.028)*(.35+1.4*sat(rf.y*.4+.4)),uCol*.10,.35); }
 vec3 c=F*re*(.25+.75*oc);
 vec3 H=normalize(LUZ-rd); float th=dot(T,H); float es=pow(sqrt(max(0.,1.-th*th)),150.)*sat(dot(n,LUZ)+.25); c+=F0*vec3(1.,.88,.70)*es*an*2.4*so;
 H=normalize(normalize(vec3(.8,.15,.55))-rd); th=dot(T,H); c+=F0*vec3(.45,1.,.85)*pow(sqrt(max(0.,1.-th*th)),70.)*an*.7;
 return c+F0*vec3(1.,.85,.65)*sat(dot(n,LUZ))*.17*so; }

vec3 escena(vec2 uv,out float ver){
 ver=0.; vec2 u0=uv; float f=uF, onda=0.;
 if(f>.36&&f<2.5){ float w=f-.36, d=length(uv), ra=w*1.55; onda=exp(-pow((d-ra)*17.,2.))*exp(-w*3.2); uv-=normalize(uv+1e-5)*onda*.045; }
 uv*=uZoom;
 const float D=2.6; vec3 ro=vec3(0,0,D), rd=normalize(vec3(uv,-D)); vec3 col=vec3(0.); float r0=length(uv);
 vec3 luzP=uCol*uFuego.z; if(f>0.) luzP*=f<.30?1.+5.*sua(f/.25):(1.6*exp(-(f-.30)*2.6)+.35);
 // resplandor que se escapa entre los aros
 vec2 dr=uv/max(length(uv),1e-4); float ha=.45+1.9*ruido3(vec3(dr*5.,uPos.x*.6+9.))*ruido3(vec3(dr*13.,9.-uPos.y*.8)); float apag=f>.30?exp(-(f-.30)*2.):1.;
 vec3 fuga=luzP*ha*(.055*exp(-r0*4.6)+.040*exp(-r0*2.2)*uSube)*apag;
 float t=D-.56,tm=D+.56; bool hit=false; float id=0.; float bb=dot(ro,rd), dist2=D*D-bb*bb; int NP=int(mix(46.,80.,sat((uCal-.35)/.5)));
 if(dist2<.29){ float me=sqrt(.29-dist2); t=-bb-me; tm=me-bb; for(int i=0;i<NP;i++){ float d=mapa(ro+rd*t,id); if(d<.0005/uCal){hit=true;break;} t+=d*.92; if(t>tm) break; } }
 vec3 bo=aCuerpo(ro), bd=aCuerpo(rd); if(!hit) t=1e3;
 // ---- el diafragma y, detrás, el vídeo
 vec3 cI=vec3(0.); bool iris=false;
 if(f>.05){ float ti=(.004-bo.z)/bd.z; vec2 q=(bo+bd*ti).xy; float rq=length(q); float lim=uAro[0].x+.004; if(f<.36) lim=.318;
  if(rq<lim && ti<t+.02){
   float gi=-2.2*uAp+.5; int top=-1; float dt=0.,dn=0.; const int N=9; float dd[9]; vec2 nn[9];
   for(int i=0;i<N;i++){ float a=gi+float(i)*2.*PI/float(N); vec2 n=vec2(cos(a),sin(a)); float s=dot(q,vec2(-n.y,n.x)); nn[i]=n; dd[i]=dot(q,n)-uAp+.55*s*s-.10*s*uAp; }
   for(int i=0;i<N;i++){ int j=(i+1)%N; if(dd[i]>0.&&dd[j]<=0.){ top=i; dt=dd[i]; dn=-dd[j]; } }
   if(top>=0){ iris=true; t=ti; hit=true; vec2 n2=nn[top]; vec3 n=normalize(vec3(n2*.16+vec2(-n2.y,n2.x)*.10,1.)); vec2 g=vec2(dot(q,n2),dot(q,vec2(-n2.y,n2.x))); float ve=ruido(vec2(g.x*420.,g.y*9.))*.6+ruido(vec2(g.x*130.,g.y*4.))*.4; n=normalize(n+vec3(n2*(ve-.5)*.10,0.)); vec3 F0=mix(vec3(.62,.37,.17),vec3(.95,.62,.33),ve)*.8;
    vec3 rf=reflect(rd,delCuerpo(n)); cI=F0*(entorno(rf,.20)+.10); cI*=.40+.60*smoothstep(0.,.055,dn); cI+=F0*2.2*smoothstep(.0028,.0006,dt)*(.35+.65*sat(dot(n2,vec2(-.6,.7))+.4)); cI*=.55+.45*smoothstep(0.,.03,lim-rq);
    float fu=f<.36?sua((f-.05)/.22):exp(-(f-.36)*9.); cI+=luzP*fu*(1.4*exp(-dt*150.)+.35*exp(-rq*9.));
   } else if(f>.33){ float tv=(-.085-bo.z)/bd.z; vec2 v=(bo+bd*tv).xy; iris=true; hit=true; t=ti; float bor=min(uAp,uAro[0].x-WA[0]);
    if(uVid>.5){ float z=(1.+.22*exp(-(f-.36)*3.2))*uAb; cI=pow(texture(uTex1,v/(.86*z)+.5).rgb,vec3(2.2))*1.28; cI*=mix(1.,.50,smoothstep(.02,-.30,v.y)*sua((f-.7)*3.)); }
    else { vec2 w=rot(1.6*exp(-length(v)*4.)+uDial*3.)*v*4.; float n=fbm(w+uPos.xy*.25+fbm(w*1.5+3.)*1.3); cI=mix(vec3(.002,.012,.009),uCol*vec3(.05,.15,.12),pow(n,2.6)*2.)*(.45+1.25*smoothstep(.08,.40,length(v))); }
    cI*=mix(.16,1.,smoothstep(0.,.075,bor-rq+.012)); cI+=uCol*.26*exp(-(bor-rq)*60.)*sua((f-.5)*2.)*(.85+.15*uLat); cI+=vec3(.8,1.,.92)*.055*smoothstep(.012,-.012,abs(dot(q,normalize(vec2(1.,-.8)))+.17+.02*sin(uOla.y))-.05)*sua((f-.7)*2.); cI+=(vec3(1.)*.9+uCol*2.)*exp(-(f-.36)*9.); }
  } }
 if(f>.36) fuga+=uCol*sua((f-.4)/.8)*(.070*exp(-max(r0-.47,0.)*8.)+.035*exp(-r0*1.6))*ha*(.9+.2*uLat);
 if(!hit) col=fondo(u0)+fuga;
 else if(iris) col=cI;
 else {
  vec3 p=ro+rd*t, n=normal(p); mapa(p,id); float oc=oclus(p,n); float so=.25+.75*sombra(p+n*.002,LUZ);
  vec3 F0=vec3(.80,.42,.165); float rug=.20; vec3 em=vec3(0.); vec3 T; float ani=1.; float mate=0.; vec3 q;
  if(id<6.5){ int k=int(id-.5); float R=uAro[k].x; q=aAro(k,p); q.z-=uAro[k].y; float r=length(q.xy); vec2 er=q.xy/r; vec3 ln=aAro(k,n); float a0=atan(q.x,q.y), ang=a0+uAro[k].z; float x=fract(ang/(2.*PI)), y=(r-R+WA[k])/(2.*WA[k]); float cara=smoothstep(.55,.85,abs(ln.z)); float lod=max(log2(4096./(2.*PI*R*uRes.y/uZoom))+.1,0.);
   float fila=float(k); vec2 tc=vec2(x,1.-(fila+1.-clamp(y,.03,.97))/8.); vec3 tx=textureLod(uTex0,tc,lod).rgb; vec2 e=vec2(1./4096.,1./1024.)*exp2(lod); float hx=textureLod(uTex0,tc+vec2(e.x,0),lod).r-textureLod(uTex0,tc-vec2(e.x,0),lod).r, hy=textureLod(uTex0,tc+vec2(0,e.y),lod).r-textureLod(uTex0,tc-vec2(0,e.y),lod).r;
   vec3 lt=vec3(er.y,-er.x,0.); ln=normalize(ln-cara*(lt*hx*.85+vec3(er,0.)*hy*.85)); n=normalize(delAro(k,ln)); T=normalize(delAro(k,lt));
   float de=uCal<.6?ruido(vec2(x*180.+fila*9.,y*3.))*.6+.2:fbm(vec2(x*90.+fila*9.,y*3.)); float ray=ruido(vec2(x*40.,y*26.+fila*5.)); float hue=1.-tx.r; F0=mix(F0,vec3(.96,.62,.30),float((k+1)%2)*.6); F0*=.78+.36*de; rug=.13+.22*de+.10*ray; mate=cara*sat(hue*1.1); float pat=smoothstep(.52,.78,de+.30*hue)*cara; F0=mix(F0,vec3(.10,.30,.23),pat*.55); rug+=pat*.3; ani=cara*(1.-.7*hue);
   // al encajar, la luz corre por las runas desde el punto del golpe
   float lit=uAro[k].w, corre=0., yy=uGol[k].y; if(yy>=0.&&yy<.8){ float a1=a0-(PI*.5-uGol[k].z); float aw=atan(sin(a1),cos(a1)); corre=exp(-pow((abs(aw)-yy*9.)*2.6,2.))*step(yy,.5); lit*=smoothstep(0.,.25,yy*9.-abs(aw)+.25); }
   vec3 verde=mix(colPaso(5.),vec3(1.,.12,.05),uRojo);
   em=tx.g*cara*verde*(lit*3.6+corre*6.)+tx.g*cara*vec3(.02,.10,.06); em+=uCol*corre*cara*.35; em+=tx.g*cara*uCol*uGol[k].x; }
  else { q=aCuerpo(p); float r=length(q.xy); vec2 er=q.xy/max(r,1e-4); T=delCuerpo(vec3(-er.y,er.x,0.)); float a=atan(q.y,q.x); float de=uCal<.6?.5:fbm(er*7.+r*40.); F0*=.80+.34*de; rug=.15+.2*de;
   if(id<7.5){ F0=vec3(.92,.56,.25)*(.80+.35*de); float ca=smoothstep(.0045,.0025,abs(r-.2195)); float pr=smoothstep(.004,-.004,mod(PI*.5-a,2.*PI)/(2.*PI)-uAv); F0*=1.-.85*ca; em=mix(colPaso(5.),vec3(1.,.12,.05),uRojo)*ca*(pr*3.2*step(.001,uAv)+.03); }
   else if(id<8.5){ float rem=smoothstep(.0032,.0022,length(vec2((mod(a+PI/24.,PI/12.)-PI/24.)*r,r-.3035))); F0*=mix(1.,1.35,rem); }
   else if(id<9.5){ F0=vec3(.74,.34,.15)*(.8+.4*de); float i=floor(a/(PI/3.)+.5)*PI/3.; vec2 c=.2635*vec2(cos(i),sin(i)); vec2 e=normalize(q.xy-c+1e-5); T=delCuerpo(vec3(-e.y,e.x,0.)); }
   else if(id<10.5){ float i=mod(1.-floor(a/(PI/3.)+.5)+12.,6.); float ce=sat((uGema-i)*4.); float act=(uPasoK==i)?.45+.40*uLat:0.; F0=vec3(.05,.12,.09); rug=.05; ani=0.; em=colPaso(i==0.?5.:i)*(ce+act*2.6)*(1.-.85*uRojo)+vec3(.0,.04,.02); }
   else if(id<11.5){ F0=vec3(.02,.075,.055)*(1.+.8*smoothstep(.6,1.,sin(a*180.)*sin(r*900.))*step(.6,uCal)); rug=.35; ani=.3; }
   else { F0=vec3(1.,.76,.46); rug=.07; ani=.6; } }
  col=bronce(p,n,rd,rug,F0,oc,so,T,ani); col*=1.-.72*mate;
  // la luz del plasma baña el bronce
  vec3 cen=delCuerpo(vec3(0,0,.05-.05*uHund)); vec3 lv=cen-p; float ld=length(lv); lv/=ld; float dif=sat(dot(n,lv)*.75+.25); vec3 rf=reflect(rd,n); float bq=length(cross(rf,cen-p)); float ref=dot(rf,cen-p)>0.?smoothstep(.24,.05,bq):0.; if(f<.36) col+=luzP*F0*(dif*.0075/(ld*ld*ld*4.+.006)+ref*.9)*(.30+.70*oc);
  else col+=luzP*F0*dif*.22;
  col+=em; col*=1.-.62*uRojo; }
 // ---- el cristal con el plasma dentro
 if(f<.34){ vec3 c0=vec3(0.,0.,-.012-.055*max(uHund,0.)+.02*min(uHund,0.)+.010*uEnc-(f>0.?.13*sua(f/.16):0.)); vec3 es=vec3(.2,.2,.105); vec3 o=(bo-c0)/es,d=bd/es; float A=dot(d,d),Bq=dot(o,d),C=dot(o,o)-1.; float h=Bq*Bq-A*C; if(h>0.){ float tg=(-Bq-sqrt(h))/A; if(tg<t+.02 && !iris){ vec3 g=o+d*tg; vec3 gn=normalize(delCuerpo(normalize(g/es))); vec2 q=g.xy; float rq=length(q);
   vec2 tt=vec2(q.x*.5,q.y)/max(uTalla,.02)+.5; float bl=textureLod(uTex2,tt,5.2).a, bl2=textureLod(uTex2,tt,3.8).a; // la sombra que abre sitio a la cifra
   float ex=smoothstep(1.0,.985,rq); ver=ex;
   vec3 in_=vec3(.0015,.008,.006)+uCol*.015*(1.-rq); in_+=plasma(q,bd,sat(bl*1.7))*(f>0.?1.+3.*sua((f-.09)/.17):1.);
   if(uCl>0.&&uCl<1.) in_+=(vec3(.6)+uCol*2.)*1.5*exp(-uCl*11.)*exp(-pow((rq-uCl*8.)*5.,2.));
   in_*=1.-.72*sat(bl2*1.3); in_+=uCol*bl*.20*uFuego.z;
   in_*=mix(1.,.25,smoothstep(.80,1.,rq));
   float fr=.03+.75*pow(1.-sat(dot(gn,-rd)),3.5); vec3 rf=reflect(rd,gn); in_+=entorno(rf,.03)*fr;
   { vec2 a7=q-vec2(.10,-.10); float ar=length(a7), an7=atan(a7.y,a7.x)-2.35; in_+=vec3(.95,1.,.96)*.42*smoothstep(.030,.0,abs(ar-.93)-.035*cos(clamp(an7*1.9,-1.57,1.57)))*smoothstep(.85,.55,abs(an7)); in_+=vec3(.9,1.,.95)*.055*smoothstep(1.02,.2,length((q-vec2(-.20,.42))/vec2(.72,.44))); }
   in_+=uCol*.5*uFuego.z*smoothstep(.84,.97,rq)*smoothstep(1.,.97,rq)*(.3+.7*sat(-q.y+.2));
   col=mix(col,in_,ex); } } }
 // ---- arcos del plasma a los aros
 for(int i=0;i<4;i++) if(uRayoI[i].x>.004) col+=(uCol*1.1+vec3(.55))*rayo(uv,uRayo[i].xy,uRayo[i].zw,uRayoI[i].y)*uRayoI[i].x*2.4;
 if(uChispa.z>.004) col+=(uCol+vec3(.5,.4,.2))*exp(-length(uv-uChispa.xy)*26.)*uChispa.z;
 // ---- la onda del final
 if(f>.30&&f<2.6){ float w=f-.36,ra=w*1.55,d=length(u0),tr=ra-d; float fr=exp(-abs(tr)*(tr>0.?9.:190.))*step(0.,w)*exp(-w*3.4); float rz=.55+.9*ruido3(vec3(normalize(u0+1e-5)*16.,w*3.)); col+=(uCol*1.3+.12)*fr*(tr>0.?.42*rz:1.); col+=(uCol+vec3(.8))*exp(-abs(tr)*230.)*exp(-w*3.)*1.6*step(0.,w); float fl=f<.36?sua((f-.30)/.06):exp(-w*11.); col+=(uCol+vec3(.7))*fl*(1.0*exp(-r0*6.5)+.015); }
 return col; }
void main(){ vec2 uv=(vUv-.5)*vec2(uRes.x/uRes.y,1.); float v; vec3 c=escena(uv,v); oCol=vec4(max(c,0.),v); }
'''

# la escena (que puede venir pequeña) al lienzo del motor, con la cifra nítida pegada al plano del mecanismo
COMPONER = r'''
uniform sampler2D uEscena,uTexto; uniform vec3 uBi[3],uTinta; uniform vec2 uPx; uniform float uZoom,uEsc,uFino;
vec3 escena(vec2 uv){ vec4 s=texture(uEscena,vUv); vec3 c=s.rgb;
 if(uFino>0.){ vec3 m=(texture(uEscena,vUv+vec2(uPx.x,0.)).rgb+texture(uEscena,vUv-vec2(uPx.x,0.)).rgb+texture(uEscena,vUv+vec2(0.,uPx.y)).rgb+texture(uEscena,vUv-vec2(0.,uPx.y)).rgb)*.25; c=max(c+(c-m)*uFino,0.); }
 if(uEsc>.01&&s.a>.01){ vec3 ro=vec3(0.,0.,2.6),rd=vec3(uv*uZoom,-2.6); float z0=dot(uBi[2],ro),z1=dot(uBi[2],rd),t=(.075-z0)/z1; vec3 p=ro+rd*t; vec2 q=vec2(dot(uBi[0],p),dot(uBi[1],p))/.2/uEsc; vec2 k=vec2(q.x*.5,q.y)+.5; if(k.x>0.&&k.x<1.&&k.y>0.&&k.y<1.) c=mix(c,uTinta,texture(uTexto,k).a*smoothstep(.35,.9,s.a)); }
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
    sola = QFont(f)
    sola.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)                # (sin esto, la pregunta carga todas las letras del equipo: 3 s)
    m = QFontMetricsF(sola)
    if any(not m.inFontUcs4(ord(ch)) for ch in txt if not ch.isspace()):    # otro alfabeto: la suplente (nombrarla siempre cuesta 2 s al arrancar)
        f.setFamilies(['Segoe UI', 'Arial'])
        f.setWeight(QFont.Weight.Black if peso > 650 else QFont.Weight.Bold)

    return f


def _runa(p, azar, alto, ancho):
    tr = [((0, -alto / 2), (0, alto / 2))]
    for _ in range(azar.randint(1, 2)):
        y0, s = azar.uniform(-.45, .2) * alto, azar.choice((-1, 1))
        tr.append(((0, y0), (s * ancho * .5, y0 + azar.choice((-1, 1)) * alto * .24)))
    if azar.random() < .45:
        s = azar.choice((-1, 1))
        tr.append(((s * ancho * .5, -alto / 2), (s * ancho * .5, alto * .1)))
        tr.append(((s * ancho * .5, alto * .1), (0, alto * .28)))
    for a, b in tr:
        p.drawLine(QPointF(*a), QPointF(*b))


def _grabados():
    """Atlas polar: una fila de 128 px por aro. R = relieve, G = lo que se enciende."""
    W, F = 4096, 128
    im = QImage(W, F * 8, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(QColor(255, 0, 0))
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    azar = random.Random(11)
    hondo, vivo, raya, red = QColor(40, 0, 0), QColor(20, 255, 0), Qt.PenStyle.SolidLine, Qt.PenJoinStyle.RoundJoin
    rombo = lambda a, b: QPolygonF([QPointF(-a, 0), QPointF(0, -b), QPointF(a, 0), QPointF(0, b)])
    for k in range(6):
        sx = (2 * ANCHOS[k] / F) / (2 * math.pi * RADIOS[k] / W)             # (el atlas está estirado: las letras se dibujan estrechas)
        p.save()
        p.setClipRect(0, k * F, W, F)
        p.translate(0, k * F)

        def en(x):
            p.save()
            p.translate(x % W, 64)
            p.scale(sx, 1)
        if k in (0, 4):                                                     # graduación
            n = 240 if k else 180
            for i in range(n):
                en((i + .5) * W / n)
                m = i % 5 == 2
                p.setPen(QPen(vivo if m else hondo, 13 if m else 9, raya, Qt.PenCapStyle.FlatCap))
                p.drawLine(QPointF(0, -44), QPointF(0, 34 if m else -4))
                p.restore()
        elif k == 2:                                                        # perlas y rombos
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(120):
                en((i + .5) * W / 120)
                m = i % 5 == 2
                p.setBrush(vivo if m else hondo)
                p.drawPolygon(rombo(46, 34)) if m else p.drawEllipse(QPointF(0, 0), 20, 20)
                p.restore()
        elif k == 3:                                                        # las doce horas
            for y in (10, 114):
                p.fillRect(QRectF(0, y, W, 4), hondo)
            f = _letra(88, 600)
            for i, hora in enumerate(('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII')):
                en((i + .5) * W / 12)
                path = QPainterPath()
                path.addText(QPointF(0, 0), f, hora)
                p.translate(-path.boundingRect().center())
                p.fillPath(path, vivo)
                p.restore()
                for j in range(1, 8):
                    en((i + .5 + j / 8) * W / 12)
                    if j == 4:
                        p.setPen(Qt.PenStyle.NoPen)
                        p.setBrush(vivo)
                        p.drawPolygon(rombo(15, 30))
                    else:
                        p.setPen(QPen(hondo, 6))
                        p.drawLine(QPointF(0, -40), QPointF(0, -14 if j % 2 else 8))
                    p.restore()
        else:                                                               # runas
            n = 28 if k == 1 else 44
            for y in (7, 117):
                p.fillRect(QRectF(0, y, W, 4), hondo)
            for i in range(n):
                en((i + .5) * W / n)
                p.setPen(QPen(vivo, 10, raya, Qt.PenCapStyle.RoundCap, red))
                _runa(p, azar, 74, 44)
                p.restore()
                en((i + 1) * W / n)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(hondo)
                p.drawEllipse(QPointF(0, 0), 7, 7)
                p.restore()
        p.restore()
    p.end()
    return im


def _imagen_texto(txt):
    """GO, la cifra (números de ancho fijo: no bailan) o la admiración, en blanco sobre nada. 640x320 = el ancho del cristal."""
    im = QImage(640, 320, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    if not txt:
        return im
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path, dx = QPainterPath(), 0.0
    if txt[0].isdigit():
        px = 287 if len(txt) < 3 else 250
        f = _letra(px)
        m, x = QFontMetricsF(f), 0.0
        ancho = max(m.horizontalAdvance(d) for d in '0123456789') * .97
        for d in txt:
            path.addText(QPointF(x + (ancho - m.horizontalAdvance(d)) / 2, 0), f, d)
            x += ancho
        path.addText(QPointF(x + 7, -px * .355), _letra(px * .44, 600), '%')
        dx = 6
    else:
        path.addText(QPointF(0, 0), _letra(306), txt)
    b = path.boundingRect()
    p.translate(320 - b.center().x() - dx, 160 - b.center().y())
    p.fillPath(path, QColor(255, 255, 255))
    p.end()
    return im


def texturas():
    vacia = QImage(4, 4, QImage.Format.Format_RGBA8888)
    vacia.fill(QColor(0, 0, 0, 0))
    return {'uTex0': _grabados(), 'uTex1': vacia, 'uTex2': _imagen_texto('GO')}


def _cambiar(motor, nombre, im):
    vieja = motor.tex.get(nombre)
    motor.tex[nombre] = motor.textura(im)
    if vieja is not None:
        vieja.destroy()


def foto(motor, im):
    """El fotograma del usuario, vertical u horizontal: un cuadrado centrado (en los verticales, algo más arriba: ahí está la cara)."""
    if im is None or im.isNull():
        return
    w, h = im.width(), im.height()
    lado = min(w, h)
    y = int((h - lado) * (.30 if h > w else .5))
    _cambiar(motor, 'uTex1', im.copy(QRect((w - lado) // 2, y, lado, lado)).scaled(768, 768, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))


# ---------------------------------------------------------------- el movimiento
def _rebote(x):
    return 0.0 if x <= 0 else 1 - math.exp(-6.5 * x) * math.cos(9.5 * x)


def _mx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _my(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _mz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class _Mecanismo:
    """El estado del astrolabio de un motor: posiciones, velocidades y golpes."""

    def __init__(self):
        self.lienzo = self.medida = self.p_esc = self.p_com = None
        self.sitios = {}
        self.texto = 'GO'
        self.plan, self.plan_de = [], None                                  # las palabras del final, ya dibujadas
        self.reiniciar()

    def reiniciar(self):
        self.modo = 'reposo'
        self.psi, self.spin = [k * 1.9 for k in range(6)], [k * .7 for k in range(6)]
        self.tau = list(CAIDAS)
        self.vel, self.giro, self.sube, self.encima = 1.0, 0.0, 0.0, 0.0
        self.mira = [0.0, 0.0]
        self.suelta, self.tau0, self.golpe = [None] * 6, [0.0] * 6, [None] * 6      # empieza a encajar · desde qué inclinación · golpe dado
        self.tiento = None                                                  # el último intento del aro en curso: (t, ángulo, aro)
        self.col = np.array(COLORES[0])
        self.chispas = []                                                   # (t, semilla, x, y, dirección, cuántas, velocidad, apertura, vida, color, tamaño)
        self.B = np.eye(3)
        self.vaiven = getattr(self, 'vaiven', 0.0)                          # el reloj del balanceo: al fallar casi se para

    # -- cada cuadro
    def avanzar(self, e):
        if e['modo'] == 'reposo' and self.modo != 'reposo':
            self.reiniciar()
        t, dt, c, f, er, k = e['t'], e['dt'], e['clic'], e['fin'], e['error'], e['k']
        nuevo, self.modo = e['modo'] != self.modo, e['modo']
        ir = lambda v, obj, r: v + (obj - v) * (1 - math.exp(-dt * r))
        mal = self.modo == 'error'
        self.encima = ir(self.encima, e['encima'], 7)
        for i in (0, 1):
            self.mira[i] = ir(self.mira[i], max(-.6, min(.6, e['raton'][i])) * (.35 + .65 * e['encima']), 4)
        self.vel = ir(self.vel, {'reposo': 1 + .9 * e['encima'], 'trabaja': 3.4, 'final': .8, 'error': 0.0}[self.modo], 11 if mal else 1.8)
        self.sube = ir(self.sube, 1.0 if self.modo == 'trabaja' and c > 0 else 0.0, 3)
        self.giro = (self.giro + dt * 6.5 * self.vel) % (24 * math.pi)       # (24π: la vuelta común de los dientes y los agujeros)
        if nuevo and self.modo == 'trabaja':
            self.corona = [i / 12 * math.tau + .3 * math.sin(i * 7.7) for i in range(12)]
        # aros
        for i in range(6):
            s = 1 if RITMOS[i] > 0 else -1
            plano = 1 - min(1.0, self.tau[i] / CAIDAS[i])
            quieto = min(1.0, self.vel * 2) if mal else 1.0
            self.psi[i] = (self.psi[i] + quieto * dt * RITMOS[i] * (.35 + .65 * self.vel) * (1 + 2.2 * plano * (self.golpe[i] is None))) % math.tau
            self.spin[i] = (self.spin[i] + quieto * dt * s * (.10 + .10 * self.vel) * (.6 if self.golpe[i] is not None else 1)) % math.tau
            if self.suelta[i] is None and ((self.modo == 'trabaja' and i < k) or self.modo == 'final'):
                self.suelta[i], self.tau0[i] = t, max(.10, self.tau[i])
            if self.suelta[i] is not None:                                  # encaja: cae cada vez más deprisa, golpe seco y dos rebotes mínimos
                x = (t - self.suelta[i]) / ENCAJE_S
                if x < 1:
                    self.tau[i] = self.tau0[i] * (1 - x ** 3)
                    self.psi[i] += dt * s * 9 * x
                    continue
                if self.golpe[i] is None:
                    self.golpe[i] = self.suelta[i] + ENCAJE_S
                    self._saltan(i, t)
                y = t - self.golpe[i]
                self.tau[i] = .085 * math.exp(-13 * y) * abs(math.sin(30 * y)) if y < 1 else 0.0
                continue
            obj = CAIDAS[i] * (1 + .10 * math.sin(t * .8 + i * 1.3))
            if mal:
                obj = CAIDAS[i] * .95                                       # sin fuerza, los que quedaban sueltos se descuelgan y ahí se quedan
            elif self.modo == 'trabaja' and i == k and c > .55:             # el del paso en curso: abajo, temblando, probando a encajar
                obj = .17 + .05 * math.sin(t * 5.3 + i) + .05 * e['voz']
                y = e['paso_t'] - 1.0
                if y > 0:
                    n, y = divmod(y, 1.9)
                    obj *= 1 - .9 * math.exp(-((y - .30) / .10) ** 2)
                    if y >= .30 and (self.tiento is None or self.tiento[3] != (i, n)):
                        a = GOLPES[i] + 2.4 * (n + 1)
                        self.tiento = (t, a, i, (i, n))
                        P = self._en(i, a)
                        self.chispas.append((t, 200 + int(n) % 50, P[0], P[1], a, 16, .55, .9, .5, (1., .60, .20), 4.5))
            if 0 < c < 3 and self.modo == 'trabaja':
                obj += .16 * math.exp(-c * 3.5) * math.sin(c * 13 + i)
            self.tau[i] = ir(self.tau[i], obj, 14 if self.tiento and t - self.tiento[0] < .3 and i == k else 3.2)
        # el color del plasma
        self.vaiven += dt * (max(.10, self.vel) if mal else 1.0)
        j = 5 if self.modo == 'final' else k if c > .55 else 0
        self.col = self.col + (np.array(ROJO if mal else COLORES[j]) - self.col) * (1 - math.exp(-dt * (9 if mal else 5)))
        self._postura(e, t, c, f, er)
        if nuevo and mal:                                                   # se atasca: chispazo en los dientes
            for i in range(5):
                a = i * 1.3 + .4
                P = self.B @ np.array([.25 * math.cos(a), .25 * math.sin(a), .02])
                self.chispas.append((t, 300 + i, P[0], P[1], a, 26, .9, 1.2, .7, (1., .45, .12), 5.0))
        self.chispas = [q for q in self.chispas if t - q[0] < q[8] * 1.05]

    def _en(self, i, a):
        """El punto del aro i en el ángulo a, en pantalla (uv)."""
        P = self.B @ np.array([self.radio(i) * math.cos(a), self.radio(i) * math.sin(a), .012])
        z = 2.6 / (2.6 - P[2]) / self.zoom
        return P[0] * z, P[1] * z

    def radio(self, i):
        return RADIOS[i] + (RADIOS_FIN[i] - RADIOS[i]) * getattr(self, 'ab', 0.0)

    def _saltan(self, i, t):
        a = GOLPES[i]
        x, y = self._en(i, a)
        self.chispas.append((t, 50 + i, x, y, a + .5, 70, .95, .75, .7, (1., .60, .20), 5.0))
        self.chispas.append((t, 70 + i, x, y, a, 34, .55, 1.4, .6, COLORES[i], 6.0))

    def _postura(self, e, t, c, f, er):
        F = f - .28 if f > 0 else -1.0                                      # el reloj del remate: antes encaja el sexto aro
        self.F = F
        w, q, b = self.sube, suave(F / .55) if F > 0 else 0.0, self.vaiven
        ax = ((-.30 + .05 * math.sin(b * .9)) * (1 - w) + (-.20 + .04 * math.sin(b * 1.3)) * w) * (1 - q) + .012 * math.sin(b * .9) * q
        ay = (.30 * math.sin(b * .55 + 2.3) * (1 - w) + .18 * math.sin(b * .95 + 1) * w) * (1 - q) + .03 * math.sin(b * .7) * q
        ax, ay = ax - .32 * self.mira[1] * (1 - .6 * q), ay + .32 * self.mira[0] * (1 - .6 * q)
        if 0 < c < 2:
            ax += .10 * math.exp(-c * 5) * math.sin(c * 20)
        if er >= 0:
            ax += -.10 * suave(er / .8) + .07 * math.exp(-er * 6) * math.sin(er * 34)
            ay += .05 * math.exp(-er * 5) * math.sin(er * 27)
        zoom = 1.0
        for i in range(6):
            if self.golpe[i] is not None and t - self.golpe[i] < 1.5:
                y = t - self.golpe[i]
                g = .075 * math.exp(-y * 6) * math.sin(y * 21)
                ax, ay = ax - g * math.cos(GOLPES[i]), ay + g * math.sin(GOLPES[i])
                zoom -= .012 * math.exp(-y * 8.4)
        if 0 < c < 2:
            zoom += .035 * math.exp(-c * 5) * math.sin(c * 16)
        if F > .36:
            zoom -= .05 * math.exp(-(F - .36) * 6)
        self.B = _mx(ax) @ _my(ay)
        self.zoom = zoom / ESCALA
        x = max(0.0, min(1.0, (F - .36) / .62))
        ab = 1 - (1 - x) ** 3 if F > .36 else 0.0
        self.ab = ab + .05 * math.sin(ab * math.pi)
        self.ap = 1.0 if F < 0 else .315 - .319 * max(0.0, min(1.0, (F - .06) / .22)) ** 1.6 if F < .36 else -.004 + .406 * self.ab
        self.hund = math.exp(-c * 5) * math.cos(c * 17) * .8 + .2 * math.exp(-c * 1.2) if 0 < c < 8 else 0.0
        if er >= 0:
            self.hund += .5 * suave(er / .5)

    # -- lo que recibe el shader
    def uniformes(self, motor, e):
        t, c, er = e['t'], e['clic'], e['error']
        mal = suave(er / .5) if er >= 0 else 0.0
        P, B = self.p_esc, self.B
        v3 = lambda n, a: P.setUniformValue(self._sitio(P, n), float(a[0]), float(a[1]), float(a[2]))
        v4 = lambda n, *a: P.setUniformValue(self._sitio(P, n), *[float(x) for x in a])
        for j in range(3):
            v3(f'uBi[{j}]', B[:, j])
        lat = .5 + .5 * math.sin(t * 4.2)
        for i in range(6):
            M = B @ (_mz(self.psi[i]) @ _mx(self.tau[i]) @ _mz(-self.psi[i]))
            for j in range(3):
                v3(f'uM[{i * 3 + j}]', M[:, j])
            y = t - self.golpe[i] if self.golpe[i] is not None else -1.0
            z = (-.016 * math.exp(-y * 11) * math.cos(y * 34) if 0 <= y < 2 else 0.0) - .0135 * (5 - i) * self.ab
            v4(f'uAro[{i}]', self.radio(i), z, self.spin[i], (1.0 if y >= 0 else 0.0) * (1 - .82 * mal))
            aviso = .30 * (.5 + .5 * math.sin(t * 4.2 - i * .8)) ** 4 * (1 + 2.2 * self.encima) if self.modo == 'reposo' else 0.0
            if self.modo == 'trabaja' and i == e['k'] and y < 0 and c > .55:
                aviso = .8 + .7 * e['voz']                                  # las runas del aro en curso, a medio encender
            v4(f'uGol[{i}]', aviso, min(y, 9.0), GOLPES[i], 0)
        # rayos: el golpe de encajar y los tientos de la espera
        rayos, chispa, s = [], (0, 0, 0), int(t * 30) % 997
        for i in range(6):
            y = t - self.golpe[i] if self.golpe[i] is not None else 9
            if y < .34:
                rayos += self._rayos(i, GOLPES[i], math.exp(-y * 7) * (.55 + .45 * random.random()), s, 3)
                chispa = (*self._borde(i, GOLPES[i]), 2.6 * math.exp(-y * 11))
        if self.tiento and self.modo == 'trabaja' and t - self.tiento[0] < .22 and not rayos:
            y = t - self.tiento[0]
            rayos = self._rayos(self.tiento[2], self.tiento[1], .55 * math.exp(-y * 9), s, 2)
            chispa = (*self._borde(self.tiento[2], self.tiento[1]), 1.1 * math.exp(-y * 14))
        rayos = (rayos + [((0, 0, 0, 0), 0, 0)] * 4)[:4]
        for i, (r, inten, sem) in enumerate(rayos):
            v4(f'uRayo[{i}]', *r)
            P.setUniformValue(self._sitio(P, f'uRayoI[{i}]'), float(inten), float(sem))
        v3('uChispa', chispa)
        o1, o2 = t * .165 % math.tau, t * .021 % math.tau                    # (las derivas dan vueltas: ni saltos ni números enormes)
        v4('uPos', 7 * math.cos(o1), 7 * math.sin(o1), t * .55 % math.tau, t * .31 % math.tau)
        v4('uOla', t * 1.9 % math.tau, t * 1.2 % math.tau, .5 * math.cos(o2), .5 * math.sin(o2))
        col = self.col / max(self.col)
        gris = float(min(col))
        v3('uCol', col + ((col - gris) / (1 - gris + 1e-3) - col) * min(1.0, gris * 2.2))      # (entre dos colores no pasa por gris)
        vt = e['voz'] * e['trab']
        luz = (.75 + .25 * math.sin(t * 4.2) + .5 * self.encima) * (1 - self.sube) + (1 + .9 * vt) * self.sube
        # (se queda sin fuego: un rescoldo rojo que apenas respira)
        fuego = (2.3 + 2.6 * vt + 1.1 * lat + 1.3 * self.encima) * (1 - mal) + (.75 + .12 * math.sin(t * 1.1)) * mal
        v3('uFuego', (fuego, 9 - 2 * vt + 2 * mal, luz * (1 - mal) + .34 * mal + (1.6 * math.exp(-er * 6) if er >= 0 else 0)))
        motor.uniformes(P, uGiro=self.giro, uHund=self.hund, uAp=self.ap, uAb=1 + .012 * math.sin(t * .4), uF=min(self.F, 60.0), uCl=min(c, 30.0), uLat=lat, uAv=e['prog'] if c > 0 else 0.0,
                        uGema=6.0 if self.modo == 'final' else (e['paso'] if c > .55 else 0.0), uPasoK=e['k'] if self.modo == 'trabaja' and c > .55 else -1, uVid=1.0 if e['hay_foto'] else 0.0,
                        uZoom=self.zoom, uDial=t * .02 % math.tau, uCal=e['calidad'], uSube=self.sube, uEnc=self.encima, uRojo=mal)

    def _borde(self, i, a):
        """Como _en, pero en las coordenadas de la escena."""
        x, y = self._en(i, a)
        return x * self.zoom, y * self.zoom

    def _rayos(self, i, a, inten, s, n):
        def cristal(b):
            P = self.B @ np.array([.206 * math.cos(b), .206 * math.sin(b), .03])
            z = 2.6 / (2.6 - P[2])
            return P[0] * z, P[1] * z
        fin = self._borde(i, a)
        r = [((*cristal(a), *fin), inten, s * 1.3 + i), ((*cristal(a + .35), *fin), inten * .6, s * 2.1 % 997 + 9), ((*fin, *self._borde(i, a - .38)), inten * .5, s * 1.7 % 997 + 4)]
        return r[:n]

    def _sitio(self, prog, n):
        q = self.sitios.get(n)
        if q is None:
            q = self.sitios[n] = prog.uniformLocation(n)
        return q

    # -- la cifra
    def cifra(self, motor, e):
        """Qué se lee en el cristal y a qué tamaño."""
        t, c, F, er = e['t'], e['clic'], self.F, e['error']
        if er >= 0:
            txt, esc = '!', .55 + .45 * _rebote(er / .6)
        elif c < .10:
            txt, esc = 'GO', 1 + .025 * math.sin(t * 4.2) + .05 * self.encima if c < 0 else 1 - .35 * suave(c / .10)
        else:
            txt, esc = str(e['pct']), .55 + .45 * _rebote((c - .10) / .5)
            for g in self.golpe:
                if g is not None and t - g < 1.2:
                    esc += .07 * math.exp(-(t - g) * 8) * math.cos((t - g) * 18)
        if F > 0:
            esc *= 1 - suave(F / .26) if F < .26 else 0.0
        if txt != self.texto:
            self.texto = txt
            _cambiar(motor, 'uTex2', _imagen_texto(txt))
        return esc


def _mecanismo(motor):
    m = getattr(motor, 'astrolabio', None)
    if m is None:
        m = motor.astrolabio = _Mecanismo()
        m.p_esc = motor.programa(VERT, CAB + ESCENA, NOMBRE)
        m.p_com = motor.programa(VERT, CAB + COMPONER + MAIN, NOMBRE + ' (cifra)')
    _hilo.m = m
    return m


def iniciar(motor):
    for txt in ('GO', '34', '100'):                                         # (deja cargados los tamaños: si no, la cifra esperaría a la letra suplente)
        _imagen_texto(txt)
    _mecanismo(motor)


def reiniciar():
    m = getattr(_hilo, 'm', None)
    if m is not None:
        m.reiniciar()


def zona_go(W, H):
    return W / 2, H / 2, .21 * 1080 * ESCALA


def dibujar_gl(motor, e):
    g, m = motor.g, _mecanismo(motor)
    m.avanzar(e)
    esc = min(1.0, .30 + .75 * e['calidad'])                                # con poca calidad, el lienzo de los rayos encoge
    w, h = max(64, int(motor.tam[0] * esc)), max(64, int(motor.tam[1] * esc))
    if m.medida != (w, h):
        fmt = QOpenGLFramebufferObjectFormat()
        fmt.setInternalTextureFormat(GL['RGBA16F'])
        m.lienzo, m.medida = QOpenGLFramebufferObject(QSize(w, h), fmt), (w, h)
        motor._lineal(m.lienzo.texture())
    talla = m.cifra(motor, e)
    m.lienzo.bind()
    g.glViewport(0, 0, w, h)
    p = m.p_esc
    p.bind()
    motor.uniformes(p, uRes=(w, h), uTalla=talla)
    m.uniformes(motor, e)
    for i in range(3):
        motor.poner(p, f'uTex{i}', i, motor.tex[f'uTex{i}'].textureId())
    g.glDrawArrays(GL['TRI'], 0, 3)
    motor.esc[motor.n % 2].bind()
    g.glViewport(0, 0, *motor.tam)
    p = m.p_com
    p.bind()
    motor.poner(p, 'uEscena', 0, m.lienzo.texture())
    motor.poner(p, 'uTexto', 1, motor.tex['uTex2'].textureId())
    for j in range(3):
        p.setUniformValue(p.uniformLocation(f'uBi[{j}]'), *[float(x) for x in m.B[:, j]])
    r = suave(e['error'] / .4) if e['error'] >= 0 else 0.0
    b = 1.22 + .25 * e['voz'] * e['trab']
    p.setUniformValue(p.uniformLocation('uTinta'), b, b * (1 - .62 * r), b * (1 - .72 * r))
    motor.uniformes(p, uRes=motor.tam, uPx=(1 / w, 1 / h), uZoom=m.zoom, uEsc=talla, uFino=.35 if esc < .95 else 0.0)
    g.glDrawArrays(GL['TRI'], 0, 3)


# ---------------------------------------------------------------- chispas y polvo
_r = np.random.default_rng(5)
_POLVO = {'x': _r.uniform(-1, 1, 90), 'y': _r.uniform(-.55, .55, 90), 'vx': _r.uniform(-.012, .02, 90), 'vy': _r.uniform(.004, .022, 90), 's': _r.uniform(2, 7, 90), 'w': _r.uniform(.6, 2, 90)}


def _rafaga(y, sem, x0, y0, dirn, n, vel, abre, vida, col, tam, cal):
    """n chispas con estela: su sitio exacto en cada instante (sin simular cuadro a cuadro)."""
    n = max(4, int(n * (.35 + .65 * cal)))
    r = np.random.default_rng(sem)
    a = dirn + (r.normal(0, abre, n) if abre < 3 else r.uniform(0, 6.2832, n))
    v, vi = vel * (.25 + .95 * r.random(n) ** 1.6), vida * (.35 + .65 * r.random(n))
    sale = []
    for j in range(5 if cal > .6 else 3):
        yy = y - j * .0085
        if yy < 0:
            break
        fr = (1 - math.exp(-3.4 * yy)) / 3.4
        k = np.clip(1 - yy / vi, 0, 1)
        cal_ = np.clip(k * 1.3 - .3, 0, 1)[:, None] * .55
        c3 = np.array(col)[None, :] * (1 - cal_) + np.array([1., .93, .75])[None, :] * cal_
        sale.append(np.column_stack([x0 + np.cos(a) * v * fr, y0 + np.sin(a) * v * fr - .27 * yy * yy, tam * (.55 + .45 * k) * (1 - j * .1), c3 * 2.6,
                                     k ** 1.4 * (1 - j / 6) * (.7 + .3 * np.sin(yy * 60 + a * 9))]))
    return sale


def puntos(e):
    m, t, c, cal = _hilo.m, e['t'], e['clic'], e['calidad']
    n = int(90 * cal)
    P = {k: v[:n] for k, v in _POLVO.items()}
    x, y = (P['x'] + (t * P['vx']) % 2 + 1) % 2 - 1, (P['y'] + (t * P['vy']) % 1.1 + .55) % 1.1 - .55
    al = (.16 + .16 * np.sin((t * P['w']) % 6.28318 + P['x'] * 9)) * np.clip((np.hypot(x, y) - .30) * 5, 0, 1)
    L = [np.column_stack([x, y, P['s'], np.tile([1., .72, .38], (n, 1)), al])]
    if 0 < c < .8:                                                          # el clic: una corona de chispas del bisel
        for i, a in enumerate(m.corona):
            Q = m.B @ np.array([.212 * math.cos(a), .212 * math.sin(a), .02]) * ESCALA
            L += _rafaga(c, 20 + i, Q[0], Q[1], a + .9, 16, 1.0, .35, .75, (1., .62, .22), 5.5, cal)
    for q in m.chispas:
        L += _rafaga(t - q[0], *q[1:], cal)
    if .36 < m.F < 2.2:
        L += _rafaga(m.F - .36, 99, 0, 0, 0, 420, 2.7, 9, 1.5, (.25, 1., .55), 6.0, cal)
        L += _rafaga(m.F - .36, 98, 0, 0, 0, 260, 2.2, 9, 1.8, (1., .66, .25), 5.5, cal)
    return np.concatenate(L).astype(np.float32)


# ---------------------------------------------------------------- encima: las palabras del vídeo
def _al_reves(txt):
    return any(unicodedata.bidirectional(ch) in ('R', 'AL') for ch in txt)


def _plan(palabras, con_foto, k):
    """[(imagen, x, y, cuándo)]: las primeras palabras en una línea y la última, grande y verde; todo cabe en el círculo del vídeo."""
    pal = [str(q).strip() for q in palabras if str(q).strip()][:4] or ['✓']
    radio, sale = .385 * 1080 * ESCALA, []
    lineas = [(pal[:-1], 74, 600, 100 if con_foto else -95, QColor(255, 255, 255)), (pal[-1:], 150, 700, 215 if con_foto else 30, VERDE)]
    n, tope = 0, 999.0
    for grupo, px, peso, y, color in reversed(lineas):                      # (primero la grande: si encoge para caber, la pequeña no la supera)
        if not grupo:
            continue
        px = min(px, tope)
        cabe = 1.86 * math.sqrt(max(1.0, radio ** 2 - (abs(y) + px * .42) ** 2))
        m = QFontMetricsF(_letra(px, peso, ''.join(grupo)))
        largo = m.horizontalAdvance(' '.join(grupo))
        px = px * min(1.0, cabe / max(1.0, largo))
        tope = px * 1.05
        if n == 0 and px < 100 and len(pal) > 1:                            # la última es larguísima: se acerca a la primera línea
            y -= 24
        f = _letra(px, peso, ''.join(grupo))
        m = QFontMetricsF(f)
        hueco, anchos = m.horizontalAdvance(' ') * 1.3, [m.horizontalAdvance(q) for q in grupo]
        x = -(sum(anchos) + hueco * (len(grupo) - 1)) / 2
        orden = list(range(len(grupo)))
        if _al_reves(''.join(grupo)):
            orden.reverse()                                                 # árabe y hebreo: la primera, a la derecha
        sitio = {}
        for i in orden:
            sitio[i] = x + anchos[i] / 2
            x += anchos[i] + hueco
        for i, q in enumerate(grupo):
            path = QPainterPath()
            path.addText(QPointF(0, 0), f, q)
            b = path.boundingRect()
            w, h = b.width() + 90, m.height() + 80
            im = QImage(max(2, int(w * k)), max(2, int(h * k)), QImage.Format.Format_ARGB32_Premultiplied)
            im.fill(Qt.GlobalColor.transparent)
            o = QPainter(im)
            o.setRenderHint(QPainter.RenderHint.Antialiasing)
            o.scale(k, k)
            o.translate(w / 2 - b.center().x(), h / 2 + m.capHeight() / 2)
            for j in range(6):
                o.strokePath(path.translated(0, 4), QPen(QColor(0, 14, 8, 22), 4 + j * 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            o.fillPath(path, color)
            o.end()
            im.setDevicePixelRatio(k)
            sale.append((im, sitio[i], y, .80 + .16 * (len(pal) - 1 if grupo is not lineas[0][0] else i), w, h))
        n += 1
    return sale


def pintar(p, W, H, e):
    m = _hilo.m
    clave = (tuple(e['palabras']), bool(e['hay_foto']), round(p.transform().m11(), 4))
    if m.plan_de != clave:                                                  # en cuanto se saben, no al final: la primera letra china o árabe tarda en cargar
        m.plan, m.plan_de = _plan(*clave), clave
    if m.F < .78:
        return
    for im, x, y, t0, w, h in m.plan:
        q = m.F - t0
        if q <= 0:
            continue
        r = _rebote(q / .55) if q < 1.6 else 1.0
        p.save()
        p.translate(W / 2 + x, H / 2 + y + 46 * (1 - r))
        if r != 1.0:
            p.scale(.6 + .4 * r, .6 + .4 * r)
            p.setOpacity(suave(q / .10))
        p.drawImage(QPointF(-w / 2, -h / 2), im)
        p.restore()
