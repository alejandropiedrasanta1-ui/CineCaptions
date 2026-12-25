# CineCaptions · By Cinema Productions
# 1_codigo/sonido_motions.py — cada motion de la Edición PRO y de «Motions completo» suena como lo que HACE, con el golpe donde aterriza (v6.14).
"""edicion_pro.aplicar arma los clips y llama a director_sonido.sonidos_pro(plan, sonidos, fps); con el sonido de la biblioteca al mando, aquí se
rehacen por GESTOS (2_recursos/biblioteca_sonido/01_SFX/22_MOTIONS: la barra que crece y clava, el contador que rueda y para, la tarjeta que cae,
el emoji que rebota…). Vale igual para DaVinci, Premiere y el MP4 (los tres reciben esta misma lista).

    manda(plan)                 ¿este GO lo sonoriza la biblioteca? (en DaVinci lo dice `_ai_sound`; fuera de él, el diseño de este mismo GO)
    gestos_de(pieza)            [(t, gesto, dB, qué)] de una pieza, con los tiempos de SU animación (medidos en los clips y leídos de sus .tsx), o
                                None si no la conozco (entonces cuenta lo que dijo edicion_pro_sonido, por su descripción)
    gestos_de_motions(escena)   lo mismo para una tarjeta de «Motions completo»
    sonorizar(plan, sonidos, fps)   la lista final: sin pisar los golpes de los captions, sin amontonarse, con el nivel y las familias que eligió el
                                usuario (Sonido › Edición PRO) y la fuerza del ambiente («Todo por ti»)

Un tiempo que el plan no da se mide si el plan trae el clip: plan['_clips_pro'] = {índice de la pieza: ruta} (hoy edicion_pro no lo pasa; con él, el
aterrizaje sale del propio clip: `medir_clip`). Sin eso, la tabla de abajo."""
import hashlib
import math
import re
from pathlib import Path

import numpy as np

SR = 48000
ESPERA_S = 90.0                                  # lo que se espera al diseño de los captions si aún se está horneando
OIDO = -10.0                                     # sonoridad de un motion frente a la voz (dB); cada gesto suma la suya
PRO_LINEA = {'desliza': -2.0, 'desliza_grande': -1.0, 'sale': -5.0, 'pop': -1.0, 'rebote': 0.0, 'rebote_fino': -2.0, 'tarjeta': 0.0, 'barra': -1.0, 'contador': 0.0,
             'tecleo': -4.0, 'clic': -3.0, 'interruptor': -2.0, 'check': -1.0, 'error': -1.0, 'tacha': 0.0, 'subraya': -4.0, 'sello': 1.5, 'recorte': 0.5, 'hoja': -4.0,
             'obturador': -1.0, 'enfoque': -2.0, 'rec': -1.0, 'neon': 0.0, 'cambio': 0.0, 'avion': -2.0, 'alfiler': 0.0, 'aviso': -1.0, 'mensaje': -1.0, 'ruleta': -1.0,
             'abanico': -2.0, 'ruta': -4.0, 'persianas': -1.0, 'escena': 1.5, 'golpe': 3.0, 'moneda': -2.0, 'premio': -2.0, 'tijera': -2.0, 'latido': -1.0, 'foley': -0.5, 'foley1': -1.0}
FAMILIA = {'desliza': 'whoosh', 'desliza_grande': 'whoosh', 'sale': 'whoosh', 'escena': 'whoosh', 'avion': 'whoosh', 'persianas': 'whoosh', 'golpe': 'riser'}     # lo demás: textura
PISTA = {'whoosh': 'PRO-WHOOSH', 'textura': 'PRO-TEXTURA', 'riser': 'PRO-HIT'}
PESO = {'foley': 6, 'foley1': 6, 'golpe': 9, 'escena': 8, 'contador': 8, 'barra': 7, 'sello': 7, 'cambio': 7, 'tarjeta': 6, 'recorte': 6, 'neon': 6, 'ruleta': 6, 'tacha': 6, 'rebote': 5, 'rebote_fino': 5, 'premio': 5,
        'alfiler': 5, 'aviso': 5, 'avion': 5, 'persianas': 5, 'desliza_grande': 5, 'check': 4, 'moneda': 4, 'pop': 4, 'mensaje': 4, 'abanico': 4, 'desliza': 3, 'hoja': 3, 'sale': 1}
FINOS = (2, 8, 9)                                # estilos elegantes: el rebote en vidrio, los pops más apagados, nada de goma
CHOQUE_ACENTO, CHOQUE_CAPTION, JUNTOS = 0.13, 0.07, 0.075
ENTRA = 1 / 30                                   # el primer cuadro en que se ve (el cuadro 0 de casi todos los clips está vacío)

# «Motions completo»: qué pasa dentro de cada tarjeta y cuándo (s desde su inicio). Medido cuadro a cuadro en videos ya hechos (la entrada pica a
# 0,03–0,10 s y aterriza a ~0,27) y en los tiempos de Reel.tsx / MotionsCompleto.tsx
REEL = {'rec': [(.30, 'enfoque', 0), (.85, 'rec', 0)], 'reloj': [(.33, 'clic', -1), (.53, 'clic', -2), (.80, 'interruptor', 0)], 'archivos': [(.15, 'hoja', 2), (.5, 'clic', 0)],
        'buscar': [(.40, 'clic', 0), (.5, 'check', 0)], 'cortar': [(.45, 'tijera', 1)], 'movil': [(.5, 'mensaje', 0)], 'chat': [(.05, 'mensaje', 1), (.40, 'mensaje', -3)],
        'abc': [(.27, 'pop', -2), (.63, 'pop', -1), (1.0, 'interruptor', 1)], 'ideas': [(.3, 'premio', 0)], 'fecha': [(.4, 'hoja', 1), (.95, 'check', 0)], 'lugar': [(.45, 'alfiler', 0)],
        'entrada': [(.6, 'sello', 0)], 'personas': [(.15, 'abanico', 0)], 'musica': [(.72, 'interruptor', 0)], 'premio': [(.3, 'premio', 1)], 'compartir': [(.68, 'clic', 0), (1.0, 'check', 0)],
        'aviso': [(.10, 'aviso', 0)], 'lista': [(.37, 'pop', -2), (.59, 'pop', -1), (.81, 'pop', 0)], 'buscador': [(.15, 'tecleo', 0)], 'post': [(.6, 'pop', 0)], 'encuesta': [(.7, 'clic', 0), (1.15, 'barra', -1)],
        'carga': [(1.5, 'barra', 0)], 'nota': [(.05, 'hoja', 2), (.35, 'subraya', 0)], 'antesdespues': [(.35, 'desliza', 1)], 'cuenta': [(.6, 'clic', 0)], 'grafica': [(.9, 'barra', 0)],
        'golpe': [(0.0, 'golpe', 0)], 'orbita': [(.2, 'abanico', 0)], 'ruta': [(.2, 'ruta', 1), (1.0, 'alfiler', -1)], 'conectores': [(.6, 'interruptor', 0)], 'contador': [(1.17, 'contador', 0)],
        'versiones': [(.6, 'interruptor', 0)]}
