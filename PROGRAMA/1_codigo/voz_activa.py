# CineCaptions · By Cinema Productions
# 1_codigo/voz_activa.py — v6.14: dónde habla alguien de verdad (Silero VAD, en el procesador), aunque haya ruido o música.
"""
La IA de voz dice QUÉ se dice y más o menos cuándo; sus tiempos fallan hasta medio segundo, y el volumen solo no distingue la voz del aire acondicionado. Silero (MIT,
2 MB, motor_compat.voz_activa) da la probabilidad de voz cada 32 ms.

    probabilidad(video)            ([0–1, …], segundos de cada paso)       con caché en memoria y en disco; ([], 0.032) si no se puede
    tramos(video)                  [(ini, fin), …] donde se habla (segundos), con los huecos cortos unidos
    corregir(palabras, tramos_)    las palabras con el principio y el final donde de verdad suenan, para cortar sin comerse una sílaba (pausas.calcular)

Nada aquí lanza.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np

VERSION = 1
PASO_S = 0.032
CARPETA = Path.home() / 'DaVinciSubtitles' / 'cache_voz_activa'
_MEMORIA = {}


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Dónde hay voz · {que}')
    except Exception:
        pass


def _clave(video):
    try:
        st = os.stat(str(video))
    except OSError:
        return None
    return hashlib.sha1(f'{os.path.normcase(os.path.abspath(str(video)))}|{st.st_size}|{st.st_mtime_ns}|v{VERSION}'.encode('utf-8')).hexdigest()[:24]


def probabilidad(video, muestras=None):
    clave = _clave(video)
    if clave in _MEMORIA and clave:
        return _MEMORIA[clave]
    ficha = CARPETA / f'{clave}.json'
    try:
        if clave and ficha.is_file():
            d = json.loads(ficha.read_text(encoding='utf-8'))
            _MEMORIA[clave] = r = ([v / 100.0 for v in d['voz']], float(d['paso']))
            return r
        import edicion_pro_persona as PE
        import motor_compat
        modelo = PE.ruta_modelo_detector('silero_vad.onnx')
        if modelo is None:
            return [], PASO_S
        if muestras is None:
            import mirada
            muestras = mirada.leer_audio(video, tope=10 ** 6)
        if muestras is None or not len(muestras):
            return [], PASO_S
        r = motor_compat.voz_activa(muestras, modelo)
        if clave:
            if len(_MEMORIA) > 6:
                _MEMORIA.clear()
            _MEMORIA[clave] = r
            import archivos_seguros
            CARPETA.mkdir(parents=True, exist_ok=True)
            archivos_seguros.escribir_json(ficha, {'paso': r[1], 'voz': [int(round(v * 100)) for v in r[0]]}, separators=(',', ':'))
        return r
    except Exception:
        _registrar('medir')
        return [], PASO_S


def en_tramos(voz, paso, entra=0.5, sale=0.3, hueco=0.15, minimo=0.09):
    """La probabilidad en [(ini, fin)]: entra por encima de `entra`, sigue hasta bajar de `sale`; los huecos de menos de `hueco` s se unen."""
    fuera, ini = [], None
    for k, v in enumerate(list(voz) + [0.0]):
        if ini is None and v >= entra:
            ini = k
            while ini > 0 and voz[ini - 1] >= sale:                           # (el arranque suave de la palabra también es voz)
                ini -= 1
        elif ini is not None and (v < sale or k == len(voz)):
            fuera.append([ini * paso, k * paso])
            ini = None
    unidos = []
    for a, b in fuera:
        if unidos and a - unidos[-1][1] < hueco:
            unidos[-1][1] = b
        else:
            unidos.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in unidos if b - a >= minimo]


def tramos(video):
    voz, paso = probabilidad(video)
    return en_tramos(voz, paso)


def corregir(palabras, tramos_, adelanta=0.6, alarga=0.35, callado=0.2, margen=0.1):
    """Las palabras con `start`/`end` donde de verdad suenan (copias; las que Silero no oye se quedan como están: lo que se dice nunca se quita).
    - la que abarca un silencio (los tiempos de la IA se estiran hasta la palabra siguiente) se queda con su lado hablado, con `margen` s de más: con ruido, Silero
      oye tarde las consonantes suaves;
    - la que abre o cierra un tramo de voz llega hasta su borde: hasta `adelanta` s antes y `alarga` s después (más allá es otra cosa: un «eeeh», una risa)."""
    ps = [dict(p) for p in palabras or []]
    buenas = [p for p in ps if p.get('start') is not None and p.get('end') is not None and str(p.get('word', '')).strip()]
    tr = [(float(a), float(b)) for a, b in tramos_ or []]
    if not buenas or not tr:
        return ps
    originales = [(float(p['start']), float(p['end'])) for p in buenas]
    j = 0
    for i, (p, (a, b)) in enumerate(zip(buenas, originales)):
        antes = float(buenas[i - 1]['end']) if i else 0.0
        despues = originales[i + 1][0] if i + 1 < len(buenas) else float('inf')
        while j < len(tr) and tr[j][1] < a - adelanta:
            j += 1
        suyos, k = [], j                                                      # los tramos de voz que toca, juntos los que casi se tocan
        while k < len(tr) and tr[k][0] < b:
            if tr[k][1] > a:
                if suyos and tr[k][0] - suyos[-1][1] < callado:
                    suyos[-1][1] = tr[k][1]
                else:
                    suyos.append(list(tr[k]))
            k += 1
        if not suyos:                                                         # no suena donde dice la IA: ¿la voz está justo al lado y no es de nadie?
            cerca = [t for t in tr if (a - adelanta <= t[1] <= a or b <= t[0] <= b + alarga) and t[0] >= antes - 0.02 and t[1] <= despues + 0.02]
            if len(cerca) == 1:
                p['start'], p['end'] = round(max(antes, cerca[0][0]), 3), round(cerca[0][1], 3)
            continue
        if len(suyos) > 1:                                                    # abarca un silencio: fuera lo que es de sus vecinas; si aún queda más de uno, el que más pisa
            propios = [t for t in suyos if not (i and t[0] < antes - 0.02) and t[1] < despues] or suyos
            if any(y[0] - x[1] > adelanta for x, y in zip(propios, propios[1:])):
                propios = [max(propios, key=lambda t: min(b, t[1]) - max(a, t[0]))]
            suyos = propios
        ini, fin = suyos[0][0], suyos[-1][1]
        if ini > a:                                                           # empieza antes que la voz
            a = max(a, ini - margen)
        elif ini >= antes - 0.02 and a - ini <= adelanta:                     # abre el tramo: lo que suena antes también es suyo
            a = ini
        if fin < b:
            b = min(b, fin + margen)
        elif fin <= despues + 0.02 and fin - b <= alarga:
            b = fin
        p['start'], p['end'] = round(max(a, antes), 3), round(max(b, max(a, antes) + 0.02), 3)
    return ps
