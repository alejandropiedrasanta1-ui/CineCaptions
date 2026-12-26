# CineCaptions · By Cinema Productions
# 1_codigo/todo_por_ti.py — v6.14: «Todo por ti»: el director. Mira y escucha el video, lee lo que se dice y elige él solo toda la edición de ESE GO.
"""
El usuario (2026-12-24): «agrega un botón en la barra lateral que diga todo por ti, que lo edite por completo con motion graphics que acompañen a los
captions; que escoja». El botón y su escena están en todo_ui.py; aquí se decide.

    activo() / poner(si)                 el interruptor (preferencia go_todo_por_ti)
    decidir(video, palabras, duracion, idioma, al_estado)  -> la decisión (dict, ver abajo). Nunca lanza: sin IA y sin tarjeta decide con reglas
    aplicar(decision, app) … terminar()  la decisión manda SOLO en ese GO: una capa por encima de las preferencias (nunca se escriben) que se quita al
                                         terminar, al cancelar y al fallar. `aplicada(decision)` es lo mismo como `with`
    ultima()                             la última decisión tomada: {'video', 'estilo', 'numero', 'motivos': [(clave de motions_opciones, frase corta)], …} o None
    retomar(app, video)                  el Corrector de un video que hizo la IA se abre (y regenera) con SU decisión; `terminar()` al salir
    proponer(video, palabras, …, n=3)    tres ediciones de verdad distintas (A la que mejor le va, B más viva o más contenida, C una apuesta) con UN solo análisis;
                                         las graba, las guarda y las enseña propuestas.py
    en_go(app, …) · opciones(op, …) · ajustar_plan(plan) · repasar(…)   los enganches del script principal y de edicion_pro_fuera

QUIÉN DECIDE: tres opiniones y unas cuentas. (1) las palabras (listas en español, inglés y portugués); (2) la IA de texto (motor_texto, modo 'director', la que
haya); (3) lo que se ve y se oye (mirada.py). Con eso sale un PERFIL —género, tono, intención, seriedad 0–1 y energía 0–1— y cada uno de los nueve estilos se
puntúa contra él (ESTILOS). La IA vota, no manda: una respuesta rara mueve la aguja, no rompe la edición. Lo que el usuario marcó a mano en ese video
(Efectos › «Posición») se enciende siempre, y lo que él mandó quitar del menú (pro_lateral_ui.QUITADAS) no vuelve. El kit de
motions tampoco tiene ya botón, pero sus piezas las elige la IA: solo salen por aquí (pro_lateral_ui.SOLO_IA, `manda`).

LA DECISIÓN: {'v', 'video', 'firma', 'cuando', 'estilo' (el pack), 'numero' ('1'…'9'), 'genero', 'tono', 'intencion', 'seriedad', 'energia', 'densidad'
(sobria | media | espectaculo), 'max_motions', 'motions' (ids de motions_catalogo), 'kit', 'pildora', 'detras', 'emojis' ('' | suave | media | fuerte),
'emoji_donde', 'gancho' (bool), 'intro', 'luz' ('#RRGGBB' | ''), 'zoom' (bool), 'ritmo' (no | suave | normal), 'motions_completo', 'sonido' (nada | suave | normal |
fuerte), 'tema' (de qué habla: TEMA_DE_GENERO), 'motions_tema' (los motions que actúan lo que se dice: motions_tema.py), 'variantes' (como pro_estilos), 'motivos', 'ia' ('gemma4' | '1.7B' | ''), 'vio' (¿miró la IA?), 'a_mano' (secciones marcadas), 'puntos' (la nota de cada
estilo), 'mirada' (op['_mirada'])}
"""
import contextlib
import copy
import sys
import threading
import time
from pathlib import Path

from i18n import tr

PREF = 'go_todo_por_ti'
ARCHIVO = Path.home() / 'DaVinciSubtitles' / 'todo_por_ti.json'
HISTORIAL = 12                           # los últimos videos: para no repetir siempre el mismo estilo cuando dos quedan casi empatados

# ------------------------------------------------------------------------------------------------------------------------------ los nueve estilos
# e = energía y s = seriedad de cada letra (0–1); gen / ton / int = para qué va bien, de más a menos; luz = False: su letra es fina o de color y se pierde en
# un video muy claro; v = solo tiene diseño vertical. `ficha` es lo que lee la IA (sin nombres del programa) y `frase`, el motivo que se enseña.
ESTILOS = {
    '1': {'pack': 'Kinetic', 'e': 0.95, 's': 0.08, 'gen': ('musica', 'xv', 'deporte', 'moda', 'viajes'), 'ton': ('energico', 'divertido'),
          'int': ('celebrar', 'vender'), 'luz': True, 'v': True, 'ficha': 'palabra enorme lima o magenta con pincel y cintas: fiestas, conciertos, eventos, jóvenes',
          'frase': 'Letras enormes de fiesta'},
    '2': {'pack': 'Referencia', 'e': 0.50, 's': 0.42, 'gen': ('educacion', 'ambiente', 'viajes', 'familia', 'salud', 'legal', 'tecnologia'), 'ton': ('calmado', 'inspirador', 'tecnico', 'serio'),
          'int': ('ensenar', 'contar', 'informar'), 'luz': True, 'v': True, 'ficha': 'línea fina y negrita blanca con una palabra grande: claro y cercano, para explicar y contar',
          'frase': 'Letra limpia, fácil de seguir'},
    '3': {'pack': 'VIRAL', 'e': 0.78, 's': 0.25, 'gen': ('tecnologia', 'marketing', 'belleza', 'moda', 'humor', 'cocina'), 'ton': ('divertido', 'energico', 'tecnico'),
          'int': ('ensenar', 'entretener', 'vender'), 'luz': True, 'v': False, 'ficha': 'pila de negritas y una palabra que se rompe, se selecciona o se arrastra: tutoriales y trucos con ritmo',
          'frase': 'Palabras que se rompen y saltan'},
    '4': {'pack': 'Tema4', 'e': 0.72, 's': 0.38, 'gen': ('negocios', 'finanzas', 'marketing', 'motivacion', 'fitness', 'construccion', 'coches', 'legal'), 'ton': ('energico', 'inspirador', 'serio'),
          'int': ('ensenar', 'motivar', 'vender'), 'luz': True, 'v': False, 'ficha': 'la idea clave gigante en lima entre dos líneas blancas: consejos de negocio, marketing, motivación',
          'frase': 'La idea clave, gigante'},
    '5': {'pack': 'Tema5', 'e': 0.88, 's': 0.22, 'gen': ('restaurante', 'coches', 'cocina', 'moda', 'deporte', 'marketing', 'construccion'), 'ton': ('energico', 'divertido', 'elegante'),
          'int': ('vender', 'celebrar', 'motivar'), 'luz': True, 'v': True, 'ficha': 'mayúsculas negras a todo el ancho mordidas por una cursiva: anuncios, ofertas, lanzamientos',
          'frase': 'Titulares de anuncio'},
    '6': {'pack': 'Tema6', 'e': 0.42, 's': 0.42, 'gen': ('inmobiliaria', 'moda', 'belleza', 'fotografia', 'viajes', 'ambiente'), 'ton': ('elegante', 'inspirador', 'calmado'),
          'int': ('vender', 'contar', 'informar'), 'luz': False, 'v': True, 'ficha': 'serif alta y fina, de revista: casas, moda, lujo, marcas elegantes',
          'frase': 'Letra de revista, elegante'},
    '7': {'pack': 'Tema7', 'e': 0.66, 's': 0.45, 'gen': ('humor', 'deporte', 'tecnologia', 'otro'), 'ton': ('divertido', 'serio', 'energico'),
          'int': ('informar', 'entretener', 'contar'), 'luz': True, 'v': False, 'ficha': 'una línea condensada de una a tres palabras, en rojo la que se dice: noticias, humor, historias rápidas',
          'frase': 'Palabra a palabra, en rojo'},
    '8': {'pack': 'Tema8', 'e': 0.28, 's': 0.52, 'gen': ('restaurante', 'salud', 'fotografia', 'inmobiliaria', 'boda'), 'ton': ('elegante', 'calmado', 'serio'),
          'int': ('contar', 'vender', 'informar'), 'luz': False, 'v': False, 'ficha': 'una línea pequeña color ámbar que aparece suave: restaurantes finos, entrevistas, lujo discreto',
          'frase': 'Una línea fina color ámbar'},
    '9': {'pack': 'Tema9', 'e': 0.15, 's': 0.75, 'gen': ('boda', 'familia', 'salud', 'motivacion'), 'ton': ('serio', 'elegante', 'calmado', 'inspirador'),
          'int': ('emocionar', 'contar', 'motivar'), 'luz': True, 'v': False, 'ficha': 'blanca y fina con la palabra importante en cursiva, entra con un fundido: testimonios, bodas, historias personales',
          'frase': 'Cursiva suave, para sentir'},
}
SOBRIOS = ('9', '2', '8')                # con algo grave de verdad, solo estos

