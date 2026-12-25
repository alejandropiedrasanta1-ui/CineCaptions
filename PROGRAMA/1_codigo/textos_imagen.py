# CineCaptions · By Cinema Productions
# 1_codigo/textos_imagen.py — v6.14: el texto que el video YA trae (sus subtítulos, un rótulo, un logo, un letrero): que nada se le ponga encima.
"""
Un video que llega con sus captions puestos, un rótulo o un logo recibía los nuestros justo encima: dos textos en el mismo sitio no se leen. PP-OCRv5 mobile det (PaddlePaddle,
Apache 2.0, 4,8 MB, en el procesador: motor_compat.textos → 2_recursos/motor_compat/ia_extra.py) dice DÓNDE hay letras, no lo que pone.

    de_foto(img, caras)            [[x0, y0, x1, y1]] de una imagen, en fracciones: líneas juntas en bloques, sin lo que cae dentro de una cara (la red se confunde ahí)
    clasificar(fotos)              {'captions': [x0, y0, x1, y1] | None, 'fijos': [caja], 'escena': [caja]} con los bloques de varios instantes [(t, bloques)]
    del_video(video, fondo)        lo mismo, de los fotogramas que ya se leyeron [(t, imagen RGB)] o leyéndolos; con caché en disco. {} si no hay modelo. Si trae captions se mira
                                   otra vez, más seguido, y se añade 'vistos': [[t, caja | None]] (qué hay escrito en cada momento) y 'parte' (en cuánto del video los hay)
    solape(cajas, vistos, d)       cuánto pisan nuestros captions [(y0, y1, ini, fin)], corridos `d`, lo que hay escrito MIENTRAS se ven (0–1)
    puestos(textos)                las cajas de captions y fijos
    intocables(video)              las que un motion no puede tapar (motions_tema, repaso)

captions = letras a la misma altura en casi todo el video y con un ancho que cambia · fijos = la misma caja, clavada, en casi todo el video (un logo, un rótulo) · escena =
lo demás (un letrero de la calle, una etiqueta): se prefiere no taparlo, pero no manda. Solo salen cajas: valen igual en Resolve (Free y Studio), Premiere y el MP4.
"""
from __future__ import annotations

import numpy as np

VERSION = 2
MODELO = 'PP-OCRv5_mobile_det.onnx'
MUESTRAS = 10
ESQUIVAR = True                          # interruptor interno: False = los captions y los motions van donde iban en la 6.13
ROZA = 0.10                              # pisarse menos que esto es rozarse: no vale la pena mover todos los captions
SEGUIDOS_S, MAXIMOS = 0.6, 60            # la segunda mirada, solo si trae captions: cada tanto y como mucho tantas
ANCHO_MIN, ALTO_MIN = 0.07, 0.010        # más pequeño no se lee ni molesta
CASI_TODO = 0.5                          # en cuántos de los instantes tiene que estar
PEQUENO = 0.04                           # un rótulo o un logo: como mucho esta parte del cuadro
QUIETO = 0.006                           # lo que se mueve la caja de un rótulo puesto (el pulso de la cámara mueve la de un letrero de verdad bastante más)


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Texto que ya trae el video · {que}')
    except Exception:
        pass


def modelo():
    import edicion_pro_persona as PE
    return PE.ruta_modelo_detector(MODELO)


def _dentro(c, d):
    """Qué parte de `c` cae en `d`."""
    x, y = max(0.0, min(c[2], d[2]) - max(c[0], d[0])), max(0.0, min(c[3], d[3]) - max(c[1], d[1]))
    return x * y / max(1e-9, (c[2] - c[0]) * (c[3] - c[1]))


