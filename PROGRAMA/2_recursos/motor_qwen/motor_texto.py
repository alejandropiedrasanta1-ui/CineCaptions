# CineCaptions · By Cinema Productions
# 2_recursos/motor_qwen/motor_texto.py — IA de texto Qwen3 Instruct: correcciones, pesos y emojis por frase (modo servidor).
"""IA de texto de CineCaptions (Qwen3 Instruct, local, sin coste por uso).

Corre en el MISMO Python 3.14 del motor de voz (motor_qwen.py). Recibe la
transcripcion palabra por palabra y devuelve:

  * correcciones: errores claros de la transcripcion (palabra mal oida,
    tilde, nombre propio), SIEMPRE una palabra por una palabra en la misma
    posicion, para no mover ningun tiempo;
  * pesos: cuanto importa cada palabra en su frase (0..1). Con eso
    sugerencias_ia arma los grupos contexto / principal / complemento con
    sus reglas de siempre: el modelo aporta el criterio, las reglas el
    diseño, y una respuesta rara no puede romper el layout.

Protocolo por stdout (igual que motor_qwen.py): PROGRESO|f, ESTADO|t,
LISTO|ruta, ERROR|t.

    python motor_texto.py --entrada in.json --salida out.json [--modelo auto|4B|1.7B]
    python motor_texto.py --descargar [--modelo ...]
in.json: {"idioma": "es", "palabras": ["Hoy", "te", ...]}
"""
import argparse
import contextlib
import difflib
import json
import os
import re
import sys
import time
import unicodedata

os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
# v6.12: desde transformers 5.27, cargar un modelo bajaba «kernels» (código de terceros) de internet y sin red fallaba: apagado
os.environ['USE_HUB_KERNELS'] = 'NO'
# v6.07: descargas sin Xet (con Xet una descarga se quedó parada minutos; ver motor_qwen.py)
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
os.environ.setdefault('HF_HUB_ETAG_TIMEOUT', '20')
os.environ.setdefault('HF_HUB_DOWNLOAD_TIMEOUT', '30')

REPOS = {'gemma4': 'google/gemma-4-E4B-it', '4B': 'Qwen/Qwen3-4B-Instruct-2507', '1.7B': 'Qwen/Qwen3-1.7B'}
# v5.46 (banco del 2026-10-26 con 4 videos en español: elige mejores palabras clave y emojis y se equivoca menos al corregir): en GPUs de 15 GB o
# más se bajan Gemma 4 E4B (16 GB, Apache-2.0) y Qwen3-1.7B (para cuando Resolve deja poca VRAM); en las más pequeñas, como antes. El 4B de antes
# sigue valiendo si ya está. v6.02 (el usuario: «tiene muchas IA locales, elimina o unifícalas»): fuera el respaldo Qwen3.5-4B (9,4 GB; pedía más
# VRAM libre que Gemma, así que casi nunca entraba); motor_voz.REPOS_VIEJOS lo borra del disco.
DESCARGAS_GRANDES = ('gemma4', '1.7B')
# v5.3 (medido con 96 palabras en una RTX 5070 Ti): tramos de 90 palabras -> 23,4 s; de 40 -> 10,1 s; de 28 -> 8,2 s; de 20 -> 6,8 s,
# con casi las mismas correcciones, pesos y emojis. La GPU decodifica varios tramos a la vez casi al precio de uno: el tiempo
# lo manda lo que tarda el tramo MAS LARGO, asi que tramos cortos en lote = mucho mas rapido.
TRAMO = 28          # palabras por consulta (cortando en final de frase)
LOTE = 12           # consultas a la vez en la GPU (en lote cuesta casi lo mismo que una)
IDIOMAS = {'es': 'español', 'en': 'inglés', 'pt': 'portugués', 'fr': 'francés', 'de': 'alemán',
           'it': 'italiano', 'ja': 'japonés', 'ko': 'coreano', 'ru': 'ruso', 'zh': 'chino',
           # v6.12: el resto de idiomas del programa y de la voz (iban como «el idioma del texto» y la IA los corregía a ciegas)
           'nl': 'neerlandés', 'tr': 'turco', 'pl': 'polaco', 'ca': 'catalán', 'ar': 'árabe', 'hi': 'hindi', 'id': 'indonesio',
           'sv': 'sueco', 'da': 'danés', 'fi': 'finés', 'cs': 'checo', 'ro': 'rumano', 'hu': 'húngaro', 'el': 'griego', 'vi': 'vietnamita',
           'th': 'tailandés', 'fa': 'persa', 'ms': 'malayo', 'uk': 'ucraniano', 'no': 'noruego'}
# v6.13: los mismos, en inglés, para las instrucciones en inglés (SISTEMA_EN) de los vídeos que no son en español
IDIOMAS_EN = {'en': 'English', 'pt': 'Portuguese', 'fr': 'French', 'de': 'German', 'it': 'Italian', 'ja': 'Japanese', 'ko': 'Korean',
              'ru': 'Russian', 'zh': 'Chinese', 'nl': 'Dutch', 'tr': 'Turkish', 'pl': 'Polish', 'ca': 'Catalan', 'ar': 'Arabic', 'hi': 'Hindi',
              'id': 'Indonesian', 'sv': 'Swedish', 'da': 'Danish', 'fi': 'Finnish', 'cs': 'Czech', 'ro': 'Romanian', 'hu': 'Hungarian',
              'el': 'Greek', 'vi': 'Vietnamese', 'th': 'Thai', 'fa': 'Persian', 'ms': 'Malay', 'uk': 'Ukrainian', 'no': 'Norwegian'}

# v5.2: la paleta de emojis de los videos virales. La IA elige SOLO de aqui
# (todos tienen imagen en el catalogo del programa: lo que llega a Resolve).
PALETA = ('🔥 💰 💸 🤑 📈 📉 🚀 ✅ ❌ ⚠️ 💡 🎯 ⏰ ⏳ 🧠 💪 👀 😱 🤯 😂 😍 🥰 😎 🤔 😅 😭 😡 🙌 👏 👍 '
          '👎 🙏 💯 ⭐ ✨ 🏆 🥇 🎉 🎁 ❤️ 💔 🔑 🔒 📱 💻 🎬 🎥 📸 🎤 🎧 🎵 ⚡ 💥 🌍 ✈️ 🏠 🚗 ⚽ '
          '🍔 ☕ 🍕 🛒 📦 💳 🏦 📊 📝 📚 🎓 💊 🏋️ 😴 🍀 🌱 ☀️ 🌙 ❄️ 🔋 📅 🆕 🆓 💎 👑 🤝 💬 '
          '📣 🔔 👶 🐶 🤫 🤩 😬 🙄 👋 🧩 🛠️ 🔍 📍 💼 🏃 🔄 🗣️ 😤 🥳 🤷 💀 🫡 🧨 🎮 🖥️ 💤 🍿')

SISTEMA = (
    'Eres el mejor editor de subtítulos virales (TikTok, Reels, Shorts, estilo Hormozi). Recibes la '
    'transcripción automática de un vídeo dividida en frases (F1, F2…); cada palabra lleva delante su '
    'número entre corchetes. Devuelve SOLO un JSON:\n'
    '1) "correcciones": errores claros del reconocimiento de voz: palabra mal oída que no encaja '
    '(«bentas» -> «ventas»), tildes que faltan («como» en una pregunta directa o indirecta -> «cómo», '
    '«esta» verbo -> «está», «despues» -> «después», «mas» de cantidad -> «más»), FALTAS DE ORTOGRAFÍA '
    '(letras cambiadas, de más o de menos: «ablando» -> «hablando», «kiero» -> «quiero», '
    '«enpezamos» -> «empezamos», «proyeto» -> «proyecto», «jente» -> «gente», «tambien» -> «también»; '
    'revisa CADA palabra), nombres propios o marcas mal escritos. UNA palabra por UNA palabra: nunca juntes, partas, añadas ni quites '
    'palabras. No cambies el estilo de quien habla: solo errores. Corrige en el MISMO idioma del texto: NUNCA traduzcas una palabra a otro '
    'idioma (en un vídeo en inglés, «Number» y «effects» están bien: no son «Número» ni «efectos»).\n'
    '2) "frases": para CADA frase, sin saltarte ninguna:\n'
    '   "principal": la palabra que hace que alguien deje de deslizar: la cifra, el resultado, la '
    'emoción, el sustantivo que da el giro o el verbo de acción fuerte («duplicamos», «estalló», '
    '«gratis», «nunca», «secreto», «error»). Nunca un verbo genérico («contar», «saber», «hacer», '
    '«ir», «ser», «tener», «decir»), ni artículos, preposiciones, conjunciones, pronombres o muletillas.\n'
    '   "secundaria": otra palabra con carga de la misma frase, o null.\n'
    '   "emoji": un emoji de esta paleta que represente el SIGNIFICADO de la frase (si es figurado, '
    'el sentido figurado: «está que arde» -> 🔥), o null. Ponlo solo en las frases con una idea '
    'visual o emocional clara (más o menos la mitad), sin repetir el mismo en frases seguidas. '
    'Paleta: __PALETA__\n'
    'Ejemplo. Entrada:\n'
    'F1: [0]Así [1]ganamos [2]10.000 [3]euros [4]en [5]un [6]mes.\n'
    'F2: [7]Y [8]nadie [9]te [10]cuenta [11]este [12]error.\n'
    'F3: [13]Te [14]lo [15]boy [16]a [17]explicar [18]paso [19]a [20]paso.\n'
    'Salida:\n'
    '{"correcciones": [[15, "boy", "voy"]], "frases": [{"f": 1, "principal": [2, "10.000"], "secundaria": [1, "ganamos"], '
    '"emoji": "💰"}, {"f": 2, "principal": [12, "error"], "secundaria": [8, "nadie"], "emoji": "❌"}, '
    '{"f": 3, "principal": [18, "paso"], "secundaria": null, "emoji": null}]}\n'
    'Copia el número Y la palabra exactamente como aparecen. Escribe el JSON compacto, en UNA sola línea, sin saltos de línea ni sangría.'
).replace('__PALETA__', PALETA)                     # (v5.5.17: «compacto»: el 1.7B lo sangraba = 2–3 veces más tokens y más espera)


# v6.13 (pedido: «mejora todas las IAs»; banco de 7 textos con Qwen3-1.7B): con las instrucciones y el ejemplo en español, un vídeo en inglés o en
# portugués salía «corregido» al español («study» -> «estudiar», «algorythm» -> «algoritmo», «invista» -> «investe»). Para los idiomas que no
# son español, las MISMAS reglas en inglés y con un ejemplo en inglés.
SISTEMA_EN = (
    'You are the best editor of viral subtitles (TikTok, Reels, Shorts, Hormozi style). You get the automatic transcript of a video split '
    'into sentences (F1, F2…); every word has its number in brackets in front. Return ONLY a JSON:\n'
    '1) "correcciones": clear speech-recognition mistakes: a misheard word that does not fit, SPELLING MISTAKES (wrong, extra or missing '
    'letters: «sistem» -> «system», «recieve» -> «receive», «thats» -> «that\'s»; check EVERY word), missing accents or diacritics, '
    'misspelled names or brands. ONE word for ONE word: never join, split, add or remove words. Do not change the speaker\'s style: only '
    'mistakes. Keep the SAME language as the text: NEVER translate a word into another language and never answer in Spanish. If a word is '
    'fine, do not list it.\n'
    '2) "frases": for EACH sentence, without skipping any:\n'
    '   "principal": the word that makes someone stop scrolling: the figure, the result, the emotion, the noun that gives the twist or the '
    'strong action verb («doubled», «exploded», «free», «never», «secret», «mistake»). Never a generic verb («be», «have», «do», «go», '
    '«say», «know»), nor articles, prepositions, conjunctions, pronouns or filler words.\n'
    '   "secundaria": another strong word of the same sentence, or null.\n'
    '   "emoji": one emoji from this palette that represents the MEANING of the sentence (if figurative, the figurative sense), or null. '
    'Only in the sentences with a clear visual or emotional idea (about half), never the same one in consecutive sentences. '
    'Palette: __PALETA__\n'
    'Example. Input:\n'
    'F1: [0]This [1]is [2]how [3]we [4]made [5]10,000 [6]dollars [7]in [8]a [9]month.\n'
    'F2: [10]And [11]nobody [12]tells [13]you [14]about [15]this [16]mistake.\n'
    'F3: [17]I [18]will [19]explane [20]it [21]step [22]by [23]step.\n'
    'Output:\n'
    '{"correcciones": [[19, "explane", "explain"]], "frases": [{"f": 1, "principal": [5, "10,000"], "secundaria": [4, "made"], '
    '"emoji": "💰"}, {"f": 2, "principal": [16, "mistake"], "secundaria": [11, "nobody"], "emoji": "❌"}, '
    '{"f": 3, "principal": [21, "step"], "secundaria": null, "emoji": null}]}\n'
    'Copy the number AND the word exactly as they appear. Write the JSON compact, on ONE line, with no line breaks or indentation.'
).replace('__PALETA__', PALETA)

