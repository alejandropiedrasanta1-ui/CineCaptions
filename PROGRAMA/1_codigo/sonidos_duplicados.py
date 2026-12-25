# CineCaptions · By Cinema Productions
# 1_codigo/sonidos_duplicados.py — v6.13 (plan S13): al agregar una carpeta de sonidos, cuáles ya están en la biblioteca (el mismo audio, aunque tenga otro nombre).
"""
    buscar(nuevos, conocidos) -> {ruta repetida: ruta que ya estaba}       por contenido: primero el tamaño y solo si coincide, la huella del archivo
    revisar(carpeta, carpetas_usuario, libreria) -> (cuántos hay, repetidos)
    ocultar(repetidos)                                                     no se enseñan ni se usan (el archivo del usuario NO se toca)
    olvidar(carpeta)                                                       sus repetidos vuelven a contar
    sin_repetidos(rutas) -> rutas

Lo oculto se guarda en ~/DaVinciSubtitles/sfx_duplicados.json con el tamaño y la fecha de cada archivo: si el usuario lo cambia por otro sonido, vuelve a
salir. Y si el que «ya estaba» desaparece, también: nunca se queda sin los dos.
"""
import hashlib
import os
from pathlib import Path

import archivos_seguros

ARCHIVO = Path.home() / 'DaVinciSubtitles' / 'sfx_duplicados.json'
_MEMO = {}


def _firma(ruta):
    try:
        st = os.stat(ruta)
    except OSError:
        return None
    return [st.st_size, st.st_mtime_ns]


def _huella(ruta):
    h = hashlib.sha1()
    try:
        with open(ruta, 'rb') as f:
            for trozo in iter(lambda: f.read(1 << 20), b''):
                h.update(trozo)
    except OSError:
        return None
    return h.hexdigest()


def buscar(nuevos, conocidos):
    """También los repetidos dentro de los propios `nuevos` (el primero se queda)."""
    por_tamano = {}
    for r in conocidos:
        f = _firma(r)
        if f and f[0]:
            por_tamano.setdefault(f[0], []).append(str(r))
    huellas, repetidos = {}, {}

    def huella(r):
        if r not in huellas:
            huellas[r] = _huella(r)
        return huellas[r]
    for r in map(str, nuevos):
        f = _firma(r)
        if not f or not f[0]:
            continue
        iguales = por_tamano.setdefault(f[0], [])
        ya = next((q for q in iguales if os.path.normcase(q) != os.path.normcase(r) and huella(r) and huella(q) == huella(r)), None)
        if ya:
            repetidos[r] = ya
        else:
            iguales.append(r)
    return repetidos


def revisar(carpeta, carpetas_usuario, libreria):
    import sfx_audio
    nuevos = sfx_audio._sonidos_de(Path(carpeta))
    conocidos = []
    try:
        for sub in sorted(Path(libreria).iterdir()):
            conocidos += sfx_audio._sonidos_de(sub)
    except OSError:
        pass
    for otra in carpetas_usuario or []:
        if os.path.normcase(str(otra)) != os.path.normcase(str(carpeta)):
            conocidos += sin_repetidos(sfx_audio._sonidos_de(Path(otra)))
    return len(nuevos), buscar(nuevos, conocidos)


def _leer():
    firma = _firma(ARCHIVO)
    if _MEMO.get('firma', False) != firma:
        datos = archivos_seguros.leer_json(ARCHIVO, {}) if firma else {}
        _MEMO.update(firma=firma, datos=datos if isinstance(datos, dict) else {})
    return _MEMO['datos']


def ocultar(repetidos):
    datos = dict(_leer())
    datos.update({str(r): {'de': str(q), 'firma': _firma(r)} for r, q in (repetidos or {}).items()})
    archivos_seguros.escribir_json(ARCHIVO, datos, indent=1)
    _MEMO.clear()


def olvidar(carpeta):
    raiz = os.path.normcase(str(Path(carpeta)))
    datos = _leer()
    queda = {r: v for r, v in datos.items() if os.path.normcase(str(Path(r).parent)) != raiz}
    if len(queda) != len(datos):
        archivos_seguros.escribir_json(ARCHIVO, queda, indent=1)
        _MEMO.clear()


def sin_repetidos(rutas):
    datos = _leer()
    if not datos:
        return list(rutas)

    def oculto(r):
        v = datos.get(str(r))
        return isinstance(v, dict) and v.get('firma') == _firma(r) and Path(str(v.get('de') or '')).is_file()
    return [r for r in rutas if not oculto(r)]
