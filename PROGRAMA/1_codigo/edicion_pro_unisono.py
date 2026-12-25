# CineCaptions · By Cinema Productions
# 1_codigo/edicion_pro_unisono.py — v6.14: el caption y su motion son UNA pieza («Kit de motions» de la Edición PRO, Estilos 2 a 9).
"""
Pedido del usuario: «que lo edite por completo con motion graphics que acompañen a los captions». Hasta la 6.13 el motion era otra cosa: salía al empezar
la frase, con su letra y sus colores, y repetía la cifra que el caption ya decía. Aquí el bloque de captions se redibuja DENTRO del motion (sus mismos
píxeles: render_sin_resolve) y su palabra clave es el gráfico: la cifra cuenta, lo negado se tacha, cada paso cae con su palabra. Ese caption se apaga.

    momentos(voz, idioma)                         lo que se dice que merece un motion: [{'tipo', 'palabras': [i…], 'items', 'variante', 'peso', 'motivo'}]
    elegir(voz, bloques, idioma, duracion, densidad, permitido, mirada, vetado)   los que van, con su arco (gancho, aire, remate) → [{…, 'k0', 'k1', 'ini', 'fin', 'golpes'}]
    piezas(elegidos, …)                           las piezas del plan: remotion «Unisono», capa «subs», con 'golpe' y 'golpes' (s) para el sonido
    piel(pack, espec, espec2, acento)             color, letra y curva del estilo
    voz = [{'word', 'start', 'end'}] lo que se dice (sin adaptar al estilo) · bloques = edicion_pro._bloques_captions()
"""
from __future__ import annotations

import base64
import io
import re
from functools import lru_cache
from pathlib import Path

import edicion_pro_planificador as PL

plegar = PL.plegar
# cuánto aire entre dos motions (s), el peso mínimo para entrar, cuántas veces cada tipo y el hueco más largo sin nada
RITMO = {'sobria': {'aire': 5.0, 'peso': 6.5, 'veces': 1, 'hueco': 15.0, 'energia': 0.35},
         'media': {'aire': 1.4, 'peso': 4.6, 'veces': 2, 'hueco': 8.5, 'energia': 0.7},
         'espectaculo': {'aire': 0.35, 'peso': 3.0, 'veces': 3, 'hueco': 4.5, 'energia': 1.0}}
GOLPE_MIN_S = 1.35                       # un gráfico necesita este tiempo en pantalla tras su golpe (si no, el bloque siguiente entra en la pieza)…
GOLPE_CORTO_S = 0.7                      # …y lo que solo toca la palabra (tachado, corte, énfasis), este
# a qué motion del catálogo equivale cada tipo (Efectos › Motions de la PRO: lo que el usuario quitó, no va)
EQUIVALE = {'porcentaje': 'kit:mixto', 'dinero': 'kit:mixto', 'tiempo': 'kit:mixto', 'dias': 'kit:calendario', 'fecha': 'kit:calendario', 'pasos': 'kit:lista',
            'fila': 'kit:red', 'icono': 'kit:recorte', 'lugar': 'kit:avion', 'opciones': 'kit:concepto', 'cta': 'kit:titulo', 'pregunta': 'kit:titulo', 'tachado': 'kit:tachado',
            'corte': 'kit:tachado', 'enfasis': 'kit:seleccion'}