# v6.13: la IA LIGERA (Qwen3-1.7B) se perdía contando palabras numeradas: daba el número de una y el texto de otra, elegía artículos y listaba como
# «corregidas» palabras que ya estaban bien. Ella recibe el texto NATURAL, sin números, y contesta con la palabra; aquí se busca en su frase.
SISTEMA_LIGERO = (
    'Eres editor de subtítulos virales. Recibes frases numeradas (F1, F2…) de la transcripción automática de un vídeo. Devuelve SOLO un JSON en una '
    'línea con dos listas.\n'
    '"frases": un objeto por CADA frase, en orden:\n'
    '  "principal": la palabra de ESA frase con más fuerza: una cifra, un resultado, una emoción o el sustantivo clave. Nunca artículos, '
    'preposiciones, pronombres ni verbos comunes (ser, ir, hacer, tener, decir).\n'
    '  "secundaria": otra palabra fuerte de la misma frase, o null.\n'
    '  "emoji": uno de esta paleta que represente la idea de la frase, o null si no hay una idea visual clara. Paleta: __PALETA__\n'
    '"correcciones": pares ["mal escrita", "bien escrita"] SOLO de palabras con faltas o mal oídas («boy» -> «voy», «jente» -> «gente», «despues» -> '
    '«después»). Las palabras bien escritas NO se ponen. Mismo idioma del texto. Si no hay faltas: [].\n'
    'Ejemplo 1. Entrada:\nF1: Así ganamos 10.000 euros en un mes.\nF2: Y nadie te cuenta este error.\nF3: Te lo boy a explicar paso a paso.\n'
    'Salida:\n{"frases": [{"f": 1, "principal": "10.000", "secundaria": "ganamos", "emoji": "💰"}, {"f": 2, "principal": "error", "secundaria": '
    '"nadie", "emoji": "❌"}, {"f": 3, "principal": "paso", "secundaria": null, "emoji": null}], "correcciones": [["boy", "voy"]]}\n'
    'Ejemplo 2. Entrada:\nF1: La constancia lo es todo en el gimnasio.\nF2: Entrena aunque no tengas ganas.\n'
    'Salida:\n{"frases": [{"f": 1, "principal": "constancia", "secundaria": "gimnasio", "emoji": "💪"}, {"f": 2, "principal": "Entrena", '
    '"secundaria": "ganas", "emoji": null}], "correcciones": []}'
).replace('__PALETA__', PALETA)
SISTEMA_LIGERO_EN = (
    'You are an editor of viral subtitles. You get numbered sentences (F1, F2…) from the automatic transcript of a video. Return ONLY a JSON on one '
    'line with two lists.\n'
    '"frases": one object for EACH sentence, in order:\n'
    '  "principal": the strongest word of THAT sentence: a figure, a result, an emotion or the key noun. Never articles, prepositions, pronouns or '
    'common verbs (be, have, do, go, say).\n'
    '  "secundaria": another strong word of the same sentence, or null.\n'
    '  "emoji": one from this palette that represents the idea of the sentence, or null if there is no clear visual idea. Palette: __PALETA__\n'
    '"correcciones": pairs ["misspelled", "fixed"] ONLY for misspelled or misheard words («sistem» -> «system», «thats» -> «that\'s»). Correct words '
    'are NOT listed. Keep the language of the text, never translate. If there are no mistakes: [].\n'
    'Example 1. Input:\nF1: This is how we made 10,000 dollars in a month.\nF2: And nobody tells you about this mistake.\nF3: I will explane it step '
    'by step.\n'
    'Output:\n{"frases": [{"f": 1, "principal": "10,000", "secundaria": "dollars", "emoji": "💰"}, {"f": 2, "principal": "mistake", "secundaria": '
    '"nobody", "emoji": "❌"}, {"f": 3, "principal": "step", "secundaria": null, "emoji": null}], "correcciones": [["explane", "explain"]]}\n'
    'Example 2. Input:\nF1: Consistency is everything at the gym.\nF2: Train even when you are tired.\n'
    'Output:\n{"frases": [{"f": 1, "principal": "Consistency", "secundaria": "gym", "emoji": "💪"}, {"f": 2, "principal": "Train", "secundaria": '
    '"tired", "emoji": null}], "correcciones": []}'
).replace('__PALETA__', PALETA)

# v6.13: palabras SIN CARGA (sin tildes): la IA ligera las daba como palabra clave («las», «el», «que», «tu»; 46 de 122 en el banco). No pueden
# ser principal ni secundaria; si la principal es una de estas y la secundaria no, la secundaria pasa a principal.
VACIAS = {
    'es': 'a al algo ante aqui asi aun aunque cada casi como con cual cuando de del desde donde el ella ellas ellos en entre era eran eres es esa '
          'esas ese eso esos esta estaba estan estas este esto estos fue fueron ha han hasta hay he la las le les lo los mas me mi mis muy ni no '
          'nos o os para pero por porque pues que quien se sea ser si sin sobre son su sus tambien te ti tu tus un una unas uno unos y ya yo usted '
          'ustedes voy va vamos van tengo tiene tienen hacer hace hago estar estoy',
    'en': 'a an and are as at be been but by can do does for from had has have he her his how i if in into is it its just me my no not of on or '
          'our she so than that the their them then there these they this to up us was we were what when which who will with would you your im '
          'thats dont am did get got',
    'pt': 'a o as os um uma uns umas de do da dos das em no na nos nas por para com sem que e ou mas se me te lhe eu tu ele ela voce voces meu '
          'minha seu sua isso isto esse essa este esta aquele ao aos pelo pela como mais muito ja nao sim foi era ser sao estao tem ter vou vai',
    'fr': 'le la les un une des de du au aux et ou mais donc or ni car que qui quoi dont ce cet cette ces je tu il elle on nous vous ils elles me '
          'te se moi toi lui leur mon ma mes ton ta tes son sa ses notre votre en dans sur sous avec sans pour par pas ne plus tres est sont etait '
          'ete etre avoir ai as ont suis es y si comme',
    'de': 'der die das den dem des ein eine einen einem einer eines und oder aber denn weil dass ob ich du er sie es wir ihr mich dich sich mir '
          'dir ihm ihn uns euch mein dein sein ihre unser in im an am auf aus bei mit nach von vom zu zum zur fur uber unter vor nicht kein auch '
          'nur noch schon so wie was wer ist sind war waren hat haben habe wird werden bin bist',
    'it': 'il lo la i gli le un uno una di a da in con su per tra fra e o ma se che chi cui non piu come anche io tu lui lei noi voi loro mi ti si '
          'ci vi mio tuo suo nostro del della dei delle al alla ai alle nel nella dal dalla sul sulla sono era ha hanno ho sei siamo questo questa '
          'quello quella',
}
VACIAS = {k: frozenset(v.split()) for k, v in VACIAS.items()}
_PALETA_LIMPIA = frozenset(g.replace('\ufe0f', '') for g in PALETA.split())


def vacia(palabra, codigo):
    """v6.13: ¿una palabra sin carga (artículo, preposición, pronombre, verbo comodín)? Las cifras nunca lo son."""
    t = ''.join(c for c in unicodedata.normalize('NFD', str(palabra).lower()) if unicodedata.category(c)[0] in 'LN')
    if not t:
        return True
    if any(c.isdigit() for c in t):
        return False
    if t.isascii() and len(t) < 3:
        return True
    return t in VACIAS.get(str(codigo or '')[:2], ())


def tope_respuesta(n_palabras, n_frases):
    """v6.13: lo que como mucho ocupa una respuesta BIEN hecha (≈ 46 tokens por frase y 12 por corrección). Con 900 fijos, la IA ligera seguía
    escribiendo frases inventadas hasta agotar el espacio: 15–20 s por tanda donde bastaban 6."""
    return int(min(900, 140 + 46 * n_frases + 4 * n_palabras))


def correccion_util(original, final):
    """v6.13: ¿la corrección, ya con su puntuación, CAMBIA algo y no estropea? Fuera: la que deja la palabra igual («suerte,» -> «suerte,»: 15 de
    las 34 del banco), la que toca una cifra («7,5%» -> «7.5%») y la que solo quita una mayúscula («Vendimos» -> «vendimos» al empezar frase)."""
    if final == original or any(c.isdigit() for c in original):
        return False
    if final.lower() == original.lower() and sum(c.isupper() for c in final) < sum(c.isupper() for c in original):
        return False
    return True


def frases_de(palabras, desde, hasta, largo_max=16):
    """[(ini, fin)] de las frases del tramo: corta en . ! ? … y, si una frase
    se alarga, en la coma; nunca mas de largo_max palabras."""
    salida, ini = [], desde
    for j in range(desde, hasta):
        w = palabras[j]
        n = j - ini + 1
        fin_fuerte = bool(re.search(r'[.!?…]["»”)]*$', w))
        fin_coma = w.endswith(',') and n >= 9
        if fin_fuerte or fin_coma or n >= largo_max or j == hasta - 1:
            salida.append((ini, j + 1))
            ini = j + 1
    return salida


# v5.4: modo «ortografia»: una pasada que SOLO corrige faltas de ortografia y tildes (sin pesos ni emojis).
SISTEMA_ORTO = (
    'Eres un corrector ortográfico. Corriges en el MISMO idioma del texto y NUNCA traduces palabras a otro idioma. Recibes una transcripción dividida en frases (F1, F2…); cada palabra lleva delante su '
    'número entre corchetes. Devuelve SOLO un JSON {"correcciones": [[n, "palabra mal escrita", "palabra corregida"], ...]}. '
    'Corrige únicamente FALTAS DE ORTOGRAFÍA y tildes: letras cambiadas, de más o de menos (b/v, h, c/s/z, g/j, k/qu, m/n, '
    'rr/r), tildes que faltan o sobran («tambien» -> «también»). UNA palabra por UNA palabra: nunca juntes, partas, añadas ni '
    'quites palabras; no cambies el estilo ni el sentido; no toques nombres propios, números ni palabras de otro idioma. '
    'Revisa CADA palabra. Si no hay faltas devuelve {"correcciones": []}.' + chr(10) +
    'Ejemplo. Entrada:' + chr(10) + 'F1: [0]Enpezamos [1]a [2]ablar [3]del [4]proyeto [5]tenpranito.' + chr(10) +
    'Salida:' + chr(10) + '{"correcciones": [[0, "Enpezamos", "Empezamos"], [2, "ablar", "hablar"], [4, "proyeto", "proyecto"], '
    '[5, "tenpranito.", "tempranito."]]}'
)


_DECIR = __import__('threading').Lock()      # v5.71: los latidos salen de otro hilo; una línea nunca se mezcla con otra


def decir(tipo, texto=''):
    with _DECIR:
        sys.stdout.write(f'{tipo}|{texto}\n')
        sys.stdout.flush()


def vigilar_padre():
    """v6.02 (el usuario: «si está cerrado, ninguna IA local debe ejecutarse»): el programa deja su número de proceso en CINECAPTIONS_PADRE;
    si ese proceso deja de existir, este motor sale YA. Antes solo se enteraba al leer stdin, y eso no pasa mientras carga el modelo (Gemma: 15 GB)
    ni mientras analiza: cerrar el programa a mitad de GO dejaba la IA en la GPU hasta terminar. Sin la variable (pruebas a mano) no hace nada."""
    try:
        pid = int(os.environ.get('CINECAPTIONS_PADRE') or 0)
    except ValueError:
        pid = 0
    if pid <= 0 or pid == os.getpid():
        return
    import threading

    def mirar():
        try:
            if os.name == 'nt':
                import ctypes
                k = ctypes.WinDLL('kernel32', use_last_error=True)
                k.OpenProcess.restype = ctypes.c_void_p
                k.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
                k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
                k.WaitForSingleObject.restype = ctypes.c_uint32
                h = k.OpenProcess(0x00100000, 0, pid)            # SYNCHRONIZE: solo para esperar a que termine
                if not h:
                    if ctypes.get_last_error() != 87:             # (no se pudo mirar: queda el aviso de siempre por stdin)
                        return
                    os._exit(0)                                   # v6.14: 87 = ese proceso ya no existe: el programa se cerró mientras esto arrancaba
                if k.WaitForSingleObject(h, 0xFFFFFFFF) != 0:     # 0 = el programa terminó
                    return
            else:
                while True:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    except OSError:
                        pass
                    time.sleep(2)
        except Exception:
            return
        os._exit(0)
    threading.Thread(target=mirar, daemon=True, name='vigilar-padre').start()


# v5.64: lo que ocupa cada IA de texto al bajarla (GB), para no empezar una descarga que no cabe en el disco
TAMANO_GB = {'gemma4': 16.1, '4B': 8.1, '1.7B': 4.1}


def _completo(ruta):
    """¿Ese snapshot tiene config.json y TODOS sus pesos? Con la caché sin enlaces (HF_HUB_DISABLE_SYMLINKS) un archivo solo llega al snapshot
    cuando terminó de bajar."""
    if not os.path.isfile(os.path.join(ruta, 'config.json')):
        return False
    indice = os.path.join(ruta, 'model.safetensors.index.json')
    if os.path.isfile(indice):
        try:
            with open(indice, encoding='utf-8') as f:
                pesos = set(json.load(f)['weight_map'].values())
        except Exception:
            return False
        return bool(pesos) and all(os.path.isfile(os.path.join(ruta, p)) for p in pesos)
    return os.path.isfile(os.path.join(ruta, 'model.safetensors'))


def ruta_local(repo):
    """v5.64: la carpeta de un snapshot ENTERO de ese repo en la caché de Hugging Face (el de refs/main si lo está; si no, el más reciente que lo
    esté), o None. Cargar desde ahí no pregunta a internet: si Hugging Face publica otra versión (Google lo hizo con Gemma 4 E4B el 2026-11-03),
    GO no se pone a bajar 16 GB en mitad del trabajo, y sin conexión no espera el tiempo de espera de cada archivo."""
    try:
        from huggingface_hub import constants
        base = os.path.join(constants.HF_HUB_CACHE, 'models--' + repo.replace('/', '--'))
        snaps = os.path.join(base, 'snapshots')
        if not os.path.isdir(snaps):
            return None
        try:
            with open(os.path.join(base, 'refs', 'main'), encoding='utf-8') as f:
                principal = f.read().strip()
        except OSError:
            principal = ''
        candidatos = sorted((os.path.join(snaps, d) for d in os.listdir(snaps)), key=lambda r: (os.path.basename(r) != principal, -os.path.getmtime(r)))
        return next((r for r in candidatos if os.path.isdir(r) and _completo(r)), None)
    except Exception:
        return None