# ------------------------------------------------------------------------------------------------------------------------------ las palabras
_LEX_GENERO = {
    'boda': 'boda bodas novia novio novios casamos casamiento casarnos casar anillos altar votos matrimonio wedding bride groom vows married casamento noiva noivo',
    'xv': 'quinceanera quinceaneros xv chambelanes vals debutante sweetsixteen',
    'fotografia': 'foto fotos fotografo fotografia sesion camara lente retrato retratos album photographer photoshoot portrait lens',
    'inmobiliaria': 'casa casas departamento departamentos apartamento habitaciones habitacion recamaras recamara dormitorios banos bano terraza hipoteca inmueble inmobiliaria '
                    'propiedad propiedades alquiler renta metros condominio residencial balcon concepto house home bedrooms bedroom bathrooms listing realtor mortgage property imovel quartos',
    'restaurante': 'restaurante menu reserva mesa mesas chef platillo platillos sucursal comensales barra especialidad restaurant dish dishes',
    'cocina': 'receta ingredientes harina huevo huevos horno sarten cucharada cucharadas aceite cebolla ajo mantequilla queso masa hornea fríe tacos pizza hamburguesa hamburguesas pollo salsa sabor '
              'crujiente recipe oven flour butter cheese burger tasty receita forno',
    'negocios': 'negocio negocios empresa empresas cliente clientes emprender emprendedor emprendedores emprendimiento ventas socio socios facturar facturacion equipo business company customers '
                'startup sales founder empresa negocio vendas',
    'finanzas': 'dinero ahorro ahorrar ahorros invertir inversion inversiones interes intereses deuda deudas credito tarjeta presupuesto sueldo salario impuestos banco money invest savings debt '
                'budget taxes dinheiro investir',
    'marketing': 'marketing marca marcas contenido reels seguidores algoritmo publicidad anuncios campana audiencia viral branding followers content ads audience seguidores conteudo',
    'fitness': 'gimnasio entrenar entrenamiento rutina musculo musculos sentadilla sentadillas proteina repeticiones series cardio abdomen grasa workout gym squat squats reps protein treino academia',
    'salud': 'salud medico medica doctor doctora paciente pacientes sintomas tratamiento dieta vitamina presion diabetes ansiedad terapia health doctor symptoms anxiety therapy saude',
    'belleza': 'piel maquillaje crema labial cabello pelo unas mascarilla skincare rimel pestanas skin makeup hair nails beauty pele cabelo maquiagem',
    'moda': 'ropa vestido vestidos outfit talla tallas coleccion prenda prendas zapatos bolso jeans clothes dress collection shoes roupa',
    'viajes': 'viaje viajes viajar playa playas hotel vuelo vuelos destino destinos isla turismo mochila travel beach flight island trip viagem praia',
    'tecnologia': 'app aplicacion aplicaciones celular telefono computadora programa software codigo inteligencia artificial pantalla boton archivo iphone android phone computer code tutorial click '
                  'celular aplicativo',
    'educacion': 'aprender aprende aprendido estudiar estudio estudia estudiantes examen clase clases profesor maestra escuela universidad facultad carrera ingenieria historia ciencia '
                 'matematicas conocimiento conocimientos taller talleres informacion investigacion tesis beca maestria wikipedia libro libros learn study students exam teacher school '
                 'university knowledge workshop degree engineering research conhecimento oficina faculdade',
    'ambiente': 'ambiental ambientales medioambiente ecologia ecologico ecologica reciclar reciclaje planeta naturaleza bosque bosques arbol arboles contaminacion clima climatico sostenible '
                'sostenibilidad biodiversidad residuos basura solar environment environmental climate recycle planet nature forest pollution sustainable reciclagem sustentavel',
    'legal': 'ley leyes abogado abogada contrato demanda juez tribunal justicia derechos divorcio herencia lawyer attorney law contract court rights advogado',
    'coches': 'auto autos coche coches carro carros vehiculo vehiculos motor llanta llantas camioneta kilometraje car cars vehicle truck engine dealership carro',
    'construccion': 'construccion construir obra cemento ladrillo remodelar remodelacion plomero pintura techo albanil construction remodel contractor roof reforma',
    'motivacion': 'suenos suena disciplina constancia rendirte rindas exito miedo esfuerzo metas logra lograr proposito mentalidad dream discipline success mindset sonhos disciplina',
    'humor': 'jaja jajaja broma chiste risa suegra gracioso ridiculo oso imaginate lol joke funny pov prank piada',
    'familia': 'hijo hija hijos mama papa madre padre bebe abuela abuelo familia hermano hermana mom dad kids baby family mae pai filho filha',
    'deporte': 'partido gol goles equipo liga jugador jugadores campeon torneo futbol entrenador match goal league player team jogo gol',
    'musica': 'musica concierto conciertos banda bandas cancion canciones festival escenario dj ritmo music concert band song stage show musica banda',
}
_LEX_INTENCION = {
    'vender': 'compra comprar oferta ofertas descuento precio precios cuesta promocion llama llamanos escribenos whatsapp enlace link bio envio gratis aprovecha disponible disponibles agenda cotiza '
              'reserva visitanos esperamos estrena enganche buy order discount sale shop available compre desconto',
    'ensenar': 'como paso pasos primero segundo tercero tip tips consejo consejos truco trucos aprende error errores clave regla reglas haz pulsa abre selecciona descarga agrega mezcla corta razones '
               'necesitas evita how step steps mistake mistakes tip passo dica dicas',
    'informar': 'segun anuncio anunciaron presidente presidenta gobierno ministerio noticia noticias autoridades reporto reportan informo millones afectados ley congreso policia ultima confirmo '
                'elecciones breaking news government announced according officials reported governo segundo',
    'contar': 'cuando tenia recuerdo entonces historia despues nunca olvide empece conoci llegamos remember then once story quando lembro depois',
    'emocionar': 'perdi gracias mama papa abrazo orgullo orgullosa extrano lagrimas llore llorar amor amo siempre prometo elegirte corazon dolor miss cried tears love thank saudade amor',
    'entretener': 'jaja jajaja broma chiste suegra imaginate resulta gracioso oso ridiculo novia pov cuando funny joke lol piada',
    'motivar': 'puedes suenos suena disciplina constancia rindas rendirte exito miedo esfuerzo levantate empieza hoy logra never give up dream discipline sonhos',
    'celebrar': 'fiesta fiestas felicidades cumpleanos brindis celebrar celebramos festejo festival concierto conciertos bailar party birthday congrats celebrate festa aniversario',
}
_DUELO = set('perdi murio murieron fallecio fallecieron fallecimiento cancer hospital funeral duelo accidente enfermedad depresion llorar llore lagrimas quimioterapia muerte viuda viudo huerfano '
             'suicidio abuso violencia victimas heridos guerra terremoto died death funeral grief depression victims killed morreu morte luto'.split())
_LUGAR_O_RED = set('calle avenida zona ciudad centro ubicados ubicado direccion instagram tiktok whatsapp facebook youtube street avenue city downtown rua cidade'.split())
INTENCION_DE_GENERO = {'boda': 'emocionar', 'xv': 'celebrar', 'fotografia': 'vender', 'inmobiliaria': 'vender', 'restaurante': 'vender', 'cocina': 'ensenar', 'negocios': 'ensenar',
                       'finanzas': 'ensenar', 'marketing': 'ensenar', 'fitness': 'motivar', 'salud': 'ensenar', 'belleza': 'ensenar', 'moda': 'vender', 'viajes': 'contar',
                       'tecnologia': 'ensenar', 'educacion': 'ensenar', 'ambiente': 'informar', 'legal': 'ensenar', 'coches': 'vender', 'construccion': 'vender', 'motivacion': 'motivar', 'humor': 'entretener', 'familia': 'contar', 'deporte': 'informar', 'musica': 'celebrar'}
# de qué habla el video, en una palabra (para motions_tema): los géneros que se ilustran con lo mismo van juntos
GENEROS_DE_MAS = ('ambiente', 'legal', 'coches', 'construccion')          # (los que motions_tema sabe dibujar y ia_texto.CATEGORIAS no nombra)
TEMA_DE_GENERO = {'restaurante': 'comida', 'cocina': 'comida', 'fotografia': 'foto', 'xv': 'fiesta', 'otro': 'general', '': 'general'}
TONO_AL_ENSENAR = {'cocina': 'divertido', 'belleza': 'divertido', 'tecnologia': 'tecnico', 'salud': 'calmado', 'fitness': 'energico', 'marketing': 'energico'}
TONO_DE = {'vender': 'energico', 'ensenar': 'serio', 'informar': 'serio', 'contar': 'calmado', 'emocionar': 'calmado', 'entretener': 'divertido', 'motivar': 'inspirador', 'celebrar': 'energico'}
SERIEDAD_DE = {'vender': 0.28, 'ensenar': 0.42, 'informar': 0.66, 'contar': 0.50, 'emocionar': 0.68, 'entretener': 0.06, 'motivar': 0.42, 'celebrar': 0.12}
ENERGIA_DE = {'vender': 0.78, 'ensenar': 0.60, 'informar': 0.55, 'contar': 0.38, 'emocionar': 0.16, 'entretener': 0.72, 'motivar': 0.70, 'celebrar': 0.88}
ELEGANTES = ('boda', 'inmobiliaria', 'fotografia', 'moda', 'belleza')              # venden y cuentan sin gritar
_GRITO = {'boda': -0.12, 'inmobiliaria': -0.26, 'fotografia': -0.22, 'salud': -0.10, 'restaurante': -0.05, 'musica': 0.08, 'deporte': 0.10, 'xv': 0.05}


def _limpia(t):
    import mirada
    return mirada._plano(t)


def _limpias(lista):
    return {k: {_limpia(w) for w in v.split()} for k, v in lista.items()}


_LEX_GENERO, _LEX_INTENCION = _limpias(_LEX_GENERO), _limpias(_LEX_INTENCION)


def _votar(ps, lexico):
    """{clave: 0–1} por las palabras distintas que coinciden (la segunda vez que sale una ya cuenta poco)."""
    cuenta = {}
    for w in ps:
        cuenta[w] = cuenta.get(w, 0) + 1
    notas = {k: sum(1.0 + 0.25 * min(3, cuenta[w] - 1) for w in palabras if w in cuenta) for k, palabras in lexico.items()}
    tope = max(3.0, max(notas.values(), default=0.0))
    return {k: n / tope for k, n in notas.items() if n}


def perfil_reglas(palabras):
    """El perfil por las palabras solas: siempre contesta algo (para el equipo sin ninguna IA)."""
    texto = [str(p.get('word') or '') for p in palabras or []]
    ps = [w for w in (_limpia(t) for t in texto) if w]
    generos, intenciones = _votar(ps, _LEX_GENERO), _votar(ps, _LEX_INTENCION)
    if any(a in ('quince', 'xv', '15') and b.startswith(('anos', 'primaveras')) for a, b in zip(ps, ps[1:])) and ('contar' not in intenciones or intenciones.get('celebrar')):
        generos['xv'] = generos.get('xv', 0.0) + 0.6
    genero = max(generos, key=generos.get) if generos else 'otro'
    if generos.get(genero, 0) < 0.3:
        genero = 'otro'
    if genero in INTENCION_DE_GENERO:                        # (lo que suele pretender ese tipo de video desempata)
        k = INTENCION_DE_GENERO[genero]
        intenciones[k] = intenciones.get(k, 0.0) + (0.6 if genero in ('boda', 'xv', 'humor') else 0.35)
    duelo = len({w for w in ps if w in _DUELO})
    if duelo >= 2:
        intenciones['emocionar' if intenciones.get('informar', 0) < 0.6 else 'informar'] = 2.0
    intencion = max(intenciones, key=intenciones.get) if intenciones else 'contar'
    gritos = sum(t.count('!') for t in texto)
    seriedad = SERIEDAD_DE[intencion] + 0.14 * min(3, duelo) - 0.03 * min(4, gritos)
    energia = ENERGIA_DE[intencion] + _GRITO.get(genero, 0.0) - 0.12 * min(3, duelo) + 0.03 * min(4, gritos)
    tono = 'elegante' if genero in ELEGANTES and intencion in ('vender', 'contar', 'emocionar', 'celebrar') and not duelo else 'serio' if duelo >= 2 else TONO_AL_ENSENAR.get(genero, TONO_DE[intencion]) if intencion == 'ensenar' else TONO_DE[intencion]
    return {'genero': genero, 'tema': TEMA_DE_GENERO.get(genero, genero), 'tono': tono, 'intencion': intencion, 'seriedad': min(1.0, max(0.0, seriedad)), 'energia': min(1.0, max(0.0, energia)), 'duelo': duelo,
            'generos': generos, 'intenciones': intenciones, 'palabras': ps}


