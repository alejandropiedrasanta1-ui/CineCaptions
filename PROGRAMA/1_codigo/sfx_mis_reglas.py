# CineCaptions · By Cinema Productions
# 1_codigo/sfx_mis_reglas.py — v6.13 (plan S9): las reglas de sonido DEL USUARIO, por palabra: listas por idioma, frases, comodín, patrón y prioridad.
"""
Una regla: {'id': 'mia_…', 'nombre', 'palabras': {'': [...], 'es': [...], 'en': [...]}, 'prioridad': 'alta' | 'normal' | 'baja', 'categoria'}. La lista ''
vale en cualquier idioma y se suma a la del idioma que se habla (si no se sabe cuál es, valen todas). Cada entrada de una lista es:
    oferta            esa palabra (sin mayúsculas ni tildes)
    gratis hoy        una frase: suena en su primera palabra
    vend*             el comodín: vender, vendimos, vendedor… («* *» no: siempre hace falta algo escrito)
    /\\d+ ?(%|pesos)/  un patrón (expresión regular): tiene que empezar en esa palabra
Se guardan en ~/DaVinciSubtitles/sfx_mis_reglas.json. Las usa sonido_skill (el motor de sonido de GO) por `eventos`: cada palabra que cumple una regla es
un evento más, con SU tipo de sonido. Prioridad, cuando dos sonidos chocan (o hay demasiados seguidos): alta = gana siempre; normal = gana a los
automáticos de esa palabra; baja = solo suena si ahí no iba ninguno. Con dos reglas para la misma palabra, la de más prioridad y luego la más antigua.
"""
import re
import unicodedata
import uuid
from pathlib import Path

import archivos_seguros
from i18n import tr

ARCHIVO = Path.home() / 'DaVinciSubtitles' / 'sfx_mis_reglas.json'
# lo que puede sonar: los tipos de sonido de sonido_skill.POOLS que valen para una palabra, con su nombre
SONIDOS = (('pop', 'Pop'), ('acento', 'Acento'), ('impacto', 'Golpe'), ('whoosh', 'Whoosh'), ('swoosh', 'Swoosh corto'), ('dinero', 'Dinero'), ('positivo', 'Acierto'),
           ('error', 'Error'), ('ding', 'Ding'), ('notif', 'Notificación'), ('shine', 'Brillo'), ('burbuja', 'Burbuja'), ('mouse', 'Clic'), ('flash', 'Flash de cámara'),
           ('glitch', 'Glitch'), ('pagina', 'Papel'))
PESO = {'alta': 40, 'normal': 14, 'baja': -5}             # frente a los de sonido_skill (2-10, y los captions +10)

PREFIJO = 'mia_'
PRIORIDADES = ('alta', 'normal', 'baja')
MAX_REGLAS, MAX_PALABRAS, MAX_PATRON = 40, 200, 80
ALCANCE = 8                                       # palabras que se miran desde la que suena (la frase o el patrón más largo)
_MEMO = {}


def plano(texto):
    t = unicodedata.normalize('NFD', str(texto or '').lower())
    return ''.join(c for c in t if unicodedata.category(c) != 'Mn')


def _palabras(texto):
    return re.findall(r'\w+', plano(texto))


def separar(texto):
    """Lo escrito en el cuadro -> la lista. Comas, punto y coma o saltos de línea; dentro de /…/ no se corta."""
    trozos = re.findall(r'\s*/(?:\\.|[^/\\\n])+/|[^,;\n]+', str(texto or ''))
    salida = []
    for t in (x.strip() for x in trozos):
        if t and t not in salida:
            salida.append(t)
    return salida[:MAX_PALABRAS]


def _peligroso(patron):
    """¿Un grupo repetido que por dentro ya se repite o tiene alternativas? Puede tardar minutos en una sola palabra (GO se quedaría colgado)."""
    pila, i, clase = [False], 0, False
    while i < len(patron):
        c = patron[i]
        if c == '\\':
            i += 2
            continue
        if clase:
            clase = c != ']'
        elif c == '[':
            clase = True
            i += 1 + (patron[i + 1:i + 2] == '^')          # (un «]» recién abierto es una letra más)
        elif c == '(':
            pila.append(False)
            m = re.match(r'\((\?(:|=|!|<=|<!|P<\w+>))?', patron[i:])
            i += m.end()
            continue
        elif c == ')' and len(pila) > 1:
            dentro = pila.pop()
            repetido = patron[i + 1:i + 2] in ('+', '*', '{')
            if repetido and dentro:
                return True
            pila[-1] = pila[-1] or dentro or repetido
        elif c in '+*{|?':
            pila[-1] = True
        i += 1
    return False


def problema(entrada):
    """Por qué esa entrada no vale (texto para el usuario) o None."""
    e = str(entrada or '').strip()
    if len(e) > 1 and e.startswith('/') and e.endswith('/'):
        patron = e[1:-1]
        if len(patron) > MAX_PATRON:
            return tr('«{p}» es demasiado largo.', p=e[:40] + '…')
        if _peligroso(patron) or re.search(r'\\\d|\(\?P=', patron):
            return tr('«{p}» puede tardar demasiado: quita la repetición de dentro del paréntesis.', p=e)
        try:
            if re.compile(patron, re.I).match(''):
                return tr('«{p}» encaja con cualquier palabra.', p=e)
        except (re.error, OverflowError, RecursionError):
            return tr('«{p}» no es un patrón válido.', p=e)
        return None
    if not _palabras(e.replace('*', ' ')):
        return tr('«{p}» no tiene letras ni números.', p=e)
    return None


