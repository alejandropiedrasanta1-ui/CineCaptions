# CineCaptions · By Cinema Productions
# 1_codigo/escena_lienzo.py — v6.14: el lienzo del «Escenario»: un solo widget con piezas que vuelan, giran, crecen y flotan; cada una la dibuja la piel.
"""
escena_lienzo.py  (v6.14)
-------------------------
El usuario eligió la propuesta C, «Escenario», entre tres de página entera, y «más motion graphics, más impactantes». La composición está en escenario_ui.Escenario;
aquí, con qué se hace.

`Escena` es el widget de la página y lo pinta todo. Las piezas no son widgets, sino objetos con su sitio (`r`, `giro`) y su `capa`: una carta puede volar por delante de
todo y girar sin que nada se recoloque. Lo que se pulsa lleva encima un botón invisible de verdad (`_Toque`): ratón, Tab, Intro, flechas y lector de pantalla.

    esc.colocar = funcion(ancho, alto)  da su sitio a cada pieza (se llama al cambiar de tamaño); esc.k = la escala (1 a 1360×860)
    Pieza(esc, nombre, pulsar)          .r QRectF · .giro · .capa · .ver(si) · .meta('elegido', 1) · .venir(desde, espera, dura, curva) · .irse(hacia, …) · .bota()
      PiezaPedestal                     el objeto del GO. .fiesta(s): sus luces corren un rato · .luz(0..1): sección apagada
      PiezaVideo                        el vídeo de pie. .poner(Ficha) · .foto(op): ya con su marco, para los vuelos
      PiezaCarta(esc, Ficha, i, pulsar)      una opción flotando: se endereza, crece y se reproduce al señalarla
      Vuelo(esc, de, a, …)              de un sitio a otro, fundiéndose lo que era en lo que va a ser
      PiezaTitulo                       la palabra gigante. .poner(texto): se va la de antes y entra letra a letra
      PiezaMuelle                       la barra de abajo. .teclas = [PiezaTecla | PiezaTexto…] · .marcar(pieza)
      PiezaTecla(esc, dibujo, nombre, pulsar)    redonda, con un dibujo de motions_opciones. .insignia = '3' · .punto = True · .color · .avance
      PiezaTexto(esc, nombre, pulsar)   «Solo captions» en el muelle: la pastilla se desliza hasta la elegida
      PiezaInterruptor · PiezaChapa     «Modo PRO» con su interruptor (en el muelle) · la palomita de la que está en uso
      PiezaPalanca · PiezaLetrero · PiezaCupula · PiezaTodo      el interruptor, el nombre de la opción en uso, el botón grande y «Todo por ti»

Movimiento: lo que viaja o responde al dedo, con ui.motor_resortes (60/s, solo mientras algo se mueve); en reposo, opciones_ui.reloj(): el vídeo y las cartas, que flotan
por turnos. Parado si no se ve. Con «reducir animaciones», todo en su sitio desde el principio.
"""
import math
import time
import weakref
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QFontMetricsF, QImage, QPainter, QPen, QPixmap, QTransform
from PySide6.QtWidgets import QAbstractButton, QApplication, QWidget

import motions_opciones as mo
import movimiento as mov
import opciones_ui
import qt_kit as ui
import vestido
from pieles.base import Estado, Tinta, color, contraste, luz, mezcla, ruta
from qt_kit import QColorReal as QColor
from qt_kit import tr

def _piel():
    """La de la apariencia; con las tres de siempre, que no tienen, la de cristal (pieles/clasica.py): solo la usan las pantallas que nacieron aquí."""
    if vestido.PIEL is not None:
        return vestido.PIEL
    from pieles.clasica import clasica
    return clasica()


PIEL = _piel()
SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing
AIRE = float(PIEL.ESCENA_AIRE)
CRECE = 1.24                                               # lo que crece la carta señalada (su imagen se guarda ya a ese tamaño: nunca borrosa)
ICONO = 0.62                                               # el dibujo dentro de una tecla


# ======================================================================================================================== curvas
lim = mov.lim


def atras(x, s=1.35):
    """Llega pasándose un poco y encaja."""
    x = lim(x) - 1.0
    return x * x * ((s + 1.0) * x + s) + 1.0


def atras_mucho(x):
    return atras(x, 2.4)


def cae(x):
    return lim(x) ** 2.4


def entre(a, b, u):
    return a + (b - a) * u


# ======================================================================================================================== letras y dibujos que comparten las piezas sueltas
def letra(px, peso='negrita'):
    return ui.fuente(max(7, px), peso=peso)


def gigante(px):
    return ui.fuente(max(7, px), peso='extra')


def que_quepa(texto, px, ancho, peso='extra'):
    """La letra de ese tamaño, o la mayor en la que `texto` quepa en `ancho`."""
    f = ui.fuente(px, peso=peso)
    while f.pixelSize() > 10 and QFontMetricsF(f).horizontalAdvance(texto) > ancho:
        f.setPixelSize(f.pixelSize() - 1)
    return f


def que_llene(texto, ancho, alto):
    """La letra de título que llena `ancho` sin que sus mayúsculas pasen de `alto`: las estrechas (Anton) salen mucho más grandes que las anchas (Clash)."""
    f = gigante(100)
    fm = QFontMetricsF(f)
    px = min(ancho / max(1.0, fm.horizontalAdvance(texto)), alto / max(1.0, fm.capHeight())) * 100.0
    return gigante(int(px))


@lru_cache(maxsize=1)
def estrecha():
    """Cuánto más alta puede ir la palabra gigante si la letra de la apariencia es estrecha (1, si es ancha)."""
    fm = QFontMetricsF(gigante(100))
    return max(1.0, min(1.38, 5.2 * fm.capHeight() / max(1.0, fm.horizontalAdvance('Gancho'))))


def lamina(w, h, dpr, pinta):
    """Un QPixmap con lo que pinte `pinta(p)`."""
    pm = QPixmap(max(1, math.ceil(w * dpr)), max(1, math.ceil(h * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHints(SUAVE)
    pinta(p)
    p.end()
    return pm


@lru_cache(maxsize=256)
def sale(pieza, w, h):
    """Lo que esa pieza de la piel se sale de verdad de un hueco de w×h (sombras, chapas, brillos), en su peor estado: se repinta eso y no un margen a ojo."""
    f = {'cupula': lambda p, r, e: PIEL.cupula(p, r, e, ['A'], letra(20)), 'marco_video': lambda p, r, e: _marco(p, r)}.get(pieza) or getattr(PIEL, pieza)
    m, peor = int(AIRE), 2
    for e in (Estado(t=0.7),) if pieza in ('muelle', 'chip', 'marco_video') else (Estado(t=0.7), Estado(encima=1.0, t=0.7), Estado(pulsado=1.0, encima=1.0, t=0.7), Estado(elegido=1.0, t=0.7)):
        im = lamina(w + 2 * m, h + 2 * m, 1.0, lambda p: f(p, QRectF(m, m, w, h), e)).toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        a = np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), im.bytesPerLine())[:, 3:im.width() * 4:4] > 3      # (también lo que apenas se ve: un halo cortado se nota)
        x, y = np.flatnonzero(a.any(0)), np.flatnonzero(a.any(1))
        if len(x):
            peor = max(peor, m - int(x[0]), m - int(y[0]), int(x[-1]) + 1 - m - w, int(y[-1]) + 1 - m - h)
    return min(m, peor) + 1


def _marco(p, r):
    """El marco del protagonista: el de los demás, derecho (con el del elegido se perdía sobre el pedestal, que es del mismo color)."""
    PIEL.marco_video(p, r, Estado(encima=0.5, semilla=1, t=0.7))


def anillo(p, r, f, redonda=False):
    """El foco del teclado: el mismo en todas las pieles, para que no haya duda."""
    if f <= 0.02:
        return
    m = 4.0
    s = ruta(r.adjusted(-m, -m, m, m), min(r.width(), r.height()) / 2 + m if redonda else 18)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for g, c in ((6.0, '#101426'), (2.6, '#FFFFFF')):
        p.setPen(QPen(color(c, lim(f)), g))
        p.drawPath(s)


def cubrir(p, r, img):
    """La imagen llena `r` sin deformarse (se recorta lo que sobra)."""
    if img is None or img.isNull() or r.width() < 1 or r.height() < 1:
        return
    W, H = img.width(), img.height()
    e = max(r.width() / W, r.height() / H)
    w, h = r.width() / e, r.height() / e
    p.drawImage(r, img, QRectF((W - w) / 2, (H - h) / 2, w, h))


class Ficha:
    """Lo que se elige: `jpg` (o la `imagen` ya leída) y `mp4`; un `dibujo` de motions_opciones; o `pinta(p, r, t)`, t = None quieto."""
    __slots__ = ('id', 'nombre', 'jpg', 'mp4', 'dibujo', 'imagen', 'pinta')

    def __init__(self, id, nombre, jpg=None, mp4=None, dibujo='', imagen=None, pinta=None):
        self.id, self.nombre, self.jpg, self.mp4, self.dibujo, self.imagen, self.pinta = id, nombre, str(jpg) if jpg else '', str(mp4) if mp4 else '', dibujo, imagen, pinta

    def poster(self):
        if self.imagen is not None:
            return self.imagen
        if not self.jpg:
            return None
        import vistas_slider
        im = vistas_slider.imagen_de(self.jpg)
        return None if im.isNull() else im


def pintar_opcion(p, r, op, img=None, t=None):
    """Lo que hay dentro del marco: el cuadro del vídeo, el póster o el dibujo."""
    if op.pinta is not None:
        op.pinta(p, r, t)
        return
    img = img if img is not None else op.poster()
    if img is not None:
        cubrir(p, r, img)
        return
    p.fillRect(r, QColor(PIEL.panel2))
    if op.dibujo:
        l = min(r.width(), r.height()) * 0.74
        mo.dibujar(p, op.dibujo, QRectF(r.center().x() - l / 2, r.center().y() - l / 2, l, l), mo.quieto(op.dibujo) if t is None else t, mo.segun_tinta(PIEL.texto))


# ======================================================================================================================== el movimiento
class Pose:
    __slots__ = ('x', 'y', 'e', 'g', 'a')

    def __init__(self, x, y, e=1.0, g=0.0, a=1.0):
        self.x, self.y, self.e, self.g, self.a = x, y, e, g, a


class _Viaje:
    """De una pose a la de reposo (ida), o de la de reposo a otra (vuelta: ahí desaparece)."""

    def __init__(self, otra, t0, dura, curva, arco, ida, al_acabar):
        self.otra, self.t0, self.dura, self.curva, self.arco, self.ida, self.al_acabar = otra, t0, max(0.01, dura), curva, arco, ida, al_acabar

    def en(self, q, t):
        u = lim((t - self.t0) / self.dura)
        k, o = self.curva(u), self.otra
        a, b = (o, q) if self.ida else (q, o)
        s = math.sin(math.pi * u)
        va = entre(o.a, q.a, min(1.0, u * 9.0)) if self.ida else entre(q.a, o.a, lim((u - 0.45) / 0.55))
        return Pose(entre(a.x, b.x, k) + self.arco[0] * s, entre(a.y, b.y, k) + self.arco[1] * s, max(0.001, entre(a.e, b.e, k)), entre(a.g, b.g, k), va)


_PREVIO = [None]                                           # quién tenía el foco (referencia débil)


def _sigue_foco(_viejo, nuevo):
    _PREVIO[0] = weakref.ref(nuevo) if nuevo is not None else None


def con_teclado(motivo):
    """¿Llegó el foco con el teclado? Al esconderse quien lo tenía, Qt lo pasa al siguiente como si se hubiera pulsado Tab: eso no cuenta."""
    antes = _PREVIO[0]() if _PREVIO[0] is not None else None
    if _PREVIO[0] is not None and (antes is None or not ui.vivo(antes) or not antes.isVisible()):
        return False
    return motivo in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ShortcutFocusReason, Qt.FocusReason.OtherFocusReason)


