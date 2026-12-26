# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/hacer_videos_tutorial.py — graba los videos de los tutoriales (2_recursos/tutoriales) con la interfaz REAL, sin pantalla: cursor, clics de verdad y cámara.
"""
hacer_videos_tutorial.py  (v6.15)
---------------------------------
    python hacer_videos_tutorial.py [ids...] [--salida CARPETA] [--voz NOMBRE] [--voz-idiomas es,en,…] [--cache CARPETA]
                                    (sin ids: todos; ids en tutoriales.ORDEN)

La ventana real (QT_QPA_PLATFORM=offscreen, 1440×900 a escala 1,5) hace lo que pide el guion de cada página con clics y movimientos de
ratón DE VERDAD (QTest sobre su QWindow: hover, clics, arrastres, rueda, teclas). Cada 33 ms se copia su búfer (~2 ms) y un hilo pinta encima
el cursor, la onda de cada clic y el archivo arrastrado, encuadra con la «cámara» (un rectángulo 16:10 que se acerca a lo que importa) y
codifica a <id>.mp4 (960×600, H.264, 30 fps, sin audio) + <id>.jpg (el cuadro que el guion marca como miniatura).

No ensucia nada del usuario: prefs, Registro y archivos_seguros parcheados, sin Resolve, Premiere ni scripts; además copia los .json/.txt de
~/DaVinciSubtitles antes y devuelve los que hubieran cambiado. Dentro de los videos no hay texto añadido: lo que el guion dice con
`yield from g.decir(frase)` va a subtitulos.json con su tiempo real y lo pinta el reproductor encima, traducido (el mismo video vale para los
10 idiomas); la interfaz grabada es la española. Una frase nueva necesita su traducción en 2_recursos/locales.
v5.83: --idioma-ui en graba la interfaz EN INGLÉS con su voz (--voz-idiomas de fábrica = ese idioma) en 2_recursos/tutoriales/en/: el
reproductor la usa con la interfaz en inglés (tutoriales.carpeta_de). Antes, las frases en inglés: voz_tutoriales.py --idiomas en.

v5.82, la voz: cada frase de g.decir() es también LOCUCIÓN. Antes de grabar se hacen las frases con voz_tutoriales.py (ElevenLabs por el
conector de Higgsfield, voz «Andre», hombre enérgico y alegre: --voz el_andre, la de fábrica); aquí se lee su índice: el guion espera a que acabe cada frase antes de lo siguiente (la más larga de --voz-idiomas, para que quepan
todas) y, al terminar, cada idioma tiene su pista con cada frase en el segundo en que se dijo: voz/<idioma>/<id>.m4a (AAC mono 24 kHz).
Sin índice se graba igual (con una duración estimada por letras) y sin pista.

v6.15: los guiones son los de la interfaz «Escenario» con la apariencia de fábrica. El archivo se arrastra con la animación de verdad de la
ventana (arrastre_ui), no con un contorno pintado aquí. --cache: dónde están las frases si no es la caché de siempre (la misma opción de
voz_tutoriales.py). Con --salida, Ajustes › Tutoriales enseña los videos de ESA carpeta: `ajustes` se graba el último, con los demás hechos.
"""
import argparse
import faulthandler
import importlib.util
import math
import os
import queue
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent                       # 1_codigo
os.environ.update(QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='1.5', QT_QPA_FONTDIR='C:/Windows/Fonts', CINECAPTIONS_SIN_MCP='1')
# v5.83: --idioma-ui en graba la interfaz en ese idioma. Se lee AQUÍ, antes de importar el programa: i18n decide el idioma al importarse
# (manda CINECAPTIONS_IDIOMA) y hay textos que se traducen al cargar cada módulo.
IDIOMA_UI = next((sys.argv[i + 1] for i, x in enumerate(sys.argv[:-1]) if x == '--idioma-ui'), 'es').strip().lower() or 'es'
os.environ['CINECAPTIONS_IDIOMA'] = IDIOMA_UI
# lo que el guion teclea o enseña como «cosas del usuario» (el archivo soltado, el nombre de su estilo), en el idioma de la interfaz
TEXTOS_UI = {'en': {'mi_video': 'my_video', 'Mi estilo de reels': 'My reels style', 'ganamos': 'earned',
                    'Así ganamoz 10.000 euros en un mes con este truco que nadie te cuenta':
                    'We eraned 10,000 dollars in one month with this trick nobody tells you'}}


def _t(texto):
    return TEXTOS_UI.get(IDIOMA_UI, {}).get(texto, texto)

sys.path.insert(0, str(AQUI))
os.chdir(AQUI)
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
faulthandler.dump_traceback_later(900, exit=True)

W_OUT, H_OUT, FPS = 960, 600, 30
ANCHO_V, ALTO_V = 1440, 900
TMP = Path(tempfile.mkdtemp(prefix='cc_tutoriales_'))
DATOS = Path.home() / 'DaVinciSubtitles'

# v5.82: lo que ESTE proceso escribe (gancho de auditoría de Python: open para escribir, os.replace/rename, copias, borrados). Al final solo se
# devuelve eso: otras sesiones o la app del usuario pueden estar haciendo un GO a la vez y sus archivos (go_en_curso, kit7_historial…) no se pisan.
_ESCRITOS = set()


def _auditar(evento, args):
    try:
        if evento == 'open':
            ruta, modo, flags = args[0], args[1], args[2]
            if isinstance(ruta, int) or ruta is None:
                return
            escribe = any(c in str(modo or '') for c in 'wax+') or (modo is None and isinstance(flags, int) and
                                                                   flags & (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT))
            if escribe:
                _ESCRITOS.add(os.path.normcase(os.path.abspath(os.fspath(ruta))))
        elif evento in ('os.rename', 'shutil.copyfile', 'shutil.copymode', 'shutil.copystat'):
            _ESCRITOS.add(os.path.normcase(os.path.abspath(os.fspath(args[1]))))
        elif evento == 'os.remove':
            _ESCRITOS.add(os.path.normcase(os.path.abspath(os.fspath(args[0]))))
    except Exception:
        pass


sys.addaudithook(_auditar)

# ---------------------------------------------------------------------------------------------------- nada del usuario se toca
import registro                                                    # noqa: E402
registro.CARPETA = TMP
registro.ARCHIVO = TMP / 'cinecaptions.log'
registro.ARCHIVO_ERRORES = TMP / 'errores.log'


def _copia_datos():
    copia = TMP / 'copia_datos'
    copia.mkdir(exist_ok=True)
    firmas = {}
    try:
        for e in os.scandir(DATOS):
            if e.is_file() and e.name.lower().endswith(('.json', '.txt')):
                shutil.copy2(e.path, copia / e.name)
                st = e.stat()
                firmas[e.name] = (st.st_mtime_ns, st.st_size)
    except OSError:
        pass
    return copia, firmas


def _devolver_datos(copia, firmas):
    """Los .json/.txt de ~/DaVinciSubtitles que ESTE proceso cambió vuelven a como estaban; lo que cambió otro programa a la vez (otra sesión
    o la app con un GO en marcha) se deja como está y solo se dice."""
    cambiados = []
    mios = set(_ESCRITOS)
    try:
        for e in os.scandir(DATOS):
            propio = os.path.normcase(os.path.abspath(e.path)) in mios
            if e.is_file() and e.name in firmas:
                st = e.stat()
                if (st.st_mtime_ns, st.st_size) != firmas[e.name]:
                    if propio:
                        shutil.copy2(copia / e.name, e.path)
                        cambiados.append(e.name)
                    else:
                        cambiados.append(e.name + ' (lo cambió otro programa: se deja)')
            elif e.is_file() and e.name.lower().endswith(('.json', '.txt')) and e.name not in firmas:
                cambiados.append(e.name + (' (nuevo, de este proceso: revisar)' if propio else ' (nuevo, de otro programa: se deja)'))
    except OSError:
        pass
    return cambiados


COPIA, FIRMAS = _copia_datos()

spec = importlib.util.spec_from_file_location('cc_main', str(AQUI / 'CineCaptions (script principal).py'))
M = importlib.util.module_from_spec(spec)
sys.modules['cc_main'] = M
spec.loader.exec_module(M)
import ajustes_ui, archivos_seguros, licencia, resolve_mcp, sfx_rules, tutoriales   # noqa: E402,E401
_PREFS_MEM = {}
licencia.vigente = lambda: True
# v5.82: los videos viajan con la app: ni la clave, ni el nombre, el correo o el equipo del dueño (salían en el panel rápido y en Ayuda)
_LIC_DEMO = {'clave': 'CC-0000-000-0000', 'ultima_ok': time.time(), 'visto': time.time(), 'usados': 1, 'limite': 2, 'expira_ts': None,
             'prueba': False}
licencia.local = lambda *a, **k: dict(_LIC_DEMO)
licencia.nombre_equipo = lambda *a, **k: 'Mi PC'
M.SubtitleApp._revisar_licencia_al_arrancar = lambda s: None
M.SubtitleApp._recorrido_auto = lambda s, *a, **k: None
ajustes_ui.guardar_prefs = lambda cambios, *a, **k: _PREFS_MEM.update(cambios or {})
_leer_prefs_orig = ajustes_ui.leer_prefs
ajustes_ui.leer_prefs = lambda: {**_leer_prefs_orig(), **_PREFS_MEM}      # lo elegido en el video se ve elegido (sin tocar el archivo)
if hasattr(ajustes_ui, 'mezclar_prefs'):
    ajustes_ui.mezclar_prefs = lambda *a, **k: None
archivos_seguros.escribir_json = lambda *a, **k: None
archivos_seguros.mezclar_json = lambda *a, **k: None
sfx_rules.guardar_modo = lambda *a, **k: None
resolve_mcp.ruta_exe = lambda: None
resolve_mcp.estado_cacheado = lambda *a, **k: {}
if hasattr(M, 'instalar_scripts_en_resolve'):
    M.instalar_scripts_en_resolve = lambda *a, **k: None
try:
    import resolve_bridge
    resolve_bridge.asegurar_conexion = lambda *a, **k: None
except Exception:
    pass
# v5.82: Premiere e idioma sin tocar nada real (encender Premiere en Ajustes instala su panel en %APPDATA% y toca el registro de Adobe;
# «Aplicar» con otro idioma escribe idioma.ini): los videos enseñan Premiere «conectado» sin que esté instalado
try:
    import premiere
    _PREMIERE_FALSO = {'instalado': True, 'nombre': 'Adobe Premiere Pro 2026', 'abierto': True, 'conectado': True, 'version': '', 'proyecto': ''}
    premiere.estado = lambda *a, **k: dict(_PREMIERE_FALSO)
    premiere.instalar_panel = lambda *a, **k: {'ok': True, 'instalado': False, 'ruta': '', 'texto': ''}
    premiere.preparar = lambda *a, **k: {'ok': True, 'premiere': None, 'reiniciar': False, 'texto': ''}
    premiere.abrir = lambda *a, **k: None
