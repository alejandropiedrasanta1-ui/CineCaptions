# CineCaptions · By Cinema Productions
# 1_codigo/pieles/base.py — v6.14: las PIEZAS de la interfaz (tarjeta, botón, isla, interruptor…) que cada apariencia dibuja a su manera.
"""
El usuario (2026-12-24), con las diez apariencias ya teñidas: «aún no se ve bien, aún no cuadra la interfaz con el estilo escogido». Teñir no bastaba: las piezas
eran las mismas. Cada apariencia tiene ahora su Piel (pieles/<clave>.py) y qt_kit, la isla, los diálogos y las páginas le piden a ella cada pieza.

Todo son funciones de dibujo puras: (p, r, e) → pinta en `p` dentro de `r` (QRectF en px lógicos; lo que sobresalga, como mucho MARGEN px) y nada más: sin estado, sin
temporizadores, sin widgets. `e` (Estado) trae lo que pasa, siempre suavizado de 0 a 1. Lo caro (texturas, degradados grandes, ruido) se cachea por tamaño con
`placa()`. Menos de 0,3 ms por pieza normal y de 2 ms una tarjeta grande la primera vez.

Una pieza devuelve, si lleva texto encima, Tinta(color, dx, dy): de qué color va el texto y cuánto se mueve con ella (un botón que se hunde baja su letra).
"""
import math
from collections import OrderedDict, namedtuple
from dataclasses import dataclass, replace
from functools import lru_cache, wraps
from threading import Lock

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen

from pieles.recuerdo import anota

MARGEN = 14                                                # lo que una pieza puede salirse de su hueco (sombras, orejas, tiras)
Tinta = namedtuple('Tinta', 'color dx dy', defaults=(0.0, 0.0))


@dataclass
class Estado:
    encima: float = 0.0                                    # el ratón
    pulsado: float = 0.0
    elegido: float = 0.0                                   # la opción en uso, la pestaña activa, el interruptor encendido
    foco: float = 0.0                                      # el teclado
    activo: bool = True                                    # False = apagado (no se puede pulsar)
    t: float = 0.0                                         # segundos, para lo que se mueve (quieto si las animaciones están apagadas)
    semilla: int = 0                                       # distinta en cada pieza: para que dos tarjetas seguidas no salgan iguales (color, corte del papel…)
    nivel: int = 1                                         # 0 la página · 1 una tarjeta · 2 algo dentro de una tarjeta
    tipo: str = ''                                         # botones: 'primario', 'neutro', 'peligro', 'fantasma', 'exito'
                                                           # fichas: 'palabra' = una palabra del Corrector (sin adornos que parezcan un signo de puntuación)


def color(c, a=1.0):
    q = QColor(c)
    q.setAlphaF(max(0.0, min(1.0, q.alphaF() * a)))
    return q


def mezcla(a, b, u):
    a, b, u = QColor(a), QColor(b), max(0.0, min(1.0, u))
    return QColor.fromRgbF(*(max(0.0, min(1.0, x + (y - x) * u)) for x, y in zip(a.getRgbF(), b.getRgbF())))


