# CineCaptions · By Cinema Productions
# 1_codigo/motor_voz.py — motor de voz e IA Qwen3 en su propio Python 3.12: instalar, detectar y transcribir.
"""
motor_voz.py
------------
El motor de voz de CineCaptions desde la v5.1: Qwen3-ASR (Alibaba, 2026) con
su alineador Qwen3-ForcedAligner para los tiempos de cada palabra. Whisper
large-v3-turbo queda de respaldo.

Por que va APARTE del programa
==============================
Qwen3-ASR solo da tiempos por palabra con su alineador, y el alineador solo
corre con PyTorch + transformers: varios GB que no caben en el .exe. Asi que
el motor vive en su propia carpeta, con su propio Python embebido:

    %LOCALAPPDATA%\\CineCaptions\\motor_qwen\\
        python\\              Python 3.14.11 embebido + torch + transformers 5 (v5.5.8; antes 3.12 + qwen-asr; v5.36: 3.14.9)
        listo.json           se escribe al final: si no esta, no se usa

    Mac con Apple Silicon (v5.86): ~/Library/Application Support/CineCaptions/motor_qwen/python/bin/python3.14 (el Python portátil de
    python-build-standalone), torch de PyPI con la tarjeta de Apple («mps»); lo instala el programa al abrir (vigilancia._motor_ia_en_mac).

Lo instala el paso "Motor de voz" del instalador (o Ajustes > General >
Motor de voz). El programa lo lanza como proceso por cada transcripcion
(2_recursos/motor_qwen/motor_qwen.py) y lee su avance por stdout.

Cuando NO se usa (y se usa Whisper sin que el usuario tenga que hacer nada):
  * no esta instalado, o la instalacion quedo a medias;
  * el idioma no esta entre los 11 que el alineador sabe medir;
  * el usuario eligio Whisper en Ajustes;
  * el motor falla por lo que sea (se avisa y se sigue con Whisper).
"""
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

from i18n import tr

# v5.5.8 (motor 2.0): Python 3.14 + Qwen3-ASR NATIVO de Transformers 5 (modelos «-hf»); un motor 1.x (Python 3.12 + qwen-asr)
# ya no cuenta como instalado y el instalador lo rehace solo
VERSION_ENTORNO = '2.0.0'
PYTHON_EMBEBIDO = 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip'   # v6.10: 3.14.11, la última 3.14 (el mismo que motor_compat); los 3.14.x ya instalados siguen valiendo
PYTHON_DLL = 'python314.dll'
GET_PIP = 'https://bootstrap.pypa.io/get-pip.py'
# torch según el driver (v5.53; v6.12: 2.16, que trae CUDA en paquetes nvidia-* aparte): CUDA 13.2 (torch 2.16) con driver ≥ 595; de 580 a 594 se queda CUDA 13.0 (2.14.1: PyTorch
# 2.15 ya no publica cu130); < 580 → CUDA 12.8 (2.11.0, la última cu128)
TORCH = {'cu132': '2.16.0', 'cu130': '2.14.1', 'cu128': '2.11.0', 'cpu': '2.16.0'}
INDICE_TORCH = {k: f'https://download.pytorch.org/whl/{k}' for k in TORCH}
DRIVER_CUDA13 = 580
DRIVER_CUDA132 = 595
TORCH_ACEPTADOS = {'2.14.1+cpu', '2.15.0+cpu', '2.15.0+cu132', '2.15.0'}   # lo que pusieron instaladores anteriores: sigue valiendo (sin 2 GB de descarga ni «faltan modelos» en salud)
REPOS_ASR = {'1.7B': ('Qwen/Qwen3-ASR-1.7B-hf', 1_000_000_000), '0.6B': ('Qwen/Qwen3-ASR-0.6B-hf', 400_000_000)}
REPO_ALINEADOR = ('Qwen/Qwen3-ForcedAligner-0.6B-hf', 400_000_000)
# v5.46: las IA de texto, de la mejor a la más ligera: (clave de motor_texto.REPOS, repo, bytes mínimos descargados, GB libres que necesita, GB
# que ocupa cargada). Medido el 2026-10-26 en una RTX 5070 Ti con el LOTE de 12: Gemma 4 E4B 8,7 GB (pico 11,1).
# v6.02 (el usuario: «tiene muchas IA locales, elimina o unifícalas»): fuera Qwen3.5-4B (9,4 GB de descarga). Era el respaldo de Gemma pero pedía
# MÁS memoria libre que ella (12,5 GB contra 11,5): cuando Gemma no cabía, tampoco; solo servía si Gemma fallaba al cargar, y para eso está la 1.7B.
MODELOS_TEXTO = (('gemma4', 'google/gemma-4-E4B-it', 15_000_000_000, 11.5, 9.0),
                 ('4B', 'Qwen/Qwen3-4B-Instruct-2507', 3_000_000_000, 10.5, 9.5),
                 ('1.7B', 'Qwen/Qwen3-1.7B', 1_000_000_000, 0.0, 4.0))
# los que ya no se usan y se borran del disco: los del motor 1.x (~6 GB) y, desde la v6.02, Qwen3.5-4B (9,4 GB)
REPOS_VIEJOS = ('Qwen/Qwen3-ASR-1.7B', 'Qwen/Qwen3-ASR-0.6B', 'Qwen/Qwen3-ForcedAligner-0.6B', 'Qwen/Qwen3.5-4B')
SIN_VENTANA = 0x08000000 if sys.platform == 'win32' else 0
# v5.86 (pedido: «en Mac aún no están todos los estilos y funciones»): el motor también en las Mac con Apple Silicon. Su Python es el
# portátil de python-build-standalone (python.org no publica uno embebible para Mac), en ~/Library/Application Support/CineCaptions/motor_qwen;
# torch de PyPI (con la tarjeta de Apple, «mps») y las mismas librerías fijadas. En las Mac Intel no hay torch nuevo: Whisper y reglas.
import platform as _platform
ES_MAC = sys.platform == 'darwin'
SOPORTADO = sys.platform == 'win32' or (ES_MAC and _platform.machine() == 'arm64')
PYTHON_MAC = ('https://github.com/astral-sh/python-build-standalone/releases/download/20261215/'
              'cpython-3.14.11%2B20261215-aarch64-apple-darwin-install_only_stripped.tar.gz',
              '31560ea435133f1f81691492e56a84471e618ce242a835eb87e24c79c57c993c')
TORCH_MAC = '2.16.0'                     # (la de PyPI: en la Mac trae la tarjeta de Apple; sin etiqueta +cpu/+cu…)
# En la Mac la memoria es una sola (unificada): Gemma 4 E4B va ENTERA a la tarjeta (en Windows sus 5,25 GB de «per-layer embeddings» quedan en
# la RAM): necesita más que en una NVIDIA
NECESITA_MAC = {'gemma4': 17.0}
# v5.5.8: los servidores de IA (voz y texto) con prioridad BAJA: la interfaz no se traba mientras trabajan (sin competencia van igual)
SERVIDOR = SIN_VENTANA | (0x00004000 if sys.platform == 'win32' else 0)          # + BELOW_NORMAL_PRIORITY_CLASS
# v6.14: eso vale para lo que se adelanta (al abrir el programa). Con el usuario ESPERANDO (GO) van con prioridad normal: con el PC ocupado, a los de prioridad
# baja Windows no les daba turno (medido el 2026-12-25 con el PC al 100 %: ~1000 ms por paso frente a ~220, y una carga que no acabó en 228 s). La interfaz no lo
# nota: en la tarjeta el motor usa 4 hilos como mucho, y en el procesador él mismo baja su prioridad (motor_qwen/sitio_ia.con_prisa)
CON_PRISA = SIN_VENTANA | (0x00000020 if sys.platform == 'win32' else 0)         # + NORMAL_PRIORITY_CLASS


def dar_prisa(proceso):
    """v6.14: prioridad normal para un motor que arrancó sin prisa y al que ahora se espera. Nunca lanza."""
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        k = ctypes.WinDLL('kernel32')
        k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        k.SetPriorityClass(int(proceso._handle), 0x20)
    except Exception:
        pass

# codigo ISO del programa -> nombre que entiende Qwen3-ASR
IDIOMAS_QWEN = {
    'zh': 'Chinese', 'en': 'English', 'yue': 'Cantonese', 'ar': 'Arabic', 'de': 'German',
    'fr': 'French', 'es': 'Spanish', 'pt': 'Portuguese', 'id': 'Indonesian', 'it': 'Italian',
    'ko': 'Korean', 'ru': 'Russian', 'th': 'Thai', 'vi': 'Vietnamese', 'ja': 'Japanese',
    'tr': 'Turkish', 'hi': 'Hindi', 'ms': 'Malay', 'nl': 'Dutch', 'sv': 'Swedish',
    'da': 'Danish', 'fi': 'Finnish', 'pl': 'Polish', 'cs': 'Czech', 'tl': 'Filipino',
    'fil': 'Filipino', 'fa': 'Persian', 'el': 'Greek', 'ro': 'Romanian', 'hu': 'Hungarian',
    'mk': 'Macedonian',
}
# los que el alineador sabe medir palabra a palabra (sin esto no hay subtitulos)
ALINEABLES = {'zh', 'en', 'yue', 'fr', 'de', 'it', 'ja', 'ko', 'pt', 'ru', 'es'}


def _base_recursos():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent / '2_recursos'


def carpeta():
    if ES_MAC:
        return Path.home() / 'Library' / 'Application Support' / 'CineCaptions' / 'motor_qwen'
    base = os.environ.get('LOCALAPPDATA') or str(Path.home() / 'AppData' / 'Local')
    return Path(base) / 'CineCaptions' / 'motor_qwen'


def python_motor():
    if ES_MAC:
        return carpeta() / 'python' / 'bin' / 'python3.14'
    return carpeta() / 'python' / 'python.exe'


def script_motor():
    return _base_recursos() / 'motor_qwen' / 'motor_qwen.py'


def requisitos():
    return _base_recursos() / 'motor_qwen' / 'requisitos_motor_qwen.txt'


def info_instalado():
    """El listo.json del motor, o None si no esta (o quedo a medias)."""
    if not SOPORTADO:
        return None
    try:
        datos = json.loads((carpeta() / 'listo.json').read_text(encoding='utf-8'))
    except Exception:
        return None
    if not python_motor().exists() or datos.get('version') != VERSION_ENTORNO:
        return None                                                        # v5.5.8: un motor 1.x se reinstala (no se usa)
    return datos


def instalado():
    return info_instalado() is not None


# ---------------------------------------------------------------------------
# v5.2: saber si YA esta instalado mirando los archivos (pedido: «que revise si
# las IAs ya estan instaladas y no haga ese paso»). Sirve cuando listo.json se
# perdio (una instalacion interrumpida lo borraba al empezar) y para no volver
# a pasar por pip lo que ya esta.
# ---------------------------------------------------------------------------
def _sitio():
    if ES_MAC:
        return carpeta() / 'python' / 'lib' / 'python3.14' / 'site-packages'
    return carpeta() / 'python' / 'Lib' / 'site-packages'


def _normalizar(nombre):
    return nombre.lower().replace('-', '_').replace('.', '_')


def _dist_instalada(nombre, version=None):
    """La version instalada de un paquete del motor (del .dist-info), o None."""
    sitio = _sitio()
    if not sitio.is_dir():
        return None
    buscado = _normalizar(nombre)
    for d in sitio.glob('*.dist-info'):
        n, _, v = d.name[:-len('.dist-info')].partition('-')
        if _normalizar(n) == buscado:
            if version is None or v.split('+')[0] == version:
                return v
    return None


def _requisitos_fijados():
    pares = []
    try:
        for linea in requisitos().read_text(encoding='utf-8').splitlines():
            linea = linea.split('#')[0].strip()
            if '==' in linea:
                n, _, v = linea.partition('==')
                pares.append((n.strip(), v.strip()))
    except OSError:
        pass
    return pares


def _faltan_requisitos():
    return [f'{n}=={v}' for n, v in _requisitos_fijados() if _dist_instalada(n, v) is None]


_LOCK_REQUISITOS = threading.Lock()


def _ajustar_kernels():
    """v6.13: deja en el motor un .pth con USE_HUB_KERNELS=NO para CUALQUIER programa que lo abra. transformers 5.27 exige el paquete «kernels» (que baja
    y ejecuta código de terceros) salvo con eso: los scripts de CineCaptions ya lo ponían, pero Tráiler automático comparte este Python y el 2026-12-24,
    al ponerse al día el motor, dejó de cargar todos sus modelos. setdefault: quien lo quiera de otra forma, lo pone antes. No lanza."""
    texto = "import os; os.environ.setdefault('USE_HUB_KERNELS', 'NO')\n"
    try:
        ruta = _sitio() / 'cinecaptions_sin_kernels.pth'
        if _sitio().is_dir() and not (ruta.is_file() and ruta.read_text(encoding='ascii') == texto):
            ruta.write_text(texto, encoding='ascii')
    except (OSError, UnicodeError):
        pass


