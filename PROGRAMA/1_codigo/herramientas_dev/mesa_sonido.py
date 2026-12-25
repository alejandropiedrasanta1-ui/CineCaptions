# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/mesa_sonido.py — MESA DE SONIDO para vídeos hechos a mano o de muestra: instrumentos sintetizados (loza, piedra, latón, madera, vidrio, piano
# de fieltro, cuerda, colchón, barridos de aire), voz limpia, música que se agacha sola, −14 LUFS con tope de pico, y cada efecto suelto en su segundo. No necesita sonidos
# de nadie: solo numpy y ffmpeg. La usa sonido_estilos_8_9.py; `mezcla(…, carpeta=…)` deja Voz, Musica, Ambiente y Efectos/ de modo que, sumados, dan la mezcla.
"""   import mesa_sonido as S; m = S.Mesa(segundos); m.grupo('Libro'); m.pon('fx', S.loza(84, .2), 1.5); m.pon('musica', S.colchon((45, 57, 61, 64), 5), 0)
      S.mezcla(m, S.voz_limpia(S.voz(video, cortes, segundos)), 'mezcla.wav', carpeta='4 Sonido')        cortes = [(de, a, pausa), …] en segundos del AUDIO"""
import json
import os
import pathlib
import subprocess

import numpy as np

