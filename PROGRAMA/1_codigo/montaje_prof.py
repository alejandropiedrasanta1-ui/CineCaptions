# CineCaptions · By Cinema Productions
# 1_codigo/montaje_prof.py — los mapas de profundidad que un montaje por planos (montaje_pro) necesita: solo los de los planos que la usan.
"""
v6.14. Después de montaje_medios.preparar:

    poner(medios, video, carpeta, planos, calidad)  -> medios, con 'prof' (carpeta de NNNN.png) y 'prof_persona' (a qué distancia está ella) si se pudo

`planos`: los del plan ('ini' y 'fin' en segundos del montaje); cuentan los que traen 'prof' ({'uso': …, 'fuerza': …}). NNNN es el mismo número de cuadros/ y alfa/. Gris de 8 bits, blanco = cerca,
YA sin la persona (Mapas.fondo): detrás de ella está lo que se vio en otro momento. Lo dibuja remotion/src/montaje/profundidad.ts.
Si no hay nada que hacer o algo falla, `medios` vuelve como estaba y el montaje sale como sin profundidad. Nunca en el hilo de la interfaz.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

LADO = 640                                     # del PNG: el mapa ya es suave
HUECO_S = 0.6                                  # dos tramos más juntos que esto se calculan de una vez


def cuadros_con_prof(medios, planos):
    """Los NNNN que se ven en los planos que usan la profundidad."""
    import montaje_medios as MM
    ts, usa = np.asarray(medios['tiempos'], np.float64), set()
    for p in planos or []:
        if not p.get('prof'):
            continue
        a, b = float(p['ini']), float(p['fin'])
        for t in np.arange(a - .5 / medios['fps'], b + 1.0 / medios['fps'], 1.0 / medios['fps']):
            usa.add(int(np.argmin(np.abs(ts - MM.segundo_de(medios['tramos'], max(0.0, float(t)))))))
    return sorted(usa)


def _tramos(ts):
    fuera = []
    for t in ts:
        if fuera and t - fuera[-1][1] <= HUECO_S:
            fuera[-1][1] = t
        else:
            fuera.append([t, t])
    return fuera


def poner(medios, video, carpeta, planos, calidad='alta', al_progreso=None):
    if not medios or calidad == 'ligera' or not medios.get('persona_vista'):
        return medios
    try:
        return _poner(medios, video, Path(carpeta), planos, al_progreso)
    except Exception as e:
        try:
            import registro
            registro.aviso(f'Montaje: sin profundidad ({type(e).__name__}: {str(e)[:160]}); los planos salen como siempre.', 'edición pro')
        except Exception:
            pass
        return medios


def _poner(medios, video, carpeta, planos, al_progreso):
    from PIL import Image

    import profundidad as D
    van = cuadros_con_prof(medios, planos)
    if not van or not D.disponible():
        return medios
    ts, sale = np.asarray(medios['tiempos'], np.float64), carpeta / 'prof'

    def alfa(t):
        i = int(np.argmin(np.abs(ts - t)))
        ruta = carpeta / medios['persona'] / f'{i:04d}.png'
        return np.asarray(Image.open(ruta).convert('L')) if abs(ts[i] - t) < .1 and ruta.is_file() else None
    sale.mkdir(parents=True, exist_ok=True)
    persona, tramos = [None] * len(ts), _tramos([float(ts[i]) for i in van])
    for n, (a, b) in enumerate(tramos):
        m = D.mapas(video, a, b + 1.5 / float(medios['fps']), alfa=alfa,
                    al_progreso=(lambda f, n=n: al_progreso((n + f) / len(tramos))) if al_progreso else None)
        if m is None:
            return medios
        for i in van:
            if a - 1e-6 <= ts[i] <= b + 1e-6:
                z = m.fondo(float(ts[i]))
                k = LADO / max(z.shape)
                z = D._talla(z, int(round(z.shape[1] * k)), int(round(z.shape[0] * k)))
                Image.fromarray((np.clip(z, 0, 1) * 255 + .5).astype(np.uint8)).save(sale / f'{i:04d}.png', compress_level=1)
                persona[i] = m.persona(float(ts[i]))
    hay = [p for p in persona if p is not None]
    medio = float(np.median(hay)) if hay else .87
    return {**medios, 'prof': 'prof', 'prof_persona': [round(float(medio if p is None else p), 4) for p in persona]}
