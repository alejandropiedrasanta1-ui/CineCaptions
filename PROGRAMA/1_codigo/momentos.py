# CineCaptions · By Cinema Productions
# 1_codigo/momentos.py — v6.14: los momentos grandes de cada apariencia: el cambio de página, el estallido al elegir y la celebración al terminar.
"""
momentos.py  (v6.14)
--------------------
El usuario (2026-12-24): «Sigue agregando más motion graphics, más impactantes». Lo que se ve lo dibuja la Piel (pieles/: transicion, golpe, logrado); aquí está
cuándo, encima de qué y sin estorbar. Todo va en una capa que no recibe el ratón ni el teclado, y que solo existe mientras dura.

    viajar(app, clave)     cambia de página con la transición de la piel. La capa enseña una FOTO de la página de antes; tapada la ventana (u = 0,5), cambia la página de
                           verdad y sigue con una foto de la nueva: mientras dura no se repinta nada de debajo, y nunca asoma una página a medio hacer: si tarda en
                           armarse, espera tapada. Entera, la primera vez de cada página; luego, en medio segundo. Pulsar
                           cualquier cosa a mitad la salta. Sin piel o con las animaciones quietas: el cambio de siempre
    golpe(w, punto)        el estallido, desde ese punto de `w`
    logrado(ventana)       la celebración, sobre la ventana entera
"""
import math
import sys
import time

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QImage, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import QApplication, QWidget

import movimiento as mov
import vestido

SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing
RAPIDA = 0.50                                               # (s)
_VISTAS = set()
TAPA, ABRE = 0.50, 0.55                                     # (en pieles/base.py: entre 0,45 y 0,55 la transición tapa la ventana entera)
RATO, MUCHO = 0.007, 0.45                                   # (s) lo que se trabaja debajo en cada cuadro, tapado; y, como mucho, en total
_CALIENTES = set()                                          # las páginas que ya se han dibujado alguna vez a este tamaño


def _hay(ventana):
    return vestido.PIEL is not None and not mov.quieto() and ventana is not None and ventana.isVisible() and not ventana.isMinimized()


class _Capa(QWidget):
    def __init__(self, ventana, ms=8):
        super().__init__(ventana)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setGeometry(ventana.rect())
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.timeout.connect(self._tic)
        self._ms = ms
        self._t0 = time.perf_counter()

    def _tic(self):
        self.update()

    def cerrar(self):
        self._reloj.stop()
        self.hide()
        self.deleteLater()