except Exception:
    pass
ajustes_ui.VentanaAjustes._preparar_premiere = lambda self, *a, **k: None
try:
    import instalador_scripts                                       # v6.15: apunta en edicion.json si Resolve es Studio o Free
    instalador_scripts._guardar_edicion = lambda *a, **k: None
except Exception:
    pass
try:
    import i18n
    i18n.guardar_idioma = lambda *a, **k: False
except Exception:
    pass
M.SubtitleApp.reiniciar_programa = lambda *a, **k: None              # («Listo» con cambios pregunta si reiniciar: nunca)
try:
    ajustes_ui.messagebox.askyesno = lambda *a, **k: False
except Exception:
    pass
import webbrowser                                                   # noqa: E402  (nada se abre fuera: WhatsApp, la web…)
webbrowser.open = webbrowser.open_new = webbrowser.open_new_tab = lambda *a, **k: False
try:
    from PySide6.QtGui import QDesktopServices
    QDesktopServices.openUrl = staticmethod(lambda *a, **k: False)
except Exception:
    pass
import tutoriales_ui                                                # noqa: E402  (la pestaña Tutoriales grabada: el altavoz se ve, no suena)
tutoriales_ui._Voz.sonar = lambda self, *a, **k: None
for nombre in ('_programar_autoguardado', '_autoguardar', '_guardar_marcas', '_guardar_ahora', '_sugerir_con_ia', '_corregir_auto', '_corregir_ahora'):
    if hasattr(M.WordTagWindow, nombre):                           # (sin guardar marcas ni la IA de ortografía: escribe orto_cache.json y tarda)
        setattr(M.WordTagWindow, nombre, lambda self, *a, **k: None)
_colocar_orig = M.WordTagWindow._colocar_junto_a


def _colocar_junto_a(self, ventana, idx, ancho, alto):
    """Sin pantalla la «pantalla» mide 800×600 y Qt arrinconaba «Editar palabra»: va donde la pone el programa, bajo la palabra
    (+31: la barra de título de Windows, que el grabador pinta encima de la ventana)."""
    if hasattr(ventana, 'mostrar_en') or idx is None:
        return _colocar_orig(self, ventana, idx, ancho, alto)
    self.lienzo.ver(idx)
    caja = self.lienzo.caja_raiz(idx)
    if not caja:
        return _colocar_orig(self, ventana, idx, ancho, alto)
    bx, by, _bw, bh = caja
    ventana.resize(int(ancho), int(alto))
    ventana.move(int(bx), int(by + bh + 8 + 31))


M.WordTagWindow._colocar_junto_a = _colocar_junto_a
try:
    import vocabulario                                              # corregir una palabra a mano la «aprende» (archivo del usuario)
    vocabulario.aprender_par = lambda *a, **k: None
except Exception:
    pass

import qt_kit as ui                                                 # noqa: E402
from PySide6.QtCore import QMimeData, QPoint, QPointF, QRect, QRectF, Qt, QTimer, QUrl   # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF   # noqa: E402
from PySide6.QtTest import QTest                                    # noqa: E402
from PySide6.QtWidgets import QAbstractButton, QLineEdit, QWidget   # noqa: E402

app = ui.crear_app([sys.argv[0]], carpeta_fuentes=M.BASE_RECURSOS / 'fonts')
DPR = 1.5


# ---------------------------------------------------------------------------------------------------- dibujos (hechos UNA vez en el hilo de la interfaz)
def _sprite_cursor(escala=1.35):
    """La flecha de Windows (blanca con borde negro), a la escala de la ventana grabada."""
    pts = [(0, 0), (0, 17), (4.2, 13.2), (7, 19.6), (9.6, 18.5), (6.9, 12.2), (12.4, 12.2)]
    lado = int(26 * escala * DPR) + 4
    im = QImage(lado, lado, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    k = escala * DPR
    p.setPen(QPen(QColor(0, 0, 0, 230), 1.25 * k))
    p.setBrush(QColor('#FFFFFF'))
    p.drawPolygon(QPolygonF([QPointF(1.5 + a * k, 1.5 + b * k) for a, b in pts]))
    p.end()
    return im


def _sprite_archivo():
    """El archivo que se arrastra: miniatura del video + «mi_video.mp4» (como el fantasma de arrastre del Explorador)."""
    w, h = 176, 50
    im = QImage(int(w * DPR), int(h * DPR), QImage.Format.Format_ARGB32_Premultiplied)
    im.setDevicePixelRatio(DPR)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setPen(QPen(QColor(255, 255, 255, 80), 1))
    p.setBrush(QColor(14, 22, 38, 236))
    p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 11, 11)
    foto = QImage(str(Path(M.BASE_RECURSOS) / 'vistas_slider' / 'Kinetic_captions.jpg'))
    th = QRectF(7, 6, 28, 38)
    if not foto.isNull():
        cam = QPainterPath()
        cam.addRoundedRect(th, 5, 5)
        p.save()
        p.setClipPath(cam)
        esc = max(th.width() / foto.width(), th.height() / foto.height())
        sw, sh = th.width() / esc, th.height() / esc
        p.drawImage(th, foto, QRectF((foto.width() - sw) / 2, (foto.height() - sh) / 2, sw, sh))
        p.restore()
    p.setPen(QColor('#FFFFFF'))
    p.setFont(ui.fuente(13, peso='negrita'))
    p.drawText(QRectF(44, 7, 130, 20), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), _t('mi_video') + '.mp4')
    p.setPen(QColor('#8D9BB5'))
    p.setFont(ui.fuente(11))
    p.drawText(QRectF(44, 26, 130, 17), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), '0:32 · 24 MB')
    p.end()
    return im


