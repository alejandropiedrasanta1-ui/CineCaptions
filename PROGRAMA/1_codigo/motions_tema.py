# CineCaptions · By Cinema Productions
# 1_codigo/motions_tema.py — v6.14 «Motions del tema»: si se habla de casas, se ve una casa construyéndose; si de justicia, una balanza que se inclina.
"""
Pedido del dueño: «mejora el armado Todo por ti con más motion graphics relacionados al tema que se habla». Los objetos se dibujan en
remotion/src/tema (una composición, «MotionTema»); aquí se elige cuál, en qué forma, con qué cifra y dónde. Sus fichas y sus palabras en seis idiomas:
motions_tema_lexico.py.

    proponer(bloques, perfil, mirada, estilo, idioma, …)   → las piezas del plan de la PRO, ya con su sitio (todo de una vez; lo usan las pruebas)
    planear(voz, …)            al planificar (con la IA cargada): qué objeto en qué palabra → piezas sin sitio todavía
    en_el_cuadro(plan, …)      al aplicar (con los captions y las caras ya medidos): el hueco, el tamaño y la piel del estilo; lo que no cabe no sale
    momentos(voz, idioma, …)   todo lo que se dice que tiene objeto, con su peso
    vestir_piel(pack, piel)    de la piel del estilo (edicion_pro_unisono.piel) a la de estos dibujos

Cada pieza: {'pieza': 'tema', 'tema': 'ambiente', 'capa': 'iconos', 'remotion': 'MotionTema', 'ini', 'fin', 'golpe', 'golpes', 'valores': {'objeto', 'forma', …}}. 'golpe' = el
segundo exacto en que aterriza (con su palabra): lo usa el sonido (sonido_motions._del_tema).
Se enciende con la opción `pro_motions_tema` (apagada de fábrica; «Todo por ti» la pone). Nada aquí lanza: ante un fallo, el video sale sin estos motions.
"""
from __future__ import annotations

import colorsys
import contextlib
import os
import re
from pathlib import Path

import edicion_pro_planificador as PL
import motions_tema_lexico as LX

OBJETOS = LX.OBJETOS
plegar = PL.plegar

# estilo → cómo se dibujan los objetos: acabado, gama de color, curva, grosor del trazo y borde que los separa del video (remotion/src/tema/base.tsx)
ACABADOS = {'Kinetic': ('neon', 'natural', 'rebote', 4.5, ''), 'Referencia': ('volumen', 'natural', 'suave', 0, ''), 'VIRAL': ('contorno', 'tinta', 'seca', 5, 'blanco'), 'Tema4': ('volumen', 'duo', 'rebote', 0, ''),
            'Tema5': ('contorno', 'natural', 'seca', 4, 'blanco'), 'Tema6': ('linea', 'natural', 'suave', 3.2, ''), 'Tema7': ('contorno', 'rojo', 'seca', 6, 'negro'), 'Tema8': ('volumen', 'ambar', 'suave', 0, ''),
            'Tema9': ('volumen', 'porcelana', 'suave', 0, '')}
# cada cuánto como mínimo empieza uno (s), el peso que tiene que tener y cuántos como mucho (uno cada tantos segundos de video)
RITMO = {'sobria': {'cada': 6.0, 'peso': 5.0, 'uno_cada': 7.5}, 'media': {'cada': 2.5, 'peso': 4.4, 'uno_cada': 3.7}, 'espectaculo': {'cada': 2.4, 'peso': 3.8, 'uno_cada': 3.1}}
ENTRA_S = 0.42                            # lo que el clip empieza antes de su golpe
MIN_TRAS_GOLPE_S = 1.25                   # menos que esto en pantalla no se entiende
LADO = {'v': (0.46, 0.25), 'h': (0.27, 0.17)}         # tamaño del objeto (fracción del ancho del video): el que se busca y el mínimo
# palabras que salen en cualquier video: tienen objeto, pero solo entran si no hay nada mejor cerca
COMUNES = set('''casa casas home house lar maison haus mundo world monde welt mondo gente personas people pessoas gens menschen persone social sociales social* informacion information informacao energia energy energie energia trabajo dinero money dinheiro argent geld soldi
comida comer food essen cibo comidas empresa empresas negocio negocios business entreprise azienda empresa idea ideas ideia idee ideen tierra nivel dato datos data dado dados mesa table caja box pago buscar busca search find cerca* cherch* such* producto productos product products
exito success sucesso carrera carreras estudio estudios taller talleres carreira carriere cuarto cuartos room rooms sabor equipo team saber cama bed agua water wasser eau acqua leer read banco bank banos cafe cafe trabajo cocina kitchen social* global mundial energia* resultado* results analiz* revis* encontrar such* tarjeta carte carta karte plano planos
personal caro cara expensive caro clase clases class aula aulas curso cursos course courses prueba pruebas test tests note voto derecho derechos right rights recht rechte legal* precio precios price prices preis preise consejo consejos tip tips compra compras comprar buy kauf*
amig* friend* ami amis amic* freund* gracias thank_you merci grazie danke juntos together ensemble insieme zusammen gemeinsam pareja* minuto* minute* minut* hora horas hour hours heure heures ora ore stunde stunden tiempo time tempo temps zeit segundos seconds secondi secondes sekunden reloj
empieza empezar comienza comenzar begin start_now comece comecar commence commencer iniziare inizia anfangen beginne beginnen adelante semana semanas week weeks semaine* settiman* woche wochen mes meses month months mois mese mesi monat monate fecha date data datum rutina routine noche noches night nights
noite noites nuit nuits notte notti nacht nachte momento momentos moment* historia historias story stories histoire* storia storie geschichte* recuerdo* remember* lembrar ricord* erinner* feliz felices happy happiness heureu* felice felici glucklich* color colores tono tonos colors colour* cor cores couleur* colore colori farbe farben
calidad quality qualidade qualite qualita qualitat pregunta preguntas respuesta* responde question* answer* pergunta* resposta* reponse* repond* domand* rispost* rispond* frage* antwort* pensar piensa piensas think thinking pensa penser pense pensare denken denkst mental mente mind esprit rapido rapida rapidos fast faster quick quickly
rapide* rapidement schnell* camino caminos route routes road roads weg caso casos cases cas casi fall falle evento eventos event events evenement* eventi listo error errores mistake mistakes erreur erreurs errore errori fehler evita evitar avoid evite eviter evitare vermeide vermeiden cuidado stop attention medir medida medidas metros metres metri meter
largo ancho length width escribir escribo write writing ecrire scrivere schreiben ganar gana ganamos win wins ganhar gagner gagne vincere gewinnen lograr logro* amor love loves loving amour aimer aime amore amare liebe lieben amo superar dificil dificiles difficult difficile* difficil* schwierig* sonar suenos dream dreams sonho sonhos reve reves sogno sogni traum traume
hijo hijos mama papa mom dad nino ninos kids filho filhos bambin* kind kinder parents foto fotos photo photos sol sun soleil sole sonne verano summer estate sommer ojos eyes yeux occhi augen mirada look fuerte fuertes strong forte forti fort forts stark brazo brazos arm arms segur* secur* safe safety sicur* sicher* instalar install* tecnico tecnicos
piso pisos muro paredes wall walls pared mezcla mezclar mix archivo archivos file files datei dateien fuego fire feu fuoco intens* motivacion motivation informe* report reports politic* politique* politik* video videos app apps pantalla message messages mensaje mensajes corre correr run running walk caminar tarde herramienta* tool tools kit tecnic*'''.split())


def _reg(origen):
    try:
        import registro
        registro.excepcion(origen=f'Motions del tema · {origen}')
    except Exception:
        pass


# ------------------------------------------------------------------------------------------------------------------------------ las palabras
def _w(p):
    return re.sub(r'^\W+|\W+$', '', str(p.get('word') or p.get('texto') or ''))


def _indice(lang):
    """{palabra: [(objeto, frase entera, cuántas palabras)]} y [(raíz, …)] para ese idioma (sin más idiomas: «case» son casas en italiano y un caso en inglés)."""
    if lang not in _INDICES:
        exactas, raices = {}, []
        for nombre, o in OBJETOS.items():
            for w in o['dice'].get(lang) or ():
                partes = [plegar(x) for x in w.split('_')]
                if partes[-1].endswith('*'):
                    raices.append((partes[:-1] + [partes[-1][:-1]], nombre, w))
                else:
                    exactas.setdefault(partes[0], []).append((partes, nombre, w))
        _INDICES[lang] = exactas, sorted((r for r in raices if len(r[0]) > 1 or len(r[0][0]) >= 3), key=lambda r: -len(r[0][-1]))
    return _INDICES[lang]


_INDICES = {}
_FORMAS = {}


def _casa(partes, pl, i):
    """¿Dice pl[i:] esa frase? (la última puede ser una raíz: ver _indice)"""
    return i + len(partes) <= len(pl) and all(pl[i + k] == partes[k] for k in range(len(partes)))


def buscar(pl, i, lang):
    """[(objeto, entrada del léxico, palabras que ocupa)] de lo que se dice en la posición i, lo más concreto primero."""
    exactas, raices = _indice(lang)
    out = [(n, w, len(p)) for p, n, w in exactas.get(pl[i], []) if _casa(p, pl, i)]
    vistos = {n for n, _w0, _k in out}
    for p, n, w in raices:
        if n in vistos:
            continue
        if len(p) == 1:
            ok = pl[i].startswith(p[0]) and len(pl[i]) <= len(p[0]) + 7
        else:
            ok = i + len(p) <= len(pl) and all(pl[i + k] == p[k] for k in range(len(p) - 1)) and pl[i + len(p) - 1].startswith(p[-1])
        if ok:
            out.append((n, w, len(p)))
            vistos.add(n)
    return sorted(out, key=lambda x: -x[2])


def _hechas(pl):
    """Los índices que son parte de una frase hecha («echar la casa por la ventana»): lo que nombran no está ahí."""
    texto, fuera = ' '.join(pl), set()
    pos, donde = 0, {}
    for i, w in enumerate(pl):
        donde[pos] = i
        pos += len(w) + 1
    for f in _FRASES_HECHAS:
        k = texto.find(f)
        while k >= 0:
            if k in donde and (k + len(f) == len(texto) or texto[k + len(f)] == ' '):
                fuera |= set(range(donde[k], donde[k] + len(f.split())))
            k = texto.find(f, k + 1)
    return fuera


_FRASES_HECHAS = tuple(plegar(x.strip()) for x in LX.HECHAS.split('|') if x.strip())


def _otra_cosa(palabra, entrada, pl, i):
    """«banco» con «sentarse» cerca no es el del dinero."""
    regla = LX.SI_CERCA.get(palabra) or LX.SI_CERCA.get(entrada)
    if not regla:
        return False
    if regla == '-':
        return True
    cerca = pl[max(0, i - 5):i] + pl[i + 1:i + 6]
    return any(any(c == r or (r.endswith('*') and c.startswith(r[:-1])) for c in cerca) for r in regla.split())


def _negada(voz, pl, i):
    """¿Se dice que NO? «no tengo casa» sí; «no es una moda, es una casa» no (hay coma) y «no solo casas» tampoco."""
    for k in range(i - 1, max(-1, i - 5), -1):
        if str(voz[k].get('word') or '').rstrip()[-1:] in ',.;:!?' or pl[k] in LX.PERO:
            return False
        if pl[k] in LX.NIEGA:
            return not (k + 1 < len(pl) and pl[k + 1] in LX.PERO)
    return False


