# CineCaptions · By Cinema Productions
"""montaje_pro.py — el lenguaje de planos de la Edición PRO, como DATOS (v6.14, piloto del Estilo 1).

Un montaje es un plan: {'fin', 'tramos', 'planos'}.
  tramos = [{t0, t1, src, vel?}]: del segundo t0 al t1 del montaje se ve (y suena) el vídeo desde `src`; vel ≠ 1 = tramo sin voz (la imagen va lenta).
  planos = [{tipo, ini, fin, ent?, sal?, …textos con su segundo}]: los pinta 1_codigo/remotion/src/montaje/planos/<tipo>.ts con el Estilo que toque.
Aquí no se dibuja nada: qué hay, para qué sirve cada plano, cuánto aguanta, qué pide y cómo suena. `planear` lo arma solo a partir de lo que se dice
(motions_tema), de lo que se ve (mirada) y del estilo; `montaje_obra.montar` lo graba."""
import math
import random
import re
import unicodedata

# capas: 'real' = su vídeo (fondo limpio + ella) · 'estudio' = fondo diseñado con ella recortada · 'concepto' = 3D a pantalla completa
# dura = (mínimo, ideal, máximo) en s · pide = campos sin los que no se pinta · golpe = el campo cuyo segundo manda (ahí caen sonido y luz)
TIPOS = {
    'gancho':   dict(capa='real', luz='oscura', dura=(2.0, 2.6, 3.5), golpe='clave', pide=('grande', 'linea', 'clave'), opcional=('pie', 'remate'),
                     para='la primera frase o la pregunta: la imagen empieza apagada y el objeto encendido le devuelve el color en la palabra clave', objeto='bombilla'),
    'nombre':   dict(capa='real', luz='media', dura=(1.6, 2.3, 3.2), golpe='nombre', pide=('previo', 'nombre'), opcional=('lugar',),
                     para='quién habla: nombre gigante detrás de la cabeza, sus letras borrosas delante y la pegatina del lugar'),
    'brote':    dict(capa='real', luz='oscura', dura=(1.8, 2.2, 3.0), golpe='arco', pide=('arco', 'objeto', 'brota'), opcional=('previo',),
                     para='a qué se dedica o de qué va: el objeto se construye detrás y el texto rodea la cabeza en arco', objeto='engranaje que florece'),
    'vertigo':  dict(capa='real', luz='media', dura=(1.2, 2.2, 3.0), golpe='clave', pide=('clave',), opcional=('previo', 'pie'),
                     para='un verbo o una palabra corta con fuerza (≤ 9 letras): va detrás y el fondo se aleja con ella quieta'),
    'estudio':  dict(capa='estudio', luz='clara', dura=(2.0, 2.4, 3.5), golpe='clave', pide=('previo', 'clave', 'pie', 'remate', 'caen'), opcional=(),
                     para='una lista o algo aprendido: ella pasa a un cuadro y al lado se apila lo que dice, golpe a golpe', objeto='pila de libros, engranaje y bombilla'),
    'puente':   dict(capa='concepto', luz='oscura', dura=(3.5, 4.5, 5.5), golpe='remate', pide=('clave', 'pie', 'vuelo', 'tramos', 'remate'), opcional=('previo',), sin_voz=(1.8, 2.5),
                     para='la idea grande del vídeo (unir, conectar, construir): empieza con ella y la cámara vuela; el final va sin voz', objeto='puente por tramos con datos'),
    'balanza':  dict(capa='estudio', luz='clara', dura=(2.2, 2.9, 4.0), golpe='clave', pide=('clave', 'izq', 'der'), opcional=('previo',),
                     para='dos cosas que se comparan o se equilibran: la palabra va de pie en la barra y se inclina con ella', objeto='balanza'),
    'red':      dict(capa='real', luz='oscura', dura=(1.6, 2.1, 3.0), golpe='clave', pide=('clave', 'mano'), opcional=('previo', 'pie'),
                     para='crecer, compartir, llegar a más: nace de sus manos (mejor si las abre), la palabra se separa y la cámara se aleja', objeto='red de nudos'),
    'impacto':  dict(capa='real', luz='oscura', dura=(0.8, 1.1, 1.8), golpe='clave', pide=('clave',), opcional=('previo', 'pie'),
                     para='una palabra de 3 a 5 letras o una cifra: primer plano, golpe y un instante en blanco y negro'),
    'muro':     dict(capa='estudio', luz='oscura', dura=(1.3, 1.6, 2.8), golpe='clave', pide=('clave', 'fichas', 'ordena'), opcional=('previo',),
                     para='mucha información o una fuente (web, libro, catálogo): fichas que vuelan y se ordenan detrás', objeto='fichas con título y dibujo'),
    'cierre':   dict(capa='concepto', luz='clara', dura=(0.8, 1.0, 2.0), golpe=None, pide=('lineas',), opcional=('pie', 'objeto_id', 'dibujo'), para='el nombre o lo que resume el vídeo, y su dibujo, sobre fondo liso'),
}

# cómo se pasa de un plano a otro: `sal` del que se va + `ent` del que llega (dx, dy = px que corre la cámara; z = cuánto se acerca; s = segundos)
PASOS = {
    'empuje':  dict(sal=dict(z=1.5, s=.16), ent=dict(z=.72, s=.30)),
    'latigo':  dict(sal=dict(dx=1100, s=.17), ent=dict(dx=-900, s=.34), sonido='whoosh_derecha_latigo'),
    'subida':  dict(sal=dict(dy=-1300, s=.17), ent=dict(dy=560, s=.32)),
    'dentro':  dict(sal=dict(z=1.8, s=.17), ent=dict(z=.66, s=.34), sonido='whoosh_dentro'),
    'cuadro':  dict(sal=dict(dx=-230, dy=-60, z=2.4, s=.30), ent=dict(z=.70, s=.32)),      # del cuadro del estudio a ella en otro sitio (encaje de forma)
    'seco':    dict(sal=None, ent=None),                                                    # el destello del plano nuevo hace el corte
}

# un sonido por idea, en su golpe; mientras habla, los textos no suenan (dB sobre el nivel de la paleta)
SONIDO = {
    'gancho': [('golpe_grave_A_neon', 'ini', 2.5), ('bombilla_enciende_A', 'clave', 3)], 'nombre': [('neon_enciende_B', 'nombre', -5)], 'brote': [('planta_crece', 'arco', -1)],
    'vertigo': [('golpe_grave_B_hondo', 'clave', -3)], 'estudio': [('whoosh_fuera', 'ini', -2)],
    'puente': [('whoosh_fuera', 'vuelo', 4), ('puente_tramo_{n}', 'tramos', 7), ('puente_remate', 'remate', 7), ('apertura_sin_voz', 'remate', 2)],
    'balanza': [('balanza_se_nivela', 'der', 2)], 'red': [('red_chispea_y_abre', 'clave', -1)], 'impacto': [('golpe_grave_C_cristal', 'clave', 2)],
    'muro': [('globo_se_arma', 'clave', -6)], 'cierre': [('cierre_con_cola', 'ini', 3)],
}

# el ritmo del piloto, para el que ordene los planos
RITMO = dict(cambio=(1.5, 3.0),             # s entre cambios de plano (los de concepto pueden doblarlo)
             claros_seguidos=1,             # nunca dos planos de luz clara seguidos: el contraste es el corte
             concepto_max=3, sin_voz_max=2, # planos de concepto y huecos sin voz por minuto
             palabra_detras=9,              # letras como mucho para que se lea por los lados de la cabeza
             texto_antes=.06,               # s que se adelanta el texto a la voz
             aire=.7)                       # s seguidos sin texto, al menos una vez cada 8 s

# ================================================================================================================ el plan automático
# Los planos genéricos (remotion/src/montaje/planos/genericos.ts) valen para cualquier frase; los de arriba, cuando la frase los pide.
TIPOS.update({
    'limpio':  dict(capa='real', luz='media', dura=(0.7, 2.2, 4.5), golpe=None, pide=(), opcional=('bloques', 'empuje', 'quieto', 'sin_persona', 'vista'), para='ella y su mundo con el caption: el aire entre dos planos fuertes'),
    'objeto':  dict(capa='real', luz='oscura', dura=(1.2, 2.2, 4.0), golpe='golpe', pide=('golpe', 'objeto_id', 'dibujo'), opcional=('bloques', 'clave', 'sitio'), para='lo que se nombra, dibujado con el material del estilo, detrás de su cabeza o a su lado'),
    'cifra':   dict(capa='real', luz='oscura', dura=(1.2, 2.0, 3.5), golpe='golpe', pide=('golpe', 'valor'), opcional=('bloques', 'pie', 'antes', 'despues'), para='un número que cuenta hasta su valor, enorme, detrás'),
    'estampa': dict(capa='estudio', luz='clara', dura=(1.2, 2.0, 3.4), golpe='clave', pide=('clave',), opcional=('bloques', 'luz'), para='una palabra que resume (≤ 11 letras): ella recortada en un estudio del estilo y la palabra maciza detrás'),
})
SONIDO.update({'objeto': [('neon_enciende_A', 'golpe', -5)], 'cifra': [('golpe_grave_C_cristal', 'golpe', -2)], 'estampa': [('golpe_grave_B_hondo', 'clave', -5)]})