BIB = (pathlib.Path(__file__).resolve().parents[2] / '2_recursos' / 'biblioteca_sonido' / '01_SFX').as_posix() + '/'
SR=48000
rng=np.random.default_rng(9)
def lee(p,ch=2):
    b=subprocess.run(['ffmpeg','-v','error','-i',p,'-vn','-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout; return np.frombuffer(b,np.float32).reshape(-1,ch).copy()
def filtra(x,lo=0,hi=1e9,p=2):                            # paso banda por FFT, faldas suaves
    n=len(x); X=np.fft.rfft(x,axis=0); f=np.fft.rfftfreq(n,1/SR)[:,None]; g=1/(1+(f/hi)**(2*p)); 
    if lo>0: g=g*(1-1/(1+(f/lo)**(2*p)))
    return np.fft.irfft(X*g,n,axis=0).astype(np.float32)
def pan(m,p=0): a=(p+1)*np.pi/4; return np.stack([m*np.cos(a),m*np.sin(a)],1).astype(np.float32)*1.2
def t_(d): return np.arange(int(d*SR))/SR
def modal(f0,modos,d=1.6,golpe=.35,p=0,g=1.):              # cuerpo que suena al golpearlo: modos (razón, nivel, caída en s)
    t=t_(d); y=np.zeros(len(t))
    for r,a,c in modos: y+=a*np.sin(2*np.pi*f0*r*t+rng.uniform(0,.6))*np.exp(-t/c)
    n=filtra(rng.normal(0,1,(len(t),1)),900,7000)[:,0]*np.exp(-t/.004)*golpe; y=(y+n)*np.minimum(1,t/.0006); return pan(y/np.abs(y).max()*g,p)
PORC=[(1,1,.30),(2.76,.55,.16),(5.40,.34,.09),(8.93,.16,.05)]; CUENCO=[(1,1,1.5),(2.71,.42,.8),(5.15,.20,.4),(8.4,.07,.2)]; LATON=[(1,1,.9),(2.01,.5,.7),(3.1,.42,.5),(4.7,.26,.35),(6.9,.14,.2)]; MAD=[(1,1,.07),(2.4,.5,.04),(4.1,.25,.025)]
def nota(m): return 440*2**((m-69)/12)
def loza(m=84,g=.5,p=0): return modal(nota(m),PORC,1.0,.5,p,g)
def losa(m=46,g=.8,p=0):                                   # piedra pesada que asienta
    t=t_(1.2); y=np.sin(2*np.pi*np.cumsum(nota(m)*(1+.9*np.exp(-t/.02)))/SR)*np.exp(-t/.16); r=filtra(rng.normal(0,1,(len(t),1)),70,900)[:,0]*np.exp(-t/.06)*2.2; y=y+r; return pan(y/np.abs(y).max()*g,p)+modal(nota(m+26),PORC,1.2,.3,p,g*.22)
def soplo(d=.9,cima=.5,lo=400,hi=6000,g=.3,a=-.6,b=.6):     # barrido de luz: aire que cruza de un lado a otro
    n=int(d*SR); t=np.arange(n)/n; x=rng.normal(0,1,(n,1)); y=filtra(x,lo,hi,1)[:,0]*np.exp(-((t-cima)/.2)**2); br=filtra(x,5000,14000)[:,0]*np.exp(-((t-cima)/.13)**2)*.7; y=y+br; y/=np.abs(y).max(); q=(a+(b-a)*t+1)*np.pi/4; return (np.stack([y*np.cos(q),y*np.sin(q)],1)*g).astype(np.float32)
def colchon(notas,d,g=.1,ata=1.2,cae=1.6,brillo=900):      # acorde tendido, cálido
    t=t_(d); y=np.zeros((len(t),2))
    for m in notas:
        for k in range(3):
            f=nota(m)*(1+(k-1)*.0022); ph=rng.uniform(0,6.28); w=2*np.pi*f*t+ph+.5*np.sin(2*np.pi*(.11+.05*k)*t+k); v=np.sin(w)+.28*np.sin(2*w)+.10*np.sin(3*w); y+=np.stack([v*(1-.35*(k-1)),v*(1+.35*(k-1))],1)
    y=filtra(y.astype(np.float32),60,brillo,1); e=np.minimum(1,t/ata)*np.minimum(1,(d-t)/cae); return (y/np.abs(y).max()*e[:,None]*g).astype(np.float32)
def fieltro(m,g=.2,d=2.6,p=0):                             # piano de fieltro
    t=t_(d); f=nota(m); y=sum(a*np.sin(2*np.pi*f*k*(1+.0004*k*k)*t)*np.exp(-t*(1.1+.75*k)) for k,a in ((1,1),(2,.42),(3,.16),(4,.07),(5,.03))); y=y*np.minimum(1,t/.006)+filtra(rng.normal(0,1,(len(t),1)),200,1400)[:,0]*np.exp(-t/.02)*.25; return pan(y/np.abs(y).max()*g,p)
def sala(x,seg=1.6,g=.22,lo=250,hi=5200):
    n=int(seg*SR); t=np.arange(n)/SR; ir=filtra(rng.normal(0,1,(n,2)).astype(np.float32),lo,hi,1)*np.exp(-t*6.9/seg)[:,None]; ir[:int(.012*SR)]=0; ir/=np.sqrt((ir**2).sum(0)); N=len(x)+n; F=lambda z:np.fft.rfft(z,N,axis=0); return (np.fft.irfft(F(x)*F(ir),N,axis=0)[:len(x)]*g).astype(np.float32)
class Mesa:                                                 # pistas 'musica', 'ambiente' y los efectos por grupos con nombre (cada grupo sale suelto en su segundo)
    def __init__(s,d): s.n=int(d*SR); s.p={}; s.g=[]; s.nom='Efecto'
    def grupo(s,nombre): s.nom=nombre; s.g.append([nombre,np.zeros((s.n,2),np.float32),s.n,0])
    def pon(s,pista,x,t,golpe=0.):
        i=int(round((t-golpe)*SR)); a=max(0,-i); b=min(len(x),s.n-i)
        if b<=a: return
        if pista=='fx': g=s.g[-1]; g[1][i+a:i+b]+=x[a:b]; g[2]=min(g[2],i+a); g[3]=max(g[3],i+b)
        else: s.p.setdefault(pista,np.zeros((s.n,2),np.float32))[i+a:i+b]+=x[a:b]
def voz(video,cortes,d):                                         # los mismos cortes que los planos, con fundidos de 12 ms; segundos del AUDIO
    v=lee(str(video),1)[:,0]; out=np.zeros(int(d*SR),np.float32); t=0
    for de,a,pausa in cortes:
        x=v[int(de*SR):int(a*SR)].copy(); k=int(.012*SR); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); i=int(round(t*SR)); out[i:i+len(x)]+=x[:len(out)-i]; t+=a-de+pausa
    return out
def voz_limpia(v):                                         # calle: fuera graves, un poco de presencia, compresor suave
    x=filtra(v[:,None],85,15000,2)[:,0]; N=2048; H=512; w=np.hanning(N); n=1+(len(x)-N)//H; X=np.stack([np.fft.rfft(x[i*H:i*H+N]*w) for i in range(n)]); m=np.abs(X); r=np.quantile(m[m.sum(1)>1e-3],.12,axis=0)*1.7; g=np.clip(1-(r/np.maximum(m,1e-9))**1.4,.22,1); g=(g+np.roll(g,1,0)+np.roll(g,-1,0))/3; y=np.zeros(len(x)); z=np.zeros(len(x))
    for i in range(n): y[i*H:i*H+N]+=np.fft.irfft(X[i]*g[i])*w; z[i*H:i*H+N]+=w*w
    y=y/np.maximum(z,1e-3); y=y+.35*filtra(y.astype(np.float32)[:,None],2600,7000,1)[:,0]; e=envol(y,.01,.12); th=.13; c=np.where(e>th,(e/th)**(-.45),1); y=y*c; return (y/np.quantile(np.abs(y),.999)*.62).astype(np.float32)
def envol(x,ata,cae):
    H=240; q=np.sqrt(np.maximum(1e-12,np.add.reduceat(x**2,np.arange(0,len(x),H))/H)); o=np.zeros(len(q)); e=0; a=np.exp(-H/SR/ata); c=np.exp(-H/SR/cae)
    for i,v in enumerate(q): k=a if v>e else c; e=k*e+(1-k)*v; o[i]=e
    return np.interp(np.arange(len(x)),np.arange(len(q))*H+H/2,o)
def guarda(x,ruta):                                        # 48 kHz, 24 bits
    os.makedirs(os.path.dirname(ruta),exist_ok=True); r=subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s24le',ruta],input=x.astype(np.float32).tobytes(),capture_output=True); assert r.returncode==0,r.stderr.decode()[-400:]
def sonoridad(x):
    e=subprocess.run(['ffmpeg','-hide_banner','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','ebur128=peak=true','-f','null','-'],input=x.astype(np.float32).tobytes(),capture_output=True).stderr.decode(); c=e[e.rindex('Integrated'):]; return float(c.split('I:')[1].split('LUFS')[0]),float(c.split('Peak:')[1].split('dBFS')[0])
def mezcla(mesa,v,salida,carpeta=None,agacha=.42,lufs=-14.):
    """Todo lineal: la suma de las piezas sueltas (voz, efectos, ambiente, música) ES la mezcla; al final, un tope que solo toca algún pico."""
    e=np.clip(envol(v,.02,.28)/.05,0,1); V=np.stack([v,v],1); V=V+sala(V,1.0,.035); cero=np.zeros((mesa.n,2),np.float32)
    mu=mesa.p.get('musica',cero)*(1-agacha*e)[:,None]; mu=mu+sala(mu,2.0,.20); am=mesa.p.get('ambiente',cero); k=int(.012*SR); borde=np.ones(mesa.n); borde[-k:]=np.linspace(1,0,k)
    fx=[(n,q,i) for n,q,i,_ in mesa.g if np.abs(q).max()>1e-5]; fx=[(n,q*(1-.22*e)[:,None],i) for n,q,i in fx]; fx=[(n,((q+sala(q,2.0,.20))*borde[:,None]).astype(np.float32),i) for n,q,i in fx]; mu=(mu*borde[:,None]).astype(np.float32); am=(am*borde[:,None]).astype(np.float32); V=(V*borde[:,None]).astype(np.float32)
    x=V+mu+am+sum((q for _,q,_ in fx),cero); I,_=sonoridad(x); g=10**((lufs-I)/20); y=x*g; tope=10**(-1.6/20); ev=np.abs(y).max(1); N=int(.004*SR); m=np.lib.stride_tricks.sliding_window_view(np.pad(ev,(N,N)),2*N+1)[::1].max(1); red=np.minimum(1,tope/np.maximum(m,1e-6)); h=np.hanning(2*N+1); h/=h.sum(); red=np.convolve(np.pad(red,(N,N),mode='edge'),h,'valid'); y=(y*red[:,None]).astype(np.float32); guarda(y,salida); I2,P=sonoridad(y); mono=np.repeat(y.mean(1,keepdims=True),2,1); print('LUFS',I2,'pico',P,'pico mono',sonoridad(mono)[1],'tope quitó como mucho',round(20*np.log10(red.min()),1),'dB', 'efectos',len(fx),os.path.basename(salida))
    if carpeta:
        L=[]
        guarda(V*g,carpeta+'/Voz.wav'); guarda(mu*g,carpeta+'/Musica.wav'); guarda(am*g,carpeta+'/Ambiente.wav')
        for j,(n,q,i) in enumerate(fx,1):
            z=np.where(np.abs(q).max(1)>2e-5)[0]; a=max(0,int(z[0])-48); b=min(mesa.n,int(z[-1])+480); f=f'Efectos/{j:02d} {n}.wav'; guarda(q[a:b]*g,carpeta+'/'+f); L.append({'archivo':'4 Sonido/'+f,'nombre':f'{j:02d} {n}','ini':round(a/SR,4),'fin':round(b/SR,4)})
        json.dump(L,open(os.path.dirname(salida)+'/efectos.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
def aire(d,g=.004,lo=80,hi=900,grillos=0.):                 # el aire del sitio (y, al atardecer, unos grillos muy lejos)
    n=int(d*SR); t=np.arange(n)/SR; y=filtra(rng.normal(0,1,(n,2)).astype(np.float32),lo,hi,1); y=y/np.sqrt((y**2).mean())*g*(1+.25*np.sin(2*np.pi*.13*t))[:,None]
    if grillos:
        for f,r,p in ((4150,2.3,-.6),(4480,1.9,.7),(3890,2.7,.1)): c=np.sin(2*np.pi*f*t)*(np.maximum(0,np.sin(2*np.pi*31*t))**2)*(np.maximum(0,np.sin(2*np.pi*r*t+f))**6); y+=pan(c,p)*grillos
    return y.astype(np.float32)
# ——— los instrumentos del Estilo 8: cuerda de nailon, madera, chasquido, fuga de luz, zumbido de filamento y roce ———
def cuerda(n,g=.2,d=2.4,p=0,br=.5):                         # Karplus-Strong: cuerda de nailon
    f=nota(n); N=int(SR/f); b=filtra(rng.uniform(-1,1,(N,1)).astype(np.float32),0,1800+4000*br,1)[:,0]; L=int(d*SR); y=np.zeros(L+N+1,np.float32); y[:N]=b; k=.4985
    for i in range(N,L,N): s=y[i-N:i]; q=np.empty(N,np.float32); q[0]=y[i-N-1] if i>N else 0; q[1:]=s[:-1]; e=min(N,L-i); y[i:i+e]=(k*(s+q))[:e]
    y=y[:L]*np.minimum(1,np.arange(L)/60)*np.minimum(1,(L-np.arange(L))/2000); return pan(y/np.abs(y).max()*g,p)
def madera(g=.4,f=165,p=0): return modal(f,MAD,.5,.5,p,g)
def clic(g=.2,p=0,f=2600): return modal(f,[(1,1,.012),(1.7,.6,.008),(3.1,.4,.004)],.12,.8,p,g)
def fuga(g=.24,a=-1): # fuga de luz: llamarada de aire cálido con aleteo de película
    x=soplo(1.3,.5,140,2600,g,-.6*a,.6*a); n=len(x); t=np.arange(n)/SR; return (x*(.75+.25*np.sign(np.sin(2*np.pi*24*t)))[:,None]).astype(np.float32)
def zumbido(d,g=.05): t=t_(d); y=sum(a*np.sin(2*np.pi*60*k*t+k) for k,a in ((2,1),(4,.5),(6,.35),(10,.2))); return pan(y/np.abs(y).max()*g*np.minimum(1,t/.05)*np.minimum(1,(d-t)/.2))
def roce(d,g=.1,lo=1500,hi=6000,ola=7): t=t_(d); y=filtra(rng.normal(0,1,(len(t),1)),lo,hi)[:,0]*(.6+.4*np.sin(2*np.pi*ola*t))*np.minimum(1,t/.08)*np.minimum(1,(d-t)/.15); return pan(y/np.abs(y).max()*g)
