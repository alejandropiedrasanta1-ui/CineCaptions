# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo_proceso.py — v6.14: el motor de las animaciones del GO, en un proceso aparte: ni frena la ventana ni la puede colgar.
"""
Con el motor en un hilo de la app, las llamadas a la tarjeta gráfica retenían el candado de Python: la ventana daba tirones y, alguna vez, los dos hilos se quedaban
esperándose y el programa entero se congelaba. Aquí el motor vive en otro proceso (este mismo programa con `--go-vivo`): si se atasca o se cae, solo se pierde la animación.

    prelanzar()         (en la app, lo primero de todo) lanza el proceso ya con la animación elegida: compila mientras se abre el programa
    Hijo(al_aviso)      (en la app) lanza el proceso y habla con él. Nada de esto espera: un hilo escribe y otro lee
    Marco(...)          (los dos) la memoria compartida: una cabecera y tres imágenes. El hijo pinta en la que nadie mira; la ventana lee la última buena
    main()              (el hijo) un solo hilo: atiende órdenes, dibuja y duerme. Parado no gasta nada: despierta con una orden, no mirando el reloj

Órdenes (app → hijo) y avisos (hijo → app): un JSON por línea en su entrada y su salida. Las imágenes y la foto del usuario, por memoria compartida.
El hijo termina con la app pase lo que pase: vigila su proceso (Windows) o el cierre de la tubería (Mac), y además va atado a ella (procesos_hijos).
"""
import collections
import gc
import json
import math
import os
import queue
import statistics
import subprocess
import sys
import threading
import time
import uuid
from multiprocessing.shared_memory import SharedMemory

ARGUMENTO = '--go-vivo'
WIN = sys.platform == 'win32'
NIVELES = ((1.0, 1.0), (0.7, 1.0), (0.45, 1.0), (0.35, 1.0), (0.35, 0.8), (0.35, 0.64), (0.35, 0.5))          # (calidad del guion, tamaño)
LENTO_MS, SOBRA_MS, IMPOSIBLE_MS = 22.0, 9.0, 50.0
MINIMO, MAXIMO_PX = (640, 360), 2560 * 1440                # la imagen más pequeña que se dibuja · lo más grande que se entrega (la ventana estira el resto)
ANCHO_MIN, ANCHO_MAX = 1300.0, 2200.0                      # el formato que admiten las animaciones, por cada 1080 de alto
OCIOSO_S, CALIENTE_S = 45.0, 240.0                         # un hijo sin animación se despide solo · si es el del arranque, espera a que se abra la ventana (o la licencia)
MODOS = ('reposo', 'trabaja', 'final', 'error')

PRUEBA = ''                                                # (solo en las pruebas) 'falso' · 'rota' · 'muere' · 'colgada': sin tarjeta gráfica


# ------------------------------------------------------------------------------------------------------- la memoria compartida
class Marco:
    """[0] cuál es la última buena · [1] cuál está mirando la ventana · y por cada una de las tres: ancho, alto, modo, paso, pct, nivel, microsegundos."""
    CABEZA, FICHA = 4096, 16

    def __init__(self, capacidad=0, nombre=None):
        self.mem = SharedMemory(name=nombre, track=False) if nombre else SharedMemory(create=True, size=self.CABEZA + 3 * capacidad, track=False)
        self.capacidad, self.con_nombre = capacidad, not nombre             # (el nombre es cosa de quien la crea)
        self.cab = self.mem.buf[:self.CABEZA].cast('i')
        if not nombre:
            self.cab[0] = self.cab[1] = -1

    def imagen(self, i, w, h):
        from PySide6.QtGui import QImage
        a = self.CABEZA + i * self.capacidad
        return QImage(self.mem.buf[a:a + w * h * 4], w, h, w * 4, QImage.Format.Format_RGB32)

    # -- el hijo
    def libre(self):
        return next(i for i in range(3) if i != self.cab[0] and i != self.cab[1])

    def publicar(self, i, *ficha):
        a = self.FICHA * (i + 1)
        for j, v in enumerate(ficha):
            self.cab[a + j] = int(v)
        self.cab[0] = i

    # -- la ventana
    def ultima(self):
        """(imagen, ficha) de la última buena, que nadie tocará hasta la próxima llamada; None si aún no hay."""
        i = self.cab[0]
        while i >= 0:
            self.cab[1] = i
            if self.cab[0] == i:                            # (si justo ha cambiado, el hijo pudo no ver que la miramos: otra vez)
                a = self.FICHA * (i + 1)
                f = tuple(self.cab[a:a + 7])
                return self.imagen(i, f[0], f[1]), f
            i = self.cab[0]
        return None

    def olvidar(self):
        """(Mac) Le quita el nombre: los dos la siguen usando y el sistema la recoge al cerrarse el último, aunque sea a lo bruto."""
        if not WIN and self.con_nombre:
            self.con_nombre = False
            try:
                self.mem.unlink()
            except Exception:
                pass

    def soltar(self):
        cab, self.cab = self.cab, None
        self.olvidar()
        try:
            if cab is not None:
                cab.release()
            self.mem.close()
        except BufferError:                                 # alguien guarda todavía una imagen: se cierra sola cuando la suelte
            _PENDIENTES.append(self.mem)
        for m in list(_PENDIENTES):
            try:
                m.close()
                _PENDIENTES.remove(m)
            except BufferError:
                pass


