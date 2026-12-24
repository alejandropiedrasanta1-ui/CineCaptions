# CineCaptions · By Cinema Productions
# 1_codigo/importar_subtitulos.py — subtítulos que ya tienes (.srt / .vtt) en lugar de transcribir: el texto y los tiempos de cada línea, palabra a palabra.
"""
importar_subtitulos.py  (v6.10, P28 del plan de mejoras; el usuario: «sí, empieza»)
--------------------------------------------------------------------------------
Soltar un .srt o un .vtt en Inicio (solo, o junto con el video) hace que GO use ese texto en vez de transcribir: lo que dice el archivo es lo
que se coloca, con sus tiempos. Las palabras de cada línea se reparten dentro de su tiempo según sus letras (los subtítulos no traen el tiempo de
cada palabra; los automáticos de YouTube sí, en etiquetas <00:00:01.234>, pero se quitan: el reparto por letras basta para los estilos).

    es_subtitulo(ruta)        -> ¿.srt / .vtt?
    leer(ruta)                -> [{'start', 'end', 'texto'}] ordenadas (ValueError si no hay ninguna línea con texto y tiempos)
    a_palabras(lineas)        -> [{'word', 'start', 'end'}] (el formato de la transcripción)
    cargar(ruta)              -> {'ruta', 'lineas', 'palabras', 'fin'}: todo lo de arriba de una vez (se llama fuera del hilo de la interfaz)

Lo que se quita del texto: etiquetas (<i>, <b>, <font>, <c.color>, las marcas de tiempo de YouTube, {\\an8}), descripciones de sonido entre
corchetes ([Música], [Aplausos]) o en una línea entre paréntesis ((risas)), notas musicales (♪), el «- » de los diálogos, los nombres en
MAYÚSCULAS con dos puntos de los subtítulos para sordos («JUAN: hola») y, en los automáticos de YouTube, las líneas que repite cada bloque del
anterior (salen «enrolladas»: cada bloque trae la línea de antes y la nueva).
"""
import html
import re
from pathlib import Path

EXTENSIONES = ('.srt', '.vtt')
_TIEMPO = re.compile(r'(?:(\d+):)?(\d{1,2}):(\d{2})[,.](\d{1,3})')
_FLECHA = re.compile(r'^\s*((?:\d+:)?\d{1,2}:\d{2}[,.]\d{1,3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[,.]\d{1,3})')
_ETIQUETAS = re.compile(r'<[^>]*>|\{\\[^}]*\}')
_CORCHETES = re.compile(r'[\[【][^\]】]*[\]】]')
_PARENTESIS_SOLO = re.compile(r'^\s*[(（][^)）]*[)）]\s*$')
_HABLANTE = re.compile(r'^[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ0-9 .\'-]{1,30}:\s+')
_MUSICA = set('♪♫♬♩')


def es_subtitulo(ruta):
    return Path(str(ruta)).suffix.lower() in EXTENSIONES


def _segundos(texto):
    h, m, s, ms = _TIEMPO.fullmatch(texto.strip()).groups()
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int((ms + '00')[:3]) / 1000.0