# ------------------------------------------------------------------------------------------------------------------------------ juntar opiniones
def _ficha(mirada, palabras, duracion):
    """Lo que se ve y se oye, en unas líneas, para la IA de texto."""
    m, oido = mirada or {}, (mirada or {}).get('oido') or {}
    dur = max(1.0, float(duracion or 0) or (float(palabras[-1].get('end') or 0) if palabras else 0) or 1.0)
    lineas = [f'Dura {dur:.0f} s y se dicen {len(palabras or [])} palabras.']
    if m.get('momentos'):
        lineas.append(f"SE VE: {m.get('resumen') or m.get('tipo') or '—'}; sale una persona en el {100 * m.get('persona', 0):.0f} % de los planos; {len(m['momentos'])} planos mirados; "
                      f"luz {'clara' if m['luz'] > 0.6 else 'oscura' if m['luz'] < 0.3 else 'normal'}.")
        cosas = list(dict.fromkeys(x['ensena'] for x in m['momentos'] if x.get('ensena')))[:6]
        if cosas:
            lineas.append('SE ENSEÑA: ' + ', '.join(cosas) + '.')
    oye = [f'voz {oido["emocion"]}'] if oido.get('emocion') else []
    oye += ['hay música'] if oido.get('musica') else []
    oye += ['hay risas o aplausos'] if oido.get('risas') else []
    if oye:
        lineas.append('SE OYE: ' + ', '.join(oye) + '.')
    return '\n'.join(lineas)


def _preguntar_director(palabras, mirada, duracion, idioma, al_estado):
    try:
        import ia_texto
        texto = ' '.join(str(p.get('word') or '') for p in palabras or []).strip()
        if len(texto.split()) < 5:
            return {}, ''
        ficha = _ficha(mirada, palabras, duracion)
        datos = {'texto': texto[:5000], 'ficha': ficha, 'estilos': {k: e['ficha'] for k, e in ESTILOS.items()}, 'generos': list(dict.fromkeys(list(ia_texto.CATEGORIAS) + list(GENEROS_DE_MAS))), 'tonos': list(ia_texto.TONOS)}
        r = ia_texto.preguntar('director', datos, [texto[:5000], ficha, sorted(datos['estilos'].values())], 'director', 'Cargando la IA que dirige la edición…', al_estado, idioma=idioma,
                               decir='pensar la edición')
        return ((r or {}).get('director') or {}), ('gemma4' if 'gemma' in str((r or {}).get('modelo')).lower() else '1.7B' if r else '')
    except Exception:
        _registrar('la IA que dirige')
        return {}, ''


_EMOCION = {'triste': (0.22, -0.20), 'seria': (0.10, -0.05), 'tranquila': (0.03, -0.10), 'alegre': (-0.12, 0.08), 'emocionada': (-0.03, 0.10), 'enfadada': (0.08, 0.06)}


def perfil(palabras, mirada=None, duracion=None, idioma='es', al_estado=None, con_ia=True):
    """El PERFIL del video: las reglas, la IA de texto y lo que se ve y se oye, juntos."""
    r = perfil_reglas(palabras)
    ia, quien = _preguntar_director(palabras, mirada, duracion, idioma, al_estado) if con_ia else ({}, '')
    m, oido = mirada or {}, (mirada or {}).get('oido') or {}
    fia = 1.0 if quien == 'gemma4' else 0.6                  # (la ligera acierta el tema, pero se equivoca más de tono)
    generos = dict(r['generos'])
    if ia.get('genero') and ia['genero'] != 'otro':
        generos[ia['genero']] = generos.get(ia['genero'], 0.0) + 0.9 * fia
    if m.get('genero') and m['genero'] != 'otro':
        generos[m['genero']] = generos.get(m['genero'], 0.0) + 0.45
    if m.get('fuente') == 'ligera' and m.get('tipo') == 'comida':
        generos['restaurante'] = generos.get('restaurante', 0.0) + 0.35
    genero = max(generos, key=generos.get) if generos and max(generos.values()) >= 0.3 else 'otro'
    intenciones = dict(r['intenciones'])
    if ia.get('intencion'):
        intenciones[ia['intencion']] = intenciones.get(ia['intencion'], 0.0) + 1.0 * fia
    intencion = max(intenciones, key=intenciones.get) if intenciones else r['intencion']
    tonos = {r['tono']: 0.6}
    if ia.get('tono'):
        tonos[ia['tono']] = tonos.get(ia['tono'], 0.0) + 0.8 * fia
    if m.get('ambiente'):
        tonos[m['ambiente']] = tonos.get(m['ambiente'], 0.0) + 0.35
    if genero in ELEGANTES and intencion in ('vender', 'contar', 'emocionar', 'celebrar'):
        tonos['elegante'] = tonos.get('elegante', 0.0) + 0.45
    base_s = SERIEDAD_DE[intencion] + 0.14 * min(3, r['duelo'])
    base_e = ENERGIA_DE[intencion] + _GRITO.get(genero, 0.0) - 0.12 * min(3, r['duelo'])
    seriedad, energia = (base_s if intencion != r['intencion'] else r['seriedad']), (base_e if intencion != r['intencion'] else r['energia'])
    if ia.get('seriedad') is not None:
        seriedad = (seriedad + 1.2 * fia * ia['seriedad']) / (1.0 + 1.2 * fia)
    if ia.get('energia') is not None:
        energia = (energia + 1.0 * fia * ia['energia']) / (1.0 + 1.0 * fia)
    if r['duelo'] >= 2:                                      # (la pérdida de alguien no la rebaja nadie: ni una IA optimista ni una sonrisa)
        seriedad = max(seriedad, 0.78)
        energia = min(energia, 0.35)
    ds, de = _EMOCION.get(oido.get('emocion') or '', (0.0, 0.0))
    if oido.get('fuente') == 'gemma4':
        de += 0.25 * (float(oido.get('energia') or 0.5) - 0.5)
    if oido.get('risas') and r['duelo'] == 0:
        ds -= 0.10
    dur = max(1.0, float(duracion or 0) or 1.0)
    planos = len([1 for x in m.get('momentos') or []])
    if planos and dur / planos < 2.0:                        # montaje rápido
        de += 0.06
    return {'genero': genero, 'tema': TEMA_DE_GENERO.get(genero, genero), 'tono': max(tonos, key=tonos.get), 'tonos': tonos, 'intencion': intencion, 'seriedad': round(min(1.0, max(0.0, seriedad + ds)), 2),
            'energia': round(min(1.0, max(0.0, energia + de)), 2), 'duelo': r['duelo'], 'votos': [str(x) for x in ia.get('estilos') or []], 'fia': fia, 'ia': quien,
            'palabras': r['palabras']}


def _puesto(lista, x, pesos=(1.0, 0.85, 0.7, 0.6, 0.5, 0.45, 0.45)):
    return pesos[min(lista.index(x), len(pesos) - 1)] if x in lista else 0.0


def puntuar(p, mirada=None, horizontal=False, permitidos=None, recientes=()):
    """{número: nota} de los nueve estilos para ese perfil. `recientes`: los de los últimos videos (del más nuevo al más viejo)."""
    m = mirada or {}
    notas = {}
    total = sum(p['tonos'].values()) or 1.0
    de_que_va = 0.13 if p['intencion'] == 'informar' else 0.26          # (una noticia de negocios se viste de noticia, no de negocio)
    for n, e in ESTILOS.items():
        if permitidos is not None and n not in permitidos:
            continue
        nota = 0.30 * _puesto(e['int'], p['intencion']) + de_que_va * _puesto(e['gen'], p['genero']) + 0.18 * sum(v / total * _puesto(e['ton'], t) for t, v in p['tonos'].items())
        nota += 0.22 * (1.0 - min(1.0, 1.6 * abs(e['e'] - p['energia']))) + 0.22 * (1.0 - min(1.0, 1.6 * abs(e['s'] - p['seriedad'])))
        for k, peso in zip(p['votos'], (0.26, 0.15, 0.08)):
            nota += peso * p['fia'] if k == n else 0.0
        if m.get('momentos') and m.get('luz', 0.5) > 0.62 and not e['luz']:
            nota -= 0.14                                     # letra fina o ámbar sobre un video muy claro: no se lee
        if horizontal and e['v']:
            nota -= 0.12
        for k, castigo in zip(recientes, (0.07, 0.04, 0.02)):
            nota -= castigo if k == n else 0.0
        if p['seriedad'] >= 0.72 and n not in SOBRIOS:
            nota -= 1.0
        if p['seriedad'] <= 0.18 and e['s'] >= 0.6:
            nota -= 0.3
        notas[n] = round(nota, 3)
    return notas


