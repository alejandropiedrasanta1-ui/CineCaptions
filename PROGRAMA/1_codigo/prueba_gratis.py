# CineCaptions · By Cinema Productions
# 1_codigo/prueba_gratis.py — los 3 días de prueba: empezarlos, cuánto queda y que no se puedan reiniciar.
"""
prueba_gratis.py  (v6.13)
-------------------------
Pedido (2026-12-24): «necesito que des 3 días de prueba y luego le pidas la licencia o que lo compren».

    disponible()    esta computadora aún no la ha usado (ni ha tenido una licencia)
    empezar()       arranca los DIAS días, con el programa completo. True si quedó guardada
    vigente()       ¿se puede trabajar ahora con la prueba?
    estado()        {'usada', 'vigente', 'quedan_s', 'reloj'}

licencia.vigente() cuenta también la prueba: todo lo que pregunta «¿hay licencia?» (abrir, GO, el motor) la respeta sin saber que existe.

Se guarda firmada con el ID de ESTA computadora (como licencia.dat) en DOS sitios: ~/DaVinciSubtitles/licencia/prueba.dat y uno que no se va al borrar esa
carpeta ni al reinstalar (Windows: HKCU\\Software\\CineCaptions; Mac: ~/Library/Preferences). Manda el comienzo más ANTIGUO y la copia que falte se repone. Se
anota la hora más nueva vista: atrasar el reloj no da más días. Límite conocido, el mismo de licencia.dat: la firma está dentro del programa (repositorio
público); la cura de fondo sería que la tienda apuntara el equipo.
"""
import hashlib
import hmac
import json
import os
import sys
import time
from pathlib import Path

DIAS = 3
_CLAVE_REG = r'Software\CineCaptions'
_VALOR_REG = 'estado'
_VISTO_CADA_S = 600          # cada cuánto se vuelve a anotar la hora (vigente() se pregunta mucho)
_CACHE = {'t': 0.0, 'datos': None, 'leido': False}


# ---------------------------------------------------------------- las dos copias
def _archivo():
    import licencia
    return licencia._carpeta() / 'prueba.dat'


def _archivo_mac():
    return Path.home() / 'Library' / 'Preferences' / 'shop.cinecaptions.estado'


def _leer_archivo(ruta):
    try:
        return ruta.read_text(encoding='utf-8') if ruta.exists() else ''
    except OSError:
        return ''


def _leer_copias():
    """[texto de cada copia] ('' = no está)."""
    textos = [_leer_archivo(_archivo())]
    if sys.platform.startswith('win'):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CLAVE_REG) as k:
                textos.append(str(winreg.QueryValueEx(k, _VALOR_REG)[0]))
        except OSError:
            textos.append('')
    elif sys.platform == 'darwin':
        textos.append(_leer_archivo(_archivo_mac()))
    return textos


def _escribir_copias(contenido):
    """Escribe las dos. True si al menos una quedó."""
    import archivos_seguros
    bien = False
    for ruta in [_archivo()] + ([_archivo_mac()] if sys.platform == 'darwin' else []):
        try:
            archivos_seguros.escribir_json(ruta, contenido, ensure_ascii=True)
            bien = True
        except Exception:
            pass
    if sys.platform.startswith('win'):
        try:
            import winreg
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _CLAVE_REG) as k:
                winreg.SetValueEx(k, _VALOR_REG, 0, winreg.REG_SZ, json.dumps(contenido, sort_keys=True))
            bien = True
        except OSError:
            pass
    return bien


# ---------------------------------------------------------------- lo guardado
def _firma(datos):
    import licencia
    clave = hashlib.sha256(b'prueba|' + licencia._SAL + licencia.id_equipo().encode('utf-8')).digest()
    return hmac.new(clave, json.dumps(datos, sort_keys=True).encode('utf-8'), 'sha256').hexdigest()


def _valido(texto):
    try:
        c = json.loads(texto)
        datos = c['datos']
        if hmac.compare_digest(str(c['firma']), _firma(datos)) and float(datos['inicio']) > 0:
            return {'inicio': float(datos['inicio']), 'visto': float(datos.get('visto') or datos['inicio'])}
    except Exception:
        pass
    return None