# las tres propuestas: cuánto se atreve cada una. `denso` = planos fuertes de cada diez · `cada` = lo que aguanta un plano (s)
PROPUESTAS = {'A': dict(nombre='Contenida', denso=5, cada=2.5, conceptos=1, estampas=2, semilla=11), 'B': dict(nombre='Con ritmo', denso=6, cada=2.2, conceptos=2, estampas=3, semilla=23), 'C': dict(nombre='Espectaculo', denso=8, cada=1.9, conceptos=3, estampas=4, semilla=37)}
NUMERO = {'Kinetic': 1, 'Referencia': 2, 'VIRAL': 3, 'Tema4': 4, 'Tema5': 5, 'Tema6': 6, 'Tema7': 7, 'Tema8': 8, 'Tema9': 9}
# los objetos del tema que ya tienen su plano 3D
EN_3D = {'puente': 'puente', 'balanza': 'balanza', 'red': 'red', 'eco': 'brote', 'planta': 'brote', 'arbol': 'brote', 'libro': 'estudio', 'saber': 'muro'}
FLOJAS = frozenset('''a al algo and ante aqui asi asta aun aunque bajo bien cada como con cosa cosas cual cuando cuanto da de del des desde donde dos e el ella ellas ello ellos en entonces entre era eran es esa esas ese eso esos esta estaba estan
    estar estas este esto estos estoy fue ha habia hace hacer hacia han has hasta hay he hemos i il in is it la las le les lo los mas me mi mis mucho muy nada ni no nos o of os otra otro para pero poco por porque pues que quien se sea ser si sido sin
    sobre solo son soy su sus suya tal tambien tan tanto te tener tengo the tiene tienen to toda todas todo todos tu tus un una unas uno unos va vamos van ver vez voy y ya yo you your justo toda gente generar tema temas parte forma tipo manera
    bueno pues entonces oye mira miren vale okay well listen look hola hi hello saliendo estaba encontre
    enseno ensena ensenar ensene muestro mostrar explico explicar cuento contar gustaria encanta run make come comes going show tell deja dejar lleva llevas llevar tienes tenia quiere quieres quiero necesita necesitas haz hagas haria hice dijo dice digo pasa paso pasar sabe sabes saber creo puede puedes pueden podria debe debes deben llega llego lejos
    tres cuatro cinco seis siete ocho nueve diez two three four five six seven eight nine ten back single
    primer primero primera primeros primeras segundo tercero despues antes luego ahora hoy ayer cerca dentro fuera
    want need make get got have has had this that with from they them every like know will would can could should what when where which who about today then there here been were was are for not but all our their his her one'''.split())
SILENCIO_S, QUEDA_S = 0.55, 0.30                # una pausa más larga que esto se corta y queda en esto
ADELANTO_S = 0.06
HUECO_S = 2.5                                   # el momento grande, sin voz


def _w(p):
    return re.sub(r'^[\s"“”«»¡!¿?.,;:()\[\]…-]+|[\s"“”«»¡!¿?.,;:()\[\]…-]+$', '', str(p.get('word') or ''))


def _pl(t):
    return ''.join(c for c in unicodedata.normalize('NFD', str(t).lower()) if unicodedata.category(c) != 'Mn')


TOPE_S, MINIMO_S = 95.0, 4.0
PREF = 'pro_montaje'                            # apagado de fábrica hasta verlo en vídeo con varias personas


def encendido():
    """¿«Todo por ti» edita por planos? (CC_MONTAJE=si|no lo fuerza en las pruebas)"""
    import os
    x = os.environ.get('CC_MONTAJE')
    if x in ('si', 'no'):
        return x == 'si'
    try:
        import ajustes_ui
        return ajustes_ui.leer_prefs().get(PREF) is True
    except Exception:
        return False


def mejor_segundo(plan):
    """El segundo que mejor enseña el montaje, para la miniatura: la primera palabra grande ya posada."""
    for p in plan['planos']:
        c = p.get('clave')
        t = c['t'] if isinstance(c, dict) else p.get('golpe')
        if t is not None and p['fin'] - t > 0.45 and p['tipo'] not in ('puente', 'estudio'):
            return round(min(t + 0.6, p['fin'] - 0.12), 2)
    return round(plan['fin'] * 0.3, 2)


# los planos que ya saben estar en un cuadro apaisado o cuadrado (ella a un lado y lo grande al otro); los demás están pensados para 9:16
RELATIVOS = frozenset(('limpio', 'objeto', 'cifra', 'estampa', 'cierre'))
HORIZONTAL = False                              # apagado hasta verlo en vídeo: mientras, esos vídeos siguen con la Edición PRO de siempre


def conviene(medidas, mirada, dur, palabras):
    """¿Este vídeo se puede montar por planos? → ('', …) si sí; si no, por qué no (para el Registro). Lo que no, sigue con la Edición PRO de siempre."""
    W, H = float((medidas or {}).get('ancho') or 0), float((medidas or {}).get('alto') or 0)
    m = mirada or {}
    if not W or (H / W < 1.55 and not HORIZONTAL):
        return 'el montaje por planos es, de momento, para vídeos verticales'
    if not MINIMO_S <= float(dur or 0) <= TOPE_S:
        return f'dura {dur:.0f} s (el montaje por planos va de {MINIMO_S:.0f} a {TOPE_S:.0f} s)'
    if len([p for p in palabras or [] if _w(p)]) < 6:
        return 'casi no se habla'
    if m and m.get('persona') is not None and float(m['persona']) < 0.6:
        return 'no hay una persona delante la mayor parte del tiempo'
    if m.get('tipo') in ('pantalla', 'evento', 'accion'):
        return f"es un vídeo de «{m['tipo']}»"
    if any(len(x.get('caras') or []) > 1 for x in m.get('momentos') or []) and sum(len(x.get('caras') or []) > 1 for x in m['momentos']) > 0.3 * len(m['momentos']):
        return 'salen varias personas'
    return ''


def _sin_persona(mirada, a, b):
    """¿Entre esos segundos del vídeo no sale nadie (un plano de recurso)?"""
    t = (a + b) / 2
    x = next((m for m in (mirada or {}).get('momentos') or [] if float(m['ini']) <= t < float(m['fin'])), None)
    return bool(x and x.get('plano') == 'sin_persona')


def cortar(palabras, dur, silencio=SILENCIO_S, queda=QUEDA_S):
    """Los tramos del vídeo que se quedan: fuera el silencio de antes, el de después y las pausas largas."""
    ps = [p for p in palabras if _w(p)]
    trozos, a = [], max(0.0, float(ps[0]['start']) - 0.18)
    for p, q in zip(ps, ps[1:]):
        f, i = float(p['end']), float(q['start'])
        if i - f > silencio:
            trozos.append((a, f + queda * 0.42))
            a = i - queda * 0.58
    trozos.append((a, min(dur, float(ps[-1]['end']) + 0.45)))
    out, t = [], 0.0
    for a, b in trozos:
        n = max(2, round((b - a) * 30))                                      # (los cortes, en su cuadro)
        out.append({'t0': round(t, 4), 't1': round(t + n / 30, 4), 'src': round(a, 4)})
        t += n / 30
    return out


def al_montaje(tramos, s):
    """El segundo del montaje en el que se oye el segundo `s` del vídeo."""
    for x in tramos:
        if x.get('vel', 1) == 1 and s <= x['src'] + (x['t1'] - x['t0']) + 1e-6:
            return max(x['t0'], x['t0'] + s - x['src'])
    return tramos[-1]['t1']


