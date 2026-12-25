# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo_ui.py — v6.14: las animaciones grandes del GO dentro de la ventana: el proceso que las dibuja, el widget que las enseña y lo que las alimenta.
"""
go_vivo_ui.py  (v6.14)
----------------------
Las diez animaciones de go_vivo llenan Inicio en lugar de la escena y del botón del astrolabio cuando la apariencia elegida (apariencias.py, Ajustes ›
Apariencia) trae una. Aquí no se dibuja ninguna: eso es de go_vivo/motor.py, en un proceso aparte (go_vivo_proceso.py). Esto es el anfitrión:

    Taller(clave)                 una animación en marcha: la ventana le manda órdenes (`pedir`) y el ritmo (`marcha`; 0 = parado del todo) y encuentra en
                                  `imagen` la última, ya a su tamaño. Vigila al proceso: si se cae, lo relanza una vez
    VistaViva(clave, fondo)       el widget que tapa Inicio de borde a borde y copia esa imagen. PanelGo (un_clic_ui) le cuenta lo que hace GO
    ZonaGo(padre, vista)          lo que se pulsa: `modulo.zona_go(W, H)` o un círculo en el centro
    guardada() · elegida()        la apariencia guardada en `go_estilo` · la animación que le toca (None = la escena de siempre)
    sacar_foto(ruta)              un fotograma vertical del video del usuario (en un hilo) · foto_del_timeline(desde)   el del clip de Resolve
    palabras_de(bloques)          2-4 palabras suyas

Si el equipo no puede (sin OpenGL 3.3, un shader que no compila, cualquier error, menos de 20 cuadros por segundo con la calidad ya al mínimo o el proceso caído dos
veces) se anota en el Registro, Inicio pasa a la versión ligera de esa apariencia (go_ligero.py) y no se vuelve a intentar hasta reiniciar (`_ROTAS`).
"""
import sys
import time
from multiprocessing.shared_memory import SharedMemory

from PySide6.QtCore import QCoreApplication, QObject, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QImage, QImageReader, QPainter, QPainterPath, QPixmap, QRegion, QTransform
from PySide6.QtWidgets import QAbstractButton, QWidget

import apariencias
import go_vivo
import go_vivo_proceso as P
import movimiento as mov
import qt_kit as ui
from go_vivo_proceso import ANCHO_MAX, ANCHO_MIN, encajar
from i18n import tr

TOPE = (1600, 900)                                         # la imagen de la tarjeta gráfica, en px
CALLADO_S = 4.0                                            # sin dar un cuadro: se relanza
# sin señales al arrancar: la versión ligera, y se recuerda. En Windows se sabe si está calculando (compilar en una gráfica modesta tarda) y entonces el tiempo
# corre cinco veces más despacio; en el Mac no: ahí son 8 s para el primer saludo y 20 para el primer cuadro
MUDO_S, ARRANCAR_S = 8.0, 8.0 if P.WIN else 20.0
_ROTAS = {}                                                 # clave (o '*': todas) → por qué; hasta reiniciar
_HASTA, _VECES = {}, {}                                     # v6.15: las que solo tropezaron: hasta cuándo descansan · cuántas veces van (a la cuarta, hasta reiniciar)
_PUEDE = []                                                 # (ya dibujó en este equipo: si un día falla, es un tropiezo)
DESCANSO_S, OTRA_VEZ_S = 25.0, (0.5, 2.0)                   # lo que se queda la ligera · lo que espera cada nuevo intento
_MIRADO = []
_AL_SALIR = []
_VIVOS = set()                                              # los talleres en marcha


# ------------------------------------------------------------------------------------------------------- cuál toca
def guardada():
    """La clave de apariencia guardada en Ajustes (apariencias.actual() es la del arranque: el GO cambia al momento, el resto al reiniciar)."""
    try:
        import ajustes_ui
        clave = str(ajustes_ui.leer_prefs().get('go_estilo') or '')
    except Exception:
        clave = ''
    return clave if clave in apariencias.TODAS else apariencias.DE_FABRICA


def rota(clave):
    _mirar_sin_grafica()
    if clave in _HASTA and time.perf_counter() > _HASTA[clave]:
        _HASTA.pop(clave)
        _ROTAS.pop(clave, None)
    return _ROTAS.get('*') or _ROTAS.get(clave)


def elegida():
    """La animación grande de la apariencia guardada, si este equipo puede con ella; None = la escena de siempre."""
    clave = apariencias.TODAS[guardada()].animacion
    return clave if clave and not rota(clave) else None


def vista_fija(clave):
    """La imagen de la tarjeta de Ajustes."""
    return go_vivo.recurso(f'vistas/{clave}.jpg')