SIN_ENTRADA = ('golpe',)                         # entran de golpe: su propio sonido ya es la entrada


def _num(v, d=0.0):
    try:
        x = float(v)
        return x if math.isfinite(x) else d
    except (TypeError, ValueError):
        return d


def _comas(v):
    return [_num(x, None) for x in str(v or '').split(',') if _num(x, None) is not None]


def _pro_emoji(v, a, b, fino):
    var = str(v.get('variante') or 'rebote')
    if var in ('3d_estallido', 'brillo'):
        return [(a + ENTRA, 'rebote_fino' if fino else 'pop', 0, 'el emoji aparece'), (a + .12, 'premio', -4, 'y brilla')]
    if var in ('3d_giro', '3d_flota', 'burbuja', 'animado'):
        return [(a + ENTRA, 'rebote_fino' if fino else 'pop', 0, 'el emoji aparece')]
    return [(a + ENTRA, 'rebote_fino' if fino else 'rebote', 0, 'el emoji rebota')]


def _pildora(v, a, b, fino):
    tp, t0 = v.get('tipo'), a + ENTRA
    if tp == 'lugar':
        return [(t0, 'desliza', -2, 'entra el lugar'), (a + .30, 'alfiler', 0, 'cae el pin'), (a + .35, 'ruta', -4, 'se dibuja la ruta')]
    if tp == 'redes':
        return [(t0, 'pop', -1, 'entra la píldora'), (a + .55, 'clic', 1, 'se pulsa el botón')]
    if tp in ('cifra', 'dinero', 'tiempo'):                       # la cifra corre de 0,15 a 1,05 s frenando: se ve quieta a los ~0,85
        return [(a + .85, 'contador', 0, f'la {tp} rueda y clava')] + ([(a + .90, 'moneda', -1, 'dinero')] if tp == 'dinero' else [])
    return [(t0, 'rebote_fino' if fino else 'pop', 0, f'entra {tp or "la píldora"}')]


def _calendario(v, a, b, fino):
    n = min(9, abs(int(round(_num(v.get('hasta'), 1))) - int(round(_num(v.get('desde'), 10)))))
    fin, sal = b - a, _num(v.get('salida'), .35)
    dt = min(.3, max(.13, (fin - sal - 1.4) / max(1, n)))
    out = [(a + .18, 'tarjeta', -2, 'entra el calendario')]
    paso = 1 if dt >= .17 else 2                                  # hojas muy seguidas: una de cada dos (si no, es un tableteo)
    out += [(a + .4 + k * dt, 'hoja', -2 + 3.0 * k / max(1, n), 'pasa una hoja') for k in range(0, n, paso)]
    return out + ([(a + .4 + n * dt + .18, 'check', 1, 'llega al día')] if str(v.get('final') or 'check') == 'check' else [])


def _red_neon(v, a, b, fino):
    n = max(2, min(4, len([x for x in re.split(r'[|,]', str(v.get('redes') or 'a,b,c,d')) if x.strip()])))
    cambio = max(1.4, (b - a - _num(v.get('salida'), .35)) * .55)
    return [(a + .10, 'neon', 0, 'se enciende la red')] + [(a + .22 + .10 * k, 'pop', -3, 'aparece una red') for k in range(1, n)] + [(a + cambio + .30, 'cambio', 0, 'de rojo a verde')]


def _lista(v, a, b, fino):
    n, cada = max(1, min(7, int(_num(v.get('n'), 3)))), _num(v.get('cada'), .22)
    return [(a + .1 + ENTRA + k * cada, 'pop', -3 + 3.0 * k / n, f'entra la fila {k + 1}') for k in range(n)]


def _misterio(v, a, b, fino):
    n = max(1, min(6, int(_num(v.get('n'), 3))))
    out = [(a + .08 + ENTRA + k * .14, 'tarjeta', -3 + k, f'cae la caja {k + 1}') for k in range(n)]
    return out + ([(a + 1.05, 'premio', 1, 'se abre la caja')] if _num(v.get('revelar')) > 0 else [])


