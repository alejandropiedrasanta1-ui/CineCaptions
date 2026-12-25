# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/metal.py — v6.14, «Metal líquido»: una gota de cromo en un estudio naranja, con GO tallado, que salpica, se eriza con la voz y se derrama en el marco del vídeo.
"""
Todo el metal es UN campo de distancias (`map`) trazado por rayos en el shader; lo que sabe hacer en cada paso se repite mientras el paso dure:
    timeline  se parte: seis gotas en órbita       voz      púas de ferrofluido que siguen la voz        ia     cristal facetado que gira
    diseno    cuadrado, estrella, triángulo, flor   sfx      anillos de altavoz                            resolve  una cápsula entre dos pistas de clips que no dejan de pasar
Cada paso cumplido, una de las gotas vuelve al centro. Con QPainter van solo el % y el subtítulo. Si falla: se va la luz, las gotas caen y queda un «!» tallado.

`2_recursos/go_vivo/metal_letras.png` es el relieve de las letras (R bisel y G distancia de «GO»; B bisel y A distancia de «!»). Si cambia la letra se rehace con:
    python 1_codigo/go_vivo/metal.py
De aquí salen también `Letra` y `Subtitulo`, que usa enjambre.py.
"""
import math
from itertools import combinations

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRawFont, QTransform

NOMBRE = 'Metal líquido'
BRILLO, UMBRAL, VINETA, GRANO = 0.30, 2.0, 0.10, 0.016
CLARO = True                                         # la pared es naranja: los botones de Inicio, oscuros
MARCO = (.388, .690, .055)                           # el marco final: medio ancho, medio alto (como MF en el shader) y cuánto sube