def _compilar(entrada):
    """-> (patrón compilado, ¿mira el texto con sus tildes y signos?) o None."""
    if entrada in _MEMO:
        return _MEMO[entrada]
    hecho = None
    e = str(entrada or '').strip()
    if e and problema(e) is None:
        if len(e) > 1 and e.startswith('/') and e.endswith('/'):
            hecho = (re.compile(e[1:-1], re.I), True)
        else:
            partes = [''.join(r'\w*' if c == '*' else re.escape(c) for c in p) for p in re.findall(r'[\w*]+', plano(e)) if p.strip('*')]
            hecho = (re.compile(' '.join(partes) + r'(?!\w)'), False)
    if len(_MEMO) > 2000:
        _MEMO.clear()
    _MEMO[entrada] = hecho
    return hecho


def cumple(listas, texto, contexto):
    """¿Suena en esta palabra? `contexto['desde_aqui']` = la palabra y las que siguen, tal como se dicen. Sin él (las reglas por bloque) vale si está en
    cualquier parte del texto."""
    idioma = str(contexto.get('idioma') or '')[:2].lower()
    if not isinstance(listas, dict):
        return False
    entradas = [e for k, v in listas.items() if isinstance(v, list) and (not k or not idioma or k == idioma) for e in v]
    if not entradas:
        return False
    seguido = contexto.get('desde_aqui')
    crudo = str(seguido if seguido is not None else texto).lstrip('¿¡"\'«“(—-… ')
    limpio = ' '.join(_palabras(crudo))
    for e in entradas:
        c = _compilar(e)
        if c is None:
            continue
        patron, con_signos = c
        donde = crudo if con_signos else limpio
        if patron.match(donde) if seguido is not None else re.search(r'(?<!\w)(?:' + patron.pattern + ')', donde, patron.flags):
            return True
    return False


def normalizar(regla):
    """La regla limpia y completa, o None si no sirve."""
    if not isinstance(regla, dict) or not str(regla.get('id') or '').startswith(PREFIJO):
        return None
    listas = regla.get('palabras') if isinstance(regla.get('palabras'), dict) else {}
    listas = {str(k)[:2].lower(): [str(p).strip() for p in v if str(p).strip()][:MAX_PALABRAS] for k, v in listas.items() if isinstance(v, list)}
    listas = {k: v for k, v in listas.items() if v}
    if not listas:
        return None
    todas = [p for v in listas.values() for p in v]
    nombre = str(regla.get('nombre') or '').strip()[:40] or todas[0][:40]
    prioridad = regla.get('prioridad') if regla.get('prioridad') in PRIORIDADES else 'normal'
    sonido = regla.get('sonido') if regla.get('sonido') in dict(SONIDOS) else 'pop'
    return {'id': str(regla['id']), 'nombre': nombre, 'palabras': listas, 'prioridad': prioridad, 'sonido': sonido}


def leer():
    datos = archivos_seguros.leer_json(ARCHIVO, [], con_respaldo=True)
    vistas, salida = set(), []
    for r in datos if isinstance(datos, list) else []:
        n = normalizar(r)
        if n and n['id'] not in vistas:
            vistas.add(n['id'])
            salida.append(n)
    return salida[:MAX_REGLAS]


def guardar(regla):
    """Añade la regla o cambia la que tenga su id."""
    reglas = leer()
    k = next((i for i, r in enumerate(reglas) if r['id'] == regla['id']), None)
    if k is None:
        reglas.append(regla)
    else:
        reglas[k] = regla
    archivos_seguros.escribir_json(ARCHIVO, reglas, respaldo=True, indent=1)


def quitar(id_):
    archivos_seguros.escribir_json(ARCHIVO, [r for r in leer() if r['id'] != id_], respaldo=True, indent=1)


def eventos(palabras, idioma='', reglas=None):
    """[{'segundo', 'tipo': 'mia', 'pool_mia', 'prioridad_mia', 'detalle', 'fuerza'}] para sonido_skill.disenar."""
    reglas = leer() if reglas is None else reglas
    if not reglas:
        return []
    orden = sorted(reglas, key=lambda r: PRIORIDADES.index(r['prioridad']))              # (estable: dentro de una prioridad, la más antigua)
    dichas = [(str(p.get('word') or p.get('texto') or '').strip(), p.get('start', p.get('t'))) for p in palabras or []]
    dichas = [(w, float(t)) for w, t in dichas if w and t is not None]
    salida = []
    for i, (w, t) in enumerate(dichas):
        ctx = {'idioma': idioma, 'desde_aqui': ' '.join(x for x, _t in dichas[i:i + ALCANCE])}
        r = next((r for r in orden if cumple(r['palabras'], w, ctx)), None)
        if r is not None:
            salida.append({'segundo': round(t, 3), 'tipo': 'mia', 'pool_mia': r['sonido'], 'prioridad_mia': PESO[r['prioridad']], 'detalle': tr('tu palabra «{p}»', p=w), 'fuerza': 60})
    return salida


def nueva_id():
    return PREFIJO + uuid.uuid4().hex[:8]