# ------------------------------------------------------------------------------------------------------------------------------ qué lleva la edición
# (cada id enciende también su versión «el caption y el motion son una pieza»: edicion_pro_unisono.EQUIVALE. mixto = las cifras y el dinero, avion = los lugares,
# recorte = los iconos con pinta de emoji: fuera de lo elegante)
KIT_SOBRIO = ('kit:titulo', 'kit:lista', 'kit:mixto', 'kit:seleccion', 'kit:calendario', 'kit:concepto', 'kit:avion')
KIT_SOLO_FUERTE = ('kit:misterio', 'kit:persianas', 'kit:zoom', 'kit:rec')
CADA_MOTION_S = {'sobria': 16.0, 'media': 8.0, 'espectaculo': 4.5}
# cómo se viste cada pieza con cada estilo (estilos_pro) para que letras y motions parezcan del mismo diseñador
VESTIR = {'1': {'kit': 'neoncc', 'pildora': 'neon', 'detras': 'neon', 'emoji': '3d_estallido', 'motions_completo': 'violeta'},
          '2': {'kit': 'cristal', 'pildora': 'cristal', 'detras': 'sombra', 'emoji': 'animado', 'motions_completo': 'noche'},
          '3': {'kit': 'azul', 'pildora': 'blanca', 'detras': 'orilla', 'emoji': 'sticker', 'motions_completo': 'indigo'},
          '4': {'kit': 'tarjeta', 'pildora': 'reflejo', 'detras': 'sombra', 'emoji': '3d_salto', 'motions_completo': 'terminal'},
          '5': {'kit': 'cristal', 'pildora': 'solida', 'detras': 'sticker', 'emoji': '3d_giro', 'motions_completo': 'ambar'},
          '6': {'kit': 'editorial', 'pildora': 'etiqueta', 'detras': 'nada', 'emoji': '3d_flota', 'motions_completo': 'papel'},
          '7': {'kit': 'rojo', 'pildora': 'reflejo', 'detras': 'sombra_dura', 'emoji': 'rebote', 'motions_completo': 'mono'},
          '8': {'kit': 'oro', 'pildora': 'vidrio', 'detras': 'aura', 'emoji': '3d_flota', 'motions_completo': 'ambar'},
          '9': {'kit': 'linea', 'pildora': 'transparente', 'detras': 'nada', 'emoji': '3d_flota', 'motions_completo': 'papel'}}
LUZ_DE_ESTILO = {'1': '#FF2DCB', '4': '#D4FF3A', '7': '#E20612', '8': '#F6B856'}   # estos ya traen su color; los demás, el del video
LUZ_DE_GENERO = {'boda': '#FFD9B0', 'xv': '#FF7AC6', 'inmobiliaria': '#FFE2B8', 'restaurante': '#FF9A3D', 'cocina': '#FF9A3D', 'finanzas': '#39D98A', 'tecnologia': '#4C8DFF',
                 'fitness': '#FF5A2A', 'salud': '#7FD6FF', 'viajes': '#4CC3FF', 'musica': '#B25CFF', 'deporte': '#FF5A2A', 'belleza': '#FFB3D1', 'moda': '#FFFFFF', 'ambiente': '#6BE08A', 'educacion': '#4C8DFF', 'legal': '#9BB7FF', 'coches': '#FF5A2A', 'construccion': '#FFC24D'}


def _con_tarjeta():
    try:
        import motor_voz
        return bool(motor_voz.vram_total_gb()) or motor_voz.ES_MAC
    except Exception:
        return False


def _cabe_detras(mirada):
    """¿Se puede pasar el texto por detrás de la persona? Una sola, ni pegada a la cámara ni con la cabeza en el borde, en al menos un tercio del video."""
    import mirada as MI
    bien = total = 0.0
    for m in (mirada or {}).get('momentos') or []:
        d = m['fin'] - m['ini']
        total += d
        caras = [c for c in m.get('caras') or [] if (c[2] - c[0]) * (c[3] - c[1]) > 0.003]
        if m.get('persona') and len(caras) == 1 and m['plano'] in ('medio', 'entero', 'cerca') and 0.14 <= m['persona'][1] <= 0.5 and not m.get('texto') and (caras[0][3] - caras[0][1]) < 0.3 \
                and not MI.letrero_detras(mirada, float(m['ini']), float(m['fin'])):         # (v6.15: con un cartel detrás de su cabeza, no)
            bien += d
    return total > 0 and bien >= 0.34 * total


def _pausas_largas(palabras):
    """Segundos por minuto de silencios de más de medio segundo entre palabras."""
    ps = [p for p in palabras or [] if p.get('start') is not None]
    if len(ps) < 8:
        return 0.0
    dur = max(1.0, float(ps[-1].get('end') or ps[-1]['start']) - float(ps[0]['start']))
    return 60.0 * sum(max(0.0, float(b['start']) - float(a.get('end') or a['start']) - 0.5) for a, b in zip(ps, ps[1:])) / dur


def _claro(h, k=0.55):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return '#%02X%02X%02X' % tuple(int(c + (255 - c) * k) for c in (r, g, b))


def marcado_a_mano(video):
    """Las secciones que el usuario marcó en ESE video (Efectos › «Posición») y que siguen existiendo."""
    try:
        import posiciones_pro
        import pro_lateral_ui as LAT
        return sorted(s for s, m in posiciones_pro.leer(str(video)).items() if m.get('ts') and s not in LAT.QUITADAS + LAT.SOLO_IA)
    except Exception:
        return []


def _medidas(video):
    try:
        import edicion_pro
        w, h, dur, _fps = edicion_pro.medir(str(video))
        return w, h, dur
    except Exception:
        return None, None, None


def _permitidos():
    """Los estilos entre los que se puede elegir: los que el usuario no escondió y su licencia deja usar."""
    try:
        import ajustes_ui
        import plantillas
        ocultos = set(ajustes_ui.leer_prefs().get('packs_ocultos') or [])
        si = [n for n, e in ESTILOS.items() if e['pack'] not in ocultos and plantillas.pack_permitido(e['pack'])]
        return si or list(ESTILOS)
    except Exception:
        return list(ESTILOS)


def decidir(video, palabras, duracion=None, idioma='es', al_estado=None, con_ia=True, mirada=None, destino=None):
    """La decisión para ese video (ver la cabecera). En el hilo de GO; nunca lanza. `mirada`: la que ya se tenga (si no, mira). `destino`: 'resolve' |
    'premiere' | 'mp4' (las pausas solo se quitan en Resolve)."""
    return proponer(video, palabras, duracion, idioma, al_estado, 1, con_ia, mirada, destino)[0]


def _letreros(video):
    """Las cajas de lo que la imagen ya trae escrito (un cartel, un rótulo, sus subtítulos). GO lo mira igual para sus motions: aquí queda en la caché."""
    try:
        import textos_imagen
        t = textos_imagen.del_video(str(video)) or {}
        return [[round(float(x), 4) for x in c] for c in [*(t.get('fijos') or []), *(t.get('escena') or []), *([t['captions']] if t.get('captions') else [])]]
    except Exception:
        _registrar('buscar carteles en la imagen')
        return []


def _analizar(video, palabras, duracion, idioma, al_estado, con_ia, mirada, destino):
    """Lo caro, una sola vez para todas las propuestas: (duración, perfil, mirada, ¿apaisado?)."""
    w, h, dur = _medidas(video)
    if not w and destino in (None, 'resolve'):                                  # (el audio del timeline abierto: su forma es la del timeline)
        try:
            import resolve_bridge
            tl = resolve_bridge.video_detectado() or {}
            w, h = int(tl.get('ancho') or 0), int(tl.get('alto') or 0)
        except Exception:
            pass
    dur = float(duracion or dur or (palabras[-1].get('end') if palabras else 0) or 0.0)
    if mirada is None:
        import mirada as MI
        if al_estado:
            al_estado('Mirando y escuchando tu video…')
        mirada = MI.mirar(video, palabras, dur, idioma, al_estado, con_ia=con_ia)
        escrito = _letreros(video)
        if escrito:
            mirada = dict(mirada or {}, letreros=escrito)
    if al_estado:
        al_estado('Eligiendo la edición de tu video…')
    return dur, perfil(palabras, mirada, dur, idioma, al_estado, con_ia), mirada, bool(w and h and w > 1.2 * h)


# ------------------------------------------------------------------------------------------------------------------------------ las propuestas
LETRAS = 'ABCDEFGHI'                      # («otras tres» son D, E y F: en la carpeta no se mezclan con las primeras)
NOMBRES = {'1': 'Fiesta', '2': 'Limpia', '3': 'Traviesa', '4': 'Potente', '5': 'Anuncio', '6': 'De revista', '7': 'Titular', '8': 'De cine', '9': 'Íntima'}
FAMILIA = {'1': 'fiesta', '2': 'limpia', '3': 'pila', '4': 'negrita', '5': 'negrita', '6': 'serif', '7': 'linea', '8': 'ambar', '9': 'serif'}      # (dos de la misma familia se parecen)
ESCALA = ('sobria', 'media', 'espectaculo')
# el montaje es lo que más las separa: 'objetos' = lo que se dice, dibujado al lado de quien habla (motions_tema) · 'todo' = eso, más seguido, y además emojis y la palabra
# grande detrás de la persona · 'pieza' = el caption y su motion son una sola cosa (edicion_pro_unisono y el kit) · 'cine' = sin dibujos: la palabra grande pasa por detrás
# de la persona · 'limpio' = la letra, la luz y poco más (o 'cine' sin poder recortarla)
MONTAJES = ('objetos', 'todo', 'pieza', 'cine', 'limpio')
CON_PALABRA_GRANDE = ('1', '2', '3', '4', '5', '6')          # las que pueden ir detrás: una línea fina (7, 8) se perdería, y el motor la sube encima de la cabeza
PIEZA_CADA_S = 7.0                       # con menos momentos que esto para «pieza» (cifras, listas, fechas…), quedaría vacía: va 'todo'
FRASE_RUMBO = {'viva': 'Con más ritmo', 'contenida': 'Más tranquila', 'apuesta': 'Una apuesta distinta', 'igual': 'Igual de sobria, con otra letra'}


def _da_para_pieza(palabras, idioma, dur):
    """¿Se dicen bastantes cosas que edicion_pro_unisono sepa convertir en una sola pieza?"""
    try:
        import edicion_pro_unisono
        return len(edicion_pro_unisono.momentos(palabras, idioma) or []) >= max(2.0, dur / PIEZA_CADA_S)
    except Exception:
        return False