def completar_requisitos(aviso=None, al_empezar=None):
    """v5.5.8: un motor YA instalado se pone al dia con requisitos_motor_qwen.txt: SOLO las librerias que no estan en su
    version fijada (--no-deps; ni torch ni modelos: segundos). Lo llama la tarea motor_ia del instalador, con el programa
    y sus motores ya cerrados (nada tiene abiertos sus archivos). Devuelve lo instalado ([] si ya estaba al dia).
    v5.72: también al abrir el programa (vigilancia.poner_motores_al_dia, antes de cualquier GO): mientras dura, los arranques del
    motor esperan (esperar_puesta_al_dia) para que pip no cambie archivos que un servidor recién lanzado está cargando.
    v6.13: `al_empezar(lista)` se llama justo antes de tocar nada (para el Registro); primero se espera al pip que dejara una sesión anterior; y sin
    compilar (--no-compile: casi todo el tiempo se iba en 2.983 archivos de transformers, 118 s): eso va después, aparte y sin prisa."""
    if not SOPORTADO or not python_motor().exists() or not _python_al_dia():
        return []
    if not _torch_valido(_dist_instalada('torch')):
        return []                                                          # otro torch: eso lo rehace instalar() entero
    import pip_motor
    _ajustar_kernels()                                                     # (antes que pip: con el transformers nuevo ya tiene que estar)
    with _LOCK_REQUISITOS:
        pip_motor.esperar(carpeta())
        faltan = _faltan_requisitos()
        if faltan:
            if al_empezar:
                al_empezar(faltan)
            _pip(['--no-deps', '--no-compile', *faltan], aviso)
    if faltan:
        pip_motor.compilar_aparte(python_motor(), _sitio())
    return faltan


def poniendo_al_dia():
    """¿Está pip poniendo al día las librerías del motor ahora mismo?"""
    return _LOCK_REQUISITOS.locked()


def esperar_puesta_al_dia(timeout_s=600, status_callback=None, cortable=False):
    """v5.72: antes de lanzar un proceso del motor (voz o IA de texto) espera a que termine completar_requisitos. En el hilo de la
    interfaz NO espera (nunca se bloquea la ventana): quien llama desde ahí mira poniendo_al_dia() y no precarga.
    v6.13: el primer GO tras actualizar esperaba minutos en «Preparando el audio…», y Cancelar no lo cortaba. `cortable` (solo GO: las descargas de
    mantenimiento también pasan por aquí): Cancelar corta la espera, y si se agota lanza RuntimeError (GO sigue con Whisper)."""
    if not _LOCK_REQUISITOS.locked() or threading.current_thread() is threading.main_thread():
        return
    t0, dicho = time.time(), 0.0
    while time.time() - t0 < timeout_s:
        if _LOCK_REQUISITOS.acquire(timeout=0.5):
            _LOCK_REQUISITOS.release()
            return
        if cortable:
            _si_cancelado()
        if status_callback and time.time() - dicho > 20:                  # (repetirlo cuenta como señal de vida: no salta el aviso de «atascado»)
            dicho = time.time()
            status_callback(tr('Poniendo al día el motor de voz (solo la primera vez tras actualizar)…'))
    if cortable:
        raise RuntimeError('el motor de voz aún se está poniendo al día')


def _cache_hf():
    hub = os.environ.get('HF_HUB_CACHE')
    if not hub:
        home = os.environ.get('HF_HOME') or str(Path.home() / '.cache' / 'huggingface')
        hub = str(Path(home) / 'hub')
    return Path(hub)


def _pesos_completos(d):
    """v6.12: con los pesos en varios archivos, ¿están TODOS los del índice? (lo mismo que mira motor_texto._completo al cargar: antes una
    descarga cortada con 1 de 2 archivos contaba como entera aquí y como ausente allí, y el motor se ponía a bajarla en mitad de GO)."""
    indice = d / 'model.safetensors.index.json'
    if not indice.exists():
        return True
    try:
        pesos = set(json.loads(indice.read_text(encoding='utf-8'))['weight_map'].values())
    except Exception:
        return False
    return bool(pesos) and all((d / p).exists() for p in pesos)


def modelo_descargado(repo, minimo=0):
    """True si el snapshot de ese repo esta entero en la cache de Hugging Face."""
    snaps = _cache_hf() / ('models--' + repo.replace('/', '--')) / 'snapshots'
    try:
        for d in snaps.iterdir():
            total = sum(a.stat().st_size for a in d.glob('*.safetensors'))
            if total >= minimo and (d / 'config.json').exists() and _pesos_completos(d):
                return True
    except OSError:
        pass
    return False


def descarga_a_medias(repo):
    """v6.12: ¿quedó una descarga de ese repo cortada (un «.incomplete» de más de 1 MB) y sin terminar?"""
    try:
        blobs = _cache_hf() / ('models--' + repo.replace('/', '--')) / 'blobs'
        return any(a.stat().st_size > 1_000_000 for a in blobs.glob('*.incomplete'))
    except OSError:
        return False


def falta_de_voz():
    """v6.12: qué le falta EN EL DISCO a Qwen3-ASR ('falta el modelo de voz…' / 'falta el alineador…') o None si está entero. listo.json solo dice
    que un día se instaló: si otro programa (o una limpieza) vacía la caché de Hugging Face, seguía diciendo «instalado», GO intentaba cargarlo,
    el motor se ponía a bajar 4 GB en silencio y se esperaban hasta 5 minutos por intento antes de pasar a Whisper."""
    if not voz_descargadas():
        return 'falta el modelo de voz Qwen3-ASR'
    if not modelo_descargado(*REPO_ALINEADOR):
        return 'falta el alineador de palabras (Qwen3-ForcedAligner)'
    return None


def detectar_por_archivos():
    """Lo que habria en listo.json si todo esta en su sitio, o None."""
    if not SOPORTADO or not python_motor().exists() or not _python_al_dia():
        return None
    torch_v = _dist_instalada('torch')
    if not _torch_valido(torch_v) or _faltan_requisitos():
        return None
    modelo = next((m for m, (repo, minimo) in REPOS_ASR.items() if modelo_descargado(repo, minimo)), None)
    if modelo is None or not modelo_descargado(*REPO_ALINEADOR):
        return None
    texto = next((clave for clave, repo, minimo, _gb, _usa in MODELOS_TEXTO if modelo_descargado(repo, minimo)), None)
    return {'version': VERSION_ENTORNO, 'modelo': modelo, 'modelo_texto': texto, 'torch': torch_v,
            'cuda': '+cu' in torch_v, 'gpu': _chip_mac() if ES_MAC else None, 'instalado': time.strftime('%Y-%m-%d %H:%M'),
            'detectado': True}


def asegurar_listo():
    """listo.json si ya esta todo instalado (lo rehace si faltaba). None si no.
    v6.12: mirando también que los modelos de voz SIGAN en el disco: con listo.json pero sin ellos, el instalador decía «Ya estaba instalado» y
    solo bajaba la IA de texto (visto en un equipo real: GO llevaba días con Whisper)."""
    info = info_instalado()
    if info and falta_de_voz():
        return None
    if info and info.get('modelo_texto'):
        return info
    datos = detectar_por_archivos()
    if datos and datos.get('modelo_texto'):
        try:
            (carpeta() / 'listo.json').write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding='utf-8')
        except OSError:
            return None
        return info_instalado()
    return info


def completar_ia_texto(aviso=None):
    """v5.46: en un motor YA instalado, baja las IA de texto que le falten (Gemma 4 E4B y Qwen3-1.7B en GPUs de 15 GB o más; motor_texto
    --descargar decide y se salta lo que ya está). Devuelve la mejor que quedó. No lanza: si falla, el motor sigue con la que tenía.
    v6.02: al terminar borra del disco las que ya no se usan (limpiar_ia_viejas: Qwen3.5-4B, 9,4 GB…)."""
    estado = {}

    def linea(tipo, texto):
        if tipo == 'LISTO':
            estado['modelo'] = texto
        elif tipo == 'ESTADO' and aviso:
            aviso(texto)
    try:
        import modelos_ia
        modelos_ia.pedir_texto()
        _lanzar_script(_base_recursos() / 'motor_qwen' / 'motor_texto.py', ['--descargar'], linea)
    except Exception as e:
        if aviso:
            aviso(f'IA de texto: {e}')
    limpiar_ia_viejas(aviso)
    return estado.get('modelo')


def modelos_texto_descargados():
    """v5.46: las claves de las IA de texto que hay, de la mejor a la más ligera (MODELOS_TEXTO)."""
    return [clave for clave, repo, minimo, _gb, _usa in MODELOS_TEXTO if modelo_descargado(repo, minimo)]


NOMBRES_TEXTO = {'gemma4': 'Gemma 4 E4B', '4B': 'Qwen3-4B', '1.7B': 'Qwen3-1.7B'}


def ia_texto_preferida():
    """La PRIMERA IA de texto que se intenta: si no cabe en la GPU o no está, se baja por la lista (MODELOS_TEXTO), nunca se sube a una más
    grande. v5.69: SIEMPRE Gemma 4 E4B (el usuario quitó el selector de Ajustes; 'ia_texto' de las preferencias ya no se lee)."""
    return 'gemma4'


def ia_texto_para_esta_gpu():
    """v5.47: las IA de texto que este equipo DEBERÍA tener (lo que baja motor_texto --descargar): GPU de 15 GB o más → Gemma 4 E4B y
    Qwen3-1.7B; 9,5 o más → Qwen3-4B; si no, Qwen3-1.7B. v5.86, Mac: con lo que la tarjeta de Apple puede usar de la memoria (Gemma entera)."""
    total = vram_total_gb() or 0
    import modelos_ia
    if modelos_ia.nivel() != 'todo':                       # v6.14: se eligió bajar menos al instalar: lo demás no «falta», llega al usarlo
        return modelos_ia.texto_para(total)
    if ES_MAC:
        return ['gemma4', '1.7B'] if total >= 20 else ['4B'] if total >= 12 else ['1.7B']
    return ['gemma4', '1.7B'] if total >= 15 else ['4B'] if total >= 9.5 else ['1.7B']


def estado_ia_texto(preferida=None):
    """v5.47, para Ajustes (llama a nvidia-smi: NUNCA desde el hilo de la interfaz): {'descargadas', 'faltan', 'elegida', 'en_uso', 'libre_gb'}."""
    hay = modelos_texto_descargados()
    return {'descargadas': hay, 'faltan': [c for c in ia_texto_para_esta_gpu() if c not in hay], 'elegida': preferida or ia_texto_preferida(),
            'en_uso': modelo_texto(preferida=preferida) if hay else None, 'libre_gb': round(vram_para_ia_gb(), 1) if vram_total_gb() else None}


def modelo_texto(info=None, preferida=None):
    """v5.5.3: la IA de texto mejor que haya descargada; v5.5.4: solo si CABE en lo que de verdad queda libre (`vram_para_ia_gb`: con Resolve
    abierto en una GPU de 16 GB la grande no cabe y se va a la ligera; antes se desbordaba a la RAM y tardaba más de 100 s).
    v5.46: Gemma 4 E4B (≥ 11,5 GB libres) → Qwen3-4B de antes (≥ 10,5) → Qwen3-1.7B. Sin una más ligera, la mejor igual.
    v5.47: empieza por la que eligió el usuario en Ajustes (ia_texto_preferida)."""
    hay = modelos_texto_descargados()
    if hay:
        libre = vram_para_ia_gb() if vram_total_gb() else None
        claves = [m[0] for m in MODELOS_TEXTO]
        desde = claves.index(preferida if preferida in claves else ia_texto_preferida())
        if not any(c in hay for c in claves[desde:]):
            desde = 0                                   # (la elegida y las de debajo no están: la mejor que haya)
        for clave, _repo, _minimo, necesita, _usa in MODELOS_TEXTO[desde:]:
            if ES_MAC:
                necesita = NECESITA_MAC.get(clave, necesita)
            if clave in hay and (libre is None or libre >= necesita or clave == hay[-1]):
                return clave
    return ((info if info is not None else info_instalado()) or {}).get('modelo_texto') or 'auto'


def soporta(codigo_idioma):
    return (codigo_idioma or '').lower() in ALINEABLES


def hay_gpu_nvidia():
    if ES_MAC:
        return False
    try:
        r = subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True, timeout=10,
                           creationflags=SIN_VENTANA)
        return r.returncode == 0 and 'GPU' in r.stdout
    except Exception:
        return False


