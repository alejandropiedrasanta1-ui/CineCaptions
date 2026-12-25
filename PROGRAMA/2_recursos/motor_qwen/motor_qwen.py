# CineCaptions · By Cinema Productions
# 2_recursos/motor_qwen/motor_qwen.py — motor de voz Qwen3-ASR + alineador (corre en el Python 3.12 del motor).
"""Motor de voz Qwen3-ASR de CineCaptions.

Corre en su PROPIO Python 3.14 (el que instala el paso "Motor de voz"), no
dentro del programa: torch + transformers pesan varios GB y no tienen sitio
en el .exe. El programa lo lanza como proceso aparte y habla con el por
stdout, una linea por mensaje:

    PROGRESO|0.42          fraccion hecha (0..1)
    ESTADO|texto           que esta haciendo
    LISTO|<ruta.json>      termino; las palabras estan en ese json
    ERROR|texto            no pudo

Uso:
    python motor_qwen.py --audio voz16k.wav --idioma Spanish --salida palabras.json
    python motor_qwen.py --servidor [--inactivo 120]     (v5.3: el modelo queda CARGADO y calentado)
    python motor_qwen.py --descargar [--modelo 1.7B|0.6B]
    python motor_qwen.py --comprobar

v5.3, el modo servidor: cargar el motor cuesta ~11 s de imports + ~8 s de modelo y la PRIMERA pasada otros ~20 s (CUDA
inicializa sus nucleos al primer uso); las siguientes tardan ~5 s para 24 s de audio. El servidor paga todo eso UNA vez, en
cuanto el usuario pulsa GO (mientras Resolve renderiza el audio), calienta el modelo con 3 s de audio sintetico y atiende
pedidos por stdin (una linea JSON {"audio","idioma","salida"} por pedido) hasta 'inactivo' segundos sin trabajo. Los tramos
de un audio largo se procesan en LOTE (varios a la vez en la GPU: ~2,6x mas rapido que uno por uno).

v5.5.8 (motor 2.0): Qwen3-ASR NATIVO de Transformers 5 (sin el paquete qwen-asr, que fijaba transformers 4.57): modelos
«-hf» (Qwen/Qwen3-ASR-1.7B-hf, Qwen/Qwen3-ForcedAligner-0.6B-hf), AutoModelForMultimodalLM para el texto y
AutoModelForTokenClassification para los tiempos de cada palabra. Mismo protocolo y mismo json de salida.

El json de salida: {"idioma": "Spanish", "modelo": "...", "palabras":
[{"word": "Hola,", "start": 0.42, "end": 0.71}, ...]} — lo mismo que da
faster-whisper, para que el resto del programa no note la diferencia.
"""
import argparse
import json
import os
import sys
import time
import unicodedata

os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
# v6.12: desde transformers 5.27, cargar un modelo bajaba «kernels» (código de terceros) de internet y sin red fallaba: apagado
os.environ['USE_HUB_KERNELS'] = 'NO'
# v6.07 (usuarios: «va muy lento»): descargas por HTTP normal, no por Xet. Medido el 2026-12-01 con Qwen3-ASR-0.6B: con Xet se quedó en
# 12 MB más de 5 minutos; sin Xet, 1,6 GB en ~3 min. El motor auxiliar (motor_compat) ya lo hacía así; los tiempos de espera, los mismos.
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
os.environ.setdefault('HF_HUB_ETAG_TIMEOUT', '20')
os.environ.setdefault('HF_HUB_DOWNLOAD_TIMEOUT', '30')

