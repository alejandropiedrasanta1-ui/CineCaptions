# CineCaptions · By Cinema Productions
# 1_codigo/pack_compartir.py — v6.13 (plan P4 y P5): duplicar un estilo del usuario y pasarlo a otro equipo en un solo archivo «.ccestilo».
"""
    datos_para_copiar(nombre) -> {'nombre', 'temas', 'ajustes', 'base', 'reparto'} o None    lo que hace falta para abrir «Crea tu estilo» ya relleno
    duplicar(nombre, nuevo=None) -> nombre                                        copia tal cual (un pack importado: con sus .drb)
    exportar(nombre, destino) -> Path                                             el .ccestilo (un zip con la carpeta del pack y su ficha)
    importar(ruta) -> (nombre, avisos)                                            lo revisa entero ANTES de tocar la carpeta de estilos

El .ccestilo viene de otra persona: no se confía en él. Solo se sacan archivos de las extensiones de un pack, a una carpeta aparte, con topes de
cantidad y de tamaño; ninguna ruta puede salir de la carpeta (ni las del zip ni las que diga su pack.json) y el estilo tiene que poder leerse. Los
errores llegan como ValueError con el texto para el usuario. Las tipografías no viajan dentro (son de su autor): si faltan, la tarjeta ya lo avisa.
"""
import json
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import archivos_seguros
import plantillas
from i18n import tr

EXTENSION = '.ccestilo'
FICHA = 'ccestilo.json'
TIPO = 'estilo-cinecaptions'
FORMATO = 1                                       # el de este programa: un archivo con uno mayor es de una versión más nueva
CARPETA = 'estilo'
VALIDAS = {'.json', '.drb', '.drt', '.setting', '.jpg', '.jpeg', '.png', '.webp'}
MAX_ARCHIVOS = 200
MAX_BYTES = 400 * 1024 * 1024
_VERSION_FINAL = re.compile(r'\s*\((?:%s)(?:\s+\d+)?\)$' % '|'.join(('copia', 'copy')))


def _ocupados():
    nombres = {p.nombre.casefold() for p in plantillas.listar_packs()}
    raiz = plantillas.carpeta_de_packs()
    if raiz.is_dir():
        nombres |= {c.name.casefold() for c in raiz.iterdir() if c.is_dir()}
    nombres |= {str(v).casefold() for par in plantillas.FABRICA.items() for v in par}
    return nombres


def nombre_libre(nombre, copia=False):
    """El nombre si no lo usa nadie; si no, «X (copia)», «X (copia 2)»… (o «X 2» al importar)."""
    nombre = plantillas.nombre_seguro(nombre)
    ocupados = _ocupados()
    if not copia and nombre.casefold() not in ocupados:
        return nombre
    base = _VERSION_FINAL.sub('', nombre) if copia else nombre
    for n in range(1, 1000):
        cola = (f" ({tr('copia')})" if n == 1 else f" ({tr('copia')} {n})") if copia else f' {n + 1}'
        otro = base[:60 - len(cola)].rstrip() + cola
        if otro.casefold() not in ocupados:
            return otro
    raise ValueError(tr('Ya hay demasiados estilos con ese nombre.'))


def _carpeta_del_usuario(nombre):
    pack = plantillas.buscar_pack(nombre)
    if pack is None or pack.incorporado:
        raise ValueError(tr('Ese estilo es del programa: solo se pueden copiar o exportar los tuyos.'))
    return pack, Path(pack.carpeta)


