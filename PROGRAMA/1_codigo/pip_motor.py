# CineCaptions · By Cinema Productions
# 1_codigo/pip_motor.py — corre el pip de los motores de IA de forma que cerrar o cancelar no lo deje a medias.
"""v6.13. El 2026-12-24 se cerró el programa mientras ponía al día el motor: pip escribía en un tubo que ya nadie leía, murió en la línea siguiente y
el motor quedó con 3 librerías nuevas y 15 viejas, sin nada en el Registro. (Si el cierre cae mientras quita la versión vieja, esa librería
desaparece y GO se queda sin Qwen3 hasta la próxima apertura con internet.)

    correr(orden, entorno, timeout, carpeta)   -> (código, últimas líneas). La salida va a carpeta/pip.log: pip termina aunque se cierre la app
    esperar(carpeta)                           espera al pip que dejó trabajando una sesión anterior (carpeta/.pip.pid) y borra sus restos «~…»
    compilar_aparte(python, carpeta)           compila en segundo plano y sin prisa lo que se instaló con --no-compile
"""
import json
import shutil
import subprocess
import sys
import time

import procesos_hijos

SIN_VENTANA = 0x08000000 if sys.platform == 'win32' else 0
SIN_PRISA = SIN_VENTANA | (0x00004000 if sys.platform == 'win32' else 0)       # + BELOW_NORMAL_PRIORITY_CLASS


def nacio(pid):
    """Cuándo nació el proceso `pid` si sigue vivo (un texto para comparar), o None. Windows reutiliza los pid: con el número solo no basta."""
    try:
        if sys.platform != 'win32':
            r = subprocess.run(['ps', '-o', 'lstart=', '-p', str(int(pid))], capture_output=True, text=True, timeout=10)
            return r.stdout.strip() or None
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        h = k.OpenProcess(0x1000, False, int(pid))                             # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        h = wintypes.HANDLE(h)
        try:
            codigo, t = wintypes.DWORD(0), [wintypes.FILETIME() for _ in range(4)]
            if not k.GetExitCodeProcess(h, ctypes.byref(codigo)) or codigo.value != 259:       # 259: STILL_ACTIVE
                return None
            if not k.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
                return None
            return str((t[0].dwHighDateTime << 32) | t[0].dwLowDateTime)
        finally:
            k.CloseHandle(h)
    except Exception:
        return None


def correr(orden, entorno, timeout, carpeta, cwd=None):
    """Lanza `orden` y la espera. → (código, últimas líneas). Lanza subprocess.TimeoutExpired si se pasa de `timeout`."""
    carpeta.mkdir(parents=True, exist_ok=True)
    diario, marca = carpeta / 'pip.log', carpeta / '.pip.pid'
    entorno = dict(entorno, PYTHONUNBUFFERED='1')          # (salida y errores van al mismo archivo: en su orden, y el error, al final)
    with open(diario, 'w', encoding='utf-8', errors='replace') as f:
        p = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=entorno, creationflags=SIN_VENTANA, cwd=cwd)
    procesos_hijos.proteger(p.pid)
    try:
        try:
            marca.write_text(json.dumps({'pid': p.pid, 'nacio': nacio(p.pid)}), encoding='utf-8')
        except OSError:
            pass
        try:
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=20)
            raise
    finally:
        procesos_hijos.desproteger(p.pid)
        if p.poll() is not None:                       # (si quien espera se va con pip vivo, la marca se queda para la próxima vez)
            marca.unlink(missing_ok=True)
    try:
        lineas = [x for x in diario.read_text(encoding='utf-8', errors='replace').splitlines() if x.strip()]
    except OSError:
        lineas = []
    return p.returncode, lineas[-12:]


def esperar(carpeta, tope_s=1800):
    """Espera a que acabe el pip que dejó en marcha una sesión anterior y borra lo que pip aparta («~nsformers») si se cortó. True si hubo que esperar."""
    marca, esperado = carpeta / '.pip.pid', False
    try:
        d = json.loads(marca.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        d = None
    if isinstance(d, dict) and d.get('nacio'):
        t0 = time.time()
        while nacio(d.get('pid')) == d['nacio']:
            if time.time() - t0 > tope_s:
                return True                            # (sigue vivo: nada de borrar debajo de él)
            esperado = True
            time.sleep(1.0)
    if d is not None:
        marca.unlink(missing_ok=True)
    for sitio in (carpeta / 'python' / 'Lib' / 'site-packages', *carpeta.glob('python/lib/python3*/site-packages')):
        if sitio.is_dir():
            for resto in sitio.glob('~*'):
                shutil.rmtree(resto, ignore_errors=True) if resto.is_dir() else resto.unlink(missing_ok=True)
    return esperado


def compilar_aparte(python, sitio):
    """Lo instalado con --no-compile, compilado en otro proceso, sin prisa y sin esperarlo: se puede cortar en cualquier momento sin romper nada."""
    try:
        subprocess.Popen([str(python), '-s', '-m', 'compileall', '-qq', str(sitio)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=SIN_PRISA)
    except OSError:
        pass