def ruta_obligada(repo):
    """v6.12: ruta_local o un error claro: cargar un modelo NUNCA lo descarga (eso es cosa de --descargar). Si falta, quien llama usa su respaldo
    en segundos; antes GO se quedaba esperando una descarga de 4 a 16 GB que nadie veía."""
    ruta = ruta_local(repo)
    if ruta is None:
        raise FileNotFoundError(f'{repo} no está descargado (o quedó a medias)')
    return ruta


def ya_descargado(repo):
    """v5.64: ¿ese repo ya está entero en la caché (alguna versión)? Sin preguntar a internet."""
    return ruta_local(repo) is not None


def _a_medias_gb(clave):
    """v6.13: GB de esa IA que ya están en el disco en un trozo a medias (se retoman: no hay que volver a tener sitio para ellos)."""
    try:
        from huggingface_hub import constants
        blobs = os.path.join(constants.HF_HUB_CACHE, 'models--' + REPOS[clave].replace('/', '--'), 'blobs')
        mayor = {}
        for n in os.listdir(blobs):
            if n.endswith('.incomplete'):
                sha = n.split('.')[0]
                mayor[sha] = max(mayor.get(sha, 0), os.path.getsize(os.path.join(blobs, n)))
        return sum(mayor.values()) / 1024 ** 3
    except Exception:
        return 0.0


def cabe_en_disco(clave):
    """v5.64: (cabe, GB libres) en el disco de la caché de Hugging Face para bajar esa IA (+ 2 GB de margen)."""
    try:
        import shutil
        from huggingface_hub import constants
        carpeta = constants.HF_HUB_CACHE
        while carpeta and not os.path.isdir(carpeta):
            carpeta = os.path.dirname(carpeta)
        libre = shutil.disk_usage(carpeta or '.').free / 1024 ** 3
    except Exception:
        return True, None
    return libre + _a_medias_gb(clave) >= TAMANO_GB.get(clave, 10.0) + 2.0, round(libre, 1)


def _mps(torch):
    """v5.86: (sí, GB) de la tarjeta de una Mac con Apple Silicon: lo que Metal le deja usar de la memoria unificada."""
    try:
        if sys.platform != 'darwin' or not torch.backends.mps.is_available():
            return False, 0.0
        try:
            return True, torch.mps.recommended_max_memory() / 1024 ** 3
        except Exception:
            return True, os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1024 ** 3 * 2 / 3
    except Exception:
        return False, 0.0


def elegir(pedido):
    import torch
    if not torch.cuda.is_available():
        hay, memoria = _mps(torch)
        if hay:                          # (v5.86, Mac: Gemma va ENTERA a la tarjeta —sin la RAM aparte de _cargar_gemma—: pide más que en NVIDIA)
            if pedido in REPOS:
                return pedido, 'mps', torch.bfloat16
            return ('gemma4' if memoria >= 20 else '4B' if memoria >= 12 else '1.7B'), 'mps', torch.bfloat16
        return '1.7B' if pedido not in REPOS else pedido, 'cpu', torch.float32
    vram = torch.cuda.get_device_properties(0).total_memory / 1024 ** 3
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    if pedido in REPOS:
        return pedido, 'cuda:0', dtype
    return ('gemma4' if vram >= 15 else '4B' if vram >= 9.5 else '1.7B'), 'cuda:0', dtype


def _gemma_en_ram(modelo):
    """v5.46: Gemma 4 E4B en ~8,7 GB de GPU: sus «per-layer embeddings» (5,25 GB, solo se CONSULTAN) quedan en la RAM y las torres de audio y
    visión (no se usan) también; el resto va a la GPU (medido: pico de 11 GB con el LOTE de 12). Con device_map de accelerate la parte en la RAM
    quedaba en «meta» y generate() fallaba (Tensor.item() cannot be called on meta tensors): se reparte a mano.
    v6.14: devuelve (modelo, lo que va a la tarjeta), todavía todo en la RAM: lo sube Sitio (sitio_ia)."""
    import torch
    lm = modelo.model.language_model
    tabla = lm.embed_tokens_per_layer

    class EnRam(torch.nn.Module):
        """v6.14: de la RAM solo salen las filas DISTINTAS (un lote de 12 preguntas repite 12 veces las mismas instrucciones: 15 veces menos que copiar) y la
        cuenta (× 16, exacta) se hace en la tarjeta. Los mismos números que antes."""

        def __init__(self, t):
            super().__init__()
            self.t = t
            self._cerca = None

        def forward(self, ids, *a, **k):
            distintas, donde = torch.unique(ids, return_inverse=True)
            filas = self.t.weight[distintas.to('cpu')].to('cuda:0')
            return (filas * self.t.scalar_embed_scale)[donde]

        def cerca(self):
            """Las filas más usadas, en la tarjeta, para escribir sin ir y volver a la RAM en cada palabra (pasos_grabados.Cerca). Aparcar las suelta."""
            if self._cerca is None:
                import pasos_grabados as pg
                self._cerca = pg.Cerca(lambda ids: self.t.weight[torch.tensor(ids)] * self.t.scalar_embed_scale, self.t.weight.shape[0], self.t.weight.shape[1],
                                       self.t.weight.dtype, torch.device('cuda:0'))
            return self._cerca

        def soltar(self):
            self._cerca = None
    lm.embed_tokens_per_layer = EnRam(tabla)
    type(modelo).device = property(lambda s: torch.device('cuda:0'))
    return modelo, [hijo for nombre, hijo in lm.named_children() if nombre != 'embed_tokens_per_layer'] + [modelo.lm_head]


def tramos(palabras):
    """Trozos de ~TRAMO palabras que terminan en final de frase si se puede."""
    salida, desde = [], 0
    n = len(palabras)
    while desde < n:
        hasta = min(n, desde + TRAMO)
        if hasta < n:
            for j in range(hasta, max(desde + TRAMO // 2, desde + 1), -1):
                if re.search(r'[.!?…]["»”)]*$', palabras[j - 1]):
                    hasta = j
                    break
        salida.append((desde, hasta))
        desde = hasta
    return salida


def _sin_tildes(t):
    return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c)[0] in 'LN')


LETRAS_PROPIAS = {'en': set(), 'es': set('áéíóúüñÁÉÍÓÚÜÑ'), 'pt': set('áâãàéêíóôõúçÁÂÃÀÉÊÍÓÔÕÚÇ'), 'fr': set('àâæçéèêëîïôœùûüÿÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸ'),
                  'de': set('äöüßÄÖÜ'), 'it': set('àèéìíîòóùúÀÈÉÌÍÎÒÓÙÚ')}


def traduce(original, nueva, idioma):
    """v5.4.51: ¿la «corrección» mete letras que el idioma del texto no usa? (la IA, con instrucciones en español, «corregía» «Number» -> «Número»
    en un vídeo en inglés). Entonces no es una corrección: es una traducción, y se descarta."""
    propias = LETRAS_PROPIAS.get(str(idioma or '')[:2])
    if propias is None:
        return False
    nuevas = {c for c in str(nueva) if ord(c) > 127 and c.isalpha()} - {c for c in str(original)}
    return any(c not in propias for c in nuevas)


def correccion_aceptable(original, nueva, umbral=0.55):
    """Que la 'correccion' se parezca a lo que se oyo (no una reescritura)."""
    a, b = _sin_tildes(original), _sin_tildes(nueva)
    if not b or a == b and original == nueva:
        return False
    if a == b:
        return True  # solo tildes o mayusculas
    return difflib.SequenceMatcher(None, a, b).ratio() >= umbral


def con_puntuacion(original, nueva):
    """Si el modelo se comio la puntuacion pegada, se la devolvemos."""
    pre = re.match(r'^[¿¡"«“(\[]*', original).group(0)
    post = re.search(r'[.,;:!?…"»”)\]]*$', original).group(0)
    nucleo = nueva.strip()
    if pre and not nucleo.startswith(pre):
        nucleo = pre + nucleo.lstrip('¿¡"«“([')
    if post and not nucleo.endswith(post):
        nucleo = nucleo.rstrip('.,;:!?…"»”)]') + post
    return nucleo


def ubicar(palabras, desde, hasta, g, texto, corregidas=None):
    """La posicion real de la palabra que el modelo nombro: los modelos se
    equivocan contando, asi que se busca la palabra cerca del numero. Vale
    tambien la palabra YA corregida (el modelo nombra «ventas» donde la
    transcripcion dice «bentas»)."""
    if texto is None:
        return g if desde <= g < hasta else None
    objetivo = _sin_tildes(texto)
    if not objetivo:
        return None
    corregidas = corregidas or {}
    for d in (0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6):
        j = g + d
        if desde <= j < hasta and (_sin_tildes(palabras[j]) == objetivo
                                   or (j in corregidas and _sin_tildes(corregidas[j]) == objetivo)):
            return j
    return None


def ubicar_en(palabras, a, b, g, texto, corregidas=None):
    """v6.13: como ubicar(), pero SOLO dentro de una frase [a, b): la aparición de esa palabra más cercana al número que dio el modelo."""
    objetivo = _sin_tildes(texto)
    if not objetivo:
        return None
    corregidas = corregidas or {}
    hay = [j for j in range(a, b) if _sin_tildes(palabras[j]) == objetivo or (j in corregidas and _sin_tildes(corregidas[j]) == objetivo)]
    return min(hay, key=lambda j: abs(j - g)) if hay else None


def _elegida(par):
    """La palabra que nombró el modelo: [12, "error"] -> (12, 'error') o "error" -> (None, 'error'). (None, '') si no hay."""
    if isinstance(par, str):
        return None, par
    try:
        return int(par[0]), str(par[1])
    except Exception:
        return None, ''


def donde_corregir(palabras, desde, hasta, vieja, nueva):
    """v6.13: las posiciones de una corrección SIN número. Con la palabra una sola vez en el trozo, esa. Repetida, todas solo si es una falta de
    verdad («jente»): si lo único que cambia es la tilde («mas» -> «más», «esta» -> «está») unas pueden estar bien y otras no, y no se toca ninguna."""
    def pelada(w):
        return w.strip('.,;:!?…¿¡"«»“”()[]').lower()
    hay = [j for j in range(desde, hasta) if pelada(palabras[j]) == pelada(vieja)]
    return hay if len(hay) == 1 or _sin_tildes(vieja) != _sin_tildes(nueva) else []