RETIRADOS = ('pregunta',)          # v6.14: tres interrogaciones no decían nada: la palabra de la pregunta lleva su énfasis
# los motions sueltos del kit que cuentan algo que aquí no hay («3 razones», «7 hooks», «5 errores»…) y, de los demás, cuál de aquí ya hace lo mismo
PROPIOS_DEL_KIT = ('ListaRazonesK', 'MisterioK', 'RuedaK', 'AbanicoK', 'RutaK')
YA_LO_DICE = {'RecorteK': ('icono',), 'CalendarioK': ('dias', 'fecha'), 'RedNeonK': ('fila',), 'SeleccionK': ('enfasis',), 'TachadoRojo': ('tachado', 'corte'), 'AvionPapel': ('lugar',)}
GENTE = set('persona personas gente cliente clientes usuario usuarios seguidores mujeres hombres ninos jovenes empresas negocios people person customers clients users women men kids pessoas'.split())
GRUPOS = set('invitados invitadas asistentes suscriptores miembros alumnos alumnas estudiantes familias amigos parejas pacientes guests members students followers subscribers convidados alunos'.split())
DINERO = set('dolar dolares euro euros peso pesos quetzal quetzales sol soles real reales reais libras dollar dollars bucks pounds'.split())
MINUTOS = {'segundo': 1 / 60, 'segundos': 1 / 60, 'second': 1 / 60, 'seconds': 1 / 60, 'minuto': 1, 'minutos': 1, 'minute': 1, 'minutes': 1, 'hora': 60, 'horas': 60, 'hour': 60, 'hours': 60}
DIAS = set('dia dias day days'.split())
MESES = {m: i for i, m in enumerate('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(), 1)}
MESES.update({m: i for i, m in enumerate('january february march april may june july august september october november december'.split(), 1)})
MESES.update({m: i for i, m in enumerate('janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro'.split(), 1)})
REDES = {'whatsapp': 'whatsapp', 'wasap': 'whatsapp', 'instagram': 'instagram', 'insta': 'instagram', 'youtube': 'youtube', 'facebook': 'facebook', 'tiktok': 'tiktok', 'telegram': 'telegram',
         'linkedin': 'linkedin', 'twitter': 'x', 'spotify': 'spotify', 'web': 'web', 'website': 'web', 'correo': 'correo', 'email': 'correo', 'gmail': 'correo'}
CIUDADES = {'madrid': 'es', 'barcelona': 'es', 'sevilla': 'es', 'valencia': 'es', 'paris': 'fr', 'londres': 'gb', 'london': 'gb', 'roma': 'it', 'milan': 'it', 'berlin': 'de', 'amsterdam': 'nl',
            'lisboa': 'pt', 'miami': 'us', 'orlando': 'us', 'chicago': 'us', 'houston': 'us', 'nueva york': 'us', 'new york': 'us', 'los angeles': 'us', 'las vegas': 'us', 'bogota': 'co', 'medellin': 'co',
            'cartagena': 'co', 'lima': 'pe', 'cusco': 'pe', 'quito': 'ec', 'guayaquil': 'ec', 'caracas': 've', 'santiago': 'cl', 'buenos aires': 'ar', 'montevideo': 'uy', 'cancun': 'mx', 'guadalajara': 'mx',
            'monterrey': 'mx', 'cdmx': 'mx', 'tokio': 'jp', 'tokyo': 'jp', 'dubai': 'ae', 'antigua guatemala': 'gt', 'antigua': 'gt', 'san salvador': 'sv', 'tegucigalpa': 'hn', 'managua': 'ni', 'san jose': 'cr'}
VIAJAR = set('volamos volar vuelo vuelos viajar viajamos viaje viajo fuimos vamos ir tren avion ruta camino fly flight travel trip going'.split())
NEGADO = {'imposible': 7, 'impossible': 7, 'aburrido': 6.5, 'aburrida': 6.5, 'boring': 6.5, 'nunca': 5.5, 'never': 5.5, 'jamas': 5.5, 'mentira': 6.5, 'mito': 6.5, 'myth': 6.5, 'error': 6, 'errores': 6, 'mistake': 6,
          'mistakes': 6, 'excusas': 6, 'excuses': 6, 'miedo': 5.5, 'dudas': 5.5, 'nada': 5, 'gratuito': 0}
CORTAR = set('corta corten cortar corto elimina eliminar quita quitar quiten borra borrar cut remove delete'.split())
ORDINAL = {'uno': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'primero': 1, 'primera': 1, 'primeiro': 1, 'primeira': 1, 'terceiro': 3, 'terceira': 3, 'um': 1, 'dois': 2, 'segundo': 2, 'segunda': 2, 'tercero': 3, 'tercera': 3, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'first': 1, 'second': 2, 'third': 3,
           '1': 1, '2': 2, '3': 3, '4': 4}
PRIMERO = ('primero', 'primera', 'primeiro', 'primeira', 'first')
LUEGO = set('despues luego entonces then next depois'.split())
AL_FINAL = set('final finalmente ultimo finally last'.split())
VACIAS = set('el la los las un una unos unas de del al a en y e o u con por para que se me te le lo mi tu su es son esto eso todo todos the a an of to in on and or for with your my is are this that it you i we'.split())
CTA = {'comenta': 'comentar', 'comentarios': 'comentar', 'comentame': 'comentar', 'comment': 'comentar', 'comments': 'comentar', 'sigueme': 'seguir', 'siguenos': 'seguir', 'follow': 'seguir', 'suscribete': 'seguir', 'subscribe': 'seguir',
       'guarda': 'guardar', 'guardalo': 'guardar', 'guardate': 'guardar', 'save': 'guardar', 'comparte': 'compartir', 'compartelo': 'compartir', 'compartir': 'compartir', 'share': 'compartir', 'like': 'gustar'}
ROTULOS = {'es': {'seguir': ('Seguir', 'Siguiendo'), 'guardar': ('Guardar', 'Guardado'), 'compartir': ('Compartir', 'Enviado'), 'gustar': ('Me gusta', 'Me gusta')},
           'en': {'seguir': ('Follow', 'Following'), 'guardar': ('Save', 'Saved'), 'compartir': ('Share', 'Sent'), 'gustar': ('Like', 'Liked')},
           'pt': {'seguir': ('Seguir', 'Seguindo'), 'guardar': ('Salvar', 'Salvo'), 'compartir': ('Compartilhar', 'Enviado'), 'gustar': ('Curtir', 'Curtido')}}
# el carácter de cada estilo: su curva, sus formas y (si su letra es blanca) el color del gráfico
PIELES = {'Referencia': ('suave', 'redonda', 0.5, None), 'VIRAL': ('seca', 'recta', 0.0, '#FFFFFF'), 'Tema4': ('rebote', 'redonda', 0.35, None), 'Tema5': ('seca', 'recta', 0.2, None),
          'Tema6': ('suave', 'fina', 0.3, None), 'Tema7': ('seca', 'recta', 0.0, '#E2061F'), 'Tema8': ('rebote', 'redonda', 0.2, None), 'Tema9': ('suave', 'fina', 0.15, '#FFFFFF')}


# ------------------------------------------------------------------------------------------------ lo que se dice
def _w(p):
    return re.sub(r'^\W+|\W+$', '', str(p.get('word') or p.get('texto') or ''))


def _capital(s):
    s = str(s or '').strip(' .,;:!?¿¡')
    return s[:1].upper() + s[1:]


def _icono_de(palabra):
    """'stickers/rcs_emoji_….png' de lo que nombra esa palabra (el diccionario curado de los emojis), o None."""
    try:
        import emojis_conceptos as EC
        eid = EC.concepto(palabra)
        if not eid:
            c = COSAS.get(plegar(palabra))
            return None if not c else c + '.png' if c.startswith('fluent/') else c.replace('stickers/', 'stickers/rcs_emoji_') + '.png'
        from sfx_rules import base_recursos
        return f'stickers/rcs_emoji_{eid}.png' if (Path(base_recursos()) / 'emojis' / 'png' / f'rcs_emoji_{eid}.png').is_file() else None
    except Exception:
        return None


def _num(s):
    """«2,500» · «2.500» → 2500.0 · «3,5» → 3.5 · «tres mil» → 3000.0 · 0.0 si no es un número."""
    s = str(s or '').strip()
    m = re.search(r'\d[\d.,]*', s)
    if not m:
        return float(PL._valor_numero(plegar(s)) or 0) if s else 0.0
    d = m.group(0).rstrip('.,')
    d = re.sub(r'[.,]', '', d) if re.fullmatch(r'\d{1,3}([.,]\d{3})+', d) else d.replace(',', '.')
    try:
        return float(d if d.count('.') < 2 else d.replace('.', ''))
    except ValueError:
        return 0.0


def _momento(tipo, palabras, peso, motivo, items=None, variante='', **mas):
    return {'tipo': tipo, 'palabras': list(palabras), 'peso': float(peso), 'motivo': motivo, 'items': items or [{}], 'variante': variante, **mas}


def _pasos(voz, pl, t):
    """«Uno, graba… Dos, corta… Tres, publica» · «Primero la ceremonia, después el cóctel y al final la fiesta»."""
    out, k = [], 0
    n = len(voz)

    def objeto(i, hasta):
        """La palabra con peso que sigue al número: el rótulo del paso."""
        for j in range(i + 1, min(hasta, i + 5)):
            if len(pl[j]) > 3 and pl[j] not in VACIAS:
                return _capital(_w(voz[j]))
        return ''
    while k < n:
        solo = ORDINAL.get(pl[k]) == 1 and (str(voz[k].get('word') or '').rstrip()[-1:] in ',:.' or pl[k] in PRIMERO)
        if not solo:
            k += 1
            continue
        marcas, paso, j = [k], 2, k + 1
        while j < n and t[j] - t[marcas[-1]] < 6.5 and paso <= 5:
            w = pl[j]
            ord_ = ORDINAL.get(w) == paso and (str(voz[j].get('word') or '').rstrip()[-1:] in ',:.' or w.startswith(('segund', 'tercer', 'terceir', 'second', 'third')))
            if ord_ or (pl[k] in PRIMERO and (w in LUEGO or w in AL_FINAL)):
                marcas.append(j)
                paso += 1
                if w in AL_FINAL:
                    break
            j += 1
        if len(marcas) >= 2:
            fin = [*marcas[1:], n]
            out.append(_momento('pasos', marcas, 9.2, f'{len(marcas)} pasos', [{'texto': objeto(m, f)} for m, f in zip(marcas, fin)]))
            k = marcas[-1] + 1
        else:
            k += 1
    return out


def momentos(voz, idioma='es', perfil=None):
    """Todo lo que se dice que puede ser un motion, con su peso; `palabras` = los índices de `voz` donde cae cada golpe."""
    voz = [p for p in voz or [] if _w(p) and p.get('start') is not None]
    lang = PL.idioma_de(idioma)
    pl, t = [plegar(_w(p)) for p in voz], [float(p['start']) for p in voz]
    n, out = len(voz), _pasos(voz, pl := [plegar(_w(p)) for p in voz], t)
    de_pasos = {i for m in out for i in range(m['palabras'][0], m['palabras'][-1] + 3)}
    cands = PL.candidatos(voz, PL.frases_de(voz), None, lang)
    cifras = [c for c in cands if c['tipo'] == 'cifra' and c['i'] not in de_pasos]
    # --- tiempo: solo («dura once horas») o comparado («antes tardaba seis horas… ahora tardo diez minutos») ---
    de_tiempo = []
    for c in cifras:
        u = plegar(c.get('unidad') or '')
        if u in MINUTOS:
            de_tiempo.append((c, _num(c['numero']), u))
    usadas = set()
    for (a, va, ua), (b, vb, ub) in zip(de_tiempo, de_tiempo[1:]):
        entre = set(pl[max(0, a['i'] - 5):b['i'] + 1])
        if t[b['i']] - t[a['i']] < 6 and entre & {'antes', 'ahora', 'vez', 'before', 'now', 'instead', 'antes,', 'agora'} and va * MINUTOS[ua] != vb * MINUTOS[ub]:
            out.append(_momento('tiempo', [a['i'], b['i']], 9.4, f"{a['numero']} {ua} → {b['numero']} {ub}",
                                [{'valor': va * MINUTOS[ua], 'num': a['numero'], 'unidad': ua}, {'valor': vb * MINUTOS[ub], 'num': b['numero'], 'unidad': ub}]))
            usadas |= {a['i'], b['i']}
    for c in cifras:
        i, u, num = c['i'], plegar(c.get('unidad') or ''), str(c['numero'])
        cerca = set(pl[max(0, i - 2):c['fin_i'] + 5])
        v = _num(num)
        if i in usadas:
            continue
        if '%' in num:
            out.append(_momento('porcentaje', [i], 8.8, f'{num}', [{'valor': min(100.0, v)}], 'gente' if cerca & GENTE else 'barra', numero=v))
        elif u in MINUTOS:
            out.append(_momento('tiempo', [i], 6.8, f'{num} {u}', [{'valor': v * MINUTOS[u], 'num': num, 'unidad': u}], numero=v))
        elif u in DIAS and 2 <= v <= 10:
            out.append(_momento('dias', [i], 7.0, f'{num} {u}', [{'valor': v}], numero=v))
        elif u in DINERO or '$' in num or '€' in num or cerca & DINERO:
            out.append(_momento('dinero', [i], 8.4, f'{num} {u}', [{'valor': v}], numero=v))
        elif c.get('fin_i', i) + 1 < n and any(pl[j] in MESES for j in range(i + 1, min(n, i + 4))):
            continue                                                         # (una fecha: abajo)
        elif v >= 5:
            if cerca & (GENTE | GRUPOS):
                out.append(_momento('porcentaje', [i], 7.4, f'{num} {u}', [{'valor': 100}], 'gente', numero=v))
                continue
            img = next((x for x in (_icono_de(_w(voz[j])) for j in range(i, min(n, c['fin_i'] + 2))) if x), None)
            out.append(_momento('icono' if img else 'enfasis', [i], 6.6 if img else 5.6, f'{num} {u}', [{'img': img}] if img else None, numero=v))
    # --- fechas: «14 de febrero» ---
    for i in range(n):
        d = re.sub(r'\D', '', pl[i]) or str(int(_num(pl[i])) if pl[i] in PL_NUMEROS else '')
        m = next((j for j in range(i + 1, min(n, i + 4)) if pl[j] in MESES and (j == i + 1 or pl[i + 1] in ('de', 'of'))), None)
        if d and m is not None and 1 <= int(d) <= 31:
            out.append(_momento('fecha', [i], 8.2, f'{d} {pl[m]}', [{'valor': int(d), 'texto': _w(voz[m])[:12]}], numero=float(d)))
    # --- sitios: uno, o una ruta ---
    sitios = []
    paises = PL.paises()
    for i in range(n):
        for largo in (2, 1):
            junto = ' '.join(pl[i:i + largo])
            iso = CIUDADES.get(junto) or (paises.get(junto) or (None,))[0]
            if iso and str(voz[i].get('word') or '')[:1].isupper():
                sitios.append((i, iso, _capital(' '.join(_w(p) for p in voz[i:i + largo]))))
                break
    grupo = []
    for s in sitios + [(10 ** 6, '', '')]:
        if grupo and (s[0] - grupo[-1][0] > 7 or s[0] >= 10 ** 6 or t[s[0]] - t[grupo[-1][0]] > 4.0):
            entorno = set(pl[max(0, grupo[0][0] - 6):grupo[-1][0] + 5])
            distintos = [g for k, g in enumerate(grupo) if g[2] not in [x[2] for x in grupo[:k]]]
            if len(distintos) >= 2 and entorno & VIAJAR:
                out.append(_momento('lugar', [g[0] for g in distintos[:4]], 8.8, ' → '.join(g[2] for g in distintos[:4]), [{'texto': g[2], 'bandera': g[1]} for g in distintos[:4]], 'ruta'))
            else:
                out.append(_momento('lugar', [grupo[0][0]], 6.4, grupo[0][2], [{'texto': grupo[0][2], 'bandera': grupo[0][1]}], 'pin'))
            grupo = []
        if s[0] < 10 ** 6:
            grupo.append(s)
    # --- redes: cada una con su palabra ---
    redes = [(i, REDES[pl[i]]) for i in range(n) if pl[i] in REDES]
    grupo = []
    for r in redes + [(10 ** 6, '')]:
        if grupo and (r[0] >= 10 ** 6 or t[r[0]] - t[grupo[-1][0]] > 3.0):
            out.append(_momento('fila', [g[0] for g in grupo], 7.6 + 0.3 * (len(grupo) > 1), 'redes: ' + ', '.join(g[1] for g in grupo), [{'logo': g[1]} for g in grupo], 'redes'))
            grupo = []
        if r[0] < 10 ** 6 and r[1] not in [g[1] for g in grupo] and len(grupo) < 5:
            grupo.append(r)
    # --- listas de cosas: «el pasaporte, la maleta y un cargador» ---
    for c in cands:
        if c['tipo'] != 'lista' or any(i in de_pasos for i in [x['i'] for x in c['items']]):
            continue
        cosas, vistas = [], set()
        fin = c['items'][-1]['i'] + 3
        for j in range(c['items'][0]['i'], min(n, fin)):
            img = _icono_de(_w(voz[j])) if pl[j] not in REDES else None
            if img and img not in vistas:
                vistas.add(img)
                cosas.append((j, img))
        if len(cosas) >= 2:
            out.append(_momento('fila', [j for j, _i in cosas[:5]], 7.2, 'lista: ' + ', '.join(_w(voz[j]) for j, _i in cosas[:5]), [{'img': x} for _j, x in cosas[:5]], 'cosas'))
    # --- lo que se niega o se corta ---
    for i in range(n):
        if pl[i] in NEGADO and NEGADO[pl[i]] and i not in de_pasos or pl[i] in ('aburrido', 'aburrida', 'boring'):
            corta = bool(set(pl[max(0, i - 3):i]) & CORTAR)
            out.append(_momento('corte' if corta else 'tachado', [i], NEGADO.get(pl[i], 6), f'«{_w(voz[i])}»'))
        elif pl[i] in ('vende', 'funciona', 'sirve', 'vale', 'works', 'work') and i and pl[i - 1] in ('no', 'not', 'dont', "don't"):
            out.append(_momento('tachado', [i], 6.2, f'«no {_w(voz[i])}»'))
    # --- opciones A / B, y preguntas ---
    letras = [i for i in range(n) if _w(voz[i]) in ('A', 'B') and i and pl[i - 1] in ('opcion', 'option', 'opcao', 'o', 'or', 'la', 'plan')]
    for a, b in zip(letras, letras[1:]):
        if _w(voz[a]) == 'A' and _w(voz[b]) == 'B' and t[b] - t[a] < 3:
            out.append(_momento('opciones', [a, b], 8.0, 'A o B', [{'texto': 'A'}, {'texto': 'B'}]))
    for c in cands:
        if c['tipo'] == 'pregunta':
            out.append(_momento('pregunta', [c['i']], 4.8, c['texto'][:40]))
    # --- la llamada a la acción (se pesa más al final) ---
    vistas = set()
    for i in range(n):
        v = CTA.get(pl[i]) or ('gustar' if pl[i] == 'gusta' and i and pl[i - 1] == 'me' and i + 1 < n and pl[i + 1] not in ('el', 'la', 'que', 'mucho') else None)
        if pl[i] == 'guarda' and i + 1 < n and pl[i + 1] not in ('este', 'esto', 'el', 'video', 'esta', 'la'):
            v = None
        if not v or v in vistas or t[i] < 0.35 * t[-1]:
            continue
        vistas.add(v)
        if v == 'comentar':
            j = next((j for j in range(max(0, i - 9), min(n - 1, i + 5)) if pl[j] in ('palabra', 'word', 'palavra')), None)
            clave = _w(voz[j + 1]) if j is not None else next((_w(p) for p in voz[max(0, i - 9):i + 5] if '«' in p['word'] or '"' in p['word']), '')
            if not clave:
                continue
            out.append(_momento('cta', [j + 1 if j is not None else i], 8.6, f'comenta «{clave}»', [{'texto': clave.upper()}], 'comentar'))
        else:
            a, b = ROTULOS.get(lang, ROTULOS['es'])[v]
            if pl[i] in ('suscribete', 'subscribe'):
                a, b = ('Subscribe', 'Subscribed') if lang == 'en' else ('Suscribirse', 'Suscrito')
            out.append(_momento('cta', [i], 7.8, f'llamada: {v}', [{'texto': a, 'unidad': b}], v))
    # --- cosas que se nombran, y palabras fuertes ---
    for i in range(n):
        if len(pl[i]) > 3 and pl[i] not in REDES and pl[i] not in VACIAS and i not in de_pasos:
            img = _icono_de(_w(voz[i]))
            if img:
                out.append(_momento('icono', [i], 4.9, f'«{_w(voz[i])}»', [{'img': img}]))
    for c in cands:
        if c['tipo'] == 'fuerte':
            out.append(_momento('enfasis', [c['i']], 3.2 + 0.25 * max(0.0, c['puntos'] - 2.8), f"«{c['texto']}»"))
    for m in out:
        m['t'] = [t[i] for i in m['palabras']]
        m['dicho'] = [_w(voz[i]) for i in m['palabras']]
    return sorted(out, key=lambda m: m['t'][0])


# lo que el diccionario de los emojis no tiene (allí un falso amigo sale en un caption; aquí solo lo que se VE: sustantivos de cosas)
COSAS = {k: v for v, ks in {
    'fluent/luggage': 'maleta maletas equipaje valija luggage suitcase', 'stickers/world_map': 'pasaporte passport mapa', 'stickers/electric_plug': 'cargador enchufe charger', 'stickers/train': 'tren train metro',
    'stickers/automobile': 'carro coche auto car', 'fluent/motor_scooter': 'moto motorcycle', 'fluent/bicycle': 'bicicleta bici bike', 'stickers/hot_beverage': 'cafe coffee', 'stickers/alarm_clock': 'reloj alarma clock',
    'stickers/laptop': 'computadora ordenador laptop portatil computer', 'stickers/stethoscope': 'doctor doctora medico medica hospital', 'stickers/cat_face': 'gato gata cat', 'stickers/beach_with_umbrella': 'playa beach',
    'stickers/birthday_cake': 'pastel torta cake', 'stickers/camera': 'camara camera', 'fluent/ticket': 'boleto boletos ticket entradas tickets', 'fluent/ring': 'anillo anillos ring boda wedding casamento', 'stickers/office_building': 'oficina edificio hotel office',
    'fluent/sunrise_over_mountains': 'paisaje amanecer sunrise', 'fluent/mountain': 'montana volcan mountain', 'fluent/envelope': 'carta sobre invitacion letter', 'fluent/newspaper': 'periodico newspaper', 'fluent/door': 'puerta door',
    'fluent/puzzle_piece': 'rompecabezas puzzle', 'stickers/key': 'llave llaves key keys', 'stickers/microphone': 'microfono microphone', 'stickers/potted_plant': 'planta plantas plant', 'stickers/pizza': 'pizza', 'stickers/hamburger': 'hamburguesa burger',
    'stickers/shopping_bags': 'compras ropa clothes', 'stickers/credit_card': 'tarjeta card', 'stickers/package': 'paquete envio package', 'stickers/house': 'casa hogar house home', 'stickers/pill': 'pastilla medicina pill', 'stickers/guitar': 'guitarra guitar',
    'stickers/dog_face': 'perro perra dog', 'stickers/movie_camera': 'pelicula movie', 'stickers/rose': 'flores rosas flowers', 'stickers/wine_glass': 'vino wine', 'stickers/clinking_glasses': 'coctel brindis cocktail', 'fluent/shield': 'seguro proteccion insurance'}.items() for k in ks.split()}


PL_NUMEROS = set('uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno treinta one two three four five six seven eight nine ten'.split())


EN_TARJETA = ('porcentaje', 'dinero', 'tiempo', 'dias', 'pasos', 'opciones', 'cta', 'fila')
SIN_ZONA = ('tachado', 'corte', 'enfasis')        # (no llevan gráfico aparte: ES la palabra)


# ------------------------------------------------------------------------------------------------ cuáles van
def _tramo(m, bloques, duracion, voz=(), maximo=6.6, corto=False):
    """(k0, k1, fin): los bloques de captions que la pieza se lleva: del primer golpe al último y, si se quedara sin tiempo de verse, uno más o el
    silencio que haya después (el texto se queda con su gráfico)."""
    falta = GOLPE_CORTO_S if m['tipo'] in SIN_ZONA else 0.9 if corto else GOLPE_MIN_S
    def de(t):
        for antes in (0.06, 0.3):                                            # (el estilo a veces entra un poco después de la palabra)
            k = next((k for k, b in enumerate(bloques) if b['ini'] - antes <= t < b['fin'] - 0.02), None)
            if k is not None:
                return k
        return None
    ks = [de(x) for x in m['t']]
    if any(k is None for k in ks):
        return None
    k0, k1 = min(ks), max(ks)
    k_ult = k1
    while m['tipo'] not in SIN_ZONA and bloques[k1]['fin'] - m['t'][-1] < falta and k1 < k_ult + 2 and k1 + 1 < len(bloques) and bloques[k1 + 1]['ini'] - bloques[k1]['fin'] < 0.25 \
            and not _cierra(voz, bloques[k1]['fin'] - 0.05):                 # (nunca entra en la frase siguiente: ya se habla de otra cosa)
        k1 += 1
    sigue = bloques[k1 + 1]['ini'] if k1 + 1 < len(bloques) else duracion
    fin = max(bloques[k1]['fin'], min(sigue, m['t'][-1] + falta + 0.15))
    if fin - bloques[k0]['ini'] > maximo + 1.5 * (len(m['t']) - 1) or fin - m['t'][-1] < 0.45:
        return None
    return k0, k1, fin


def _cierra(voz, t):
    """¿Con lo que se dice en `t` se acaba la frase?"""
    ult = next((p for p in reversed(voz or []) if float(p.get('start') or 0) <= t), None)
    return bool(ult) and str(ult.get('word') or '').rstrip('»"\')')[-1:] in '.?!'


def elegir(voz, bloques, idioma='es', duracion=None, densidad='media', permitido=None, mirada=None, direccion=None, vetado=(), perfil=None, sin=()):
    """Los momentos que van, sin pisarse y con un arco: algo fuerte en los primeros segundos, aire entre uno y otro (RITMO), ningún hueco muerto y el
    remate con la llamada a la acción. `vetado` = [(ini, fin)] tramos de otros (la intro del gancho, una marca del usuario)."""
    R = RITMO.get(densidad, RITMO['media'])
    if not bloques:
        return []
    fin_v = float(duracion or bloques[-1]['fin'])
    veces = max(R['veces'], int(round(R['veces'] * fin_v / 40.0)))         # (en un video largo, los mismos por minuto)
    cands = []
    for m in momentos(voz, idioma, perfil):
        if m['tipo'] in sin or m['tipo'] in RETIRADOS or permitido and not permitido(EQUIVALE.get(m['tipo'], '')):
            continue
        hechos = set()
        for corto in (False, True):                                         # (con su tiempo entero o, si al lado hay otro motion, el justo)
            k = _tramo(m, bloques, fin_v, voz, corto=corto)
            if k is None or k in hechos:
                continue
            hechos.add(k)
            ini, fin = bloques[k[0]]['ini'], k[2]
            if fin - ini < 0.9 or any(ini < b and a < fin for a, b in vetado):
                continue
            x = dict(m, k0=k[0], k1=k[1], ini=ini, fin=fin)
            x['p'] = m['peso'] + (1.6 if ini < 4.0 else 0.0) + (1.2 if m['tipo'] == 'cta' and fin > 0.7 * fin_v else 0.0) + _de_la_mirada(x, mirada) - 0.2 * corto
            cands.append(x)
    van = []

    def cabe(m, aire):                                                       # (dos momentos de peso seguidos son un crescendo; uno menor necesita su aire)
        def entre(x):
            return aire * ((0.4 if R['energia'] < 1.0 else 0.0) if min(x['peso'], m['peso']) >= (7.0 if R['energia'] < 1.0 else 5.4) else 1.0)
        return all(m['fin'] + entre(x) <= x['ini'] + 1e-6 or x['fin'] + entre(x) <= m['ini'] + 1e-6 for x in van)

    def repetido(m):
        iguales = [x for x in van if x['tipo'] == m['tipo']]
        if any(x['motivo'] == m['motivo'] or (x['items'] == m['items'] and m['items'] != [{}]) for x in iguales) or len(iguales) >= veces + (m['tipo'] == 'icono'):
            return True
        orden = sorted(van + [m], key=lambda x: x['ini'])                   # (dos del mismo tipo seguidas se ven como la misma repetida)
        j = orden.index(m)
        vecinos = orden[max(0, j - 1):j] + orden[j + 1:j + 2]
        return any(x['tipo'] == m['tipo'] and x['variante'] == m['variante'] for x in vecinos)
    for m in sorted(cands, key=lambda m: -m['p']):
        if m['p'] >= R['peso'] and cabe(m, R['aire']) and not repetido(m):
            van.append(m)
    if not any(m['ini'] < 4.0 for m in van):                                # el gancho: algo pasa en los primeros segundos
        for m in sorted((m for m in cands if m['ini'] < 4.0), key=lambda m: -m['p']):
            if cabe(m, 0.3) and not repetido(m):
                van.append(m)
                break
    for _ in range(12 + int(fin_v / 10)):                                                    # y ningún hueco muerto: lo mejor de lo que quede, hacia el centro del hueco
        van.sort(key=lambda m: m['ini'])
        bordes = [0.0] + [x for m in van for x in (m['ini'], m['fin'])] + [fin_v]
        huecos = sorted(((b - a, a, b) for a, b in zip(bordes[::2], bordes[1::2]) if b - a > R['hueco']), reverse=True)
        nuevo = None
        for largo, a, b in huecos:
            medio = (a + b) / 2.0
            dentro = [m for m in cands if m['p'] >= (4.6 if R['energia'] < 0.5 else 3.0) and m['ini'] >= a + min(1.2, R['aire']) and m['fin'] <= b - min(1.2, R['aire']) and not repetido(m)]
            if dentro:
                nuevo = max(dentro, key=lambda m: m['p'] - 3.0 * abs((m['ini'] + m['fin']) / 2.0 - medio) / largo)
                break
        if nuevo is None:
            break
        van.append(nuevo)
    return sorted(van, key=lambda m: m['ini'])


def _de_la_mirada(m, mirada):
    """Lo que vio la IA (mirada.py): sube donde pide un motion y baja donde pide silencio o ya se está enseñando algo."""
    if not mirada:
        return 0.0
    try:
        import mirada as MI
        s, a, b = 0.0, m['ini'], m['fin']
        if MI.silencio(mirada, a, b):
            s -= 6.0                                                        # (lo que se ve ya lo cuenta: que respire)
        x = MI.en(mirada, m['t'][0]) or {}
        s += 1.2 if x.get('pide') == 'motion' else 0.0
        s += 1.0 if any(a - 0.3 <= float(t) <= b for t in (mirada.get('destacar') or [])[:6]) else 0.0
        if x.get('ensena') and m['tipo'] in ('icono', 'enfasis', 'pregunta'):
            s -= 3.0                                                        # (se está enseñando eso mismo: su dibujo sobra)
        return s - (1.5 if x.get('texto') else 0.0)                          # (la imagen ya trae letras)
    except Exception:
        return 0.0


# ------------------------------------------------------------------------------------------------ cómo se ven
@lru_cache(maxsize=24)
def _letra(par):
    """El archivo de esa letra como «data:»: el gráfico escribe con la del estilo (la del programa o la que el usuario eligió)."""
    try:
        import guion_captions as GC
        f = GC._fuente(tuple(par), 40)
        datos = Path(f.path).read_bytes()
        return 'data:font/' + ('otf' if datos[:4] == b'OTTO' else 'ttf') + ';base64,' + base64.b64encode(datos).decode('ascii') if len(datos) < 1_600_000 else None
    except Exception:
        return None


def _hex(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(float(x) * 255)))) for x in list(c)[:3])


