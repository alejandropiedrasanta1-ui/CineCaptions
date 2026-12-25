# CineCaptions · By Cinema Productions
# 1_codigo/mirada.py — v6.14: la IA local MIRA y ESCUCHA el video (no solo lee lo que se dice): qué se ve, dónde está la persona, dónde hay hueco,
# qué momentos piden un motion y cuáles piden que la imagen respire.
"""
Quien edita mira el video. Hasta la 6.13 la Edición PRO solo leía las palabras. `mirar()` reparte 8–16 fotogramas (y los pone en los cortes), los
enseña con lo que se dice en ese momento a Gemma 4 E4B (motor_texto, modo 'mirar': la misma IA de texto, que ya traía los ojos sin usar) y junta sus
respuestas con lo que se MIDE (YuNet caras, NanoDet objetos, colores y luz). Sin esa IA (equipo sin tarjeta grande, sin instalar, sin sitio) queda lo
medido: la misma forma, menos campos. Nunca lanza: lo que no sepa va vacío.

op['_mirada']  (plan['opciones']['_mirada'] en la Edición PRO) — v = 1. Los tiempos, en segundos del video; las cajas, [x0, y0, x1, y1] de 0 a 1:

    {'v': 1,
     'fuente': 'gemma4' | 'ligera',        # quién miró ('ligera' = solo lo medido)
     'tipo': 'hablando' | 'entrevista' | 'producto' | 'comida' | 'lugar' | 'pantalla' | 'evento' | 'accion' | 'otro',      # qué clase de video es por lo que se VE
     'genero': '' | una de ia_texto.CATEGORIAS,      # de qué parece por la imagen ('' = no se sabe)
     'ambiente': '' | uno de ia_texto.TONOS,         # cómo se siente
     'resumen': 'mujer enseñando una cocina blanca', # una frase corta ('' sin IA)
     'luz': 0.0–1.0, 'calida': True/False,           # claridad media y si tira a cálido
     'colores': ['#C8A27A', …],                      # los dominantes, del que más ocupa al que menos (sin repetir tonos)
     'acento': '#E0218A' | '',                       # el color vivo del video (ropa, logo, producto); '' = no hay ninguno
     'persona': 0.0–1.0,                             # en qué parte de los fotogramas hay una persona
     'momentos': [                                   # en orden; juntos cubren todo el video
        {'ini': 0.0, 'fin': 3.4, 't': 1.7,           # el tramo que representa y el segundo exacto que se miró
         'plano': 'cerca' | 'medio' | 'entero' | 'sin_persona',
         'tipo': como el del video, de ese plano;  've': 'manos sirviendo pasta',      # ('' sin IA) en español: para decidir, no para pintarlo
         'caras': [[x0, y0, x1, y1], …],             # las medidas (YuNet), la mayor primero
         'persona': [x0, y0, x1, y1] | None,
         'huecos': {'arriba': 0.0–1.0, 'abajo': …, 'izquierda': …, 'derecha': …},     # cuánto de esa banda está libre de persona y objetos
         'hueco': 'arriba' | 'abajo' | 'izquierda' | 'derecha' | '',                  # la mejor ('' = no hay sitio limpio)
         'ensena': 'plato de pasta' | '',            # qué se ENSEÑA en ese momento (producto, comida, casa, pantalla…); '' = solo la persona
         'objeto': [x0, y0, x1, y1] | None,          # dónde está eso (no taparlo)
         'manos': [{'caja': [x0, y0, x1, y1], 'punta': [x, y], 'senala': True/False}, …],      # las manos (MediaPipe) en `t`: no taparlas; `punta` = la del
                                                     # índice, donde anclar un motion que «sale de la mano» ([] = no se ven)
         'texto': True/False,                        # la imagen ya trae texto (cartel, captura, rótulo)
         'pide': 'motion' | 'silencio' | '',         # 'silencio' = lo que se ve ya cuenta la historia: nada encima salvo el caption
         'porque': 'enseña el plato terminado'}, …],
     'subtitulos': {} | {'parte': 0.0–1.0, 'altura': 'arriba' | 'medio' | 'abajo'},      # los captions que el video YA trae puestos (textos_imagen) y en cuánto
                                                     # de lo que se habla están; desde ENTERO, en todo él: `trae_subtitulos(mirada)`
     'silencios': [[ini, fin], …],                   # los tramos con pide = 'silencio', unidos
     'destacar': [t, …],                             # los segundos que mejor piden un motion (el más claro primero)
     'oido': {'fuente': 'gemma4' | 'medida',         # lo que se OYE
              'energia': 0.0–1.0, 'emocion': '' | 'alegre' | 'emocionada' | 'tranquila' | 'triste' | 'seria' | 'enfadada',
              'risas': [t, …], 'musica': True/False/None, 'ambiente': '' | 'silencio' | 'ruido' | 'publico' | 'calle'},      # (risas, aplausos y música también
                                                     # sin tarjeta: YAMNet, fuente 'medida')
     'segundos': 9.8}                                # lo que tardó

Con el timeline abierto de Resolve (GO sin soltar un video) `video` es solo su audio: se mira lo que hay en V1 (`_fuentes`, de video_detectado.json).

Para usarla: `en(mirada, t)` da el momento de ese segundo (o None); `silencio(mirada, a, b)` dice si ese tramo pide que la imagen respire;
`tapa(mirada, caja, a, b)` cuánto de la cara o del producto taparía una caja en ese tramo (0–1).
"""
import hashlib
import os
import re
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

import numpy as np