# ======================================================================================================================== el botón invisible
class _Toque(QAbstractButton):
    """Encima de cada pieza que se pulsa: no pinta nada; pone el ratón, el foco, el nombre y el papel de botón."""

    def __init__(self, pieza):
        super().__init__(pieza.escena)
        self.pieza, self.teclado = pieza, False
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setText(pieza.nombre)
        self.setAccessibleName(pieza.nombre)
        self.clicked.connect(pieza._pulsada)
        self.setUpdatesEnabled(False)                      # (no pinta nada: que Qt no pase por él en cada cuadro de lo que tiene debajo)

    def paintEvent(self, _e):
        pass

    def hitButton(self, q):
        return self.pieza.dentro(QPointF(self.mapToParent(q)))

    def enterEvent(self, e):
        self.pieza.senalar(True)

    def leaveEvent(self, e):
        self.pieza.senalar(False)

    def mousePressEvent(self, e):
        self.pieza.escena._dedo_baja(e)
        super().mousePressEvent(e)
        if self.isDown():
            self.pieza.meta('pulsado', 1.0)
        elif e.button() == Qt.MouseButton.LeftButton:
            e.accept()                                     # (en la esquina vacía de una carta torcida se puede arrastrar, no pulsar)

    def mouseMoveEvent(self, e):
        if self.pieza.escena._dedo_mueve(e):
            if self.isDown():
                self.setDown(False)
                self.pieza.meta('pulsado', 0.0)
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        self.pieza.meta('pulsado', 0.0)
        if self.pieza.escena._dedo_sube():
            self.setDown(False)
            return
        super().mouseReleaseEvent(e)

    def focusInEvent(self, e):
        self.teclado = con_teclado(e.reason()) and time.perf_counter() - self.pieza.escena.mostrada > 0.6      # (al abrir la página, Qt le da el foco a la primera)
        self.pieza.enfocar(self.teclado)
        super().focusInEvent(e)

    def focusOutEvent(self, e):
        self.teclado = False
        self.pieza.enfocar(False)
        super().focusOutEvent(e)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        elif e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            self.pieza.escena.flecha(self.pieza, e.key())
        else:
            super().keyPressEvent(e)


