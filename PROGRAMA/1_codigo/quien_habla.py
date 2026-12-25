# CineCaptions · By Cinema Productions
# 1_codigo/quien_habla.py — v6.14: en una entrevista, qué cara dice cada frase, para que cada persona tenga su color en los captions.
"""
LR-ASD (Liao Junhua, MIT, 3,4 MB, en el procesador: motor_compat.habla → 2_recursos/motor_compat/ia_extra.py) mira la boca de cada cara y oye el audio. Medido: separa a quien
habla de quien escucha en todos los fotogramas; NO distingue a dos que mueven la boca a la vez (entonces se queda con quien venía hablando).

    personas(fotos)                  las dos caras de siempre: [(x, y, alto)] de izquierda a derecha, o [] si el video no es de dos personas juntas en el cuadro
    voces(video, cues, fotos)        [{'ini', 'fin', 'persona'}] por bloque (0 = quien más habla, 1 = la otra persona), o []
    en_go(cues, base, video)         las dos cosas, si la opción está encendida (letra_al_video.adaptar: la vista, GO y los tres destinos)
    pintar(cues, voces_, base)       el color de la segunda persona en sus captions (r['letra']['color']: el mismo dato manda en Resolve Free y Studio, Premiere y el MP4)

Opción `pro_color_persona`: 'auto' | 'no' (de fábrica 'no'). Solo colores y tiempos; no guarda quién es nadie. Nada lanza.
"""
from __future__ import annotations

import numpy as np

VERSION = 1
MODELO = 'lr_asd.onnx'
JUNTAS = 0.5                             # en qué parte de los fotogramas mirados tienen que estar las dos
MIN_CARA = 0.05                          # (del alto) más pequeña, la boca no se lee
TROZO_S, FPS = 6.0, 25                   # lo que se mira de una vez
CLARA = 0.6                              # cuánto tiene que ganar una cara a la otra en un bloque; con menos, sigue quien venía hablando
ESTILOS = ('Referencia', 'Tema6', 'Tema7', 'Tema8')      # donde el color de una palabra se ve igual en Resolve, en Premiere y en el MP4
# el color de la segunda persona, de la paleta que ya usa cada estilo (letra clara: tiene que leerse igual de bien)
SEGUNDO = {'Referencia': (1.0, 0.73, 0.86)}
SEGUNDO_NORMAL = (0.68, 0.84, 1.0)


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Quién habla · {que}')
    except Exception:
        pass


def modelo():
    import edicion_pro_persona as PE
    return PE.ruta_modelo_detector(MODELO)


def activo():
    try:
        import ajustes_ui
        return str(ajustes_ui.leer_prefs().get('pro_color_persona') or 'no') == 'auto'
    except Exception:
        return False


def personas(fotos):
    """fotos: [[caras de un fotograma]] (x0, y0, x1, y1 en fracciones)."""
    pares = []
    for caras in fotos:
        buenas = sorted((c for c in caras if c[3] - c[1] >= MIN_CARA), key=lambda c: -(c[3] - c[1]))[:2]
        if len(buenas) == 2 and abs((buenas[0][0] + buenas[0][2]) - (buenas[1][0] + buenas[1][2])) / 2.0 > 0.12:
            pares.append(sorted(((c[0] + c[2]) / 2.0, (c[1] + c[3]) / 2.0, c[3] - c[1]) for c in buenas))
    if len(pares) < max(2, JUNTAS * len(fotos)):
        return []
    a = np.array(pares)
    if float(a[:, :, 0].std(axis=0).max()) > 0.10:                             # (van y vienen: no se sabe cuál es cuál)
        return []
    return [tuple(float(v) for v in np.median(a[:, i], axis=0)) for i in (0, 1)]


def _a_fuente(t, segmentos, fin=False):
    """Ese segundo del timeline con las pausas quitadas (pausas.calcular), en el video original. En la unión de dos tramos, un principio es del segundo y un `fin`, del primero."""
    antes = 0.0
    for a, b in segmentos or []:
        if t < antes + (b - a) - 1e-3 or (fin and t <= antes + (b - a) + 1e-3):
            return a + max(0.0, t - antes)
        antes += b - a
    return segmentos[-1][1] if segmentos else t


def _trozos(cues, segmentos):
    """[(t0, t1)] del video original que hay que mirar: donde hay captions, juntos los seguidos y de TROZO_S como mucho."""
    fuera = []
    for c in sorted(cues or [], key=lambda c: float(c['start'])):
        a, b = _a_fuente(float(c['start']), segmentos), _a_fuente(float(c['end']), segmentos, True)
        if fuera and 0.0 <= a - fuera[-1][1] < 0.6 and b - fuera[-1][0] <= TROZO_S:
            fuera[-1][1] = max(b, fuera[-1][1])
        elif b > a:
            fuera.append([a, b])
    return [(max(0.0, a - 0.2), max(b, a + 0.8) + 0.2) for a, b in fuera]