def frases(ps, larga=3.4):
    """Las palabras (ya en segundos del montaje) en frases que se dicen de un tirón: por la puntuación, las pausas y, si es larga, por su mejor respiro."""
    out, f = [], []
    for i, p in enumerate(ps):
        f.append(p)
        sig = ps[i + 1] if i + 1 < len(ps) else None
        fin = str(p['word']).rstrip()[-1:] in '.?!…'
        media = str(p['word']).rstrip()[-1:] in ',;:'
        hueco = (sig['t0'] - p['t1']) if sig else 9
        if sig is None or fin or hueco > 0.24 or (media and f[-1]['t1'] - f[0]['t0'] > 1.3):
            out.append(f)
            f = []
    juntas = []
    for f in out:                                                            # las muy cortas, con su vecina
        if juntas and (f[-1]['t1'] - f[0]['t0'] < 0.75 or len(f) < 2) and f[-1]['t1'] - juntas[-1][0]['t0'] < larga and str(juntas[-1][-1]['word']).rstrip()[-1:] not in '.?!':
            juntas[-1] += f
        else:
            juntas.append(f)
    partidas = []
    for f in juntas:
        while f[-1]['t1'] - f[0]['t0'] > (larga if partidas else 3.0) and len(f) >= 5:
            t, d = f[0]['t0'], f[-1]['t1'] - f[0]['t0']
            n = max(2, math.ceil(d / larga))
            k = min(range(2, len(f) - 1), key=lambda i: abs(f[i]['t0'] - (t + d / n)) - 1.6 * (f[i]['t0'] - f[i - 1]['t1']) + (0.0 if _pl(_w(f[i])) in FLOJAS else 0.35) + (0.7 if _pl(_w(f[i - 1])) in FLOJAS else 0.0))
            partidas.append(f[:k])
            f = f[k:]
        partidas.append(f)
    return partidas


# lo que suele ser verbo conjugado, gerundio o adverbio: en grande dice menos que un nombre (es, pt, it, en)
_VERBO = re.compile(r'(ando|iendo|endo|indo|mente|aron|ieron|eron|iron|amos|emos|imos|aria|erian|arian|aban|abas|aba|iste|aste|aran|eran|iran|ando|adme|ame|eme|enme|arte|erte|irte|arse|erse|irse|ing|ingly)$')
_ACENTO_FINAL = re.compile(r'[éóí]$')
_HABER = frozenset('he has ha hemos han habia habias habian haya hayan habra habrian sido ser fue fueron es esta estan estaba have had been was were being tem tinha foi ho hai abbiamo hanno'.split())

# nombres que, solos y en grande, no dicen nada («palabra», «cuentas», «minutos»)
MUDAS = frozenset('''palabra palabras cuenta cuentas cosa minuto minutos hora horas segundo segundos semana semanas mes meses ano anos dia dias noche vez veces parte partes persona personas gente tiempo ejemplo modo video videos canal comentarios nombre
    caso lado punto fin mundo day days week weeks month months year years time times thing things way ways person word words part example video link lot kind bit dia semana ano vezes coisa pessoa pessoas palavra tempo giorno settimana anno cosa volta persona parola jour semaine
    annee chose fois personne mot temps tag woche jahr mal ding person wort zeit'''.split())


def _peso(p, i, n, objeto=()):
    w = _pl(_w(p))
    if w in FLOJAS or len(w) < 3 or not re.search('[a-z]', w):
        return -1.0
    if w in MUDAS:
        return 0.2 if p.get('n') not in objeto else 0.5
    verbo = 2.0 if _VERBO.search(w) or _ACENTO_FINAL.search(_w(p).lower()) else 0.0
    return min(len(w), 11) * 0.32 - verbo + (0.9 if i == n - 1 else 0.0) + (1.4 if p.get('n') in objeto else 0.0) + (0.7 if _w(p)[:1].isupper() and i else 0.0) + min(0.6, (p['t1'] - p['t0']) * 0.7)


def clave_de(f, objeto=(), tope=13):
    """La palabra de la frase que se dice en grande (su índice en la frase) o None."""
    def nota(i):
        if len(_w(f[i])) > tope:
            return -2.0
        hecho = i and _pl(_w(f[i - 1])) in _HABER and re.search(r'(ado|ido|ada|ida|ados|idos|adas|idas|to|cho|ed|en)$', _pl(_w(f[i])))      # («han impartido» es verbo; «el pasado», no)
        return _peso(f[i], i, len(f), objeto) - (2.0 if hecho else 0.0)
    k = max(range(len(f)), key=nota)
    return k if nota(k) > 0.6 else None


def _filas(ps, acento='lima'):
    """2-6 palabras → uno o dos renglones del caption, cada uno con el segundo de su primera palabra."""
    txt = lambda q: ' '.join(_w(p) for p in q)
    if len(ps) == 1 or len(txt(ps)) <= 11:
        return [{'texto': txt(ps), 't': round(ps[0]['t0'] - ADELANTO_S, 3), 'dx': 0, 'tipo': 'fina' if _peso(ps[-1], 0, 2) > 0.3 else 'sans'}]
    k = min(range(1, len(ps)), key=lambda i: abs(len(txt(ps[:i])) - len(txt(ps[i:]))) + (0 if _pl(_w(ps[i - 1])) not in FLOJAS else 3))
    a, b = {'texto': txt(ps[:k]), 't': round(ps[0]['t0'] - ADELANTO_S, 3)}, {'texto': txt(ps[k:]), 't': round(ps[k]['t0'] - ADELANTO_S, 3)}
    pa, pb = (max(_peso(p, 0, 2) for p in q) for q in (ps[:k], ps[k:]))
    if pb <= 0.3 or (pa > pb + 1.2 and _pl(_w(ps[-1])) in FLOJAS):           # (la grande en cursiva nunca es «más la»: o la de arriba, o ninguna)
        b['tipo'] = 'sans'
        if pa > 0.3 and _pl(_w(ps[k - 1])) not in FLOJAS:
            a['tipo'] = 'fina'
    elif acento and _peso(ps[-1], 0, 2) > 1.6 and len(b['texto']) <= 12:
        b.update(color=acento, tam=196)
    return [a, b]


def bloques(ps, fin, acento='lima'):
    """Los captions de un plano: grupos de 2-5 palabras que se van cuando entra el siguiente."""
    g, out = [], []
    for i, p in enumerate(ps):
        g.append(p)
        largo = len(' '.join(_w(x) for x in g))
        sig = ps[i + 1] if i + 1 < len(ps) else None
        if sig is None or len(g) >= 5 or largo + len(_w(sig)) > 26 or (len(g) >= 3 and _pl(_w(p)) not in FLOJAS and _pl(_w(sig)) in FLOJAS):
            out.append(g)
            g = []
    for a, b in zip(out, out[1:]):                                           # («social y · ambiental y» no: la palabra floja del final empieza el siguiente)
        while _pl(_w(a[-1])) in FLOJAS and any(_pl(_w(p)) not in FLOJAS for p in a[:-1]) and len(b) < 6 and b[0]['t0'] - a[-1]['t1'] < 0.25:
            b.insert(0, a.pop())
    if len(out) > 1 and len(out[-1]) == 1 and len(out[-2]) <= 4:
        ultima = out.pop()
        out[-1] += ultima
    r = []
    for i, g in enumerate(out):
        sale = out[i + 1][0]['t0'] - 0.10 if i + 1 < len(out) else fin - 0.05
        r.append({'filas': _filas(g, acento if i % 2 == 0 else ''), 'fin': round(max(g[-1]['t0'] + 0.18, sale), 3)})
    return r


def _t(p):
    return round(p['t0'] - ADELANTO_S, 3)


def _titulo(p):
    return _w(p).upper()


def _de_objeto(m, voz, estilo, pack, colores):
    """Las propiedades del dibujo (composición MotionTema) de una pieza de motions_tema, solo el objeto."""
    import motions_tema as MT
    v = dict(m.get('valores') or {})
    quita = ('ancho', 'zona', 'caja', 'x', 'y')
    return dict({k: x for k, x in v.items() if k not in quita}, forma='palabra', rotulo='', piel=MT.vestir_piel(pack, dict(acento=colores[0], acento2=colores[1])))


COLORES = {1: ('#D6FF3B', '#FF2DCB'), 2: ('#E2558A', '#24508C'), 3: ('#5AA0FF', '#F0322F'), 4: ('#C8F21C', '#8E96A8'), 5: ('#F8E3BE', '#F0553B'), 6: ('#D3DF5A', '#B5472F'), 7: ('#F4F2EC', '#DB121E'), 8: ('#FFB53D', '#E8742A'), 9: ('#F4EFE6', '#A4513F')}