# ======================================================================================================================== una pieza
class Pieza:
    CAPA = 10
    ENCIMA = 0.0                                           # lo que crece señalada
    MARCABLE = False
    PEREZOSA = False                                       # con Escena.perezosa: puede volar con su dibujo de antes, estirado (sin letra: se notaría)

    def __init__(self, escena, nombre='', pulsar=None):
        self.escena, self.nombre, self.al_pulsar = escena, nombre, pulsar
        self.r, self.giro, self.capa, self.visible, self.activo = QRectF(), 0.0, self.CAPA, True, True
        self.semilla, self.zona, self.flota = 0, QRect(), None
        self.v = {'encima': ui.Resorte(0.0, 330.0, 27.0), 'pulsado': ui.Resorte(0.0, 700.0, 34.0), 'elegido': ui.Resorte(0.0, 260.0, 21.0), 'foco': ui.Resorte(0.0, 420.0, 40.0),
                  'golpe': ui.Resorte(0.0, 420.0, 15.0)}
        self._viaje, self._pm, self._andan = None, {}, set()
        self.dx = self.dy = self.dg = 0.0                  # lo que flota
        self.toque = None
        escena.agregar(self)
        if pulsar is not None:
            self.toque = _Toque(self)
            self.toque.setCheckable(self.MARCABLE)

    # -- órdenes
    def meta(self, que, valor):
        s = self.v[que]
        if que == 'elegido' and self.toque is not None and self.MARCABLE:
            self.toque.setChecked(valor > 0.5)
        if s.objetivo == valor and que not in self._andan and s.x == valor:
            return
        s.objetivo = float(valor)
        if mov.quieto() or not self.escena.isVisible():
            s.poner(valor)
            self.ensucia()
        else:
            self._andan.add(que)
            self.escena.mover(self)

    def bota(self, fuerza=1.0):
        """Un golpe: crece (o se aplasta, con fuerza negativa) y encaja."""
        if not mov.quieto() and self.escena.isVisible():
            self.v['golpe'].v += 6.0 * fuerza
            self._andan.add('golpe')
            self.escena.mover(self)

    def senalar(self, si):
        self.meta('encima', 1.0 if si and self.activo else 0.0)

    def enfocar(self, si):
        self.meta('foco', 1.0 if si else 0.0)

    def _pulsada(self):
        if self.MARCABLE and self.toque is not None:       # (marcada o no lo dice la página, no el clic)
            self.toque.setChecked(self.v['elegido'].objetivo > 0.5)
        if self.activo and self.al_pulsar is not None:
            self.al_pulsar()

    def ver(self, si):
        if bool(si) != self.visible:
            self.visible = bool(si)
            self.colocada()

    def poner_nombre(self, nombre):
        self.nombre = nombre
        if self.toque is not None:
            self.toque.setText(nombre)
            self.toque.setAccessibleName(nombre)

    def poner_activo(self, si):
        if bool(si) != self.activo:
            self.activo = bool(si)
            if self.toque is not None:
                self.toque.setEnabled(self.activo)
            self.ensucia()

    def venir(self, desde, espera=0.0, dura=0.4, curva=atras, arco=(0.0, 0.0), al_acabar=None):
        self._viajar(_Viaje(desde, self.escena.t + espera, dura, curva, arco, True, al_acabar))

    def irse(self, hacia, espera=0.0, dura=0.2, curva=cae, arco=(0.0, 0.0), al_acabar=None):
        self._viajar(_Viaje(hacia, self.escena.t + espera, dura, curva, arco, False, al_acabar))

    def _viajar(self, v):
        if mov.quieto() or not self.escena.isVisible():
            self._viaje = None
            self._llegar(v)
            self.ensucia()
            return
        self._viaje = v
        self.ensucia()
        self.escena.mover(self)

    def _llegar(self, v):
        if not v.ida:
            self.visible = False
            self.colocada()
        if v.al_acabar is not None:
            v.al_acabar()

    def quitar(self):
        self.escena.quitar(self)

    def aparcar(self):
        """La escena se esconde: todo a su final, sin moverse."""
        self._andan.clear()
        for s in self.v.values():
            s.poner(s.objetivo)
        v, self._viaje = self._viaje, None
        if v is not None:
            self._llegar(v)

    # -- dónde está
    def reposo(self):
        c, enc = self.r.center(), self.v['encima'].x
        g = self.giro + self.dg
        q = Pose(c.x() + self.dx * (1 - enc), c.y() + self.dy * (1 - enc), 1.0 + self.ENCIMA * enc, g * (1.0 - min(1.2, enc)) if self.ENCIMA else g)
        k = self.v['golpe'].x
        if k:
            q.e *= max(0.6, 1.0 + 0.16 * k)
        return q

    def pose(self):
        q = self.reposo()
        return q if self._viaje is None else self._viaje.en(q, self.escena.t)

    def dentro(self, q):
        s = self.pose()
        inv, ok = QTransform().translate(s.x, s.y).rotate(s.g).scale(s.e, s.e).inverted()
        w, h = self.r.width() / 2, self.r.height() / 2
        return ok and QRectF(-w, -h, 2 * w, 2 * h).contains(inv.map(q))

    PIEZA = ''                                             # la de la piel que dibuja: de ahí sale lo que ocupa de más

    def aire(self):
        w, h = max(16, round(self.r.width() / 20) * 20), max(12, round(self.r.height() / 20) * 20)
        return float(sale(self.PIEZA, w, h)) + (5 if self.v['foco'].x > 0.01 else 0) if self.PIEZA else AIRE * min(1.0, max(0.35, self.r.width() / 300.0))

    def _zona(self):
        if not self.visible or self.r.isEmpty():
            return QRect()
        q, a = self.pose(), self.aire()
        w, h, g = (self.r.width() / 2 + a) * q.e, (self.r.height() / 2 + a) * q.e, math.radians(q.g)
        c, s = abs(math.cos(g)), abs(math.sin(g))
        x, y = w * c + h * s + 2, w * s + h * c + 2
        return QRectF(q.x - x, q.y - y, 2 * x, 2 * y).toAlignedRect()

    def ensucia(self):
        """Repinta donde estaba y donde está."""
        antes, self.zona = self.zona, self._zona()
        self.escena.sucio(antes, self.zona)

    def colocada(self):
        """Tras darle otro sitio."""
        self.ensucia()
        if self.toque is not None:
            v = self.visible and not self.r.isEmpty() and (self._viaje is None or self._viaje.ida)
            if v:
                g, w, h, c = math.radians(self.giro), self.r.width(), self.r.height(), self.r.center()
                x, y = (w * abs(math.cos(g)) + h * abs(math.sin(g))) / 2, (w * abs(math.sin(g)) + h * abs(math.cos(g))) / 2
                sitio = QRectF(c.x() - x, c.y() - y, 2 * x, 2 * y).toAlignedRect()
                if sitio != self.toque.geometry():
                    self.toque.setGeometry(sitio)
            if self.toque.isHidden() == v:
                if not v:
                    self.toque.clearFocus()
                self.toque.setVisible(v)

    def paso(self, dt):
        for k in list(self._andan):
            if not self.v[k].paso(dt):
                self.v[k].poner(self.v[k].objetivo)
                self._andan.discard(k)
        v = self._viaje
        if v is not None and self.escena.t >= v.t0 + v.dura:
            self._viaje = None
            self._llegar(v)
        self.ensucia()
        return self._viaje is not None or bool(self._andan)

    def viajando(self):
        return self._viaje is not None

    # -- pintar
    def estado(self, **k):
        v = {n: lim(s.x) for n, s in self.v.items() if n != 'golpe'}
        v.update(k)
        return Estado(activo=self.activo, semilla=self.semilla, **v)

    def pintar(self, p):
        q = self.pose()
        if q.a <= 0.01 or q.e <= 0.002:
            return
        p.save()
        if q.a < 0.995:
            p.setOpacity(q.a)
        p.translate(q.x, q.y)
        if q.g:
            p.rotate(q.g)
        if abs(q.e - 1.0) > 1e-4:
            p.scale(q.e, q.e)
        w, h = self.r.width(), self.r.height()
        r = QRectF(-w / 2, -h / 2, w, h)
        f = self.firma()
        if f is None or self._andan - {'golpe'}:
            self.dibuja(p, r, q)
        else:
            self.estampa(p, *self.guardada(f, r, lambda l, z: self.dibuja(l, z, q)))
            self.encima(p, r)
        anillo(p, r, self.v['foco'].x, self.redonda())
        p.restore()

    def redonda(self):
        return False

    def firma(self):
        """Lo que cambia su dibujo cuando está quieta (y entonces se guarda hecho); None: se dibuja cada vez."""
        return None

    def encima(self, p, r):
        """Lo que se mueve sobre lo guardado."""

    def dibuja(self, p, r, q):
        pass

    def guardada(self, clave, r, pinta, aire=None, sobre=1.0):
        """Un dibujo caro, hecho una vez: (imagen, su hueco). Mientras se estira la ventana sirve la de antes, estirada."""
        a = self.aire() if aire is None else aire
        f = round(self.escena.devicePixelRatioF() * sobre, 3)
        k = (clave, round(r.width(), 1), round(r.height(), 1), f)
        pm = self._pm.get(k)
        if pm is None and (self.escena.estirando or self.escena.perezosa and self.PEREZOSA):
            pm = max((x for (c, *_r), x in self._pm.items() if c == clave), key=lambda x: x.width(), default=None)
            if pm is not None and not self.escena.estirando and not self.escena.afina(self, k):
                pm = None
        if pm is None:
            pm = lamina(r.width() + 2 * a, r.height() + 2 * a, f, lambda l: pinta(l, QRectF(a, a, r.width(), r.height())))
            if len(self._pm) > 11:
                self._pm.pop(next(iter(self._pm)))
            self._pm[k] = pm
        return pm, r.adjusted(-a, -a, a, a)

    @staticmethod
    def estampa(p, pm, caja):
        f, t = pm.devicePixelRatio(), p.worldTransform()
        if abs(pm.width() / f - caja.width()) < 1.0 and t.m11() == t.m22() == 1.0 and t.m12() == t.m21() == 0.0 and abs(f - p.device().devicePixelRatioF()) < 0.01:
            m = p.deviceTransform().map(caja.topLeft())
            p.drawPixmap(caja.topLeft() + QPointF((round(m.x()) - m.x()) / f, (round(m.y()) - m.y()) / f), pm)      # (quieta: a píxeles enteros, nítida y barata)
        else:
            w, h = caja.width() * f, caja.height() * f
            p.drawPixmap(caja, pm, QRectF(0, 0, w, h) if abs(pm.width() - w) <= 2 else QRectF(pm.rect()))