FRAG = r'''
// ---------- utilidades
float ez(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
float lin(float a,float b,float x){return clamp((x-a)/(b-a),0.,1.);}
float atras(float x){x=clamp(x,0.,1.);float c=1.9;float y=x-1.;return 1.+(c+1.)*y*y*y+c*y*y;}      // llega, se pasa y vuelve
float muelle(float t,float f,float k){return t<0.?0.:exp(-t*k)*sin(t*f);}
vec3 inv(vec3 s){vec3 y=pow(clamp(s,0.,.97),vec3(2.2)),A=2.51-2.43*y,B=.03-.59*y;return (-B+sqrt(B*B+.56*A*y))/(2.*A)/.85;}   // el color que se verá tal cual tras el acabado
float smax(float a,float b,float k){return -smin(-a,-b,k);}
float cajaR(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float cajaR3(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
// punto más cercano de una espiral de Fibonacci sobre la esfera (Keinert et al. 2015): de ahí salen las púas
vec2 fibo(vec3 p,float n){
 const float F0=1.61803398875; float m=1.-1./n, ph=min(atan(p.y,p.x),PI), ct=p.z;
 float k=max(2.,floor(log(n*PI*2.2360679775*(1.-ct*ct))/log(F0+1.))); float Fk=pow(F0,k)/2.2360679775; vec2 F=vec2(round(Fk),round(Fk*F0));
 vec2 ka=2.*F/n, kb=2.*PI*(fract((F+1.)*F0)-(F0-1.)); mat2 iB=mat2(ka.y,-ka.x,kb.y,-kb.x)/(ka.y*kb.x-ka.x*kb.y);
 vec2 c=floor(iB*vec2(ph,ct-m)); float d=8.,j=0.;
 for(int s=0;s<4;s++){ float i=dot(F,vec2(s&1,s>>1)+c); float a=2.*PI*fract(i*F0),z=m-2.*i/n,r=sqrt(max(0.,1.-z*z)); vec3 q=vec3(cos(a)*r,sin(a)*r,z)-p; float e=dot(q,q); if(e<d){d=e;j=i;} }
 return vec2(sqrt(d),j);}

// ---------- la coreografía (todo sale de uClic, uPaso y uFin)
float gGiro,gAlz,gAlt,gA,gErr,gEx,gR,gPua,gCri,gLob,gLobN,gLobF,gAro,gCaja,gGO,gOnda,gHund,gFin,gS,gCheck; vec3 gC,gE; vec4 gSat[6]; vec4 gSal[9]; vec2 gPt; float gPtA;
const vec2 CP=vec2(.12,-.09);                        // dónde se hunde al pulsar
const vec2 MF=vec2(.388,.690); const float RC=.080;  // el marco final (medio ancho, medio alto) y su esquina
float ventana(float k){return ez(k-.02,k+.20,uPaso)*(1.-ez(k+1.,k+1.12,uPaso));}                 // el paso k: entra y se queda mientras dure
vec2 camino(float s){                               // del centro de arriba al centro de abajo por la derecha, s en unidades
 float a=MF.x-RC,b=1.5708*RC,l=2.*(MF.y-RC); vec2 q;
 if(s<a) return vec2(s,MF.y); s-=a;
 if(s<b){float g=s/RC;return vec2(MF.x-RC+sin(g)*RC,MF.y-RC+cos(g)*RC);} s-=b;
 if(s<l) return vec2(MF.x,MF.y-RC-s); s-=l;
 if(s<b){float g=s/RC;return vec2(MF.x-RC+cos(g)*RC,-MF.y+RC-sin(g)*RC);} s-=b;
 return vec2(max(MF.x-RC-s,0.),-MF.y);}
float largo(){return 2.*(MF.x-RC)+3.1416*RC+2.*(MF.y-RC);}
float donde(vec2 p){                                // lo contrario: a qué altura del camino está p (p.x>=0)
 float a=MF.x-RC,b=1.5708*RC,l=2.*(MF.y-RC); vec2 c=p-vec2(a,0.);
 if(p.y>MF.y-RC) return p.x<a?p.x:a+RC*atan(c.x,c.y-(MF.y-RC));
 if(p.y<-(MF.y-RC)) return p.x<a?a+2.*b+l+(a-p.x):a+b+l+RC*atan(-(c.y+(MF.y-RC)),c.x);
 return a+b+(MF.y-RC-p.y);}
void prepara(){
 float c=uClic,f=uFin,t=uT,E=uError;
 gA=min(1.,(uRes.x/uRes.y-.10)/1.50);                                                                 // ventanas estrechas: lo que vuela se acerca
 gErr=ez(.03,.65,E); gFin=max(ez(.0,.22,f),ez(0.,.22,E));
 float sale=ez(0.,.35,c);
 // el ratón es un ima: el metal lo nota
 vec2 rt=clamp(uRaton*2.,vec2(-.9),vec2(.9)); float ima=uEncima*(1.-sale);
 gPt=rt; gPtA=.085*ima;
 // el corazón: se parte al pulsar y recupera su metal, una gota por paso cumplido
 float dentro=0.,late=0.; for(int i=0;i<5;i++){ float fi=float(i); dentro+=ez(fi+1.30,fi+1.46,uPaso); late+=muelle((uPaso-fi-1.40)*.77,24.,6.5); }
 gR=mix(.640,.490+.022*dentro,ez(.02,.5,c));
 float gol=muelle(c,19.,4.2), pre=ez(0.,.04,c)*(1.-ez(.04,.12,c));
 gE=vec3(1.10,.96,.80)*mix(vec3(1.),vec3(1.09,1.09,.74),pre);
 gE=mix(gE,vec3(1.,1.,.86),sale);
 gE*=vec3(1.+.13*gol+.05*late,1.+.13*gol-.06*late,1.-.26*gol+.06*late);
 gE*=1.+.012*sin(t*2.1)+.025*ima;
 gC=vec3(rt*.045*ima,0.)+vec3(0.,.018*sin(t*1.35),0.)*(1.-gFin);
 gGO=1.-ez(-.01,.13,c);
 gOnda=1.-.55*sale;
 gHund=c<0.?0.:ez(0.,.045,c)*exp(-c*5.5)*cos(c*17.)*.42;
 // qué sabe hacer en cada paso (y lo repite mientras dure)
 float vivo=1.-gFin;
 gPua=ventana(1.)*vivo; gCri=ventana(2.)*vivo; gLob=ventana(3.)*vivo; gAro=ventana(4.)*vivo; gCaja=ventana(5.)*vivo;
 float u=max(c,0.)*.72,q=mod(floor(u),4.),w=fract(u); gLobN=q<1.?4.:q<2.?6.:q<3.?3.:5.; gLobF=atras(w*3.4)*(1.-ez(.90,1.,w));     // cuadrado, estrella, triángulo, flor
 // seis gotas en órbita: cada una espera a que se cumpla su paso
 for(int i=0;i<6;i++){ float fi=float(i);
  float L=atras((c-.025*fi)/.62), a=fi*PI/3.+t*1.55+.35;
  float jala=ez(fi+1.,fi+1.16,uPaso), m=lin(fi+1.13,fi+1.40,uPaso); if(i==5) m=lin(0.,.16,f); m=m*m*m;
  vec3 o=vec3(cos(a)*1.16*gA,sin(a)*.40,sin(a)*.62); o.xy=rot(.14)*o.xy;
  float r=(.108+.022*h11(fi*3.7))*ez(0.,.12,c)*(1.-.35*m);
  vec3 s=gC+o*L*(1.+.13*jala)*(1.-m);
  if(E>0.){ float g=max(0.,E-.03*fi); s.y-=3.4*g*g; if(s.y<-1.6) r=-1.; }
  if(m>=1.||c<=0.) r=-1.;
  gSat[i]=vec4(s,r); }
 // la salpicadura: sale, sube y vuelve a caer dentro
 for(int i=0;i<9;i++){ float fi=float(i),h=h11(fi*7.13+2.),h2=h11(fi*3.91+8.),T=.55+.42*h,x=c/T;
  float a=fi*2.39996+.5; vec3 d=vec3(cos(a)*1.30*gA,sin(a)*.62,-.30-.4*h2);
  float al=4.*x*(1.-x); gSal[i]=vec4(vec3(CP*(1.-min(x*2.,1.)),-.1)+d*(.30+(.50+.32*h2)*al),(.036+.045*h)*(1.-.25*x));
  if(x<=0.||x>=1.) gSal[i].w=-1.; }
 // si falla: se va la luz, las gotas caen y el metal se desinfla con un aviso tallado
 gEx=ez(.22,.50,E);
 if(E>0.){ float g=1.-exp(-E*7.)*cos(E*15.); gE=mix(gE,vec3(1.20,.86,.86),g); gR=mix(gR,.56,ez(0.,.3,E)); gC=vec3(.05*muelle(E,46.,7.),-.045*g,0.); gOnda=mix(gOnda,.35,gErr); }
 // el derrame
 gAlt=.055*ez(0.,.4,f);
 gGiro=-.27*ez(.35,1.25,f)+.05*sin(t*1.25)*ez(1.,2.,f)+.05*muelle(f-1.2,11.,3.2); gAlz=.05*ez(.35,1.25,f)+.012*sin(t*.9)*ez(1.,2.,f)-.05*muelle(f-1.2,13.,3.6);
 gS=0.; gCheck=0.;
 if(f>0.){ float k=lin(.24,.96,f); gS=mix(k*k*(2.2-1.2*k),k,.25);
  float sube=ez(.02,.36,f); gC=vec3(0.,mix(0.,MF.y-.27,sube)+.27*ez(.34,.85,f)-.09*sin(PI*lin(0.,.16,f)),0.);
  gR=mix(gR,.31,ez(.04,.30,f))*(1.-ez(.34,.97,f)); if(f>.97) gR=-1.;
  float est=sin(PI*lin(.02,.36,f)); gE=mix(gE,vec3(1.-.20*est,1.+.22*est,.9),ez(0.,.12,f));
  gE*=mix(vec3(1.),vec3(1.4,.62,1.),ez(.32,.5,f)); gHund=0.; gCheck=lin(1.10,1.62,f);
  if(f>.9) for(int i=0;i<6;i++){ float fi=float(i); vec4 D=i==0?vec4(-1.02,.36,-.25,.125):i==1?vec4(-.80,-.46,-.45,.062):i==2?vec4(1.02,.48,.10,.080):i==3?vec4(-1.27,-.10,.25,.046):i==4?vec4(.80,.12,-.35,.036):vec4(1.24,-.12,.2,.058);
   D.x*=gA; float g=f-.97-.02*fi,x=atras(g/.70); D.y+=.022*sin(t*1.3+fi*2.1); vec3 s=mix(vec3(0.,-MF.y,0.),D.xyz,x); s.y+=.30*sin(PI*clamp(g/.70,0.,1.)); gSat[i]=vec4(s,g<0.?-1.:D.w*ez(0.,.2,g)*(1.+.05*sin(t*2.+fi))); } }
}

// ---------- el metal
float palo(vec3 p,vec3 a,vec3 b){vec3 q=p-a,l=b-a;return length(q-l*clamp(dot(q,l)/dot(l,l),0.,1.));}
float corazon(vec3 p){
 vec3 q=(p-gC)/gE; float l=length(q); vec3 n=q/max(l,1e-4); float t=uT;
 if(l>gR+1.05&&gCaja<.01) return (l-gR-.45)*min(gE.x,min(gE.y,gE.z));
 float lado=length(n.xy), frente=smoothstep(.35,.95,-n.z);
 float r=gR;
 r+=gOnda*(.016*sin(n.x*2.1+t*1.7+n.y)*sin(n.y*2.3-t*1.3)+.017*sin(n.y*1.7+n.x*1.3+n.z*2.+t*2.2)+.007*sin(n.x*4.-t*2.6+n.y*3.));
 if(n.z<.2){
  vec2 v=q.xy-CP; float ro=length(v);
  r-=gHund*exp(-ro*ro*9.);                                                                                                   // el hundimiento y su rebote
  if(uClic>0.&&uClic<1.6) r+=.055*exp(-uClic*3.1)*sin(26.*ro-uClic*27.)*exp(-ro*1.1)*smoothstep(uClic*2.6+.05,uClic*2.6-.15,ro);   // ondas
  if(gPtA>0.){vec2 w=q.xy-gPt; r+=gPtA*exp(-dot(w,w)*26.);} }
 if(gPua>.003){ vec2 fb=fibo(n.xzy,96.); float h=h11(fb.y+3.); float pu=max(0.,1.-fb.x/.25); pu=pow(pu,1.75);
  float amp=.10+.23*uVoz*(.62+.38*sin(fb.y*1.7+uClic*13.))+.05*h; r+=gPua*(amp*pu-.012)*(1.-.97*frente); }
 if(gLob>.003){ float a=atan(n.y,n.x)-(gLobN<3.5?PI/2.:gLobN<4.5?PI/4.:gLobN<5.5?PI/2.:0.); float cs=cos(gLobN*a); r+=gLob*gLobF*lado*lado*(gLobN<3.5?.105:gLobN<4.5?.075:.085)*cs*(1.+.25*cs); }
 if(gAro>.003){ float ro=lado*gR; r+=gAro*(.030*uVoz+.030*sin(ro*46.-uClic*26.)*smoothstep(.22,.44,ro)); }
 float d=(l-r);
 if(gCri>.003){ vec3 z=q; z.xz=rot(t*.55+.3)*z.xz; z.xy=rot(.42+t*.3)*z.xy; const float g=.85065,h=.52573; vec3 a=abs(z);
  float e=max(max(max(dot(a,vec3(0.,h,g)),dot(a,vec3(h,g,0.))),dot(a,vec3(g,0.,h))),0.); float e2=max((a.x+a.y+a.z)*.57735,max(max(dot(a,vec3(0.,.35682,.93417)),dot(a,vec3(.93417,0.,.35682))),dot(a,vec3(.35682,.93417,0.))));
  float cr=smax(e-gR*1.0,e2-gR*1.03,.008); d=mix(d,cr,gCri*ez(0.,1.,gCri)); }
 if(gCaja>.003){ float x=atras(gCaja); d=mix(d,cajaR3(p-gC,vec3(mix(gR,.80,x),mix(gR,.325,x),.26),.20)/.95,min(gCaja*1.2,1.)); }
 if(gGO>.003&&q.z<0.){ vec2 u=q.xy/vec2(1.20,.60)+.5; d+=gGO*.060*textureLod(uTex0,u,0.).r; }
 if(gEx>.003&&q.z<0.){ vec2 u=q.xy/vec2(1.20,.60)+.5; d+=gEx*.055*textureLod(uTex0,u,0.).b; }
 return d*min(gE.x,min(gE.y,gE.z))*(1.-.42*gPua);}
float map(vec3 p){
 float d=gR>0.?corazon(p):9.;
 if(uClic>0.){
  if(uFin<.2||uFin>.9) for(int i=0;i<6;i++) if(gSat[i].w>0.){ vec3 q=p-gSat[i].xyz; float w=1.+gPua*.55*uVoz*sin(uClic*41.+float(i)*2.); vec3 di=vec3(cos(float(i)*2.4+uT*3.),sin(float(i)*2.4+uT*3.),0.); q-=di*dot(q,di)*.42*gPua*uVoz; d=smin(d,(length(q)-gSat[i].w)*.8,uFin>.9?.06:.17); }
  if(uClic<1.) for(int i=0;i<9;i++) if(gSal[i].w>0.) d=smin(d,length(p-gSal[i].xyz)-gSal[i].w,.11);
  if(gAro>.01) for(int i=0;i<3;i++){ float x=fract(uClic*1.7+float(i)/3.); float R=mix(.50,.84,x); vec2 q=vec2(length(p.xy)-R,p.z-.05); float g=gAro*.074*(1.-x)*smoothstep(0.,.2,x)-.006; d=smin(d,length(q)-g+step(g,.007)*.5,.07*(1.-x)+.01); }
  if(gCaja>.01){ float av=atras(lin(5.05,5.55,uPaso)),v=gCaja*(1.-gFin);                                                     // el timeline: dos pistas de clips que no dejan de pasar
   for(int j=0;j<8;j++){ float s=j<4?1.:-1.,h=h11(float(j)*5.3+7.); float cx=s*(mod(float(j%4)*.68+.3*s-uClic*.26,2.72)-1.36), ve=v*smoothstep(1.16,.80,abs(cx)); cx+=s*(1.-av)*2.4;
    d=min(d,cajaR3(p-vec3(cx,s*.555,0.),vec3((.20+.11*h)*ve,.060*ve,.060*ve),.059*ve)+.55*(1.-ve)); } }
 }
 if(uFin>.2){ vec2 a=vec2(abs(p.x),p.y); float s=donde(a),L=largo(),S=gS*L; float d2=cajaR(p.xy,MF,RC);
  float viva=.009*exp(-max(uFin-.95,0.)*3.2)*sin(s*17.-uFin*21.)*step(.3,uFin)+.0016*sin(s*9.-uT*1.8);
  float r=(.034+viva)*smoothstep(-.02,.10,S-s+.12*step(1.,gS)); d=smin(d,length(vec3(d2,p.z,max(s-S,0.)*step(gS,.999)))-r,.05);
  if(gS<1.){ vec2 k=camino(S); d=smin(d,length(vec3(a-k,p.z))-mix(.095,.068,gS)*smoothstep(0.,.06,gS),.09); }
  else { float g=uFin-.98; float y=-MF.y-.06*exp(-g*5.)*cos(g*16.); d=smin(d,length(vec3(p.x,p.y-y,p.z))-.055*exp(-g*3.)+.06*smoothstep(.5,1.2,g),.09); }                    // las dos corrientes chocan abajo
  if(gCheck>0.){ vec3 A=vec3(.285,-.485,-.30),B=vec3(.380,-.585,-.30),C=vec3(.600,-.315,-.30); float k1=min(gCheck/.36,1.),k2=lin(.36,1.,gCheck); k2=atras(k2);
   float g=.044+.004*sin(uT*2.); float e=palo(p,A,mix(A+.001,B,k1)); if(k2>0.) e=smin(e,palo(p,B,mix(B+.001,C,k2)),.03); d=min(d,e-g*smoothstep(0.,.12,gCheck)); } }
 return d;}

// ---------- el estudio fotográfico
vec3 gira(vec3 p,float s){ if(s>0.){p.xz=rot(gGiro)*p.xz;p.yz=rot(gAlz)*p.yz;} else {p.yz=rot(-gAlz)*p.yz;p.xz=rot(-gGiro)*p.xz;} return p;}
vec3 pared(){return inv(vec3(.965,.415,.225));}
float luz(vec2 q,vec2 b,float s){vec2 d=abs(q)-b;return smoothstep(s,-s,max(d.x,d.y));}
vec3 entorno(vec3 d){
 vec3 w=pared(); vec3 c=mix(w*.30,w*1.12,smoothstep(-.75,.55,d.y));
 c=mix(c,vec3(.030,.008,.012),smoothstep(.10,-.42,d.z));                                            // detrás de la cámara, el estudio a oscuras: el centro de la gota queda en negro y ahí se lee el número
 c*=1.-.86*exp(-pow((d.y+.02)*7.,2.))*smoothstep(.95,.2,d.z);                                       // horizonte: la banda negra que hace creíble el cromo
 c*=mix(1.,.16,smoothstep(.62,.97,d.z));                                                             // el canto, oscuro: recorta el metal contra la pared
 if(d.y>.02){vec2 q=d.xz/d.y; c+=vec3(1.,.965,.92)*5.2*luz(q-vec2(-.35,.10),vec2(1.15,.52),.05)*(.72+.28*sin(q.x*2.))*mix(.45,1.1,smoothstep(-.45,.50,q.y)); c+=vec3(1.,.9,.8)*2.6*luz(q-vec2(1.75,.25),vec2(.22,.8),.05); }
 if(d.x<-.02){vec2 q=d.yz/-d.x; c+=vec3(1.,.95,.9)*3.4*luz(q-vec2(-.15,-.10),vec2(.95,.13),.03);}
 if(d.x>.02){vec2 q=d.yz/d.x; c+=vec3(.74,.87,1.)*2.6*luz(q-vec2(-.1,-.02),vec2(.8,.055),.02)+vec3(.74,.87,1.)*1.7*luz(q-vec2(-.1,.20),vec2(.8,.03),.02);}
 if(d.y<-.02){vec2 q=d.xz/-d.y; c+=w*1.5*luz(q-vec2(.2,.3),vec2(1.4,.32),.25);}                      // rebote del suelo
 return c*mix(1.,.34,gErr);}
#define CERO int(uRes.x<0.)                                                      // un cero que el compilador no adivina: no desenrolla ni copia `map` por todas partes
vec3 normal(vec3 p){ vec3 n=vec3(0.); float h=mix(.0016,.0034,max(gGO,gEx)); for(int i=CERO;i<4;i++){ vec3 e=vec3(((i+3)>>1)&1,(i>>1)&1,i&1)*2.-1.; n+=e*map(p+e*h); } return normalize(n); }
float marcha(vec3 ro,vec3 rd,float t,float tm,int n,out float cerca){ cerca=9.;
 for(int i=0;i<n;i++){ float d=map(ro+rd*t); cerca=min(cerca,d/t); if(d<mix(.0030,.0009,uCalidad)*t) return t; t+=d*mix(.88,.72,uCalidad); if(t>tm) break; } return -1.;}

vec3 escena(vec2 uv){
 prepara();
 vec3 ro=vec3(0.,-gAlt,-3.4),rd=normalize(vec3(uv*2.,3.4)); vec3 P=pared();
 // la pared: lisa, con la caída de una sola luz y la sombra de lo que flota delante
 vec2 w=uv*2.; float cae=1.035-.055*length(w-vec2(-.7,.75));
 float so=map(gira(vec3(w*.93+vec2(-.075,.17-gAlt),0.),1.)); vec3 fondo=vec3(.985,.445,.245)*cae*mix(vec3(1.),vec3(.76,.50,.43),pow(smoothstep(.44,-.05,so),1.35));
 fondo=mix(fondo,vec3(.47,.185,.135)*cae*(1.-.25*dot(w,w)*.3)*mix(1.,.62,pow(smoothstep(.44,-.05,so),1.35)),gErr); vec3 col=inv(fondo); float tm=uFin>1.?3.95:4.35;
 // la pantalla del marco final
 ro=gira(ro,1.); rd=gira(rd,1.);
 if(uFin>.3){ vec2 q=(ro-rd*ro.z/rd.z).xy; float d2=cajaR(q,MF,RC),S=gS*largo(); float yb=camino(S).y; float men=.07*cos(q.x/MF.x*PI*.5)*step(-MF.y+.01,yb);
  float k=smoothstep(.004,-.004,d2)*(gS>=1.?1.:smoothstep(-.004,.004,q.y-yb-men)*step(MF.x-RC,S));
  if(k>.99) tm=-ro.z/rd.z;
  if(k>0.){ float z=1.09-.05*ez(.3,2.8,uFin)+.012*sin(uT*.35); vec2 v=q/(MF*2.)/z+.5; vec3 h=inv(texture(uTex1,v).rgb*.93);
   h*=mix(.35,1.,smoothstep(0.,-.075,d2)); h+=vec3(1.,.95,.9)*.045*smoothstep(.06,-.06,abs(q.x*.8+q.y-.62)-.14); h+=P*2.*exp(-abs(q.y-yb-men)*38.)*step(gS,.999);
   col=mix(col,h,k); } }
 float cerca,fz=ez(.9,1.,uFin); int pasos=so>.95?0:int(mix(18.,80.,uCalidad)); bool fino=uCalidad>.55;
 // dos vueltas del mismo bucle: el rayo de la cámara y, si hay gotas, un rebote (se ven unas en otras). `map` aparece solo cuatro veces: así compila en un momento
 float t=-1.,c1; bool eco=false,bola=false; vec3 p=vec3(0.),n=vec3(0.,0.,-1.),r=vec3(0.),n2=n,o=ro,d=rd;
 for(int b=CERO;b<2;b++){
  float a=marcha(o,d,b==0?mix(2.35,2.72,fz):.045,b==0?tm:1.6,b==0?pasos:22,c1); if(b==0) cerca=c1; if(a<0.) break;
  vec3 q=o+d*a,m=normal(q);
  if(b==1){ eco=true; n2=m; break; }
  t=a; p=q; n=normalize(mix(m,normalize(p-gC),.20*gCri)); r=reflect(rd,n);
  if(uFin>.9) for(int i=0;i<6;i++) if(length(p-gSat[i].xyz)<gSat[i].w*1.12+.02) bola=true;
  if(!fino||uClic<=0.||(uFin>=.9&&!bola)) break;
  o=p+n*.02; d=r; }
 if(t>0.){
  float nv=max(-dot(n,rd),0.); vec3 e=eco?entorno(gira(reflect(r,n2),-1.))*.82:entorno(gira(r,-1.));
  if(uFin>.6&&!bola) e+=vec3(.86,.93,1.)*1.6*smoothstep(.95,.99,-gira(r,-1.).z)*ez(.6,1.2,uFin);    // un flash de aro: la línea clara de los tubos
  float oc=1.; for(int i=CERO;i<2;i++){ if(i==1&&!fino) break; float h=i==0?.10:.03; oc*=clamp(map(p+n*h)/h,0.,1.)*(.6-.1*float(i))+.4+.1*float(i); }
  float fr=.80+.20*pow(1.-nv,4.);
  vec3 film=pal(nv*1.15+p.y*.35-p.x*.2+.12*sin(p.x*5.+uT*.6),vec3(.5),vec3(.5),vec3(1.),vec3(0.,.33,.62));       // irisación de lámina fina
  float nu=ez(.05,.20,uClic)*(1.-ez(0.,.15,uFin))*(1.-gErr)*step(p.z,-.05); nu*=smoothstep(.17,.0,cajaR(p.xy-gC.xy-vec2(.0,.01),vec2(.44,.15),.12)); e*=mix(1.,eco?.55:.07,nu);   // calma bajo el número
  vec3 m=e*fr*mix(vec3(.97,.98,1.),vec3(.55)+.95*film,.24*smoothstep(1.,.35,nv)); m+=film*film*.10*smoothstep(1.,.55,nv)*(1.-.8*gErr);
  m*=oc;
  if(uFin>1.5){ float g=mod(uFin-1.55,7.); m+=vec3(1.,.96,.9)*2.6*exp(-pow((p.x*.55+p.y-mix(1.5,-1.5,lin(0.,.8,g)))*13.,2.))*(.15+.85*nv); }     // de vez en cuando un destello recorre el marco
  if(p.z<0.&&gGO+gEx>.01){ vec2 u=((p-gC)/gE).xy/vec2(1.20,.60)+.5; vec4 a=textureLod(uTex0,u,0.),b=textureLod(uTex0,u+vec2(-.007,.034),0.),c=textureLod(uTex0,u-vec2(-.006,.03),0.);
   if(gGO>.01) m=mix(m,inv(vec3(1.,.50,.22))*mix(.22,1.25+.35*uEncima,smoothstep(.46,.74,b.g))+vec3(.25)*smoothstep(.62,.52,c.g),smoothstep(.52,.60,a.g)*gGO*.96);              // el fondo de la letra: esmalte del color de la sala
   if(gEx>.01) m=mix(m,inv(vec3(1.,.27,.15))*(.95+.18*sin(uT*2.))*mix(.25,1.2,smoothstep(.46,.74,b.a)),smoothstep(.52,.60,a.a)*gEx*.96); }
  col=m;
 } else { float k=smoothstep(.0022,.0,cerca); col=mix(col,vec3(.05,.015,.015),k*.55); }
 return col;}
'''