def leer_json(texto):
    m = re.search(r'\{.*\}', texto, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except Exception:
        try:
            return json.loads(re.sub(r',\s*([\]}])', r'\1', m.group(0)))
        except Exception:
            return {}


def leer_lista(texto, clave):
    """v6.12: los objetos de la lista "clave": [{…}, {…}] de una respuesta, aunque el JSON esté CORTADO (se acabó el espacio de la respuesta) o
    tenga un objeto mal escrito: se lee cada {…} por su lado y solo se pierde el malo. Antes una coma de más o un corte al final tiraba la tanda
    entera (con «Motions completo», hasta 18 frases sin su motion)."""
    r = leer_json(texto).get(clave)
    if isinstance(r, list):
        return r
    m = re.search(r'"%s"\s*:\s*\[' % re.escape(clave), texto)
    if not m:
        return []
    salida, nivel, ini, en_cadena, escape = [], 0, None, False, False
    for j in range(m.end(), len(texto)):
        c = texto[j]
        if en_cadena:
            if escape:
                escape = False
            elif c == '\\':
                escape = True
            elif c == '"':
                en_cadena = False
            continue
        if c == '"':
            en_cadena = True
        elif c == '{':
            if nivel == 0:
                ini = j
            nivel += 1
        elif c == '}' and nivel:
            nivel -= 1
            if nivel == 0:
                o = leer_json(texto[ini:j + 1])
                if o:
                    salida.append(o)
        elif c == ']' and nivel == 0:
            break
    return salida


def _segmento(texto, clave):
    """El [...] que sigue a "clave": en el texto, con los corchetes
    equilibrados (ignorando los que van dentro de comillas), o None."""
    m = re.search(r'"%s"\s*:\s*\[' % re.escape(clave), texto)
    if not m:
        return None
    i = m.end() - 1
    nivel, en_cadena, escape = 0, False, False
    for j in range(i, len(texto)):
        c = texto[j]
        if en_cadena:
            if escape:
                escape = False
            elif c == '\\':
                escape = True
            elif c == '"':
                en_cadena = False
            continue
        if c == '"':
            en_cadena = True
        elif c == '[':
            nivel += 1
        elif c == ']':
            nivel -= 1
            if nivel == 0:
                return texto[i:j + 1]
    return None


def leer_tolerante(texto):
    """Como leer_json, pero si el JSON entero no vale (el modelo a veces
    escribe «"a" -> "b"»), lee cada seccion por su lado."""
    r = leer_json(texto)
    if r:
        return r
    r = {}
    r['frases'] = leer_lista(texto, 'frases')               # (v6.12: objeto a objeto: una respuesta cortada conserva las frases ya escritas)
    seg = _segmento(texto, 'correcciones') or ''
    pares = [[int(n), a, b] for n, a, b in re.findall(r'\[\s*(\d+)\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*\]', seg)]
    pares += [[None, a, b] for a, b in re.findall(r'"([^"]+)"\s*-+>\s*"([^"]+)"', seg)]
    r['correcciones'] = pares
    return r


def _carpeta_propia():
    """El Python del motor es «embebido» y no pone la carpeta del script en sys.path."""
    aqui = os.path.dirname(os.path.abspath(__file__))
    if aqui not in sys.path:
        sys.path.insert(0, aqui)


def cargar(pedido, en_ram=False):
    """(tokenizador, modelo, repo, dispositivo) — lo caro, una vez. v6.14: `en_ram` = todo listo pero sin tocar aún la tarjeta (la está usando la voz):
    modelo.sitio.subir() la ocupa cuando toque; None si no se puede preparar así (una tarjeta sin bf16, unos pesos que no se dejan abrir). Sin `sitio` (Mac,
    procesador, tarjetas sin bf16) se carga donde va a trabajar, como siempre."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    _carpeta_propia()
    import sitio_ia
    modelo_clave, dispositivo, dtype = elegir(pedido)
    repo = REPOS[modelo_clave]
    decir('ESTADO', f'Cargando la IA de texto ({repo.split("/")[1]})')
    t0 = time.time()
    fuente = ruta_obligada(repo)                           # (v5.64: lo que ya está en el equipo, sin preguntar a Hugging Face)
    tok = AutoTokenizer.from_pretrained(fuente)
    tok.padding_side = 'left'
    sitio = None
    if str(dispositivo).startswith('cuda') and (modelo_clave == 'gemma4' or dtype == torch.bfloat16):
        modelo = sitio_ia.abrir(fuente, dtype)
        abierto = modelo is not None
        if en_ram and not abierto:
            return None
        if modelo_clave == 'gemma4':
            modelo, partes = _gemma_en_ram(modelo if abierto else AutoModelForCausalLM.from_pretrained(fuente, dtype=dtype, device_map='cpu'))
        elif abierto:
            partes = [modelo]
        else:
            modelo, partes = AutoModelForCausalLM.from_pretrained(fuente, dtype=dtype, device_map=dispositivo), []
        sitio = sitio_ia.Sitio(partes, dispositivo, al_bajar=modelo.model.language_model.embed_tokens_per_layer.soltar if modelo_clave == 'gemma4' else None)
        if not en_ram:
            sitio.subir()
        if not abierto:                                    # (si hubo que leerlos a memoria propia no se guardan ahí: a la tarjeta, como siempre)
            sitio = None
    elif en_ram:
        return None
    else:
        modelo = AutoModelForCausalLM.from_pretrained(fuente, dtype=dtype, device_map=dispositivo)
    modelo.eval()
    modelo.sitio = sitio
    decir('ESTADO', f'IA de texto lista en {time.time() - t0:.1f} s' + (' (esperando a que la voz deje libre la tarjeta)' if en_ram and sitio else ''))
    return tok, modelo, repo, dispositivo


def _mensaje(tok, sistema, usuario):
    """La conversación con la plantilla del modelo (sin «pensar» en voz alta)."""
    conversacion = [{'role': 'system', 'content': sistema}, {'role': 'user', 'content': usuario}]
    try:
        return tok.apply_chat_template(conversacion, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(conversacion, tokenize=False, add_generation_prompt=True)


def _es_sin_memoria(e):
    return 'OutOfMemory' in type(e).__name__ or 'out of memory' in str(e).lower()


def _escribir_respuesta(modelo, tok, entradas, max_nuevos, extra=None):
    """v6.14: las palabras que escribe la IA (los números de cada fila, sin la pregunta): con el paso grabado en la tarjeta (pasos_grabados: la misma respuesta
    en mucho menos tiempo) o, donde no se puede (Mac, procesador) o si falla, con generate() como siempre."""
    import torch
    _carpeta_propia()
    pg = None
    try:
        import pasos_grabados as pg
        if pg.sirve(modelo):
            return pg.generar(modelo, entradas, max_nuevos, extra)
    except Exception as e:
        if _es_sin_memoria(e):
            raise
        if pg is not None:
            pg.apagar()
        decir('ESTADO', f'Sigo sin el paso grabado ({type(e).__name__})')
    with torch.inference_mode():
        out = modelo.generate(**entradas, **(extra or {}), max_new_tokens=max_nuevos, do_sample=False, pad_token_id=tok.pad_token_id or tok.eos_token_id)
    return out[:, entradas['input_ids'].shape[1]:]


def responder(tok, modelo, mensajes, max_nuevos, etiqueta=''):
    """v6.12: las respuestas del modelo a un lote de mensajes (lo que repetían los cinco modos). Si el lote no cabe en la memoria que queda (Resolve
    abierto, un navegador…), se parte en dos y se sigue: antes un «CUDA out of memory» tiraba el análisis entero y GO se quedaba sin la IA.
    La plantilla de Gemma ya trae su marca de inicio (<bos>): no se pide otra (hoy su tokenizador no la duplica; medido el 2026-12-24)."""
    import torch
    bos = getattr(tok, 'bos_token', None)
    con_marcas = not (bos and mensajes and mensajes[0].startswith(bos))
    try:
        entradas = tok(mensajes, return_tensors='pt', padding=True, add_special_tokens=con_marcas).to(modelo.device)
        out = _escribir_respuesta(modelo, tok, entradas, max_nuevos)
        textos = [tok.decode(fila, skip_special_tokens=True) for fila in out]
    except Exception as e:
        if not _es_sin_memoria(e) or len(mensajes) < 2:
            raise
        textos = None                                       # (fuera del except: la traza retiene los tensores de la GPU)
    if textos is None:
        entradas = out = None
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
        mitad = len(mensajes) // 2
        decir('ESTADO', f'Poca memoria en la tarjeta: sigo de {mitad} en {mitad}')
        return responder(tok, modelo, mensajes[:mitad], max_nuevos, etiqueta) + responder(tok, modelo, mensajes[mitad:], max_nuevos, etiqueta)
    if os.environ.get('CINECAPTIONS_DEPURAR_IA'):
        for t in textos:
            sys.stderr.write(f'RESPUESTA {etiqueta}:\n{t}\n')
    return textos


def analizar(entrada, salida, pedido):
    tok, modelo, repo, dispositivo = cargar(pedido)
    analizar_con(tok, modelo, repo, dispositivo, entrada, salida)


def calentar(tok, modelo):
    """Una generacion corta: la primera de CUDA inicializa nucleos y tarda varios segundos; asi la del usuario no la paga."""
    try:
        import torch
        t0 = time.time()
        conversacion = [{'role': 'system', 'content': 'Responde con una sola palabra.'},
                        {'role': 'user', 'content': 'F1: [0]Hola [1]mundo.'}]
        try:
            texto = tok.apply_chat_template(conversacion, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        except TypeError:
            texto = tok.apply_chat_template(conversacion, tokenize=False, add_generation_prompt=True)
        entradas = tok([texto, texto], return_tensors='pt', padding=True).to(modelo.device)
        _escribir_respuesta(modelo, tok, entradas, 16)
        decir('ESTADO', f'IA de texto calentada en {time.time() - t0:.1f} s')
    except Exception as e:
        decir('ESTADO', f'Calentamiento omitido ({type(e).__name__})')


def hay_pedido():
    """v6.12: ¿hay ya algo escrito en la entrada (un pedido esperando)? SIN leerla: en Windows, un hilo leyendo stdin mientras se importan torch o
    transformers los deja colgados (las DLL preguntan por ese mismo «handle» y esperan a que acabe la lectura; medido: 7 minutos parado)."""
    try:
        if sys.platform == 'win32':
            import ctypes
            import msvcrt
            from ctypes import wintypes
            n = wintypes.DWORD(0)
            mirar = ctypes.WinDLL('kernel32').PeekNamedPipe
            mirar.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
            return bool(mirar(msvcrt.get_osfhandle(sys.stdin.fileno()), None, 0, None, ctypes.byref(n), None)) and n.value > 0
        import select
        return bool(select.select([sys.stdin], [], [], 0)[0])
    except Exception:
        return False


def adelantar_pesos(clave):
    """v6.13: lo que ya hacía la voz (motor_qwen.adelantar_pesos, v6.12: 23,2 -> 16,1 s en frío): mientras se importan torch y transformers, un hilo
    lee los pesos para que al cargarlos ya estén en la memoria de archivos del sistema. Solo si caben en la RAM LIBRE con holgura: si no, Windows
    tiraría lo leído (y lo de los demás programas) para nada. Devuelve el hilo, o None."""
    import threading
    try:
        carpeta = ruta_local(REPOS[clave])
        archivos = [os.path.join(carpeta, n) for n in sorted(os.listdir(carpeta)) if n.endswith('.safetensors')]
        import psutil
        if sum(os.path.getsize(a) for a in archivos) * 1.4 > psutil.virtual_memory().available:
            return None
    except Exception:
        return None

    def leer():
        trozo = bytearray(8 << 20)
        try:
            for a in archivos:
                with open(a, 'rb', buffering=0) as f:
                    while f.readinto(trozo):
                        pass
        except OSError:
            pass
    h = threading.Thread(target=leer, daemon=True, name='adelantar-pesos')
    h.start()
    return h


def servidor(pedido, inactivo, espera=False):
    """v5.2: el modelo queda cargado y atiende pedidos por stdin (una linea
    JSON {"entrada", "salida"} por pedido) hasta 'inactivo' segundos sin
    trabajo: «Marcar con IA» la segunda vez tarda segundos, no lo que tarda
    cargar 8 GB. Al terminar escribe FIN (y libera la memoria de la GPU).
    v6.14: `espera` = arranca mientras la voz aún usa la tarjeta: importa y prepara los pesos en la RAM y no sube hasta que le digan «tarjeta» (o le llegue un
    pedido). Con «aparcar» deja la tarjeta libre y sigue vivo: el siguiente GO no vuelve a arrancar de cero."""
    import queue
    import threading
    # v5.46: un LATIDO mientras arranca (importar torch) y carga los pesos: Gemma 4 E4B son 16 GB del disco a la RAM y luego a la GPU; sin
    # ninguna línea en 100 s ia_texto lo daba por colgado (SIN_SENAL_S) y en un disco lento nunca llegaba a cargar
    cargando = threading.Event()

    def latido():
        t0 = time.time()
        while not cargando.wait(15):
            decir('ESTADO', f'Cargando la IA de texto… {int(time.time() - t0)} s')
    threading.Thread(target=latido, daemon=True).start()
    adelantar_pesos(pedido)                               # v6.13 (con «auto» no hay clave: como siempre)
    try:
        cargado = cargar(pedido, en_ram=True) if espera else cargar(pedido)
        _carpeta_propia()
        import sitio_ia
        fria = bool(espera)                               # (aún sin tocar la tarjeta)
        # (cargado = None: aquí no se puede preparar en la RAM; se carga cuando digan que la tarjeta está libre, nunca antes: la está usando la voz)
        tok, modelo, repo, dispositivo = cargado or (None, None, REPOS.get(pedido, str(pedido)), 'cuda:0')
        sitio = getattr(modelo, 'sitio', None)
        if not fria:
            sitio_ia.con_prisa(dispositivo)
            if not hay_pedido():                          # v6.12: con un pedido ya esperando, la primera pasada es la suya
                calentar(tok, modelo)
    finally:
        cargando.set()
    cola = queue.Queue()

    def leer():
        for linea in sys.stdin:
            cola.put(linea)
        cola.put(None)
    threading.Thread(target=leer, daemon=True).start()
    decir('LISTA', repo)

    def ocupar():
        """Los pesos, a la tarjeta (si aún no están)."""
        nonlocal tok, modelo, repo, dispositivo, sitio
        if modelo is None and cargado is None:
            tok, modelo, repo, dispositivo = cargar(pedido)
            sitio = getattr(modelo, 'sitio', None)
        elif sitio and not sitio.dentro:
            sitio.subir()
        else:
            return False
        decir('OCUPADA', '')
        sitio_ia.con_prisa(dispositivo)
        return True

    @contextlib.contextmanager
    def con_latido():
        """v5.71: LATIDO mientras trabaja. En un equipo lento (CPU, GPU ocupada) una tanda de generate() pasa de 100 s sin ninguna línea e ia_texto la mataba por
        «colgada» (SIN_SENAL_S): dos veces = IA desactivada toda la sesión (lo reportó un cliente). v6.14: también mientras sube a la tarjeta."""
        hecho = threading.Event()

        def latir():
            while not hecho.wait(15):
                decir('LATIDO', '')
        threading.Thread(target=latir, daemon=True).start()
        try:
            yield
        finally:
            hecho.set()
    while True:
        try:
            # (esperando a la voz: un video de una hora tarda minutos · aparcada en la RAM no estorba a nadie: aguanta más entre un GO y otro)
            linea = cola.get(timeout=max(inactivo, 900.0) if fria else inactivo if not sitio or sitio.dentro else max(inactivo, 480.0))
        except queue.Empty:
            if sitio and sitio.dentro:                    # v6.14: un rato sin trabajo: primero deja libre la tarjeta y, si sigue sin haberlo, se cierra
                linea = 'aparcar'
            else:
                break
        if linea is None or linea.strip() == 'salir':
            break
        linea = linea.strip()
        if not linea:
            continue
        if linea == 'aparcar':
            if not sitio and str(dispositivo).startswith('cuda') and (modelo is not None or cargado is not None):
                break                                     # (cargada directamente en la tarjeta: no se puede aparcar)
            if sitio:
                sitio.bajar()
            decir('APARCADA', f'{sitio.retiene():.2f}' if sitio else '')
            continue
        if linea == 'tarjeta':
            try:
                with con_latido():
                    t0 = time.time()
                    if ocupar():
                        decir('ESTADO', f'IA de texto en la tarjeta en {time.time() - t0:.1f} s')
                        if fria and cola.empty():
                            calentar(tok, modelo)
                        fria = False
            except Exception as e:                        # (sin sitio ahora: se queda en la RAM; el pedido lo volverá a intentar)
                decir('ESTADO', f'La IA de texto aún no cabe en la tarjeta ({type(e).__name__})')
            continue
        try:
            with con_latido():
                orden = json.loads(linea)
                ocupar()
                fria = False
                sitio_ia.con_prisa(dispositivo)
                analizar_con(tok, modelo, repo, dispositivo, orden['entrada'], orden['salida'])
        except Exception as e:
            import traceback
            traceback.print_exc(file=sys.stderr)
            decir('ERROR', f'{type(e).__name__}: {e}'.replace('\n', ' ')[:500])
    decir('FIN', 'inactivo')
    os._exit(0)                                           # v6.14: sin desmontar torch pieza a pieza (1-2 s con la tarjeta aún ocupada): el sistema la suelta ya


def analizar_con(tok, modelo, repo, dispositivo, entrada, salida):
    t0 = time.time()
    datos = json.loads(open(entrada, encoding='utf-8').read())
    if datos.get('modo') == 'escenas':                       # v5.4.51: el director de escenas del Tema 5
        return analizar_escenas(tok, modelo, repo, dispositivo, datos, salida)
    if datos.get('modo') == 'motions':                       # v5.5.2: el director de motions del kit de la skill (cualquier tema)
        return analizar_motions(tok, modelo, repo, dispositivo, datos, salida)
    if datos.get('modo') in MODOS_VIENDO:                    # v6.14: mirar, escuchar, repasar y dirigir («Todo por ti»)
        return MODOS_VIENDO[datos['modo']](tok, modelo, repo, dispositivo, datos, salida)
    if datos.get('modo') == 'perfil':                        # v5.5.2: de qué va el video (categoría, tono, iconos)
        return analizar_perfil(tok, modelo, repo, dispositivo, datos, salida)
    if datos.get('modo') == 'revisar':                       # v5.5.8: el vigilante: ¿lo que muestra cada gráfico encaja con lo que se dice?
        return revisar_graficos(tok, modelo, repo, dispositivo, datos, salida)
    palabras = [str(p) for p in datos.get('palabras') or []]
    idioma = IDIOMAS.get(str(datos.get('idioma') or 'es')[:2], 'el idioma del texto')
    codigo = str(datos.get('idioma') or '')[:2]
    modo = str(datos.get('modo') or '')
    trozos = tramos(palabras)
    correcciones, pesos, emojis = {}, {}, {}
    hechos = 0
    decir('PROGRESO', '0.0')
    # v5.71: en CPU un lote de 12 tarda más que el corte por «no avanza» de ia_texto (SIN_AVANCE_S): lotes de 2 dan PROGRESO cada ~1 min
    n_lote = 2 if str(dispositivo).startswith('cpu') else LOTE
    en_espanol = codigo in ('es', '')
    ligera = repo == REPOS['1.7B'] and modo != 'ortografia'
    sistema = (SISTEMA_ORTO if modo == 'ortografia' else (SISTEMA_LIGERO if en_espanol else SISTEMA_LIGERO_EN) if ligera else
               SISTEMA if en_espanol else SISTEMA_EN)
    ultimo_emoji = None
    for k in range(0, len(trozos), n_lote):
        lote = trozos[k:k + n_lote]
        mensajes, cortes, tope = [], [], 0
        for desde, hasta in lote:
            lineas = []
            fr = frases_de(palabras, desde, hasta)
            cortes.append(fr)
            for f, (a, b) in enumerate(fr, 1):
                lineas.append(f'F{f}: ' + ' '.join(palabras[i] if ligera else f'[{i - desde}]{palabras[i]}' for i in range(a, b)))
            if modo == 'ortografia':
                usuario = f'Idioma: {idioma}.\n' + '\n'.join(lineas)
            elif en_espanol:
                # v6.13: cuántas frases hay, dicho al final: la IA ligera devolvía hasta 9 «frases» de un trozo con 3 (las inventaba)
                usuario = (f'Idioma: {idioma}.\n' + '\n'.join(lineas) +
                           f'\nSon {len(fr)} frases (F1 a F{len(fr)}): devuelve {len(fr)} objetos en "frases", ni uno más.')
            else:
                usuario = (f'Language: {IDIOMAS_EN.get(codigo, "the language of the text")}.\n' + '\n'.join(lineas) +
                           f'\nThere are {len(fr)} sentences (F1 to F{len(fr)}): return {len(fr)} objects in "frases", not one more.')
            tope = max(tope, tope_respuesta(hasta - desde, len(fr)))
            mensajes.append(_mensaje(tok, sistema, usuario))
        for (desde, hasta), fr, respuesta in zip(lote, cortes, responder(tok, modelo, mensajes, 400 if modo == 'ortografia' else tope)):
            r = leer_tolerante(respuesta)
            for par in r.get('correcciones') or []:
                if ligera:
                    try:
                        vieja, nueva = str(par[0]), str(par[1])
                    except Exception:
                        continue
                    for g in donde_corregir(palabras, desde, hasta, vieja, nueva):
                        if ' ' not in nueva.strip() and not traduce(palabras[g], nueva, codigo) and correccion_aceptable(palabras[g], nueva):
                            final = con_puntuacion(palabras[g], nueva)
                            if correccion_util(palabras[g], final):
                                correcciones[g] = final
                    continue
                try:
                    if len(par) >= 3:
                        i, vieja, nueva = (int(par[0]) if par[0] is not None else None), str(par[1]), str(par[2])
                    else:
                        i, vieja, nueva = int(par[0]), None, str(par[1])
                except Exception:
                    continue
                if i is None:
                    # sin numero: la palabra tal cual, la primera vez que aparece en el tramo
                    objetivo = _sin_tildes(vieja)
                    g = next((j for j in range(desde, hasta) if _sin_tildes(palabras[j]) == objetivo), None)
                else:
                    g = ubicar(palabras, desde, hasta, desde + i, vieja)
                if g is not None and ' ' not in nueva.strip() and not traduce(palabras[g], nueva, codigo) \
                        and correccion_aceptable(palabras[g], nueva, 0.74 if modo == 'ortografia' else 0.55):
                    final = con_puntuacion(palabras[g], nueva)
                    if correccion_util(palabras[g], final):
                        correcciones[g] = final
            # v6.13: cada frase REAL del trozo recibe como mucho una principal y una secundaria, las dos DENTRO de ella y con carga. La frase la
            # dice la palabra (los modelos numeran mal: «f»: 0, «f»: 7 en un trozo de 3); lo que cae en una frase ya resuelta es inventado.
            resueltas = set()
            for frase in r.get('frases') or []:
                if not isinstance(frase, dict):
                    continue
                try:
                    f = int(frase.get('f')) - 1
                except Exception:
                    f = -1
                n_frase, ubicadas = None, []
                for clave in ('principal', 'secundaria'):
                    i, texto = _elegida(frase.get(clave))
                    if not texto:
                        continue
                    if i is None:
                        i = fr[f][0] - desde if 0 <= f < len(fr) else 0
                    g = None
                    if n_frase is not None:                       # la segunda palabra, en la frase de la primera
                        g = ubicar_en(palabras, fr[n_frase][0], fr[n_frase][1], desde + i, texto, correcciones)
                    else:
                        if 0 <= f < len(fr):
                            g = ubicar_en(palabras, fr[f][0], fr[f][1], desde + i, texto, correcciones)
                        if g is None:
                            g = ubicar(palabras, desde, hasta, desde + i, texto, correcciones)
                        if g is not None:
                            n_frase = next(n for n, (a, b) in enumerate(fr) if a <= g < b)
                    if g is not None and g not in ubicadas:
                        ubicadas.append(g)
                if n_frase is None or n_frase in resueltas:
                    continue
                # (una principal sin carga —«las», «el»— se cae y la secundaria ocupa su sitio)
                elegidas = [g for g in ubicadas if not vacia(correcciones.get(g, palabras[g]), codigo)]
                if not elegidas:
                    continue
                resueltas.add(n_frase)
                pesos[elegidas[0]] = 1.0
                if len(elegidas) > 1:
                    pesos[elegidas[1]] = max(pesos.get(elegidas[1], 0.0), 0.6)
                # v6.13: el emoji, solo de la paleta (la ligera ponía 👥 📌 🍝 🚫: 10 de 91) y nunca el mismo que el de la frase anterior
                glifo = str(frase.get('emoji') or '').strip()
                if glifo.replace('\ufe0f', '') in _PALETA_LIMPIA and glifo != ultimo_emoji:
                    emojis[elegidas[0]] = glifo
                ultimo_emoji = glifo                          # (el de ESTA frase, se haya puesto o no: una frase sin emoji deja libre el anterior)
            hechos += 1
        decir('PROGRESO', f'{hechos / max(1, len(trozos)):.3f}')
    resultado = {'modelo': repo, 'dispositivo': dispositivo, 'segundos': round(time.time() - t0, 1),
                 'correcciones': {str(k): v for k, v in correcciones.items()},
                 'pesos': {str(k): v for k, v in pesos.items()},
                 'emojis': {str(k): v for k, v in emojis.items()}}
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump(resultado, f, ensure_ascii=False)
    decir('LISTO', salida)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# v5.4.51: el DIRECTOR DE ESCENAS del Tema 5 (modo 'escenas'). Recibe las frases de los captions (B1, B2…) y decide qué ilustrar, como el editor
# del video de referencia de la skill «Edit VIRAL Reels with AI»: cada escena es UN objeto (o unos pocos) que dibuja lo que se dice y entra
# justo cuando se nombra (las «anclas» son palabras literales de la frase). Sirve para cualquier tema: cocina, bodas, negocios, deporte…
# in.json: {"modo": "escenas", "idioma": "es", "bloques": ["texto del bloque 1", ...]}  ->  out.json: {"escenas": [{"b", "tipo", "datos", "anclas"}]}
# ---------------------------------------------------------------------------------------------------------------------------------------------
TIPOS_ESCENA = ('lista', 'fichas', 'comparacion', 'pregunta', 'cifra', 'precio', 'grafica', 'reloj', 'avatares', 'calendario', 'estado', 'muestras',
                'app', 'ojo', 'icono')
SISTEMA_ESCENAS = (
    'Eres el mejor editor de motion graphics para reels virales. Recibes las frases de un vídeo, numeradas (B1, B2…). Elige las POCAS frases '
    'que merecen una escena animada que ILUSTRE exactamente lo que se dice, y sus datos. Es mejor no poner escena que poner una que no encaja.\n'
    'Reglas estrictas: (1) usa SOLO cosas que se dicen literalmente en la frase o en la siguiente; NUNCA inventes cifras, colores, preguntas, '
    'nombres ni opciones; (2) como mucho una escena cada 3 frases y nunca en dos frases seguidas; (3) textos cortos (1–3 palabras) copiados de '
    'lo que se dice; (4) si dudas, no pongas escena.\n'
    'Tipos (UNO por escena):\n'
    '  "lista": {"items": [...]}  — se enumeran 2–5 cosas («harina, azúcar y huevos»)\n'
    '  "comparacion": {"a": "...", "b": "..."}  — dos opciones opuestas que se DICEN («de principiante a profesional», «antes y después»)\n'
    '  "fichas": {"items": [...]}  — se nombran 2 o más nombres propios (marcas, apps, lugares, personas)\n'
    '  "cifra": {"valor": "...", "etiqueta": "..."}  — se dice un número (el valor lleva el número tal cual: «25%», «3», «100»)\n'
    '  "precio": {"valor": "...", "signo": "$"} — se dice una cantidad de dinero   "reloj": {"valor": "20", "unidad": "minutos"} — un tiempo\n'
    '  "grafica": {"valor": "...", "signo": "%"} — algo que crece o aumenta     "avatares": {"etiqueta": "..."} — clientes, gente, seguidores\n'
    '  "calendario": {"dia": "..."} — un día o una fecha   "estado": {"bien": true|false, "etiqueta": "..."} — un error / algo correcto\n'
    '  "muestras": {"colores": [...]} — SOLO si se nombran colores (rojo, negro, azul…)\n'
    '  "pregunta": {"pregunta": "...", "opciones": ["...", "..."]} — SOLO si quien habla le hace una pregunta al público\n'
    '  "app": {} — vídeos, contenido, editar, redes sociales   "ojo": {} — lo visual, la atención\n'
    '"anclas": la PALABRA EXACTA de la frase en la que aparece cada objeto (copiada tal cual).\n'
    'Devuelve SOLO un JSON: {"escenas": [...]}\n'
    'Ejemplo 1. Entrada:\n'
    'B1: Hoy te enseño a preparar el mejor pastel\nB2: solo necesitas harina azúcar y huevos\nB3: y lo tienes listo en 20 minutos\n'
    'B4: el error que todos cometen es el horno\nB5: así que guárdalo para después\n'
    'Salida:\n{"escenas": [{"b": 2, "tipo": "lista", "datos": {"items": ["Harina", "Azúcar", "Huevos"]}, "anclas": ["harina", "azúcar", "huevos"]}, '
    '{"b": 4, "tipo": "estado", "datos": {"bien": false, "etiqueta": "EL HORNO"}, "anclas": ["error"]}]}\n'
    'Ejemplo 2. Entrada:\n'
    'B1: We went from 0 to 10,000 followers\nB2: in just three months\nB3: and the secret was simple\nB4: we posted on TikTok and Instagram every day\n'
    'Salida:\n{"escenas": [{"b": 1, "tipo": "grafica", "datos": {"valor": "10,000", "signo": ""}, "anclas": ["10,000"]}, '
    '{"b": 4, "tipo": "fichas", "datos": {"items": ["TikTok", "Instagram"]}, "anclas": ["TikTok", "Instagram"]}]}'
)
BLOQUES_POR_CONSULTA = 18


def analizar_escenas(tok, modelo, repo, dispositivo, datos, salida):
    t0 = time.time()
    bloques = [str(b) for b in datos.get('bloques') or []]
    idioma = IDIOMAS.get(str(datos.get('idioma') or 'es')[:2], 'el idioma del texto')
    tandas = [(k, bloques[k:k + BLOQUES_POR_CONSULTA]) for k in range(0, len(bloques), BLOQUES_POR_CONSULTA)]
    escenas = []
    decir('PROGRESO', '0.0')
    for j in range(0, len(tandas), LOTE):
        lote = tandas[j:j + LOTE]
        mensajes = []
        for desde, trozo in lote:
            usuario = f'Idioma: {idioma}.\n' + '\n'.join(f'B{n + 1}: {t}' for n, t in enumerate(trozo))
            mensajes.append(_mensaje(tok, SISTEMA_ESCENAS, usuario))
        for (desde, trozo), respuesta in zip(lote, responder(tok, modelo, mensajes, 900, 'ESCENAS')):
            for e in leer_lista(respuesta, 'escenas'):
                try:
                    b = int(e.get('b')) - 1
                    tipo = str(e.get('tipo') or '')
                except Exception:
                    continue
                if 0 <= b < len(trozo) and tipo in TIPOS_ESCENA:
                    escenas.append({'b': desde + b, 'tipo': tipo, 'datos': e.get('datos') if isinstance(e.get('datos'), dict) else {},
                                    'anclas': [str(x) for x in (e.get('anclas') or []) if isinstance(x, (str, int, float))][:6]})
        decir('PROGRESO', f'{min(1.0, (j + len(lote)) / max(1, len(tandas))):.3f}')
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump({'modelo': repo, 'segundos': round(time.time() - t0, 1), 'escenas': escenas}, f, ensure_ascii=False)
    decir('LISTO', salida)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# v5.5.2: el DIRECTOR DE MOTIONS (modo 'motions'), para el kit de la skill (1_codigo/edicion_pro_kit7.py + remotion/src/Kit7.tsx). Recibe las frases
# (B1, B2…), el MENÚ de motions (qué es cada uno, cuándo va y qué datos lleva: lo manda el programa, así crece sin tocar este archivo) y los iconos
# que existen, y elige los POCOS momentos que merecen un motion, con sus textos copiados de lo que se dice. El programa valida todo después.
# in.json: {"modo": "motions", "idioma": "es", "bloques": [...], "menu": {"lista": ["cuándo", "datos"], ...}, "iconos": ["light_bulb", ...]}
# out.json: {"motions": [{"b", "motion", "datos", "ancla"}]}
# ---------------------------------------------------------------------------------------------------------------------------------------------
def sistema_motions(menu, iconos, denso=False):
    lineas = '\n'.join(f'  "{k}": {v[0]}. Datos: {v[1]}' for k, v in menu.items())
    if denso:       # v5.5.8, «Motions completo»: un video de SOLO motions encima de todo: cada frase necesita su motion (nada de captions)
        cabeza = ('Eres el director de un vídeo explicativo hecho SOLO de motion graphics (como los de las cuentas de divulgación). Recibes las frases '
                  'de un vídeo, numeradas (B1, B2…). Para CADA frase elige el motion del menú que mejor ILUSTRA lo que se dice (escenas, iconos, '
                  'datos, fotos o vídeos del tema) y rellena sus datos. No repitas la frase como texto: muéstrala con imágenes.\n'
                  'Reglas estrictas: (1) los textos se COPIAN de lo que se dice en esa frase o en la siguiente; NUNCA inventes números, palabras ni '
                  'datos (las búsquedas "buscar" van en INGLÉS: lo que se ve); (2) un motion en cada frase; nunca el mismo tipo en dos frases '
                  'seguidas y cada tipo como mucho una de cada cuatro frases; ')
    else:
        cabeza = ('Eres el director de motion graphics de reels virales. Recibes las frases de un vídeo, numeradas (B1, B2…). Elige las POCAS frases que '
                  'merecen un motion del menú y rellena sus datos. Es mejor no poner nada que poner algo que no encaja.\n'
                  'Reglas estrictas: (1) los textos se COPIAN de lo que se dice en esa frase o en la siguiente; NUNCA inventes números, palabras ni datos; '
                  '(2) un motion de cada tipo como mucho y nunca en dos frases seguidas; ')
    return (
        cabeza + '(3) textos cortos (1–4 palabras); (4) "ancla": la palabra EXACTA '
        'de la frase en la que debe aparecer (la del número o la clave); (5) "icono" solo de esta lista: ' + ', '.join(iconos[:120]) + '.\n'
        'Menú:\n' + lineas + '\n'
        'Devuelve SOLO un JSON: {"motions": [{"b": 2, "motion": "lista", "datos": {...}, "ancla": "razones"}]}\n'
        'Ejemplo. Entrada:\nB1: Te voy a dar 3 razones para empezar hoy\nB2: la primera es la constancia\nB3: el éxito no es suerte\n'
        'B4: no necesitas motivación, necesitas disciplina\n'
        'Salida:\n{"motions": [{"b": 1, "motion": "lista", "datos": {"n": 3}, "ancla": "razones"}, '
        '{"b": 3, "motion": "concepto", "datos": {"palabra": "éxito", "tendencia": "sube", "icono": "gem_stone"}, "ancla": "éxito"}, '
        '{"b": 4, "motion": "mixto", "datos": {"linea1": "no necesitas motivación,", "linea2": "necesitas disciplina", "clave": "disciplina"}, "ancla": "disciplina"}]}'
        + (('\nEjemplo 2 (v5.5.3, escenas a pantalla completa: ilustran lo que se cuenta). Entrada:\nB1: soy editor y trabajo todo el día\n'
            'B2: al principio mi jefe me gritaba\nB3: el 17 de octubre lanzo mi curso\nB4: me encanta esto\nB5: todo está conectado: ideas, equipo y clientes\n'
            'B6: hay que seguir\nB7: muchos me mandan un mensaje preguntando el precio\n'
            'Salida:\n{"motions": [{"b": 1, "motion": "pictograma", "datos": {"pose": "trabajando", "texto": "editor"}, "ancla": "editor"}, '
            '{"b": 3, "motion": "fecha", "datos": {"dia": 17, "mes": "octubre", "nota": "lanzo mi curso"}, "ancla": "17"}, '
            '{"b": 5, "motion": "tablero", "datos": {"titulo": "conectado", "items": ["ideas", "equipo", "clientes"]}, "ancla": "conectado"}, '
            '{"b": 7, "motion": "chat", "datos": {"mensaje": "preguntando el precio"}, "ancla": "mensaje"}]}')
           if 'pictograma' in menu else '')
    )


def analizar_motions(tok, modelo, repo, dispositivo, datos, salida):
    t0 = time.time()
    bloques = [str(b) for b in datos.get('bloques') or []]
    idioma = IDIOMAS.get(str(datos.get('idioma') or 'es')[:2], 'el idioma del texto')
    menu = {str(k): list(v) for k, v in (datos.get('menu') or {}).items() if isinstance(v, (list, tuple)) and len(v) >= 2}
    denso = bool(datos.get('denso'))
    sistema = sistema_motions(menu, [str(x) for x in datos.get('iconos') or []], denso)
    tandas = [(k, bloques[k:k + BLOQUES_POR_CONSULTA]) for k in range(0, len(bloques), BLOQUES_POR_CONSULTA)]
    motions = []
    decir('PROGRESO', '0.0')
    for j in range(0, len(tandas), LOTE):
        lote = tandas[j:j + LOTE]
        mensajes = []
        for desde, trozo in lote:
            contexto = str(datos.get('contexto') or '').strip()                # v5.5.2: de qué va el video (ia_texto.perfil)
            usuario = f'Idioma: {idioma}.\n' + (f'El vídeo trata de: {contexto}.\n' if contexto else '') + '\n'.join(f'B{n + 1}: {t}' for n, t in enumerate(trozo))
            mensajes.append(_mensaje(tok, sistema, usuario))
        for (desde, trozo), respuesta in zip(lote, responder(tok, modelo, mensajes, 1500 if denso else 700, 'MOTIONS')):
            for e in leer_lista(respuesta, 'motions'):
                try:
                    b = int(e.get('b')) - 1
                    tipo = str(e.get('motion') or '')
                except Exception:
                    continue
                if 0 <= b < len(trozo) and tipo in menu:
                    motions.append({'b': desde + b, 'motion': tipo, 'datos': e.get('datos') if isinstance(e.get('datos'), dict) else {},
                                    'ancla': str(e.get('ancla') or '')[:40]})
        decir('PROGRESO', f'{min(1.0, (j + len(lote)) / max(1, len(tandas))):.3f}')
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump({'modelo': repo, 'segundos': round(time.time() - t0, 1), 'motions': motions}, f, ensure_ascii=False)
    decir('LISTO', salida)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# v5.5.2: el PERFIL del video (modo 'perfil'): de qué va (categoría), cómo suena (tono) y qué iconos le van. La edición elige con esto el tipo de
# video, los motions, los iconos y los colores. in.json: {"modo": "perfil", "idioma", "texto", "categorias": [...], "tonos": [...], "iconos": [...]}
# out.json: {"perfil": {"categoria", "subtema", "tono", "iconos": [...], "publico"}}
# ---------------------------------------------------------------------------------------------------------------------------------------------
GRAFICOS_POR_CONSULTA = 10      # v6.12: 40 de golpe no cabían en los 500 tokens de la respuesta (~14 por veredicto): el JSON salía cortado, no se
GRAFICOS_MAX = 160              # podía leer y el vigilante daba por buenos TODOS los gráficos; y del 41 en adelante ni se miraban


def revisar_graficos(tok, modelo, repo, dispositivo, datos, salida):
    """v5.5.8, el VIGILANTE: in.json {"modo": "revisar", "idioma", "items": [{"i", "dicho", "muestra"}]} → out.json {"malos": [{"i", "motivo"}]}:
    los gráficos cuyo texto contradice o no tiene que ver con lo que se dice en ese momento (otra cifra, otra moneda, otro tema)."""
    t0 = time.time()
    items = [it for it in datos.get('items') or [] if isinstance(it, dict)][:GRAFICOS_MAX]
    # un veredicto POR gráfico (encaja sí/no) con un ejemplo: con «dame la lista de los malos» el modelo ligero (1.7B) contestaba siempre
    # la lista vacía (medido: «Bitcoin a 50.000 dólares» sobre una receta de paella pasaba)
    sistema = ('Eres el control de calidad de un editor de vídeo. Para cada gráfico tienes lo que se DICE en ese momento y lo que el gráfico '
               'MUESTRA en pantalla. Un gráfico NO encaja si lo que muestra contradice lo que se dice o no tiene nada que ver: otra cifra, '
               'otra moneda, otro tema, un nombre o una palabra que no se dijo. Si lo ilustra, lo resume o lo destaca, SÍ encaja.\n'
               'Ejemplo: DICE «vamos a hablar del partido de fútbol de ayer» — MUESTRA «Receta de pasta» → no encaja (otro tema). '
               'DICE «cuesta unos veinte dólares» — MUESTRA «$20» → encaja.\n'
               'Contesta TODOS los gráficos, en orden. Devuelve SOLO un JSON: '
               '{"veredictos": [{"i": 0, "encaja": false, "motivo": "pocas palabras"}, {"i": 1, "encaja": true}]}')
    # (cada tanda, numerada desde 0: con números altos el modelo ligero volvía a contar desde 0 y señalaba el gráfico que no era)
    tandas = [items[k:k + GRAFICOS_POR_CONSULTA] for k in range(0, len(items), GRAFICOS_POR_CONSULTA)]
    mensajes = [_mensaje(tok, sistema, '\n'.join(f'{n}. DICE: «{str(it.get("dicho") or "")[:300]}» — MUESTRA: «{str(it.get("muestra") or "")[:160]}»'
                                                 for n, it in enumerate(tanda))) for tanda in tandas]
    malos = []
    n_lote = 1 if str(dispositivo).startswith('cpu') else LOTE        # (v6.14: 12 a la vez, no 4: cada tanda es una pregunta aparte, la respuesta no cambia)
    for k in range(0, len(tandas), n_lote):
        for tanda, respuesta in zip(tandas[k:k + n_lote], responder(tok, modelo, mensajes[k:k + n_lote], 480, 'REVISAR')):
            lista = [x for x in leer_lista(respuesta, 'veredictos') if isinstance(x, dict) and x.get('encaja') in (False, 'false', 'no', 0)]
            lista += [x for x in leer_lista(respuesta, 'malos') if isinstance(x, dict)]           # (el formato de antes, por si el modelo lo usa)
            for x in lista:
                try:
                    n = int(x.get('i'))
                    i = int(tanda[n].get('i')) if 0 <= n < len(tanda) else None
                except (TypeError, ValueError, AttributeError):
                    continue
                if i is not None and all(m['i'] != i for m in malos):
                    malos.append({'i': i, 'motivo': str(x.get('motivo') or '')[:120]})
        decir('PROGRESO', f'{min(1.0, (k + n_lote) / len(tandas)):.3f}')
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump({'modelo': repo, 'segundos': round(time.time() - t0, 1), 'malos': malos}, f, ensure_ascii=False)
    decir('LISTO', salida)


def analizar_perfil(tok, modelo, repo, dispositivo, datos, salida):
    t0 = time.time()
    texto = str(datos.get('texto') or '')[:6000]
    cats = [str(x) for x in datos.get('categorias') or []]
    tonos = [str(x) for x in datos.get('tonos') or []]
    iconos = [str(x) for x in datos.get('iconos') or []]
    sistema = ('Eres editor de vídeo. Lee la transcripción de un vídeo corto y di de qué va, para elegir sus gráficos, iconos y colores.\n'
               f'"categoria": UNA de: {", ".join(cats)}.\n"tono": UNO de: {", ".join(tonos)}.\n'
               f'"iconos": 3 a 6 iconos que encajan con el tema, SOLO de esta lista: {", ".join(iconos[:120])}.\n'
               '"subtema": 1–4 palabras (p. ej. «recetas fáciles», «boda en la playa»). "publico": a quién habla, 1–4 palabras.\n'
               '"fotos": 2 a 4 búsquedas EN INGLÉS (2–4 palabras cada una) de fotos de banco que ilustren el tema con cosas concretas que se ven '
               '(p. ej. "street food lagos", "naira banknotes", "wedding beach sunset"); nada de personas famosas ni marcas.\n'
               'Devuelve SOLO un JSON: {"categoria": "...", "subtema": "...", "tono": "...", "iconos": ["..."], "publico": "...", "fotos": ["..."]}')
    r = leer_json(responder(tok, modelo, [_mensaje(tok, sistema, texto)], 320, 'PERFIL')[0])
    perfil = {'categoria': str(r.get('categoria') or ''), 'subtema': str(r.get('subtema') or '')[:40], 'tono': str(r.get('tono') or ''),
              'iconos': [str(x) for x in (r.get('iconos') or []) if str(x) in iconos][:6], 'publico': str(r.get('publico') or '')[:40],
              # v5.5.8: qué fotos de internet ilustran el tema (en inglés: los bancos de fotos buscan en inglés); solo letras y espacios
              'fotos': [q for q in (' '.join(re.sub(r'[^a-z ]', ' ', str(x).lower()).split()[:4]) for x in (r.get('fotos') or []) if isinstance(x, str))
                        if len(q) >= 3][:4]}
    if perfil['categoria'] not in cats:
        perfil['categoria'] = ''
    if perfil['tono'] not in tonos:
        perfil['tono'] = ''
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump({'modelo': repo, 'segundos': round(time.time() - t0, 1), 'perfil': perfil}, f, ensure_ascii=False)
    decir('LISTO', salida)



# >>> v6.14 ojos y oídos
# ---------------------------------------------------------------------------------------------------------------------------------------------
# v6.14: OJOS Y OÍDOS («Todo por ti»: 1_codigo/mirada.py y todo_por_ti.py). Gemma 4 E4B ya traía sus torres de visión (0,33 GB) y de audio (0,61 GB) y
# se quedaban sin usar en la RAM: suben a la tarjeta SOLO mientras miran o escuchan. Este Python no lleva PIL ni av: el programa manda los fotogramas ya
# al tamaño que pide el modelo (lados múltiplos de 48) y el audio a 16 kHz en un .npz. Respuestas de UNA línea y en lote: lo que tarda es el número de
# pasos de la más larga (medido el 2026-12-24: 12 fotogramas a la vez, 31 pasos, pico de 11,0 GB: lo mismo que ya pedía el lote de texto).
#   'mirar'     {"imagenes": npz (g0… grandes, p0… pequeñas), "dicho": [...], "generos", "ambientes"} → {"fotogramas": [...], "video": {...}}
#   'escuchar'  {"audio": npz (a0…)} → {"trozos": [{"emocion", "energia", "musica", "risas", "fondo"}]}
#   'repaso'    {"imagenes": npz, "items": [{"dicho", "puesto"}]} → {"vistos": [{"lee", "tapa", "encaja", "nota"}]}
#   'director'  {"ficha", "texto", "estilos", "motions"} → {"director": {...}}   (solo texto: también con el modelo ligero)
# Con un modelo que no ve (Qwen) los tres primeros contestan {"sin_ojos": true}, sin error: el programa sigue con lo que mide él.
# ---------------------------------------------------------------------------------------------------------------------------------------------
MARCA = '⟦aquí⟧'                 # dónde va cada imagen o sonido en el texto de la pregunta
MIRAR_A_LA_VEZ = 12


def _con_sentidos(modelo, dispositivo):
    m = getattr(modelo, 'model', None)
    return not str(dispositivo).startswith('cpu') and getattr(m, 'vision_tower', None) is not None and getattr(m, 'audio_tower', None) is not None


class _Sentido:
    """La torre de visión o de audio en la tarjeta mientras dura el `with`; al salir la deja libre (v6.14: sin copiar nada de vuelta: sitio_ia.Sitio). En una
    Mac ya está allí con lo demás y no se mueve."""

    def __init__(self, modelo, torre, puente):
        partes = [getattr(modelo.model, torre), getattr(modelo.model, puente)]
        self.sitio = None
        if next(partes[0].parameters()).device != modelo.device:
            _carpeta_propia()
            import sitio_ia
            guardados = modelo.__dict__.setdefault('_sentidos', {})
            self.sitio = guardados.get(torre) or guardados.setdefault(torre, sitio_ia.Sitio(partes, modelo.device))

    def __enter__(self):
        if self.sitio:
            self.sitio.subir()
        return self

    def __exit__(self, *_):
        if self.sitio:
            self.sitio.bajar()


def _parches(im):
    """Un fotograma (alto, ancho, 3) en uint8 → (parches de 16 × 16 en 0–1, su columna y fila, cuántos huecos ocupa en el texto): la misma cuenta que
    Gemma4ImageProcessor, que aquí no se puede usar (pide PIL o torchvision)."""
    import torch
    alto, ancho = im.shape[0] // 16, im.shape[1] // 16
    x = torch.from_numpy(im[:alto * 16, :ancho * 16].copy()).float() / 255.0
    x = x.reshape(alto, 16, ancho, 16, 3).permute(0, 2, 1, 3, 4).reshape(alto * ancho, -1)
    fila, columna = torch.meshgrid(torch.arange(alto), torch.arange(ancho), indexing='ij')
    return x, torch.stack([columna, fila], -1).reshape(-1, 2), alto * ancho // 9


def _poner(texto, trozos):
    for t in trozos:
        texto = texto.replace(MARCA, t, 1)
    return texto


def responder_con(tok, modelo, mensajes, partes, preparar, max_nuevos, etiqueta=''):
    """Como responder(), pero cada mensaje lleva sus imágenes o su sonido (`partes[k]`, lista). `preparar(partes del lote)` → (lo que se pone en el
    texto de cada uno, los tensores para el modelo). Sin sitio en la tarjeta, el lote se parte en dos."""
    import torch
    textos = None
    try:
        huecos, extra = preparar([x for lista in partes for x in lista])
        it = iter(huecos)
        entradas = tok([_poner(m, [next(it) for _ in lista]) for m, lista in zip(mensajes, partes)], return_tensors='pt', padding=True,
                       add_special_tokens=False).to(modelo.device)
        out = _escribir_respuesta(modelo, tok, entradas, max_nuevos, extra)
        textos = [tok.decode(f, skip_special_tokens=True) for f in out]
    except Exception as e:
        if not _es_sin_memoria(e) or len(mensajes) < 2:
            raise
    if textos is None:
        entradas = out = extra = None
        torch.cuda.empty_cache()
        mitad = len(mensajes) // 2
        decir('ESTADO', f'Poca memoria en la tarjeta: miro de {mitad} en {mitad}')
        return (responder_con(tok, modelo, mensajes[:mitad], partes[:mitad], preparar, max_nuevos, etiqueta)
                + responder_con(tok, modelo, mensajes[mitad:], partes[mitad:], preparar, max_nuevos, etiqueta))
    if os.environ.get('CINECAPTIONS_DEPURAR_IA'):
        for t in textos:
            sys.stderr.write(f'RESPUESTA {etiqueta}:\n{t}\n')
    return textos


def _preparar_imagenes(tok, modelo):
    def hacer(imagenes):
        import torch
        hechas = [_parches(i) for i in imagenes]
        largo = max(x.shape[0] for x, _p, _n in hechas)
        pix, pos = torch.zeros(len(hechas), largo, 768), torch.full((len(hechas), largo, 2), -1)
        for k, (x, p, _n) in enumerate(hechas):
            pix[k, :x.shape[0]], pos[k, :x.shape[0]] = x, p
        tipo = next(modelo.model.vision_tower.parameters()).dtype
        return ([tok.boi_token + tok.image_token * n + tok.eoi_token for _x, _p, n in hechas],
                {'pixel_values': pix.to(modelo.device, tipo), 'image_position_ids': pos.to(modelo.device)})
    return hacer


def _preparar_sonidos(tok, modelo):
    from transformers.models.gemma4.feature_extraction_gemma4 import Gemma4AudioFeatureExtractor
    sacar = Gemma4AudioFeatureExtractor()

    def hacer(sonidos):
        f = sacar(sonidos, sampling_rate=16000, return_tensors='pt', padding='longest')
        huecos = []
        for m in f['input_features_mask']:
            for _ in range(2):                       # (las dos convoluciones de paso 2 del modelo: 1 hueco cada 40 ms)
                m = m[::2][:(len(m) - 1) // 2 + 1]
            huecos.append(tok.boa_token + tok.audio_token * int(m.sum()) + tok.eoa_token)
        tipo = next(modelo.model.audio_tower.parameters()).dtype
        return huecos, {'input_features': f['input_features'].to(modelo.device, tipo), 'input_features_mask': f['input_features_mask'].to(modelo.device)}
    return hacer


def _del_npz(ruta, letra):
    import numpy as np
    with np.load(ruta, allow_pickle=False) as d:
        return [d[f'{letra}{k}'] for k in range(sum(1 for n in d.files if n.startswith(letra)))]


def _escribir(salida, datos):
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False)
    decir('LISTO', salida)


def _campos(linea, n):
    """«a | b | c» → sus n campos sin adornos ('-', «nada», «ninguno» = vacío)."""
    linea = next((x for x in str(linea).splitlines() if '|' in x), str(linea)).strip().strip('`')
    c = [x.strip().strip('"«».').strip() for x in linea.split('|')]
    c = ['' if not any(q.isalnum() for q in x) or x.lower() in ('nada', 'ninguno', 'ninguna', 'none', 'no hay') else x for x in c]
    return (c + [''] * n)[:n]


def _caja(texto):
    """«y0 x0 y1 x1» de 0 a 1000 (como señala Gemma) → [x0, y0, x1, y1] de 0 a 1, o None."""
    n = [int(x) for x in re.findall(r'\d+', str(texto))][:4]
    if len(n) < 4 or max(n) > 1000 or n[2] - n[0] < 20 or n[3] - n[1] < 20:
        return None
    return [round(v / 1000.0, 3) for v in (n[1], n[0], n[3], n[2])]


TIPOS_VISTA = ('hablando', 'entrevista', 'producto', 'comida', 'lugar', 'pantalla', 'evento', 'accion')
SISTEMA_MIRAR = (
    'Eres editor de vídeo. Miras UN fotograma y lees lo que se dice en ese momento. Contesta con UNA sola línea, sin explicar nada, con este formato:\n'
    'qué se ve | tipo | qué se enseña | caja | rótulos\n'
    '- qué se ve: 3 a 6 palabras; de las personas, solo qué hacen (nunca su físico, su origen ni su edad).\n'
    '- tipo: ' + ', '.join(TIPOS_VISTA) + '.\n'
    '- qué se enseña: la COSA que se muestra a cámara (plato, coche, casa, cocina, vistas, pantalla, cartel…), 1 a 3 palabras; «-» si solo hay una '
    'persona hablando.\n'
    '- caja: dónde está esa cosa: y0 x0 y1 x1, de 0 a 1000; «-» si no hay.\n'
    '- rótulos: si o no: ¿la imagen ya trae un cartel o letras grandes?\n'
    'Ejemplos:\npersona hablando en un despacho | hablando | - | - | no\nmanos sirviendo pasta | comida | plato de pasta | 420 180 880 830 | no\n'
    'folleto de una oferta | producto | folleto | 100 60 930 950 | si')


def _sistema_video(generos, ambientes):
    return ('Eres el montador jefe. Ves, en orden, los fotogramas de un vídeo corto con lo que se dice en cada uno. Decide para TODO el vídeo:\n'
            f'"tipo": {", ".join(TIPOS_VISTA)} u otro.\n"genero": {", ".join(generos)}.\n"ambiente": {", ".join(ambientes)}.\n'
            '"silencio": los números de los fotogramas (como mucho la tercera parte) donde la IMAGEN ya lo cuenta todo —un paisaje, un abrazo, un plato, una '
            'actuación, un cartel— y un gráfico encima la estropearía. [] si no hay.\n'
            '"motion": los números de los fotogramas (como mucho la tercera parte, los mejores primero) donde solo se ve a alguien hablando y lo que DICE '
            '—una cifra, una lista, un lugar, una comparación— se entendería mejor dibujado. [] si no hay.\n'
            '"resumen": de qué va el vídeo, 5 a 10 palabras.\n'
            'Devuelve SOLO un JSON en una línea: {"tipo": "...", "genero": "...", "ambiente": "...", "silencio": [], "motion": [], "resumen": "..."}')


def _numeros(lista, n):
    """[1, "3"] (como los cuenta el modelo, desde 1) → [0, 2], sin repetir ni salirse."""
    out = []
    for x in lista if isinstance(lista, list) else []:
        try:
            k = int(x) - 1
        except (TypeError, ValueError):
            continue
        if 0 <= k < n and k not in out:
            out.append(k)
    return out


def analizar_mirada(tok, modelo, repo, dispositivo, datos, salida):
    if not _con_sentidos(modelo, dispositivo):
        return _escribir(salida, {'modelo': repo, 'sin_ojos': True})
    t0 = time.time()
    grandes, chicas = _del_npz(datos['imagenes'], 'g'), _del_npz(datos['imagenes'], 'p')
    dicho = [str(x or '')[:220] for x in datos.get('dicho') or []] + [''] * len(grandes)
    generos, ambientes = [str(x) for x in datos.get('generos') or []], [str(x) for x in datos.get('ambientes') or []]
    vistos, video = [], {}
    decir('PROGRESO', '0.0')
    with _Sentido(modelo, 'vision_tower', 'embed_vision'):
        hacer = _preparar_imagenes(tok, modelo)
        for k in range(0, len(grandes), MIRAR_A_LA_VEZ):
            lote = grandes[k:k + MIRAR_A_LA_VEZ]
            mensajes = [_mensaje(tok, SISTEMA_MIRAR, f'{MARCA}\nSE DICE: «{dicho[k + j]}»') for j in range(len(lote))]
            for r in responder_con(tok, modelo, mensajes, [[i] for i in lote], hacer, 56, 'MIRAR'):
                ve, tipo, ensena, caja, texto = _campos(r, 5)
                tipo = _sin_tildes(tipo.lower())
                vistos.append({'ve': ve[:60], 'tipo': tipo if tipo in TIPOS_VISTA else '', 'ensena': ensena[:40], 'caja': _caja(caja) if ensena else None,
                               'texto': _sin_tildes(texto.lower()).startswith('si')})
            decir('PROGRESO', f'{0.7 * min(1.0, (k + len(lote)) / len(grandes)):.3f}')
        if chicas:
            usuario = '\n'.join(f'Fotograma {k + 1}: {MARCA}\nSe dice: «{dicho[k]}»' for k in range(len(chicas)))
            r = leer_json(responder_con(tok, modelo, [_mensaje(tok, _sistema_video(generos, ambientes), usuario)], [chicas], hacer, 170, 'VIDEO')[0])
            video = {'tipo': str(r.get('tipo') or ''), 'genero': str(r.get('genero') or ''), 'ambiente': str(r.get('ambiente') or ''),
                     'resumen': str(r.get('resumen') or '')[:120], 'silencio': _numeros(r.get('silencio'), len(chicas)), 'motion': _numeros(r.get('motion'), len(chicas))}
            for clave, vale in (('tipo', TIPOS_VISTA), ('genero', generos), ('ambiente', ambientes)):
                if video[clave] not in vale:
                    video[clave] = ''
    _escribir(salida, {'modelo': repo, 'segundos': round(time.time() - t0, 1), 'fotogramas': vistos, 'video': video})


SISTEMA_ESCUCHAR = (
    'Eres técnico de sonido. Escuchas un trozo de un vídeo. Contesta con UNA línea, sin explicar nada:\nemoción de la voz | energía | música | risas | fondo\n'
    '- emoción: alegre, emocionada, tranquila, triste, seria, enfadada o neutra; «-» si nadie habla\n- energía de la voz: 0 a 10\n'
    '- música de fondo: si o no\n- risas o aplausos: si o no\n- fondo: silencio, ruido, publico o calle\n'
    'Ejemplos:\ntranquila | 4 | no | no | silencio\nemocionada | 8 | si | si | publico')
EMOCIONES = ('alegre', 'emocionada', 'tranquila', 'triste', 'seria', 'enfadada', 'neutra')


def analizar_oido(tok, modelo, repo, dispositivo, datos, salida):
    if not _con_sentidos(modelo, dispositivo):
        return _escribir(salida, {'modelo': repo, 'sin_ojos': True})
    t0 = time.time()
    trozos, oidos = _del_npz(datos['audio'], 'a'), []
    with _Sentido(modelo, 'audio_tower', 'embed_audio'):
        respuestas = responder_con(tok, modelo, [_mensaje(tok, SISTEMA_ESCUCHAR, MARCA)] * len(trozos), [[a] for a in trozos], _preparar_sonidos(tok, modelo), 26,
                                   'ESCUCHAR') if trozos else []
    for r in respuestas:
        emocion, energia, musica, risas, fondo = [_sin_tildes(c.lower()) for c in _campos(r, 5)]
        n = re.findall(r'\d+', energia)
        oidos.append({'emocion': emocion if emocion in EMOCIONES else '', 'energia': min(1.0, int(n[0]) / 10.0) if n else None, 'musica': musica.startswith('si'),
                      'risas': risas.startswith('si'), 'fondo': fondo if fondo in ('silencio', 'ruido', 'publico', 'calle') else ''})
    _escribir(salida, {'modelo': repo, 'segundos': round(time.time() - t0, 1), 'trozos': oidos})


SISTEMA_REPASO = (
    'Eres un editor exigente y revisas un fotograma YA editado de un vídeo vertical u horizontal: lleva subtítulos y puede llevar un gráfico animado encima. '
    'Contesta con UNA línea, sin explicar nada:\nsubtítulo | tapa | encaja | qué tapa o qué falla\n'
    '- subtítulo: bien (se lee sin esfuerzo), mal (no se lee, choca con otra cosa o se corta) o no (no hay)\n'
    '- tapa: qué cubren los gráficos o las letras: cara, producto o nada\n'
    '- encaja: ¿el gráfico tiene que ver con lo que se dice? si, no, o «-» si no hay ningún gráfico\n'
    '- lo último: 2 a 6 palabras; «-» si todo está bien\n'
    'Ejemplos:\nbien | nada | si | -\nbien | cara | si | la tarjeta cubre los ojos\nmal | nada | no | letras sobre el gráfico; el icono no viene a cuento')


def repasar(tok, modelo, repo, dispositivo, datos, salida):
    if not _con_sentidos(modelo, dispositivo):
        return _escribir(salida, {'modelo': repo, 'sin_ojos': True})
    t0 = time.time()
    fotos = _del_npz(datos['imagenes'], 'g')
    items = [it if isinstance(it, dict) else {} for it in datos.get('items') or []] + [{}] * len(fotos)
    mensajes = [_mensaje(tok, SISTEMA_REPASO, f'{MARCA}\nSE DICE: «{str(items[k].get("dicho") or "")[:220]}»\nGRÁFICO PUESTO: {str(items[k].get("puesto") or "ninguno")[:160]}')
                for k in range(len(fotos))]
    vistos = []
    with _Sentido(modelo, 'vision_tower', 'embed_vision'):
        hacer = _preparar_imagenes(tok, modelo)
        for k in range(0, len(fotos), MIRAR_A_LA_VEZ):
            for r in responder_con(tok, modelo, mensajes[k:k + MIRAR_A_LA_VEZ], [[i] for i in fotos[k:k + MIRAR_A_LA_VEZ]], hacer, 40, 'REPASO'):
                lee, tapa, encaja, nota = _campos(r, 4)
                lee, tapa, encaja = (_sin_tildes(x.lower()) for x in (lee, tapa, encaja))
                vistos.append({'lee': lee if lee in ('bien', 'mal', 'no') else '', 'tapa': next((x for x in ('cara', 'producto') if x in tapa), ''),
                               'encaja': None if not encaja else encaja.startswith('si'), 'nota': nota[:80]})
    _escribir(salida, {'modelo': repo, 'segundos': round(time.time() - t0, 1), 'vistos': vistos})


INTENCIONES = ('vender', 'ensenar', 'informar', 'contar', 'emocionar', 'entretener', 'motivar', 'celebrar')


def dirigir(tok, modelo, repo, dispositivo, datos, salida):
    """El DIRECTOR: con la transcripción y la ficha de lo que se ve y se oye, qué pretende el vídeo y qué estilo de letras le va. Solo texto."""
    t0 = time.time()
    estilos = {str(k): str(v) for k, v in (datos.get('estilos') or {}).items()}
    generos, tonos = [str(x) for x in datos.get('generos') or []], [str(x) for x in datos.get('tonos') or []]
    sistema = ('Eres director de edición de vídeos cortos. Lees lo que se dice en un vídeo y una ficha de lo que se ve y se oye, y decides cómo editarlo. Devuelve SOLO un '
               'JSON en una línea con:\n'
               f'"genero": UNO de: {", ".join(generos)}.\n"tono": UNO de: {", ".join(tonos)}.\n'
               f'"intencion": UNA de: {", ".join(INTENCIONES)}.\n'
               '"seriedad": de 0 (broma o fiesta) a 10 (duelo, enfermedad, una noticia grave).\n'
               '"energia": de 0 (íntimo, pausado) a 10 (anuncio, espectáculo).\n'
               '"estilos": los 3 estilos de letra que mejor le van, del mejor al peor, SOLO los números de esta lista:\n'
               + '\n'.join(f'  {k}: {v}' for k, v in estilos.items())
               + '\nUn testimonio triste pide letras sobrias; un anuncio, espectáculo; una boda, elegancia; un consejo, claridad.\n'
               'Ejemplo: {"genero": "negocios", "tono": "serio", "intencion": "ensenar", "seriedad": 5, "energia": 6, "estilos": ["4", "2", "3"]}')
    usuario = str(datos.get('ficha') or '')[:1500] + '\nLO QUE SE DICE:\n' + str(datos.get('texto') or '')[:5000]
    r = leer_json(responder(tok, modelo, [_mensaje(tok, sistema, usuario)], 130, 'DIRECTOR')[0])

    def numero(x):
        try:
            return max(0.0, min(10.0, float(x))) / 10.0
        except (TypeError, ValueError):
            return None
    intencion = _sin_tildes(str(r.get('intencion') or ''))         # («enseñar» → ensenar)
    elegidos = r.get('estilos') if isinstance(r.get('estilos'), list) else [r.get('estilos') or r.get('estilo')]
    _escribir(salida, {'modelo': repo, 'segundos': round(time.time() - t0, 1), 'director': {
        'genero': r.get('genero') if r.get('genero') in generos else '', 'tono': r.get('tono') if r.get('tono') in tonos else '',
        'intencion': intencion if intencion in INTENCIONES else '',
        'seriedad': numero(r.get('seriedad')), 'energia': numero(r.get('energia')),
        'estilos': [e for e in dict.fromkeys(''.join(c for c in str(x) if c.isdigit()) for x in elegidos) if e in estilos][:3]}})


MODOS_VIENDO = {'mirar': analizar_mirada, 'escuchar': analizar_oido, 'repaso': repasar, 'director': dirigir}
# <<< v6.14 ojos y oídos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--entrada')
    ap.add_argument('--salida')
    ap.add_argument('--modelo', default='auto')
    ap.add_argument('--descargar', action='store_true')
    ap.add_argument('--servidor', action='store_true')
    ap.add_argument('--espera', action='store_true')         # v6.14: preparar los pesos en la RAM y no tocar la tarjeta hasta que lo pidan
    ap.add_argument('--inactivo', type=float, default=180.0)
    a = ap.parse_args()
    vigilar_padre()
    try:
        if a.servidor:
            servidor(a.modelo, a.inactivo, a.espera)
        elif a.descargar:
            aqui = os.path.dirname(os.path.abspath(__file__))      # (el Python embebido no pone la carpeta del script en sys.path)
            if aqui not in sys.path:
                sys.path.insert(0, aqui)
            from descargas_ia import descargar_repo                # v6.13: retoma lo que quedó a medias
            clave, _, _ = elegir(a.modelo)
            # v5.46: con GPU grande, Gemma 4 E4B + el ligero 1.7B (v6.02: sin Qwen3.5-4B); si uno falla, sigue con los demás
            claves = list(DESCARGAS_GRANDES) if clave == 'gemma4' and a.modelo == 'auto' else [clave]
            # v6.14: las que tocan con el nivel elegido al instalar (modelos_ia.pedir_texto)
            claves = [c for c in os.environ.get('CINECAPTIONS_IA_TEXTO', '').split(',') if c in REPOS] or claves
            # v6.06 (informe de un cliente, Mac M2 Pro 32 GB: 8 días sin IA de texto): la LIGERA primero (4 GB, minutos). Detrás de los 16 GB de
            # Gemma, un corte de red o cerrar el programa a mitad dejaba al equipo sin ninguna y el reintento esperaba un día; ahora la 1.7B queda
            # en cuanto se puede y Gemma llega después (LISTO dice la mejor que haya).
            claves.sort(key=lambda c: TAMANO_GB.get(c, 99.0))
            listas = []
            for c in claves:
                try:
                    # v5.64 (el usuario: «se quedó trabado el exe» 12 min en «Comprobando la IA de texto… menos de un minuto»): Google publicó otra
                    # versión de Gemma 4 E4B y snapshot_download volvía a bajar sus 16 GB en cada instalación; lo que ya está, se queda
                    if ya_descargado(REPOS[c]):
                        decir('ESTADO', f'Ya está: {REPOS[c]}')
                        listas.append(c)
                        continue
                    cabe, libre = cabe_en_disco(c)
                    if not cabe:                     # (v5.64: antes empezaba y fallaba a medias, dejando GB de archivos sin terminar)
                        # (v5.82: lo que de verdad se pide, con los 2 GB de margen: antes decía «unos 4 GB» y pedía 6)
                        decir('ESTADO', f'No descargo {REPOS[c]}: necesita unos {TAMANO_GB.get(c, 10) + 2.0:.0f} GB libres y en el disco quedan {libre} GB')
                        continue
                    decir('ESTADO', f'Descargando {REPOS[c]}')
                    descargar_repo(REPOS[c], lambda texto: decir('ESTADO', texto))
                    listas.append(c)
                except Exception as e:
                    # (v5.82: con el porqué, para que «Reparar» diga si fue la red o el disco)
                    decir('ESTADO', f'No pude descargar {REPOS[c]}: {type(e).__name__}: ' + ' '.join(str(e).split())[:160])
            if not listas:
                raise RuntimeError('no se descargó ninguna IA de texto')
            orden = list(DESCARGAS_GRANDES)
            decir('LISTO', min(listas, key=lambda c: orden.index(c) if c in orden else len(orden)))
        else:
            analizar(a.entrada, a.salida, a.modelo)
    except Exception as e:
        import traceback
        traceback.print_exc(file=sys.stderr)
        decir('ERROR', f'{type(e).__name__}: {e}'.replace('\n', ' ')[:500])
        sys.exit(1)


if __name__ == '__main__':
    main()