# ======================================================================================================================== el lienzo
class Escena(QWidget):
    def __init__(self, padre=None):
        super().__init__(padre)
        self.piezas, self._orden, self._moviendo = [], None, set()
        self.t, self.k, self.k_muelle, self.estirando, self.tamano = 0.0, 1.0, 1.0, False, None
        self._tic, self._flote, self._reposa, self._dedo = 0, 0.0, 0.0, None
        self.colocar, self.mostrada, self.por_calentar = None, 0.0, []
        self._finas = set()
        app = QApplication.instance()
        if not getattr(app, '_sigue_foco', False):
            app._sigue_foco = True
            app.focusChanged.connect(_sigue_foco)
        self._asienta = QTimer(self)                       # (de un disparo: la ventana ya no se estira)
        self._asienta.setSingleShot(True)
        self._asienta.setInterval(110)
        self._asienta.timeout.connect(self._estirada)

    # -- piezas
    def agregar(self, z):
        self.piezas.append(z)
        self._orden = None

    def quitar(self, z):
        if z in self.piezas:
            self.piezas.remove(z)
            self._moviendo.discard(z)
            self._orden = None
            self.sucio(z.zona)
            if z.toque is not None:
                z.toque.clearFocus()                       # (si no, Qt lo pasa al siguiente como si se hubiera pulsado Tab)
                z.toque.hide()
                z.toque.deleteLater()
                z.toque = None

    def subir(self, z, capa):
        if z.capa != capa:
            z.capa = capa
            self._orden = None

    def en_orden(self):
        if self._orden is None:
            self._orden = sorted(self.piezas, key=lambda z: z.capa)
        return self._orden

    def orden_tab(self, *grupos):
        """Tab recorre la escena en este orden."""
        antes = None
        for z in (z for g in grupos for z in g):
            if z is not None and z.toque is not None:
                if antes is not None:
                    QWidget.setTabOrder(antes, z.toque)
                antes = z.toque

    def flecha(self, pieza, tecla):
        """Las flechas del teclado: a la pieza vecina del mismo tipo."""
        dx, dy = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}[tecla]
        o, mejor = pieza.r.center(), None
        for z in self.piezas:
            if z is pieza or z.toque is None or not z.visible or not z.activo or z.CAPA != pieza.CAPA:
                continue
            d = z.r.center() - o
            a = d.x() * dx + d.y() * dy
            if a > 4:
                c = a + 2.4 * abs(d.x() * dy + d.y() * dx)
                if mejor is None or c < mejor[0]:
                    mejor = (c, z)
        if mejor is not None:
            mejor[1].toque.setFocus(Qt.FocusReason.OtherFocusReason)

    # -- el reloj
    def mover(self, z=None):
        if z is not None:
            self._moviendo.add(z)
        if self.isVisible():
            ui.motor_resortes.pedir(self)

    def tapada(self):
        """La transición de página, encima: aquí debajo no se mueve nada hasta que se quite."""
        return getattr(self.window(), '_transicion', None) is not None

    def paso_resorte(self, dt):
        if not self.isVisible():
            return False
        if self.tapada():
            return True
        self.t += dt
        for z in list(self._moviendo):
            if not z.paso(dt):
                self._moviendo.discard(z)
        self.al_paso(dt)
        return bool(self._moviendo)

    def al_paso(self, dt):
        pass

    def paso(self, dt):
        """En reposo (30/s): el vídeo, si trae un cuadro nuevo, y las cartas por turnos."""
        if not opciones_ui._a_la_vista(self):
            return False
        if self.tapada():
            return True
        self._tic += 1
        self.en_reposo(dt)
        if self.por_calentar and not self._moviendo and self._tic % 4 == 0 and not self.estirando:
            self.por_calentar.pop(0)()                     # (lo caro que se va a necesitar, de uno en uno y con la escena quieta)
        quieto = mov.quieto()
        if quieto or self.viajan():
            self._flote = max(0.0, self._flote - dt * 2.0)
        else:
            self._flote = min(1.0, self._flote + dt * 0.8)
        self._reposa += dt
        if self._flote > 0.0 and not quieto:
            flotan = [z for z in self.piezas if z.flota is not None and z.visible]
            cada = 6                                       # (se mueven menos de 4 px por segundo: a 5 por segundo no se distingue de a 7)
            for i, z in enumerate(flotan):
                if (self._tic + i) % cada == 0 and not z.viajando() and z.v['encima'].x < 0.05:
                    f, k = z.flota, self._flote * self.k
                    z.dx, z.dy = 2.0 * k * math.sin(self._reposa * 0.83 + f), 3.6 * k * math.sin(self._reposa * 1.07 + 2.1 * f)
                    z.dg = 0.55 * self._flote * math.sin(self._reposa * 0.71 + 1.7 * f)
                    z.ensucia()
        return True

    def viajan(self):
        return any(z.viajando() for z in self._moviendo)

    def en_reposo(self, dt):
        pass

    # -- la ventana
    def showEvent(self, e):
        super().showEvent(e)
        self.mostrada = time.perf_counter()
        opciones_ui.reloj().pedir(self)
        if self._moviendo:
            ui.motor_resortes.pedir(self)

    def hideEvent(self, e):
        super().hideEvent(e)
        while self._moviendo:                              # (nada a medias al volver)
            self._moviendo.pop().aparcar()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        nuevo = (self.width(), self.height())
        if nuevo == self.tamano:
            return
        self.estirando = self.tamano is not None and self.isVisible()
        self.tamano = nuevo
        self.k = min(nuevo[0] / 1360.0, nuevo[1] / 860.0)
        self.recolocar()
        if self.estirando:
            self._asienta.start()

    def _estirada(self):
        self.estirando = False
        for z in self.piezas:
            z._pm.clear()
        self.update()
        self.calentar()

    perezosa = False                       # True: lo que cambia de tamaño vuela con su dibujo de antes, estirado, y el nuevo se hace al posarse, de uno en uno

    def afina(self, pieza, k):
        """¿Sigue valiendo la placa estirada? Sí mientras no le toque su turno de hacer la suya."""
        k = (id(pieza), k)
        if k in self._finas:
            self._finas.discard(k)
            return False

        def ahora():
            if pieza in self.piezas:
                self._finas.add(k)
                pieza.ensucia()
        ahora.k = k
        if not any(getattr(f, 'k', None) == k for f in self.por_calentar):
            self.por_calentar.append(ahora)
        return True

    def calentar(self):
        """Aquí la página pone en `por_calentar` lo que le va a hacer falta."""

    def hornea(self, z):
        """Solo esa pieza, antes de que haga falta."""
        if z.r.isEmpty() or self.width() < 60:
            return
        im = QPixmap(1, 1)
        im.setDevicePixelRatio(self.devicePixelRatioF())
        p = QPainter(im)
        p.setRenderHints(SUAVE)
        r, f = QRectF(-z.r.width() / 2, -z.r.height() / 2, z.r.width(), z.r.height()), z.firma()
        if f is None:
            z.dibuja(p, r, z.reposo())
        else:
            z.guardada(f, r, lambda l, c: z.dibuja(l, c, z.reposo()))
        p.end()

    def hornear(self):
        """Todas las piezas, dibujadas una vez sobre una imagen de 1 px: lo caro queda guardado antes del primer cuadro que se ve."""
        if self.width() < 60:
            return
        im = QPixmap(1, 1)
        im.setDevicePixelRatio(self.devicePixelRatioF())
        p = QPainter(im)
        p.setRenderHints(SUAVE)
        for z in self.en_orden():
            if z.visible and not z.r.isEmpty():
                w, h = z.r.width(), z.r.height()
                r = QRectF(-w / 2, -h / 2, w, h)
                f = z.firma()
                if f is None or z._andan:
                    z.dibuja(p, r, z.reposo())
                else:
                    z.guardada(f, r, lambda l, c, z=z: z.dibuja(l, c, z.reposo()))
        p.end()

    def recolocar(self):
        if self.colocar is not None and self.tamano is not None and self.width() > 20:
            self.colocar(float(self.width()), float(self.height()))
            for z in list(self.piezas):
                z.colocada()
            self.update()

    def mudar(self, hacer, dura=0.45, curva=atras):
        """`hacer()` cambia los sitios: cada pieza va del suyo al nuevo."""
        antes = {z: (z.pose(), z.r.width()) for z in self.piezas if z.visible}
        hacer()
        self.recolocar()
        for z in self.piezas:
            if z.visible and z in antes and not z.viajando():
                (q, w), c = antes[z], z.r.center()
                if abs(q.x - c.x()) > 1 or abs(q.y - c.y()) > 1 or abs(w - z.r.width()) > 1:
                    z.venir(Pose(q.x, q.y, q.e * w / max(1.0, z.r.width()), q.g, q.a), 0.0, dura, curva)

    def sucio(self, *zonas):
        for z in zonas:
            if not z.isEmpty():
                self.update(z)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        reg = e.region()
        for z in self.en_orden():
            if z.visible and reg.intersects(z.zona):
                z.pintar(p)
        p.end()

    def zonas_ocupadas(self):
        """Lo que tapan las piezas: el fondo no pone adornos detrás."""
        return [z.r.toAlignedRect() for z in self.piezas if z.visible and not z.r.isEmpty()]

    # -- arrastrar (el carrusel de Estilo): True si el gesto ya es un arrastre
    def _dedo_baja(self, e):
        self._dedo = [e.globalPosition(), False]

    def _dedo_mueve(self, e):
        if self._dedo is None or not self.arrastrable():
            return False
        d = e.globalPosition() - self._dedo[0]
        if not self._dedo[1] and abs(d.x()) > QApplication.startDragDistance():
            self._dedo[1] = True
            self.empieza_arrastre()
        if self._dedo[1]:
            self.arrastra(d.x())
        return self._dedo[1]

    def _dedo_sube(self):
        d, self._dedo = self._dedo, None
        if d is not None and d[1]:
            self.suelta_arrastre()
            return True
        return False

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._dedo_baja(e)

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton:
            self._dedo_mueve(e)

    def mouseReleaseEvent(self, e):
        self._dedo_sube()

    def arrastrable(self):
        return False

    def empieza_arrastre(self):
        pass

    def arrastra(self, dx):
        pass

    def suelta_arrastre(self):
        pass


