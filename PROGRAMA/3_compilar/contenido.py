# CineCaptions · By Cinema Productions
# 3_compilar/contenido.py — v6.14: qué viaja dentro del programa, en un solo sitio para Windows y Mac: los .spec lo leen y aquí se comprueba lo compilado.
"""
Antes cada .spec llevaba su lista de carpetas y los guiones de compilar copiaban solo los .py sueltos: los paquetes nuevos (go_vivo, pieles) se quedaban fuera y
el Mac no llegaba a compilar. Ahora todo sale de mirar las carpetas:

    python contenido.py fuentes <1_codigo> <destino>     copia los .py y los paquetes (toda carpeta con __init__.py) y comprueba que compilan
    python contenido.py comprobar <carpeta interna> <ejecutable> <fuentes> <2_recursos>     lo compilado lleva cada módulo y cada recurso, entero
    python contenido.py revisar        sin compilar nada: lo que falta, lo que sobra y lo que Git no subiría (el Mac se compila en GitHub)

Desde los .spec: `import contenido` y contenido.recursos(RECURSOS) · propios(FUENTES) · sobra(nombre) · imports_de(carpeta).
"""
import ast
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PRINCIPAL = 'CineCaptions (script principal).py'
RAIZ = Path(__file__).resolve().parent.parent
# carpetas de 2_recursos que son de quien hace el programa, no del programa
NO_VIAJAN = {'generador_sfx_emoji', 'generador_sfx_estilo'}
RETIRADOS = ('edicion_pro/modelos/realesrgan', 'edicion_pro/modelos/licencia_realesrgan')          # lo que sigue en el disco y el programa ya no usa
# las que, si faltan, dejan el programa cojo: mejor no compilar
OBLIGATORIAS = {'resolve_scripts', 'locales', 'plantillas_incluidas', 'fonts', 'sfx_library', 'sfx_emoji', 'emojis', 'motor_qwen', 'motor_compat', 'guia_estilo', 'generador_packs',
                'fondos_estilos', 'vistas_slider', 'efectos', 'edicion_pro', 'motions_resolve', 'creativo', 'biblioteca_sonido', 'tutoriales', 'premiere', 'go_vivo', 'pieles',
                'iconos_programas'}
PAQUETES_OBLIGATORIOS = {'go_vivo', 'pieles'}
# y estos archivos en concreto (rutas desde 2_recursos)
CLAVES = ('edicion_pro/modelos/modnet.onnx', 'edicion_pro/modelos/face_detection_yunet_2026may.onnx', 'edicion_pro/modelos/object_detection_nanodet_2022nov.onnx',
          'edicion_pro/modelos/palm_detection_mediapipe_2023feb.onnx', 'edicion_pro/modelos/handpose_estimation_mediapipe_2023feb.onnx', 'edicion_pro/modelos/yamnet.fp16.onnx',
          'edicion_pro/modelos/depth_anything_v2_small_fp16.onnx', 'edicion_pro/modelos/silero_vad.onnx', 'edicion_pro/modelos/deepfilternet3/deepfilter.onnx',
          'edicion_pro/modelos/deepfilternet3/deepfilter-auxiliary.bin', 'edicion_pro/modelos/beat_this_small0.onnx', 'edicion_pro/modelos/rife_v425lite.onnx',
          'edicion_pro/modelos/PP-OCRv5_mobile_det.onnx', 'edicion_pro/modelos/transnetv2.fp16.onnx',
          'edicion_pro/modelos/lr_asd.onnx',
          'motor_compat/worker.py', 'motor_compat/ia_extra.py', 'motor_compat/profundidad_ia.py', 'motor_qwen/motor_recorte.py', 'motor_qwen/descargas_ia.py', 'motor_qwen/pasos_grabados.py', 'motor_qwen/sitio_ia.py',
          'go_vivo/letras3d.npz', 'go_vivo/poppins-semibold.ttf', 'edicion_pro/remotion/bundle/index.html')
REMOTION = 'edicion_pro/remotion/runtime/'            # (en el Mac lo copia Construir_Instalador_Mac.sh después: sus binarios ya vienen firmados)
TOPE_GITHUB = 100 * 1024 * 1024


def _carpetas(raiz):
    return sorted(d.name for d in Path(raiz).iterdir() if d.is_dir() and not d.name.startswith('.') and d.name != '__pycache__')