def _primer_cuadro(clave):
    """Dónde se guarda, en este equipo, el primer cuadro de verdad de esa animación."""
    from pathlib import Path

    from version import APP_VERSION
    return Path.home() / 'DaVinciSubtitles' / 'go_vivo' / f'{clave}_{APP_VERSION}.jpg'


def vista_grande(clave, w, h):
    """Lo que enseña Inicio mientras el motor arranca: el primer cuadro que dio aquí la última vez, si era de una ventana con la misma forma (así no se nota el paso a la
    animación, que empieza justo en ese); si no, el que viaja con el programa."""
    forma, im = w / max(1, h), QImage(str(_primer_cuadro(clave)))
    if im.isNull() or abs(im.width() / im.height() - forma) > 0.02 or im.height() < h * 0.6:
        # (en Plano y Agujero lo de los lados cambia de sitio con la forma de la ventana: hay otra de 16:10, la de una ventana recién instalada)
        im = QImage(str(go_vivo.recurso(f'vistas/grandes/{clave}_160.jpg'))) if forma < 1.69 else QImage()
        if im.isNull():
            im = QImage(str(go_vivo.recurso(f'vistas/grandes/{clave}.jpg')))
    return im if not im.isNull() else QImage(str(vista_fija(clave)))


def _guardar_primero(clave, im):
    """(en un hilo)"""
    ruta = _primer_cuadro(clave)
    ya = QImageReader(str(ruta)).size()
    if (ya.width(), ya.height()) == (im.width(), im.height()):
        return
    ruta.parent.mkdir(parents=True, exist_ok=True)
    for vieja in ruta.parent.glob(f'{clave}_*.jpg'):        # (los de otras versiones)
        vieja.unlink(missing_ok=True)
    nueva = ruta.with_suffix('.tmp')
    if im.save(str(nueva), 'JPG', 92):
        nueva.replace(ruta)


def _romper(clave, motivo, todas=False, muda=False):
    if rota(clave):
        return
    if todas and puede():                                   # v6.15: este equipo ya la dibujó: la ligera, solo un rato
        _VECES[clave] = _VECES.get(clave, 0) + 1
        _ROTAS[clave] = motivo
        if _VECES[clave] <= 3:
            _HASTA[clave] = time.perf_counter() + DESCANSO_S
            _anotar(clave, f'{motivo}. Inicio sigue un momento con su versión ligera y lo vuelve a intentar.')
            return
        todas = False
    _ROTAS['*' if todas else clave] = motivo
    _anotar(clave, f'{motivo}. Inicio sigue con su versión ligera hasta reiniciar.')
    if todas:
        _recordar_sin_grafica(muda)


def puede():
    """¿Se ha visto ya, con esta versión, la animación grande en este equipo?"""
    if not _PUEDE:
        try:
            import ajustes_ui
            from version import APP_VERSION
            return ajustes_ui.leer_prefs().get('go_con_grafica') == APP_VERSION
        except Exception:
            return False
    return True


def _recordar_que_puede():
    if _PUEDE:
        return
    ya = puede()
    _PUEDE.append(True)
    if not ya:
        try:
            import ajustes_ui
            from version import APP_VERSION
            ajustes_ui.guardar_prefs({'go_con_grafica': APP_VERSION, 'go_sin_grafica': None})
        except Exception:
            pass


def _recordar_sin_grafica(muda=False):
    """Sin OpenGL 3.3 no hay nada que probar cada vez que se abre: se recuerda dos semanas (o hasta la próxima versión) y se va derecho a la versión ligera."""
    try:
        import ajustes_ui
        from version import APP_VERSION
        ajustes_ui.guardar_prefs({'go_sin_grafica': {'version': APP_VERSION, 'cuando': int(time.time()), 'dias': 3 if muda else 14}})
    except Exception:
        pass


def _mirar_sin_grafica():
    if '*' not in _ROTAS and not _MIRADO:
        _MIRADO.append(True)
        try:
            import ajustes_ui
            if P.sin_grafica(ajustes_ui.leer_prefs()):
                _ROTAS['*'] = 'este equipo no puede con la animación grande'
        except Exception:
            pass


def _anotar(clave, que):
    try:
        import registro
        nombre = next((a.nombre for a in apariencias.TODAS.values() if a.animacion == clave), clave)
        registro.info(f'Animación del GO «{nombre}»: {que}', 'go_vivo')
    except Exception:
        pass