REPO_ASR = {'1.7B': 'Qwen/Qwen3-ASR-1.7B-hf', '0.6B': 'Qwen/Qwen3-ASR-0.6B-hf'}
REPO_ALINEADOR = 'Qwen/Qwen3-ForcedAligner-0.6B-hf'
# v6.13: los idiomas que el alineador acepta por su nombre; con otro («Turkish») lanza un error y el video entero se daba por fallido (cuatro intentos,
# y al segundo video Qwen3-ASR se apagaba). Con None mide igual y motor_voz decide con el idioma detectado (IdiomaSinTiempos)
ALINEABLES = {'Chinese', 'English', 'Cantonese', 'French', 'German', 'Italian', 'Japanese', 'Korean', 'Portuguese', 'Russian', 'Spanish'}
# El alineador acepta hasta 180 s; se corta antes, en un silencio, para que
# cada tramo quepa holgado en max_new_tokens y el progreso avance seguido.
TRAMO_S = 90.0
VERSION_MOTOR = '2.0.0'


def decir(tipo, texto=''):
    sys.stdout.write(f'{tipo}|{texto}\n')
    sys.stdout.flush()


def mps_disponible(torch):
    """v5.86: la tarjeta de una Mac con Apple Silicon (Metal), si este torch la ve."""
    try:
        return sys.platform == 'darwin' and torch.backends.mps.is_available()
    except Exception:
        return False


def memoria_mps(torch):
    """v5.86: GB que Metal deja usar a la tarjeta de la memoria unificada (~2/3 de la RAM; ~3/4 desde 36 GB)."""
    try:
        return torch.mps.recommended_max_memory() / 1024 ** 3
    except Exception:
        return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1024 ** 3 * 2 / 3


def elegir_dispositivo(pedido):
    import torch
    if pedido == 'cpu':
        return 'cpu', torch.float32, 0
    if torch.cuda.is_available():
        vram = torch.cuda.get_device_properties(0).total_memory / 1024 ** 3
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        return 'cuda:0', dtype, vram
    if mps_disponible(torch):            # (v5.86: bf16 en la tarjeta de Apple, como en NVIDIA; macOS 14 o más, el mínimo del programa)
        return 'mps', torch.bfloat16, memoria_mps(torch)
    return 'cpu', torch.float32, 0


def elegir_modelo(pedido, dispositivo, vram):
    if pedido in REPO_ASR:
        return pedido
    # 1.7B en bf16 ocupa ~4 GB + 1,2 GB el alineador: con menos de 8 GB de
    # VRAM, o en CPU, va el 0.6B (mas ligero y bastante mas rapido)
    return '1.7B' if dispositivo.startswith(('cuda', 'mps')) and vram >= 7.5 else '0.6B'


def _con_motor_texto():
    """El Python del motor es «embebido» (su ._pth) y NO pone la carpeta del script en sys.path (v5.67): sin esto «import motor_texto» falla."""
    aqui = os.path.dirname(os.path.abspath(__file__))
    if aqui not in sys.path:
        sys.path.insert(0, aqui)


def descargar(modelo):
    repos = [REPO_ASR[modelo], REPO_ALINEADOR]
    _con_motor_texto()
    from descargas_ia import descargar_repo                       # v6.13: retoma lo que quedó a medias
    from motor_texto import ya_descargado
    for i, repo in enumerate(repos):
        if ya_descargado(repo):              # v6.12: como la IA de texto (v5.64): al reparar se baja SOLO lo que falta, no una versión nueva de lo que hay
            decir('ESTADO', f'Ya está: {repo}')
        else:
            decir('ESTADO', f'Descargando {repo}')
            descargar_repo(repo, lambda texto: decir('ESTADO', texto))
        decir('PROGRESO', f'{(i + 1) / len(repos):.3f}')


def _limpio(palabra):
    """Lo que el alineador ve de una palabra: letras, numeros y apostrofos, sin signos (el MISMO filtro que Qwen3ASRProcessor._is_kept_char)."""
    return ''.join(ch for ch in palabra if ch == "'" or unicodedata.category(ch)[0] in 'LN')


def _sin_espacios(ch):
    """Escrituras que no separan las palabras con espacios (chino, japones): cada unidad del alineador es una palabra."""
    c = ord(ch)
    return 0x3040 <= c <= 0x30FF or 0x3400 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF or 0x20000 <= c <= 0x2FA1F


