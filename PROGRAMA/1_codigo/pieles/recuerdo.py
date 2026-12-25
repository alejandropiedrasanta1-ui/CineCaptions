# CineCaptions · By Cinema Productions
# 1_codigo/pieles/recuerdo.py — v6.14: qué piezas caras hizo falta dibujar la última vez, para tenerlas hechas (en otro hilo) antes de que se abra su página.
"""
La primera vez que se abre una página, sus piezas se dibujan todas en el mismo cuadro (40-100 ms: el cambio de página se trababa justo entonces). Aquí se
apunta cada una (función y argumentos) y, al abrir el programa la vez siguiente, momentos.calentar las rehace en su hilo. Es solo una lista de medidas: si
falta, está rota o la ventana mide otra cosa, no pasa nada; se dibujan al momento, como siempre.

    @guarda_imagenes(96)          la función de siempre, con su memoria…
    @anota                        …y, debajo, la nota: solo se entera de lo que no estaba hecho
    def placa(…)

    revivir(apariencia, dpr)      en un hilo: rehace lo apuntado
    guardar(apariencia, dpr)      en un hilo: lo apuntado en esta sesión, al disco (si hay algo nuevo)
"""
import importlib
import time
from functools import wraps
from pathlib import Path

RUTA = Path.home() / 'DaVinciSubtitles' / 'cache_piezas.json'
DESDE_MS, TOPE, SESIONES = 1.0, 320, 8                     # (lo que tarda menos no se apunta; cuántas por apariencia; cuántas sesiones se guarda lo que no se vuelve a pedir)
_NUEVAS, _REVIVIENDO = {}, [False]


def _escribe(v):
    """Un argumento, apto para JSON; ValueError si no se puede."""
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, tuple):
        return {'t': [_escribe(x) for x in v]}
    if callable(v) and '<' not in getattr(v, '__qualname__', '<'):
        return {'f': [v.__module__, v.__qualname__]}
    raise ValueError(type(v).__name__)


def _busca(modulo, nombre):
    if modulo.split('.')[0] not in ('pieles', 'piel_ui', 'escenario_ui', 'escena_lienzo'):
        raise ValueError(modulo)                           # (del archivo solo se aceptan funciones de dibujar)
    x = importlib.import_module(modulo)
    for n in nombre.split('.'):
        x = getattr(x, n)
    return x


def _lee(v):
    if isinstance(v, dict):
        return tuple(_lee(x) for x in v['t']) if 't' in v else _busca(*v['f'])
    return v


def anota(f):
    @wraps(f)
    def con_nota(*a, **k):
        t = time.perf_counter()
        r = f(*a, **k)
        if (time.perf_counter() - t) * 1000.0 > DESDE_MS and not _REVIVIENDO[0] and len(_NUEVAS) < TOPE:
            try:
                import json
                _NUEVAS[json.dumps([f.__module__, f.__qualname__, [_escribe(x) for x in a], [[n, _escribe(x)] for n, x in k.items()]])] = SESIONES
            except (ValueError, TypeError):
                pass
        return r
    return con_nota


def _todas():
    import archivos_seguros
    d = archivos_seguros.leer_json(RUTA, {})
    return d if isinstance(d, dict) else {}


def revivir(apariencia, dpr, pausa=0.008):
    """Lo de la última vez, hecho otra vez. En un hilo que no sea el de la interfaz."""
    import json
    n = 0
    _REVIVIENDO[0] = True
    try:
        for k in list(_todas().get('%s|%g' % (apariencia, round(dpr, 2)), {}))[:TOPE]:
            try:
                modulo, nombre, a, kw = json.loads(k)
                _busca(modulo, nombre)(*[_lee(x) for x in a], **{x: _lee(v) for x, v in kw})
                n += 1
            except Exception:
                continue
            time.sleep(pausa)
    finally:
        _REVIVIENDO[0] = False
    return n


def guardar(apariencia, dpr):
    if not _NUEVAS:
        return
    import archivos_seguros
    todas, clave, nuevas = _todas(), '%s|%g' % (apariencia, round(dpr, 2)), dict(_NUEVAS)
    _NUEVAS.clear()
    antes = {k: v - 1 for k, v in (todas.get(clave) or {}).items() if k not in nuevas and isinstance(v, int) and v > 1}
    todas[clave] = dict(list({**nuevas, **antes}.items())[:TOPE])
    if len(todas) > 12:                                    # (apariencias que ya no se usan)
        todas.pop(next(k for k in todas if k != clave))
    try:
        RUTA.parent.mkdir(parents=True, exist_ok=True)
        archivos_seguros.escribir_json(RUTA, todas)
    except OSError:
        pass
