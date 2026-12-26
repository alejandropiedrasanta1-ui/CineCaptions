# CineCaptions · By Cinema Productions
# 1_codigo/vestido.py — v6.14: cómo se ve cada control con la apariencia elegida: botones que se hunden, tarjetas planas, letra de los títulos y lo que cae sobre el fondo.
"""
vestido.py  (v6.14)
-------------------
El usuario (2026-12-24): «Rediseña toda la interfaz y página con el estilo de apariencia que escoja el usuario». apariencias.py dice los colores y el carácter;
tema.py traduce cada color de la casa; aquí está lo que un color no cambia:

    AP                          la apariencia que viste, o None con las tres de siempre (entonces NADA de este módulo se usa: quedan igual, píxel a píxel)
    PLANO                       ¿es de las planas? (color liso, canto duro, nada de vidrio ni brillos)
    radio(r, alto)              el redondeo de siempre × el de la apariencia
    letra(tam, peso)            (familia, peso) de los títulos, o None (el idioma no cabe en esa letra, o la apariencia usa la de siempre)
    en_fondo(widget)            ¿va directamente sobre el fondo de la página (que puede ser amarillo) y no dentro de un panel?
    tinta_fondo(color)          ese color de letra o icono, llevado a uno que se lee sobre el fondo de la página
    hoja(texto) · hoja_de_widget(texto)     las hojas de estilo, con las formas de la apariencia
    PIEL · CLARA                quien dibuja las piezas (pieles/) y si su panel es claro; piel_ui.py se las lleva a los controles
    suelo(widget)               lo que tiene debajo: 'tarjeta', 'dialogo' o 'fondo'
"""
import re
import weakref
from functools import lru_cache

from PySide6.QtGui import QColor, QFontDatabase
from PySide6.QtWidgets import QDialog, QLineEdit, QMenu, QWidget

import apariencias as ap

AP = None if ap.actual().clasica else ap.actual()
PLANO = bool(AP and AP.plano)
BLANCO = '#FFFFFF'


def _piel():
    if AP is None:
        return None
    import pieles
    return pieles.piel()


# la Piel de la apariencia (pieles/base.py): ella dibuja las piezas (piel_ui.py las lleva a los controles). Su panel puede ser claro: CLARA
PIEL = _piel()
CLARA = PIEL is not None and ap.luz(str(PIEL.panel)) > 0.30


BLANCO_YA = '#FEFFFF'                   # el blanco de verdad ya decidido: el traductor lo deja como está (el '#FFFFFF' de siempre es «la letra del panel»)


def ya(c):
    """`c`, marcado como definitivo para el traductor."""
    return BLANCO_YA if QColor(c).name().upper() == '#FFFFFF' else QColor(c).name().upper()


def encima_de(c):
    """La letra que se lee encima de un relleno `c`: la blanca si llega; si no, la más oscura que haya."""
    if ap.contraste(BLANCO, c) >= 4.4:
        return BLANCO_YA
    oscuras = [str(PIEL.texto), str(PIEL.panel), '#141414']
    return ya(max(oscuras + [BLANCO], key=lambda x: ap.contraste(x, c)))


# el acento como letra, icono o raya fina sobre el panel
ACENTO_LETRA = ap.legible(AP.acento, [str(PIEL.panel), str(PIEL.panel2)], 4.5) if AP is not None else ''
_LETRAS = {'clash': ('clash.ttf', 'Clash Display Variable'), 'poppins': ('poppins-semibold.ttf', 'Poppins'),
           'anton': ('../fonts/Anton-Regular.ttf', 'Anton'), 'instrument': ('../fonts/InstrumentSerif-Regular.ttf', 'Instrument Serif')}
