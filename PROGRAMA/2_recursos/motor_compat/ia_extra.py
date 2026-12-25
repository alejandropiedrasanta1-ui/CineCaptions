# CineCaptions · By Cinema Productions
# 2_recursos/motor_compat/ia_extra.py — v6.14: las IA locales pequeñas que corren en el motor 3.14: quitar ruido, dónde hay voz y parecido entre frases.
"""
worker.atender carga este archivo la primera vez que se pide una de sus operaciones (OPERACIONES) y le pasa `datos` y el propio worker (sus
sesiones guardadas, _LOCK, _MODELOS, el proveedor de la tarjeta). Los arreglos van y vienen en .npy, como en el recorte.

    voz_limpia   DeepFilterNet3 (MIT)      (canales, n) a 48 kHz → lo mismo sin ruido, sin desfase y con las mismas muestras
    voz_activa   Silero VAD 6 (MIT)        mono a 16 kHz → probabilidad de voz cada 32 ms
    vectores     multilingual-e5-small int8 (MIT)    textos → vectores de 384 (norma 1)
    pulso        Beat This! small0 (MIT)    mono a 22 050 Hz → los golpes y los primeros tiempos de compás
    textos       PP-OCRv5 mobile det (Apache 2.0)    una imagen → dónde hay texto escrito
    intermedios  RIFE 4.25 lite (MIT)       dos cuadros → los que faltan entre ellos (cámara lenta)
    seguir       BootsTAPIR (Apache 2.0)    un punto de un cuadro → dónde está en los demás
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np

# ------------------------------------------------------------------------------------------------------------------ DeepFilterNet3
SR, FFT, SALTO, BINES, BANDAS, BAJAS = 48000, 960, 480, 481, 32, 96
ORDEN, ADELANTO = 5, 2                    # filtro profundo: 5 cuadros, 2 de ellos del futuro
ALFA = 0.99
TROZO, CALENTAR, COLA = 3000, 300, 4      # cuadros de 10 ms por pasada: 30 s, con 3 s antes (la memoria de la red) y 40 ms después


def _ventana():
    n = np.arange(FFT)
    return np.sin(0.5 * np.pi * np.sin(np.pi * (n + 0.5) / FFT) ** 2).astype(np.float32)


def _espectro(x, w, cuadros):
    """STFT de (n,) → (cuadros, 481) complejo: el primer cuadro lleva medio de silencio delante."""
    y = np.concatenate([np.zeros(FFT - SALTO, np.float32), x, np.zeros(FFT, np.float32)])
    y = np.lib.stride_tricks.sliding_window_view(y, FFT)[::SALTO][:cuadros]
    return (np.fft.rfft(y * w, axis=1) / FFT).astype(np.complex64)


def _sintesis(esp, w, n):
    y = np.fft.irfft(esp, FFT, axis=1).astype(np.float32) * (w * FFT)
    fuera = np.zeros((len(esp) + 1) * SALTO, np.float32)
    fuera[:-SALTO] += y[:, :SALTO].ravel()
    fuera[SALTO:] += y[:, SALTO:].ravel()
    return fuera[FFT - SALTO:FFT - SALTO + n]


def _media_movil(x, estado):
    """La media con memoria (alfa 0,99) cuadro a cuadro, como libDF."""
    fuera, s, k = np.empty_like(x), estado.astype(np.float64), 1.0 - ALFA
    for i, v in enumerate(x):
        s = v * k + s * ALFA
        fuera[i] = s
    return fuera


def voz_limpia(datos, w):
    t0 = time.time()
    carpeta = Path(datos['modelo'])
    x = np.load(Path(datos['entrada']), allow_pickle=False).astype(np.float32)
    x = np.atleast_2d(x)
    n = x.shape[1]
    aux = np.fromfile(carpeta / 'deepfilter-auxiliary.bin', '<f4')
    erb = aux[:BINES * BANDAS].reshape(BINES, BANDAS)
    erb_inv = aux[BINES * BANDAS:2 * BINES * BANDAS].reshape(BANDAS, BINES)
    ven = aux[2 * BINES * BANDAS:]
    cuadros = -(-n // SALTO) + 1
    canales = [_espectro(c, ven, cuadros) for c in x]
    medio = canales[0] if len(canales) == 1 else sum(canales) / len(canales)      # (la red oye la mezcla; el filtro va igual a cada canal)
    potencia = medio.real ** 2 + medio.imag ** 2
    db = 10.0 * np.log10(potencia @ erb + 1e-10)
    f_erb = ((db - _media_movil(db, np.linspace(-60.0, -90.0, BANDAS))) / 40.0).astype(np.float32)
    bajo = medio[:, :BAJAS]
    norma = _media_movil(np.abs(bajo), np.linspace(0.001, 0.0001, BAJAS))
    f_esp = bajo / np.sqrt(norma)
    sesion = w._sesion_cpu('voz_limpia', carpeta / 'deepfilter.onnx', False)
    limpio = [np.empty_like(c) for c in canales]
    for a in range(0, cuadros, TROZO):
        b = min(cuadros, a + TROZO)
        a0, b0 = max(0, a - CALENTAR), min(cuadros, b + COLA)
        e = f_esp[a0:b0]
        mascara, coef = sesion.run(['erb_mask', 'df_coefs'], {'feat_erb': f_erb[None, None, a0:b0],
                                                              'feat_spec': np.stack([e.real, e.imag])[None].astype(np.float32)})
        g = mascara[0, 0, a - a0:b - a0] @ erb_inv
        c = coef[0, :, a - a0:b - a0]
        c = c[..., 0] + 1j * c[..., 1]                                        # (5, cuadros, 96)
        for ruidoso, sale in zip(canales, limpio):
            sale[a:b] = ruidoso[a:b] * g
            con = np.pad(ruidoso[:, :BAJAS], ((ORDEN - 1 - ADELANTO, ADELANTO), (0, 0)))[a:b + ORDEN - 1]
            sale[a:b, :BAJAS] = sum(con[k:k + b - a] * c[k] for k in range(ORDEN))
        w.progreso(b / cuadros)
    y = np.stack([_sintesis(e, ven, n) for e in limpio])
    np.save(Path(datos['salida']), y, allow_pickle=False)
    return {'segundos': round(time.time() - t0, 3)}


# ----------------------------------------------------------------------------------------------------------------------- Silero VAD
VENTANA_VAD, CONTEXTO_VAD = 512, 64        # 32 ms a 16 kHz, con los 4 ms anteriores delante (así lo pide el modelo desde la v5)


def voz_activa(datos, w):
    t0 = time.time()
    x = np.load(Path(datos['entrada']), allow_pickle=False).astype(np.float32).ravel()
    m = -(-len(x) // VENTANA_VAD)
    x = np.concatenate([np.zeros(CONTEXTO_VAD, np.float32), x, np.zeros(m * VENTANA_VAD - len(x), np.float32)])
    sesion = w._sesion_cpu('voz_activa', datos['modelo'])
    estado, sr, p = np.zeros((2, 1, 128), np.float32), np.array(16000, np.int64), np.empty(m, np.float32)
    for k in range(m):
        a = k * VENTANA_VAD
        r, estado = sesion.run(None, {'input': x[None, a:a + CONTEXTO_VAD + VENTANA_VAD], 'state': estado, 'sr': sr})
        p[k] = r[0, 0]
        if k % 2000 == 0:
            w.progreso(k / m)
    return {'voz': [round(float(v), 3) for v in p], 'paso': VENTANA_VAD / 16000.0, 'segundos': round(time.time() - t0, 3)}


# -------------------------------------------------------------------------------------------------------------- multilingual-e5-small
def _sesion_frases(w, modelo):
    clave = ('vectores', str(Path(modelo).resolve()))
    with w._LOCK:
        par = w._MODELOS.get(clave)
        if par is None:
            import onnxruntime as ort
            from tokenizers import Tokenizer
            op = ort.SessionOptions()
            op.log_severity_level = 3
            op.intra_op_num_threads = min(4, max(1, (os.cpu_count() or 2) // 2))      # (frases cortas: con más hilos tarda más)
            # los pesos son de 8 bits con signo: sin VNNI (procesadores anteriores a ~2019) la suma intermedia de 16 bits se satura y el vector cambia. Con esto
            # ONNX Runtime usa allí la cuenta exacta (más lenta); con VNNI y en los Mac de Apple no hace nada: da lo mismo en todos
            op.add_session_config_entry('session.x64quantprecision', '1')
            tok = Tokenizer.from_file(str(Path(clave[1]).with_name('tokenizer.json')))
            tok.enable_truncation(96)
            par = w._MODELOS[clave] = (tok, ort.InferenceSession(clave[1], sess_options=op, providers=['CPUExecutionProvider']))
    return par


def vectores(datos, w):
    t0 = time.time()
    tok, sesion = _sesion_frases(w, datos['modelo'])
    textos = [str(t) for t in datos['textos']]
    fuera = np.zeros((len(textos), 384), np.float32)
    for k, t in enumerate(textos):                       # (de una en una: el modelo ajusta su escala de 8 bits a TODO lo que entra junto, y una frase no debe cambiar por sus vecinas)
        e = tok.encode(t)
        ids, m = np.array([e.ids], np.int64), np.array([e.attention_mask], np.int64)
        v = sesion.run(None, {'input_ids': ids, 'attention_mask': m, 'token_type_ids': np.zeros_like(ids)})[0][0].mean(axis=0)
        fuera[k] = v / np.linalg.norm(v)
        if k % 100 == 99:
            w.progreso(k / len(textos))
    np.save(Path(datos['salida']), fuera, allow_pickle=False)
    return {'segundos': round(time.time() - t0, 3)}


# ------------------------------------------------------------------------------------------------------------------------- Beat This!
CUADROS_PULSO, BORDE_PULSO = 1500, 6       # 30 s por pasada a 50 cuadros/s; los 6 de cada orilla no se usan


def _mel_pulso(x):
    """El espectrograma del original (torchaudio): 22 050 Hz, ventana de 1024, salto 441, 128 bandas de Slaney de 30 a 11 000 Hz, log(1 + 1000·magnitud)."""
    def a_mel(f):
        f = np.asarray(f, np.float64)
        return np.where(f < 1000.0, f * 3.0 / 200.0, 15.0 + np.log(np.maximum(f, 1e-9) / 1000.0) / (np.log(6.4) / 27.0))

    def a_hz(m):
        return np.where(m < 15.0, m * 200.0 / 3.0, 1000.0 * np.exp((np.log(6.4) / 27.0) * (m - 15.0)))
    bordes, f = a_hz(np.linspace(a_mel(30.0), a_mel(11000.0), 130)), np.linspace(0.0, 11025.0, 513)[:, None]
    banco = np.maximum(0.0, np.minimum((f - bordes[:-2]) / (bordes[1:-1] - bordes[:-2]), (bordes[2:] - f) / (bordes[2:] - bordes[1:-1]))).astype(np.float32)
    ventana = (0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(1024) / 1024.0)).astype(np.float32)
    y = np.lib.stride_tricks.sliding_window_view(np.pad(x, 512, mode='reflect'), 1024)[::441]
    fuera = [np.log1p(1000.0 * (np.abs(np.fft.rfft(y[a:a + 2000] * ventana, axis=1)) / 32.0).astype(np.float32) @ banco) for a in range(0, len(y), 2000)]
    return np.concatenate(fuera).astype(np.float32)


def pulso(datos, w):
    """Mono a 22 050 Hz → los segundos de cada golpe y de cada primer tiempo de compás (el «minimal» del original: máximos de ±70 ms con probabilidad > 0,5)."""
    t0 = time.time()
    m = _mel_pulso(np.load(Path(datos['entrada']), allow_pickle=False).astype(np.float32).ravel())
    sesion, n, util = w._sesion_cpu('pulso', datos['modelo'], False), len(m), CUADROS_PULSO - 2 * BORDE_PULSO
    nota = np.full((2, n), -1000.0, np.float32)
    inicios = list(range(-BORDE_PULSO, n - BORDE_PULSO, util))
    if n > util:
        inicios[-1] = n - CUADROS_PULSO + BORDE_PULSO                         # (el último acaba justo en el final: nunca un trozo corto)
    for a in reversed(inicios):                                               # (donde se pisan manda el primero, como en el original)
        b = min(n, a + CUADROS_PULSO)
        trozo = np.pad(m[max(0, a):b], ((max(0, -a), min(BORDE_PULSO, a + CUADROS_PULSO - b)), (0, 0)))
        r = sesion.run(['beat', 'downbeat'], {'input_spectrogram': trozo[None]})
        for k in (0, 1):
            v = r[k][0][BORDE_PULSO:len(trozo) - BORDE_PULSO]
            nota[k, a + BORDE_PULSO:a + BORDE_PULSO + len(v)] = v
        w.progreso(1.0 - max(0, a) / n)
    golpes = []
    for k in (0, 1):
        ancho = np.lib.stride_tricks.sliding_window_view(np.pad(nota[k], 3, constant_values=-1000.0), 7).max(axis=1)
        picos, juntos = np.nonzero((nota[k] == ancho) & (nota[k] > 0.0))[0], []
        for p in picos:                                                       # (dos cuadros seguidos iguales son el mismo golpe)
            if juntos and p - juntos[-1][-1] <= 1:
                juntos[-1].append(p)
            else:
                juntos.append([p])
        golpes.append([float(np.mean(j)) / 50.0 for j in juntos])
    if golpes[0]:
        g = np.array(golpes[0])
        golpes[1] = sorted({float(g[np.abs(g - t).argmin()]) for t in golpes[1]})
    return {'golpes': [round(t, 3) for t in golpes[0]], 'compas': [round(t, 3) for t in golpes[1]], 'segundos': round(time.time() - t0, 3)}


# ------------------------------------------------------------------------------------------------------------------------- TransNetV2
def cortes(datos, w):
    """TODOS los cuadros de un video a 48 × 27 (n, 27, 48, 3) uint8 → {'corte': [n], 'transicion': [n]} de 0 a 1: ¿es este el último cuadro de un plano?, ¿está dentro de una
    transición (fundido, paso a negro)? Ventanas de 100 cuadros, de las que valen los 50 del centro, como el original. La red solo mira donde los colores del cuadro
    cambian (en alguien hablando a cámara, casi nunca): lo demás es el mismo plano. Con tarjeta si la hay."""
    import onnxruntime as ort
    x = np.load(Path(datos['entrada']), allow_pickle=False)
    n = len(x)
    cola = 25 + (50 - n % 50 if n % 50 else 50)
    x = np.concatenate([np.repeat(x[:1], 25, 0), x, np.repeat(x[-1:], cola, 0)])
    color = np.empty((len(x), 512), np.float32)                              # (cuadro a cuadro: un video largo no cabe de golpe)
    for k, q in enumerate(x):
        q = q.reshape(-1, 3).astype(np.int32) >> 5
        color[k] = np.bincount((q[:, 0] << 6) + (q[:, 1] << 3) + q[:, 2], minlength=512)
    color /= np.linalg.norm(color, axis=1, keepdims=True)
    salto = np.ones(len(x), np.float32)                                        # (lo que se parece cada cuadro al de medio segundo después: 1 = igual)
    salto[:-15] = (color[:-15] * color[15:]).sum(axis=1)
    chicos = x[:, ::3, ::3].mean(axis=3, dtype=np.float32).reshape(len(x), -1)
    golpe = np.concatenate([[0.0], np.abs(np.diff(chicos, axis=0)).mean(axis=1)])
    fuera = np.zeros((2, len(x) - 50), np.float32)
    donde = [a for a in range(0, len(x) - 99, 50) if float(salto[a + 10:a + 75].min()) <= 0.9 or float(golpe[a + 20:a + 80].max()) >= 12.0]
    # (en el Mac, en el procesador: CoreML no gana nada con una red de vídeo y tarda en prepararse)
    con = not os.environ.get('CINECAPTIONS_MATE_CPU') and w._MATE['gpu'] != '' and any(p in ort.get_available_providers() for p in ('DmlExecutionProvider', 'CUDAExecutionProvider'))
    for k, a in enumerate(donde):
        with w._LOCK:
            sesion = w._sesion_mate(ort, str(Path(datos['modelo']).resolve()), 27, 48) if con else w._sesion_cpu('cortes', datos['modelo'], False)
        con = con and bool(w._MATE['gpu'])
        if not con and len(donde) > int(datos.get('tope_cpu') or 10 ** 6):      # (medio segundo por ventana en el procesador)
            return {'corte': None, 'transicion': None, 'miradas': 0, 'gpu': ''}
        r = sesion.run(['corte', 'transicion'], {'cuadros': x[None, a:a + 100].astype(np.float32), 'color': color[None, a:a + 100]})
        fuera[:, a:a + 50] = r[0][25:75], r[1][25:75]
        w.progreso((k + 1) / len(donde))
    return {'corte': [round(float(v), 3) for v in fuera[0, :n]], 'transicion': [round(float(v), 3) for v in fuera[1, :n]], 'miradas': len(donde), 'gpu': w._MATE['gpu'] if con else ''}


# ----------------------------------------------------------------------------------------------------------------------------- LR-ASD
def _mfcc(x):
    """Los 13 coeficientes cada 10 ms de un audio a 16 kHz, como python_speech_features.mfcc con sus valores de fábrica (con los que se entrenó la red)."""
    n = 1 + max(0, int(np.ceil((len(x) - 400) / 160.0)))
    x = np.append(x[:1], x[1:] - 0.97 * x[:-1])
    x = np.concatenate([x, np.zeros((n - 1) * 160 + 400 - len(x))]) if (n - 1) * 160 + 400 > len(x) else x
    p = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, 400)[::160][:n], 512, axis=1)) ** 2 / 512.0
    eps = np.finfo(float).eps
    energia = np.maximum(p.sum(axis=1), eps)
    bordes = np.floor(513 * 700.0 * (10.0 ** (np.linspace(0.0, 2595.0 * np.log10(1.0 + 8000.0 / 700.0), 28) / 2595.0) - 1.0) / 16000.0).astype(int)
    banco = np.zeros((26, 257))
    for j in range(26):
        for i in range(bordes[j], bordes[j + 1]):
            banco[j, i] = (i - bordes[j]) / (bordes[j + 1] - bordes[j])
        for i in range(bordes[j + 1], bordes[j + 2]):
            banco[j, i] = (bordes[j + 2] - i) / (bordes[j + 2] - bordes[j + 1])
    f = np.log(np.maximum(p @ banco.T, eps))
    k = np.arange(13)[:, None]
    dct = np.sqrt(2.0 / 26.0) * np.cos(np.pi * k * (2 * np.arange(26) + 1) / 52.0)
    dct[0] = np.sqrt(1.0 / 26.0)
    c = (f @ dct.T) * (1.0 + 11.0 * np.sin(np.pi * np.arange(13) / 22.0))
    c[:, 0] = np.log(energia)
    return c.astype(np.float32)


def habla(datos, w):
    """El audio (mono, 16 kHz, en valores de 16 bits) y las caras (n, cuadros a 25 por segundo, 112, 112) grises → {'habla': [[nota por cuadro]]}: > 0 = esa cara dice lo
    que se oye. Media de pasadas de 1 y 3 segundos."""
    with np.load(Path(datos['entrada']), allow_pickle=False) as z:
        voz, caras = _mfcc(z['voz'].astype(np.float64)), z['caras']
    n = min(len(voz) // 4, caras.shape[1])
    sesion, fuera = w._sesion_cpu('habla', datos['modelo']), []
    for k, cara in enumerate(caras):
        notas = np.zeros(n, np.float64)
        pasadas = [p for p in (datos.get('pasadas') or (1, 3)) if p == 1 or (p - 1) * 25 < n]      # (el original hace de 1 a 6 y promedia: con 1 y 3 decide igual y tarda la tercera parte)
        for seg in pasadas:
            for a in range(0, n, seg * 25):
                b = min(n, a + seg * 25)
                notas[a:b] += sesion.run(None, {'voz': voz[None, a * 4:b * 4], 'cara': cara[None, a:b].astype(np.float32)})[0]
        fuera.append([round(float(v), 2) for v in notas / len(pasadas)])
        w.progreso((k + 1) / len(caras))
    return {'habla': fuera}


# ------------------------------------------------------------------------------------------------------------------------ PP-OCRv5 (solo dónde)
def _manchas(m):
    """Las zonas unidas de una máscara: [(filas, columnas)] (por tramos de cada fila: sin OpenCV ni SciPy)."""
    padre, tramos, antes = [], [], []

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    for y in np.nonzero(m.any(axis=1))[0]:
        d = np.diff(np.concatenate([[0], m[y].astype(np.int8), [0]]))
        ahora = []
        for x0, x1 in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]):
            i = len(padre)
            padre.append(i)
            tramos.append((y, x0, x1, i))
            ahora.append((y, x0, x1, i))
            for y2, a0, a1, j in antes:
                if y2 == y - 1 and a0 <= x1 and x0 <= a1:                      # (también en diagonal)
                    padre[raiz(i)] = raiz(j)
        antes = ahora
    grupos = {}
    for y, x0, x1, i in tramos:
        grupos.setdefault(raiz(i), []).append((y, x0, x1))
    return list(grupos.values())


def textos(datos, w):
    """Una imagen RGB → {'textos': [[x0, y0, x1, y1, seguridad]]} en fracciones: cada línea de texto que se ve en ella (DBPostProcess del original: 0,3 / 0,6 / 1,5)."""
    from PIL import Image
    im = Image.fromarray(np.load(Path(datos['entrada']), allow_pickle=False))
    k = 960.0 / max(im.size)
    a, h = max(32, int(round(im.width * k / 32.0)) * 32), max(32, int(round(im.height * k / 32.0)) * 32)
    x = np.asarray(im.resize((a, h), Image.BILINEAR), np.float32)[..., ::-1] / 255.0       # (BGR, con las medias en ese orden: así se entrenó)
    x = ((x - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)).transpose(2, 0, 1)[None]
    sesion = w._sesion_cpu('textos', datos['modelo'])
    p = sesion.run(None, {sesion.get_inputs()[0].name: x})[0][0, 0]
    fuera = []
    for tramos in _manchas(p > 0.3):
        area = sum(x1 - x0 for _y, x0, x1 in tramos)
        nota = sum(float(p[y, x0:x1].sum()) for y, x0, x1 in tramos) / area
        y0, y1, x0, x1 = tramos[0][0], tramos[-1][0] + 1, min(t[1] for t in tramos), max(t[2] for t in tramos)
        if nota < 0.6 or area < 24 or min(y1 - y0, x1 - x0) < 3:
            continue
        d = area * 1.5 / (2.0 * (y1 - y0 + x1 - x0))                          # (la red marca el centro de la línea: se agranda lo que manda el original)
        fuera.append([round(max(0.0, (x0 - d) / a), 4), round(max(0.0, (y0 - d) / h), 4), round(min(1.0, (x1 + d) / a), 4), round(min(1.0, (y1 + d) / h), 4), round(nota, 3)])
    return {'textos': sorted(fuera, key=lambda c: (c[1], c[0]))}


# ------------------------------------------------------------------------------------------------------------------------ RIFE 4.25 lite
def intermedios(datos, w):
    """Cuadros seguidos (n, alto, ancho, 3) uint8 y pares [[i, t]] (entre el cuadro i y el i + 1, t de 0 a 1) → los cuadros que faltan. Con tarjeta si la hay."""
    import onnxruntime as ort
    t0 = time.time()
    x = np.load(Path(datos['entrada']), allow_pickle=False)
    pares = datos['pares']
    n, h, a = x.shape[:3]
    H, A = -(-h // 64) * 64, -(-a // 64) * 64
    clave, fuera = str(Path(datos['modelo']).resolve()), np.empty((len(pares), h, a, 3), np.uint8)

    def listo(i):
        return np.pad(x[i], ((0, H - h), (0, A - a), (0, 0)), mode='edge').astype(np.float32).transpose(2, 0, 1)[None] / 255.0
    guardados = {}
    for k, (i, t) in enumerate(pares):
        for j in (i, i + 1):
            if j not in guardados:
                guardados[j] = listo(j)
        guardados = {j: v for j, v in guardados.items() if j >= i}
        with w._LOCK:
            sesion = w._sesion_mate(ort, clave, H, A)
        r = sesion.run(None, {'img0': guardados[i], 'img1': guardados[i + 1], 'timestep': np.full((1, 1, 1, 1), t, np.float32)})[0]
        fuera[k] = (np.clip(r[0, :, :h, :a], 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8).transpose(1, 2, 0)
        w.progreso((k + 1) / len(pares))
    np.save(Path(datos['salida']), fuera, allow_pickle=False)
    return {'segundos': round(time.time() - t0, 3), 'gpu': w._MATE['gpu'] or ''}


# --------------------------------------------------------------------------------------------------------------------------- BootsTAPIR
def seguir(datos, w):
    """24 cuadros de 256 × 256 (uint8) y un punto [x, y] (0–1) del cuadro `de` → {'x', 'y' (0–1), 'visto' (0–1)} en cada uno."""
    x = np.load(Path(datos['entrada']), allow_pickle=False).astype(np.float32) / 127.5 - 1.0
    px, py = (float(v) for v in datos['punto'])
    sesion = w._sesion_cpu('seguir', datos['modelo'], False)
    pistas, visto = sesion.run(['tracks', 'visible'], {'video': x[None], 'ref': x[None, int(datos.get('de') or 0)][None], 'point': np.array([[[0.0, py * 256.0, px * 256.0]]], np.float32)})
    return {'x': [round(float(v) / 256.0, 5) for v in pistas[:, 0]], 'y': [round(float(v) / 256.0, 5) for v in pistas[:, 1]], 'visto': [round(float(v), 3) for v in visto]}


OPERACIONES = {'voz_limpia': voz_limpia, 'voz_activa': voz_activa, 'vectores': vectores, 'pulso': pulso, 'textos': textos, 'cortes': cortes, 'habla': habla, 'intermedios': intermedios, 'seguir': seguir}


def atender(op, datos, w):
    return w._detector(lambda d: OPERACIONES[op](d, w), datos)