def _unisono(v, golpes, fino):
    """El caption que ES el motion (edicion_pro_unisono): sus golpes son exactos (el segundo en que cae cada palabra); de ahí, los tiempos de Unisono.tsx."""
    tp, g0, n = str(v.get('tipo') or 'enfasis'), golpes[0], len(golpes)
    if tp in ('porcentaje', 'dinero', 'tiempo') and n >= 2:       # dos barras en proporción, cada una con su palabra
        return [(g + .42, 'barra', -1 + k, 'la barra crece y clava') for k, g in enumerate(golpes)]
    if tp in ('porcentaje', 'dinero', 'tiempo'):
        if v.get('cuenta') or tp == 'tiempo':                     # la cifra corre 0,55 s desde su palabra (el reloj, 0,85) y se queda clavada
            r = [(g0 + (.55 if v.get('cuenta') else .85), 'contador', 1, 'la cifra rueda y clava')]
        else:
            r = [(g0 + .70, 'barra', 1, 'el gráfico crece y clava')]
        return r + ([(r[0][0] + .06, 'moneda', -2, 'dinero')] if tp == 'dinero' else [])
    if tp == 'dias':
        it = v.get('items') or []
        m = max(1, min(7, len(it) if len(it) > 1 else int(_num(it[0].get('valor') if it and isinstance(it[0], dict) else 7, 7))))
        cada = min(.09, .7 / m)
        return [(g0 + .04 + k * cada, 'clic', -2 + 3.0 * k / m, 'se marca un día') for k in range(m)] + [(g0 + .06 + m * cada, 'check', 0, 'completo')]
    if tp == 'fecha':
        return [(g0 - .24, 'hoja', -1, 'pasan las hojas'), (g0 - .12, 'hoja', 0, 'pasan las hojas'), (g0 + .01, 'sello', 0, 'cae la fecha')]
    if tp in ('pasos', 'fila'):
        return [(g, 'pop' if tp == 'fila' or k < n - 1 else 'check', -2 + 2.0 * k / max(1, n - 1), 'cae el paso' if tp == 'pasos' else 'entra uno más') for k, g in enumerate(golpes)]
    if tp == 'lugar':
        return [(g + (.20 if n == 1 else .04), 'alfiler', 0, 'cae el pin') for g in golpes] + [(g - .40, 'ruta', -3, 'el camino se dibuja') for g in golpes[1:]]
    if tp == 'opciones':
        return [(g + .13, 'tarjeta', 0, 'entra una opción') for g in golpes]
    if tp == 'cta':
        return [(g0 - .06, 'pop', -1, 'sale el botón'), (g0 + .5, 'clic', 2, 'se pulsa')] + ([(g0 + .85, 'desliza', -1, 'y vuela')] if v.get('variante') == 'compartir' else [])
    return {'icono': [(g0 - .04, 'rebote_fino' if fino else 'rebote', 0, 'cae el icono')], 'pregunta': [(g0 + .03, 'mensaje', 0, 'aparece el signo')], 'tachado': [(g0 + .10, 'tacha', 1, 'se tacha')],
            'corte': [(g0 + .10, 'tijera', 1, 'se corta la palabra')]}.get(tp, [(g0 + .01, 'premio' if v.get('variante') == 'rayos' else 'subraya', 0, 'se subraya la palabra')])


# «Motions del tema» (motions_tema.OBJETOS, el objeto que actúa lo que se dice): qué hace cada uno al aterrizar. Un objeto nuevo sin entrada va por su
# nombre (OBJETO) y, si no, cae como una tarjeta
TEMA = {'casa': 'tarjeta', 'puerta': 'interruptor', 'plano': 'ruta', 'edificio': 'barra', 'cartel': 'sello', 'ubicacion': 'alfiler', 'habitacion': 'tarjeta', 'banera': 'tarjeta', 'firma': 'subraya',
        'plato': 'tarjeta', 'sarten': 'golpe', 'hamburguesa': 'tarjeta', 'pizza': 'tijera', 'brindis': 'rebote_fino', 'receta': 'hoja', 'cuchillo': 'tijera', 'cafe': 'rebote_fino', 'olla': 'tarjeta', 'mesa': 'tarjeta',
        'tienda': 'tarjeta', 'grafico': 'barra', 'diana': 'sello', 'cohete': 'desliza_grande', 'paquete': 'recorte', 'trato': 'check', 'equipo': 'abanico', 'embudo': 'desliza_grande', 'monedas': 'moneda', 'hucha': 'moneda',
        'billetes': 'hoja', 'tarjeta': 'interruptor', 'caja_fuerte': 'golpe', 'recibo': 'hoja', 'planta': 'premio', 'deuda': 'tacha', 'billetera': 'moneda', 'brote': 'premio', 'eco': 'premio', 'planeta': 'escena',
        'gota': 'rebote_fino', 'fabrica': 'barra', 'turbina': 'desliza_grande', 'reciclar': 'desliza', 'arbol': 'barra', 'oceano': 'desliza_grande', 'libro': 'hoja', 'bombilla': 'interruptor', 'birrete': 'recorte',
        'pizarra': 'subraya', 'examen': 'check', 'lupa': 'desliza', 'saber': 'premio', 'puente': 'sello', 'red': 'cambio', 'gafete': 'tarjeta', 'balanza': 'rebote_fino', 'avion': 'avion'}
OBJETO = ((r'moneda|hucha|billetera|ahorr', 'moneda'), (r'billete|recibo|menu|receta', 'hoja'), (r'grafic|edificio|planta|barra|sube|crece', 'barra'), (r'ubicacion|mapa|pin\b', 'alfiler'),
          (r'firma|contrato|cartel|diana|sello|vendid', 'sello'), (r'cuchillo|corta|pizza', 'tijera'), (r'cohete|embudo|vuela|avion', 'desliza_grande'), (r'trato|acuerdo|check', 'check'), (r'plano|dibuj', 'ruta'),
          (r'puerta|llave|tarjeta_|interruptor', 'interruptor'), (r'caja_fuerte|olla|sarten', 'golpe'), (r'brindis|copa|cafe', 'rebote_fino'), (r'equipo|mesa|cartas', 'abanico'), (r'deuda|tach', 'tacha'),
          (r'paquete|recorte', 'recorte'), (r'corazon|latido', 'latido'), (r'camara|foto', 'obturador'), (r'reloj|tiempo|cuenta', 'contador'), (r'movil|celular|chat|mensaje', 'mensaje'))


# los objetos cuyo dibujo hace su gesto entero (motions_tema): suena SU sonido (23_FOLEY, 4_diseno/sonidos_estilos/foley.py), con sus ecos ya dentro
FORMAS_FOLEY = ('', 'palabra', 'cifra', 'remate')


