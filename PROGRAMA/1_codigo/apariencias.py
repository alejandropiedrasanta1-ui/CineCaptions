# CineCaptions · By Cinema Productions
# 1_codigo/apariencias.py — v6.14: cada apariencia viste el programa ENTERO: colores, letra, formas y el fondo de todas las páginas.
"""
Pedido (2026-12-24): «Mete todo en la página de apariencia para que el usuario escoja el que le guste» y «Rediseña toda la interfaz y página con el estilo de
apariencia que escoja el usuario». La apariencia es la pref `go_estilo` (Ajustes › Apariencia): la misma que elige la animación del GO (go_vivo).

La idea que lo hace posible sin tocar los ~1.200 colores del código: los PANELES son siempre oscuros (el texto claro de siempre se lee igual) y lo que cambia de
verdad es el FONDO de las páginas (puede ser amarillo, naranja o azul vivo), el tono de los paneles, el acento, la letra de los títulos, lo redondas que son
las cosas y si todo es plano o tiene luz. tema.traductor() usa `panel` y `acento`; qt_kit, `radio`, `letra` y `plano`; el fondo de las páginas, `fondo` y `motivo`.

    actual()        la Apariencia en uso (se lee una vez, al arrancar: cambiarla pide reiniciar, como el tema)
    TODAS           {clave: Apariencia}; ORDEN, el de la galería. CLASICAS: las tres de antes, que siguen con «Fondo» y «Color de resaltado» de Ajustes
"""
import colorsys
from dataclasses import dataclass


def _canal(v):
    v /= 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def luz(c):
    """La luminancia de '#RRGGBB' (WCAG): 0 negro, 1 blanco."""
    r, g, b = rgb(c)
    return 0.2126 * _canal(r) + 0.7152 * _canal(g) + 0.0722 * _canal(b)


def contraste(a, b):
    x, y = luz(a), luz(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def mezcla(a, b, k):
    """El camino de `a` (k = 0) a `b` (k = 1)."""
    x, y = rgb(a), rgb(b)
    return '#%02X%02X%02X' % tuple(round(m + (n - m) * k) for m, n in zip(x, y))


def legible(c, fondos, minimo=4.5):
    """`c`, aclarado u oscurecido lo justo para leerse (contraste `minimo`) sobre TODOS esos fondos."""
    fondos = [fondos] if isinstance(fondos, str) else list(fondos)
    if min(contraste(c, f) for f in fondos) >= minimo:
        return c
    mejor, nota = c, 0.0
    h, l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in rgb(c)))
    for punta in (1.0, 0.0):                                              # (se mueve la luz, no el color: el rojo aclarado sigue siendo rojo)
        for i in range(1, 21):
            m = '#%02X%02X%02X' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l + (punta - l) * i / 20.0, s))
            q = min(contraste(m, f) for f in fondos)
            if q >= minimo:
                if nota < 100.0 - i:                                      # (la punta a la que se llega antes: el color cambia lo menos posible)
                    mejor, nota = m, 100.0 - i
                break
            if q > nota and nota < 50.0:
                mejor, nota = m, q
    return mejor


@dataclass(frozen=True)
class Apariencia:
    clave: str
    nombre: str                       # (español: se enseña con tr)
    fondo: tuple                      # de 2 a 4 colores, de arriba abajo, del fondo de las páginas
    panel: str                        # el color base de tarjetas y diálogos: de él salen las capas más claras, los bordes y los textos apagados
    acento: str                       # botones principales, lo elegido, los interruptores
    acento2: str                      # detalles: números, segundas marcas
    sobre_fondo: str                  # el texto que va directamente sobre el fondo de la página
    motivo: str                       # lo que se mueve en el fondo (fondos_apariencia.MOTIVOS)
    letra: str = ''                   # la de los títulos: '' = la de siempre; si no, una de vestido._LETRAS
    radio: float = 1.0                # × el redondeo de siempre
    plano: bool = False               # sin degradados, brillos ni sombras difusas: color liso y sombra dura
    borde: str = ''                   # color de los filos de las tarjetas ('' = sale del panel)
    animacion: str = ''               # clave de go_vivo; '' = una escena de estilos_inicio
    bien: str = ''                    # lo conectado, lo hecho, lo que va bien (el verde de siempre, en su familia)
    paginas: tuple = ()               # ((página, (colores)), …): páginas con su propio fondo (Fábrica cambia de color en cada una)

    @property
    def clasica(self):
        return not self.animacion

    @property
    def fondo_claro(self):
        """¿El texto que va directamente sobre la página es oscuro?"""
        return luz(self.sobre_fondo) < 0.2

    @property
    def _piel(self):
        import pieles
        return pieles.piel(self.clave)

    @property
    def sobre_acento(self):
        """El texto encima del acento: blanco si se lee; si no, lo más oscuro que tenga su piel."""
        if contraste('#FFFFFF', self.acento) >= 4.4 or self.clasica:
            return '#FFFFFF'
        return max((str(self._piel.texto), str(self._piel.panel), '#141414'), key=lambda c: contraste(c, self.acento))

    @property
    def acento_claro(self):
        """El acento como letra, icono o raya sobre un panel (se lee, sea el panel oscuro o claro)."""
        return legible(self.acento, [str(self._piel.panel), str(self._piel.panel2)])

    def fondo_de(self, pagina):
        return dict(self.paginas).get(pagina) or self.fondo


