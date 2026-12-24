# CineCaptions · By Cinema Productions
# 1_codigo/numeros_hablados.py — las cifras que se DICEN: «doscientos cincuenta», «7,5 por ciento», «200 mil», «twenty five».
"""
numeros_hablados.py  (v6.12)
----------------------------
Las tarjetas de la Edición PRO y de «Motions completo» leían las cifras palabra a palabra: «doscientos cincuenta metros» salía «50 METROS», «7,5 por
ciento» salía «75» y «80 por ciento» no salía. Aquí se leen juntas, en español, inglés y portugués:

    grupos(['Son', 'doscientos', 'cincuenta', 'metros'])
        → [{'ini': 1, 'fin': 3, 'valor': 250, 'texto': '250', 'pct': False, 'letra': True}]      (fin: la primera palabra que ya NO es del número)

Una cifra que no se entiende entera no se da a medias: mejor sin tarjeta que con un dato falso.
"""
import re
import unicodedata

_UNIDADES = {
    'un': 1, 'uno': 1, 'una': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6, 'siete': 7, 'ocho': 8, 'nueve': 9,
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9,
    'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'quatro': 4, 'sete': 7, 'oito': 8, 'nove': 9,
}
_DIECES = {                                        # 10-29 en una palabra: cierran el grupo (detrás solo cabe «mil», «millones»…)
    'diez': 10, 'once': 11, 'doce': 12, 'trece': 13, 'catorce': 14, 'quince': 15, 'dieciseis': 16, 'diecisiete': 17, 'dieciocho': 18, 'diecinueve': 19,
    'veintiuno': 21, 'veintiun': 21, 'veintiuna': 21, 'veintidos': 22, 'veintitres': 23, 'veinticuatro': 24, 'veinticinco': 25, 'veintiseis': 26,
    'veintisiete': 27, 'veintiocho': 28, 'veintinueve': 29,
    'ten': 10, 'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19,
    'dez': 10, 'onze': 11, 'doze': 12, 'treze': 13, 'quatorze': 14, 'quinze': 15, 'dezesseis': 16, 'dezessete': 17, 'dezoito': 18, 'dezenove': 19,
}
_DECENAS = {
    'veinte': 20, 'treinta': 30, 'cuarenta': 40, 'cincuenta': 50, 'sesenta': 60, 'setenta': 70, 'ochenta': 80, 'noventa': 90,
    'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90,
    'vinte': 20, 'trinta': 30, 'quarenta': 40, 'cinquenta': 50, 'oitenta': 80,
}
_CENTENAS = {'cien': 100, 'ciento': 100, 'cem': 100, 'cento': 100}
for _raiz, _v in (('doscient', 200), ('trescient', 300), ('cuatrocient', 400), ('quinient', 500), ('seiscient', 600), ('setecient', 700),
                  ('ochocient', 800), ('novecient', 900), ('duzent', 200), ('trezent', 300), ('quatrocent', 400), ('quinhent', 500), ('seiscent', 600),
                  ('setecent', 700), ('oitocent', 800), ('novecent', 900)):
    _CENTENAS[_raiz + 'os'] = _CENTENAS[_raiz + 'as'] = _v
_MIL = {'mil': 1000, 'thousand': 1000}
_MILLON = {'millon': 1_000_000, 'millones': 1_000_000, 'million': 1_000_000, 'millions': 1_000_000, 'milhao': 1_000_000, 'milhoes': 1_000_000}
_CIENTO_EN = {'hundred'}
_ARTICULOS = {'un', 'uno', 'una', 'one', 'um', 'uma', 'a'}            # solos no son un dato: «un día», «one day»
_COMA = {'coma', 'punto', 'point', 'virgula'}
_INGLES = {'thousand', 'million', 'millions', 'hundred'}

_CIFRA = re.compile(r'^([$€£]|q(?=\d))?(\d{1,3}(?:[.,]\d{3})+|\d+)(?:([.,])(\d{1,2}))?(%|k|m)?$', re.I)