# ------------------------------------------------------------------------------------------------------------------------------ de qué va
def temas_de(perfil=None, tema='', cuenta=None):
    """{tema de la biblioteca: 0–1}: lo que dicen el director o el perfil y lo que de verdad se nombra."""
    out = {}
    pf = perfil or {}
    for fuente, peso in ((tema, 1.0), (pf.get('tema'), 1.0), (pf.get('categoria') or pf.get('genero'), 0.8)):
        for k, t in enumerate(LX.TEMAS_DE.get(str(fuente or ''), ())):
            out[t] = max(out.get(t, 0.0), peso * (1.0, 0.6, 0.4)[min(2, k)])
    total = sum((cuenta or {}).values())
    for t, n in (cuenta or {}).items():
        if n >= 1.5:
            out[t] = min(1.0, out.get(t, 0.0) + 0.9 * n / max(3.0, total))
    return out


def _lengua(idioma):
    l = str(idioma or 'es')[:2].lower()
    return l if l in ('es', 'en', 'pt', 'fr', 'it', 'de') else 'es'


def _oraciones(voz):
    """A qué oración pertenece cada palabra: una cifra o una llamada de la oración de al lado no son de este objeto."""
    out, n = [], 0
    for p in voz:
        out.append(n)
        n += (str(p.get('word') or '').rstrip('»"\')')[-1:] or '_') in '.?!'
    return out


def _cifras(voz, idioma):
    """[(primera palabra, última, número escrito, unidad plegada, valor)] de lo que se dice en cifras."""
    try:
        import edicion_pro_unisono as UN
        lang = PL.idioma_de(idioma)
        return [(c['i'], c['fin_i'], str(c['numero']), plegar(c.get('unidad') or ''), UN._num(c['numero'])) for c in PL.candidatos(voz, PL.frases_de(voz), None, lang) if c['tipo'] == 'cifra'
                and not (UN._num(c['numero']) <= 9 and str(voz[c['i']].get('word') or '').rstrip()[-1:] in ',:')]      # («Dos, ponla en la sartén»: es un paso, no una cifra)
    except Exception:
        return []


DINERO = {'$': set('dolar dolares dollar dollars bucks peso pesos'.split()), '€': set('euro euros'.split()), '£': set('libra libras pound pounds'.split()), 'Q': set('quetzal quetzales'.split()), 'S/': set('sol soles'.split()), 'R$': set('real reais'.split())}


def _moneda(pl, a, b, numero=''):
    for s in ('R$', 'S/', '$', '€', '£', 'Q'):
        if s in numero:
            return s
    return next((s for s, ws in DINERO.items() if any(x in ws for x in pl[max(0, a - 1):b + 3])), '')


def _con_formato(valor, numero, moneda='', idioma='es', dicho=False):
    """Cómo cuenta esa cifra en el dibujo: {de, a, pre, pos, miles, dec}. `dicho`: la voz ya la trae en números (se respeta su punto o su coma)."""
    n = str(numero)                                                          # (dicho en letras, el planificador lo escribe «250.000»: aquí, como los captions)
    miles = (('.' if re.search(r'\d\.\d{3}', n) else ',') if dicho else '.' if idioma[:2] in ('pt', 'it', 'de', 'fr') else ',') if valor >= 1000 else ''
    dec = 0 if float(valor).is_integer() else min(2, len(('%g' % valor).split('.')[-1]))
    return {'de': 0, 'a': valor, 'pre': moneda if moneda and moneda != '€' else '', 'pos': '%' if '%' in n else ' €' if moneda == '€' else '', 'miles': miles, 'dec': dec}


def escrita(c):
    """La cifra final de _con_formato, escrita (lo que se leerá en el dibujo)."""
    e = f"{abs(c['a']):.{c['dec']}f}"
    entero, _p, d = e.partition('.')
    if c['miles']:
        entero = re.sub(r'\B(?=(\d{3})+$)', c['miles'], entero)
    return f"{c['pre']}{entero}{((',' if c['miles'] == '.' else '.') + d) if d else ''}{c['pos']}"


def momentos(voz, idioma='es', perfil=None, tema=''):
    """Todo lo que se dice que tiene objeto en la biblioteca: [{'objeto', 'i' (palabra), 't', 'dicho', 'peso', 'tema', 'k', 'cifra'?, 'n'?, …}], en orden."""
    voz = [p for p in voz or [] if _w(p) and p.get('start') is not None]
    lang = _lengua(idioma)
    pl = [plegar(_w(p)) for p in voz]
    hechas, cifras, orac = _hechas(pl), _cifras(voz, idioma), _oraciones(voz)
    crudos = []
    for i in range(len(pl)):
        if i in hechas:
            continue
        for nombre, entrada, largo in buscar(pl, i, lang):
            j = i + largo - 1
            if _otra_cosa(pl[i], entrada, pl, i):
                continue
            comun = entrada in COMUNES or pl[i] in COMUNES
            crudos.append({'objeto': nombre, 'i': j, 'i0': i, 't': float(voz[j]['start']), 'dicho': ' '.join(_w(p) for p in voz[i:j + 1]), 'entrada': entrada, 'comun': comun, 'negada': _negada(voz, pl, i)})
    cuenta = {}
    for m in crudos:                                                         # de qué se habla de verdad: las palabras concretas pesan más
        for k, t in enumerate(OBJETOS[m['objeto']]['temas']):
            cuenta[t] = cuenta.get(t, 0.0) + (0.4 if m['comun'] else 1.0) * (1.0 if not k else 0.5)
    del_video = temas_de(perfil, tema, cuenta)
    out, vistas = [], {}
    for m in crudos:
        o = OBJETOS[m['objeto']]
        suyo = max(o['temas'], key=lambda t: (del_video.get(t, 0.0), -o['temas'].index(t)))
        rep = vistas.get(m['objeto'], 0)
        vistas[m['objeto']] = rep + 1
        peso = (2.2 if m['comun'] else 4.2) + 3.0 * del_video.get(suyo, 0.0) + (0.5 if len(m['entrada']) > 9 else 0.0) - 0.9 * min(3, rep) + 1.4 * (m['entrada'] in o['dice'][lang][:2])
        k = 1.0
        if m['negada']:
            if 'anti' not in o['marcas']:
                continue
            peso += 0.8                                                      # («sin deudas»: se rompe la cadena)
        elif 'anti' in o['marcas']:
            k = 1.0 if set(pl[max(0, m['i0'] - 4):m['i0']]) & LX.QUITA else 0.2
        x = dict(m, tema=suyo, peso=peso, k=k)
        cerca = [c for c in cifras if c[0] - 3 <= m['i'] <= c[1] + 3 and orac[c[0]] == orac[m['i']]]
        if cerca:                                                            # la cifra de esa frase: la que va pegada a su palabra
            c = min(cerca, key=lambda c: min(abs(c[0] - m['i']), abs(c[1] - m['i'])))
            a, b, numero, unidad, valor = c
            pegada = a <= m['i'] <= b + 1 or m['i'] == a - 1
            if 'contable' in o['marcas'] and pegada and 2 <= valor <= 5 and '%' not in numero and not _moneda(pl, a, b, numero):
                x.update(n=int(valor), i=a, t=float(voz[a]['start']), peso=peso + 1.6)
            elif valor and valor not in (1.0,) and not (1900 <= valor <= 2100 and not unidad):
                mon = _moneda(pl, a, b, numero)
                cif = _con_formato(valor, numero, mon, idioma, any(ch.isdigit() for q in voz[a:b + 1] for ch in str(q.get('word') or '')))
                if unidad and not mon and '%' not in numero:                 # («100» · «invitados»: qué se cuenta, con la palabra que se dijo)
                    cif['unidad'] = next((_w(q) for q in voz[a:b + 2] if plegar(_w(q)) == unidad), '')
                x.update(cifra=cif, unidad=unidad, i=a, t=float(voz[a]['start']), peso=peso + 3.0, de_cifra=(a, b))
        out.append(x)
    return sorted(out, key=lambda m: m['t'])


# ------------------------------------------------------------------------------------------------------------------------------ con la IA
def _frases(voz, maximo=26):
    out = []
    for f in PL.frases_de(voz):
        for k in range(0, len(f), maximo):
            out.append(f[k:k + maximo])
    return out


def menu_para(temas, vistos=(), tope=22):
    """El menú corto que lee la IA: los objetos de los temas de este video y los que ya saltaron por su palabra. {objeto: [qué se ve, qué datos lleva]}."""
    orden = sorted(OBJETOS, key=lambda n: (-(n in vistos), -max((temas.get(t, 0.0) / (1 + k) for k, t in enumerate(OBJETOS[n]['temas'])), default=0.0)))
    elegidos = [n for n in orden if n in vistos or any(temas.get(t, 0.0) >= 0.3 for t in OBJETOS[n]['temas'])][:tope]
    return {n: [OBJETOS[n]['que'], '"forma": "palabra" (el objeto solo) | "cifra" (con el número que se dice) | "antes_despues" (pasa de mal a bien) | "crecimiento" (de pequeño a grande)'] for n in elegidos}


def _preguntar(voz, idioma, temas, vistos, al_estado=None):
    """[{'objeto', 'i', 't', 'dicho', 'forma'}] que propone la IA local. [] sin IA o si falla (siguen las reglas)."""
    try:
        import ia_texto
        fr = _frases(voz)
        menu = menu_para(temas, vistos)
        if not menu or len(voz) < 6:
            return []
        textos = [' '.join(str(voz[i].get('word') or '') for i in f) for f in fr]
        contexto = ', '.join(LX.NOMBRES[t] for t, _p in sorted(temas.items(), key=lambda x: -x[1])[:2] if t in LX.NOMBRES)
        datos = {'bloques': textos, 'menu': menu, 'iconos': [], 'contexto': contexto + '. Elige el objeto que ACTÚA lo que se dice en esa frase; la "ancla" es la palabra de la frase que lo nombra o lo explica'}
        r = ia_texto.preguntar('motions', datos, textos + sorted(menu), 'motions', 'La IA elige los motions de tu tema…', al_estado, idioma=idioma, decir='elegir los motions del tema')
        out = []
        for e in (r or {}).get('motions') or []:
            b, nombre = int(e.get('b', -1)), str(e.get('motion') or '')
            if nombre not in menu or not 0 <= b < len(fr):
                continue
            ancla = [plegar(x) for x in re.findall(r'\w+', str(e.get('ancla') or ''))]
            i = next((i for i in fr[b] if ancla and plegar(_w(voz[i])) == ancla[-1]), None) if ancla else None
            if i is None:                                                    # (la IA a veces copia la palabra cambiada: la más larga que empieza igual)
                i = next((i for i in fr[b] if ancla and len(ancla[-1]) >= 5 and plegar(_w(voz[i])).startswith(ancla[-1][:5])), None)
            if i is None:
                continue
            out.append({'objeto': nombre, 'i': i, 't': float(voz[i]['start']), 'dicho': _w(voz[i]), 'forma': str((e.get('datos') or {}).get('forma') or '')})
        return out
    except Exception:
        _reg('la IA')
        return []