_SOLO_GRANDE = {'anton': 20, 'instrument': 22}             # (estrecha una y fina la otra: en pequeño se leen peor que la de siempre)
_CON_LETRA = {'es', 'en', 'pt', 'fr', 'it', 'de', 'nl', 'pl', 'tr', 'ca', 'id', 'ro', 'cs', 'sv', 'da', 'no', 'fi', 'hu'}      # (los idiomas que caben en ella)
_FAMILIA = {}
AIRE = 0.15 if AP is not None and AP.letra == 'clash' else 0.0
OPACOS = weakref.WeakSet()              # (widgets que tapan parte del fondo: su region_opaca() no se repinta con él)
ICONOS_LINEA = set()                    # (claves de los iconos de un solo color de qt_kit.icono_linea: un botón los puede llevar a su tinta)


def col(c, alfa=255):
    q = QColor(c)
    q.setAlpha(max(0, min(255, int(alfa))))
    return q


def capa(k):
    """El panel, `k` más cerca de su letra: la escalera de superficies (en un panel oscuro aclara; en uno claro oscurece)."""
    return ap.mezcla(str(PIEL.panel), str(PIEL.texto), k)


def canto(c, k=0.34):
    """El canto duro de debajo de una cosa de color `c`."""
    return ap.mezcla(c, ap.mezcla(AP.panel, '#000000', 0.7), k)


def radio(r, alto=None):
    if AP is None:
        return r
    v = r * AP.radio
    return min(v, alto / 2.0) if alto else v


# -- letra ----------------------------------------------------------------------------------------------------------------------------------
def letra_que_hay(clave):
    """(archivo, familia) de esa letra o, si su archivo falta, de la suplente: pedirle a Qt una familia que no está da una letra cualquiera."""
    from sfx_rules import base_recursos
    archivo, nombre = _LETRAS[clave]
    return (archivo, nombre) if (base_recursos() / 'go_vivo' / archivo).is_file() else _LETRAS['poppins']          # (Clash puede faltar: ver go_vivo.SUPLENTE)


def _familia():
    if 'v' not in _FAMILIA:
        v = None
        try:
            import i18n
            if AP is not None and AP.letra in _LETRAS and str(i18n.idioma())[:2] in _CON_LETRA:
                from sfx_rules import base_recursos
                archivo, nombre = letra_que_hay(AP.letra)
                if nombre not in QFontDatabase.families():
                    QFontDatabase.addApplicationFont(str(base_recursos() / 'go_vivo' / archivo))
                v = nombre if nombre in QFontDatabase.families() else None
        except Exception:
            v = None
        _FAMILIA['v'] = v
    return _FAMILIA['v']


def letra(tam, peso):
    """(familia, peso de Qt) si un texto así es un TÍTULO en esta apariencia; None = la letra de siempre."""
    if AP is None or not AP.letra or not (peso == 'extra' or (peso == 'negrita' and tam >= 15) or (peso == 'medio' and tam >= 16)):
        return None
    if tam < _SOLO_GRANDE.get(AP.letra, 0):
        return None
    f = _familia()
    if f and AP.letra in _SOLO_GRANDE:                     # (un solo grosor: pedir negrita la engordaría a la fuerza)
        return f, 400
    return (f, 600 if AP.letra == 'poppins' or peso != 'extra' else 700) if f else None


# -- ¿qué tiene debajo? ---------------------------------------------------------------------------------------------------------------------
_SUPERFICIES = {'mosaico', 'fila', 'marcoLista', 'panelEmoji', 'bandaVioleta', 'lateral', 'tarjetaEstado', 'filaSuave'}


def piso(w):
    """(qué, quién): lo primero que hay debajo de `w` ('tarjeta', 'dialogo' o 'fondo') y el widget que lo pinta. Un widget que pinta su propia superficie lo dice con
    la propiedad `panel`."""
    x, n = w.parentWidget(), 0
    if w.property('fondo_de_pagina'):                       # (él mismo: el título o los botones de una ventana suelta: piel_ui.escenario_de)
        return 'fondo', x
    while x is not None and n < 40:
        if x.property('fondo_de_pagina'):
            return 'fondo', x
        if x.property('piel') == 'dialogo':
            return 'dialogo', x
        if x.property('panel') or x.property('piel') == 'tarjeta' or x.objectName() in _SUPERFICIES or isinstance(x, QMenu):
            return 'tarjeta', x
        if isinstance(x, QDialog):
            return 'dialogo', x
        if getattr(x, '_vidrio', False) and not getattr(x, 'TRANSPARENTE', False):
            return 'tarjeta', x
        if x.objectName() and x.styleSheet() and '#' + x.objectName() + ' { background-color: #' in x.styleSheet():
            return 'tarjeta', x
        if x.isWindow():
            return 'dialogo', x
        x, n = x.parentWidget(), n + 1
    return 'dialogo', None