# ------------------------------------------------------------------------------------------------------- el que dibuja
class Taller(QObject):
    """Una animación, dibujada en un proceso hijo (go_vivo_proceso). Aquí solo se mandan órdenes y se recoge la última imagen: nada espera a nadie.
    Si el hijo se cae o deja de dar cuadros, se lanza otro UNA vez y se le cuenta por dónde iba; a la segunda, `fallo`."""
    cuadro = Signal()                                       # hay imagen nueva (la ventana hace update())
    fallo = Signal(str)
    _aviso = Signal(object, object)                         # (del hilo que lee al de la ventana)
    _numero = 0

    def __init__(self, clave, superficie=None, ventana=(1280, 720), palabras=None, tope=TOPE, adaptar=True, arranque=0.15):
        super().__init__()
        Taller._numero += 1
        self.clave, self.id = clave, Taller._numero
        self.imagen, self.estado, self.ms, self.nivel, self.cuadros = None, None, 0.0, 0, 0
        self.motivo, self.sin_grafica, self.muda = '', False, False
        self._ventana, self._tope, self._adaptar, self._fps = (max(2, int(ventana[0])), max(2, int(ventana[1]))), tuple(tope), adaptar, 0
        self._cerrado, self._listo, self._caidas, self._pendiente, self._intentos = False, False, 0, False, 0
        self._palabras, self._guion, self._foto, self._fotos = list(palabras or [tr('Listo')]), [], None, {}
        self._marco = P.Marco(self._capacidad())
        self._mudo, self._visto = 0.0, time.perf_counter()
        self._vigia = QTimer(self)
        self._vigia.setInterval(500)
        self._vigia.timeout.connect(self._vigilar)
        self._aviso.connect(self._recibir)
        _VIVOS.add(self)
        self._contratar(_libre() or P.Hijo(self._desde_el_hilo, arranque))

    def _capacidad(self):
        """Bytes de cada una de las tres imágenes: la de Inicio, para cualquier tamaño de ventana (solo ocupa de verdad lo que se usa)."""
        return 4 * (P.MAXIMO_PX if self._adaptar else self._ventana[0] * self._ventana[1])

    def _contratar(self, hijo):
        self._hijo, self._listo, self._mudo, self._visto, self._cpu = hijo, False, 0.0, time.perf_counter(), 0.0
        hijo.al_aviso = self._desde_el_hilo
        self._mandar('crear', clave=self.clave, memoria=self._marco.mem.name, capacidad=self._marco.capacidad, ventana=self._ventana, tope=self._tope, adaptar=self._adaptar,
                     palabras=self._palabras, prueba=P.PRUEBA)
        for orden, datos in self._guion:                    # (si es el segundo: por dónde iba el GO)
            self._mandar('pedir', n=orden, d=datos)
        if self._foto is not None:
            self._mandar_foto(self._foto)
        if self._fps:
            self._mandar('marcha', v=self._fps)
        self._vigia.start()

    def _mandar(self, orden, **datos):
        self._hijo.mandar(o=orden, id=self.id, **datos)

    # -- lo que llama la ventana (nunca espera)
    def pedir(self, orden, *datos):
        """empezar · paso(clave) · avance(f) · terminar(ok) · reposo · encima(0/1) · raton((x, y)) · foto(QImage) · palabras(lista). Desde cualquier hilo."""
        if self._cerrado:
            return
        if orden == 'foto':
            self._foto = datos[0]
            self._mandar_foto(datos[0])
            return
        if orden == 'palabras':
            self._palabras = list(datos[0]) or self._palabras
        elif orden == 'reposo':
            self._guion = []
        elif orden == 'avance':
            hasta = max([x[1][0] for x in self._guion if x[0] == 'avance'] + [datos[0]])
            self._guion = [x for x in self._guion if x[0] != 'avance'] + [(orden, (hasta,))]
        elif orden == 'empezar':
            self._guion, self._foto = [(orden, datos)], None        # (otro GO: la foto del video anterior no vale)
        elif orden in ('paso', 'terminar'):
            self._guion = self._guion + [(orden, datos)]
        self._mandar('pedir', n=orden, d=datos)

    def _mandar_foto(self, im):
        alfa = im.hasAlphaChannel()
        im = im.convertToFormat(QImage.Format.Format_ARGB32 if alfa else QImage.Format.Format_RGB32)
        n = im.width() * im.height() * 4
        m = SharedMemory(create=True, size=n, track=False)
        m.buf[:n] = im.constBits()[:n]
        self._fotos[m.name] = m                             # (hasta que diga que ya la tiene)
        self._mandar('foto', memoria=m.name, w=im.width(), h=im.height(), alfa=alfa)

    def medir(self, ancho, alto):
        nueva = (max(2, int(ancho)), max(2, int(alto)))
        if nueva != self._ventana and not self._cerrado:
            self._ventana = nueva
            self._mandar('medir', v=nueva)

    def marcha(self, fps):
        """Cuadros por segundo; 0 = parado del todo; 'uno' = un cuadro por orden (animaciones apagadas)."""
        if fps != self._fps and not self._cerrado:
            self._fps, self._mudo, self._visto = fps, 0.0, time.perf_counter()
            self._mandar('marcha', v=fps)

    def cerrar(self, espera=0.0):
        if self._cerrado:
            return
        self._mandar('soltar')
        self._terminar()
        if self._hijo.vivo():
            _LIBRES.append(self._hijo)
            self._hijo.al_aviso = _aviso_de_libre
            while len(_LIBRES) > 1:
                _LIBRES.pop(0).despedir()

    def _terminar(self):
        self._cerrado = True
        self._vigia.stop()
        self.imagen = None
        self._marco.soltar()
        for n in list(self._fotos):
            self._tirar_foto(n)
        _VIVOS.discard(self)

    def _tirar_foto(self, nombre):
        m = self._fotos.pop(nombre, None)
        if m is not None:
            if sys.platform != 'win32':
                m.unlink()
            m.close()

    def vivo(self):
        return not self._cerrado

    @property
    def pid_hijo(self):
        return self._hijo.pid

    # -- lo que cuenta el hijo
    def _desde_el_hilo(self, hijo, aviso):
        if aviso is not None and aviso.get('a') == 'c':
            if self._pendiente or aviso['id'] != self.id:   # (si la ventana va retrasada no se le amontonan: recogerá la última)
                return
            self._pendiente = True
        try:
            self._aviso.emit(hijo, aviso)
        except RuntimeError:                                # (la ventana ya no está)
            pass

    def _recibir(self, hijo, aviso):
        if self._cerrado or hijo is not self._hijo:
            return
        que = 'caida' if aviso is None else aviso['a']
        if que == 'c':
            self._pendiente, self._listo = False, True      # (listo de verdad: con el primer cuadro algunas acaban de preparar sus letras)
            self._recoger()
        elif que == 'listo' and aviso['id'] == self.id:
            self._marco.olvidar()
        elif que == 'foto':
            self._tirar_foto(aviso['memoria'])
        elif que == 'fallo' and aviso['id'] in (self.id, None):
            if aviso['sin_grafica'] and self._intentos < len(OTRA_VEZ_S):      # v6.15: con un proceso nuevo, que el de antes puede haberse quedado sin tarjeta
                espera, self._intentos = OTRA_VEZ_S[self._intentos], self._intentos + 1
                self._hijo.matar()
                self._relevo(espera)
                return
            self._rendirse(aviso['motivo'], aviso['sin_grafica'])
        elif que == 'caida':
            self._cayo('se cerró solo')

    def _recoger(self):
        q = self._marco.ultima()
        if q is None:
            return
        im, (_w, _h, modo, k, pct, self.nivel, us) = q
        self.imagen = im if self._adaptar else im.copy()    # (la de Inicio se pinta desde la memoria compartida; la de una tarjeta puede vivir más que su taller)
        self.estado, self.ms = {'modo': P.MODOS[modo], 'k': k, 'pct': pct}, us / 1000.0
        self.cuadros += 1
        self._mudo, self._intentos = 0.0, 0
        if self.cuadros == 1:
            _recordar_que_puede()
        self.cuadro.emit()

    def _vigilar(self):
        """Cada medio segundo: ¿sigue dando cuadros? Si esta misma vuelta llega tarde, el atascado es el equipo (o vuelve de suspenderse): no cuenta. Y si el hijo está gastando
        procesador (compilando, preparando unas letras con el equipo cargado) no está colgado: el tiempo le corre cinco veces más despacio."""
        ahora, cpu = time.perf_counter(), self._hijo.procesador()
        pasado, self._visto = ahora - self._visto, ahora
        trabajo, self._cpu = (cpu or 0.0) - self._cpu, cpu or 0.0
        if self._fps == 0 or (self._listo and self._fps == 'uno'):
            self._mudo = 0.0
        elif pasado < 1.0:
            self._mudo += pasado * (0.2 if trabajo > 0.1 * pasado else 1.0)
        if self._mudo > (CALLADO_S if self._listo else ARRANCAR_S if self._hijo.pid else MUDO_S):
            self._cayo(f'lleva {self._mudo:.0f} s sin dibujar' if self._listo else 'no termina de arrancar')

    def _cayo(self, que):
        self._hijo.matar()
        if not self._listo and self.cuadros == 0 and que == 'no termina de arrancar':
            # (ni un cuadro: otro intento sería lo mismo. Se recuerda como «sin gráfica»: en la próxima vez, la ligera desde el primer momento)
            self.muda = True
            self._rendirse('la animación grande no dio señales al arrancar', sin_grafica=True)
            return
        self._caidas += 1
        if self._caidas > 1:
            self._rendirse(f'el proceso que la dibuja {que} dos veces')
            return
        _anotar(self.clave, f'el proceso que la dibuja {que}; se lanza otro')
        self._relevo()

    def _relevo(self, demora=0.0):
        viejo, self._marco, self._pendiente = self._marco, P.Marco(self._capacidad()), False
        self.imagen = self.imagen.copy() if self.imagen is not None else None
        viejo.soltar()
        self._contratar(P.Hijo(self._desde_el_hilo, demora))

    def _rendirse(self, motivo, sin_grafica=False):
        self.motivo, self.sin_grafica = motivo, bool(sin_grafica)
        self._mandar('adios')
        ultima = self.imagen.copy() if self.imagen is not None else None
        self._terminar()
        self.imagen = ultima                                # (la versión ligera entra fundiendo sobre ella)
        self.fallo.emit(motivo)