# ------------------------------------------------------------------------------------------------------------------------------ cuáles van
CIERRE = set('visitanos visita llamanos llama escribenos escribe contactanos reserva reservar agenda agendar cotiza compra pide ordena inscribete registrate descarga unete ven vengan conocenos aprovecha visit call contact book order shop join register download come '
             'visite ligue reserve compre peca inscreva baixe venha appelez reservez commandez inscrivez telechargez visita chiama prenota ordina iscriviti scarica vieni besuche ruf buche bestelle melde lade komm'.split())
ANTES = set('antes before avant prima vorher'.split())
CRECE = tuple('crec grow grew cresc aument increas croit croiss augment wachs multiplic duplic triplic double triple doubl raddopp verdoppel'.split())
CONTRA = {('vs',), ('versus',), ('contra',), ('o',), ('u',), ('or',), ('ou',), ('oder',), ('oppure',), ('en', 'vez', 'de'), ('en', 'lugar', 'de'), ('instead', 'of'), ('mejor', 'que'), ('better', 'than'), ('rather', 'than'), ('melhor', 'que'), ('em', 'vez', 'de'),
          ('mieux', 'que'), ('au', 'lieu', 'de'), ('meglio', 'di'), ('invece', 'di'), ('besser', 'als'), ('statt',)}
AHORA = set('ahora despues now after agora depois maintenant apres adesso ora dopo jetzt nachher'.split())


def _forma(m, voz, pl, dur, ultimo, orac):
    """Cómo se usa el objeto en ese momento."""
    marcas = OBJETOS[m['objeto']]['marcas']
    if m.get('n'):
        return 'cuenta'
    if m.get('forma') == 'antes_despues' and 'nivel' in marcas or 'nivel' in marcas and set(pl[max(0, m['i'] - 9):m['i'] + 1]) & ANTES and set(pl[m['i']:m['i'] + 12]) & AHORA:
        return 'antes_despues'
    if m.get('cifra'):
        return 'palabra' if 'num' in marcas else 'cifra'
    if 'crece' in marcas and (m.get('forma') == 'crecimiento' or m['objeto'] != 'grafico' and any(pl[k].startswith(CRECE) and orac[k] == orac[m['i']] for k in range(max(0, m['i'] - 6), min(len(pl), m['i'] + 7)))):
        return 'crecimiento'
    if ultimo and m['t'] > 0.72 * dur and any(pl[k] in CIERRE and orac[k] == orac[m['i']] for k in range(max(0, m['i'] - 7), min(len(pl), m['i'] + 5))):
        return 'remate'
    return 'palabra'


def _ruta(voz, pl, idioma):
    """«volamos de Guatemala a Madrid»: el avión de un sitio al otro. Los sitios, los que ya sabe reconocer edicion_pro_unisono."""
    if 'avion' not in OBJETOS:
        return []
    try:
        import edicion_pro_unisono as UN
        out = []
        for m in UN.momentos(voz, idioma):
            if m['tipo'] == 'lugar' and m.get('variante') == 'ruta' and len(m['palabras']) >= 2:
                a, b = m['palabras'][0], m['palabras'][1]
                out.append({'objeto': 'avion', 'i': a, 't': m['t'][0], 't2': m['t'][1], 'dicho': m['motivo'], 'peso': 9.0, 'tema': 'viajes', 'k': 1.0, 'lugares': [x['texto'] for x in m['items'][:2]], 'forma': 'recorrido', 'i2': b})
        return out
    except Exception:
        return []


ELEGIR = set('conviene prefieres mejor elegir escoger cual better prefer choose which worth melhor prefere escolher qual mieux preferes choisir quel meglio preferisci scegliere quale besser lieber wahlen welche'.split())


def _comparan(voz, pl, cands, orac, lang):
    """«¿Casa o departamento?», «invertir en vez de ahorrar»: los dos objetos, uno contra otro (el segundo gana)."""
    out = []
    for k in range(1, len(pl) - 1):
        n = next((len(c) for c in CONTRA if tuple(pl[k:k + len(c)]) == c), 0)
        if not n or n == 1 and pl[k] in ('o', 'u') and lang not in ('es', 'it'):      # (en portugués «o» es el artículo)
            continue
        pregunta = any(orac[j] == orac[k] and ('?' in str(voz[j].get('word') or '') or pl[j] in ELEGIR) for j in range(len(pl)))
        a = next((m for m in reversed(cands) if k - 4 <= m['i'] < k and orac[m['i']] == orac[k] and not m.get('cifra') and not m.get('n')), None)
        b = next((m for m in cands if k + n <= m['i0'] <= k + n + 3 and orac[m['i']] == orac[k]), None) if a else None
        if a and b and a['objeto'] != b['objeto'] and (pregunta or not (a['comun'] or b['comun'])) and 0.2 <= b['t'] - a['t'] <= 3.2:
            out.append(dict(a, t2=max(b['t'], a['t'] + 0.45), peso=a['peso'] + b['peso'] + 1.0, forma='comparacion', partes=[(a['objeto'], a['dicho']), (b['objeto'], b['dicho'])], dicho=f"{a['dicho']} / {b['dicho']}"))
    return out


def _pasos(voz, pl, idioma, lang):
    """«Primero corta la cebolla, después la sartén y al final el plato»: cada paso con su objeto, si al menos dos lo tienen."""
    try:
        import edicion_pro_unisono as UN
        out = []
        for m in UN._pasos(voz, pl, [float(p['start']) for p in voz]):
            marcas = list(m['palabras'])[:4]
            partes, ts = [], []
            for a, z in zip(marcas, marcas[1:] + [min(len(pl), marcas[-1] + 12)]):
                h = next(((x[0], j) for j in range(a + 1, z) for x in buscar(pl, j, lang) if not _otra_cosa(pl[j], x[1], pl, j) and x[0] not in [q[0] for q in partes]), None)
                if h:
                    partes.append((h[0], _w(voz[h[1]])))
                    ts.append(float(voz[h[1]]['start']))
            if len(partes) >= 2 and ts[-1] - ts[0] < 14:
                o = OBJETOS[partes[0][0]]
                out.append({'objeto': partes[0][0], 'i': marcas[0], 't': ts[0], 't2': ts[-1], 'ts': ts, 'dicho': ' → '.join(p[1] for p in partes), 'peso': 8.0 * len(partes), 'tema': o['temas'][0], 'k': 1.0, 'comun': False, 'forma': 'pasos', 'partes': partes})
        return out
    except Exception:
        _reg('los pasos')
        return []


PRESENTA = ('mi nombre es', 'me llamo', 'my name is', 'i am', 'meu nome e', 'me chamo', 'je m appelle', 'je mappelle', 'mon nom est', 'mi chiamo', 'il mio nome e', 'ich heisse', 'mein name ist', 'yo soy', 'soy', 'im')
OFICIO = ('carrera de', 'estudio', 'soy', 'trabajo como', 'trabajo en', 'profesion', 'i study', 'im a', 'i am a', 'work as', 'degree in', 'major in', 'estudo', 'curso de', 'sou', 'j etudie', 'je suis', 'studio', 'sono', 'ich studiere', 'ich bin')


def _con_mayuscula(voz, i, tope=3):
    out = []
    for j in range(i, min(len(voz), i + tope)):
        w = _w(voz[j])
        if not w[:1].isupper():
            break
        out.append(w)
        if str(voz[j].get('word') or '').rstrip()[-1:] in '.,;:!?':
            break
    return out


def _presenta(voz, pl, idioma):
    """«Mi nombre es Isabel Palma… estudio la carrera de Ingeniería Ambiental»: su gafete, con lo que DIJO (nada inventado)."""
    for i in range(len(pl)):
        f = next((f for f in PRESENTA if pl[i:i + len(f.split())] == f.split()), None)
        if not f:
            continue
        j = i + len(f.split())
        nombre = _con_mayuscula(voz, j, 3)
        if not nombre or f in ('soy', 'yo soy', 'i am', 'im') and len(nombre) < 2:
            continue
        oficio = ''
        for k in range(j, min(len(pl), j + 22)):
            o = next((o for o in OFICIO if pl[k:k + len(o.split())] == o.split()), None)
            if o and float(voz[k]['start']) - float(voz[j]['start']) < 6.0:
                ini = next((q for q in range(k + len(o.split()), min(len(pl), k + len(o.split()) + 4)) if _w(voz[q])[:1].isupper()), None)
                oficio = ' '.join(_con_mayuscula(voz, ini, 3)) if ini is not None else ''
                if oficio:
                    break
        return [{'objeto': 'gafete', 'i': j, 't': float(voz[j]['start']), 'dicho': ' '.join(nombre), 'peso': 8.6, 'tema': 'educacion', 'k': 1.0, 'comun': False, 'nombre': ' '.join(nombre), 'oficio': oficio}]
    return []


