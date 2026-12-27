"""Lo que se quedó sin dueño al quitar o cambiar algo, SIN ejecutar el programa (v6.15).

Al quitarle un texto a «Tu licencia» quedó un `self.nota_compra.hide()`: con la licencia activa la ventana daba error al abrirse y ninguna prueba
pasaba por ahí. Esto lee todo `1_codigo` y dice:
    - nombres que nadie define y `modulo.cosa` de los módulos del programa que ya no existe;
    - `self.algo` que no define ni la clase, ni sus padres (del programa o de Qt), ni las clases que la usan, ni nadie desde fuera;
    - llamadas a funciones del programa cuyos argumentos no encajan.
Lo corre `simular_equipos.py` (caso `nada_se_quedo_sin_dueno`). A mano: `python 1_codigo/herramientas_dev/revisar_nombres.py`."""
import ast
import builtins
import importlib
import re
import symtable
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DE_PYTHON = set(dir(builtins)) | {'__file__', '__name__', '__doc__', '__spec__', '__builtins__', '__package__', '__path__', '__loader__', '__class__',
                                  '__conditional_annotations__', 'WindowsError'}
QT = ('QtCore', 'QtGui', 'QtWidgets', 'QtOpenGL', 'QtOpenGLWidgets', 'QtNetwork', 'QtSvg')
MEZCLAS = {'Momentos'}                                   # (los «momentos» de una apariencia: `pieles/` los junta con su clase al abrirla)
FUNCION = (ast.FunctionDef, ast.AsyncFunctionDef)
BLOQUE = (ast.If, ast.Try, ast.With, ast.For, ast.While)


def _nombre(n):
    return n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute) else None


def _de_dentro(nodo):
    """Todo lo de una clase menos lo de las clases que lleva dentro (su `self` es otro)."""
    pila = list(ast.iter_child_nodes(nodo))
    while pila:
        n = pila.pop()
        if not isinstance(n, ast.ClassDef):
            yield n
            pila += ast.iter_child_nodes(n)


def _de_modulo(arbol):
    """Lo que define un módulo en su primer nivel (dentro de if/try/with/for también) y si importa «*»."""
    g, estrella = {x for n in ast.walk(arbol) if isinstance(n, ast.Global) for x in n.names}, False
    pila = list(arbol.body)
    while pila:
        n = pila.pop()
        if isinstance(n, FUNCION + (ast.ClassDef,)):
            g.add(n.name)
            continue
        hijos = [n]
        if isinstance(n, BLOQUE):
            for campo in ('body', 'orelse', 'finalbody'):
                pila += getattr(n, campo, [])
            for h in getattr(n, 'handlers', []):
                g.add(h.name or '')
                pila += h.body
            hijos = [x for x in (getattr(n, 'test', None), getattr(n, 'target', None)) if x is not None] + list(getattr(n, 'items', []))
        for m in (m for h in hijos for m in ast.walk(h)):
            if isinstance(m, (ast.Import, ast.ImportFrom)):
                estrella |= any(a.name == '*' for a in m.names)
                g.update((a.asname or a.name).split('.')[0] for a in m.names)
            elif isinstance(m, ast.Name) and isinstance(m.ctx, ast.Store):
                g.add(m.id)
    return g, estrella