def _foley():
    """{objeto: [archivos]} de 23_FOLEY en la biblioteca que viaja con el programa."""
    d = {}
    for r, i in _catalogo().items():
        if r.startswith('01_SFX/23_FOLEY/') and str(i.get('rol') or '').startswith('foley_'):
            d.setdefault(i['rol'][6:], []).append(r)
    return d


def _del_tema(p, golpes):
    v = p.get('valores') or {}
    objeto, forma = str(v.get('objeto') or '').lower(), str(v.get('forma') or '')
    if forma in FORMAS_FOLEY and objeto in _foley():
        return [(golpes[0], 'foley:' + objeto, 1, f'suena lo que hace: {objeto}')]
    if forma == 'cuenta' and objeto in _foley():                  # «tres casas»: el golpe del objeto en cada una, cada vez más quedo
        return [(t, 'foley1:' + objeto, 1 - 1.5 * i, f'{objeto} {i + 1}') for i, t in enumerate(golpes[:4])]
    que = ' '.join(str(x or '') for x in (v.get('objeto'), v.get('obj'), v.get('nombre'), p.get('tema') if isinstance(p.get('tema'), str) else '', v.get('accion'), p.get('objeto'))).lower()
    g = TEMA.get(str(v.get('objeto') or '').lower()) or next((x for rx, x in OBJETO if re.search(rx, que)), 'tarjeta')
    ecos = [t for t in golpes[1:] if t - golpes[0] >= .45][:2]      # (los ecos a una décima del golpe son su mismo gesto: sonarlos era amontonar)
    return [(golpes[0], g, 1, f'el objeto actúa: {que.strip()[:30]}')] + [(t, 'pop', -4, 'y sigue') for t in ecos]


def _golpes(p):
    """Los segundos exactos en que aterriza una pieza (los pone edicion_pro: 'golpes' o 'golpe')."""
    gs = p.get('golpes') if isinstance(p.get('golpes'), (list, tuple)) and p.get('golpes') else [p.get('golpe')]
    return sorted(t for t in (_num(x, None) for x in gs) if t is not None)


COMPONENTE = {
    'EmojiPro': _pro_emoji, 'AcompananteT5': _pildora, 'CalendarioK': _calendario, 'RedNeonK': _red_neon, 'ListaRazonesK': _lista, 'MisterioK': _misterio,
    'RecorteK': lambda v, a, b, f: [(a + .08, 'neon', -1, 'se enciende el recorte')] if v.get('variante') == 'neon' else [(a + .20, 'recorte', 0, 'el recorte se pega')],
    'SeleccionK': lambda v, a, b, f: [(a + .5, 'subraya', 1, 'se selecciona la palabra'), (a + .97, 'clic', 1, 'sale el menú')],
    'RuedaK': lambda v, a, b, f: [(a + 1.15, 'ruleta', 0, 'la rueda gira y para')],
    'AbanicoK': lambda v, a, b, f: [(a + .18, 'abanico', 1, 'se abren las cartas')],
    'RutaK': lambda v, a, b, f: [(a + .3, 'ruta', 1, 'la ruta se dibuja'), (a + 1.5, 'alfiler', -1, 'llega')],
    'TituloNeonK': lambda v, a, b, f: [(a + .06, 'neon', 0, 'se enciende el título')],
    'ConceptoK': lambda v, a, b, f: [(a + .17, 'tarjeta', 0, 'cae la tarjeta'), (a + .35, 'subraya', -1, 'sale la palabra')],
    'MixtoK': lambda v, a, b, f: [(a + .1, 'subraya', 0, 'se escribe la frase')],
    'AvionPapel': lambda v, a, b, f: [(a + _num(v.get('entra')) + ENTRA, 'avion', 0, 'el avión de papel cruza')],
    'VisorRec': lambda v, a, b, f: [(a + ENTRA, 'rec', 0, 'visor REC'), (a + .22, 'enfoque', 0, 'enfoca')],
    'TachadoRojo': lambda v, a, b, f: [(a + _num(v.get('entra'), .05) + .08, 'tacha', 0, 'se tacha')],
    'AroCara': lambda v, a, b, f: [(a + .05, 'ruta', 1, 'el aro se dibuja'), (a + .35, 'pop', 0, 'sale su píldora')],
    'Persianas': lambda v, a, b, f: [(a + _num(v.get('corte'), .25) - .26, 'persianas', 0, 'persianas en el corte')],
}
# lo que no conozco por su componente: por cómo lo describió edicion_pro_sonido (`que`)
POR_TEXTO = ((r'pin|chincheta', 'alfiler'), (r'tacha|error|gris', 'tacha'), (r'marca|paso|check|hecho', 'check'), (r'barras|crecen', 'barra'), (r'cifra|cuenta|contador', 'contador'),
             (r'interruptor', 'interruptor'), (r'bot[oó]n|pulsa|clic|punto llega', 'clic'), (r'cortinilla', 'desliza_grande'), (r'p[ií]ldora', 'pop'), (r'congela|visor|flash|punch|corte|b-roll|c[aá]mara', 'obturador'), (r'notific|comentario enviado|bandera', 'aviso'),
             (r'apaga|foco|^hit', 'golpe'), (r'avi[oó]n', 'avion'), (r'persianas', 'persianas'), (r'escena|mapa|pantalla final|[oó]rbita|nombres', 'escena'), (r'icono|sticker|emoji', 'pop'),
             (r'tarjeta|ficha|carta', 'tarjeta'), (r'zoom', 'desliza_grande'), (r'sale', 'sale'))
_CLIP = {}


def medir_clip(ruta):
    """Cuándo se mueve un clip con transparencia: {'ini', 'pico', 'aterriza', 'eventos'} en segundos (cuánto cambia el cuadro, a 80 px). None si no se
    puede leer. En caché por ruta y fecha."""
    try:
        import av
        clave = (str(ruta), Path(ruta).stat().st_mtime)
        if clave not in _CLIP:
            cambios, antes = [], None
            with av.open(str(ruta)) as c:
                v = c.streams.video[0]
                fps = float(v.average_rate or 30)
                for fr in c.decode(v):
                    a = fr.reformat(width=80, height=max(2, int(80 * fr.height / fr.width / 2) * 2), format='rgba').to_ndarray().astype(np.float32) / 255
                    p = np.concatenate((a[..., :3] * a[..., 3:], a[..., 3:]), axis=2)
                    cambios.append(0.0 if antes is None else float(np.abs(p - antes).mean()))
                    antes = p
                    if len(cambios) > 6 * fps:
                        break
            m = np.array(cambios)
            _CLIP[clave] = None if m.size < 4 or m.max() <= 0 else _resumen(m, fps)
        return _CLIP[clave]
    except Exception:
        return None