# ======================================================================================================================== el pedestal y el vídeo
class PiezaPedestal(Pieza):
    CAPA = 20
    PEREZOSA = True

    def __init__(self, escena):
        super().__init__(escena)
        self._t, self._hasta, self.luz_ = 0.7, 0.0, ui.Resorte(1.0, 150.0, 25.0)

    def luz(self, v):
        """1, encendido; 0, la sección está desactivada: se queda sin color."""
        self.luz_.objetivo = float(v)
        if mov.quieto() or not self.escena.isVisible():
            self.luz_.poner(v)
            self.ensucia()
        else:
            self.escena.mover(self)

    def fiesta(self, s=1.2):
        """Lo que se mueva en él (las luces, el brillo) corre `s` segundos."""
        if not mov.quieto() and self.escena.isVisible():
            self._hasta = self.escena.t + s
            self.escena.mover(self)

    def paso(self, dt):
        viva, anda = self.escena.t < self._hasta, self.luz_.paso(dt)
        if not anda:
            self.luz_.poner(self.luz_.objetivo)
        if viva:
            self._t += dt
        return super().paso(dt) or viva or anda

    def aparcar(self):
        super().aparcar()
        self._hasta = 0.0

    def dibuja(self, p, r, q):
        a = 1.0 - lim(self.luz_.x)
        if a < 0.99:
            t = round(self._t * 9) / 9.0                   # (nueve dibujos por segundo bastan para sus luces; entre uno y otro, el mismo)
            for k in [k for k in self._pm if k[0] != 'off' and k[0][1] != t]:
                del self._pm[k]
            self.estampa(p, *self.guardada(('on', t), r, lambda l, z: PIEL.pedestal(l, z, Estado(t=t)), AIRE))
        if a > 0.01:                                       # la sección apagada: el pedestal, sin color
            o = p.opacity()
            p.setOpacity(o * a)
            self.estampa(p, *self.guardada('off', r, self._apagado, AIRE))
            p.setOpacity(o)

    @staticmethod
    def _apagado(l, r):
        PIEL.pedestal(l, r, Estado(t=0.7))
        l.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        l.fillRect(r.adjusted(-AIRE, -AIRE, AIRE, AIRE), color(mezcla(PIEL.panel, PIEL.texto, 0.34), 0.80))