_LIBRES = []                                                # un proceso ya caliente, por si se pide otra animación (se despide solo si no)


def _libre():
    h = P.prelanzado()                                      # (el del arranque: ya trae compilada la animación elegida)
    if h is not None:
        return h
    while _LIBRES:
        h = _LIBRES.pop()
        if h.vivo():
            return h
    return None


def _aviso_de_libre(hijo, aviso):
    if aviso is None and hijo in _LIBRES:
        _LIBRES.remove(hijo)


def cerrar_todo(espera=0.15):
    """Al salir del programa. No espera a que acabe el cuadro que esté dibujando: si no se ha ido enseguida, se corta."""
    hijos = [t._hijo for t in list(_VIVOS)] + list(_LIBRES)
    for t in list(_VIVOS):
        t._terminar()
    _LIBRES.clear()
    for h in hijos:
        h.despedir()
    fin = time.perf_counter() + espera
    for h in hijos:
        if not h.esperar(max(0.0, fin - time.perf_counter())):
            h.matar()


# ------------------------------------------------------------------------------------------------------- en Inicio
def tapada(vista):
    """¿No se ve? Otra página, minimizada o con Ajustes u otro diálogo encima."""
    v = vista.window()
    if not vista.isVisible() or v.isMinimized():
        return True
    try:
        import ajustes_ui
        return any(ui.vivo(c) and c.isVisible() and c.window() is v and not getattr(c, '_cerrando', False) for c in list(ajustes_ui.CapaModal.abiertas))
    except Exception:
        return False


