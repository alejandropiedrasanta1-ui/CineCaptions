# CineCaptions · By Cinema Productions
# 1_codigo/camara_lenta.py — v6.14: el instante fuerte, a cámara lenta y sin tirones (RIFE inventa los cuadros que faltan).
"""
Ralentizar un video de 30 fps repitiendo cuadros da tirones. RIFE 4.25 lite (MIT, 23 MB: motor_compat.intermedios → 2_recursos/motor_compat/ia_extra.py) dibuja los de en
medio. La duración del video NO cambia y la voz no se corre: el tramo empieza y acaba en su sitio, acelera un poco, se frena en el instante fuerte y recupera (`curva`).

    buscar(video, palabras, dur)       [{'t0', 't1', 'nota'}]: huecos de 0,5–1,5 s sin una sola palabra, con movimiento y sin un corte de plano dentro
    grabar(video, t0, t1, …)           el tramo ya hecho, un clip al tamaño del timeline (con caché), o None
    en_el_plan(plan, op, info, …)      los clips para edicion_pro.aplicar ('graficos', capa «fondo»: encima del video y debajo de los captions)

DÓNDE LLEGA: es un clip ya grabado, así que se coloca igual en DaVinci Resolve (Free y Studio), en Premiere Pro y en el MP4 (edicion_pro_fuera). Se enciende con
`pro_camara_lenta` ('auto' | 'no'; de fábrica 'no'). Sin tarjeta, si un cuadro cuesta más de TOPE_CUADRO_S, se deja: nadie espera minutos por un segundo de video.
"""
from __future__ import annotations

import hashlib
import math
import os
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

VERSION = 1
MINIMO_S, MAXIMO_S = 0.5, 1.5
AIRE_S = 0.08                        # lo que se deja entre la voz y el tramo
CADA_S = 25.0                        # como mucho uno cada tanto
FRENA = 0.6                          # en el centro va a 1 − FRENA de su velocidad
TOPE_CUADRO_S = 1.2
MOVIMIENTO = 1.6                     # diferencia media entre cuadros (0–255, a 96 px) por debajo de la cual no pasa nada que valga la pena
PASO_S = 0.1


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Cámara lenta · {que}')
    except Exception:
        pass


def modelo():
    import edicion_pro_persona as PE
    return PE.ruta_modelo_detector('rife_v425lite.onnx')


def curva(u):
    """Qué parte del tramo original se ve cuando ha pasado la parte `u` (0–1): sale y llega a velocidad normal, 1,34× a los lados y 0,4× en el centro."""
    c = FRENA / (4.0 * math.pi)
    return u + c * (math.sin(2 * math.pi * u) - 0.5 * math.sin(4 * math.pi * u))


def huecos(palabras, dur, voz=None):
    """[(a, b)] sin voz: ni una palabra ni un tramo de Silero."""
    ocupado = sorted([(float(p['start']), float(p.get('end') or p['start'])) for p in palabras or [] if p.get('start') is not None] + [(float(a), float(b)) for a, b in voz or []])
    libres, t = [], 0.0
    for a, b in ocupado + [(float(dur), float(dur))]:
        if a - t >= MINIMO_S + 2 * AIRE_S:
            libres.append((round(t + AIRE_S, 3), round(a - AIRE_S, 3)))
        t = max(t, b)
    return libres


def cuadros_en(video, tiempos, lado=None):
    """(t, imagen RGB) de esos segundos (en orden), derechos y con el lado mayor a `lado` (None = como es). Los que están cerca se leen seguidos: saltar a cada uno
    volvía a descodificar desde el cuadro clave anterior (29 s para mirar 3 s de video)."""
    import av

    import render_sin_resolve as RSR
    from PIL import Image
    with av.open(str(video)) as c:
        v = c.streams.video[0]
        v.codec_context.thread_type = 'AUTO'
        derecho, inicio = RSR.LectorRGB(v), float((v.start_time or 0) * v.time_base)
        cuadros, pos, listo = None, -1e9, None
        for t in tiempos:
            if listo is not None and -0.05 <= t - pos <= 0.02:                # (se piden más seguidos que los cuadros del video: el mismo)
                yield float(t), listo
                continue
            if cuadros is None or not -0.02 <= t - pos <= 3.0:
                c.seek(int(max(0.0, t + inicio) / v.time_base), stream=v)
                cuadros = c.decode(v)
            for fr in cuadros:
                pos = float(fr.time) - inicio
                if pos >= t - 0.02:
                    im = derecho(fr)
                    k = 1.0 if not lado else min(1.0, lado / float(max(im.shape[:2])))
                    listo = np.ascontiguousarray(im) if k >= 1.0 else np.asarray(Image.fromarray(im).resize((max(1, int(im.shape[1] * k)), max(1, int(im.shape[0] * k))), Image.BILINEAR))
                    yield float(t), listo
                    break
            else:
                cuadros = None