def _rumbos(p, base, puede_detras, da_pieza):
    """[(rumbo, cambios)] de B y C según lo que ya da A. Donde duele, las tres sobrias: cambian la letra, la luz y el sonido, no la fuerza."""
    if base['seriedad'] >= 0.72 and base['intencion'] != 'informar' or base['densidad'] == 'sobria' and base['intencion'] == 'emocionar':
        return [('contenida', {'densidad': 'sobria', 'detras': False, 'sonido': 'suave', 'zoom_intro': 'suave', 'igual': True}),
                ('apuesta', {'densidad': 'sobria', 'detras': False, 'sonido': base['sonido'], 'zoom_intro': 'suave', 'igual': True})]
    k = ESCALA.index(base['densidad'])
    viva = k == 0 or (k == 1 and p['energia'] < 0.72 and p['seriedad'] < 0.62)                    # (lo que falta: a una media tranquila, ritmo; a una fuerte, aire)
    letra = ESTILOS[base['numero']]['e']
    b = ('viva', {'densidad': ESCALA[min(2, k + 1)], 'e': 0.24, 's': -0.16, 'letras': (0.6, 1.0), 'montaje': 'pieza' if da_pieza else 'todo'}) if viva else \
        ('contenida', {'densidad': ESCALA[max(0, k - 1)], 'e': -0.30, 's': 0.14, 'letras': (0.0, max(0.5, letra - 0.05)), 'montaje': 'cine'})
    grande = {'solo': CON_PALABRA_GRANDE} if puede_detras else {}
    if not viva:
        b[1].update(grande)
    # C: el otro lado de A y el montaje que falta (A dibuja objetos al lado de quien habla: MONTAJES)
    c = {'densidad': ESCALA[max(0, k - 1)] if viva else ESCALA[k], 'e': -0.24 if viva else 0.0, 's': 0.10 if viva else -0.10, 'montaje': 'cine' if viva else 'pieza' if da_pieza else 'todo', 'emojis': '' if viva else None,
         'letras': (0.0, 0.7) if viva else (0.0, 1.0)}                          # ('letras': entre qué energía de letra se busca su estilo: una cursiva suave no es «con más ritmo»)
    if viva:
        c.update(grande)
    return [b, ('apuesta', c)]


def _lo_que_dibuja(d, palabras, idioma, dur):
    """Los objetos que esa propuesta va a dibujar: la siguiente que dibuje busca otros (`evita`), que con los mismos dibujos en los mismos segundos parecían la misma con otra letra."""
    if not d['motions_tema']:
        return []
    try:
        import motions_tema
        return sorted({p['valores']['objeto'] for p in motions_tema.planear(palabras, idioma, None, d['mirada'], dur, d['densidad'], d['tema'], direccion(d)) or [] if p['valores'].get('objeto')})
    except Exception:
        _registrar('lo que dibuja la primera propuesta')
        return []


def proponer(video, palabras, duracion=None, idioma='es', al_estado=None, n=3, con_ia=True, mirada=None, destino=None, vistas=(), vuelta=0):
    """Hasta tres decisiones completas (el formato de `decidir`), con un solo análisis. Cada una lleva además 'letra' (A, B, C; la tanda siguiente, D, E, F), 'nombre' (una o dos palabras), 'rumbo'
    ('' | 'viva' | 'contenida' | 'apuesta'), 'montaje' (MONTAJES) y 'planos' (None hasta que montaje_pro arme los planos solo: ahí irá su plan {'fin', 'tramos', 'planos'}).
    Nunca dos con el mismo estilo. `vistas`: estilos ya enseñados («otras tres»); `vuelta`: qué tanda es. En el hilo de GO; nunca lanza."""
    t0 = time.time()
    try:
        dur, p, mirada, horizontal = _analizar(video, palabras, duracion, idioma, al_estado, con_ia, mirada, destino)
    except Exception:
        _registrar('decidir')
        dur, p, mirada, horizontal = float(duracion or 0.0), dict(perfil_reglas(palabras or []), votos=[], fia=0.0, ia='', tonos={'calmado': 1.0}), mirada or {}, False
    cache = {}

    def una(p_, cambios, fuera):
        d = _decision(video, palabras or [], dur, p_, mirada, horizontal, destino, t0, idioma, cambios, fuera, cache)
        d.update(variacion=int(vuelta), planos=None)
        return d
    fuera = {str(x) for x in vistas}
    if len(set(_permitidos()) - fuera) < max(1, n):                              # (ya se han visto casi todos: se vuelve a empezar, con otra variación de los motions)
        fuera = set()
    a = una(p, {}, fuera)
    letras = LETRAS[3 * (int(vuelta) % 3):][:3]
    a.update(letra=letras[0], nombre=tr(NOMBRES[a['numero']]), rumbo='')
    salen = [a]
    if n > 1:
        suyos = _lo_que_dibuja(a, palabras or [], idioma, dur)
        for letra, (rumbo, cambios) in zip(letras[1:n], _rumbos(p, a, _cabe_detras(mirada) and _con_tarjeta(), _da_para_pieza(palabras or [], idioma, dur))):
            try:
                usados = {d['numero'] for d in salen}
                todos, (menos, mas) = set(_permitidos()), cambios.get('letras') or (0.0, 1.0)
                sobran = fuera | usados
                for otros in ({k for k in ESTILOS if FAMILIA[k] in {FAMILIA[u] for u in usados}}, {k for k in ESTILOS if k not in cambios.get('solo', ESTILOS)}, {k for k in ESTILOS if not menos <= ESTILOS[k]['e'] <= mas}):
                    sobran = sobran | otros if todos - sobran - otros else sobran
                q = p if cambios.get('igual') else dict(p, energia=round(min(1.0, max(0.0, p['energia'] + cambios.get('e', 0.0))), 3),
                                                        seriedad=round(min(0.71, max(0.0, p['seriedad'] + cambios.get('s', 0.0))), 3))
                d = una(q, cambios, sobran)
                if d['numero'] in usados:                                        # (el usuario escondió casi todos los estilos: mejor dos distintas que tres iguales)
                    continue
                d.update(letra=letra, nombre=tr(NOMBRES[d['numero']]), rumbo=rumbo, variacion=int(vuelta) + 3 * len(salen))      # (ni los mismos gráficos de catálogo)
                if d['motions_tema'] and suyos:
                    d['evita'] = suyos
                d['motivos'].insert(0, ('rumbo_' + rumbo, tr(FRASE_RUMBO['igual' if cambios.get('igual') and rumbo == 'contenida' else rumbo])))
                salen.append(d)
            except Exception:
                _registrar(f'la propuesta {letra}')
    for d in salen:
        d['segundos'] = round(time.time() - t0, 1)
    return salen


PESO_LECTURA = 0.30                      # cuánto baja un estilo que en ESE video costaría leer (lectura.nota: 0 = se lee solo, 1 = todo pide la sombra más fuerte)
TOPE_LECTURA_S = 14.0                    # (entre las tres propuestas: lo que gasta una no lo tiene la siguiente)


def _probar_lectura(notas, video, palabras, dur, idioma, permitidos=3, cache=None):
    """Los estilos que van ganando, dibujados sobre fotogramas de ese video: el blanco fino sobre una pared blanca pierde aunque el tema le vaya. Cambia `notas` y
    devuelve {número: (coste, contraste mínimo)}."""
    import lectura
    w, h, _d = _medidas(video)
    if not (w and h and len(palabras or []) >= 4):
        return {}
    cache = {} if cache is None else cache                                      # (las tres propuestas comparten los fotogramas y lo ya dibujado)
    t0, fotos, sale = time.time(), cache.setdefault('fotos', {}), {}
    hechos = cache.setdefault('leido', {})
    mejores = sorted(notas, key=lambda n: -notas[n])
    for n in [n for n in mejores if notas[n] > notas[mejores[0]] - PESO_LECTURA][:permitidos]:
        if n in hechos:
            sale[n] = hechos[n]
            continue
        if cache.get('gastado', 0.0) + time.time() - t0 > TOPE_LECTURA_S:
            break
        try:
            sale[n] = hechos[n] = lectura.nota(str(video), palabras, ESTILOS[n]['pack'], dur, idioma, fotos, ancho=w, alto=h)
        except Exception:
            _registrar(f'probar cómo se lee el estilo {n}')
    cache['gastado'] = cache.get('gastado', 0.0) + time.time() - t0
    for n, (coste, _peor) in sale.items():
        notas[n] = round(notas[n] - PESO_LECTURA * coste, 3)
    return sale