_PENDIENTES = []


def encajar(im, destino):
    """Cubre `destino` entero sin deformar (lo que sobra se recorta a partes iguales)."""
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QPainter
    w, h = destino.width(), destino.height()
    k = max(w / im.width(), h / im.height())
    aw, ah = w / k, h / k
    p = QPainter(destino)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
    if (im.width(), im.height()) == (w, h):
        p.drawImage(0, 0, im)
    else:
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(QRectF(0, 0, w, h), im, QRectF((im.width() - aw) / 2, (im.height() - ah) / 2, aw, ah))
    p.end()


# ------------------------------------------------------------------------------------------------------- en la app
def _orden_de_lanzar(ficha):
    if getattr(sys, 'frozen', False):
        return [sys.executable, ARGUMENTO, ficha, str(os.getpid())]
    return [sys.executable, '-B', os.path.abspath(__file__), ARGUMENTO, ficha, str(os.getpid())]


def _apariencia():
    """La animación que tocará, leída sin cargar la app; None si no hay o si se sabe que el equipo no puede (go_vivo_ui.SIN_GRAFICA)."""
    from pathlib import Path

    import apariencias
    try:
        prefs = json.loads((Path.home() / 'DaVinciSubtitles' / 'preferencias.json').read_text(encoding='utf-8'))      # (tema.PREFS)
    except Exception:
        prefs = {}
    if sin_grafica(prefs):
        return None
    clave = str(prefs.get('go_estilo') or '')
    return apariencias.TODAS[clave if clave in apariencias.TODAS else apariencias.DE_FABRICA].animacion or None


def windows_arm():
    """¿Windows en un procesador ARM? El programa corre ahí traducido (x64): platform.machine() dice AMD64; IsWow64Process2 dice el de verdad."""
    if not WIN:
        return False
    if 'v' not in _ARM:
        _ARM['v'] = False
        try:
            import ctypes
            k = ctypes.WinDLL('kernel32', use_last_error=True)
            k.GetCurrentProcess.restype = ctypes.c_void_p
            k.IsWow64Process2.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ushort), ctypes.POINTER(ctypes.c_ushort)]
            suyo, de_verdad = ctypes.c_ushort(0), ctypes.c_ushort(0)
            if k.IsWow64Process2(k.GetCurrentProcess(), ctypes.byref(suyo), ctypes.byref(de_verdad)):
                _ARM['v'] = de_verdad.value == 0xAA64       # IMAGE_FILE_MACHINE_ARM64
        except Exception:                                   # (Windows anterior a la 1709: no los hay en ARM)
            pass
    return _ARM['v']


_ARM = {}


def sin_grafica(prefs):
    """¿Ya se vio en este equipo, con esta versión y hace menos de dos semanas, que no hay OpenGL 3.3? (Entonces ni se intenta: la versión ligera, desde el primer momento.)"""
    if windows_arm():                                       # (con todo traducido, ni OpenGL ni un segundo proceso: siempre la ligera)
        return True
    q = prefs.get('go_sin_grafica')
    if not isinstance(q, dict):
        return False
    from version import APP_VERSION
    return q.get('version') == APP_VERSION and 0 <= time.time() - float(q.get('cuando') or 0) < float(q.get('dias') or 14) * 86400      # (3 días si solo tardó: el equipo podía estar ocupado)


