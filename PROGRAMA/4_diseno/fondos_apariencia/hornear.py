# CineCaptions · By Cinema Productions
# 4_diseno/fondos_apariencia/hornear.py — v6.14: de los cuadros grandes (carpeta g/), las placas de 2_recursos/fondos_estilos/ap_*.jpg: la luz con tope para que las letras se lean.
from pathlib import Path
import numpy as np, os; from PIL import Image, ImageFilter
V = str(Path(__file__).resolve().parent) + '/'; D = str(Path(__file__).resolve().parents[2] / '2_recursos' / 'fondos_estilos') + '/'
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); ga = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)
hx = lambda h: lin(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
Y = np.array([.2126, .7152, .0722]); W, H = 1920, 1200
def abre(n, zoom=1.0, dx=0, dy=0, borroso=0):
    im = Image.open(V + 'g/' + n + '.png').convert('RGB'); w, h = W / zoom, H / zoom; x, y = (W - w) / 2 + dx, (H - h) / 2 + dy
    im = im.resize((W, H), Image.LANCZOS, box=(x, y, x + w, y + h))
    return lin(np.asarray(im.filter(ImageFilter.GaussianBlur(borroso)) if borroso else im).astype(float) / 255)
def banda(alto=.62, bajo=.135):                       # la luz que se deja en cada altura: poca arriba y abajo (ahí hay letras sueltas), mucha en medio (a los lados de las tarjetas)
    y = np.arange(H) / H; s = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1)); return (bajo + (alto - bajo) * s(.17, .36, y) * s(.90, .74, y))[:, None, None]
def tope(a, cap, ganancia=1.0, tinte=None, tine=.75):
    a = a * ganancia; L = (a @ Y); m = Image.fromarray((np.clip(L, 0, 1) ** .5 * 65535).astype(np.uint16)).convert('F').resize((W // 8, H // 8), Image.BOX)
    k = np.exp(-np.arange(-24, 25) ** 2 / (2 * 6.0 ** 2)); k /= k.sum(); g = (np.asarray(m) / 65535) ** 2
    for ax in (0, 1): g = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 24, mode='edge'), k, 'valid'), ax, g)
    Lb = np.asarray(Image.fromarray(g.astype(np.float32)).resize((W, H), Image.BICUBIC))[..., None]; cap = cap if np.ndim(cap) else np.full((H, 1, 1), cap)
    r = a * cap / (cap + np.maximum(Lb, 0)); L = L[..., None]
    if tinte is not None: tt = hx(tinte); tt = tt / (tt @ Y); w = np.clip((Lb / cap - .30) / 1.5, 0, 1) * tine; r = r * (1 - w) + (r @ Y)[..., None] * tt * w
    n = (r @ Y)[..., None]; d = np.maximum(cap * 1.12, 1e-3); return np.minimum(r * np.where(n > d * .7, (d * .7 + d * .3 * (1 - np.exp(-(n - d * .7) / (d * .3)))) / np.maximum(n, 1e-6), 1), 1)
