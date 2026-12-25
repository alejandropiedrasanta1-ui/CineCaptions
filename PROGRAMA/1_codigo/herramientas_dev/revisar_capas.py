# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/revisar_capas.py — ¿está bien una entrega POR CAPAS? Comprueba lo que dice capas.json (cada clip con sus cuadros, su tamaño y su
# transparencia; cada sonido con su formato y su duración; nada de más) y que las capas V2…V7 sumadas dan el vídeo final. Solo lee.
"""   $PY 1_codigo/herramientas_dev/revisar_capas.py <carpeta con capas.json> [--video final.mp4] [--cuadros 8]      (sale con 1 si algo falla)"""
import argparse
import json
import os
import pathlib
import sys
import wave

TOPE = 4.0                      # diferencia media (sobre 255) entre la suma de las capas y el MP4: el grano y el H.264 dejan 2–2,8; si falta una capa, bastante más


def _cuadro(ruta, n, alfa):
    import av
    import numpy as np
    with av.open(str(ruta)) as c:
        for i, f in enumerate(c.decode(video=0)):
            if i == n:
                if f.format.components[0].bits == 8:                              # (un vídeo de 8 bits pasado a 16 pierde casi un nivel)
                    return f.to_ndarray(format='rgba' if alfa else 'rgb24').astype(np.float32)
                return f.to_ndarray(format='rgba64le' if alfa else 'rgb48le').astype(np.float32) / 257
    return None


def revisar(carpeta, video=None, cuadros=8):
    """{'clips', 'sonidos', 'fallos': [...], 'sobran': [...], 'suma': [(segundo, diferencia), …]}"""
    import av
    import numpy as np
    raiz = pathlib.Path(carpeta)
    j = json.loads((raiz / 'capas.json').read_text(encoding='utf-8'))
    fps, mal, de = int(j.get('fps') or 30), [], lambda x: pathlib.Path(x['archivo']) if os.path.isabs(x['archivo']) else raiz / x['archivo']
    capas, formas = [x for x in j['video'] if x['pista'] != 'V1'], set()
    for x in capas:
        n = round((x['fin'] - x['ini']) * fps)
        try:
            with av.open(str(de(x))) as c:
                v = c.streams.video[0]
                hay, forma, pix = v.frames or sum(1 for p in c.demux(v) if p.size), (v.codec_context.width, v.codec_context.height), v.codec_context.pix_fmt or ''
        except Exception as e:
            mal.append(f"{x['archivo']}: {str(e)[:80]}")
            continue
        formas.add(forma)
        if hay != n:
            mal.append(f"{x['archivo']}: {hay} cuadros y son {n}")
        if bool(x.get('alfa')) != pix.startswith('yuva'):
            mal.append(f"{x['archivo']}: transparencia {'de más' if pix.startswith('yuva') else 'que falta'} ({pix})")
    if len(formas) > 1:
        mal.append(f'capas de tamaños distintos: {sorted(formas)}')
    for x in j.get('audio') or []:
        try:
            with wave.open(str(de(x))) as w:
                if w.getframerate() != 48000 or abs(w.getnframes() / w.getframerate() - (x['fin'] - x['ini'])) > 0.02:
                    mal.append(f"{x['archivo']}: {w.getframerate()} Hz, {w.getnframes() / w.getframerate():.2f} s y son {x['fin'] - x['ini']:.2f}")
        except Exception as e:
            mal.append(f"{x['archivo']}: {str(e)[:80]}")
    dichos = {os.path.normcase(os.path.normpath(de(x))) for x in j['video'] + (j.get('audio') or [])}
    sobran = [str(f.relative_to(raiz)) for d in ('3 Capas', '4 Sonido') for f in sorted((raiz / d).rglob('*.*')) if f.is_file() and f.name != 'desktop.ini' and os.path.normcase(os.path.normpath(f)) not in dichos]
    suma, dur = [], max(x['fin'] for x in j['video'])
    for i in range(cuadros if video and not mal else 0):
        n = int(dur * fps * (0.03 + 0.94 * i / max(1, cuadros - 1)))
        r = None
        for x in sorted((x for x in capas if x['ini'] - 1e-3 <= n / fps < x['fin'] - 1e-3), key=lambda x: int(x['pista'][1:])):
            y = _cuadro(de(x), n - round(x['ini'] * fps), bool(x.get('alfa')))
            if y is None:
                continue
            if not x.get('alfa'):
                r = y
            else:
                r = (0 if r is None else r) * (1 - y[..., 3:] / 255) + y[..., :3] * y[..., 3:] / 255
        final = _cuadro(video, n, False)
        if r is None or final is None or r.shape != final.shape:
            mal.append(f'{n / fps:.2f} s: no se puede comparar con el vídeo')
            continue
        suma.append((round(n / fps, 2), round(float(np.abs(r - final).mean()), 2)))
        if suma[-1][1] > TOPE:
            mal.append(f'{n / fps:.2f} s: las capas no suman el vídeo ({suma[-1][1]} de 255)')
    return {'clips': len(capas), 'sonidos': len(j.get('audio') or []), 'fallos': mal, 'sobran': sobran, 'suma': suma}


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('carpeta')
    a.add_argument('--video')
    a.add_argument('--cuadros', type=int, default=8)
    o = a.parse_args()
    r = revisar(o.carpeta, o.video, o.cuadros)
    print(f"{r['clips']} capas · {r['sonidos']} sonidos · suma contra el vídeo (sobre 255): {r['suma'] or 'sin comparar'}")
    print('Fallos:', '; '.join(r['fallos'][:12]) or 'ninguno', '· Sobran:', ', '.join(r['sobran'][:8]) or 'nada')
    sys.exit(1 if r['fallos'] else 0)
