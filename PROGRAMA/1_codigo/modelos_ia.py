# CineCaptions · By Cinema Productions
# 1_codigo/modelos_ia.py — v6.14: todas las IA locales en una tabla (qué son, qué pesan, de dónde salen, dónde corren) y cuáles bajar al instalar.
"""
    CATALOGO            una Ficha por IA. Las que viajan dentro del programa están en 2_recursos/edicion_pro/modelos; las demás se bajan, siempre dentro de la carpeta
                        que se eligió al instalar (ubicacion.py: <Base>/Modelos, <Base>/Motores o <Base>/Datos) y comprobando su SHA-256
    niveles(…)          «Ligero», «Recomendado» y «Todo» para ESTE equipo: solo lo que puede usar de verdad (tarjeta, memoria y disco) y sin contar lo que ya está
    nivel() / guardar_nivel()     el que se eligió. Quien viene de la 6.12 o la 6.13 no tiene ninguno guardado: 'todo', como siempre
    texto_para(gb)      las IA de texto que tocan con ese nivel (la usa motor_voz.ia_texto_para_esta_gpu)
    en_espera()         ¿el motor de voz e IA falta a propósito (se eligió «Ligero» y aún no se ha usado)? Entonces no es una avería
    al_usar()           tras usar la voz: lo que quedó para después se baja en segundo plano. No espera ni lanza

«Recomendado» = lo que cabe en la tarjeta CON DaVinci Resolve abierto; «Todo» añade lo grande, que se usa cuando Resolve deja sitio (Gemma 4 E4B). «Ligero» = Whisper:
subtitula desde el primer momento. GEMELO: 3_compilar/Instalador_ia.cs hace la misma cuenta antes de que haya programa; herramientas_dev/probar_instalador_ia.py
compara los dos en 200 equipos.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from collections import namedtuple

NIVELES = ('ligero', 'recomendado', 'todo')
# GB que se bajan. Lo que ocupa en el disco es lo mismo, menos PyTorch con CUDA, que llega comprimido (DISCO)
PESO = {'motor_aux': 0.2, 'whisper': 1.62, 'frases': 0.14, 'motor_cuda': 2.7, 'motor_cpu': 0.45, 'motor_mac': 0.35, 'voz_1.7B': 4.09, 'voz_0.6B': 1.6, 'alineador': 1.85,
        'gemma4': 16.03, '4B': 8.1, '1.7B': 4.08}
DISCO = {'motor_aux': 0.6, 'motor_cuda': 6.0, 'motor_cpu': 1.2, 'motor_mac': 1.0}
MARGEN_DISCO = 10.0                       # lo que tiene que quedar libre: los vídeos y las cachés de Resolve también necesitan sitio
MEMORIA_SIN_TARJETA = 12.0                # sin tarjeta NVIDIA, la voz buena va en el procesador y pide 7 GB libres: con menos memoria que esto, solo Whisper
GRANDE_WIN, GRANDE_MAC = (15.0, 9.5, 20.0), (20.0, 12.0, 28.0)      # GB de tarjeta para: Gemma 4 · Qwen3-4B · Gemma 4 con Resolve abierto

Ficha = namedtuple('Ficha', 'id nombre para mb viaja licencia origen windows mac_apple mac_intel si_no')
_P, _T, _C = 'procesador', 'tarjeta (cualquiera con DirectX 12) o procesador', 'CoreML (comprobado con el procesador) o procesador'
CATALOGO = (
    Ficha('yunet', 'YuNet', 'dónde hay caras', 0.2, True, 'MIT', 'OpenCV Zoo', _P, _P, _P, ''),
    Ficha('nanodet', 'NanoDet-Plus', 'personas y objetos', 3.8, True, 'Apache 2.0', 'OpenCV Zoo', _P, _P, _P, ''),
    Ficha('manos', 'MediaPipe Hands (2 modelos)', 'no tapar los gestos', 8.0, True, 'Apache 2.0', 'OpenCV Zoo', _P, _P, _P, ''),
    Ficha('modnet', 'MODNet', 'recortar a la persona', 25.9, True, 'Apache 2.0', 'Xenova/modnet', _T, _C, _C, ''),
    Ficha('yamnet', 'YAMNet', 'qué se oye', 7.5, True, 'Apache 2.0', 'Google', _P, _P, _P, ''),
    Ficha('depth_anything', 'Depth Anything V2 Small', 'qué está cerca y qué lejos', 49.6, True, 'Apache 2.0', 'onnx-community/depth-anything-v2-small', _T,
          _C, _C, ''),
    Ficha('deepfilternet3', 'DeepFilterNet3', 'quitar el ruido de la voz', 8.7, True, 'MIT', 'soniqo/DeepFilterNet3-ONNX', _P, _P, _P, ''),
    Ficha('silero_vad', 'Silero VAD', 'cuándo habla alguien', 2.2, True, 'MIT', 'istupakov/silero-vad-onnx', _P, _P, _P, ''),
    Ficha('rife', 'RIFE 4.25 lite', 'cámara lenta suave', 22.7, True, 'MIT', 't9749/rife-4.25-lite-onnx', _T, 'CoreML o procesador', _P, ''),
    Ficha('ppocr', 'PP-OCRv5 (solo dónde)', 'no tapar el texto que el vídeo ya trae', 4.8, True, 'Apache 2.0', 'PaddlePaddle/PP-OCRv5_mobile_det_onnx', _P, _P, _P, ''),
    Ficha('transnetv2', 'TransNet V2', 'cortes, fundidos y pasos a negro', 15.6, True, 'MIT', 'soCzech/TransNetV2 (magnusdtd/TransNetV2)', _T, _P, _P, ''),
    Ficha('lr_asd', 'LR-ASD', 'qué persona habla (color por persona)', 3.4, True, 'MIT', 'Junhua-Liao/LR-ASD', _P, _P, _P, ''),
    Ficha('beat_this', 'Beat This!', 'el pulso de la música', 10.4, True, 'MIT', 'jenila-ai/beat-this-small0-onnx', _P, _P, _P, ''),
    Ficha('whisper', 'Whisper large-v3-turbo', 'la voz a texto (siempre)', 1620, False, 'MIT', 'mobiuslabsgmbh/faster-whisper-large-v3-turbo', 'NVIDIA o procesador', _P, _P, ''),
    Ficha('e5_small', 'multilingual-e5-small', 'de qué habla cada frase', 135, False, 'MIT', 'intfloat/multilingual-e5-small', _P, _P, _P, 'el diccionario de temas'),
    Ficha('tapir', 'BootsTAPIR', 'seguir un punto del vídeo (validado; aún no lo usa nada: no entra en ningún nivel)', 110, False, 'Apache 2.0', 'aurare/tapir-bootstap-point-tracking-onnx', _P, _P, _P, 'el gráfico se queda en su sitio'),
    Ficha('qwen3_asr', 'Qwen3-ASR 1.7B / 0.6B y su alineador', 'la voz a texto, mejor', 5940, False, 'Apache 2.0', 'Qwen/Qwen3-ASR-1.7B-hf', 'NVIDIA o procesador',
          'la tarjeta de Apple', 'no va', 'Whisper'),
    Ficha('gemma4', 'Gemma 4 E4B', 'entender lo que dices y lo que se ve', 16030, False, 'Apache 2.0', 'google/gemma-4-E4B-it', 'NVIDIA de 15 GB o más',
          'la tarjeta de Apple (32 GB de memoria o más)', 'no va', 'Qwen3 o las reglas del programa'),
    Ficha('qwen3', 'Qwen3 4B / 1.7B', 'corregir y elegir palabras', 4080, False, 'Apache 2.0', 'Qwen/Qwen3-1.7B', 'NVIDIA o procesador', 'la tarjeta de Apple', 'no va',
          'las reglas del programa'),
    Ficha('sam2', 'SAM 2.1 Tiny', 'el recorte fino (apagado hasta validarlo)', 156, False, 'Apache 2.0', 'facebook/sam2.1-hiera-tiny', 'NVIDIA de 6 GB o más',
          'la tarjeta de Apple', 'no va', 'MODNet'),
)


# ------------------------------------------------------------------ qué bajar
def _listas(gpu, ram, sistema):
    """Las piezas de cada nivel, sin mirar el disco. `sistema`: 'win' · 'mac' (Apple Silicon) · 'mac_intel'. `gpu`: GB de la NVIDIA (o lo que la tarjeta de Apple puede usar)."""
    ligero = (['motor_aux'] if sistema == 'win' else []) + ['whisper', 'frases']
    if sistema == 'mac_intel' or (sistema == 'win' and gpu < 3.5 and ram < MEMORIA_SIN_TARJETA):
        return [ligero]                                                  # (no hay PyTorch nuevo para esos Mac · sin tarjeta ni memoria, no se podrían usar)
    grande, mediana, con_resolve = GRANDE_WIN if sistema == 'win' else GRANDE_MAC
    motor = 'motor_mac' if sistema == 'mac' else 'motor_cuda' if gpu >= 3.5 else 'motor_cpu'
    voz = (['voz_1.7B'] if gpu >= 7.5 else []) + (['voz_0.6B'] if gpu < 20.0 else []) + ['alineador']
    texto = ['1.7B'] + (['gemma4'] if gpu >= con_resolve else [])
    todo = ['1.7B'] + (['gemma4'] if gpu >= grande else ['4B'] if gpu >= mediana else [])
    recomendado = ligero + [motor] + voz + texto
    return [ligero, recomendado, recomendado + [t for t in todo if t not in texto]]


def niveles(gpu, ram, libre, ya=(), sistema='win'):
    """[(nivel, GB que faltan por bajar, [piezas])]: los que aportan algo y caben (`libre` en GB; None = no se sabe). `ya`: las piezas que ya están."""
    salen = []
    for nombre, piezas in zip(NIVELES, _listas(gpu, ram, sistema)):
        faltan = [p for p in piezas if p not in ya]
        disco = sum(DISCO.get(p, PESO[p]) for p in faltan)
        if salen and (libre is not None and disco + MARGEN_DISCO > libre or len(piezas) == len(salen[-1][2])):
            break
        salen.append((nombre, round(sum(PESO[p] for p in faltan), 2), piezas))
    return salen


def texto_para(gb, mac=None):
    """Las IA de texto que tocan con el nivel elegido, de la mejor a la más ligera ([] si se eligió «Ligero»)."""
    mac = sys.platform == 'darwin' if mac is None else mac
    grande, mediana, con_resolve = GRANDE_MAC if mac else GRANDE_WIN
    n = nivel()
    if n == 'ligero':
        return []
    if n == 'recomendado':
        return ['gemma4', '1.7B'] if gb >= con_resolve else ['1.7B']
    return ['gemma4', '1.7B'] if gb >= grande else ['4B'] if gb >= mediana else ['1.7B']


# ------------------------------------------------------------------ lo que se eligió
def _ruta():
    from pathlib import Path
    return Path.home() / 'DaVinciSubtitles' / 'ia_nivel.json'


_NIVEL = {'v': None}


def nivel():
    if _NIVEL['v'] is None:
        try:
            import archivos_seguros
            n = (archivos_seguros.leer_json(_ruta(), {}) or {}).get('nivel')
        except Exception:
            n = None
        _NIVEL['v'] = n if n in NIVELES else 'todo'
    return _NIVEL['v']


def guardar_nivel(n):
    if n not in NIVELES:
        return
    _NIVEL['v'] = n
    try:
        import archivos_seguros
        _ruta().parent.mkdir(parents=True, exist_ok=True)
        archivos_seguros.escribir_json(_ruta(), {'nivel': n, 'cuando': time.strftime('%Y-%m-%d %H:%M')})
    except Exception:
        pass


def pedir_texto():
    """Deja dicho a motor_texto --descargar qué IA de texto bajar (lo hereda por el entorno); sin nivel guardado decide él, como siempre."""
    import motor_voz
    os.environ.pop('CINECAPTIONS_IA_TEXTO', None)
    if nivel() == 'recomendado':
        os.environ['CINECAPTIONS_IA_TEXTO'] = ','.join(reversed(texto_para(motor_voz.vram_total_gb() or 0.0)))      # (la ligera primero: en minutos ya hay IA)


# ------------------------------------------------------------------ lo que quedó para después
def en_espera():
    if nivel() != 'ligero':
        return False
    try:
        import motor_voz
        return motor_voz.info_instalado() is None
    except Exception:
        return False


_SUBIENDO = {'hilo': None}
ESPERA_USO_S = 300                        # tras usar la voz, antes de empezar: que el GO termine tranquilo
LIBRE_DESPUES_GB = 20.0


def _siguiente():
    n = nivel()
    return NIVELES[NIVELES.index(n) + 1] if n != 'todo' else None


def al_usar(espera_s=ESPERA_USO_S):
    """Lo llama la transcripción. Sube UN nivel por sesión: Ligero → la voz buena y la IA de texto ligera; Recomendado → la grande."""
    if _SUBIENDO['hilo'] is not None or not getattr(sys, 'frozen', False):
        return
    destino = _siguiente()
    if destino is None:
        return
    _SUBIENDO['hilo'] = h = threading.Thread(target=_subir, args=(destino, espera_s), daemon=True, name='ia-al-usarla')
    h.start()


def _subir(destino, espera_s):
    try:
        import shutil
        import motor_voz
        import registro as r
        import vigilancia
        time.sleep(espera_s)
        if not motor_voz.SOPORTADO or motor_voz.instalando():
            return
        gpu, ram = motor_voz.vram_total_gb() or 0.0, _memoria_gb()
        sistema = 'mac' if sys.platform == 'darwin' else 'win'
        libre = shutil.disk_usage(motor_voz.carpeta().parent if motor_voz.carpeta().parent.exists() else motor_voz.carpeta().anchor).free / 1e9
        hay = {n: p for n, _gb, p in niveles(gpu, ram, max(0.0, libre - (LIBRE_DESPUES_GB - MARGEN_DISCO)), (), sistema)}
        if destino not in hay:                               # (no cabe o este equipo no lo aprovecha: se queda como lo eligió)
            return
        antes = nivel()
        guardar_nivel(destino)
        r.info('IA: bajo en segundo plano lo que quedó para cuando se usara. Mientras, todo sigue funcionando.', 'arranque')
        if antes == 'ligero':
            vigilancia._reparar_motor_ia('se eligió «Ligero» al instalar', r)
        else:
            motor_voz.completar_ia_texto()
    except Exception:
        try:
            import registro
            registro.excepcion(origen='IA que quedó para después')
        except Exception:
            pass


def _memoria_gb():
    try:
        if sys.platform == 'win32':
            import ctypes

            class Estado(ctypes.Structure):
                _fields_ = [('largo', ctypes.c_ulong), ('carga', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('total', 'libre', 'pt', 'pl', 'vt', 'vl', 'xl')]
            e = Estado()
            e.largo = ctypes.sizeof(e)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
            return e.total / 1024 ** 3
        return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1024 ** 3
    except Exception:
        return 0.0