_A = (
    Apariencia('plano', 'Plano', ('#FFD45F', '#FFC93D'), '#1B2140', '#DB3A12', '#FFC93D', '#1B2140', 'rayos', 'clash', 1.5, True, animacion='plano', bien='#19D3E0'),
    Apariencia('agujero', 'Agujero negro', ('#030305', '#0A0706', '#1A0F05'), '#131017', '#FFC861', '#8FA8FF', '#FFF1D9', 'estrellas', 'clash', 1.0, borde='#5A4120', animacion='agujero', bien='#9DDCFF'),
    Apariencia('metal', 'Metal líquido', ('#F4693A', '#E9582B'), '#1C1211', '#FF7A45', '#FFD9C7', '#1A0E0A', 'gotas', 'clash', 1.7, borde='#6B4033', animacion='metal', bien='#FFD0B8'),
    Apariencia('enjambre', 'Enjambre', ('#0A0503', '#170B05', '#2A1206'), '#1C110A', '#FF8F2E', '#FFD27A', '#FFE6C7', 'brasas', 'clash', 1.0, borde='#5A3316', animacion='enjambre', bien='#FFD27A'),
    Apariencia('autopista', 'Autopista', ('#120A2C', '#3A1145', '#7A1F45'), '#211029', '#DC1F6A', '#FFB057', '#FFF0E2', 'horizonte', 'clash', 1.1, borde='#6A3570', animacion='autopista', bien='#FFC27A'),
    Apariencia('cristal', 'Cristal', ('#1A1918', '#242221', '#2E2B29'), '#242220', '#F6F2EC', '#8FD0FF', '#F6F2EC', 'destellos', 'clash', 0.7, borde='#55504C', animacion='cristal', bien='#7FE3C0'),
    Apariencia('astrolabio_vivo', 'Astrolabio vivo', ('#03110E', '#06201A', '#0A2C24'), '#0B211C', '#2BE3A0', '#E2B36B', '#EAFBF4', 'constelaciones', 'instrument', 1.0, borde='#7A5E36', animacion='astrolabio', bien='#2BE3A0'),
    Apariencia('garganta', 'Garganta', ('#B4483A', '#7E2226'), '#3A1018', '#FFB489', '#FFE3CF', '#FFF3E6', 'papel', 'clash', 1.8, True, animacion='garganta', bien='#FFD9A0'),
    Apariencia('helice', 'Hélice de cine', ('#0D0805', '#1C110A', '#33200F'), '#231811', '#F2CF3A', '#FFF0C9', '#FFF3DC', 'pelicula', 'anton', 0.7, borde='#6E5128', animacion='helice', bien='#F7E3A0'),
    Apariencia('fabrica', 'Fábrica de palabras', ('#3557F2', '#2643E0'), '#141C4A', '#FFD21F', '#FF6FAE', '#FFFFFF', 'globos', 'poppins', 2.0, True, animacion='fabrica', bien='#35E0A6',
               paginas=(('editor', ('#7A3DF2', '#6328DB')), ('efectos', ('#0A7F5D', '#066A4C')), ('sfx', ('#C93A14', '#B32F0C')))),
    # las tres de siempre: sus colores salen de tema.py (Fondo: Azul o Negro; Color de resaltado)
    Apariencia('nebulosa', 'Nebulosa', ('#050B18', '#0A1730'), '', '', '', '#FFFFFF', 'constelaciones'),
    Apariencia('astrolabio', 'Astrolabio', ('#050B18', '#0A1730'), '', '', '', '#FFFFFF', 'constelaciones'),
    Apariencia('proceso', 'Proceso', ('#050B18', '#0A1730'), '', '', '', '#FFFFFF', 'constelaciones'),
)
TODAS = {a.clave: a for a in _A}
CLASICAS = ('astrolabio', 'nebulosa', 'proceso')
ORDEN = tuple(a.clave for a in _A if a.animacion) + CLASICAS                 # (las diez nuevas, delante: son lo más vistoso)
DE_FABRICA = 'plano'                       # v6.14 (el usuario, 2026-12-25: «deja el estilo Plano por defecto activado»); antes, 'astrolabio'
_ACTUAL = {'v': None}


def actual():
    if _ACTUAL['v'] is None:
        clave = DE_FABRICA
        try:
            import json
            import tema
            clave = str(json.loads(tema.PREFS.read_text(encoding='utf-8')).get('go_estilo') or DE_FABRICA)
        except Exception:
            pass
        _ACTUAL['v'] = TODAS.get(clave) or TODAS[DE_FABRICA]
    return _ACTUAL['v']
