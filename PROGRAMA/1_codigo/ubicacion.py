# CineCaptions · By Cinema Productions
# 1_codigo/ubicacion.py — la carpeta que se eligió al instalar: todo el programa vive dentro de ella.
"""
ubicacion.py  (v6.13)
---------------------
Pedido (2026-12-24): «que el instalador seleccione dónde se va a instalar todo, sin excepción: que no salga nada de esa carpeta o disco».

El instalador de Windows (Instalador.cs, `Ubicacion`) deja en la carpeta elegida:

    <Base>/Programa   el programa            <Base>/Motores  los Python de la voz y la IA, y las actualizaciones
    <Base>/Modelos    los modelos de IA      <Base>/Datos    proyectos, licencia y ajustes
    <Base>/Videos     los MP4 de respaldo    <Base>/Temp     los temporales
    <Base>/cinecaptions_base.json            la marca: sin ella es una instalación de las de antes (todo en C:, como siempre)

~/DaVinciSubtitles y %LOCALAPPDATA%/CineCaptions pasan a ser ENLACES de Windows (junctions, 0 bytes) a Datos y Motores: 95 archivos del programa, los
scripts de DaVinci Resolve (Lua, sin acceso al registro) y Tráiler automático (usa el mismo motor) siguen encontrándolos donde siempre.
preparar() se llama lo PRIMERO en el script principal, antes de que nada mire una ruta: pone las variables que leen Hugging Face, Argos y los
temporales, y rehace los enlaces si faltan o si el usuario movió la carpeta a mano a otro disco.
"""
import os
import sys
from pathlib import Path

MARCA = 'cinecaptions_base.json'
ENLACES = (('DaVinciSubtitles', 'Datos'), ('CineCaptions', 'Motores'))
AVISOS = []                       # lo que pasó al preparar (el Registro aún no existe): lo escribe vigilancia al arrancar
_BASE = {'v': None, 'leida': False}


def base():
    """La carpeta elegida al instalar, o None (instalación de las de antes, Mac o código fuente)."""
    if not _BASE['leida']:
        _BASE['leida'] = True
        if sys.platform == 'win32' and getattr(sys, 'frozen', False):
            posible = Path(sys.executable).resolve().parent.parent
            _BASE['v'] = posible if (posible / MARCA).is_file() else None
    return _BASE['v']


def carpeta_candados():
    """Dónde van .cinecaptions.lock, .pid y .abrir: la carpeta personal de siempre o, con carpeta elegida, sus Datos."""
    b = base()
    return b / 'Datos' if b else Path.home()


def videos():
    """La carpeta de vídeos propia, o None (la de Windows)."""
    b = base()
    return b / 'Videos' if b else None


def _destino(enlace):
    try:
        return os.path.normcase(os.path.normpath(os.readlink(enlace).removeprefix('\\\\?\\')))
    except OSError:
        return ''


def _enlazar(enlace, destino):
    """`enlace` → `destino`. True si quedó. Una carpeta de verdad con cosas dentro no se toca nunca."""
    import _winapi
    destino.mkdir(parents=True, exist_ok=True)
    if os.path.isjunction(enlace):
        if _destino(enlace) == os.path.normcase(os.path.normpath(str(destino))):
            return True
        os.rmdir(enlace)                                  # (quita el enlace, no lo que hay al otro lado)
    elif enlace.exists():
        try:
            enlace.rmdir()                                # vacía: estorba y nada más
        except OSError:
            return False
    enlace.parent.mkdir(parents=True, exist_ok=True)
    _winapi.CreateJunction(str(destino), str(enlace))
    return True


def reparar_enlaces(b):
    local = Path(os.environ.get('LOCALAPPDATA') or (Path.home() / 'AppData' / 'Local'))
    for (nombre, dentro), donde in zip(ENLACES, (Path.home(), local)):
        enlace, destino = donde / nombre, b / dentro
        try:
            if not _enlazar(enlace, destino):
                AVISOS.append(f'{enlace} es una carpeta aparte y no un enlace a {destino}: lo que se guarde ahí no va a la carpeta que elegiste. '
                              'Vuelve a pasar el instalador y elige la misma carpeta para juntarlo.')
        except OSError as e:
            AVISOS.append(f'No pude enlazar {enlace} con {destino}: {e}')


def preparar():
    """→ la carpeta elegida o None. No lanza: sin poder preparar algo, el programa abre igual."""
    b = base()
    if b is None:
        return None
    modelos, temp = b / 'Modelos', b / 'Temp'
    for clave, valor in (('HF_HUB_CACHE', modelos), ('HF_HOME', modelos / '.huggingface'), ('TORCH_HOME', modelos / '.torch'),
                         ('XDG_DATA_HOME', modelos / 'traduccion' / 'datos'), ('XDG_CONFIG_HOME', modelos / 'traduccion' / 'ajustes'),
                         ('XDG_CACHE_HOME', modelos / 'traduccion' / 'temporal'), ('NUMBA_CACHE_DIR', temp / 'numba'), ('MPLCONFIGDIR', temp / 'matplotlib')):
        os.environ[clave] = str(valor)                    # (los heredan los motores y todo lo que lance el programa)
    try:
        temp.mkdir(parents=True, exist_ok=True)
        os.environ['TEMP'] = os.environ['TMP'] = str(temp)
        import tempfile
        tempfile.tempdir = None                           # (por si algo ya lo había preguntado)
    except OSError as e:
        AVISOS.append(f'Los temporales siguen en la carpeta de Windows: {e}')
    reparar_enlaces(b)
    return b


def limpiar_temporales(dias=7):
    """Windows no vacía nuestra carpeta Temp: fuera lo que lleva más de una semana sin tocarse. → cuántos."""
    import shutil
    import time
    b, n = base(), 0
    if b is None:
        return 0
    for x in (b / 'Temp').glob('*'):
        try:
            if time.time() - x.stat().st_mtime > dias * 86400:
                shutil.rmtree(x, ignore_errors=True) if x.is_dir() else x.unlink()
                n += 1
        except OSError:
            pass
    return n
