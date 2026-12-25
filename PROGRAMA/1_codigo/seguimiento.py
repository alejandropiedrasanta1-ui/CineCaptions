# CineCaptions · By Cinema Productions
# 1_codigo/seguimiento.py — v6.14: pegar un texto o un objeto a algo que se mueve en el video (una mano, un producto, un letrero).
"""
BootsTAPIR (Google DeepMind, Apache 2.0) sigue un punto aunque se tape un momento. Pesa 110 MB y no viaja con el programa: se baja una vez (`asegurar`, con huella) a
~/DaVinciSubtitles/modelos_ia. Mira 24 cuadros por tramo (motor_compat.seguir → 2_recursos/motor_compat/ia_extra.py); entre ellos se pasa una curva.

    seguir(video, t0, t1, x, y, en)        dónde está ese punto (0–1 del cuadro) en cada instante: {'t', 'x', 'y', 'visto'}, o None. `en`: el segundo en que se marcó
    donde(claves, t)                       (x, y, cuánto se ve 0–1) en el segundo t
    pegar(clip, claves, …)                 un clip con alfa (un motion, una etiqueta) YA pegado al punto: otro .mov del tamaño del timeline
    grafico(clip, claves, …)               lo mismo, como gráfico de edicion_pro.aplicar

DÓNDE LLEGA: el movimiento va horneado en el clip, así que se ve igual en DaVinci Resolve (Free y Studio: sin Fusion ni el seguidor de Studio), en Premiere Pro y en el
MP4. Si el punto se pierde, el objeto se queda donde estaba y se va con un fundido: nunca salta. Nada lanza.
"""
from __future__ import annotations

import hashlib
import os
from fractions import Fraction
from pathlib import Path

import numpy as np

CARPETA = Path.home() / 'DaVinciSubtitles' / 'modelos_ia' / 'bootstapir'
URL = 'https://huggingface.co/aurare/tapir-bootstap-point-tracking-onnx/resolve/cf5d008a6d4091372a8724374b7e2350748be119/tapir-bootstap-fp16.onnx'
ARCHIVO, TAM, SHA = 'tapir-bootstap-fp16.onnx', 110252696, '746e9130ec8f8bda0a591140643a90604f5d6185d019b35cb5f2236baea10e0d'
CUADROS, LADO = 24, 256
MAXIMO_S = 6.0                       # más largo, 24 cuadros son pocos para no perder un gesto
SE_VE = 0.5
FUNDIDO_S = 0.2


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Seguir un punto · {que}')
    except Exception:
        pass


def disponible():
    try:
        return (CARPETA / ARCHIVO).stat().st_size == TAM
    except OSError:
        return False


def asegurar(avance=None, cancelar=None):
    if disponible():
        return True
    try:
        import descargas
        descargas.descargar(URL, CARPETA / ARCHIVO, sha256=SHA, tam=TAM, progreso=avance, cancelar=cancelar)
        return disponible()
    except InterruptedError:
        return False
    except Exception:
        _registrar('descargar el modelo')
        return False


def seguir(video, t0, t1, x, y, en=None):
    try:
        if not disponible() or not 0.2 <= t1 - t0 <= MAXIMO_S:
            return None
        import camara_lenta
        import motor_compat
        from PIL import Image
        ts, ims = [], []
        for t, im in camara_lenta.cuadros_en(video, np.linspace(t0, t1, CUADROS), 640):
            ts.append(float(t))
            ims.append(np.asarray(Image.fromarray(im).resize((LADO, LADO), Image.BILINEAR)))
        if len(ims) < CUADROS // 2:
            return None
        while len(ims) < CUADROS:                                             # (el final del video: se repite el último)
            ims.append(ims[-1])
            ts.append(ts[-1] + 1e-3)
        de = int(np.argmin(np.abs(np.array(ts) - (t0 if en is None else en))))
        r = motor_compat.seguir(np.stack(ims), (x, y), CARPETA / ARCHIVO, de)
        return limpiar({'t': ts, **r})
    except Exception:
        _registrar('seguirlo')
        return None


def limpiar(c):
    """Sin temblor y sin saltos: lo que no se ve se une entre lo que sí, y un salto imposible (más de medio cuadro en un paso) cuenta como no visto."""
    t, x, y, v = (np.asarray(c[k], np.float64) for k in ('t', 'x', 'y', 'visto'))
    bien = v >= SE_VE
    if bien.sum() < 3:
        return None
    ultimo = None
    for k in range(len(t)):
        if bien[k]:
            if ultimo is not None and np.hypot(x[k] - x[ultimo], y[k] - y[ultimo]) > 0.5:
                bien[k] = False
            else:
                ultimo = k
    x, y = np.interp(t, t[bien], x[bien]), np.interp(t, t[bien], y[bien])
    n = np.array([0.25, 0.5, 0.25])
    x[1:-1], y[1:-1] = np.convolve(x, n, 'valid'), np.convolve(y, n, 'valid')
    return {'t': [round(float(k), 4) for k in t], 'x': [round(float(k), 5) for k in x], 'y': [round(float(k), 5) for k in y], 'visto': [1.0 if b else 0.0 for b in bien]}


