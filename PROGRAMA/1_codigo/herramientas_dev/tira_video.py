# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/tira_video.py — una TIRA de cuadros de un vídeo con su segundo escrito, para revisar ritmo y transiciones sin abrirlo.
"""   $PY 1_codigo/herramientas_dev/tira_video.py <video> <salida.jpg> [segundos o a:b:paso …] [--columnas 14] [--ancho 140] [--raros]
Sin segundos: 32 cuadros repartidos. `3.4:5.2:0.1` = cada décima de 3,4 a 5,2 (así se miran las transiciones).
--raros: además avisa de los cuadros sueltos que no casan con el anterior ni con el siguiente (un recorte pisado, un parpadeo)."""
import argparse
import math
import pathlib


def segundos(pedidos, dur):
    if not pedidos:
        return [dur * i / 31 for i in range(32)]
    out = []
    for p in pedidos:
        if ':' in p:
            a, b, paso = (float(x) for x in p.split(':'))
            out += [a + i * paso for i in range(int((b - a) / paso + 1.001))]
        else:
            out.append(float(p))
    return out


def raros(mini, limite=2.0):
    """Los cuadros que se parecen el doble menos a sus dos vecinos que los vecinos entre sí (un golpe con temblor de cámara llega a 1,6)."""
    import numpy as np
    dif = lambda a, b: float(np.abs(a - b).mean())
    return [i for i in range(1, len(mini) - 1) if (dif(mini[i - 1], mini[i]) + dif(mini[i], mini[i + 1])) / 2 > limite * max(0.6, dif(mini[i - 1], mini[i + 1]))]


def main():
    import av
    import numpy as np
    from PIL import Image, ImageDraw
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('video')
    a.add_argument('salida')
    a.add_argument('segundos', nargs='*')
    a.add_argument('--columnas', type=int, default=0)
    a.add_argument('--ancho', type=int, default=0)
    a.add_argument('--raros', action='store_true')
    o = a.parse_args()
    if pathlib.Path(__file__).resolve().parent.parent.parent in pathlib.Path(o.salida).resolve().parents:
        raise SystemExit('la salida, fuera del proyecto')
    with av.open(o.video) as c:
        s = c.streams.video[0]
        fps = float(s.average_rate or 30)
        dur = float(c.duration or 0) / 1e6 or s.frames / fps
        pide = sorted({round(t * fps) for t in segundos(o.segundos, max(0.0, dur - 1.5 / fps))})
        col, w = o.columnas or (8 if len(pide) <= 32 else 14), o.ancho or (240 if len(pide) <= 32 else 140)
        cuadros, mini = {}, []
        for i, f in enumerate(c.decode(s)):
            if i in pide:
                cuadros[i] = f.to_image()
            if o.raros:
                mini.append(np.asarray(f.reformat(96, 170, 'rgb24').to_ndarray(), np.float32))
            elif i >= pide[-1]:
                break
    if not cuadros:
        raise SystemExit('ese vídeo no llega a esos segundos')
    h = round(w * next(iter(cuadros.values())).height / next(iter(cuadros.values())).width)
    hoja = Image.new('RGB', (col * (w + 4) - 4, math.ceil(len(cuadros) / col) * (h + 4) - 4), (40, 40, 40))
    d = ImageDraw.Draw(hoja)
    for j, k in enumerate(sorted(cuadros)):
        x, y = j % col * (w + 4), j // col * (h + 4)
        hoja.paste(cuadros[k].resize((w, h), Image.LANCZOS), (x, y))
        d.rectangle((x, y, x + 34, y + 12), fill=(0, 0, 0))
        d.text((x + 2, y), f'{k / fps:.2f}', fill=(255, 255, 0))
    hoja.save(o.salida, quality=90)
    print(o.salida, f'{len(cuadros)} cuadros de {dur:.2f} s')
    if o.raros:
        r = raros(mini)
        print('cuadros raros:', ', '.join(f'{i / fps:.2f} s' for i in r[:20]) or 'ninguno')


if __name__ == '__main__':
    main()
