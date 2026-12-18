# CineCaptions · By Cinema Productions
# 3_compilar/sincronizar_version.py — pone la versión de version.py en todos los sitios que la repiten (scripts de Resolve, Puente) y avisa si algo no cuadra.
"""
sincronizar_version.py
----------------------
Una sola fuente de la versión: 1_codigo/version.py (APP_VERSION). Los scripts de Resolve (2_recursos/resolve_scripts) llevan su propia línea
«VERSION = "x.y.z (nombre)»» y el Puente lleva «PAQUETE = "x.y.z"»; el programa compara esos números con APP_VERSION al colocar y, si no coinciden,
avisa de «otra versión instalada». Hasta ahora había que cambiarlos a mano al subir la versión y se olvidaban (APP_VERSION 5.3.1 con scripts 5.3.0).

    python sincronizar_version.py            reescribe lo que no cuadre y dice qué cambió
    python sincronizar_version.py --comprobar   solo comprueba (sale con 1 si algo no cuadra)
    python sincronizar_version.py --subir       antes sube el último número de APP_VERSION (5.3.1 -> 5.3.2) y luego sincroniza

Solo toca las líneas que empiezan por un número de versión del programa seguido de « (»: «5.3.0 (subtitulos)». Las versiones propias de un script
(«1.0.37» del Puente, «1.1», una fecha) no se tocan.
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VERSION_PY = RAIZ / '1_codigo' / 'version.py'
SCRIPTS = RAIZ / '2_recursos' / 'resolve_scripts'

# v5.20: versiones de DOS números (5.20, 5.21…) o de tres (las viejas 5.5.x): las dos formas valen
PATRON_VERSION = re.compile(r'''(?m)^(?P<antes>\s*(?:local\s+)?VERSION\s*=\s*["'])(?P<num>\d+\.\d+(?:\.\d+)?)(?P<despues>\s\([^"']*\)["'])''')
PATRON_PAQUETE = re.compile(r'''(?m)^(?P<antes>\s*(?:local\s+)?PAQUETE\s*=\s*["'])(?P<num>\d+\.\d+(?:\.\d+)?)(?P<despues>["'])''')
PATRON_APP = re.compile(r"""(?m)^(APP_VERSION\s*=\s*')(\d+(?:\.\d+){1,2})(')""")


def leer_version():
    m = PATRON_APP.search(VERSION_PY.read_text(encoding='utf-8'))
    if not m:
        raise SystemExit('No encontré APP_VERSION en 1_codigo/version.py')
    return m.group(2)


def subir():
    """5.20 -> 5.21 (o 5.3.1 -> 5.3.2): sube el ÚLTIMO número (escribe version.py). Devuelve la nueva."""
    texto = VERSION_PY.read_text(encoding='utf-8', newline='')
    m = PATRON_APP.search(texto)
    if not m:
        raise SystemExit('No encontré APP_VERSION en 1_codigo/version.py')
    partes = m.group(2).split('.')
    # v6.03: conservando los ceros («6.02» -> «6.03»; antes salía «6.3», que parece un salto de versión)
    nueva = '.'.join(partes[:-1] + [str(int(partes[-1]) + 1).zfill(len(partes[-1]))])
    texto = texto[:m.start()] + f"{m.group(1)}{nueva}{m.group(3)}" + texto[m.end():]
    VERSION_PY.write_text(texto, encoding='utf-8', newline='')
    return nueva


def sincronizar(version, solo_comprobar=False):
    """Devuelve la lista de (archivo, antes, despues) que no cuadraban (y los reescribe si no es solo comprobar)."""
    cambios = []
    for ruta in sorted(SCRIPTS.glob('*')):
        if ruta.suffix.lower() not in ('.py', '.lua'):
            continue
        crudo = ruta.read_bytes()
        try:
            texto = crudo.decode('utf-8')
        except UnicodeDecodeError:
            continue
        nuevo = texto
        for patron in (PATRON_VERSION, PATRON_PAQUETE):
            def cambiar(m, _ruta=ruta):
                if m.group('num') != version:
                    cambios.append((_ruta.name, m.group('num'), version))
                return f"{m.group('antes')}{version}{m.group('despues')}"
            nuevo = patron.sub(cambiar, nuevo)
        if nuevo != texto and not solo_comprobar:
            ruta.write_bytes(nuevo.encode('utf-8'))          # bytes: respeta los saltos de línea del archivo
    return cambios


SALUD_PY = RAIZ / '1_codigo' / 'salud.py'
REQUISITOS = RAIZ / '3_compilar' / 'requirements.txt'
# módulo que importa salud.py -> nombre del paquete en requirements.txt (los demás se llaman igual)
_PAQUETE_DE = {'pyside6': 'pyside6-essentials', 'pil': 'pillow', 'spellchecker': 'pyspellchecker'}
PATRON_SALUD = re.compile(r"""(?m)^(?P<antes>\s*\(\s*'(?P<mod>[\w.]+)'\s*,\s*'[^']*'\s*,\s*')(?P<num>[^']+)(?P<despues>')""")


def sincronizar_salud(solo_comprobar=False):
    """v6.10: las versiones fijadas de salud.LIBRERIAS (el chequeo de cada arranque) salen de 3_compilar/requirements.txt. La 6.09 subió
    PyAV a 19.1.0 y salud siguió esperando 19.0.2: cada arranque avisaba «PyAV con problemas» con PyAV bien."""
    fijadas = {}
    for linea in REQUISITOS.read_text(encoding='utf-8').splitlines():
        linea = linea.split('#', 1)[0].split(';', 1)[0].strip()
        if '==' in linea:
            n, _, v = linea.partition('==')
            fijadas[n.strip().lower().replace('_', '-')] = v.strip()
    texto = SALUD_PY.read_bytes().decode('utf-8')
    inicio = texto.find('LIBRERIAS = (')
    fin = texto.find('\n)', inicio)
    if inicio < 0 or fin < 0:
        raise SystemExit('No encontré LIBRERIAS = (...) en 1_codigo/salud.py')
    cambios = []

    def cambiar(m):
        paquete = _PAQUETE_DE.get(m.group('mod').lower(), m.group('mod').lower())
        nueva = fijadas.get(paquete)
        if nueva is None:
            cambios.append(('salud.py', f"{m.group('mod')} {m.group('num')}", 'NO ESTÁ en requirements.txt'))
            return m.group(0)
        if nueva != m.group('num'):
            cambios.append(('salud.py', f"{m.group('mod')} {m.group('num')}", nueva))
        return f"{m.group('antes')}{nueva}{m.group('despues')}"
    bloque = PATRON_SALUD.sub(cambiar, texto[inicio:fin])
    if not solo_comprobar and bloque != texto[inicio:fin]:
        SALUD_PY.write_bytes((texto[:inicio] + bloque + texto[fin:]).encode('utf-8'))   # bytes: respeta los CRLF
    return cambios


PLANTILLAS_PY = RAIZ / '1_codigo' / 'plantillas.py'
PACKS = RAIZ / '2_recursos' / 'plantillas_incluidas'
REVISIONES_JSON = RAIZ / '3_compilar' / 'revisiones_packs.json'
_UUID = re.compile(rb'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')


def _revision_bin():
    """plantillas.REVISION_BIN sin importar plantillas (lee el diccionario del archivo)."""
    import ast
    for nodo in ast.parse(PLANTILLAS_PY.read_text(encoding='utf-8')).body:
        if isinstance(nodo, ast.Assign) and any(getattr(t, 'id', None) == 'REVISION_BIN' for t in nodo.targets):
            return ast.literal_eval(nodo.value)
    raise SystemExit('No encontré REVISION_BIN en 1_codigo/plantillas.py')


def _archivos_de_pack(nombre):
    """Los .drb/.drt del pack incorporado con ese nombre (el de su pack.json; «Base títulos dinámicos» va suelto en la raíz)."""
    import json
    if nombre == 'Base títulos dinámicos':
        return sorted(p for p in PACKS.glob('Base titulos dinamicos *') if p.suffix.lower() in ('.drb', '.drt'))
    for pj in PACKS.glob('*/pack.json'):
        try:
            if json.loads(pj.read_text(encoding='utf-8')).get('nombre') == nombre:
                return sorted(p for p in pj.parent.iterdir() if p.suffix.lower() in ('.drb', '.drt'))
        except (OSError, ValueError):
            pass
    return []


def _huella_pack(archivos):
    """SHA-256 del CONTENIDO de los .drb/.drt (cada entrada del zip, con los identificadores al azar quitados: volver a generar un pack sin
    cambiarlo da otros UUID y la misma huella)."""
    import hashlib
    import zipfile
    h = hashlib.sha256()
    for p in archivos:
        h.update(p.name.encode('utf-8') + b'\0')
        try:
            with zipfile.ZipFile(p) as z:
                for n in sorted(z.namelist()):
                    h.update(n.encode('utf-8') + b'\0' + _UUID.sub(b'U', z.read(n)) + b'\0')
        except zipfile.BadZipFile:
            h.update(_UUID.sub(b'U', p.read_bytes()))
    return h.hexdigest()


def comprobar_revisiones(solo_comprobar=False):
    """v6.10 (mejora 29): si el contenido de un pack incorporado cambió y su plantillas.REVISION_BIN no subió, Resolve reutilizaría el bin viejo
    del proyecto (con los clips de antes): ERROR, sin compilar. Lo anotado vive en 3_compilar/revisiones_packs.json ({pack: {revision, huella}});
    cuando la revisión sube se anota la huella nueva. Devuelve (errores, anotados)."""
    import json
    try:
        previo = json.loads(REVISIONES_JSON.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        previo = {}
    nuevo, errores, anotados = {}, [], []
    for pack, revision in sorted(_revision_bin().items()):
        archivos = _archivos_de_pack(pack)
        if not archivos:
            errores.append((pack, revision, 'no encuentro sus .drb/.drt en 2_recursos/plantillas_incluidas'))
            continue
        huella = _huella_pack(archivos)
        antes = previo.get(pack) or {}
        if antes.get('revision') == revision and antes.get('huella') not in (None, huella):
            errores.append((pack, revision, 'el pack cambió y REVISION_BIN no subió (plantillas.py)'))
            nuevo[pack] = antes
            continue
        nuevo[pack] = {'revision': revision, 'huella': huella}
        if antes != nuevo[pack]:
            anotados.append((pack, antes.get('revision') or '(nuevo)', revision))
    if not solo_comprobar and nuevo != previo:
        REVISIONES_JSON.write_bytes((json.dumps(nuevo, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    return errores, anotados


def main():
    args = sys.argv[1:]
    solo = '--comprobar' in args
    errores, anotados = comprobar_revisiones(solo_comprobar=solo)          # (antes de --subir: con un pack sin revisión no se sube nada)
    for pack, antes, despues in anotados:
        print(f'  revisiones_packs.json: {pack} {antes} -> {despues}' + ('  (sin anotar: --comprobar)' if solo else ''))
    if errores:
        for pack, revision, motivo in errores:
            print(f'  ERROR pack «{pack}» ({revision}): {motivo}')
        print('Sube su número en plantillas.REVISION_BIN (y anota el porqué en el comentario) y vuelve a correr esto.')
        return 1
    if '--subir' in args:
        print(f'Versión subida a {subir()}')
    version = leer_version()
    cambios = sincronizar(version, solo_comprobar=solo) + sincronizar_salud(solo_comprobar=solo)
    if not cambios:
        print(f'Versión {version}: todo cuadra (scripts de Resolve, Puente, librerías de salud.py y revisiones de los packs).')
        return 0
    for nombre, antes, despues in cambios:
        print(f'  {nombre}: {antes} -> {despues}' + ('  (sin cambiar: --comprobar)' if solo else ''))
    print(f'Versión {version}: ' + (f'{len(cambios)} no cuadran.' if solo else f'{len(cambios)} línea(s) puestas al día.'))
    return 1 if solo else 0


if __name__ == '__main__':
    sys.exit(main())