def recursos(carpeta):
    """[(origen, destino)] de cada carpeta de 2_recursos: las nuevas entran solas."""
    hay = [d for d in _carpetas(carpeta) if d not in NO_VIAJAN]
    faltan = sorted(OBLIGATORIAS - set(hay)) + [c for c in CLAVES if not (Path(carpeta) / c).is_file()]
    if faltan:
        raise SystemExit('Falta en 2_recursos: ' + ', '.join(faltan) + '. Sin eso el programa queda cojo.')
    return [(os.path.join(str(carpeta), d), d) for d in hay]


def paquetes(fuentes):
    return [d for d in _carpetas(fuentes) if (Path(fuentes) / d / '__init__.py').is_file()]


def propios(fuentes):
    """Todos los módulos nuestros: casi todos se importan dentro de funciones y alguno puede escaparse al análisis de PyInstaller."""
    fuentes, salen = Path(fuentes), []
    salen += sorted(f.stem for f in fuentes.glob('*.py') if f.name != PRINCIPAL)
    for p in paquetes(fuentes):
        salen += [p] + sorted(f'{p}.{f.stem}' for f in (fuentes / p).glob('*.py') if f.name != '__init__.py')
    faltan = PAQUETES_OBLIGATORIOS - set(paquetes(fuentes))
    if faltan:
        raise SystemExit('Faltan paquetes del programa en las fuentes preparadas: ' + ', '.join(sorted(faltan)))
    return salen


def sobra(nombre):
    """Lo que hay en las carpetas y no es del programa: cachés de Python e iconos de carpeta."""
    nombre = nombre.replace('\\', '/').lower()
    partes = nombre.split('/')
    if '.antes.' in partes[-1] or partes[-1].endswith(('.antes', '.bak', '.orig')):      # v6.15: copias de vuelta atrás (un node.antes.exe de 100 MB llegó a empaquetarse)
        return True
    return any(r in nombre for r in RETIRADOS) or '__pycache__' in partes or '.cf' in partes or partes[-1] in ('desktop.ini', 'chrome_debug.log', 'debug.log', '.ds_store', 'thumbs.db')


def imports_de(carpeta):
    """Los módulos que importan los .py sueltos de una carpeta de recursos (en el Mac el motor corre dentro del programa y PyInstaller no los analiza)."""
    salen, suyos = set(), {f.stem for f in Path(carpeta).glob('*.py')}
    for f in Path(carpeta).glob('*.py'):
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if isinstance(n, ast.Import):
                salen |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
                salen.add(n.module)
    return sorted(m for m in salen if m.split('.')[0] not in suyos and m.split('.')[0] not in ('__future__', 'ctypes', 'msvcrt', 'winreg'))


# ------------------------------------------------------------------ las licencias de las librerías
DE_COMPILAR = {'pip', 'setuptools', 'wheel', 'pyinstaller', 'pyinstaller-hooks-contrib', 'altgraph', 'pefile', 'pywin32-ctypes', 'macholib', 'dmgbuild', 'ds-store', 'mac-alias'}


def licencias(carpeta):
    """LICENCIAS_DE_TERCEROS.txt: el nombre, la versión, la licencia y su texto de cada librería de Python que se compila dentro del programa, leídos de lo que hay
    instalado al compilar. Los modelos, las letras y los dibujos llevan la suya al lado (modelos/LICENCIA*.txt, LICENCIAS.txt). → la ruta"""
    import importlib.metadata as md
    vistas, partes, sin = {}, [], []
    for d in sorted(md.distributions(), key=lambda d: (d.metadata['Name'] or '').lower()):
        nombre = d.metadata['Name']
        if not nombre or nombre.lower() in DE_COMPILAR or nombre.lower() in {p[0] for p in partes}:
            continue
        cual = d.metadata.get('License-Expression') or next((c.split('::')[-1].strip() for c in d.metadata.get_all('Classifier') or [] if c.startswith('License ::')), '') \
            or (d.metadata.get('License') or '').strip().splitlines()[:1] or ''
        cual = cual[0] if isinstance(cual, list) else cual
        textos = []
        for f in d.files or []:
            if re.match(r'(licen[cs]e|copying|notice|authors)', Path(str(f)).name, re.I) and Path(str(f)).suffix.lower() in ('', '.txt', '.md', '.rst', '.apache', '.bsd', '.mit'):
                try:
                    t = Path(d.locate_file(f)).read_text(encoding='utf-8', errors='replace').strip()
                except OSError:
                    continue
                textos.append(f'(el mismo texto que {vistas[t]})' if t in vistas else t)
                vistas.setdefault(t, nombre)
        if not textos and not cual:
            sin.append(nombre)
        web = d.metadata.get('Home-page') or next((u.split(',', 1)[-1].strip() for u in d.metadata.get_all('Project-URL') or []), '')
        partes.append((nombre.lower(), f'{nombre} {d.version} — {cual or "ver su texto"}{" — " + web if web else ""}\n\n' + '\n\n'.join(textos)))
    f = Path(carpeta) / 'LICENCIAS_DE_TERCEROS.txt'
    f.write_text('CineCaptions usa estas librerías. Gracias a quienes las hacen.\n\n' + ('\n\n' + '=' * 100 + '\n').join(p[1] for p in partes) + '\n', encoding='utf-8')
    print(f'    licencias de {len(partes)} librerías ({f.stat().st_size // 1024} KB)' + (f'; sin declarar: {", ".join(sin)}' if sin else ''))
    return str(f)