def _driver_nvidia():
    """v5.5.8: la versión principal del driver NVIDIA (617 de «617.42»), o 0 si no se sabe."""
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=driver_version', '--format=csv,noheader'], capture_output=True,
                           text=True, timeout=10, creationflags=SIN_VENTANA)
        return int(r.stdout.split()[0].split('.')[0]) if r.returncode == 0 and r.stdout.strip() else 0
    except Exception:
        return 0


def torch_para_este_equipo():
    """v5.5.8: (variante, versión) de torch que toca aquí: 'cu132' (torch 2.16) con driver ≥ 595 (v5.53), 'cu130' (2.14.1)
    de 580 a 594, 'cu128' (2.11) con uno anterior o si no se sabe, 'cpu' sin NVIDIA. Así nadie se queda sin GPU por el driver.
    v5.86: en la Mac, ('mps', TORCH_MAC): la de PyPI (sin etiqueta), con la tarjeta de Apple."""
    if ES_MAC:
        return 'mps', TORCH_MAC
    if not hay_gpu_nvidia():
        return 'cpu', TORCH['cpu']
    d = _driver_nvidia()
    variante = 'cu132' if d >= DRIVER_CUDA132 else 'cu130' if d >= DRIVER_CUDA13 else 'cu128'
    return variante, TORCH[variante]


def _torch_valido(version):
    """True si el torch instalado ('2.14.1+cu130') es uno de los que pone (o puso) el instalador: los motores con 2.14.1
    y 2.15 siguen valiendo (v5.53, v6.12); la 2.16 solo llega a instalaciones nuevas o con «Reparar»."""
    if ES_MAC:
        return version == TORCH_MAC or (bool(version) and version in TORCH_ACEPTADOS and '+' not in version)
    base, _, variante = (version or '').partition('+')
    return bool(base) and (TORCH.get(variante or 'cpu') == base or version in TORCH_ACEPTADOS)


def _python_al_dia():
    """El Python del motor es el de esta versión (3.14), no el 3.12 del motor 1.x."""
    if ES_MAC:
        return python_motor().exists()
    return (carpeta() / 'python' / PYTHON_DLL).exists()


def ia_viejas():
    """v6.03: los repos de IA que este equipo tiene en el disco y esta versión YA NO usa: los de REPOS_VIEJOS (ninguna versión actual los carga) y
    Qwen3-4B cuando ya están Gemma 4 E4B y Qwen3-1.7B (era la IA de texto de antes de la 5.46; en las tarjetas medianas, sin Gemma, sigue en uso)."""
    repos = list(REPOS_VIEJOS)
    por_clave = {clave: (repo, minimo) for clave, repo, minimo, _gb, _usa in MODELOS_TEXTO}
    if all(modelo_descargado(*por_clave[c]) for c in ('gemma4', '1.7B')):
        repos.append(por_clave['4B'][0])
    return [r for r in repos if (_cache_hf() / ('models--' + r.replace('/', '--'))).is_dir()]


def limpiar_ia_viejas(aviso=None):
    """v6.03 (el usuario: «que los instaladores desinstalen las IA viejas»): borra del disco las de ia_viejas() y devuelve [(repo, GB)]. La llaman
    la instalación del motor, la tarea motor_ia del instalador y el chequeo de CADA arranque (vigilancia): las actualizaciones silenciosas van con
    /sinmodelo y no pasan por motor_ia, y en la Mac el motor ya instalado tampoco. No lanza."""
    hechas = []
    try:
        viejas = ia_viejas()
    except Exception:
        return hechas
    for repo in viejas:
        nombre = 'models--' + repo.replace('/', '--')
        ruta = _cache_hf() / nombre
        try:
            gb = sum(a.stat().st_size for a in ruta.rglob('*') if a.is_file() and not a.is_symlink()) / 1024 ** 3
        except OSError:
            gb = 0.0
        shutil.rmtree(ruta, ignore_errors=True)
        shutil.rmtree(_cache_hf() / '.locks' / nombre, ignore_errors=True)
        if not ruta.exists():
            hechas.append((repo, round(gb, 1)))
            if aviso:
                try:
                    aviso(f'IA que ya no se usa, borrada del disco: {repo} ({gb:.1f} GB)')
                except Exception:
                    pass
    return hechas


def limpiar_trozos():
    """v6.13: los trozos de descargas cortadas («*.incomplete», hasta 15 GB cada uno) de los modelos que YA están enteros: huggingface_hub 2.x da un
    nombre distinto a cada intento y nadie los borraba. Los de un modelo a medias se dejan: descargas_ia sigue desde ahí. → [(repo, GB)]."""
    hechas = []
    repos = [(r, m) for _c, r, m, _g, _u in MODELOS_TEXTO] + list(REPOS_ASR.values()) + [REPO_ALINEADOR]
    for repo, minimo in repos:
        try:
            trozos = list((_cache_hf() / ('models--' + repo.replace('/', '--')) / 'blobs').glob('*.incomplete'))
            if not trozos or not modelo_descargado(repo, minimo):
                continue
            gb = 0.0
            for a in trozos:
                st = a.stat()
                if time.time() - st.st_mtime > 86400:                      # (uno de hoy puede estar bajándolo otro programa)
                    a.unlink()
                    gb += st.st_size / 1024 ** 3
        except OSError:
            continue
        if gb:
            hechas.append((repo, round(gb, 1)))
    return hechas


def _borrar_modelos_viejos():
    """v5.5.8: los modelos del motor 1.x (qwen-asr, ~6 GB) no los usa el 2.x (los «-hf»): fuera, ya con el nuevo listo. v6.03: limpiar_ia_viejas."""
    limpiar_ia_viejas()


def _leer_preferencia():
    try:
        prefs = json.loads((Path.home() / 'DaVinciSubtitles' / 'preferencias.json').read_text(encoding='utf-8'))
        return prefs.get('motor_voz') or 'qwen3'
    except Exception:
        return 'qwen3'


def motor_para(codigo_idioma):
    """'qwen3' si se va a usar Qwen3-ASR para este idioma, si no None (Whisper)."""
    if _leer_preferencia() != 'qwen3':
        return None
    if codigo_idioma not in (None, '', 'auto') and not soporta(codigo_idioma):
        return None
    if _FALLOS['n'] >= FALLOS_SEGUIDOS_MAX:
        # v5.11: dos fallos seguidos = no se vuelve a perder tiempo con Qwen3 en esta sesión (Whisper directo); reiniciar el programa lo reactiva
        if not _FALLOS['avisado']:
            _FALLOS['avisado'] = True
            r = _reg()
            if r:
                r.error('Qwen3-ASR falló %d veces seguidas: uso Whisper mientras lo reviso y, si hace falta, lo reparo solo en segundo plano.' % _FALLOS['n'], 'motor de voz')
            try:                                # v5.97: sin botón «Reparar el motor»: se repara solo (vigilancia.reparar_motor_ia)
                import vigilancia
                vigilancia.reparar_motor_ia('Qwen3-ASR falló %d veces seguidas en GO' % _FALLOS['n'])
            except Exception:
                pass
        return None
    if not instalado():
        return None
    falta = falta_de_voz()
    if falta:                                   # v6.12: directo a Whisper (sin esperar a una carga imposible) y se repara solo
        _avisar_falta_de_voz(falta)
        return None
    return 'qwen3'


_FALTA_VOZ = {'avisado': False}


def _avisar_falta_de_voz(falta):
    """v6.12: una vez por sesión: lo dice en el Registro y lanza la reparación (que baja solo lo que falta) en segundo plano."""
    if _FALTA_VOZ['avisado']:
        return
    _FALTA_VOZ['avisado'] = True
    r = _reg()
    if r:
        r.aviso(f'Voz: {falta} en el disco. Uso Whisper mientras lo descargo solo en segundo plano; al terminar, los videos transcritos así '
                'se vuelven a transcribir con Qwen3-ASR.', 'motor de voz')
    try:
        import vigilancia
        vigilancia.reparar_motor_ia(falta)
    except Exception:
        pass


def en_espera_de_qwen(codigo_idioma):
    """v6.12: ¿a este idioma le tocaba Qwen3-ASR pero ahora no se puede usar (no está entero o falló en esta sesión)? Lo que salga de Whisper es
    provisional: cache_voz no lo sirve cuando Qwen3-ASR vuelva."""
    return bool(SOPORTADO and _leer_preferencia() == 'qwen3'
                and (codigo_idioma in (None, '', 'auto') or soporta(codigo_idioma)))


def nombre_motor(codigo_idioma=None):
    """Para mostrar en Inicio / Ajustes."""
    info = info_instalado()
    if info and _leer_preferencia() == 'qwen3' and not falta_de_voz():
        modelo = (info.get('modelo') or '1.7B')
        return 'Qwen3-ASR ' + modelo
    return 'Whisper large-v3-turbo'


# ---------------------------------------------------------------------------
# v5.3: el motor de voz RESIDENTE (se carga y se calienta mientras Resolve prepara el audio)
# ---------------------------------------------------------------------------
# Medido con el audio de un reel de 24 s en una RTX 5070 Ti: lanzar el motor cada vez = ~11 s de imports + 8 s de modelo +
# 21,8 s en la primera inferencia (CUDA inicializa sus nucleos) = ~65 s; con el motor ya cargado y calentado = ~5 s.
INACTIVO_VOZ_S = 120          # segundos que queda cargado sin trabajo
SIN_SENAL_VOZ_S = 300         # v5.11: sin ninguna línea del motor durante tanto = colgado (carga fría + calentamiento en CPU caben de sobra)
FALLOS_SEGUIDOS_MAX = 2       # v5.11: tras tantos fallos seguidos de Qwen3 en esta sesión se deja de intentar y se usa Whisper directo
_FALLOS = {'n': 0, 'avisado': False}


def _reg():
    """El Registro, o None si no se puede importar (el motor también corre en pruebas sueltas)."""
    try:
        import registro
        return registro
    except Exception:
        return None


def _fallo_de_qwen(motivo):
    """Un intento de Qwen3 falló: se anota (con el motivo) y se cuenta; al llegar al máximo se apaga solo hasta reiniciar el programa."""
    _FALLOS['n'] += 1
    r = _reg()
    if r:
        r.aviso(f"Qwen3-ASR falló ({_FALLOS['n']}.º fallo seguido): {str(motivo)[:200]}", 'motor de voz')


def _exito_de_qwen():
    if _FALLOS['n']:
        r = _reg()
        if r:
            r.ok('Qwen3-ASR volvió a funcionar.', 'motor de voz')
    _FALLOS['n'] = 0
    _FALLOS['avisado'] = False


# v5.85 (auditoría; errores.log real del 2026-11-10 17:31): Cancelar de GO a mitad de la voz llamaba a abortar() y transcribir() lo tomaba por un
# fallo: anotaba «El motor de voz residente no pudo (…): pruebo con una pasada suelta», lanzaba OTRA pasada (el modelo entero a la GPU) DESPUÉS de
# cancelar y, si esa pasada se cortaba a mitad, su proceso se quedaba vivo. Ahora Cancelar llama a cancelar(): la voz para ya, sin reintentos, sin
# Whisper de respaldo y sin avisos de fallo, hasta permitir() (al empezar otro GO o trabajo).
_CANCELADO = threading.Event()
_CORTABLES = set()                    # las pasadas sueltas de voz en marcha (cancelar() las corta)
_LOCK_CORTABLES = threading.Lock()


def cancelar():
    """Cancelar de GO: corta la voz YA (el motor residente y la pasada suelta en marcha). Hasta permitir(), transcribir() sale como cancelación
    (SystemExit «GO cancelado.», la de los puntos de control de GO) en vez de reintentar."""
    _CANCELADO.set()
    abortar()
    with _LOCK_CORTABLES:
        procesos = list(_CORTABLES)
    for p in procesos:
        try:
            p.kill()
        except Exception:
            pass


def permitir():
    """Un GO o un trabajo nuevo: la voz vuelve a funcionar (por si un Cancelar de antes la dejó cortada)."""
    _CANCELADO.clear()


def cancelado() -> bool:
    return _CANCELADO.is_set()


def _si_cancelado():
    if _CANCELADO.is_set():
        raise SystemExit(tr('GO cancelado.'))


_BARRA = re.compile(r'\d+%\||\bit/s\]|\bs/it\]|\d[kMG]?B/s\]')