class PiezaVideo(Pieza):
    CAPA = 30
    PIEZA = 'marco_video'

    def __init__(self, escena):
        super().__init__(escena)
        self.op, self.reprod, self._img, self._t = None, None, None, 0.0

    def poner(self, op):
        """Otra opción en el marco (el movimiento lo pone la escena)."""
        if self.op is not None and op is not None and op.id == self.op.id and op.mp4 == self.op.mp4 and op.jpg == self.op.jpg:
            self.op = op
            return
        self.parar()
        self.op, self.reprod, self._img, self._t = op, None, None, 0.0
        self._pm = {k: v for k, v in self._pm.items() if k[0] == 'marco'}
        if op is not None and op.mp4:
            import vistas_slider
            self.reprod = vistas_slider.Reproductor(op.mp4)
        self.ensucia()

    def parar(self):
        if self.reprod is not None:
            self.reprod.parar()

    def otra_vez(self):
        if self.reprod is not None:
            self.parar()
            import vistas_slider
            self.reprod = vistas_slider.Reproductor(self.op.mp4)

    def tam(self):
        """En píxeles de pantalla: el reproductor escala ahí, en su hilo."""
        w = max(self.r.width(), self.r.height() * 9 / 16) * self.escena.devicePixelRatioF()
        return (int(w) // 2 * 2, int(w * 16 / 9) // 2 * 2)

    def tic(self, dt):
        """El reloj de reposo: arranca si hace falta y repinta solo el hueco, y solo con un cuadro nuevo."""
        if self.reprod is not None:
            if not self.reprod.activo and not self.reprod.fallo:
                self.reprod.tam = self.tam()
                self.reprod.arrancar()
            im = self.reprod.imagen()
            if im is not None and im is not self._img:
                self._img = im
                if self.visible:
                    self.escena.sucio(self.r.toAlignedRect())
        elif self.op is not None and (self.op.dibujo or self.op.pinta) and self.visible and not mov.quieto():
            self._t += dt
            self.escena.sucio(self.r.toAlignedRect())

    def avance(self):
        d = float(getattr(self.reprod, 'duracion', 0) or 0) if self.reprod is not None else 0.0
        return min(1.0, float(self.reprod.posicion or 0.0) / d) if d > 0 else 0.0

    def dibuja(self, p, r, q):
        if self.op is None:
            return
        p.save()
        p.setClipPath(PIEL.recorte_video(r), Qt.ClipOperation.IntersectClip)
        pintar_opcion(p, r, self.op, self._img, self._t if self.op.dibujo or self.op.pinta else None)
        p.restore()
        self.estampa(p, *self.guardada('marco', r, _marco))

    def foto(self, op, img=None):
        """(imagen, hueco) de esa opción ya con el marco puesto: lo que vuela."""
        def pinta(l, z):
            l.save()
            l.setClipPath(PIEL.recorte_video(z))
            pintar_opcion(l, z, op, img)
            l.restore()
            _marco(l, z)
        w, h = self.r.width(), self.r.height()
        a, r = self.aire(), QRectF(-w / 2, -h / 2, w, h)
        return lamina(w + 2 * a, h + 2 * a, self.escena.devicePixelRatioF(), lambda l: pinta(l, QRectF(a, a, w, h))), r.adjusted(-a, -a, a, a)


# ======================================================================================================================== una opción flotando
class PiezaCarta(Pieza):
    CAPA = 10
    ENCIMA = CRECE - 1.0
    MARCABLE = True
    PIEZA = 'carta'
    ALTO_NOMBRE = 0.0                                      # (px) lo que reserva para el nombre, si no basta con lo de la piel

    def __init__(self, escena, op, i, pulsar):
        super().__init__(escena, op.nombre, pulsar)
        self.op, self.reprod, self._img, self._desde, self._tinta = op, None, None, 0.0, Tinta('#FFFFFF')
        self.flota = 1.3 * i + 0.4

    def hueco(self, r):
        h = PIEL.hueco_carta(r)
        if self.ALTO_NOMBRE:
            h.setBottom(min(h.bottom(), r.bottom() - self.ALTO_NOMBRE * self.escena.k))
        return h

    def senalar(self, si):
        super().senalar(si)
        self.escena.subir(self, 45 if si else self.CAPA)
        self._desde = 0.0
        if not si and self.reprod is not None:
            self.reprod.parar()
            self.reprod = self._img = None

    def enfocar(self, si):
        super().enfocar(si)
        if si or not (self.toque is not None and self.toque.underMouse()):
            self.senalar(si)

    def reposo(self):
        q = super().reposo()
        enc = lim(self.v['encima'].x)
        if enc > 0.01:                                     # (crecida, que no se salga de la ventana ni se meta bajo el menú)
            w, h = self.r.width() * q.e / 2 + 10, self.r.height() * q.e / 2 + 12
            W, H = self.escena.width(), self.escena.height()
            q.x += (min(max(q.x, w), W - w) - q.x) * enc
            q.y += (min(max(q.y, h + 64), H - h) - q.y) * enc
        return q

    def tic(self, dt):
        if self.v['encima'].objetivo < 0.5 or not self.op.mp4 or self.viajando():
            return
        self._desde += dt
        if self.reprod is None:
            if self._desde > 0.12:                         # (pasar de largo no arranca nada)
                import vistas_slider
                h = self.hueco(QRectF(self.r))
                w = max(h.width(), h.height() * 9 / 16) * CRECE * self.escena.devicePixelRatioF()
                self.reprod = vistas_slider.Reproductor(self.op.mp4)
                self.reprod.tam = (int(w) // 2 * 2, int(w * 16 / 9) // 2 * 2)
                self.reprod.arrancar()
            return
        im = self.reprod.imagen()
        if im is not None and im is not self._img:
            self._img = im
            self.escena.sucio(self.zona)

    def dibuja(self, p, r, q):
        enc, pul = round(lim(self.v['encima'].x) * 4) / 4, round(lim(self.v['pulsado'].x) * 3) / 3
        self.estampa(p, *self.cara(r, enc, pul))
        if self._img is not None:
            h = self.hueco(r).translated(self._tinta.dx, self._tinta.dy)
            p.save()
            p.setClipPath(PIEL.recorte_video(h), Qt.ClipOperation.IntersectClip)
            cubrir(p, h, self._img)
            p.restore()

    def cara(self, r, enc=0.0, pul=0.0, ele=0.0):
        def pinta(l, z):
            t = self._tinta = PIEL.carta(l, z, Estado(encima=enc, pulsado=pul, elegido=ele, semilla=self.semilla, t=0.7)) or Tinta(PIEL.texto)
            h = self.hueco(z).translated(t.dx, t.dy)
            l.save()
            l.setClipPath(PIEL.recorte_video(h))
            pintar_opcion(l, h, self.op)
            l.restore()
            pie = QRectF(z.x() + 5, h.bottom(), z.width() - 10, z.bottom() + t.dy - h.bottom())
            f = self._letra(pie)
            l.setFont(f)
            l.setPen(QColor(t.color))
            l.drawText(pie, Qt.AlignmentFlag.AlignCenter, QFontMetricsF(f).elidedText(self.op.nombre, Qt.TextElideMode.ElideRight, pie.width() + 1))
        return self.guardada((self.op.id, enc, pul, ele), r, pinta, sobre=CRECE)

    def _letra(self, pie):
        px = min(pie.height() * 0.66, 17.5 * max(0.84, self.escena.k))
        an = QFontMetricsF(letra(px)).horizontalAdvance(self.op.nombre)
        return letra(px if an <= pie.width() else max(10.0, float(int(px * pie.width() / an))))


class Vuelo(Pieza):
    """Una carta que va al marco, o la del marco que vuelve a su sitio: lo que era se funde en lo que va a ser mientras vuela."""

    def __init__(self, escena, de, a, dura=0.42, arco=(0.0, 0.0), al_acabar=None, capa=60):
        """`de` y `a`: (QRectF, giro, (imagen, su hueco con ese QRectF centrado en 0)) o, en vez del par, quien lo dibuje cuando haga falta."""
        super().__init__(escena)
        escena.subir(self, capa)
        self.de, self.a_, self._t0, self._dura, self._arco, self._fin = de, a, escena.t, dura, arco, al_acabar
        escena.mover(self)
        self.paso(0.0)

    def _donde(self):
        u = lim((self.escena.t - self._t0) / self._dura)
        k = mov.suave(u) + (0.05 * math.sin(math.pi * (u - 0.5) * 2) if u > 0.5 else 0.0)
        (ra, ga, _x), (rb, gb, _y) = self.de, self.a_
        s, a, b = math.sin(math.pi * u), ra.center(), rb.center()
        c = QPointF(entre(a.x(), b.x(), k) + self._arco[0] * s, entre(a.y(), b.y(), k) + self._arco[1] * s)
        w, h = entre(ra.width(), rb.width(), k), entre(ra.height(), rb.height(), k)
        return u, QRectF(c.x() - w / 2, c.y() - h / 2, w, h), entre(ga, gb, k) + 10 * s * (1 if b.x() > a.x() else -1)

    def paso(self, dt):
        u, self.r, self.giro = self._donde()
        self.ensucia()
        if u >= 1.0:
            self.aparcar()
            return False
        return True

    def aparcar(self):
        if self._fin is not False:
            fin, self._fin = self._fin, False
            self.quitar()
            if fin is not None:
                fin()

    def pintar(self, p):
        u, r, g = self._donde()
        p.save()
        p.translate(r.center())
        p.rotate(g)
        queda = 1.0 - lim((u - 0.12) / 0.4)
        if callable(self.a_[2]) and u > 0.03:              # (la segunda imagen, un cuadro después que la primera)
            self.a_ = (*self.a_[:2], self.a_[2]())
        for (ro, _g, foto), a in ((self.a_, 1.0 if queda < 0.999 else 0.0), (self.de, queda)):
            if a > 0.01:
                pm, caja = foto() if callable(foto) else foto
                sx, sy = r.width() / ro.width(), r.height() / ro.height()
                p.setOpacity(a)
                p.drawPixmap(QRectF(-caja.width() * sx / 2, -caja.height() * sy / 2, caja.width() * sx, caja.height() * sy), pm, QRectF(pm.rect()))
        p.restore()


class PiezaGolpe(Pieza):
    """El golpe de la piel, por detrás del vídeo: el estallido le sale por los lados y no lo tapa."""

    def __init__(self, escena, centro, tam, semilla=0, capa=25):
        super().__init__(escena)
        self._t0, self._tam, self.semilla, self.r = escena.t, tam, semilla, QRectF(centro.x() - tam, centro.y() - tam, 2 * tam, 2 * tam)
        escena.subir(self, capa)
        if mov.quieto() or not escena.isVisible():
            self.quitar()
        else:
            escena.mover(self)

    def aire(self):
        return self._tam * 0.3

    def paso(self, dt):
        self.ensucia()
        if self.escena.t - self._t0 >= PIEL.DUR_GOLPE:
            self.quitar()
            return False
        return True

    def aparcar(self):
        self.quitar()

    def pintar(self, p):
        p.save()
        PIEL.golpe(p, self.r.center(), lim((self.escena.t - self._t0) / PIEL.DUR_GOLPE), self._tam, self.semilla)
        p.restore()


class Foto(Pieza):
    """Una imagen suelta que viaja (el vídeo que se va, el globo que sale de su tecla)."""

    def __init__(self, escena, pm, r, capa, caja=None):
        """`caja`: el hueco de la imagen centrado en 0 (con su aire); sin ella, justo `r`."""
        super().__init__(escena)
        self.pm, self.caja, self.r = pm, caja, QRectF(r)
        escena.subir(self, capa)

    def dibuja(self, p, r, q):
        p.drawPixmap(self.caja or r, self.pm, QRectF(self.pm.rect()))


# ======================================================================================================================== la palabra gigante
class PiezaTitulo(Pieza):
    """Cada letra es una tajada de la palabra ya dibujada: el contorno sigue siendo uno solo y al final no hay salto."""
    CAPA = 40
    PASO, CAEN = 0.026, 0.30

    def __init__(self, escena):
        super().__init__(escena)
        self.texto, self._antes, self._t0, self._t1 = '', None, -9.0, -9.0

    def poner(self, texto, animar=True, espera=0.0):
        if texto == self.texto:
            return
        t = self.escena.t
        vive = animar and self.escena.isVisible() and not mov.quieto()
        self._antes, self._t1 = (self.texto if vive and self.texto else None), t
        self.texto = texto
        self._t0 = t + espera + (0.09 if self._antes else 0.0) if vive else -9.0
        self.ensucia()
        if vive:
            self.escena.mover(self)

    def estampar(self, espera=0.0):
        """Vuelve a caer, letra a letra."""
        if self.escena.isVisible() and not mov.quieto():
            self._antes, self._t0 = None, self.escena.t + espera
            self.escena.mover(self)

    def dura(self):
        return self.CAEN + self.PASO * max(0, len(self.texto) - 1)

    def paso(self, dt):
        sigue, t = super().paso(dt), self.escena.t
        if self._antes is not None and t > self._t1 + 0.16 + 0.012 * len(self._antes):
            self._antes = None
        return sigue or self._antes is not None or t < self._t0 + self.dura() + 0.02

    def aparcar(self):
        super().aparcar()
        self._antes, self._t0 = None, -9.0

    def aire(self):
        return (estrecha() - 1.0) * self.r.height() + self.r.height() * (1.7 if self.escena.t < self._t0 + self.dura() + 0.05 or self._antes is not None else 0.42) + 10

    def calentar(self, texto):
        w, h = self.r.width(), self.r.height()
        self._placa(texto, QRectF(-w / 2, -h / 2, w, h))

    def _placa(self, texto, r):
        f = que_llene(texto, r.width(), r.height() * estrecha())
        fm = QFontMetricsF(f)
        r = r.translated(0, -r.height() * (estrecha() - 1.0) / 2.0)      # (el pie, en el mismo sitio)
        x0 = r.center().x() - fm.horizontalAdvance(texto) / 2
        cortes = [x0 + fm.horizontalAdvance(texto[:i]) for i in range(len(texto) + 1)]
        return self.guardada(texto, r, lambda l, z: PIEL.titulo(l, z, texto, f, Estado(t=0.7)), aire=r.height() * 0.42 + 10), cortes

    def dibuja(self, p, r, q):
        t = self.escena.t
        if self._antes is not None:
            (pm, caja), c = self._placa(self._antes, r)
            self._letras(p, pm, caja, c, lambda i: self._sale(t - self._t1 - 0.012 * i))
        if not self.texto or t < self._t0:                 # (aún no le toca caer: tampoco se dibuja su placa)
            return
        (pm, caja), c = self._placa(self.texto, r)
        if t >= self._t0 + self.dura():
            self.estampa(p, pm, caja)
        else:
            self._letras(p, pm, caja, c, lambda i: self._cae(t - self._t0 - self.PASO * i, i))

    def _cae(self, t, i):
        u = lim(t / self.CAEN)
        if u <= 0.0:
            return None
        k = atras(u, 1.9)
        return -self.r.height() * 1.1 * (1 - k), 1.0 + 0.55 * (1 - k), (-1 if i % 2 else 1) * 13 * (1 - k), lim(u * 10)

    def _sale(self, t):
        u = lim(t / 0.16)
        return None if u >= 1.0 else (self.r.height() * 0.7 * cae(u), 1.0 - 0.35 * cae(u), 0.0, 1.0 - lim((u - 0.35) / 0.65))

    @staticmethod
    def _letras(p, pm, caja, cortes, donde):
        """Una tajada por letra (la primera y la última, con lo que les sobresale)."""
        n, f, o = len(cortes) - 1, pm.devicePixelRatio(), p.opacity()
        for i in range(n):
            s = donde(i)
            if s is None:
                continue
            a = caja.left() if i == 0 else cortes[i]
            b = caja.right() if i == n - 1 else cortes[i + 1]
            dy, e, g, al = s
            x, y = (cortes[i] + cortes[i + 1]) / 2, caja.center().y()
            p.save()
            p.setOpacity(o * al)
            p.translate(x, y + dy)
            p.rotate(g)
            p.scale(e, e)
            p.drawPixmap(QRectF(a - x, caja.top() - y, b - a, caja.height()), pm, QRectF((a - caja.left()) * f, 0, (b - a) * f, caja.height() * f))
            p.restore()


# ======================================================================================================================== teclas, muelle y cúpula
class PiezaTecla(Pieza):
    CAPA = 52
    PIEZA = 'tecla'

    def __init__(self, escena, dibujo, nombre, pulsar, marcable=False, lado=ICONO):
        self.MARCABLE = marcable
        super().__init__(escena, nombre, pulsar)
        self.aparte = False                                # (en el muelle: separada de las demás por una raya)
        self.dibujo, self.lado, self.color, self.insignia, self.punto, self.apagada, self.avance = dibujo, lado, '', '', False, False, None
        self.latido = opciones_ui.Latido(dibujo, self._repinta, lambda: opciones_ui._a_la_vista(self.escena), ritmo=1.25) if dibujo else None
        self.sube = 0.0                                    # lo que se levanta (y crece) la elegida

    def _repinta(self):
        self.escena.sucio(self.zona)

    def redonda(self):
        return True

    def firma(self):
        if self.v['encima'].x or self.v['elegido'].x or self.v['pulsado'].x or (self.latido is not None and not self.latido.reposa()):
            return None
        return (self.latido.clave if self.latido is not None else '', self.color, self.insignia, self.punto, self.apagada, self.activo)

    def senalar(self, si):
        super().senalar(si)
        if self.latido is not None:
            self.latido.senalar(si and self.activo)

    def meta(self, que, valor):
        if self.latido is not None and self.escena.isVisible():
            if que == 'pulsado' and valor:
                self.latido.pulsar()
            elif que == 'elegido' and valor > 0.5 and self.v['elegido'].objetivo < 0.5:
                self.latido.vuelta()
        super().meta(que, valor)

    def reposo(self):
        q = super().reposo()
        v = self.v['elegido'].x
        q.y -= self.sube * v
        q.e *= 1.0 + (0.16 * v if self.sube else 0.0) + 0.07 * self.v['encima'].x
        return q

    def dibuja(self, p, r, q):
        t = PIEL.tecla(p, r, self.estado(t=0.7)) or Tinta(PIEL.texto)
        d = r.width()
        l = d * self.lado
        z = QRectF(r.center().x() - l / 2 + t.dx, r.center().y() - l / 2 + t.dy, l, l)
        if self.latido is None:
            self.garabato(p, z, t)
        else:
            pal = mo.segun_tinta(t.color)
            if self.color:
                pal = mo.de_ese_color(pal, self.color[:7])
            viva = self.activo and not self.apagada or self.v['elegido'].x > 0.5 or self.v['encima'].x > 0.5
            if self.latido.reposa() and abs(q.e - 1.0) > 1e-3:
                mo.dibujar(p, self.latido.clave, z, mo.quieto(self.latido.clave), pal, 1.0 if viva else 0.70)      # (0,55 dejaba el dibujo por debajo de 3:1 en Garganta y Fábrica)
            else:
                opciones_ui.pintar_latido(p, self.latido, z, pal, 1.0 if viva else 0.70)
            if self.color:                                 # (el color elegido, a la vista)
                p.setPen(QPen(QColor('#FFFFFF'), max(1.6, d * 0.035)))
                p.setBrush(QColor(self.color[:7]))
                p.drawEllipse(QPointF(r.right() - d * 0.12, r.bottom() - d * 0.14), d * 0.13, d * 0.13)
        if self.punto or self.insignia:
            self._chapa(p, r, t)
        if self.firma() is None:
            self.encima(p, r.translated(t.dx, t.dy))

    def encima(self, p, r):
        if self.avance is not None:                        # (la vuelta del vídeo, alrededor de «Ver otra vez»)
            d = r.width()
            m = d * 0.085
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(color(PIEL.a.acento, 0.9), max(2.0, d * 0.055), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(r.adjusted(m, m, -m, -m), 90 * 16, int(-360 * 16 * self.avance))

    def garabato(self, p, z, t):
        pass

    def _chapa(self, p, r, t):
        """Un punto (GO la pone) o un número (posiciones marcadas) en la esquina."""
        d, q = r.width(), mo.paleta()
        k = d * (0.17 if self.insignia else 0.105)
        c = QPointF(r.right() - d * 0.10, r.top() + d * 0.12 + t.dy)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PIEL.panel if luz(PIEL.panel) < 0.4 else '#FFFFFF'))
        p.drawEllipse(c, k + 2.2, k + 2.2)
        bien = q.bien if contraste(q.bien, PIEL.a.acento) > 1.25 or self.v['elegido'].x < 0.5 else PIEL.a.acento2
        p.setBrush(QColor(bien))
        p.drawEllipse(c, k, k)
        if self.insignia:
            p.setFont(letra(d * 0.21))
            p.setPen(QColor(max(('#FFFFFF', '#101426'), key=lambda x: contraste(x, bien))))
            p.drawText(QRectF(c.x() - d, c.y() - d, 2 * d, 2 * d), Qt.AlignmentFlag.AlignCenter, self.insignia)

    # -- lo que pide un Globo de quien lo abre
    def abierta(self, si):
        self.meta('elegido', 1.0 if si else 0.0)

    def caja_en(self, widget):
        return QRect(self.escena.mapTo(widget, self.r.topLeft().toPoint()) if widget is not self.escena else self.r.topLeft().toPoint(), self.r.size().toSize())


class PiezaFlecha(PiezaTecla):
    """La tecla de pasar página (o de estilo): solo una flecha, a trazo."""

    def __init__(self, escena, sentido, nombre, pulsar):
        super().__init__(escena, '', nombre, pulsar)
        self.sentido = sentido

    def garabato(self, p, z, t):
        s, k = self.sentido, z.width() * 0.26
        c = z.center() + QPointF(s * z.width() * (0.04 + 0.10 * self.v['encima'].x), 0)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(t.color), z.width() * 0.15, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolyline([c + QPointF(-s * k * 0.55, -k), c + QPointF(s * k * 0.55, 0), c + QPointF(-s * k * 0.55, k)])


class PiezaTexto(Pieza):
    CAPA = 52
    MARCABLE = True

    def __init__(self, escena, nombre, pulsar, tam=18.0):
        super().__init__(escena, nombre, pulsar)
        self.tam, self.muelle = tam, None

    def fuente(self, k):
        return letra(max(13.0, self.tam * k))

    def ancho(self, k):
        return QFontMetricsF(self.fuente(k)).horizontalAdvance(self.nombre) + 52 * k

    def dibuja(self, p, r, q):
        v, enc, m = lim(self.v['elegido'].x), lim(self.v['encima'].x), self.muelle
        t = (m.tinta_pastilla if v > 0.5 else m.tinta) if m is not None else Tinta(PIEL.texto)
        if v < 0.5 and enc > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color(t.color, 0.12 * enc))
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setFont(self.fuente(self.escena.k_muelle))
        p.setPen(QColor(t.color))
        p.drawText(r.translated(t.dx, (t.dy if v > 0.5 else 0.0) + 1.5 * lim(self.v['pulsado'].x)), Qt.AlignmentFlag.AlignCenter, self.nombre)


