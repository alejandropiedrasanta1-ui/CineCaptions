# CineCaptions · By Cinema Productions
# 1_codigo/emociones.py — v6.13 (plan C14): la emoción de lo que se dice, por reglas, y qué estilo le toca a cada una en un estilo de «Crea tu estilo».
"""
    emocion(texto) -> 'calma' | 'pregunta' | 'alegria' | 'alerta' | 'dato' | 'fuerza'
    repartir(textos, n) -> [0..n-1]          el estilo de cada tramo: cada emoción se queda con el suyo en todo el video

Sin IA: es instantáneo y el mismo texto da siempre lo mismo (la vista de Creativo y Resolve tienen que coincidir). Las palabras son de los seis idiomas
latinos de los captions; en los demás se siguen notando las preguntas, las exclamaciones y las cifras. La «calma» (lo que no destaca) es el primer
estilo que eligió el usuario; las demás emociones toman los siguientes en el orden en que aparecen: así con 2 estilos ya se nota y con 5 cada una tiene
el suyo.
"""
import re
import unicodedata


def _plano(t):
    return ''.join(c for c in unicodedata.normalize('NFD', str(t or '').lower()) if unicodedata.category(c) != 'Mn')


def _raices(texto):
    return tuple(_plano(texto).split())


# raíces: «encant» vale para encanta, encantado, encantó…  Las de 3 letras o menos tienen que ser la palabra entera
ALEGRIA = _raices('''feliz felic alegr encant increibl maravill hermos precios espectacular genial fantastic celebr logr gana gane ganar amor enamor sonri divert emocion
happy amazing awesome love beautiful wonderful great celebrat excit incred fun joy win won
incrivel maravilh lind otim adoro alegria heureux heureuse magnifique adore genial bonheur
glucklich toll wunderbar liebe fantastisch freu bellissim meravigli felice adoro stupend''')
ALERTA = _raices('''peligr cuidado error errores fall fracas nunca jamas perde perdi pierd peor mal malo mala problem miedo trist dolor estaf engana engane engano mentir prohib grave riesg
danger careful warning mistake wrong fail never lose lost worst bad problem fear sad pain scam lie lies risk
perigo cuidad erro nunca perde perdi pior medo triste danger attention erreur jamais perdr perdu pire peur probleme
gefahr vorsicht fehler nie verlier schlimm angst pericol attenzion errore mai peggio paura''')
# palabras que empiezan como una raíz y no tienen nada que ver: «los precios», «no tengas ganas», «amortizar», «paint», «in the fall»…
OTRAS = frozenset('precios ganas fall falls falling'.split())
OTRAS_RAICES = _raices('ganader amorti amorf linder paint malag malab celebrid celebrit gravel nevertheless')
# «no es un problema», «ya no tengo miedo», «sin miedo», «nada mal»: la palabra negada no cuenta. Solo con un verbo de estado en medio: «no cometas
# este error» y «no pierdas tu dinero» son justo un aviso
_NO = frozenset('no ni not nao nicht non'.split())
_SIN = frozenset('sin nada without sem sans ohne senza kein keine pas zero cero isnt wasnt'.split())
_ESTADO = frozenset('''es era fue son eran sea soy eres somos estoy esta estan estaba hay habia tengo tienes tiene tenemos tenia tuve da dan me un una
unos unas ningun ninguna el la mi tu su muy tan mas nada is are was were am be a an any the my your have has so that very
e foi sou tenho tem um uma ha est suis ai de du une des ist bin war ein eine sono ho uno'''.split())
_CIFRA = re.compile(r'\d')


def _negada(palabras, k):
    if k and palabras[k - 1] in _SIN:
        return True
    j = k - 1
    while j >= 0 and k - j <= 4 and palabras[j] in _ESTADO:
        j -= 1
    return 0 <= j < k - 1 and k - j <= 5 and palabras[j] in (_NO | _SIN)


def _hay(palabras, raices):
    return sum(1 for k, w in enumerate(palabras) if any(w == r if len(r) <= 3 else w.startswith(r) for r in raices)
               and w not in OTRAS and not w.startswith(OTRAS_RAICES) and not _negada(palabras, k))


def emocion(texto):
    t = str(texto or '').strip()
    palabras = re.findall(r'\w+', re.sub(r"['’]", '', _plano(t)))
    if re.search(r'[?？؟]', t) or '¿' in t:
        return 'pregunta'
    alegre, alerta = _hay(palabras, ALEGRIA), _hay(palabras, ALERTA)
    if alegre or alerta:
        return 'alegria' if alegre > alerta else 'alerta'
    if re.search(r'[!！]', t) or '¡' in t:
        return 'fuerza'
    return 'dato' if _CIFRA.search(t) else 'calma'


def repartir(textos, n):
    if n <= 1:
        return [0] * len(textos)
    suyo, salida = {'calma': 0}, []
    for t in textos:
        e = emocion(t)
        if e not in suyo:
            suyo[e] = 1 + (len(suyo) - 1) % (n - 1)
        salida.append(suyo[e])
    return salida