def luz(c):
    """Luminancia relativa (WCAG) de un color."""
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in QColor(c).getRgbF()[:3]]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b):
    x, y = sorted((luz(a), luz(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def ruta(r, radio):
    s = QPainterPath()
    radio = min(radio, r.width() / 2, r.height() / 2)
    s.addRoundedRect(r, radio, radio)
    return s


def guarda_imagenes(tope_mb):
    """Como lru_cache, para funciones que devuelven un QImage, con el tope en MEMORIA y no en número: una placa de la ventana entera a escala 2 pesa 18 MB
    y 160 de esas llenaban el equipo. Salen primero las que llevan más sin usarse; la última siempre se queda."""
    def decora(f):
        hechas, peso, candado = OrderedDict(), [0], Lock()

        def cuenta(im):
            return im.sizeInBytes() if hasattr(im, 'sizeInBytes') else 0

        @wraps(f)
        def con_memoria(*a):
            with candado:                                      # (la transición se prepara en otro hilo: momentos.calentar)
                im = hechas.get(a)
                if im is not None:
                    hechas.move_to_end(a)
                    return im
            im = f(*a)
            with candado:
                if a not in hechas:
                    peso[0] += cuenta(im)
                hechas[a] = im
                while peso[0] > tope_mb * 1048576 and len(hechas) > 1:
                    peso[0] -= cuenta(hechas.popitem(last=False)[1])
            return im

        def cache_clear():
            hechas.clear()
            peso[0] = 0
        con_memoria.cache_clear = cache_clear
        con_memoria.megas = lambda: peso[0] / 1048576
        return con_memoria
    return decora


@guarda_imagenes(96)
@anota
def placa(pinta, w, h, dpr, *datos):
    """Una pieza cara, pintada una vez por tamaño: placa(funcion, w, h, dpr, …) llama a funcion(p, QRectF(0, 0, w, h), …) y guarda la imagen (w y h, enteros)."""
    m = MARGEN
    im = QImage(max(1, round((w + 2 * m) * dpr)), max(1, round((h + 2 * m) * dpr)), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(dpr)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    p.translate(m, m)
    pinta(p, QRectF(0, 0, w, h), *datos)
    p.end()
    return im


def poner_placa(p, r, pinta, *datos):
    im = placa(pinta, round(r.width()), round(r.height()), round(p.device().devicePixelRatioF(), 2), *datos)
    p.drawImage(QPointF(r.x() - MARGEN, r.y() - MARGEN), im)


def lamina_de_titulo(r, baja):
    """El hueco de la placa de un título, con `r` en su centro. Crece con la letra: con un margen fijo, en las ventanas grandes se cortaban la cola de la «j», el
    bloque y el reflejo (v6.15)."""
    x, y = (math.ceil(max(Piel.ESCENA_AIRE, r.height() * k + 10)) - MARGEN for k in (0.42, baja))
    return r.adjusted(-x, -y, x, y)


class Piel:
    """La de siempre. Cada apariencia hereda y cambia lo que la hace ella. Colores en `self.a` (apariencias.Apariencia)."""

    PANEL = PANEL2 = TEXTO = TEXTO2 = ''                   # superficie de tarjeta, la de dentro, texto y texto apagado: PUEDEN ser claros (papel, blanco, crema)
    RADIO, RADIO_BOTON = 16.0, 11.0

    def __init__(self, a):
        self.a = a
        self.panel = self.PANEL or a.panel
        self.panel2 = self.PANEL2 or mezcla(self.panel, '#FFFFFF', 0.07).name()
        self.texto = self.TEXTO or ('#FFFFFF' if luz(self.panel) < 0.35 else '#141414')
        self.texto2 = self.TEXTO2 or mezcla(self.texto, self.panel, 0.36).name()

    def sobre(self, fondo):
        """Texto sobre ese relleno, el que más contraste dé."""
        return max((self.texto, '#FFFFFF', '#141414'), key=lambda c: contraste(c, fondo))

    # ---- superficies
    def tarjeta(self, p, r, e):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mezcla(self.panel if e.nivel < 2 else self.panel2, self.a.acento, 0.05 * e.encima))
        p.drawPath(ruta(r, self.RADIO))
        if e.elegido > 0.01:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color(self.a.acento, e.elegido), 2.2))
            p.drawPath(ruta(r.adjusted(1, 1, -1, -1), self.RADIO - 1))
        return Tinta(self.texto)

    def dialogo(self, p, r, e):
        """El fondo de una ventana suelta o de Ajustes."""
        return self.tarjeta(p, r, e)

    def marco_video(self, p, r, e):
        """El marco de una tarjeta con vídeo o póster (carrusel de estilos, móvil del Corrector, vistas de Efectos). El vídeo ya está pintado: solo lo de encima
        y lo de fuera. `recorte_video(r)` dice con qué forma se recorta."""
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color(self.a.acento if e.elegido > 0.5 else self.a.borde or self.panel2, 0.4 + 0.6 * e.elegido), 1.2 + 1.8 * e.elegido))
        p.drawPath(self.recorte_video(r))

    def recorte_video(self, r):
        return ruta(r, self.RADIO)

    # ---- controles
    def boton(self, p, r, e):
        c = {'primario': self.a.acento, 'peligro': '#E5484D', 'exito': self.a.acento2, 'fantasma': '#00000000'}.get(e.tipo, self.panel2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color(mezcla(c, '#FFFFFF', 0.10 * e.encima - 0.0), 1.0 if e.activo else 0.45))
        p.drawPath(ruta(r, self.RADIO_BOTON))
        return Tinta(self.sobre(c) if e.tipo != 'fantasma' else self.texto, 0.0, 1.0 * e.pulsado)

    def chip(self, p, r, e):
        p.setPen(QPen(color(self.a.acento if e.elegido > 0.5 else self.texto2, 0.5), 1.0))
        p.setBrush(color(self.panel2, 0.9))
        p.drawPath(ruta(r, r.height() / 2))
        return Tinta(self.texto)

    def interruptor(self, p, r, e):
        """e.elegido: 0 apagado, 1 encendido, con los valores de en medio mientras corre."""
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mezcla(self.panel2, self.a.acento, e.elegido))
        p.drawPath(ruta(r, r.height() / 2))
        d = r.height() - 6
        p.setBrush(QColor('#FFFFFF'))
        p.drawEllipse(QRectF(r.x() + 3 + (r.width() - d - 6) * e.elegido, r.y() + 3, d, d))

    def deslizador(self, p, r, e, v):
        y = r.center().y()
        p.setPen(Qt.PenStyle.NoPen)
        for x1, c in ((r.right(), self.panel2), (r.x() + r.width() * v, self.a.acento)):
            p.setBrush(QColor(c))
            p.drawRoundedRect(QRectF(r.x(), y - 3, x1 - r.x(), 6), 3, 3)
        p.setBrush(QColor('#FFFFFF'))
        p.drawEllipse(QPointF(r.x() + r.width() * v, y), 8 + 2 * e.encima, 8 + 2 * e.encima)

    def campo(self, p, r, e):
        p.setPen(QPen(color(self.a.acento if e.foco > 0.5 else self.texto2, 0.35 + 0.65 * e.foco), 1.0 + e.foco))
        p.setBrush(QColor(self.panel2))
        p.drawPath(ruta(r, self.RADIO_BOTON))
        return Tinta(self.texto)

    def casilla(self, p, r, e):
        p.setPen(QPen(QColor(self.a.acento), 1.6))
        p.setBrush(color(self.a.acento, e.elegido))
        p.drawPath(ruta(r, 5))

    # (v6.14, añadido al enganchar las pieles: con lo de siempre funcionan; quien quiera, las redefine)
    AIRE_TEXTO = 0                                         # px que hay que dejar libres a los lados del texto de un botón (lados inclinados, perforaciones…)
    MUEVE = ()                                             # piezas que se mueven solas en reposo con e.t ('isla_activa', 'casilla'…): la interfaz las repinta a 20/s. Pocas y pequeñas

    def redonda(self, p, r, e):
        """La casilla redonda (una opción de varias)."""
        p.setPen(QPen(QColor(self.a.acento), 1.6))
        p.setBrush(QColor(self.panel2))
        p.drawEllipse(r.adjusted(1, 1, -1, -1))
        if e.elegido > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(self.a.acento))
            d = r.width() * 0.27 * e.elegido
            p.drawEllipse(r.center(), d, d)

    def riel(self, p, r, e):
        """El fondo de un selector de varias opciones seguidas («Errores | Información»). La elegida la pinta `isla_activa`. Devuelve la tinta de las que no."""
        self.campo(p, r, Estado(nivel=2, semilla=e.semilla))
        return Tinta(self.texto2)

    def opcion(self, p, r, e):
        """Una fila de un menú o de una lista: `encima` con el ratón, `elegido` la que está en uso. Va sobre un diálogo o una tarjeta."""
        if e.elegido > 0.01:
            return self.isla_activa(p, r, e)
        if e.encima > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color(self.texto, 0.10 * e.encima))
            p.drawPath(ruta(r, self.RADIO_BOTON))
        return Tinta(self.texto if e.activo else self.texto2)

    def barra(self, p, r, v):
        """Una barra de progreso o de desplazamiento."""
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.panel2))
        p.drawPath(ruta(r, r.height() / 2))
        if v > 0:
            p.setBrush(QColor(self.a.acento))
            p.drawPath(ruta(QRectF(r.x(), r.y(), max(r.height(), r.width() * v), r.height()), r.height() / 2))

    # ---- navegación
    def isla(self, p, r, e):
        """La cápsula del menú de arriba (también la de los controles de la ventana)."""
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.panel))
        p.drawPath(ruta(r, r.height() / 2))
        return Tinta(self.texto)

    def isla_activa(self, p, r, e):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.a.acento))
        p.drawPath(ruta(r, r.height() / 2))
        return Tinta(self.sobre(self.a.acento))

    def pestana_activa(self, p, r, e):
        """La marca de la pestaña elegida: `r` es la pestaña entera."""
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.a.acento))
        p.drawRoundedRect(QRectF(r.x(), r.bottom() - 3, r.width(), 3), 1.5, 1.5)
        return Tinta(self.texto)

    # ---- carácter
    def cuadro_icono(self, p, r, e):
        """El cuadrito de detrás de un icono en una fila. Devuelve el color del icono."""
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color(self.a.acento, 0.16))
        p.drawPath(ruta(r, 10))
        return Tinta(self.a.acento)

    def separador(self, p, r):
        """Entre dos filas de una tarjeta: `r` tiene 1-3 px de alto."""
        p.fillRect(r, color(self.texto2, 0.25))

    def adorno(self, p, r, e):
        """Un detalle propio en una esquina de una tarjeta grande o de un diálogo (una tira, un remache, un recorte…). Discreto; por defecto, nada."""

    def vacio(self, p, r, e):
        """La ilustración de una pantalla sin contenido (sin proyectos, sin vídeo, sin errores): el personaje o la escena de esa apariencia, en movimiento con e.t."""

    # ---- el Escenario (v6.14: el usuario eligió la propuesta C, «Escenario»: como Inicio, un protagonista en el centro sobre el objeto del GO y las opciones flotando
    #      alrededor). Aquí SÍ se puede ir a lo grande: son una o dos piezas por página y se cachean con placa().
    ESCENA_AIRE = 60                                       # lo que estas piezas pueden salirse de su hueco (sombras, anillos, rayos)
    TITULO_BAJA = 0.42                                     # lo que puede salirse un título, en alturas suyas (medido con los nombres de los 13 idiomas)
    AIRE_NOMBRE = (0, 5, 3)                                # px libres del nombre de una tarjeta flotante: encima (el marco de la foto), a los lados y debajo (su canto)

    def pedestal(self, p, r, e):
        """El objeto del GO de esta apariencia, SIN las letras, en el cuadrado `r`: el video se pone de pie delante. Su centro queda tapado: el carácter va en el borde."""
        d = r.width()
        p.setPen(Qt.PenStyle.NoPen)
        for c, y, k in (('#DDE3F5', 0.04, 1.0), ('#FFFFFF', 0.0, 1.0), (mezcla(self.a.acento, '#000000', 0.28), 0.04, 0.886), (self.a.acento, 0.0, 0.886)):
            p.setBrush(QColor(c))
            p.drawEllipse(r.center() + QPointF(0, d * y), d * k / 2, d * k / 2)

    def carta(self, p, r, e):
        """Una opción flotando: un marco con su nombre debajo. La imagen va en `hueco_carta(r)` y el nombre, en lo que queda; el giro lo pone la página."""
        return self.tarjeta(p, r, e)

    def hueco_carta(self, r):
        m = max(6.0, r.width() * 0.055)
        return QRectF(r.x() + m, r.y() + m, r.width() - 2 * m, r.height() - 2 * m - max(26.0, r.height() * 0.15))

    def cupula(self, p, r, e, lineas, fuente):
        """El botón grande y único de la página («Todo por ti», «Generar»): el hermano pequeño del GO, redondo, con su texto. e.elegido: puesto."""
        d = r.width()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFFFFF'))
        p.drawEllipse(r)
        c, k = r.center() - QPointF(0, d * 0.035 * (1 - e.pulsado)), d * 0.42
        p.setBrush(mezcla(self.a.acento, '#000000', 0.28))
        p.drawEllipse(r.center() + QPointF(0, d * 0.045), k, k)
        p.setBrush(mezcla(self.a.acento, '#FFFFFF', 0.10 * e.encima))
        p.drawEllipse(c, k, k)
        p.setPen(QColor(self.sobre(self.a.acento)))
        p.setFont(fuente)
        alto = fuente.pixelSize() * 0.95
        for i, l in enumerate(lineas):
            p.drawText(QRectF(r.x(), c.y() + (i - len(lineas) / 2) * alto - alto, d, alto * 3), Qt.AlignmentFlag.AlignCenter, l)

    def tecla(self, p, r, e):
        """Un botón redondo con solo un icono (las secciones del muelle, luz, sonido y zoom junto al video). Devuelve el color del icono."""
        c = self.a.acento if e.elegido > 0.5 else self.panel2
        k = r.width() / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mezcla(c, '#000000', 0.35))
        p.drawEllipse(r.center() + QPointF(0, k * 0.16), k, k)
        p.setBrush(mezcla(c, '#FFFFFF', 0.12 * e.encima))
        p.drawEllipse(r.center() + QPointF(0, k * 0.12 * e.pulsado), k, k)
        return Tinta(self.sobre(c), 0.0, k * 0.12 * e.pulsado)

    def muelle(self, p, r, e):
        """La barra de abajo (secciones, modos): lleva encima piezas `tecla` y `opcion`."""
        return self.isla(p, r, e)

    def titulo(self, p, r, texto, fuente, e):
        """La palabra gigante de la página, centrada en `r`, por delante del video: tiene que leerse sobre el video Y sobre el pedestal (contorno grueso, bloque…)."""
        s = QPainterPath()
        s.setFillRule(Qt.FillRule.WindingFill)             # (las letras variables se pisan a sí mismas: sin esto salen agujeros)
        from PySide6.QtGui import QFontMetricsF
        fm = QFontMetricsF(fuente)
        s.addText(QPointF(r.center().x() - fm.horizontalAdvance(texto) / 2, r.center().y() + fm.capHeight() / 2), fuente, texto)
        borde = self.a.panel if luz(self.a.panel) < 0.2 else '#141414'
        p.setPen(QPen(QColor(borde), fuente.pixelSize() * 0.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(QColor(borde))
        p.drawPath(s)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFFFFF'))
        p.drawPath(s)

    # ---- los momentos grandes (el usuario, 2026-12-24: «más motion graphics, más impactantes»). Se pintan en una capa por encima de la ventana entera; `u` va de 0 a 1
    #      ya con el tiempo lineal (la curva la pone cada piel). Menos de 4 ms por cuadro a 1360×860.
    DUR_TRANSICION, DUR_GOLPE, DUR_LOGRADO = 0.62, 0.55, 1.8

    def transicion(self, p, r, u, sentido, titulo, fuente):
        """El cambio de página: entra (0 → 0,45), TAPA `r` entera sin rendijas (0,45 → 0,55: ahí debajo se cambia la página) y sale (0,55 → 1). `sentido`: 1 si se va a una
        página de la derecha, -1 a la izquierda. `titulo`: el nombre de la página, en letra gigante con `fuente` (QFont ya elegida; el tamaño lo pone la piel)."""
        k = min(1.0, u / 0.45) if u < 0.5 else 1 - max(0.0, (u - 0.55) / 0.45)
        p.fillRect(r, color(self.a.fondo[0], k * k * (3 - 2 * k)))

    def golpe(self, p, centro, u, tam, semilla=0):
        """El estallido al elegir una opción o pulsar un botón grande: sale de `centro` y llega como mucho a `tam` px. No tapa el texto más de un instante."""
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color(self.a.acento, 1 - u), 5 * (1 - u) + 0.5))
        p.drawEllipse(centro, tam * (1 - (1 - u) ** 3), tam * (1 - (1 - u) ** 3))

    def cargando(self, p, r, e, v=None):
        """Mientras algo trabaja, dentro de `r`: v = 0..1 si se sabe cuánto lleva, None si no. Vive de e.t."""
        self.barra(p, QRectF(r.x(), r.center().y() - 4, r.width(), 8), (e.t * 0.5) % 1.0 if v is None else v)

    def logrado(self, p, r, u):
        """La celebración al terminar algo importante, sobre la ventana entera: a los 0,35 está en lo más alto y a 1 no queda nada."""


