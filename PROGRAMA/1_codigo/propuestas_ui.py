# CineCaptions · By Cinema Productions
# 1_codigo/propuestas_ui.py — v6.14: la pantalla de las tres propuestas de «Todo por ti»: A, B y C de pie en el escenario; se eligen viéndolas y se puede cambiar de idea.
"""
propuestas_ui.py  (v6.14)
-------------------------
El usuario: «siempre entregas 3 propuestas, ya uno escoge, pero ya dejas 3». Quien las decide y las graba es propuestas.py (su cabecera dice qué se le puede pedir); aquí solo
se ven. Con la composición «Escenario» y la piel de la apariencia (en las tres clásicas, la de cristal: pieles/clasica.py).

    sin elegir      tres, del mismo tamaño, cada una en su pedestal con su letra gigante. Mientras se graba su muestra, se ve cómo se monta (propuestas_motion: eso ES el
                    progreso); lista, se da la vuelta, y al señalarla se reproduce con su sonido
    elegida         vuela al centro y crece, su letra se cambia por su nombre y salen los porqués; las otras dos quedan detrás, pequeñas. Tocar otra = cambiar de idea
    alrededor       el aro de cada pedestal se llena con su vídeo entero; al terminar, su chapa. Abajo, «Otras tres», «Abrir carpeta», «Retocar» y la cúpula «Usar esta»

    preguntar(app, sesion)      GO con «Todo por ti» pregunta aquí (propuestas.PANTALLA) y espera a que se elija
    abrir(app, sesion)          desde donde sea: va a Inicio y la enseña
    buscar(quien, video, f)     f(sesion | None): si ese vídeo ya tiene propuestas guardadas (mira el disco en un hilo)

Vive dentro de la página Inicio: si uno se va a otra página y vuelve, sigue ahí. propuestas.py avisa desde hilos: aquí solo se apunta y se lee al siguiente cuadro.
"""
import math
import os
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFontMetricsF, QGuiApplication, QImage, QPainter, QPen
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

import motions_opciones as mo
import movimiento as mov
import opciones_ui
import propuestas_motion as PM
import qt_kit as ui
import vestido
from escena_lienzo import (AIRE, PIEL, Escena, Pieza, PiezaChapa, PiezaCupula, PiezaGolpe, PiezaLetrero, PiezaMuelle, PiezaPedestal, PiezaTecla, PiezaTitulo, Pose, _marco, atras,
                           atras_mucho, color, contraste, cubrir, letra, lim, sale)
from escenario_ui import Escenario
from i18n import tr
from pieles.base import Estado, Tinta
from qt_kit import QColorReal as QColor

LISTOS = ('lista', 'editor')
LETRAS = 'ABCDEFGHI'                    # (las de verdad las dice la sesión: «Otras tres» son D, E y F. Esto, solo mientras se piensan)
MOTIVO = {'rumbo_viva': 'fuerza_fuerte', 'rumbo_contenida': 'fuerza_suave', 'rumbo_apuesta': 'otra_combinacion'}      # (si no tienen dibujo propio)


# ======================================================================================================================== el sonido de las muestras
class _Voz:
    """Una a la vez: el sonido de un clip, leído en un hilo y guardado mientras la pantalla está abierta."""

    def __init__(self, quien):
        self.quien, self._rep, self._hechos, self._turno = quien, None, {}, 0

    def tocar(self, clip):
        self.callar()
        self._turno += 1
        turno = self._turno
        if self._rep is None:
            import sfx_audio
            self._rep = sfx_audio.Reproductor()

        def trabajo():
            import sfx_audio
            clave = (clip, os.stat(clip).st_mtime_ns)      # («Otras tres» graba las nuevas con el mismo nombre)
            if clave not in self._hechos:
                self._hechos[clave] = sfx_audio.cargar(clip)
            audio, _hz = self._hechos[clave]
            if len(audio) and turno == self._turno:
                self._rep.reproducir(audio)
                if turno != self._turno:
                    self._rep.detener()
        ui.correr_en_hilo(self.quien, trabajo, lambda *_a: None)

    def callar(self):
        self._turno += 1
        if self._rep is not None:
            self._rep.detener()

    def olvidar(self):
        self.callar()
        self._hechos.clear()


# ======================================================================================================================== las piezas
class PiezaPie(PiezaPedestal):
    """Los tres pedestales son el mismo: llevan sus luces a la vez y comparten cada dibujo (en varias pieles uno cuesta de 6 a 20 ms)."""

    def __init__(self, escena):
        super().__init__(escena)
        self._pm = escena.placas_pie

    def paso(self, dt):
        viva = self.escena.t < self._hasta
        anda = super().paso(dt)
        if viva:
            self._t = 0.7 + self.escena.t
        return anda

    def dibuja(self, p, r, q):
        t, f = round(self._t * 8) / 8.0, 1.0
        if self.escena.t < self._hasta:                    # (el grande, mientras corren sus luces: del tamaño de los otros y estirado; quieto, el suyo)
            f = max(1.0, r.width() / (376.0 * self.escena.k))
        pm, c = self.guardada(('on', t), QRectF(r.x() / f, r.y() / f, r.width() / f, r.height() / f), lambda l, z: PIEL.pedestal(l, z, Estado(t=t)), AIRE)
        self.estampa(p, pm, QRectF(c.x() * f, c.y() * f, c.width() * f, c.height() * f))


