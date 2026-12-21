# CineCaptions · By Cinema Productions
# 3_compilar/comprobar_antes_de_commit.py — lo que se mira antes de cada commit (lo llama .githooks/pre-commit): versión, salud, packs, CRLF, sintaxis.
"""
comprobar_antes_de_commit.py  (v6.10, mejora 63)
-------------------------------------------------
Lo corre el gancho de Git `.githooks/pre-commit` (activado con `git config core.hooksPath .githooks`). Para el commit (sale con 1) si:

  * `sincronizar_version.py --comprobar` no cuadra: scripts de Resolve y Puente con otra versión, `salud.LIBRERIAS` distinta de
    `requirements.txt` o un pack que cambió sin subir `plantillas.REVISION_BIN`;
  * un archivo de texto preparado para el commit mezcla finales CRLF y LF (pasó con `sed -i`: la huella del instalador y los diff se ensucian);
  * un .py preparado no compila (error de sintaxis);
  * (v6.10) los límites de los emojis en los scripts de Resolve (CineCaptions.py y CineCaptions_Subtitulos.lua) ya no son los de zona_segura.py.

Solo AVISA (no para) si `ajustes_ui.NOTAS_VERSION` no empieza por la versión de `version.py`: al compilar se sube la versión y las notas pueden
llegar en el commit siguiente; ni si hay textos de la interfaz sin traducir (`auditar_traducciones.py --comprobar`). Saltárselo a propósito:
`git commit --no-verify`.

    python comprobar_antes_de_commit.py            (mira lo preparado con git add)
    python comprobar_antes_de_commit.py --todo     (mira todos los archivos del repositorio)
"""
import ast
import re
import subprocess
import sys
from pathlib import Path

PROGRAMA = Path(__file__).resolve().parent.parent
RAIZ_GIT = PROGRAMA.parent
TEXTO = {'.py', '.lua', '.md', '.txt', '.json', '.ps1', '.cs', '.spec', '.sh', '.csv', '.manifest', '.yml', '.html', '.css', '.js'}


def _git(*args):
    r = subprocess.run(['git', *args], cwd=RAIZ_GIT, capture_output=True)
    return r.stdout.decode('utf-8', 'replace')


def archivos(todo=False):
    """Rutas (relativas a la raíz del repositorio) preparadas para el commit, o todas con --todo; sin las borradas."""
    salida = _git('ls-files', '-z') if todo else _git('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z')
    return [p for p in salida.split('\0') if p]


def mezcla_finales(datos):
    crlf = datos.count(b'\r\n')
    return 0 < crlf < datos.count(b'\n')


def zona_en_gemelos():
    """v6.10: los límites de los emojis del tema en los scripts de Resolve (CineCaptions.py y su gemelo CineCaptions_Subtitulos.lua) son los de
    zona_segura.py copiados A MANO (x ≤ DER; y entre 0,5 − ARRIBA y −(ABAJO − 0,5) desde el centro); su docstring pide cambiarlos si cambia la
    zona. Devuelve los errores: el número que debería estar en cada gemelo y no está."""
    fuente = (PROGRAMA / '1_codigo' / 'zona_segura.py').read_text(encoding='utf-8')
    valores = {}
    for linea in re.findall(r'^(IZQ, DER|ARRIBA, ABAJO) = ([\d.]+), ([\d.]+)', fuente, re.M):
        a, b = linea[0].split(', ')
        valores[a], valores[b] = float(linea[1]), float(linea[2])
    if not {'DER', 'ARRIBA', 'ABAJO'} <= set(valores):
        return ['no encuentro IZQ, DER / ARRIBA, ABAJO en zona_segura.py (¿cambió su forma?)']
    esperados = {'x máxima (DER)': f'{valores["DER"]:g}', 'y arriba (0,5 − ARRIBA)': f'{0.5 - valores["ARRIBA"]:g}',
                 'y abajo (−(ABAJO − 0,5))': f'{-(valores["ABAJO"] - 0.5):g}'}
    errores = []
    for rel in ('CineCaptions.py', 'CineCaptions_Subtitulos.lua'):
        texto = (PROGRAMA / '2_recursos' / 'resolve_scripts' / rel).read_text(encoding='utf-8')
        for que, num in esperados.items():
            if not re.search(r'(?<![\d.])' + re.escape(num) + r'(?![\d])', texto):
                errores.append(f'{rel}: no aparece {num} ({que} de zona_segura.py): los emojis del tema ya no respetan la zona segura')
    return errores


def main():
    todo = '--todo' in sys.argv[1:]
    errores, avisos = [], []
    r = subprocess.run([sys.executable, str(PROGRAMA / '3_compilar' / 'sincronizar_version.py'), '--comprobar'], capture_output=True)
    if r.returncode != 0:
        errores.append('sincronizar_version.py --comprobar no cuadra:\n' + r.stdout.decode('utf-8', 'replace').rstrip())
    try:
        errores += zona_en_gemelos()
    except OSError as e:
        avisos.append(f'no pude mirar la zona segura en los scripts de Resolve: {e}')
    for rel in archivos(todo):
        ruta = RAIZ_GIT / rel
        if ruta.suffix.lower() not in TEXTO or not ruta.is_file():
            continue
        try:
            datos = ruta.read_bytes()
        except OSError:
            continue
        if mezcla_finales(datos):
            errores.append(f'{rel}: mezcla finales CRLF y LF (¿sed -i?): déjalo todo en uno')
        if ruta.suffix.lower() == '.py':
            try:
                ast.parse(datos.decode('utf-8-sig'), filename=rel)
            except (SyntaxError, UnicodeDecodeError, ValueError) as e:
                errores.append(f'{rel}: no compila ({type(e).__name__}: {e})')
    try:
        version = re.search(r"APP_VERSION = '([\d.]+)'", (PROGRAMA / '1_codigo' / 'version.py').read_text(encoding='utf-8')).group(1)
        notas = re.search(r"NOTAS_VERSION = \[\s*\('([\d.]+)'", (PROGRAMA / '1_codigo' / 'ajustes_ui.py').read_text(encoding='utf-8'))
        if not notas or notas.group(1) != version:
            avisos.append(f'ajustes_ui.NOTAS_VERSION empieza por {notas and notas.group(1)} y la versión es {version}: faltan las novedades')
    except (OSError, AttributeError):
        pass
    # v6.10: textos de la interfaz que faltan en los catálogos de idioma (salen en español): solo aviso, la traducción puede ir en otro commit
    r = subprocess.run([sys.executable, str(PROGRAMA / '3_compilar' / 'auditar_traducciones.py'), '--comprobar'], capture_output=True)
    if r.returncode == 1:
        cuentas = re.findall(r'^(\w+): (\d+) sin traducir', r.stdout.decode('utf-8', 'replace'), re.M)
        resumen = ' · '.join(f'{i} {n}' for i, n in cuentas if n != '0')
        avisos.append(f'textos sin traducir ({resumen}): python 3_compilar/auditar_traducciones.py --todos')
    for a in avisos:
        print(f'[comprobar] AVISO: {a}')
    for e in errores:
        print(f'[comprobar] ERROR: {e}')
    if errores:
        print('[comprobar] Commit parado. Arréglalo y vuelve a intentarlo (o, a propósito, git commit --no-verify).')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