# ======================================================================================================================== el cambio de página
class _Transicion(_Capa):
    def __init__(self, app, clave, hacer=None, titulo=None):
        super().__init__(app)
        self.app, self.piel = app, vestido.PIEL
        self._foto = None
        self._muda = False                                  # (mientras se hace la foto de la ventana, la capa no se pinta a sí misma)
        self.cuadros = []                                   # ms de cada cuadro (lo mira quien prueba)
        self._ir(clave, hacer, titulo)

    def _ir(self, clave, hacer=None, titulo=None):
        """Empieza (o vuelve a empezar, si se pulsó otra página a mitad) hacia `clave`."""
        import qt_kit as ui
        app = self.app
        claves = [c for c, _n in app.PAGINAS]
        nombres = dict(app.PAGINAS)
        de = 'nuevo' if app._pagina_actual == 'estilos' else app._pagina_actual
        self.clave, self.hecho, self.hacer = clave, False, hacer                # (hacer: lo que se hace tapado; de fábrica, app.ir_a)
        self.sentido = 1 if (claves.index(clave) if clave in claves else 99) >= (claves.index(de) if de in claves else 0) else -1
        self.titulo = titulo or ui.tr(nombres.get(clave, ''))
        self.letra = ui.fuente(64, peso='extra')
        # entera, la primera vez que se abre cada página en la sesión; después, el mismo dibujo más rápido (el programa se usa a diario)
        self.dura = RAPIDA if clave in _VISTAS else max(RAPIDA, float(self.piel.DUR_TRANSICION))
        _VISTAS.add(clave)
        self._prisa, self._falta, self._cola, self._franja = False, False, [], 0
        self._foto = self._de_pantalla() or self._retrato()
        app._marcar_nav(clave)                              # (el menú contesta ya: la elegida se desliza debajo)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self._t0 = time.perf_counter()
        self.show()
        self.raise_()
        self._reloj.start(self._ms)
        QApplication.instance().installEventFilter(self)

    def _de_pantalla(self):
        """La ventana tal como está ya pintada, copiada (2 ms); volver a pintarla entera eran 20-30. None si no se puede: con la animación de Inicio (va aparte,
        en la tarjeta gráfica) o si esta capa ya la tapa."""
        if sys.platform != 'win32':                         # (en Mac el lienzo de la ventana solo se puede leer mientras se pinta)
            return None
        try:
            if self.isVisible() or any(x.isVisible() for x in self.app.findChildren(QWidget) if x.inherits('QOpenGLWidget')):
                return None
            im = self.app.backingStore().paintDevice()
            d = self.app.devicePixelRatioF()
            if not isinstance(im, QImage) or (im.width(), im.height()) != (round(self.app.width() * d), round(self.app.height() * d)):
                return None
            pm = QPixmap.fromImage(im.copy())
            pm.setDevicePixelRatio(d)
            return pm
        except (AttributeError, RuntimeError, TypeError):
            return None

    def _retrato(self, franja=0, de=1):
        """La ventana pintada en una imagen, sin esta capa: entera o, para no parar la animación, una franja en cada cuadro."""
        w, h, d = self.app.width(), self.app.height(), self.app.devicePixelRatioF()
        if franja == 0:
            self._nueva = QPixmap(round(w * d), round(h * d))
            self._nueva.setDevicePixelRatio(d)
            self._nueva.fill(Qt.GlobalColor.black)
        y0, y1 = h * franja // de, h * (franja + 1) // de
        self._muda = True
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        try:
            self.app.render(self._nueva, QPoint(0, y0), QRegion(0, y0, w, y1 - y0))
            return self._nueva
        finally:
            self._muda = False
            self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

    def u(self):
        if self._falta:                                     # (tapada mientras se arma lo de debajo: sigue moviéndose, cada vez menos, sin llegar a abrirse)
            return TAPA + (ABRE - TAPA) * 0.96 * (1.0 - math.exp((self._t_tapa - time.perf_counter()) / 0.09))
        return (time.perf_counter() - self._t0) / self.dura

    def _tic(self):
        if not self.hecho and (self._prisa or self.u() >= TAPA):
            self._cambiar()
        elif self._falta and not self._prisa:
            self._un_rato()
        if self._prisa or not self._falta and self.u() >= 1.0:
            QApplication.instance().removeEventFilter(self)
            self.app._transicion = None
            self.cerrar()
            import qt_kit as ui
            ui.despues(4000, lambda: _apuntar(self.app), self.app)
            return
        self.update()

    def _cambiar(self):
        """Todo tapado: aquí debajo se cambia la página y se deja asentada. Dibujarla y retratarla va después, a ratos (`_un_rato`), entre cuadro y cuadro."""
        self.hecho = self._falta = True
        self._t_tapa = time.perf_counter()
        self.repaint()                                      # (el cuadro tapado, en pantalla antes de ponerse a armar la página)
        try:
            (self.hacer or (lambda: self.app.ir_a(self.clave, animar=False)))()
            fondo = getattr(self.app, 'fondo', None)
            if hasattr(fondo, 'asentar'):
                fondo.asentar()
            self.app.isla.asentar()
        finally:
            self.raise_()
        esta = self.clave, self.width(), self.height(), self.devicePixelRatioF()
        if esta not in _CALIENTES:
            _CALIENTES.add(esta)
            self._cola = self._por_dibujar()

    def _por_dibujar(self):
        """Lo que se ve en la página nueva, de uno en uno. Pintar cada cosa en una imagen diminuta no cuesta nada, pero deja hechas sus piezas: dibujadas todas
        de golpe en el retrato, la primera vez se paraba 40-110 ms."""
        im = QImage(8, 8, QImage.Format.Format_ARGB32_Premultiplied)
        im.setDevicePixelRatio(self.devicePixelRatioF())

        def widget(w):
            w.render(im, QPoint(), QRegion(), QWidget.RenderFlag(0))

        def pieza(z):
            p = QPainter(im)
            p.setRenderHints(SUAVE)
            z.pintar(p)
            p.end()
        cola = []
        for w in self.app.findChildren(QWidget):
            if w is self or not w.isVisible() or w.width() < 5 or w is getattr(self.app, 'fondo', None) or w.inherits('QOpenGLWidget'):
                continue
            if hasattr(w, 'en_orden') and hasattr(w, 'piezas'):                                      # (escena_lienzo.Escena: pieza a pieza)
                cola += [(w, pieza, z) for z in w.en_orden() if z.visible]
            else:
                cola.append((w, widget, w))
        return cola[::-1]

    def _un_rato(self):
        t = time.perf_counter()
        while self._cola and time.perf_counter() - t < RATO and t - self._t_tapa < MUCHO:
            w, hacer, que = self._cola.pop()
            try:
                if _vivo(w) and w.isVisible():
                    hacer(que)
            except RuntimeError:                            # (se fue mientras tanto)
                pass
        if self._cola and t - self._t_tapa < MUCHO:
            return
        self._cola = []
        if time.perf_counter() - t > RATO * 0.5:            # (el retrato, en un cuadro para él solo)
            return
        franjas = 2 if self.width() * self.height() * self.devicePixelRatioF() ** 2 < 1.6e6 else 3
        foto = self._retrato(self._franja, franjas)
        self._franja += 1
        if self._franja < franjas:
            return
        self._foto, u = foto, self.u()
        self._falta = False
        self._t0 = time.perf_counter() - u * self.dura

    def eventFilter(self, o, ev):
        """Otra pulsación a mitad (o una tecla): se salta al final; lo que se pulsó llega igual a la página, que ya está debajo."""
        if ev.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress) and isinstance(o, QWidget) and o.window() is self.app:
            self._prisa = True
            if self.hecho:
                self._tic()
        return False

    def paintEvent(self, _e):
        if self._muda:
            return
        a = time.perf_counter()
        p = QPainter(self)
        if self._foto is not None:
            p.drawPixmap(0, 0, self._foto)
        p.setRenderHints(SUAVE)
        self.piel.transicion(p, QRectF(self.rect()), max(0.0, min(1.0, self.u() if self.hecho else min(self.u(), TAPA))), self.sentido, self.titulo, self.letra)
        p.end()
        self.cuadros.append((time.perf_counter() - a) * 1000.0)


