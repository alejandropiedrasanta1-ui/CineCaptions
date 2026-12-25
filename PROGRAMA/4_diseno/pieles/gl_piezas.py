# gl_piezas.py : saca de los shaders del GO el objeto de cada pedestal, sin letras y sin fondo (dos pasadas: sobre negro y sobre blanco → transparencia)
import os,sys,re,types
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(AQUI,'..','..','1_codigo'))
from PySide6.QtWidgets import QApplication; q=QApplication([])
from PySide6.QtGui import QImage; from PySide6.QtCore import Qt
import numpy as np
from go_vivo import motor as M
T=os.environ.get('CINECAPTIONS_TRABAJO') or os.path.join(AQUI,'trabajo',''); os.makedirs(T,exist_ok=True)     # (acaba en /)
def corre(frag,n,brillo=0.,umbral=1.,nombre='x',grano=0.):
    m=types.SimpleNamespace(NOMBRE=nombre,FRAG=frag,BRILLO=brillo,UMBRAL=umbral,VINETA=0.,GRANO=grano)
    mo=M.Motor(m,n,n); g=M.Guion(('x',)); e=g.estado(100.); e['calidad']=1.0; im=mo.cuadro(e).copy(); mo.cerrar(); return im
def arr(im): im=im.convertToFormat(QImage.Format.Format_RGB32); return np.frombuffer(im.constBits(),np.uint8).reshape(im.height(),im.width(),4)[...,:3].astype(np.float32)/255
def funcion(src,firma):
    i=src.index(firma); j=src.index('{',i); k=0
    for x in range(j,len(src)):
        k+=(src[x]=='{')-(src[x]=='}')
        if k==0: return src[i:x+1]
quien=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 1200; S=2
if quien in('metal','gota'):
    from go_vivo import metal as g
    src=g.FRAG; ent=funcion(src,'vec3 entorno(vec3 d)').replace('return c*mix(1.,.34,gErr);','return c;')
    base='\n'.join((funcion(src,'float ez('),funcion(src,'vec3 inv('),funcion(src,'vec3 pared('),re.search(r'float luz\([^\n]*\n',src).group(0) if re.search(r'float luz\([^\n]*\n',src) else '',ent))
    FR=base+r'''
float toro(vec3 p){
 float a=atan(p.y,p.x);
 float R=1.0+.012*sin(a*3.+.6)+.009*sin(a*5.+2.1);
 float r=.168+.028*sin(a*2.+1.0)+.016*sin(a*3.-1.2)+.010*sin(a*7.+.4);                       // el cordón engorda y adelgaza: metal que fluye
 return length(vec2(length(p.xy)-R,p.z))-r; }
float map(vec3 p){
 float d=toro(p);
 float l=length(p.xy); vec2 w=vec2(l,abs(p.z)); float lente=(length(vec2(l/1.02,(p.z-.04)/.07))-1.)*.07;
 d=smin(d,lente,.07);
 // tres gotas que se sueltan del aro, con su cuello
 d=smin(d,length(p-vec3(cos(-.62)*1.245,sin(-.62)*1.245,.0))-.085,.115);
 d=smin(d,length(p-vec3(cos(2.46)*1.232,sin(2.46)*1.232,.0))-.064,.090);
 d=min(d,length(p-vec3(cos(-.40)*1.330,sin(-.40)*1.330,.0))-.040);
 d=min(d,length(p-vec3(cos(2.70)*1.300,sin(2.70)*1.300,.0))-.028);
 return d; }
vec3 nor(vec3 p){ vec2 h=vec2(.0012,0.); return normalize(vec3(map(p+h.xyy)-map(p-h.xyy),map(p+h.yxy)-map(p-h.yxy),map(p+h.yyx)-map(p-h.yyx))); }
float mar(vec3 o,vec3 d,float t,float tm){ for(int i=0;i<220;i++){ float s=map(o+d*t); if(s<.0006) return t; t+=s*.6; if(t>tm) break; } return -1.; }
vec3 escena(vec2 uv){
 vec2 w=uv*2.*1.315; vec3 ro=vec3(w*.86,-6.),rd=normalize(vec3(w*.14/1.,6.)); vec3 col=FONDO; 
 float t=mar(ro,rd,4.,8.); if(t<0.) return col;
 vec3 p=ro+rd*t,n=nor(p),r=reflect(rd,n); float a=mar(p+n*.012,r,.03,2.2); vec3 e;
 if(a>0.){ vec3 q=p+n*.012+r*a,m=nor(q); e=entorno(reflect(r,m))*.82; } else e=entorno(r);
 if(toro(p)<.012) e+=vec3(1.,.93,.86)*3.0*smoothstep(.93,.985,-r.z)*smoothstep(-1.,.3,p.y+p.x*-.3)+vec3(1.,.55,.30)*.5*smoothstep(.80,.93,-r.z);      // un flash de aro: la línea clara que corre por el lomo del tubo
 float nv=max(-dot(n,rd),0.); float oc=1.; for(int i=0;i<2;i++){ float h=i==0?.10:.03; oc*=clamp(map(p+n*h)/h,0.,1.)*(.6-.1*float(i))+.4+.1*float(i); }
 float fr=.80+.20*pow(1.-nv,4.); vec3 film=pal(nv*1.15+p.y*.35-p.x*.2+.12*sin(p.x*5.),vec3(.5),vec3(.5),vec3(1.),vec3(0.,.33,.62));
 vec3 m=e*fr*mix(vec3(.97,.98,1.),vec3(.55)+.95*film,.30*smoothstep(1.,.35,nv)); m+=film*film*vec3(1.,.42,.62)*.13*smoothstep(1.,.45,nv); return m*mix(1.,oc,.7); }'''
    if quien=='gota':
        i=FR.index('float map(vec3 p){'); j=FR.index('vec3 nor(vec3 p)')
        FR=FR[:i]+'float map(vec3 p){ float a=atan(p.y,p.x); vec3 q=p/vec3(1.+.02*sin(a*2.+.5)+.012*sin(a*3.+1.),1.+.02*sin(a*2.+.5)+.012*sin(a*3.+1.),.62); return (length(q)-1.)*.60; }\n'+FR[j:]
        FR=FR.replace('if(toro(p)<.012)','if(false)').replace('1.315','1.06')
    ims=[arr(corre(FR.replace('FONDO',f),N*S)) for f in ('vec3(0.)','vec3(9.)')]