class VistaViva(QWidget):
    """La animación, de borde a borde, detrás de Inicio. Se para sola si no se ve: otra página, minimizada o tapada por Ajustes."""
    rendida = Signal(str)                                   # (motivo) este equipo no puede: PanelGo vuelve a la escena de siempre
    en_final = Signal()                                     # la animación ya enseña su final (los botones de después entran entonces)

    def __init__(self, clave, padre):
        super().__init__(padre)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.clave = clave
        self.hace = 'reposo'                                # lo que hace GO: reposo · trabaja · final · error
        self.paso_go = ''
        self._final_dicho = False
        self._con_foto, self._desde = False, 0.0
        self._fija = None
        self._t_a = 0.0                                     # la primera imagen entra sobre la fija
        self._raton = None
        self.taller = Taller(clave, ventana=self._px())
        self.taller.cuadro.connect(self._llego)
        self.taller.fallo.connect(self._fallo)
        self._mira = QTimer(self)
        self._mira.setInterval(300)
        self._mira.timeout.connect(self._politica)

    # -- lo que cuenta PanelGo
    def empezar(self):
        self.hace, self.paso_go, self._final_dicho = 'trabaja', '', False
        self._con_foto, self._desde = False, time.time()
        self.taller.pedir('empezar')
        self._politica()

    def paso(self, clave):
        self.paso_go = clave
        self.taller.pedir('paso', clave)
        if clave == 'voz' and not self._con_foto:           # GO desde el timeline de Resolve: ya se sabe de qué clip es
            desde = self._desde
            ui.correr_en_hilo(self, lambda: foto_del_timeline(desde, self.foto), lambda im, _e: self.foto(im) if ui.vivo(self) and self._desde == desde else None)
        self._politica()

    def avance(self, f):
        self.taller.pedir('avance', f)

    def terminar(self, ok):
        self.hace = 'final' if ok else 'error'
        self.taller.pedir('terminar', bool(ok))
        self._politica()

    def reposo(self):
        if self.hace != 'reposo':
            self.hace, self.paso_go = 'reposo', ''
            self.taller.pedir('reposo')
            self._politica()

    def foto(self, im):
        if im is not None and not im.isNull():
            self._con_foto = True
            self.taller.pedir('foto', im)

    def palabras(self, lista):
        if lista:
            self.taller.pedir('palabras', lista)

    def encima(self, si):
        self.taller.pedir('encima', 1.0 if si else 0.0)

    def camino(self, w, h):
        return camino_go(self.clave, w, h)

    # -- el ritmo
    def _politica(self):
        px = self.width() * self.height() * self.devicePixelRatioF() ** 2
        if tapada(self):
            fps = 0
        elif mov.quieto():
            fps = 'uno'
        elif self.hace == 'trabaja' and self.paso_go in ('voz', 'ia', 'resolve'):       # la voz, la IA o Resolve necesitan la tarjeta
            fps = 18
        elif not self.window().isActiveWindow():
            fps = 20
        elif self.hace != 'trabaja' and self.taller.nivel == 0 and 0 < self.taller.ms < 7.0 and px < 2.3e6:
            fps = 60
        else:
            fps = 30
        self.taller.marcha(fps)

    def _px(self):
        d = self.devicePixelRatioF()
        return int(round(self.width() * d)), int(round(self.height() * d))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.taller.medir(*self._px())

    def showEvent(self, e):
        super().showEvent(e)
        self.taller.medir(*self._px())
        self._mira.start()
        self._politica()

    def hideEvent(self, e):
        self._mira.stop()
        self.taller.marcha(0)
        super().hideEvent(e)

    # -- las imágenes
    def _llego(self):
        if self._t_a == 0.0:
            self._t_a = time.perf_counter()
            if self.hace == 'reposo' and self.taller.cuadros == 1 and self.taller.nivel == 0:
                im, clave = self.taller.imagen.copy(), self.clave               # (para la próxima vez que se abra)
                ui.correr_en_hilo(self, lambda: _guardar_primero(clave, im), lambda *_a: None, baja=True)
        e = self.taller.estado or {}
        if e.get('modo') == 'final' and self.hace == 'final' and not self._final_dicho:
            self._final_dicho = True
            self.en_final.emit()
        # el ratón, en las medidas de la animación (0,0 en el centro, hacia arriba es más)
        q = self.mapFromGlobal(QCursor.pos())
        w, h = max(1, self.width()), max(1, self.height())
        r = (max(-1.2, min(1.2, round((q.x() - w / 2) / h, 3))), max(-0.6, min(0.6, round((h / 2 - q.y()) / h, 3))))
        if r != self._raton:
            self._raton = r
            self.taller.pedir('raton', r)
        self.update()

    def _fallo(self, motivo):
        _romper(self.clave, motivo, todas=self.taller.sin_grafica, muda=self.taller.muda)
        self.rendida.emit(motivo)

    def paintEvent(self, _e):
        p = QPainter(self)
        im = self.taller.imagen
        a = 0.0 if im is None or not self._t_a else mov.sale((time.perf_counter() - self._t_a) / 0.35)
        if a < 1.0:
            p.drawPixmap(0, 0, self._la_fija())
            p.setOpacity(a)
        else:
            self._fija = None
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        if im is not None and a > 0.0:
            p.drawImage(self.rect(), im)
        p.end()

    def _la_fija(self):
        d = self.devicePixelRatioF()
        px = (max(1, int(round(self.width() * d))), max(1, int(round(self.height() * d))))
        if self._fija is None or (self._fija.width(), self._fija.height()) != px:
            lienzo = QImage(px[0], px[1], QImage.Format.Format_RGB32)
            lienzo.fill(ui.QColorReal('#05080E'))
            im = vista_grande(self.clave, *px)
            if not im.isNull():
                encajar(im, lienzo)
            self._fija = QPixmap.fromImage(lienzo)
            self._fija.setDevicePixelRatio(d)
        return self._fija

    def cerrar(self):
        self._mira.stop()
        self.taller.cerrar()
        self.hide()
        self.deleteLater()


