# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/autopista.py — v6.14: «Autopista», la animación del GO en la que la línea de tiempo es una ciudad al atardecer.
"""
Reposo: GO es un cartel monumental al final de una carretera mojada. Al pulsar, la cámara atraviesa su O y vuela sin fin sobre la línea de tiempo: los clips son
edificios-película con el vídeo del usuario, el audio son edificios y colinas de onda, los subtítulos son bloques que caen y encajan en la pista central. Al acabar,
la cámara sube y gira hasta ver la línea de tiempo entera, con su aguja, y el vídeo subtitulado como pantalla gigante.

Qué hace cada paso mientras dura (el vuelo no se corta nunca):
    timeline  los edificios se levantan delante de la cámara     voz      laten las colinas y caen bloques vacíos (las palabras sin vestir)
    ia        una luz recorre las fachadas y las pone a color    diseno   una oleada tras otra cambia el color de los bloques
    sfx       focos y golpes que hacen saltar los bloques        resolve  arcos de luz que se atraviesan

El mundo es una sola casilla de VUELTA unidades que se repite: todo lo que se dibuja (celdas, ondas, estelas, charcos) es periódico en ella, así que la cámara puede volar
horas sin que se note ni pierda precisión. Todo son cajas y planos resueltos por rayos, sin marcha. Lo que cambia con el tiempo (cámara, fases, oleadas) se calcula aquí,
en Python, y viaja en uniformes propios (los `m…`), que se mandan en dibujar_gl: el shader los usa en el cuadro siguiente, todos a la vez.
"""
import math
import re
import sys
import unicodedata

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient,
                           QVector3D, QVector4D)

import go_vivo

NOMBRE = 'Autopista'
BRILLO, UMBRAL, VINETA, GRANO = 0.75, 1.25, 0.36, 0.022
CLARO = False

VUELTA = 432.0                            # lo que mide el mundo antes de repetirse (múltiplo del largo de todas las celdas)
CARTEL = 24.0                             # a qué distancia está el cartel
CICLO = 600.0                             # segundos: el ambiente del shader se repite cada diez minutos (con las frecuencias ajustadas para que no salte)
CREMA, NARANJA, CARMIN, CORAL = QColor(255, 236, 210), QColor(255, 122, 30), QColor(226, 28, 78), QColor(244, 96, 70)