def _tono(c):
    """Un color de una ficha de letra (0-1, 0-255 o «#RRGGBB») → (r, g, b) 0-1."""
    if isinstance(c, str):
        h = c.lstrip('#')
        return tuple(int(h[k:k + 2], 16) / 255.0 for k in (0, 2, 4)) if re.fullmatch(r'[0-9a-fA-F]{6,8}', h) else (1.0, 1.0, 1.0)
    c = [float(x) for x in list(c)[:3]]
    return tuple(x / 255.0 for x in c) if max(c) > 1.5 else tuple(c)


def _vivo(c):
    """¿Ese color (0-1) es un color, y no blanco, gris o negro?"""
    return max(c[:3]) - min(c[:3]) > 0.22 and max(c[:3]) > 0.3


def piel(pack, espec, espec2=None, acento=None):
    """Los colores, la letra y el movimiento del gráfico, sacados de la palabra clave tal como el estilo la dibuja."""
    curva, forma, brillo, fijo = PIELES.get(str(pack or '').split(' · ')[0], PIELES['Referencia'])
    e = espec or {}
    paradas = [_tono(c) for _p, c in sorted(e.get('degradado') or [], key=lambda x: float(x[0]))] or [_tono(e.get('color') or (1.0, 1.0, 1.0))]
    caja = e.get('caja') if isinstance(e.get('caja'), dict) else {}
    vivos = [c for c in paradas if _vivo(c)] or [_tono(c) for c in (caja.get('color'),) if c and _vivo(_tono(c))]
    if vivos:
        c1, c2 = _hex(vivos[0]), _hex(vivos[-1])
        if c1 == c2:
            c2 = _hex([x * 0.72 for x in vivos[0]])
    else:
        c1 = fijo or acento or '#FFFFFF'
        c2 = '#BFC4CC' if c1 == '#FFFFFF' else _hex([int(c1[k:k + 2], 16) / 255 * 0.7 for k in (1, 3, 5)])
    tinta = _hex(_tono((espec2 or e).get('color') or (1.0, 1.0, 1.0)))
    if int(tinta[1:3], 16) + int(tinta[3:5], 16) + int(tinta[5:7], 16) < 420:
        tinta = '#FFFFFF'                                                   # (sobre el video, los rótulos siempre claros)
    return {'c1': c1, 'c2': c2, 'tinta': tinta, 'curva': curva, 'forma': forma, 'brillo': brillo, 'borde': round(float(e.get('contorno') or 0.0), 3),
            'letra': _letra(tuple(e.get('par') or ('Inter 24pt', 'Bold'))), 'letra2': _letra(tuple((espec2 or e).get('par') or ('Inter 24pt', 'Bold')))}