VERSION = 2                              # (súbela si cambia lo que se mide: lo guardado de antes deja de valer)
N_MIN, N_MAX = 8, 16                     # fotogramas que se miran
PATRON = 48                              # los lados de lo que ve Gemma, múltiplos de esto (parches de 16 en grupos de 3 × 3)
HUECOS_G, HUECOS_P = 280, 66             # lo que ocupa cada imagen en la pregunta: grande (una a una) y pequeña (todas juntas, para entender el video)
BANDAS = {'arriba': (0.06, 0.07, 0.94, 0.33), 'abajo': (0.06, 0.64, 0.94, 0.86), 'izquierda': (0.02, 0.15, 0.32, 0.80), 'derecha': (0.68, 0.15, 0.98, 0.80)}
TIPOS = ('hablando', 'entrevista', 'producto', 'comida', 'lugar', 'pantalla', 'evento', 'accion', 'otro')
ESCENICOS = ('comida', 'lugar', 'evento', 'accion', 'producto')     # planos que se miran: el gráfico, solo si hay un dato que enseñar
# las clases de COCO que dicen algo del video (NanoDet; sin la IA que ve, es lo único que sabe qué se enseña): clase → (tipo, cómo se llama)
_COSAS = {**{c: ('comida', 'comida') for c in range(46, 56)}, 40: ('comida', 'copa'), 41: ('comida', 'taza'), 45: ('comida', 'plato'), 60: ('comida', 'mesa'),
          57: ('lugar', 'sala'), 59: ('lugar', 'dormitorio'), 61: ('lugar', 'baño'), 69: ('lugar', 'cocina'), 71: ('lugar', 'cocina'), 72: ('lugar', 'cocina'),
          62: ('pantalla', 'pantalla'), 63: ('pantalla', 'portátil'), 67: ('producto', 'teléfono'), 39: ('producto', 'botella'), 2: ('producto', 'coche'),
          3: ('producto', 'moto'), 7: ('producto', 'camioneta'), 73: ('producto', 'libro'), 26: ('producto', 'bolso'),
          **{c: ('accion', 'deporte') for c in range(29, 39)}, **{c: ('lugar', 'animal') for c in range(14, 24)}}
UMBRAL_COSA = 0.45


# ------------------------------------------------------------------------------------------------------------------------------ para quien la usa
def en(mirada, t):
    """El momento de la mirada que cubre el segundo `t`, o None."""
    return next((m for m in (mirada or {}).get('momentos') or [] if m['ini'] - 1e-6 <= float(t) < m['fin'] + 1e-6), None)


def letreros(mirada, margen=0.1):
    """[(ini, fin)] de los momentos en que la imagen ya trae texto (un cartel, una captura): ahí la palabra que pasa por detrás se leería encima de otra."""
    return [(float(m['ini']) - margen, float(m['fin']) + margen) for m in (mirada or {}).get('momentos') or [] if m.get('texto')]


def pisa_letrero(mirada, caja, tope=0.15):
    """¿Esa caja (x0, y0, x1, y1 en fracciones del cuadro) cae sobre algo escrito en la imagen? `mirada['letreros']`: las cajas de textos_imagen, que las ve sin IA ni tarjeta."""
    area = lambda c: max(0.0, c[2] - c[0]) * max(0.0, c[3] - c[1])
    for c in (mirada or {}).get('letreros') or []:
        comun = area((max(c[0], caja[0]), max(c[1], caja[1]), min(c[2], caja[2]), min(c[3], caja[3])))
        if comun > tope * max(1e-6, min(area(c), area(caja))):
            return True
    return False


def letrero_detras(mirada, a, z):
    """¿La palabra que pasara por detrás de la persona entre esos segundos se leería encima de un cartel? Va a la altura de su coronilla."""
    if any(a < y and x < z for x, y in letreros(mirada)):
        return True
    p = (en(mirada, a) or {}).get('persona') if (mirada or {}).get('momentos') else None
    return pisa_letrero(mirada, (0.1, p[1] - 0.16, 0.9, p[1] + 0.06) if p else (0.1, 0.14, 0.9, 0.40))


def silencio(mirada, a, b):
    """¿El tramo [a, b] cae (en su mayor parte) donde la imagen ya lo cuenta todo?"""
    a, b = float(a), max(float(b), float(a) + 1e-3)
    return sum(max(0.0, min(b, y) - max(a, x)) for x, y in (mirada or {}).get('silencios') or []) > 0.5 * (b - a)


def cabezas(caras, cuerpos):
    """Las caras, más la cabeza (a ojo: arriba y al centro del cuerpo) de quien sale entero y tan pequeño que el detector de caras no lo ve."""
    out = [list(c[:4]) for c in caras or []]
    for p in cuerpos or []:
        w, h = p[2] - p[0], p[3] - p[1]
        if h > 0.12 and h > 1.1 * w and not any(_cubre(p, c) > 0.5 for c in caras or []):
            out.append([p[0] + 0.28 * w, p[1], p[2] - 0.28 * w, p[1] + 0.16 * h])
    return out


def tapa(mirada, caja, a, b):
    """Qué parte de la cara, de una mano (o del producto) que se ve en [a, b] quedaría debajo de `caja` ([x0, y0, x1, y1] de 0 a 1): 0 = nada, 1 = entera."""
    peor = 0.0
    for m in (mirada or {}).get('momentos') or []:
        if m['fin'] > float(a) and m['ini'] < float(b):
            for c in cabezas(m.get('caras'), [m['persona']] if m.get('persona') else [])[:3] + ([m['objeto']] if m.get('objeto') else []) + [q['caja'] for q in m.get('manos') or []]:
                peor = max(peor, _cubre(caja, c))
    return round(peor, 3)


def _area(c):
    return max(0.0, c[2] - c[0]) * max(0.0, c[3] - c[1])


def _cubre(caja, c):
    """La parte de `c` que tapa `caja`."""
    x = max(0.0, min(caja[2], c[2]) - max(caja[0], c[0]))
    y = max(0.0, min(caja[3], c[3]) - max(caja[1], c[1]))
    return x * y / max(1e-6, _area(c))


def _iou(a, b):
    comun = _cubre(a, b) * _area(b)
    return comun / max(1e-6, _area(a) + _area(b) - comun)


# ------------------------------------------------------------------------------------------------------------------------------ qué fotogramas
def instantes(duracion, cortes=None, n_max=N_MAX):
    """[(ini, fin, t)]: el video partido por sus cortes (los planos cortos se juntan, los largos se reparten) y el segundo que se mira de cada trozo."""
    dur = max(0.2, float(duracion or 0.0))
    limites = [0.0]
    for c in sorted(float(x[0] if isinstance(x, (list, tuple)) else x) for x in cortes or []):
        if c - limites[-1] >= 0.5 and dur - c >= 0.4:
            limites.append(c)
    trozos = list(zip(limites, limites[1:] + [dur]))
    while len(trozos) > n_max:                               # (un montaje muy cortado: el plano más corto se une al vecino más corto)
        k = min(range(len(trozos)), key=lambda i: trozos[i][1] - trozos[i][0])
        j = k - 1 if k and (k == len(trozos) - 1 or trozos[k - 1][1] - trozos[k - 1][0] <= trozos[k + 1][1] - trozos[k + 1][0]) else k + 1
        a, b = min(j, k), max(j, k)
        trozos[a:b + 1] = [(trozos[a][0], trozos[b][1])]
    quiero = min(n_max, max(N_MIN, int(round(dur / 3.5)))) if dur >= 8 else max(2, int(round(dur / 1.2)))
    while len(trozos) < quiero:
        k = max(range(len(trozos)), key=lambda i: trozos[i][1] - trozos[i][0])
        a, b = trozos[k]
        if b - a < 1.0:
            break
        trozos[k:k + 1] = [(a, (a + b) / 2.0), ((a + b) / 2.0, b)]
    return [(round(a, 3), round(b, 3), round((a + b) / 2.0, 3)) for a, b in trozos]


