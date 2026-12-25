# CineCaptions · By Cinema Productions
# 4_diseno/fondos_apariencia/sprites.py — v6.14: las letras infladas de «Fábrica de palabras» (PNG con alfa), a partir de las mallas de 2_recursos/go_vivo.
from pathlib import Path
import sys, numpy as np; from PIL import Image, ImageFilter
R = str(Path(__file__).resolve().parents[2]) + '/'; OUT = str(Path(__file__).resolve().parent) + '/sp/'
import os; os.makedirs(OUT, exist_ok=True); sys.path.insert(0, R + '1_codigo')
hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) ** 2.2
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def guardar(n, rgb, a, esc=.5):
    im = np.dstack([np.clip(rgb, 0, 1) ** (1 / 2.2), np.clip(a, 0, 1)]); im[..., :3] *= im[..., 3:]                       # premultiplicado al reducir
    im = Image.fromarray((im * 255 + .5).astype(np.uint8), 'RGBA'); w, h = int(im.width * esc), int(im.height * esc)
    pr = np.asarray(im.resize((w, h), Image.BOX)).astype(float); al = np.maximum(pr[..., 3:], 1e-3); pr[..., :3] = np.clip(pr[..., :3] * 255 / al, 0, 255)
    Image.fromarray(pr.astype(np.uint8), 'RGBA').save(OUT + n + '.png', optimize=True); print(n, w, h, os.path.getsize(OUT + n + '.png') // 1024, 'KB')
# ---------------------------------------------------------------- cromo
def ambiente(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    c = hx('#E9582B') * (0.55 + .5 * ss(-.9, .8, y))[..., None]
    c = c + (hx('#FF4F7E') * 1.1 - c) * (ss(.30, .85, -y) * .85)[..., None]                    # rosa abajo
    osc = ss(.10, .62, z); c = c + (hx('#1A0507') - c) * (osc * .97)[..., None]                  # el estudio a oscuras detrás de la cámara
    caja = ss(.30, .36, y) * ss(.80, .74, y) * ss(.62, .56, np.abs(x + .12)); c = c + 2.6 * caja[..., None] * np.array([1, .97, .94])
    lado = ss(.80, .86, -x) * ss(.5, .4, np.abs(y - .05)); c = c + 1.6 * lado[..., None] * np.array([1, .95, .9])
    tira = ss(.70, .74, x) * ss(.86, .82, x) * ss(.42, .36, np.abs(y + .1)); c = c + 1.1 * tira[..., None] * np.array([1, .9, .92])
    return c
def cromo(n, bolas, N=620, k=.30, ext=1.35):
    v = (np.arange(N) + .5) / N * 2 - 1; X, Y = np.meshgrid(v * ext, -v * ext); Z = np.full_like(X, 2.2); viva = np.ones_like(X, bool)
    def dist(X, Y, Z):
        D = None
        for bx, by, bz, r in bolas:
            q = np.sqrt((X - bx) ** 2 + (Y - by) ** 2 + (Z - bz) ** 2) - r
            if D is None: D = q
            else: h = np.maximum(k - np.abs(D - q), 0) / k; D = np.minimum(D, q) - h * h * k * .25
        return D
    minimo = np.full_like(X, 9.)
    for _ in range(90): D = dist(X, Y, Z); minimo = np.minimum(minimo, D); Z = np.where(D > .0008, Z - D * .9, Z)
    toca = (dist(X, Y, Z) < .01); e = .002
    nx, ny, nz = dist(X + e, Y, Z) - dist(X - e, Y, Z), dist(X, Y + e, Z) - dist(X, Y - e, Z), dist(X, Y, Z + e) - dist(X, Y, Z - e)
    L = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-9; nn = np.dstack([nx / L, ny / L, nz / L]); nzv = nn[..., 2]
    r = 2 * nzv[..., None] * nn - np.array([0, 0, 1.]); c = ambiente(r); fr = (1 - np.clip(nzv, 0, 1)) ** 4
    c = c * (1 - fr[..., None] * .5) + fr[..., None] * hx('#FFB08A') * .8
    a = np.where(toca, 1., np.clip(1 - minimo / (2 * ext / N * 1.2), 0, 1)); guardar(n, c / (1 + c * .18), a)
if 'cromo' in sys.argv or len(sys.argv) == 1:
    cromo('ap_metal_1', [(0, 0, 0, 1.0)]); cromo('ap_metal_2', [(-.28, .22, 0, .82), (.62, -.55, .1, .46)], ext=1.25); cromo('ap_metal_3', [(-.55, -.1, 0, .55), (.12, .12, .1, .62), (.80, .32, 0, .34)], ext=1.3, k=.45)
# ---------------------------------------------------------------- letras infladas
def letra(n, ch, c1, c2=None, dibujo=0, giro=(0, 0), N=560):
    from go_vivo import mallas as M
    v = M.desempaquetar(R + '2_recursos/go_vivo/letras3d.npz')[ch].astype(float); P, Q = v[:, :3], v[:, 3:6]
    ay, ax = np.radians(giro[0]), np.radians(giro[1]); Ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]]); Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    Pm, T = P.copy(), Rx @ Ry; P, Q = P @ T.T, Q @ T.T; mi, ma = P.min(0), P.max(0); e = (N * .92) / max(ma[0] - mi[0], ma[1] - mi[1]); W, H = int((ma[0] - mi[0]) * e + N * .08), int((ma[1] - mi[1]) * e + N * .08)
    sx, sy = (P[:, 0] - (mi[0] + ma[0]) / 2) * e + W / 2, -(P[:, 1] - (mi[1] + ma[1]) / 2) * e + H / 2
    zb = np.full((H, W), -9.); nb = np.zeros((H, W, 3)); pb = np.zeros((H, W, 3))
    for i in range(0, len(P), 3):
        x, y = sx[i:i + 3], sy[i:i + 3]; x0, x1, y0, y1 = int(max(0, np.floor(x.min()))), int(min(W - 1, np.ceil(x.max()))), int(max(0, np.floor(y.min()))), int(min(H - 1, np.ceil(y.max())))
        if x1 < x0 or y1 < y0: continue
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); a = ((y[1] - y[2]) * (X - x[2]) + (x[2] - x[1]) * (Y - y[2])) / d; b = ((y[2] - y[0]) * (X - x[2]) + (x[0] - x[2]) * (Y - y[2])) / d; g = 1 - a - b
        m = (a >= -.001) & (b >= -.001) & (g >= -.001)
        if not m.any(): continue
        z = a * P[i, 2] + b * P[i + 1, 2] + g * P[i + 2, 2]; m &= z > zb[y0:y1 + 1, x0:x1 + 1]
        if not m.any(): continue
        zb[y0:y1 + 1, x0:x1 + 1][m] = z[m]; w3 = np.dstack([a, b, g]); nb[y0:y1 + 1, x0:x1 + 1][m] = (w3 @ Q[i:i + 3])[m]; pb[y0:y1 + 1, x0:x1 + 1][m] = (w3 @ Pm[i:i + 3])[m]
    A = (zb > -8).astype(float); nn = nb / (np.linalg.norm(nb, axis=2, keepdims=True) + 1e-9)
    c = np.ones((H, W, 3)) * hx(c1)
    if dibujo == 1: c = np.where((np.sin((pb[..., 0] * .8 + pb[..., 1]) * 34) > 0)[..., None], hx(c1), hx(c2))
    if dibujo == 2: q = pb[..., :2] * 9.; q[..., 0] += .5 * (np.floor(q[..., 1]) % 2); f = q - np.floor(q) - .5; c = np.where((np.hypot(f[..., 0], f[..., 1]) < .30)[..., None], hx(c2), hx(c1))
    L1 = np.array([-.42, .72, .55]); L1 /= np.linalg.norm(L1); dif = np.clip(nn @ L1, 0, 1); cielo = .5 + .5 * nn[..., 1]; h = L1 + np.array([0, 0, 1.]); h /= np.linalg.norm(h); es = np.clip(nn @ h, 0, 1) ** 70
    bor = (1 - np.clip(nn[..., 2], 0, 1)) ** 3
    col = c * (.34 + .50 * dif + .30 * cielo)[..., None] + .55 * es[..., None] + bor[..., None] * c * .35
    guardar(n, col, A)
if 'letras' in sys.argv or len(sys.argv) == 1:
    letra('ap_fabrica_1', 'L', '#F0452B', giro=(-16, 8)); letra('ap_fabrica_2', 'I', '#FFFFFF', '#3B4BE8', 1, giro=(14, 6)); letra('ap_fabrica_3', 'S', '#FF5CA0', '#FFE9F2', 2, giro=(-12, 10))
    letra('ap_fabrica_4', 'T', '#12B08A', giro=(16, 8)); letra('ap_fabrica_5', 'O', '#FFFFFF', giro=(-14, 10)); letra('ap_fabrica_6', '%', '#FFD21F', giro=(14, 6)) if True else 0
