# CineCaptions · By Cinema Productions
# 1_codigo/probar_ia.py — v6.14: carga cada IA local en este equipo con una entrada fija y guarda lo que contesta (para compararlo con otro equipo).
"""
La usan `CineCaptions --tarea probar_ia` (tareas_instalador: dentro del programa compilado) y herramientas_dev/verificar_ia.py, que compara el resultado con
el de Windows (herramientas_dev/referencia_ia.npz). Las entradas son dos fotos que ya viajan en el programa y sonidos hechos aquí con una cuenta: nada del
usuario. Pasa por las mismas puertas que el programa (motor_compat), así que también prueba el motor: el Python 3.14 aparte en Windows y dentro de la app en
el Mac.

    correr(carpeta, cuales=None, cpu=False, avisa=None)  → [(id, bien (None = no viaja), segundos, tarjeta, error)] y <carpeta>/ia.npz
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np

SR = 16000


def _recursos():
    from sfx_rules import base_recursos
    return Path(base_recursos())


def modelos():
    return _recursos() / 'edicion_pro' / 'modelos'


# ------------------------------------------------------------------ las entradas
def foto(nombre, ancho, alto):
    from PIL import Image
    return np.asarray(Image.open(_recursos() / 'fondos_estilos' / nombre).convert('RGB').resize((ancho, alto), Image.BILINEAR))


def voz(sr=SR, segundos=4.0):
    """Algo que suena a una persona diciendo vocales, con pausas y ruido de fondo: siempre igual en todos los equipos."""
    n = int(sr * segundos)
    t = np.arange(n) / sr
    tono = 118 + 14 * np.sin(2 * np.pi * 0.7 * t) + 6 * np.sin(2 * np.pi * 2.3 * t)
    fase = 2 * np.pi * np.cumsum(tono) / sr
    x = np.zeros(n)
    vocales = ((730, 1090, 2440), (270, 2290, 3010), (570, 840, 2410), (530, 1840, 2480))
    for k in range(1, 40):                                              # armónicos de la voz, cada uno con lo que le dan las resonancias de la vocal
        f = k * tono
        g = np.zeros(n)
        for v, formantes in enumerate(vocales):
            aqui = ((t * 4).astype(int) % 4) == v
            for c, (centro, ancho) in enumerate(zip(formantes, (90, 110, 170))):
                g += aqui * (0.6 ** c) / (1 + ((f - centro) / ancho) ** 2)
        x += g * np.sin(k * fase) * (f < sr * 0.45)
    silabas = np.clip(np.sin(2 * np.pi * 2.0 * t) * 3, 0, 1) * ((t % 2.0) < 1.5)
    ruido = np.sin(np.cumsum(np.modf(np.sin(np.arange(n) * 12.9898) * 43758.5453)[0] * 2.4)) * 0.02
    x = x * silabas
    return (0.35 * x / np.abs(x).max() + ruido).astype(np.float32)


FRASES = ('query: Hoy te enseño a ahorrar dinero sin dejar de vivir', 'query: Save money every month', 'query: El perro corre por la playa', 'query: 今日は天気がいい')


# ------------------------------------------------------------------ una prueba por IA: → ({nombre: arreglo}, tarjeta)
def _caras(m, cpu):
    import motor_compat as C
    return {'cajas': C.caras(foto('fondo_07.jpg', 360, 640), m / 'face_detection_yunet_2026may.onnx')}, ''


def _personas(m, cpu):
    import motor_compat as C
    f, modelo = foto('fondo_07.jpg', 234, 416), m / 'object_detection_nanodet_2022nov.onnx'
    return {'personas': C.cuerpos(f, modelo), 'cosas': [o[:5] for o in C.objetos(f, modelo)], 'clases': [o[5:] for o in C.objetos(f, modelo)]}, ''


def _manos(m, cpu):
    import motor_compat as C
    return {'manos': C.manos(foto('fondo_02.jpg', 576, 1024), m / 'palm_detection_mediapipe_2023feb.onnx',
                             m / 'handpose_estimation_mediapipe_2023feb.onnx', zonas=[[0.2, 0.2, 0.8, 0.6]])}, ''


def _recorte(m, cpu):
    import motor_compat as C
    return {'alfa': C.mate(foto('fondo_07.jpg', 288, 512), 512, m / 'modnet.onnx')}, None


def _profundidad(m, cpu):
    import motor_compat as C
    y, r = C._con_arreglo('profundidad', foto('fondo_02.jpg', 210, 378)[None], modelo=str(m / 'depth_anything_v2_small_fp16.onnx'), cpu=bool(cpu))
    return {'mapa': y[0]}, r.get('gpu') or ''


def _sonidos(m, cpu):
    import motor_compat as C
    r = C.sonidos(voz(), m / 'yamnet.fp16.onnx')
    return {'notas': [r[k] for k in sorted(r)]}, ''


def _voz_activa(m, cpu):
    import motor_compat as C
    return {'voz': C.voz_activa(voz(), m / 'silero_vad.onnx')[0]}, ''


def _voz_limpia(m, cpu):
    import motor_compat as C
    x = voz(48000)
    y = C.voz_limpia(x[None], m / 'deepfilternet3')
    if y.shape != (1, len(x)):
        raise RuntimeError(f'salió con otro tamaño: {y.shape}')
    return {'onda': y[0]}, ''


def musica(sr=22050, segundos=8.0):
    """Un bombo cada medio segundo (120 por minuto), más fuerte el primero de cada cuatro, y un platillo entre medias."""
    n = int(sr * segundos)
    t, x = np.arange(n) / sr, np.zeros(n)
    for k in range(int(segundos * 2)):
        d = t - 0.25 - 0.5 * k
        x += (d >= 0) * np.exp(-np.maximum(d, 0) * 18) * np.sin(2 * np.pi * (55 + 90 * np.exp(-np.maximum(d, 0) * 40)) * d) * (1.0 if k % 4 == 0 else 0.6)
        e = d - 0.25
        x += (e >= 0) * np.exp(-np.maximum(e, 0) * 60) * np.sin(2 * np.pi * 7300 * e) * 0.15
    return (0.7 * x / np.abs(x).max()).astype(np.float32)


def _pulso(m, cpu):
    import motor_compat as C
    return {'golpes': C.pulso(musica(), m / 'beat_this_small0.onnx')[0]}, ''


def _intermedios(m, cpu):
    import motor_compat as C
    f = foto('fondo_02.jpg', 288, 512)
    y, tarjeta = C.intermedios(np.stack([f[128:384, :256], f[128:384, 12:268]]), [[0, 0.5]], m / 'rife_v425lite.onnx')
    return {'imagen': y[0]}, 'tarjeta' if tarjeta else ''


def _textos(m, cpu):
    """El número de la casa de la foto (es lo único escrito en ella)."""
    import motor_compat as C
    return {'cajas': C.textos(foto('fondo_01.jpg', 540, 960), m / 'PP-OCRv5_mobile_det.onnx')}, ''


def _cortes(m, cpu):
    """Un corte seco a los 40 cuadros y un fundido de 16 entre dos fotos que se deslizan."""
    import motor_compat as C
    a, b = (foto(n, 96, 54) for n in ('fondo_02.jpg', 'fondo_05.jpg'))
    def cuadro(f, k):
        return f[k // 6:k // 6 + 27, k // 4:k // 4 + 48]
    x = [cuadro(a, k) for k in range(40)] + [cuadro(b, k) for k in range(60)]
    x += [np.uint8(cuadro(b, 60 + k) * (1 - (k + 1) / 17) + cuadro(a, k) * ((k + 1) / 17)) for k in range(16)] + [cuadro(a, 16 + k) for k in range(44)]
    corte, transicion = C.cortes(np.stack(x), m / 'transnetv2.fp16.onnx')
    return {'corte': corte, 'transicion': transicion}, None


def _habla(m, cpu):
    """La misma cara dos veces, con la voz de prueba: una abre y cierra la boca (se estira lo de abajo) y la otra está quieta."""
    import motor_compat as C
    from PIL import Image
    f = Image.fromarray(foto('fondo_09.jpg', 576, 1024)).convert('L').crop((205, 330, 385, 510))
    quieta, mueve = np.asarray(f.resize((112, 112), Image.BILINEAR)), []
    for k in range(75):
        d = 14 * abs(np.sin(k * 0.55))
        mueve.append(np.asarray(f.resize((112, 112), Image.BILINEAR, box=(0, d, 180, 180 - d))))
    return {'notas': C.habla(voz(16000, 3.0) * 32767.0, np.stack([mueve, [quieta] * 75]), m / 'lr_asd.onnx')}, ''


def _seguir(m, cpu):
    """Un punto de la foto mientras el cuadro se desliza 2 px por fotograma: se sabe dónde tiene que acabar."""
    import motor_compat as C
    import seguimiento
    if not seguimiento.disponible():
        raise FileNotFoundError('sin descargar')
    grande = foto('fondo_02.jpg', 320, 569)[80:336]
    r = C.seguir(np.stack([grande[:, 2 * k:2 * k + 256] for k in range(24)]), (150 / 256, 101 / 256), seguimiento.CARPETA / seguimiento.ARCHIVO)
    error = np.abs(np.array(r['x']) * 256 - (150 - 2 * np.arange(24))).mean() + np.abs(np.array(r['y']) * 256 - 101).mean()
    if error > 3.0:
        raise RuntimeError(f'pierde el punto: {error:.1f} px')
    return {'camino': [r['x'], r['y']]}, ''


def _frases(m, cpu):
    import motor_compat as C
    import semantica
    if not semantica.disponible():
        raise FileNotFoundError('sin descargar')
    return {'vectores': C.vectores(list(FRASES), semantica.CARPETA / semantica.ARCHIVOS[0][0])}, ''


VIAJAN = {'yunet': _caras, 'nanodet': _personas, 'manos': _manos, 'modnet': _recorte, 'depth_anything': _profundidad, 'yamnet': _sonidos,
          'silero_vad': _voz_activa, 'deepfilternet3': _voz_limpia, 'beat_this': _pulso, 'rife': _intermedios, 'ppocr': _textos,
          'transnetv2': _cortes, 'lr_asd': _habla}
BAJADAS = {'e5_small': _frases, 'tapir': _seguir}
# escritas pero sin validar todavía ({id: archivo}): su modelo no viaja hasta que su prueba dé el visto bueno. Mientras falte es un aviso, no un fallo
SIN_VALIDAR = {}
FALTA = 'sin validar: su modelo aún no viaja'
ARCHIVOS = ('modnet.onnx', 'face_detection_yunet_2026may.onnx', 'object_detection_nanodet_2022nov.onnx', 'palm_detection_mediapipe_2023feb.onnx',
            'handpose_estimation_mediapipe_2023feb.onnx', 'yamnet.fp16.onnx', 'depth_anything_v2_small_fp16.onnx', 'silero_vad.onnx',
            'deepfilternet3/deepfilter.onnx', 'deepfilternet3/deepfilter-auxiliary.bin',
            'beat_this_small0.onnx', 'rife_v425lite.onnx', 'PP-OCRv5_mobile_det.onnx', 'transnetv2.fp16.onnx',
            'lr_asd.onnx')


def _mate_en():
    """Dónde corrió MODNet (en el Mac el motor está dentro del programa y se le puede preguntar)."""
    try:
        import motor_compat as C
        return (C._WORKER['m']._MATE.get('gpu') or '') if C.EN_PROCESO and C._WORKER['m'] is not None else ''
    except Exception:
        return ''


def correr(carpeta, cuales=None, cpu=False, avisa=None):
    """`cpu`: todo en el procesador (así se hizo la referencia). Va en un proceso aparte: el motor elige la tarjeta una sola vez."""
    if cpu:
        os.environ['CINECAPTIONS_MATE_CPU'] = '1'
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    todas, m, lista, salidas = {**VIAJAN, **BAJADAS}, modelos(), [], {}
    for nombre in cuales or VIAJAN:
        t0 = time.time()
        if nombre in SIN_VALIDAR and not (m / SIN_VALIDAR[nombre]).is_file():
            lista.append((nombre, None, 0.0, '', FALTA))
            if avisa:
                avisa(lista[-1])
            continue
        try:
            r, tarjeta = todas[nombre](m, cpu)
            for k, v in r.items():
                a = np.asarray(v)
                salidas[f'{nombre}.{k}'] = a.astype(np.float32) if a.dtype.kind == 'f' else a
            fila = (nombre, True, round(time.time() - t0, 2), _mate_en() if tarjeta is None else tarjeta, '')
        except Exception as e:
            fila = (nombre, False, round(time.time() - t0, 2), '', f'{type(e).__name__}: {e}'[:400])
        lista.append(fila)
        if avisa:
            avisa(fila)
    np.savez_compressed(carpeta / 'ia.npz', **salidas)
    return lista