# ------------------------------------------------------------------------------------------------ un solo color de superficie
@lru_cache(maxsize=256)
def _iguales(piel, nombre, w, h, nivel):
    """Las semillas (0 a 11) con las que esa pieza sale del color del panel: solo cambia el detalle. Se mira dibujándolas en pequeño."""
    vistas = []
    for s in range(12):
        im = QImage(w + 2 * MARGEN, h + 2 * MARGEN, QImage.Format.Format_ARGB32_Premultiplied)
        im.fill(Qt.GlobalColor.transparent)
        p = QPainter(im)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        piel._sin_filtro[nombre](p, QRectF(MARGEN, MARGEN, w, h), Estado(semilla=s, nivel=nivel))
        p.end()
        puntos = [im.pixelColor(MARGEN + int(w * x), MARGEN + int(h * y)) for x in (0.2, 0.35, 0.5, 0.65, 0.8) for y in (0.3, 0.45, 0.6)]
        vistas.append(sorted((c.red(), c.green(), c.blue()) for c in puntos)[len(puntos) // 2])
    panel = QColor(piel.panel if nivel < 2 else piel.panel2)
    lejos = [abs(a - panel.red()) + abs(b - panel.green()) + abs(c - panel.blue()) for a, b, c in vistas]
    return tuple(s for s in range(12) if lejos[s] <= min(lejos) + 18)


CON_CUERPO = ('tarjeta', 'dialogo', 'boton', 'chip', 'interruptor', 'casilla', 'isla', 'isla_activa', 'pestana_activa', 'pedestal', 'carta', 'tecla', 'muelle', 'cuadro_icono', 'titulo', 'deslizador')


def sin_migajas(piel):
    """Una pieza que aún no tiene sitio (la ventana se está armando: 0 a 9 puntos) no se dibuja: varias pieles dividen por su ancho o su alto y la página
    entera dejaba de pintarse con un ZeroDivisionError (visto en un Mac Intel; seis de las diez lo tenían)."""
    for nombre in CON_CUERPO:
        def cabe(p, r, *resto, _f=getattr(piel, nombre), _m=2 if nombre == 'deslizador' else 10, _t=nombre == 'titulo', **mas):
            if r.width() < _m or r.height() < _m or (_t and not resto[0].strip()):
                return Tinta(piel.texto)
            return _f(p, r, *resto, **mas)
        setattr(piel, nombre, cabe)
    return piel


def una_superficie(piel):
    """El usuario (2026-12-24): «no cuadra». Tres colores por página: el fondo, UN color de superficie y el acento. `semilla` ya no cambia el color de una pieza."""
    piel._sin_filtro = {}
    if piel.a.clave == 'autopista' and not piel.AIRE_TEXTO:
        piel.AIRE_TEXTO = 12                               # (sus lados van inclinados)
    for nombre in ('tarjeta', 'chip', 'cuadro_icono'):
        piel._sin_filtro[nombre] = getattr(piel, nombre)

        def igual(p, r, e, _n=nombre):
            w = 120 if r.width() < 200 else 320 if r.width() < 430 else 480
            h = 40 if r.height() < 60 else 110 if r.height() < 150 else 200
            buenas = _iguales(piel, _n, min(w, max(24, int(r.width()))) if _n != 'tarjeta' else w, h if _n == 'tarjeta' else max(20, min(60, int(r.height() / 8) * 8)), e.nivel)
            return piel._sin_filtro[_n](p, r, replace(e, semilla=buenas[e.semilla % len(buenas)]))
        setattr(piel, nombre, igual)
    return piel