_PRONTO = {}


def prelanzar():
    """Al abrir el programa, antes de cargar nada: para cuando la ventana esté, la animación ya suele estar compilada. No espera a nada."""
    clave = _apariencia()
    if clave:
        h = _PRONTO['h'] = Hijo(lambda *_a: None)
        h.mandar(o='calentar', clave=clave)


def prelanzado():
    h = _PRONTO.pop('h', None)
    return h if h is not None and h.vivo() else None


class Hijo:
    """El proceso, visto desde la app. `al_aviso(hijo, aviso)` llega desde un hilo; con aviso None, el proceso ha terminado."""

    def __init__(self, al_aviso, demora=0.0):
        self.al_aviso, self.pid, self.usado = al_aviso, None, False
        self._p, self._fin, self._cola = None, False, queue.SimpleQueue()
        self._timbre = self._kernel = self._mira = None
        threading.Thread(target=self._vivir, args=(demora,), name='go-vivo-lee', daemon=True).start()

    def mandar(self, **orden):
        self._cola.put(orden)

    def vivo(self):
        return not self._fin and (self._p is None or self._p.poll() is None)

    def procesador(self):
        """Segundos de procesador que lleva gastados (Windows); None si no se sabe. Distingue al que está calculando del que se ha quedado colgado."""
        pid = self.pid or (self._p.pid if self._p is not None and getattr(sys, 'frozen', False) else None)      # (sin compilar, el de Popen es el lanzador de Python)
        if not (WIN and pid and self._kernel):
            return None
        import ctypes
        if self._mira is None:
            self._mira = self._kernel.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
        t = [ctypes.c_uint64(0) for _ in range(4)]
        if not self._mira or not self._kernel.GetProcessTimes(self._mira, *[ctypes.byref(x) for x in t]):
            return None
        return (t[2].value + t[3].value) / 1e7

    def despedir(self):
        self.mandar(o='adios')

    def matar(self):
        """Ya y sin esperar (no lanza hijos: no hace falta recorrer su árbol)."""
        self._fin = True
        self._cola.put(None)
        try:
            if self._p is not None:
                self._p.kill()
        except Exception:
            pass

    def esperar(self, s):
        fin = time.perf_counter() + s
        while self._p is not None and self._p.poll() is None and time.perf_counter() < fin:
            time.sleep(0.005)
        return self._p is None or self._p.poll() is not None

    def _vivir(self, demora):
        import procesos_hijos
        ficha, pid = uuid.uuid4().hex[:16], None
        try:
            if demora:
                time.sleep(demora)                          # (que la ventana salga primero)
            if self._fin:
                return
            if WIN:
                self._kernel = _kernel()
                self._timbre = self._kernel.CreateEventW(None, False, False, f'Local\\cinecaptions-go-{ficha}')
            # (prioridad normal a propósito: con el procesador ocupado por otros programas, por debajo de lo normal se quedaba en 2-6 cuadros por segundo; así, 15-25)
            banderas = {'creationflags': subprocess.CREATE_NO_WINDOW} if WIN else {}
            self._p = subprocess.Popen(_orden_de_lanzar(ficha), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **banderas)
            procesos_hijos.atar(self._p)
            pid = self._p.pid
            procesos_hijos.proteger(pid)                    # (Cancelar un GO cierra lo que lanzó el GO: esto no)
            if self._fin:
                self._p.kill()
            threading.Thread(target=self._escribir, name='go-vivo-escribe', daemon=True).start()
            for linea in self._p.stdout:
                try:
                    aviso = json.loads(linea)
                except ValueError:                          # (algo que imprimió una librería)
                    continue
                if aviso.get('a') == 'hola':
                    self.pid = aviso['pid']
                else:
                    self.al_aviso(self, aviso)
        except Exception as ex:
            self.al_aviso(self, {'a': 'fallo', 'id': None, 'motivo': f'{type(ex).__name__}: {ex}'[:300], 'sin_grafica': False})
        finally:
            self._fin = True
            self._cola.put(None)
            if self._p is not None:
                try:
                    self._p.wait(3)
                except Exception:
                    self._p.kill()
            if pid is not None:
                procesos_hijos.desproteger(pid)
            self.al_aviso(self, None)

    def _escribir(self):
        try:
            while True:
                orden = self._cola.get()
                if orden is None:
                    break
                self._p.stdin.write(json.dumps(orden).encode('utf-8') + b'\n')
                self._p.stdin.flush()
                if self._timbre:
                    self._kernel.SetEvent(self._timbre)
        except (OSError, ValueError):                       # (ya no está)
            pass
        finally:
            try:
                self._p.stdin.close()
            except Exception:
                pass
            for t in (self._timbre, self._mira):
                if t:
                    self._kernel.CloseHandle(t)
            self._timbre = self._mira = self.pid = None


