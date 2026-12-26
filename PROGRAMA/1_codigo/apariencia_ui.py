# CineCaptions · By Cinema Productions
# 1_codigo/apariencia_ui.py — v6.14: la galería de Ajustes › Apariencia: cada tarjeta es una muestra de cómo queda el programa con ella.
"""
Galeria(elegida, al_elegir)      una tarjeta por apariencia (apariencias.ORDEN), en tres columnas que se ajustan al ancho.

Cada tarjeta va vestida de su apariencia: arriba, su GO (una imagen fija; con el ratón encima se mueve de verdad); debajo, un trozo de página con su fondo, su
panel, su acento y su letra. De texto, solo el nombre. Las diez con animación grande comparten UN motor a 480 × 270 (go_vivo_ui.Taller) que solo existe con el
ratón encima; las tres clásicas se dibujan como siempre (estilos_inicio). Si este equipo no puede con una, su imagen sale apagada y con una señal pequeña.
"""
import time

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRawFont
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

import apariencias
import go_vivo_ui
import movimiento as mov
import qt_kit as ui
import vestido
import go_motions
from i18n import tr


def _c(color, alfa=1.0):
    """Cada tarjeta enseña los colores de SU apariencia: sin pasar por el traductor de la que está puesta."""
    if vestido.AP is None:
        return go_motions._c(color, alfa)
    c = ui.QColorReal(color)
    c.setAlphaF(alfa)
    return c


def _pas(p, x, y, w, h, color, alfa=1.0, r=None):
    if vestido.AP is None:
        return go_motions._pas(p, x, y, w, h, color, alfa, r)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(_c(color, alfa))
    r = min(w, h) / 2.0 if r is None else r
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


PAGINA = 84                                                 # alto del trozo de página, debajo de la imagen
VUELTA = 9.0                                                # el GO de mentira: 1,4 s quieto · clic · seis pasos · final
_LETRAS = {}