def montar(app):
    """Pone en Inicio la animación de la apariencia guardada; su versión ligera (go_ligero) si este equipo no puede con ella, o la escena de siempre si la apariencia no trae
    ninguna. Se puede llamar cuando sea."""
    if not _AL_SALIR:
        _AL_SALIR.append(True)
        QCoreApplication.instance().aboutToQuit.connect(cerrar_todo)
    panel, clave = app.go_panel, apariencias.TODAS[guardada()].animacion or None
    en_inicio = getattr(app, '_pagina_actual', 'inicio') in (None, 'inicio')
    hay, ligera = panel.viva, bool(clave and rota(clave))
    if clave != (hay.clave if hay is not None else None) or (hay is not None and ligera != (type(hay).__name__ == 'VistaLigera')):
        vista = None
        if clave and not ligera:
            try:
                vista = VistaViva(clave, app.fondo)
                vista.rendida.connect(lambda _m: montar(app))
            except Exception as ex:
                _romper(clave, f'{type(ex).__name__}: {ex}')
                vista, ligera = None, True
        if ligera:
            try:
                import go_ligero
                vista = go_ligero.VistaLigera(clave, app.fondo, go_ligero.imagen_de(hay) if hay is not None and hay.isVisible() else None)
            except Exception as ex:
                _anotar(clave, f'tampoco su versión ligera ({type(ex).__name__}: {ex})')
                vista = None
        if vista is not None:
            vista.setGeometry(app.fondo.rect())
            vista.lower()
        panel.poner_viva(vista, app._paginas.get('inicio'))
        if ligera and vista is not None and hay is not None and hay.clave == clave and hay.hace == 'trabaja':
            vista.heredar(hay.taller._guion, hay.taller._palabras, hay.taller._foto)
    if ligera and clave in _HASTA:                          # (v6.15: solo tropezó: se vuelve a intentar)
        QTimer.singleShot(int(1000 * max(0.5, _HASTA[clave] - time.perf_counter() + 0.3)), lambda: _volver(app))
    app.escena_go.setVisible(en_inicio and panel.viva is None)
    if panel.viva is not None:
        panel.viva.setVisible(en_inicio)
        if panel._zona is not None:
            panel._zona.raise_()