# ---------------------------------------------------------------------------------------------------- el hilo que compone y codifica
class Grabadora:
    """Recibe (t, búfer, estado) y escribe el mp4 a 30 fps fijos: cada cuadro de salida usa el último búfer llegado (los tirones de la
    interfaz se ven como son; no se aceleran). Encima: ondas de clic, archivo arrastrado y cursor."""

    def __init__(self, mp4, jpg, acento):
        self.mp4, self.jpg = Path(mp4), Path(jpg)
        self.cola = queue.Queue(maxsize=120)
        self.cursor = _sprite_cursor()
        self.archivo = _sprite_archivo()
        self.acento = QColor(acento)
        self.t_poster = None
        self.fallo = None
        self.cuadros = 0
        self.hilo = threading.Thread(target=self._correr, name='grabadora', daemon=True)
        self.hilo.start()

    def poner(self, t, img, estado):
        self.cola.put((t, img, estado))

    def terminar(self):
        self.cola.put(None)
        self.hilo.join()

    def _componer(self, img, est, T):
        if est.get('encima'):                         # las ventanitas abiertas encima («Editar palabra»…), con su sombra
            img = img.copy()
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            for im2, x, y in est['encima']:
                w2, h2 = im2.width() / DPR, im2.height() / DPR
                for k, a in ((14, 18), (8, 30), (3, 50)):
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(0, 0, 0, a))
                    p.drawRoundedRect(QRectF(x - k, y - k + 6, w2 + 2 * k, h2 + 2 * k), 10 + k, 10 + k)
                p.drawImage(QPointF(x, y), im2)
            p.end()
        cam = QRectF(est['camara'])
        fuente = QRectF(cam.x() * DPR, cam.y() * DPR, cam.width() * DPR, cam.height() * DPR).toAlignedRect()
        fuente = fuente.intersected(QRect(0, 0, img.width(), img.height()))
        lienzo = img.copy(fuente).scaled(W_OUT, H_OUT, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        lienzo = lienzo.convertToFormat(QImage.Format.Format_RGB32)
        lienzo.setDevicePixelRatio(1.0)               # (la copia hereda el 1,5 de la ventana: sin esto el cursor caía 1,5 veces más lejos)
        p = QPainter(lienzo)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        k = W_OUT / (fuente.width() / DPR)
        x0, y0 = fuente.x() / DPR, fuente.y() / DPR

        def a_salida(x, y):
            return QPointF((x - x0) * k, (y - y0) * k)
        for (x, y, t0) in est['ondas']:
            edad = T - t0
            if 0 <= edad < 0.65:
                u = edad / 0.65
                r = (7 + 30 * (1 - (1 - u) ** 3)) * k
                c = QColor(self.acento)
                c.setAlpha(int(235 * (1 - u)))
                p.setPen(QPen(c, 2.6 * k))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(a_salida(x, y), r, r)
                if u < 0.35:
                    c2 = QColor(255, 255, 255, int(120 * (1 - u / 0.35)))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(c2)
                    p.drawEllipse(a_salida(x, y), 9 * k, 9 * k)
        cur = est['cursor']
        if est['archivo'] is not None and cur is not None:
            alfa, esc = est['archivo']
            if alfa > 0.01:
                p.setOpacity(alfa)
                aw, ah = self.archivo.width() / DPR * esc * k, self.archivo.height() / DPR * esc * k
                o = a_salida(cur[0] + 4, cur[1] + 6)
                p.drawImage(QRectF(o.x() - aw * 0.10, o.y() - ah * 0.30, aw, ah), self.archivo)
                p.setOpacity(1.0)
        if cur is not None:
            o = a_salida(cur[0], cur[1])
            e = (0.88 if est['apretado'] else 1.0) * k / DPR
            p.drawImage(QRectF(o.x() - 1.5 * e, o.y() - 1.5 * e, self.cursor.width() * e, self.cursor.height() * e), self.cursor)
        p.end()
        return lienzo

    def _correr(self):
        try:
            import av
            import numpy as np
            self.mp4.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.mp4.with_suffix('.tmp.mp4')
            with av.open(str(tmp), 'w', options={'movflags': 'faststart'}) as o:
                s = o.add_stream('libx264', rate=FPS)
                s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = W_OUT, H_OUT, 'yuv420p'
                s.codec_context.options = {'crf': '24', 'preset': 'slow', 'tune': 'animation'}
                T, previo, poster_hecho = 0.0, None, False

                def emitir(img, est, T):
                    nonlocal poster_hecho
                    lienzo = self._componer(img, est, T)
                    a = np.frombuffer(lienzo.constBits(), dtype=np.uint8, count=lienzo.sizeInBytes()).reshape(H_OUT, lienzo.bytesPerLine() // 4, 4)[:, :W_OUT]
                    for paq in s.encode(av.VideoFrame.from_ndarray(np.ascontiguousarray(a), format='bgra')):
                        o.mux(paq)
                    self.cuadros += 1
                    if not poster_hecho and self.t_poster is not None and T >= self.t_poster:
                        lienzo.save(str(self.jpg), 'JPG', 86)
                        poster_hecho = True
                while True:
                    it = self.cola.get()
                    if it is None:
                        break
                    t, img, est = it
                    if previo is not None:
                        while T <= t:
                            emitir(previo[0], previo[1], T)
                            T += 1.0 / FPS
                    previo = (img, est)
                if previo is not None:
                    emitir(previo[0], previo[1], T)
                for paq in s.encode():
                    o.mux(paq)
            os.replace(tmp, self.mp4)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.fallo = e


# ---------------------------------------------------------------------------------------------------- el guion (hilo de la interfaz)
def _suave(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _suave2(u):
    u = max(0.0, min(1.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


class Tween:
    def __init__(self, a, b, dur, curva=_suave2):
        self.a, self.b, self.t0, self.dur, self.curva = a, b, time.perf_counter(), max(0.001, dur), curva

    def valor(self):
        u = self.curva((time.perf_counter() - self.t0) / self.dur)
        if isinstance(self.a, QRectF):
            return QRectF(self.a.x() + (self.b.x() - self.a.x()) * u, self.a.y() + (self.b.y() - self.a.y()) * u,
                          self.a.width() + (self.b.width() - self.a.width()) * u, self.a.height() + (self.b.height() - self.a.height()) * u)
        if isinstance(self.a, QPointF):
            # arco suave (la mano no va en línea recta): se curva un poco hacia arriba a mitad de camino
            d = self.b - self.a
            curva = math.sin(math.pi * u) * min(60.0, 0.12 * math.hypot(d.x(), d.y()))
            return QPointF(self.a.x() + d.x() * u, self.a.y() + d.y() * u - curva)
        return self.a + (self.b - self.a) * u

    @property
    def fin(self):
        return time.perf_counter() - self.t0 >= self.dur


class _Arrastrado:
    """Lo que la ventana mira de un arrastre de Windows (la posición y el archivo): el video de muestra, que no existe ni se abre."""

    def __init__(self, donde):
        self._donde, self._datos = QPointF(donde), QMimeData()
        self._datos.setUrls([QUrl.fromLocalFile('C:/' + _t('mi_video') + '.mp4')])

    def position(self):
        return self._donde

    def mimeData(self):
        return self._datos


class Guion:
    """Lo que el guion de cada video puede hacer. Cada método que lleva tiempo DEVUELVE los segundos que dura: el guion los cede (`yield`)."""

    def __init__(self, ventana, grabadora):
        self.v = ventana
        self.fuente = ventana
        self.g = grabadora
        self.t0 = time.perf_counter()
        self.cursor = QPointF(ANCHO_V + 40, ALTO_V * 0.7)
        self.visible = True
        self.apretado = False
        self.ondas = []
        self.archivo = None                  # [alfa, escala] o None
        self._dentro = False                 # el archivo ya entró en la ventana (dragEnter)
        self._cur = None
        self._cam = None
        self._ar = None
        self.camara = QRectF(0, 0, ANCHO_V, ALTO_V)
        self.subs = []                       # [(t, frase o None)]: los subtítulos (los pinta el reproductor)
        self.voces = []                      # v5.82: [(t, frase)]: lo que se dice (g.decir); va a la pista de voz de cada idioma
        self._fin_voz = 0.0                  # cuándo acaba de sonar la última frase (reloj del guion)
        self.despues = []                    # v5.82: lo que se deshace al acabar de grabar (no sale en el video)
        self.dlg = None
        self.hover = True
        self._ultimo_mov = None
        self.tirones = []                    # v6.15: [(segundo, cuánto)]: más de 0,12 s sin poder copiar la ventana (la interfaz estaba parada)
        self._t_copia = 0.0
        self._reloj = QTimer()
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.setInterval(16)
        self._reloj.timeout.connect(self._tic)
        self._grabar = QTimer()
        self._grabar.setTimerType(Qt.TimerType.PreciseTimer)
        self._grabar.setInterval(33)
        self._grabar.timeout.connect(self._capturar)

    # -- utilidades de geometría (coordenadas de la ventana grabada)
    def centro(self, widget, dx=0.0, dy=0.0):
        r = widget.rect()
        c = widget.mapTo(self.fuente, r.center()) if widget is not self.fuente else r.center()
        return QPointF(c.x() + dx, c.y() + dy)

    def rect(self, widget, margen=0.0):
        esq = widget.mapTo(self.fuente, QPoint(0, 0)) if widget is not self.fuente else QPoint(0, 0)
        return QRectF(esq.x() - margen, esq.y() - margen, widget.width() + 2 * margen, widget.height() + 2 * margen)

    def tam(self):
        return self.fuente.width(), self.fuente.height()

    def encuadre(self, r, aire=1.0):
        """r ampliado a 16:10 alrededor de su centro (y `aire` de más), sin salirse de la ventana."""
        W, H = self.tam()
        r = QRectF(r)
        w, h = r.width() * aire, r.height() * aire
        if w / h > 1.6:
            h = w / 1.6
        else:
            w = h * 1.6
        w, h = min(w, W), min(h, W / 1.6, H)
        w = h * 1.6 if w / h > 1.6 else w
        h = w / 1.6
        c = r.center()
        x = max(0.0, min(W - w, c.x() - w / 2))
        y = max(0.0, min(H - h, c.y() - h / 2))
        return QRectF(x, y, w, h)

    def todo(self):
        return self.encuadre(QRectF(0, 0, *self.tam()))

    # -- acciones
    def poner_fuente(self, widget):
        self.fuente = widget
        self.camara = self.todo()
        self._cam = None

    def mover(self, destino, dur=0.9):
        if callable(destino):
            destino = destino()
        self._cur = Tween(QPointF(self.cursor), QPointF(destino), dur)
        return dur

    def camara_a(self, rect_o_widget=None, dur=0.9, aire=1.25):
        if rect_o_widget is None:
            dest = self.todo()
        elif isinstance(rect_o_widget, QWidget):
            dest = self.encuadre(self.rect(rect_o_widget), aire)
        else:
            dest = self.encuadre(QRectF(rect_o_widget), aire)
        self._cam = Tween(QRectF(self.camara), dest, dur)
        return 0.0

    def _ventana(self):
        return self.fuente.windowHandle()

    def ventanas_encima(self):
        """Las ventanas propias abiertas encima de la grabada (sus hijas: «Editar palabra», menús…), visibles."""
        res = []
        for tw in QApplication.topLevelWidgets():
            if tw is self.fuente or not tw.isVisible():
                continue
            p = tw.parentWidget()
            while p is not None and p is not self.fuente:
                p = p.parentWidget()
            if p is self.fuente:
                res.append(tw)
        return res

    def _marco(self, tw):
        """Su imagen y, si en Windows lleva barra de título, la barra oscura (la de barra_oscura: el arnés sin pantalla no la pinta)."""
        im = tw.backingStore().paintDevice().copy()
        f = tw.windowFlags()
        if not (f & Qt.WindowType.WindowTitleHint) or (f & Qt.WindowType.FramelessWindowHint) or (f & Qt.WindowType.Popup) == Qt.WindowType.Popup:
            return im, 0
        alto_b = 31
        w, h = tw.width(), tw.height()
        out = QImage(int(w * DPR), int((h + alto_b) * DPR), QImage.Format.Format_ARGB32_Premultiplied)
        out.setDevicePixelRatio(DPR)
        out.fill(QColor('#202020'))
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor('#FFFFFF'))
        p.setFont(ui.fuente(12))
        p.drawText(QRectF(12, 0, w - 60, alto_b), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), tw.windowTitle())
        p.setPen(QPen(QColor('#E6E6E6'), 1.1))
        cx, cy = w - 23, alto_b / 2
        p.drawLine(QPointF(cx - 5, cy - 5), QPointF(cx + 5, cy + 5))
        p.drawLine(QPointF(cx - 5, cy + 5), QPointF(cx + 5, cy - 5))
        p.drawImage(QPointF(0, alto_b), im)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(0.5, 0.5, w - 1, h + alto_b - 1))
        p.end()
        return out, alto_b

    def a_fuente(self, widget):
        """Centro de un widget (de la ventana grabada o de una ventanita encima) en coordenadas de la ventana grabada."""
        c = widget.mapToGlobal(widget.rect().center())
        o = self.fuente.mapToGlobal(QPoint(0, 0))
        return QPointF(c.x() - o.x(), c.y() - o.y())

    def clic(self, real=True, doble=False):
        self.ondas.append((self.cursor.x(), self.cursor.y(), time.perf_counter() - self.t0))
        self.apretado = True
        QTimer.singleShot(140, lambda: setattr(self, 'apretado', False))
        if real:
            win, pt = self._ventana(), self.cursor.toPoint()
            o = self.fuente.mapToGlobal(QPoint(0, 0))
            for tw in reversed(self.ventanas_encima()):            # el clic cae en la ventanita si el cursor está sobre ella
                g = tw.mapToGlobal(QPoint(0, 0)) - o
                if QRect(g, tw.size()).contains(pt):
                    win, pt = tw.windowHandle(), pt - g
                    break
            # en diferido: si el clic abre una ventana con exec() (bucle propio), el guion ya está parado en su yield y sigue desde ese bucle
            if doble:
                QTimer.singleShot(0, lambda: QTest.mouseDClick(win, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pt))
            else:
                QTimer.singleShot(0, lambda: QTest.mouseClick(win, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pt))
        return 0.0

    def teclear(self, texto, widget=None, ms=70):
        """Escribe letra a letra (como una persona) en el widget con el foco o en `widget`."""
        dest = widget or QApplication.focusWidget()
        for i, ch in enumerate(texto):
            QTimer.singleShot(int(i * ms), lambda c=ch: QTest.keyClicks(dest, c) if ui.vivo(dest) else None)
        return len(texto) * ms / 1000.0 + 0.1

    def tecla(self, tecla, widget=None):
        dest = widget or QApplication.focusWidget()
        if dest is not None:
            QTimer.singleShot(0, lambda: QTest.keyClick(dest, tecla) if ui.vivo(dest) else None)
        return 0.0

    def con_archivo(self, si=True):
        self.archivo = [1.0, 1.0] if si else None
        self._dentro = False
        return 0.0

    def soltar_archivo(self, luego=None, dur=0.2):
        """v6.15: lo suelta donde está el cursor. La ventana se lo traga con su animación (arrastre_ui) y, al acabar, llama a `luego`: nunca llega
        al programa un archivo de verdad."""
        self._ar = Tween(self.archivo[0] if self.archivo else 0.0, 0.0, dur)
        self._dentro = False
        self.v._arrastre('soltar', _Arrastrado(self.cursor), luego or (lambda: None))
        return dur

    def poster(self):
        self.g.t_poster = time.perf_counter() - self.t0
        return 0.0

    def texto(self, frase):
        """v5.76 (el usuario eligió el estilo A): desde ahora sale este subtítulo (None = ninguno). NO se pinta en el video: va a
        subtitulos.json con su tiempo y lo pinta el reproductor encima, traducido (tutoriales_ui.VideoTutorial)."""
        self.subs.append((time.perf_counter() - self.t0, frase))
        return 0.0

    def decir(self, frase, pausa=0.28):
        """v5.82: la locución (y su subtítulo). Espera a que acabe la frase anterior más `pausa`, la marca aquí y la cuenta como sonando lo
        que dura dicha (duracion_voz). Va con `yield from g.decir('…')` y SOLO con el texto literal: voz_tutoriales.py lo lee del código."""
        if self._fin_voz > 0:
            resto = self._fin_voz + pausa - (time.perf_counter() - self.t0)
            if resto > 0.02:
                yield resto
        t = time.perf_counter() - self.t0
        self.subs.append((t, frase))
        self.voces.append((t, frase))
        self._fin_voz = t + duracion_voz(frase)

    def esperar_voz(self, extra=0.0):
        """Lo que falta para que acabe la frase que suena (+ extra): `yield g.esperar_voz()` antes de lo que deba ir después de oírla."""
        return max(0.0, self._fin_voz - (time.perf_counter() - self.t0)) + float(extra)

    def apretar(self):
        """v5.82: aprieta el botón donde está el cursor (para arrastrar: los movimientos que siguen llevan el botón apretado)."""
        win, pt = self._ventana(), self.cursor.toPoint()
        self.apretado = True
        self.hover = True
        QTimer.singleShot(0, lambda: QTest.mousePress(win, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pt))
        return 0.0

    def soltar(self):
        win, pt = self._ventana(), self.cursor.toPoint()
        self.apretado = False
        QTimer.singleShot(0, lambda: QTest.mouseRelease(win, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pt))
        return 0.0

    def rueda(self, widget, pasos=1):
        """v5.82: un golpe de rueda sobre `widget` donde está el cursor (pasos > 0: hacia abajo / la tarjeta siguiente)."""
        from PySide6.QtGui import QWheelEvent
        local = widget.mapFrom(self.fuente, self.cursor.toPoint())
        glob = self.fuente.mapToGlobal(self.cursor.toPoint())
        ev = QWheelEvent(QPointF(local), QPointF(glob), QPoint(0, 0), QPoint(0, -120 * int(pasos)), Qt.MouseButton.NoButton,
                         Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
        QTimer.singleShot(0, lambda: QApplication.sendEvent(widget, ev) if ui.vivo(widget) else None)
        return 0.0

    # -- relojes
    def empezar(self):
        self.t0 = time.perf_counter()
        self._reloj.start()
        self._grabar.start()

    def parar(self):
        self._reloj.stop()
        self._grabar.stop()

    def _tic(self):
        if self._cur is not None:
            self.cursor = self._cur.valor()
            if self._cur.fin:
                self._cur = None
        if self._cam is not None:
            self.camara = self._cam.valor()
            if self._cam.fin:
                self._cam = None
        if self._ar is not None and self.archivo is not None:
            a = self._ar.valor()
            self.archivo = [a, 0.6 + 0.4 * a]
            if self._ar.fin:
                self._ar = None
                self.archivo = None
        W, H = self.tam()
        if self.archivo is not None and self._ar is None and 0 <= self.cursor.x() < W and 0 <= self.cursor.y() < H:
            self.v._arrastre('mover' if self._dentro else 'entrar', _Arrastrado(self.cursor))      # (lo que Windows manda al pasar un archivo)
            self._dentro = True
            self.archivo = [max(0.0, self.archivo[0] - 0.08), 1.0]      # (dentro, la ventana dibuja su propia ficha: con las dos no se veía ninguna)
        if self.hover and self.archivo is None and 0 <= self.cursor.x() < W and 0 <= self.cursor.y() < H:
            pt = self.cursor.toPoint()
            if pt != self._ultimo_mov:
                self._ultimo_mov = pt
                try:
                    QTest.mouseMove(self._ventana(), pt)
                except Exception:
                    pass

    def _capturar(self):
        try:
            img = self.fuente.backingStore().paintDevice().copy()
        except Exception:
            return
        W, H = self.tam()
        t = time.perf_counter() - self.t0
        if t - self._t_copia > 0.12:
            self.tirones.append((round(self._t_copia, 1), round(t - self._t_copia, 2)))
        self._t_copia = t
        self.ondas = [o for o in self.ondas if t - o[2] < 1.0]
        encima = []
        o = self.fuente.mapToGlobal(QPoint(0, 0))
        for tw in self.ventanas_encima():
            try:
                im2, barra = self._marco(tw)
                g = tw.mapToGlobal(QPoint(0, 0)) - o
                encima.append((im2, g.x(), g.y() - barra))
            except Exception:
                pass
        est = {'camara': QRectF(self.camara), 'cursor': (self.cursor.x(), self.cursor.y()) if self.visible else None,
               'apretado': self.apretado, 'ondas': list(self.ondas), 'archivo': tuple(self.archivo) if self.archivo else None,
               'ancho': W, 'alto': H, 'encima': encima}
        if os.environ.get('CC_TUT_DEPURAR') and int(t * 30) % 15 == 0:
            print(f'    t={t:5.2f} cursor={est["cursor"]} cam={est["camara"]}', flush=True)
        self.g.poner(t, img, est)


from PySide6.QtWidgets import QApplication   # noqa: E402


# ---------------------------------------------------------------------------------------------------- la voz (v5.82)
VOZ = {'nombre': 'el_andre', 'idiomas': ['es'], 'carpeta': None, 'indice': {}}
SR_VOZ = 24000


def cargar_voz(nombre, idiomas, cache=None):
    """El índice de voz_tutoriales.py (<cache>/frases/<voz>/indice.json): {idioma: {frase: [archivo, segundos]}}."""
    import json
    carpeta = (Path(cache) if cache else Path.home() / '.cache' / 'cinecaptions_tts') / 'frases' / nombre
    try:
        indice = json.loads((carpeta / 'indice.json').read_text(encoding='utf-8'))
    except Exception:
        indice = {}
    VOZ.update(nombre=nombre, idiomas=list(idiomas), carpeta=carpeta, indice=indice)
    hay = [i for i in idiomas if indice.get(i)]
    print(f'voz «{nombre}»: ' + (', '.join(f'{i} ({len(indice[i])} frases)' for i in hay) if hay else 'sin índice (se graba sin voz)'), flush=True)


def duracion_voz(frase):
    """Lo que dura dicha (la más larga de los idiomas pedidos, para que quepan todas); sin índice, una estimación por letras."""
    durs = [float(t[frase][1]) for t in ((VOZ['indice'].get(i) or {}) for i in VOZ['idiomas']) if frase in t]
    return max(durs) if durs else 0.35 + 0.068 * len(frase)


def montar_voz(ident, voces, fin_v, salida):
    """v5.82: la pista de cada idioma: cada frase dicha (g.decir) en su segundo, nivelada (ya lo viene de voz_tutoriales.py) y sin pasar de
    −1 dBFS, en <salida>/voz/<idioma>/<id>.m4a (AAC mono 24 kHz, 64 kb/s). Un idioma al que le falte alguna frase se salta (sin pista
    a medias). Si una frase de otro idioma no cupiera hasta la siguiente, se corta con un fundido (se avisa: hay que grabar con ese idioma
    en --voz-idiomas para que el guion la espere)."""
    import wave
    import av
    import numpy as np
    hechos = []
    for idioma in VOZ['idiomas']:
        tabla = VOZ['indice'].get(idioma) or {}
        faltan = [f for _t, f in voces if f not in tabla]
        if not voces or faltan:
            if voces:
                print(f'  {ident}: sin voz en {idioma} (faltan {len(faltan)} frases: corre voz_tutoriales.py --idiomas {idioma})', flush=True)
            continue
        n = int(math.ceil(fin_v * SR_VOZ)) + 1
        pista = np.zeros(n, dtype=np.float32)
        for k, (t, f) in enumerate(voces):
            with wave.open(str(VOZ['carpeta'] / tabla[f][0]), 'rb') as w:
                x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
            i0 = int(round(t * SR_VOZ))
            tope = min(n, int(round(voces[k + 1][0] * SR_VOZ)) if k + 1 < len(voces) else n)
            if i0 >= tope:
                continue
            if i0 + len(x) > tope:
                print(f'  {ident} [{idioma}]: «{f}» no cabe ({len(x) / SR_VOZ:.2f} s en {(tope - i0) / SR_VOZ:.2f} s): se corta', flush=True)
                x = x[:tope - i0].copy()
                fade = min(len(x), int(0.08 * SR_VOZ))
                if fade > 1:
                    x[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
            pista[i0:i0 + len(x)] += x
        pico = float(np.max(np.abs(pista))) if len(pista) else 0.0
        if pico > 0.891:
            pista *= 0.891 / pico
        destino = salida / 'voz' / idioma / f'{ident}.m4a'
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_name(destino.stem + '.tmp.m4a')
        with av.open(str(tmp), 'w') as o:
            s = o.add_stream('aac', rate=SR_VOZ)
            s.codec_context.bit_rate = 64000
            try:
                s.codec_context.layout = 'mono'
            except Exception:
                s.codec_context.layout = 'mono'
            paso = 1024 * 8
            for i in range(0, len(pista), paso):
                fr = av.AudioFrame.from_ndarray(pista[i:i + paso].reshape(1, -1), format='fltp', layout='mono')
                fr.sample_rate = SR_VOZ
                fr.pts = i
                for paq in s.encode(fr):
                    o.mux(paq)
            for paq in s.encode(None):
                o.mux(paq)
        os.replace(tmp, destino)
        hechos.append(idioma)
    return hechos


# ---------------------------------------------------------------------------------------------------- ayudas para encontrar las piezas
# v6.15: la interfaz «Escenario» dibuja casi todo (cartas, teclas, interruptores) en una sola escena: no son widgets sino piezas, con su
# `.escena` y su rectángulo `.r`. Se buscan por objeto y no por su texto: los mismos guiones graban la interfaz en inglés.
def por_texto(raiz, texto, clase=QWidget):
    for w in raiz.findChildren(clase):
        try:
            if w.isVisible() and hasattr(w, 'text') and (w.text() or '').strip() == texto:
                return w
        except Exception:
            pass
    return None


def _de_clase(raiz, nombre):
    """Los widgets visibles de esa clase (por su nombre), de izquierda a derecha y de arriba abajo."""
    xs = [x for x in raiz.findChildren(QWidget) if type(x).__name__ == nombre and x.isVisible()]
    xs.sort(key=lambda x: (x.mapTo(x.window(), QPoint(0, 0)).y(), x.mapTo(x.window(), QPoint(0, 0)).x()))
    return xs


def _caja(g, w, r):
    """El rectángulo `r` del widget `w`, en la ventana grabada."""
    e = w.mapTo(g.fuente, QPoint(0, 0)) if w is not g.fuente else QPoint(0, 0)
    return QRectF(r).translated(e.x(), e.y())


def _en(g, w, r):
    """El centro de ese rectángulo."""
    return _caja(g, w, r).center()


def _pieza(g, z):
    """El centro de una pieza de la escena."""
    return _en(g, z.escena, z.r)


# ---------------------------------------------------------------------------------------------------- los guiones
# v5.82: cada guion CUENTA lo que hace (g.decir: voz + subtítulo) y la acción va con la frase: mientras se dice, el cursor va; lo que debe
# oírse antes de verse espera con g.esperar_voz(). Frases cortas y claras, de tú, en el español neutro de la interfaz.
CAM_GO = QRectF(413, 82, 614, 764)                    # GO trabajando: los pasos arriba, el botón en medio y la barra y el tiempo abajo
SOLTAR = QPointF(650, 480)                            # dentro del GO, sin taparle el centro
FUERA = QPointF(-60, 640)                             # de donde viene el archivo


def _trabajar(p, pasos, cada):
    """Los pasos de GO, uno tras otro (la escena de Inicio los va cantando)."""
    orden = [k for k, _n in p.PASOS]
    for i, k in enumerate(pasos):
        QTimer.singleShot(int(i * cada * 1000), lambda k=k, i=i: (i and p.paso(orden[orden.index(k) - 1], 'hecho'), p.paso(k, 'activo')))
    return len(pasos) * cada


def _terminar(p, **k):
    """El final de un GO que salió bien (k: `ver`, el botón de cada editor, como en _go_terminado)."""
    p.paso('resolve', 'hecho')
    p.terminar(True, '', [(12, 'bloques', 'n'), (48, 'palabras', 'n'), (18.5, 'duración', 't')], **k)


def _reposo(p):
    """Inicio como recién abierto: el botón y sus opciones, sin texto."""
    p.boton.poner_estado('listo')
    p.reposo(forzar=True)


def _pasos_de(p, modo):
    """Los nombres de los pasos de GO en cada modo (los mismos que pone _go_lanzar)."""
    if modo == 'premiere':
        p.renombrar_paso('timeline', M.tr('Leer tu video'), M.tr('Leyendo tu video'))
        p.renombrar_paso('resolve', M.tr('Colocar en Premiere Pro'), M.tr('Colocando en Premiere'))
    elif modo == 'mp4':
        p.renombrar_paso('timeline', M.tr('Leer tu video'), M.tr('Leyendo tu video'))
        p.renombrar_paso('resolve', M.tr('Grabar el video con los subtítulos'), M.tr('Grabando el video'))
    else:
        p.renombrar_paso('timeline', M.tr('Traer el timeline de Resolve'), M.tr('Trayendo el timeline'))
        p.renombrar_paso('resolve', M.tr('Colocar en el timeline'), M.tr('Colocando'))


def _inicio(g):
    """Inicio como recién abierto y con Resolve; al acabar de grabar vuelve a quedar así. Devuelve el panel del GO."""
    p = g.v.go_panel
    g.v._pintar_go_reposo = lambda *a, **k: None
    g.v.ir_a('inicio', animar=False)
    _pasos_de(p, 'resolve')
    _reposo(p)
    g.despues += [lambda: _pasos_de(p, 'resolve'), lambda: _reposo(p)]
    return p


def _engranaje(g):
    """El engranaje de la barra: el panel rápido."""
    yield g.mover(QPointF(g.v.isla.rect_de('ajustes').center()), 1.0)
    yield 0.2
    g.clic()
    yield 0.9


def _expandir(g):
    """«Expandir ajustes» del panel rápido: la ventana entera, que queda en g.dlg cuando acaba su transición (el rótulo gigante)."""
    boton = por_texto(g.v, M.tr('Expandir ajustes'), QAbstractButton)
    yield g.mover(lambda: g.centro(boton), 0.8)
    yield 0.2
    g.clic()
    yield 1.9
    g.dlg = g.v._ventana_ajustes


def _a_pestana(g, i):
    """La pestaña `i` de Ajustes, en el muelle de abajo: 0 General · 1 Apariencia · 2 Tutoriales · 3 Ayuda."""
    yield g.mover(lambda: g.centro(g.dlg._pagina.muelle.fila[i]), 0.8)
    yield 0.2
    g.clic()
    yield 0.9


def _listo(g):
    """«Listo», la cúpula de Ajustes: cierra (con su transición)."""
    dlg = g.dlg
    yield g.mover(lambda: g.centro(dlg._pagina.cupula), 1.0)
    yield 0.2
    g.clic()
    g.dlg = None
    yield 1.7


def _carta(g, cartas, clave):
    """El centro de una de las tres cartas de General ('resolve', 'premiere' o 'mp4') donde esté ahora: la elegida viaja al centro."""
    return _en(g, cartas, cartas._caja(cartas._lugar[cartas._i(clave)].x, 0.0)[0])


def _desplazar(barra, hasta, ms=900):
    """Mueve una barra de desplazamiento con suavidad (como la rueda de verdad)."""
    a, pasos = barra.value(), max(28, int(ms / 16))
    b = max(barra.minimum(), min(barra.maximum(), int(hasta)))
    for i in range(pasos + 1):
        QTimer.singleShot(int(i * ms / pasos), lambda i=i: barra.setValue(int(a + (b - a) * _suave2(i / pasos))))
    return ms / 1000.0 + 0.1


def _cerrar_ajustes(g):
    dlg = getattr(g, 'dlg', None)
    if dlg is not None:
        try:
            dlg.cerrar()
        except Exception:
            pass
    g.dlg = None


def _sin_grabar(segundos):
    """Antes de la primera espera de un guion: deja correr la interfaz, sin grabarla, para que lo que se carga la primera vez no salga a tirones."""
    fin = time.perf_counter() + segundos
    while time.perf_counter() < fin:
        app.processEvents()
        time.sleep(0.002)


def _nace_centrada(g, clase, w, h):
    """Las ventanas de esa clase salen ya con ese tamaño y en el centro de la grabada (sin escritorio, nacían en la esquina y saltaban)."""
    mostrar = clase.show

    def show(dlg):
        mostrar(dlg)
        dlg.resize(w, h)
        dlg.move(g.v.mapToGlobal(QPoint((g.v.width() - w) // 2, (g.v.height() - h) // 2)))
    clase.show = show
    g.despues.append(lambda: setattr(clase, 'show', mostrar))


def _entrar_en(g, dlg):
    """Una ventana propia que se abre encima: la cámara se acerca hasta que la llena y desde ahí se graba ella sola."""
    v = g.fuente
    w, h = dlg.width(), dlg.height()
    esq = dlg.mapToGlobal(QPoint(0, 0)) - v.mapToGlobal(QPoint(0, 0))
    yield 0.6
    for _ in range(20):                               # recién abierta carga sus miniaturas y va a tirones: con la cámara quieta no se nota
        if not g.tirones or g._t_copia - g.tirones[-1][0] > 0.45:
            break
        yield 0.1
    g.camara_a(QRectF(esq.x(), esq.y(), w, h), 0.7, aire=1.0)
    yield 0.75
    g.cursor = g.cursor - QPointF(esq)
    g.poner_fuente(dlg)


def g_inicio(g):
    p = _inicio(g)
    g.cursor = QPointF(FUERA)
    g.con_archivo(True)
    yield 0.4
    yield from g.decir('Arrastra tu video a la ventana de CineCaptions')
    yield g.mover(SOLTAR, 2.2)
    yield g.esperar_voz(0.1)
    g.poster()
    yield from g.decir('Al soltarlo, crea su proyecto en Resolve y empieza solo')
    g.soltar_archivo(p.empezar)
    yield 1.0
    g.camara_a(CAM_GO, 1.2, aire=1.0)
    yield _trabajar(p, ['timeline', 'voz'], 1.3)
    yield g.esperar_voz(0.3)
    g.camara_a(None, 0.8)                             # la otra manera: con tu timeline abierto, GO
    _reposo(p)
    yield from g.decir('¿Ya tienes tu timeline abierto en DaVinci Resolve?')
    yield g.mover(QPointF(1090, 640), 0.8)
    yield 0.4
    yield g.mover(lambda: g.centro(p.donde_go(), 8, 4), 1.0)
    yield g.esperar_voz(0.1)
    yield from g.decir('Solo pulsa GO')
    yield 0.6
    g.clic()
    yield 0.35
    p.empezar()
    yield g.mover(QPointF(1010, 760), 0.8)
    yield g.esperar_voz(0.1)
    g.camara_a(CAM_GO, 1.2, aire=1.0)
    yield from g.decir('Transcribe tu voz, diseña los subtítulos y los coloca')
    yield _trabajar(p, ['timeline', 'voz', 'ia', 'diseno', 'sfx', 'resolve'], 0.62)
    yield g.esperar_voz()
    _terminar(p)
    yield from g.decir('¡Listo! Todo queda en tu timeline')
    yield g.esperar_voz(0.2)
    g.camara_a(None, 1.0)
    yield 0.9
    ver = por_texto(p, M.tr('Ver en Resolve'))
    if ver is not None:
        yield g.mover(lambda: g.centro(ver), 0.8)
    yield 1.2


def _estilos(g):
    """La página Estilo, parada en la carta en uso y siempre con dos a su derecha antes de «Crea tu estilo». Devuelve el carrusel, dónde
    empieza y dónde está «Crea tu estilo»; al acabar de grabar, todo vuelve a como estaba."""
    v = g.v
    v.ir_a('nuevo', animar=False)
    carr = v._plantillas_ventana.carrusel
    usado = carr._elegido
    k_uso = next((i for i, c in enumerate(carr._cartas) if c.valor == usado and c.tipo != 'anadir'), 0)
    k_crea = next((i for i, c in enumerate(carr._cartas) if c.tipo == 'anadir'), len(carr._cartas))

    def como_estaba():
        if carr._elegido != usado:
            carr.elegida.emit(usado)
        _carrusel_en(carr, k_uso)
    g.despues.append(como_estaba)
    k0 = max(0, min(k_uso, k_crea - 3))
    _carrusel_en(carr, k0)
    return carr, k0, k_crea


def _carrusel_en(carr, k):
    """Deja el carrusel en la carta k AL MOMENTO (sin deslizarse): lo que un video movió no se arrastra al siguiente."""
    carr._ir_a(k)
    carr._eje.s.poner(float(carr._obj))
    carr._desliza()
    carr.update()


def _centro_carta(g, carr, k):
    return _en(g, carr, carr.lugar(k - carr._pos)[0])


def g_estilo(g):
    carr, k0, _k_crea = _estilos(g)
    yield 0.4
    yield from g.decir('Cada tarjeta es un estilo, con subtítulos de verdad')
    yield g.mover(lambda: _centro_carta(g, carr, k0), 1.5)
    yield g.esperar_voz(0.2)
    yield from g.decir('Toca una tarjeta de los lados para pasarlas')
    yield g.mover(lambda: _centro_carta(g, carr, k0 + 1), 0.9)
    yield 0.2
    g.clic()
    yield 1.2
    g.clic()                                          # (la siguiente ya está en el mismo sitio)
    yield 1.1
    yield from g.decir('Haz clic en la del centro para usarla')
    yield g.mover(lambda: _centro_carta(g, carr, k0 + 2), 0.9)
    yield g.esperar_voz(-0.5)
    g.clic()                                          # la del centro: se usa («En uso»)
    yield 0.7
    g.camara_a(QRectF(440, 372, 832, 520), 1.0, aire=1.0)               # de cerca: su nombre y «En uso»
    yield g.esperar_voz(0.2)
    yield from g.decir('La que usas dice «En uso»')
    yield g.mover(lambda: _pieza(g, carr.cupula), 0.9)
    g.poster()
    yield g.esperar_voz(0.4)
    g.camara_a(None, 0.9)
    yield from g.decir('Puedes cambiarlo cuando quieras')
    yield g.mover(lambda: _centro_carta(g, carr, k0 + 1), 0.9)
    yield 0.2
    g.clic()
    yield 1.1
    yield g.mover(lambda: _centro_carta(g, carr, k0 + 1), 0.7)
    yield 0.2
    g.clic()
    yield 1.6
    yield g.esperar_voz(0.6)


def g_crea(g):
    import crea_estilo_ui
    v = g.v
    _nace_centrada(g, crea_estilo_ui.CreaEstiloDialogo, 1320, 825)
    carr, k0, k_crea = _estilos(g)
    v._plantillas_ventana.carrusel.anadir.emit()      # se abre y se cierra una vez antes: sus tarjetas ya quedan dibujadas
    _sin_grabar(3.5)
    v._plantillas_ventana._galeria_estilo.close()
    _sin_grabar(0.5)
    yield 0.3
    yield from g.decir('La última tarjeta de Estilo es «Crea tu estilo»')
    yield g.mover(lambda: _centro_carta(g, carr, carr._obj), 0.9)
    for _ in range(k_crea - k0):
        g.rueda(carr, 1)
        yield 0.55
    yield g.esperar_voz(0.3)
    g.clic()
    yield 0.4
    dlg = v._plantillas_ventana._galeria_estilo
    yield from g.decir('Elige un texto base: las palabras normales')
    yield from _entrar_en(g, dlg)
    base, prin, previa = dlg._rej_base, dlg._rej_prin, dlg._previa

    def celda(rej, i):
        return _en(g, rej, rej._rect(i))
    g.camara_a(QRectF(0, 88, 896, 560), 1.0, aire=1.0)                  # de cerca: los textos base y los primeros principales
    yield g.mover(lambda: celda(base, 1), 1.0)
    yield 0.3
    g.clic()
    yield g.esperar_voz(0.2)
    g.camara_a(QRectF(0, 234, 896, 560), 0.9, aire=1.0)                 # y los principales
    yield from g.decir('Y los textos principales que quieras: se turnan frase a frase')
    yield g.mover(lambda: celda(prin, 0), 0.8)
    yield 0.2
    g.clic()
    yield 0.8
    yield g.mover(lambda: celda(prin, 3), 0.7)
    yield 0.2
    g.clic()
    yield 0.7
    yield g.mover(lambda: celda(prin, 4), 0.6)
    yield 0.2
    g.clic()
    yield g.esperar_voz(0.2)
    g.camara_a(g.rect(previa).adjusted(-330, 0, 0, 0), 1.1, aire=1.03)  # la previa vertical
    yield from g.decir('La previa te enseña cómo queda')
    yield g.mover(lambda: g.centro(previa, -previa.width() * 0.36, previa.height() * 0.30), 0.9)
    g.poster()
    yield g.esperar_voz(1.4)
    g.camara_a(QRectF(496, 0, 824, 515), 1.0, aire=1.0)                 # arriba a la derecha: el nombre y «Crear mi estilo»
    yield from g.decir('Ponle un nombre y créalo')
    yield g.mover(lambda: g.centro(dlg._nombre), 1.0)
    g.clic()
    yield 0.2
    dlg._nombre.selectAll()
    yield g.teclear(_t('Mi estilo de reels'), dlg._nombre, 55)
    yield 0.2
    yield g.mover(lambda: g.centro(dlg._b_crear), 0.8)                  # (solo se señala: crearía un estilo de verdad)
    yield g.esperar_voz(1.0)
    try:
        dlg.close()
    except Exception:
        pass
    g.poner_fuente(v)


def g_probar(g):
    """v5.82: probar los estilos en la página Estilo: arrastrar, la rueda, «Modo PRO» y usar uno."""
    carr, k0, _k_crea = _estilos(g)
    k0 = max(0, k0 - 1)
    _carrusel_en(carr, k0)
    paso = 329.0 * carr.k
    yield 0.4
    yield from g.decir('Pasa los estilos arrastrando las tarjetas')
    yield g.mover(lambda: _centro_carta(g, carr, k0) + QPointF(60, 60), 0.9)
    g.apretar()
    yield 0.15
    yield g.mover(lambda: g.cursor + QPointF(-paso, 8), 0.75)
    g.soltar()
    yield 0.6
    yield g.mover(lambda: _centro_carta(g, carr, carr._obj) + QPointF(60, 60), 0.5)
    g.apretar()
    yield 0.15
    yield g.mover(lambda: g.cursor + QPointF(-paso, 8), 0.7)
    g.soltar()
    g.poster()
    yield g.esperar_voz(0.3)
    yield from g.decir('O con la rueda del ratón')
    yield g.mover(lambda: _centro_carta(g, carr, carr._obj) + QPointF(30, 40), 0.5)
    g.rueda(carr, -1)
    yield 0.75
    g.rueda(carr, -1)
    yield g.esperar_voz(0.4)
    yield from g.decir('GO también edita tu video: zooms, efectos y más')
    g.camara_a(QRectF(400, 380, 760, 500), 1.1, aire=1.0)
    if carr.s_pro.visible:
        yield g.mover(lambda: _pieza(g, carr.s_pro), 1.1)
    yield g.esperar_voz(0.3)
    g.camara_a(None, 0.9)
    yield from g.decir('Cuando te guste uno, haz clic en el del centro para usarlo')
    yield g.mover(lambda: _centro_carta(g, carr, carr._obj), 1.1)
    yield g.esperar_voz(-0.7)
    g.clic()
    yield 1.9


def g_premiere(g):
    """v5.82: cambiar GO de DaVinci Resolve a Premiere Pro (Ajustes › General) y un GO en Premiere."""
    p = _inicio(g)
    for si in (True, False):                          # el primer cambio de editor carga lo de Premiere (1 s con la ventana parada)
        ajustes_ui.guardar_prefs({'go_premiere': si})
        g.v._refrescar_estado()
        _sin_grabar(0.8)
    yield 0.4
    yield from g.decir('¿Editas en Premiere Pro? Abre los ajustes')
    yield from _engranaje(g)
    yield from _expandir(g)
    cartas = _de_clase(g.dlg, 'CartasGrandes')[0]
    yield g.esperar_voz(0.1)
    yield from g.decir('En General eliges con qué trabaja GO: Resolve, Premiere o solo el video')
    yield g.mover(lambda: _carta(g, cartas, 'resolve'), 1.4)
    yield 1.4
    yield g.mover(lambda: _carta(g, cartas, 'premiere'), 0.7)
    yield 0.35
    yield g.mover(lambda: _carta(g, cartas, 'mp4'), 0.9)
    yield g.esperar_voz(0.2)
    yield from g.decir('Solo uno va encendido: el de DaVinci Resolve se apaga solo')
    yield g.mover(lambda: _carta(g, cartas, 'premiere'), 1.0)
    yield 0.2
    g.clic()
    yield 1.0
    g.poster()
    yield g.mover(lambda: _carta(g, cartas, 'resolve'), 1.0)
    yield g.esperar_voz(0.3)
    yield from g.decir('Para volver, enciende otra vez el de DaVinci Resolve')
    yield g.esperar_voz(0.2)
    _pasos_de(p, 'premiere')
    _reposo(p)
    yield from _listo(g)
    yield g.mover(FUERA, 0.7)
    g.con_archivo(True)
    yield from g.decir('Suelta tu video y GO arma la secuencia: video, subtítulos y sonidos')
    yield g.mover(SOLTAR, 1.5)
    yield 0.1
    g.soltar_archivo(p.empezar)
    yield 0.9
    g.camara_a(CAM_GO, 1.1, aire=1.0)
    yield _trabajar(p, ['timeline', 'voz', 'ia', 'diseno', 'sfx', 'resolve'], 0.6)
    yield g.esperar_voz(0.1)
    _terminar(p, ver=False)                           # (en Premiere no hay botón de ver)
    yield from g.decir('Si Premiere está cerrado, CineCaptions lo abre solo')
    yield g.esperar_voz(0.2)
    g.camara_a(None, 1.0)
    yield 1.4


def g_sin_editores(g):
    """v5.82: sin DaVinci ni Premiere: GO graba los subtítulos en una copia MP4 del video."""
    p = _inicio(g)
    yield 0.4
    yield from g.decir('¿No usas editor de video? Abre los ajustes')
    yield from _engranaje(g)
    yield from _expandir(g)
    cartas = _de_clase(g.dlg, 'CartasGrandes')[0]
    yield g.esperar_voz(0.1)
    yield from g.decir('Enciende «Video sin editores»')
    yield g.mover(lambda: _carta(g, cartas, 'mp4'), 1.3)
    yield g.esperar_voz(-0.4)
    g.clic()
    yield 0.9
    g.poster()
    yield from g.decir('GO graba los subtítulos y los sonidos en una copia MP4 de tu video')
    yield g.mover(lambda: _carta(g, cartas, 'mp4'), 1.2)
    yield g.esperar_voz(-0.9)
    _pasos_de(p, 'mp4')
    _reposo(p)
    yield from _listo(g)
    yield g.mover(FUERA, 0.7)
    g.con_archivo(True)
    yield from g.decir('Suelta tu video y pulsa GO: no hace falta DaVinci ni Premiere')
    yield g.mover(SOLTAR, 1.4)
    yield 0.1
    g.soltar_archivo(p.empezar)
    yield 0.9
    g.camara_a(CAM_GO, 1.1, aire=1.0)
    yield _trabajar(p, ['timeline', 'voz', 'ia', 'diseno', 'sfx', 'resolve'], 0.6)
    yield g.esperar_voz(0.1)
    _terminar(p, ver=(M.tr('Abrir carpeta'), lambda *_a: None))
    yield from g.decir('Tu video con subtítulos queda junto al original')
    yield g.esperar_voz(0.2)
    g.camara_a(None, 1.0)
    yield 2.0


def g_interfaz(g):
    """v5.82: la escena de Inicio, el tamaño y el idioma (Ajustes › Apariencia)."""
    import go_vivo_ui
    v = g.v
    _inicio(g)
    antes = go_vivo_ui.guardada()
    g.despues.append(lambda: (ajustes_ui.guardar_prefs({'go_estilo': antes}), go_vivo_ui.montar(v)))
    yield 0.4
    yield from g.decir('El engranaje abre los ajustes rápidos')
    yield from _engranaje(g)
    yield from g.decir('«Expandir ajustes» los abre todos')
    yield from _expandir(g)
    dlg = g.dlg
    yield from _a_pestana(g, 1)
    una, otra = dlg._galeria.tarjetas[0], dlg._galeria.tarjetas[1]
    g.camara_a(QRectF(200, 72, 1040, 650), 1.0, aire=1.0)               # el rótulo y las dos primeras
    yield from g.decir('Pasa el ratón por una escena para verla en movimiento')
    yield g.mover(lambda: g.centro(una), 0.9)
    yield 1.0
    yield g.mover(lambda: g.centro(otra), 0.8)
    yield g.esperar_voz(0.6)
    yield from g.decir('Haz clic en la que más te guste')
    yield g.esperar_voz(-0.9)
    g.clic()
    yield 0.4
    g.poster()
    yield g.esperar_voz(0.6)
    g.camara_a(None, 0.9)
    barra = dlg.pila.currentWidget().verticalScrollBar()
    yield _desplazar(barra, barra.maximum(), 1400)
    combo = _de_clase(dlg, 'Combo')[-1]
    yield from g.decir('Pulsa «Aplicar»: el idioma y el tamaño se ven al reiniciar')
    yield g.mover(lambda: g.centro(combo), 0.9)
    yield 0.1
    g.clic()
    yield 0.6
    lista = combo.view()
    fila = lista.visualRect(combo.model().index(max(0, combo.currentIndex() + (1 if combo.currentIndex() + 1 < combo.count() else -1)), 0))
    donde = lista.viewport().mapToGlobal(fila.center()) - g.fuente.mapToGlobal(QPoint(0, 0))
    yield g.mover(QPointF(donde), 0.5)
    yield 0.15
    g.clic()
    yield 0.4
    yield g.mover(lambda: g.centro(dlg.aplicar_btn), 0.9)
    yield 0.1
    g.clic(real=False)                                # (de verdad reiniciaría el programa)
    yield g.esperar_voz(1.0)
    _cerrar_ajustes(g)


def g_ayuda(g):
    """v5.82: Ajustes › Ayuda: WhatsApp con el informe y, abajo, la versión y la licencia. Solo se señala."""
    _inicio(g)
    yield 0.4
    yield from g.decir('¿Algo no funciona? Abre Ayuda en los ajustes')
    yield from _engranaje(g)
    yield from _expandir(g)
    dlg = g.dlg
    yield from _a_pestana(g, 3)
    puerta = _de_clase(dlg, 'Puerta')[0]
    licencia_ = _de_clase(dlg, 'Boton')[0]
    yield g.esperar_voz(0.1)
    g.camara_a(QRectF(200, 72, 1040, 650), 1.0, aire=1.0)               # el rótulo entero y el panel, sin el muelle
    yield from g.decir('Escríbenos por WhatsApp: el informe de tu equipo va listo para enviar')
    yield g.mover(lambda: g.centro(puerta), 1.2)
    yield 0.6
    g.poster()
    yield g.esperar_voz(0.3)
    yield from g.decir('Y abajo ves tu versión y tu licencia')
    yield g.mover(lambda: QPointF(g.rect(puerta).center().x(), g.centro(licencia_).y() - 70), 1.0)
    yield 0.5
    yield g.mover(lambda: g.centro(licencia_), 0.9)
    yield g.esperar_voz(1.0)
    g.camara_a(None, 0.9)
    yield 1.0
    _cerrar_ajustes(g)
    yield 0.3


# La frase que se corrige: la segunda palabra se oyó mal. En inglés, con las mismas palabras en los mismos sitios.
PALABRAS = _t('Así ganamoz 10.000 euros en un mes con este truco que nadie te cuenta').split()
CORREGIDA = _t('ganamos')


def g_corrector(g):
    v = g.v
    palabras = [{'word': t, 'start': 0.6 + i * 0.38, 'end': 0.6 + i * 0.38 + 0.33} for i, t in enumerate(PALABRAS)]
    ed = M.WordTagWindow(v, palabras, [None] * len(palabras), 'zz_tutorial_guia', idioma=IDIOMA_UI)
    v._editor = ed
    v._editor_vacio.hide()
    v._editor_capa.addWidget(ed, 1)

    def quitar():
        v._editor = None
        ed.hide()
        v._editor_capa.removeWidget(ed)
        ed.setParent(None)
        ed.deleteLater()
        v._editor_vacio.show()
    g.despues.append(quitar)
    v.ir_a('editor', animar=False)
    yield 0.6
    esc = _de_clase(ed, 'Escena')[0]
    lienzo = _de_clase(ed, 'LienzoPalabras')[0]

    def palabra(i):
        x0, y0, x1, y1 = lienzo._cajas[i]
        return _en(g, lienzo, QRectF(x0, y0, x1 - x0, y1 - y0))

    def pincel(nombre):
        return g.centro(esc.muelle.fila[list(ed.brush_btn._value_list).index(M.tr(nombre))])
    yield from g.decir('Después de GO, tus palabras aparecen aquí')
    yield g.mover(lambda: palabra(3) + QPointF(0, 60), 1.4)
    yield g.esperar_voz(0.2)
    g.camara_a(QRectF(30, 84, 870, 806), 1.0, aire=1.0)                 # las palabras y, abajo, los pinceles
    yield from g.decir('Elige un pincel: Principal es la palabra grande')
    yield g.mover(lambda: pincel('Principal'), 1.2)
    yield 0.3
    g.clic()
    yield g.esperar_voz(0.1)
    yield from g.decir('Toca una palabra para marcarla')
    yield g.mover(lambda: palabra(2), 0.9)
    yield 0.2
    g.clic()
    yield 0.4
    yield g.mover(lambda: palabra(3), 0.5)
    g.clic()
    yield g.esperar_voz(0.3)
    yield from g.decir('Arriba es el texto pequeño de encima')
    yield g.mover(lambda: pincel('Arriba'), 1.0)
    yield 0.2
    g.clic()
    yield 0.4
    yield g.mover(lambda: palabra(0), 0.9)
    yield 0.2
    g.clic()
    yield 0.4
    g.poster()
    yield g.esperar_voz(0.3)
    g.camara_a(QRectF(40, 92, 836, 522), 1.0, aire=1.0)                 # corregir lo que se oyó mal: doble clic y escribir
    yield from g.decir('Con doble clic corriges lo que se oyó mal')
    yield g.mover(lambda: palabra(1), 1.0)
    yield 0.3
    g.clic(doble=True)
    yield 0.9
    dlg = next((tw for tw in g.ventanas_encima() if tw.windowTitle() == M.tr('Editar palabra')), None)
    if dlg is not None:
        chip = por_texto(dlg, CORREGIDA)                                # «¿Querías decir?» → la sugerencia
        if chip is not None:
            yield g.mover(lambda: g.a_fuente(chip), 0.8)
            yield 0.3
            g.clic()
        else:
            entrada = next((e for e in dlg.findChildren(QLineEdit) if e.isVisible()), None)
            if entrada is not None:
                yield g.mover(lambda: g.a_fuente(entrada), 0.7)
                g.clic()
                yield 0.2                                               # (el clic va en diferido: seleccionar DESPUÉS, si no escribe al final)
                entrada.selectAll()
                yield g.teclear(CORREGIDA, entrada, 80)
                yield 0.4
                g.tecla(Qt.Key.Key_Return, entrada)
    yield g.esperar_voz(0.3)
    yield from g.decir('Y listo: palabra corregida')
    yield g.mover(lambda: palabra(1) + QPointF(30, 70), 0.8)
    yield g.esperar_voz(0.4)
    g.camara_a(None, 1.0)
    yield 1.4


def g_efectos(g):
    v = g.v
    v.ir_a('efectos', animar=False)
    yield 0.8
    pag = v._efectos_widget
    e = pag.escena
    yield from g.decir('Aquí eliges los efectos que GO pone solo')
    yield g.mover(lambda: _pieza(g, e.video), 1.5)
    yield g.esperar_voz(0.2)
    yield from g.decir('El gancho del inicio es el primer segundo de tu video')
    yield g.mover(lambda: _pieza(g, pag._teclas['gancho']), 1.1)
    yield 0.2
    g.clic()
    yield g.esperar_voz(0.2)
    yield from g.decir('Toca una tarjeta para elegirla')
    carta = e.cartas[4]                               # (arriba, la primera de la derecha)
    yield g.mover(lambda: _pieza(g, carta), 1.1)
    yield 0.4
    g.clic()
    yield 1.4
    g.poster()
    yield g.esperar_voz(0.3)
    yield from g.decir('Apágalo o enciéndelo con su interruptor')
    g.camara_a(QRectF(380, 200, 680, 520), 1.0, aire=1.0)
    yield g.mover(lambda: _pieza(g, pag._sw), 1.0)
    yield 0.3
    g.clic()
    yield 1.1
    g.clic()
    yield g.esperar_voz(0.4)
    g.camara_a(None, 0.9)
    yield from g.decir('Más abajo: captions detrás de ti, emojis y más')
    yield g.mover(lambda: _pieza(g, pag._teclas['detras']), 1.0)
    yield 0.2
    g.clic()
    yield 1.6
    yield g.mover(lambda: _pieza(g, pag._teclas['emoji']), 0.5)
    yield 0.2
    g.clic()
    yield g.esperar_voz(0.6)
    yield from g.decir('GO aplica solo lo que elijas')
    yield g.mover(lambda: _pieza(g, e.video), 1.0)
    yield g.esperar_voz(0.9)


def g_ajustes(g):
    """Los ajustes, pestaña por pestaña. Se graba el ÚLTIMO: en Tutoriales salen las miniaturas de los demás."""
    _inicio(g)
    yield 0.4
    yield from g.decir('El engranaje abre los ajustes rápidos')
    yield from _engranaje(g)
    yield from g.decir('«Expandir ajustes» los abre todos')
    yield from _expandir(g)
    dlg = g.dlg
    cartas = _de_clase(dlg, 'CartasGrandes')[0]
    yield g.esperar_voz(0.1)
    yield from g.decir('En General eliges con qué trabaja GO: Resolve, Premiere o solo el video')
    yield g.mover(lambda: _carta(g, cartas, 'resolve'), 1.4)
    yield 1.4
    yield g.mover(lambda: _carta(g, cartas, 'premiere'), 0.7)
    yield 0.35
    yield g.mover(lambda: _carta(g, cartas, 'mp4'), 0.9)
    yield g.esperar_voz(0.1)
    yield from _a_pestana(g, 1)
    yield from g.decir('En los ajustes, el idioma, el fondo y la escena de Inicio')
    barra = dlg.pila.currentWidget().verticalScrollBar()
    yield g.mover(lambda: g.centro(dlg._galeria.tarjetas[0]), 0.8)
    yield 0.4
    yield _desplazar(barra, barra.maximum(), 1500)
    yield g.mover(lambda: g.centro(_de_clase(dlg, 'BotonIdioma')[0]), 0.7)
    yield g.esperar_voz(0.4)
    yield from _a_pestana(g, 2)
    yield from g.decir('En Tutoriales están todos estos videos')
    filas = dlg._tut_filas
    yield g.mover(lambda: g.centro(filas[0]), 0.9)
    yield 0.2
    g.poster()
    yield g.mover(lambda: g.centro(filas[3]), 1.0)
    yield g.esperar_voz(0.2)
    barra2 = dlg.pila.currentWidget().verticalScrollBar()
    yield _desplazar(barra2, barra2.maximum(), 900)
    yield from g.decir('Y aquí apagas o enciendes esta guía')
    yield g.mover(lambda: g.centro(dlg._tut_interruptor), 1.0)
    yield 0.2
    g.clic()
    yield 1.0
    g.clic()
    yield g.esperar_voz(0.9)
    _cerrar_ajustes(g)


GUIONES = {'inicio': g_inicio, 'estilo': g_estilo, 'crea': g_crea, 'corrector': g_corrector, 'efectos': g_efectos,
           'probar': g_probar, 'premiere': g_premiere, 'sin_editores': g_sin_editores, 'ayuda': g_ayuda, 'interfaz': g_interfaz,
           'ajustes': g_ajustes}


def grabar(v, ident, salida):
    print(f'· {ident}…', flush=True)
    _PREFS_MEM.clear()                                # v5.82: lo que un video cambió no se arrastra al siguiente
    _PREFS_MEM.update(go_premiere=False, go_salida_mp4=False)      # v6.15: todos empiezan con Resolve, use lo que use quien graba
    for c in (tutoriales._CARPETAS, tutoriales._DURACIONES, tutoriales._SUBTITULOS):       # (la lista de Tutoriales, con lo grabado hasta ahora)
        c.clear()
    graba = Grabadora(salida / f'{ident}.mp4', salida / f'{ident}.jpg', ui.ACCENT_CLARO)
    g = Guion(v, graba)
    gen = GUIONES[ident](g)
    fin = {'listo': False}

    def acabar(motivo=None):
        if fin['listo']:
            return
        if motivo:
            print(f'  {ident}: {motivo}', flush=True)
        g.parar()
        fin['listo'] = True
        for tw in g.ventanas_encima():                # nada abierto (una ventana con exec() dejaría el bucle de fuera parado)
            try:
                tw.close()
            except Exception:
                pass

    def avanzar():
        if fin['listo']:
            return
        try:
            espera = next(gen)
        except StopIteration:
            acabar()
            return
        except Exception:
            import traceback
            traceback.print_exc()
            acabar('el guion falló')
            return
        QTimer.singleShot(max(1, int(float(espera or 0) * 1000)), avanzar)
    primera = next(gen)                               # v6.15: lo que el guion prepara antes de su primera espera va SIN grabar (abrir el Corrector la
    g.empezar()                                       # primera vez son 0,7 s con la ventana parada)
    QTimer.singleShot(max(1, int(float(primera or 0) * 1000)), avanzar)
    QTimer.singleShot(90000, lambda: acabar('el guion no terminó en 90 s: se corta'))
    while not fin['listo']:
        app.processEvents()
        time.sleep(0.002)
    t = time.perf_counter() - g.t0
    graba.terminar()
    for fn in g.despues:                              # v5.82: deshacer lo del guion, ya sin grabar
        try:
            fn()
        except Exception:
            pass
    for _ in range(30):
        app.processEvents()
        time.sleep(0.01)
    print(f'  {ident}: {t:.1f} s, {graba.cuadros} cuadros' + (f'  FALLO {graba.fallo}' if graba.fallo else ''), flush=True)
    if g.tirones:
        print(f'  {ident}: tirones (segundo, cuánto) ' + ' '.join(f'{a}:{b}' for a, b in g.tirones), flush=True)
    if not graba.fallo and not graba.jpg.is_file():   # v5.82: el guion no marcó miniatura: un cuadro a un tercio del video
        try:
            import av
            with av.open(str(graba.mp4)) as c:
                s = c.streams.video[0]
                objetivo = graba.cuadros / float(FPS) / 3.0
                for fr in c.decode(s):
                    if float(fr.pts * s.time_base) >= objetivo:
                        fr.to_image().save(str(graba.jpg), quality=86)
                        break
        except Exception:
            pass
    if not graba.fallo:                               # la duración de cada video (la lista de Ajustes › Tutoriales la enseña sin abrir el mp4)
        import json
        ruta = salida / 'duraciones.json'
        try:
            d = json.loads(ruta.read_text(encoding='utf-8'))
        except Exception:
            d = {}
        d[ident] = round(graba.cuadros / float(FPS), 2)
        ruta.write_text(json.dumps(dict(sorted(d.items())), ensure_ascii=False, indent=1), encoding='utf-8')
        # los subtítulos: cada frase desde que el guion la marcó hasta la siguiente (o casi el final); en español, se traducen al pintarse
        fin_v = graba.cuadros / float(FPS)
        marcas = sorted(g.subs)
        cues = []
        for i, (t0, frase) in enumerate(marcas):
            t1 = marcas[i + 1][0] if i + 1 < len(marcas) else fin_v - 0.25
            if frase and t1 - t0 >= 0.6:
                cues.append([round(t0, 2), round(t1, 2), frase])
        ruta = salida / 'subtitulos.json'
        try:
            s = json.loads(ruta.read_text(encoding='utf-8'))
        except Exception:
            s = {}
        s[ident] = cues
        ruta.write_text(json.dumps(dict(sorted(s.items())), ensure_ascii=False, indent=1), encoding='utf-8')
        try:                                          # v5.82: la locución de cada idioma
            hechos = montar_voz(ident, sorted(g.voces), fin_v, salida)
            if hechos:
                print(f'  {ident}: voz en {", ".join(hechos)}', flush=True)
        except Exception:
            import traceback
            traceback.print_exc()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--idioma-ui', default='es', help='v5.83: el idioma de la interfaz grabada (en → 2_recursos/tutoriales/en/, con su voz)')
    ap.add_argument('--salida', help='de fábrica, 2_recursos/tutoriales (español) o 2_recursos/tutoriales/<idioma>')
    ap.add_argument('--voz', default='el_andre', help='la voz de voz_tutoriales.py (su índice de frases): ElevenLabs «Andre», la que viaja')
    ap.add_argument('--voz-idiomas', help='los idiomas con locución (el guion espera a la frase más larga de todos); de fábrica, el de la interfaz')
    ap.add_argument('--cache', help='la carpeta de las frases (voz_tutoriales.py --cache); de fábrica, ~/.cache/cinecaptions_tts')
    a = ap.parse_args()
    ids = a.ids or list(GUIONES)
    salida = Path(a.salida) if a.salida else (tutoriales.carpeta() if IDIOMA_UI == 'es' else tutoriales.carpeta() / IDIOMA_UI)
    salida.mkdir(parents=True, exist_ok=True)
    if a.salida:
        tutoriales.carpeta = lambda: salida           # v6.15: Ajustes › Tutoriales enseña los que se están grabando, no los del programa
    import i18n
    print(f'interfaz en «{i18n.idioma()}» → {salida}', flush=True)
    cargar_voz(a.voz, [x.strip() for x in (a.voz_idiomas or IDIOMA_UI).split(',') if x.strip()], a.cache)
    v = M.SubtitleApp()
    v._guardar_preferencias = lambda *a, **k: None
    # v6.15: un clic de verdad en GO lo hunde, pero no arranca nada; y la animación no saca fotogramas del video ni del timeline de quien graba
    import go_vivo_ui
    go_vivo_ui.foto_del_timeline = go_vivo_ui._guardar_primero = lambda *a, **k: None
    v.go_panel.video_actual = v.go_panel.bloques_hechos = None
    v.go_panel.go.disconnect()
    v._emojis_anim_anotado = True
    v.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    v.resize(ANCHO_V, ALTO_V)
    v.show()
    v.isActiveWindow = lambda: True
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 6:
        app.processEvents()
        time.sleep(0.005)
    try:
        for ident in ids:
            grabar(v, ident, salida)
    finally:
        cambiados = _devolver_datos(COPIA, FIRMAS)
        print('datos del usuario devueltos:' if cambiados else 'datos del usuario: sin cambios', ', '.join(cambiados), flush=True)
        shutil.rmtree(TMP, ignore_errors=True)
    os._exit(0)


if __name__ == '__main__':
    main()