class PiezaMuelle(Pieza):
    """La barra de abajo. La pastilla de la opción elegida se desliza y se estira hasta la nueva."""
    CAPA = 50
    PIEZA = 'muelle'

    def __init__(self, escena):
        super().__init__(escena)
        self.teclas, self.tinta, self.tinta_pastilla, self.elegida = [], Tinta('#FFFFFF'), Tinta('#FFFFFF'), None
        self._x, self._w, self._pos = ui.Resorte(0.0, 300.0, 25.0), ui.Resorte(0.0, 420.0, 34.0), False

    def marcar(self, pieza):
        self.elegida = pieza
        for z in self.teclas:
            if z.MARCABLE:
                z.meta('elegido', 1.0 if z is pieza else 0.0)
        self._pastilla()

    def _pastilla(self, ya=False):
        z = self.elegida
        if isinstance(z, PiezaTexto) and not z.r.isEmpty():
            self._x.objetivo, self._w.objetivo = z.r.center().x() - self.r.center().x(), z.r.width()
            if ya or not self._pos or mov.quieto() or not self.escena.isVisible():
                self._x.poner(self._x.objetivo)
                self._w.poner(self._w.objetivo)
                self._pos = True
            else:
                self.escena.mover(self)
            self.ensucia()

    def colocada(self):
        super().colocada()
        self._pastilla(True)

    def paso(self, dt):
        a, b = self._x.paso(dt), self._w.paso(dt)
        return super().paso(dt) or a or b

    def dibuja(self, p, r, q):
        def pinta(l, z):
            self.tinta = PIEL.muelle(l, z, Estado(t=0.7)) or Tinta(PIEL.texto)
        self.estampa(p, *self.guardada('muelle', r, pinta))
        for z in self.teclas:
            if z.visible and getattr(z, 'aparte', False):
                k, x = self.escena.k_muelle, z.r.left() - 17 * self.escena.k_muelle - self.r.center().x()
                p.setPen(QPen(color(self.tinta.color, 0.28), max(1.4, 2.4 * k), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(x, -18 * k), QPointF(x, 16 * k))
        z = self.elegida
        if isinstance(z, PiezaTexto) and self._pos and z.visible:
            est = min(0.35, abs(self._x.v) / 2600.0)
            w, h = self._w.x * (1 + est), z.r.height() * (1 - 0.35 * est)
            y = z.r.center().y() - self.r.center().y()
            self.tinta_pastilla = PIEL.isla_activa(p, QRectF(self._x.x - w / 2, y - h / 2, w, h), Estado(elegido=1.0, t=0.7)) or Tinta(PIEL.texto)


class PiezaPalanca(Pieza):
    CAPA = 52
    MARCABLE = True

    def aire(self):
        return self.r.height() * 0.34 + 8

    def redonda(self):
        return True

    def firma(self):
        return None if self.v['encima'].x or self.v['pulsado'].x else (self.v['elegido'].x,)

    def dibuja(self, p, r, q):
        k = r.height() / 24.0                              # (las pieles la dibujan pensando en 42×24)
        PIEL.chip(p, r.adjusted(-9 * k, -8 * k, 9 * k, 8 * k), Estado(semilla=2))      # (encendida es del color del pedestal: su chapa la separa)
        p.save()
        p.scale(k, k)
        PIEL.interruptor(p, QRectF(r.x() / k, r.y() / k, r.width() / k, r.height() / k), self.estado())
        p.restore()


class PiezaInterruptor(Pieza):
    """Un nombre con su interruptor, en el muelle («Modo PRO»)."""
    CAPA = 52
    MARCABLE = True

    def __init__(self, escena, nombre, pulsar, tam=17.0):
        super().__init__(escena, nombre, pulsar)
        self.tam, self.muelle = tam, None

    def ancho(self, k):
        return QFontMetricsF(letra(max(13.0, self.tam * k))).horizontalAdvance(self.nombre) + (42 * 1.12 + 40) * k

    def aire(self):
        return 8.0

    def firma(self):
        return None if self.v['encima'].x or self.v['pulsado'].x else (self.v['elegido'].x, self.nombre)

    def dibuja(self, p, r, q):
        k, t = self.escena.k_muelle, self.muelle.tinta if self.muelle is not None else Tinta(PIEL.texto)
        s, enc = k * 1.12, lim(self.v['encima'].x)
        if enc > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color(t.color, 0.12 * enc))
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setFont(letra(max(13.0, self.tam * k)))
        p.setPen(QColor(t.color))
        p.drawText(QRectF(r.x() + 14 * k, r.y(), r.width() - (42 * 1.12 + 26) * k, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.nombre)
        p.save()
        p.translate(r.right() - (42 * 1.12 + 12) * k, r.center().y() - 12 * s)
        p.scale(s, s)
        PIEL.interruptor(p, QRectF(0, 0, 42, 24), self.estado())
        p.restore()


class PiezaChapa(Pieza):
    """«Este es el que usas»: la chapa con su palomita, en la esquina del marco. Aparece de un salto."""
    CAPA = 39

    def __init__(self, escena):
        super().__init__(escena)
        self.v['elegido'] = ui.Resorte(0.0, 330.0, 17.0)

    _espera = False

    def _mira(self):
        """Espera a que el vídeo llegue y entonces salta a su esquina."""
        if self.escena.video._viaje is not None and self.escena.isVisible():
            ui.despues(40, self._mira, self.escena)
            return
        self._espera = False
        si, self.v['elegido'].objetivo = self.v['elegido'].objetivo, 0.0
        self.v['elegido'].poner(0.03)
        self.meta('elegido', si)

    def redonda(self):
        return True

    def aire(self):
        return self.r.width() * 0.35 + 4

    def poner(self, si, animar=True):
        if animar:
            self.meta('elegido', 1.0 if si else 0.0)
        else:
            self.v['elegido'].poner(1.0 if si else 0.0)
            self.ensucia()

    def dibuja(self, p, r, q):
        v = self.v['elegido'].x
        if v < 0.02:
            return
        video = getattr(self.escena, 'video', None)
        if video is not None and video._viaje is not None:  # (el vídeo aún no se ha plantado: la chapa salía flotando sola)
            if not self._espera:
                self._espera = True
                self.v['elegido'].x = 0.02
                ui.despues(40, self._mira, self.escena)
            return
        d = r.width() / 2 * v
        bien = max((PIEL.a.acento2, mo.paleta().bien, PIEL.a.acento), key=lambda c: min(2.2, contraste(c, PIEL.a.acento)) + min(3.0, contraste(c, '#FFFFFF')) * 0.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFFFFF'))
        p.drawEllipse(QPointF(0, 0), d, d)
        p.setBrush(QColor(bien))
        p.drawEllipse(QPointF(0, 0), d * 0.86, d * 0.86)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(max(('#FFFFFF', '#101426'), key=lambda c: contraste(c, bien))), d * 0.17, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolyline([QPointF(-d * 0.36, d * 0.03), QPointF(-d * 0.09, d * 0.30), QPointF(d * 0.38, -d * 0.24)])


class PiezaLetrero(Pieza):
    """El nombre de lo que hay en el marco, en una etiqueta sujeta a su borde."""
    CAPA = 38
    PIEZA = 'chip'

    def __init__(self, escena):
        super().__init__(escena)
        self.texto = ''

    def fuente(self):
        return letra(max(12.5, 16 * self.escena.k))

    def ancho(self):
        return QFontMetricsF(self.fuente()).horizontalAdvance(self.texto) + 34 * max(0.8, self.escena.k)

    def firma(self):
        return self.texto

    def dibuja(self, p, r, q):
        if self.texto:
            t = PIEL.chip(p, r, Estado(semilla=2)) or Tinta(PIEL.texto)
            f = self.fuente()
            p.setFont(f)
            p.setPen(QColor(t.color))
            p.drawText(r.translated(t.dx, t.dy), Qt.AlignmentFlag.AlignCenter, QFontMetricsF(f).elidedText(self.texto, Qt.TextElideMode.ElideRight, r.width() - 12))


class PiezaCupula(Pieza):
    CAPA = 56
    PIEZA = 'cupula'
    ENCIMA = 0.045

    def __init__(self, escena, nombre, pulsar, marcable=False):
        self.MARCABLE = marcable
        super().__init__(escena, nombre, pulsar)

    def redonda(self):
        return True

    def firma(self):
        return None if self.v['encima'].x or self.v['pulsado'].x else (self.nombre, self.v['elegido'].x)

    def dibuja(self, p, r, q):
        pinta_cupula(p, r, self.estado(t=0.7), self.nombre)


def pinta_cupula(p, r, e, texto):
    """El texto, en dos líneas si son dos palabras o más y largas, y del tamaño que quepa en el círculo."""
    import todo_ui
    d = r.width()
    lineas = todo_ui._en_lineas(texto, gigante(100), 10 if len(texto) > 8 else 9999)
    f = que_llene(max(lineas, key=lambda x: QFontMetricsF(gigante(100)).horizontalAdvance(x)), d * 0.60, d * (0.125 if len(lineas) > 1 else 0.15))
    if not e.activo and _apagada_igual():                  # (hay pieles que no la distinguen: aquí se nota)
        p.setOpacity(p.opacity() * 0.72)                   # (con menos, su letra baja de 3:1)
    PIEL.cupula(p, r, e, lineas, f)


@lru_cache(maxsize=1)
def _apagada_igual():
    """¿La cúpula de esta piel se ve lo mismo apagada que encendida?"""
    a, b = (lamina(110, 110, 1.0, lambda p, v=v: PIEL.cupula(p, QRectF(15, 15, 80, 80), Estado(activo=v, t=0.7), [' '], letra(12))).toImage() for v in (True, False))
    puntos = [(x, y) for x in range(30, 82, 10) for y in range(30, 82, 10)]
    return sum(abs(a.pixelColor(x, y).lightness() - b.pixelColor(x, y).lightness()) + abs(a.pixelColor(x, y).saturation() - b.pixelColor(x, y).saturation()) / 3 for x, y in puntos) / len(puntos) < 12


class PiezaTodo(PiezaCupula):
    """«Todo por ti»: el interruptor de verdad (todo_ui: activo / poner) en la cúpula. `al_cambiar(si)`, después de guardarlo."""

    def __init__(self, escena, al_cambiar=None):
        import todo_ui
        super().__init__(escena, tr('Todo por ti'), self._cambia, marcable=True)
        self._al, self._si = al_cambiar, todo_ui.activo()
        self.v['elegido'].poner(1.0 if self._si else 0.0)
        self.toque.setChecked(self._si)

    def puesto(self):
        return self._si

    def refrescar(self):
        import todo_ui
        si = todo_ui.activo()
        if si != self._si:
            self._si = si
            self.meta('elegido', 1.0 if si else 0.0)

    def _cambia(self):
        import momentos
        import todo_ui
        nuevo = not self._si
        try:
            todo_ui.poner(nuevo)
        except Exception:
            return
        self._si = nuevo
        self.meta('elegido', 1.0 if nuevo else 0.0)
        self.bota(-1.6)
        if nuevo:
            momentos.golpe(self.escena, self.r.center(), int(self.r.width()), 5)
        if self._al is not None:
            self._al(nuevo)