def suelo(w):
    return piso(w)[0]


def en_fondo(w):
    """¿Va directamente sobre el fondo animado de la ventana, sin ningún panel en medio?"""
    return AP is not None and suelo(w) == 'fondo'


def _fondos():
    return list(AP.fondo) + [c for _p, cs in AP.paginas for c in cs]


ORIGINAL = {}                           # color ya traducido → el de siempre (lo llena qt_kit): lo que va sobre la página se piensa desde el de siempre


def crudo(c):
    """El color de siempre de una constante ya traducida (para un punto de estado, un rol: que siga siendo ámbar o verde)."""
    return ORIGINAL.get(str(c).upper(), str(c))


ESTADO = {'ok': '#24D18F', 'aviso': '#F5B84B', 'error': '#FF6B6B'}


@lru_cache(maxsize=None)
def color_de_estado(tono, fondo=None):
    """v6.15: el punto de la conexión es verde, ámbar o rojo en las 13 apariencias (el usuario: «debe de estar en verde»). AP.bien, el color de «en uso» y «hecho», va con
    la paleta y en siete es turquesa, durazno o ámbar: ahí «conectado» parecía un aviso. Con `fondo`, aclarado u oscurecido lo justo para verse encima. Se pide por su
    tono y no por su color: ui.VERDE ya viene traducido y `crudo` no sabe volver atrás cuando el verde y el acento acaban en el mismo."""
    c = ESTADO.get(tono, '#6B7C99')
    return ap.legible(c, [fondo], 3.0) if fondo else c


@lru_cache(maxsize=None)
def tinta_fondo(c):
    """`c` (la letra pensada para un panel oscuro), en un color que se lee directamente sobre el fondo de la página."""
    import colorsys
    c = ORIGINAL.get(str(c).upper(), str(c))
    fondos = _fondos()
    h, l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in ap.rgb(c)))
    croma = (1 - abs(2 * l - 1)) * s
    if croma < 0.34:                                       # blancos y grises: la tinta de la página, más o menos apagada
        apagada = max(0.0, min(0.34, (0.93 - l) * 0.62)) if not (AP.fondo_claro and l < 0.2) else 0.0
        return ap.legible(ap.mezcla(AP.sobre_fondo, fondos[-1], apagada), fondos, 5.0)
    return ap.legible(c, fondos, 5.0)




def modo_letra(w):
    """Cómo van las letras de `w`: 'fondo' (directamente sobre la página), '' (la tarjeta normal de la piel) o el color que pide la tarjeta en la que está (hay pieles
    con fichas de colores, y encima de una azul la letra es blanca)."""
    que, quien = piso(w)
    if que == 'fondo':
        return 'fondo'
    if quien is None or que == 'dialogo':
        return ''
    import piel_ui
    t = piel_ui.tinta_de_superficie(quien)
    return '' if t is None or ap.contraste(t, str(PIEL.texto)) < 1.6 else t


def en_modo(c, modo):
    """El color de letra `c` (el de siempre, sin traducir) en ese modo."""
    if modo == 'fondo':
        return QColor(tinta_fondo(c))
    if not modo:
        return QColor(_tc(str(c)))
    q = QColor(modo)
    l = QColor(crudo(c)).lightnessF()
    q.setAlphaF(1.0 if l > 0.8 else 0.86)
    return q


def tinta(w, c):
    """El color de letra `c` (el de siempre), ya pensado para donde está `w`."""
    return en_modo(c, modo_letra(w))