class Programa:
    def __init__(self, raiz=RAIZ):
        self.textos = {p: p.read_text(encoding='utf-8-sig') for p in sorted(raiz.rglob('*.py')) if '__pycache__' not in p.parts}
        self.arboles = {p: ast.parse(t) for p, t in self.textos.items()}
        self.modulos = {}
        for p in self.arboles:
            self.modulos.setdefault(p.stem, []).append(p)
        self.globales = {p: _de_modulo(a) for p, a in self.arboles.items()}
        self.clases, self.de_fuera, self.formados = {}, set(), []
        for p, a in self.arboles.items():
            for n in ast.walk(a):
                if isinstance(n, ast.ClassDef):
                    self.clases.setdefault(n.name, []).append((p, n))
                elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and _nombre(n.value) != 'self':
                    self.de_fuera.add(n.attr)
                elif isinstance(n, ast.Call) and _nombre(n.func) == 'setattr' and len(n.args) > 1:
                    x = n.args[1]
                    if isinstance(x, ast.Constant):
                        self.de_fuera.add(x.value)
                    elif isinstance(x, ast.JoinedStr):
                        self.formados.append(re.compile(''.join(re.escape(v.value) if isinstance(v, ast.Constant) else r'\w+' for v in x.values) + '$'))
        self.qt = {}
        for m in QT:
            try:
                m = importlib.import_module('PySide6.' + m)
                self.qt.update({k: getattr(m, k) for k in dir(m) if k not in self.qt})
            except ImportError:
                pass

    def _importa(self, p, nombre):
        """El módulo del programa del que sale `nombre` en ese archivo, y cómo se llama allí."""
        for n in ast.walk(self.arboles[p]):
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                for a in n.names:
                    if (a.asname or a.name) == nombre:
                        de = (n.module or a.name) if isinstance(n, ast.ImportFrom) else a.name
                        return self.modulos.get(de.split('.')[-1], []) or self.modulos.get(a.name, []), a.name
            elif isinstance(n, ast.Assign) and len(n.targets) == 1 and _nombre(n.targets[0]) == nombre and _nombre(n.value):
                return [], _nombre(n.value)
        return [], nombre

    def _padre(self, p, nodo, b):
        """(archivo, clase) si es del programa · la clase de Qt o de Python · None si no se sabe."""
        dicho = _nombre(b)
        sitios, nombre = self._importa(p, dicho if isinstance(b, ast.Name) else _nombre(b.value) or '') if dicho else ([], '')
        nombre = nombre if isinstance(b, ast.Name) else dicho
        suyas = [x for x in self.clases.get(nombre, []) if x[1] is not nodo]
        for de in ([x for x in suyas if x[0] in sitios], [x for x in suyas if x[0] == p], suyas):
            if de:
                return de[0]
        return self.qt.get(nombre) or getattr(builtins, nombre or '-', None)

    def de_clase(self, p, nodo, visto=None):
        """Lo que tiene la clase con sus padres, y si se conocen todos."""
        visto = visto if visto is not None else set()
        if id(nodo) in visto:
            return set(), True
        visto.add(id(nodo))
        tiene = {n.name for n in ast.walk(nodo) if isinstance(n, FUNCION + (ast.ClassDef,))}
        tiene |= {n.attr for n in ast.walk(nodo) if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store)}
        tiene |= {n.id for c in nodo.body if not isinstance(c, FUNCION) for n in ast.walk(c) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        claro = not tiene & {'__getattr__', '__getattribute__'}
        for b in nodo.bases:
            q = self._padre(p, nodo, b)
            if isinstance(q, tuple):
                mas, sabe = self.de_clase(q[0], q[1], visto)
                tiene |= mas
                claro &= sabe
            elif q is not None:
                tiene |= set(dir(q))
            else:
                claro = False
        return tiene, claro

    def sin_definir(self):
        for p, t in self.textos.items():
            g, estrella = self.globales[p]
            tablas = [] if estrella else [symtable.symtable(t, str(p), 'exec')]
            while tablas:
                tabla = tablas.pop()
                tablas += tabla.get_children()
                for s in tabla.get_symbols():
                    if s.is_referenced() and s.is_global() and s.get_name() not in g and s.get_name() not in DE_PYTHON:
                        yield f'{p.name}: nadie define «{s.get_name()}» (en {tabla.get_name()})'

    def _modulos_de(self, p):
        """Los módulos del programa que importa un archivo con un nombre que nadie más usa ahí: {nombre: archivo}."""
        a, r = self.arboles[p], {}
        for n in ast.walk(a):
            if isinstance(n, ast.Import):
                for x in n.names:
                    if len(self.modulos.get(x.name, [])) == 1 and self.modulos[x.name] != [p]:
                        r.setdefault(x.asname or x.name, set()).add(self.modulos[x.name][0])
        otros = {n.id for n in ast.walk(a) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        otros |= {x.arg for n in ast.walk(a) if isinstance(n, ast.arguments) for x in n.args + n.kwonlyargs}
        return {k: next(iter(v)) for k, v in r.items() if len(v) == 1 and k not in otros}, otros

    def de_otro_modulo(self):
        for p, a in self.arboles.items():
            mods, _ = self._modulos_de(p)
            puestos = {(_nombre(n.value), n.attr) for n in ast.walk(a) if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store)}
            for n in ast.walk(a):
                if isinstance(n, ast.ImportFrom) and not n.level and len(self.modulos.get(n.module or '', [])) == 1:
                    g, estrella = self.globales[self.modulos[n.module][0]]
                    for x in n.names:
                        if x.name != '*' and not estrella and x.name not in g and x.name not in self.modulos:
                            yield f'{p.name}:{n.lineno} importa «{x.name}», que no está en {n.module}'
                elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in mods and not n.attr.startswith('__'):
                    g, estrella = self.globales[mods[n.value.id]]
                    if n.attr not in g and not estrella and (n.value.id, n.attr) not in puestos:
                        yield f'{p.name}:{n.lineno} {n.value.id}.{n.attr} no existe'

    def sin_dueno(self):
        usan = {}
        for cs in self.clases.values():
            for p, n in cs:
                for b in n.bases:
                    q = self._padre(p, n, b)
                    if isinstance(q, tuple):
                        usan.setdefault(id(q[1]), []).append((p, n))
        for nombre, cs in sorted(self.clases.items()):
            if nombre in MEZCLAS:
                continue
            for p, n in cs:
                tiene, claro = self.de_clase(p, n)
                if not claro:
                    continue
                for hp, hn in usan.get(id(n), []):                                # (una mezcla usa lo que pone la clase que la junta)
                    tiene |= self.de_clase(hp, hn)[0]
                vistos = set()
                for x in _de_dentro(n):
                    if isinstance(x, ast.Attribute) and isinstance(x.ctx, ast.Load) and _nombre(x.value) == 'self' and isinstance(x.value, ast.Name) \
                            and x.attr not in tiene and x.attr not in vistos and x.attr not in self.de_fuera and not x.attr.startswith('__') \
                            and not any(f.match(x.attr) for f in self.formados):
                        vistos.add(x.attr)
                        yield f'{p.name}:{x.lineno} {nombre}: self.{x.attr} no lo define nadie'

    @staticmethod
    def _encaja(llamada, f, metodo):
        if any(isinstance(x, ast.Starred) for x in llamada.args) or any(k.arg is None for k in llamada.keywords):
            return ''
        a = f.args
        pos = [x.arg for x in a.posonlyargs + a.args]
        if metodo and not any(_nombre(d) == 'staticmethod' for d in f.decorator_list):
            pos = pos[1:]
        n, dados = len(llamada.args), {k.arg for k in llamada.keywords}
        deben = pos[:len(pos) - len(a.defaults)] if a.defaults else pos
        faltan = [x for x in deben[n:] if x not in dados] + [x.arg for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is None and x.arg not in dados]
        malos = [k for k in dados if k not in pos and k not in {x.arg for x in a.kwonlyargs}]
        return 'sobran argumentos' if n > len(pos) and not a.vararg else f'no existe {malos}' if malos and not a.kwarg else f'faltan {faltan}' if faltan else ''

    def llamadas(self):
        funciones = {}
        for p, a in self.arboles.items():
            d = funciones[p] = {}
            for n in ast.walk(a):
                if isinstance(n, FUNCION):
                    d.setdefault(n.name, []).append(n)
            for k in [k for k, v in d.items() if len(v) != 1 or v[0] not in a.body or v[0].decorator_list]:
                del d[k]                                                          # (repetidas, de una clase o envueltas: no se sabe a cuál llama)
        for p, a in self.arboles.items():
            mods, otros = self._modulos_de(p)
            for n in ast.walk(a):
                if not isinstance(n, ast.Call):
                    continue
                f = None
                if isinstance(n.func, ast.Name) and n.func.id not in otros:
                    f = funciones[p].get(n.func.id)
                elif isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id in mods:
                    f = funciones[mods[n.func.value.id]].get(n.func.attr)
                mal = self._encaja(n, f[0], False) if f else ''
                if mal:
                    yield f'{p.name}:{n.lineno} {ast.unparse(n.func)}(…): {mal}'

    def revisar(self):
        return [*self.sin_definir(), *self.de_otro_modulo(), *self.sin_dueno(), *self.llamadas()]


if __name__ == '__main__':
    salen = Programa().revisar()
    print('\n'.join(salen[:60]))
    print(f'{len(salen)} cosas sin dueño')
    sys.exit(1 if salen else 0)