def _datos(carpeta):
    try:
        d = json.loads((Path(carpeta) / 'pack.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def datos_para_copiar(nombre):
    """Lo de un estilo hecho en «Crea tu estilo», para abrir esa página ya rellena. None si no salió de ahí (un pack importado, un tema entero)."""
    import mezcla_planificador as MP
    _pack, carpeta = _carpeta_del_usuario(nombre)
    d = _datos(carpeta)
    looks = d.get('looks') if d.get('guion') == 'mezcla' else None
    if not isinstance(looks, list) or not looks or not all(MP.principal_crea(str(i)) for i in looks):
        return None
    ajustes = d.get('ajustes') if isinstance(d.get('ajustes'), dict) else {}
    base = d.get('base_texto') if MP.base_crea(d.get('base_texto')) else None
    return {'nombre': nombre_libre(nombre, copia=True), 'temas': [str(i) for i in looks], 'ajustes': ajustes, 'base': base, 'reparto': d.get('reparto') or ''}


def _renombrar(carpeta, nombre):
    """El nombre de dentro de los .json = el de la carpeta (buscar_pack mira los dos)."""
    for f in ('pack.json', 'estilos.json'):
        ruta = Path(carpeta) / f
        if ruta.is_file():
            d = json.loads(ruta.read_text(encoding='utf-8'))
            d['nombre'] = nombre
            archivos_seguros.escribir_json(ruta, d, indent=2)


def _poner(provisional, nombre):
    """La carpeta ya lista toma su sitio de una vez (nunca se ve un estilo a medias)."""
    raiz = plantillas.carpeta_de_packs()
    raiz.mkdir(parents=True, exist_ok=True)
    os.replace(provisional, raiz / plantillas.nombre_seguro(nombre))
    plantillas.invalidar_packs()


def _provisional():
    raiz = plantillas.carpeta_de_packs()
    raiz.parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix='estilo_nuevo_', dir=raiz.parent))        # (al lado: el mismo disco, y fuera de la lista de estilos)


def duplicar(nombre, nuevo=None):
    _pack, carpeta = _carpeta_del_usuario(nombre)
    nuevo = nombre_libre(nuevo) if nuevo else nombre_libre(nombre, copia=True)
    prov = _provisional()
    try:
        destino = prov / 'estilo'
        shutil.copytree(carpeta, destino)
        _renombrar(destino, nuevo)
        _poner(destino, nuevo)
    finally:
        shutil.rmtree(prov, ignore_errors=True)
    texto = plantillas.leer_descripciones().get(nombre, '')
    if texto:
        plantillas.guardar_descripcion(nuevo, texto)
    return nuevo