def _resumen(m, fps):
    mx = float(m.max())
    ini = int(np.flatnonzero(m > mx * .05)[0])
    v = m[ini:ini + int(.9 * fps)]
    pk = int(np.argmax(v))
    at = next((i for i in range(pk, v.size) if v[i] < v[pk] * .15), v.size - 1)
    ev = [i / fps for i in range(1, m.size - 1) if m[i] > mx * .25 and m[i] >= m[i - 1] and m[i] > m[i + 1]]
    return {'ini': ini / fps, 'pico': (ini + pk) / fps, 'aterriza': (ini + at) / fps, 'eventos': ev}


def _con_el_material_del_estilo(p, fino):
    """Los motions de siempre redibujados con el material del estilo tienen otros tiempos: los da quien los dibuja (motions_estilo.gestos). None = va la versión
    de antes (COMPONENTE) o su módulo no está."""
    try:
        import motions_estilo
        gs = motions_estilo.gestos(p)
    except Exception:
        return None
    if gs is None:
        return None
    return [(_num(t), 'rebote_fino' if fino and g == 'rebote' else g if g in PRO_LINEA else 'pop', _num(d), str(q)) for t, g, d, q in gs]


def gestos_de(p, fino=False, clip=None):
    """[(t, gesto, dB, qué)] de una pieza de la PRO; [] si no debe sonar; None si no la conozco."""
    if p.get('quitar') or p.get('pieza') == 'neon':
        return []                                                 # los captions ya suenan con su fraseo
    golpes = _golpes(p)
    if golpes and p.get('pieza') == 'unisono':
        return _unisono(dict(p.get('valores') or {}, tipo=(p.get('valores') or {}).get('tipo') or p.get('tipo')), golpes, fino)
    if golpes and (p.get('pieza') == 'tema' or p.get('tema')):
        return _del_tema(p, golpes)
    nuevos = _con_el_material_del_estilo(p, fino)
    if nuevos is not None:
        return nuevos
    f = COMPONENTE.get(str(p.get('remotion') or ''))
    if f is None:
        if not golpes or not p.get('remotion') or p.get('pieza') in ('subtitulo', 'neon_motion', 'velo', 'fondo', 'velo_caption'):
            return None
        g = _por_texto(f"{p.get('motivo') or ''} {p.get('remotion')} {p.get('pieza') or ''}") or 'pop'
        return [(t, g, -2.0 * (k > 0), str(p.get('remotion'))) for k, t in enumerate(golpes[:4])]
    a, b = _num(p.get('ini')), _num(p.get('fin'))
    gs = f(p.get('valores') or {}, a, b, fino)
    m = medir_clip(clip) if clip else None
    if m and gs:                                                  # el clip manda: el primer gesto, donde se le ve empezar (o aterrizar)
        t, g, d, q = gs[0]
        gs = [(a + (m['aterriza'] if g in GOLPEAN else m['ini']), g, d, q)] + gs[1:]
    return gs


GOLPEAN = ('tarjeta', 'recorte', 'sello')


def gestos_de_motions(e, primera=False):
    """Los de una tarjeta de «Motions completo» (su escena del .json)."""
    a, tipo = _num(e.get('ini')), str(e.get('reel') or e.get('tipo') or '')
    dentro = REEL.get(tipo, ())
    # la entrada, salvo la primera (el video empieza con ella) y las que nada más entrar ya hacen lo suyo (el chat, el aviso, el tecleo)
    out = [] if tipo in SIN_ENTRADA or (dentro and (primera or dentro[0][0] <= .2)) else [(a + .10, 'desliza', -4, f'motions · entra {tipo}')]
    largo = _num(e.get('fin'), a + 3) - a
    return out + [(a + dt, g, d - 1, f'motions · {tipo}') for dt, g, d in REEL.get(tipo, ()) if dt < largo - .15]


def manda(plan):
    """¿Los sonidos de esta PRO los pone la biblioteca? En DaVinci, si el sonido de GO quedó al mando (`_ai_sound`); en Premiere y el MP4, si este mismo GO
    diseñó el sonido de los captions con ella."""
    import sonido_skill as S
    if not isinstance(plan, dict) or not S.activo():
        return False
    en = S.EN_CURSO.get(S._clave_video(plan.get('video')))
    return (bool(plan.get('_ai_sound')) or en is not None) and any(r.startswith(S.CARPETA_MOTIONS) for r in _catalogo())


def _catalogo():
    import sonido_skill as S
    return S.catalogo(S.lib_incluida())


def _escenas(sonidos, fps):
    """Las tarjetas de «Motions completo» y cuándo empieza cada una, deducidas de los sonidos que motions_completo marcó («motions · entra» a 0,12 s de
    su inicio y «motions · <tipo>» en sus tiempos de SFX): el plan no las trae. [] si no hay."""
    try:
        from motions_completo import SFX
    except Exception:
        return []
    inis, tipos = [], []
    for e in sonidos:
        que = str(e.get('que') or '')
        if not (e.get('de_motions') and que.startswith('motions · ')):
            continue
        t, tipo = _ancla_cruda(e, fps), que.split('·', 1)[1].strip()
        if tipo == 'entra':
            inis.append(round(t - .12, 3))
        elif SFX.get(tipo):
            tipos.append((t, tipo, [float(d) for _c, d in SFX[tipo]]))
    esc = []
    for t, tipo, ds in tipos:
        cerca = [(abs(t - d - i), i) for d in ds for i in inis + [0.0]]
        ini = min(cerca)[1] if cerca and min(cerca)[0] < .09 else round(t - ds[0], 3)
        if not any(x['reel'] == tipo and abs(x['ini'] - ini) < .3 for x in esc):
            esc.append({'ini': max(0.0, ini), 'reel': tipo})
    esc += [{'ini': i, 'reel': ''} for i in inis if not any(abs(x['ini'] - i) < .3 for x in esc)]
    esc.sort(key=lambda x: x['ini'])
    for x, y in zip(esc, esc[1:] + [None]):
        x['fin'] = y['ini'] if y else x['ini'] + 4.0
    return esc