elif quien=='cristal':
    from go_vivo import cristal as g
    src=g.FRAG; u=re.search(r'\nuniform float mT,.*?\n',src).group(0)
    con='\nconst float mT=0.,mEsc=1.,mM=0.,mE=1.,mZ=9.,mBar=0.,mGO=0.,mEnc=.9,mHaz=0.,mCab=0.,mVoz=0.,mTrab=0.,mVid=0.,mZoom=1.,mFl=0.,mBrasa=0.,mLuz=1.25,mCal=1.,mTodas=0.,mGiro=0.,mBarre=9.,mAncho=1.; const vec3 mA=vec3(0.),mC=vec3(0.); const vec3 mTr[6]=vec3[6](vec3(0.),vec3(0.),vec3(0.),vec3(0.),vec3(0.),vec3(0.)); const vec4 mRa[6]=vec4[6](vec4(0.),vec4(0.),vec4(0.),vec4(0.),vec4(0.),vec4(0.));\n'
    pl=', '.join('vec4(%.5f,%.5f,%.5f,%.5f)'%(a,b,c,d) for a,b,c,d in g._A)
    s=src.replace(u,con); s=re.sub(r'uniform vec4 mPl\[\d+\];','const vec4 mPl[%d]=vec4[%d](%s);'%(len(g._A),len(g._A),pl),s)
    i=s.index('vec3 gema(vec3 o'); fin=s.index('// la mesa: un rayo'); cab=s[:s.index('vec3 fondo(vec2 uv)')]; med=s[s.index('vec3 plato('):fin]
    i1=med.index('vec4 dentro('); i2=med.index('vec3 gema('); med=med[:i1]+med[i2:]
    giro=float(sys.argv[3]) if len(sys.argv)>3 else .22; alza=float(sys.argv[4]) if len(sys.argv)>4 else -.10
    FR=cab+'\nvec4 dentro(vec2 a,float b){return vec4(0.);}\n'+med+'''
vec3 escena(vec2 uv){ float a=%f,b=%f,g=%f; mat3 X=mat3(1.,0.,0.,0.,cos(b),sin(b),0.,-sin(b),cos(b)),Y=mat3(cos(a),0.,-sin(a),0.,1.,0.,sin(a),0.,cos(a)),Z=mat3(cos(g),sin(g),0.,-sin(g),cos(g),0.,0.,0.,1.); gR=X*Y*Z;
 vec3 d=normalize(vec3(uv*ZOOM,-9.)),o=vec3(0.,0.,9.); vec3 c=FONDO; float t; vec3 n; vec3 ol=transpose(gR)*o,dl=transpose(gR)*d;
 if(entra(ol,dl,t,n)) c=gema(ol,dl,t,n,uv); return c; }'''%(giro,alza,float(sys.argv[5]) if len(sys.argv)>5 else .1)
    FR=FR.replace('ZOOM',sys.argv[6] if len(sys.argv)>6 else '2.35')
    open(T+'frag_cristal.txt','w',encoding='utf-8').write(FR)
    ims=[arr(corre(FR.replace('FONDO',f),N*S)) for f in ('vec3(0.)','vec3(9.)')]