def casar_con_texto(texto, items, offset):
    """Devuelve las palabras CON su puntuacion y con los tiempos del alineador.

    El alineador limpia los signos ("Hola," -> "Hola"); los subtitulos los
    necesitan. Cada item: {'text', 'start_time', 'end_time'} (segundos).
    v6.12: se casa por CONTENIDO, no contando: cada palabra del texto toma las
    unidades del alineador que cubren sus letras. Contando, bastaba una de mas
    (coreano: parte «학교에» en 2; «™», un apostrofo suelto) para que todas las
    siguientes llevaran el tiempo de otra; y el chino y el japones perdian los
    signos (sin puntos no hay finales de frase).
    """
    def palabra(w, primero, ultimo):
        return {'word': w, 'start': round(float(primero['start_time']) + offset, 3),
                'end': round(float(ultimo['end_time']) + offset, 3)}
    palabras, j = [], 0
    for w in texto.split():
        letras = _limpio(w)
        if not letras:
            if palabras:
                palabras[-1]['word'] += w
            continue
        if j >= len(items):
            break
        ini, cubierto = j, ''
        while j < len(items) and len(cubierto) < len(letras):
            t = _limpio(str(items[j]['text']))
            if cubierto and not letras.startswith(cubierto + t):
                break                                  # (la unidad ya es de la palabra siguiente)
            cubierto += t
            j += 1
        grupo = items[ini:j]
        if len(grupo) > 1 and any(_sin_espacios(ch) for ch in letras):
            pos = 0                                    # sin espacios: una palabra por unidad, con los signos que la siguen
            for k, it in enumerate(grupo):
                faltan, fin = len(_limpio(str(it['text']))), pos
                while fin < len(w) and (faltan > 0 or not _limpio(w[fin])):
                    faltan -= 1 if _limpio(w[fin]) else 0
                    fin += 1
                trozo = w[pos:] if k == len(grupo) - 1 else w[pos:fin]
                pos = fin
                if trozo:
                    palabras.append(palabra(trozo, it, it))
        else:
            palabras.append(palabra(w, grupo[0], grupo[-1]))
    return palabras


def tramos(wav, sr, max_s=TRAMO_S, buscar_s=5.0, ventana_ms=100.0):
    """[(trozo, offset_s)]: el audio partido en tramos de hasta max_s, cada corte en el punto mas silencioso de los
    buscar_s de alrededor (ventana de ventana_ms). Los trozos juntos son el audio entero, sin huecos ni solapes."""
    import numpy as np
    total = len(wav)
    maximo = int(max_s * sr)
    if total <= maximo:
        return [(wav, 0.0)]
    margen, ventana = int(buscar_s * sr), max(4, int(ventana_ms / 1000.0 * sr))
    out, ini = [], 0
    while total - ini > maximo:
        corte = ini + maximo
        izq, der = max(ini, corte - margen), min(total, corte + margen)
        if der - izq > ventana:
            energia = np.abs(wav[izq:der])
            sumas = np.convolve(energia, np.ones(ventana, dtype=np.float32), mode='valid')
            k = int(np.argmin(sumas))
            corte = izq + k + int(np.argmin(energia[k:k + ventana]))
        corte = min(max(corte, ini + 1), total)
        out.append((wav[ini:corte], ini / sr))
        ini = corte
    if ini < total:
        out.append((wav[ini:], ini / sr))
    return out


def _lote(dispositivo, vram):
    """Tramos que se procesan a la vez en la GPU (el 1.7B + alineador pasa de ~4,5 GB a ~6 GB con 4)."""
    if not dispositivo.startswith('cuda'):
        return 1
    # v6.07: con menos de 20 GB, de UNO en uno. Medido el 2026-12-01 (RTX 5070 Ti, 510 s de audio en español, mismo texto): el 1.7B con
    # lote 2 iba a 7,9x y pico de 6,8 GB; con lote 1, 9,1x y 6,15 GB (los tramos de distinto largo se rellenaban). El 0.6B: 8,8x/4,47 GB → 9,6x/3,82 GB.
    return 4 if vram >= 20 else 1