def _png(rgb, a):
    import numpy as np
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(np.dstack([np.rint(rgb), np.rint(a[..., 0] * 255)]).clip(0, 255).astype('uint8'), 'RGBA').save(b, 'PNG', compress_level=6)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode('ascii')


def _capas(capas, t0, dy):
    """Las capas de render_sin_resolve de un bloque, listas para Remotion: recortadas a lo que pintan, con sus tiempos desde `t0`."""
    import numpy as np
    out = []
    for c in capas:
        if c.get('tipo') == 'emoji':
            continue
        a = c['a'][..., 0] > 0.004
        ys, xs = np.flatnonzero(a.any(axis=1)), np.flatnonzero(a.any(axis=0))
        if not len(ys):
            continue
        y0, y1, x0, x1 = int(ys[0]), int(ys[-1]) + 1, int(xs[0]), int(xs[-1]) + 1
        espec, banda = c.get('espec'), (0, c['a'].shape[0], 0, c['a'].shape[1])
        if espec is None and c.get('tipo_lineas'):                          # (Estilo 5: el bloque entero en una capa por letra; su palabra grande, en `tipo_lineas`)
            li = next((x for x in reversed(c['tipo_lineas']) if x.get('grande')), c['tipo_lineas'][-1])
            if li['t'] <= float(c['t0']) + 0.02:
                espec = {'txt': li['txt'], 'par': li['par'], 'em': li['em'], 'color': c.get('tipo_color'), 'ancla': (li['rx'], li['ry'])}
                banda = (max(0, int(li['ry'] - 0.78 * li['em'])), int(li['ry'] + 0.05 * li['em']) + 1, max(0, int(li['rx'] - li['ancho'] / 2)), int(li['rx'] + li['ancho'] / 2) + 1)
        solo = c['a'][banda[0]:banda[1], banda[2]:banda[3], 0] > 0.5
        fuerte, ancho = np.flatnonzero(solo.any(axis=1)) + banda[0], np.flatnonzero(solo.any(axis=0)) + banda[2]
        out.append({'v': {'i': _png(c['rgb'][y0:y1, x0:x1], c['a'][y0:y1, x0:x1]), 'x': int(c['x'] + x0), 'y': int(round(c['y'] + y0 - dy)), 'w': x1 - x0, 'h': y1 - y0,
                          't0': round(float(c['t0']) - t0, 3), 't1': round(float(c['t1']) - t0, 3), 'e': round(float(c.get('entrada') or 0.0), 3), 's': round(float(c.get('sube') or 0.0), 2),
                          **({'seco': True} if c.get('seco') else {})},
                    'x0': float(c['x']), 'y0': float(c['y']) - dy, 'espec': espec, 'alto': int(fuerte[-1] - fuerte[0] + 1) if len(fuerte) else 0, 't0': float(c['t0']), 't1': float(c['t1']), 'rol': c.get('rol'),
                    'tinta': (int(c['x'] + ancho[0]), int(round(c['y'] + fuerte[0] - dy)), int(ancho[-1] - ancho[0] + 1), int(fuerte[-1] - fuerte[0] + 1)) if len(fuerte) and len(ancho) else None})
    return out