def _decision(video, palabras, dur, p, mirada, horizontal, destino, t0, idioma='es', cambios=None, fuera=(), cache=None):
    """La decisión para el perfil `p`. `cambios`: lo que esa propuesta fuerza ('densidad', 'detras', 'emojis', 'sonido', 'zoom_intro'); `fuera`: estilos que no."""
    import mirada as MI
    cambios = cambios or {}
    firma = MI._firma(video) or str(video)
    guardado = _leer_archivo()
    recientes = [x.get('numero') for x in guardado.get('historial') or [] if x.get('firma') != firma][:3]
    notas = puntuar(p, mirada, horizontal, _permitidos(), recientes)
    notas = {n: x for n, x in notas.items() if n not in fuera} or notas
    leido = _probar_lectura(notas, video, palabras, dur, idioma, 2 if fuera else 3, cache) if (mirada or {}).get('momentos') and MI._con_imagen(video) else {}
    numero = max(notas, key=lambda n: (notas[n], -int(n)))
    s, e, gen, inten = p['seriedad'], p['energia'], p['genero'], p['intencion']
    ps = set(p['palabras'])
    a_mano = marcado_a_mano(video)
    triste = s >= 0.72 and inten != 'informar' and (gen != 'boda' or p.get('duelo', 0) > 0)       # (unos votos son serios, no una pena)
    densidad = 'sobria' if (s >= 0.66 and inten != 'informar') or s >= 0.8 or e < 0.34 else 'espectaculo' if e >= 0.72 and s < 0.5 else 'media'
    tristes_o_boda = triste or (inten == 'emocionar' and s > 0.55)
    if cambios.get('densidad') and not triste:
        densidad = cambios['densidad']
    # los motions del kit: ninguno donde lo que se cuenta es una pena; pocos y sobrios en lo elegante; todos en un anuncio
    import pro_lateral_ui as LAT
    todos = [i for i in LAT.ids_de('kit')]
    kit = [] if triste else [i for i in todos if i in KIT_SOBRIO] if densidad == 'sobria' or p['tono'] == 'elegante' else [i for i in todos if densidad == 'espectaculo' or i not in KIT_SOLO_FUERTE]
    con_dato = any(MI.dato(w) for w in ps)
    if kit and tristes_o_boda and not con_dato:
        kit = []
    pildora = not triste and densidad != 'sobria' and (con_dato or bool(ps & _LUGAR_O_RED)) or (gen in ('inmobiliaria', 'restaurante') and con_dato and not triste)
    detras = not tristes_o_boda and e >= 0.36 and _cabe_detras(mirada) and _con_tarjeta()
    montaje = cambios.get('montaje') or ('objetos' if kit else 'cine' if detras else 'limpio')
    if cambios.get('detras') is not None:
        detras = bool(cambios['detras']) and not tristes_o_boda and _cabe_detras(mirada) and _con_tarjeta()
    if montaje == 'cine' and cambios:
        detras = not tristes_o_boda and _cabe_detras(mirada) and _con_tarjeta()
        montaje, kit, pildora = ('cine', [], False) if detras else ('limpio', [i for i in kit if i in KIT_SOBRIO], pildora)
    elif montaje == 'pieza':
        detras = False
    elif montaje == 'todo':
        detras = not tristes_o_boda and _cabe_detras(mirada) and _con_tarjeta()
    emojis = '' if s >= 0.45 or p['tono'] in ('elegante', 'serio') or gen in ELEGANTES else 'fuerte' if inten == 'entretener' and e > 0.6 else 'media' if p['tono'] == 'divertido' or inten == 'celebrar' \
        else 'suave' if gen in ('cocina', 'restaurante', 'familia', 'viajes', 'xv') or inten == 'entretener' else ''
    if cambios.get('emojis') is not None:
        emojis = cambios['emojis']
    if montaje == 'todo':
        emojis = emojis or ('suave' if s < 0.5 and gen not in ELEGANTES and p['tono'] != 'elegante' else '')
    gancho = not tristes_o_boda and s < 0.72
    intro = 'atardecer' if gen in ELEGANTES or p['tono'] == 'elegante' else 'rosa' if inten == 'celebrar' else 'fuego' if e >= 0.85 else 'hielo' if gen in ('tecnologia', 'salud') else 'violeta' \
        if inten == 'entretener' else 'neon' if inten == 'vender' else 'blanco'
    zoom_intro = 'suave' if p['tono'] in ('elegante', 'calmado') or densidad == 'sobria' else 'rebote' if inten == 'entretener' else 'latigo' if e >= 0.8 else 'golpe'
    zoom_intro = cambios.get('zoom_intro') or zoom_intro
    luz = LUZ_DE_ESTILO.get(numero) or (mirada or {}).get('acento') or LUZ_DE_GENERO.get(gen, '#FFFFFF')
    musica = bool(((mirada or {}).get('oido') or {}).get('musica'))
    ritmo = 'no'
    if inten in ('ensenar', 'vender', 'informar', 'motivar', 'entretener') and s < 0.6 and not musica and _pausas_largas(palabras) >= 3.0:
        ritmo = 'normal' if e >= 0.7 else 'suave'
    sin_imagen = destino == 'mp4' and bool(MI._firma(video)) and not MI._con_imagen(video)       # (un audio suelto. El .wav del timeline abierto no: allí sí hay imagen)
    completo = (sin_imagen or ((mirada or {}).get('persona', 1.0) < 0.1 and (mirada or {}).get('tipo') in ('otro', 'pantalla'))) and inten in ('ensenar', 'informar', 'motivar') and s < 0.72
    sonido = 'nada' if triste else 'suave' if densidad == 'sobria' or tristes_o_boda else 'fuerte' if densidad == 'espectaculo' and e >= 0.8 else 'normal'
    sonido = cambios.get('sonido') or sonido
    # lo que marcó a mano en este video, encendido aunque el director no lo hubiera puesto
    detras, pildora, completo = detras or 'detras' in a_mano, pildora or 'pildora' in a_mano, completo or 'motions_completo' in a_mano
    emojis = emojis or ('suave' if 'emoji' in a_mano else '')
    if 'kit' in a_mano and not kit:
        kit = [i for i in todos if i in KIT_SOBRIO]
    gancho = gancho or 'gancho' in a_mano
    variantes = {k: {'v': v, 'c': {}} for k, v in VESTIR[numero].items()}
    variantes['gancho'] = {'v': intro, 'c': {'acento': luz, 'acento2': _claro(luz)}, 'z': zoom_intro}
    d = {'v': 1, 'video': str(video), 'firma': firma, 'cuando': time.time(), 'estilo': ESTILOS[numero]['pack'], 'numero': numero, 'genero': gen, 'tema': p['tema'], 'tono': p['tono'], 'intencion': inten,
         'seriedad': s, 'energia': e, 'densidad': densidad, 'max_motions': max(1, int(round(dur / CADA_MOTION_S[densidad]))) if kit else 0, 'motions': kit + (['acompanante'] if pildora else []),
         'kit': bool(kit), 'montaje': montaje, 'motions_tema': bool(kit) and montaje in ('objetos', 'todo'), 'pildora': bool(pildora), 'detras': bool(detras), 'emojis': emojis, 'emoji_donde': 'cabeza' if emojis == 'fuerte' and _hay_lado(mirada) else 'auto', 'gancho': bool(gancho),
         'intro': intro, 'luz': luz if gancho else '', 'zoom': bool(gancho) or 'kit:zoom' in kit, 'ritmo': ritmo, 'motions_completo': bool(completo), 'sonido': sonido, 'variantes': variantes,
         'ia': p['ia'], 'vio': (mirada or {}).get('fuente') == 'gemma4', 'a_mano': a_mano, 'puntos': notas, 'leido': leido, 'mirada': mirada or {}, 'segundos': 0.0}
    d['motivos'] = motivos(d, destino)
    d['segundos'] = round(time.time() - t0, 1)
    return d


def _hay_lado(mirada):
    ms = [m for m in (mirada or {}).get('momentos') or [] if m.get('caras')]
    return bool(ms) and sum(1 for m in ms if max(m['huecos'].get('izquierda', 0), m['huecos'].get('derecha', 0)) >= 0.5) >= 0.6 * len(ms)


# ------------------------------------------------------------------------------------------------------------------------------ contarlo
def _ya_subtitulado(mirada):
    import mirada as MI
    return MI.trae_subtitulos(mirada)


def motivos(d, destino=None):
    """[(clave de motions_opciones, frase de 3 a 6 palabras)], lo más importante primero: lo que se enseña debajo del botón."""
    out = [('estilo', tr(ESTILOS[d['numero']]['frase']))]
    if _ya_subtitulado(d.get('mirada')):                                       # (dos textos iguales sobran: se dice, y decide el usuario)
        out.append(('color_texto', tr('Tu video ya trae subtítulos')))
    out.append(('anim_' + d['densidad'], tr({'sobria': 'Pocos adornos: manda lo que cuentas', 'media': 'Motions solo donde ayudan', 'espectaculo': 'Mucho movimiento, como un anuncio'}[d['densidad']])))
    if d['gancho']:
        out.append(('gancho', tr('Un golpe de luz al empezar')))
    if d['detras']:
        out.append(('detras', tr('El texto pasa detrás de ti')))
    if d['motions_completo']:
        out.append(('motions_completo', tr('Todo dibujado, de principio a fin')))
    elif d['kit']:
        out.append(('kit', tr({'pieza': 'La letra y el dibujo, una sola pieza', 'limpio': 'Casi sin dibujos'}.get(d.get('montaje'), 'Dibujo lo que dices'))))
    if d['pildora']:
        out.append(('pildora', tr('Tus datos, en una píldora')))
    if d['emojis']:
        out.append(('emojis', tr('Emojis que siguen la broma') if d['intencion'] == 'entretener' else tr('Emojis con lo que dices')))
    if d['ritmo'] != 'no' and destino in (None, 'resolve'):
        out.append(('ritmo', tr('Fuera las pausas largas')))
    out.append(('sin_sonido', tr('Sin efectos: que se oiga tu voz')) if d['sonido'] == 'nada' else
               ('sonido', tr({'suave': 'Sonidos suaves, casi sin notarse', 'normal': 'Sonidos justos, bajo tu voz', 'fuerte': 'Sonidos con fuerza'}[d['sonido']])))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ el interruptor y lo último
def activo():
    try:
        import ajustes_ui
        return ajustes_ui.leer_prefs().get(PREF) is True
    except Exception:
        return False


def poner(si):
    import ajustes_ui
    ajustes_ui.guardar_prefs({PREF: bool(si)})


def _leer_archivo():
    try:
        import archivos_seguros
        d = archivos_seguros.leer_json(ARCHIVO, None)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def ultima():
    """La última decisión tomada (sin su mirada) o None. 'motivos' = [(clave, frase)], ya en el idioma en que se tomó."""
    d = _leer_archivo().get('ultima')
    if not isinstance(d, dict) or not d.get('estilo'):
        return None
    return dict(d, motivos=[tuple(m) for m in d.get('motivos') or [] if isinstance(m, (list, tuple)) and len(m) == 2])


def recordar(d):
    """Guarda la decisión como la última y apunta su estilo en el historial."""
    try:
        import archivos_seguros
        guardado = _leer_archivo()
        antes = [x for x in guardado.get('historial') or [] if isinstance(x, dict) and x.get('firma') != d['firma']]
        historial = ([{'firma': d['firma'], 'numero': d['numero'], 'cuando': d['cuando']}] + antes)[:HISTORIAL]
        videos = dict(guardado.get('videos') or {}, **{d['firma']: {k: v for k, v in d.items() if k != 'mirada'}})
        archivos_seguros.escribir_json(ARCHIVO, {'ultima': {k: v for k, v in d.items() if k not in ('mirada', 'variantes')}, 'historial': historial,
                                                 'videos': {x['firma']: videos[x['firma']] for x in historial if x['firma'] in videos}})
    except Exception:
        _registrar('guardar la decisión')


# ------------------------------------------------------------------------------------------------------------------------------ la capa de ESE GO
_CAPA = {'cambios': None, 'pack': '', 'leer': None, 'guardar': None, 'app': None, 'antes': None, 'decision': None, 'ventana': False}
_CERROJO = threading.RLock()
_VER = threading.local()


def preferencias(d):
    """Lo que la decisión pone por encima de las preferencias durante ese GO."""
    detras = bool(d['detras'])
    neon = [c for c, si in (('kit', d['kit']), ('pildora', d['pildora']), ('detras', detras), ('emoji', bool(d['emojis'])), ('motions_completo', d['motions_completo'])) if si]
    import edicion_pro_planificador as PL
    return {'go_pack': d['estilo'], 'plantilla': d['estilo'], 'go_edicion_pro': True, 'pro_voz_limpia': _voz_limpia(),
            'pro_genero': PL.GENERO_DE_CATEGORIA.get(d['genero'], 'general'), 'pro_densidad': d['densidad'],
            'pro_variacion': int(d.get('variacion') or 0), 'pro_mascara': 'auto' if detras else 'no', 'pro_neon_extras': neon, 'pro_motions_modo': 'elegidos', 'pro_motions': list(d['motions']) or ['-'], 'pro_internet': False,
            'pro_motions_tema': d['motions_tema'], 'pro_motions_completo': d['motions_completo'], 'pro_gancho_intro': d['gancho'], 'pro_emojis': bool(d['emojis']), 'pro_emoji_intensidad': d['emojis'] or 'suave',
            'pro_emoji_donde': d['emoji_donde'], 'pro_sonidos': d['sonido'] != 'nada', 'pro_sonidos_nivel': d['sonido'] if d['sonido'] != 'nada' else 'suave', 'pro_estilos': d['variantes'],
            'fx_pausas': d['ritmo'], 'go_efectos_visuales': True, 'go_emojis': True, **({'go_sfx': False} if d['sonido'] == 'nada' else {})}