# -- hojas de estilo ------------------------------------------------------------------------------------------------------------------------
def _radios(texto, tope=None):
    """Los `border-radius` × el redondeo de la apariencia. `tope` = medio alto del control: Qt no redondea NADA si el radio no cabe."""
    def uno(m):
        r = float(m.group(1))
        n = r * AP.radio if r >= 5 else r
        return 'border-radius: %dpx' % round(n if tope is None or n <= r else max(r, min(n, tope)))
    return re.sub(r'border-radius:\s*(\d+(?:\.\d+)?)px', uno, texto)


_POR_NOMBRE = {}                        # objectName → (pieza, tipo): lo que una hoja de estilos puesta en su ventana decía que era
_FONDOS = re.compile(r'\s*(?:background(?:-color)?|border(?:-(?!radius)[a-z-]+)?|border-radius)\s*:[^;}]*;?')


def _pieza_de(sel, cuerpo, w=None):
    """La pieza de la piel que hace una regla de una hoja de estilos ('tarjeta', 'campo', 'boton'), o None si se queda como está."""
    m = re.search(r'border-radius:\s*(\d+)', cuerpo)
    f = re.search(r'background(?:-color)?:\s*([^;]+)', cuerpo)
    if not m or int(m.group(1)) < 7 or not f or 'transparent' in f.group(1):
        return None
    clase = re.match(r'\s*(Q[A-Za-z]+)', sel)
    clase = clase.group(1) if clase else ''
    c = re.search(r'#[0-9A-Fa-f]{6}', f.group(1))
    c = c.group(0) if c else ''
    if clase in ('QLineEdit', 'QTextEdit', 'QPlainTextEdit') or isinstance(w, QLineEdit):
        return 'campo', ''
    if clase in ('QPushButton', 'QToolButton'):
        if c and ap.contraste(c, '#25D366') < 1.02:                       # (el verde de WhatsApp es de WhatsApp)
            return None
        if c.upper() in (AP.acento.upper(), ACENTO_LETRA.upper()):
            return 'boton', 'primario'
        r, g, b = ap.rgb(c) if c else (0, 0, 0)
        return 'boton', 'peligro' if r > 1.7 * max(g, b, 1) and r > 60 else 'neutro'
    if clase in ('QFrame', 'QWidget') and '#' in sel:
        return 'tarjeta', ''
    return None


def hoja_de_widget(w, texto):
    """La hoja propia de un widget (los colores ya pasaron por el traductor). Lo que dibujaba un marco, un campo o un botón se lo queda la piel (piel_ui.vestir) y de
    la hoja solo sobreviven la letra y los márgenes; en lo demás, el redondeo de la apariencia hasta donde se sabe que cabe."""
    if AP is None or not texto or 'border-radius' not in texto:
        return texto
    import piel_ui

    def regla(m):
        sel, cuerpo = m.group(1), m.group(2)
        nombre = re.search(r'#([A-Za-z_]\w*)', sel)
        if nombre and nombre.group(1) in _POR_NOMBRE and (':' in sel or '[' in sel):
            return sel + '{' + _FONDOS.sub('', cuerpo) + '}'
        que = _pieza_de(sel, cuerpo, w) if ':' not in sel and '[' not in sel else None
        if que is None:
            return m.group(0)
        if nombre and nombre.group(1) == 'panelAjustes':                    # (Ajustes y las ventanas que se abren dentro: la pieza de las ventanas)
            que = 'dialogo', ''
        if nombre:
            _POR_NOMBRE[nombre.group(1)] = que
            for x in [w] + w.findChildren(QWidget, nombre.group(1)):
                if x.objectName() == nombre.group(1):
                    piel_ui.vestir(x, *que)
        else:
            piel_ui.vestir(w, *que)
        return sel + '{ background: transparent; border: none;' + _FONDOS.sub('', cuerpo) + '}'
    texto = re.sub(r'([^{}]+)\{([^{}]*)\}', regla, texto) if '{' in texto else texto
    alto = w.maximumHeight()
    return _radios(texto, alto / 2.0 - 0.5 if alto < 4000 else 0.0)