def _clave(capas, dicho, t, numero=None):
    """La capa que ES la palabra del golpe: la que la dice (o su cifra) o, si el estilo la escribió de otro modo, la grande que entra más cerca."""
    p = plegar(dicho)
    con = [c for c in capas if c['espec'] and c['tinta']]
    if not con:
        return None
    grande = max(c['alto'] for c in con)

    def nota(c):
        txt = plegar(str(c['espec'].get('txt') or ''))
        s = 3.0 * (p in txt.split() or txt == p) + 1.0 * bool(p and p in txt) + (2.6 if numero is not None and re.sub(r'\D', '', txt) == str(int(numero)) else 0.0)
        return s + 1.2 * (c['alto'] >= 0.75 * grande) - 0.9 * min(2.0, abs(c['t0'] - t)) - 0.2 * (c['t1'] - c['t0'] < 0.25)
    return max(con, key=nota)


def _cuenta(txt, numero):
    """Cómo cuenta la cifra que el estilo ESCRIBE en números («$3,000», «96%», «7»); None si la escribe con letras."""
    m = re.search(r'\d[\d.,]*', str(txt or ''))
    if not m or numero is None:
        return None
    cuerpo = m.group(0).rstrip('.,')
    miles = ',' if re.search(r'\d,\d{3}', cuerpo) else '.' if re.search(r'\d\.\d{3}(\D|$)', cuerpo) else ''
    limpio = cuerpo.replace(miles, '') if miles else cuerpo.replace(',', '.')
    try:
        v = float(limpio)
    except ValueError:
        return None
    if v < 3:
        return None
    dec = len(limpio.split('.')[1]) if '.' in limpio else 0
    return {'de': 0, 'a': v, 'pre': txt[:m.start()], 'pos': txt[m.start() + len(cuerpo):], 'miles': miles, 'dec': dec}


