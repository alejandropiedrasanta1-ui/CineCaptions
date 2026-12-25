# CineCaptions · By Cinema Productions
# 1_codigo/planos.py — v6.14: dónde acaba un plano y empieza otro, también con un fundido o un paso a negro, y sin confundirse con un destello.
"""
El detector de siempre (efectos_visuales.detectar_cortes) compara cada fotograma con el anterior: ve los cortes secos, pero no un fundido (cambia poco a poco) y toma por
corte cualquier destello o barrido de cámara: ahí ponía una luz y un sonido de transición. TransNetV2 (MIT, 15,6 MB con pesos de 16 bits: motor_compat.cortes →
2_recursos/motor_compat/ia_extra.py) mira el video entero a 48 × 27 y sabe las dos cosas. Con tarjeta, medio segundo por minuto; sin ella solo si hay poco que mirar.

    afinar(cuadros, tiempos, de_siempre)   {'cortes': [(t, fuerza)], 'transiciones': [(t0, t1, 'fundido' | 'negro')], 'ia': bool}
                                           cuadros = TODOS los del video a 48 × 27 (los junta cortes_cache en la misma lectura); None si no se puede: vale lo de siempre

Solo salen tiempos: valen igual en Resolve (Free y Studio), en Premiere y en el MP4.
"""
from __future__ import annotations

import numpy as np

MODELO = 'transnetv2.fp16.onnx'
ANCHO, ALTO = 48, 27
SEGURO = 0.5
GRADUAL = 5                              # cuadros seguidos cambiando para que sea un fundido y no un corte seco
NEGRO = 14.0                             # luz media (0–255) por debajo de la cual el cuadro es negro
JUNTOS_S = 1.0                           # apagarse y encenderse son la misma transición
TOPE_CPU = 90                            # ventanas de 1,7 s que mira sin tarjeta (en un equipo cargado, unos 45 s)


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Cortes del video · {que}')
    except Exception:
        pass


def modelo():
    import edicion_pro_persona as PE
    return PE.ruta_modelo_detector(MODELO)


def _rachas(si):
    i = np.nonzero(si)[0]
    return [(int(g[0]), int(g[-1])) for g in np.split(i, np.nonzero(np.diff(i) > 1)[0] + 1)] if len(i) else []


def leer(corte, transicion, luz, tiempos):
    """Lo que dice la red, en cortes secos y transiciones."""
    corte, transicion, luz, n = np.asarray(corte), np.asarray(transicion) > SEGURO, np.asarray(luz), len(tiempos)
    t = lambda i: float(tiempos[min(n - 1, max(0, i))])      # noqa: E731
    sucesos = []
    for a, b in _rachas(corte > SEGURO):
        x, y = a, b
        while x > 0 and transicion[x - 1]:
            x -= 1
        while y < n - 1 and transicion[y + 1]:
            y += 1
        oscuro = luz[max(0, x - 2):y + 3].min() < NEGRO and luz[max(0, x - 12):y + 13].max() > 2 * NEGRO
        if y - x + 1 >= GRADUAL or oscuro:
            sucesos.append([t(x), t(y + 1), 'negro' if oscuro else 'fundido', x, y])
        else:
            sucesos.append([t((a + b) // 2 + 1), None, 'seco', a, b])               # (la red marca el último cuadro del plano: el corte es el siguiente)
    secos, trans = [], []
    for s in sucesos:
        if s[2] == 'seco':
            secos.append(s[0])
        elif trans and s[0] - trans[-1][1] < JUNTOS_S and luz[trans[-1][4]:s[3] + 1].max() < 2.5 * NEGRO:      # (entre los dos no se llegó a ver nada)
            trans[-1] = [trans[-1][0], s[1], 'negro', trans[-1][3], s[4]]
        elif not trans or s[0] >= trans[-1][1]:
            trans.append(s)
    return secos, [(round(q[0], 3), round(q[1], 3), q[2]) for q in trans]


def afinar(cuadros, tiempos, de_siempre=()):
    try:
        m = modelo()
        if m is None or len(cuadros) < 30:
            return None
        import motor_compat
        x = np.stack(cuadros)
        r = motor_compat.cortes(x, m, tope_cpu=TOPE_CPU)
        if r is None:
            return None
        gris = x.astype(np.float32).mean(axis=3)
        secos, trans = leer(r[0], r[1], gris.mean(axis=(1, 2)), tiempos)
        cortes = []
        for t in secos:
            k = int(np.argmin(np.abs(np.asarray(tiempos) - t)))
            antes = next((f for s, f in de_siempre if abs(s - t) < 0.1), None)      # (la fuerza de siempre: con ella se eligen los que llevan transición)
            cortes.append((round(t, 3), antes if antes is not None else round(float(np.abs(gris[k] - gris[max(0, k - 1)]).mean()), 1)))
        return {'cortes': cortes, 'transiciones': trans, 'ia': True}
    except Exception:
        _registrar('afinarlos')
        return None