def donde(claves, t):
    """Una curva suave (Hermite con las pendientes de los vecinos) por las claves."""
    ts = np.asarray(claves['t'], np.float64)
    t = min(max(float(t), ts[0]), ts[-1])
    k = min(len(ts) - 2, max(0, int(np.searchsorted(ts, t, 'right')) - 1))
    paso = max(1e-6, ts[k + 1] - ts[k])
    u, fuera = (t - ts[k]) / paso, []
    for eje in ('x', 'y'):
        p = claves[eje]
        m0 = (p[k + 1] - p[k - 1]) / max(1e-6, ts[k + 1] - ts[k - 1]) * paso if k else p[k + 1] - p[k]
        m1 = (p[k + 2] - p[k]) / max(1e-6, ts[k + 2] - ts[k]) * paso if k + 2 < len(ts) else p[k + 1] - p[k]
        fuera.append(float((2 * u ** 3 - 3 * u ** 2 + 1) * p[k] + (u ** 3 - 2 * u ** 2 + u) * m0 + (3 * u ** 2 - 2 * u ** 3) * p[k + 1] + (u ** 3 - u ** 2) * m1))
    return fuera[0], fuera[1], float(claves['visto'][k] * (1 - u) + claves['visto'][k + 1] * u)


def pegar(clip, claves, ancho, alto, fps, salida, ancla=(0.5, 0.5), desvio=(0.0, 0.0), escala=1.0):
    """El clip con alfa `clip` pegado al punto: su `ancla` (0–1 de su caja) cae en el punto + `desvio` (0–1 del cuadro). → la ruta, o None."""
    import av
    import edicion_pro_fuera as FUERA
    from PIL import Image
    t0, t1 = claves['t'][0], claves['t'][-1]
    n = max(2, int(round((t1 - t0) * float(fps))))
    vistos = [k for k, v in zip(claves['t'], claves['visto']) if v >= SE_VE]
    fin = min(t1, vistos[-1] + 3 * FUNDIDO_S)
    with av.open(str(clip)) as c:
        v = c.streams.video[0]
        fuente, sig, actual = iter(c.decode(v)), None, None
        sig = next(fuente, None)

        def cuadros():
            nonlocal sig, actual
            for k in range(n):
                local = k / float(fps)
                while sig is not None and float(sig.time or 0.0) <= local + 1e-4:
                    im = Image.fromarray(sig.to_ndarray(format='rgba'))
                    actual = im if escala == 1.0 else im.resize((max(2, int(im.width * escala)), max(2, int(im.height * escala))), Image.LANCZOS)
                    sig = next(fuente, None)
                lienzo = Image.new('RGBA', (ancho, alto), (0, 0, 0, 0))
                x, y, _v = donde(claves, t0 + local)
                a = min(1.0, max(0.0, (fin - (t0 + local)) / FUNDIDO_S)) if fin < t1 - 1e-3 else 1.0
                if actual is not None and a > 0.0:
                    im = actual
                    if a < 1.0:
                        im = im.copy()
                        im.putalpha(im.getchannel('A').point(lambda p, a=a: int(p * a)))
                    px, py = (x + desvio[0]) * ancho - ancla[0] * im.width, (y + desvio[1]) * alto - ancla[1] * im.height
                    fx, fy = int(np.floor(px)), int(np.floor(py))               # (a fracciones de píxel: a pasos enteros, un movimiento lento tiembla)
                    im = im.transform((im.width + 1, im.height + 1), Image.AFFINE, (1, 0, fx - px, 0, 1, fy - py), resample=Image.BILINEAR)
                    lienzo.paste(im, (fx, fy))
                yield np.asarray(lienzo)
        Path(salida).parent.mkdir(parents=True, exist_ok=True)
        FUERA._grabar_alfa(Path(salida), cuadros(), ancho, alto, Fraction(fps).limit_denominator(1001))
    return Path(salida)


def grafico(clip, claves, ancho, alto, fps, carpeta, capa='delante', nombre='PRO · Pegado', **mas):
    try:
        st = os.stat(str(clip))
        clave = hashlib.sha1(f'{clip}|{st.st_size}|{st.st_mtime_ns}|{claves}|{ancho}x{alto}|{fps}|{sorted(mas.items())}'.encode('utf-8')).hexdigest()[:16]
        sal = Path(carpeta) / f'pegado_{clave}.mov'
        if not (sal.is_file() and sal.stat().st_size > 2000) and pegar(clip, claves, ancho, alto, fps, sal, **mas) is None:
            return None
        return {'capa': capa, 'ini': int(round(claves['t'][0] * fps)), 'frames': max(2, int(round((claves['t'][-1] - claves['t'][0]) * fps))), 'archivo': str(sal), 'alfa': True, 'nombre': nombre}
    except Exception:
        _registrar('pegarlo')
        return None