def suelo(a, m): L = (a @ Y)[..., None]; return a + np.maximum(0, m - L)
def guarda(n, a, q=88):
    g = ga(np.clip(a, 0, 1)); g += (np.random.default_rng(3).random((H, W, 1)) - .5) * 1.6 / 255; Image.fromarray((np.clip(g, 0, 1) * 255 + .5).astype(np.uint8)).save(D + n + '.jpg', quality=q, subsampling=0, optimize=True, progressive=True)
    L = a @ Y; print(n, os.path.getsize(D + n + '.jpg') // 1024, 'KB  luz p1/p50/p99.5 %.3f %.3f %.3f' % tuple(np.percentile(L, (1, 50, 99.5))))
yy, xx = np.mgrid[0:H, 0:W]; ux, uy = (xx - W / 2) / H, (yy - H / 2) / H
def vin(a, k): return a * (1 - k * np.clip(np.hypot(ux * .8, uy) - .25, 0, 1) ** 1.0)[..., None]
import sys; Q = sys.argv[1:]
si = lambda n: not Q or n in Q
if si('agujero'): guarda('ap_agujero', tope(abre('02_0.6', 1.0, 0, 0), banda(.62), .72, '#F2A93C', .85))
if si('metal'):
    d = np.hypot(ux - .05, uy + .55); a = hx('#FF8650') + (hx('#EB5B2E') - hx('#FF8650')) * np.clip(d / .95, 0, 1)[..., None] ** .8
    for x, y, r, k in ((-.62, .30, .30, .20), (.66, .10, .34, .22), (.35, -.62, .28, .10), (-.30, .62, .30, .14)): a = a * (1 - k * np.exp(-((ux - x) ** 2 + (uy - y) ** 2) / (r * r)))[..., None]
    guarda('ap_metal', a)
if si('autopista'): guarda('ap_autopista', tope(abre('05_0.6', 1.12, 0, -40), banda(.55), .95, '#FF7A45', .4))
if si('cristal'): guarda('ap_cristal', tope(abre('06_o', 1.0), banda(.62), 1.0))
if 'cristal_claro' in Q: a = abre('06_x', 1.0); guarda('ap_cristal', suelo(a * 1.02, .55))      # el estudio blanco (con go_vivo/cristal.CLARO_ESTUDIO)
if si('astrolabio'): guarda('ap_astrolabio', tope(abre('07_0.6', 1.12), banda(.50), .9))
if si('garganta'):
    a = abre('08_0.6', 1.0); L = (a @ Y)[..., None]; guarda('ap_garganta', tope(a * hx('#F2C3B0') * 1.2, banda(.19, .14), .60, '#E0664C', .85))
if si('helice'): guarda('ap_helice', tope(abre('09_v', 1.0, 0, 0, .8), banda(.46), .78, '#EBC277', .45))
if si('enjambre'):
    az = np.random.default_rng(5); a = np.zeros((H, W, 3)); base = hx('#0C0603'); a += base; a += hx('#4A1C08') * np.exp(-((uy - .62) / .30) ** 2 - (ux / 1.0) ** 2)[..., None] * .8
    def cometa(p0, p1, p2, p3, n, ancho, col0, col1, luz):
        t = az.random(n) ** 1.35; s = np.stack(p0)[None] * (1 - t[:, None]) ** 3 + 3 * np.stack(p1)[None] * (t * (1 - t) ** 2)[:, None] + 3 * np.stack(p2)[None] * (t * t * (1 - t))[:, None] + np.stack(p3)[None] * t[:, None] ** 3
        ruido = az.normal(size=(n, 2)) * (ancho * (.12 + t ** 1.3))[:, None]; s = s + ruido
        X, Yp = s[:, 0] * H + W / 2, s[:, 1] * H + H / 2; b = luz * (1 - t) ** .8 * az.random(n) ** 2; c = hx(col0) * (1 - t)[:, None] + hx(col1) * t[:, None]
        for r, peso in ((0, 1.0), (1, .16)):
            for ox in range(-r, r + 1):
                for oy in range(-r, r + 1):
                    if max(abs(ox), abs(oy)) != r: continue
                    x, y = (X + ox).astype(int), (Yp + oy).astype(int); m = (x >= 0) & (x < W) & (y >= 0) & (y < H); np.add.at(a, (y[m], x[m]), c[m] * (b[m] * peso)[:, None])
        # su reflejo en el suelo
    cometa((-.16, .02), (-.40, .10), (-.62, .10), (-1.05, -.16), 60000, .050, '#FFB04A', '#C2480C', .50)
    cometa((.24, .06), (.44, .16), (.70, .02), (1.00, -.40), 60000, .048, '#FFB04A', '#C2480C', .50)
    cometa((-.66, .43), (-.40, .35), (-.05, .52), (.55, .46), 30000, .034, '#FF9A3D', '#8A3008', .32)
    cometa((.62, -.41), (.34, -.50), (-.1, -.40), (-.62, -.45), 30000, .034, '#FF9A3D', '#8A3008', .30)
    cometa((-.05, -.30), (-.25, -.34), (-.45, -.24), (-.86, -.36), 16000, .030, '#FF9A3D', '#8A3008', .22)
    cometa((.80, .36), (.60, .30), (.42, .40), (.10, .33), 14000, .026, '#FF9A3D', '#8A3008', .20)
    hal = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26))).astype(float) / 255; guarda('ap_enjambre', tope(a + hal * .40, banda(.8, .2), 1.35))