def juntar(lineas, forma=1.0):
    """Las líneas de un mismo texto, en un bloque (una debajo de otra, a menos de una línea, o seguidas)."""
    bloques = [list(c[:4]) for c in lineas]
    cambia = True
    while cambia:
        cambia = False
        for i in range(len(bloques)):
            for j in range(i + 1, len(bloques)):
                a, b = bloques[i], bloques[j]
                alto = min(a[3] - a[1], b[3] - b[1])
                aire_y, aire_x = max(a[1], b[1]) - min(a[3], b[3]), max(a[0], b[0]) - min(a[2], b[2])
                if (aire_x < 0 and aire_y < 0.9 * alto) or (aire_y < -0.5 * alto and aire_x < 1.2 * alto * forma):
                    bloques[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    del bloques[j]
                    cambia = True
                    break
            if cambia:
                break
    return [[round(float(v), 4) for v in c] for c in bloques]


def de_foto(img, caras=()):
    m = modelo()
    if m is None:
        return []
    import motor_compat
    lineas = [c for c in motor_compat.textos(img, m) if c[2] - c[0] >= ANCHO_MIN and c[3] - c[1] >= ALTO_MIN]
    lineas = [c for c in lineas if not any(_dentro(c, f) > 0.5 for f in caras)]
    return juntar(lineas, img.shape[0] / float(img.shape[1]))


def clasificar(fotos):
    n, r = len(fotos), {'captions': None, 'fijos': [], 'escena': []}
    if n < 3:
        r['escena'] = [c for _t, bs in fotos for c in bs]
        return r
    usados = set()
    todos = [(i, c) for i, (_t, bs) in enumerate(fotos) for c in bs]
    for k, (i, c) in enumerate(todos):                                        # clavados: la misma caja, sin moverse
        if k in usados:
            continue
        iguales = [q for q, (_j, d) in enumerate(todos) if q not in usados and max(abs(a - b) for a, b in zip(c, d)) <= QUIETO]
        if len({todos[q][0] for q in iguales}) >= max(3, int(np.ceil(CASI_TODO * n))):
            r['fijos'].append([round(float(np.median([todos[q][1][v] for q in iguales])), 4) for v in range(4)])
            usados |= set(iguales)
    libres = [(q, i, c) for q, (i, c) in enumerate(todos) if q not in usados]
    mejor = []
    for _q, _i, c in libres:                                                  # captions: la misma altura, centrados y con anchos que cambian
        y = (c[1] + c[3]) / 2.0
        suyos = [(q, i, d) for q, i, d in libres if abs((d[1] + d[3]) / 2.0 - y) <= 0.05 and abs((d[0] + d[2]) / 2.0 - 0.5) <= 0.12]
        if len({i for _q2, i, _d in suyos}) > len({i for _q2, i, _d in mejor}):
            mejor = suyos
    if len({i for _q, i, _d in mejor}) >= max(3, int(np.ceil(CASI_TODO * n))) and float(np.std([d[2] - d[0] for _q, _i, d in mejor])) >= 0.03:
        cs = np.array([d for _q, _i, d in mejor])
        aire = max(0.015, 0.35 * float(np.median(cs[:, 3] - cs[:, 1])))            # (entre lo mirado y lo no mirado hay alguno con una línea más)
        r['captions'] = [round(float(v), 4) for v in (cs[:, 0].min(), max(0.0, cs[:, 1].min() - aire), cs[:, 2].max(), min(1.0, cs[:, 3].max() + aire))]
        usados |= {q for q, _i, _d in mejor}
    r['escena'] = [c for q, (_i, c) in enumerate(todos) if q not in usados]
    return r


def puestos(textos):
    return ([textos['captions']] if (textos or {}).get('captions') else []) + list((textos or {}).get('fijos') or [])


def intocables(video):
    """Lo que un motion no puede tapar: los captions que ya trae y los rótulos pequeños (un letrero grande y quieto, sí: dejaría el cuadro sin hueco). Reutiliza lo que ya
    miró letra_al_video para la altura de los captions."""
    try:
        if not video or not ESQUIVAR or modelo() is None:
            return []
        import letra_al_video
        suyo = (letra_al_video._muestra(video) or {}).get('escrito') or {}
        return puestos({'captions': suyo.get('captions'), 'fijos': [c for c in suyo.get('fijos') or [] if (c[2] - c[0]) * (c[3] - c[1]) <= PEQUENO]})
    except Exception:
        _registrar('lo que no se tapa')
        return []


def solape(cajas, vistos, d=0.0):
    """La media de lo que se pisan: de cada caption nuestro, la peor de las veces que se miró mientras se ve (la parte tapada del más bajito de los dos)."""
    peores = []
    for y0, y1, ini, fin in cajas:
        a, b = y0 + d, y1 + d
        cerca = [c for t, c in vistos if ini - 0.05 <= t <= fin + 0.05] or [min(vistos, key=lambda v: abs(v[0] - (ini + fin) / 2.0))[1]] if vistos else []
        peores.append(max((max(0.0, min(b, c[3]) - max(a, c[1])) / max(1e-6, min(b - a, c[3] - c[1])) for c in cerca if c), default=0.0))
    return float(np.mean(peores)) if peores else 0.0


def _mirar(fotos, caras_de=None):
    import edicion_pro_persona as PE
    return [(float(t), de_foto(im, [c[:4] for c in (caras_de(t, im) if caras_de else PE.caras(im)) or []])) for t, im in fotos]


def _seguido(video, captions):
    """Qué captions suyos hay en cada momento, mirando el video más seguido: [[t, caja | None]]."""
    import camara_lenta
    import mirada as MI
    dur = MI._duracion(video)
    n = int(min(MAXIMOS, max(MUESTRAS, dur / SEGUIDOS_S)))
    salen = []
    for t, bloques in _mirar(camara_lenta.cuadros_en(video, (np.arange(n) + 0.5) * dur / n, 960)):
        # (centrados y a la altura de los que ya se vieron, con sitio para una línea más: el letrero de detrás no cuenta)
        suyos = [c for c in bloques if abs((c[0] + c[2]) / 2.0 - 0.5) <= 0.14 and c[3] > captions[1] - 0.05 and c[1] < captions[3] + 0.05]
        salen.append([round(t, 3), [min(c[0] for c in suyos), min(c[1] for c in suyos), max(c[2] for c in suyos), max(c[3] for c in suyos)] if suyos else None])
    return salen


def del_video(video, fondo=None, caras_de=None):
    try:
        if modelo() is None:
            return {}
        import mirada as MI
        firma = MI._firma(video)
        archivo = MI._archivo('textos', firma, VERSION, MUESTRAS) if firma else None
        guardado = MI._leer(archivo) if archivo else None
        if isinstance(guardado, dict) and 'escena' in guardado:
            return guardado
        if not fondo:
            import camara_lenta
            dur = MI._duracion(video)
            fondo = list(camara_lenta.cuadros_en(video, (np.arange(MUESTRAS) + 0.5) * dur / MUESTRAS, 960)) if dur > 0.5 else []
            if not fondo:
                return {}
        elegidos = sorted({int((i + 0.5) * len(fondo) / MUESTRAS) for i in range(MUESTRAS)})
        fotos = _mirar(((fondo[k][0], np.ascontiguousarray(fondo[k][1])) for k in elegidos), caras_de)
        r = dict(clasificar(fotos), vistos=[], parte=0.0)
        if r['captions']:
            try:
                r['vistos'] = _seguido(video, r['captions'])
            except Exception:                                                 # (el timeline abierto de Resolve: solo se tiene su audio)
                r['vistos'] = []
            if not r['vistos']:
                z = r['captions']
                r['vistos'] = [[t, next((c for c in bs if c[1] >= z[1] - 0.01 and c[3] <= z[3] + 0.01), None)] for t, bs in fotos]
            hay = [c for _t, c in r['vistos'] if c]
            r['parte'] = round(len(hay) / float(len(r['vistos'])), 2)
            if hay:
                r['captions'] = [round(float(v), 4) for v in (min(c[0] for c in hay), min(c[1] for c in hay), max(c[2] for c in hay), max(c[3] for c in hay))]
        if archivo:
            MI._escribir(archivo, r)
        return r
    except Exception:
        _registrar('buscarlo')
        return {}