def _apuntar(app):
    """Las piezas que hubo que dibujar en este cambio, apuntadas para tenerlas hechas la próxima vez (pieles/recuerdo.py)."""
    if vestido.PIEL is None or getattr(app, '_transicion', None) is not None:
        return
    import qt_kit as ui
    from pieles import recuerdo
    ui.lanzar_hilo(recuerdo.guardar, (vestido.AP.clave, app.devicePixelRatioF()), 'piezas-vistas')


_PINTAN, _PARA = [], []                                     # los hilos que pintan por adelantado · con algo dentro, el programa se está cerrando


def _pintar_aparte(tarea, nombre):
    import threading
    _PINTAN[:] = [h for h in _PINTAN if h.is_alive()]
    h = threading.Thread(target=tarea, name=nombre, daemon=True)
    _PINTAN.append(h)
    h.start()


def parar_hilos(espera_s=2.0):
    """Al cerrar, antes de que Qt se desmonte: pintar en otro hilo mientras tanto era un fallo de memoria (cerrar en los primeros segundos, 1 de cada 5 veces)."""
    _PARA.append(True)
    fin = time.monotonic() + espera_s
    for h in list(_PINTAN):
        h.join(max(0.0, fin - time.monotonic()))


def calentar(app):
    """Un rato después de abrir y en otro hilo (el suyo: el taller de los fondos tiene que estar libre para el cambio de página): la primera transición a cada página dibuja letras y piezas que luego quedan guardadas en la piel;
    así ese gasto no cae en mitad de la primera que se ve."""
    if not _hay(app):
        return
    import qt_kit as ui
    letra, w, h, d = ui.fuente(64, peso='extra'), app.width(), app.height(), app.devicePixelRatioF()
    titulos = [ui.tr(n) for _c, n in app.PAGINAS] + [ui.tr('Ajustes')]
    piel, clave = vestido.PIEL, vestido.AP.clave

    def tarea():
        from pieles import recuerdo
        recuerdo.revivir(clave, d)                          # las piezas de las páginas, que la última vez hubo que dibujar en pleno cambio
        for titulo in titulos:
            for k in range(20):
                if _PARA:
                    return
                im = QImage(int(w * d), int(h * d), QImage.Format.Format_RGB32)
                im.setDevicePixelRatio(d)
                p = QPainter(im)
                p.setRenderHints(SUAVE)
                try:
                    piel.transicion(p, QRectF(0, 0, w, h), (k + 0.5) / 20.0, 1, titulo, letra)
                except Exception:
                    return
                finally:
                    p.end()
                time.sleep(0.03)                            # (que la ventana no lo note)
        for k in range(12):                                 # y la celebración, que llega sin avisar
            if _PARA:
                return
            im = QImage(int(w * d), int(h * d), QImage.Format.Format_ARGB32_Premultiplied)
            im.setDevicePixelRatio(d)
            im.fill(0)
            p = QPainter(im)
            p.setRenderHints(SUAVE)
            try:
                piel.logrado(p, QRectF(0, 0, w, h), k / 12.0)
            except Exception:
                return
            finally:
                p.end()
            time.sleep(0.03)
    _pintar_aparte(tarea, 'calentar-transicion')


