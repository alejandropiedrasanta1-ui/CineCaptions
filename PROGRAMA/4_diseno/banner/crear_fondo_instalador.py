# CineCaptions · By Cinema Productions
# 4_diseno/banner/crear_fondo_instalador.py — dibuja 3_compilar/fondo_instalador.jpg, la escena del instalador.
"""Dibuja 3_compilar/fondo_instalador.jpg (1760x908): la escena del instalador «Editorial».

2026-12-01. El usuario eligió, entre diez propuestas, la 08 («algo elegante y moderno»,
como su instalador de Tráiler automático) y luego la variante G: «más premium, sin ser
tan IA» y «que se vean caras». Negro cálido y, a la derecha, TRES RETRATOS en tiras
verticales (como fotogramas), a color y con la cara bien visible. Los retratos son
tres de los fondos del programa (2_recursos/fondos_estilos): son verticales, por eso
van en tiras y no a todo lo ancho (ampliados, la cara ocupaba la ventana entera).

Aquí va TODO lo que no cambia: el fondo, el grano, las tiras, su sombra y su filete.
El instalador (Instalador.cs, clase Escena) solo la estira y escribe encima: el título
a la izquierda y, abajo, el estado, el % y la regla de los pasos.

Se dibuja al doble (la escena mide 880x454 en la ventana) para que a 150 % y 200 %
de escala de Windows no se vea estirada.
    python crear_fondo_instalador.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
FONDOS = RAIZ / '2_recursos' / 'fondos_estilos'
SALIDA = RAIZ / '3_compilar' / 'fondo_instalador.jpg'
ESC = 2
W, H = 880 * ESC, 454 * ESC
NEGRO = (7, 7, 7)                      # Tema.FondoEscena del instalador
MARFIL = (239, 232, 218)
TIRA = (124, 296)                      # ancho y alto de cada tira, en px de la ventana
# (foto, recorte en la foto de 576x1024 con la cara en el tercio de arriba, x e y de la tira en la escena)
TIRAS = [
    ('fondo_07.jpg', (130, 78, 460, 866), 470, 18),
    ('fondo_06.jpg', (120, 38, 450, 826), 606, 40),      # la del centro baja un poco: ritmo, no una rejilla
    ('fondo_10.jpg', (120, 78, 450, 866), 742, 18),
]


def crear():
    lienzo = Image.new('RGB', (W, H), NEGRO)
    # la sombra de las tiras (casi no se ve sobre el negro: solo las despega del fondo)
    sombra = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(sombra)
    for _, _, x, y in TIRAS:
        d.rectangle([x * ESC, (y + 18) * ESC, (x + TIRA[0]) * ESC, (y + 18 + TIRA[1]) * ESC], fill=150)
    sombra = sombra.filter(ImageFilter.GaussianBlur(20 * ESC))
    lienzo = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), lienzo, sombra)
    for nombre, caja, x, y in TIRAS:
        foto = Image.open(FONDOS / nombre).convert('RGB').crop(caja).resize((TIRA[0] * ESC, TIRA[1] * ESC), Image.LANCZOS)
        foto = ImageEnhance.Color(foto).enhance(0.86)             # un punto menos de color: más cine, menos anuncio
        foto = ImageEnhance.Contrast(foto).enhance(1.04)
        lienzo.paste(foto, (x * ESC, y * ESC))
    # el filete de 1 px por dentro de cada tira, y el grano de película por encima de todo
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for _, _, x, y in TIRAS:
        d.rectangle([x * ESC, y * ESC, (x + TIRA[0]) * ESC - 1, (y + TIRA[1]) * ESC - 1], outline=MARFIL + (36,), width=ESC)
    lienzo = Image.alpha_composite(lienzo.convert('RGBA'), capa).convert('RGB')
    grano = np.random.default_rng(7).normal(0.0, 1.6, (H, W, 1))
    a = np.asarray(lienzo, dtype=np.float32) + grano
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(SALIDA, quality=92, optimize=True)
    print('escena del instalador ->', SALIDA, f'({W}x{H})')


if __name__ == '__main__':
    crear()