def nombrado(w, nombre):
    """`w` acaba de recibir su objectName: si es un marco de los de la casa (o de una hoja ya puesta), lo pinta la piel."""
    import piel_ui
    if nombre in ('mosaico', 'fila', 'marcoLista', 'tarjetaEstado'):
        piel_ui.vestir(w, 'tarjeta')
    elif nombre == 'panelEmoji':                              # (es una ventanita)
        piel_ui.vestir(w, 'dialogo')
    elif nombre in _POR_NOMBRE:
        piel_ui.vestir(w, *_POR_NOMBRE[nombre])


# los colores sueltos escritos con números (r, g, b) que son de la casa: el verde de los efectos y los azules de las fichas
NUMEROS = {(46, 211, 155): '#24D18F', (36, 209, 143): '#24D18F', (52, 211, 153): '#24D18F', (70, 200, 210): '#24D18F', (69, 137, 255): '#4589FF', (15, 98, 254): '#0F62FE',
           (22, 36, 53): '#162435', (34, 52, 72): '#1C2C46', (5, 32, 22): '#052016', (6, 32, 22): '#052016', (38, 52, 82): '#1E2A42'}


def numero(args):
    """Los argumentos de un QColor(r, g, b[, a]): si es uno de los de la casa, en la apariencia."""
    c = NUMEROS.get(args[:3])
    if c is None and CLARA and args[:3] == (255, 255, 255) and len(args) > 3 and args[3] < 250:      # (los velos blancos de un panel oscuro, en uno claro son de tinta)
        return ap.rgb(str(PIEL.texto)) + (int(args[3] * 0.62),)
    return args if c is None else ap.rgb(_tc(c)) + tuple(args[3:])


def _tc(c):
    import qt_kit
    return qt_kit.tc(c)


def hoja(texto):
    """La hoja de estilo de la aplicación (ya con sus colores): lo que pinta la piel se queda sin fondo ni borde; las listas y barras de desplazamiento, con sus tonos."""
    if AP is None:
        return texto
    t = '\n'.join(_radios(l) if l.startswith('QFrame#') else l for l in re.sub(r'\n[ \t]+', ' ', texto).split('\n'))
    tinta_, r = str(PIEL.texto), int(min(12, PIEL.RADIO_BOTON))
    return t + f'''
QLineEdit, QPlainTextEdit, QTextEdit {{ background: transparent; border: none; color: {tinta_}; }}
QLineEdit {{ padding: 4px 14px; }}
QPlainTextEdit, QTextEdit {{ padding: 8px 10px; }}
QComboBox, QComboBox:hover, QComboBox:on, QComboBox:disabled {{ background: transparent; border: none; color: {tinta_}; }}
QComboBox QLineEdit {{ border: none; background: transparent; }}
QComboBox::down-arrow {{ image: none; }}
QComboBox QAbstractItemView {{ background: transparent; border: none; color: {tinta_}; }}
QFrame#fila, QFrame#mosaico, QFrame#mosaico[clicable="true"]:hover, QFrame#mosaico[elegida="true"], QFrame#marcoLista, QFrame#panelEmoji, QFrame#tarjetaEstado {{ background: transparent; border: none; }}
QFrame#filaSuave {{ background-color: {PIEL.panel2}; border-radius: {r}px; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{ background: {capa(0.34)}; }}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{ background: {capa(0.55)}; }}
QScrollBar::handle:vertical:pressed, QScrollBar::handle:horizontal:pressed {{ background: {AP.acento}; }}
QTreeWidget, QListWidget {{ color: {tinta_}; }}
QTreeWidget::item, QListWidget::item {{ border-radius: {min(r, 10)}px; }}
QTreeWidget::item:hover, QListWidget::item:hover {{ background-color: {capa(0.09)}; color: {tinta_}; }}
QTreeWidget::item:selected, QListWidget::item:selected {{ background-color: {capa(0.18)}; color: {tinta_}; }}
QMenu, QMenu[pildora="true"] {{ background: transparent; border: none; }}
'''


