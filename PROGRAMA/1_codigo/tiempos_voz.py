# CineCaptions · By Cinema Productions
# 1_codigo/tiempos_voz.py — v6.14: la primera palabra tras un silencio, cuando de verdad suena.
"""
La IA de voz a veces da tarde la palabra que rompe un silencio: en un video real, «Hola» sonaba en 4,32 s y venía marcada en 4,64 (su caption salía cuando
ya se decía «mi nombre»). `afinar` mira el volumen del audio justo antes de esas palabras y las lleva a donde empieza la voz. No toca las demás.

    afinar(palabras, medio) -> una lista nueva [{'word', 'start', 'end', …}]   (la misma si no se puede leer el audio; nunca lanza)
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

PASO_S = 0.02
SILENCIO_S = 0.35            # solo las palabras que llegan tras un hueco así
RESPIRO_S = 0.14             # un corte más corto que esto dentro de lo que suena no lo parte
MAXIMO_S = 0.6               # lo más que se adelanta una palabra


@lru_cache(maxsize=4)
def _volumen(ruta, _tam, _mt):
    """El volumen (dB) del audio cada 20 ms, o None."""
    import av
    trozos = []
    with av.open(ruta) as c:
        if not c.streams.audio:
            return None
        rem = av.AudioResampler('fltp', 'mono', 16000)
        for f in c.decode(audio=0):
            trozos += [g.to_ndarray()[0] for g in rem.resample(f)]
    if not trozos:
        return None
    x, n = np.concatenate(trozos), int(16000 * PASO_S)
    x = x[:len(x) // n * n].reshape(-1, n)
    return 20.0 * np.log10(np.sqrt((x.astype(np.float64) ** 2).mean(axis=1)) + 1e-6)


def afinar(palabras, medio):
    try:
        s = Path(str(medio)).stat()
        db = _volumen(str(medio), s.st_size, int(s.st_mtime))
        if db is None or not len(db):
            return palabras
        suelo, voz = float(np.percentile(db, 10)), float(np.percentile(db, 90))
        if voz - suelo < 15.0:                                    # (música o ruido de fondo: no se distingue dónde empieza la voz)
            return palabras
        suena = db > max(suelo + 12.0, voz - 22.0)
        out, antes = [], 0.0
        for p in palabras:
            p = dict(p)
            ini = float(p.get('start') or 0.0)
            if ini - antes >= SILENCIO_S:
                k = min(len(suena) - 1, int(ini / PASO_S))
                tope, primero, quieto = max(0, int(max(antes + 0.08, ini - MAXIMO_S) / PASO_S)), None, 0
                while k >= tope and quieto * PASO_S <= RESPIRO_S:
                    if suena[k]:
                        primero, quieto = k, 0
                    else:
                        quieto += 1
                    k -= 1
                if primero is not None and ini - primero * PASO_S >= 0.08:
                    p['start'] = round(primero * PASO_S, 3)
            antes = max(antes, float(p.get('end') or p.get('start') or 0.0))
            out.append(p)
        return out
    except Exception:
        try:
            import registro
            registro.excepcion(origen='tiempos de la voz')
        except Exception:
            pass
        return palabras