def movimiento(video, a, b):
    """[(t, cuánto cambia el cuadro)] cada PASO_S entre a y b."""
    antes, salen = None, []
    for t, im in cuadros_en(video, np.arange(a, b, PASO_S), 96):
        g = im.astype(np.float32).mean(axis=2)
        if antes is not None:
            salen.append((float(t), float(np.abs(g - antes).mean())))
        antes = g
    return salen


def elegir(huecos_, medir_, dur, evita=()):
    """Los mejores tramos de esos huecos (en uno largo, donde más se mueve). medir_(a, b) → [(t, movimiento)]."""
    cands = []
    for a, b in huecos_:
        mov = medir_(a, b)
        if len(mov) < 3:
            continue
        t, v, largo = np.array([x for x, _m in mov]), np.array([m for _t, m in mov]), min(MAXIMO_S, b - a)
        for t0 in np.arange(a, b - largo + 1e-6, PASO_S):
            suyos = v[(t > t0) & (t <= t0 + largo + 1e-6)]
            if len(suyos) < 3 or float(np.mean(suyos)) < MOVIMIENTO:
                continue
            if float(suyos.max()) > max(18.0, 6.0 * float(np.median(suyos))):          # (un salto así es un corte de plano: RIFE mezclaría los dos)
                continue
            if not any(x < t0 + largo and y > t0 for x, y in evita):
                cands.append({'t0': round(float(t0), 3), 't1': round(float(t0) + largo, 3), 'nota': round(float(np.mean(suyos)), 2)})
    salen = []
    for c in sorted(cands, key=lambda c: -c['nota']):
        if len(salen) < max(1, int(dur // CADA_S)) and all(abs(c['t0'] - s['t0']) >= CADA_S * 0.6 for s in salen):
            salen.append(c)
    return sorted(salen, key=lambda c: c['t0'])


def buscar(video, palabras, dur, evita=(), voz=None):
    try:
        return elegir(huecos(palabras, dur, voz), lambda a, b: movimiento(video, a, b), dur, evita)
    except Exception:
        _registrar('buscar el instante')
        return []


def receta(n, fps, fps_v, largo):
    """De cada cuadro de salida: (cuadro original i, cuánto falta para el i + 1)."""
    ultimo = largo * fps_v
    r = []
    for k in range(n):
        p = min(ultimo, max(0.0, curva(k / float(n)) * largo * fps_v))
        i, f = int(p), p - int(p)
        r.append((i, 0.0) if f < 0.04 else (i + 1, 0.0) if f > 0.96 else (i, f))
    return r


def grabar(video, t0, t1, ancho, alto, fps, carpeta, al_avance=None):
    """El clip (ProRes, como los demás de la PRO), o None si no hay modelo, el video es HDR o este equipo tardaría demasiado."""
    import av
    import edicion_pro_fuera as FUERA
    import motor_compat
    import render_sin_resolve as RSR
    m = modelo()
    if m is None or FUERA._es_hdr(video):
        return None
    st, largo = os.stat(str(video)), float(t1) - float(t0)
    clave = hashlib.sha1(f'{video}|{st.st_size}|{st.st_mtime_ns}|{t0}|{t1}|{ancho}x{alto}|{fps}|v{VERSION}'.encode('utf-8')).hexdigest()[:16]
    sal = Path(carpeta) / f'lenta_{clave}.mov'
    if sal.is_file() and sal.stat().st_size > 2000:
        return sal
    sal.parent.mkdir(parents=True, exist_ok=True)
    fps_f = Fraction(fps).limit_denominator(1001)
    n, lento = max(2, int(round(largo * float(fps)))), []
    with av.open(str(video)) as c:
        v = c.streams.video[0]
        derecho, inicio, fps_v = RSR.LectorRGB(v), float((v.start_time or 0) * v.time_base), float(v.average_rate or fps)
        c.seek(int((t0 + inicio) / v.time_base), stream=v)
        pasos, originales = receta(n, float(fps), fps_v, largo), {}
        fuente = (fr for fr in c.decode(v) if float(fr.time) - inicio >= t0 - 0.5 / fps_v)
        leidos = [0]

        def original(i):
            while leidos[0] <= i:
                fr = next(fuente, None)
                if fr is None:
                    return originales[max(originales)]
                originales[leidos[0]] = np.ascontiguousarray(derecho(fr))
                leidos[0] += 1
            return originales[i]

        def cuadros():
            k = 0
            while k < n:
                tanda = pasos[k:k + 6]                                         # (pocos a la vez: en 4K cada cuadro son 25 MB)
                base = min(i for i, _f in tanda)
                for j in [j for j in originales if j < base]:
                    del originales[j]
                tope = max(i + (1 if f else 0) for i, f in tanda)
                trozo = np.stack([original(j) for j in range(base, tope + 1)])
                faltan = [(i - base, f) for i, f in tanda if f]
                if faltan:
                    t = time.time()
                    hechos, _gpu = motor_compat.intermedios(trozo, faltan, m)
                    lento.append((time.time() - t) / len(faltan))
                    if len(lento) == 2 and lento[1] > TOPE_CUADRO_S:           # (la primera tanda incluye cargar la red)
                        raise TimeoutError(f'{lento[1]:.1f} s por cuadro')
                    hechos = iter(hechos)
                for i, f in tanda:
                    im = next(hechos) if f else trozo[i - base]
                    yield np.dstack([_a_su_medida(im, ancho, alto), np.full((alto, ancho), 255, np.uint8)])
                k += len(tanda)
                if al_avance:
                    al_avance(k / float(n))
        try:
            FUERA._grabar_alfa(sal, cuadros(), ancho, alto, fps_f)
        except TimeoutError as e:
            sal.with_suffix('.tmp.mov').unlink(missing_ok=True)
            import registro
            registro.info(f'Cámara lenta: este equipo tarda {e}: el video queda a su velocidad', 'edición pro')
            return None
    return sal


def _a_su_medida(im, ancho, alto):
    """El cuadro como GO lo pone en su timeline: entero y centrado (bandas negras si la forma es otra)."""
    h, w = im.shape[:2]
    if (w, h) == (ancho, alto):
        return im
    from PIL import Image
    k = min(ancho / float(w), alto / float(h))
    a, b = int(round(w * k)), int(round(h * k))
    lienzo = np.zeros((alto, ancho, 3), np.uint8)
    x, y = (ancho - a) // 2, (alto - b) // 2
    lienzo[y:y + b, x:x + a] = np.asarray(Image.fromarray(im).resize((a, b), Image.LANCZOS))
    return lienzo


def ocupados(plan, info, fps, dur):
    """Donde no puede ir: lo que la PRO le hace a la imagen (persona recortada, zoom del gancho, blanco y negro, escenas), las uniones de V1 y los extremos."""
    r = [(0.0, 1.2), (max(0.0, dur - 1.0), dur + 1.0)]
    for p in plan.get('piezas') or []:
        if p.get('capa') in ('placa', 'fondo', 'velo', 'detras') or p.get('pantalla'):
            r.append((float(p['ini']) - 0.2, float(p['fin']) + 0.2))
    base = int(info.get('base', info.get('inicio') or 0))
    for c in info.get('v1') or []:
        for f in (c['ini'], c['fin']):
            r.append(((f - base) / fps - 0.05, (f - base) / fps + 0.05))
        if c.get('fx') or abs(float(c.get('zx') or 1.0) - 1.0) > 0.01 or c.get('pan') or c.get('tilt'):      # (un clip con su propio encuadre: la copia no lo llevaría)
            r.append(((c['ini'] - base) / fps, (c['fin'] - base) / fps))
    return r


def en_el_plan(plan, op, info, video, ancho, alto, carpeta, decir=None):
    """[gráfico de edicion_pro.aplicar] con los tramos lentos; [] si está apagada, no hay modelo, no hay un instante bueno o algo falla."""
    if str((op or {}).get('pro_camara_lenta') or 'no') != 'auto':
        return []
    try:
        if modelo() is None:
            return []
        import edicion_pro as EP
        import voz_activa
        palabras, fps, v1 = plan.get('_voz') or [], float(info['fps']), info.get('v1') or []
        if len(v1) != 1 or plan.get('tema') == 'neon' or not palabras:         # (con las pausas quitadas no quedan huecos; el Estilo 1 tapa el video con su placa)
            return []
        dur, salen = float(plan.get('duracion') or palabras[-1].get('end') or 0.0), []
        for c in buscar(video, palabras, dur, ocupados(plan, info, fps, dur), voz_activa.tramos(video)):
            if decir:
                decir('Poniendo a cámara lenta el instante fuerte…')
            ruta, t0, _clip = EP._fuente_de(info, video, c['t0'])
            clip = grabar(ruta, t0, t0 + c['t1'] - c['t0'], ancho, alto, fps, carpeta)
            if clip is not None:
                salen.append({'capa': 'fondo', 'ini': int(round(c['t0'] * fps)), 'frames': max(2, int(round((c['t1'] - c['t0']) * fps))), 'archivo': str(clip), 'alfa': True,
                              'nombre': 'PRO · Cámara lenta'})
        return salen
    except Exception:
        _registrar('prepararla')
        return []
