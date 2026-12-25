# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/vigilar_memoria.py — lanza una prueba pesada solo cuando hay memoria y la cierra si el equipo se queda sin ella.
"""
Con varios trabajos a la vez (IA, renders, DaVinci Resolve) la memoria COMPROMETIBLE de Windows se acaba antes que la RAM y entonces falla cualquier
programa, no solo el que la gastó. Esto espera a que haya sitio, lanza la orden y la vigila cada segundo.

    $PY 1_codigo/herramientas_dev/vigilar_memoria.py --hay 12 --durante 60 --hasta 07:30 -- $PY mi_prueba.py argumentos
    $PY 1_codigo/herramientas_dev/vigilar_memoria.py                       (sin orden: dice cuánta hay ahora)

    --hay GB        memoria comprometible y RAM que tiene que haber para empezar (6)
    --durante S     …seguidos (15): un hueco de un segundo entre dos trabajos no vale
    --hasta HH:MM   si a esa hora no la hubo, no lanza nada y sale con 75
    --minimo GB     si baja de aquí, cierra la orden y sus hijos (3; la RAM, 2) y sale con 76
    --tope S        lo mismo si tarda más de eso (0 = sin tope)

Solo cierra lo que ELLA lanzó. Sale con el código de la orden si acabó por su cuenta. Fuera de Windows no hay ese límite: la lanza sin vigilar.
"""
import argparse
import ctypes
import datetime
import subprocess
import sys
import time

SIN_SITIO, CERRADA = 75, 76


class _Estado(ctypes.Structure):
    _fields_ = [('tam', ctypes.c_ulong), ('carga', ctypes.c_ulong)] + [
        (k, ctypes.c_ulonglong) for k in ('ram', 'ram_libre', 'comprometible', 'comprometible_libre', 'virtual', 'virtual_libre', 'extra')]


def libre():
    """(comprometible, RAM) libres, en GB."""
    if sys.platform != 'win32':
        return 999.0, 999.0
    e = _Estado()
    e.tam = ctypes.sizeof(e)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e)):
        raise ctypes.WinError()
    return e.comprometible_libre / 2 ** 30, e.ram_libre / 2 ** 30


def esperar(hay, durante, hasta=None):
    """True cuando haya `hay` GB `durante` segundos seguidos; False si llega `hasta` (datetime) sin haberlos."""
    desde = None
    while True:
        ahora = time.monotonic()
        if min(libre()) >= hay:
            desde = ahora if desde is None else desde
            if ahora - desde >= durante:
                return True
        else:
            desde = None
        if hasta is not None and datetime.datetime.now() >= hasta:
            return False
        time.sleep(1)


def cerrar(p):
    """La orden y todos sus hijos (el python de un venv es un lanzador: el de verdad es hijo suyo)."""
    if sys.platform == 'win32':
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
    else:
        p.kill()
    p.wait(30)


def vigilar(orden, minimo=3.0, tope=0.0):
    p, inicio, peor = subprocess.Popen(orden), time.monotonic(), 999.0
    try:
        while p.poll() is None:
            time.sleep(1)
            c, r = libre()
            peor, s = min(peor, c), time.monotonic() - inicio
            if p.poll() is None and (c < minimo or r < min(2.0, minimo) or (tope and s > tope)):
                cerrar(p)
                print(f'vigilar_memoria: CERRADA a los {s:.0f} s (libres: {c:.1f} GB comprometibles, {r:.1f} de RAM)', flush=True)
                return CERRADA
    except BaseException:
        cerrar(p)
        raise
    print(f'vigilar_memoria: acabó en {time.monotonic() - inicio:.0f} s con código {p.returncode}; lo mínimo libre, {peor:.1f} GB', flush=True)
    return p.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--hay', type=float, default=6)
    ap.add_argument('--durante', type=float, default=15)
    ap.add_argument('--hasta')
    ap.add_argument('--minimo', type=float, default=3)
    ap.add_argument('--tope', type=float, default=0)
    ap.add_argument('orden', nargs=argparse.REMAINDER)
    a = ap.parse_args()
    orden = a.orden[1:] if a.orden[:1] == ['--'] else a.orden
    if not orden:
        print('libres: %.1f GB comprometibles, %.1f de RAM' % libre())
        return 0
    hasta = None
    if a.hasta:
        h, m = map(int, a.hasta.split(':'))
        hasta = datetime.datetime.now().replace(hour=h, minute=m, second=0, microsecond=0)
    if not esperar(a.hay, a.durante, hasta):
        print(f'vigilar_memoria: a las {a.hasta} no hubo {a.hay:.0f} GB durante {a.durante:.0f} s; no se lanza', flush=True)
        return SIN_SITIO
    print('vigilar_memoria: empiezo a las %s con %.1f GB' % (time.strftime('%H:%M:%S'), libre()[0]), flush=True)
    return vigilar(orden, a.minimo, a.tope)


if __name__ == '__main__':
    sys.exit(main())