def _volver(app):
    """De la ligera a la grande cuando ya descansó; a mitad de un GO no se cambia."""
    if not ui.vivo(app):
        return
    if getattr(app.go_panel.viva, 'hace', 'reposo') == 'trabaja':
        QTimer.singleShot(4000, lambda: _volver(app))
        return
    montar(app)


def camino_go(clave, w, h):
    """Dónde se pulsa el GO, en px de un hueco w × h: lo que diga el módulo (rectángulo, QPainterPath, (x, y, radio) o (x, y, ancho, alto), en su lienzo de 1080)
    o un círculo de radio 230 en el centro."""
    W = max(ANCHO_MIN, min(ANCHO_MAX, 1080.0 * w / max(1, h)))
    k = max(w / W, h / 1080.0)
    zona, camino = None, QPainterPath()
    try:
        f = getattr(go_vivo.modulo(clave), 'zona_go', None)
        zona = f(W, 1080.0) if f is not None else None
    except Exception:
        zona = None
    if isinstance(zona, QPainterPath):
        camino = zona
    elif isinstance(zona, (QRectF, QRect)):
        camino.addRoundedRect(QRectF(zona), 40, 40)
    elif isinstance(zona, (tuple, list)) and len(zona) == 4:
        camino.addRoundedRect(QRectF(*[float(x) for x in zona]), 40, 40)
    elif isinstance(zona, (tuple, list)) and len(zona) == 3:
        camino.addEllipse(QPointF(float(zona[0]), float(zona[1])), float(zona[2]), float(zona[2]))
    else:
        camino.addEllipse(QPointF(W / 2, 540.0), 230.0, 230.0)
    return QTransform().translate(w / 2.0, h / 2.0).scale(k, k).translate(-W / 2.0, -540.0).map(camino)


class ZonaGo(QAbstractButton):
    """Lo que se pulsa: transparente, recortado a la forma del GO de la animación. Ocupa solo su cuadro: no tapa nada más."""

    def __init__(self, padre, vista):
        super().__init__(padre)
        self.vista = vista
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName('GO')

    def ajustar(self):
        v, padre = self.vista, self.parentWidget()
        camino = v.camino(v.width(), v.height())
        q = camino.boundingRect().toAlignedRect().intersected(v.rect())
        self.setGeometry(QRect(padre.mapFromGlobal(v.mapToGlobal(q.topLeft())), q.size()))
        self.setMask(QRegion(QTransform().translate(-q.x(), -q.y()).map(camino).toFillPolygon().toPolygon()))

    def enterEvent(self, e):
        self.vista.encima(self.isEnabled())
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.vista.encima(False)
        super().leaveEvent(e)

    def paintEvent(self, _e):
        pass


