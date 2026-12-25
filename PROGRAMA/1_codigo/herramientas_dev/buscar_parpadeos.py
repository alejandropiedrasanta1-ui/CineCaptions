# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/buscar_parpadeos.py — ¿hay algún cuadro suelto equivocado? Recorre un vídeo (o una carpeta de cuadros numerados) y avisa de los que no se
# parecen ni al de antes ni al de después cuando esos dos sí se parecen entre sí: un parpadeo de un cuadro que a velocidad normal no se ve pero se nota. Solo lee.
"""   $PY 1_codigo/herramientas_dev/buscar_parpadeos.py <vídeo o carpeta> …      (sale con 1 si encuentra alguno)"""
import glob
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image

ANCHO, ALTO = 68, 120


def cuadros(ruta):
    if pathlib.Path(ruta).is_dir():
        fs = sorted(f for e in ('jpg', 'jpeg', 'png', 'webp') for f in glob.glob(f'{ruta}/*.{e}'))
        return np.stack([np.asarray(Image.open(f).convert('RGB').resize((ANCHO, ALTO)), np.float32) for f in fs])
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(ruta), '-vf', f'scale={ANCHO}:{ALTO}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, ALTO, ANCHO, 3).astype(np.float32)


def raros(x):
    def dif(a, b):
        return np.abs(a - b).mean((1, 2, 3))
    antes, despues, vecinos = dif(x[1:-1], x[:-2]), dif(x[1:-1], x[2:]), dif(x[2:], x[:-2])
    return [i + 1 for i in range(len(antes)) if min(antes[i], despues[i]) > 4 and vecinos[i] < .6 * min(antes[i], despues[i])]


if __name__ == '__main__':
    mal = 0
    for ruta in sys.argv[1:] or sys.exit(__doc__):
        x = cuadros(ruta)
        r = raros(x)
        mal += bool(r)
        print(pathlib.Path(ruta).name, len(x), 'cuadros ·', f'SUELTOS: {r}' if r else 'ninguno suelto')
    sys.exit(1 if mal else 0)