def _la_ve():
    """La capa la ven los hilos de GO, no la interfaz: con el panel de Proyecto abierto, los interruptores del usuario siguen siendo los suyos. En el Corrector de
    un video de la IA (`retomar`), la ve también la ventana: enseña lo que se va a regenerar."""
    return _CAPA['ventana'] or getattr(_VER, 'si', False) or threading.current_thread() is not threading.main_thread()


def manda():
    """¿Las opciones que lee este hilo son las de la IA?"""
    return _CAPA['cambios'] is not None and _la_ve()


def _leer_con_capa():
    p = _CAPA['leer']()
    cambios = _CAPA['cambios']
    if cambios is None or not _la_ve():
        return p
    con = p.get('go_edicion_pro_estilos')
    p.update(copy.deepcopy(cambios))
    p['go_edicion_pro_estilos'] = sorted({str(x) for x in con or []} | {_CAPA['pack']})
    return p


def _guardar_con_capa(cambios):
    """Mientras dura la capa nada de ella llega al disco: un hilo de GO que guarde algo no se lleva lo prestado, ni la ventana el estilo de este GO."""
    capa = _CAPA['cambios']
    if capa is not None:
        if _CAPA['ventana'] and threading.current_thread() is threading.main_thread():
            _tocado_en_el_corrector(dict(cambios))
        if _la_ve():
            cambios = {k: v for k, v in dict(cambios).items() if k not in capa and k != 'go_edicion_pro_estilos'}
        if not cambios:
            return True
    return _CAPA['guardar'](cambios)


def _tocado_en_el_corrector(cambios):
    """Lo que el usuario cambia a mano mientras retoca ese video vale para ESE video: se apunta en su decisión y no llega a las preferencias."""
    suyos = {k: v for k, v in cambios.items() if k in _CAPA['cambios']}
    if suyos:
        if suyos.get('go_pack'):
            _CAPA['pack'] = suyos['plantilla'] = suyos['go_pack']
        _CAPA['cambios'].update(copy.deepcopy(suyos))
        _CAPA['decision'].setdefault('toques', {}).update(copy.deepcopy(suyos))
        recordar(_CAPA['decision'])


def retomar(app, video):
    """El Corrector (y «Generar» desde él) de un video que montó la IA: con su decisión, no con las opciones del usuario. True si había una y el botón sigue puesto.
    Se quita con terminar(): al cancelar el Corrector o al acabar de generar."""
    try:
        import mirada
        d = (_leer_archivo().get('videos') or {}).get(mirada._firma(video) or '') if activo() else None
        if not isinstance(d, dict) or not d.get('estilo'):
            return False
        aplicar(copy.deepcopy(d), app)
        _CAPA['ventana'] = True
        return True
    except Exception:
        terminar()
        _registrar('retomar la decisión en el Corrector')
        return False


def aplicar(d, app=None):
    """Pone la decisión por encima de las preferencias hasta terminar(). `app`: la ventana (su estilo elegido se guarda y se le devuelve)."""
    import ajustes_ui
    with _CERROJO:
        terminar()
        cambios = dict(preferencias(d), **(d.get('toques') or {}))
        pack = str(cambios.get('go_pack') or d['estilo'])
        _CAPA.update(leer=ajustes_ui.leer_prefs, guardar=ajustes_ui.guardar_prefs, pack=pack, decision=d, cambios=cambios, ventana=False)
        ajustes_ui.leer_prefs, ajustes_ui.guardar_prefs = _leer_con_capa, _guardar_con_capa
        if app is not None:
            _CAPA.update(app=app, antes={k: getattr(app, k, None) for k in ('plantilla_sel', '_go_pack_forzado')})
            app._go_pack_forzado = app.plantilla_sel = pack


def terminar(app=None):
    """Quita la capa y devuelve lo del usuario. Se puede llamar siempre (GO terminó, falló, se canceló, otro empieza): sin capa no hace nada."""
    with _CERROJO:
        if _CAPA['cambios'] is None:
            return False
        import ajustes_ui
        import ia_texto
        ia_texto.retener(False)
        if ajustes_ui.leer_prefs is _leer_con_capa:
            ajustes_ui.leer_prefs = _CAPA['leer']
        if ajustes_ui.guardar_prefs is _guardar_con_capa:
            ajustes_ui.guardar_prefs = _CAPA['guardar']
        duena, antes = _CAPA['app'], _CAPA['antes']
        if duena is not None:
            for k, v in (antes or {}).items():
                if getattr(duena, k, None) == _CAPA['pack']:         # (si el usuario eligió otro estilo mientras tanto, manda el suyo)
                    setattr(duena, k, v)
        _CAPA.update(cambios=None, pack='', leer=None, guardar=None, app=None, antes=None, decision=None, ventana=False)
        return True


@contextlib.contextmanager
def aplicada(d, app=None):
    aplicar(d, app)
    antes, _VER.si = getattr(_VER, 'si', False), True
    try:
        yield d
    finally:
        _VER.si = antes
        terminar()


def en_marcha():
    """La decisión del GO en curso, o None."""
    return _CAPA['decision']


def plantilla_del_usuario(actual):
    """El estilo elegido por el usuario, aunque un GO tenga puesto el suyo (para guardar las preferencias a mitad de GO)."""
    return (_CAPA['antes'] or {}).get('plantilla_sel') or actual if _CAPA['cambios'] is not None and actual == _CAPA['pack'] else actual


# ------------------------------------------------------------------------------------------------------------------------------ los enganches de GO
def adelantar(video):
    """GO acaba de arrancar: con «Todo por ti» puesto, el video se lee y se mide mientras la voz se transcribe. Vuelve al momento."""
    try:
        if 'propuestas' in sys.modules:
            sys.modules['propuestas'].ceder()                    # (lo que se esté grabando en segundo plano deja el equipo a GO; fin_de_go lo despierta)
        if activo():
            import mirada
            import voz_limpia
            mirada.adelantar(video)
            voz_limpia.adelantar(video, 'auto')
    except Exception:
        _registrar('mirar por adelantado')


def _voz_limpia():
    """v6.14: la voz sin ruido, solo si lo hay de verdad (voz_limpia); si el usuario ya eligió «siempre» o «nunca», lo suyo."""
    try:
        import ajustes_ui
        return ajustes_ui.leer_prefs().get('pro_voz_limpia') or 'auto'
    except Exception:
        return 'auto'


def _destino(app):
    if not getattr(app, '_go_sin_resolve', False):
        return 'resolve'
    return 'premiere' if getattr(app, '_go_motivo', None) == 'premiere' else 'mp4'


def en_go(app, video, palabras, idioma='auto', cortes_fx=None, con_sfx=True):
    """Lo llama el hilo de GO con las palabras recién transcritas (antes de quitar pausas y de elegir nada): decide y deja la decisión puesta para lo que queda
    de ese GO. Devuelve si este GO lleva los sonidos de los captions. Sin el botón puesto no hace nada."""
    if not activo():
        return con_sfx
    try:
        import ia_texto
        import mirada as MI
        if idioma in (None, '', 'auto'):
            try:
                import subtitle_transcriber as st
                idioma = st.idioma_detectado(palabras) or 'es'
            except Exception:
                idioma = 'es'

        def decir(t):
            app.msg_queue.put(('status', tr(t)))
        ia_texto.precarga_en_este_go(True)
        import propuestas                                    # (tres ediciones: esta es la elegida, o la A; las otras dos se graban aparte al acabar este GO)
        d = propuestas.para_go(app, str(video), palabras, idioma, decir, _destino(app)) or decidir(str(video), palabras, None, idioma, decir, destino=_destino(app))
        app._punto_control_go()                              # (si se canceló mientras miraba, aquí se para: nada queda puesto)
        aplicar(d, app)
        recordar(d)
        if cortes_fx is not None and cortes_fx.hilo is None and not cortes_fx.resultado:      # (GO no los buscó: la PRO del usuario podía estar apagada)
            cortes_fx.resultado = (MI.adelantar(video) or {}).get('cortes') or []
        if d['vio'] and _destino(app) != 'resolve':
            ia_texto.retener(True)                           # (para el repaso; terminar() la suelta)
        else:
            ia_texto.devolver()
        _contar(d)
        if d['sonido'] == 'nada':
            app._sfx_ninguno = True                          # (los que dejó un GO anterior en ese timeline también se quitan)
            return False
        return con_sfx
    except SystemExit:
        raise
    except Exception:
        terminar()
        _registrar('GO')
        return con_sfx


def fin_de_go(app, ok=True, cancelado=False):
    """Un GO acabó, falló o se canceló: fuera la capa, y las propuestas que falten, a grabarse."""
    terminar()
    if 'propuestas' in sys.modules:                              # (aunque este GO no llegara a elegir: la cola estaba callada por él)
        try:
            sys.modules['propuestas'].al_acabar_go(app, ok, cancelado, getattr(app, '_go_mp4', '') or '')
        except Exception:
            _registrar('seguir con las otras propuestas')
    app._go_mp4 = ''


def _contar(d):
    try:
        import plantillas
        import registro
        quien = {'gemma4': 'la IA que ve', '1.7B': 'la IA ligera'}.get(d['ia'], 'reglas')
        registro.info(f"Todo por ti: {plantillas.nombre_visible(d['estilo'])} · {d['genero']} · {d['tono']} · quiere {d['intencion']} · seriedad {d['seriedad']:.2f} · energía {d['energia']:.2f} · "
                      f"{'; '.join(f for _c, f in d['motivos'])} ({quien}{', miró el video' if d['vio'] else ''}; {d['segundos']} s)", 'Todo por ti')
    except Exception:
        pass


