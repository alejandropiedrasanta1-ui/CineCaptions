# CineCaptions · By Cinema Productions
# 1_codigo/cortes_cache.py — los cortes entre tomas de cada video, guardados: buscarlos es leer el video ENTERO.
"""v6.13. Con la Edición PRO cada GO sobre el mismo video (para probar otro estilo) volvía a decodificarlo todo: ~114 s con 10 minutos en 4K, y con más
de 120 s la PRO se planificaba sin cortes y sin decirlo.

    cortes(video)      -> [(segundo, fuerza)], de lo guardado o buscándolos (efectos_visuales.detectar_cortes)
Se guardan por ruta + tamaño + fecha en ~/DaVinciSubtitles/cortes_cache, y solo si la lectura llegó al final del video.
"""
import hashlib
from pathlib import Path

CARPETA = Path.home() / 'DaVinciSubtitles' / 'cortes_cache'
VERSION = 1              # subirla si cambia detectar_cortes
MAXIMO = 200


def _archivo(video):
    st = Path(video).stat()
    clave = f'{VERSION}|{str(Path(video).resolve()).lower()}|{st.st_size}|{st.st_mtime_ns}'
    return CARPETA / (hashlib.sha1(clave.encode('utf-8')).hexdigest()[:20] + '.json')


def _guardar(archivo, cortes):
    import archivos_seguros
    archivos_seguros.escribir_json(archivo, {'cortes': [list(c) for c in cortes]})
    for viejo in sorted(CARPETA.glob('*.json'), key=lambda f: f.stat().st_mtime, reverse=True)[MAXIMO:]:
        viejo.unlink(missing_ok=True)


def cortes(video):
    import archivos_seguros
    import efectos_visuales
    try:
        archivo = _archivo(video)
        guardado = (archivos_seguros.leer_json(archivo, None) or {}).get('cortes')
        if isinstance(guardado, list):
            return [(float(t), float(f)) for t, f in guardado]
    except Exception:
        archivo = None
    visto = [0.0]

    def mirar(_fr, t):
        visto[0] = max(visto[0], t)
    encontrados = efectos_visuales.detectar_cortes(str(video), por_fotograma=mirar)
    try:
        dura = efectos_visuales.duracion_video(video) or 0.0
        if archivo is not None and dura > 0 and visto[0] >= dura - 1.5:          # (un archivo dañado a mitad no deja guardada una lista incompleta)
            _guardar(archivo, encontrados)
    except Exception:
        pass
    return encontrados