def _ancla_cruda(e, fps):
    """El instante que edicion_pro_sonido quiso marcar: donde está lo más fuerte de SU archivo."""
    import edicion_pro_sonido as PS
    i = PS.analizar(e['archivo'])
    return _num(e.get('ini')) / fps + (i['pico'] if e.get('pista') in ('PRO-WHOOSH', 'PRO-RISER') else i['ataque'])


def _por_texto(que):
    q = str(que or '').lower()
    return next((g for rx, g in POR_TEXTO if re.search(rx, q)), None)


def planear(plan, sonidos, fps, fino=False, hechos=()):
    """[{'t', 'gesto', 'db', 'que', 'motions'}] antes de repartir: lo que hace cada pieza + lo que solo sabe edicion_pro_sonido."""
    clips = plan.get('_clips_pro') if isinstance(plan.get('_clips_pro'), dict) else {}
    out, mudos = [], []
    con_sonido = bool((plan.get('opciones') or {}).get('pro_sonidos', True))
    if con_sonido:
        for k, p in enumerate(plan.get('piezas') or []):
            if not isinstance(p, dict):
                continue
            gs = gestos_de(p, fino, clips.get(k) or clips.get(str(k)))
            if gs is None:
                continue
            mudos.append((_num(p.get('ini')) - .12, _num(p.get('fin')) + .25, p))
            out += [{'t': t, 'gesto': g, 'db': d, 'que': q, 'motions': False, 'desde': _num(p.get('ini')), 'hasta': _num(p.get('fin')), 'fijo': p.get('pieza') in ('unisono', 'tema') or bool(p.get('tema'))}
                    for t, g, d, q in gs]
        for c in plan.get('_iconos3d') or []:
            out.append({'t': _num(c.get('ini')) + ENTRA, 'gesto': 'rebote_fino' if fino else 'rebote', 'db': 0, 'que': 'icono 3D', 'motions': False})
    sabidos = set()
    if mudos:                                                     # lo que edicion_pro_sonido puso para esas mismas piezas: ya va arriba
        import edicion_pro_sonido as PS
        for _a, _b, p in mudos:
            try:
                ev, _tr = PS.momentos({'piezas': [p]})
            except Exception:
                ev = []
            sabidos |= {(str(e[5]), round(float(e[1]), 1)) for e in ev}
    for k, x in enumerate(_escenas(sonidos, fps)):
        out += [{'t': t, 'gesto': g, 'db': d, 'que': q, 'motions': True, 'desde': x['ini']} for t, g, d, q in gestos_de_motions(x, k == 0 and x['ini'] < .3)]
    for e in sonidos:
        que = str(e.get('que') or '')
        if e.get('de_motions') and que.startswith('motions · '):
            continue                                              # (ya van arriba, tarjeta a tarjeta)
        t = _ancla_cruda(e, fps)
        if any(q == que and abs(t - s) < .35 for q, s in sabidos) or (que == 'icono 3D' and plan.get('_iconos3d')):
            continue
        if any(abs(t - h) < .45 for h in hechos) and not e.get('de_motions'):
            continue                                              # (los del kit del Estilo 1 ya sonaron con los captions: sonido_skill.etiquetas_neon)
        pista = str(e.get('pista') or '')
        g = _por_texto(que) or {'PRO-WHOOSH': 'desliza', 'PRO-RISER': 'desliza_grande', 'PRO-HIT': 'golpe'}.get(pista, 'pop')
        if pista == 'PRO-WHOOSH' and FAMILIA.get(g) != 'whoosh':
            g = 'desliza'
        out.append({'t': t, 'gesto': g, 'db': 0, 'que': que, 'motions': bool(e.get('de_motions'))})
    return sorted(({**g, 't': max(0.0, g['t'])} for g in out), key=lambda g: g['t'])


def _peso(g):
    return PESO.get(g['gesto'].partition(':')[0], 2)             # ('foley:casa' pesa como 'foley')