def _bocas(video, t0, t1, quienes, detectar):
    """Las caras de las dos personas entre t0 y t1 a 25 por segundo, como las quiere la red: (2, n, 112, 112) grises con la boca en el centro."""
    from PIL import Image

    import camara_lenta
    ts = np.arange(t0, t1, 1.0 / FPS)
    ims, sitios = [], [[], []]
    for k, (_t, im) in enumerate(camara_lenta.cuadros_en(video, ts, 1280)):     # (un video normal, sin encoger: es lo que más tardaba)
        ims.append(im)
        if k % 10 == 0:
            caras = detectar(im) or []
            for i, (x, y, _h) in enumerate(quienes):
                c = min(caras, key=lambda c: abs((c[0] + c[2]) / 2 - x) + abs((c[1] + c[3]) / 2 - y), default=None)
                if c is not None and abs((c[0] + c[2]) / 2 - x) < 0.12:
                    h, w = im.shape[:2]
                    sitios[i].append((k, (c[0] + c[2]) / 2 * w, (c[1] + c[3]) / 2 * h, max((c[2] - c[0]) * w, (c[3] - c[1]) * h) / 2.0))
    if len(ims) < FPS // 2 or not all(sitios):
        return None
    fuera = []
    for s in sitios:
        s = np.array(s)
        x, y, r = (np.interp(np.arange(len(ims)), s[:, 0], s[:, j]) for j in (1, 2, 3))
        fuera.append(np.stack([np.asarray(Image.fromarray(im).crop((cx - 0.7 * m, cy - 0.3 * m, cx + 0.7 * m, cy + 1.1 * m)).convert('L').resize((112, 112), Image.BILINEAR))
                               for im, cx, cy, m in zip(ims, x, y, r)]))
    return np.stack(fuera)


def voces(video, cues, fotos=None, segmentos=None):
    try:
        m = modelo()
        if m is None or not cues:
            return []
        import edicion_pro_persona as PE
        import mirada
        import motor_compat
        firma = mirada._firma(video)                                          # (la vista y GO preguntan lo mismo varias veces)
        archivo = mirada._archivo('quien_habla', firma, VERSION, [[round(float(c['start']), 2), round(float(c['end']), 2)] for c in cues], segmentos) if firma else None
        guardado = mirada._leer(archivo) if archivo else None
        if isinstance(guardado, list):
            return guardado
        if fotos is None:
            import letra_al_video
            fotos = [PE.caras(np.ascontiguousarray(im)) or [] for _t, im in ((letra_al_video._muestra(video) or {}).get('fondo') or [])[::2]]
        quienes = personas(fotos)
        if not quienes:
            if archivo:
                mirada._escribir(archivo, [])
            return []
        audio = mirada.leer_audio(video, tope=10 ** 6)
        ts, dif, alta = [], [], []                                             # de cada cuadro mirado: su segundo, cuánto gana la primera cara y la nota de la que gana
        for t0, t1 in _trozos(cues, segmentos):
            bocas = _bocas(video, t0, t1, quienes, PE.caras)
            if bocas is None:
                continue
            a, b = motor_compat.habla(audio[int(t0 * 16000):int(t1 * 16000)] * 32767.0, bocas, m)
            ts += [t0 + k / float(FPS) for k in range(len(a))]
            dif += [x - y for x, y in zip(a, b)]
            alta += [max(x, y) for x, y in zip(a, b)]
        ts, dif, alta, fuera, antes = np.array(ts), np.array(dif), np.array(alta), [], None
        for c in sorted(cues, key=lambda c: float(c['start'])):
            a, b = _a_fuente(float(c['start']), segmentos), _a_fuente(float(c['end']), segmentos, True)
            suyos = (ts >= a - 0.12) & (ts <= b + 0.12) if len(ts) else ts
            if suyos.any() and abs(float(dif[suyos].mean())) >= CLARA and float(alta[suyos].mean()) > 0.0:
                antes = 0 if float(dif[suyos].mean()) > 0 else 1
            fuera.append({'ini': round(float(c['start']), 3), 'fin': round(float(c['end']), 3), 'persona': antes})
        primera = next((f['persona'] for f in fuera if f['persona'] is not None), None)
        if primera is None:
            return []
        tiempo = [0.0, 0.0]
        for f in fuera:
            f['persona'] = primera if f['persona'] is None else f['persona']
            tiempo[f['persona']] += f['fin'] - f['ini']
        if tiempo[1] > tiempo[0]:                                            # (el color del estilo, para quien más habla)
            for f in fuera:
                f['persona'] = 1 - f['persona']
        fuera = fuera if min(tiempo) > 0.0 else []
        if archivo:
            mirada._escribir(archivo, fuera)
        return fuera
    except Exception:
        _registrar('saberlo')
        return []


def pintar(cues, voces_, base=''):
    color, n = SEGUNDO.get(base, SEGUNDO_NORMAL), 0
    for c in cues or []:
        medio = (float(c['start']) + float(c['end'])) / 2.0
        f = min(voces_, key=lambda f: 0.0 if f['ini'] <= medio <= f['fin'] else min(abs(f['ini'] - medio), abs(f['fin'] - medio)), default=None)
        if f and f['persona'] == 1:
            n += 1
            for r in c.get('runs') or []:
                r['letra'] = dict(r.get('letra') or {}, color=list(color))      # (una copia: la sombra es el mismo diccionario en todas las palabras)
    return n


def en_go(cues, base, video, segmentos=None):
    """Cuántos bloques llevan el color de la segunda persona (0 = apagado, un estilo sin él, una sola persona o no se sabe)."""
    if not (activo() and video and base in ESTILOS):
        return 0
    try:
        n = pintar(cues, voces(video, cues, segmentos=segmentos), base)
        if n:
            import registro
            registro.info(f'Dos personas en el video: {n} bloques con el color de la segunda', 'captions')
        return n
    except Exception:
        _registrar('ponerle su color')
        return 0