def exportar(nombre, destino):
    pack, carpeta = _carpeta_del_usuario(nombre)
    destino = Path(destino)
    if destino.suffix.lower() != EXTENSION:
        destino = destino.with_name(destino.name + EXTENSION)
    import version
    ficha = {'tipo': TIPO, 'formato': FORMATO, 'programa': str(version.APP_VERSION), 'nombre': pack.nombre, 'descripcion': plantillas.leer_descripciones().get(nombre, '')}
    archivos = [f for f in sorted(carpeta.rglob('*')) if f.is_file() and f.suffix.lower() in VALIDAS]
    if not archivos:
        raise ValueError(tr('Ese estilo no tiene archivos que exportar.'))
    parcial = destino.with_name(destino.name + '.parcial')
    try:
        with zipfile.ZipFile(parcial, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            z.writestr(FICHA, json.dumps(ficha, ensure_ascii=False, indent=2))
            for f in archivos:
                z.write(f, f'{CARPETA}/{f.relative_to(carpeta).as_posix()}')
        os.replace(parcial, destino)
    finally:
        parcial.unlink(missing_ok=True)
    return destino


def _ruta_limpia(texto):
    """La ruta de dentro del zip (o de un pack.json) si se queda en su carpeta; None si es absoluta, de otra unidad, de red o sube con «..»."""
    t = str(texto or '').replace('\\', '/')
    p = PurePosixPath(t)
    if not t or t.startswith('/') or ':' in t or '\0' in t or any(parte in ('..', '') for parte in p.parts):
        return None
    if any(re.search(r'[<>"|?*\x00-\x1f]', parte) or parte.rstrip('. ') != parte
           or re.fullmatch(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?', parte) for parte in p.parts):       # (nombres que Windows no admite)
        return None
    return p


def _sacar(z, destino):
    malo = ValueError(tr('Ese archivo no es un estilo de CineCaptions o está dañado.'))
    dentro = [i for i in z.infolist() if not i.is_dir() and i.filename.startswith(CARPETA + '/')]
    if not dentro or len(dentro) > MAX_ARCHIVOS or sum(i.file_size for i in dentro) > MAX_BYTES:
        raise malo
    total = 0
    for i in dentro:
        rel = _ruta_limpia(i.filename[len(CARPETA) + 1:])
        if rel is None:
            raise malo
        if rel.suffix.lower() not in VALIDAS:
            continue
        ruta = destino.joinpath(*rel.parts)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with z.open(i) as de, open(ruta, 'wb') as a:
            while True:
                trozo = de.read(1 << 20)
                if not trozo:
                    break
                total += len(trozo)                    # (lo que sale de verdad, no lo que dice la cabecera)
                if total > MAX_BYTES:
                    raise malo
                a.write(trozo)


def _revisar_json(carpeta):
    """Las rutas que nombra el pack se quedan en su carpeta, y lo que usa existe en este programa."""
    import mezcla_planificador as MP
    nuevo = tr('Ese estilo usa algo que esta versión no tiene: actualiza CineCaptions y vuelve a importarlo.')
    hay = False
    for nombre in ('pack.json', 'estilos.json'):
        ruta = carpeta / nombre
        if not ruta.is_file():
            continue
        d = json.loads(ruta.read_text(encoding='utf-8'))
        if not isinstance(d, dict) or not isinstance(d.get('formatos', {}), dict):
            raise ValueError(tr('Ese archivo no es un estilo de CineCaptions o está dañado.'))
        hay = True
        for bloque in d.get('formatos', {}).values():
            for clave in ('drb', 'drt') if isinstance(bloque, dict) else ():
                if clave in bloque and (_ruta_limpia(bloque[clave]) is None or not (carpeta / str(bloque[clave])).is_file()):
                    raise ValueError(tr('Ese archivo no es un estilo de CineCaptions o está dañado.'))
        if d.get('base') and not d.get('guion') and d['base'] not in plantillas.FABRICA:
            raise ValueError(nuevo)
        if d.get('guion') == 'mezcla' and not all(MP.es_tema_entero(str(i)) or MP.principal_crea(str(i)) for i in (d.get('looks') or ['?'])):
            raise ValueError(nuevo)
    if not hay:
        raise ValueError(tr('Ese archivo no es un estilo de CineCaptions o está dañado.'))


def importar(ruta):
    malo = tr('Ese archivo no es un estilo de CineCaptions o está dañado.')
    prov = _provisional()
    try:
        destino = prov / 'estilo'
        try:
            with zipfile.ZipFile(ruta) as z:
                if z.getinfo(FICHA).file_size > 1 << 20:
                    raise ValueError(malo)
                ficha = json.loads(z.read(FICHA).decode('utf-8'))
                if not isinstance(ficha, dict) or ficha.get('tipo') != TIPO:
                    raise ValueError(malo)
                if not isinstance(ficha.get('formato'), int):
                    raise ValueError(malo)
                if ficha['formato'] > FORMATO:
                    raise ValueError(tr('Ese estilo usa algo que esta versión no tiene: actualiza CineCaptions y vuelve a importarlo.'))
                _sacar(z, destino)
            _revisar_json(destino)
        except (zipfile.BadZipFile, KeyError, TypeError, AttributeError, UnicodeError, json.JSONDecodeError, NotImplementedError, RuntimeError, EOFError, OSError) as e:
            raise ValueError(malo) from e
        nombre = nombre_libre(str(ficha.get('nombre') or Path(ruta).stem))
        _renombrar(destino, nombre)
        pack = plantillas.cargar(destino)
        if pack is None or not pack.formatos:
            raise ValueError(malo)
        avisos = list(pack.problemas or [])
        _poner(destino, nombre)
    finally:
        shutil.rmtree(prov, ignore_errors=True)
    texto = str(ficha.get('descripcion') or '').strip()
    if texto:
        plantillas.guardar_descripcion(nombre, texto)
    return nombre, avisos