if quien in('metal','gota','cristal'):
    k=lambda a:a.reshape(N,S,N,S,3).mean((1,3))
    neg,bla=map(k,ims); al=np.clip(1-(bla-neg).mean(-1)/max(.01,float(bla[2,2].mean())),0,1); al[al>.985]=1
    np.save(T+'%s_neg.npy'%quien,neg.astype(np.float16)); np.save(T+'%s_al.npy'%quien,al.astype(np.float16))
    for n,f in (('claro',(.24,.41,.96)),('oscuro',(.10,.11,.11))):
        o=neg+(1-al)[...,None]*np.array(f); b=np.dstack([(np.clip(o,0,1)*255).astype(np.uint8),np.full((N,N),255,np.uint8)]).copy(); QImage(b.data,N,N,N*4,QImage.Format.Format_RGB32).save(T+'gl_%s_%s.png'%(quien,n))
    print('hecho',al.min(),al.max(),(al>.5).mean())
elif quien=='fondo':
    from go_vivo import agujero as g
    l=g.LEJOS.replace(g.COMUN,''); FR=g.COMUN[:g.COMUN.index('uniform float uFase')]+'float nubes(vec3 p){return fbm3(p);}\n'+funcion(l,'vec3 cielo(vec3 d)')+'''
vec3 escena(vec2 uv){ vec2 q=uv; float r=length(q)+1e-3; q*=1.-.035/(r*r+.10); vec3 c=cielo(normalize(vec3(q*1.15,1.)))*.85; float a=atan(uv.y*1.5+uv.x*.18,uv.x)+r*2.2;
 float v=fbm3(vec3(r*6.,cos(a)*1.3,sin(a)*1.3)); c+=vec3(.30,.105,.025)*pow(v,2.2)*smoothstep(1.15,.25,r)*smoothstep(.02,.45,r)*(.35+.65*smoothstep(.6,-.8,uv.x))*.55; return c+vec3(.006,.0035,.002); }'''
    m=types.SimpleNamespace(NOMBRE='f',FRAG=FR,BRILLO=.35,UMBRAL=.9,VINETA=.25,GRANO=.01); mo=M.Motor(m,1920,1200); e=M.Guion(('x',)).estado(100.); e['calidad']=1.0; im=mo.cuadro(e).copy(); im.save(T+'agujero_fondo.png'); print('fondo')
else:
    from go_vivo import agujero as g
    c=g.COMUN; i=c.index('uniform float uFase'); j=c.index('\n',i)
    inc=sys.argv[3] if len(sys.argv)>3 else '.32'; zoom=sys.argv[4] if len(sys.argv)>4 else '1.0'
    c=c[:i]+'const float uFase=1.1,uGrado=.52,uLuz=%s,uPulso=0.,uGolpe=9.,uOnda=0.,uInc=%s,uRol=.0,uPasos=420.,uCae=0.,uZo=1.,uQ=1.; const vec2 uMedio=vec2(0.);'%((sys.argv[6] if len(sys.argv)>6 else '.62'),inc)+c[j:]
    l=g.LEJOS.replace(g.COMUN,''); l=l[:l.index('// lo que deja la supernova')]
    l=l.replace(funcion(l,'vec3 cielo(vec3 d)'),'vec3 cielo(vec3 d){return vec3(0.);}')
    FR=c+l+'\nvec3 escena(vec2 uv){ return agujero(uv*%s); }'%zoom
    im=corre(FR,N*S,.28,1.2,grano=.004); a=arr(im).reshape(N,S,N,S,3).mean((1,3)); a*=1
    yy,xx=np.mgrid[0:N,0:N]; rr=np.hypot(xx-N/2+.5,yy-N/2+.5)/(N/2); f=np.clip((1.0-rr)/.30,0,1); a*=(f*f*(3-2*f))[...,None]
    np.save(T+'agujero%s_neg.npy'%(sys.argv[5] if len(sys.argv)>5 else ''),a.astype(np.float16)); b=np.dstack([(a*255).astype(np.uint8),np.full((N,N),255,np.uint8)]).copy(); QImage(b.data,N,N,N*4,QImage.Format.Format_RGB32).save(T+'gl_agujero%s.png'%(sys.argv[5] if len(sys.argv)>5 else '')); print('hecho')
os._exit(0)