def planear(voz, idioma='es', perfil=None, mirada=None, duracion=None, densidad='media', tema='', direccion=None, vetado=(), con_ia=False, al_estado=None):
    """Los motions del tema de este video, sin sitio todavía: qué objeto, en qué palabra, con qué cifra y en qué forma."""
    voz = [p for p in voz or [] if _w(p) and p.get('start') is not None]
    if len(voz) < 3:
        return []
    d = direccion or {}
    if d.get('callado') or 'triste' in str(d.get('tono') or '') or ((mirada or {}).get('oido') or {}).get('emocion') == 'triste':
        return []                                                            # (lo que se cuenta es una pena: silencio)
    R, dur = RITMO.get(densidad, RITMO['media']), float(duracion or voz[-1].get('end') or voz[-1]['start'])
    pl = [plegar(_w(p)) for p in voz]
    import semantica
    cands = semantica.afinar(momentos(voz, idioma, perfil, tema), voz, idioma)      # (la frase entera, si su IA está en este equipo: fuera lo que solo era la palabra)
    cuenta = {}
    for m in cands:
        cuenta[m['tema']] = cuenta.get(m['tema'], 0.0) + (0.4 if m['comun'] else 1.0)
    temas = temas_de(perfil, tema, cuenta)
    if con_ia:
        for e in _preguntar(voz, idioma, temas, {m['objeto'] for m in cands}, al_estado):
            igual = next((m for m in cands if m['objeto'] == e['objeto'] and abs(m['t'] - e['t']) < 1.6), None)
            if igual:
                igual.update(peso=igual['peso'] + 2.4, forma=e['forma'], ia=True)
            elif not (_negada(voz, pl, e['i']) and 'anti' not in OBJETOS[e['objeto']]['marcas']) and e['i'] not in _hechas(pl):
                suyo = max(OBJETOS[e['objeto']]['temas'], key=lambda t: temas.get(t, 0.0))
                cands.append(dict(e, tema=suyo, peso=4.6 + 1.5 * temas.get(suyo, 0.0), k=1.0, ia=True, comun=False))
    orac = _oraciones(voz)
    cands += _comparan(voz, pl, sorted(cands, key=lambda m: m['t']), orac, _lengua(idioma)) + _pasos(voz, pl, idioma, _lengua(idioma)) + _ruta(voz, pl, idioma) + _presenta(voz, pl, idioma)
    cands = [m for m in cands if m['objeto'] not in (d.get('evita') or ())]      # (v6.15: lo que ya dibuja otra propuesta: todo_por_ti._completar lo trae si esta se queda corta)
    for m in cands:
        m['p'] = m['peso'] + (1.4 if m['t'] < 4.5 else 0.0) + (0.9 if m['t'] > 0.78 * dur else 0.0) + _de_la_mirada(m, mirada)
    van = []

    def cabe(m, cada):
        return all(abs(m['t'] - x['t']) >= cada for x in van) and not any(a - ENTRA_S < m['t'] < b for a, b in vetado) and dur - m['t'] >= MIN_TRAS_GOLPE_S - 0.1

    def repite(m):
        orden = sorted(van + [m], key=lambda x: x['t'])
        j = orden.index(m)
        vecinos = orden[max(0, j - 2):j] + orden[j + 1:j + 3]
        return any(x['objeto'] == m['objeto'] for x in vecinos) or sum(x['objeto'] == m['objeto'] for x in van) >= 1 + int(dur // 45)
    # los que más suman sin apretarse (no el más fuerte primero: «carrera» en el 7,3 dejaba fuera «Ingeniería Ambiental» en el 8,2)
    en_orden = sorted((m for m in cands if m['p'] >= R['peso'] and cabe(m, 0.0)), key=lambda m: m['t'])
    mejor = []                                                               # [(suma, camino)] acabando en cada candidato
    for j, m in enumerate(en_orden):
        previos = [mejor[i] for i in range(j) if m['t'] - (en_orden[i].get('t2') or en_orden[i]['t']) >= R['cada'] and all(x['objeto'] != m['objeto'] for x in mejor[i][1][-3:])]
        s, camino = max(previos, key=lambda x: x[0], default=(0.0, []))
        mejor.append((s + m['p'] - 0.55 * R['peso'], camino + [m]))
    for m in max(mejor, key=lambda x: x[0], default=(0.0, []))[1]:
        if not repite(m):
            van.append(m)
    while len(van) > max(1, int(round(dur / R['uno_cada']))):               # (con respiros: se va el que menos dice)
        van.remove(min(van, key=lambda m: m['p']))
    van.sort(key=lambda m: m['t'])
    out = []
    for n, m in enumerate(van):
        o = OBJETOS[m['objeto']]
        forma = m['forma'] if m.get('forma') in ('recorrido', 'comparacion', 'pasos') else _forma(m, voz, pl, dur, n == len(van) - 1, orac)
        if forma == 'antes_despues':                                         # (la cortina pasa con «ahora», si se dice)
            m['t2'] = next((float(voz[k]['start']) for k in range(m['i'], min(len(pl), m['i'] + 12)) if pl[k] in AHORA and 0.5 <= float(voz[k]['start']) - m['t'] <= 4.0), None)
        g0 = m['t']
        ini = max(0.0, g0 - ENTRA_S)
        sigue = van[n + 1]['t'] - ENTRA_S if n + 1 < len(van) else dur
        largo = o['dur'] + {'antes_despues': 0.9, 'recorrido': 0.6, 'cifra': 0.3, 'cuenta': 0.3, 'crecimiento': 0.5, 'remate': 0.6}.get(forma, 0.0)
        fin = min(dur, sigue - 0.05, max(g0 + largo, (m.get('t2') or 0.0) + 1.3))
        if fin - g0 < MIN_TRAS_GOLPE_S - 0.1:
            continue
        ecos = [g0 + x for x in o['ecos']] if forma in ('palabra', 'cifra', 'remate') else [g0 + 0.17 * x for x in range(1, m.get('n') or 1)] if forma == 'cuenta' else [m.get('t2') or g0 + 0.95] if forma == 'antes_despues' else m['ts'][1:] if m.get('ts') else [m['t2']] if m.get('t2') else [g0 + 0.18, g0 + 0.48] if forma == 'crecimiento' else []
        v = {'objeto': m['objeto'], 'forma': forma, 'k': m.get('k', 1.0), 'v': _datos(m, voz, pl, idioma)}
        if m.get('n'):
            v['n'] = m['n']
        if m.get('cifra'):
            if 'num' in o['marcas']:
                v['v']['num'] = escrita(m['cifra']) + (' m²' if m['objeto'] == 'plano' else '')
            else:
                v['cifra'] = m['cifra']
        if m.get('partes') and forma in ('comparacion', 'pasos'):
            v['partes'] = [{'objeto': ob, 'v': _datos(dict(m, objeto=ob, nombre=None, lugares=None), voz, pl, idioma), 'rotulo': dich.capitalize()[:16]} for ob, dich in m['partes']]
        if forma == 'remate':
            v['rotulo'] = _rotulo(voz, pl, m['i'])
        if forma == 'cifra' and not v.get('cifra'):
            v['forma'] = 'palabra'
        out.append({'pieza': 'tema', 'tema': m['tema'], 'capa': 'iconos', 'remotion': 'MotionTema', 'ini': round(ini, 3), 'fin': round(fin, 3), 'golpe': round(g0, 3), 'golpes': [round(x, 3) for x in [g0, *ecos] if x < fin - 0.15],
                    'valores': v, 'motivo': f"{m['objeto']}: «{m['dicho']}»", 'ia': bool(m.get('ia')), '_dicho': m['dicho'], '_i': m['i'], '_peso': m['peso']})
    return _variar(out, voz, pl, orac, densidad, _lengua(idioma))


# --- más formas de usar un objeto (remotion/src/tema/formas.tsx): pocas por video y cada una, una vez
VARIAS = {'sobria': 1, 'media': 3, 'espectaculo': 5}
SINO = {'es': {'sino', 'ahora'}, 'en': {'but', 'now'}, 'pt': {'mas', 'agora'}, 'fr': {'mais', 'maintenant'}, 'it': {'ma', 'adesso'}, 'de': {'sondern', 'jetzt'}}      # («más» y «mais» son otra cosa en otro idioma)
TODO = set('todo todos toda todas muchos muchas miles cientos all every many thousands hundreds tudo muitos muitas milhares tous toutes beaucoup milliers tutti tutte tanti migliaia alle viele tausende'.split())
MAS = ('expand', 'expans', 'multiplic', 'crec', 'grow', 'cresc', 'augment', 'aument', 'escal', 'scale', 'croi', 'espand', 'wachs', 'verbreit', 'etend')
FLOJAS = set('''que como para pero porque cuando donde este esta esto esos esas estos estas tiene tienes tener hacer hace haces hago puede puedes quiero quieres necesitas necesito sobre desde hasta entre
with that this your you have what when where they them from into about just like need want does pour avec dans mais vous nous cette sono come quando questo questa della delle nicht dass eine einen
wird haben fazer voce isso essa para mais muito mucho mucha seguir'''.split())


def _corta(x, n=12):
    x = str(x or '').strip(' .,;:!?¿¡«»"')
    return x if 0 < len(x) <= n else ''


def _variar(piezas, voz, pl, orac, densidad, lang):
    """Que no todas hagan lo mismo: según lo que se dice, el objeto sale de un letrero que cambia de palabra, la palabra se vuelve el objeto, llega en piezas…
    Los que dependen de dónde está la persona (manos, gesto, arco, muro) se proponen aquí (`_quiere`) y se confirman al colocarlos."""
    quedan, usadas = VARIAS.get(densidad, 3), set()

    def libre(p, antes):
        k = piezas.index(p)
        return p['ini'] - antes >= (piezas[k - 1]['fin'] + 0.1 if k else 0.0)

    def pon(p, forma, **v):
        nonlocal quedan
        p['valores'].update(forma=forma, **v)
        usadas.add(forma)
        quedan -= 1
    for p in piezas:                                                             # lo que pide la frase
        v, i = p['valores'], p['_i']
        if quedan <= 0 or v['forma'] != 'palabra' or v.get('v') or v.get('cifra') or v.get('n') or v.get('k', 1.0) < 1.0 or 'ancho' in OBJETOS[v['objeto']]['marcas']:
            continue
        suyas = [j for j in range(len(pl)) if orac[j] == orac[i]]
        k = next((j for j in suyas if pl[j] in SINO[lang] and 0 < i - j <= 5), None)
        x = next((j for j in reversed(suyas) if k is not None and k - 5 <= j < k and len(pl[j]) >= 4 and pl[j] not in FLOJAS and pl[j] not in LX.NIEGA), None)
        if 'letrero' not in usadas and x is not None and _corta(_w(voz[x])) and _corta(p['_dicho']) and 0.5 <= p['golpe'] - float(voz[x]['start']) <= 3.0 and libre(p, p['golpe'] - float(voz[x]['start'])):
            t0, t1 = float(voz[x]['start']), p['golpe']
            pon(p, 'letrero', texto=_w(voz[x]).capitalize(), texto2=p['_dicho'].capitalize())
            p.update(ini=round(max(0.0, t0 - ENTRA_S), 3), golpe=round(t0, 3), golpes=[round(t0, 3), round(t1, 3)])
            continue
        crece = next((j for j in suyas if abs(j - i) <= 5 and pl[j].startswith(MAS) and -1.2 <= float(voz[j]['start']) - p['golpe'] <= 0.8), None)
        if 'repite' not in usadas and crece is not None and _corta(_w(voz[crece])) and libre(p, max(0.0, p['golpe'] - float(voz[crece]['start']))):
            t = float(voz[crece]['start'])                                       # (lo que se lee es lo que se está diciendo: aterriza en ESA palabra)
            pon(p, 'repite', texto=_w(voz[crece]).lower())
            p.update(ini=round(max(0.0, min(p['ini'], t - ENTRA_S)), 3), golpe=round(t, 3), golpes=[round(t, 3)])
            continue
        junto = next((j for j in suyas if 0 < i - j <= 3 and pl[j] in TODO), None)
        if junto is not None:
            frase = ' '.join(_w(q) for q in voz[junto:i + 1])
            if 'arco' not in usadas and len(frase) <= 24 and p['golpe'] - float(voz[junto]['start']) <= 1.6:
                pon(p, 'arco', texto=frase.lower())
            elif 'muro' not in usadas:
                pon(p, 'muro', otros=[n for n, o in OBJETOS.items() if n != v['objeto'] and set(o['temas']) & set(OBJETOS[v['objeto']]['temas']) and 'ancho' not in o['marcas']][:2])
    # y lo que queda, a los de más peso que siguen siendo «el objeto y ya»
    sueltas = sorted((p for p in piezas if p['valores']['forma'] == 'palabra' and not any(p['valores'].get(k) for k in ('v', 'cifra', 'n')) and p['valores'].get('k', 1.0) >= 1.0 and 'ancho' not in OBJETOS[p['valores']['objeto']]['marcas']), key=lambda p: -p['_peso'])
    turno = ['gesto', 'sombra'] + (['palabra_objeto', 'delante'] if densidad == 'espectaculo' else [])       # (la palabra ya está en el caption: solo a lo grande)
    for p in sueltas:
        if quedan <= 0 or not turno:
            break
        una = _corta(p['_dicho'], 11) if ' ' not in p['_dicho'] else ''
        for f in list(turno):
            if f == 'palabra_objeto' and not (una and len(una) >= 4 and p['fin'] - p['golpe'] >= 2.0) or f == 'delante' and not una or f == 'gesto' and not libre(p, 0.42):
                continue
            turno.remove(f)
            pon(p, f, **({'texto': una.lower()} if f in ('palabra_objeto', 'delante') else {}))
            if f == 'gesto':
                p['ini'] = round(max(0.0, p['ini'] - 0.42), 3)
            break
    return piezas


ROTULOS = {'es': {'periodico': ('Extra', ''), 'en_vivo': ('En vivo', ''), 'cartel': ('Se vende', 'Vendido'), 'tienda': ('Abierto', ''), 'mesa': ('Reserva', ''), 'receta': ('Receta', ''), 'firma': ('Contrato', '')}, 'en': {'periodico': ('Extra', ''), 'en_vivo': ('Live', ''), 'cartel': ('For sale', 'Sold'), 'tienda': ('Open', ''), 'mesa': ('Reserved', ''), 'receta': ('Recipe', ''), 'firma': ('Contract', '')},
           'pt': {'periodico': ('Extra', ''), 'en_vivo': ('Ao vivo', ''), 'cartel': ('À venda', 'Vendido'), 'tienda': ('Aberto', ''), 'mesa': ('Reserva', ''), 'receta': ('Receita', ''), 'firma': ('Contrato', '')}, 'fr': {'periodico': ('Extra', ''), 'en_vivo': ('En direct', ''), 'cartel': ('À vendre', 'Vendu'), 'tienda': ('Ouvert', ''), 'mesa': ('Réservé', ''), 'receta': ('Recette', ''), 'firma': ('Contrat', '')},
           'it': {'periodico': ('Extra', ''), 'en_vivo': ('In diretta', ''), 'cartel': ('Vendesi', 'Venduto'), 'tienda': ('Aperto', ''), 'mesa': ('Riservato', ''), 'receta': ('Ricetta', ''), 'firma': ('Contratto', '')}, 'de': {'periodico': ('Extra', ''), 'en_vivo': ('Live', ''), 'cartel': ('Zu verkaufen', 'Verkauft'), 'tienda': ('Offen', ''), 'mesa': ('Reserviert', ''), 'receta': ('Rezept', ''), 'firma': ('Vertrag', '')}}


def _datos(m, voz, pl, idioma):
    """Los textos cortos que el objeto lleva escritos en su dibujo (siempre los de un objeto de verdad: el cartel, el contrato) y su moneda."""
    out = {}
    a, b = ROTULOS.get(_lengua(idioma), {}).get(m['objeto'], ('', ''))
    if a:
        out['texto'] = a
    if m.get('nombre'):
        out.update(texto=m['nombre'], texto2=m.get('oficio') or '')
    if m['objeto'] == 'cartel':
        if any(w.startswith(('rent', 'alquil', 'alug', 'affit', 'miet', 'louer', 'vermiet')) for w in pl[max(0, m['i'] - 2):m['i'] + 2]):
            out['texto'] = _w(voz[m['i']]).capitalize()
        elif any(w.startswith(('vendid', 'vendimos', 'sold', 'vendu', 'verkauft')) for w in pl[max(0, m['i'] - 2):m['i'] + 3]):
            out['texto2'] = b
    if m['objeto'] == 'balanza' and any(w.startswith(('ambient', 'environ', 'umwelt', 'natur', 'climat')) for w in pl[max(0, m['i'] - 4):m['i'] + 7]):
        out['items'] = ['gente']
    mon = _moneda(pl, max(0, m['i'] - 6), m['i'] + 6)
    if mon:
        out['moneda'] = mon
    if m.get('lugares'):
        out['lugares'] = m['lugares']
    return out


def _rotulo(voz, pl, i):
    """La llamada del final en 1–3 palabras DICHAS («Reserva hoy»)."""
    aqui = float(voz[i]['start'])
    k = next((k for k in range(max(0, i - 7), min(len(pl), i + 5)) if pl[k] in CIERRE and -2.5 <= float(voz[k]['start']) - aqui <= 0.4), None)      # (dichas en ese momento)
    if k is None:
        return ''
    out = [_w(voz[k])]
    for j in range(k + 1, min(len(pl), k + 3)):
        if str(voz[j - 1].get('word') or '').rstrip()[-1:] in ',.;:!?' or len(' '.join(out)) > 11 or float(voz[j]['start']) - aqui > 0.6:
            break
        out.append(_w(voz[j]))
    while len(out) > 1 and len(plegar(out[-1])) <= 3 and plegar(out[-1]) not in ('hoy', 'now', 'ya', 'us', 'me'):
        out.pop()
    return ' '.join(out).capitalize()


def _de_la_mirada(m, mirada):
    """Lo que vio la IA: baja donde la imagen ya lo cuenta (o ya enseña ese objeto) y sube donde pide un motion."""
    if not mirada:
        return 0.0
    try:
        import mirada as MI
        s = -30.0 if MI.silencio(mirada, m['t'] - 0.3, m['t'] + 1.6) else 0.0
        x = MI.en(mirada, m['t']) or {}
        s += 1.0 if x.get('pide') == 'motion' else 0.0
        s += 0.8 if any(abs(float(t) - m['t']) < 1.2 for t in (mirada.get('destacar') or [])[:6]) else 0.0
        if x.get('ensena'):                                                  # (se está enseñando la casa de verdad: la dibujada sobra)
            lo = {plegar(w) for w in str(x['ensena']).split()}
            s -= 4.0 if lo & {plegar(w.rstrip('*')) for w in OBJETOS[m['objeto']]['dice'].get('es') or ()} else 0.8
        return s - (0.8 if x.get('texto') else 0.0)
    except Exception:
        return 0.0


# ------------------------------------------------------------------------------------------------------------------------------ dónde y cómo se ven
def oscuro(h, q=0.72):
    r, g, b = (int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
    hh, ll, s = colorsys.rgb_to_hls(r, g, b)
    return '#%02X%02X%02X' % tuple(round(255 * x) for x in colorsys.hls_to_rgb(hh, ll * q, s))


def vestir_piel(pack, piel):
    ac, gama, curva, grosor, recorte = ACABADOS.get(str(pack or '').split(' · ')[0], ACABADOS['Referencia'])
    p = dict(piel, acabado=ac, gama=gama, curva=curva, grosor=grosor, recorte=recorte)
    if gama == 'porcelana':
        p['c1'], p['c2'] = '#FFFFFF', '#D9DCE3'
    if gama == 'rojo':
        p['c1'], p['c2'] = '#E2061F', oscuro('#E2061F')
    return p


ANCHAS = {'palabra_objeto': 1.25, 'sombra': 1.25, 'delante': 1.15, 'cifra': 1.9, 'recorrido': 1.9, 'crecimiento': 1.65, 'comparacion': 1.5, 'pasos': 2.1}         # ancho / alto del hueco de cada forma


def sitio(forma, n, ini, fin, bloques, caras, W, H, mirada=None, evita=(), ancho15=False, cuerpo=None):
    """[x, y, ancho, alto] (px) del hueco: bajo el caption, entre la barbilla y el caption, sobre la cabeza o al lado; el mayor que no toque una cara, lo que
    se enseña ni un caption de ese tramo. None si no cabe a un tamaño que se vea."""
    import zona_segura as ZS
    vert = H > W * 1.05
    lo, hi = ZS.limites_y(W, H, (0.05, 0.95))
    x0, x1 = (0.05, 0.95) if vert else (0.03, 0.97)
    quiere, minimo = LADO['v' if vert else 'h']
    prop = 1.5 if ancho15 else ANCHAS.get(forma) or {2: 1.75, 3: 2.4}.get(min(3, n or 1), 1.0) if ancho15 or forma in ANCHAS or forma == 'cuenta' else 1.0
    suyos = [b for b in bloques or [] if b['ini'] < fin - 0.08 and ini + 0.1 < b['fin']]
    arriba, abajo = min((b['arriba'] for b in suyos), default=0.62), max((b['abajo'] for b in suyos), default=0.62)
    tapado = [tuple(c) for c in caras] + [tuple(c) for c in evita]
    cab = min((c[1] for c in caras), default=None)
    barb = max((c[3] for c in caras if c[1] < arriba), default=lo)
    zonas = [('abajo', x0, abajo + 0.012, x1, hi, 0.05), ('medio', x0, max(lo, barb + 0.012), x1, arriba - 0.012, 0.03), ('arriba', x0, lo, x1, min(arriba - 0.012, (cab if cab is not None else arriba) - 0.015), 0.0)]
    if caras:
        c0, c1 = min(c[0] for c in caras), max(c[2] for c in caras)
        zonas += [('izquierda', x0, lo, c0 - 0.015, arriba - 0.012, -0.02), ('derecha', c1 + 0.015, lo, x1, arriba - 0.012, -0.02)]
        if not vert:                                                         # apaisado: al lado de la persona, también a la altura del caption si este no llega
            zonas += [('izquierda', x0, lo, c0 - 0.03, abajo if not suyos else arriba - 0.02, 0.04), ('derecha', c1 + 0.03, lo, x1, abajo if not suyos else arriba - 0.02, 0.04)]
    huecos = {}
    for m in (mirada or {}).get('momentos') or []:
        if m['fin'] > ini and m['ini'] < fin:
            for k, q in (m.get('huecos') or {}).items():
                huecos[k] = min(huecos.get(k, 1.0), float(q))
    mejor = _busca_hueco(cuerpo, prop, quiere, minimo, (x0 - 0.02, lo, x1 + 0.02, hi), tapado, [(b['arriba'], b['abajo']) for b in suyos], huecos, W, H) if cuerpo is not None else None
    for nombre, zx0, zy0, zx1, zy1, gusta in zonas:
        an, al = (zx1 - zx0) * W, (zy1 - zy0) * H
        if an <= 0 or al <= 0:
            continue
        alto = min(al, an / prop, quiere * W * (1.0 if prop == 1.0 else 0.82))
        if alto * (1.0 if prop == 1.0 else 1.12) < minimo * W * (1.0 if prop == 1.0 else 0.8):
            continue
        ancho = alto * prop
        cy0 = zy0 * H if nombre == 'abajo' else zy1 * H - alto if nombre in ('medio', 'arriba') else min(zy1 * H - alto, max(zy0 * H, (0.32 if vert else 0.42) * H - alto / 2))
        cx = (zx0 + zx1) / 2 * W
        opciones = [cx - ancho / 2]
        if nombre in ('abajo', 'medio', 'arriba'):
            opciones += [zx0 * W, zx1 * W - ancho]
        for j, x in enumerate(opciones):
            caja = (x / W, cy0 / H, (x + ancho) / W, (cy0 + alto) / H)
            if any(caja[0] < c[2] and c[0] < caja[2] and caja[1] < c[3] and c[1] < caja[3] for c in tapado):
                continue
            nota = 1.6 * min(1.0, alto / (quiere * W)) - 1.1 * _tapa_cuerpo(cuerpo, caja) + gusta + 0.25 * huecos.get('abajo' if nombre in ('abajo', 'medio') else nombre, 0.5) - 0.06 * (j > 0)
            if mejor is None or nota > mejor[0]:
                mejor = nota, [x, cy0, ancho, alto], nombre
    return (mejor[1], mejor[2]) if mejor else None


def _busca_hueco(cuerpo, prop, quiere, minimo, marco, tapado, captions, huecos, W, H):
    """Con la silueta de la persona (ya con el zoom de la cámara), el sitio más GRANDE que no le toca el pelo, los hombros ni las manos."""
    import numpy as np
    h, w = cuerpo.shape
    suma = np.zeros((h + 1, w + 1), np.float64)
    suma[1:, 1:] = cuerpo.cumsum(0).cumsum(1)
    mejor, tope = None, quiere * W * (1.0 if prop == 1.0 else 0.82)
    for k in range(9):
        alto = tope + (minimo * W * (1.0 if prop == 1.0 else 0.8) - tope) * k / 8.0
        a, b = alto * prop / W, alto / H
        if a > marco[2] - marco[0] or b > marco[3] - marco[1]:
            continue
        for i in range(9):
            x = marco[0] + (marco[2] - marco[0] - a) * i / 8.0
            for j in range(15):
                y = marco[1] + (marco[3] - marco[1] - b) * j / 14.0
                if any(x < c[2] and c[0] < x + a and y < c[3] and c[1] < y + b for c in tapado) or any(y < z + 0.01 and t - 0.01 < y + b for t, z in captions):
                    continue
                r0, r1, c0, c1 = int(y * h), min(h, int((y + b) * h) + 1), int(max(0.0, x) * w), min(w, int((x + a) * w) + 1)
                pisa = (suma[r1, c1] - suma[r0, c1] - suma[r1, c0] + suma[r0, c0]) / max(1, (r1 - r0) * (c1 - c0))
                if pisa > 0.07:
                    continue
                nombre = 'abajo' if captions and y >= max(z for _t, z in captions) else 'izquierda' if x + a / 2 < 0.4 else 'derecha' if x + a / 2 > 0.6 else 'medio'
                nota = 1.6 * alto / (quiere * W) - 5.0 * pisa - 0.35 * abs(y + b / 2 - 0.34) + 0.25 * huecos.get('abajo' if nombre == 'medio' else nombre, 0.5) + 0.05
                if mejor is None or nota > mejor[0]:
                    mejor = nota, [x * W, y * H, alto * prop, alto], nombre
    return mejor


DETRAS_MAX = 2                               # recortar a la persona cuesta: como mucho estos por video


def _detras(cuerpo, arriba, W, H, prop=1.5, evita=()):
    """El hueco por DETRÁS de la persona, encima del caption: el objeto ancho (el puente) cruza casi todo el cuadro; los demás asoman grandes tras el
    hombro o la cabeza, con lo principal a la vista. None si apenas se vería."""
    import zona_segura as ZS
    if cuerpo is None:
        return None
    lo = ZS.limites_y(W, H, (0.05, 0.95))[0]
    libre = (arriba - 0.012 - lo) * H

    def tapa(x, y, a, b):
        return _tapa_cuerpo(cuerpo, (x / W, y / H, (x + a) / W, (y + b) / H))
    if prop > 1.2:
        alto = min(0.94 * W / prop, 0.62 * H, libre)
        ancho = alto * prop
        x, y = (W - ancho) / 2.0, (arriba - 0.012) * H - alto
        return [x, y, ancho, alto] if ancho >= 0.5 * W and tapa(x, y, ancho, alto) < 0.5 else None
    mejor = None
    for k in (0.62, 0.56, 0.5, 0.45) if H > W else (0.36, 0.32, 0.28):
        l = min(k * W, libre)
        for i in range(9):
            for j in range(7):
                x, y = 0.02 * W + (0.96 * W - l) * i / 8.0, lo * H + (libre - l) * j / 6.0
                caja = (x / W, y / H, (x + l) / W, (y + l) / H)
                if any(caja[0] < c[2] and c[0] < caja[2] and caja[1] < c[3] and c[1] < caja[3] for c in evita):
                    continue
                t, centro = tapa(x, y, l, l), tapa(x + 0.22 * l, y + 0.22 * l, 0.56 * l, 0.56 * l)
                if t <= 0.34 and centro <= 0.25 and (mejor is None or l * (1 - t) > mejor[0]):
                    mejor = l * (1 - t), [x, y, l, l]
    return mejor[1] if mejor else None


def _sobre_la_cabeza(cuerpo, caras, techo, W, H):
    """El hueco de un texto en arco alrededor de la cabeza: la banda del arco no toca pelo ni hombros. None si no cabe."""
    import zona_segura as ZS
    if cuerpo is None or not caras or H <= W:
        return None
    import numpy as np
    lo = ZS.limites_y(W, H, (0.05, 0.95))[0]
    cx = sum(c[0] + c[2] for c in caras) / (2.0 * len(caras))
    h, w = cuerpo.shape
    for k in (0.96, 0.88, 0.8, 0.72):
        an = k * W
        R = 0.43 * an
        x = min(max(0.02 * W, cx * W - an / 2), 0.98 * W - an)
        for y in np.linspace(lo * H, max(lo * H, min(c[1] for c in caras) * H - 0.12 * an), 5):
            al = 0.25 * an * 0.62 + R + 0.05 * an
            cy, ox = y + 0.25 * an * 0.62 + R + 0.03 * an, x + an / 2
            if y + al > techo * H - 8:
                continue
            pts = [(ox + r * R * np.cos(a), cy - r * R * np.sin(a)) for a in np.linspace(0.12, np.pi - 0.12, 15) for r in (0.98, 1.14, 1.32)]
            if np.mean([cuerpo[min(h - 1, max(0, int(b / H * h))), min(w - 1, max(0, int(a / W * w)))] for a, b in pts]) < 0.04:
                return [float(x), float(y), float(an), float(al)], 'en arco sobre su cabeza'
    return None


def _entre_las_manos(manos, techo, caras, W, H):
    """Lo que sostiene con las dos manos abiertas: en medio, sin taparlas y sin llegar a la barbilla ni al caption."""
    a, b = sorted(manos, key=lambda q: q[0])
    x0, x1, cy = a[2], b[0], (a[1] + a[3] + b[1] + b[3]) / 4.0
    arriba, abajo = max([c[3] + 0.02 for c in caras], default=0.1), techo - 0.012
    l = min((x1 - x0) * W * 1.04, (abajo - arriba) * H)
    if l < 0.2 * W:
        return None
    y = min(abajo * H - l, max(arriba * H, cy * H - l / 2))
    return [(x0 + x1) / 2 * W - l / 2, y, l, l], 'entre sus manos'


def _tapa_cuerpo(cuerpo, caja):
    """Cuánto de la caja cae sobre la persona (0–1; el centro del cuerpo, donde están las manos, cuenta doble). `cuerpo` = su silueta en pequeño."""
    if cuerpo is None:
        return 0.0
    try:
        h, w = cuerpo.shape
        trozo = cuerpo[max(0, int(caja[1] * h)):max(1, int(round(caja[3] * h))), max(0, int(caja[0] * w)):max(1, int(round(caja[2] * w)))]
        return float(trozo.mean()) if trozo.size else 0.0
    except Exception:
        return 0.0


def _dice_cifra(bloques, m_ini, golpe, cifra):
    """¿El caption de ese momento ya enseña esa cifra EN NÚMEROS? (entonces el dibujo no la repite al lado)"""
    digitos = re.sub(r'\D', '', escrita(cifra))
    for b in bloques or []:
        if b['ini'] - 0.1 <= golpe < b['fin']:
            return digitos in re.sub(r'\D', '', ' '.join(str(x[0]) for x in b.get('palabras') or []))
    return False


def colocar(piezas, bloques, caras_de, W, H, piel, mirada=None, cuerpo_de=None, recorte_de=None, a_cuadro=None, textos=()):
    """Les da su hueco y la piel del estilo. Lo que no cabe se queda fuera."""
    out, detras = [], 0
    for p in piezas:
        v = p['valores']
        if v.get('cifra') and v['forma'] == 'cifra' and _dice_cifra(bloques, p['ini'], p['golpe'], v['cifra']):
            v['forma'] = 'palabra'
        objetos = [m['objeto'] for m in (mirada or {}).get('momentos') or [] if m.get('objeto') and m['ini'] < p['fin'] and p['ini'] < m['fin']]
        objetos += [a_cuadro(c, p['golpe']) if a_cuadro else c for c in textos]        # (los subtítulos o el rótulo que el video ya traía: textos_imagen)
        caras = [tuple(c[:4]) for c in caras_de(p['ini'], p['fin'])]
        cuerpo = cuerpo_de(p['ini'], p['fin']) if cuerpo_de else None
        ancho = 'ancho' in OBJETOS[v['objeto']]['marcas'] and v['forma'] in ('palabra', 'remate')
        techo = min((b['arriba'] for b in bloques or [] if b['ini'] < p['fin'] - 0.08 and p['ini'] + 0.1 < b['fin']), default=0.62)
        dentro = [m for m in (mirada or {}).get('momentos') or [] if m['ini'] < p['fin'] and p['ini'] < m['fin'] and m.get('manos')]
        manos = [a_cuadro(q, m['t']) for m in dentro[:1] for q in m['manos'][:2]] if a_cuadro else []

        def r_detras(prop):
            """(uno o dos por video: recortar a la persona cuesta)"""
            z = _detras(cuerpo, techo, W, H, prop, objetos)
            v['recorte'] = recorte_de(p['ini'], p['fin']) if z else None
            return (z, 'detrás de la persona') if v['recorte'] else v.pop('recorte')
        puede = recorte_de and cuerpo is not None and detras < DETRAS_MAX
        r = None
        if v['forma'] == 'arco':
            r = _sobre_la_cabeza(cuerpo, caras, techo, W, H)
        elif v['forma'] in ('muro', 'repite'):
            r = r_detras(1.3) if puede else None
        elif v['forma'] == 'gesto' and len(manos) == 2 and abs(manos[0][0] - manos[1][0]) > 0.3:      # (las dos manos abiertas: entre ellas)
            r = _entre_las_manos(manos, techo, caras, W, H)
            if r:
                v['forma'] = 'manos'
        elif ancho and puede:
            r = r_detras(1.5)
        if r is None and v['forma'] in ('arco', 'muro', 'repite'):
            v['forma'] = 'palabra'
        r = r or sitio(v['forma'], v.get('n'), p['ini'], p['fin'], bloques, caras, W, H, mirada, objetos, ancho, cuerpo)
        if puede and not ancho and v['forma'] in ('palabra', 'remate', 'gesto', 'sombra', 'palabra_objeto') and (r is None or r[0][3] < (0.36 if H > W * 1.05 else 0.2) * W * (0.82 if v['forma'] in ANCHAS else 1.0)):
            r = r_detras(1.0) or r                                               # (delante solo cabe pequeño: grande, detrás de la persona)
        detras += bool(v.get('recorte'))
        if r is None and v['forma'] != 'palabra':                            # (la forma ancha no cabe: el objeto solo)
            v['forma'] = 'palabra'
            r = sitio('palabra', 1, p['ini'], p['fin'], bloques, caras, W, H, mirada, objetos, False, cuerpo)
        if r is None:
            v.pop('recorte', None)
            continue
        zona, lado = r
        if v['forma'] == 'gesto':                                            # las piezas salen de su mano, o del pecho si no se ven
            mx, my = (((manos[0][0] + manos[0][2]) / 2, (manos[0][1] + manos[0][3]) / 2) if manos else ((caras[0][0] + caras[0][2]) / 2, caras[0][3] + 0.12) if caras else (0.5, 0.8))
            v['desde'] = [round(min(zona[2] * 1.02, max(-0.02 * zona[2], mx * W - zona[0])), 1), round(min(zona[3], max(0.0, my * H - zona[1])), 1)]
        g = [round(max(0.04, x - p['ini']), 3) for x in p['golpes']]
        if v['forma'] not in ('antes_despues', 'comparacion', 'pasos', 'recorrido', 'remate', 'letrero'):
            g = g[:1]
        v.update(zona=[round(x, 1) for x in zona], golpes=g, piel=dict(piel), sale=0.24)
        if v['k'] < 1.0:
            v['kk'] = v['k']
        v.pop('k', None)
        out.append(dict(p, lado=lado))
    return out


def _piel_de(pack, bloques, capas_de=None, acento=None):
    """La letra y el color con que ESE estilo escribe su palabra grande en este video."""
    if str(pack or '').startswith('Kinetic'):
        letra, letra2 = 'fuentes/kit/cond.ttf', 'fuentes/kit/inter.ttf'      # (van en el paquete de Remotion: dentro de las props eran 1,2 MB por pieza)
        return vestir_piel('Kinetic', {'c1': '#C8FF1E', 'c2': '#FF3FC0', 'tinta': '#FFFFFF', 'brillo': 0.8, 'borde': 0.0, 'letra': letra, 'letra2': letra2, 'mayus': True})
    import edicion_pro_unisono as UN
    con = []
    for b in (bloques or [])[:14]:
        try:
            for c in capas_de(b) or []:
                if c.get('espec') and c.get('tipo') != 'emoji':
                    con.append((c['a'].shape[0], c['espec']))
        except Exception:
            pass
    con.sort(key=lambda x: -x[0])
    vivas = [e for _a, e in con if UN.piel(pack, e, None, '#010101')['c1'] not in ('#010101', '#FFFFFF')]
    titular = (vivas or [e for _a, e in con] or [None])[0]
    otra = next((e for a, e in reversed(con) if titular and a < 0.75 * con[0][0]), titular)
    p = UN.piel(pack, titular, otra, acento)
    texto = str((titular or {}).get('txt') or '')
    p['mayus'] = texto.isupper() and len(texto) > 2
    return vestir_piel(pack, p)


def _caja_fuente(EP, clip, W, H, ultima=None):
    """Dónde cae el fotograma de la fuente en el cuadro (x0, y0, x1, y1 en fracciones), con su encaje, su zoom y la cámara del Estilo 1."""
    try:
        d = {'personas': [{'bbox': (0.0, 0.0, 1.0, 1.0), 'puntos': [], 'cabeza': None}]}
        if clip and clip.get('_camara'):
            mapa, t = clip['_camara']
            r = mapa(d, t)
            if not r:
                return ultima or (0.0, 0.0, 1.0, 1.0)                            # (en pleno barrido: donde estaba)
        else:
            r = EP._a_timeline(d, clip, W, H) or d
        return tuple(float(x) for x in r['personas'][0]['bbox'])
    except Exception:
        return ultima or (0.0, 0.0, 1.0, 1.0)


def _al_timeline(im, caja, W, H):
    """Una máscara de la fuente (PIL «L»), donde cae en un cuadro de W×H."""
    from PIL import Image
    x0, y0, x1, y1 = caja
    w, h = im.size
    kx, ky = w / max(1e-6, (x1 - x0) * W), h / max(1e-6, (y1 - y0) * H)
    return im.transform((W, H), Image.AFFINE, (kx, 0, -x0 * W * kx, 0, ky, -y0 * H * ky), Image.BILINEAR)


def en_el_cuadro(plan, op, info, video, W, H, sin_cara=(), neon=False):
    """Al aplicar el plan: coloca las piezas de tema con los captions, las caras y lo que se enseña ya medidos. Cambia plan['piezas']. Nunca lanza."""
    import edicion_pro as EP
    mias = [p for p in plan.get('piezas') or [] if p.get('pieza') == 'tema' and not (p.get('valores') or {}).get('zona')]
    if not mias:
        return 0
    otras = [p for p in plan['piezas'] if not any(p is q for q in mias)]
    try:
        if neon and not plan.get('kitneon_texto'):
            import kit_neon as KN
            escena = plan.get('kitneon') or []
            if plan.get('_kit_motions'):
                import kit_neon_motions as KM
                escena = KM.ajustar_captions(escena, plan['_kit_motions'])
            bloques, pack = KN.bloques_pro(escena), 'Kinetic'
        else:
            bloques = EP._bloques_captions()
            pack = 'Kinetic' if neon else next((b.get('pack') for b in bloques if b.get('pack')), 'Referencia')
        subidas = {round(c['ini'], 2): float(c.get('subir') or 0.0) for c in sin_cara or []}
        bloques = [dict(b, arriba=b['arriba'] - subidas.get(round(b['ini'], 2), 0.0), abajo=b['abajo'] - subidas.get(round(b['ini'], 2), 0.0)) for b in bloques]

        def caras_de(a, z):
            out = []
            for t in (a + 0.12, (a + z) / 2.0, z - 0.15):
                try:
                    ruta, t_src, clip = EP._fuente_de(info, video, t)
                    out += EP._caras(EP._a_timeline(EP._personas(ruta, t_src), clip, W, H))
                except Exception:
                    pass
            return out
        def cuerpo_de(a, z):
            """Dónde está la persona en ese tramo (dos momentos juntos: las manos se mueven), en una rejilla pequeña."""
            import numpy as np
            import edicion_pro_persona as PE
            from PIL import Image
            suma = None
            for t in (a + 0.35, (a + z) / 2.0, z - 0.35):
                try:
                    ruta, t_src, clip = EP._fuente_de(info, video, t)
                    m = Image.fromarray((np.asarray(PE.mate(PE.fotograma(ruta, t_src), 288), np.float32).squeeze().clip(0, 1) * 255).astype('uint8'))
                    m = np.asarray(_al_timeline(m, _caja_fuente(EP, clip, W, H), 54, 96), np.float32) / 255.0      # (con el zoom de la cámara)
                    suma = m if suma is None else np.maximum(suma, m)
                except Exception:
                    pass
            return suma

        def a_cuadro(mano, t):
            """La caja de una mano (la mirada la da en la fuente), donde se ve en el cuadro."""
            x0, y0, x1, y1 = (mano.get('caja') if isinstance(mano, dict) else mano)[:4]
            u0, v0, u1, v1 = _caja_fuente(EP, EP._fuente_de(info, video, t)[2], W, H)
            return (u0 + x0 * (u1 - u0), v0 + y0 * (v1 - v0), u0 + x1 * (u1 - u0), v0 + y1 * (v1 - v0))

        def recorte_de(a, z):
            """Lo que hace falta para que la persona tape al motion: su video, el tramo y dónde cae en el cuadro en cada fotograma."""
            import edicion_pro_persona as PE
            fps = float(info['fps'])
            n = int(round(max(0.6, z - a) * fps)) + 1
            if not PE.disponible():
                return None
            ruta, t0, c0 = EP._fuente_de(info, video, a)
            _r, t1, c1 = EP._fuente_de(info, video, a + (n - 1) / fps)
            if str(_r) != str(ruta) or abs((t1 - t0) - (n - 1) / fps) > 0.1 or (c0 or {}).get('ini') != (c1 or {}).get('ini'):
                return None                                                      # (un corte en medio: el recorte no seguiría a la persona)
            cajas, ult = [], None
            for k in range(n):
                ult = _caja_fuente(EP, EP._fuente_de(info, video, a + k / fps)[2], W, H, ult)
                cajas.append([round(x, 4) for x in ult])
            return {'video': str(ruta), 't0': round(t0, 3), 't1': round(t1 + 0.1, 3), 'fps': fps, 'cajas': cajas}
        acento = (plan.get('direccion') or {}).get('acento')
        try:
            import edicion_pro_kit7 as K7
            acento = K7.paleta_de_video(video)[0] or acento
        except Exception:
            pass
        piel = _piel_de(pack, bloques, lambda b: EP._capas_de_bloque(b, W, H), acento)
        import textos_imagen
        listas = colocar(mias, bloques, caras_de, W, H, piel, op.get('_mirada'), cuerpo_de, recorte_de, a_cuadro, textos_imagen.intocables(video))
        plan['piezas'] = otras + listas
        plan['_motions_tema'] = [p['motivo'] for p in listas]
        try:
            import registro
            fuera = [p for p in mias if not any(p['motivo'] == q['motivo'] and p['golpe'] == q['golpe'] for q in listas)]
            plan['_motions_tema_fuera'] = [p['motivo'] for p in fuera]
            registro.info('Motions del tema: ' + ('; '.join(f"{p['motivo']} en {p['golpe']:.1f} s ({p['valores']['forma']}, {p['lado']})" for p in listas) or 'ninguno')
                          + (' · sin un hueco limpio (tapaban la cara o el caption): ' + '; '.join(f"{p['motivo']} en {p['golpe']:.1f} s" for p in fuera) if fuera else ''), 'edición pro')
        except Exception:
            pass
        return len(listas)
    except Exception:
        _reg('su sitio')
        plan['piezas'] = otras
        return 0


def _lienzo_chico(trabajos):
    """Cada motion del tema ocupa una parte pequeña del cuadro, y Chrome tarda según lo grande que es el lienzo (medido: 674 ms por fotograma a 1080×1920,
    127 a 640×640). -> [(trabajo original, trabajo a su medida, (x, y))]: todos con el mismo lienzo, para que vayan en una sola tira."""
    cajas = []
    for t in trabajos:
        p = t['props']
        W, H = int(p.get('_ancho') or 0), int(p.get('_alto') or 0)
        if t.get('id') != 'MotionTema' or not p.get('zona') or W < 400 or H < 400:
            continue
        x, y, w, h = (float(c) for c in p['zona'])
        m = 0.05 * h + 12                                                        # (el margen de MotionTema.tsx: fuera de ahí no pinta nada)
        cajas.append((t, int(x - m), int(y - m), int(w + 2 * m) + 2, int(h + 2 * m) + 2, W, H))
    if not cajas:
        return []
    grupos = {}
    for c in cajas:                                                              # (el que cruza todo el cuadro, aparte: los demás no cargan con su tamaño)
        grupos.setdefault(bool(c[0]['props'].get('recorte')), []).append(c)
    medida = {}
    for g, suyas in grupos.items():
        an, al = (max(c[k] for c in suyas) + 15 & ~15 for k in (3, 4))
        if g or an * al <= 0.6 * suyas[0][5] * suyas[0][6]:
            medida[g] = an, al
    out = []
    for t, x, y, _w, _h, _W, _H in cajas:
        if bool(t['props'].get('recorte')) not in medida:
            continue
        an, al = medida[bool(t['props'].get('recorte'))]
        p, sal = t['props'], Path(str(t['salida']))
        z = p['zona']
        out.append((t, dict(t, props=dict(p, zona=[round(z[0] - x, 3), round(z[1] - y, 3), z[2], z[3]], _ancho=an, _alto=al), salida=str(sal.with_name(sal.stem + '.hueco.mov'))), (x, y)))
    return out


def _tapadera(recorte):
    """n → la silueta de la persona en el cuadro (0–255) en el fotograma n del motion, o None. La máscara queda guardada: el próximo GO no la repite."""
    import numpy as np
    from PIL import Image
    import edicion_pro_persona as PE
    fps, siluetas = PE.siluetas(recorte['video'], recorte['t0'], recorte['t1'])     # (compartida por todo el video: recortarla por clip eran minutos)
    alfas = [Image.fromarray(a) for a in siluetas]
    cajas = recorte['cajas']

    def de(n, W, H):
        im = alfas[min(len(alfas) - 1, int(round(n / float(recorte['fps']) * fps)))]
        return np.asarray(_al_timeline(im, cajas[min(n, len(cajas) - 1)], W, H))
    return de


def _del_clip(chico):
    """(fotogramas, ritmo, etiquetas de color) de un clip pequeño recién hecho por Chrome."""
    import av
    c = av.open(str(chico))
    v = c.streams.video[0]
    v.codec_context.thread_type = 'AUTO'
    de = v.codec_context

    def lee():
        with c:
            for f in c.decode(v):
                yield f.reformat(format='yuva444p10le')
    return lee(), v.average_rate, (de.color_range, de.colorspace, de.color_primaries, de.color_trc)


def _al_cuadro(chico, final, donde, W, H, tapadera=None):
    """El clip pequeño (su ruta, o (fotogramas, ritmo, color)), en su sitio del cuadro entero y con el resto transparente. Se copian los planos tal cual."""
    import av
    import numpy as np
    fotos, ritmo, color = chico if isinstance(chico, tuple) else _del_clip(chico)
    parcial = Path(final).with_name(Path(final).stem + '.parcial.mov')
    x0, y0 = donde
    n = 0
    with contextlib.closing(fotos), av.open(str(parcial), 'w') as o:
        s = o.add_stream('prores_ks', rate=ritmo, options={'profile': '4444', 'flags': '+qscale', 'global_quality': '354', 'vendor': 'apl0'})     # (calidad fija: 6 veces más rápido que dejar que la busque)
        cc = s.codec_context
        cc.width, cc.height, cc.pix_fmt, cc.thread_type, cc.thread_count = W, H, 'yuva444p10le', 'SLICE', 0
        cc.color_range, cc.colorspace, cc.color_primaries, cc.color_trc = color
        negro = (64 if int(color[0] or 1) != 2 else 0, 512, 512, 0)
        for f in fotos:
            a, b = max(0, -x0), min(f.width, W - x0)
            u, d = max(0, -y0), min(f.height, H - y0)
            g = av.VideoFrame(W, H, 'yuva444p10le')
            for k, (de_p, a_p, fondo) in enumerate(zip(f.planes, g.planes, negro)):
                src = np.frombuffer(de_p, np.uint16).reshape(f.height, -1)
                dst = np.full((H, a_p.line_size // 2), fondo, np.uint16)
                dst[y0 + u:y0 + d, x0 + a:x0 + b] = src[u:d, a:b]
                if tapadera and k == 3:                                           # (por detrás de la persona: donde está ella, transparente)
                    s_ = 255 - tapadera(n, W, H).astype(np.uint32)
                    dst[:, :W] = dst[:, :W].astype(np.uint32) * s_ // 255
                a_p.update(dst.tobytes())
            g.color_range, g.colorspace, g.pts, n = f.color_range, f.colorspace, n, n + 1
            for p in s.encode(g):
                o.mux(p)
        for p in s.encode():
            o.mux(p)
    if not n:
        raise ValueError('el clip salió vacío')
    os.replace(parcial, final)


def grabar(trabajos, RM, decir=None):
    """Los clips de la PRO. Los motions del tema que ya están grabados (motions_tema_grabados) se colocan sin abrir Chrome; los que faltan se dibujan a su
    medida, no a cuadro entero, y quedan guardados para el próximo video. Los demás clips, como siempre."""
    from concurrent.futures.thread import ThreadPoolExecutor
    import motions_tema_grabados as GR
    hechos = {str(t['salida']): True for t in trabajos if Path(str(t['salida'])).exists() and Path(str(t['salida'])).stat().st_size > 10000}
    faltan = [t for t in trabajos if str(t['salida']) not in hechos]
    claves = {id(t): GR.sirve(t['props']) for t in faltan if t.get('id') == 'MotionTema' and int(t['props'].get('_ancho') or 0) >= 400}
    listos = {k: GR.buscar(c) for k, c in claves.items() if c}
    listos = {k: r for k, r in listos.items() if r}
    import motions_estilo as ME
    chicos = {id(t): (c, d) for t, c, d in _lienzo_chico([t for t in faltan if id(t) not in listos]) + ME.chicos(faltan)}      # (también los de siempre y los captions)
    pedidos, nuevos = [], {}
    for t in faltan:
        k, sal = id(t), Path(str(t['salida']))
        if k in listos:
            continue
        if claves.get(k):                                                        # (se dibuja como se guarda; dos iguales, una vez)
            if claves[k] not in nuevos:
                nuevos[claves[k]] = sal.with_name(claves[k] + '.nuevo.mov')
                pedidos.append({'id': 'MotionTema', 'props': GR.props_canonicas(t['props']['objeto'], t['props']['piel']), 'salida': str(nuevos[claves[k]])})
        else:
            pedidos.append(chicos[k][0] if k in chicos else t)
    aparte, varios = ThreadPoolExecutor(max_workers=1), ThreadPoolExecutor(max_workers=4)
    try:
        tapa = {id(t): aparte.submit(_tapadera, t['props']['recorte']) for t in faltan if t['props'].get('recorte')}        # (se recorta a la persona mientras Chrome dibuja)

        def poner(t, fuente, donde):
            try:
                _al_cuadro(fuente, t['salida'], donde, int(t['props']['_ancho']), int(t['props']['_alto']), tapa[id(t)].result() if id(t) in tapa else None)
                return str(t['salida']), True
            except Exception:
                _reg('colocar el motion en el cuadro')
                return str(t['salida']), False

        def de_grabado(t, ruta):
            z = t['props']['zona']
            e = z[2] / GR.ZONA
            return poner(t, (GR.fotogramas(ruta, t['props']), int(t['props']['_fps']) if float(t['props']['_fps']) % 1 == 0 else _fraccion(t['props']['_fps']), (1, 1, 1, 1)),
                         (int(round(z[0] - GR.MARGEN * e)), int(round(z[1] - GR.MARGEN * e))))
        van = [varios.submit(de_grabado, t, listos[id(t)]) for t in faltan if id(t) in listos]
        r = RM.renderizar(pedidos, decir) if pedidos else {}
        guardados = {c: varios.submit(GR.guardar, f, c) for c, f in nuevos.items() if r.pop(str(f), False)}
        for t in faltan:
            k = id(t)
            if k in listos:
                continue
            if claves.get(k):
                if claves[k] in guardados and guardados[claves[k]].result() and GR.buscar(claves[k]):
                    van.append(varios.submit(de_grabado, t, GR.buscar(claves[k])))
            elif k in chicos and r.pop(str(chicos[k][0]['salida']), False):
                van.append(varios.submit(poner, t, chicos[k][0]['salida'], chicos[k][1]))
        hechos.update(r)
        hechos.update(f.result() for f in van)
    finally:
        aparte.shutdown(wait=False)
        varios.shutdown(wait=True)
        for f in list(nuevos.values()) + [Path(c['salida']) for c, _d in chicos.values()]:
            try:
                f.unlink(missing_ok=True)
            except OSError:
                pass
    # lo que no se pudo colocar, a cuadro entero, como cualquier otro clip (menos los que van detrás de la persona: sin el recorte la taparían)
    otra_vez = [t for t in faltan if (t.get('id') == 'MotionTema' or id(t) in chicos) and not hechos.get(str(t['salida'])) and not t['props'].get('recorte')]
    if otra_vez and any(hechos.values()):
        hechos.update(RM.renderizar(otra_vez, decir))
    return {str(t['salida']): bool(hechos.get(str(t['salida']))) for t in trabajos}


def _fraccion(x):
    from fractions import Fraction
    return Fraction(float(x)).limit_denominator(1001)


def comprobar(plan):
    """Justo antes de grabar los clips: lo que se colocó tiene que seguir en el plan. Lo que falte, al Registro con su nombre (un filtro del catálogo se los
    llevaba todos sin decir nada). Devuelve los que faltan."""
    siguen = [p.get('motivo') for p in plan.get('piezas') or [] if p.get('pieza') == 'tema' and p.get('remotion') and not p.get('quitar')]
    faltan = [m for m in plan.get('_motions_tema_plan') or [] if m not in siguen and m not in (plan.get('_motions_tema_fuera') or [])]
    if faltan:
        try:
            import registro
            registro.aviso(f"Motions del tema: {len(faltan)} no llegan al video ({'; '.join(faltan)}): otro paso de la edición los quitó.", 'edición pro')
        except Exception:
            pass
    return faltan


def _hay_ia(op):
    try:
        import ia_texto
        return op.get('pro_ia_local', True) is not False and ia_texto.disponible() and ia_texto.cabe_ahora()
    except Exception:
        return False


def _cede_el_kit(plan, mias):
    """Estilo 1: donde va un motion del tema, el genérico del kit neón se aparta (menos los que enseñan un dato, el de luz y el cierre)."""
    kit = plan.get('kitneon_motions')
    if not kit:
        return
    def se_queda(m):
        return m.get('fn') in ('degradado', 'barrido') or m.get('cierre') or not any(m['ini'] < p['fin'] + 0.1 and p['ini'] - 0.1 < m['fin'] for p in mias)
    plan['kitneon_motions'] = [m for m in kit if se_queda(m)]


def anadir(plan, palabras, idioma, duracion, op, al_estado=None):
    """Al planificar: añade al plan las piezas del tema (si `pro_motions_tema` está puesto) y lo genérico les cede el sitio. Devuelve cuántas."""
    if op.get('pro_motions_tema') is not True:
        return 0
    try:
        con_ia = _hay_ia(op)
        mias = planear(palabras, idioma, plan.get('perfil'), op.get('_mirada'), duracion, op.get('pro_densidad') or 'media', str(op.get('_tema') or ''), op.get('_direccion'), con_ia=con_ia, al_estado=al_estado)
        if mias:
            _cede_el_kit(plan, mias)
            plan['piezas'] = list(plan.get('piezas') or []) + mias
            plan['resumen'] = plan.get('resumen', '') + f' · {len(mias)} motions del tema'
        return len(mias)
    except Exception:
        _reg('elegir')
        return 0


def proponer(bloques, perfil=None, mirada=None, estilo='Referencia', idioma='es', voz=None, duracion=None, W=1080, H=1920, densidad='media', tema='', direccion=None, caras_de=None, piel=None, con_ia=False, al_estado=None):
    """Todo de una vez: de los bloques de captions ([{'ini', 'fin', 'arriba', 'abajo', 'palabras': [(texto, s), …]}]) a las piezas ya colocadas."""
    if voz is None:
        dichas = [(str(x[0]), float(x[1])) for b in bloques or [] for x in b.get('palabras') or []]
        voz = [{'word': w, 'start': t, 'end': min(t + 0.4, dichas[k + 1][1] if k + 1 < len(dichas) else t + 0.4)} for k, (w, t) in enumerate(dichas)]
    def de_la_mirada(a, z):
        return [tuple(c) for m in (mirada or {}).get('momentos') or [] if m['ini'] < z and a < m['fin'] for c in m.get('caras') or []]
    mias = planear(voz, idioma, perfil, mirada, duracion, densidad, tema, direccion, con_ia=con_ia, al_estado=al_estado)
    base = piel or vestir_piel(estilo, {'c1': '#FF8A1F', 'c2': '#C2650F', 'tinta': '#FFFFFF', 'brillo': 0.4, 'borde': 0.0, 'letra': None, 'letra2': None, 'mayus': False})
    return colocar(mias, bloques, caras_de or de_la_mirada, W, H, base, mirada)
