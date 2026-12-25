# CineCaptions · By Cinema Productions
# 1_codigo/tema.py — temas de la interfaz (superficies, color de resaltado, tamaño) y su traductor de colores.
"""
tema.py
-------
Ajustes > Interfaz: el tema (superficies), el color de resaltado y el tamaño
de la interfaz. Se aplican AL ARRANCAR, antes de crear ninguna ventana:
qt_kit traduce cada color de la casa con traductor() (hoja de estilo,
constantes, QColor de los dibujos), asi que no hay que tocar las ~400
apariciones de colores del codigo. Cambiar de tema = reiniciar el programa
(Ajustes lo hace con un clic).

La traduccion va por familias, mirando el color en HLS:
  * familia del ACENTO (azules con croma alto: botones, enlaces, bordes
    elegidos): se lleva al tono del acento elegido, conservando lo claro u
    oscuro que era respecto al azul original;
  * SUPERFICIES y textos azulados (fondos, tarjetas, bordes, grises): el tema
    les cambia el matiz (Negro profundo: neutros; Grafito: gris calido).
Los colores con significado (roles del editor, verde/ambar/rojo de estado)
no se tocan.
"""
import colorsys
import json
from functools import lru_cache
from pathlib import Path

from i18n import tr

PREFS = Path.home() / 'DaVinciSubtitles' / 'preferencias.json'
BASE_ACENTO = '#0F62FE'

PERFILES = {
    'noche': (tr('CineCaptions Noche'), tr('El azul marino de siempre, con profundidad.')),
    'negro': (tr('Negro profundo'), tr('Negros neutros en capas que realzan el color de resaltado.')),
    'grafito': (tr('Grafito'), tr('Gris carbón cálido, con menos contraste.')),
}
# v5.63 (el usuario eligió «negro + blanco» para TODO CineCaptions entre tres maquetas): de fábrica, el tema Negro profundo con el acento
# blanco. Las prefs de antes (sin `tema_563`) se leen así aunque guardaran otro tema; al elegir uno en Ajustes se guarda la marca y manda
# lo elegido. v5.64 (el usuario: «deja por default el azul de fondo de la interfaz» y, con captura de Ajustes, el verde «por default así»):
# de fábrica, el azul noche con el acento verde; el negro + blanco queda como opción
TEMA_POR_DEFECTO = 'noche'
ACENTO_POR_DEFECTO = 'verde'          # (v5.22: el verde; v5.63: el blanco)
ACENTOS = {
    'blanco': (tr('Blanco'), '#E6E8EB'),
    'verde': (tr('Verde'), '#22B573'),
    'azul': (tr('Azul CineCaptions'), '#0F62FE'),
    'naranja': (tr('Naranja cine'), '#F5832F'),
    'violeta': (tr('Violeta'), '#8B5CF6'),
    'rosa': (tr('Rosa'), '#E8457E'),
    'cian': (tr('Cian'), '#0EA5C6'),
}
TAMANOS = (90, 100, 110, 125, 150)
LATERAL = {
    'auto': tr('Automática (según el ancho)'),
    'expandida': tr('Siempre expandida'),
    'compacta': tr('Siempre compacta (solo iconos)'),
    'recordar': tr('Recordar último estado'),
}
# colores con significado propio: no siguen al tema
EXCLUIDOS = {'#4589FE', '#F5B84B', '#B388FF', '#6B7A99', '#24D18F', '#FF6B6B', '#E0A030',
             '#62D196', '#FFD166', '#FFB86B', '#00C8FF'}
# v5.63 (el usuario: «que los colores sean armoniosos ya que hay un verde en la selección del slide»): con un acento CLARO (el blanco de
# fábrica) los verdes de la interfaz («en uso», elegido, encendido, conectado: qt_kit.VERDE y sus primos) van al acento; los roles del
# editor y el ámbar/rojo de aviso siguen con su color
VERDES_UI = {'#24D18F', '#3FDC95', '#22B573', '#7FE0B5', '#2BD4A4'}


def leer():
    """{'tema', 'acento', 'acento_personal', 'tamano', 'lateral'} con valores validos."""
    try:
        p = json.loads(PREFS.read_text(encoding='utf-8'))
    except Exception:
        p = {}
    if not p.get('tema_563'):                          # v5.63: lo de fábrica (v5.64: azul noche + verde) hasta que se elija otro en Ajustes
        p = dict(p, tema=TEMA_POR_DEFECTO, acento=ACENTO_POR_DEFECTO)
    tema = p.get('tema') if p.get('tema') in PERFILES else TEMA_POR_DEFECTO
    acento = p.get('acento') if p.get('acento') in ACENTOS or p.get('acento') == 'personal' else ACENTO_POR_DEFECTO
    personal = p.get('acento_personal') if _es_hex(p.get('acento_personal')) else ACENTOS[ACENTO_POR_DEFECTO][1]
    try:
        tamano = int(p.get('tamano_interfaz') or 100)
    except (TypeError, ValueError):
        tamano = 100
    if tamano not in TAMANOS:
        tamano = 100
    lateral = p.get('lateral_inicio') if p.get('lateral_inicio') in LATERAL else 'auto'
    return {'tema': tema, 'acento': acento, 'acento_personal': personal, 'tamano': tamano,
            'lateral': lateral, 'lateral_ultimo': bool(p.get('lateral_plegado'))}