class PiezaAro(Pieza):
    """El vídeo entero de esa propuesta, llenándose alrededor de su pedestal."""
    CAPA = 11

    def __init__(self, escena):
        super().__init__(escena)
        self.avance, self.fallo = ui.Resorte(0.0, 60.0, 15.0), False
        fondo = PIEL.a.fondo[0]
        self.tono = max((PIEL.a.acento, PIEL.a.acento2, PIEL.a.sobre_fondo), key=lambda c: (min(contraste(c, fondo), 3.0), c == PIEL.a.acento))

    def aire(self):
        return 14.0 * max(1.0, self.escena.k)

    def poner(self, v, fallo=False):
        self.fallo = fallo
        if abs(self.avance.objetivo - v) > 0.004:
            self.avance.objetivo = float(v)
            if mov.quieto() or not self.escena.isVisible():
                self.avance.poner(v)
                self.ensucia()
            else:
                self.escena.mover(self)

    def paso(self, dt):
        anda = self.avance.paso(dt)
        return super().paso(dt) or anda

    def dibuja(self, p, r, q):
        v = lim(self.avance.x)
        g = max(5.0, 11.0 * self.escena.k * (r.width() / (400.0 * self.escena.k)) ** 0.5)
        if v < 0.004 and not self.fallo:
            return
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(color(PIEL.a.sobre_fondo, 0.22), g))
        p.drawEllipse(r)
        p.setPen(QPen(QColor('#E5484D' if self.fallo else self.tono), g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        if v > 0.995:
            p.drawEllipse(r)
        else:
            p.drawArc(r, 90 * 16, int(-360 * 16 * max(v, 0.02 if self.fallo else 0.0)))


class PiezaEstado(PiezaChapa):
    """En qué anda, en su esquina: en cola (tres puntos), grabando (un punto rojo que late), hecha (la palomita) o falló (el aspa)."""

    def __init__(self, escena):
        super().__init__(escena)
        self.que, self._cara, self._t = '', '', 0.0        # _cara: el último dibujo (al irse se encoge con él)

    def estado(self, que, animar=True):
        if que == self.que:
            return
        self.que, self._cara = que, que or self._cara
        if que and animar and not mov.quieto():            # (cada estado nuevo entra de un salto)
            self.v['elegido'].objetivo = 0.0
            self.v['elegido'].poner(0.03)
        self.poner(bool(que), animar)

    def tic(self, dt):
        if self.que in ('cola', 'graba') and not self.escena.parada and not mov.quieto():
            self._t += dt
            if self.escena._tic % 4 == 0:
                self.escena.sucio(self.zona)

    def dibuja(self, p, r, q):
        if self._cara == 'lista':
            return super().dibuja(p, r, q)
        v = self.v['elegido'].x
        if v < 0.02:
            return
        d = r.width() / 2 * v
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFFFFF'))
        p.drawEllipse(QPointF(0, 0), d, d)
        if self._cara == 'cola':
            for i in (-1, 0, 1):
                p.setBrush(QColor('#101426'))
                p.drawEllipse(QPointF(i * d * 0.46, -d * 0.16 * max(0.0, math.sin(self._t * 4.2 - i * 0.9))), d * 0.15, d * 0.15)
        elif self._cara == 'graba':
            p.setBrush(QColor('#D92D3A'))
            e = d * (0.50 + 0.07 * math.sin(self._t * 5.0))
            p.drawEllipse(QPointF(0, 0), e, e)
        else:
            p.setBrush(QColor('#D92D3A'))
            p.drawEllipse(QPointF(0, 0), d * 0.84, d * 0.84)
            p.setPen(QPen(QColor('#FFFFFF'), d * 0.20, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for s in (-1, 1):
                p.drawLine(QPointF(-d * 0.30, -d * 0.30 * s), QPointF(d * 0.30, d * 0.30 * s))


class PiezaPropuesta(Pieza):
    """La carta: por detrás, cómo se está montando; por delante, su muestra."""
    CAPA = 12
    ENCIMA = 0.055
    MARCABLE = PEREZOSA = True

    def __init__(self, escena, i, pulsar):
        super().__init__(escena, LETRAS[i], pulsar)
        self.i, self.semilla, self.flota = i, i, 1.9 * i + 0.5
        self.nombre_p, self.u, self.clip, self.portada, self.fallo, self.error = '', 0.0, '', None, False, ''
        self.anda = True                                   # se está preparando (si no, el dibujo se queda quieto)
        self._d, self._vez = None, 0
        self._ruta_portada, self.vuelta_ = '', ui.Resorte(0.0, 62.0, 12.5)
        self._t, self.reprod, self._img, self._vueltas, self.con_voz = 0.0, None, None, 0, False

    def aire(self):
        return float(sale('marco_video', 300, 520)) + 6.0

    # -- lo que se sabe de ella
    def poner(self, d):
        """d: lo que da Sesion.estado() de esa propuesta, o None mientras se piensa."""
        self._d = d
        m = d['muestra'] if d else {}
        self.nombre_p = d['nombre'] if d else ''
        self.u = float(m.get('progreso') or 0.0)
        ruta = str(m.get('portada') or '')
        if ruta != self._ruta_portada:
            self._ruta_portada, self.portada, self._vez = ruta, None, self._vez + 1
            if ruta:
                ui.correr_en_hilo(self.escena, lambda: QImage(ruta), lambda im, _e, v=self._vez: self._con_portada(im, v))
        clip = str(m.get('clip') or '')
        if clip != self.clip:
            self.parar()
            self.clip = clip
        self.anda = m.get('estado', 'grabando') == 'grabando' and not self.escena.parada
        hecho = bool(d) and d['video']['estado'] in LISTOS
        falla = m.get('estado') == 'fallo' and not hecho   # (sin muestra pero con su vídeo hecho: no es «no salió»)
        if m.get('estado') == 'fallo' and hecho:
            self.u = 1.0
        if falla != self.fallo:
            self.fallo, self.error = falla, str(m.get('error') or '')
        frente = 1.0 if falla or (m.get('estado') == 'lista' and self.portada is not None) else 0.0
        if m.get('estado') == 'no':                        # (de ese vídeo no se puede sacar muestra: se queda el dibujo, ya montado)
            self.u = 1.0
        if frente != self.vuelta_.objetivo:
            self.vuelta_.objetivo = frente
            if mov.quieto() or not self.escena.isVisible():
                self.vuelta_.poner(frente)
            else:
                self.escena.mover(self)
                if frente and not falla:
                    self.bota(0.5)
        self.ensucia()

    def _con_portada(self, im, vez):
        if vez == self._vez and im is not None and not im.isNull():
            self.portada = im
            self.escena.mide_cartas()
            self.poner(self._d)

    def lista(self):
        return bool(self.clip) and self.vuelta_.objetivo > 0.5 and not self.fallo

    # -- reproducir
    def tocar(self, con_voz=True):
        if not self.lista():
            return
        import vistas_slider
        self.parar()
        w = max(self.r.width(), self.r.height() * 9 / 16) * (1 + self.ENCIMA) * self.escena.devicePixelRatioF()
        self.reprod, self.con_voz, self._vueltas = vistas_slider.Reproductor(self.clip), con_voz, 0
        if self.portada is not None:
            a = self.portada.width() / max(1, self.portada.height())
            w = max(self.r.width(), self.r.height() * a) * (1 + self.ENCIMA) * self.escena.devicePixelRatioF()
            self.reprod.tam = (int(w) // 2 * 2, int(w / a) // 2 * 2)
        self.reprod.arrancar()

    def parar(self):
        if self.reprod is not None:
            self.reprod.parar()
            self.escena.soltados = [r for r in self.escena.soltados if r._hilo is not None and r._hilo.is_alive()] + [self.reprod]
            self.reprod = self._img = None
            if self.con_voz:
                self.escena.voz.callar()
            self.con_voz = False
            self.ensucia()

    def senalar(self, si):
        super().senalar(si)
        if si:
            self.tocar(True)
        elif self.reprod is not None:
            self.parar()
            if self.escena.elegida == self.i:              # (la del centro sigue, callada)
                self.tocar(False)

    def enfocar(self, si):
        super().enfocar(si)
        if self.toque is None or not self.toque.underMouse():
            self.senalar(si)

    def tic(self, dt):
        """15 veces por segundo mientras se monta; con el vídeo, solo si trae un cuadro nuevo."""
        if self.reprod is not None:
            im = self.reprod.imagen()
            if im is not None and im is not self._img:
                if self._img is None and self.con_voz or self.con_voz and self.reprod.vueltas != self._vueltas:
                    self._vueltas = self.reprod.vueltas    # (la voz, con el primer cuadro de cada vuelta)
                    self.escena.voz.tocar(self.clip)
                self._img = im
                self.escena.sucio(self.zona)
        elif (self.vuelta_.x < 0.5 and self.anda or self.fallo) and not mov.quieto():
            self._t += dt
            if (self.escena._tic + self.i) % 2 == 0:
                self.escena.sucio(self.zona)

    def paso(self, dt):
        antes = self.vuelta_.x
        anda = self.vuelta_.paso(dt)
        if not anda:
            self.vuelta_.poner(self.vuelta_.objetivo)
        if antes < 0.5 <= self.vuelta_.x and not self.fallo:
            self.escena.se_dio_la_vuelta(self)
        return super().paso(dt) or anda

    def aparcar(self):
        super().aparcar()
        self.vuelta_.poner(self.vuelta_.objetivo)

    # -- pintar
    def dibuja(self, p, r, q):
        x = max(0.0, self.vuelta_.x)
        s = abs(math.cos(math.pi * x))
        if s < 0.02:
            return
        p.save()
        p.scale(s, 1.0 + 0.05 * (1 - s))
        if x >= 0.5 and not self.fallo and self._img is None:
            self.estampa(p, *self.guardada(('foto', self._vez), r, self._foto))
            p.restore()
            return
        if x < 0.5:                                        # (el fondo y el marco, hechos una vez; encima, solo lo que se mueve)
            self.estampa(p, *self.guardada('dorso', r, lambda l, z: self._con_marco(l, z, lambda: PM.dorso(l, z, self.i))))
            p.setClipRect(r.adjusted(5, 5, -5, -5), Qt.ClipOperation.IntersectClip)
            PM.montaje(p, r, self.i, self._t, self.u, self.nombre_p)
            p.restore()
            return
        p.save()
        p.setClipPath(PIEL.recorte_video(r), Qt.ClipOperation.IntersectClip)
        if self.fallo:
            PM.roto(p, r, self._t)
            f, ls = PM.nombre_en(tr('Esta no salió'), r.width() * 0.84, max(13.0, 24 * self.escena.k * (r.width() / (250 * self.escena.k)) ** 0.5), 'extra')
            p.setFont(f)
            p.setPen(QColor('#FFFFFF'))
            for i, z in enumerate(ls):
                p.drawText(QRectF(r.x(), r.center().y() + r.height() * 0.13 + i * f.pixelSize() * 1.15, r.width(), f.pixelSize() * 1.3), Qt.AlignmentFlag.AlignCenter, z)
        else:
            cubrir(p, r, self._img)
        p.restore()
        self.estampa(p, *self.guardada('marco', r, _marco))
        p.restore()


    def _foto(self, p, r):
        """La portada con su marco, hecha una vez por tamaño."""
        self._con_marco(p, r, lambda: cubrir(p, r, self.portada))

    @staticmethod
    def _con_marco(p, r, pinta):
        p.save()
        p.setClipPath(PIEL.recorte_video(r))
        pinta()
        p.restore()
        _marco(p, r)


class PiezaMotivo(Pieza):
    """Un porqué: su dibujo y una frase corta."""
    CAPA = 9
    PIEZA = 'tarjeta'

    def __init__(self, escena, clave, frase, i):
        super().__init__(escena, frase)
        self.clave = clave if clave in mo._TODOS else MOTIVO.get(clave, 'usar')
        self.frase, self.semilla, self.flota = frase, i, 1.4 * i + 2.0

    def firma(self):
        return (self.clave, self.frase)

    def dibuja(self, p, r, q):
        t = PIEL.tarjeta(p, r, Estado(semilla=self.semilla, t=0.7)) or Tinta(PIEL.texto)
        l = min(r.height() * 0.62, 50 * self.escena.k)
        z = QRectF(r.x() + 13 * self.escena.k + t.dx, r.center().y() - l / 2 + t.dy, l, l)
        mo.dibujar(p, self.clave, z, mo.quieto(self.clave), mo.segun_tinta(t.color))
        x = z.right() + 11 * self.escena.k
        ancho = r.right() - x - 10 * self.escena.k
        f, ls = PM.nombre_en(self.frase, ancho, max(12.5, 17 * self.escena.k), 'negrita')
        p.setFont(f)
        p.setPen(QColor(t.color))
        a = f.pixelSize() * 1.18
        for i, linea in enumerate(ls):
            p.drawText(QRectF(x, r.center().y() + (i - len(ls) / 2) * a + t.dy, ancho + 6, a), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, linea)


class PiezaAccion(PiezaTecla):
    """Un dibujo y su nombre, en el muelle."""

    def __init__(self, escena, dibujo, nombre, pulsar):
        super().__init__(escena, dibujo, nombre, pulsar)
        self.muelle = None

    def redonda(self):
        return False

    def aire(self):
        return 9.0

    def reposo(self):
        return Pieza.reposo(self)

    def ancho(self, k):
        return QFontMetricsF(letra(max(13.0, 17 * k))).horizontalAdvance(self.nombre) + 84 * k

    def firma(self):
        return None if self.v['encima'].x or self.v['pulsado'].x or not self.latido.reposa() else (self.nombre, self.activo)

    def dibuja(self, p, r, q):
        k, t = self.escena.k_muelle, self.muelle.tinta if self.muelle is not None else Tinta(PIEL.texto)
        enc, b = lim(self.v['encima'].x), 1.5 * lim(self.v['pulsado'].x)
        if enc > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color(t.color, 0.13 * enc))
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        l = 42 * k
        opciones_ui.pintar_latido(p, self.latido, QRectF(r.x() + 13 * k, r.center().y() - l / 2 + b, l, l), mo.de_un_color(QColor(t.color).name(), PIEL.a.panel))
        p.setFont(letra(max(13.0, 17 * k)))
        p.setPen(QColor(t.color))
        p.drawText(QRectF(r.x() + 63 * k, r.y() + b, r.width() - 63 * k, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.nombre)


class PiezaSalir(PiezaTecla):
    CAPA = 58

    def __init__(self, escena, pulsar):
        super().__init__(escena, '', tr('Cerrar'), pulsar)

    def garabato(self, p, z, t):
        k, c = z.width() * 0.24, z.center()
        p.setPen(QPen(QColor(t.color), z.width() * 0.14, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for s in (-1, 1):
            p.drawLine(c + QPointF(-k, -k * s), c + QPointF(k, k * s))


class PiezaCita(PiezaTecla):
    """Abajo, en su esquina: a quién hay que citar, si hace falta. Sin tarjeta ni marco: quien no lo necesita no tropieza con ella."""

    def __init__(self, escena, pulsar):
        super().__init__(escena, 'cita', tr('¿Hay que citar a alguien?'), pulsar)
        self.credito = ''

    def redonda(self):
        return False

    def aire(self):
        return 9.0

    def reposo(self):
        return Pieza.reposo(self)

    def firma(self):
        return None

    def poner_credito(self, texto):
        if texto != self.credito:
            self.credito = texto
            self.toque.setAccessibleDescription(texto)
            self.ensucia()

    def dibuja(self, p, r, q):
        k, c, enc = self.escena.k, PIEL.a.sobre_fondo, max(lim(self.v['encima'].x), lim(self.v['elegido'].x))
        if enc > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color(c, 0.12 * enc))
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        l = max(24.0, 32 * k)
        opciones_ui.pintar_latido(p, self.latido, QRectF(r.x() + 8, r.center().y() - l / 2, l, l), mo.de_un_color(QColor(c).name(), PIEL.a.fondo[0]))
        x = r.x() + 8 + l + 8 * k
        ancho = r.right() - x - 6
        f, ls = PM.nombre_en(self.credito or self.nombre, ancho, max(12.5, 14.5 * k), 'medio')
        ls = ls[:2] if len(ls) < 3 else [ls[0], ls[1] + '…']
        p.setFont(f)
        p.setPen(QColor(c))
        fm, a = QFontMetricsF(f), f.pixelSize() * 1.2
        for i, z in enumerate(ls):
            p.drawText(QRectF(x, r.center().y() + (i - len(ls) / 2) * a, ancho + 4, a), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, fm.elidedText(z, Qt.TextElideMode.ElideRight, ancho + 4))


# ======================================================================================================================== el escenario
class EscenaPropuestas(Escena):
    perezosa = True
    px = Escenario.px
    _colocar_muelle = Escenario._colocar_muelle

    def __init__(self, padre, al_cerrar):
        super().__init__(padre)
        self.voz, self._al_cerrar = _Voz(self), al_cerrar
        self.s, self.esperando, self.elegida, self.datos, self._pendiente, self.ancha = None, False, None, {}, False, 0.0
        self.placas_pie, self._previas = {}, []
        self.parada = False                                # nadie está grabando: en pausa, cancelada o con error
        self.soltados, self._cambia = [], False            # los clips que se acaban de parar: su archivo sigue abierto un momento
        self.grupos, self.motivos = [], []                 # grupo: (pedestal, aro, carta, letra, letrero, chapa)
        self.dice = PiezaLetrero(self)
        self.subir(self.dice, 57)
        self.muelle = PiezaMuelle(self)
        self.a_otras = PiezaAccion(self, 'otra_combinacion', tr('Otras tres'), self._otras)
        self.a_carpeta = PiezaAccion(self, 'carpeta', tr('Abrir carpeta'), self._carpeta)
        self.a_retocar = PiezaAccion(self, 'pincel_principal', tr('Retocar'), self._retocar)
        self.a_seguir = PiezaAccion(self, 'usar', tr('Seguir'), lambda: self.s.seguir())
        self.muelle.teclas = [self.a_otras, self.a_carpeta, self.a_retocar, self.a_seguir]
        for z in (self.a_carpeta, self.a_retocar, self.a_seguir):
            z.visible = False
        self.cupula = PiezaCupula(self, tr('Elige una'), self._usar, marcable=True)
        self.cupula.poner_activo(False)
        self.salir = PiezaSalir(self, self._al_cerrar)
        self.cita, self._g_cita = PiezaCita(self, self._abrir_cita), None
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.colocar = self._colocar

    # -- la sesión
    def poner(self, s, esperando):
        if self._g_cita is not None:                       # (lo escrito es del video de antes: se guarda con él)
            self._g_cita.cerrar()
        if self.s is not None and self.s is not s:
            self.s.al_cambiar = None
        self.s, self.esperando, self.elegida, self._cambia = s, esperando, None, False
        self.salir.poner_nombre(tr('Cancelar') if esperando else tr('Cerrar'))
        s.al_cambiar = self._avisan
        d = s.estado()
        self.datos = {'tanda': d['tanda'], 'propuestas': []}
        self._montar(len(d['propuestas']) or 3)
        self.leer(d)
        ps = d['propuestas']
        suya = next((i for i, x in enumerate(ps) if x['letra'] == d['elegida']), 0 if len(ps) == 1 else None)
        if suya is not None:
            self._escoger(suya, False)

    def _avisan(self):
        """(desde un hilo de propuestas.py) Muchos avisos seguidos: una sola lectura."""
        if not self._pendiente:
            self._pendiente = True
            ui.ejecutar_en_ui(self._toca_leer)

    def _toca_leer(self):
        self._pendiente = False
        if ui.vivo(self) and self.s is not None:
            self.leer(self.s.estado())

    def _montar(self, n):
        for g in self.grupos:
            for z in g:
                z.quitar()
        for z in self.motivos:
            z.quitar()
        self.grupos, self.motivos, self.elegida = [], [], None
        for i in range(n):
            g = (PiezaPie(self), PiezaAro(self), PiezaPropuesta(self, i, lambda i=i: self._pulsada(i)), PiezaTitulo(self), PiezaLetrero(self), PiezaEstado(self))
            g[3].texto = self._letra(i)
            self.grupos.append(g)
        self._capas()
        self.orden_tab([g[2] for g in self.grupos], self.muelle.teclas, [self.cupula, self.cita, self.salir])
        if self.tamano:
            self.recolocar()

    def _letra(self, i):
        ps = self.datos.get('propuestas') or []
        return ps[i]['letra'] if i < len(ps) else LETRAS[3 * ((int(self.datos.get('tanda') or 1) - 1) % 3) + i % 3]

    def leer(self, d):
        if self._cambia and d['propuestas']:               # (ya se pidieron otras: las de antes no vuelven a salir)
            return
        antes, self.datos = self.datos, d
        self.parada = d['fase'] in ('cancelada', 'error') or d['en_pausa']
        ps = d['propuestas']
        if ps and len(ps) != len(self.grupos):
            self._montar(len(ps))
        if [(x['letra'], x['nombre']) for x in ps] != [(x['letra'], x['nombre']) for x in antes.get('propuestas') or []]:
            self.calentar()
        if not ps and self.elegida is not None:            # («Otras tres»)
            self._escoger(None)
        grabando = d['fase'] in ('grabando', 'listas', 'cancelada')
        for i, (ped, aro, carta, tit, rot, chapa) in enumerate(self.grupos):
            x = ps[i] if i < len(ps) else None
            carta.poner(x)
            v = x['video'] if x else {}
            hecho = v.get('estado') in LISTOS
            aro.poner(1.0 if hecho else float(v.get('progreso') or 0.0) if grabando else 0.0, v.get('estado') == 'fallo')
            chapa.estado(self._anda_en(x), self.isVisible())
            if self.elegida != i:
                tit.poner(self._letra(i), self.isVisible())
            self._rotular(i)
            carta.poner_nombre(self._leido(i))
        dice = {'analizando': tr(d['texto'] or 'Pensando…'), 'error': tr('No se pudo. Prueba con otras tres')}.get(d['fase'], tr('En pausa') if d['en_pausa'] and d['fase'] in ('grabando', 'muestras') or d['fase'] == 'cancelada' else '')
        if not dice and any(x['video']['estado'] == 'no' for x in ps):
            dice = tr('Solo se edita la que elijas')      # (con el timeline abierto: muestras de las tres, y el vídeo lo monta GO)
        self._decir(dice)
        self._pintar_muelle()
        self._repasa_motivos()
        self.cita.poner_credito(d.get('credito') or '')
        if antes and antes.get('fase') != 'listas' and d['fase'] == 'listas' and self.isVisible() and not self.esperando:
            import momentos
            momentos.logrado(self.window())

    def _decir(self, dice):
        if dice != self.dice.texto:
            self.dice.texto = dice
            self.dice.visible = bool(dice)
            if self.tamano:
                self._colocar_dice()
                self.dice.colocada()
                if dice:
                    self.dice.bota(0.6)

    def mide_cartas(self):
        """Ha llegado una portada: si el vídeo es apaisado, las cartas también."""
        ancha = next((c.portada.width() / c.portada.height() for _p, _a, c, *_r in self.grupos if c.portada is not None), 0.0)
        if ancha and abs(ancha - (self.ancha or 0.5625)) > 0.12:
            self.ancha = ancha
            self.mudar(lambda: None, 0.4)
        self.ancha = self.ancha or ancha

    @staticmethod
    def _anda_en(x):
        """Lo que dice su chapa: '' | 'cola' | 'graba' | 'lista' | 'fallo'. Primero la muestra y, con ella hecha, el vídeo entero."""
        if x is None:
            return ''
        m, v = x['muestra']['estado'], x['video']['estado']
        if v in LISTOS:
            return 'lista'
        if 'fallo' in (m, v):
            return 'fallo'
        if m in ('espera', 'grabando'):
            return 'cola' if m == 'espera' else 'graba'
        return {'espera': 'cola', 'grabando': 'graba'}.get(v, '')

    def _leido(self, i):
        ps = self.datos.get('propuestas') or []
        if i >= len(ps):
            return self._letra(i)
        x = ps[i]
        m, v = x['muestra'], x['video']
        como = {'fallo': tr('Esta no salió'), 'lista': tr('Lista'), 'cola': tr('En cola'), '': tr('Solo se edita la que elijas') if v['estado'] == 'no' else ''}.get(
            self._anda_en(x), f"{round(100 * (v['progreso'] if v['estado'] == 'grabando' else m['progreso']))} %")
        return f"{x['letra']}: {x['nombre']}. {x['frase']}. {como}"

    def _rotular(self, i):
        ps = self.datos.get('propuestas') or []
        nombre, rot = (ps[i]['nombre'] if i < len(ps) else ''), self.grupos[i][4]
        texto = self._letra(i) if self.elegida == i else nombre
        if texto != rot.texto:
            rot.texto, rot.visible = texto, bool(texto)
            if self.tamano:
                self._colocar_rotulo(i)
                rot.colocada()
                rot.bota(0.5)

    def se_dio_la_vuelta(self, carta):
        """Su muestra acaba de aparecer."""
        if self.isVisible():
            PiezaGolpe(self, carta.r.center(), self.grupos[carta.i][0].r.width() * 0.60, carta.i, 8)
            self.grupos[carta.i][0].fiesta(1.6)
            self.grupos[carta.i][0].bota(-0.8)
            if self.elegida == carta.i:
                carta.tocar(False)

    # -- dónde va cada cosa
    def y(self, v):
        return v * self.k + max(0.0, self.height() - 860.0 * self.k) * 0.42

    def _marco_de(self, cx, cy, alto):
        """El hueco de una carta de ese alto (en vertical); si el vídeo es apaisado, del ancho que le toca."""
        a = self.ancha or 0.5625
        w, h = (alto * 0.5625, alto) if a < 0.8 else (alto * 0.86, alto * 0.86 / a)
        if 0.65 < a < 0.8:
            w = h * a
        return QRectF(self.px(cx - w / 2), self.px(cy - h / 2), self.px(w), self.px(h))

    def _colocar(self, W, H):
        k, n, e = self.k, len(self.grupos), self.elegida
        otras = [i for i in range(n) if i != e]
        for i, (ped, aro, carta, tit, rot, chapa) in enumerate(self.grupos):
            if e is None:
                cx, cy, d, alto = W / 2 + (i - (n - 1) / 2) * 408 * k, self.y(362), 376 * k, 464 * k
                carta.giro = (i - (n - 1) / 2) * 2.4
            elif i == e:
                cx, cy, d, alto = W / 2, self.y(384), 540 * k, 484 * k
                carta.giro = 0.0
            else:
                s = -1 if otras.index(i) == 0 else 1
                cx, cy, d, alto = W / 2 + s * 368 * k, self.y(386), 218 * k, 258 * k
                carta.giro = s * 5.0
            ped.r = QRectF(self.px(cx - d / 2), self.px(cy - d / 2), d, d)
            carta.r = self._marco_de(cx, cy, alto)
            if carta.r.top() < 88 and i != e:
                carta.r.moveTop(88)
            m = 15 * k + d * 0.02
            aro.r = ped.r.adjusted(-m, -m, m, m)
            cap = d * (0.215 if e == i else 0.30)
            pie = max(ped.r.bottom() - d * 0.02, carta.r.bottom() + cap * 0.18) if e != i else cy + d * 0.45
            tit.r = QRectF(cx - d * 0.47, pie - cap, d * 0.94, cap)
            self._colocar_rotulo(i)
            c = max(26.0, d * 0.13)
            ang = math.radians(-52)
            o, R = aro.r.center(), aro.r.width() / 2
            chapa.r = QRectF(o.x() + R * math.cos(ang) - c / 2, o.y() + R * math.sin(ang) - c / 2, c, c)
        for j, z in enumerate(self.motivos):
            s, fila = (-1 if j % 2 == 0 else 1), j // 2
            w, h = 212 * k, 92 * k
            z.r = QRectF(W / 2 + s * 552 * k - w / 2, self.y(192 + fila * 416) - h / 2, w, h)
            z.giro, z.visible = s * (-3.0 if fila else 3.0), k >= 0.70
        self._colocar_dice()
        self._colocar_muelle(W, H)
        self._colocar_cita()
        d = max(40.0, 46 * k)
        self.salir.r = QRectF(28 * k, max(84.0, 92 * k), d, d)

    def _colocar_rotulo(self, i):
        _p, _a, carta, _t, rot, _c = self.grupos[i]
        r = carta.r
        w, h = min(rot.ancho(), r.width() * 0.94), max(24.0, 31 * self.k)
        rot.r = QRectF(self.px(r.center().x() - w / 2), self.px(r.y() + 12 * self.k), w, h)
        rot.giro = 0.0

    def _colocar_cita(self):
        """En la esquina, a la altura del muelle, en lo que él deja libre."""
        m, k = self.muelle.r, self.k
        w, h = min(236 * max(k, 0.9), m.left() - 34 * k), max(44.0, 50 * k)
        self.cita.visible = w > 120
        self.cita.r = QRectF(self.px(20 * k), self.px(m.center().y() - h / 2), max(1.0, w), h)

    def _colocar_dice(self):
        w, h = self.dice.ancho() + 14, max(30.0, 38 * self.k)
        self.dice.r = QRectF(self.px(self.width() / 2 - w / 2), self.px(max(84.0, 92 * self.k)), w, h)

    def _capas(self):
        for i, g in enumerate(self.grupos):
            base = 30 if i == self.elegida else 10
            for z, c in zip(g, (0, 1, 2, 5, 4, 3)):
                self.subir(z, base + c)

    def calentar(self):
        """El nombre de cada una en gigante y su letra en pequeño: lo que saldrá al elegir."""
        if not self.tamano:
            return
        ps, k, cola = self.datos.get('propuestas') or [], self.k, []
        for i, g in enumerate(self.grupos):
            if i < len(ps):
                for d, cap in ((540 * k, 0.215), (218 * k, 0.30)):      # (y al revés: cada texto se va con el tamaño nuevo)
                    for texto in (ps[i]['nombre'], ps[i]['letra']):
                        cola.append(lambda t=g[3], x=texto, w=d * 0.94, h=d * cap: t._placa(x, QRectF(-w / 2, -h / 2, w, h)))
                cola.append(lambda i=i, x=ps[i]['letra']: self._hornea_rotulo(i, x))
        cola.append(self._hornea_usar)
        self.por_calentar = [f for f in self.por_calentar if hasattr(f, 'k')] + cola      # (lo que ya esperaba su turno, delante)

    def _hornea_rotulo(self, i, texto):
        rot = self.grupos[i][4] if i < len(self.grupos) else None
        if rot is not None:
            antes, rot.texto, r = rot.texto, texto, QRectF(rot.r)
            self._colocar_rotulo(i)
            self.hornea(rot)
            rot.texto, rot.r = antes, r

    def _hornea_usar(self):
        c = self.cupula
        antes = c.nombre, c.activo
        c.nombre, c.activo = tr('Usar esta'), True
        self.hornea(c)
        c.nombre, c.activo = antes

    # -- elegir y cambiar de idea
    def _pulsada(self, i):
        if i == self.elegida:
            c = self.grupos[i][2]
            c.parar() if c.reprod is not None and c.con_voz else c.tocar(True)
        elif i < len(self.datos.get('propuestas') or []):
            self._escoger(i)

    def _porques(self, i):
        """[(clave, frase)] de esa, sin repetir, cuatro como mucho; si algo falló, qué pasó va delante."""
        ps = self.datos.get('propuestas') or []
        if i is None or i >= len(ps):
            return []
        x, sale = ps[i], {}
        if self._anda_en(x) == 'fallo':
            error = next((str(y.get('error') or '') for y in (x['muestra'], x['video']) if y['estado'] == 'fallo'), '')
            sale[tr('Esta no salió') + (f': {error[:48]}' if error else '')] = 'ayuda'
        for clave, frase in x['motivos']:
            if frase:
                sale.setdefault(frase, str(clave))
        return [(c, f) for f, c in list(sale.items())[:4]]

    def _repasa_motivos(self):
        """La sesión manda: un motivo que al final no se cumplió se quita (y si falló algo, se dice), también con la tarjeta ya a la vista."""
        nuevos, puestos = self._porques(self.elegida), {z.frase: z for z in self.motivos}
        if [f for _c, f in nuevos] == list(puestos):
            return

        def cambiar():
            for f, z in puestos.items():
                if f not in [x for _c, x in nuevos]:
                    z.quitar()
            self.motivos = [puestos.get(f) or PiezaMotivo(self, c, f, n + 1) for n, (c, f) in enumerate(nuevos)]
        self.mudar(cambiar, 0.36)
        for z in self.motivos:
            if z.frase not in puestos:
                q = z.r.center()
                z.venir(Pose(q.x(), q.y(), 0.0, z.giro * 5, 0.0), 0.10, 0.34, atras_mucho)

    def _escoger(self, i, animar=True):
        antes, self.elegida = self.elegida, i
        for g in self.grupos:
            g[2].parar()
        for z in self.motivos:
            z.quitar()
        self.motivos = []
        ps = self.datos.get('propuestas') or []
        self.motivos = [PiezaMotivo(self, clave, frase, n + 1) for n, (clave, frase) in enumerate(self._porques(i))]
        self._capas()
        for j, g in enumerate(self.grupos):                # (la elegida: su nombre, en gigante; las demás, su letra)
            g[3].poner(ps[j]['nombre'] if j == i and j < len(ps) else self._letra(j), animar and self.isVisible(), 0.16 if j == i else 0.0)
            g[2].meta('elegido', 1.0 if j == i else 0.0)
            self._rotular(j)
        self._pintar_muelle()
        if not self.tamano:
            return
        if animar and self.isVisible() and not mov.quieto():
            self.mudar(lambda: None, 0.50, atras)
            c = self.grupos[i][2] if i is not None else None
            for j, z in enumerate(self.motivos):
                q = z.r.center()
                z.venir(Pose(self.width() / 2, q.y(), 0.2, z.giro * 6, 0.0), 0.26 + 0.05 * j, 0.40, atras)
            if c is not None:
                ui.despues(330, lambda: self._encaja(i), self)
        else:
            self.recolocar()
            if i is not None:
                self.grupos[i][2].tocar(False)
        if antes is None or i is None:
            self.orden_tab([g[2] for g in self.grupos], self.muelle.teclas, [self.cupula, self.cita, self.salir])

    def _encaja(self, i):
        if self.elegida != i or not self.isVisible():
            return
        ped, _aro, carta = self.grupos[i][:3]
        PiezaGolpe(self, carta.r.center(), ped.r.width() * 0.62, 3, 28)
        ped.bota(-1.0)
        ped.fiesta(1.6)
        carta.tocar(True)                                  # (la acaba de elegir: que se oiga)

    def _pintar_muelle(self):
        d, i = self.datos, self.elegida
        ps = d.get('propuestas') or []
        suya = ps[i] if i is not None and i < len(ps) else None
        carpeta = self._cual_carpeta(suya)
        ver = {self.a_otras: bool(ps) or d.get('fase') == 'error', self.a_carpeta: bool(carpeta), self.a_retocar: bool(self._proyecto(suya)), self.a_seguir: (bool(d.get('en_pausa')) or d.get('fase') == 'cancelada') and not self.esperando}
        cambia = any(z.visible != v for z, v in ver.items())
        for z, v in ver.items():
            z.visible = v
        usada = suya is not None and not self.esperando and d.get('elegida') == suya['letra']
        nombre = tr('Elige una') if suya is None else tr('En uso') if usada else tr('Usar esta')
        if self.cupula.nombre != nombre:
            self.cupula.poner_nombre(nombre)
            self.cupula.bota(0.6)
        self.cupula.poner_activo(suya is not None)
        self.cupula.meta('elegido', 1.0 if usada else 0.0)
        if cambia and self.tamano:
            self._colocar_muelle(float(self.width()), float(self.height()))
            self._colocar_cita()
            for z in self.muelle.teclas + [self.muelle, self.cupula, self.cita]:
                z.colocada()

    # -- lo que se puede hacer
    @staticmethod
    def _cual_carpeta(x):
        c = (x or {}).get('video', {}).get('carpeta')
        return c if c and Path(c).is_dir() else ''

    def _proyecto(self, x):
        c = self._cual_carpeta(x)
        return str(Path(c) / '2 Proyecto editable') if c and (Path(c) / '2 Proyecto editable').is_dir() and x['video']['estado'] in LISTOS else ''

    def _suya(self):
        ps = self.datos.get('propuestas') or []
        return ps[self.elegida] if self.elegida is not None and self.elegida < len(ps) else None

    def _carpeta(self):
        import ajustes_ui
        ajustes_ui.abrir_carpeta(self._cual_carpeta(self._suya()))

    def _retocar(self):
        import ajustes_ui
        ajustes_ui.abrir_carpeta(self._proyecto(self._suya()))

    def _otras(self):
        if self._cambia:
            return
        self._cambia = True
        self._escoger(None)
        self.voz.olvidar()
        s, soltados, self.soltados = self.s, self.soltados, []
        self.leer(dict(self.datos, fase='analizando', texto='Pensando otras tres…', propuestas=[], elegida='', tanda=int(self.datos.get('tanda') or 1) + 1))

        def trabajo():                                     # (otras() borra las muestras de antes, y Windows no borra un archivo abierto)
            fin = time.monotonic() + 2.0
            while any(r._hilo is not None and r._hilo.is_alive() for r in soltados) and time.monotonic() < fin:
                time.sleep(0.03)
            s.otras()

        def hecho(_r, error):
            self._cambia = False
            if self.s is s:
                self.leer(s.estado())
            if error is not None:
                import registro
                registro.excepcion(''.join(traceback.format_exception(error)), origen='Propuestas · otras tres')
                self._decir(tr('No se pudo. Prueba con otras tres'))
        ui.correr_en_hilo(self, trabajo, hecho)

    def _abrir_cita(self):
        if self._g_cita is None:
            from escenario_ui import Globo
            self._e_cita = ui.Entrada(placeholder=tr('Video de Ana López, CC BY'), tam=15, alto=44)
            self._e_cita.setAccessibleName(tr('¿Hay que citar a alguien?'))
            self._e_cita.setMaxLength(300)
            self._g_cita = Globo(self, [ui.Etiqueta(tr('¿Hay que citar a alguien?'), 16, peso='negrita', color='#FFFFFF'), self._e_cita], 400, self._citar)
            self._e_cita.returnPressed.connect(self._g_cita.cerrar)
            self._espera_cita = ui.QTimer(self)            # (se guarda al dejar de escribir y al cerrar: con los videos ya entregados, cada cambio reescribe sus LEEME)
            self._espera_cita.setSingleShot(True)
            self._espera_cita.setInterval(1200)
            self._espera_cita.timeout.connect(self._citar)
            self._e_cita.textEdited.connect(lambda _t: self._espera_cita.start())
        if not self._g_cita.abierto():
            self._e_cita.setText(self.cita.credito)
        self._g_cita.alternar(self.cita)
        if self._g_cita.abierto():
            ui.despues(0 if mov.quieto() else 240, lambda: self._g_cita.abierto() and self._e_cita.setFocus(Qt.FocusReason.OtherFocusReason), self)

    def _citar(self):
        self._espera_cita.stop()
        texto = ' '.join(self._e_cita.text().split())
        if self.s is not None and texto != self.cita.credito:
            self.cita.poner_credito(texto)
            self.s.citar(texto)

    def _usar(self):
        if self._g_cita is not None:
            self._g_cita.cerrar()
        x = self._suya()
        if x is None:
            return
        import momentos
        momentos.golpe(self, self.cupula.r.center(), int(self.cupula.r.width()), 5)
        self.s.elegir(x['letra'])
        if self.esperando:                                 # (GO sigue con ella)
            self.esperando = False
            ui.despues(420, self._al_cerrar, self)
        else:
            self.leer(self.s.estado())

    # -- entrar, moverse, salir
    def entrada(self):
        if mov.quieto() or not self.isVisible() or not self.tamano:
            return
        k = self.k
        teclas = [z for z in self.muelle.teclas if z.visible]
        piezas = [self.grupos[0][0]] + [g[2] for g in self.grupos] + [g[4] for g in self.grupos if g[4].visible] + [self.muelle, self.cupula] + teclas
        self._previas = [lambda z=z: self.hornea(z) for z in piezas] + [lambda t=g[3]: t.calentar(t.texto) for g in self.grupos]
        d0 = 0.022 * len(self._previas)                    # (lo que tardan sus dibujos en quedar hechos, de uno en uno: así ninguno frena la entrada)
        self._previa()
        for i, (ped, aro, carta, tit, rot, chapa) in enumerate(self.grupos):
            t0, c = d0 + 0.10 * i, ped.r.center()
            ped.venir(Pose(c.x(), c.y() + 150 * k, 0.1, -40, 0.0), t0, 0.46, atras_mucho)
            ped.fiesta(d0 + 1.6)
            aro.venir(Pose(c.x(), c.y(), 0.3, -90, 0.0), t0 + 0.22, 0.40)
            q = carta.r.center()
            carta.venir(Pose(q.x(), -carta.r.height() * 0.6, 0.9, (-1, 1, -1)[i % 3] * 16, 1.0), t0 + 0.14, 0.44, atras)
            tit.estampar(t0 + 0.36)
            q = rot.r.center()
            rot.venir(Pose(q.x(), q.y(), 0.0, 0, 0.0), t0 + 0.50, 0.26, atras_mucho)
        q = self.muelle.r.center()
        self.muelle.venir(Pose(q.x(), q.y() + 190 * k, 0.86, 0, 1.0), d0 + 0.26, 0.38, atras)
        for i, z in enumerate(teclas):
            q = z.r.center()
            z.venir(Pose(q.x(), q.y() + 110 * k, 0.4, 0, 0.0), d0 + 0.38 + 0.03 * i, 0.30, atras_mucho)
        q = self.cupula.r.center()
        self.cupula.venir(Pose(q.x(), q.y() + 60 * k, 0.0, -25, 1.0), d0 + 0.44, 0.40, atras_mucho)
        q = self.cita.r.center()
        self.cita.venir(Pose(q.x() - 40 * k, q.y(), 1.0, 0, 0.0), d0 + 0.62, 0.30)

    def _previa(self):
        if self._previas and self.isVisible():
            self._previas.pop(0)()
            ui.despues(6, self._previa, self)

    def showEvent(self, e):
        super().showEvent(e)
        self.calentar()
        self.entrada()

    def hideEvent(self, e):
        super().hideEvent(e)
        if self._g_cita is not None:
            self._g_cita.cerrar()
        for g in self.grupos:
            g[2].parar()
        self.voz.callar()

    al_latir = None

    def en_reposo(self, dt):
        for g in self.grupos:
            g[2].tic(dt)
            g[5].tic(dt)
        if self._tic % 30 == 0 and self.al_latir is not None:
            self.al_latir()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.atras_()
        else:
            super().keyPressEvent(e)

    def atras_(self):
        """Esc: primero, volver a las tres; luego, cerrar (con GO esperando no se cierra sin querer)."""
        if self.elegida is not None:
            self._escoger(None)
        elif not self.esperando:
            self._al_cerrar()


# ======================================================================================================================== la pantalla
class PantallaPropuestas(QWidget):
    """Tapa la página Inicio entera (el menú de arriba y los botones de la ventana se quedan por encima)."""

    def __init__(self, app, pagina):
        super().__init__(pagina)
        self.app, self.pagina, self._debajo = app, pagina, []
        self.setProperty('fondo_de_pagina', True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, vestido.PIEL is not None)
        if vestido.PIEL is None:
            import proyecto_ui
            self.cielo = proyecto_ui.CieloDePagina(self)
        c = QVBoxLayout(self)
        c.setContentsMargins(0, 0, 0, 0)
        self.escena = EscenaPropuestas(self, self.cerrar)
        c.addWidget(self.escena)
        pagina.installEventFilter(self)
        self.setGeometry(pagina.rect())
        self.hide()

    def eventFilter(self, o, e):
        if o is self.pagina:
            if e.type() == e.Type.Resize:
                self.setGeometry(o.rect())
            elif e.type() == e.Type.ChildAdded and self._debajo:       # (la zona del GO se vuelve a crear al cambiar de animación, y encima de todo)
                ui.despues(0, self._tapar_otra_vez, self)
        elif e.type() == e.Type.ShowToParent and self._debajo:      # (Inicio vuelve a enseñar algo suyo —el GO, al cambiar de estado—: se queda para cuando se cierre)
            ui.despues(0, self._tapar_otra_vez, self)
        return False

    def _tapar_otra_vez(self):
        if self._debajo:
            for h in self._hermanos():
                h.installEventFilter(self)                 # (si ya lo tenía, no se repite)
                if not h.isHidden():
                    h.hide()
                    if h not in self._debajo:
                        self._debajo.append(h)

    def _hermanos(self):
        return [h for h in self.pagina.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly) if h is not self]

    def paintEvent(self, _e):
        p = QPainter(self)
        if vestido.PIEL is None:
            p.fillRect(self.rect(), QColor('#050B18'))
            p.end()
            return
        import fondos_apariencia
        hecho = getattr(getattr(self.app, 'fondo', None), '_lienzo', None)
        if hecho is not None and hecho[0][:3] == (self.width(), self.height(), round(self.devicePixelRatioF(), 2)):
            p.drawImage(0, 0, hecho[1])
        else:
            p.drawImage(QPointF(0, 0), fondos_apariencia.lienzo_dialogo(self.width(), self.height(), self.devicePixelRatioF()))
        p.end()

    def zonas_ocupadas(self):
        return [self.rect()]

    def _sigue_el_go(self):
        """Se canceló el GO que esperaba, desde otro sitio: aquí ya no hay nada que elegir."""
        if self.escena.esperando and self._con_go and not getattr(self.app, '_un_clic', False):
            self.escena.esperando = False
            self.cerrar()

    def abrir(self, s, esperando=False):
        self._con_go = esperando and bool(getattr(self.app, '_un_clic', False))
        self.escena.al_latir = self._sigue_el_go
        self.escena.poner(s, esperando)
        self._tapar(True)
        self.setGeometry(self.pagina.rect())
        self.show()
        self.raise_()
        self.escena.setFocus(Qt.FocusReason.OtherFocusReason)

    def _tapar(self, si):
        """Lo de Inicio que queda debajo se esconde: ni se anima sin verse ni se llega a ello con Tab."""
        if si and not self._debajo:
            self._debajo = [h for h in self._hermanos() if not h.isHidden()]
            for h in self._hermanos():
                h.installEventFilter(self)
            for h in self._debajo:
                h.hide()
        elif not si:
            debajo, self._debajo = self._debajo, []
            for h in debajo:
                if ui.vivo(h):
                    h.removeEventFilter(self)
                    h.show()

    def cerrar(self):
        e = self.escena
        if e.esperando and e.s is not None:                # («Cancelar» con GO esperando: se cancela ese GO)
            e.esperando = False
            e.s.cancelar()
        if e.s is not None:
            e.s.al_cambiar = None
        e.voz.olvidar()
        self._tapar(False)
        self.hide()


def abrir(app, s, esperando=False):
    v = getattr(app, '_pantalla_propuestas', None)
    pagina = app._paginas['inicio']
    if v is None or not ui.vivo(v):
        v = app._pantalla_propuestas = PantallaPropuestas(app, pagina)
    if app._pagina_actual != 'inicio':
        app.ir_a('inicio')
    v.abrir(s, esperando)
    return v


def preguntar(app, s):
    """(hilo de GO: propuestas.PANTALLA) Dice si va a preguntar, y la abre en el hilo de la interfaz."""
    if not app.isVisible() or QGuiApplication.platformName() in ('offscreen', 'minimal'):      # (sin nadie delante no hay quien elija: GO sigue con la A)
        return False
    ui.ejecutar_en_ui(lambda: (abrir(app, s, True), QApplication.alert(app)))
    return True


def buscar(quien, video, al_saber):
    if not video:
        al_saber(None)
        return

    def mirar():
        import propuestas
        return propuestas.abierta(video)
    ui.correr_en_hilo(quien, mirar, lambda s, error: al_saber(None if error is not None else s))