_HECHAS = {}


def preparar(app, clave):
    """El ratón acaba de entrar en un icono del menú: el título de esa página y el primer cuadro, hechos ya (en otro hilo) por si pulsa."""
    if not _hay(app) or time.monotonic() - _HECHAS.get(clave, -99.0) < 60.0:
        return
    _HECHAS[clave] = time.monotonic()
    import qt_kit as ui
    titulo = ui.tr(dict(app.PAGINAS).get(clave, 'Ajustes'))
    letra, r, piel = ui.fuente(64, peso='extra'), QRectF(app.rect()), vestido.PIEL

    def tarea():
        for u in (0.0, 0.30, 0.45, 0.55, 0.75):                 # (las piezas se guardan enteras aunque el papel sea de 1 px)
            if _PARA:
                return
            im = QImage(1, 1, QImage.Format.Format_ARGB32_Premultiplied)
            p = QPainter(im)
            p.setRenderHints(SUAVE)
            try:
                piel.transicion(p, r, u, 1, titulo, letra)
            except Exception:
                return
            finally:
                p.end()
    _pintar_aparte(tarea, 'preparar-transicion')


def viajar(app, clave, hacer=None, titulo=None):
    """El usuario pide otra página (menú de arriba, «Ir a Inicio»…). Con `hacer`, lo que hay que hacer en vez de app.ir_a (Ajustes)."""
    actual = 'nuevo' if app._pagina_actual == 'estilos' else app._pagina_actual
    if hacer is None:
        ajustes = getattr(app, '_ventana_ajustes', None)
        if _hay(app) and ajustes is not None and _vivo(ajustes) and getattr(ajustes, '_pagina', None) is not None and ajustes.isVisible():
            hacer = lambda: (ajustes.cerrar_ya(), clave != actual and app.ir_a(clave, animar=False), app._marcar_nav(clave))
    viva = getattr(app, '_transicion', None)
    if viva is not None:
        if clave != viva.clave:
            viva._ir(clave, hacer, titulo)
        return
    if (clave == actual and hacer is None) or not _hay(app):
        (hacer or (lambda: app.ir_a(clave)))()
        return
    if clave == 'efectos' and hacer is None:                # (Efectos solo existe con la Edición PRO: que decida ir_a)
        try:
            import edicion_pro
            if not edicion_pro.activado():
                return
        except Exception:
            return
    app._transicion = _Transicion(app, clave, hacer, titulo)


def _vivo(w):
    import qt_kit as ui
    return ui.vivo(w)


# ======================================================================================================================== el estallido y la celebración
class _Golpe(_Capa):
    def __init__(self, ventana, centro, tam, semilla):
        super().__init__(ventana, 12)
        self._tam, self._semilla, self.dura = float(tam), semilla, float(vestido.PIEL.DUR_GOLPE)
        m = int(tam * 1.25) + 20
        self.setGeometry(int(centro.x()) - m, int(centro.y()) - m, 2 * m, 2 * m)
        self.show()
        self.raise_()
        self._reloj.start(self._ms)

    def _tic(self):
        if time.perf_counter() - self._t0 >= self.dura:
            self.cerrar()
        else:
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        vestido.PIEL.golpe(p, QPointF(self.width() / 2.0, self.height() / 2.0), min(1.0, (time.perf_counter() - self._t0) / self.dura), self._tam, self._semilla)
        p.end()


def golpe(w, punto=None, tam=110, semilla=0):
    v = w.window()
    if not _hay(v) or not w.isVisible():
        return
    c = w.mapTo(v, punto.toPoint() if isinstance(punto, QPointF) else punto if isinstance(punto, QPoint) else w.rect().center())
    _Golpe(v, c, tam, semilla)