def _zona(tipo, arriba, abajo, caras, W, H, hueco=None):
    """[x, y, ancho, alto] (px) del hueco para el gráfico: pegado al caption, por debajo o por encima, sin tocar una cara ni salirse de la zona segura."""
    import zona_segura as ZS
    lo, hi = ZS.limites_y(W, H, (0.05, 0.95))
    if W > H:                                                                # horizontal: al lado de la persona (el texto va abajo, en el centro)
        centro = [(c[0] + c[2]) / 2 for c in caras]
        lado = 'der' if not centro or sum(centro) / len(centro) <= 0.5 else 'izq'
        libre = max([c[2] for c in caras], default=0.5) if lado == 'der' else min([c[0] for c in caras], default=0.5)
        x0, x1 = (max(0.60, libre + 0.02), 0.96) if lado == 'der' else (0.04, min(0.40, libre - 0.02))
        y1 = min(0.70, arriba - 0.03)
        if x1 - x0 < 0.18 or y1 < 0.3:
            return None
        alto = min(0.42, y1 - 0.12)
        return [x0 * W, (y1 - alto) * H, (x1 - x0) * W, alto * H]
    x0, x1 = 0.09, 0.91 if tipo in ('porcentaje', 'dinero', 'tiempo', 'pasos', 'dias') else 0.87
    barbilla = max([c[3] for c in caras if c[1] < arriba], default=lo)
    cab = min([c[1] for c in caras], default=1.0)
    opciones = [(abajo + 0.016, hi, 0.0), (max(lo, barbilla + 0.008), arriba - 0.014, 0.004), (lo, min(cab - 0.012, arriba - 0.014), -0.05)]
    pide = {'fecha': 0.13, 'icono': 0.12, 'lugar': 0.12, 'dinero': 0.13, 'pregunta': 0.11, 'pasos': 0.11, 'fila': 0.085, 'opciones': 0.12, 'tiempo': 0.115, 'porcentaje': 0.095, 'cta': 0.08}.get(tipo, 0.07)
    mejor = max(((min(b - a, pide * 1.35) + extra, a, b) for a, b, extra in opciones), default=None)
    if mejor is None or mejor[2] - mejor[1] < 0.058:
        return None
    _n, a, b = mejor
    alto = min(b - a, pide * 1.35)
    y = a if a >= abajo else b - alto                                       # (pegado al caption: arriba o abajo, nunca flotando lejos)
    if cab < 1.0 and b <= cab and a < arriba:
        y = b - alto
    return [x0 * W, y * H, (x1 - x0) * W, alto * H]