def motivo_de_errores(errores, defecto):
    """v5.85 (auditoría): la causa de un motor que se cerró = su última línea de error que DIGA algo. stderr también trae las barras de carga de
    transformers/tqdm, redibujadas con «\\r» en la MISMA línea («Loading weights:  10%|█  | 73/707 [00:00<00:00, 727.31it/s]»): salían en el Registro
    como si fueran el motivo («El motor de voz residente no pudo (Loading weights: 0%|…)»). Se prefiere la línea de la excepción
    («RuntimeError: …»); sin nada útil, `defecto`."""
    utiles = []
    for linea in errores or []:
        t = str(linea or '')
        if '\r' in t or _BARRA.search(t):
            continue
        t = t.strip()
        if t:
            utiles.append(t)
    for t in reversed(utiles):
        if re.match(r'^[\w.]*(Error|Exception|Interrupt)\b', t):
            return t
    return utiles[-1] if utiles else defecto


def abortar():
    """Mata el motor de voz SIN pedir el candado (el que lo tiene puede ser quien está colgado). Lo llama el vigía: el pedido en curso termina con error y
    transcribir() pasa solo al modelo de respaldo."""
    s = _SRV_VOZ.get('s')
    if s is not None and s.vivo():
        try:
            dar_prisa(s.p)                     # (v6.14: matado con prioridad baja y el PC ocupado, tardaba en devolver la memoria)
            s.p.kill()
            return True
        except Exception:
            pass
    return False
_VRAM = {'gb': None}


_NVML = {'lib': None}


def _memoria_nvml():
    """v6.14: [(total, libre)] en GB de cada tarjeta NVIDIA, por la librería del controlador (NVML, la misma que usa nvidia-smi) y sin lanzar ningún proceso: 0,05 ms
    en vez de 200-300 (medido el 2026-12-25, mismos valores), y GO lo pregunta varias veces. None si no se puede: entonces, nvidia-smi."""
    if ES_MAC:
        return None
    try:
        import ctypes

        class Memoria(ctypes.Structure):
            _fields_ = [('total', ctypes.c_ulonglong), ('libre', ctypes.c_ulonglong), ('usada', ctypes.c_ulonglong)]
        lib = _NVML['lib']
        if lib is None:
            lib = ctypes.CDLL('nvml.dll' if sys.platform == 'win32' else 'libnvidia-ml.so.1')
            if lib.nvmlInit_v2() != 0:
                return None
            _NVML['lib'] = lib
        cuantas, salen = ctypes.c_uint(0), []
        if lib.nvmlDeviceGetCount_v2(ctypes.byref(cuantas)) != 0:
            return None
        for i in range(cuantas.value):
            tarjeta, m = ctypes.c_void_p(), Memoria()
            if lib.nvmlDeviceGetHandleByIndex_v2(i, ctypes.byref(tarjeta)) != 0 or lib.nvmlDeviceGetMemoryInfo(tarjeta, ctypes.byref(m)) != 0:
                return None
            salen.append((m.total / 1024 ** 3, m.libre / 1024 ** 3))
        return salen or None
    except Exception:
        return None


def vram_total_gb():
    """VRAM total de la primera GPU NVIDIA en GB (0.0 si no hay), memorizada. v5.86, Mac con Apple Silicon: lo que su tarjeta puede usar de
    la memoria unificada (_memoria_mac)."""
    if _VRAM['gb'] is None and ES_MAC:
        _VRAM['gb'] = _memoria_mac()[0] if SOPORTADO else 0.0
    if _VRAM['gb'] is None:
        gb, nvml = 0.0, _memoria_nvml()
        try:
            if nvml:
                _VRAM['gb'] = max(t for t, _l in nvml)
                return _VRAM['gb']
            r = subprocess.run(['nvidia-smi', '--query-gpu=memory.total', '--format=csv,noheader,nounits'],
                               capture_output=True, text=True, timeout=8, creationflags=SIN_VENTANA)
            gb = max([float(x) / 1024.0 for x in r.stdout.split() if x.strip().replace('.', '', 1).isdigit()] or [0.0])
        except Exception:
            gb = 0.0
        _VRAM['gb'] = gb
    return _VRAM['gb']


_LIBRE = {'t': 0.0, 'gb': None}
_RESOLVE = {'t': 0.0, 'si': True}
RESERVA_RESOLVE_GB = 7.0      # lo que Resolve necesita para un timeline vertical con Fusion y Magic Mask (medido: 8–10 GB con el proyecto abierto)


def vram_libre_gb():
    """VRAM libre AHORA en la primera GPU NVIDIA (lo que dejan Resolve, el navegador…), memorizada 5 s. None si no se sabe."""
    if time.time() - _LIBRE['t'] < 5.0:
        return _LIBRE['gb']
    gb = None
    if ES_MAC:
        gb = _memoria_mac(libre=True)[1] if SOPORTADO else None
        _LIBRE.update(t=time.time(), gb=gb)
        return gb
    nvml = _memoria_nvml()
    if nvml:
        _LIBRE.update(t=time.time(), gb=nvml[0][1])
        return nvml[0][1]
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=8, creationflags=SIN_VENTANA)
        vals = [float(x) / 1024.0 for x in r.stdout.split() if x.strip().replace('.', '', 1).isdigit()]
        gb = vals[0] if vals else None
    except Exception:
        gb = None
    _LIBRE.update(t=time.time(), gb=gb)
    return gb


def resolve_abierto():
    """¿Está DaVinci Resolve abierto? (memorizado 5 s; si no se sabe, sí: entonces su VRAM ya sale en lo que está ocupado)."""
    if time.time() - _RESOLVE['t'] < 5.0:
        return _RESOLVE['si']
    si = True
    try:
        if sys.platform.startswith('win'):
            try:                                           # v6.14: la lista de procesos sin lanzar ninguno (~2 ms; tasklist, 200-300 y segundos con el PC ocupado)
                import instalador_scripts
                si = instalador_scripts._proceso_corriendo_windows('Resolve.exe')
            except Exception:
                r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Resolve.exe', '/NH'], capture_output=True, text=True, errors='replace', timeout=8,
                                   creationflags=SIN_VENTANA)
                si = 'resolve.exe' in (r.stdout or '').lower()
        elif ES_MAC:
            si = subprocess.run(['pgrep', '-x', 'Resolve'], capture_output=True, timeout=8).returncode == 0
    except Exception:
        si = True
    _RESOLVE.update(t=time.time(), si=si)
    return si


def _memoria_mac(libre=False):
    """v5.86 (Mac con Apple Silicon): (total, libre) en GB de lo que la tarjeta puede usar de la memoria unificada: Metal recomienda como mucho
    ~2/3 de la RAM (~3/4 desde 36 GB; torch.mps.recommended_max_memory, que aquí no se puede preguntar: torch vive en el Python del motor).
    `libre` (vm_stat: páginas libres + inactivas + especulativas + purgables, lo que macOS da sin tirar de la memoria de intercambio) solo si se
    pide; nunca más que el total."""
    try:
        ram = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1024 ** 3
    except (ValueError, OSError, AttributeError):
        return 0.0, None
    total = ram * (0.75 if ram >= 36 else 2 / 3)
    if not libre:
        return total, None
    try:
        r = subprocess.run(['vm_stat'], capture_output=True, text=True, timeout=5)
        pagina = int(re.search(r'page size of (\d+)', r.stdout).group(1))
        paginas = 0
        for clave in ('Pages free', 'Pages inactive', 'Pages speculative', 'Pages purgeable'):
            m = re.search(re.escape(clave) + r':\s+(\d+)', r.stdout)
            paginas += int(m.group(1)) if m else 0
        return total, min(total, paginas * pagina / 1024 ** 3)
    except Exception:
        return total, None


def _sin_dyld(entorno):
    """v5.86 (Mac): el Python del motor no hereda las variables DYLD_* del programa empaquetado (le cambiarían de dónde carga sus librerías
    —torch trae las suyas— y fallaría lejos de aquí). Devuelve el mismo diccionario."""
    if ES_MAC:
        for k in [k for k in entorno if k.startswith('DYLD_')]:
            entorno.pop(k, None)
    return entorno


def _chip_mac():
    """v5.86: «Apple M2 Pro» (lo que se ve en Ajustes en vez de la tarjeta NVIDIA)."""
    try:
        r = subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True, text=True, timeout=5)
        return (r.stdout or '').strip() or 'Apple Silicon'
    except Exception:
        return 'Apple Silicon'


_SIN_RESOLVE = {'v': False}


def sin_resolve(activo):
    """v5.5.17: GO «Video MP4» (sin Resolve) no va a abrir Resolve: no hay que guardarle GPU. Con la reserva, la IA de texto bajaba a la
    1.7B (menos lista) en una GPU de 16 GB libre del todo."""
    _SIN_RESOLVE['v'] = bool(activo)


def vram_para_ia_gb():
    """v5.5.4: la VRAM que de verdad pueden usar las IA locales: la libre AHORA + la que ya ocupan nuestros motores (se pueden soltar), menos la
    que Resolve va a necesitar si aún no está abierto (el GO lo abre). Antes se miraba la VRAM TOTAL (16 GB = «caben la voz y la IA 4B a la
    vez») con Resolve ocupando 8–10 GB: la IA de texto tardaba más de 100 s y fallaba, Resolve reproducía a tirones y llegó a cerrarse."""
    total = vram_total_gb()
    if not total:
        return 0.0
    libre = vram_libre_gb()
    if libre is None:
        return total
    s = _SRV_VOZ.get('s')
    if s is not None and s.vivo() and getattr(s, 'ocupa', True):      # (v6.14: aparcada en la RAM, o aún subiendo, no ocupa la tarjeta)
        eleccion = str(s.modelo or '1.7B')            # v6.07: lo que de verdad ocupa el cargado (en el procesador, nada de la tarjeta)
        libre += 0.0 if '@cpu' in eleccion else VOZ_PICO_GB.get(eleccion, 6.0)
    libre += retenido_gb(s)
    try:
        ia = sys.modules.get('ia_texto')
        t = ia._SRV.get('s') if ia is not None else None
        libre += retenido_gb(t)
        if t is not None and t.vivo() and getattr(t, 'ocupa', True):
            libre += next((usa for clave, _r, _m, _n, usa in MODELOS_TEXTO if clave == str(t.modelo)), 4.0)   # (v5.46: lo que ocupa la cargada)
    except Exception:
        pass
    if not _SIN_RESOLVE['v'] and not resolve_abierto():
        libre -= RESERVA_RESOLVE_GB
    return max(0.0, min(total, libre))


def modo_gpu():
    """Como se reparte la GPU entre la voz (~6 GB) y la IA de texto (~9,5 GB), con lo que de verdad queda libre (`vram_para_ia_gb`, v5.5.4):
      'residente'  (>= 22 GB)   las dos cargadas a la vez;
      'solapado'   (>= 16 GB)   la IA de texto se carga MIENTRAS la voz trabaja y la voz se descarga al terminar;
      'secuencial' (el resto)   de una en una, como hasta la v5.2.
    Llama a nvidia-smi: nunca desde el hilo de la interfaz."""
    gb = vram_para_ia_gb()
    return 'residente' if gb >= 22 else 'solapado' if gb >= 16.0 else 'secuencial'


# ---------------------------------------------------------------------------
# v6.07 (usuarios en Windows y Mac con tarjetas de 3-8 GB: «va muy lento», «se traba con la tarjeta gráfica», «no responde rápido con
# DaVinci Resolve»): los modelos se eligen por la memoria que de verdad QUEDA LIBRE, no por la total. Antes el motor de voz cogía el 1.7B
# con cualquier tarjeta de 7,5 GB o más (pico medido: 6,8 GB) aunque Resolve ya ocupara la mitad, y la IA de texto se cargaba aunque no
# quedara nada libre: las dos se desbordaban a la RAM compartida, GO tardaba varias veces más y Resolve iba a tirones.
# ---------------------------------------------------------------------------
# pico de la TARJETA medido transcribiendo (RTX 5070 Ti, bf16, lote 1; 510 s de audio en español; 2026-12-01) y lo que pide de RAM libre.
# '@alcpu' = la voz en la tarjeta y el alineador en el procesador (mismo texto y tiempos); '@cpu' = todo en el procesador.
#   1.7B        6,15 GB · 9,1x · WER 1,46 %        1.7B@alcpu  4,44 GB · 4,5x · WER 1,46 %
#   0.6B        3,82 GB · 9,6x · WER 4,20 %        0.6B@cpu    0 GB · 3,4x (12 hilos) · WER 4,20 %
VOZ_PICO_GB = {'1.7B': 6.15, '1.7B@alcpu': 4.44, '0.6B': 3.82, '0.6B@cpu': 0.0}
VOZ_RAM_GB = {'1.7B@alcpu': 3.5, '0.6B@cpu': 7.0}
MARGEN_GB = 0.4                              # lo que se deja libre de más (el controlador y la ventana también usan la tarjeta)


def voz_descargadas():
    """Los modelos de Qwen3-ASR que hay en el disco, del mejor al más ligero."""
    return [m for m, (repo, minimo) in REPOS_ASR.items() if modelo_descargado(repo, minimo)]


