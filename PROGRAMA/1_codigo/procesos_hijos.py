# CineCaptions · By Cinema Productions
# 1_codigo/procesos_hijos.py — los programas que lanza la app (Node y sus Chrome) no la sobreviven.
"""
procesos_hijos.py  (v6.12)
--------------------------
Al cerrar CineCaptions a mitad de «animando…», Node y los Chrome del render seguían vivos minutos gastando procesador y tarjeta, sin ventana. Y al
pasarse del tope de tiempo se mataba Node pero no sus Chrome.

    atar(p)     el proceso y TODO lo que lance se cierran con la app, pase lo que pase (también si se mata de golpe)
    matar(p)    corta ya el proceso y lo que lanzó
    proteger(pid) / desproteger(pid)    v6.13: mantenimiento (el pip y las descargas de las IA): Cancelar un GO no lo corta (colocacion.parar_todo)

Windows: un «Job Object» con KILL_ON_JOB_CLOSE (el sistema lo cierra solo cuando desaparece la app). Mac: `terminar_todos()` al salir. No lanzan.
"""
import subprocess
import sys
import threading

_JOB = {'h': None, 'probado': False}
_VIVOS = set()
_LOCK = threading.Lock()
MANTENIMIENTO = set()


def proteger(pid):
    with _LOCK:
        MANTENIMIENTO.add(int(pid))


def desproteger(pid):
    with _LOCK:
        MANTENIMIENTO.discard(int(pid))


def _job():
    """El Job Object de la app (uno para todos), o None."""
    if _JOB['probado']:
        return _JOB['h']
    _JOB['probado'] = True
    import ctypes
    from ctypes import wintypes as w

    class _Basico(ctypes.Structure):
        _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64), ('LimitFlags', w.DWORD),
                    ('MinimumWorkingSetSize', ctypes.c_size_t), ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', w.DWORD),
                    ('Affinity', ctypes.c_size_t), ('PriorityClass', w.DWORD), ('SchedulingClass', w.DWORD)]

    class _Extendido(ctypes.Structure):
        _fields_ = [('Basico', _Basico), ('Io', ctypes.c_uint64 * 6), ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                    ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype = w.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    h = k.CreateJobObjectW(None, None)
    info = _Extendido()
    info.Basico.LimitFlags = 0x2000                          # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if h and k.SetInformationJobObject(h, 9, ctypes.byref(info), ctypes.sizeof(info)):
        _JOB['h'], _JOB['k'] = h, k
    return _JOB['h']


def atar(p):
    """Ata un subprocess.Popen a la vida de la app. Devuelve el mismo p."""
    with _LOCK:
        _VIVOS.difference_update([x for x in _VIVOS if x.poll() is not None])
        _VIVOS.add(p)
        if sys.platform == 'win32':
            try:
                if _job():
                    _JOB['k'].AssignProcessToJobObject(_JOB['h'], int(p._handle))
            except Exception:
                pass
    return p


def matar(p):
    """Corta el proceso y todo lo que lanzó."""
    try:
        if p.poll() is not None:
            return
        if sys.platform == 'win32':
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True, timeout=15,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        else:
            subprocess.run(['pkill', '-KILL', '-P', str(p.pid)], capture_output=True, timeout=15)
    except Exception:
        pass
    try:
        if p.poll() is None:
            p.kill()
    except Exception:
        pass


def terminar_todos():
    """Al salir de la app: lo que siga en marcha (en Windows ya lo haría el sistema)."""
    with _LOCK:
        vivos = [p for p in _VIVOS if p.poll() is None]
    for p in vivos:
        matar(p)
