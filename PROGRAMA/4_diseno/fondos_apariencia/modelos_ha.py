# fondos tranquilos para el Escenario: el mismo mundo, fuera de foco y más oscuro por el centro-bordes
from PIL import Image, ImageFilter, ImageDraw, ImageChops
import math, random, os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '2_recursos', ''); os.makedirs(R+'pieles',exist_ok=True)
W,H=1920,1200
def vineta(im, k0, k1, cx=.5, cy=.45):
    m=Image.new('L',(96,60)); 
    for y in range(60):
        for x in range(96):
            d=min(1,math.hypot((x/95-cx)*1.25,(y/59-cy)*1.0)/.72); m.putpixel((x,y),int(255*(k0+(k1-k0)*d*d*(3-2*d))))
    m=m.resize((W,H),Image.BICUBIC); return ImageChops.multiply(im,Image.merge('RGB',(m,m,m)))
# helice: la película muy desenfocada, como el fondo de un plano con poca profundidad, y bokeh cálido
im=Image.open(R+'fondos_estilos/ap_helice.jpg').convert('RGB').resize((W,H))
b=im.filter(ImageFilter.GaussianBlur(60))
amb=Image.new('RGB',(96,60))
for y in range(60):
    for x in range(96):
        d=min(1,math.hypot((x/95-.5)*1.25,(y/59-.46))/.80); k=(1-d)**1.5; amb.putpixel((x,y),tuple(int(p+(q-p)*k) for p,q in zip((13,7,4),(148,80,26))))
b=Image.blend(ImageChops.multiply(b,Image.new('RGB',(W,H),(255,190,120))),amb.resize((W,H),Image.BICUBIC),.68)
random.seed(5); luz=Image.new('RGB',(W,H)); 
for i in range(26):
    r=random.choice((16,24,34,52,70)); x,y=random.random()*W,random.random()*H; c=random.choice(((255,180,90),(255,214,130),(255,140,60))); a=random.uniform(.05,.16)
    if abs(x-W/2)<330: continue
    t=Image.new('RGB',(W,H)); d=ImageDraw.Draw(t); d.ellipse((x-r,y-r,x+r,y+r),fill=tuple(int(v*a) for v in c)); d.ellipse((x-r+3,y-r+3,x+r-3,y+r-3),fill=tuple(int(v*a*.72) for v in c)); luz=ImageChops.add(luz,t)
b=ImageChops.add(b,luz.filter(ImageFilter.GaussianBlur(1.6)))
g=Image.effect_noise((W,H),4).convert('L'); b=ImageChops.add(b,Image.merge('RGB',(g,g,g)),1,-128)
b.save('helice_fondo.jpg',quality=84)
# astrolabio: noche profunda, resplandor verde del esmalte detrás del objeto, estrellas y dos esferas apenas grabadas
im=Image.open(R+'fondos_estilos/ap_astrolabio.jpg').convert('RGB').resize((W,H))
b=im.filter(ImageFilter.GaussianBlur(90)); b=Image.blend(b,Image.new('RGB',(W,H),(4,20,17)),.55); b=vineta(b,1.0,.45)
K=2; t=Image.new('RGB',(W*K,H*K)); d=ImageDraw.Draw(t); cx,cy=W*K/2,H*K*.47
def aro(r,c,w=2): d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=c,width=w)
for r0,r1,n,c in ((620,664,180,(58,44,24)),(880,944,240,(44,34,20)),(1180,1200,72,(30,24,15))):
    aro(r0*K,c,3); aro(r1*K,c,3)
    for i in range(n):
        a=math.tau*i/n; q=r0+(r1-r0)*(.45 if i%5 else .0); d.line((cx+q*K*math.cos(a),cy+q*K*math.sin(a),cx+r1*K*math.cos(a),cy+r1*K*math.sin(a)),fill=c,width=2 if i%5 else 4)
random.seed(11)
for i in range(420):
    x,y,s=random.random()*W*K,random.random()*H*K,random.random()**4; r=.8+3.0*s; c=random.choice(((190,255,232),(255,236,196),(210,240,255))); k=.22+.75*s
    d.ellipse((x-r,y-r,x+r,y+r),fill=tuple(int(v*k) for v in c))
b=ImageChops.add(b,t.resize((W,H),Image.LANCZOS)); g=Image.effect_noise((W,H),4).convert('L'); b=ImageChops.add(b,Image.merge('RGB',(g,g,g)),1,-128)
b.save('astrolabio_vivo_fondo.jpg',quality=84)
for n in ('helice','astrolabio_vivo'): print(n, os.path.getsize(R+'pieles/%s_fondo.jpg'%n)//1024,'KB')