def modelo_voz_para_ahora():
    """v6.07: '1.7B', '1.7B@alcpu', '0.6B' o '0.6B@cpu' (ver VOZ_PICO_GB) según lo que queda libre AHORA (vram_para_ia_gb: con la reserva de Resolve si aún no está abierto y
    contando como libre lo que ya ocupan nuestros motores), o None para que decida el motor (sin GPU, o sin datos). El 1.7B solo si cabe
    entero (WER 1,5 % en los tutoriales); si no, el 0.6B (WER 4,2 %, pero sin desbordar la tarjeta). Si ni el 0.6B cabe (tarjetas de 3-4 GB
    con Resolve abierto) y en Windows sobra RAM, el 0.6B en el PROCESADOR (medido: 3,4x tiempo real con 12 hilos; la tarjeta queda para
    Resolve). Llama a nvidia-smi: nunca desde el hilo de la interfaz."""
    try:
        if not vram_total_gb():
            return None
        hay = voz_descargadas()
        if not hay:
            return None
        libre = vram_para_ia_gb()
        ram = None
        # de mejor a peor: menos errores primero (el 1.7B con el alineador en el procesador antes que el 0.6B: 3 veces menos errores)
        for eleccion in ('1.7B', '1.7B@alcpu', '0.6B', '0.6B@cpu'):
            if eleccion.partition('@')[0] not in hay:
                continue
            if eleccion in VOZ_RAM_GB:
                if ES_MAC:                       # (en una Mac la memoria es la misma: pasar al procesador no libera nada)
                    continue
                if ram is None:
                    ram = ram_libre_gb() or 0.0
                if ram < VOZ_RAM_GB[eleccion]:
                    continue
            if eleccion == '0.6B@cpu' or libre >= VOZ_PICO_GB[eleccion] + MARGEN_GB:
                return eleccion
        ligero = hay[-1]                         # (nada cabe del todo: lo que menos tarjeta use)
        if ligero == '1.7B' and not ES_MAC and (ram if ram is not None else (ram_libre_gb() or 0.0)) >= VOZ_RAM_GB['1.7B@alcpu']:
            return '1.7B@alcpu'
        return ligero
    except Exception:
        return None


def args_voz(eleccion):
    """v6.07: los argumentos del motor para una elección de modelo_voz_para_ahora ('0.6B@cpu' → --modelo 0.6B --dispositivo cpu)."""
    if not eleccion:
        return []
    modelo, _, donde = str(eleccion).partition('@')
    if donde == 'alcpu':
        return ['--modelo', modelo, '--alineador', 'cpu']
    return ['--modelo', modelo] + (['--dispositivo', donde] if donde else [])


def ram_libre_gb():
    """v6.07: la RAM libre ahora en GB (Windows: GlobalMemoryStatusEx; Mac: lo que dice vm_stat), None si no se sabe."""
    try:
        if sys.platform == 'win32':
            import ctypes

            class _Estado(ctypes.Structure):
                _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong),
                            ('ullAvailPhys', ctypes.c_ulonglong), ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                            ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
            e = _Estado()
            e.dwLength = ctypes.sizeof(_Estado)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e)):
                return e.ullAvailPhys / 1024 ** 3
            return None
        if ES_MAC:
            return _memoria_mac(libre=True)[1]
    except Exception:
        return None
    return None


def voz_ligera_conviene():
    """v6.07: ¿este equipo debería tener también el 0.6B? Sí si su tarjeta no da para el 1.7B (pico 6,8 GB) con Resolve abierto (Resolve
    usa 3-10 GB): hasta 16 GB en una NVIDIA; en una Mac, menos de 20 GB usables (menos de ~30 GB de memoria)."""
    total = vram_total_gb() or 0.0
    return bool(SOPORTADO and total and total < 20.0)


def completar_voz_ligera(aviso=None):
    """v6.07: en un motor ya instalado, baja el modelo de voz ligero (0.6B, ~1,6 GB de disco) si este equipo lo necesita y no lo tiene. No
    lanza: si falla, se sigue con el que había. True si quedó en el disco."""
    try:
        if '0.6B' in voz_descargadas():
            return True
        if not voz_ligera_conviene():
            return False
        if aviso:
            aviso('Descargando el modelo de voz ligero (Qwen3-ASR 0.6B) para que GO no sature la tarjeta gráfica')
        estado = {}

        def linea(tipo, texto):
            if tipo == 'ERROR':
                estado['error'] = texto
            elif tipo == 'ESTADO' and aviso:
                aviso(texto)
        codigo, _errores = _lanzar(['--descargar', '--modelo', '0.6B'], linea)
        ok = codigo == 0 and '0.6B' in voz_descargadas()
        if not ok and aviso:
            aviso(f"No pude bajar el modelo de voz ligero: {estado.get('error') or 'código %s' % codigo}")
        return ok
    except Exception as e:
        if aviso:
            aviso(f'Modelo de voz ligero: {e}')
        return False


def ia_texto_cabe():
    """v6.07: (True, '') si la IA de texto más ligera que hay cabe en lo que queda libre; (False, motivo) si no (o si no hay tarjeta y
    correría en el procesador: ~2 s por palabra, minutos en un video normal). Así GO la salta en vez de desbordar la tarjeta. Llama a
    nvidia-smi: nunca desde el hilo de la interfaz."""
    try:
        if not vram_total_gb():
            return False, tr('no hay una tarjeta gráfica compatible y en el procesador la IA de texto tarda minutos')
        hay = modelos_texto_descargados()
        if not hay:
            return True, ''
        usa = min(next(u for c, _r, _m, _n, u in MODELOS_TEXTO if c == clave) for clave in hay)
        libre = vram_para_ia_gb()
        if libre + MARGEN_GB < usa:
            return False, tr('la tarjeta gráfica tiene {l} GB libres y la IA de texto necesita unos {u} GB',
                             l=f'{libre:.1f}', u=f'{usa:.0f}')
        return True, ''
    except Exception:
        return True, ''



def puede_aparcar():
    """v6.14: ¿compensa dejar una IA esperando en la RAM en vez de cerrarla? Sus pesos son el archivo del disco (el sistema los suelta si le falta memoria), pero el
    proceso conserva unos cientos de MB de tarjeta: solo con 11 GB o más, y con RAM libre. En una Mac la memoria es la misma: se cierra, como siempre."""
    try:
        return not ES_MAC and (vram_total_gb() or 0.0) >= 11.0 and (ram_libre_gb() or 0.0) >= 4.0
    except Exception:
        return False


def _retiene(texto):
    try:
        return max(0.0, float(str(texto).partition('|')[2] or 0.0))
    except ValueError:
        return 0.0


def retenido_gb(servidor):
    """v6.14: los GB de tarjeta que un motor APARCADO aún se queda (lo dice él: APARCADA|0.52); cerrándolo del todo se recuperan."""
    if servidor is None or not servidor.vivo() or getattr(servidor, 'ocupa', True):
        return 0.0
    return float(getattr(servidor, 'retiene', 0.0) or 0.0)


def aparcar(servidor, espera_s=6.0):
    """v6.14: pide a un motor (voz o texto) que deje libre la tarjeta y siga vivo. True cuando ya la soltó; False = no se pudo (quien llama lo cierra)."""
    try:
        if not servidor.vivo() or not puede_aparcar():
            return False
        if not servidor.en_tarjeta:
            return True
        servidor.aparcada.clear()
        servidor.p.stdin.write(b'aparcar\n')
        servidor.p.stdin.flush()
        fin = time.time() + espera_s
        while time.time() < fin and servidor.vivo():
            if servidor.aparcada.wait(0.25):
                return True
    except Exception:
        pass
    return False


class _ServidorVoz:
    """Un proceso de motor_qwen.py --servidor: modelo cargado y calentado, pedidos por stdin."""
    en_tarjeta = ocupa = True
    retiene = 0.0                      # (v6.14: lo que se queda de la tarjeta estando aparcado)

    def __init__(self, modelo=None, prisa=True, espera=False):
        """v6.14: `prisa` = el usuario está esperando (prioridad normal). `espera` = prepararse en la RAM sin tocar la tarjeta hasta a_la_tarjeta() o el primer pedido."""
        entorno = dict(os.environ)
        entorno['PYTHONIOENCODING'] = 'utf-8'
        entorno['PYTHONUNBUFFERED'] = '1'
        entorno['CINECAPTIONS_PADRE'] = str(os.getpid())     # v6.02: programa cerrado = motor cerrado (motor_texto.vigilar_padre)
        entorno.pop('PYTHONPATH', None)
        _sin_dyld(entorno).pop('PYTHONHOME', None)
        self.modelo = modelo
        # `en_tarjeta` = ya se le pidió subir; `ocupa` = lo ha confirmado (OCUPADA|): solo entonces su memoria cuenta como «nuestra» en vram_para_ia_gb
        self.en_tarjeta, self.ocupa, self.aparcada = not espera, not espera, threading.Event()       # v6.14: aparcar()
        self.listo = False                 # v6.13: ya cargó (dijo LISTA). Mientras carga no se cambia por otro modelo (ver _otro_mejor)
        esperar_puesta_al_dia()
        self.p = subprocess.Popen([str(python_motor()), '-s', '-u', str(script_motor()), '--servidor',
                                   '--inactivo', str(INACTIVO_VOZ_S)] + args_voz(modelo) + (['--espera'] if espera else []),
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=entorno, creationflags=CON_PRISA if prisa else SERVIDOR, cwd=str(carpeta()))
        self.lineas = queue.Queue()
        self.errores = []
        self.pedido = threading.Lock()
        threading.Thread(target=self._leer, daemon=True, name='voz-out').start()
        threading.Thread(target=self._leer_err, daemon=True, name='voz-err').start()

    def _leer(self):
        for linea in iter(self.p.stdout.readline, b''):
            texto = linea.decode('utf-8', 'replace').rstrip()
            if texto.startswith('LISTA|'):
                self.listo = True
            elif texto.startswith('APARCADA|'):            # (porque se lo pedimos o porque lleva un rato sin trabajo)
                self.en_tarjeta = self.ocupa = False
                self.retiene = _retiene(texto)
                self.aparcada.set()
                continue
            elif texto.startswith('OCUPADA|'):
                self.en_tarjeta = self.ocupa = True
                continue
            self.lineas.put(texto)
        self.lineas.put(None)

    def _leer_err(self):
        for linea in iter(self.p.stderr.readline, b''):
            self.errores.append(linea.decode('utf-8', 'replace').rstrip())
            del self.errores[:-40]

    def vivo(self):
        return self.p.poll() is None

    def a_la_tarjeta(self):
        """v6.14: GO: que suba los pesos y se caliente (no espera a que acabe)."""
        self.en_tarjeta = True
        self.p.stdin.write(b'tarjeta\n')
        self.p.stdin.flush()

    def pedir(self, wav, idioma, salida, on_linea, timeout=1800, sin_senal=SIN_SENAL_VOZ_S, contexto=''):
        """Manda un audio y espera el LISTO. Devuelve (ok, motivo). Si el motor aun esta cargando, espera (y cuenta).
        v5.11: si pasa `sin_senal` segundos sin NINGUNA linea del motor (ni progreso ni estado) se da por colgado, se mata el proceso y se devuelve el
        fallo: el llamador pasa solo al motor de respaldo en vez de esperar media hora."""
        with self.pedido:
            self.en_tarjeta = True
            dar_prisa(self.p)
            self.p.stdin.write((json.dumps({'audio': wav, 'idioma': idioma, 'salida': salida, 'contexto': contexto or ''}) + '\n').encode('utf-8'))
            self.p.stdin.flush()
            inicio = ultima = time.time()
            while time.time() - inicio < timeout:
                try:
                    linea = self.lineas.get(timeout=1.0)
                except queue.Empty:
                    if not self.vivo():
                        break
                    if time.time() - ultima > sin_senal:
                        self.cerrar()
                        return False, f'el motor de voz se quedó sin responder {int(sin_senal)} s'
                    continue
                ultima = time.time()
                if linea is None:
                    break
                tipo, _, resto = linea.partition('|')
                if tipo == 'LISTO':
                    return True, resto
                if tipo == 'ERROR':
                    return False, resto
                if tipo == 'FIN':
                    break
                on_linea(tipo, resto)
        return False, motivo_de_errores(self.errores, 'el motor de voz se cerró')

    def cerrar(self):
        try:
            if not self.ocupa:                     # v6.14: preparándose o aparcado en la RAM: no tiene nada que soltar y puede tardar en leer «salir» (GO esperaba 8 s)
                raise InterruptedError
            self.p.stdin.write(b'salir\n')
            self.p.stdin.flush()
            self.p.wait(timeout=6)
        except Exception:
            try:
                dar_prisa(self.p)              # v6.14: (con prioridad baja y el PC ocupado, un motor ya matado tardaba en devolver su memoria)
                self.p.kill()
                self.p.wait(timeout=1)
            except Exception:
                pass
        try:                                   # (v5.5.17: cerrada aquí; si no, al recogerla salía «Exception ignored… Errno 22» en la consola)
            self.p.stdin.close()
        except Exception:
            pass