class SinRam(Exception):
    """v6.14: estos pesos no se pueden preparar en la RAM (una tarjeta sin bf16…): se cargan cuando la tarjeta esté libre, no antes."""


class Motor:
    """Qwen3-ASR + alineador cargados (lo caro, una vez)."""
    al_cpu, sitio = False, None             # (v6.14: el alineador en el procesador; dónde están los pesos: sitio_ia)

    def __init__(self, modelo_pedido, dispositivo_pedido, en_ram=False):
        from transformers import AutoModelForMultimodalLM, AutoModelForTokenClassification, AutoProcessor
        self.dispositivo, self.dtype, vram = elegir_dispositivo(dispositivo_pedido)
        self.modelo = elegir_modelo(modelo_pedido, self.dispositivo, vram)
        self.lote = _lote(self.dispositivo, vram)
        decir('ESTADO', f'Cargando Qwen3-ASR {self.modelo} en {"GPU" if self.dispositivo != "cpu" else "CPU"}')
        t0 = time.time()
        # v5.64: desde lo que ya está en el equipo (motor_texto.ruta_local), sin preguntar a Hugging Face: una versión nueva del modelo ya no
        # se baja en mitad de GO ni, sin conexión, se espera el tiempo de espera de cada archivo.
        # v5.67: el Python del motor es «embebido» (su ._pth) y NO pone la carpeta del script en sys.path: sin esto el import fallaba y,
        # desde la 5.64, Qwen3-ASR caía siempre a Whisper («No module named 'motor_texto'»).
        _con_motor_texto()
        from motor_texto import ruta_obligada
        # v6.12: si no está entero, se dice y se sale YA (GO sigue con Whisper): antes from_pretrained se ponía a bajar 4 GB en mitad de GO
        asr, alineador = ruta_obligada(REPO_ASR[self.modelo]), ruta_obligada(REPO_ALINEADOR)
        self.proc = AutoProcessor.from_pretrained(asr)
        import sitio_ia
        import torch
        # v6.14: en NVIDIA los pesos se preparan en la RAM y suben a la tarjeta (sitio_ia): entre un GO y el siguiente se aparcan ahí y la tarjeta queda libre
        con_sitio = self.dispositivo.startswith('cuda') and self.dtype == torch.bfloat16
        self.asr = sitio_ia.abrir(asr, self.dtype) if con_sitio else None
        con_sitio = self.asr is not None                   # (si no se pudieron abrir sobre el archivo, se carga en la tarjeta como siempre)
        if en_ram and not con_sitio:
            raise SinRam()
        if self.asr is None:
            self.asr = AutoModelForMultimodalLM.from_pretrained(asr, dtype=self.dtype, device_map=self.dispositivo).eval()
        self.proc_al = AutoProcessor.from_pretrained(alineador)
        # v6.07: el alineador puede ir en el PROCESADOR con la voz en la tarjeta (--alineador cpu): medido con el 1.7B, pico de 6,15 GB → 4,44 GB,
        # el mismo texto y los mismos tiempos por palabra (mediana 0 ms de diferencia), 9,1x → 4,5x tiempo real. Para tarjetas con 5-6,5 GB libres.
        al_cpu = os.environ.get('CINECAPTIONS_ALINEADOR') == 'cpu' and self.dispositivo != 'cpu'
        self.alineador = sitio_ia.abrir(alineador, self.dtype) if con_sitio and not al_cpu else None
        partes = [m for m in (self.asr, self.alineador) if m is not None]
        if self.alineador is None:
            self.alineador = AutoModelForTokenClassification.from_pretrained(alineador, dtype=torch.float32 if al_cpu else self.dtype,
                                                                             device_map='cpu' if al_cpu else self.dispositivo).eval()
        self.sitio = sitio_ia.Sitio(partes, self.dispositivo) if con_sitio else None
        self.al_cpu = al_cpu
        if self.sitio and not en_ram:
            self.sitio.subir()
        if not en_ram:
            sitio_ia.con_prisa(self.dispositivo)
        if al_cpu:
            decir('ESTADO', 'Alineador de palabras en el procesador (la tarjeta queda para la voz y Resolve)')
        decir('ESTADO', f'Modelo listo en {time.time() - t0:.1f} s')

    def _escribir(self, ent):
        """v6.14: lo oído, con el paso grabado en la tarjeta (pasos_grabados: lo mismo que generate(), en menos tiempo) o con generate() donde no se puede."""
        import torch
        largo = ent['input_ids'].shape[1]
        pg = None
        try:
            _con_motor_texto()
            import pasos_grabados as pg
            if pg.sirve(self.asr):
                extra = {k: v for k, v in ent.items() if k not in ('input_ids', 'attention_mask')}
                filas = pg.generar(self.asr, ent, 1024, extra)
                relleno = self.asr.generation_config.pad_token_id or 0
                n = max(1, max(len(f) for f in filas))
                return torch.tensor([f + [relleno] * (n - len(f)) for f in filas])
        except Exception as e:
            from motor_texto import _es_sin_memoria
            if _es_sin_memoria(e):
                raise
            if pg is not None:
                pg.apagar()
            decir('ESTADO', f'Sigo sin el paso grabado ({type(e).__name__})')
        return self.asr.generate(**ent, max_new_tokens=1024, do_sample=False)[:, largo:]

    def transcribir(self, audios, idioma, contexto=''):
        """audios: [np.float32 a 16 kHz]. Devuelve [(texto, idioma, [items del alineador])] en el mismo orden.
        contexto (v5.5.17): vocabulario del video (nombres que el usuario ya corrigió, texto que aparece en pantalla) como «system prompt» de
        Qwen3-ASR (contextual biasing: «Xela», «FIFA», «Glass Collective» se oyen bien desde el principio)."""
        import torch
        n = len(audios)
        with torch.inference_mode():
            try:
                ent = self.proc.apply_transcription_request(audio=list(audios), language=[idioma or None] * n,
                                                            **({'prompt': [contexto] * n} if contexto else {}))
            except TypeError:                             # (un Transformers sin «prompt»: sin vocabulario, como siempre)
                ent = self.proc.apply_transcription_request(audio=list(audios), language=[idioma or None] * n)
            ent = ent.to(self.asr.device, self.asr.dtype)
            leidos = self.proc.decode(self._escribir(ent), return_format='parsed')
            if isinstance(leidos, dict):
                leidos = [leidos]
            textos = [(r.get('transcription') or '').strip() for r in leidos]
            idiomas = [idioma or r.get('language') or '' for r in leidos]
            items = [[] for _ in range(n)]
            con_texto = [i for i in range(n) if textos[i] and idiomas[i]]
            if con_texto:
                ent_al, listas = self.proc_al.prepare_forced_aligner_inputs(
                    audio=[audios[i] for i in con_texto], transcript=[textos[i] for i in con_texto],
                    language=[idiomas[i] if idiomas[i] in ALINEABLES else None for i in con_texto])
                ent_al = ent_al.to(self.alineador.device, self.alineador.dtype)
                if self.al_cpu:                            # (el alineador en el procesador sí usa todos los núcleos: con prioridad baja, como siempre)
                    import sitio_ia
                    sitio_ia.con_prisa('cpu')
                sal = self.alineador(**ent_al)
                if self.al_cpu:
                    sitio_ia.con_prisa(self.dispositivo)
                tiempos = self.proc_al.decode_forced_alignment(
                    logits=sal.logits, input_ids=ent_al['input_ids'], word_lists=listas,
                    timestamp_token_id=self.alineador.config.timestamp_token_id)
                for i, t in zip(con_texto, tiempos):
                    items[i] = list(t)
        return list(zip(textos, idiomas, items))