def _nombre(p, clave, texto, r, color):
    """El nombre, en la letra de los títulos de su apariencia ('' = la de siempre), a la izquierda de `r` y tan grande como quepa. La letra se lee del archivo
    (QRawFont) sin darla de alta en el programa: hacerlo obliga a Qt a repasar todas las del equipo."""
    cruda = None
    if clave:
        try:
            if clave not in _LETRAS:
                import go_vivo
                _LETRAS[clave] = QRawFont(str(go_vivo.recurso(vestido._LETRAS[clave][0])), 20.0)
            cruda = _LETRAS[clave]
            if not cruda.isValid() or not all(cruda.supportsCharacter(ord(x)) for x in texto):          # (japonés, ruso…: la de siempre)
                cruda = None
        except Exception:
            cruda = None
    if cruda is None:
        f = ui.fuente(20, peso='extra')
        while QFontMetricsF(f).horizontalAdvance(texto) > r.width() and f.pixelSize() > 13:
            f.setPixelSize(f.pixelSize() - 1)
        p.setFont(f)
        p.setPen(_c(color))
        p.drawText(r.adjusted(0, 0, 6, 0), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap), texto)
        return
    camino, x = QPainterPath(), 0.0
    camino.setFillRule(Qt.FillRule.WindingFill)              # (Clash dibuja cada letra con trazos que se pisan: sin esto salen agujeros)
    gorda = clave == 'clash' and bool(cruda.fontTable('fvar').size())       # (la variable, sin instancia, sale en su peso más fino: se engorda con su propio contorno)
    glifos = cruda.glyphIndexesForString(texto)
    for g, paso in zip(glifos, cruda.advancesForGlyphIndexes(glifos, QRawFont.LayoutFlag.KernedAdvances)):
        camino.addPath(cruda.pathForGlyph(g).translated(x, 0))
        x += paso.x() + (1.9 if gorda else 0.0)              # (y el hueco crece lo que engorda la letra: si no, se pisan)
    k = min(1.45, r.width() / max(1.0, x))
    p.save()
    p.translate(r.x(), r.center().y() + cruda.capHeight() * k / 2)
    p.scale(k, k)
    if gorda:
        p.setPen(QPen(_c(color), 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(_c(color))
        p.drawPath(camino)
    else:
        p.fillPath(camino, _c(color))
    p.restore()


class Tarjeta(QAbstractButton):
    def __init__(self, clave, galeria):
        super().__init__(galeria)
        self.clave, self.a, self.galeria = clave, apariencias.TODAS[clave], galeria
        self._pm, self._pm_de = None, None                  # la imagen fija, a su tamaño
        self._viva = None                                   # la última imagen en movimiento
        self._k = 0.0                                       # 0..1 con el ratón encima
        self._est = self._ctx = None
        self._t = 2.4
        self._piel, self._come = None, None                 # (la transición de esa apariencia, al elegirla)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(tr(self.a.nombre))
        self._reloj = QTimer(self)
        self._reloj.setInterval(16)
        self._reloj.timeout.connect(self._tic)

    # -- la imagen
    def _hueco(self):
        w = self.width() - 6.0
        return QRectF(3, 7, w, w * 9 / 16.0)

    def preparar_miniatura(self):
        """La imagen fija, en un rato libre (VentanaAjustes._preparar_en_reposo). True si la preparó ahora."""
        r, d = self._hueco(), self.devicePixelRatioF()
        medida = (max(2, int(r.width() * d)), max(2, int(r.height() * d)), round(d, 2))
        if self._pm_de == medida or not self.width():
            return False
        self._pm_de = medida
        try:
            if self.a.clasica:
                import estilos_inicio
                self._pm = estilos_inicio.miniatura(self.clave, int(r.width()), int(r.height()), dpr=d)
            else:
                im = QImage(str(go_vivo_ui.vista_fija(self.a.animacion)))
                if im.isNull():
                    self._pm = None
                else:
                    lienzo = QImage(medida[0], medida[1], QImage.Format.Format_RGB32)
                    go_vivo_ui.encajar(im, lienzo)
                    self._pm = QPixmap.fromImage(lienzo)
        except Exception:
            self._pm = None
        return True

    def comerse(self):
        """Al elegirla: su propia transición, en pequeño, se come la tarjeta."""
        if vestido.PIEL is None or self.a.clasica or mov.quieto():
            return
        import pieles
        self._piel, self._come, self._come_t = pieles.piel(self.clave), 0.0, None
        self._reloj.start()

    def poner_viva(self, im):
        self._viva = im
        self.update()

    # -- el ratón
    def enterEvent(self, e):
        self._reloj.start()
        self.galeria.encima(self)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._reloj.start()
        self.galeria.fuera(self)
        self._est = self._ctx = None
        self._viva = None
        super().leaveEvent(e)

    def hideEvent(self, e):
        self._reloj.stop()
        self._k, self._est, self._ctx, self._viva = 0.0, None, None, None
        super().hideEvent(e)

    def _tic(self):
        meta = 1.0 if self.underMouse() else 0.0
        self._k += (meta - self._k) * 0.22
        if abs(meta - self._k) < 0.01:
            self._k = meta
        if self.a.clasica and meta and not mov.quieto():
            self._mover_clasica()
        elif self._come is not None:
            pass
        elif self._k == meta:
            self._reloj.stop()
        self.update()

    def _mover_clasica(self):
        """Las tres de siempre no llevan motor: su escena en pequeño, a 30 por segundo."""
        self._par = not getattr(self, '_par', False)
        if self._par:
            return
        import estilos_inicio
        if self._est is None:
            self._est, self._ctx, self._t = estilos_inicio.crear(self.clave), estilos_inicio.Ctx(), 2.4
            for _ in range(72):
                self._est.avanzar(1 / 30.0, 1.0)
        self._t += 1 / 30.0
        self._est.avanzar(1 / 30.0, 2.0)
        self._ctx.t = self._t
        self._ctx.estado = 'trabajando' if int(self._t / 4.0) % 2 else 'listo'
        self._ctx.progreso, self._ctx.texto = (self._t % 4.0) / 4.0, ''
        r = self._hueco()
        try:
            self._viva = estilos_inicio.dibujar_miniatura(self._est, self._ctx, int(r.width()), int(r.height()), self.devicePixelRatioF())
        except Exception:
            self._viva = None

    # -- el dibujo
    def paintEvent(self, _e):
        a, w, h = self.a, float(self.width()), float(self.height())
        self.preparar_miniatura()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.translate(0, -4.0 * mov.suave(self._k))                          # con el ratón encima se levanta un poco
        img = self._hueco()
        toda = QRectF(img.x(), img.y(), img.width(), h - 14)
        radio = 18.0 * min(1.35, max(0.7, a.radio))
        camino = QPainterPath()
        camino.addRoundedRect(toda, radio, radio)
        if a.plano:
            _pas(p, toda.x(), toda.y() + 6, toda.width(), toda.height(), '#000000', 0.45, radio)
        p.save()
        p.setClipPath(camino)
        # el trozo de página: su fondo, un panel con su acento y el nombre en su letra
        fondo = QLinearGradient(0, img.bottom() - 40, 0, toda.bottom())
        for i, c in enumerate(a.fondo):
            fondo.setColorAt(i / max(1, len(a.fondo) - 1), _c(c))
        p.fillRect(QRectF(toda.x(), img.bottom() - 1, toda.width(), PAGINA + 20), fondo)
        self._pagina(p, QRectF(toda.x(), img.bottom(), toda.width(), toda.bottom() - img.bottom()))
        rota = bool(a.animacion and go_vivo_ui.rota(a.animacion))
        viva = self._viva
        if rota:
            p.setOpacity(0.80)
        if isinstance(viva, QImage):
            p.drawImage(img, viva)
        elif viva is not None or self._pm is not None:
            pm = viva if viva is not None else self._pm
            p.drawPixmap(img, pm, QRectF(pm.rect()))
        else:
            p.fillRect(img, _c(a.panel or '#0A1222'))
        p.setOpacity(1.0)
        if self._come is not None:
            ahora = time.perf_counter()                                       # (un cuadro lento, como el primero, no se salta la escena)
            self._come += min(0.05, ahora - (self._come_t or ahora))
            self._come_t, u = ahora, max(0.01, self._come / 1.1)
            if u >= 1.0:
                self._come = None
            else:
                self._piel.transicion(p, toda, u, 1, tr(a.nombre), ui.fuente(64, peso='extra'))
        p.restore()
        if rota:                                                             # este equipo no puede con ella: se queda con la escena de siempre
            ic = ui.icono_linea('ph.warning-circle', '#F5B84B')
            _pas(p, img.x() + 10, img.bottom() - 38, 28, 28, '#0A1222', 0.85)
            if ic is not None:
                p.drawPixmap(QPointF(img.x() + 15, img.bottom() - 33), ic.pixmap(18, 18))
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self.isChecked():
            p.setPen(QPen(_c(ui.ACCENT_CLARO), 3.0))
            p.drawRoundedRect(toda, radio, radio)
            x, y = toda.right() - 40, toda.y() + 12
            _pas(p, x, y, 28, 28, ui.ACCENT_CLARO)
            p.setPen(QPen(_c('#07120E'), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([QPointF(x + 8.5, y + 14.5), QPointF(x + 12.5, y + 18.5), QPointF(x + 20, y + 10)])
        else:
            p.setPen(QPen(_c('#FFFFFF', 0.10 + 0.22 * self._k), 1.2))
            p.drawRoundedRect(toda, radio, radio)
        p.end()

    def _pagina(self, p, r):
        a = self.a
        panel, acento = a.panel or '#101B31', a.acento or ui.ACCENT
        ancho = min(128.0, r.width() * 0.40)
        q = QRectF(r.right() - ancho - 14, r.y() + 14, ancho, r.height() - 28)
        rr = min(q.height() / 2, 9.0 * a.radio)
        if a.plano:
            _pas(p, q.x(), q.y() + 4, q.width(), q.height(), '#000000', 0.30, rr)
        _pas(p, q.x(), q.y(), q.width(), q.height(), panel, 1.0, rr)
        if a.borde:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_c(a.borde), 1.0))
            p.drawRoundedRect(q, rr, rr)
        _pas(p, q.x() + 12, q.y() + 11, q.width() * 0.42, 6, '#FFFFFF', 0.88)
        _pas(p, q.x() + 12, q.y() + 22, q.width() * 0.28, 5, a.acento2 or '#FFFFFF', 0.85 if a.acento2 else 0.35)
        x = q.right() - 38                                                    # un interruptor encendido y un botón
        _pas(p, x, q.y() + 10, 26, 14, acento)
        _pas(p, x + 14, q.y() + 12, 10, 10, panel if a.acento and _claro(acento) else '#FFFFFF')
        _pas(p, q.x() + 12, q.bottom() - 21, q.width() - 24, 11, acento, 1.0, min(5.5, 4.0 * a.radio))
        _nombre(p, a.letra, tr(a.nombre), QRectF(r.x() + 18, r.y(), q.x() - r.x() - 34, r.height()), a.sobre_fondo)


def _claro(color):
    c = ui.QColorReal(color)
    return 0.3 * c.red() + 0.59 * c.green() + 0.11 * c.blue() > 170


class Galeria(QWidget):
    HUECO = 18

    def __init__(self, elegida, al_elegir, padre=None):
        super().__init__(padre)
        self._al_elegir = al_elegir
        self.tarjetas = []
        for clave in apariencias.ORDEN:
            t = Tarjeta(clave, self)
            t.clicked.connect(lambda _=False, k=clave: self.elegir(k))
            self.tarjetas.append(t)
        self._taller, self._de = None, None                 # el único motor, y la tarjeta que lo enseña
        self._t0, self._pasos = 0.0, 0
        self._espera = QTimer(self)                          # al pasar de largo no se arranca nada
        self._espera.setSingleShot(True)
        self._espera.setInterval(140)
        self._espera.timeout.connect(self._arrancar)
        self._go = QTimer(self)
        self._go.setInterval(50)
        self._go.timeout.connect(self._go_de_mentira)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.poner(elegida)

    def poner(self, clave):
        for t in self.tarjetas:
            t.setChecked(t.clave == clave)

    def elegir(self, clave):
        self.poner(clave)
        for t in self.tarjetas:
            if t.clave == clave:
                t.comerse()
        self._al_elegir(clave)

    # -- las columnas
    def _medidas(self, ancho):
        cols = max(1, min(3, int((ancho + self.HUECO) // ((290 if vestido.PIEL is None else 440) + self.HUECO))))       # (en «Escenario», de dos en dos: más grandes)
        w = (ancho - self.HUECO * (cols - 1)) / cols
        return cols, w, (w - 6) * 9 / 16.0 + PAGINA + 14

    def _alto(self, ancho):
        cols, _w, h = self._medidas(ancho)
        filas = (len(self.tarjetas) + cols - 1) // cols
        return int(filas * h + (filas - 1) * 8)

    def sizeHint(self):
        return QSize(940, self._alto(max(self.width(), 940)))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        cols, w, h = self._medidas(self.width())
        for i, t in enumerate(self.tarjetas):
            t.setGeometry(int(round((i % cols) * (w + self.HUECO))), int(round((i // cols) * (h + 8))), int(w), int(h))
        alto = self._alto(self.width())
        if alto != self.minimumHeight():
            self.setFixedHeight(alto)
            self.updateGeometry()

    # -- la que está bajo el ratón
    def encima(self, t):
        self._de = t
        self._parar()
        if t.a.animacion and not go_vivo_ui.rota(t.a.animacion) and not mov.quieto():
            self._espera.start()

    def fuera(self, t):
        if self._de is t:
            self._de = None
            self._parar()

    def hideEvent(self, e):
        self._de = None
        self._parar()
        super().hideEvent(e)

    def _parar(self):
        self._espera.stop()
        self._go.stop()
        t, self._taller = self._taller, None
        if t is not None:
            t.cerrar()

    def _arrancar(self):
        de = self._de
        if de is None or not de.isVisible():
            return
        d = min(1.5, self.devicePixelRatioF())
        t = self._taller = go_vivo_ui.Taller(de.a.animacion, None, (int(480 * d), int(270 * d)), tope=(480, 270), adaptar=False, arranque=0.0)
        t.cuadro.connect(lambda: self._llego(t, de))
        t.fallo.connect(lambda motivo: self._fallo(t, de, motivo))
        t.marcha(30)
        self._t0, self._pasos = time.perf_counter(), 0
        self._go.start()

    def _llego(self, taller, tarjeta):
        if taller is self._taller and tarjeta is self._de and ui.vivo(tarjeta):
            tarjeta.poner_viva(taller.imagen)

    def _fallo(self, taller, tarjeta, motivo):
        if taller is self._taller:
            go_vivo_ui._romper(taller.clave, motivo, todas=taller.sin_grafica)
            self._parar()
            tarjeta.poner_viva(None)
            self.update()

    def _go_de_mentira(self):
        """Un GO de 9 s en bucle: quieto, clic, los seis pasos y el final."""
        t = self._taller
        if t is None or t.imagen is None:                   # (aún compilando: el cuento empieza con el primer cuadro)
            self._t0 = time.perf_counter()
            return
        s = time.perf_counter() - self._t0
        from go_vivo.motor import PASOS
        if self._pasos == 0 and s > 1.2:
            t.pedir('empezar')
            self._pasos = 1
        elif 1 <= self._pasos <= 5 and s > 1.2 + 0.77 * self._pasos:
            t.pedir('paso', PASOS[self._pasos])
            self._pasos += 1
        elif self._pasos == 6 and s > 5.6:
            t.pedir('terminar', True)
            self._pasos = 7
        elif s > VUELTA:
            t.pedir('reposo')
            self._t0, self._pasos = time.perf_counter(), 0
        if 1 <= self._pasos <= 6:
            t.pedir('avance', min(0.99, (s - 1.2) / 4.6))