def planear(palabras, dur, pack='Kinetic', idioma='es', perfil=None, mirada=None, propuesta='B', con_ia=False, pausa_grande=True, vertical=True):
    """El montaje entero como datos, listo para montaje_obra.montar. `palabras`: [{word, start, end}] en segundos del vídeo."""
    P, est, az = PROPUESTAS.get(propuesta, PROPUESTAS['B']), NUMERO.get(str(pack).split(' · ')[0], 1), random.Random(PROPUESTAS.get(propuesta, PROPUESTAS['B'])['semilla'])
    voz = [dict(p, start=float(p['start']), end=max(float(p['end']), float(p['start']) + 0.06)) for p in palabras or [] if _w(p)]
    if len(voz) < 4:
        return None
    tramos = cortar(voz, dur)
    ps = [dict(p, n=i, t0=al_montaje(tramos, p['start']), t1=al_montaje(tramos, p['end'])) for i, p in enumerate(voz)]
    fin = tramos[-1]['t1']
    objs, nombre = _objetos(voz, idioma, perfil, mirada, dur, P, con_ia), None
    if objs and objs[0].get('nombre'):
        nombre = objs.pop(0)
    cifras = _cifras(voz, idioma)
    fs = frases(ps, larga=P['cada'] * 1.12)
    planos, usados = [], []
    nom, dichos = {o['i'] for o in objs}, {}
    tema = _principal(objs, dur)
    donde = _apertura(fs, tema, nombre)
    if tema and donde and clave_de(fs[0], nom) is None and not (nombre and any(p['n'] == nombre['i'] for p in fs[0])):
        donde = 0                                                            # («bueno, hoy les…»: si la primera frase no da para nada, el tema entra ya)
    azar_de = [az.random() for _ in range(len(fs) * 6 + 40)]

    def elige(f, ini, sale, i, primero, ultimo, apurado=False):
        """El mejor plano para lo que se dice entre esos dos segundos."""
        ns, d, r = {p['n'] for p in f}, sale - ini, azar_de[(i * 7 + len(planos)) % len(azar_de)]
        obs = sorted((o for o in objs if o['i'] in ns), key=lambda o: -o['peso'] - (3 if tema and o['objeto'] == tema['objeto'] and tema['objeto'] not in dichos else 0))
        ci = next((x for x in cifras if x['i'] in ns), None)
        k, k11, k9, k6 = (clave_de(f, nom, x) for x in (13, 11, 9, 9 if d < 1.5 else 6))
        manga = 0.5 if primero else 0.04                                     # (el primero siempre es un plano fuerte: se estira lo que haga falta)
        hueco = HUECO_S if pausa_grande and vertical else 0.0                # (al puente se le abre después su momento sin voz: cuenta en lo que dura)
        cabe = lambda t: TIPOS[t]['dura'][0] - manga <= d + (hueco if t == 'puente' else 0.0) <= TIPOS[t]['dura'][2] + manga
        cand = []                                                            # (nota, tipo, cómo se hace)
        if nombre and nombre['i'] in ns:
            cand.append((99, 'nombre', None))
        if donde == i and tema and tema['objeto'] not in dichos and d >= 1.0:
            suyo = next((o for o in obs if o['objeto'] == tema['objeto']), None)
            cand.append((98, 'objeto', suyo or dict(tema, i=-1)))            # (de qué va el vídeo, a la vista antes de los 5 s)
        if k is None and len(f) <= 4 and '?' in str(f[-1]['word']) and cabe('impacto'):
            cand.append((60, 'impacto', 'pregunta'))                         # («¿Por qué?», de golpe y entera)
        if apurado and k is None and 2 < len(f) <= 4 and len(' '.join(_w(p) for p in f)) <= 18 and cabe('impacto'):
            cand.append((25, 'impacto', 'pregunta'))                         # («every single day»: ninguna palabra sola dice nada, las tres sí)
        if primero and k is not None and cabe('gancho'):
            cand.append((60, 'gancho', None))
        if ci and not (abs(ci['valor']) >= 10 or ci['antes'] or ci['despues']):
            ci = None                                                        # («tres errores», «cinco años»: no es una cifra que enseñar)
        for ob in obs:
            t3, veces = EN_3D.get(ob['objeto']), dichos.get(ob['objeto'], [])
            conceptos = sum(p['tipo'] in ('puente', 'estudio', 'muro') for p in planos)
            if t3 != 'puente' and any(o['objeto'] == 'puente' and o['i'] > f[-1]['n'] for o in objs):
                conceptos += 1                                               # (se guarda el sitio del momento grande, que viene después)
            if t3 and t3 not in usados and cabe(t3) and (t3 not in ('puente', 'estudio', 'muro') or conceptos < P['conceptos']) and _cabe_3d(t3, f, ob, d):
                cand.append((50 + ob['peso'], t3, ob))
            if ci and ci['i'] <= ob['i'] <= ci['fin_i'] + 1 and cabe('cifra'):
                continue                                                     # (el dibujo sería el del número: mejor el número)
            if cabe('objeto') and len(veces) < 2 and (not veces or ini - veces[-1] > 9) and usados[-2:] != ['objeto', 'objeto']:
                cand.append(((30 if not ob['comun'] else 19) + ob['peso'] - 8 * len(veces), 'objeto', ob))
        if ci and cabe('cifra'):
            cand.append((44 if not obs else 37, 'cifra', ci))
        nota = lambda j: 12 + _peso(f[j], j, len(f), nom) * 3 + r * 3
        if k9 is not None and cabe('vertigo'):
            cand.append((nota(k9) + 3 - (3 if apurado else 9) * usados[-3:].count('vertigo'), 'vertigo', k9))
        if k11 is not None and len(_w(f[k11])) >= 4 and cabe('estampa') and usados.count('estampa') < P['estampas'] + len(planos) // 9 and 'estampa' not in usados[-4 if apurado else -5:]:
            cand.append((nota(k11) + 2, 'estampa', k11))
        if k6 is not None and cabe('impacto'):
            cand.append((nota(k6) + (4 if d < 1.5 else 0) - (3 if apurado else 9) * usados[-4:].count('impacto'), 'impacto', k6))
        respira = not apurado and not primero and not ultimo and len(usados) > 3 and 'limpio' not in usados[-(9 - P['denso'] // 2):]
        cand.append((29 if respira else 3, 'limpio', k))                     # (solo con ella, para respirar tras varios fuertes; lo que tiene dibujo va antes)
        if not vertical:
            cand = [x for x in cand if x[1] in RELATIVOS]
        cand.sort(key=lambda x: -x[0])
        for _nota, tipo, con in cand + [(0, 'limpio', k)]:
            if usados and usados[-1] == tipo and tipo not in ('limpio', 'objeto', *(('cifra',) if apurado else ())):
                continue
            q = _hacer(tipo, con, f, ini, sale, k, est, pack, ps, planos, P, nombre)
            if q is None:
                continue
            q['tipo'] = tipo
            if planos and _luz(q) == 'clara' and _luz(planos[-1]) == 'clara':      # (dos claros seguidos no contrastan)
                if tipo != 'estampa':
                    continue
                q['luz'] = 'oscura'
            return q, con
    for i, f in enumerate(fs):
        ini = 0.0 if i == 0 else round(f[0]['t0'] - ADELANTO_S * 1.5, 3)
        sale = fin if i == len(fs) - 1 else round(fs[i + 1][0]['t0'] - ADELANTO_S * 1.5, 3)
        if _sin_persona(mirada, f[0]['start'], f[-1]['end']):                # (un plano de recurso del propio vídeo: se ve entero, con su caption)
            planos.append(dict(_hacer('limpio', None, f, ini, sale, None, est, pack, ps, planos, P, nombre), tipo='limpio', ini=ini, fin=sale, sin_persona=True))
            usados.append('limpio')
            continue
        p, con = elige(f, ini, sale, i, i == 0, i == len(fs) - 1)
        if p['tipo'] == 'limpio' and usados.count('limpio') + 1 > (len(usados) + 1) * 0.25:      # (como mucho uno de cada cuatro)
            p, con = elige(f, ini, sale, i, i == 0, i == len(fs) - 1, True)
        for t2, c2, g, a, b in _trocear(p['tipo'], con, f, ini, sale, p, planos):
            if g is f:
                q = p
            elif t2 != 'limpio':
                q = _hacer(t2, c2, g, a, b, clave_de(g, nom), est, pack, ps, planos, P, nombre)
                q = dict(q, tipo=t2) if q else elige(g, a, b, i, False, False, True)[0]
            else:
                q = elige(g, a, b, i, a == 0.0, False, True)[0]
            q.update(ini=a, fin=b)
            planos.append(q)
            usados.append(q['tipo'])
            visto = q.get('objeto_id') or (c2.get('objeto') if isinstance(c2, dict) and q['tipo'] in EN_3D.values() else None)
            if visto:
                dichos.setdefault(visto, []).append(a)
    plan = {'version': 2, 'estilo': est, 'pack': pack, 'propuesta': propuesta, 'nombre': P['nombre'], 'fps': 30, 'fin': fin, 'tramos': tramos, 'planos': planos, 'idioma': idioma,
            'palabras': [{'word': p['word'], 'start': round(p['t0'], 3), 'end': round(p['t1'], 3)} for p in ps], 'temas': sorted({o['tema'] for o in objs if o.get('tema')})}
    if pausa_grande and vertical:
        _abrir_hueco(plan)
    if plan['fin'] > 7:
        _cierre(plan, nombre, _lema(fs, nom, tema and tema['i']), tema and dict(tema, dibujo=_de_objeto(tema, None, est, pack, COLORES[est])))
    _vistas(plan)
    _pasos(plan, az)
    _talla(plan, mirada)
    return plan


QUIETO_S = 2.45                                 # lo más que se aguanta sin un cambio que se note


def cambios(p):
    """Los segundos en los que en ese plano pasa algo que se nota: entra, cae la palabra grande, el objeto, un acercón…"""
    t = [p['ini']] + [float(p[k]) for k in ('golpe', 'empuje', 'brota', 'vuelo', 'remate') if isinstance(p.get(k), (int, float)) and p['ini'] < p[k] < p['fin']]
    for k in ('clave', 'izq', 'der', 'lugar', 'nombre', 'arco', 'remate'):
        v = p.get(k)
        t += [float(x['t']) for x in (v if isinstance(v, list) else [v]) if isinstance(x, dict) and str(x.get('texto') or '').strip() and p['ini'] < x['t'] < p['fin']]
    if isinstance(p.get('grande'), dict):
        t.append(float(p['grande'].get('sale') or p['ini']))
    return sorted(t + [float(x) for k in ('caen', 'tramos') for x in p.get(k) or [] if p['ini'] < x < p['fin']])


def _corte(f, a, b, ideal):
    """Por qué palabra (su índice) partir la frase para que el corte caiga cerca de `ideal`, con al menos 0,75 s a cada lado; None si no hay."""
    van = [i for i in range(1, len(f)) if f[i]['t0'] - a >= 0.75 and b - f[i]['t0'] >= 0.75]
    return min(van, key=lambda i: abs(f[i]['t0'] - ideal) - 1.2 * (f[i]['t0'] - f[i - 1]['t1']) + (0.5 if _pl(_w(f[i - 1])) in FLOJAS else 0.0)) if van else None


def _trocear(tipo, con, f, ini, sale, p, planos):
    """El plano, partido si en él pasa demasiado rato sin que cambie nada: [(tipo, con, frase, ini, fin)…]."""
    entero = [(tipo, con, f, ini, sale)]
    if tipo == 'limpio':
        n = math.ceil((sale - ini) / QUIETO_S - 1e-6)
        if n < 2:
            return entero
        k = _corte(f, ini, sale, ini + (sale - ini) / n)
        if k is None:
            return entero
        m = round(f[k]['t0'] - ADELANTO_S * 1.5, 3)
        return [('limpio', None, f[:k], ini, m)] + _trocear('limpio', None, f[k:], m, sale, None, planos)
    if tipo in ('puente', 'estudio', 'muro', 'balanza', 'red', 'nombre'):
        return entero
    c = sorted(cambios(dict(p, ini=ini, fin=sale)))
    donde = f[con]['n'] if isinstance(con, int) else con.get('i', f[0]['n']) if isinstance(con, dict) else f[0]['n']
    if sale - c[-1] > QUIETO_S:                                              # (cola larga: lo que se dice después, en otro plano)
        k = _corte(f, max(ini + TIPOS[tipo]['dura'][0] - 0.75, c[-1] + 0.1), sale, c[-1] + 1.5)
        if k is not None and f[k]['n'] > donde and (not isinstance(con, dict) or f[k]['n'] > con.get('fin_i', donde)):
            m = round(f[k]['t0'] - ADELANTO_S * 1.5, 3)
            return [(tipo, con, f[:k], ini, m)] + _trocear('limpio', None, f[k:], m, sale, None, planos)
    if len(c) > 1 and c[1] - c[0] > QUIETO_S and planos:                     # (tarda en llegar: lo de antes, en otro plano)
        k = _corte(f, ini, sale - TIPOS[tipo]['dura'][0] + 0.75, c[1] - 1.0)
        if k is not None and f[k]['n'] <= donde:
            m = round(f[k]['t0'] - ADELANTO_S * 1.5, 3)
            return _trocear('limpio', None, f[:k], ini, m, None, planos) + [(tipo, con - k if isinstance(con, int) else con, f[k:], m, sale)]
    return entero


# qué se ve detrás en los planos que usan el vídeo real; los demás tienen un mundo propio y nunca se confunden con el vecino
FONDO_DE = {'limpio': 'real', 'vertigo': 'real', 'gancho': 'tenido', 'nombre': 'oscuro', 'brote': 'oscuro', 'red': 'oscuro', 'impacto': 'oscuro', 'objeto': 'oscuro', 'cifra': 'oscuro'}
VISTAS = {'limpio': ('', 'cerca', 'noche'), 'vertigo': ('', 'noche')}          # cerca: ella más grande · noche: el fondo casi negro y luz de borde · dia: el fondo claro


def firma(p):
    """(fondo, tamaño) con los que se ve un plano: dos seguidos no pueden repetirla."""
    f, v = FONDO_DE.get(p['tipo']), p.get('vista') or ''
    return (v if v in ('noche', 'dia') else f, 'cerca' if v == 'cerca' else 'medio') if f else (p['tipo'], p['ini'])


def _vistas(plan):
    """El tamaño y la luz de cada plano, para que ninguno se parezca al de al lado."""
    ps, ultima, estampa = plan['planos'], '', ''
    for i, p in enumerate(ps):
        if p['tipo'] == 'estampa':                                           # (la misma pared tres veces, no: una clara, una oscura…)
            quiere = 'clara' if estampa != 'clara' else 'oscura'
            if quiere == 'clara' and any(_luz(x) == 'clara' for x in ps[max(0, i - 1):i] + ps[i + 1:i + 2]):
                quiere = 'oscura'
            p['luz'] = estampa = quiere
        if p['tipo'] not in FONDO_DE or p.get('sin_persona'):
            continue
        ops = VISTAS.get(p['tipo'], ('', 'dia'))

        def pega(v):
            f = firma(dict(p, vista=v))
            return (10 * (i > 0 and f == firma(ps[i - 1])) + 3 * (i + 1 < len(ps) and f == firma(ps[i + 1])) + (2 * (v == ultima) if p['tipo'] == 'limpio' else 0) + 0.1 * ops.index(v))
        v = min(ops, key=pega)
        if v:
            p['vista'] = v
        if p['tipo'] == 'limpio':
            ultima = v


def _lema(fs, objeto=(), tema=None):
    """Lo que resume el vídeo, dicho con sus propias palabras: de una a tres seguidas («puentes de información»)."""
    veces = {}
    for f in fs:
        for p in f:
            r = _pl(_w(p)).rstrip('s')
            veces[r] = veces.get(r, 0) + 1
    mejor, nota = None, 0.0
    for f in fs:
        for i in range(len(f)):
            for n in (1, 2, 3):
                g = f[i:i + n]
                if len(g) < n or any(str(p['word']).rstrip()[-1:] in '.,;:?!' for p in g[:-1]) or min(_peso(g[0], 0, 2), _peso(g[-1], 0, 2)) <= 1.0:
                    continue
                t = ' '.join(_w(p) for p in g)
                if len(t) > 24 or any(ch.isdigit() for ch in t) or (n > 1 and re.search(r'[^aeiou](an|en)$', _pl(_w(g[0]))) and len(_w(g[0])) > 5):
                    continue                                                 # («confunden ventas»: un verbo no resume)
                v = 5.0 * any(p.get('n') == tema for p in g) + sum(max(0.0, _peso(p, 0, 2)) for p in g) / n ** 0.45 + 1.5 * any(p.get('n') in objeto for p in g) + 0.8 * max(veces[_pl(_w(p)).rstrip('s')] - 1 for p in g if _pl(_w(p)) not in FLOJAS)

                if v > nota:
                    mejor, nota = t, v
    return mejor


def _apertura(fs, tema, nombre):
    """En qué frase se enseña de qué va el vídeo: donde se nombra, si es pronto; si no, en la primera que empiece antes de los 5 s y no sea la del nombre."""
    if not tema:
        return None
    pronto = [i for i, f in enumerate(fs) if f[0]['t0'] < ABRE_S - 0.7]
    for i in pronto:
        if any(p['n'] == tema['i'] and p['t0'] < ABRE_S - 0.4 for p in fs[i]):
            return i
    libres = [i for i in pronto if not (nombre and any(p['n'] == nombre['i'] for p in fs[i]))]
    return next((i for i in libres if i), libres[0] if libres else None)


def _cargo(palabras, nombre):
    """«…y soy asesor financiero» → «asesor financiero»: lo que dice ser, con sus palabras."""
    ws = [str(p['word']) for p in palabras]
    pl = [_pl(_w({'word': w})) for w in ws]
    j = next((i for i, w in enumerate(pl) if nombre and w == _pl(nombre[-1])), None)
    if j is None:
        return ''
    for i in range(max(0, j - 8), min(len(pl) - 1, j + 9)):
        if pl[i] in ('soy', 'sou', "i'm", 'im', 'am', 'suis', 'sono', 'bin') and pl[i + 1] not in [_pl(x) for x in nombre]:
            out = []
            for w, p in zip(ws[i + 1:i + 6], pl[i + 1:i + 6]):
                if not (p in ('un', 'una', 'a', 'an', 'um', 'uma', 'ein', 'eine', 'une', 'el', 'la', 'the') and not out):
                    if p in FLOJAS and p not in ('de', 'of', 'do', 'da'):
                        break
                    out.append(w.strip('.,;:!?'))
                if w.rstrip()[-1:] in '.,;:!?':
                    break
            while out and _pl(out[-1]) in FLOJAS:
                out.pop()
            t = ' '.join(out[:3])
            return t if 4 <= len(t) <= 28 else ''
    return ''


def _cierre(plan, nombre, lema, tema=None):
    """Un segundo de cierre: quién ha hablado, si lo dijo, y lo que resume el vídeo con sus palabras. Sobre fondo liso, claro u oscuro según lo de antes."""
    a, D, n = plan['fin'], 1.3, str((nombre or {}).get('nombre') or '').split()
    grande = n or (lema or '').split()
    if not grande:
        return
    ult = plan['tramos'][-1]
    plan['tramos'].append({'t0': a, 't1': round(a + D, 4), 'src': round(ult['src'] + ult['t1'] - ult['t0'], 4), 'vel': 0.01})
    k = 1 if n else max(0, len(grande) - 1)
    trozos = [(' '.join(grande[:k]), 'sans')] * bool(k) + [(' '.join(grande[k:]), 'fina')] * bool(grande[k:])
    if not n:
        trozos[0] = (trozos[0][0][:1].upper() + trozos[0][0][1:], trozos[0][1])
    p = {'tipo': 'cierre', 'ini': round(a, 3), 'fin': round(a + D, 3), 'luz': 'oscura' if _luz(plan['planos'][-1]) == 'clara' else 'clara', 'lineas': [{'texto': t, 'tipo': q, 't': round(a + 0.05 + 0.08 * i, 3)} for i, (t, q) in enumerate(trozos)]}
    pie = str((nombre or {}).get('oficio') or '').strip()
    if len(pie) < 4 or _pl(pie) in FLOJAS:
        pie = _cargo(plan['palabras'], n)
    if len(pie) < 4 or _pl(pie) in FLOJAS:
        pie = lema if n and lema else ''
    if pie:
        p['pie'] = {'texto': pie[:1].upper() + pie[1:], 't': round(a + 0.23, 3)}
    if tema:                                                                 # (y encima, el dibujo del tema)
        p.update(objeto_id=tema['objeto'], dibujo=tema['dibujo'], golpe=round(a + 0.12, 3))
    plan['planos'].append(p)
    plan['fin'] = round(a + D, 4)


def _luz(p):
    return p.get('luz') or TIPOS[p['tipo']]['luz']


def _objetos(voz, idioma, perfil, mirada, dur, P, con_ia):
    """Todo lo que se nombra y se puede dibujar (los 182 de motions_tema), uno por palabra; el nombre de quien habla, si lo dice, va primero. También lo que se niega:
    «no mirar la ubicación» enseña la ubicación."""
    try:
        import motions_tema as MT
        pl, lang, van = [MT.plegar(MT._w(p)) for p in voz], MT._lengua(idioma), {}

        def pon(ob, i, peso, m):
            if ob == 'gafete' or (i in van and van[i]['peso'] >= peso):
                return
            if pl[i] in ('run', 'runs', 'running') and i + 1 < len(pl) and pl[i + 1] in ('a', 'an', 'my', 'our', 'the', 'this', 'your'):
                return                                                       # («I run a coffee shop»: no corre nadie)
            v = {'objeto': ob, 'k': m.get('k', 1.0), 'v': MT._datos(dict(m, objeto=ob, i=i), voz, pl, idioma)}
            if m.get('n'):
                v['n'] = m['n']
            van[i] = dict(objeto=ob, i=i, t=float(voz[i]['start']), peso=peso, tema=m.get('tema'), valores=v, comun=bool(m.get('comun')))
        for m in MT.momentos(voz, idioma, perfil):
            suyo = m['entrada'] in tuple(MT.OBJETOS[m['objeto']]['dice'].get(lang) or ())[:2]      # («casa» es muy común, pero para una casa es SU palabra)
            comun = m['comun'] and not suyo
            pon(m['objeto'], int(m.get('i0', m['i'])), 2.0 if comun else 4.2 + min(2.5, max(0.0, m['peso'] - 4.2) * 0.4), dict(m, cifra=None, comun=comun))
        hechas = MT._hechas(pl)
        for i in range(len(pl)):
            if i in van or i in hechas:
                continue
            for ob, entrada, _largo in MT.buscar(pl, i, lang):
                if not MT._otra_cosa(pl[i], entrada, pl, i) and entrada not in MT.COMUNES and pl[i] not in MT.COMUNES and 'anti' not in MT.OBJETOS[ob]['marcas']:
                    pon(ob, i, 4.0, {'objeto': ob, 'i': i})
        if con_ia:                                                           # (lo que además elija la IA va por delante)
            for x in MT.planear(voz, idioma, perfil, mirada, dur, densidad='espectaculo', con_ia=True):
                if x.get('ia') and (x.get('valores') or {}).get('objeto'):
                    van[x['_i']] = dict(objeto=x['valores']['objeto'], i=x['_i'], t=x['golpe'], peso=8.0, tema=x.get('tema'), valores=x['valores'], comun=False)
        out, n = [van[i] for i in sorted(van)], MT._presenta(voz, pl, idioma)
        return [dict(n[0], valores={})] + out if n else out
    except Exception:
        import registro
        registro.excepcion('los objetos del montaje', 'montaje')
        return []


ABRE_S = 5.0                                    # antes de este segundo tiene que verse de qué va el vídeo


def _principal(objs, dur):
    """El objeto del tema del vídeo: el que más veces se nombra de verdad, y mejor si es pronto."""
    suma = {}
    for o in objs:
        x = suma.setdefault(o['objeto'], [0.0, o])
        x[0] += 1.0 if o['comun'] else 4.2
        if x[1]['comun'] and not o['comun']:
            x[1] = o
    vale = {k: min(v[0], 13.0) + (4.0 * (1 - v[1]['t'] / max(1.0, dur)) + (7.0 if v[1]['t'] < ABRE_S else 0.0) if not v[1]['comun'] else 0.0) for k, v in suma.items() if v[0] >= 2.0}      # (casi siempre se dice en la primera frase)
    return suma[max(vale, key=vale.get)][1] if vale else None


def _cifras(voz, idioma):
    try:
        import motions_tema as MT
        pl = [MT.plegar(MT._w(p)) for p in voz]
        out = []
        for a, b, num, uni, val in MT._cifras(voz, idioma):
            f = MT._con_formato(val, num, MT._moneda(pl, a, b, num), idioma, dicho=any(ch.isdigit() for ch in _w(voz[a])))
            out.append(dict(i=a, fin_i=b, valor=f['a'], antes=f['pre'], despues=f['pos'], miles=f['miles'] or '.', decimales=f['dec'], unidad=uni))
        return out
    except Exception:
        return []


def _cabe_3d(tipo, f, ob, d):
    """¿Tiene esta frase lo que ese plano 3D necesita contar?"""
    k = next((j for j, p in enumerate(f) if p['n'] == ob['i']), None)
    if k is None or len(_w(f[k])) > 13:
        return False
    if tipo == 'puente':
        return d >= 1.4
    if tipo == 'balanza':
        return d >= 1.9 and len([p for p in f[k + 1:] if _pl(_w(p)) not in FLOJAS]) >= 2
    if tipo == 'estudio':
        return d >= 1.9 and len(f) >= 4
    if tipo == 'brote':
        return d >= 1.6
    return d >= 1.4


def _hacer(tipo, con, f, ini, fin, k, est, pack, ps, planos, P, nombre):
    """Los campos de un plano de ese tipo para esa frase; None si no se puede."""
    d, resto = fin - ini, lambda *q: [p for p in f if p['n'] not in q]
    es = lambda p: _pl(_w(p)) in FLOJAS
    if tipo == 'limpio':
        q = {'bloques': bloques(f, fin), 'semilla': len(planos)}
        if k is not None and d > 1.2 and len(planos) % 2:
            q['empuje'] = _t(f[k])
        elif d >= 1.5:
            q['quieto'] = True                                               # (la cámara apenas se mueve: aquí cabe la profundidad)
        return q
    if tipo == 'gancho':
        c = f[k]
        antes, luego = f[:k], f[k + 1:]
        if not antes or len(' '.join(_w(p) for p in antes)) > 26:
            return None
        g = {'grande': {'texto': (('¿' if str(antes[0]['word']).lstrip()[:1] == '¿' else '') + _titulo(antes[0])), 'sale': round(max(0.30, (antes[1]['t0'] if len(antes) > 1 else c['t0']) - 0.05), 3)},
             'linea': [{'texto': _titulo(p), 't': _t(p)} for p in antes[1:]], 'clave': {'texto': _titulo(c), 't': max(0.45, _t(c))}}
        if luego:
            txt = ' '.join(_w(p) for p in luego[:-1])
            g['pie'] = {'texto': txt[:34] or ' ', 't': _t(luego[0])}
            g['remate'] = {'texto': _w(luego[-1]) + ('?' if '?' in str(luego[-1]['word']) else ''), 't': _t(luego[-1])}
        else:
            g['pie'] = g['remate'] = {'texto': ' ', 't': fin}
        return g if len(g['remate']['texto']) <= 16 and g['clave']['t'] > g['grande']['sale'] + 0.1 else None
    if tipo == 'nombre':
        n = str(nombre['nombre']).split()
        j = next(i for i, p in enumerate(f) if p['n'] == nombre['i'])
        partes = [f[min(len(f) - 1, j + i)] for i in range(len(n))]
        a, b = (n[0], ' '.join(n[1:])) if len(n) > 1 else (n[0], '')
        if not b or fin - _t(partes[0]) < 0.7:
            return None
        q = {'previo': [{'texto': ' '.join(_w(p) for p in f[:j][-4:]), 't': _t(f[max(0, j - 4)]), 'tipo': 'sans', 'tam': 92, 'dx': 0}] if j else [], 'nombre': [{'texto': a, 't': _t(partes[0])}, {'texto': b, 't': _t(partes[1])}]}
        lugar = [p for p in f[j + len(n):] if _w(p)[:1].isupper()]
        if lugar and fin - lugar[0]['t0'] > 0.35:
            q['lugar'] = {'texto': _titulo(lugar[0]), 't': _t(lugar[0])}
        return q
    if con == 'pregunta':
        t = ' '.join(_titulo(p) for p in f)
        t = f'¿{t}?' if any('¿' in str(p['word']) for p in f) else f'{t}?' if '?' in str(f[-1]['word']) else t
        return {'clave': {'texto': t, 't': max(ini + 0.12, _t(f[0]))}, 'previo': []}
    if tipo in ('vertigo', 'impacto', 'estampa'):
        c = f[con]
        if fin - c['t0'] < 0.42:
            return None
        antes, luego = f[:con], [p for p in f[con + 1:]]
        q = {'clave': {'texto': _titulo(c), 't': max(ini + 0.12, _t(c))}}
        if tipo == 'estampa':
            q['luz'] = 'oscura' if len(planos) % 2 else 'clara'
            b = bloques(antes, q['clave']['t'], '') if len(antes) > 1 else []
            if luego and fin - luego[0]['t0'] > 0.5:
                b += bloques(luego, fin)
            q['bloques'] = b
            return q
        q['previo'] = [{'texto': x['texto'], 't': x['t'], **({'color': 'lima', 'tam': 190} if j and _pl(x['texto'].split()[-1]) not in FLOJAS else {})} for j, x in enumerate(_filas(antes[-5:], ''))] if antes and tipo == 'vertigo' and q['clave']['t'] - antes[0]['t0'] > 0.35 else []
        if luego and tipo == 'vertigo' and fin - luego[0]['t0'] > 0.6:
            q['pie'] = {'texto': ' '.join(_w(p) for p in luego[:4]), 't': _t(luego[0])}
        return q
    if tipo == 'cifra':
        a, b = con['i'], con['fin_i']
        c = next(p for p in f if p['n'] == a)
        q = {k2: con[k2] for k2 in ('valor', 'antes', 'despues', 'miles', 'decimales')}
        q.update(golpe=max(ini + 0.35, round(ps[min(len(ps) - 1, b)]['t0'], 3)), coma=',' if con['miles'] == '.' else '.')
        luego = [p for p in f if p['n'] > b]
        if luego:
            q['pie'] = {'texto': ' '.join(_w(p) for p in luego[:3]), 't': _t(luego[0])}
        antes = [p for p in f if p['n'] < a]
        q['bloques'] = (bloques(antes, c['t0'], '') if len(antes) > 1 else []) + (bloques(luego[3:], fin) if len(luego) > 4 else [])
        return q
    if tipo == 'objeto':
        c = next((p for p in f if p['n'] == con['i']), None)
        if c is None:                                                        # (el tema del vídeo, aunque aquí no se nombre: la palabra grande, la mejor de la frase)
            c = f[k] if k is not None and len(_w(f[k])) <= 11 else f[0]
            con = dict(con, suelto=c is f[0] and _peso(c, 0, 2) <= 0.6)
        q = {'golpe': round(min(max(ini + 0.45, c['t0']), fin - 0.5), 3), 'objeto_id': con['objeto'], 'dibujo': _de_objeto(con, None, est, pack, COLORES[est]), 'sitio': 'detras' if len(planos) % 2 else 'lado', 'bloques': bloques(f, fin)}
        if _peso(c, 0, 2) <= 1.2:                                            # («enseño», «run»: el dibujo sí, la palabra grande no; si hay otra mejor, esa)
            j = clave_de(f, (), 11)
            c, con = (f[j], con) if j is not None and _peso(f[j], j, len(f)) > 1.4 else (c, dict(con, suelto=True))
        if len(_w(c)) <= 11 and not con.get('suelto') and (P['denso'] > 5 or con['i'] < 0) and _peso(c, 0, 2) > 0.6:
            q['clave'], q['sitio'] = {'texto': _titulo(c), 't': _t(c)}, 'detras'
            otras = [p for p in f if p is not c and (p['t0'] < c['t0'] or len(f) > 4)]
            q['bloques'] = bloques(otras, fin) if len(f) > 3 and otras else []
        return q
    c = next(p for p in f if p['n'] == con['i'])
    j = f.index(c)
    if tipo == 'brote':
        t2 = f[j - 1] if j and not es(f[j - 1]) and len(_w(f[j - 1])) + len(_w(c)) <= 22 else None
        arco = [{'texto': _titulo(t2), 't': _t(t2)}, {'texto': _w(c), 'tipo': 'fina', 't': _t(c)}] if t2 else [{'texto': _titulo(c), 't': _t(c)}, {'texto': _w(f[j + 1]) if j + 1 < len(f) and not es(f[j + 1]) else ' ', 'tipo': 'fina', 't': _t(f[j + 1]) if j + 1 < len(f) else fin}]
        antes = f[:j - 1] if t2 else f[:j]
        return {'previo': [dict(x, t=x['t']) for x in _filas(antes[-5:], '')] if len(antes) > 1 else [], 'arco': arco, 'objeto': round(ini + 0.12, 3), 'brota': round(max(ini + 0.3, arco[0]['t'] - 0.25), 3)} if fin - arco[0]['t'] > 0.8 else None
    if tipo == 'puente':
        luego = f[j + 1:]
        antes = [p for p in f[:j]][-3:]
        pie = ' '.join(_w(p) for p in luego[:4])
        sale = fin - 0.05
        return {'previo': _filas(antes, 'lima') if antes else [], 'clave': {'texto': _titulo(c), 't': _t(c)}, 'pie': {'texto': pie or ' ', 't': _t(luego[0]) if luego else fin}, 'vuelo': round(sale, 3), 'tramos': [round(max(ini + 0.5, c['t0'] + 0.05), 3), round(max(ini + 0.9, c['t0'] + 0.5), 3)], 'remate': fin}
    if tipo == 'balanza':
        dos = [p for p in f[j + 1:] if not es(p)][:2]
        if max(len(_w(p)) for p in dos) > 12 or fin - dos[1]['t0'] < 0.45:
            return None
        return {'previo': [], 'clave': {'texto': _titulo(c), 't': _t(c)}, 'izq': {'texto': _titulo(dos[0]), 't': _t(dos[0])}, 'der': {'texto': _titulo(dos[1]), 't': _t(dos[1])}}
    if tipo == 'red':
        luego = f[j + 1:]
        return {'previo': [], 'clave': {'texto': _titulo(c), 't': _t(c)}, 'pie': [{'texto': ' '.join(_w(p) for p in luego[-3:]), 't': _t(luego[-3:][0])}] if luego else [], 'mano': [0, 560]} if len(_w(c)) <= 10 else None
    if tipo == 'estudio':
        t = [ini + 0.45 + (fin - ini - 0.9) * x for x in (0.0, 0.22, 0.44, 0.66, 0.86)]
        antes, luego = f[:j][-3:], f[j + 1:]
        return {'sIni': 1.7, 'previo': {'texto': ' '.join(_w(p) for p in antes) or ' ', 't': _t(antes[0]) if antes else fin}, 'clave': {'texto': _titulo(c), 't': max(ini + 0.1, _t(c))}, 'pie': {'texto': ' '.join(_w(p) for p in luego[-3:-1]) or ' ', 't': _t(luego[-3:][0]) if luego else fin},
                'remate': {'texto': _w(luego[-1]) if luego and len(_w(luego[-1])) <= 11 else ' ', 't': _t(luego[-1]) if luego else fin}, 'caen': [round(x, 3) for x in t]}
    if tipo == 'muro':
        t = [_w(p).capitalize() for p in ps if _peso(p, 0, 2) > 1.7 and len(_w(p)) <= 12]
        t = list(dict.fromkeys(t))[:14]
        dib = ('red', 'mapa', 'montes', 'hojas', 'barras', 'agua', 'sol')
        antes = f[:j][-2:]
        return {'previo': [{'texto': ' '.join(_w(p) for p in antes), 't': _t(antes[0]), 'tipo': 'sans', 'dx': 0}] if antes else [], 'clave': {'texto': _w(c).capitalize(), 't': _t(c)}, 'ordena': 0.85, 'fichas': [{'titulo': x, 'dibujo': dib[i % len(dib)]} for i, x in enumerate(t)]} if len(t) >= 5 else None
    return None


def _abrir_hueco(plan):
    """El momento grande va SIN voz: tras el puente se abren 2,5 s de imagen y sonido (la cámara vuela, encaja lo que falta y se enciende)."""
    i = next((i for i, p in enumerate(plan['planos']) if p['tipo'] == 'puente'), None)
    if i is None:
        return
    p, H = plan['planos'][i], HUECO_S
    V = p['fin']
    x = next((q for q in plan['tramos'] if q['t0'] <= V < q['t1'] + 1e-6), plan['tramos'][-1])
    s, nuevos = x['src'] + V - x['t0'], []
    for q in plan['tramos']:
        if q is x:
            if V - q['t0'] > 0.03:
                nuevos.append(dict(q, t1=round(V, 4)))
            nuevos += [{'t0': round(V, 4), 't1': round(V + 0.6, 4), 'src': round(s, 4), 'vel': 0.35}, {'t0': round(V + 0.6, 4), 't1': round(V + H, 4), 'src': round(s + 0.4 * (H - 0.6), 4), 'vel': -0.4}]
            if q['t1'] - V > 0.03:
                nuevos.append({'t0': round(V + H, 4), 't1': round(q['t1'] + H, 4), 'src': round(s, 4)})
        else:
            nuevos.append(q if q['t1'] <= V + 1e-6 else dict(q, t0=round(q['t0'] + H, 4), t1=round(q['t1'] + H, 4)))
    plan['tramos'], plan['fin'] = nuevos, round(plan['fin'] + H, 4)
    p.update(fin=round(V + H, 3), vuelo=round(V - 0.12, 3), remate=round(V + 1.62, 3), tramos=p['tramos'] + [round(V + x, 3) for x in (0.72, 1.05, 1.38)])
    for q in plan['planos'][i + 1:]:
        _correr(q, H)
    for w in plan['palabras']:
        if w['start'] >= V - 0.05:
            w['start'], w['end'] = round(w['start'] + H, 3), round(w['end'] + H, 3)


_SEGUNDOS = ('t', 'ini', 'fin', 'golpe', 'sale', 'vuelo', 'remate', 'brota', 'objeto', 'empuje', 'desde')


def _correr(x, s):
    """Todo lo que es un segundo dentro de un plano, `s` segundos más tarde."""
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and k in _SEGUNDOS:
                x[k] = round(v + s, 4)
            elif k in ('tramos', 'caen') and isinstance(v, list):
                x[k] = [round(a + s, 4) for a in v]
            elif k != 'dibujo':
                _correr(v, s)
    elif isinstance(x, list):
        for v in x:
            _correr(v, s)


def _pasos(plan, az):
    """Cómo se pasa de un plano a otro: con intención y sin repetir dos veces seguidas."""
    ps, antes = plan['planos'], ''
    for a, b in zip(ps, ps[1:]):
        if a['tipo'] == 'vertigo' and b['tipo'] == 'estudio':
            nom = 'seco'
        elif b['tipo'] == 'muro' or b['tipo'] == 'impacto':
            nom = 'dentro'
        elif a['tipo'] == 'estudio':
            nom = 'cuadro'
        elif _luz(a) == 'clara' or _luz(b) == 'clara':
            nom = az.choice(('subida', 'seco', 'empuje'))
        else:
            nom = az.choice(('empuje', 'latigo', 'seco', 'seco'))
        nom = 'seco' if nom == antes and nom != 'seco' else nom
        corto = min(a['fin'] - a['ini'], b['fin'] - b['ini'])
        if corto < 1.0 and nom not in ('seco', 'empuje'):
            nom = 'empuje'
        x = PASOS[nom]
        if x['sal']:
            a['sal'] = dict(x['sal'])
        if x['ent']:
            b['ent'] = dict(x['ent'])
        b['paso'] = antes = nom


def _talla(plan, mirada):
    """Lo que mide su cabeza en el cuadro (fracción del alto): de ahí sale cuánto hay que acercarse y dónde caben los textos."""
    altos = sorted((c[3] - c[1]) for m in (mirada or {}).get('momentos') or [] for c in (m.get('caras') or [])[:1])
    cara = altos[len(altos) // 2] if altos else 0.085
    plan['cabeza'] = round(min(0.5, max(0.03, cara * 1.30)), 4)              # (de la barbilla a la coronilla: la caja de la cara llega a las cejas)

def segundo_del_video(tramos, t):
    """El segundo del vídeo que se ve en el segundo `t` del montaje."""
    x = next((q for q in tramos if t < q['t1']), tramos[-1])
    return x['src'] + (t - x['t0']) * x.get('vel', 1)


def comprobar(plan):
    """Lo que está mal en un plan (lista de frases; vacía = se puede grabar)."""
    mal, fin = [], 0.0
    for i, p in enumerate(plan.get('planos') or []):
        d = TIPOS.get(p.get('tipo'))
        if d is None:
            mal.append(f"plano {i}: no existe el tipo «{p.get('tipo')}»")
            continue
        nom = f"plano {i} ({p['tipo']})"
        mal += [f'{nom}: falta «{k}»' for k in d['pide'] if k not in p]
        dur, manga = p['fin'] - p['ini'], .51 if i == 0 else .05
        if not d['dura'][0] - manga <= dur <= d['dura'][2] + manga:
            mal.append(f"{nom}: dura {dur:.2f} s (vale de {d['dura'][0]} a {d['dura'][2]})")
        if abs(p['ini'] - fin) > .02:
            mal.append(f'{nom}: empieza en {p["ini"]:.2f} y el anterior acaba en {fin:.2f}')
        fin = p['fin']
    if abs(fin - plan.get('fin', fin)) > .02:
        mal.append(f'los planos acaban en {fin:.2f} y el montaje en {plan["fin"]:.2f}')
    for a, b in zip(plan.get('tramos') or [], (plan.get('tramos') or [])[1:]):
        if abs(a['t1'] - b['t0']) > .001:
            mal.append(f"tramos: hueco entre {a['t1']} y {b['t0']}")
    return mal