_SRV_VOZ = {'s': None}
_LOCK_VOZ = threading.Lock()


def _otro_mejor(s, quiero):
    """¿Hay que cambiar el motor cargado por el modelo `quiero`? v6.13: no mientras aún está cargando: la memoria libre se calcula sumando lo que
    ocupará, y con 4,2-6,5 GB libres GO tiraba el que acababa de precargar y lanzaba otro más grande que no cabía."""
    if getattr(s, 'en_tarjeta', True) and not getattr(s, 'ocupa', True):
        return False                       # (v6.14: subiendo desde la RAM: lo mismo que cargando)
    return bool(quiero and s.modelo and s.modelo != quiero and getattr(s, 'listo', True))


def precargar(prisa=True):
    """Arranca el motor de voz EN SEGUNDO PLANO (imports + modelo + calentamiento) sin bloquear a nadie. Se llama al
    pulsar GO u «Obtener»: mientras Resolve renderiza el audio, el motor ya se esta cargando. True si quedo en marcha.
    v6.14: `prisa=False` al abrir el programa (nadie lo espera aún): prioridad baja."""
    try:
        if _leer_preferencia() != 'qwen3' or not instalado() or falta_de_voz():
            return False
        if poniendo_al_dia():
            return False                       # v5.72: sus librerías se están poniendo al día; transcribir() lo lanza al terminar
        quiero = modelo_voz_para_ahora()            # v6.07: el que cabe en lo que queda libre (nvidia-smi: fuera del candado)
        with _LOCK_VOZ:
            s = _SRV_VOZ['s']
            if s is not None and s.vivo() and not _otro_mejor(s, quiero):
                if prisa:
                    dar_prisa(s.p)
                    if not getattr(s, 'en_tarjeta', True):
                        s.a_la_tarjeta()                  # v6.14: se preparó en la RAM al elegir el video, o quedó aparcado del GO anterior
                return True
            if s is not None:
                _SRV_VOZ['s'] = None
                threading.Thread(target=s.cerrar, daemon=True, name='voz-cambiar-modelo').start()
            _SRV_VOZ['s'] = _ServidorVoz(quiero, prisa)
            return True
    except Exception:
        _SRV_VOZ['s'] = None
        return False


def preparar():
    """v6.14: el usuario acaba de elegir un video: el motor de voz arranca en la RAM, sin prisa y SIN tocar la tarjeta (Resolve puede estar usándola): al pulsar
    GO sube en un momento. Sin usarse en 10 minutos se cierra. En un hilo (llama a nvidia-smi). True si quedó en marcha."""
    try:
        if ES_MAC or _leer_preferencia() != 'qwen3' or not instalado() or falta_de_voz() or poniendo_al_dia() or not vram_total_gb() or (ram_libre_gb() or 0.0) < 6.0:
            return False
        quiero = modelo_voz_para_ahora()
        if '@cpu' in str(quiero):
            return False
        with _LOCK_VOZ:
            s = _SRV_VOZ['s']
            if s is None or not s.vivo():
                _SRV_VOZ['s'] = _ServidorVoz(quiero, prisa=False, espera=True)
            return True
    except Exception:
        return False


def liberar(cerrar=False):
    """Descarga el motor de voz (deja la GPU para la IA de texto o para Resolve). v6.14: si se puede, lo deja aparcado en la RAM (aparcar): el siguiente GO no
    vuelve a esperar a que cargue; sin uso se cierra solo (INACTIVO_VOZ_S). `cerrar=True` = cerrarlo del todo."""
    with _LOCK_VOZ:
        s = _SRV_VOZ['s']
        if s is None:
            return
        if not cerrar and not (getattr(s, 'pedido', None) and s.pedido.locked()) and aparcar(s):
            _LIBRE['t'] = 0.0
            return
        _SRV_VOZ['s'] = None
    s.cerrar()
    _LIBRE['t'] = 0.0                       # v6.13: la medida de antes (memorizada 5 s) aún contaba la voz: se cargaba la IA ligera cabiendo Gemma


def soltar():
    """v5.53: GO con la voz en caché: el motor precargado no se usará. Sale YA de _SRV_VOZ (vram_para_ia_gb deja de sumar
    6 GB) y se cierra en otro hilo (cerrar() espera hasta 6 s: el servidor no lee stdin hasta terminar de cargar)."""
    with _LOCK_VOZ:
        s, _SRV_VOZ['s'] = _SRV_VOZ['s'], None
    if s is not None:
        threading.Thread(target=s.cerrar, daemon=True, name='voz-soltar').start()


# ---------------------------------------------------------------------------
# transcribir
# ---------------------------------------------------------------------------
def _audio_16k(media_path):
    """El audio del video en un .wav mono 16 kHz (lo que espera el motor)."""
    import motor_compat
    return motor_compat.audio_16k(media_path)


def _lanzar(argumentos, on_linea, timeout=None, sin_senal=None, cortable=False):
    """Corre el motor de voz (motor_qwen.py); ver _lanzar_script. `cortable`: una transcripción que Cancelar de GO corta (cancelar())."""
    return _lanzar_script(script_motor(), argumentos, on_linea, timeout, sin_senal, cortable=cortable)


def _lanzar_script(script, argumentos, on_linea, timeout=None, sin_senal=None, cortable=False):
    """Corre un script del motor (voz o texto) en su Python 3.12 y entrega
    cada linea 'TIPO|texto' a on_linea. Devuelve (codigo, ultimas_lineas_de_error).
    v5.11: `sin_senal` = segundos sin ninguna linea tras los que se mata el proceso (antes el timeout solo se miraba al llegar una linea: un motor
    colgado sin imprimir nada dejaba a GO esperando para siempre).
    v5.85: si quien lee se va a mitad (Cancelar de GO lanza SystemExit desde on_linea) el proceso se mata: antes seguía vivo con el modelo en la GPU."""
    entorno = dict(os.environ)
    entorno['PYTHONIOENCODING'] = 'utf-8'
    entorno['PYTHONUNBUFFERED'] = '1'
    entorno['CINECAPTIONS_PADRE'] = str(os.getpid())         # v6.02: si este programa se cierra, el script también (vigilar_padre)
    entorno.pop('PYTHONPATH', None)
    _sin_dyld(entorno).pop('PYTHONHOME', None)
    # v5.5.8: -s = sin la carpeta de paquetes del USUARIO (%APPDATA%\Python\Python314): con el Python 3.14 del motor, lo que otro
    # programa dejara ahí (otro torchaudio, numpy…) se mezclaba con el motor, y pip daba por instalado lo que solo estaba ahí
    esperar_puesta_al_dia()
    p = subprocess.Popen([str(python_motor()), '-s', '-u', str(script), *argumentos],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=entorno,
                         creationflags=SIN_VENTANA, cwd=str(carpeta()))
    errores = []
    if '--descargar' in argumentos:                    # v6.13: una descarga es mantenimiento: cancelar un GO no la corta
        import procesos_hijos
        procesos_hijos.proteger(p.pid)
    if cortable:
        with _LOCK_CORTABLES:
            _CORTABLES.add(p)
        if _CANCELADO.is_set():                   # (Cancelar justo entre lanzarlo y apuntarlo)
            p.kill()

    def leer_err():
        for linea in iter(p.stderr.readline, b''):
            errores.append(linea.decode('utf-8', 'replace').rstrip())
            del errores[:-40]

    threading.Thread(target=leer_err, daemon=True).start()
    inicio = time.time()
    pulso = {'t': time.time(), 'colgado': False}
    terminado = threading.Event()
    if sin_senal:
        def guardian():
            while not terminado.wait(2.0):
                if time.time() - pulso['t'] > sin_senal and p.poll() is None:
                    pulso['colgado'] = True
                    try:
                        p.kill()
                    except Exception:
                        pass
                    return
        threading.Thread(target=guardian, daemon=True, name='guardian-motor').start()
    try:
        for linea in iter(p.stdout.readline, b''):
            pulso['t'] = time.time()
            texto = linea.decode('utf-8', 'replace').rstrip()
            tipo, _, resto = texto.partition('|')
            on_linea(tipo, resto)
            if timeout and time.time() - inicio > timeout:
                p.kill()
                break
        p.wait()
    except BaseException:
        try:
            if p.poll() is None:
                p.kill()
        except Exception:
            pass
        raise
    finally:
        terminado.set()
        if '--descargar' in argumentos:
            procesos_hijos.desproteger(p.pid)
        with _LOCK_CORTABLES:
            _CORTABLES.discard(p)
    if pulso['colgado']:
        errores.append(f'el motor se quedó sin responder {int(sin_senal)} s y se cerró')
        return (p.returncode if p.returncode not in (0, None) else -9), errores
    return p.returncode, errores


ULTIMO_IDIOMA = {'v': None}               # v6.12: el idioma que oyó Qwen3-ASR en la última transcripción (código ISO) o None


class IdiomaSinTiempos(RuntimeError):
    """El idioma detectado no está entre los que el alineador mide palabra a palabra: que siga Whisper (no es un fallo del motor)."""


def codigo_de_idioma(nombre):
    """v6.12: 'Spanish' → 'es' (los nombres de Qwen3-ASR), o None. Con «Detectar idioma» el programa contaba palabras de 6 idiomas y daba por
    español lo demás (japonés, coreano, ruso…), aunque Qwen ya lo había dicho."""
    n = str(nombre or '').strip().lower()
    return next((c for c, x in IDIOMAS_QWEN.items() if x.lower() == n), None) if n else None