def _datos():
    """{'inicio', 'visto'} | None si nunca se empezó | False si hay copias pero ninguna vale (editadas o de otra computadora)."""
    textos = _leer_copias()
    buenos = [d for d in map(_valido, textos) if d]
    if not buenos:
        return False if any(t.strip() for t in textos) else None
    datos = {'inicio': min(d['inicio'] for d in buenos), 'visto': max(d['visto'] for d in buenos)}
    datos['_faltan'] = len(buenos) < len(textos) or any(d['inicio'] != datos['inicio'] for d in buenos)
    return datos


def _guardar(inicio, visto):
    datos = {'inicio': float(inicio), 'visto': float(visto)}
    _CACHE.update(leido=False)
    return _escribir_copias({'datos': datos, 'firma': _firma(datos)})


# ---------------------------------------------------------------- lo que se pregunta
def estado(ahora=None):
    """{'usada': ya se empezó, 'vigente', 'quedan_s', 'reloj': la fecha del equipo va por detrás de lo último que se vio}."""
    ahora = time.time() if ahora is None else float(ahora)
    if not _CACHE['leido'] or abs(ahora - _CACHE['t']) > 5:
        _CACHE.update(t=ahora, datos=_datos(), leido=True)
    d = _CACHE['datos']
    if d is None:
        return {'usada': False, 'vigente': False, 'quedan_s': 0.0, 'reloj': False}
    if d is False:
        return {'usada': True, 'vigente': False, 'quedan_s': 0.0, 'reloj': False}
    # v6.14: el reloj está antes de lo último que se vio (o de cuando empezó). Se comparaba solo con el inicio: atrasándolo a una hora intermedia, los días
    # no bajaban nunca. No se pierde nada: al volver a la fecha buena, la prueba sigue donde estaba. Una hora de margen (cambio de horario)
    if ahora + 3600 < max(d['inicio'], d['visto']):
        return {'usada': True, 'vigente': False, 'quedan_s': 0.0, 'reloj': True}
    visto = max(ahora, d['visto'])                            # atrasar el reloj no devuelve días
    quedan = max(0.0, DIAS * 86400 - (visto - d['inicio']))
    if d['_faltan'] or visto - d['visto'] > _VISTO_CADA_S:
        _guardar(d['inicio'], visto)
    return {'usada': True, 'vigente': quedan > 0, 'quedan_s': quedan, 'reloj': False}


def vigente():
    try:
        return estado()['vigente']
    except Exception:
        return False


def disponible():
    """¿Se puede ofrecer? Una vez por computadora, y no a quien ya tiene (o tuvo) una clave guardada aquí."""
    try:
        import licencia
        return not estado()['usada'] and licencia.local() is None
    except Exception:
        return False


def empezar():
    """Arranca la prueba. True si quedó guardada y vigente (sin poder guardarla en ningún sitio no se da: al reabrir empezaría de cero)."""
    if not disponible():
        return vigente()
    ahora = time.time()
    return bool(_guardar(ahora, ahora)) and vigente()


# ---------------------------------------------------------------- textos
def cuanto_queda(segundos=None):
    """«3 días», «1 día», «5 horas», «menos de 1 hora»."""
    from i18n import tr
    s = estado()['quedan_s'] if segundos is None else float(segundos)
    if s > 86400:
        return tr('{n} días', n=int(-(-s // 86400)))
    horas = int(-(-s // 3600))
    return tr('menos de 1 hora') if s < 3600 else tr('1 día') if horas >= 24 else tr('1 hora') if horas == 1 else tr('{n} horas', n=horas)


def texto_quedan():
    from i18n import tr
    return tr('Te quedan {t} de prueba.', t=cuanto_queda())


def texto_terminada():
    from i18n import tr
    if estado()['reloj']:
        return tr('La fecha de esta computadora no es correcta: corrígela para seguir con tu prueba, o activa tu licencia.')
    return tr('Tu prueba gratis de {n} días terminó. Activa tu licencia o compra una para seguir usando CineCaptions.', n=DIAS)