def color_acento(ajustes=None):
    a = ajustes or leer()
    return a['acento_personal'] if a['acento'] == 'personal' else ACENTOS[a['acento']][1]


def es_claro(c):
    """¿Un color '#RRGGBB' es claro (luminancia > 0,6)? Sobre él el texto va oscuro (el acento blanco de la v5.63)."""
    if not _es_hex(c):
        return False
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.6


def _vestido():
    """v6.14: la apariencia de Ajustes si viste el programa entero (las diez de go_vivo), o None con las tres de siempre."""
    try:
        import apariencias
        a = apariencias.actual()
        return None if a.clasica else a
    except Exception:
        return None


def texto_sobre(c):
    """El color del texto sobre un relleno `c`: casi negro si es claro, blanco si no."""
    a = _vestido()
    if a is not None and _es_hex(c):                   # (con una apariencia que viste: el que de verdad se lee, medido)
        import vestido
        return vestido.encima_de(c)
    return '#0B0B0B' if es_claro(c) else '#FFFFFF'


def _es_hex(c):
    return isinstance(c, str) and len(c) == 7 and c.startswith('#') and all(
        ch in '0123456789abcdefABCDEF' for ch in c[1:])


def _hls(c):
    return colorsys.rgb_to_hls(int(c[1:3], 16) / 255, int(c[3:5], 16) / 255, int(c[5:7], 16) / 255)