FRAG = '''
uniform vec3 mO,mF,mX,mY; uniform float mT,mFoc,mZ,mZC,mBase,mIni,mZb,mZd,mZf,mK,mSol,mPant,mAg,mGolpe,mVel,mDis,mAr,mEst,mEstF,mBri,mBriF,mFocos,mArcos,mScan,mLuz,mRojo,mFasL,mFasG,mOla,mFlash,
 mNoche,mEnc,mVoz,mCal,mFinT,mDesen; uniform float mPas[6]; uniform vec4 mPal[4]; uniform vec4 mPalE;
const float ZL=24.0,VU=432.0;
const vec3 CREMA=vec3(1.,.80,.55), NAR=vec3(1.,.33,.055), MAG=vec3(.60,.012,.13), CORAL=vec3(.95,.10,.07);
float sua(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
float bota(float x,float s){x=clamp(x,0.,1.)-1.;return 1.+(s+1.)*x*x*x+s*x*x;}
float rued(float x,float n){float i=floor(x),f=x-i;f=f*f*(3.-2.*f);return mix(h11(mod(i,n)+n*.37),h11(mod(i+1.,n)+n*.37),f);}                 // ruido que se repite cada n
float rued2(vec2 p,float n){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);float a=mod(i.y,n),b=mod(i.y+1.,n);return mix(mix(h21(vec2(i.x,a)),h21(vec2(i.x+1.,a)),f.x),mix(h21(vec2(i.x,b)),h21(vec2(i.x+1.,b)),f.x),f.y);}
// ---- cielo: naranja en el horizonte, magenta hondo y azul noche
vec3 cielo(vec3 d,bool nubes){
 float az=atan(d.x,d.z)-mSol; az=atan(sin(az),cos(az)); float y=max(d.y,0.)*mix(1.,2.7,mK); float a=exp(-az*az*1.3);
 vec3 c=mix(vec3(.17,.018,.032),vec3(.055,.006,.045),smoothstep(0.,.17,y)); c=mix(c,vec3(.0055,.0085,.044),smoothstep(.08,.40,y)); c=mix(c,vec3(.0014,.0032,.017),smoothstep(.32,.9,y));
 c+=vec3(.85,.185,.022)*exp(-y*15.)*(.16+.70*a); c+=vec3(.20,.012,.040)*exp(-y*5.5)*.50*(.35+a);
 float s=length(vec2(az*.75,(d.y-.012)*1.5)); c+=vec3(1.,.46,.13)*(1.5*exp(-s*s*200.)+.42*exp(-s*11.)+mK*.40*exp(-s*4.6));
 if(nubes&&d.y>.0){ vec2 q=vec2(az*2.2,1./(d.y+.16))*vec2(1.5,1.1)+vec2(cos(mT*~.0105~),sin(mT*~.0105~))*.9+vec2(0.,3.); float n=mCal>.6?fbm(q):.52*ruido(q)+.28*ruido(q*2.1+4.)+.10; float m=smoothstep(.46,.74,n)*smoothstep(.015,.10,d.y)*smoothstep(.75,.25,d.y);
  float b=smoothstep(.46,.60,n)*(1.-smoothstep(.60,.80,n)); c=mix(c,c*.42+vec3(.006,.0025,.016),m*.85); c+=b*smoothstep(.02,.09,d.y)*smoothstep(.58,.10,d.y)*mix(vec3(.70,.115,.035),vec3(.115,.008,.060),smoothstep(.06,.30,d.y))*(.16+.66*a)*(1.-.55*mK*smoothstep(.03,.16,d.y));
  if(mCal>.5){ vec2 g=vec2(az*90.,d.y*95.),id=floor(g); float h=h21(id+7.); if(h>.955){ vec2 f=fract(g)-.5-(h22(id)-.5)*.6; c+=vec3(.9,.85,1.)*smoothstep(.11,.0,length(f))*smoothstep(.22,.5,d.y)*(.45+.35*sin(mT*~2.~+h*900.))*(1.-m); } } }
 return c*mNoche; }
// ---- el cartel: una G y una O geométricas de 9 de alto
float letras(vec2 p){
 vec2 o=p-vec2(5.05,4.95),g=p-vec2(-5.05,4.95); float O=abs(length(o)-3.62)-1.02; float r=length(g); float w=max(.80-g.y,dot(g,vec2(-.669,.743))); float G=max(abs(r-3.62)-1.02,-w);
 vec2 b=abs(g-vec2(2.45,-.14))-vec2(2.35,.94); G=min(G,max(max(b.x,b.y),r-4.64)); return min(O,G); }
// cuánto se ha levantado algo de la capa k en z: la oleada de su paso y, siempre, según se acerca la cámara
float sube(int k,float z){ float l=clamp(z-mZ,-10.,150.),s=mPas[k]-(k==0?.12:0.)-l*.0042; if(s<=0.) return 0.; return bota(s/.52,2.2)*bota((mDis+(k==0?0.:22.)-l)/20.+mK*9.,1.7); }
bool caja(vec3 o,vec3 id,vec3 a,vec3 b,inout float t,inout vec3 n){ vec3 p=(a-o)*id,q=(b-o)*id,mi=min(p,q),ma=max(p,q); float e=max(mi.x,max(mi.y,mi.z)),s=min(ma.x,min(ma.y,ma.z)); if(e>s||e<=0.||e>=t) return false; t=e; n=normalize(-sign(id)*step(vec3(e-1e-5),mi)); return true; }
struct Toque{float t;vec3 n;int k;float c;vec3 a;vec3 b;};
// una fila de clips a lo largo de z: solo se miran las celdas que el rayo cruza dentro de su franja. nc = celdas que caben en una vuelta del mundo
void fila(vec3 o,vec3 d,vec3 id,float xa,float xb,float L,float nc,int k,int maxi,inout Toque h){
 float p=(xa-o.x)*id.x,q=(xb-o.x)*id.x,t0=max(min(p,q),0.),t1=min(max(p,q),h.t); float HM=k==2?16.:7.5; float y0=-o.y*id.y,y1=(HM-o.y)*id.y; t0=max(t0,min(y0,y1)); t1=min(t1,max(y0,y1)); if(t0>=t1) return;
 float i=floor((o.z+d.z*t0)/L),s=d.z>0.?1.:-1.;
 for(int j=0;j<maxi;j++){ float z0=i*L,ii=mod(i,nc); if((z0+(s>0.?0.:L)-o.z)*id.z>t1) return; float r=h11(ii*1.37+xa*3.1+17.); vec3 a,b; bool hay=true;
  if(k==2){ float u=z0-mZC,y,ok=1.; if(mFinT<0.){ y=u>27.?(u-27.)*(u-27.)*.040:.95*abs(sin((27.-u)*.42))*exp(-(27.-u)*.22); ok=step(mZb,z0); }
    else { float v=u>27.?(u-27.)*(u-27.)*.040:0.; if(z0<mZb) v=60.*max(.42+.35*h11(ii+5.)-mFinT,0.); y=v; }
    y+=mBri*.95*exp(-pow((z0-mZ-mBriF)/3.4,2.)); hay=ok>.5&&y<14.; a=vec3(xa,y+.05,z0+.15); b=vec3(xb,y+1.,z0+.15+mix(1.5,L-.30,r)); }
  else { float lar=L-.35-(r>.72?L*.22:0.); float H=k==0?3.7:mix(5.2,6.6,r); if(k==1) H=mix(H,2.5,mK); if(k==0) H=mix(H,xa>0.?1.8:5.6,mK); float e=z0<mIni?0.:sube(k,z0+L*.5); a=vec3(xa,0.,z0+.35); b=vec3(xb,max(H*e,.10),z0+.35+lar); }
  if(hay){ vec3 n; float t=h.t; if(caja(o,id,a,b,t,n)){ h=Toque(t,n,k,ii,a,b); return; } } i+=s; } }
// las palabras se visten con cuatro repartos de color; cada oleada del paso «diseño» pasa al siguiente
vec3 vestido(float h,float n){ n=mod(n,4.); vec3 cr=vec3(1.12,.80,.46),na=vec3(.95,.215,.018),ca=vec3(.68,.012,.095),co=CORAL*.92,az=vec3(.045,.075,.42);
 if(n<.5) return h<.27?na:h<.52?ca:h<.76?cr:co; if(n<1.5) return h<.70?cr:na; if(n<2.5) return h<.5?ca:h<.8?na:cr; return h<.55?az:h<.8?cr:ca; }
// ---- lo que se ve en cada toque
vec3 pinta(Toque h,vec3 o,vec3 d){
 vec3 P=o+d*h.t; float fp=h.t*.0010/mFoc,dist=P.z-mZ; vec3 c=vec3(0.); float lado=sign(h.a.x+h.b.x);
 if(h.k<=1){
  float alto=h.b.y,u=(h.n.x>0.||h.n.y>.5)?P.z-h.a.z:h.b.z-P.z,lar=h.b.z-h.a.z,v=h.n.y>.5?(h.b.x-P.x)/(h.b.x-h.a.x):P.y/alto,av=h.n.y>.5?h.b.x-h.a.x:alto,y=v*av;
  float on=.16+.84*sua((mPas[2]-clamp(dist,0.,150.)*.005)/.25); c=vec3(.020,.011,.035); float fpx=fp/max(sqrt(abs(dot(d,h.n))),.08);
  if(abs(h.n.z)<.5&&alto>.3){
   if(h.k==0){ // película: fotogramas del vídeo y perforaciones que son ventanas
    float n=floor(lar/3.0),fw=lar/n,fu=fract(u/fw),fi=floor(u/fw),mg=.46,fy=(y-mg)/(av-2.*mg); vec2 e=vec2(min(fu,1.-fu)*fw-.09,min(fy,1.-fy)*(av-2.*mg));
    if(e.x>0.&&e.y>0.){ float im=mod(h.c*3.+(lado>0.?4.:0.),8.); vec2 st=vec2((fu*fw-.09)/(fw-.18),fy); float as=(fw-.18)/(av-2.*mg); st.x=(st.x-.5)*min(as,1.)+.5; st.y=(st.y-.5)*min(1./as,1.)+.5; st=(st-.5)*(.95-.02*mod(fi,3.))+.5;
      vec2 at=(vec2(mod(im,4.),floor(im/4.))+clamp(st,.012,.988))*vec2(.25,.5); float lo=clamp(log2(fpx*145.),0.,5.),mb=.0036*mVel*exp(-h.t*.03); vec3 f=vec3(0.); int nt=mb>.0004&&mCal>.6?4:1; float x0=(mod(im,4.)+.012)*.25,x1=(mod(im,4.)+.988)*.25;
      for(int q=0;q<nt;q++) f+=pow(textureLod(uTex0,vec2(clamp(at.x+(float(q)-1.5)*mb*float(nt>1),x0,x1),at.y),lo).rgb,vec3(2.2)); f/=float(nt); float l=dot(f,vec3(.3,.59,.11));
      vec3 duo=mix(vec3(.006,.006,.040),vec3(.16,.022,.085),sqrt(l)); c=mix(duo,mix(vec3(l),f,1.12)*vec3(1.12,1.,.96)*.95,smoothstep(.16,1.,on));
      if(mScan>=0.){ float w=dist-mScan; c+=(c*1.5+vec3(.25,.09,.03))*exp(-w*w*.35); vec2 g=vec2(min(fu,1.-fu)*fw,min(fy,1.-fy)*(av-2.*mg)); float m=smoothstep(.05+fpx,.0,abs(min(g.x,g.y)-.30))*step(max(g.x,g.y),.85)*step(.27,min(g.x,g.y)); c+=CREMA*1.6*m*smoothstep(-26.,-2.,w)*smoothstep(3.,0.,w); } }
    fpx+=.10*mVel*exp(-h.t*.03); float hy=min(y,av-y),ph=abs(fract(u/.52)-.5)*.52,hole=smoothstep(.02+fpx,-fpx*.3,max(ph-.15,abs(hy-.24)-.095)); hole=mix(hole,.30*step(abs(hy-.24),.095),smoothstep(.10,.30,fpx)); c+=hole*mix(vec3(.30,.045,.03),vec3(1.,.62,.32)*.85,on)*(.35+.65*h11(floor(u/.52)+h.c*31.));
   } else { // audio: la onda, en barras encendidas
    float pb=.44,b=floor(u/pb),fb=abs(fract(u/pb)-.5)*pb,w=pow(ruido(vec2(b*.35,h.c*7.)),1.4)*.95+.10; w*=.55+.65*h11(b+h.c*13.); w*=.82+.30*mVoz*sin(b*1.7+mT*~9.~); float dy=abs(v-.5)*2.;
    float m=smoothstep(w+.02,w-.02,dy)*mix(smoothstep(.15+fpx*.5,.13-fpx*.5,fb),.55,smoothstep(.15,.4,fpx)); c=vec3(.0075,.0065,.030)+m*mix(vec3(1.05,.30,.05),vec3(.62,.012,.12),smoothstep(0.,.75,dy))*1.05; } }
  else { c+=vec3(.05,.007,.018)*(1.-v); float q=min(min(P.x-h.a.x,h.b.x-P.x),alto-P.y); c+=(h.k==0?NAR:MAG)*(.95*smoothstep(.075+fp,.02,q)+.10*exp(-q*2.4))*step(.3,alto); }
  // canto encendido arriba y luz del ocaso
  c+=smoothstep(.07+fp,.0,av-y)*(h.k==0?NAR*.9:MAG)*step(.3,alto)*step(abs(h.n.y),.5); if(h.n.y>.5) c=c*.85+smoothstep(.09+fp,.0,min(min(y,av-y),min(u,lar-u)))*(h.k==0?NAR:MAG)*.55;
  c+=(h.k==0?NAR:MAG)*.16*exp(-P.y*2.2)*step(.3,alto); c*=mix(mLuz,1.,.05);
 } else if(h.k==2){ // palabra
  float r=fract(h.c*.381966),u=h.a.z-mZ; vec3 k=mix(vestido(r,mEst-1.),vestido(r,mEst),smoothstep(0.,6.,mEstF-u)); float luz=h.n.y>.5?1.15:abs(h.n.z)>.5?.95:.62; vec3 di=(h.b-h.a)*.5-abs(P-(h.a+h.b)*.5); float bo=h.n.y>.5?min(di.x,di.z):abs(h.n.z)>.5?min(di.x,di.y):min(di.y,di.z);
  float est=max(smoothstep(mZd-2.,mZd+2.,h.a.z),mK); vec3 vac=mix(vec3(.13,.032,.030),vec3(.30,.10,.05),luz-.5); c=mix(vac,k*luz*.92,est); c=mix(c,mix(CREMA*1.25,k*1.45+.05,est),smoothstep(.11+fp,.03,bo));
  c+=(k+.3)*exp(-max(27.-(h.a.z-mZC),0.)*.35)*step(h.a.z-mZC,27.)*step(mFinT,0.)*1.6+k*mBri*exp(-pow((u-mBriF)/4.,2.))*1.2+k*2.*exp(-pow((mEstF-u-3.)/4.,2.))*est; c*=mix(1.,.72,smoothstep(.3,1.,(1.-(P.y-h.a.y)/.95))*step(h.n.y,.5))*mix(mLuz,1.,.10);
 } else if(h.k==3){ // cartel, cara
  float s=-letras(P.xy),r=smoothstep(.0,.34,s); c=mix(vec3(1.05,.17,.018),mix(vec3(1.75,.62,.17),vec3(1.65,1.15,.70),smoothstep(.5,8.5,P.y)),r); float barr=pow(.5+.5*sin((P.x*.17+P.y*.06)-mFasG*2.*PI),22.); c*=.84+.10*sin(mT*~2.6~)+barr*(.70+.5*mEnc)+.32*mEnc;
  c=mix(c,vec3(.32,.03,.012),smoothstep(.085,.045,abs(s-.24))*.85); c*=(1.+2.4*mGolpe)*mLuz;
 } else if(h.k==4){ float z=(P.z-ZL)/2.6; c=mix(vec3(.95,.15,.018),vec3(.07,.004,.030),pow(clamp(z,0.,1.),.6)); c*=.70+.35*max(-h.n.y,0.)+.35*mEnc; c+=smoothstep(.06,.0,abs(fract(z*4.)-.5)*.65)*vec3(.55,.10,.02)*(1.-z); c*=(1.+1.6*mGolpe)*mLuz;
 } else { // la pantalla gigante: el vídeo y sus palabras (recortadas una a una de uTex2)
  vec2 q=(P.zy-h.a.zy)/(h.b.zy-h.a.zy),b=min(q,1.-q)*vec2(15.5,27.6); float bo=min(b.x,b.y);
  if(h.n.x<.5) c=vec3(.03,.01,.03); else { c=pow(textureLod(uTex1,q,.6).rgb,vec3(2.2))*1.12; vec2 w=vec2(q.x,q.y*1.7806);
   for(int i=0;i<4;i++){ float s=mPalE[i]; if(s<.02) continue; vec2 l=(w-mPal[i].xy)/(mPal[i].zw*s)+.5; if(l.x>0.&&l.x<1.&&l.y>0.&&l.y<1.){ vec4 k=textureLod(uTex2,vec2(l.x,(3.-float(i)+l.y)*.25),1.); c=mix(c,pow(k.rgb,vec3(2.2))*1.25,k.a); } }
   c=mix(c,CREMA*2.2,smoothstep(.34,.26,bo)); c*=smoothstep(.0,1.,mPant*1.4-.4); } }
 return c; }
void rayos(vec3 o,vec3 d,bool todo,inout Toque h){
 vec3 id=1./(d+vec3(equal(d,vec3(0.)))*1e-6); int na=todo?int(6.+6.*mCal):4,nb=todo?int(4.+3.*mCal):3;
 for(int r=0;r<(mPas[1]>0.?5:4);r++){ vec4 f=r==0?vec4(5.6,8.6,14.4,30.):r==1?vec4(-8.6,-5.6,14.4,30.):r==2?vec4(10.4,13.2,21.6,20.):r==3?vec4(-13.2,-10.4,21.6,20.):vec4(-1.35,1.35,3.6,120.); fila(o,d,id,f.x,f.y,f.z,f.w,r/2,r<2?na:r<4?nb:todo?int(12.+10.*mCal):7,h); }
 if(mBase<1.&&o.z<ZL+2.6){ float e=mGolpe*1.1-.6*mEnc,t0=max((ZL+e-o.z)*id.z,0.),t1=(ZL+e+2.6-o.z)*id.z; if(t0<t1&&t0<h.t){ float v=length(d.xy),t=t0,s=letras(o.xy+d.xy*t); if(s<0.){ if(o.z<ZL+e) h=Toque(t0,vec3(0,0,-1),3,0.,vec3(0),vec3(0)); }
   else for(int i=0;i<26;i++){ t+=max(s,.012)/max(v,1e-3); if(t>t1) break; s=letras(o.xy+d.xy*t); if(s<.012){ vec2 q=o.xy+d.xy*t; vec2 g=normalize(vec2(letras(q+vec2(.02,0))-s,letras(q+vec2(0,.02))-s)); h=Toque(t,vec3(g,0.),4,0.,vec3(0),vec3(0)); break; } } } }
 if(mPant>.001){ float y=mix(-32.,2.3,mPant); vec3 A=vec3(-16.4,y,mZf-7.35),B=vec3(-15.8,y+26.2,mZf+7.35),m; float t=h.t; if(caja(o,id,A,B,t,m)) h=Toque(t,m,5,0.,A,B); } }
// colinas de audio: tres planos por lado con la onda recortada
bool colinas(vec3 o,vec3 d,float T,out float t,out vec3 c){ float s=sign(d.x); if(abs(d.x)<1e-4) return false;
 for(int j=0;j<3;j++){ float X=s*(17.+7.*float(j)); t=(X-o.x)/d.x; if(t<0.) continue; if(t>T) return false; float y=o.y+d.y*t; if(y>15.||y<0.) continue; float z=o.z+d.z*t,pb=.96+.24*float(j),nb=VU/pb,b=floor(z/pb),bb=mod(b,nb); float e=.5+.5*sin(bb*pb*.0581776+float(j)*2.1+s); e*=.35+.95*rued(bb*pb/6.+100.*float(j)+40.*s,72.);
  float su=max(sube(1,z),.17),H=(3.+(5.4+2.6*float(j))*e*(.62+.38*h11(bb+float(j)*57.)))*su*(.92+.16*mVoz*sin(bb*.9+mT*~8.~)); if(s>0.) H*=1.-mK; if(H<.2||y>H) continue; float fp=t*.001/mFoc/max(abs(d.x),.1),f=abs(fract(z/pb)-.5); if(f>.40&&fp<.25) continue;
  float v=y/H; vec3 k=j==0?vec3(.85,.14,.035):j==1?vec3(.46,.012,.12):vec3(.045,.050,.30); k*=(.22+.78*sua(mPas[1]*2.6))*mix(mLuz,1.,.12); c=k*(.035+.45*pow(v,2.6))+k*1.35*smoothstep(H-.35-fp,H,y); return true; }
 return false; }
// lo que ve un rayo; qué: 0 nada (cielo), 1 algo, 2 el suelo
vec3 mundo(vec3 o,vec3 d,bool todo,out float T,out int que){
 float ts=d.y<0.?-o.y/d.y:1e4; Toque h=Toque(ts,vec3(0),-1,0.,vec3(0),vec3(0)); rayos(o,d,todo,h); T=h.t; float tc; vec3 cc; que=1; if((todo||mCal>.5)&&colinas(o,d,h.t,tc,cc)){ T=tc; return cc; }
 if(h.k<0){ que=d.y<0.?2:0; return vec3(0.); } return pinta(h,o,d); }
// el suelo: asfalto mojado, estelas de luz y la regla de tiempo
vec3 suelo(vec3 P,float t,vec3 d){
 float fp=t*.0010/mFoc,x=abs(P.x),s=P.x>0.?1.:-1.; vec3 c=vec3(.0065,.006,.018);
 for(int j=0;j<5;j++){ float X=2.05+.62*float(j),w=.045+.02*float(j%2),dx=abs(x-X),aw=max(w,fp*.8),l=smoothstep(aw,aw*.25,dx)*w/aw+.10*exp(-dx*5.),h=h11(float(j)*3.7+s),fa=s*mFasL*float(2+(j*3+int(s+1.))%3);
  float p1=fract(P.z*9./VU-fa+h),p2=fract(P.z*4./VU-fa+h); float tr=mix(smoothstep(0.,.55,p1)*smoothstep(1.,.93,p1),smoothstep(0.,.55,p2)*smoothstep(1.,.93,p2),mVel); tr=mix(tr,.9,mK*.75); vec3 k=s>0.?mix(vec3(1.,.03,.05),vec3(.80,.018,.16),h):mix(vec3(1.,.62,.30),NAR*1.1,h);
  float fr=smoothstep(.32,.10,abs(fract(P.z/3.6+h)-.5)*1.4)*(.55+.45*h11(mod(floor(P.z/3.6+h),120.)+float(j)*7.)); k=mix(k,vec3(1.25,.03,.02),mRojo); tr=mix(tr,fr,mRojo); c+=k*l*tr*(.85+1.0*mVel); }
 float a1=abs(x-1.62),aw=max(.035,fp); c+=NAR*smoothstep(aw,0.,a1)*.035/aw*1.2*mLuz;
 float e=P.z<mIni?0.:sube(0,P.z); c+=(NAR*.13*exp(-abs(x-5.4)*1.1)*step(x,5.6)*e*(.4+.6*sua(mPas[2]*2.5))+MAG*.10*exp(-abs(x-9.5)*1.3)*e*sua(mPas[1]*2.))*mLuz;
 if(mK>.1){ if(t>62.){ vec2 q=vec2(atan(d.x,d.z)*120.,log(t)*26.),i=floor(q),f=fract(q)-.5-(h22(i+3.)-.5)*.5; float h=h21(i),l=step(.87,h)*exp(-dot(f*vec2(.7,1.),f)*17.)*(.55+.45*sin(mT*~1.7~+h*900.)); c+=l*mK*mix(vec3(1.,.50,.20),h21(i+9.)>.6?vec3(.85,.06,.12):vec3(1.,.72,.42),h21(i+2.))*1.1*smoothstep(62.,75.,t)*smoothstep(900.,200.,t); }
  float tk=abs(fract(P.z/1.2)-.5)*1.2; c+=CREMA*step(abs(P.x+14.35),.55)*mK*smoothstep(.10,.03,.6-tk)*.9; }
 return c; }
vec3 vista(vec2 uv){
 // un solo bucle para el rayo de la cámara (j=0) y los del reflejo del asfalto mojado (j>0): el shader queda en la mitad y compila mucho antes
 vec3 d=normalize(mF*mFoc+mX*uv.x+mY*uv.y),o=mO,c=vec3(0.),P=o,n=vec3(0.,1.,0.),ro=o,rd=d; float T=1e4,fr=0.,hs=0.; int nr=0;
 for(int j=0;j<=nr;j++){
  float Tj; int que; vec3 k=mundo(ro,rd,j==0,Tj,que);
  if(j==0){ T=Tj; P=o+d*min(T,900.); }
  if(j==0&&que==2){ float mo=mix(smoothstep(.30,.72,.62*rued2(vec2(P.x*.30,P.z*45./VU),45.)+.38*rued2(vec2(P.x*.7+9.,P.z*108./VU),108.)),.35,smoothstep(40.,130.,T)),aj=smoothstep(130.,50.,T)/(1.+T*.05); k=suelo(P,T,d);
   n=normalize(vec3((rued2(vec2(P.x*3.,P.z*480./VU),480.)-.5)*.022*aj,1.,(rued2(vec2(P.x*2.6+9.,P.z*380./VU),380.)-.5)*.020*aj)); fr=(.05+.95*pow(1.-clamp(-d.y,0.,1.),4.))*mix(.34,.85,mo); hs=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); if(fr>.06) nr=mCal>.75?3:mCal>.45?2:1; }
  // niebla del color del horizonte (o el cielo entero, si el rayo no toca nada)
  float ni=que==0?1.:(1.-exp(-pow(Tj*.0060,1.25)))*mix(1.,.30,mK); if(ni>.004) k=mix(k,cielo(que==0?rd:normalize(vec3(rd.x,.035,rd.z)),que==0&&j==0)*(que==0?1.:.60),ni);
  if(j==0) c=k; else if(que!=2) c+=min(k,vec3(1.7))/float(nr)*fr*(1.-(1.-exp(-pow(T*.0060,1.25)))*mix(1.,.30,mK));
  ro=P+vec3(0.,.01,0.); rd=reflect(d,normalize(n+vec3(0.,0.,((float(j)+hs)/float(max(nr,1))-.5)*.046))); rd.y=abs(rd.y)+.002; }
 // la oleada con la que entra cada paso, sobre cualquier superficie
 if(mOla>=0.&&T<500.){ float zz=P.z-mZ-mOla*150.; c+=(c*1.6+vec3(1.,.28,.07)*.30)*exp(-zz*zz*.04)*exp(-mOla*3.0)*smoothstep(5.,22.,P.z-mZ); }
 // la aguja: una línea recta que recorre la línea de tiempo y se queda bajo la pantalla
 if(mFinT>.4){ float en=sua((mFinT-.75)/.3),z=abs(P.z-mAg); c+=en*step(abs(P.x),14.9)*step(T,500.)*(c*2.2+vec3(.10,.03,.01))*exp(-z*.55);
  vec3 h=vec3(-14.6,.3,mAg)-mO,l=vec3(14.4,1.,mAg)-mO; vec2 q=vec2(dot(h,mX),dot(h,mY))/dot(h,mF)*mFoc,r=vec2(dot(l,mX),dot(l,mY))/dot(l,mF)*mFoc,p=uv-q,ba=r-q; float x=clamp(dot(p,ba)/dot(ba,ba),0.,1.7),li=length(p-ba*x); c=mix(c,vec3(2.0,1.35,.85),smoothstep(.0024,.0008,li)*en); c+=vec3(1.,.42,.12)*.22*exp(-li*90.)*en;
  p.y-=.010; float tri=max(abs(p.x)*1.15-p.y*.72-.012,abs(p.y)-.016); c=mix(c,vec3(2.2,1.5,.95),smoothstep(.0015,-.001,tri)*en); }
 if(mArcos>.005&&d.z>0.) for(int i=1;i<5;i++){ float zk=(floor(mZ/27.)+float(i))*27.,t=(zk-o.z)/d.z; if(t<0.||t>T) continue; vec2 q=o.xy+d.xy*t; float ap=bota((mPas[5]-(zk-mZ)*.0035)/.3,2.); vec2 b=abs(q-vec2(0.,4.6*ap))-vec2(5.15,4.6*ap); float s=length(max(b,0.))+min(max(b.x,b.y),0.),fp=t*.001/mFoc; s=abs(s); c+=vec3(1.,.52,.18)*(1.7*smoothstep(.13+fp,.05,s)+.35*exp(-s*2.2))*mArcos*exp(-t*.010); }
 if(mFocos>.005&&mCal>.4) for(int i=0;i<6;i++){ float s=i%2==0?1.:-1.,ce=floor(mZ/36.)+1.+float(i/2),id=mod(ce,12.)*2.+s; float zb=ce*36.+s*6.; if(mK>.0) zb=mix(zb,mZf+s*(26.+13.*float(i/2)),mK); vec3 b=vec3(s*9.5*(1.-mK)-14.*mK,0.,zb); float fz=mix(id,float(i),mK); vec3 l=normalize(vec3(-s*.28*(1.-mK)+.30*sin(mT*~1.5~+fz*2.),1.,.30*cos(mT*~1.2~+fz*1.7)));
  vec3 w=o-b; float B=dot(d,l),D=dot(d,w),E=dot(l,w),den=max(1.-B*B,1e-4),td=(B*E-D)/den,tl=(E-B*D)/den; if(td<0.||tl<0.||td>T) continue; float r=length(w+d*td-l*tl),an=.22+tl*.030; c+=mix(vec3(1.,.55,.28),vec3(1.,.16,.34),fract(id*.31))*mFocos*exp(-r*r/(an*an))*.42*exp(-tl*.028)*(.6+.7*mVoz)/(.6+an*.5)*exp(-td*.006); }
 // arranque: las luces se estiran
 float ra=length(uv); if(mAr>.005){ float a=atan(uv.y,uv.x)*46.,i=floor(a),h=h11(i+3.); if(h>.72){ float l=fract(h*7.+uClic*(1.6+2.*h)-log(ra+.02)*.45),m=smoothstep(.40,.0,abs(fract(a)-.5))*smoothstep(.0,.6,l)*smoothstep(1.,.86,l)*smoothstep(.20,.70,ra); c+=m*mAr*mix(vec3(1.2,.62,.26),vec3(1.,.13,.07),h11(i+9.))*.85; } }
 float me=mDesen*smoothstep(.10,.75,ra); if(me>.01){ vec3 a=texture(uAntes,.5+(vUv-.5)*(1.-.030*(1.-mK)*(1.+mAr))).rgb; c=mix(c,min(a,vec3(1.8)),me); }
 c+=vec3(1.2,.42,.10)*mFlash;
 return c; }
// con calidad de sobra, dos muestras por píxel: los cantos de los edificios no dientan
vec3 escena(vec2 uv){ int n=mCal>.85?2:1; vec3 c=vec3(0.); for(int i=0;i<n;i++) c+=min(vista(uv+(n==1?vec2(0.):vec2(.25,-.25)*(i==0?1.:-1.)/uRes.y)),vec3(8.))/float(n); return c; }
'''