def repartir(gestos, filas, dire, tope10=8):
    """Quita lo que se pisa: cede ante el golpe de un caption, dos gestos pegados = el que más pesa, y como mucho `tope10` por 10 s."""
    acentos = [_num(f.get('visual', f.get('segundo'))) for f in filas or [] if f.get('pool') in ('acento', 'impacto', 'dinero')]
    otros = [_num(f.get('visual', f.get('segundo'))) for f in filas or [] if f.get('pool') not in ('acento', 'impacto', 'dinero', 'subida', 'riser', 'swoosh')]
    quedan = []
    for g in gestos:
        if any(abs(g['t'] - a) < CHOQUE_ACENTO for a in acentos) and not g['motions']:
            if _peso(g) < 7 and not g.get('fijo'):
                continue
            g = dict(g, db=g['db'] - 3.0)                         # el motion que ES la palabra: los dos juntos son un solo golpe con dos capas
        if any(abs(g['t'] - a) < CHOQUE_CAPTION for a in otros):
            g = dict(g, db=g['db'] - 3.0)                         # suenan juntos: el motion, por debajo de la palabra
        if quedan and g['t'] - quedan[-1]['t'] < JUNTOS and g['motions'] == quedan[-1]['motions']:
            if _peso(g) > _peso(quedan[-1]):
                quedan[-1] = g
            continue
        quedan.append(g)
    if dire['sonido'] == 'suave':                                 # ambiente suave: solo lo que llega a algo, y separado
        serios, ultimo = [], -99.0
        for g in quedan:
            if _peso(g) >= (6 if dire['triste'] else 4) and g['t'] - ultimo >= (6.0 if dire['triste'] else 2.5) and g['gesto'] not in ('golpe', 'error', 'premio'):
                serios.append(g)
                ultimo = g['t']
        quedan = serios
    if dire.get('cine'):                                          # «Cine»: pocos y con cuerpo; suena lo que llega a algo, y nunca dos seguidos
        serios = []
        for g in sorted(quedan, key=lambda g: -_peso(g)):
            if _peso(g) >= 5 and all(abs(g['t'] - x['t']) >= 2.0 for x in serios):
                serios.append(dict(g, db=g['db'] + 1.5))
        quedan = sorted(serios, key=lambda g: g['t'])
    i = 0
    while i < len(quedan):
        v = [k for k in range(i, len(quedan)) if quedan[k]['t'] < quedan[i]['t'] + 10]
        # (las hojas de un calendario o las filas de una lista son UN gesto que se repite: cuentan como uno)
        series = [k for k in v if not (k > i and quedan[k]['gesto'] == quedan[k - 1]['gesto'] and quedan[k]['t'] - quedan[k - 1]['t'] < .45)]
        if len(series) > tope10:
            fuera = min(series, key=lambda k: (_peso(quedan[k]), quedan[k]['db']))
            g, fin = quedan[fuera]['gesto'], fuera + 1
            while fin < len(quedan) and quedan[fin]['gesto'] == g and quedan[fin]['t'] - quedan[fin - 1]['t'] < .45:
                fin += 1
            del quedan[fuera:fin]
        else:
            i += 1
    return quedan


def sonorizar(plan, sonidos, fps):
    """La lista para colocar (DaVinci, Premiere, MP4): [{'pista', 'ini' (cuadro), 'archivo', 'dur', 'db': 0, 'que', 'de_motions', 'sinc'}]."""
    import director_sonido_estado as E
    import sonido_fino as FI
    import sonido_frases as FR
    import sonido_oido as O
    import sonido_skill as S
    video, fps = str(plan.get('video') or ''), float(fps)
    en = S.EN_CURSO.get(S._clave_video(video))
    if en is not None:
        en.wait(ESPERA_S)
    estado = E.cargar(video) if video else {}
    guardado = estado.get('sonido_skill') or {}
    filas = (en.filas if en is not None else None) or guardado.get('filas') or []
    pack = plan.get('pack') or guardado.get('pack')
    estilo = S.numero_estilo(pack)
    fino = estilo in FINOS
    dire = FR.direccion(plan_pro=plan, prefs=S._prefs())
    op = plan.get('opciones') or {}
    familias = dict(op.get('pro_sonidos_familias') or {})
    extra = {'suave': -5.0, 'normal': 0.0, 'fuerte': 3.0}.get(str(op.get('pro_sonidos_nivel') or 'normal'), 0.0)     # (edicion_pro.NIVEL_SONIDOS_DB)
    hechos = [_num(f.get('visual', f.get('segundo'))) for f in filas if str(f.get('por_que') or '').startswith('motion Estilo 1:')]
    if dire['callado']:
        return []
    gestos = [g for g in planear(plan, sonidos, fps, fino, hechos)
              if familias.get(FAMILIA.get(g['gesto'], 'textura'), True) is not False and not FR.calla(dire, g['t'])]
    pro, mc = [g for g in gestos if not g['motions']], [g for g in gestos if g['motions']]
    gestos = sorted(repartir(pro, filas, dire) + repartir(mc, [], dire, 12), key=lambda g: g['t'])      # (el video de motions puede ir solo, sin los captions)
    if not gestos:
        return []
    cat, lib = _catalogo(), S.lib_incluida()
    foley, tomas = _foley(), {}
    for r, i in cat.items():
        if r.startswith(S.CARPETA_MOTIONS):
            tomas.setdefault(i['rol'], []).append(r)
    cama = O.Cama.de_video(video, {'palabras': plan.get('_palabras') or [{'start': 0, 'end': 1e5}], 'recorte': plan.get('_recorte')}, E.carpeta_de(video) / 'motions') if video else None
    carpeta = E.carpeta_de(video) / 'sfx_motions'
    carpeta.mkdir(parents=True, exist_ok=True)
    turno, out, pases = FR.Turno(cat), [], 0
    for g in gestos:
        clase, _, objeto = g['gesto'].partition(':')
        if objeto:                                                # el sonido propio de ese objeto, vestido con el material del estilo
            r = turno.elegir(sorted(foley[objeto]), g['gesto'])
            x, info = _vestido(r, cat, lib, estilo, clase == 'foley1', f"{r}|{round(g['t'], 3)}", FI, O)
            if g.get('hasta') and g['hasta'] > g['t']:            # el objeto se va: su sonido también (0,25 s de más, apagándose)
                n = int((g['hasta'] - g['t'] + info['punto_sync'] + .25) * SR)
                if x.shape[1] > n > 0:
                    m = min(n, int(.35 * SR))
                    x = x[:, :n].copy()
                    x[:, -m:] *= np.cos(np.linspace(0, np.pi / 2, m, dtype=np.float32))
            g = dict(g, gesto='foley')
        else:
            lista = sorted(tomas.get(g['gesto']) or tomas.get('pop') or [])
            if g['gesto'] in CRUZAN and estilo:                   # los pases grandes: también las dos transiciones de su material (variedad, no más sonidos)
                lista = _con_transiciones(lista, estilo, cat)
            if not lista:
                continue
            r = _la_que_cabe(lista, cat, g) or turno.elegir(lista, g['gesto'])
            x, info = S.leer_audio(lib / r), cat[r]
            if '/24_TRANSICIONES/' in r:
                pases += 1
                x = FI.cruzar(x, float(info['punto_sync']), CRUZAN[g['gesto']][pases % 2])
        x, ini = _hornear(x, info, g, f"{r}|{round(g['t'], 3)}", fps, cama, dire, extra, fino, O, FI)
        huella = hashlib.sha1(x.tobytes()).hexdigest()[:10]       # el nombre sale del audio: rehacer GO no cambia los archivos de un proyecto ya hecho
        destino = carpeta / f"motion_{objeto or g['gesto']}_{huella}.wav"
        if not destino.is_file():
            S._escribir_wav(destino, x)
        out.append({'pista': PISTA[FAMILIA.get(g['gesto'], 'textura')], 'ini': int(ini), 'archivo': _larga(destino), 'dur': round(x.shape[1] / SR, 3), 'db': 0.0,
                    'que': g['que'], 't': round(g['t'], 3), 'gesto': g['gesto'], **({'objeto': objeto} if objeto else {}), **({'de_motions': True, 'sinc': True, 'origen': 'motions'} if g['motions'] else {})})
    S.log(f"motions: {len(out)} sonidos por lo que hace cada pieza (de {len(sonidos)} de antes)" + (f" · ambiente {dire['sonido']}" if dire['sonido'] != 'normal' else ''))
    return out


