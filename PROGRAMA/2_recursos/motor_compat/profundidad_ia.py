# CineCaptions · By Cinema Productions
# 2_recursos/motor_compat/profundidad_ia.py — v6.14: a qué distancia está cada cosa (Depth Anything V2 Small, Apache 2.0) en el motor 3.14.
"""
worker.atender lo carga la primera vez que se pide la operación «profundidad» y le pasa `datos` y el propio worker (_LOCK, _MODELOS).

    entrada  .npy (n, alto, ancho, 3) uint8, con alto y ancho múltiplos de 14 (profundidad.py ya los manda a su tamaño)
    salida   .npy (n, alto, ancho) float32: cuanto MÁS, más CERCA; sin unidades y con otra escala en cada imagen (la iguala profundidad.py)

La tarjeta si la hay (DirectML en Windows) y, si no arranca, falla o su primer mapa no se parece al del procesador, el procesador.

En el Mac, SIEMPRE el procesador: CoreML compila el modelo al crear la sesión (23-24 s en las Mac Apple Silicon de GitHub, para un mapa que el
procesador hace en 0,8 s). Además, allí este motor va DENTRO del programa y crear una sesión puede parar a los demás hilos, la interfaz incluida:
medido, 1,68 de 1,85 s en Windows con este modelo y 1,7-3,0 s en un Mac Intel con MODNet; en Apple Silicon, con MODNet, solo 58 ms. Con este
modelo no se ha medido en ningún Mac.
"""
from __future__ import annotations

import os
import sys
import threading
import time
import traceback
from pathlib import Path

import numpy as np

MEDIA, DESVIO = np.array([.485, .456, .406], np.float32), np.array([.229, .224, .225], np.float32)
# (con todas las optimizaciones el modelo de 16 bits no carga: SimplifiedLayerNormFusion une una capa con tipos distintos)
SIN = ['SimplifiedLayerNormFusion']
_CANDADO = threading.Lock()                   # (crear la sesión tarda: sin parar mientras tanto lo demás del motor, que usa w._LOCK)
PARECIDO = .995                               # correlación mínima del primer mapa de la tarjeta con el del procesador
_GPU = {'cual': None, 'probada': False}


def _sesion(w, modelo, alto, ancho, cpu=False):
    import onnxruntime as ort
    if _GPU['cual'] is None:
        _GPU['cual'] = '' if os.environ.get('CINECAPTIONS_MATE_CPU') else next(
            (p for p in ('DmlExecutionProvider', 'CUDAExecutionProvider') if p in ort.get_available_providers()), '')
    gpu = '' if cpu else _GPU['cual']
    clave = ('profundidad', str(modelo), gpu) + ((alto, ancho) if gpu else ())
    with w._LOCK:
        s = w._MODELOS.get(clave)
    if s is not None:
        return s
    o = ort.SessionOptions()
    o.log_severity_level = 3
    if not gpu:
        o.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED      # (con todas tarda el doble en crearse y cada mapa, lo mismo)
        o.intra_op_num_threads = max(2, (os.cpu_count() or 4) // 3)      # (la CPU también es de Resolve y del vídeo)
        s = ort.InferenceSession(str(modelo), sess_options=o, providers=['CPUExecutionProvider'], disabled_optimizers=SIN)
    else:
        with w._LOCK:
            for k in [k for k in w._MODELOS if k[0] == 'profundidad' and len(k) == 5]:      # (una forma en la tarjeta a la vez)
                del w._MODELOS[k]
        for nombre, valor in (('batch_size', 1), ('height', alto), ('width', ancho)):
            o.add_free_dimension_override_by_name(nombre, valor)
        ajustes = {}
        if gpu == 'DmlExecutionProvider':
            o.enable_mem_pattern, o.execution_mode = False, ort.ExecutionMode.ORT_SEQUENTIAL
            ajustes = {'performance_preference': 'high_performance', 'device_filter': 'gpu'}
        s = ort.InferenceSession(str(modelo), sess_options=o, providers=[(gpu, ajustes), 'CPUExecutionProvider'], disabled_optimizers=SIN)
        if s.get_providers()[0] != gpu:
            raise RuntimeError(f'{gpu} no arrancó')
    with w._LOCK:
        w._MODELOS[clave] = s
    return s


def _pasa(s, x):
    y = s.run(None, {s.get_inputs()[0].name: x})[0][0].astype(np.float32)
    if not np.isfinite(y).all() or float(y.std()) < 1e-6:
        raise RuntimeError('mapa vacío')
    return y


def atender(datos, w):
    modelo = Path(datos['modelo'])
    x = np.load(Path(datos['entrada']), allow_pickle=False)
    if x.ndim != 4 or x.shape[1] % 14 or x.shape[2] % 14:
        raise ValueError(f'profundidad: tamaño {x.shape}')
    y, t, cpu = np.empty(x.shape[:3], np.float32), time.time(), bool(datos.get('cpu'))
    for i, im in enumerate(x):
        e = ((im.astype(np.float32) / 255 - MEDIA) / DESVIO).transpose(2, 0, 1)[None]
        with w._LOCK:
            w._ULTIMO_USO = time.monotonic()
        try:
            if cpu:
                raise StopIteration
            with _CANDADO:
                s = _sesion(w, modelo, *x.shape[1:3])
            y[i] = _pasa(s, e)
            if _GPU['cual'] and not _GPU['probada']:
                with _CANDADO:
                    r = _pasa(_sesion(w, modelo, *x.shape[1:3], cpu=True), e)
                c = float(np.corrcoef(r.ravel(), y[i].ravel())[0, 1])
                print(f'profundidad: {_GPU["cual"]} frente al procesador, correlación {c:.5f}', file=sys.stderr)
                if c < PARECIDO:
                    raise RuntimeError(f'la tarjeta da otro mapa ({c:.3f})')
                _GPU['probada'], t = True, time.time()                 # (lo de arrancar y probar no cuenta como lo que tarda un mapa)
        except Exception as error:
            if not cpu and not _GPU['cual']:
                raise
            if not cpu:                                              # (falló la tarjeta: este mapa y los demás, en el procesador)
                traceback.print_exc(file=sys.stderr)
                _GPU['cual'] = ''
            del error
            with _CANDADO:
                s = _sesion(w, modelo, *x.shape[1:3], cpu=True)
            y[i] = _pasa(s, e)
    np.save(Path(datos['salida']), y, allow_pickle=False)
    return {'gpu': '' if cpu else _GPU['cual'], 'ms': round((time.time() - t) * 1000 / max(1, len(x)), 1)}