# ------------------------------------------------------------------------------------------------------- lo del usuario
def _caras(img):
    """Las caras de una imagen RGB con el detector que ya trae el programa; [] si no está o algo falla (aquí no se avisa de nada: es un adorno)."""
    try:
        import edicion_pro_persona as P
        ruta = P.ruta_modelo_detector(P.MODELO_CARAS)
        if ruta is None:
            return []
        import motor_compat
        import numpy as np
        paso = max(1, max(img.shape[:2]) // 640)
        return list(motor_compat.caras(np.ascontiguousarray(img[::paso, ::paso]), ruta, umbral=P.UMBRAL_CARA) or [])
    except Exception:
        return []


def sacar_foto(ruta, al_tener=None):
    """(en un hilo) Un fotograma vertical 576 × 1024 del video. Primero el del 20 % (llega enseguida: `al_tener`); si en ese o en otros tres momentos hay una
    cara, el de la cara más grande, centrado en ella. None si no es un video o no se puede leer."""
    import av
    import numpy as np
    mejor, base = None, None
    with av.open(str(ruta)) as c:
        v = next((s for s in c.streams.video if s.codec_context.name not in ('mjpeg', 'png')), None)          # (la carátula de un audio no cuenta)
        if v is None:
            return None
        v.thread_type = 'AUTO'
        dura = float(c.duration or 0) / 1e6
        for parte in (0.20, 0.08, 0.40, 0.60):
            try:
                if dura > 0.5:
                    c.seek(int(dura * parte * 1e6))
                f = next(c.decode(v))
            except Exception:
                continue
            k = min(1.0, 1280.0 / max(f.width, f.height))
            img = f.to_ndarray(format='rgb24', width=max(2, int(f.width * k) & ~1), height=max(2, int(f.height * k) & ~1))
            giro = int(getattr(f, 'rotation', 0) or 0) % 360
            if giro in (90, 180, 270):
                img = np.ascontiguousarray(np.rot90(img, giro // 90))
            if base is None:
                base = _recortar(img, None)
                if al_tener is not None:
                    al_tener(base)
            caras = _caras(img)
            if caras:
                cara = max(caras, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
                tam = (cara[2] - cara[0]) * (cara[3] - cara[1])
                if mejor is None or tam > mejor[0]:
                    mejor = (tam, _recortar(img, cara))
                if tam > 0.03:
                    break
            if dura <= 0.5:
                break
    return mejor[1] if mejor else base


def foto_del_timeline(desde, al_tener=None):
    """(en un hilo) GO desde el timeline de Resolve: el fotograma del clip más largo de la pista 1. No se le pide nada: su ruta ya vino con el audio
    (CineCaptions_DetectarVideo, `clip_principal`). None si no es de este GO, si el clip es compuesto o si el archivo no está."""
    import os

    import resolve_bridge
    d = resolve_bridge.video_detectado() or {}
    ruta = str(d.get('clip_principal') or '')
    if (d.get('detectado_en') or 0) < desde - 5 or not os.path.isfile(ruta):
        return None
    return sacar_foto(ruta, al_tener)


def _recortar(img, cara):
    import numpy as np
    h, w = img.shape[:2]
    img = np.ascontiguousarray(img)
    im = QImage(img.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
    aw, ah = (w, w * 16 / 9.0) if h * 9 >= w * 16 else (h * 9 / 16.0, h)
    cx, cy = w / 2.0, h / 2.0
    if cara is not None:
        cx, cy = (cara[0] + cara[2]) / 2 * w, (cara[1] + cara[3]) / 2 * h + ah * 0.12          # la cara, algo por encima del centro
    x, y = max(0.0, min(w - aw, cx - aw / 2)), max(0.0, min(h - ah, cy - ah / 2))
    return im.copy(int(x), int(y), int(aw), int(ah)).scaled(576, 1024, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)


def palabras_de(bloques):
    """De 2 a 4 palabras seguidas y cortas de la transcripción, con la principal de su bloque (la que más pesa). [] si no hay nada que sirva."""
    mejor = None
    for b in bloques or []:
        todas = []
        for li in (b.get('lines') or []):
            for x in str(li.get('text') or '').split():
                x = x.strip('.,;:¡!¿?…"«»()')
                if x:
                    todas.append((x, li.get('role') == 'main'))
        for n in (3, 2, 4):
            for i in range(0, len(todas) - n + 1):
                t = todas[i:i + n]
                if not any(m for _x, m in t) or max(len(x) for x, _m in t) > 11:
                    continue
                largo = sum(len(x) for x, _m in t)
                peso = sum(len(x) for x, m in t if m) * 2.0 - abs(largo - 14) - (4 if len(t[-1][0]) < 3 else 0) + (3 if t[-1][1] else 0) - abs(n - 3)
                if mejor is None or peso > mejor[0]:
                    mejor = (peso, [x for x, _m in t])
    return mejor[1] if mejor else []