class _Logrado(_Capa):
    def __init__(self, ventana):
        super().__init__(ventana, 16 if ventana.devicePixelRatioF() < 1.9 else 33)        # (a escala 2 son cuatro veces más píxeles)
        self.dura = float(vestido.PIEL.DUR_LOGRADO)
        self.show()
        self.raise_()
        self._reloj.start(self._ms)

    def _tic(self):
        if time.perf_counter() - self._t0 >= self.dura:
            self.cerrar()
        else:
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        vestido.PIEL.logrado(p, QRectF(self.rect()), min(1.0, (time.perf_counter() - self._t0) / self.dura))
        p.end()


def logrado(ventana):
    if _hay(ventana):
        _Logrado(ventana)
        return True
    return False


# ======================================================================================================================== cambiar de apariencia
class _Come(_Capa):
    """La apariencia nueva se come a la de ahora: la primera mitad de SU transición, con su nombre, y se queda tapando hasta que el programa se reinicia."""

    def __init__(self, app, piel, titulo, luego):
        super().__init__(app)
        import qt_kit as ui
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.piel, self.titulo, self.luego, self.letra = piel, titulo, luego, ui.fuente(64, peso='extra')
        self._foto, self._hecho = app.grab(), False
        self.dura = max(0.7, float(piel.DUR_TRANSICION))
        self.show()
        self.raise_()
        self._t0 = time.perf_counter()
        self._reloj.start(self._ms)

    def _tic(self):
        t = (time.perf_counter() - self._t0) / self.dura
        if t >= TAPA and not self._hecho:
            self._hecho = True
            self.repaint()
            self.luego()
        if t * self.dura > 9.0:                               # (no se reinició: no se queda tapado para siempre)
            self.cerrar()
            return
        if t < TAPA + 0.05:
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.drawPixmap(0, 0, self._foto)
        p.setRenderHints(SUAVE)
        self.piel.transicion(p, QRectF(self.rect()), min(TAPA, (time.perf_counter() - self._t0) / self.dura), 1, self.titulo, self.letra)
        p.end()


def comer(app, clave, luego):
    """Al reiniciar para estrenar la apariencia `clave`. `luego`: lo que reinicia."""
    try:
        import apariencias
        import pieles
        import qt_kit as ui
        piel = pieles.piel(clave)
        if piel is None or mov.quieto() or not app.isVisible() or app.isMinimized():
            return luego()
        _Come(app, piel, ui.tr(apariencias.TODAS[clave].nombre), luego)
    except Exception:
        luego()


class _Estreno(_Capa):
    """Al otro lado del reinicio: la ventana aparece ya tapada y la segunda mitad la descubre."""

    def __init__(self, app, titulo):
        super().__init__(app)
        import qt_kit as ui
        self.piel, self.titulo, self.letra = vestido.PIEL, titulo, ui.fuente(64, peso='extra')
        self.dura, self._visible_en, self._foto = max(0.8, float(self.piel.DUR_TRANSICION)), None, None
        self._t0 = None
        app.installEventFilter(self)
        self.show()
        self.raise_()
        self._reloj.start(self._ms)

    def eventFilter(self, o, ev):
        if ev.type() == QEvent.Type.Resize:
            self.setGeometry(o.rect())
        return False

    def _tic(self):
        app = self.parentWidget()
        if not app.isVisible():
            return
        ahora = time.perf_counter()
        if self._visible_en is None:
            self._visible_en = ahora
        if self._t0 is None and ahora - self._visible_en > 0.9:             # (la página de debajo, ya armada y quieta)
            self._t0 = ahora
        if self._t0 is not None and ahora - self._t0 > self.dura * (1.0 - TAPA):
            app.removeEventFilter(self)
            self.cerrar()
            return
        self.raise_()
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        u = TAPA if self._t0 is None else TAPA + (time.perf_counter() - self._t0) / self.dura
        self.piel.transicion(p, QRectF(self.rect()), max(0.0, min(1.0, u)), 1, self.titulo, self.letra)
        p.end()


def estreno(app):
    """Justo después de reiniciar (--reinicio): antes de enseñar la ventana."""
    if vestido.PIEL is not None and not mov.quieto():
        import qt_kit as ui
        _Estreno(app, ui.tr(vestido.AP.nombre))
