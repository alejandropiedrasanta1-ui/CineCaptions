import numpy as np, os, sys
from PIL import Image, ImageFilter
AQUI=os.path.dirname(os.path.abspath(__file__)); T=os.environ.get('CINECAPTIONS_TRABAJO') or os.path.join(AQUI,'trabajo','')     # (lo que deja gl_piezas.py; acaba en /)
D=os.path.join(AQUI,'..','..','2_recursos','pieles','')
def sale(n,rgb,a,q=84,tam=(640,1080)):
    a=np.maximum(np.clip(a,0,1),rgb.max(-1)); f=rgb/np.maximum(a,.004)[...,None]; f[a<.004]=0
    for w in range(6):                                     # (fuera de la pieza, el color de al lado: que el borde del jpg no se ensucie)
        g=np.stack([borra(f[...,i]*(a>=.004),6) for i in range(3)],-1)/np.maximum(borra((a>=.004).astype(np.float32),6),.01)[...,None]; f=np.where((a<.02)[...,None],g,f); break
    for i,t in enumerate(tam):
        def z(x): im=Image.fromarray((np.clip(x,0,1)*255+.5).astype(np.uint8)); return im if im.width==t else im.resize((t,t),Image.LANCZOS)
        z(f).save(D+'%s_%d.jpg'%(n,i+1),quality=q,subsampling=0 if t<900 else 1,optimize=True); z(a).save(D+'%s_%d_a.jpg'%(n,i+1),quality=88,optimize=True)
def borra(a,r): return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255
def bajo(rgb,a,dx,dy,r,f,col):
    s=np.roll(borra(a,r),(dy,dx),(0,1))*f; s[:dy+1]=0; N=len(a); bo=np.minimum(np.arange(N),np.arange(N)[::-1])/(N*.075); bo=np.clip(bo,0,1); bo=bo*bo*(3-2*bo); s=s*bo[None]*bo[:,None]; m=(1-a)*s; return rgb+m[...,None]*np.array(col,np.float32), a+m
for n in sys.argv[1:]:
    if n=='metal_aro': r,a=np.load(T+'metal_neg.npy').astype(np.float32)[...,::-1],np.load(T+'metal_al.npy').astype(np.float32); r,a=bajo(r,a,10,34,30,.50,(.30,.06,.015)); sale(n,r,a)
    if n=='metal_gota': r,a=np.load(T+'gota_neg.npy').astype(np.float32)[...,::-1],np.load(T+'gota_al.npy').astype(np.float32); sale(n,r,a,86,(480,))
    if n=='cristal_gema': r,a=np.load(T+'cristal_neg.npy').astype(np.float32)[...,::-1],np.load(T+'cristal_al.npy').astype(np.float32); r,a=bajo(r,a,0,26,34,.65,(.02,.018,.018)); sale(n,r,a)
    if n in('agujero_disco','agujero_mini'):
        r=np.load(T+('agujero_neg.npy' if n=='agujero_disco' else 'agujero_mini_neg.npy')).astype(np.float32)[...,::-1]; N=len(r); yy,xx=np.mgrid[0:N,0:N]; d=np.hypot((xx-N/2)/(N*.40),(yy-N/2)/(N*.40)); m=np.clip((1.12-d)/.5,0,1); m=m*m*(3-2*m)*.92; sale(n,r,m,84,(640,1080) if n[-1]=='o' and n!='agujero_mini' else (480,))