# ---------------------------------------------------------------- letras y subtítulo (los usa también enjambre.py)
class Letra:
    """Una letra de archivo con suplente para lo que no trae (cirílico, árabe, chino…)."""

    def __init__(self, ruta, peso=None):
        ids = QFontDatabase.addApplicationFont(str(ruta))
        fam = QFontDatabase.applicationFontFamilies(ids) if ids >= 0 else []
        self.familia, self.peso, self._f, self._sabe = fam[0] if fam else 'Arial', peso, {}, {}
        # el grosor del ARCHIVO: la app tiene cargadas varias Inter y Poppins con el mismo nombre, y sin decirlo salía la normal (Enjambre, fina)
        cruda = QRawFont(str(ruta), 20.0)
        self.grosor = cruda.weight() if cruda.isValid() else 400
        if peso and not cruda.fontTable('fvar').size():                         # (la suplente no es variable: su propio grosor)
            self.peso = None

    def fuente(self, px, texto=''):
        propia = self.sabe(texto)
        k = (int(px), propia)
        if k not in self._f:
            f = QFont(self.familia) if propia else QFont()
            if propia and self.peso:
                f.setVariableAxis(QFont.Tag('wght'), float(self.peso))
            elif propia:
                f.setWeight(QFont.Weight(max(1, min(1000, int(self.grosor)))))
            if not propia:
                f.setFamilies(['Segoe UI', 'Arial', 'Helvetica Neue'])
                f.setWeight(QFont.Weight.Black)
            f.setPixelSize(max(1, int(px)))
            self._f[k] = f
        return self._f[k]

    def sabe(self, texto):
        if texto not in self._sabe:
            f = QFont(self.familia)
            f.setPixelSize(40)
            cruda = QRawFont.fromFont(f)
            self._sabe[texto] = all(cruda.supportsCharacter(ord(c)) for c in texto if not c.isspace())
        return self._sabe[texto]