# ------------------------------------------------------------------ las fuentes preparadas
def fuentes(codigo, destino):
    codigo, destino = Path(codigo), Path(destino)
    if not (codigo / PRINCIPAL).is_file():
        raise SystemExit(f'Falta «{PRINCIPAL}» en {codigo}')
    destino.mkdir(parents=True, exist_ok=True)
    n, mal = 0, []
    for carpeta in [Path('.')] + [Path(p) for p in paquetes(codigo)]:
        (destino / carpeta).mkdir(exist_ok=True)
        for f in sorted((codigo / carpeta).glob('*.py')):
            shutil.copy2(f, destino / carpeta / f.name)
            n += 1
            try:
                compile(f.read_bytes(), str(f), 'exec', dont_inherit=True)
            except SyntaxError as e:
                mal.append(f'{carpeta / f.name}:{e.lineno}: {e.msg}')
    if mal:
        raise SystemExit('Hay errores de sintaxis:\n  ' + '\n  '.join(mal))
    print(f'    {n} archivos de código · paquetes: {", ".join(paquetes(codigo))}')


# ------------------------------------------------------------------ comprobar lo compilado
def _modulos_dentro(ejecutable):
    from PyInstaller.archive.readers import CArchiveReader
    a = CArchiveReader(str(ejecutable))
    pyz = next(n for n in a.toc if n.upper().startswith('PYZ'))
    return set(a.open_embedded_archive(pyz).toc)


def comprobar(interna, ejecutable, carpeta_fuentes, carpeta_recursos):
    """→ lista de lo que falta. `interna`: _internal en Windows, Contents/Frameworks en el Mac (donde el programa busca: sys._MEIPASS)."""
    interna, rec = Path(interna), Path(carpeta_recursos)
    faltan, n, peso = [], 0, 0
    dentro = _modulos_dentro(ejecutable)
    mods = propios(carpeta_fuentes)
    faltan += [f'módulo {m}' for m in mods if m not in dentro]
    if sys.platform == 'darwin':
        libres = set(sys.stdlib_module_names)
        faltan += [f'librería {m} (la usa el motor)' for m in imports_de(rec / 'motor_compat')
                   if m.split('.')[0] not in libres and m not in dentro and m.split('.')[0] not in dentro]
    for origen, destino in recursos(rec):
        for f in Path(origen).rglob('*'):
            rel = f.relative_to(rec).as_posix()
            if f.is_dir() or sobra(rel) or '/node_modules/.remotion/' in rel:
                continue
            aqui = interna / rel
            n += 1
            if not aqui.is_file():
                faltan.append(rel)
            else:
                t = f.stat().st_size
                peso += t
                # (los binarios se vuelven a firmar en el Mac y cambian de tamaño)
                if aqui.stat().st_size != t and not (sys.platform == 'darwin' and rel.startswith(REMOTION)):
                    faltan.append(f'{rel} (cambió de tamaño: {t} → {aqui.stat().st_size})')
    print(f'    dentro del programa: {len(mods)} módulos nuestros y {n} recursos ({peso / 1e6:.0f} MB); faltan {len(faltan)}')
    return faltan


# ------------------------------------------------------------------ revisar sin compilar
def _git(*orden, entrada=None):
    r = subprocess.run(['git', *orden], cwd=RAIZ, capture_output=True, input=entrada)
    return [x for x in r.stdout.decode('utf-8', 'replace').split('\0') if x]