@lru_cache(maxsize=None)
def pinta_de(tipo, fuera=False):
    """(cara, letra) de cada tipo de botón en esta piel, mirando lo que de verdad dibuja (cara None = sin fondo)."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    from pieles.base import Estado
    t = {'primario': 'primario', 'exito': 'exito', 'peligro': 'peligro', 'peligro_fuerte': 'peligro', 'cancelar_go': 'peligro', 'fantasma': 'fantasma'}.get(tipo, 'neutro')
    im = QImage(188, 68, QImage.Format.Format_ARGB32)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    tinta_ = PIEL.boton(p, QRectF(14, 14, 160, 40), Estado(tipo=t, nivel=0 if fuera else 2))
    p.end()
    c = im.pixelColor(94, 34)
    letra_ = QColor(tinta_.color).name() if tinta_ else str(PIEL.texto)
    return (None if t == 'fantasma' or c.alpha() < 40 else c.name()), (tinta_fondo('#C9D6EC') if t == 'fantasma' and fuera else letra_)


_pinta_de = pinta_de                    # (con este nombre la usa opciones_ui)


@lru_cache(maxsize=None)
def cara_de(piel, pieza, elegido=False, nivel=1):
    """De qué color es por dentro una pieza de `piel` (None = transparente): se dibuja una vez en pequeño y se mira su centro. La tinta no basta para saber si se verá
    un dibujo en el acento: la tecla elegida de Autopista es magenta, como su acento, y la letra blanca se lee igual en ella que en el panel."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    from pieles.base import Estado
    w, h = (78, 78) if pieza in ('tecla', 'cuadro_icono') else (160, 48)
    im = QImage(w + 32, h + 32, QImage.Format.Format_ARGB32)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    getattr(piel, pieza)(p, QRectF(16, 16, w, h), Estado(elegido=1.0 if elegido else 0.0, nivel=nivel, t=0.7))
    p.end()
    puntos = [im.pixelColor(x, y) for x in range(16 + w // 3, 16 + w * 2 // 3, 3) for y in range(16 + h // 3, 16 + h * 2 // 3, 3)]
    vistos = [c for c in puntos if c.alpha() > 200]
    if len(vistos) * 2 < len(puntos):
        return None
    return '#%02X%02X%02X' % tuple(sorted(f(c) for c in vistos)[len(vistos) // 2] for f in (QColor.red, QColor.green, QColor.blue))


def fondo_ventana():
    """El tono liso de una ventana secundaria (y de su barra de título): el del fondo de la página, que asoma alrededor de la pieza `dialogo`."""
    return str(AP.fondo[-1])


# -- los dibujos animados pequeños (go_motions, motions_inicio) ------------------------------------------------------------------------------
@lru_cache(maxsize=None)
def motion(c):
    """El color de un dibujo animado pequeño, en la familia de la apariencia: el verde, a `bien`; los azules, al acento; lo oscuro, al panel; lo claro, a la letra."""
    if AP is None:
        return c
    u = c.upper()
    ac2 = ap.legible(AP.acento2, [str(PIEL.panel)], 2.2)
    familia = {'#5CF2A8': ap.legible(AP.bien, [str(PIEL.panel)], 2.2), '#5B9BFF': ACENTO_LETRA, '#4FD8FF': ACENTO_LETRA, '#FFD166': ac2,
               '#C79BFF': ap.mezcla(ACENTO_LETRA, str(PIEL.texto), 0.40), '#B9A2FF': ap.mezcla(ACENTO_LETRA, str(PIEL.texto), 0.40), '#FF8AD8': ap.mezcla(ac2, ACENTO_LETRA, 0.5)}
    if u in familia:
        return familia[u]
    return _tc(c) if ap.luz(u) < 0.06 or (CLARA and ap.luz(u) > 0.5) else c