def transcribir(media_path, codigo_idioma, progress_callback=None, model_loaded_callback=None,
                status_callback=None, contexto=''):
    """Igual que subtitle_transcriber.transcribe: [{'start','end','word'}, ...].
    Lanza RuntimeError si el motor falla (el llamador sigue con Whisper)."""
    idioma = IDIOMAS_QWEN.get((codigo_idioma or '').lower(), '') if codigo_idioma != 'auto' else ''
    try:
        # v5.2: la IA de texto puede seguir cargada (8 GB): la GPU para la voz. v5.3: solo en una GPU justa; con
        # >= 14,5 GB la IA de texto se carga a la vez (y la voz se descarga al terminar), con >= 22 GB conviven.
        # (v6.14: liberar() la deja aparcada en la RAM si se puede: vuelve en un par de segundos cuando acabe la voz)
        if modo_gpu() == 'secuencial':
            import ia_texto
            ia_texto.liberar()
    except Exception:
        pass
    if status_callback:
        status_callback(tr('Preparando el audio para Qwen3-ASR…'))
    wav = _audio_16k(media_path)
    salida = wav[:-4] + '.json'
    estado = {'listo': None, 'error': None, 'cargado': False}

    def linea(tipo, texto):
        if tipo == 'PROGRESO':
            if not estado['cargado']:
                estado['cargado'] = True
                if model_loaded_callback:
                    model_loaded_callback()
            if progress_callback:
                try:
                    progress_callback(float(texto))
                except ValueError:
                    pass
        elif tipo == 'ESTADO' and status_callback:
            status_callback(texto)
        elif tipo == 'LISTO':
            estado['listo'] = texto
        elif tipo == 'ERROR':
            estado['error'] = texto

    try:
        esperar_puesta_al_dia(status_callback=status_callback, cortable=True)       # (antes de _LOCK_VOZ: dentro, la puesta al día y GO se esperarían)
        # 1) el motor residente (cargado y calentado: ~5 s); si no pudo, 2) la pasada suelta de siempre
        ok_servidor, motivo_servidor = False, ''
        quiero = None
        try:
            quiero = modelo_voz_para_ahora()        # v6.07: el modelo que cabe AHORA (si el cargado es otro, se cambia)
            libre_antes = vram_para_ia_gb() if quiero else 0.0
            with _LOCK_VOZ:
                srv = _SRV_VOZ['s']
                if srv is not None and srv.vivo() and _otro_mejor(srv, quiero):
                    _SRV_VOZ['s'] = None
                    threading.Thread(target=srv.cerrar, daemon=True, name='voz-cambiar-modelo').start()
                    srv = None
                if srv is None or not srv.vivo():
                    _SRV_VOZ['s'] = srv = _ServidorVoz(quiero)
                    r0 = _reg()
                    if r0 and quiero:
                        r0.info(f'Voz: Qwen3-ASR {quiero} (memoria libre para la IA en la tarjeta: {libre_antes:.1f} GB).', 'motor de voz')
            ok_servidor, motivo_servidor = srv.pedir(wav, idioma, salida, linea, contexto=contexto)     # v5.5.17: el vocabulario del usuario
        except Exception as e:
            motivo_servidor = f'{type(e).__name__}: {e}'
        if not ok_servidor:
            _si_cancelado()                       # v5.85: lo cortó Cancelar de GO: ni aviso ni otra pasada
            r = _reg()
            if r:
                r.aviso(f'El motor de voz residente no pudo ({str(motivo_servidor)[:200]}): pruebo con una pasada suelta.', 'motor de voz')
            liberar()
            estado.update(listo=None, error=None)
            if status_callback:
                status_callback(tr('Preparando el motor de voz…'))
            # v5.11: la pasada suelta también cambia SOLA de modelo si falla: el que elige el programa -> el ligero (0.6B) -> el ligero en CPU.
            # Cada intento queda en el Registro con su motivo; si ninguno sirve, el llamador sigue con Whisper.
            # v6.12: el ligero solo si YA está en el disco (si no, el intento era una descarga de 1,6 GB a mitad de GO)
            intentos = [(args_voz(quiero), 'el modelo habitual')]
            if '0.6B' in voz_descargadas():
                intentos += [(['--modelo', '0.6B'], 'el modelo ligero 0.6B'), (['--modelo', '0.6B', '--dispositivo', 'cpu'], 'el modelo ligero en CPU')]
            motivo = motivo_servidor
            for extra, nombre in intentos:
                _si_cancelado()
                estado.update(listo=None, error=None)
                codigo, errores = _lanzar(['--audio', wav, '--idioma', idioma, '--salida', salida] + extra + (['--contexto', contexto] if contexto else []),
                                          linea, sin_senal=SIN_SENAL_VOZ_S, cortable=True)
                if codigo == 0 and estado['listo']:
                    if extra and r:
                        r.ok(f'Qwen3-ASR funcionó con {nombre}.', 'motor de voz')
                    break
                _si_cancelado()
                motivo = estado['error'] or motivo_de_errores(errores, f'salió con código {codigo}') or motivo
                if r:
                    r.aviso(f'Qwen3-ASR con {nombre} falló: {str(motivo)[:200]}', 'motor de voz', detalle='\n'.join(errores[-12:]))
                if status_callback and extra != intentos[-1][0]:
                    status_callback(tr('El modelo de voz falló; pruebo con uno más ligero…'))
            else:
                _fallo_de_qwen(motivo)
                raise RuntimeError(motivo)
        datos = json.loads(Path(salida).read_text(encoding='utf-8'))
        palabras = [{'start': float(p['start']), 'end': float(p['end']), 'word': str(p['word']).strip()}
                    for p in datos.get('palabras') or [] if str(p.get('word', '')).strip()]
        oido = codigo_de_idioma(datos.get('idioma'))
        ULTIMO_IDIOMA['v'] = oido
        if palabras and not idioma and oido and not soporta(oido):
            # v6.12: con «Detectar idioma», uno que el alineador no sabe medir (turco, neerlandés, polaco…): sus tiempos por palabra no son de fiar
            if modo_gpu() != 'residente':
                liberar()                                  # (Whisper va a usar la tarjeta: con la voz dentro, 6 GB, podía no caber)
            raise IdiomaSinTiempos(f'se habla en {datos.get("idioma")} y Qwen3-ASR no mide sus palabras una a una')
        print(f"Qwen3-ASR: {len(palabras)} palabras en {datos.get('segundos')} s "
              f"({datos.get('modelo')} en {datos.get('dispositivo')})")
        r = _reg()
        if palabras:
            _exito_de_qwen()
            if r:
                r.info(f"Voz: Qwen3-ASR {datos.get('modelo')} en {datos.get('dispositivo')} · {len(palabras)} palabras en {datos.get('segundos')} s", 'motor de voz')
        elif r:                                            # v6.13: no es una avería: con dos clips de solo música Qwen3 se apagaba para todos
            r.info('Voz: Qwen3-ASR no oyó a nadie hablar en este audio.', 'motor de voz')
        # la voz ya hizo su parte: en una GPU que no aguanta las dos IA se libera para la IA de texto (que se carga ya)
        # v5.56: salvo que este GO no vaya a correr la IA de texto (Temas 1/3 sin la PRO): no se carga para nada (al final GO suelta las dos: soltar_gpu)
        try:
            import ia_texto
            if modo_gpu() != 'residente' and (not palabras or ia_texto.hace_falta()):
                liberar()
                if palabras:                               # (sin palabras sigue Whisper: la tarjeta, para él)
                    ia_texto.precargar()
        except Exception:
            pass
        return palabras
    finally:
        for f in (wav, salida):
            try:
                os.unlink(f)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# instalar (paso del instalador y Ajustes > General)
# ---------------------------------------------------------------------------
def _bajar(url, destino, progreso=None):
    """v5.4.8: descarga reanudable con reintentos (descargas.py); si el módulo no está, la de siempre."""
    try:
        import descargas
        descargas.descargar(url, destino, progreso=progreso)
        return
    except ImportError:
        pass
    try:
        import certifi
        import ssl
        contexto = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        contexto = None
    pedido = urllib.request.Request(url, headers={'User-Agent': 'CineCaptions'})
    with urllib.request.urlopen(pedido, timeout=60, context=contexto) as r, open(destino, 'wb') as f:
        total = int(r.headers.get('Content-Length') or 0)
        hecho = 0
        while True:
            bloque = r.read(1 << 20)
            if not bloque:
                break
            f.write(bloque)
            hecho += len(bloque)
            if progreso and total:
                progreso(hecho / total)


TIEMPO_MAX_PIP_S = 3600          # una instalación de pip (PyTorch CUDA pesa ~2,5 GB): más de una hora = algo va mal
TIEMPO_MAX_GET_PIP_S = 600


