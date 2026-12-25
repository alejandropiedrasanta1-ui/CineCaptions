# CineCaptions · By Cinema Productions
# 1_codigo/ritmo.py — v6.14: el pulso y el compás de la música de verdad (Beat This!), también si cambia de velocidad.
"""
bpm.py saca UN tempo fijo de la autocorrelación: se confunde con el doble o la mitad y, si la canción respira, a los 20 s sus golpes ya no caen con los de la música.
Beat This! (JKU Linz, MIT, 10 MB, en el procesador: motor_compat.pulso → 2_recursos/motor_compat/ia_extra.py) da cada golpe y cuáles abren compás.

    afinar(archivo, info)      lo de bpm.detectar con los golpes de verdad: + 'beats' y 'compas' (segundos), 'ia': True; el mismo `info` si no se puede
    del_video(video)           lo mismo, de la música que ya trae el video ({} si no trae); los efectos y los cortes se acercan a ella

Solo salen TIEMPOS: valen igual en DaVinci Resolve (Free y Studio), en Premiere Pro y en el MP4. Nada lanza.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np

SR = 22050
MAX_S = 300.0
CACHE = Path.home() / 'DaVinciSubtitles' / 'ritmo_cache.json'
VERSION = 1


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Pulso de la música · {que}')
    except Exception:
        pass


def modelo():
    import edicion_pro_persona as PE
    return PE.ruta_modelo_detector('beat_this_small0.onnx')


def _leer(ruta):
    import av
    with av.open(str(ruta)) as c:
        if not c.streams.audio:
            return None
        r, partes, n = av.AudioResampler('fltp', 'mono', SR), [], 0
        for f in c.decode(audio=0):
            for x in r.resample(f):
                partes.append(x.to_ndarray()[0])
                n += len(partes[-1])
            if n > MAX_S * SR:
                break
    return np.concatenate(partes).astype(np.float32) if partes else None


def resumir(golpes, compas):
    """{'bpm', 'confianza', 'beats', 'compas', 'periodo', 'fase', 'ia'} o None si no hay un pulso en el que fiarse."""
    if len(golpes) < 8:
        return None
    d = np.diff(golpes)
    periodo = float(np.median(d))
    cerca = np.abs(d - periodo) < 0.12 * periodo
    periodo = float(np.mean(d[cerca])) if cerca.any() else periodo
    parejos = float(np.mean(cerca))            # (una voz sin música da golpes sueltos: no es un ritmo)
    if parejos < 0.6 or not 0.25 <= periodo <= 1.6:
        return None
    return {'bpm': round(60.0 / periodo, 1), 'confianza': round(parejos, 3), 'beats': [round(float(t), 3) for t in golpes], 'compas': [round(float(t), 3) for t in compas],
            'periodo': round(periodo, 4), 'fase': round(float(golpes[0]), 4), 'ia': True}


def _medir(ruta):
    m = modelo()
    if m is None:
        return None
    st = os.stat(str(ruta))
    clave = hashlib.sha1(f'{os.path.normcase(os.path.abspath(str(ruta)))}|{st.st_size}|{st.st_mtime_ns}|v{VERSION}'.encode('utf-8')).hexdigest()[:20]
    import archivos_seguros
    guardado = archivos_seguros.leer_json(CACHE, {}) or {}
    if clave in guardado:
        return guardado[clave] or None
    import motor_compat
    x = _leer(ruta)
    r = resumir(*motor_compat.pulso(x, m)) if x is not None and len(x) > 4 * SR else None
    archivos_seguros.mezclar_json(CACHE, {clave: r or {}})
    return r


def afinar(archivo, info=None):
    try:
        return _medir(archivo) or info
    except Exception:
        _registrar('medirlo')
        return info


def del_video(video, oido=None):
    """`oido`: el de mirada.escuchar, si ya se sabe; sin él, YAMNet dice si suena música."""
    try:
        if modelo() is None:                                                  # (sin la red no hay nada que escuchar)
            return {}
        con = (oido or {}).get('musica')
        if con is None:
            import edicion_pro_persona as PE
            import mirada
            import motor_compat
            yam = PE.ruta_modelo_detector('yamnet.fp16.onnx')
            y = mirada.leer_audio(video) if yam is not None else None
            notas = (motor_compat.sonidos(y, yam) or {}).get('musica') if y is not None else None
            con = bool(notas) and float(np.mean(np.asarray(notas) >= 0.25)) >= 0.3
        return (_medir(video) or {}) if con else {}
    except Exception:
        _registrar('la música del video')
        return {}