def _con_material(pack, P):
    """v6.14: la piel con el acabado de ese estilo (neón, volumen, pegatina, línea): con él, los gráficos salen de estilo/Datos.tsx y no como tarjetas negras."""
    try:
        import motions_tema as MT
        return MT.vestir_piel(pack, P)
    except Exception:
        return P


def piezas_neon(elegidos, bloques, caras_de, W, H, densidad='media'):
    """Estilo 1: sus captions son los clips del kit neón (ya dan su golpe): aquí solo el gráfico, con su lima, su rosa y su letra, pegado al caption."""
    try:
        from sfx_rules import base_recursos
        carpeta = Path(base_recursos()) / 'edicion_pro' / 'kit_neon' / 'fuentes'
        letra, letra2 = ('data:font/ttf;base64,' + base64.b64encode((carpeta / f).read_bytes()).decode('ascii') for f in ('cond.ttf', 'inter.ttf'))
    except Exception:
        letra = letra2 = None
    P = {'c1': '#C8FF1E', 'c2': '#9BE800', 'tinta': '#FFFFFF', 'curva': 'rebote', 'forma': 'redonda', 'brillo': 0.8, 'borde': 0.0, 'letra': letra, 'letra2': letra2, 'mayus': True}
    P = dict(_con_material('Kinetic', P), c2='#FF3FC0')
    out = []
    for m in elegidos:
        bl = bloques[m['k0']:m['k1'] + 1]
        if m['tipo'] in SIN_ZONA:
            continue
        zona = _zona(m['tipo'], min(b['arriba'] for b in bl), max(b['abajo'] for b in bl), caras_de(m['ini'], m['fin']), W, H)
        if zona is None:
            continue
        ini = max(0.0, min(m['ini'], m['t'][0] - 0.25))
        if m['t'][0] - ini > 0.6:
            ini = m['t'][0] - 0.4                                           # (el clip empieza un poco antes de su golpe, no con la frase)
        golpes = [round(max(0.05, t - ini), 3) for t in m['t']]
        P2 = dict(P, c1='#FF3FC0', c2='#C21BFF') if m['tipo'] in ('tiempo', 'opciones', 'cta') else P                    # (el kit alterna su lima y su rosa)
        out.append({'pieza': 'unisono', 'capa': 'iconos', 'remotion': 'Unisono', 'ini': round(ini, 3), 'fin': round(m['fin'], 3), 'motivo': f"{m['tipo']}: {m['motivo']}", 'tipo': m['tipo'],
                    'valores': {'capas': [], 'tipo': m['tipo'], 'golpes': golpes, 'piel': P2, 'items': m['items'], 'variante': m['variante'], 'zona': [round(x, 1) for x in zona], 'sale': 0.22,
                                'energia': RITMO.get(densidad, RITMO['media'])['energia']},
                    'golpe': round(ini + golpes[0], 3), 'golpes': [round(ini + g, 3) for g in golpes], '_bloques': []})
    return out