class Subtitulo:
    """Las 1-4 palabras del vídeo en una, dos o tres líneas que caben SIEMPRE en `ancho` x `alto` (px del lienzo): entran una a una y luego se van encendiendo por turnos."""
    CADA, TURNO = .13, .62

    def __init__(self, letra, ancho, alto, px, color, activo, sombra):
        self.letra, self.ancho, self.alto, self.px, self.colores, self.sombra, self.k, self.d = letra, ancho, alto, px, (QColor(color), QColor(activo)), QColor(sombra), None, []

    def _componer(self, palabras):
        pals = [str(x).strip() for x in palabras if str(x).strip()][:4]
        todo = ' '.join(pals)
        f = self.letra.fuente(self.px, todo)
        rutas, alto = [], QFontMetricsF(f).capHeight()
        for w in pals:
            c = QPainterPath()
            c.addText(0, 0, f, w)
            rutas.append(c)
        an = [c.boundingRect().width() for c in rutas]
        hueco, inter = self.px * .27, self.px * 1.06
        cortes = []                                                                                   # en una, dos o tres líneas, partidas por donde queden más grandes
        for k in range(min(3, len(an))):
            for c in combinations(range(1, len(an)), k):
                li = [list(range(i, j)) for i, j in zip((0, *c), (*c, len(an)))]
                cortes.append((max(sum(an[i] for i in x) + hueco * (len(x) - 1) for x in li), li))

        def escala(c):
            return min(1.0, self.ancho / max(1.0, c[0]), self.alto / (alto + inter * (len(c[1]) - 1)))

        ancho, lineas = max(cortes, key=lambda c: (round(escala(c), 2), -len(c[1])))
        s, self.d = escala((ancho, lineas)), []
        rtl = any('\u0590' <= c <= '\u08ff' for c in todo)
        for j, li in enumerate(lineas):
            x = -(sum(an[i] for i in li) + hueco * (len(li) - 1)) / 2
            for i in (reversed(li) if rtl else li):
                b = rutas[i].boundingRect()
                cx, cy = x + an[i] / 2, (j - (len(lineas) - 1) / 2) * inter
                x += an[i] + hueco
                self.d.append((i, cx * s, cy * s, *self._laminas(rutas[i].translated(-b.center().x(), alto / 2), s)))
        self.d.sort(key=lambda z: z[0])

    def _laminas(self, c, s):
        """La palabra ya pintada (apagada y encendida) con su sombra: en cada cuadro solo se copia."""
        b, m = c.boundingRect(), 46
        out = []
        for col in self.colores:
            im = QImage(int((b.width() + 2 * m) * s) + 2, int((b.height() + 2 * m) * s) + 2, QImage.Format.Format_ARGB32_Premultiplied)
            im.fill(Qt.GlobalColor.transparent)
            p = QPainter(im)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.scale(s, s)
            p.translate(m - b.left(), m - b.top())
            for i in range(6):
                p.setPen(QPen(self.sombra, 7 + i * 8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPath(c.translated(0, 5))
            p.setPen(Qt.PenStyle.NoPen)
            p.fillPath(c, col)
            p.end()
            out.append(im)
        return QPointF((b.left() - m) * s, (b.top() - m) * s), out

    def preparar(self, palabras):
        """Compone si han cambiado: se llama siempre, para que las letras suplentes (que Windows tarda en abrir) no paren el final."""
        k = tuple(palabras)
        if k != self.k:
            self.k = k
            self._componer(palabras)

    def pintar(self, p, palabras, t):
        """Con el origen de `p` en el centro del subtítulo; t = segundos desde que empieza."""
        self.preparar(palabras)
        n = len(self.d)
        turno = int(max(0., t - .5 - n * self.CADA) / self.TURNO) % (n + 2) if n > 1 else -1
        base = p.opacity()
        for i, cx, cy, donde, ims in self.d:
            u = (t - i * self.CADA) / .32
            if u <= 0:
                continue
            on = n == 1 or i == turno
            k = .55 + .45 * _atras(u, 2.6) + (.05 if on and n > 1 else 0)
            p.save()
            p.setOpacity(base * min(1., u * 3))
            p.translate(cx, cy)
            p.scale(k, k)
            p.drawImage(donde, ims[1 if on else 0])
            p.restore()


def _ez(a, b, x):
    x = max(0., min(1., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def _atras(x, c=1.9):
    x = max(0., min(1., x)) - 1
    return 1 + (c + 1) * x ** 3 + c * x * x


def _muelle(t, f, k):
    return 0. if t < 0 else math.exp(-t * k) * math.sin(t * f)


def recorte(im, ancho, alto):
    """El fotograma del usuario, vertical u horizontal, recortado al centro."""
    im = im.scaled(ancho, alto, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    return im.copy((im.width() - ancho) // 2, (im.height() - alto) // 2, ancho, alto)


# ---------------------------------------------------------------- el módulo
class _Estado:
    motor = letra = sub = tarjeta = foto = None      # (las dos texturas: la de sin foto y la del usuario)
    cifras, pct, t_pct = {}, -1, -9.


S = _Estado


def iniciar(motor):
    from go_vivo import recurso
    S.motor, S.letra, S.tarjeta, S.foto, S.cifras = motor, Letra(recurso('clash.ttf'), 640), None, None, {}
    S.sub = Subtitulo(S.letra, 330, 200, 104, '#FFF7EC', '#FFB648', QColor(20, 4, 0, 26))
    reiniciar()


def reiniciar():
    S.pct, S.t_pct = -1, -9.


def texturas():
    from go_vivo import recurso
    return {'uTex0': QImage(str(recurso('metal_letras.png'))), 'uTex1': _tarjeta()}


def _tarjeta():
    """Sin fotograma del usuario, en la pantalla va el logo sobre un fondo de estudio."""
    from sfx_rules import base_recursos
    im = QImage(540, 960, QImage.Format.Format_RGB32)
    p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    g = QLinearGradient(0, 0, 0, 960)
    g.setColorAt(0, QColor('#3A1512'))
    g.setColorAt(1, QColor('#120507'))
    p.fillRect(im.rect(), g)
    logo = QImage(str(base_recursos() / 'logo_cinecaptions.png'))
    if not logo.isNull():
        p.drawImage(QRectF(145, 255, 250, 250), logo.scaled(500, 500, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
    p.end()
    return im


def foto(motor, imagen):
    if imagen is None or imagen.isNull():
        S.foto = None
        return
    S.foto = motor.textura(recorte(imagen, 608, 1080))


def _pantalla(e):
    """Qué textura toca en el marco (cambia mucho antes de que se vea)."""
    tex = S.motor.tex
    if S.tarjeta is None:
        S.tarjeta = tex['uTex1']
    tex['uTex1'] = S.foto if e['hay_foto'] and S.foto is not None else S.tarjeta


def zona_go(W, H):
    return W / 2, H / 2, 345


def _cifra(n):
    """El % como trazado, centrado y con casillas fijas: al cambiar de número nada baila."""
    if n not in S.cifras:
        px = 236 if n < 100 else 206
        f, f2 = S.letra.fuente(px, '0'), S.letra.fuente(px * .52, '%')
        fm, fm2 = QFontMetricsF(f), QFontMetricsF(f2)
        s, alto = str(n), fm.capHeight()
        an = [fm.horizontalAdvance('0') * (.66 if ch == '1' else 1.) for ch in s]
        x = -(sum(an) + fm2.horizontalAdvance('%') + px * .03) / 2
        c = QPainterPath()
        for ch, a in zip(s, an):
            c.addText(x + (a - fm.horizontalAdvance(ch)) / 2, alto / 2, f, ch)
            x += a
        c.addText(x + px * .03, fm2.capHeight() - alto / 2, f2, '%')
        S.cifras[n] = c
    return S.cifras[n]


def _plano(f, t, W, H):
    """La perspectiva de la pantalla del marco (la misma vuelta que `gira` en el shader), para que el subtítulo vaya pegado al vídeo."""
    U, s, (mx, my, sube) = H / 2, _ez(1., 2., f), MARCO
    g = -.27 * _ez(.35, 1.25, f) + .05 * math.sin(t * 1.25) * s + .05 * _muelle(f - 1.2, 11., 3.2)
    al = .05 * _ez(.35, 1.25, f) + .012 * math.sin(t * .9) * s - .05 * _muelle(f - 1.2, 13., 3.6)
    a, b = QPolygonF(), QPolygonF()
    for x, y in ((-mx, my), (mx, my), (mx, -my), (-mx, -my)):
        y1, z1 = math.cos(al) * y, -math.sin(al) * y
        x1, z2 = math.cos(g) * x + math.sin(g) * z1, -math.sin(g) * x + math.cos(g) * z1
        q = 3.4 / (3.4 + z2)
        a.append(QPointF(x * U, -y * U))
        b.append(QPointF(W / 2 + x1 * q * U, H / 2 - (y1 + sube) * q * U))
    r = QTransform.quadToQuad(a, b)
    return r if isinstance(r, QTransform) else QTransform()


def pintar(p, W, H, e):
    c, f, t = e['clic'], e['fin'], e['t']
    U = H / 2                                            # una unidad del metal
    _pantalla(e)
    S.sub.preparar(e['palabras'])
    # el número, en el corazón oscuro de la gota
    k = _atras((c - .09) / .32) * (1 - _ez(.0, .16, f)) * (1 - _ez(.0, .20, e['error'])) if c > .09 else 0.
    if k > .01:
        if e['pct'] != S.pct:
            S.pct, S.t_pct = e['pct'], t
        late = sum(_muelle((e['paso'] - i - 1.40) * .77, 24, 6.5) for i in range(5)) + .35 * _muelle(t - S.t_pct, 21, 9)
        p.save()
        p.translate(W / 2, H / 2 - .018 * math.sin(t * 1.35) * U)
        p.scale(k * (1 + .05 * late), k * (1 - .05 * late))
        p.setOpacity(min(1., k * 2.5))
        n = _cifra(e['pct'])
        p.fillPath(n.translated(0, 5), QColor(20, 2, 4, 120))
        p.fillPath(n, QColor('#FFF4E6'))
        p.restore()
    # el subtítulo del vídeo
    if f > 1.12:
        p.save()
        p.setTransform(_plano(f, t, W, H), True)
        p.translate(0, .27 * U)
        S.sub.pintar(p, e['palabras'], f - 1.12)
        p.restore()


# ---------------------------------------------------------------- el relieve de las letras (solo si cambia la letra)
def _hornear():
    def fuera(a, R=64):                                  # distancia hasta la máscara, por filas y luego por columnas
        h, w = a.shape
        x = np.arange(w, dtype=np.float32)
        izq = np.maximum.accumulate(np.where(a, x, -1e4), axis=1)
        der = np.minimum.accumulate(np.where(a, x, 1e4)[:, ::-1], axis=1)[:, ::-1]
        r = np.pad(np.minimum(x - izq, der - x) ** 2, ((R, R), (0, 0)), constant_values=1e8)
        s = np.full((h, w), 1e8, np.float32)
        for k in range(2 * R + 1):
            s = np.minimum(s, r[k:k + h] + (k - R) ** 2)
        return np.sqrt(np.minimum(s, R * R))
    from go_vivo import recurso
    W, H, canales = 2048, 1024, []
    letra = Letra(recurso('clash.ttf'), 700)
    for texto, px in (('GO', 860), ('!', 1000)):
        im = QImage(W, H, QImage.Format.Format_Grayscale8)
        im.fill(0)
        p = QPainter(im)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QPainterPath()
        c.addText(0, 0, letra.fuente(px, texto), texto)
        p.translate(W / 2 - c.boundingRect().center().x(), H / 2 - c.boundingRect().center().y())
        p.fillPath(c, QColor('white'))
        p.end()
        a = np.frombuffer(im.constBits(), np.uint8).reshape(H, im.bytesPerLine())[:, :W] > 127
        d = (fuera(~a) - fuera(a)).reshape(H // 2, 2, W // 2, 2).mean((1, 3))
        x = np.clip((d + 22) / 40, 0, 1)
        canales += [x * x * (3 - 2 * x), np.clip(d / 160 + .5, 0, 1)]
    v = np.ascontiguousarray((np.stack(canales, 2) * 255 + .5).astype(np.uint8))
    QImage(v.tobytes(), W // 2, H // 2, W * 2, QImage.Format.Format_RGBA8888).copy().save(str(recurso('metal_letras.png')))


if __name__ == '__main__':
    import sys
    from pathlib import Path
    from PySide6.QtGui import QGuiApplication
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    _app = QGuiApplication(sys.argv)
    _hornear()
