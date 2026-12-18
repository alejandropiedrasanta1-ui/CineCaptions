# CineCaptions · By Cinema Productions
# 3_compilar/comprobar_antes_de_commit.py — lo que se mira antes de cada commit (lo llama .githooks/pre-commit): versión, salud, packs, CRLF, sintaxis.
"""
comprobar_antes_de_commit.py  (v6.10, mejora 63)
-------------------------------------------------
Lo corre el gancho de Git `.githooks/pre-commit` (activado con `git config core.hooksPath .githooks`). Para el commit (sale con 1) si:

  * `sincronizar_version.py --comprobar` no cuadra: scripts de Resolve y Puente con otra versión, `salud.LIBRERIAS` distinta de
    `requirements.txt` o un pack que cambió sin subir `plantillas.REVISION_BIN`;
  * un archivo de texto preparado para el commit mezcla finales CRLF y LF (pasó con `sed -i`: la huella del instalador y los diff se ensucian);
  * un .py preparado no compila (error de sintaxis).

Solo AVISA (no para) si `ajustes_ui.NOTAS_VERSION` no empieza por la versión de `version.py`: al compilar se sube la versión y las notas pueden
llegar en el commit siguiente. Saltárselo a propósito: `git commit --no-verify`.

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


def main():
    todo = '--todo' in sys.argv[1:]
    errores, avisos = [], []
    r = subprocess.run([sys.executable, str(PROGRAMA / '3_compilar' / 'sincronizar_version.py'), '--comprobar'], capture_output=True)
    if r.returncode != 0:
        errores.append('sincronizar_version.py --comprobar no cuadra:\n' + r.stdout.decode('utf-8', 'replace').rstrip())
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