def _casa(texto, ciclo=CICLO):
    """Las frecuencias escritas ~así~ se ajustan a un múltiplo exacto del ciclo: al dar la vuelta, nada salta."""
    return re.sub(r'~([\d.]+)~', lambda m: '%.7f' % (max(1, round(float(m.group(1)) * ciclo / (2 * math.pi))) * 2 * math.pi / ciclo), texto)


FRAG = _casa(FRAG)


# ------------------------------------------------------------------ cuentas
def _lim(x):
    return max(0.0, min(1.0, x))


def _sua(x):
    x = _lim(x)
    return x * x * (3 - 2 * x)


def _entre(a, b, x):
    return _sua((x - a) / (b - a))


def _mez(a, b, x):
    return a + (b - a) * x


def _bota(x, s=1.9):
    x = _lim(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x * x


def _unit(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / n for x in v)


def _cruz(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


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


LADO = 384                                # px de cada fotograma de las fachadas (el atlas son 4 x 2)
# recorte (centro x, centro y, lado: fracciones del ancho de la foto vertical) y tratamiento de cada fotograma
RECORTES = ((.50, .60, .98, ''), (.52, .56, .62, ''), (.50, .60, .98, 'noche'), (.46, .56, .50, 'gris'), (.50, .95, .90, 'carmin'), (.54, .58, .74, 'gris'), (.50, .85, .98, 'ocaso'),
            (.50, .58, .78, 'espejo'))
TINTES = {'gris': ((18, 14, 20), (255, 244, 230)), 'ocaso': ((40, 8, 26), (255, 178, 92)), 'noche': ((10, 10, 44), (236, 150, 176)), 'carmin': ((34, 4, 30), (255, 120, 104))}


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


def _duotono(im, tinte):
    """Pasa la imagen a dos tintas con una paleta indexada (sin tocar píxeles uno a uno)."""
    a, b = TINTES[tinte]
    g = im.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(QImage.Format.Format_Indexed8, [QColor(i, i, i).rgb() for i in range(256)])
    tabla = []
    for i in range(256):
        u = _sua(i / 255 * 1.06 - .03) * .6 + i / 255 * .4
        tabla.append(QColor(*(int(_mez(x, y, u)) for x, y in zip(a, b))).rgb())
    g.setColorTable(tabla)
    return g.convertToFormat(QImage.Format.Format_RGB32)


def _atlas_foto(foto):
    """Ocho fotogramas distintos sacados del mismo: recortes, dos tintas y espejo."""
    at = QImage(4 * LADO, 2 * LADO, QImage.Format.Format_RGB32)
    p = _pintor(at)
    w = foto.width()
    for i, (cx, cy, lado, modo) in enumerate(RECORTES):
        s = lado * w
        x, y = min(max(0, cx * w - s / 2), w - s), min(max(0, cy * w - s / 2), foto.height() - s)
        t = foto.copy(int(x), int(y), int(s), int(s)).scaled(LADO, LADO, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        if modo == 'espejo':
            t = t.flipped(Qt.Orientation.Horizontal)
        elif modo:
            t = _duotono(t, modo)
        p.drawImage((i % 4) * LADO, (1 - i // 4) * LADO, t)
    p.end()
    return at


def _atlas_formas():
    """Sin foto: ocho planos de formas y colores del atardecer."""
    at = QImage(4 * LADO, 2 * LADO, QImage.Format.Format_RGB32)
    p = _pintor(at)
    p.setPen(Qt.PenStyle.NoPen)
    noche, azul, crema, naranja, carmin, coral = (QColor(*c) for c in ((16, 12, 44), (38, 52, 150), (255, 226, 184), (255, 128, 36), (206, 24, 74), (246, 96, 70)))
    L = float(LADO)

    def circulo(x, y, r, c):
        p.setBrush(c)
        p.drawEllipse(QPointF(x * L, y * L), r * L, r * L)

    def barra(x, y, w, h, c, r=.5):
        p.setBrush(c)
        p.drawRoundedRect(QRectF(x * L, y * L, w * L, h * L), min(w, h) * r * L, min(w, h) * r * L)
    for i, fondo in enumerate((naranja, noche, carmin, crema, azul, coral, noche, crema)):
        p.save()
        p.translate((i % 4) * L, (1 - i // 4) * L)
        p.setClipRect(QRectF(0, 0, L, L))
        p.fillRect(QRectF(0, 0, L, L), fondo)
        if i == 0:                                                    # el sol y el horizonte
            circulo(.5, .56, .30, crema)
            barra(0, .62, 1, .5, carmin, 0)
            barra(.16, .72, .68, .05, crema)
        elif i == 1:                                                  # reproducir
            circulo(.5, .5, .34, naranja)
            p.setBrush(crema)
            p.drawPolygon(QPolygonF([QPointF(.42 * L, .33 * L), QPointF(.42 * L, .67 * L), QPointF(.70 * L, .5 * L)]))
        elif i == 2:                                                  # palabras
            for y, x, w, c in ((.24, .14, .44, crema), (.24, .62, .24, naranja), (.44, .14, .24, naranja), (.44, .42, .44, crema), (.64, .14, .56, noche)):
                barra(x, y, w, .14, c, .3)
        elif i == 3:                                                  # onda
            for j, h in enumerate((.18, .40, .66, .34, .54, .26, .12)):
                barra(.12 + j * .115, .5 - h / 2, .07, h, (carmin, naranja, noche)[j % 3])
        elif i == 4:                                                  # montañas
            circulo(.70, .32, .13, crema)
            p.setBrush(noche)
            p.drawPolygon(QPolygonF([QPointF(-.1 * L, L), QPointF(.36 * L, .38 * L), QPointF(.86 * L, L)]))
            p.setBrush(carmin)
            p.drawPolygon(QPolygonF([QPointF(.36 * L, L), QPointF(.74 * L, .56 * L), QPointF(1.12 * L, L)]))
        elif i == 5:                                                  # anillos
            for r, c in ((.44, crema), (.33, carmin), (.22, crema), (.11, noche)):
                circulo(.5, .5, r, c)
        elif i == 6:                                                  # cuartos de círculo
            for x, y, c in ((0, 0, coral), (1, 0, crema), (0, 1, azul), (1, 1, naranja)):
                circulo(x, y, .46, c)
        else:                                                         # escalera
            for j in range(4):
                barra(j * .25, .75 - j * .22, .25, 1, (naranja, coral, carmin, noche)[j], 0)
        p.restore()
    p.end()
    return at


def _pantalla_sin_foto():
    from sfx_rules import base_recursos
    im = QImage(576, 1024, QImage.Format.Format_RGB32)
    p = _pintor(im)
    g = QLinearGradient(0, 0, 0, 1024)
    for x, c in ((0, '#141038'), (.45, '#5A1246'), (.74, '#D8432C'), (1, '#FFA347')):
        g.setColorAt(x, QColor(c))
    p.fillRect(im.rect(), QBrush(g))
    r = QRadialGradient(288, 360, 330)
    r.setColorAt(0, QColor(255, 214, 160, 120))
    r.setColorAt(1, QColor(255, 214, 160, 0))
    p.fillRect(im.rect(), QBrush(r))
    logo = QImage(str(base_recursos() / 'logo_cinecaptions.png'))
    if not logo.isNull():
        p.drawImage(QRectF(168, 240, 240, 240), logo)
    p.end()
    return im


def _al_reves(palabras):
    """¿Se leen de derecha a izquierda? (árabe, hebreo…)"""
    return any(unicodedata.bidirectional(x) in ('R', 'AL') for t in palabras for x in t)


def repartir(razones, ancho=.84, alto=.58, tope=.27, hueco=.028, al_reves=False):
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


COLOR_PALABRA = {1: (NARANJA,), 2: (CREMA, CARMIN), 3: (CREMA, NARANJA, CARMIN), 4: (CREMA, NARANJA, CORAL, CARMIN)}


def _atlas_palabras(palabras):
    """Cada palabra con su bloque, en una fila de 1024x256. Devuelve la imagen y la proporción de cada bloque (el shader estira la fila entera a su sitio)."""
    im = QImage(1024, 1024, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    p = _pintor(im)
    colores, razones = COLOR_PALABRA[max(1, len(palabras))], []
    for i, t in enumerate(palabras):
        px = 150
        w = QFontMetricsF(_fuente(px, texto=t)).horizontalAdvance(t) + 96
        razon = min(5.2, max(1.0, w / 216))                                  # (una palabra larguísima encoge su letra)
        p.save()
        p.translate(512, i * 256 + 128)
        p.scale(1024 / (razon * 256), 1)
        r = QRectF(-razon * 128 + 6, -122, razon * 256 - 12, 244)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(colores[i])
        p.drawRoundedRect(r, 56, 56)
        k = min(1.0, (razon * 256 - 70) / max(1.0, w - 96) / 1.16)
        p.setFont(_fuente(px * 1.16 * k, texto=t))
        p.setPen(QColor(24, 10, 30) if colores[i] in (CREMA, NARANJA) else QColor(255, 255, 255))
        p.drawText(r.adjusted(-60, -10, 60, 0), Qt.AlignmentFlag.AlignCenter, t)
        p.restore()
        razones.append(razon)
    p.end()
    return im, razones


# ------------------------------------------------------------------ el vuelo
class _Vuelo:
    """La cámara y las oleadas: estado que avanza con `dt` (el GO manda) y lo que de él necesita el shader."""

    def __init__(self):
        self.motor, self.loc, self.puesto = None, {}, {}
        self.foto = False
        self.palabras, self.sitios, self.numero = None, [], (None, None, None)
        self.cero()

    def cero(self):
        self.z = self.base = 0.0
        self.vel = 0.0
        self.ini, self.zb, self.zd = 50.0, 1e6, 1e6
        self.pasos = [-1.0] * 6
        self.dis, self.focos, self.arcos, self.brinco = 60.0, 0.0, 0.0, 0.0
        self.est, self.est_f, self.zf, self.giro = 0.0, 400.0, None, 0.0
        self.ola = -1.0
        self.fas_l = getattr(self, 'fas_l', 0.0)
        self.fas_g = getattr(self, 'fas_g', 0.0)
        self.rx, self.ry = getattr(self, 'rx', 0.0), getattr(self, 'ry', 0.0)

    # --- mandar a la tarjeta gráfica (solo lo que cambia)
    def manda(self, **k):
        p = self.motor.p_esc
        p.bind()
        for n, v in k.items():
            n = n.replace('__', '[') + (']' if '__' in n else '')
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

    def cambia_textura(self, nombre, im, mapas=True):
        vieja = self.motor.tex.get(nombre)
        self.motor.tex[nombre] = self.motor.textura(im, mapas)
        if vieja is not None:
            vieja.destroy()

    def avanza(self, e):
        dt, c, f, er, k = e['dt'], e['clic'], e['fin'], e['error'], e['k']
        if e['modo'] == 'reposo':
            if self.z or self.pasos[0] >= 0 or self.vel:
                self.cero()
        elif c < .1 and self.z > 1:                                     # (se pulsa otra vez sin pasar por el reposo)
            self.cero()
        t = e['t'] % CICLO
        self.rx += (e['raton'][0] - self.rx) * min(1, dt * 3)
        self.ry += (e['raton'][1] - self.ry) * min(1, dt * 3)
        self.fas_g = (self.fas_g + dt * (.37 + .55 * e['encima'])) % 1.0
        marcha = 0.0 if er > 0 else 1.0
        self.fas_l = (self.fas_l + dt * (.13 + .20 * self.vel / 40) * (marcha if er < 0 else max(0.0, 1 - er * 2.5))) % 1.0
        if e['modo'] == 'trabaja' or er >= 0:
            d = max(c - .17, 0.0)
            pt = e['paso_t']
            crucero = 15 + 19 * _sua(pt / .12) * math.exp(-pt * 1.15)              # cada paso, un acelerón
            arranque = 30 * (d * d + .44 * d) / (d + .22) ** 2 * math.exp(-max(0, d - .9) * 2) + 26 * 14 * d * math.exp(-7 * d * d)
            quiere = 0.0 if er >= 0 else max(arranque, crucero * _sua((c - .5) / .5))
            self.vel += (quiere - self.vel) * min(1.0, dt * (7 if er >= 0 else 14 if c < 1.4 else 3.2))
            self.z += self.vel * dt
            if self.z >= VUELTA and er < 0:
                self.z -= VUELTA
                self.base = min(self.base + VUELTA, 1e5)
                self.ini, self.zb, self.zd = max(-1e5, self.ini - VUELTA), self.zb - VUELTA if self.zb < 9e5 else 1e6, self.zd - VUELTA if self.zd < 9e5 else 1e6
            if er < 0:
                for i in range(6):                                                  # cuánto lleva cada capa
                    if self.pasos[i] < 0 and (k > i or (k == i and e['paso'] > i)):
                        self.pasos[i], self.ola = 0.0, 0.0
                        if i == 1:
                            self.zb = self.z + 29
                        elif i == 3:
                            self.zd = self.z + 24
                    elif self.pasos[i] >= 0:
                        self.pasos[i] = min(99.0, self.pasos[i] + dt)
        elif f >= 0:
            if self.zf is None:
                self.zf = max(self.z + 13, self.ini + 46 if self.base < 1 else 0)
                self.est, self.est_f = 4 * math.ceil((self.est + .01) / 4), 0.0
                for i in range(6):
                    self.pasos[i] = max(self.pasos[i], .4)
            self.vel *= math.exp(-dt * 1.9)
            self.z += self.vel * dt * (1 - _sua(f / 1.2))
            self.pasos = [min(99.0, x + dt * 1.4) for x in self.pasos]
        if self.ola >= 0:
            self.ola = self.ola + dt if self.ola < 1.2 and er < 0 and f < 0 else -1.0
        self.dis += ((62 if k == 0 and f < 0 else 104) - self.dis) * min(1, dt * .8)
        en = lambda i: 1.0 if (e['modo'] == 'trabaja' and k == i and self.pasos[i] >= 0) else 0.0
        self.focos += ((1.0 if (self.pasos[4] >= 0 and (e['modo'] != 'error')) else 0.0) - self.focos) * min(1, dt * 4)
        self.arcos += (en(5) - self.arcos) * min(1, dt * (7 if en(5) else 9))
        self.brinco += (en(4) - self.brinco) * min(1, dt * 5)
        if self.est_f < 260:
            self.est_f += dt * 95
        elif en(3) and self.pasos[3] > 1.0 and self.est_f >= 200:                   # diseño: otra oleada, otro reparto de color
            self.est, self.est_f = self.est + 1, 0.0
        elif k > 3 and self.est % 2 and f < 0:                                      # (al salir del paso, un reparto con todos los colores)
            self.est, self.est_f = self.est + 1, 0.0
        return t

    def camara(self, e, t):
        """Posición, base (delante, derecha, arriba), distancia focal y giro."""
        c, f, er, z = e['clic'], e['fin'], e['error'], self.z
        q = 2 * math.pi / CICLO
        w = lambda x: round(x / q) * q
        ab = z + self.base                                                          # (sin dar la vuelta: solo cuenta la primera)
        pasa = _entre(-1, 12, ab) * (1 - _entre(30, 49, ab)) if c > 0 else 0.0
        vuela = _entre(34, 60, ab) if c > 0 else 0.0
        libre = 1 - max(pasa, vuela)
        va = math.sin(t * w(.62))
        sac = 0.0
        if er >= 0:                                                                 # frenazo: cabecea y se queda quieta
            sac = math.exp(-er * 4.5) * math.sin(er * 17)
            vuela_m = vuela * math.exp(-er * 3)
        else:
            vuela_m = vuela
        x = (.32 * math.sin(t * w(.7)) + 1.3 * self.rx * (.4 + .6 * e['encima'])) * libre + 5.05 * pasa + vuela * 1.0 * va
        y = _mez(2.75 + .16 * math.sin(t * w(1.1)) - .6 * self.ry * (.4 + .6 * e['encima']), 4.9, pasa) + vuela * (.55 + .45 * math.sin(t * w(.83)))
        atras = -3.8 * (1 - _entre(0, 20, ab)) - (1.5 * math.sin(math.pi * _lim(c / .24)) if 0 < c < .24 else 0)
        A = (x, y, z + atras)
        A_m = (x + .56 * vuela_m * math.cos(t * w(.62)), y + (.30 * (1 - _sua(c * 3)) if c > 0 else .30) + .1 * vuela - 1.7 * sac, A[2] + 20)
        giro = .050 * vuela * math.sin(t * w(.62) + .6) - .05 * pasa * math.sin(max(c, 0) * 5) * (1 - vuela)
        foc = 1.15 - (.30 * math.exp(-((c - .55) / .28) ** 2) if c > 0 else 0) - .08 * vuela
        self.k = 0.0
        if f > 0:
            self.k = _sua((f - .05) / 1.25)
            zf = self.zf
            B = (43.5, 19.6 + .4 * math.sin(t * w(.7)), zf + 1.3 * math.sin(t * w(.42)))
            B_m = (-15.9, 9.35, zf)
            M = (16.0, 31.0, z - 26)
            u = _lim(f / 1.40)
            s = _mez(u * u * 5, _bota((f - .05) / 1.35, .55), _sua(u / .42))
            A = tuple((1 - s) ** 2 * a + 2 * s * (1 - s) * m + s * s * b for a, m, b in zip(A, M, B))
            A_m = tuple(_mez(a, b, _sua(f)) for a, b in zip(A_m, B_m))
            giro = giro * (1 - self.k) + .22 * math.sin(math.pi * _lim((f - .05) / 1.1))
            foc = _mez(foc, 1.15, self.k)
        self.giro = giro
        F = _unit(tuple(b - a for a, b in zip(A, A_m)))
        X = _unit(_cruz(_unit((math.sin(giro) * F[2], math.cos(giro), -math.sin(giro) * F[0])), F))
        return A, F, X, _cruz(F, X), foc

    def envia(self, e):
        self.ahora = e['t']
        t = self.avanza(e)
        c, f, er = e['clic'], e['fin'], e['error']
        o, d, x, y, foc = self.camara(e, t)
        ab = self.z + self.base
        luz, noche = 1.0, 1.0
        if er >= 0:                                                                 # se va la luz: parpadea y se apaga; quedan las luces de freno
            luz = .10 + .90 * (1 - _sua(er / .7)) * (.35 + .65 * (math.sin(er * 61) > -.2))
            noche = _mez(1, .42, _sua(er / .9))
        arr = _entre(.16, .36, c) * (1 - _entre(.62, 1.15, c)) if c > 0 and er < 0 and f < 0 else 0.0
        vis = _lim(self.vel / 30) * (1 - _sua(f / .5))
        des = (.66 * arr + .26 * vis * _sua((c - .6) / .5)) if c > 0 and f < 0 else 0.0
        if 0 < f < .9:
            des = .45 * math.sin(math.pi * _lim((f - .05) / .8))
        self.manda(mO=o, mF=d, mX=x, mY=y, mT=t, mFoc=foc, mZ=self.z, mZC=self.z + (60 * (1 - math.exp(-f * 2.2)) if f > 0 else 0), mBase=ab if ab < CARTEL + 6 else 1e3 if c > 0 else 0.0,
                   mIni=self.ini if f < 0 else -1e5 if self.base > 1 else self.ini, mZb=self.zb, mZd=self.zd, mZf=self.zf or 0.0, mK=self.k, mSol=-math.pi / 2 * _sua(f) if f > 0 else 0.0,
                   mPant=_bota((f - .52) / .80, .75) if f > .52 else 0.0, mAg=(self.zf or 0) + _mez(-50, 0, 1 - (1 - _lim((f - .55) / 1.75)) ** 2.4) + (.5 * math.sin((f - 2.3) * .4) if f > 2.3 else 0),
                   mGolpe=math.exp(-c * 9) if c > 0 else 0.0, mVel=vis * _sua((c - .25) / .3) if c > 0 else 0.0, mDis=self.dis, mAr=arr, mEst=self.est, mEstF=self.est_f, mBri=self.brinco,
                   mBriF=((max(self.pasos[4], 0) / 1.15) % 1.0) * 74 - 6, mFocos=self.focos, mArcos=self.arcos, mLuz=luz, mRojo=_sua(er / .5) if er > 0 else 0.0, mFasL=self.fas_l, mFasG=self.fas_g,
                   mScan=((self.pasos[2] - .8) / 2.6 % 1.0) * 118 if e['modo'] == 'trabaja' and e['k'] == 2 and self.pasos[2] > .8 else -1.0,
                   mOla=self.ola, mFlash=.34 * math.exp(-((ab - CARTEL - 1) / 3.4) ** 2) if 0 < c < 3 and f < 0 else 0.0, mNoche=noche, mEnc=e['encima'] if c < 0 else 0.0, mVoz=e['voz'],
                   mCal=e['calidad'], mFinT=f if f > 0 else -1.0)
        self.manda(**{f'mPas__{i}': self.pasos[i] for i in range(6)})
        if f > 0 and self.sitios:
            esc = [0.0] * 4
            for i in range(len(self.sitios)):
                g = f - 1.15 - .16 * i
                esc[i] = _bota(g / .34, 2.4) * (1 + .055 * max(0, 1 - abs(((f - 2) % 4.2 - .24 * i) / .18)) * (f > 2)) if g > 0 else 0.0          # la voz recorre la frase
            self.manda(mPalE=tuple(esc))
        elif f <= 0:
            self.manda(mPalE=(0.0, 0.0, 0.0, 0.0))

    def pon_palabras(self, palabras):
        palabras = [str(x).strip()[:24] for x in palabras if str(x).strip()][:4] or ['✓']
        if palabras == self.palabras:
            return
        self.palabras = palabras
        im, razones = _atlas_palabras(palabras)
        self.cambia_textura('uTex2', im)
        self.sitios = repartir(razones, al_reves=_al_reves(palabras))
        self.manda(**{f'mPal__{i}': (.5 + s[0], .56 + s[1], s[2], s[3]) for i, s in enumerate(self.sitios)})


_v = _Vuelo()


# ------------------------------------------------------------------ el contrato con motor.py
def iniciar(motor):
    familias = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(go_vivo.recurso('clash.ttf'))))
    if familias:
        _f['n'] = familias[0]
    _v.__init__()
    _v.motor = motor
    from go_vivo.motor import Guion
    _v.envia(Guion().estado(0.0))


def texturas():
    im = QImage(8, 8, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    return {'uTex0': _atlas_formas(), 'uTex1': _pantalla_sin_foto(), 'uTex2': im}


def foto(motor, imagen):
    """El fotograma del usuario viste todas las fachadas y la pantalla gigante (None o vacío: vuelven las formas)."""
    if imagen is None or imagen.isNull():
        if _v.foto:
            _v.cambia_textura('uTex0', _atlas_formas())
            _v.cambia_textura('uTex1', _pantalla_sin_foto())
        _v.foto = False
        return
    v = _vertical(imagen)
    _v.cambia_textura('uTex0', _atlas_foto(v))
    _v.cambia_textura('uTex1', v)
    _v.foto = True


def reiniciar():
    _v.cero()
    if _v.motor is not None:
        from go_vivo.motor import Guion
        _v.motor.ctx.makeCurrent(_v.motor.sup)
        _v.envia(dict(Guion().estado(0.0), t=_v.ahora))                             # (en el mismo instante del ambiente: el primer cuadro del reposo ya cuadra)


def zona_go(W, H):
    return W / 2, 440.0, 400.0


def dibujar_gl(motor, e):
    """No dibuja nada propio: deja en el shader la cámara del cuadro siguiente."""
    if _v.foto and not e['hay_foto']:
        foto(motor, None)
    _v.pon_palabras(e['palabras'])
    _v.envia(e)


def _sprite(pct, k):
    """El número ya pintado (con su halo) a la escala de la pantalla: solo se rehace cuando cambia."""
    if _v.numero[:2] == (pct, k):
        return _v.numero[2]
    cam = QPainterPath()
    cam.addText(0, 0, _fuente(352, 660), str(pct))
    cam.addText(cam.boundingRect().right() + 16, -128, _fuente(150, 600), '%')
    b = cam.boundingRect()
    caja = QRectF(b.x() - 70, -330, b.width() + 140, 420)
    z = 18.0
    mini = QImage(int(caja.width() / z) + 1, int(caja.height() / z) + 1, QImage.Format.Format_ARGB32_Premultiplied)      # el halo: el número en miniatura, ampliado
    mini.fill(Qt.GlobalColor.transparent)
    m = _pintor(mini)
    m.scale(1 / z, 1 / z)
    m.translate(-caja.topLeft())
    m.setBrush(QColor(24, 4, 34, 185))
    m.setPen(QPen(QColor(24, 4, 34, 95), 34, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    m.drawPath(cam.translated(0, 8))
    m.end()
    im = QImage(int(caja.width() * k) + 1, int(caja.height() * k) + 1, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    m = _pintor(im)
    m.scale(k, k)
    m.translate(-caja.topLeft())
    m.drawImage(QRectF(caja.x(), caja.y(), mini.width() * z, mini.height() * z), mini)
    g = QLinearGradient(0, -250, 0, 0)
    g.setColorAt(0, QColor(255, 250, 240))
    g.setColorAt(1, QColor(255, 224, 186))
    m.fillPath(cam, QBrush(g))
    m.end()
    _v.numero = (pct, k, (im, caja, b.center().x()))
    return _v.numero[2]


def pintar(p, W, H, e):
    """El porcentaje, fijo a la cámara: nace dentro de la O y se inclina en contra del vuelo."""
    c, f, er = e['clic'], e['fin'], e['error']
    if c <= .22 or f >= .5:
        return
    ent, sal = _bota((c - .22) / .42, 1.6), _sua((f - .05) / .35)
    vuela = _sua((c - .9) / .8)
    u = e['paso'] - e['k']
    late = 1 + .07 * math.exp(-u * 7) * (e['k'] > 0) + (.10 * math.exp(-f * 6) if f > 0 else 0)
    im, caja, cx = _sprite(e['pct'], p.transform().m11())
    g = (.35 + .65 * ent) * late * (1 + .9 * sal * sal)
    p.save()
    p.translate(W / 2 - 300 * _v.giro * vuela * .5, 378 + 140 * (1 - _sua((c - .3) / .6)) - 60 * sal + (9 * math.sin(er * 40) * math.exp(-er * 6) if er > 0 else 0))
    p.rotate(math.degrees(-_v.giro * .8 * vuela))
    p.scale(g, g)
    p.setOpacity(_lim((c - .22) / .12) * (1 - sal) * (1 - .55 * _sua(er / .6) if er > 0 else 1))
    p.drawImage(QRectF(caja.x() - cx, caja.y() + 125, caja.width(), caja.height()), im)
    p.restore()