CRUZAN = {'escena': ('dentro', 'fuera'), 'desliza_grande': ('derecha', 'izquierda')}


def _con_transiciones(lista, estilo, cat):
    """Las tomas del gesto y, intercaladas, las de las dos primeras transiciones del estilo (sonido_planos.TRANSICIONES)."""
    from sonido_planos import TRANSICIONES
    suyas = [r for t in (TRANSICIONES.get(estilo) or ())[:2] for r in sorted(cat) if r.startswith(f'01_SFX/24_TRANSICIONES/TRANSICION - {t} ')]
    out = []
    for i in range(max(len(lista), len(suyas))):
        out += lista[i:i + 1] + suyas[i:i + 1]
    return out


_SALAS = {}


def _sala(estilo, cat, lib):
    import sonido_skill as S
    if estilo not in _SALAS:
        r = f'01_SFX/26_SALAS/SALA - ESTILO_{estilo}.ogg'
        try:
            _SALAS[estilo] = S.leer_audio(lib / r) if r in cat else None
        except Exception:
            _SALAS[estilo] = None
    return _SALAS[estilo]


def _vestido(r, cat, lib, estilo, solo_golpe, semilla, FI, O):
    """(audio, ficha) de un sonido de 23_FOLEY con el material del estilo (sonido_fino.vestir); `solo_golpe` = lo que cae en su golpe y nada más."""
    import sonido_skill as S
    x, info = S.leer_audio(lib / r), dict(cat[r])
    sync = float(info['punto_sync'])
    if solo_golpe:
        a, b = max(0, int((sync - .05) * SR)), int((sync + .15) * SR)
        x = x[:, a:b].copy()
        sync -= a / SR
        x[:, :240] *= np.linspace(0, 1, x[:, :240].shape[1], dtype=np.float32)
        n = min(4800, x.shape[1])
        x[:, -n:] *= np.linspace(1, 0, n, dtype=np.float32) ** 1.5
    if estilo:
        dets = sorted(S.sonidos_de_estilo(cat, estilo).get('detalle') or [])[:4]      # (los cuatro de su material puro: en el 2, los de papel y lápiz ponían un roce claro en un mazo)
        q = dets[int(hashlib.sha1(semilla.encode('utf-8')).hexdigest()[:6], 16) % len(dets)] if dets else None
        x = FI.vestir(x, sync, estilo, S.leer_audio(lib / q) if q else None, float(cat[q]['punto_sync']) if q else 0.0, _sala(estilo, cat, lib))
    info.update(punto_sync=sync, sonoridad=O.sonoridad_corta(x), duracion=x.shape[1] / SR)
    return x, info


def _larga(ruta):
    try:
        from edicion_pro_ograf import ruta_larga
        return str(ruta_larga(ruta))
    except Exception:
        return str(ruta)


def _la_que_cabe(lista, cat, g):
    """Barra y contador vienen en tres largos: el más largo que quepa entre que la pieza sale y su golpe."""
    if g['gesto'] not in ('barra', 'contador'):
        return None
    sitio = g['t'] - (g['desde'] if g.get('desde') is not None else g['t'] - .9) + .02
    caben = [r for r in lista if float(cat[r]['punto_sync']) <= sitio]
    return max(caben, key=lambda r: float(cat[r]['punto_sync'])) if caben else min(lista, key=lambda r: float(cat[r]['punto_sync']))


def _hornear(x, info, g, semilla, fps, cama, dire, extra, fino, O, FI):
    """(audio, cuadro donde empieza): su punto de sync cae en `t` a la muestra; nivel por lo que se oye; sitio para la voz y techo de pico."""
    largo = x.shape[1]
    x, var = FI.variar(x, info, semilla, 0, dire['agudos'] or (7500.0 if fino else None))
    sync = float(info['punto_sync']) * x.shape[1] / max(1, largo)
    ini = g['t'] - sync
    if ini < 0:                                                   # empezaría antes del video: se recorta su comienzo (con 4 ms de entrada)
        x, ini = x[:, int(-ini * SR):].copy(), 0.0
        n = min(192, x.shape[1])
        x[:, :n] *= np.linspace(0, 1, n, dtype=np.float32)
    aj = cama.nivel(g['t']) if cama is not None and cama.voz is not None else -4.0
    objetivo = O.VOZ_REF + aj + OIDO + PRO_LINEA.get(g['gesto'], 0.0) + float(g['db'])
    x = x * 10 ** ((objetivo + extra + dire['db'] - float(info['sonoridad']) + var * .7) / 20)
    if cama is not None and cama.voz is not None:
        x = FI.techo(FI.esquivar(x, ini, cama), ini, cama)
    pk = float(np.abs(x).max() or 1)
    x = x * min(1.0, .89 / pk)
    k = math.floor(ini * fps + 1e-6)
    pad = int(round((ini - k / fps) * SR))
    return (np.concatenate((np.zeros((x.shape[0], pad), np.float32), x), axis=1) if pad > 0 else x).astype(np.float32), k
