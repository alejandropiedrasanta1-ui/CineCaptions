# CineCaptions · By Cinema Productions
# 3_compilar/auditar_traducciones.py — lista los textos del código que no están en los catálogos de idioma (salen en español).
"""
Uso: python 3_compilar/auditar_traducciones.py              (resumen por idioma y los que faltan en inglés)
     python 3_compilar/auditar_traducciones.py --todos      (todos los que faltan, con su idioma)
     python 3_compilar/auditar_traducciones.py --comprobar  (solo el resumen; sale con 1 si falta alguno: lo usa comprobar_antes_de_commit.py)

Mira los tr('texto literal') de 1_codigo/*.py y, desde la v6.10, las TABLAS de textos que se traducen con tr(variable): las tarjetas del
Registro (registro_ayuda._REGLAS) y las causas de «no se colocó nada» (colocacion.CAUSAS). Antes solo miraba los tr() literales y 80 textos de
esas tarjetas salían en español en los 9 idiomas sin que nada avisara. Lo que se arma con variables o llega ya hecho de otro módulo lo cubre
i18n.tr_libre (por trozos y plantillas del catálogo) siempre que el texto esté en traducciones_extra.json.
Para meter traducciones nuevas: traducciones_extra.json + python 3_compilar/aplicar_traducciones.py
"""
import ast
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CODIGO = RAIZ / '1_codigo'
LOCALES = RAIZ / '2_recursos' / 'locales'

# (archivo, variable, qué textos): se leen con ast, sin importar el módulo. «Qué textos»: posiciones (números) dentro de cada tupla;
# 'valores' = los textos de los valores de un dict; campos (textos) = esas claves de cada dict de una lista. Solo tablas cuyos textos la
# interfaz pasa por tr() al mostrarlos (comprobado en el código; si una tabla se deja de traducir, sácala de aquí).
TABLAS = [
    ('registro_ayuda.py', '_REGLAS', (1, 2, 3)),          # (patrón, título, qué pasó, [pasos], impacto)
    ('colocacion.py', 'CAUSAS', (2, 3, 4)),               # (patrón, clave, título, qué pasó, [pasos], reparar)
    # v6.10: «Novedades» y la ventana de actualización («Qué trae la …») enseñaban en español las notas de la 6.02 a la 6.10
    ('ajustes_ui.py', 'NOTAS_VERSION', (1,)),             # (versión, [notas])
    ('sfx_studio.py', 'AJUSTES_RAPIDOS', (0,)),           # (nombre, (tono, vel, vol), color)
    ('sfx_studio.py', 'SECCIONES_UI', (1, 2)),            # (clave, título, nota, color)
    ('director_sonido_ui.py', 'VERSIONES', (1, 2)),       # (clave, nombre, descripción, preset)
    ('intros_gancho.py', 'NOMBRES_ZOOM', 'valores'),
    ('edicion_pro.py', 'MOTIVOS_DETRAS', 'valores'),
    ('sonido_skill_ui.py', 'NOMBRE_TIPO', 'valores'),
    ('plantillas.py', 'TEMAS_INFO', 'valores'),           # {tema: (frase corta, qué hace)}
    ('pro_lateral_ui.py', 'OPCIONES', ('nombre', 'detalle')),
    ('sfx_rules.py', 'REGLAS_PREDEFINIDAS', ('nombre',)),
    ('estilos_inicio.py', 'PALABRAS_REPOSO', 'valores'),  # las palabras que flotan en Inicio en reposo
]


def _constantes(nodo):
    for c in ast.walk(nodo):
        if isinstance(c, ast.Constant) and isinstance(c.value, str) and any(ch.isalpha() for ch in c.value):
            yield c.lineno, c.value


def _filas(nodo):
    """Las filas de una tabla: los elementos de la lista o tupla (o de cada lista de un `[…] + […]`; de una comprensión, su plantilla)."""
    if isinstance(nodo, ast.BinOp):
        yield from _filas(nodo.left)
        yield from _filas(nodo.right)
    elif isinstance(nodo, (ast.List, ast.Tuple)):
        yield from nodo.elts
    elif isinstance(nodo, (ast.ListComp, ast.GeneratorExp)):
        yield nodo.elt


def _textos_de_tabla(arbol, variable, que):
    for n in ast.walk(arbol):                             # también atributos de clase (SECCIONES_UI)
        if not (isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == variable for t in n.targets)):
            continue
        if que == 'valores':
            partes = n.value.values if isinstance(n.value, ast.Dict) else [n.value]
            for v in partes:
                yield from _constantes(v)
        elif all(isinstance(x, str) for x in que):        # campos de cada dict de una lista
            for d in ast.walk(n.value):
                if isinstance(d, ast.Dict):
                    for k, v in zip(d.keys, d.values):
                        if isinstance(k, ast.Constant) and k.value in que:
                            yield from _constantes(v)
        else:
            for t in _filas(n.value):                     # solo las filas de primer nivel (no la tupla exterior ni las de dentro)
                if isinstance(t, ast.Tuple) and len(t.elts) > max(que):
                    for i in que:
                        e = t.elts[i]
                        for c in (e.elts if isinstance(e, (ast.List, ast.Tuple)) else [e]):
                            if isinstance(c, ast.Constant) and isinstance(c.value, str) and c.value.strip():
                                yield c.lineno, c.value


def textos_del_codigo():
    """{texto: 'archivo:línea'} de todo lo que la interfaz pasa por tr() (literal o desde una de las TABLAS)."""
    textos = {}
    tablas = {}
    for archivo, variable, posiciones in TABLAS:
        tablas.setdefault(archivo, []).append((variable, posiciones))
    for f in sorted(CODIGO.glob('*.py')):
        arbol = ast.parse(f.read_text(encoding='utf-8'))
        for n in ast.walk(arbol):
            if isinstance(n, ast.Call) and getattr(n.func, 'id', None) == 'tr' and n.args \
                    and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                textos.setdefault(n.args[0].value, f'{f.name}:{n.lineno}')
        for variable, posiciones in tablas.get(f.name, []):
            for linea, texto in _textos_de_tabla(arbol, variable, posiciones):
                textos.setdefault(texto, f'{f.name}:{linea}')
    return textos


def faltantes():
    """{idioma: [(dónde, texto), …]} con lo que no está en el catálogo de ese idioma."""
    textos = textos_del_codigo()
    faltan = {}
    for ruta in sorted(LOCALES.glob('*.json')):                                       # v5.71: todos los catálogos
        catalogo = json.loads(ruta.read_text(encoding='utf-8'))['textos']
        faltan[ruta.stem] = sorted((donde, t) for t, donde in textos.items() if t not in catalogo)
    return faltan


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    faltan = faltantes()
    for idioma, cosas in faltan.items():
        print(f'{idioma}: {len(cosas)} sin traducir')
    if '--comprobar' in sys.argv[1:]:
        return 1 if any(faltan.values()) else 0
    if '--todos' in sys.argv[1:]:
        por_texto = {}
        for idioma, cosas in faltan.items():
            for donde, t in cosas:
                por_texto.setdefault((donde, t), []).append(idioma)
        for (donde, t), idiomas in sorted(por_texto.items()):
            print(f'  {donde}  [{",".join(idiomas)}]  {t[:100]!r}')
    elif faltan.get('en'):
        print('\nFaltan en inglés (primeros 40):')
        for donde, t in faltan['en'][:40]:
            print(f'  {donde}  {t[:100]!r}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