def leer_texto(ruta):
    """El texto del archivo en la codificación que tenga: UTF-8 (con o sin BOM), UTF-16 (con BOM) o la de Windows (muchos .srt viejos)."""
    datos = Path(ruta).read_bytes()
    if datos[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return datos.decode('utf-16')
    for cod in ('utf-8-sig', 'cp1252'):
        try:
            return datos.decode(cod)
        except UnicodeDecodeError:
            pass
    return datos.decode('latin-1')


def _limpiar(linea):
    linea = html.unescape(_ETIQUETAS.sub('', linea))
    if _PARENTESIS_SOLO.match(linea):
        return ''
    linea = _CORCHETES.sub('', linea)
    linea = ''.join(ch for ch in linea if ch not in _MUSICA)
    linea = re.sub(r'^\s*[-–—]\s+', '', linea)
    linea = _HABLANTE.sub('', linea.strip())
    return re.sub(r'\s+', ' ', linea).strip()


def leer(ruta):
    """[{'start', 'end', 'texto'}] de un .srt o .vtt, ordenadas por inicio. ValueError si no hay ninguna línea con texto y tiempos."""
    texto = leer_texto(ruta).replace('\r\n', '\n').replace('\r', '\n')
    bloques, actual = [], None
    for linea in texto.split('\n'):
        m = _FLECHA.match(linea)
        if m:
            if actual is not None:
                if actual['lineas'] and actual['lineas'][-1].strip().isdigit():
                    actual['lineas'].pop()                     # (un .srt sin línea en blanco: el número del bloque siguiente)
                bloques.append(actual)
            actual = {'start': _segundos(m.group(1)), 'end': _segundos(m.group(2)), 'lineas': []}
        elif actual is not None:
            if linea == '':                                    # solo una línea VACÍA cierra el bloque (YouTube pone líneas con un espacio dentro)
                bloques.append(actual)
                actual = None
            else:
                actual['lineas'].append(linea)
    if actual is not None:
        bloques.append(actual)
    salida, anteriores, fin_antes = [], [], None
    for b in sorted(bloques, key=lambda b: (b['start'], b['end'])):
        lineas = [l for l in (_limpiar(x) for x in b['lineas']) if l]
        propias = list(lineas)
        # YouTube «enrollado»: la línea del bloque anterior se repite arriba. v6.12: solo si va PEGADO al anterior y trae algo más (o dura un suspiro,
        # que es como YouTube repite); un «¡Vamos!» o un «No.» dichos otra vez, y los estribillos, desaparecían sin aviso
        pegado = fin_antes is not None and b['start'] - fin_antes < 0.05
        if pegado and (any(l not in anteriores for l in lineas) or b['end'] - b['start'] < 0.1):
            while propias and propias[0] in anteriores:
                propias.pop(0)
        if lineas:
            anteriores, fin_antes = lineas, b['end']
        txt = ' '.join(propias).strip()
        if txt and b['end'] > b['start']:
            previa = salida[-1] if salida else None
            if previa and b['start'] - previa['start'] < 0.05 and previa['end'] - b['start'] > 0.1:
                # v6.12: dos personas a la vez (dos bloques con el mismo inicio): se leen seguidas en el tiempo de las dos; antes la segunda se
                # aplastaba en 0,05 s o se perdía
                previa['texto'] += ' ' + txt
                previa['end'] = round(max(previa['end'], b['end']), 3)
                continue
            salida.append({'start': round(b['start'], 3), 'end': round(b['end'], 3), 'texto': txt})
    if not salida:
        raise ValueError('no encontré ninguna línea con texto y tiempos')
    return salida


def a_palabras(lineas):
    """Cada línea en palabras con tiempos: su duración se reparte según las letras de cada palabra (y un poco de aire entre ellas). Sin
    solaparse: una línea que empieza antes de que acabe la anterior empieza donde acaba la anterior."""
    palabras, fin_antes = [], 0.0
    for l in lineas:
        trozos = l['texto'].split()
        ini = max(float(l['start']), fin_antes)
        dur = float(l['end']) - ini
        if not trozos or dur <= 0.02:
            continue
        pesos = [max(1, sum(ch.isalnum() for ch in w)) + 1.0 for w in trozos]
        total = sum(pesos)
        t = ini
        for w, p in zip(trozos, pesos):
            d = dur * p / total
            palabras.append({'word': w, 'start': round(t, 3), 'end': round(t + d * 0.92, 3)})
            t += d
        fin_antes = palabras[-1]['end'] if palabras else fin_antes
    return palabras


def cargar(ruta):
    """{'ruta', 'lineas', 'palabras', 'fin'} listo para GO. ValueError si no se puede usar."""
    lineas = leer(ruta)
    palabras = a_palabras(lineas)
    if not any(any(ch.isalnum() for ch in w['word']) for w in palabras):
        raise ValueError('no encontré palabras en los subtítulos')
    return {'ruta': str(ruta), 'lineas': len(lineas), 'palabras': palabras, 'fin': palabras[-1]['end'], 'video': None}