def _python_mac(base):
    """v5.86 (Mac con Apple Silicon): el Python 3.14 portátil de python-build-standalone en <carpeta>/python, comprobado con su sha256
    (PYTHON_MAC). Trae pip; si faltara, ensurepip. Se arma aparte y se cambia al final: uno a medias nunca queda como «el Python del motor»."""
    import hashlib
    import tarfile
    url, sha = PYTHON_MAC
    tgz = base / 'python_mac.tar.gz'
    _bajar(url, tgz)
    h = hashlib.sha256()
    with open(tgz, 'rb') as f:
        for bloque in iter(lambda: f.read(1 << 20), b''):
            h.update(bloque)
    if h.hexdigest() != sha:
        tgz.unlink(missing_ok=True)
        raise RuntimeError('Python 3.14 para Mac: la descarga llegó dañada (sha256 distinto); vuelve a intentarlo.')
    armado = base / 'python.armando'
    shutil.rmtree(armado, ignore_errors=True)
    with tarfile.open(tgz) as t:
        t.extractall(armado, filter='data')
    tgz.unlink(missing_ok=True)
    shutil.rmtree(base / 'python', ignore_errors=True)
    (armado / 'python').rename(base / 'python')
    shutil.rmtree(armado, ignore_errors=True)
    py = python_motor()
    if not py.exists():
        raise RuntimeError(f'Python 3.14 para Mac: no está {py} después de descomprimirlo.')
    entorno = _sin_dyld({k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')})
    r = subprocess.run([str(py), '-s', '-m', 'pip', '--version'], capture_output=True, text=True, timeout=120, env=entorno)
    if r.returncode != 0:
        r = subprocess.run([str(py), '-s', '-m', 'ensurepip', '--upgrade'], capture_output=True, text=True, timeout=TIEMPO_MAX_GET_PIP_S,
                           env=entorno)
        if r.returncode != 0:
            raise RuntimeError('ensurepip: ' + (r.stderr or r.stdout)[-400:])


def _pip(argumentos, aviso):
    entorno = dict(os.environ)
    entorno['PYTHONIOENCODING'] = 'utf-8'
    entorno['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
    entorno.pop('PYTHONPATH', None)
    _sin_dyld(entorno).pop('PYTHONHOME', None)
    import pip_motor
    try:
        codigo, cola = pip_motor.correr([str(python_motor()), '-s', '-m', 'pip', 'install', '--no-warn-script-location', '--progress-bar', 'off',
                                         '--disable-pip-version-check', *argumentos], entorno, TIEMPO_MAX_PIP_S, carpeta())      # v6.13: termina aunque se cierre
    except subprocess.TimeoutExpired:
        raise RuntimeError(tr('La descarga tardó más de {min} minutos y se canceló. Revisa tu conexión y vuelve a intentarlo: lo ya descargado se conserva.', min=TIEMPO_MAX_PIP_S // 60))
    if codigo != 0:
        raise RuntimeError('pip: ' + ' | '.join(cola[-6:]))
    if aviso:
        aviso(' '.join(argumentos[:3]))


_INSTALANDO = {'activo': False, 'f': 0.0, 'texto': ''}
_LOCK_INSTALAR = threading.Lock()
# v5.92 (el usuario: «que el motor de voz e IA empiece a bajarse desde el instalador»): el instalador de la Mac lo deja bajando en un
# proceso APARTE (`--tarea motor_fondo`) que sigue aunque se cierre. Una sola instalación ENTRE procesos (flock sobre .instalando.lock) y su
# avance en .instalando.json: el programa abierto lo enseña en Ajustes y no empieza otra. (Windows: sin flock, como antes.)
_CANDADO = {'fd': None, 't': 0.0}


def _ruta_candado():
    return carpeta() / '.instalando.lock'


def _ruta_avance():
    return carpeta() / '.instalando.json'


def _tomar_candado_procesos():
    """True si este proceso queda como el único que instala (o no hay flock); False si ya instala otro proceso."""
    if os.name != 'posix':
        return True
    import fcntl
    try:
        _ruta_candado().parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(_ruta_candado(), os.O_RDWR | os.O_CREAT, 0o644)
    except OSError:
        return True
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return False
    _CANDADO['fd'] = fd
    return True


def _soltar_candado_procesos():
    fd, _CANDADO['fd'] = _CANDADO['fd'], None
    try:
        _ruta_avance().unlink(missing_ok=True)
    except OSError:
        pass
    if fd is not None:
        import fcntl
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _guardar_avance(f, texto):
    """El avance para los otros procesos (como mucho dos veces por segundo; escritura atómica: nunca se lee a medias)."""
    if _CANDADO['fd'] is None or time.time() - _CANDADO['t'] < 0.5:
        return
    _CANDADO['t'] = time.time()
    try:
        tmp = _ruta_avance().with_suffix('.tmp')
        tmp.write_text(json.dumps({'f': f, 'texto': texto, 'pid': os.getpid(), 'ts': time.time()}), encoding='utf-8')
        os.replace(tmp, _ruta_avance())
    except OSError:
        pass


def _instalando_en_otro_proceso():
    """(fracción, texto) si OTRO proceso tiene el candado de la instalación (p. ej. el que dejó el instalador de la Mac), o None."""
    if os.name != 'posix':
        return None
    try:
        ruta = _ruta_candado()
        if not ruta.exists():
            return None
        fd = os.open(ruta, os.O_RDONLY)
    except OSError:
        return None
    import fcntl
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError:
            try:
                d = json.loads(_ruta_avance().read_text(encoding='utf-8'))
            except Exception:
                d = {}
            return (max(0.0, min(1.0, float(d.get('f') or 0))), str(d.get('texto') or tr('Instalando en segundo plano')))
        fcntl.flock(fd, fcntl.LOCK_UN)
        return None
    finally:
        os.close(fd)


def instalando():
    """v5.86: (fracción, texto) de una instalación del motor en marcha en este programa (la automática de la Mac o la de Ajustes), o None.
    v5.92: también la de otro proceso (la que deja en marcha el instalador de la Mac)."""
    if _INSTALANDO['activo']:
        return (_INSTALANDO['f'], _INSTALANDO['texto'])
    return _instalando_en_otro_proceso()


def instalar(progreso=None, aviso=None, modelo='auto'):
    """Instala (o repara) el motor. progreso(0..1, texto), aviso(texto).
    Lanza excepcion si no se pudo; deja listo.json solo si TODO salio bien.
    v5.86: una sola a la vez (en la Mac el programa la lanza solo al abrir y Ajustes podría pedir otra): la segunda falla al momento.
    v5.92: también entre procesos (el instalador de la Mac la deja corriendo aparte)."""
    if not _LOCK_INSTALAR.acquire(blocking=False):
        raise RuntimeError(tr('El motor ya se está instalando.'))
    if not _tomar_candado_procesos():
        _LOCK_INSTALAR.release()
        raise RuntimeError(tr('El motor ya se está instalando.'))
    _INSTALANDO.update(activo=True, f=0.0, texto='')

    def pr(f, texto):
        _INSTALANDO.update(f=max(0.0, min(1.0, f)), texto=texto)
        _guardar_avance(max(0.0, min(1.0, f)), texto)
        if progreso:
            progreso(max(0.0, min(1.0, f)), texto)
    try:
        return _instalar(pr, aviso, modelo)
    finally:
        _INSTALANDO.update(activo=False)
        _soltar_candado_procesos()
        _LOCK_INSTALAR.release()


def _instalar(pr, aviso, modelo):

    if not SOPORTADO:
        raise RuntimeError(tr('Qwen3-ASR necesita una Mac con Apple Silicon: se usa Whisper.'))
    base = carpeta()
    base.mkdir(parents=True, exist_ok=True)
    if ES_MAC and not python_motor().exists():
        pr(0.01, tr('Descargando Python 3.14'))
        _python_mac(base)
    # v5.2: listo.json ya NO se borra al empezar (una instalacion cortada dejaba
    # el motor entero sin su marca y la siguiente lo reinstalaba todo); se
    # reescribe al final
    py = python_motor()
    if not ES_MAC and py.exists() and not _python_al_dia():
        # v5.5.8: motor 1.x (Python 3.12 + qwen-asr): se quita entero y se monta el 2.x (sus modelos viejos se borran al final)
        pr(0.01, tr('Actualizando el motor de voz'))
        liberar()
        try:
            import ia_texto
            ia_texto.liberar()
        except Exception:
            pass
        (base / 'listo.json').unlink(missing_ok=True)
        shutil.rmtree(base / 'python')
    if not ES_MAC and not py.exists():
        pr(0.01, tr('Descargando Python 3.14'))
        zip_py = base / 'python_embebido.zip'
        _bajar(PYTHON_EMBEBIDO, zip_py)
        with zipfile.ZipFile(zip_py) as z:
            z.extractall(base / 'python')
        zip_py.unlink()
        pth = next((base / 'python').glob('python*._pth'))
        pth.write_text(pth.stem + '.zip\n.\nLib\\site-packages\nimport site\n', encoding='ascii')
        pr(0.03, tr('Preparando pip'))
        get_pip = base / 'get-pip.py'
        _bajar(GET_PIP, get_pip)
        try:
            r = subprocess.run([str(py), '-s', str(get_pip), '--no-warn-script-location', '-q'],
                               capture_output=True, text=True, creationflags=SIN_VENTANA, timeout=TIEMPO_MAX_GET_PIP_S)
        except subprocess.TimeoutExpired:
            get_pip.unlink(missing_ok=True)
            raise RuntimeError(tr('Preparar pip tardó más de {min} minutos y se canceló. Revisa tu conexión y vuelve a intentarlo.', min=TIEMPO_MAX_GET_PIP_S // 60))
        get_pip.unlink()
        if r.returncode != 0:
            raise RuntimeError('get-pip: ' + (r.stderr or r.stdout)[-400:])
    variante, version_torch = torch_para_este_equipo()
    torch_v = _dist_instalada('torch')
    gpu = variante not in ('cpu', 'mps')                  # (CUDA: lo de la GPU de Whisper, al final)
    # v6.13: un PyTorch anterior que sigue valiendo (_torch_valido) y es de la misma variante se queda: la reparación automática por «falta el
    # alineador» o por dos videos sin voz volvía a bajar 2,5 GB
    objetivo = version_torch if variante == 'mps' else f'{version_torch}+{variante}'
    conserva = torch_v != objetivo and _torch_valido(torch_v) and (variante == 'mps' or torch_v.partition('+')[2] == variante)

    def poner_torch():
        if variante != 'mps':
            pr(0.05, tr('Descargando PyTorch ({tipo}, ~{peso})', tipo='CUDA' if gpu else 'CPU',
                        peso='2,5 GB' if gpu else '200 MB'))
            # v5.53: «Reparar» con driver ≥ 595 cambia la torch 2.14.1 por la 2.15: los servidores de IA vivos tienen sus DLL cargadas y pip no
            # podría moverlas (WinError 5): se sueltan antes, como en la rama del motor 1.x
        else:
            pr(0.05, tr('Descargando PyTorch ({tipo}, ~{peso})', tipo='Apple', peso='80 MB'))
        liberar()
        try:
            import ia_texto
            ia_texto.liberar()
        except Exception:
            pass
        if variante == 'mps':
            _pip([f'torch=={version_torch}'], aviso)            # (de PyPI: la de la Mac ya trae la tarjeta de Apple)
        else:
            # con la etiqueta (+cu130…): sin ella pip daría por buena la de otra variante ya instalada
            _pip([f'torch=={version_torch}+{variante}', '--index-url', INDICE_TORCH[variante]], aviso)
    if torch_v == objetivo or conserva:
        pr(0.35, tr('PyTorch ya estaba instalado ({v})', v=torch_v))
    else:
        poner_torch()
    if _faltan_requisitos():
        pr(0.35, tr('Instalando Qwen3-ASR'))
        with _LOCK_REQUISITOS:                            # (GO espera solo esto, no los 2,5 GB de PyTorch; y nunca con liberar() dentro)
            _pip(['--no-deps', '-r', str(requisitos())], aviso)
    _ajustar_kernels()
    pr(0.45, tr('Comprobando el motor'))
    info = {}

    def linea_comprobar(tipo, texto):
        if tipo == 'LISTO':
            info.update(json.loads(texto))
        elif tipo == 'ERROR':
            info['error'] = texto

    codigo, errores = _lanzar(['--comprobar'], linea_comprobar, timeout=300)
    if conserva and (codigo != 0 or 'error' in info):     # el PyTorch que se conservó puede ser lo que está dañado: entonces sí, el de ahora
        info.clear()
        poner_torch()
        codigo, errores = _lanzar(['--comprobar'], linea_comprobar, timeout=300)
    if codigo != 0 or 'error' in info:
        raise RuntimeError(info.get('error') or motivo_de_errores(errores, 'el motor no arrancó'))
    if aviso:
        aviso(f"torch {info.get('torch')} · CUDA {'sí' if info.get('cuda') else 'no'}"
              + (f" · {info.get('gpu')} {info.get('vram_gb')} GB" if info.get('gpu') else ''))
    pr(0.5, tr('Descargando los modelos de Qwen3-ASR'))
    estado = {}
    eleccion = modelo if modelo in ('1.7B', '0.6B') else info.get('modelo_auto') or '0.6B'

    def linea_descarga(tipo, texto):
        if tipo == 'PROGRESO':
            try:
                pr(0.5 + 0.3 * float(texto), tr('Descargando los modelos de Qwen3-ASR'))
            except ValueError:
                pass
        elif tipo == 'ESTADO' and aviso:
            aviso(texto)
        elif tipo == 'ERROR':
            estado['error'] = texto

    codigo, errores = _lanzar(['--descargar', '--modelo', eleccion], linea_descarga)
    if codigo != 0:
        raise RuntimeError(estado.get('error') or motivo_de_errores(errores, 'no se descargaron los modelos'))
    if eleccion == '1.7B' and voz_ligera_conviene():
        completar_voz_ligera(aviso)              # v6.07: con Resolve abierto el 1.7B no cabe en una tarjeta de < 16 GB (si falla, sigue)
    # la IA de texto (corregir y elegir palabras): Qwen3-4B con 10 GB de VRAM o
    # mas, Qwen3-1.7B si no. Si falla, el motor de voz queda igual de listo.
    pr(0.8, tr('Descargando la IA de texto (Qwen3)'))
    texto_listo = {}
    motivos = []                       # v5.82: por qué no se bajó (lo que cuenta motor_texto --descargar), para decirlo al terminar

    def linea_texto(tipo, texto):
        if tipo == 'LISTO':
            texto_listo['modelo'] = texto
        elif tipo == 'ESTADO':
            if texto.startswith(('No descargo', 'No pude descargar')):
                motivos.append(texto)
            if aviso:
                aviso(texto)
        elif tipo == 'ERROR':
            motivos.append(texto)

    try:
        import modelos_ia
        modelos_ia.pedir_texto()                   # (v6.14: solo la del nivel que se eligió al instalar)
        codigo_t, errores_t = _lanzar_script(_base_recursos() / 'motor_qwen' / 'motor_texto.py', ['--descargar'], linea_texto)
        if codigo_t not in (0, None) and not motivos:
            motivos.append(errores_t[-1] if errores_t else f'el proceso terminó con el código {codigo_t}')
    except Exception as e:
        motivos.append(f'{type(e).__name__}: {e}')
        if aviso:
            aviso(f'IA de texto: {e}')
    if gpu:
        # v5.5.8: Whisper (el respaldo) va en la GPU con cuBLAS/cuDNN de CUDA 12; el torch de CUDA 13 ya no las trae (cuda_libs las
        # tomaba de aquí): se bajan las oficiales a ~/DaVinciSubtitles/cuda_libs. Con el torch de CUDA 12.8 ya están y no baja nada.
        pr(0.9, tr('Preparando la GPU para Whisper'))
        try:
            import cuda_libs
            _ok, msg = cuda_libs.reparar(aviso=aviso, permitir_descarga=True)
            if aviso:
                aviso(msg)
        except Exception as e:
            if aviso:
                aviso(f'GPU para Whisper: {e}')
    (base / 'listo.json').write_text(json.dumps({
        'version': VERSION_ENTORNO, 'modelo': eleccion, 'modelo_texto': texto_listo.get('modelo'),
        'torch': info.get('torch'), 'cuda': info.get('cuda'), 'gpu': info.get('gpu'),
        'instalado': time.strftime('%Y-%m-%d %H:%M'),
    }, ensure_ascii=False, indent=1), encoding='utf-8')
    limpiar_ia_viejas(aviso)
    if texto_listo.get('modelo'):
        pr(1.0, tr('Motor Qwen3-ASR listo'))
    else:
        # v5.82 (informe de un cliente con 8 GB de VRAM): antes terminaba igual en «Motor Qwen3-ASR listo» y el arranque siguiente decía
        # «faltan modelos». Ahora el Registro dice qué no se bajó, por qué (disco, red) y qué hacer; sin globos
        _avisar_sin_ia_de_texto(motivos)
        pr(1.0, tr('Motor de voz listo, pero sin la IA de texto: mira el Registro'))
    return eleccion


def motivo_sin_ia_de_texto(motivos):
    """v5.82: (por qué, causa) de que no se bajara la IA de texto, con lo que contó motor_texto --descargar. causa: 'disco' | 'red' | 'otro'."""
    texto = ' · '.join(str(m) for m in motivos or [])
    m = re.search(r'necesita unos ([\d.,]+) GB(?: libres)? y en el disco quedan ([\d.,]+) GB', texto)
    if m:
        return f'no cabe en el disco (necesita unos {m.group(1)} GB libres y quedan {m.group(2)} GB)', 'disco'
    if re.search(r'Errno 28|No space left|ENOSPC|espacio en el disco', texto, re.I):
        return 'se llenó el disco durante la descarga', 'disco'
    if re.search(r'Connection|Timeout|HTTPError|URLError|SSL|LocalEntryNotFound|OfflineMode|getaddrinfo|NameResolution|RemoteDisconnected|'
                 r'IncompleteRead|ChunkedEncoding|ProtocolError|ReadError|NetworkError|HfHubHTTPError', texto):
        return 'la descarga se cortó o no hubo conexión con Hugging Face (de donde se baja)', 'red'
    return (str(motivos[-1])[:200] if motivos else 'no se descargó ninguna'), 'otro'


def _avisar_sin_ia_de_texto(motivos):
    motivo, causa = motivo_sin_ia_de_texto(motivos)
    try:
        ia = ' + '.join(NOMBRES_TEXTO.get(c, c) for c in ia_texto_para_esta_gpu())
    except Exception:
        ia = 'Qwen3'
    hacer = {'disco': 'libera espacio en el disco del sistema y vuelve a pulsar «Reparar el motor»',
             'red': 'comprueba la conexión (y que el antivirus o un firewall no bloqueen la descarga) y vuelve a pulsar «Reparar el motor»'}.get(
        causa, 'vuelve a pulsar «Reparar el motor»')
    r = _reg()
    if r:
        # (error y no aviso: la ventana Registro solo enseña Errores e Información; así se ve con su explicación, sin globos)
        r.error(f'Reparar el motor: la voz quedó lista, pero no se descargó la IA de texto ({ia}): {motivo}. Mientras falte, el texto se corrige '
                f'con reglas. Qué hacer: {hacer}.', 'motor de voz', detalle='\n'.join(str(m) for m in (motivos or [])[-6:]))
