# CineCaptions · By Cinema Productions
# 1_codigo/cortes_cache.py — los cortes entre tomas de cada video, guardados: buscarlos es leer el video ENTERO.
"""v6.13. Con la Edición PRO cada GO sobre el mismo video (para probar otro estilo) volvía a decodificarlo todo: ~114 s con 10 minutos en 4K, y con más
de 120 s la PRO se planificaba sin cortes y sin decirlo.

    cortes(video)      -> [(segundo, fuerza)], de lo guardado o buscándolos (efectos_visuales.detectar_cortes)
    planos(video)      -> {'cortes': lo mismo, 'transiciones': [(t0, t1, 'fundido' | 'negro')]}. v6.14: los secos ya sin destellos ni barridos (planos.py)
    limites(video)     -> cortes y centros de transición: donde cambia lo que se ve
Se guardan por ruta + tamaño + fecha en ~/DaVinciSubtitles/cortes_cache, y solo si la lectura llegó al final del video.
"""
import hashlib
from pathlib import Path

CARPETA = Path.home() / 'DaVinciSubtitles' / 'cortes_cache'
VERSION = 2              # subirla si cambia detectar_cortes (2: v6.14, planos.py)
MAXIMO = 200
MAX_CUADROS = 60000      # más de 33 min a 30 fps: solo el detector de siempre (la memoria)


def _archivo(video):
    st = Path(video).stat()
    clave = f'{VERSION}|{str(Path(video).resolve()).lower()}|{st.st_size}|{st.st_mtime_ns}'
    return CARPETA / (hashlib.sha1(clave.encode('utf-8')).hexdigest()[:20] + '.json')


def _guardar(archivo, r, con):
    import archivos_seguros
    archivos_seguros.escribir_json(archivo, {'cortes': [list(c) for c in r['cortes']], 'transiciones': [list(c) for c in r['transiciones']], 'ia': r['ia'], 'con': con})
    for viejo in sorted(CARPETA.glob('*.json'), key=lambda f: f.stat().st_mtime, reverse=True)[MAXIMO:]:
        viejo.unlink(missing_ok=True)


def cortes(video):
    return planos(video)['cortes']


def limites(video):
    r = planos(video)
    return sorted(r['cortes'] + [(round((a + b) / 2.0, 3), 1.0) for a, b, _q in r['transiciones']])


def planos(video):
    import archivos_seguros
    import efectos_visuales
    import planos as PL
    con = PL.modelo() is not None
    try:
        archivo = _archivo(video)
        g = archivos_seguros.leer_json(archivo, None) or {}
        if isinstance(g.get('cortes'), list) and (g.get('ia') or g.get('con') or not con):
            return {'cortes': [(float(t), float(f)) for t, f in g['cortes']], 'transiciones': [(float(a), float(b), str(q)) for a, b, q in g.get('transiciones') or []], 'ia': bool(g.get('ia'))}
    except Exception:
        archivo = None
    from av.video.reformatter import VideoReformatter
    visto, chicos, tiempos, reduce = [0.0], [], [], VideoReformatter()       # (uno para todos: fr.reformat rehace el suyo en cada cuadro, 100 ms con el equipo cargado)

    def mirar(fr, t):
        visto[0] = max(visto[0], t)
        if con and fr is not None and len(tiempos) <= MAX_CUADROS:                               # (en la misma lectura: 4 KB por cuadro)
            chicos.append(reduce.reformat(fr, width=PL.ANCHO, height=PL.ALTO, format='rgb24', threads=1).to_ndarray())
            tiempos.append(t)
    encontrados = efectos_visuales.detectar_cortes(str(video), por_fotograma=mirar)
    r = (PL.afinar(chicos, tiempos, encontrados) if con and len(tiempos) <= MAX_CUADROS else None) or {'cortes': encontrados, 'transiciones': [], 'ia': False}
    try:
        dura = efectos_visuales.duracion_video(video) or 0.0
        if archivo is not None and dura > 0 and visto[0] >= dura - 1.5:          # (un archivo dañado a mitad no deja guardada una lista incompleta)
            _guardar(archivo, r, con)
    except Exception:
        pass
    return r