def _plegar(w):
    s = unicodedata.normalize('NFD', str(w).lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').strip(' .,;:!?¡¿"\'()«»“”…')


def cifra(w):
    """(valor, moneda, sufijo) de una palabra con cifras («7,5», «10.000», «$1,200.50», «80%», «24k») o None. «7,5» es 7.5, no 75."""
    m = _CIFRA.match(str(w).strip(' .,;:!?¡¿"\'()«»“”…'))
    if not m:
        return None
    entero = int(re.sub(r'[.,]', '', m.group(2)))
    valor = float(f'{entero}.{m.group(4)}') if m.group(4) else entero
    return (int(valor) if valor == int(valor) else valor), (m.group(1) or ''), (m.group(5) or '').lower()


def formato(valor, ingles=False):
    """250 → «250», 185000 → «185.000» («185,000» en inglés), 7.5 → «7,5» («7.5»)."""
    if isinstance(valor, float) and valor != int(valor):
        t = f'{valor:.2f}'.rstrip('0')
        return t if ingles else t.replace('.', ',')
    n = int(valor)
    return str(n) if n < 10000 else f'{n:,}' if ingles else f'{n:,}'.replace(',', '.')


def _corta(w):
    """¿Esta palabra termina en un signo? El número no sigue en la siguiente («tres, cuatro», «en 2020. Doscientos…»)."""
    return bool(re.search(r'[.,;:!?…]["”»)]*$', str(w).strip()))


def _hablado(pl, palabras, i, decimal=False):
    """(valor, fin) del número dicho con letra que empieza en i, o None. `decimal`: lo de detrás de la coma (sin cientos, miles ni millones:
    en «tres coma cinco millones» los millones son de todo el número). Solo combinaciones que existen (centena > decena > unidad)."""
    total, grupo, tope, j, n = 0, 0, 1000, i, len(pl)
    while j < n:
        if j > i and _corta(palabras[j - 1]):
            break
        w = pl[j]
        if decimal and (w in _CIENTO_EN or w in _CENTENAS or w in _MIL or w in _MILLON):
            break
        if w in ('y', 'e', 'and'):
            sig = pl[j + 1] if j + 1 < n else ''
            vale = (sig in _UNIDADES and tope == 10) if w == 'y' else (j > i and (sig in _UNIDADES or sig in _DECENAS or sig in _DIECES) and tope > 1)
            if j == i or not vale:
                break
            j += 1
            continue
        if w in _CIENTO_EN and grupo < 10:
            grupo, tope = max(1, grupo) * 100, 100
        elif w in _CENTENAS and tope > 100:
            grupo, tope = grupo + _CENTENAS[w], 100
        elif w in _DECENAS and tope >= 100:
            grupo, tope = grupo + _DECENAS[w], 10
        elif w in _DIECES and tope >= 100:
            grupo, tope = grupo + _DIECES[w], 1
        elif w in _UNIDADES and tope >= 10:
            grupo, tope = grupo + _UNIDADES[w], 1
        elif w in _MIL and total % 1_000_000 == 0:
            total, grupo, tope = total + max(1, grupo) * 1000, 0, 1000
        elif w in _MILLON and grupo + total and total < 1_000_000:
            total, grupo, tope = (total + grupo) * 1_000_000, 0, 1000
        else:
            break
        j += 1
    return (total + grupo, j) if j > i else None


def _escalar(pl, palabras, valor, j, escala=None):
    """(valor, fin, dónde está «mil»/«millones») con «y medio» y los miles o millones que vengan detrás: «tres coma cinco» + «millones», «un millón» +
    «y medio», «dos y medio» + «millones», «one and a half» + «million». «y media» no: casi siempre es la hora."""
    while j < len(pl) and not (j and _corta(palabras[j - 1])):
        medio = 2 if pl[j:j + 2] == ['y', 'medio'] else 3 if pl[j:j + 3] == ['and', 'a', 'half'] else 0
        if medio and escala is None and valor < 1000 and valor == int(valor):
            valor, j = valor + 0.5, j + medio
        elif medio and escala is not None and pl[escala] in _MILLON and valor % 1_000_000 == 0:
            return valor + 500_000, j + medio, escala
        elif escala is None and valor != int(valor) and (pl[j] in _MIL or pl[j] in _MILLON):
            valor, escala, j = valor * (_MIL.get(pl[j]) or _MILLON[pl[j]]), j, j + 1
        else:
            break
    return (int(valor) if valor == int(valor) else valor), j, escala


def _sigue(pl, palabras, j):
    """¿Lo de j continúa el número («uno | y medio», «one | point five»)? Entonces «uno» no es un artículo."""
    if _corta(palabras[j - 1]):
        return False
    return (pl[j:j + 2] == ['y', 'medio'] or pl[j:j + 3] == ['and', 'a', 'half']
            or (j + 1 < len(pl) and pl[j] in _COMA and _hablado(pl, palabras, j + 1, decimal=True) is not None))


def _pct(pl, palabras, j):
    """Cuántas palabras de «por ciento» / «percent» / «per cent» / «por cento» hay en j."""
    if j >= len(pl) or (j and _corta(palabras[j - 1])):
        return 0
    if pl[j] in ('porciento', 'percent', 'porcento'):
        return 1
    return 2 if j + 1 < len(pl) and (pl[j], pl[j + 1]) in (('por', 'ciento'), ('per', 'cent'), ('por', 'cento'), ('por', 'cien')) else 0


def grupos(palabras):
    """Las cifras de una lista de palabras (con sus signos), en orden y enteras. Los artículos sueltos («un día») no cuentan."""
    palabras = [str(p) for p in palabras]
    pl = [_plegar(p) for p in palabras]
    out, i = [], 0
    while i < len(pl):
        c = cifra(palabras[i])
        moneda, letra, ingles, escala = '', False, False, None
        if c:
            valor, moneda, suf = c
            j = i + 1
            pct = suf == '%'
            original = palabras[i].strip(' .,;:!?¡¿"\'()«»“”…')
            texto = original.rstrip('%')
            if suf in ('k', 'm'):
                valor *= 1000 if suf == 'k' else 1_000_000
            elif not pct and not _corta(palabras[i]):
                while j < len(pl) and (pl[j] in _MIL or pl[j] in _MILLON):              # «200 mil», «3 millones», «200 mil millones»
                    valor *= _MIL.get(pl[j]) or _MILLON[pl[j]]
                    ingles = ingles or pl[j] in _INGLES
                    j += 1
                    if _corta(palabras[j - 1]):
                        break
                if j > i + 1:
                    escala = j - 1
                antes = j
                valor, j, escala = _escalar(pl, palabras, valor, j, escala)
                if j > i + 1:
                    ingles = ingles or 'half' in pl[antes:j]
                    texto = moneda + formato(valor, ingles)
        else:
            h = _hablado(pl, palabras, i)
            if h is None or (h[1] == i + 1 and pl[i] in _ARTICULOS and not _sigue(pl, palabras, h[1])):
                i += 1
                continue
            valor, j = h
            letra, pct = True, False
            ingles = any(w in _INGLES for w in pl[i:j])
            if j + 1 < len(pl) and pl[j] in _COMA and not _corta(palabras[j - 1]):                   # «siete coma cinco»
                d = _hablado(pl, palabras, j + 1, decimal=True)
                if d and d[0] < 100:
                    valor, j = float(f'{valor}.{d[0]}'), d[1]
            elif pl[j - 1] in _MIL or pl[j - 1] in _MILLON:
                escala = j - 1
            valor, j, escala = _escalar(pl, palabras, valor, j, escala)
            ingles = ingles or any(w in _INGLES for w in pl[i:j])
            texto = formato(valor, ingles)
        if not pct:
            n = _pct(pl, palabras, j)
            pct, j = bool(n), j + n
        out.append({'ini': i, 'fin': j, 'valor': valor, 'texto': texto + ('%' if pct else ''), 'pct': pct, 'letra': letra,
                    'escala': escala})                     # (escala: la palabra «mil» o «millones», o None)
        i = j
    return out