def direccion(d=None):
    """Lo que necesita saber quien pone el sonido (op['_direccion']): el carácter del video, cuánta fuerza y dónde callar."""
    d = d or _CAPA['decision']
    if not d:
        return None
    m, oido = d.get('mirada') or {}, (d.get('mirada') or {}).get('oido') or {}
    # (sonido_frases solo entiende suave | normal | fuerte, y con «triste» en el tono deja casi nada: así, aunque alguien ponga sonido, un duelo no lleva golpes)
    tono = d['tono'] + (', triste' if d['sonido'] == 'nada' else ', emotivo' if d['intencion'] == 'emocionar' else '')
    return {'v': 1, 'evita': list(d.get('evita') or []), 'estilo': d['estilo'], 'genero': d['genero'], 'tema': d['tema'], 'tono': tono, 'intencion': d['intencion'], 'seriedad': d['seriedad'], 'energia': d['energia'], 'densidad': d['densidad'],
            'sonido': 'suave' if d['sonido'] == 'nada' else d['sonido'], 'callado': d['sonido'] == 'nada', 'emocion': oido.get('emocion') or '', 'musica': oido.get('musica'), 'risas': list(oido.get('risas') or []), 'silencios': [list(x) for x in m.get('silencios') or []]}


def opciones(op=None, recorte=None):
    """Las opciones de la PRO para ESTE GO: las de siempre con '_mirada' (qué se ve y se oye) y '_direccion' (cómo debe sonar). Sin decisión en marcha, `op` tal cual."""
    d = _CAPA['decision']
    if d is None:
        return op
    if op is None:
        import edicion_pro
        op = edicion_pro.opciones_guardadas()
    m = d.get('mirada') or {}
    if recorte and m.get('momentos'):
        try:
            import mirada as MI
            m = MI.al_montaje(m, recorte['segmentos'])
        except Exception:
            _registrar('los tiempos sin pausas')
    return dict(op, pro_motions_tema=d['motions_tema'], _tema=d['tema'], _mirada=m, _direccion=dict(direccion(d), silencios=[list(x) for x in m.get('silencios') or []]))


def del_pase_ligero(op):
    """Las opciones del pase sin PRO (el director no encendió nada: un testimonio triste): sin la píldora que ese pase pone por su cuenta."""
    d = _CAPA['decision']
    if d is None:
        return op
    return opciones(op if d['pildora'] else dict(op, pro_motions_modo='elegidos', pro_motions=['-']))


def ajustar_plan(plan):
    """El plan de la PRO con la medida que eligió el director: ningún gráfico donde la imagen ya lo cuenta todo (salvo que enseñe un dato) y no más de los que
    caben sin cansar. Lo marcado a mano va aparte (plan['_marcas']) y no se toca. Devuelve cuántos quitó."""
    d = _CAPA['decision']
    if d is None or not plan or plan.get('ligero'):
        return 0
    try:
        import edicion_pro as EP
        plan.setdefault('piezas', [])
        import mirada as MI
        m = (plan.get('opciones') or {}).get('_mirada') or d.get('mirada') or {}
        del_tema = getattr(EP, 'de_tema', lambda p: False)       # (los motions que actúan lo que se dice, motions_tema, llevan su propia medida)
        solas = [p for p in plan['piezas'] if p.get('pieza') not in ('velo', 'fondo') and not del_tema(p)]
        quedan = [p for p in solas if not MI.silencio(m, p['ini'], p['fin']) or _con_dato(p)]
        tope = d['max_motions']
        if len(quedan) > tope:
            piden = m.get('destacar') or []
            mejores = sorted(quedan, key=lambda p: (not _con_dato(p), min((abs(float(p['ini']) - t) for t in piden), default=9.0) > 2.5, p['ini']))
            elegidas = []
            for hueco in (4.0, 1.5, 0.0):                    # (repartidos: primero los que no van pegados a otro)
                for p in mejores:
                    if len(elegidas) < tope and not any(p is x for x in elegidas) and all(abs(p['ini'] - x['ini']) >= hueco for x in elegidas):
                        elegidas.append(p)
            quedan = [p for p in quedan if any(p is x for x in elegidas)]
        antes = len(plan['piezas'])
        plan['piezas'] = [p for p in plan['piezas'] if any(p is x for x in quedan) or del_tema(p)
                          or (p.get('pieza') in ('velo', 'fondo') and any(p['ini'] < x['fin'] and x['ini'] < p['fin'] for x in quedan))]
        n = antes - len(plan['piezas'])
        _completar(plan, d, m)
        if n:
            plan['resumen'] = plan.get('resumen', '') + f' · el director dejó {len(quedan)} de {len(solas)} gráficos'
        return n
    except Exception:
        _registrar('ajustar el plan')
        return 0


MINIMO_S = 5.0                           # con «Todo por ti» (salvo en lo triste o sobrio), al menos un motion cada tanto


def _completar(plan, d, mirada):
    """Si el plan se queda corto (menos de un gráfico cada MINIMO_S), más motions del tema en los huecos: lo que se dice manda; sin nada que dibujar, no se inventa."""
    dur = float(plan.get('duracion') or 0) or max((float(p['fin']) for p in plan['piezas']), default=0.0)
    puestas = [p for p in plan['piezas'] if p.get('pieza') not in ('velo', 'fondo')] + [dict(m, pieza='kit') for m in plan.get('kitneon_motions') or [] if m.get('capa') != 'iconos']
    faltan = int(dur / MINIMO_S) - len(puestas)
    if not d['motions_tema'] or d['densidad'] == 'sobria' or faltan <= 0:
        return
    try:
        import motions_tema as MT
        voz = plan.get('_voz') or plan.get('_palabras') or []
        rumbos = [direccion(d)] + ([dict(direccion(d), evita=[])] if d.get('evita') else [])      # (y, si aun así se queda corta, lo que también dibuja la otra propuesta)
        for rumbo in rumbos:
            extra = MT.planear(voz, plan.get('idioma') or 'es', plan.get('perfil'), mirada, dur, 'espectaculo', d['tema'], rumbo, [(p['ini'] - 0.6, p['fin'] + 0.6) for p in puestas]) if faltan > 0 else []
            for p in extra or []:
                if faltan > 0 and not any(p['ini'] < q['fin'] + 0.6 and q['ini'] - 0.6 < p['fin'] for q in puestas) and not silencio_en(mirada, p):
                    plan['piezas'].append(p)
                    puestas.append(p)
                    faltan -= 1
        plan['piezas'].sort(key=lambda p: p['ini'])
    except Exception:
        _registrar('completar los motions')


def silencio_en(mirada, p):
    import mirada as MI
    return MI.silencio(mirada, p['ini'], p['fin']) and not _con_dato(p)


def _con_dato(p):
    import mirada as MI
    import vigilante_pro
    return any(MI.dato(x) for x in vigilante_pro._texto_visible(p.get('valores')))


def _segundos_marcados(plan):
    return [float(t) for m in ((plan or {}).get('_marcas') or {}).values() for t in (m or {}).get('ts') or []]


def repasar(app, plan, pro, video, medidas, decir=None, con_captions=True, mover=True):
    """Lo ya editado, mirado antes de entregarlo (repaso.py). Solo con «Todo por ti» en marcha. Cambia `pro`; devuelve los cambios. Nunca lanza."""
    d = _CAPA['decision']
    if d is None or pro is None or not pro.clips:
        return []
    try:
        import ajustes_ui
        import ia_texto
        import repaso
        cues, estilo = (getattr(app, '_go_cues_render', None), getattr(app, '_go_render_estilo', None)) if con_captions else (None, None)
        r = repaso.revisar(pro, str(video), medidas, cues, estilo, (plan.get('opciones') or {}).get('_mirada') or d.get('mirada'), getattr(app, '_words_corregidas', None) or [],
                           plan.get('idioma') or 'es', decir, a_mano=_segundos_marcados(plan), mover=mover,
                           emoji_arriba=str(ajustes_ui.leer_prefs().get('emoji_posicion') or '') != 'abajo')
        ia_texto.liberar(forzar=True)                        # (lo que viene es grabar o colocar: la tarjeta, libre)
        d['repaso'] = [{'t': round(c['t'], 1), 'que': c['que'], 'por': c['por'], 'nombre': c['clip'].get('nombre') or ''} for c in r['cambios']]
        try:
            import registro
            detalle = '; '.join(f"{c['que']} «{c['nombre'] or 'un gráfico'}» en {c['t']} s: {c['por']}" for c in d['repaso'])
            if r['vistos']:
                registro.info(f"Repaso: miré {r['vistos']} momentos ya editados{' con la IA' if r['ia'] else ''} en {r['segundos']} s. " + (detalle or 'Todo en su sitio') + '.', 'Todo por ti')
        except Exception:
            pass
        return r['cambios']
    except Exception:
        _registrar('el repaso')
        return []


def repasar_resolve(app, plan, decir=None):
    """Lo mismo cuando el destino es DaVinci Resolve: se arma la edición fuera (los clips quedan en la caché y se usan tal cual al colocar), se mira y lo que estorba
    se quita del plan. Y los captions que ese video no deja leer llevan su sombra (lectura.py) en plan['_clips']. Devuelve cuántos gráficos quitó."""
    d = _CAPA['decision']
    if d is None or not plan or plan.get('_recorte'):
        return 0
    try:
        import edicion_pro_fuera as FUERA
        import lectura
        import mirada as MI
        medidas = {'ancho': int(getattr(app, '_ancho_timeline', 0) or 0), 'alto': int(getattr(app, '_alto_timeline', 0) or 0), 'fps': float(getattr(app, '_fps_timeline', 0) or 0),
                   'duracion': float(plan.get('duracion') or 0) or _medidas(plan.get('video'))[2]}
        if not all(medidas.values()) or not MI._con_imagen(plan.get('video') or ''):
            return 0
        if plan.get('ligero') or not any(p.get('capa') == 'delante' for p in plan.get('piezas') or []):
            plan['_clips'] = lectura.para_resolve(plan, plan['video'], medidas)
            return 0
        copia = copy.deepcopy({k: v for k, v in plan.items() if k != 'kitneon_motions'})
        pro = FUERA.preparar(copia, plan['video'], medidas['ancho'], medidas['alto'], medidas['fps'], medidas['duracion'], None, decir, con_sonido=False, mp4=True)
        cambios = repasar(app, plan, pro, plan['video'], medidas, decir, con_captions=False, mover=False)
        fuera = [c['t'] for c in cambios if c['que'] == 'quitado' and c['clip']['z'] == FUERA.ORDEN['delante']]
        antes = len(plan['piezas'])
        plan['piezas'] = [p for p in plan['piezas'] if p.get('capa') != 'delante' or not any(abs(float(p['ini']) - t) <= 2.0 / medidas['fps'] for t in fuera)]
        plan['_clips'] = lectura.para_resolve(plan, plan['video'], medidas, pro)
        return antes - len(plan['piezas'])
    except Exception:
        _registrar('el repaso (Resolve)')
        return 0

def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Todo por ti · {que}')
    except Exception:
        pass