def revisar():
    rec, codigo = RAIZ / '2_recursos', RAIZ / '1_codigo'
    lineas = []
    carpetas = [d for _o, d in recursos(rec)]
    lineas.append(f'OK    viajan {len(carpetas)} carpetas de 2_recursos y {len(propios(codigo))} módulos (paquetes: {", ".join(paquetes(codigo))})')
    sueltos = sorted(f.name for f in rec.iterdir() if f.is_file() and not sobra(f.name))
    lineas.append('      sueltos en 2_recursos: ' + ', '.join(sueltos))
    # un archivo a medio escribir (otro lo está tocando) tumba el programa entero: que se vea antes de compilar o de subir nada
    mal = []
    for f in [*codigo.glob('*.py'), *(f for p in paquetes(codigo) for f in (codigo / p).glob('*.py')), *(codigo / 'herramientas_dev').glob('*.py'),
              *(rec / 'motor_compat').glob('*.py'), *(rec / 'motor_qwen').glob('*.py'), *(rec / 'resolve_scripts').glob('*.py')]:
        try:
            compile(f.read_bytes(), str(f), 'exec', dont_inherit=True)
        except (SyntaxError, ValueError) as e:
            mal.append(f'FALLA {f.relative_to(RAIZ).as_posix()}:{getattr(e, "lineno", 0)}: {getattr(e, "msg", e)}')
    # y lo que el programa le pide al motor de voz, el motor lo tiene que saber hacer
    pide = set(re.findall(r"_(?:pedir|con_arreglo|detectar)\('(\w+)'", (codigo / 'motor_compat.py').read_text(encoding='utf-8')))
    sabe = set(re.findall(r"'(\w+)'", ' '.join(re.findall(r'if op (?:==|in) (.+?):', (rec / 'motor_compat' / 'worker.py').read_text(encoding='utf-8')))))
    mal += [f'FALLA el motor de voz no conoce la operación «{p}» que le pide motor_compat.py' for p in sorted(pide - sabe)]
    lineas += mal or ['OK    todo el código compila y el motor conoce lo que se le pide']
    # los modelos de IA que pide el código y los que hay
    todo = '\n'.join(f.read_text(encoding='utf-8') for f in codigo.glob('*.py') if f.name not in ('modelos_ia.py', 'probar_ia.py'))
    pide = set(re.findall(r"'([\w.-]+\.onnx)'", todo))
    dir_m = rec / 'edicion_pro' / 'modelos'
    hay = {f.name: f for f in dir_m.rglob('*.onnx') if not sobra(f.as_posix())}
    lineas += [f'AVISO el código pide el modelo {n} y no está en 2_recursos/edicion_pro/modelos (los imprescindibles están en CLAVES)' for n in sorted(pide - set(hay)) if not re.search(rf'(?:/|http)[^\n]*{re.escape(n)}|ARCHIVOS?\b[^\n]*{re.escape(n)}', todo)]
    lineas += [f'AVISO {hay[n].relative_to(rec).as_posix()} viaja y ningún módulo lo usa' for n in sorted(set(hay) - pide)]
    lineas.append(f'      {len(hay)} modelos .onnx y {sum(not sobra(f.as_posix()) for f in dir_m.glob("LICENCIA*"))} licencias')
    # lo que Git no sube no llega al Mac (se compila en GitHub)
    todos = [f.relative_to(RAIZ).as_posix() for d in carpetas for f in (rec / d).rglob('*') if f.is_file()]
    todos = [t for t in todos if not sobra(t) and REMOTION not in t]
    fuera = _git('check-ignore', '-z', '--stdin', entrada='\0'.join(todos).encode('utf-8'))
    for f in fuera:
        lineas.append(f'AVISO Git no sube {f}: el Mac no lo tendrá si no se prepara al compilar')
    for t in todos:
        if (RAIZ / t).stat().st_size > TOPE_GITHUB:
            lineas.append(f'FALLA {t} pesa {(RAIZ / t).stat().st_size / 1048576:.0f} MB: GitHub no admite más de 100')
    sin = [d for d in carpetas if d not in OBLIGATORIAS]
    if sin:
        lineas.append('AVISO carpetas nuevas que viajan sin estar en OBLIGATORIAS: ' + ', '.join(sin))
    return lineas


def main():
    a = sys.argv[1:]
    orden = a[0] if a else 'revisar'
    if orden == 'fuentes':
        return fuentes(a[1], a[2])
    if orden == 'comprobar':
        faltan = comprobar(*a[1:5])
        for f in faltan[:40]:
            print('    FALTA', f)
        return 1 if faltan else 0
    lineas = revisar()
    print('\n'.join(lineas))
    return 1 if any(x.startswith('FALLA') for x in lineas) else 0


if __name__ == '__main__':
    for salida in (sys.stdout, sys.stderr):
        try:
            salida.reconfigure(encoding='utf-8')
        except Exception:
            pass
    sys.exit(main())