def _hex(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return '#{:02X}{:02X}{:02X}'.format(round(r * 255), round(g * 255), round(b * 255))


def _traductor_vestido(a):
    """v6.14 (el usuario: «rediseña toda la interfaz con la apariencia que escoja el usuario»): el traductor de una apariencia que viste. Los colores salen de su
    Piel (pieles/), cuyo panel puede ser OSCURO o CLARO (papel, blanco):
      * superficies, bordes, letras y grises azulados forman UNA rampa: la tarjeta de siempre cae en `piel.panel`, el texto apagado en `piel.texto2` y el blanco
        en `piel.texto` (en un panel claro, el blanco de siempre es la tinta: quien quiera blanco de verdad —encima de una foto— usa QColorReal);
      * azules de acento: a `acento`; los verdes de «en uso», «conectado», «hecho»: a `bien`, oscurecidos o aclarados hasta leerse sobre el panel;
      * los casi negros que iban ENCIMA del verde: al que se lee encima de `bien`;
      * violetas apagados (fondos de placas): a las superficies. Rojo, ámbar y los colores de los roles, como están."""
    import apariencias as ap
    import vestido
    piel = vestido.PIEL
    panel, panel2, texto, texto2 = (vestido.ya(c) for c in (piel.panel, piel.panel2, piel.texto, piel.texto2))
    clara = vestido.CLARA
    ha, la, sa = _hls(a.acento)
    bien = ap.legible(a.bien or a.acento, [panel, panel2], 4.5)
    hv, lv, sv = _hls(bien)
    lb, sb = _hls(BASE_ACENTO)[1:]
    LC, LT2 = _hls('#0D1627')[1], _hls('#8D9BB5')[1]    # (la luz de la tarjeta y la del texto apagado de siempre)
    acento2 = ap.legible(a.acento2, [panel, panel2], 3.2)
    fijos = {'#4589FF': vestido.ACENTO_LETRA, '#0F62FE': a.acento.upper(), '#00C8FF': acento2, '#38BDF8': acento2, '#22D3EE': acento2, '#FFFFFF': texto}
    fijos.update({v: bien for v in VERDES_UI})
    fijos.update({v: vestido.ya(piel.sobre(bien)) for v in ('#03140D', '#052016', '#06251A', '#04110F', '#05150E', '#062016', '#062117', '#04220F', '#06201A')})
    # el ámbar, el rojo y los colores de los roles, hasta leerse sobre el panel (los que ya se leen, como están)
    fijos.update({v: ap.legible(v, [panel, panel2], 5.0) for v in ('#F5B84B', '#FFB86B', '#FF6B6B', '#FFC93C', '#FFD166', '#FF8A80', '#FB7185')})
    salidas = {v.upper() for v in fijos.values()} | {panel, panel2, texto, texto2}

    def _rampa(l):
        """La luz de siempre (0 negro · LC tarjeta · LT2 texto apagado · 1 blanco) en la rampa del panel al texto."""
        if l <= LC:
            return ap.mezcla(panel, '#000000' if not clara else texto, (LC - l) / LC * (0.34 if not clara else 0.09))
        if l < LT2:
            u = (l - LC) / (LT2 - LC)
            c = ap.mezcla(panel, texto2, u ** (1.12 if not clara else 1.35))
        else:
            c = ap.mezcla(texto2, texto, (l - LT2) / (1.0 - LT2))
        return ap.legible(c, [panel, panel2], 5.0) if l >= 0.47 else c             # (de ahí para arriba son letras: que se lean)

    def _calcular(cu):
        h, l, s = _hls(cu)
        tono = h * 360
        croma = (1 - abs(2 * l - 1)) * s
        if l < 0.004:
            return cu
        if croma < 0.03:                               # grises neutros: los oscuros (fondos), al panel; los claros (letras), a la tinta si el panel es claro
            return _rampa(l) if l < 0.30 or clara else cu
        if 190 <= tono <= 250 or (clara and l > 0.86 and croma < 0.16):
            if croma >= 0.30 and l > 0.24 and l < 0.86:
                nl = l * la / lb if l <= lb else la + (l - lb) * (1 - la) / (1 - lb)
                return _hex(ha, nl, min(1.0, s * sa / sb))
            return _rampa(l)
        if 250 < tono < 290 and l < 0.42:              # violetas de placa
            return _rampa(l)
        if 135 <= tono < 190 and l < 0.30:             # verdes oscuros de placa («hecho», «en uso»)
            return ap.mezcla(panel, bien, 0.16 + 0.5 * l)
        if 145 <= tono <= 172 and s >= 0.35:           # los demás verdes de la casa (cada página tenía el suyo)
            return bien if clara else _hex(hv, max(0.35, min(0.94, lv + (l - 0.52) * 0.6)), sv)
        if clara and l < 0.24 and (tono < 60 or tono > 290):       # placas rojas y ámbar oscuras: el mismo color, muy lavado
            return ap.mezcla(panel, _hex(h, 0.55, max(0.6, s)), 0.20)
        if clara and l > 0.60 and croma > 0.1:         # letras de color claras (rosas, ámbares pálidos): su tono, hasta que se lea
            return ap.legible(_hex(h, 0.45, min(1.0, s)), [panel, panel2], 4.6)
        return cu

    @lru_cache(maxsize=None)
    def traducir(c):
        cu = c.upper()
        if not _es_hex(cu):
            return c
        if cu in fijos:
            return fijos[cu]
        if (cu in EXCLUIDOS and not clara) or cu in salidas:
            return c
        if cu in EXCLUIDOS:
            return ap.legible(cu, [panel, panel2], 3.2)
        nuevo = _calcular(cu).upper()
        if nuevo != cu:
            salidas.add(nuevo)
            return nuevo
        return c

    return traducir


def traductor(ajustes=None):
    """Una funcion '#RRGGBB' -> '#RRGGBB', o None si el tema es el de fabrica."""
    if ajustes is None:
        vest = _vestido()
        if vest is not None:
            return _traductor_vestido(vest)
    a = ajustes or leer()
    acento = color_acento(a).upper()
    if a['tema'] == 'noche' and acento == BASE_ACENTO:
        return None
    hb, lb, sb = _hls(BASE_ACENTO)
    ha, la, sa = _hls(acento)
    tema = a['tema']
    claro = es_claro(acento)
    # un color ya traducido no se vuelve a traducir (las constantes del tema
    # pasan otra vez por _color() y por QColor al dibujarse)
    salidas = set()

    def _calcular(cu):
        if claro and cu in VERDES_UI:                  # (v5.63: el verde de «en uso» / elegido, al acento claro)
            return _hex(ha, min(0.97, la + 0.03), sa)
        h, l, s = _hls(cu)
        tono = h * 360
        croma = (1 - abs(2 * l - 1)) * s
        if 195 <= tono <= 235 and croma >= 0.30 and acento != BASE_ACENTO:
            nl = l * la / lb if l <= lb else la + (l - lb) * (1 - la) / (1 - lb)
            return _hex(ha, nl, min(1.0, s * sa / sb))
        if 195 <= tono <= 235 and s > 0.08 and croma < 0.30:
            if tema == 'negro':
                return _hex(h, l * 0.9, s * 0.07)
            if tema == 'grafito':
                return _hex(32 / 360, l * 1.02, s * 0.14)
        return cu

    @lru_cache(maxsize=None)
    def traducir(c):
        cu = c.upper()
        if (cu in EXCLUIDOS and not (claro and cu in VERDES_UI)) or cu in salidas or not _es_hex(cu):
            return c
        nuevo = _calcular(cu)
        if nuevo != cu:
            salidas.add(nuevo)
            return nuevo
        return c

    return traducir


def escala(ajustes=None):
    return (ajustes or leer())['tamano'] / 100.0