def _firma(video):
    """Lo que hace distinto a este archivo (ruta, tamaño y fecha), o None si no está."""
    try:
        st = os.stat(str(video))
    except OSError:
        return None
    return hashlib.sha1(f'{os.path.normcase(os.path.abspath(str(video)))}|{st.st_size}|{st.st_mtime_ns}|v{VERSION}'.encode('utf-8')).hexdigest()[:24]


def _tamano(alto, ancho, huecos):
    """El tamaño con que Gemma mira una imagen de alto × ancho gastando como mucho `huecos` (la cuenta de su procesador)."""
    k = (huecos * PATRON * PATRON / float(alto * ancho)) ** 0.5
    return max(PATRON, int(alto * k // PATRON) * PATRON), max(PATRON, int(ancho * k // PATRON) * PATRON)


def _a(img, alto, ancho, metodo=None):
    from PIL import Image
    return np.asarray(Image.fromarray(img).resize((int(ancho), int(alto)), metodo or Image.LANCZOS))


# ------------------------------------------------------------------------------------------------------------------------------ lo que se mide
def _colores(img, caras):
    """(dominantes en hex, color vivo o '', claridad 0–1, ¿cálida?) de un fotograma pequeño."""
    from PIL import Image
    ch = _a(img, 96, max(24, int(round(96 * img.shape[1] / img.shape[0]))))
    luz = float((ch @ np.array([0.2126, 0.7152, 0.0722])).mean() / 255.0)
    calida = float(ch[..., 0].mean()) - float(ch[..., 2].mean()) > 9.0
    q = Image.fromarray(ch).quantize(10, method=Image.Quantize.MEDIANCUT)
    pal, n = np.array(q.getpalette()[:30], np.float32).reshape(-1, 3), np.bincount(np.asarray(q).ravel(), minlength=10)
    dominantes = [(int(n[k]) / float(n.sum()), tuple(int(v) for v in pal[k])) for k in np.argsort(-n)[:6] if n[k]]
    r = ch.astype(np.float32) / 255.0
    mx, mn = r.max(axis=2), r.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-3), 0.0)
    h = _tono(r, mx, mn)
    vivo = (sat > 0.5) & (mx > 0.35) & ~((h > 8) & (h < 42) & (sat < 0.72))          # (la piel y la madera no son «el color» del video)
    for x0, y0, x1, y1 in caras or []:
        vivo[int(y0 * ch.shape[0]):int(y1 * ch.shape[0]) + 1, int(x0 * ch.shape[1]):int(x1 * ch.shape[1]) + 1] = False
    acento = None
    if vivo.mean() > 0.012:
        cubos = np.bincount((h[vivo] // 20).astype(int), weights=(sat * mx)[vivo], minlength=18)
        k = int(cubos.argmax())
        suyo = vivo & ((h // 20).astype(int) == k)
        acento = (float(suyo.mean()), tuple(int(v) for v in np.median(ch[suyo], axis=0)))
    return dominantes, acento, luz, calida


def _tono(r, mx, mn):
    d = np.maximum(mx - mn, 1e-4)
    h = np.where(mx == r[..., 0], (r[..., 1] - r[..., 2]) / d % 6, np.where(mx == r[..., 1], (r[..., 2] - r[..., 0]) / d + 2, (r[..., 0] - r[..., 1]) / d + 4))
    return h * 60.0


def _hex(c):
    return '#%02X%02X%02X' % tuple(c)


PESO_CUERPO = 0.4                        # encima del pecho sí se puede poner algo; encima de una cara, no


def _huecos(img, cuerpo, caras):
    """Cuánto de cada banda del cuadro queda libre: una cara la ocupa entera; el cuerpo, a medias; y también cuenta lo revuelto que esté el fondo (sobre
    uno liso se lee mejor)."""
    gris = _a(img, 96, 96).astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32)
    borde = np.abs(np.diff(gris, axis=0))[:, :95] + np.abs(np.diff(gris, axis=1))[:95]
    salen = {}
    for nombre, (x0, y0, x1, y1) in BANDAS.items():
        ocupado = np.zeros((40, 40), np.float32)
        for c, peso in [(cuerpo, PESO_CUERPO)] * bool(cuerpo) + [(f, 2.0) for f in caras]:
            a, b = (np.array([c[0], c[2]]) - x0) / (x1 - x0) * 40, (np.array([c[1], c[3]]) - y0) / (y1 - y0) * 40
            ocupado[max(0, int(b[0])):max(0, int(np.ceil(b[1]))), max(0, int(a[0])):max(0, int(np.ceil(a[1])))] = peso
        lio = float(borde[int(y0 * 95):int(y1 * 95), int(x0 * 95):int(x1 * 95)].mean())
        salen[nombre] = round(max(0.0, 1.0 - float(ocupado.mean()) - min(0.35, max(0.0, lio - 6.0) / 60.0)), 2)
    return salen


def _manos(img, PE, caras, cuerpos):
    """Las manos de las dos personas más grandes, buscadas en su torso (en el cuadro entero son demasiado pequeñas). [] si no hay modelos o no se ven."""
    palma, puntos = PE.ruta_modelo_detector('palm_detection_mediapipe_2023feb.onnx'), PE.ruta_modelo_detector('handpose_estimation_mediapipe_2023feb.onnx')
    if palma is None or puntos is None:
        return []
    forma, zonas = img.shape[1] / float(img.shape[0]), []
    for c in sorted(cuerpos, key=lambda p: -_area(p))[:2] or [[c[0] - 2.2 * (c[2] - c[0]), c[1], c[2] + 2.2 * (c[2] - c[0]), 1.0] for c in caras[:2]]:
        w, h = c[2] - c[0], c[3] - c[1]
        lado, cx, y0 = max(1.3 * w, 0.5 * h / forma), (c[0] + c[2]) / 2.0, c[1] + 0.12 * h        # (cuadrada en píxeles: `lado` del ancho, lado · forma del alto)
        zonas.append([cx - lado / 2.0, y0, cx + lado / 2.0, y0 + lado * forma])
    if not zonas:
        return []
    try:
        import motor_compat
        return [{'caja': m[:4], 'punta': m[5:7], 'senala': bool(m[9])} for m in motor_compat.manos(img, palma, puntos, zonas) if _area(m[:4]) >= 0.0008]
    except Exception:
        return []


def medir_foto(img):
    """Lo que se mide de un fotograma RGB sin ninguna IA grande (caras, personas, cosas, colores y huecos). Lo que falle va vacío."""
    import edicion_pro_persona as PE
    alto, ancho = img.shape[:2]
    try:
        caras = sorted(([round(float(v), 3) for v in f[:4]] for f in PE.caras(img) or []), key=lambda c: -_area(c))
    except Exception:
        caras = []
    try:
        cuerpos = [[round(float(v), 3) for v in f[:4]] for f in PE.cuerpos(img) or []]
    except Exception:
        cuerpos = []
    cosas = []
    try:
        import motor_compat
        ruta = PE.ruta_modelo_detector(PE.MODELO_CUERPOS)
        if ruta is not None:
            k = min(1.0, PE.LADO_CUERPOS / float(max(alto, ancho)))
            for f in motor_compat.objetos(_a(img, max(1, round(alto * k)), max(1, round(ancho * k))), ruta, umbral=UMBRAL_COSA):
                if int(f[5]) in _COSAS and _area(f[:4]) >= 0.01:
                    cosas.append([[round(float(v), 3) for v in f[:4]], float(f[4]), int(f[5])])
    except Exception:
        cosas = []
    persona = None
    manos = _manos(img, PE, caras, cuerpos)
    if caras:
        c = caras[0]
        w, h = c[2] - c[0], c[3] - c[1]
        persona = next((p for p in sorted(cuerpos, key=lambda p: -_area(p)) if _cubre(p, c) > 0.6), None)
        if persona is None:                                  # (solo la cara: los hombros y el pecho, a ojo)
            persona = [max(0.0, c[0] - w), max(0.0, c[1] - 0.35 * h), min(1.0, c[2] + w), min(1.0, c[3] + 3.2 * h)]
    elif cuerpos:
        persona = max(cuerpos, key=_area)
        persona = persona if _area(persona) >= 0.03 else None
    cara = caras[0][3] - caras[0][1] if caras else 0.0
    plano = 'sin_persona' if persona is None else 'cerca' if cara >= 0.2 else 'medio' if cara >= 0.085 else 'entero'
    dominantes, acento, luz, calida = _colores(img, caras)
    return {'plano': plano, 'caras': caras[:4], 'persona': [round(float(v), 3) for v in persona] if persona else None, 'cosas': cosas[:6], 'cuerpos': len(cuerpos), 'manos': manos,
            'huecos': _huecos(img, persona, caras[:4]), 'dominantes': dominantes, 'acento': acento, 'luz': round(luz, 3), 'calida': calida}


# ------------------------------------------------------------------------------------------------------------------------------ mirar por adelantado
_ADELANTO = {}                           # firma → {'hilo', 'trozos', 'fotos', 'medidas', 'cortes'} (lo del último video)
_CERROJO = threading.Lock()


def _duracion(video):
    try:
        import av
        with av.open(str(video)) as c:
            return float(c.duration / 1e6) if c.duration else 0.0
    except Exception:
        return 0.0


def _con_imagen(video):
    try:
        import av
        with av.open(str(video)) as c:
            return bool(c.streams.video)
    except Exception:
        return False


def _archivo(nombre, *huella):
    import ia_texto
    return ia_texto._carpeta_cache() / f'{nombre}_{hashlib.sha1("|".join(str(h) for h in huella).encode("utf-8")).hexdigest()}.json'


def _leer(archivo):
    try:
        import archivos_seguros
        return archivos_seguros.leer_json(archivo, None)
    except Exception:
        return None


def _escribir(archivo, datos):
    try:
        import archivos_seguros
        archivos_seguros.escribir_json(archivo, datos)
    except Exception:
        pass


def _fuentes(video):
    """[(desde, hasta, archivo, segundo del archivo en `desde`)]: de dónde sale la imagen de cada segundo de `video`. Un video: él mismo. El audio del timeline
    abierto de Resolve: los clips de V1 que dejó Detectar Video (o, con los scripts de antes, el más largo). [] = no hay nada que ver."""
    if _con_imagen(video):
        return [(0.0, 1e9, str(video), 0.0)]
    try:
        import posiciones_pro
        import resolve_bridge
        d = resolve_bridge.video_detectado() or {}
        fps, ini, out = float(d.get('fps') or 0), float(d.get('mark_in') or d.get('timeline_start_frame') or 0), []
        if posiciones_pro.clave_video(d.get('video_path') or '') != posiciones_pro.clave_video(str(video)):
            return []
        for c in d.get('v1') or []:
            if fps > 0 and c.get('ruta') and Path(str(c['ruta'])).is_file() and _con_imagen(c['ruta']):
                a = (float(c['inicio']) - ini) / fps
                out.append((round(a, 3), round(a + float(c['dur']) / fps, 3), str(c['ruta']), float(c.get('desde') or 0.0)))
        if out:
            return out
        img, desde, _dur = posiciones_pro.fuente_imagen(str(video), duracion=False)
        return [(0.0, 1e9, str(img), float(desde))] if img and _con_imagen(img) else []
    except Exception:
        return []


def _foto(fuentes, t):
    import edicion_pro_persona as PE
    f = next((f for f in fuentes or [] if f[0] <= t < f[1]), None)
    img = PE.fotograma(f[2], f[3] + t - f[0]) if f else None
    if img is None:
        return None
    alto, ancho = _tamano(img.shape[0], img.shape[1], HUECOS_G)
    return _a(img, alto, ancho)


def _preparar(video, caja):
    """Cortes, fotogramas y medidas (en un hilo mientras se transcribe). Lo medido queda guardado: repetir GO no vuelve a leer el video."""
    try:
        caja['fuentes'] = fuentes = _fuentes(video)
        if not fuentes:
            return
        firma = _firma(video)
        try:
            import cortes_cache
            if len(fuentes) == 1:
                corre = fuentes[0][0] - fuentes[0][3]
                caja['cortes'] = [(float(c[0]) + corre, *c[1:]) if isinstance(c, (list, tuple)) else float(c) + corre for c in cortes_cache.limites(fuentes[0][2]) or []]
            else:
                caja['cortes'] = [(f[0], 1.0) for f in fuentes if f[0] > 0]
        except Exception:
            caja['cortes'] = []
        caja['trozos'] = instantes(_duracion(video), caja['cortes'])
        archivo = _archivo('vista', firma, caja['trozos'], [f[2:] for f in fuentes])
        guardado = _leer(archivo)
        if isinstance(guardado, dict) and len(guardado.get('medidas') or []) == len(caja['trozos']):
            caja['medidas'] = guardado['medidas']
            _subtitulos(video, None)                                       # (queda guardado: mirar() ya lo encuentra hecho)
            return
        from concurrent.futures.thread import ThreadPoolExecutor
        with ThreadPoolExecutor(3, thread_name_prefix='mirada') as p:
            caja['fotos'] = list(p.map(lambda x: _foto(fuentes, x[2]), caja['trozos']))
        caja['medidas'] = [medir_foto(f) if f is not None else None for f in caja['fotos']]
        if any(caja['medidas']):
            _escribir(archivo, {'medidas': caja['medidas']})
        _subtitulos(video, None)
    except Exception:
        caja['error'] = True
        _registrar('mirar el video')


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'La mirada · {que}')
    except Exception:
        pass


def adelantar(video):
    """Empieza a leer y medir el video en segundo plano (GO lo llama al arrancar: se hace mientras la voz se transcribe). Vuelve al momento."""
    firma = _firma(video) if video else None
    if firma is None:
        return None
    with _CERROJO:
        caja = _ADELANTO.get(firma)
        if caja is None:
            _ADELANTO.clear()                                # (los fotogramas de un solo video a la vez en memoria)
            caja = _ADELANTO[firma] = {'trozos': [], 'fotos': None, 'medidas': None, 'cortes': None}
            caja['hilo'] = threading.Thread(target=_preparar, args=(str(video), caja), daemon=True, name='mirada')
            caja['hilo'].start()
    return caja


def soltar():
    """Suelta los fotogramas guardados en memoria."""
    with _CERROJO:
        _ADELANTO.clear()


# ------------------------------------------------------------------------------------------------------------------------------ juntarlo todo
_NUMERO = re.compile(r'\d|^(dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|quince|veinte|treinta|cuarenta|cincuenta|cien|ciento|mil|millon|millones|two|three|four|five|'
                     r'six|seven|eight|nine|ten|hundred|thousand|million|dois|tres|quatro|seis|sete|oito|nove|dez|cem)$')
_POCOS = {'dos', 'tres', 'two', 'three', 'dois'}
_LISTA = {'primero', 'segundo', 'tercero', 'primera', 'segunda', 'pasos', 'paso', 'razones', 'errores', 'claves', 'consejos', 'tips', 'trucos', 'reglas', 'formas', 'motivos',
          'first', 'second', 'third', 'steps', 'reasons', 'mistakes', 'ways', 'primeiro', 'passos', 'dicas'}


def _plano(t):
    return ''.join(c for c in unicodedata.normalize('NFD', str(t).lower()) if unicodedata.category(c)[0] in 'LN')


def dato(texto):
    """¿Eso que se dice trae algo que se pueda dibujar (una cifra, una lista)?"""
    ws = str(texto).split()
    for k, w in enumerate(ws):
        p = _plano(w)
        if p in _POCOS and (k + 1 == len(ws) or not w[-1:].isalnum()):       # («de los dos.» no cuenta nada; «tres razones», sí)
            continue
        if p and (_NUMERO.search(p) or p in _LISTA):
            return True
    return False


def dicho_en(palabras, a, b):
    return ' '.join(str(p.get('word') or '').strip() for p in palabras or [] if p.get('start') is not None and float(p['start']) < b and float(p.get('end') or p['start']) > a).strip()


def _npz(prefijo, listas):
    """{letra: [arrays]} → un .npz temporal (lo borra quien lo pide)."""
    fd, ruta = tempfile.mkstemp(prefix=f'cinecaptions_{prefijo}_', suffix='.npz')
    os.close(fd)
    np.savez(ruta, **{f'{letra}{k}': a for letra, arrs in listas.items() for k, a in enumerate(arrs)})
    return ruta


def _preguntar_vista(video, caja, dichos, idioma, estado):
    import ia_texto
    if not (ia_texto.disponible() and caja.get('trozos')):
        return None
    ruta = []

    def datos():
        fotos = caja.get('fotos') or [_foto(caja.get('fuentes'), t) for _a0, _b0, t in caja['trozos']]
        if any(f is None for f in fotos):
            raise RuntimeError('hay fotogramas que no se pueden leer')
        ruta.append(_npz('mirar', {'g': fotos, 'p': [_a(f, *_tamano(f.shape[0], f.shape[1], HUECOS_P)) for f in fotos]}))
        return {'imagenes': ruta[0], 'dicho': dichos, 'generos': list(ia_texto.CATEGORIAS), 'ambientes': list(ia_texto.TONOS)}
    try:
        return ia_texto.preguntar('mirar', datos, [_firma(video), caja['trozos'], dichos], 'fotogramas', 'Cargando la IA que mira tu video…', estado, ojos=True,
                                  idioma=idioma, decir='mirar el video')
    except Exception:
        _registrar('la IA que ve')
        return None
    finally:
        for r in ruta:
            Path(r).unlink(missing_ok=True)


def _de_un_tramo(trozo, med, ia, dicho, voto):
    """Un momento de la mirada: lo medido + lo que dijo la IA de ese fotograma (`ia`, {} sin ella). `voto`: 'motion' / 'silencio' / '' de la IA del video."""
    a, b, t = trozo
    med = med or {'plano': 'sin_persona', 'caras': [], 'persona': None, 'cosas': [], 'cuerpos': 0, 'manos': [], 'huecos': dict.fromkeys(BANDAS, 0.0)}
    cosa = max((c for c in med['cosas'] if not (med['persona'] and _iou(c[0], med['persona']) > 0.55)), key=lambda c: c[1] * _area(c[0]) ** 0.5, default=None)
    tipo_med, nombre = _COSAS[cosa[2]] if cosa else ('', '')
    tipo = ia.get('tipo') or (tipo_med if cosa and (med['plano'] in ('sin_persona', 'entero') or _area(cosa[0]) > 0.2) else '')
    if med['plano'] in ('cerca', 'medio') and tipo in ('', 'lugar', 'evento') and not ia:
        tipo = 'hablando'
    objeto, ensena = None, ''
    if ia.get('ensena'):
        ensena, objeto = ia['ensena'], ia.get('caja')
        if objeto and not (0.015 <= _area(objeto) <= 0.8):                         # (una caja de todo el cuadro no señala nada)
            objeto = None
        if objeto and med['persona'] and _iou(objeto, med['persona']) > 0.55:       # (la IA a veces encuadra a la persona)
            objeto = None
    if objeto is None and cosa and tipo_med in ('comida', 'producto', 'pantalla') and _area(cosa[0]) >= 0.02:
        objeto, ensena = cosa[0], ensena or nombre
    if not ensena and cosa and med['plano'] in ('sin_persona', 'entero'):
        ensena = nombre
    huecos = dict(med['huecos'])
    if objeto:
        for n, banda in BANDAS.items():
            huecos[n] = round(max(0.0, huecos[n] - _cubre(objeto, banda)), 2)
    mejor = max(huecos, key=huecos.get)
    escenico = tipo in ESCENICOS and (med['plano'] in ('sin_persona', 'entero') or bool(objeto and _area(objeto) > 0.1)) or (med['plano'] == 'sin_persona' and tipo != 'pantalla')
    tiene = dato(dicho)
    if escenico and not tiene and (voto != 'motion' or med['plano'] == 'sin_persona'):
        pide, porque = 'silencio', f'se ve {ensena or ia.get("ve") or "el plano entero"}'
    elif voto == 'silencio' and not tiene and tipo != 'hablando':
        pide, porque = 'silencio', ia.get('ve') or 'la imagen ya lo cuenta'
    elif huecos[mejor] >= 0.4 and (tiene or voto == 'motion') and not escenico:
        pide, porque = 'motion', 'dice un dato' if tiene else 'lo que dice se entiende mejor dibujado'
    else:
        pide, porque = '', ''
    return {'ini': a, 'fin': b, 't': t, 'plano': med['plano'], 'tipo': tipo or 'otro', 'caras': med['caras'], 'persona': med['persona'], 'huecos': huecos,
            'hueco': mejor if huecos[mejor] >= 0.45 else '', 've': ia.get('ve') or '', 'ensena': ensena, 'objeto': objeto, 'manos': med.get('manos') or [], 'texto': bool(ia.get('texto')), 'pide': pide, 'porque': porque}


def _tipo_del_video(momentos):
    """Sin la IA que ve: la clase de video por lo que ocupa más tiempo."""
    tiempo, total, dos = {}, 0.0, 0.0
    for m in momentos:
        d = m['fin'] - m['ini']
        total += d
        tiempo[m['tipo']] = tiempo.get(m['tipo'], 0.0) + d
        dos += d if len([c for c in m['caras'] if _area(c) > 0.004]) >= 2 else 0.0
    if not total:
        return 'otro'
    if dos > 0.5 * total:
        return 'entrevista'
    gana = max(tiempo, key=tiempo.get)
    return gana if tiempo[gana] >= 0.35 * total else 'otro'


def _unir(tramos, hueco=0.3):
    out = []
    for a, b in sorted(tramos):
        if out and a - out[-1][1] <= hueco:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _paleta(medidas):
    """(colores del video sin tonos repetidos, su color vivo o '', claridad, ¿cálido?)."""
    peso, vivos = {}, {}
    for m in medidas:
        for parte, c in m['dominantes']:
            k = next((x for x in peso if sum((p - q) ** 2 for p, q in zip(x, c)) < 42 ** 2), tuple(c))
            peso[k] = peso.get(k, 0.0) + parte
        if m['acento']:
            parte, c = m['acento']
            k = next((x for x in vivos if sum((p - q) ** 2 for p, q in zip(x, c)) < 70 ** 2), tuple(c))
            vivos[k] = vivos.get(k, 0.0) + parte
    n = max(1, len(medidas))
    vivo = max(vivos, key=vivos.get) if vivos else None
    return ([_hex(c) for c in sorted(peso, key=lambda c: -peso[c])[:5]], _hex(vivo) if vivo and vivos[vivo] / n > 0.015 else '',
            round(sum(m['luz'] for m in medidas) / n, 2), sum(1 for m in medidas if m['calida']) > n / 2.0)


VACIA = {'v': 1, 'fuente': 'ligera', 'tipo': 'otro', 'genero': '', 'ambiente': '', 'resumen': '', 'luz': 0.5, 'calida': False, 'colores': [], 'acento': '', 'persona': 0.0,
         'momentos': [], 'silencios': [], 'destacar': [], 'oido': {}, 'subtitulos': {}, 'segundos': 0.0}


def mirar(video, palabras, duracion=None, idioma='es', al_estado=None, con_ia=True, con_oido=True):
    """La mirada de `video` (ver la forma en la cabecera). `palabras` = [{'word', 'start', 'end'}] en segundos del archivo (si después se quitan
    las pausas, al_montaje). En el hilo de GO, nunca en el de la interfaz. Nunca lanza."""
    t0 = time.time()
    mirada = {k: (v.copy() if isinstance(v, (list, dict)) else v) for k, v in VACIA.items()}
    try:
        caja = adelantar(video)
        if caja:
            caja['hilo'].join(180)
        trozos, medidas = (caja or {}).get('trozos') or [], (caja or {}).get('medidas') or []
        if con_oido:
            mirada['oido'] = escuchar(video, palabras, idioma, al_estado, con_ia)
        if trozos and medidas:
            dichos = [dicho_en(palabras, a, b) for a, b, _t in trozos]
            vio = _preguntar_vista(video, caja, dichos, idioma, al_estado) if con_ia else None
            fotos, todo = (vio or {}).get('fotogramas') or [], (vio or {}).get('video') or {}
            votos = {**{k: 'motion' for k in (todo.get('motion') or [])[:max(1, len(trozos) // 3)] if dato(dichos[k])},
                     **{k: 'motion' for k in [k for k in todo.get('motion') or [] if not dato(dichos[k]) and len(dichos[k].split()) >= 4][:2]
                        if todo.get('ambiente') not in ('serio', 'calmado') and todo.get('genero') not in ('boda', 'familia')},
                     **{k: 'silencio' for k in (todo.get('silencio') or [])[:max(1, len(trozos) // 3)]}}
            mirada['momentos'] = ms = [_de_un_tramo(tr, medidas[k], fotos[k] if k < len(fotos) else {}, dichos[k], votos.get(k, '')) for k, tr in enumerate(trozos)]
            buenas = [m for m in medidas if m]
            mirada['colores'], mirada['acento'], mirada['luz'], mirada['calida'] = _paleta(buenas)
            mirada['persona'] = round(sum(1 for m in buenas if m['persona']) / max(1, len(buenas)), 2)
            por_tiempo = _tipo_del_video(ms)
            mirada['tipo'] = por_tiempo if por_tiempo in ('hablando', 'entrevista') and mirada['persona'] > 0.8 else (todo.get('tipo') or por_tiempo)
            mirada['genero'], mirada['ambiente'], mirada['resumen'] = (todo.get(k) or '' for k in ('genero', 'ambiente', 'resumen'))
            mirada['silencios'] = _unir([m['ini'], m['fin']] for m in ms if m['pide'] == 'silencio')
            orden = {k: n for n, k in enumerate(todo.get('motion') or [])}
            con = sorted((k for k, m in enumerate(ms) if m['pide'] == 'motion'), key=lambda k: (not dato(dichos[k]), orden.get(k, 99), k))
            mirada['destacar'] = [ms[k]['t'] for k in con]
            mirada['fuente'] = 'gemma4' if fotos else 'ligera'
        mirada['subtitulos'] = _subtitulos(video, palabras)
    except Exception:
        _registrar('juntar lo que se ve')
    mirada['segundos'] = round(time.time() - t0, 1)
    return mirada


ENTERO = 0.6             # (los que salen palabra a palabra no están en cada fotograma: cuatro videos subtitulados enteros dieron 0.71–0.87; sin subtítulos, 0)


def _subtitulos(video, palabras):
    """Los captions que el video ya trae puestos: {'parte', 'altura'}, o {} (no trae, no hay modelo o solo se tiene su audio)."""
    try:
        if not _con_imagen(video):
            return {}
        import textos_imagen
        r = textos_imagen.del_video(video)
        if not r.get('captions') or not r.get('vistos'):
            return {}
        hablando = [c for t, c in r['vistos'] if any(float(p['start']) - 0.3 <= t <= float(p.get('end') or p['start']) + 0.3 for p in palabras or [])]
        hay = hablando or [c for _t, c in r['vistos']]
        y = (r['captions'][1] + r['captions'][3]) / 2.0
        return {'parte': round(sum(1 for c in hay if c) / float(len(hay)), 2), 'altura': 'arriba' if y < 0.36 else 'medio' if y < 0.6 else 'abajo'}
    except Exception:
        _registrar('los subtítulos que ya trae')
        return {}


def trae_subtitulos(mirada):
    """¿El video ya viene subtitulado entero? (Se dice; no se decide nada por el usuario.)"""
    return float(((mirada or {}).get('subtitulos') or {}).get('parte') or 0.0) >= ENTERO


def al_montaje(mirada, segmentos):
    """Una copia con los tiempos del archivo pasados a los del video con las pausas quitadas (pausas.calcular; lo que cae en una pausa quitada se va)."""
    import copy

    import pausas
    mirada = copy.deepcopy(mirada)

    def mapa(t):
        r = pausas.remapear_palabras([{'word': 'x', 'start': float(t), 'end': float(t) + 0.02}], segmentos)
        return float(r[0]['start']) if r else None
    quedan = []
    for m in mirada['momentos']:
        a, b, t = mapa(m['ini'] + 0.01), mapa(m['fin'] - 0.03), mapa(m['t'])
        if a is not None and b is not None and b > a:
            quedan.append(dict(m, ini=round(a, 3), fin=round(b, 3), t=round(t if t is not None else (a + b) / 2.0, 3)))
    mirada['momentos'] = quedan
    mirada['silencios'] = _unir([m['ini'], m['fin']] for m in quedan if m['pide'] == 'silencio')
    mirada['destacar'] = [x for x in (mapa(t) for t in mirada['destacar']) if x is not None]
    if mirada['oido'].get('risas'):
        mirada['oido']['risas'] = [round(x, 2) for x in (mapa(t) for t in mirada['oido']['risas']) if x is not None]
    return mirada


# ------------------------------------------------------------------------------------------------------------------------------ escuchar
SR = 16000
TROZO_S, TROZOS = 8.0, 6                 # lo que oye la IA: hasta 6 trozos de 8 s
MAX_AUDIO_S = 900.0


def leer_audio(video, tope=MAX_AUDIO_S):
    """El sonido del video en mono a 16 kHz (float32), o None."""
    try:
        import av
        with av.open(str(video)) as c:
            if not c.streams.audio:
                return None
            r, partes, n = av.AudioResampler('fltp', 'mono', SR), [], 0
            for f in c.decode(audio=0):
                for x in r.resample(f):
                    partes.append(x.to_ndarray()[0])
                    n += len(partes[-1])
                if n > tope * SR:
                    break
        return np.concatenate(partes).astype(np.float32) if partes else None
    except Exception:
        return None


def _db(x):
    return 20.0 * np.log10(np.maximum(x, 1e-6))


def medir_oido(y, palabras):
    """Lo que se mide del sonido: energía de la voz (ritmo y cuánto sube y baja), si hay algo sonando debajo y dónde podría haber risas."""
    paso = int(0.05 * SR)
    n = len(y) // paso
    if n < 10:
        return {'fuente': 'medida', 'energia': 0.0, 'emocion': '', 'risas': [], 'musica': None, 'ambiente': '', '_huecos': []}
    nivel = _db(np.sqrt((y[:n * paso].reshape(n, paso) ** 2).mean(axis=1)))
    habla = np.zeros(n, bool)
    ps = [(float(p['start']), float(p.get('end') or p['start'])) for p in palabras or [] if p.get('start') is not None]
    for a, b in ps:
        habla[int(a / 0.05):int(np.ceil(b / 0.05))] = True
    voz = float(np.median(nivel[habla])) if habla.any() else float(np.percentile(nivel, 80))
    callado = ~habla
    fondo = float(np.percentile(nivel[callado], 35)) if callado.sum() >= 8 else float(np.percentile(nivel, 5))
    hablado = sum(b - a for a, b in ps)
    ritmo = len(ps) / hablado if hablado > 1.0 else 0.0                    # palabras por segundo hablando (2 = despacio, 4,5 = de carrera)
    vaiven = float(np.std(nivel[habla])) if habla.sum() > 10 else 0.0
    energia = 0.0 if not ps else min(1.0, max(0.0, 0.62 * (ritmo - 1.9) / 2.4 + 0.38 * (vaiven - 3.0) / 6.0))
    huecos, k = [], 0                                                       # ratos sin palabras en los que SÍ suena algo fuerte
    while k < n:
        if callado[k]:
            j = k
            while j < n and callado[j]:
                j += 1
            if (j - k) * 0.05 >= 0.6 and float(np.percentile(nivel[k:j], 70)) > max(voz - 16.0, fondo + 9.0):
                huecos.append((round(k * 0.05, 2), round(j * 0.05, 2)))
            k = j
        else:
            k += 1
    bajo = voz - fondo
    return {'fuente': 'medida', 'energia': round(energia, 2), 'emocion': '', 'risas': [], 'musica': False if bajo > 32 or fondo < -55 else None,
            'ambiente': 'silencio' if bajo > 32 or fondo < -55 else 'ruido' if bajo < 14 else '', '_huecos': huecos}


def oir_sin_tarjeta(y, oido):
    """Risas, aplausos, música y silencio con YAMNet (en el procesador, décimas de segundo): completa lo medido."""
    try:
        import edicion_pro_persona as PE
        import motor_compat
        modelo = PE.ruta_modelo_detector('yamnet.fp16.onnx')
        s = motor_compat.sonidos(y, modelo) if modelo is not None else {}
        if not s.get('voz'):
            return oido
        n, media = len(s['voz']), {k: float(np.mean(v)) for k, v in s.items()}
        ts = []
        for k in range(n):
            if (s['risa'][k] >= 0.2 or s['aplauso'][k] >= 0.12 or s['publico'][k] >= 0.28) and (not ts or k * 0.48 - ts[-1] > 2.0):
                ts.append(round(k * 0.48 + 0.48, 2))
        oido['risas'] = ts
        con_musica = sum(1 for v in s['musica'] if v >= 0.25) / float(n)
        oido['musica'] = True if con_musica >= 0.3 else False if media['musica'] < 0.04 else oido['musica']
        oido['ambiente'] = 'publico' if media['publico'] + media['aplauso'] >= 0.07 else 'calle' if media['trafico'] + media['viento'] >= 0.15 else oido['ambiente']
    except Exception:
        _registrar('los sonidos')
    return oido


def _trozos_a_oir(dur, huecos):
    """Los segundos donde empieza cada trozo que oye la IA: repartidos por el video y donde suena algo sin que nadie hable (¿risas?)."""
    if dur <= TROZO_S:
        return [0.0]
    base = min(TROZOS - min(2, len(huecos)), max(2, int(np.ceil(dur / 20.0))))
    inicios = [k * (dur - TROZO_S) / max(1, base - 1) for k in range(base)]
    for a, b in sorted(huecos, key=lambda h: h[0] - h[1])[:2]:
        inicios.append(max(0.0, min(dur - TROZO_S, (a + b) / 2.0 - TROZO_S / 2.0)))
    return sorted({round(x, 1) for x in inicios})[:TROZOS]


def escuchar(video, palabras, idioma='es', al_estado=None, con_ia=True):
    """El campo 'oido' de la mirada: medido y, si la IA que oye está, lo que ella dice."""
    import ia_texto
    y = leer_audio(video)
    if y is None or not len(y):
        return {'fuente': 'medida', 'energia': 0.0, 'emocion': '', 'risas': [], 'musica': None, 'ambiente': 'silencio'}
    oido = medir_oido(y, palabras)
    huecos, dur = oido.pop('_huecos'), len(y) / float(SR)
    inicios = _trozos_a_oir(dur, huecos)
    ruta = []

    def datos():
        ruta.append(_npz('escuchar', {'a': [y[int(a * SR):int((a + TROZO_S) * SR)] for a in inicios]}))
        return {'audio': ruta[0]}
    r = None
    if con_ia:
        try:
            r = ia_texto.preguntar('escuchar', datos, [_firma(video), inicios], 'trozos', 'Cargando la IA que escucha tu video…', al_estado, ojos=True, idioma=idioma,
                                   decir='escuchar el video')
        except Exception:
            _registrar('la IA que oye')
        finally:
            for f in ruta:
                Path(f).unlink(missing_ok=True)
    trozos = (r or {}).get('trozos') or []
    if not trozos:
        return oir_sin_tarjeta(y, oido)
    cuenta = {}
    for x in trozos:
        if x['emocion'] and x['emocion'] != 'neutra':
            cuenta[x['emocion']] = cuenta.get(x['emocion'], 0) + 1
    gana = max(cuenta, key=cuenta.get) if cuenta else ''
    energias = [x['energia'] for x in trozos if x['energia'] is not None and x['emocion']]
    if energias:
        oido['energia'] = round(0.5 * oido['energia'] + 0.5 * sum(energias) / len(energias), 2)
    con_risa = [a for a, x in zip(inicios, trozos) if x['risas']]
    oido.update(fuente='gemma4', emocion=gana if gana and cuenta[gana] >= max(1, len(trozos) / 3.0) else '',
                musica=sum(1 for x in trozos if x['musica']) >= max(1, len(trozos) / 2.0),
                risas=[next((round((h0 + h1) / 2.0, 2) for h0, h1 in huecos if a <= (h0 + h1) / 2.0 <= a + TROZO_S), round(a + TROZO_S / 2.0, 2)) for a in con_risa])
    fondos = [x['fondo'] for x in trozos if x['fondo']]
    if fondos:
        oido['ambiente'] = max(set(fondos), key=fondos.count)
    return oido