def cargar_modelo(modelo_pedido, dispositivo_pedido, en_ram=False):
    """(motor, dispositivo, modelo) — lo caro, una vez. v6.14: `en_ram` = sin tocar aún la tarjeta (motor.sitio.subir() cuando toque)."""
    m = Motor(modelo_pedido, dispositivo_pedido, en_ram)
    return m, m.dispositivo, m.modelo


def calentar(motor, dispositivo):
    """Una pasada corta con 3 s de «voz» sintetica: la primera inferencia de CUDA tarda ~20 s (inicializa nucleos y
    manejadores); hecha aqui, la del usuario ya sale en ~5 s. Nunca lanza."""
    try:
        import numpy as np
        sr = 16000
        t = np.arange(3 * sr) / sr
        voz = (0.25 * np.sin(2 * np.pi * 180 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
               + 0.12 * np.sin(2 * np.pi * 540 * t)).astype('float32')
        t0 = time.time()
        motor.transcribir([voz], 'Spanish')
        decir('ESTADO', f'Motor calentado en {time.time() - t0:.1f} s')
    except Exception as e:                                 # un calentamiento fallido no impide trabajar
        decir('ESTADO', f'Calentamiento omitido ({type(e).__name__})')


def transcribir_con(motor, ruta_audio, idioma, salida, dispositivo, modelo, t0=None, contexto=''):
    """Transcribe con el modelo YA cargado y escribe el json. Los tramos van en lote."""
    import numpy as np
    import soundfile as sf
    t0 = t0 or time.time()
    wav, sr = sf.read(ruta_audio, dtype='float32', always_2d=False)
    if wav.ndim > 1:
        wav = wav.mean(axis=1).astype(np.float32)
    if sr != 16000:
        import librosa
        wav = librosa.resample(wav, orig_sr=sr, target_sr=16000).astype(np.float32)
        sr = 16000
    partes = [(trozo, offset) for trozo, offset in tramos(wav, sr) if len(trozo) >= sr * 0.3]
    total = len(wav) / sr
    palabras, idiomas = [], []
    decir('PROGRESO', '0.0')
    lote = max(1, int(getattr(motor, 'lote', 1) or 1))
    for k in range(0, len(partes), lote):
        grupo = partes[k:k + lote]
        resultados = motor.transcribir([trozo for trozo, _ in grupo], idioma or None, contexto)
        for (trozo, offset), (texto, idioma_res, items) in zip(grupo, resultados):
            if idioma_res:
                idiomas.append(idioma_res)
            if texto and items:
                palabras.extend(casar_con_texto(texto, items, offset))
        ultimo, off = grupo[-1][0], grupo[-1][1]
        decir('PROGRESO', f'{min(1.0, (off + len(ultimo) / sr) / total):.3f}')
    resultado = {'motor': 'qwen3-asr', 'version_motor': VERSION_MOTOR, 'modelo': REPO_ASR[modelo],
                 'dispositivo': dispositivo, 'idioma': idioma or (max(set(idiomas), key=idiomas.count) if idiomas else ''),
                 'segundos': round(time.time() - t0, 1), 'contexto': contexto, 'palabras': palabras}
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump(resultado, f, ensure_ascii=False)
    decir('LISTO', salida)


def transcribir(ruta_audio, idioma, salida, modelo_pedido, dispositivo_pedido, contexto=''):
    """Una sola pasada (sin servidor): carga, transcribe y termina."""
    t0 = time.time()
    motor, dispositivo, modelo = cargar_modelo(modelo_pedido, dispositivo_pedido)
    transcribir_con(motor, ruta_audio, idioma, salida, dispositivo, modelo, t0, contexto)


def adelantar_pesos(modelo):
    """v6.12: mientras el procesador importa torch y transformers (~10 s) el disco estaba parado: un hilo va leyendo los pesos (voz + alineador, ~5 GB)
    para que al cargarlos ya estén en la memoria de archivos de Windows. Solo la lectura: no ocupa memoria del programa y no cambia nada más."""
    import threading

    def leer():
        try:
            _con_motor_texto()
            from motor_texto import ruta_local
            trozo = bytearray(8 << 20)
            for repo in (REPO_ASR[modelo], REPO_ALINEADOR):
                carpeta = ruta_local(repo)
                for n in sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else []:
                    if n.endswith('.safetensors'):
                        with open(os.path.join(carpeta, n), 'rb', buffering=0) as f:
                            while f.readinto(trozo):
                                pass
        except Exception:
            pass
    if modelo in REPO_ASR:                                 # («auto» se decide al ver la tarjeta: entonces, como siempre)
        threading.Thread(target=leer, daemon=True, name='adelantar-pesos').start()


def servidor(modelo_pedido, dispositivo_pedido, inactivo, espera=False):
    """El motor queda cargado y calentado; atiende pedidos por stdin hasta 'inactivo' segundos sin trabajo.
    v6.14: `espera` = prepararlo en la RAM (el usuario acaba de elegir un video) y no tocar la tarjeta hasta «tarjeta» o el primer pedido."""
    import queue
    import threading
    try:
        motor, dispositivo, modelo = cargar_modelo(modelo_pedido, dispositivo_pedido, espera)
    except SinRam:
        motor, dispositivo, modelo = None, 'cuda:0', modelo_pedido
    _con_motor_texto()
    import sitio_ia
    from motor_texto import hay_pedido
    fria = bool(espera)                                    # (aún sin tocar la tarjeta)
    if not fria and not hay_pedido():
        calentar(motor, dispositivo)                       # v6.12: con el audio del usuario ya esperando, la primera pasada es la suya
    cola = queue.Queue()

    def leer():
        for linea in sys.stdin:
            cola.put(linea)
        cola.put(None)
    threading.Thread(target=leer, daemon=True).start()
    decir('LISTA', REPO_ASR.get(modelo, str(modelo)))

    def ocupar():
        """Los pesos, a la tarjeta (si aún no están)."""
        nonlocal motor, dispositivo, modelo
        if motor is None:
            motor, dispositivo, modelo = cargar_modelo(modelo_pedido, dispositivo_pedido)
        elif motor.sitio and not motor.sitio.dentro:
            motor.sitio.subir()
        else:
            return False
        decir('OCUPADA', '')
        sitio_ia.con_prisa(dispositivo)
        return True
    while True:
        try:
            linea = cola.get(timeout=600.0 if fria else inactivo if not motor or not motor.sitio or motor.sitio.dentro else max(inactivo, 480.0))
        except queue.Empty:
            if motor and motor.sitio and motor.sitio.dentro:         # v6.14: un rato sin trabajo: deja libre la tarjeta; si sigue sin haberlo, se cierra
                linea = 'aparcar'
            else:
                break
        if linea is None or linea.strip() == 'salir':
            break
        linea = linea.strip()
        if not linea:
            continue
        if linea == 'aparcar':                             # v6.14: la tarjeta, libre; el motor sigue vivo y vuelve en un momento
            if motor and not motor.sitio and dispositivo.startswith('cuda'):
                break                                      # (cargado directamente en la tarjeta: no se puede aparcar)
            if motor and motor.sitio:
                motor.sitio.bajar()
            decir('APARCADA', f'{motor.sitio.retiene():.2f}' if motor and motor.sitio else '')
            continue
        if linea == 'tarjeta':
            try:
                if ocupar():
                    if fria and cola.empty():
                        calentar(motor, dispositivo)
                    fria = False
            except Exception as e:                         # (sin sitio ahora: el pedido lo volverá a intentar)
                decir('ESTADO', f'El motor de voz aún no cabe en la tarjeta ({type(e).__name__})')
            continue
        try:
            orden = json.loads(linea)
            ocupar()
            fria = False
            sitio_ia.con_prisa(dispositivo)
            transcribir_con(motor, orden['audio'], orden.get('idioma') or '', orden['salida'], dispositivo, modelo,
                            contexto=str(orden.get('contexto') or '')[:2000])
        except Exception as e:
            import traceback
            traceback.print_exc(file=sys.stderr)
            decir('ERROR', f'{type(e).__name__}: {e}'.replace('\n', ' ')[:500])
    decir('FIN', 'inactivo')
    os._exit(0)                                            # v6.14: la tarjeta queda libre ya, sin desmontar torch pieza a pieza


def comprobar():
    import torch
    import transformers
    from transformers import AutoModelForMultimodalLM, AutoModelForTokenClassification  # noqa: F401
    disp, _, vram = elegir_dispositivo('auto')
    gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else ''
    if disp == 'mps':                    # (v5.86: «Apple M2 Pro», lo que se ve en Ajustes)
        import subprocess
        try:
            gpu = subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True, text=True, timeout=5).stdout.strip()
        except Exception:
            pass
        gpu = gpu or 'Apple Silicon'
    info = {'torch': torch.__version__, 'transformers': transformers.__version__,
            'cuda': torch.cuda.is_available(), 'mps': disp == 'mps', 'gpu': gpu,
            'vram_gb': round(vram, 1), 'modelo_auto': elegir_modelo('auto', disp, vram), 'version_motor': VERSION_MOTOR}
    decir('LISTO', json.dumps(info))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--audio')
    ap.add_argument('--idioma', default='')
    ap.add_argument('--salida')
    ap.add_argument('--modelo', default='auto')
    ap.add_argument('--dispositivo', default='auto')
    ap.add_argument('--descargar', action='store_true')
    ap.add_argument('--comprobar', action='store_true')
    ap.add_argument('--servidor', action='store_true')
    ap.add_argument('--espera', action='store_true')       # v6.14: prepararse en la RAM sin tocar la tarjeta hasta que lo pidan
    ap.add_argument('--inactivo', type=float, default=120.0)
    ap.add_argument('--contexto', default='')
    ap.add_argument('--alineador', default='')          # v6.07: 'cpu' = el alineador en el procesador (ver Motor)
    a = ap.parse_args()
    if a.alineador:
        os.environ['CINECAPTIONS_ALINEADOR'] = a.alineador
    try:                                   # v6.02: si el programa se cierra, este motor sale ya (motor_texto.vigilar_padre)
        _con_motor_texto()                 # (v6.12: sin esto el import fallaba en silencio con el Python embebido y el motor NO se cerraba)
        from motor_texto import vigilar_padre
        vigilar_padre()
    except Exception:
        pass
    if a.servidor or a.audio:
        adelantar_pesos(a.modelo)
    try:
        if a.servidor:
            servidor(a.modelo, a.dispositivo, a.inactivo, a.espera)
        elif a.comprobar:
            comprobar()
        elif a.descargar:
            if a.modelo not in REPO_ASR:
                disp, _, vram = elegir_dispositivo(a.dispositivo)
                a.modelo = elegir_modelo('auto', disp, vram)
            descargar(a.modelo)
            decir('LISTO', a.modelo)
        else:
            transcribir(a.audio, a.idioma, a.salida, a.modelo, a.dispositivo, a.contexto)
    except Exception as e:  # el programa necesita el motivo en una linea
        import traceback
        traceback.print_exc(file=sys.stderr)
        decir('ERROR', f'{type(e).__name__}: {e}'.replace('\n', ' ')[:500])
        sys.exit(1)


if __name__ == '__main__':
    main()
