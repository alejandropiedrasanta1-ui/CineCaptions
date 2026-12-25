# CineCaptions · By Cinema Productions
# 4_diseno/fondos_apariencia/tranquilos.py — v6.14 («Escenario»): los fondos de las páginas, tranquilos; el lujo va en el pedestal.
"""
De antes/ap_*.jpg (las placas que hizo hornear.py) saca las de 2_recursos/fondos_estilos: el mismo mundo, fuera de foco y más oscuro, sin el objeto del GO en medio (competía con
el pedestal, que ES ese objeto). Hélice y Astrolabio: la receta es de quien dibujó sus pieles. Uso:  python tranquilos.py [nombre…]
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
SALE = AQUI.parents[1] / '2_recursos' / 'fondos_estilos'
W, H = 1920, 1200
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)


def antes(n):
    return Image.open(AQUI / 'antes' / f'ap_{n}.jpg').convert('RGB').resize((W, H))


def borroso(im, r):
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)


def lejos(cx=0.5, cy=0.47, rx=0.62, ry=0.62):
    """0 en el centro, 1 en los bordes, suave."""
    d = np.clip(np.hypot((X / W - cx) / rx, (Y / H - cy) / ry), 0, 1)
    return (d * d * (3 - 2 * d))[..., None]


def guardar(n, a, grano=4):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    g = Image.effect_noise((W, H), grano).convert('L')              # (el grano evita las bandas en los degradados oscuros)
    ImageChops.add(im, Image.merge('RGB', (g, g, g)), 1, -128).save(SALE / f'ap_{n}.jpg', quality=86)


def puntos(n, semilla, colores, tam=(0.8, 3.0), fuerza=0.55, k=2):
    random.seed(semilla)
    t = Image.new('RGB', (W * k, H * k))
    d = ImageDraw.Draw(t)
    for _ in range(n):
        x, y, s = random.random() * W * k, random.random() * H * k, random.random() ** 4
        r, c, a = tam[0] + (tam[1] - tam[0]) * s, random.choice(colores), 0.18 + fuerza * s
        d.ellipse((x - r, y - r, x + r, y + r), fill=tuple(int(v * a) for v in c))
    return np.asarray(t.resize((W, H), Image.LANCZOS)).astype(np.float32)


def agujero():
    im = antes('agujero')
    a = borroso(im, 105) * 0.60 + np.asarray(im).astype(np.float32) * 0.055
    a = a * np.array([1.12, 0.86, 0.62]) * (1.0 - 0.72 * lejos(rx=0.78, ry=0.80))
    guardar('agujero', a + np.array([7, 4, 3]) + puntos(260, 3, ((255, 226, 190), (255, 200, 140), (220, 230, 255))))


def cristal():
    c = 1.0 - lejos(0.5, 0.40, 0.75, 0.9)
    a = np.array([15, 15, 17]) + c * np.array([33, 32, 33])
    haz = Image.new('L', (W, H))
    d = ImageDraw.Draw(haz)
    for x, an, f in ((120, 330, 26), (820, 520, 20), (1560, 210, 24)):
        d.polygon([(x, 0), (x + an, 0), (x + an + 520, H), (x + 520, H)], fill=f)
    a = a + np.asarray(haz.filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32)[..., None] * np.array([0.55, 0.55, 0.60])
    random.seed(9)                                                 # los destellos del prisma, lejos del centro
    for _ in range(9):
        x, y = random.random() * W, random.random() * H
        if abs(x - W / 2) < 420:
            continue
        g = math.radians(random.choice((-28, -24, 62)))
        u, v = (X - x) * math.cos(g) + (Y - y) * math.sin(g), -(X - x) * math.sin(g) + (Y - y) * math.cos(g)
        e = np.exp(-(u / random.uniform(50, 110)) ** 2)
        for j, rgb in enumerate(((255, 70, 60), (255, 190, 60), (80, 255, 150), (70, 150, 255), (190, 90, 255))):
            a = a + (e * np.exp(-((v - (j - 2) * 11) / 9.0) ** 2))[..., None] * np.array(rgb) * 0.30
    guardar('cristal', a)


def enjambre():
    im = antes('enjambre')
    a = borroso(im, 26) * 0.62 + np.asarray(im).astype(np.float32) * 0.14
    guardar('enjambre', a * (0.72 + 0.28 * lejos()) + puntos(620, 5, ((255, 190, 90), (255, 150, 50), (255, 220, 150)), (0.7, 2.4), 0.5))


def autopista():
    im = antes('autopista')
    a = borroso(im, 7) * 0.62 + np.asarray(im).astype(np.float32) * 0.16
    sol = np.exp(-(((X / W - 0.5) / 0.20) ** 2 + ((Y / H - 0.545) / 0.13) ** 2))[..., None]              # (el sol es el pedestal: aquí, solo su resplandor)
    guardar('autopista', a * (1.0 - 0.62 * sol) + sol * np.array([112, 40, 34]))


def garganta():
    im = antes('garganta')
    a = borroso(im, 9) * 0.60 + np.asarray(im).astype(np.float32) * 0.10
    centro = 1.0 - lejos(0.5, 0.47, 0.30, 0.40)
    guardar('garganta', a * (1.0 - 0.34 * centro) * (1.0 - 0.25 * lejos(rx=0.85, ry=0.95)))


def helice():
    b = borroso(antes('helice'), 60) * np.array([255, 190, 120]) / 255.0
    k = (1.0 - np.clip(np.hypot((X / W - 0.5) * 1.25, Y / H - 0.46) / 0.80, 0, 1))[..., None] ** 1.5
    b = b * 0.32 + (np.array([13, 7, 4]) + k * np.array([135, 73, 22])) * 0.68
    random.seed(5)
    luz = np.zeros((H, W, 3), np.float32)
    for _ in range(26):
        r, x, y = random.choice((16, 24, 34, 52, 70)), random.random() * W, random.random() * H
        c, a = random.choice(((255, 180, 90), (255, 214, 130), (255, 140, 60))), random.uniform(0.05, 0.16)
        if abs(x - W / 2) >= 330:
            luz += (np.hypot(X - x, Y - y) < r)[..., None] * np.array(c) * a
    guardar('helice', b + borroso(Image.fromarray(np.clip(luz, 0, 255).astype(np.uint8)), 1.6))


def modelo(n):
    """La que dejó hecha quien dibujó la piel (modelos/), con su mismo nombre."""
    Image.open(AQUI / 'modelos' / f'{n}_fondo.jpg').convert('RGB').save(SALE / f'ap_{n}.jpg', quality=88)


if __name__ == '__main__':
    for n in sys.argv[1:] or ('agujero', 'cristal', 'enjambre', 'autopista', 'garganta', 'helice', 'astrolabio'):
        m = AQUI / 'modelos' / f'{n}_fondo.jpg'
        modelo(n) if m.is_file() else globals()[n]()
        print(n, (SALE / f'ap_{n}.jpg').stat().st_size // 1024, 'KB')