def _kernel():
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateEventW.restype = k.OpenEventW.restype = k.OpenProcess.restype = k.GetStdHandle.restype = w.HANDLE
    k.CreateEventW.argtypes = [ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR]
    k.OpenEventW.argtypes = k.OpenProcess.argtypes = None
    k.OpenEventW.argtypes = [w.DWORD, w.BOOL, w.LPCWSTR]
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.SetEvent.argtypes = k.CloseHandle.argtypes = [w.HANDLE]
    k.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.c_void_p] * 4
    k.GetStdHandle.argtypes = [w.DWORD]
    k.PeekNamedPipe.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    k.ReadFile.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    k.WriteFile.argtypes = [w.HANDLE, ctypes.c_char_p, w.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    return k


# ------------------------------------------------------------------------------------------------------- en el hijo: hablar y dormir
class _LineaWindows:
    """La tubería con la app por la API de Windows (en el .exe sin consola, Python no tiene stdin ni stdout). Duerme hasta una orden, un mensaje de ventana (Qt tiene una
    oculta: si nadie los atiende, frena a otros programas) o la muerte de la app."""

    def __init__(self, ficha, padre):
        import ctypes
        self.c, self.k = ctypes, _kernel()
        self.u, self.mm = ctypes.WinDLL('user32'), ctypes.WinDLL('winmm')
        self.dentro, self.fuera = self.k.GetStdHandle(0xFFFFFFF6), self.k.GetStdHandle(0xFFFFFFF5)
        cosas = [self.k.OpenEventW(0x100000, False, f'Local\\cinecaptions-go-{ficha}'), self.k.OpenProcess(0x100000, False, padre)]
        if not all(cosas):
            os._exit(4)
        self.cosas = (ctypes.c_void_p * 2)(*cosas)
        self.fino = False
        # Windows 11 ahorra a costa de los programas sin ventana a la vista: ni reloj fino ni velocidad completa. Este dibuja para una que sí se ve
        try:
            sin_ahorro = (ctypes.c_uint32 * 3)(1, 0x1 | 0x4, 0)             # versión · lo que se decide aquí (velocidad y reloj) · ahorrar: nada
            self.k.SetProcessInformation(ctypes.c_void_p(-1), 4, ctypes.byref(sin_ahorro), ctypes.sizeof(sin_ahorro))
        except Exception:
            pass

    def dormir(self, s):
        """s None = lo que haga falta. True si hay mensajes de ventana que atender."""
        fino = s is not None and s < 1.0                    # (sin esto Windows redondea cada espera a 15 ms y 60 cuadros se quedan en 40)
        if fino != self.fino:
            (self.mm.timeBeginPeriod if fino else self.mm.timeEndPeriod)(1)
            self.fino = fino
        r = self.u.MsgWaitForMultipleObjectsEx(2, self.cosas, 0xFFFFFFFF if s is None else max(0, int(s * 1000)), 0x04FF, 0x0004)
        if r == 1:                                          # la app ya no está
            os._exit(0)
        if r < 0:                                           # (no debería: al menos, que no se quede dando vueltas)
            time.sleep(0.1)
        return r == 2

    def leer(self):
        hay = self.c.c_uint32(0)
        if not self.k.PeekNamedPipe(self.dentro, None, 0, None, self.c.byref(hay), None):
            os._exit(0)
        if not hay.value:
            return b''
        caja, n = self.c.create_string_buffer(hay.value), self.c.c_uint32(0)
        self.k.ReadFile(self.dentro, caja, hay.value, self.c.byref(n), None)
        return caja.raw[:n.value]

    def escribir(self, datos):
        n = self.c.c_uint32(0)
        if not self.k.WriteFile(self.fuera, datos, len(datos), self.c.byref(n), None):
            os._exit(0)


class _LineaPosix:
    def __init__(self, _ficha, _padre):
        self.fuera = os.dup(1)                              # (lo que imprima una librería no va a la tubería)
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)


    def dormir(self, s):
        import select
        select.select([0], [], [], 5.0 if s is None else max(0.0, s))
        return True

    def leer(self):
        import select
        if not select.select([0], [], [], 0)[0]:
            return b''
        datos = os.read(0, 65536)
        if not datos:                                       # la app ha cerrado la tubería (o ya no está)
            os._exit(0)
        return datos

    def escribir(self, datos):
        try:
            os.write(self.fuera, datos)
        except OSError:
            os._exit(0)