def piezas(elegidos, bloques, capas_de, caras_de, W, H, pack, densidad='media', acento=None, subir_de=None, semilla=0, hueco=None):
    """Las piezas del plan. `capas_de(bloque)` = sus capas de render_sin_resolve en W×H; `caras_de(ini, fin)` = cajas (fracciones); `subir_de(bloque)` =
    cuánto sube ese caption para no tapar una cara (fracción). Lo que no se puede dibujar o no cabe no sale (y ese caption se queda como estaba)."""
    out, dibujados = [], {}
    energia = RITMO.get(densidad, RITMO['media'])['energia']

    def dibujo(b):
        if b['ini'] not in dibujados:
            dibujados[b['ini']] = capas_de(b)
        return dibujados[b['ini']]

    def color_de(bl):
        """La ficha de la palabra más grande de esos bloques que lleva COLOR: el del estilo (el lima del Estilo 4), aunque la palabra del golpe sea blanca."""
        con = [(c['a'].shape[0], c['espec']) for b in bl for c in dibujo(b) or [] if c.get('espec') and piel(pack, c['espec'], None, '#010101')['c1'] not in ('#010101', '#FFFFFF')]
        return max(con, key=lambda x: x[0])[1] if con else None
    del_estilo = color_de(bloques[:12]) if elegidos else None
    for n, m in enumerate(elegidos):
        bl = bloques[m['k0']:m['k1'] + 1]
        t0 = m['ini']
        todas, arriba, abajo = [], 1.0, 0.0
        for b in bl:
            dy = float(subir_de(b) if subir_de else 0.0)
            cs = _capas(dibujo(b), t0, dy * H)
            if not cs:
                todas = []
                break
            for c in cs:                                                    # (el último bloque se queda hasta que acaba la pieza)
                c['v']['t1'] = round(m['fin'] - t0, 3) if b is bl[-1] and c['t1'] >= b['fin'] - 0.06 else min(c['v']['t1'], round(m['fin'] - t0, 3))
            todas += cs
            letras = [c['tinta'] for c in cs if c['tinta']]
            if letras:
                arriba, abajo = min(arriba, min(y for _x, y, _w2, _h in letras) / H), max(abajo, max(y + h for _x, y, _w2, h in letras) / H)
        if not todas or abajo <= arriba:
            continue
        claves = [_clave(todas, d, t, m.get('numero') if j == 0 else None) for j, (d, t) in enumerate(zip(m['dicho'], m['t']))]
        if any(c is None for c in claves):
            continue
        if m['tipo'] in SIN_ZONA and plegar(m['dicho'][0]) not in plegar(str(claves[0]['espec'].get('txt') or '')):
            continue                                                         # (lo que toca la palabra, solo si ES esa: «no vende» tachaba «NEGOCIO» en el Estilo 5)
        golpes = [round(max(0.0, min(m['fin'] - t0 - 0.3, max(t, c['t0'] if abs(c['t0'] - t) < 0.9 else t) - t0)), 3) for c, t in zip(claves, m['t'])]
        golpes = [max(golpes[:j + 1]) for j in range(len(golpes))]
        c0 = claves[0]
        for c in {id(c): c for c in claves}.values():
            c['v']['g'] = 1
        if c0['v'].get('seco'):                                              # (Estilo 5: las demás capas del mismo bloque son la misma palabra, letra a letra)
            for c in todas:
                if c['espec'] and c['espec'].get('txt') == c0['espec'].get('txt'):
                    c['v']['g'] = 1
        tipo, zona = m['tipo'], None
        if tipo not in SIN_ZONA:
            zona = _zona(tipo, arriba, abajo, caras_de(m['ini'], m['fin']), W, H, hueco)
            if zona is None:
                tipo = 'enfasis'                                             # (sin sitio para el gráfico: al menos la palabra da su golpe)
        otra = next((c for c in todas if c['espec'] and c is not c0 and c['alto'] < 0.75 * c0['alto']), None)
        con_color = [c for c in claves if piel(pack, c['espec'], None, '#010101')['c1'] not in ('#010101', '#FFFFFF')]
        titular = con_color[0] if con_color else max((c for c in todas if c['espec']), key=lambda c: c['alto'])
        P = piel(pack, titular['espec'], (otra or c0)['espec'], '#010101')
        if P['c1'] == '#010101':                                             # (esta palabra es blanca: el color del estilo o, si el estilo no tiene, el del video)
            tono = color_de(bl) or del_estilo
            P.update({k: v for k, v in piel(pack, tono or titular['espec'], None, acento).items() if k in ('c1', 'c2')})
        txt = str((c0['espec'] or {}).get('txt') or '')
        P['mayus'] = txt.isupper() and len(txt) > 2
        P = _con_material(pack, P)
        variante = m['variante'] or (('subraya', 'rayos', 'subraya', 'marcador')[(n + semilla) % 4] if tipo == 'enfasis' else '')
        colores = [_tono(c) for _p, c in (c0['espec'] or {}).get('degradado') or []] or [_tono((c0['espec'] or {}).get('color') or (1, 1, 1))]
        if variante == 'marcador' and (P['c1'] == '#FFFFFF' or any(_vivo(c) for c in colores)):
            variante = 'subraya'                                             # (el marcador va detrás de una palabra blanca; de la de color, se la come)
        abraza = None
        if tipo in EN_TARJETA and zona and titular['alto'] < 0.044 * min(W, H):      # (letra pequeña, Estilo 8: caption y gráfico en UNA tarjeta; suelta, sobre ropa blanca no se leía)
            cajas = [c['tinta'] for c in todas if c['tinta']] + [zona]
            mx, my = 0.03 * min(W, H), 0.026 * min(W, H)
            x0, y0 = min(c[0] for c in cajas) - mx, min(c[1] for c in cajas) - my
            abraza = [round(x, 1) for x in (x0, y0, max(c[0] + c[2] for c in cajas) + mx - x0, max(c[1] + c[3] for c in cajas) + my - y0)]
        v = {'capas': [c['v'] for c in todas], 'tipo': tipo, 'golpes': golpes, 'piel': P, 'clave': list(c0['tinta']), 'items': m['items'], 'variante': variante, 'energia': energia,
             'sale': 0.18, 'hasta': max(c['v']['t1'] for c in todas if c['espec'] and c['tinta'] and (c is c0 or (c['espec'].get('txt') == c0['espec'].get('txt') and c['t0'] < c0['t1'] + 0.05)))}
        cuenta = _cuenta(txt, m.get('numero')) if tipo in ('porcentaje', 'dinero', 'icono', 'tiempo', 'enfasis') and len(m['t']) == 1 else None
        if cuenta:
            ancla = (c0['espec'] or {}).get('ancla')
            v['cuenta'] = dict(cuenta, em=round(float(c0['espec'].get('em') or 0), 1) or None, **({'x': round(c0['x0'] + ancla[0], 1), 'base': round(c0['y0'] + ancla[1], 1)} if ancla else {}))
        if zona:
            v['zona'] = [round(x, 1) for x in zona]
        if abraza:
            v['abraza'] = abraza
        out.append({'pieza': 'unisono', 'capa': 'subs', 'remotion': 'Unisono', 'ini': round(m['ini'], 3), 'fin': round(m['fin'], 3), 'valores': v, 'motivo': f"{tipo}: {m['motivo']}",
                    'golpe': round(t0 + golpes[0], 3), 'golpes': [round(t0 + g, 3) for g in golpes], 'tipo': tipo, '_bloques': [b['ini'] for b in bl]})
    return out