# ------------------------------------------------------------------------------------------------------- en el hijo: dibujar
class _NoLlega(RuntimeError):
    pass


class _Falso:
    """Un motor sin tarjeta gráfica, para las pruebas."""
    ctx = sup = None

    def __init__(self, prueba, w, h):
        if prueba == 'rota':
            raise RuntimeError('shader de prueba que no compila')
        self.prueba, self.n, self.fotos = prueba, 0, 0
        self.medir(w, h)

    def medir(self, w, h):
        self.tam = (w, h)

    def foto(self, _im):
        self.fotos += 1

    def cuadro(self, e):
        from PySide6.QtGui import QColor, QImage
        self.n += 1
        if self.n > 5 and self.prueba == 'muere':
            os._exit(7)
        if self.n > 5 and self.prueba == 'colgada':
            time.sleep(3600)
        im = QImage(*self.tam, QImage.Format.Format_RGB32)
        im.fill(QColor(40 * MODOS.index(e['modo']), min(255, self.n % 256), 200 if self.fotos else 0))
        return im

    def cerrar(self):
        pass


class _Escena:
    """Una animación en marcha: su motor, su guion y su ritmo."""

    def __init__(self, o, avisar, caliente=None):
        self.id, self.avisar = o['id'], avisar
        self.marco = Marco(o['capacidad'], o['memoria'])
        self.ventana, self.tope, self.adaptar, self.fps = tuple(o['ventana']), tuple(o['tope']), o['adaptar'], 0
        self.nivel, self.nuevas, self.cuadros = 0, 0, 0
        self.reloj, self.antes, self.toca_en = 0.0, time.perf_counter(), 0.0
        self.ultimos, self.cambio, self.lento_desde, self.subio, self.castigo = collections.deque(maxlen=20), 0, None, -1e9, 20.0
        from go_vivo import motor as M
        self.mod = self.motor = None
        self.guion = M.Guion(o['palabras'])
        self.tam = self._medida(1.0)
        if o.get('prueba'):
            self.motor = _Falso(o['prueba'], *self.tam)
        else:
            _clave, self.mod, self.motor = caliente or _calentar(o['clave'], self.tam)
            self.motor.medir(*self.tam)
            if hasattr(self.mod, 'reiniciar'):
                self.motor.ctx.makeCurrent(self.motor.sup)
                self.mod.reiniciar()
        avisar(a='listo', id=self.id)

    def _medida(self, escala):
        """El tamaño del dibujo: el del hueco hasta el tope, con el formato que admiten las animaciones."""
        w, h = self.ventana
        f = max(ANCHO_MIN, min(ANCHO_MAX, 1080.0 * w / h)) / 1080.0
        alto = max(w / f, h) if w / h > f else h
        alto = min(alto, self.tope[1], self.tope[0] / f)
        alto = max(min(MINIMO[1], self.tope[1]), alto * escala)
        return int(round(alto * f)) & ~1, int(round(alto)) & ~1

    def pedir(self, orden, d):
        g = self.guion
        if orden not in ('raton', 'encima', 'avance') or self.fps == 'uno':
            self.nuevas += 1
            self.toca_en = 0.0
        if orden in ('empezar', 'paso', 'avance', 'terminar'):
            if orden == 'empezar':
                g.hay_foto = False                          # (la del video de este GO llegará ahora)
            getattr(g, orden)(*d)
        elif orden == 'reposo':
            g.reposo()
            if hasattr(self.mod, 'reiniciar'):
                self.motor.ctx.makeCurrent(self.motor.sup)
                self.mod.reiniciar()
        elif orden == 'palabras':
            g.palabras = list(d[0]) or g.palabras
        elif orden in ('encima', 'raton'):
            setattr(g, orden, tuple(d[0]) if isinstance(d[0], list) else d[0])      # (v6.15: por la tubería, una pareja llega como lista: rompía Metal y Enjambre)

    def foto(self, im):
        self.motor.foto(im)
        self.guion.hay_foto = True
        self.nuevas += 1

    def marcha(self, fps):
        if self.fps == 0:
            self.antes = time.perf_counter()                # (el reloj de la animación se para con ella: al volver sigue donde estaba)
        self.fps, self.toca_en = fps, 0.0

    def falta(self):
        """Segundos hasta el próximo cuadro; None = ninguno hasta que cambie algo."""
        if self.fps == 0 or (self.fps == 'uno' and self.cuadros and not self.nuevas):
            return None
        return max(0.0, self.toca_en - time.perf_counter())

    def dibujar(self):
        fps, t0 = self.fps, time.perf_counter()
        self.nuevas = 0
        if fps == 'uno':                                    # un cuadro quieto por estado: el guion avanza lo que habría tardado en asentarse
            for _ in range(24):
                self.reloj += 0.05
                e = self.guion.estado(self.reloj)
        else:
            self.reloj += min(0.1, t0 - self.antes)
            e = self.guion.estado(self.reloj)
        self.antes = t0
        medida = self._medida(NIVELES[self.nivel][1])
        if medida != self.tam:
            self.motor.medir(*medida)
            self.tam = medida
        im = self.motor.cuadro(e)
        ms = (time.perf_counter() - t0) * 1000.0
        w, h = self.ventana                                 # ya al tamaño de la ventana: ella solo copia
        k = min(1.0, math.sqrt(min(MAXIMO_PX, self.marco.capacidad // 4) / (w * h)))
        w, h = max(2, int(w * k)), max(2, int(h * k))
        i = self.marco.libre()
        encajar(im, self.marco.imagen(i, w, h))
        self.cuadros += 1
        self.marco.publicar(i, w, h, MODOS.index(e['modo']), e['k'], e['pct'], self.nivel, ms * 1000)
        self.avisar(a='c', id=self.id)
        if self.adaptar and fps != 'uno':
            self._ajustar(ms, t0, fps, e['modo'] == 'trabaja')
        # nunca seguido del todo: deja siempre un respiro a la tarjeta y a los demás
        ahora = time.perf_counter()
        self.toca_en = ahora if fps == 'uno' else max(t0 + 1.0 / fps, ahora + max(0.0015, ms * 0.00035))

    def _ajustar(self, ms, t0, fps, trabaja):
        """Baja la calidad si no llega y la sube cuando sobra (nunca en mitad de un GO)."""
        self.ultimos.append(ms)
        self.cambio += 1
        if self.cambio < 26:
            return
        med, ultimo = statistics.median(self.ultimos), self.nivel == len(NIVELES) - 1
        if med > LENTO_MS and not ultimo:
            self.castigo = min(600.0, self.castigo * 2) if t0 < self.subio + 12.0 else self.castigo
            self._nivel(self.nivel + 1)
        elif med < SOBRA_MS and self.nivel > 0 and not trabaja and t0 - self.subio > self.castigo:
            self._nivel(self.nivel - 1)
            self.subio = t0
        # (solo se juzga con la ventana delante y sin GO: con la voz, la IA u otro programa en la tarjeta, ir lento no es suyo)
        elif ultimo and fps >= 30 and not trabaja and med > IMPOSIBLE_MS:
            self.lento_desde = self.lento_desde or t0
            if t0 - self.lento_desde > 3.0:
                raise _NoLlega(f'este equipo no llega a 20 cuadros por segundo ({med:.0f} ms cada uno)')
            return
        self.lento_desde = None

    def _nivel(self, n):
        self.nivel, self.cambio = n, 0
        self.guion.calidad = NIVELES[n][0]
        self.ultimos.clear()

    def cerrar(self):
        if self.motor is not None:
            if self.mod is not None:
                _soltar_gl(self.motor, self.mod)
            self.motor.cerrar()
        self.motor = self.mod = self.guion = None
        self.marco.soltar()


def _calentar(clave, tam=(1280, 720)):
    """(clave, módulo, motor) con un cuadro ya dibujado: varias preparan ahí sus letras."""
    import go_vivo
    from go_vivo import motor as M
    mod = go_vivo.modulo(clave)
    motor = M.Motor(mod, *tam)
    motor.cuadro(M.Guion(('Listo',)).estado(0.0))
    return clave, mod, motor


def _letras_rapidas(argv):
    """(Windows) Qt con FreeType: con DirectWrite, la primera letra carga todas las del equipo (de 1 a 6 s) y aquí solo se usan las nuestras. Las letras variables se pisan
    a sí mismas: sin el relleno «winding» salen con agujeros. (Comparadas las diez, cuadro a cuadro: iguales.)"""
    if not WIN or os.environ.get('QT_QPA_PLATFORM', 'windows') != 'windows':
        return argv
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPainterPath
    original = QPainterPath.addText

    def con_relleno(self, *a):
        original(self, *a)
        self.setFillRule(Qt.FillRule.WindingFill)
    QPainterPath.addText = con_relleno
    return argv + ['-platform', 'windows:fontengine=freetype']


def _soltar_gl(motor, mod):
    """Lo de OpenGL que el módulo guarda en sus variables (programas, búferes, texturas) se suelta con su contexto activo. Si se queda hasta el próximo `iniciar`, Qt lo
    destruye con el contexto ya muerto y tumba el proceso (medido: al elegir «Enjambre» por segunda vez, violación de acceso)."""
    from PySide6 import QtOpenGL as QG
    tipos = (QG.QOpenGLVertexArrayObject, QG.QOpenGLBuffer, QG.QOpenGLTexture, QG.QOpenGLShaderProgram, QG.QOpenGLFramebufferObject)
    try:
        motor.ctx.makeCurrent(motor.sup)
        if hasattr(mod, 'cerrar'):
            mod.cerrar()
    except Exception:
        pass
    vistos = set()

    def suelta(x):
        try:
            x.destroy()
        except Exception:                                   # (los programas y los lienzos no tienen destroy: se van al perder su referencia)
            pass

    def propio(x):
        return str(getattr(x, '__module__', '')).startswith('go_vivo')

    def mira(caja, hondo):
        """caja: un diccionario de variables (de un módulo u objeto)."""
        for k, v in list(caja.items()):
            if isinstance(v, tipos):
                suelta(v)
                caja[k] = None
            elif hondo and id(v) not in vistos:
                vistos.add(id(v))
                if isinstance(v, dict):
                    mira(v, hondo - 1)
                elif isinstance(v, (list, tuple)):
                    for y in v:
                        if isinstance(y, tipos):
                            suelta(y)
                        elif hasattr(y, '__dict__') and propio(type(y)):
                            mira(vars(y), hondo - 1)
                elif isinstance(v, type):
                    if propio(v):
                        for n, y in list(vars(v).items()):
                            if isinstance(y, tipos):
                                suelta(y)
                                setattr(v, n, None)
                elif hasattr(v, '__dict__') and not isinstance(v, type(gc)) and (propio(type(v)) or type(v).__name__ in ('SimpleNamespace', '_local')):
                    mira(vars(v), hondo - 1)
    try:
        for m in [mod] + [x for n, x in list(sys.modules.items()) if n.startswith('go_vivo.') and n != 'go_vivo.motor' and x is not mod]:
            mira(vars(m), 4)
    except Exception:
        pass


def _como_nuevos():
    """Los módulos de las animaciones guardan su estado en variables: la siguiente los estrena, no hereda nada de la anterior."""
    import go_vivo
    for n in [n for n in sys.modules if n.startswith('go_vivo.') and n != 'go_vivo.motor']:
        del sys.modules[n]
        if n[8:] in vars(go_vivo):
            delattr(go_vivo, n[8:])
    gc.collect()


def main(argv=None):
    """El proceso hijo. No vuelve."""
    argv = sys.argv if argv is None else argv
    i = argv.index(ARGUMENTO)
    ficha, padre = argv[i + 1], int(argv[i + 2])
    linea = (_LineaWindows if WIN else _LineaPosix)(ficha, padre)
    sys.stdout = sys.stderr = open(os.devnull, 'w', encoding='utf-8')
    if not getattr(sys, 'frozen', False):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault('QT_LOGGING_RULES', '*.debug=false')

    def avisar(**a):
        linea.escribir(json.dumps(a).encode('utf-8') + b'\n')
    avisar(a='hola', pid=os.getpid())
    if sys.platform == 'darwin':
        os.environ['QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM'] = '1'
        import aviso_mac
        aviso_mac._sin_icono_en_el_dock()                   # (v6.15: antes que Qt; si no, macOS lo contaba como OTRA CineCaptions y dejaba un segundo icono en el Dock)
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication(_letras_rapidas(argv[:1]))
    if sys.platform == 'darwin':
        aviso_mac._sin_icono_en_el_dock()
    escena, resto, ocioso, paciencia, caliente = None, b'', time.perf_counter(), OCIOSO_S, None

    def soltar():
        nonlocal escena, ocioso, paciencia, caliente
        vieja, escena, ocioso, paciencia = escena, None, time.perf_counter(), OCIOSO_S
        if vieja is not None:
            vieja.cerrar()
        elif caliente is not None:                          # (se eligió otra antes de usar esta)
            _soltar_gl(caliente[2], caliente[1])
            caliente[2].cerrar()
        if vieja is not None or caliente is not None:
            caliente = None
            del vieja
            _como_nuevos()

    def roto(ident, ex):
        motivo = str(ex)[:300] if isinstance(ex, _NoLlega) else f'{type(ex).__name__}: {str(ex)[:300]}'
        avisar(a='fallo', id=ident, motivo=motivo, sin_grafica=type(ex).__name__ == 'SinGrafica' and 'OpenGL' in str(ex))
        try:
            soltar()
        except Exception:
            os._exit(5)
    while True:
        falta = escena.falta() if escena is not None else max(0.0, ocioso + paciencia - time.perf_counter())
        if falta is None or falta > 0:
            linea.dormir(falta)
        app.processEvents()
        partes = (resto + linea.leer()).split(b'\n')
        resto = partes.pop()
        ordenes = [json.loads(x) for x in partes if x]
        soltadas = {o['id'] for o in ordenes if o['o'] == 'soltar'}
        for o in ordenes:
            que = o['o']
            if que == 'adios':
                os._exit(0)                                 # (el sistema recoge la tarjeta gráfica: cerrar el programa no espera por esto)
            try:
                if que == 'calentar':
                    paciencia = CALIENTE_S
                    try:
                        caliente = _calentar(o['clave'])
                    except Exception:                       # (ya lo dirá al crearla)
                        _como_nuevos()
                elif que == 'crear':
                    if escena is not None or caliente is None or caliente[0] != o['clave'] or o.get('prueba'):
                        soltar()
                    if o['id'] not in soltadas:             # (el ratón ya pasó de largo: ni se empieza)
                        escena, caliente = _Escena(o, avisar, caliente), None
                elif que == 'soltar':
                    if escena is not None and escena.id == o['id']:
                        soltar()
                elif que == 'foto':
                    im = _foto(o)
                    avisar(a='foto', memoria=o['memoria'])
                    if escena is not None and escena.id == o['id'] and im is not None:
                        escena.foto(im)
                elif escena is not None and escena.id == o['id']:
                    if que == 'pedir':
                        escena.pedir(o['n'], o['d'])
                    elif que == 'medir':
                        escena.ventana = tuple(o['v'])
                        escena.nuevas += 1
                    elif que == 'marcha':
                        escena.marcha(o['v'])
            except Exception as ex:
                roto(o['id'], ex)
        if escena is None:
            if not ordenes and time.perf_counter() - ocioso > paciencia:
                os._exit(0)
            continue
        if escena.falta() == 0.0:
            try:
                escena.dibujar()
            except Exception as ex:
                roto(escena.id, ex)


def _foto(o):
    """El fotograma del usuario, copiado de la memoria compartida."""
    from PySide6.QtGui import QImage
    try:
        m = SharedMemory(name=o['memoria'], track=False)
    except OSError:
        return None
    vista = m.buf[:o['w'] * o['h'] * 4]
    im = QImage(vista, o['w'], o['h'], o['w'] * 4, QImage.Format.Format_ARGB32 if o['alfa'] else QImage.Format.Format_RGB32).copy()
    vista.release()
    m.close()
    return im


if __name__ == '__main__':
    main()
