# CineCaptions · By Cinema Productions
# 1_codigo/go_ligero.py — v6.14: el GO de cada apariencia sin tarjeta gráfica: su fondo y las piezas de su piel, movidos con QPainter.
"""
Cuando el equipo no tiene OpenGL 3.3 o el motor de go_vivo se rinde, Inicio no puede volver al astrolabio oscuro: con la apariencia puesta sería un parche negro. Aquí está la
versión ligera de las diez: el lienzo y las piezas flotantes de fondos_apariencia y el GO de su piel (pieles: cupula en reposo, pedestal + titulo con el % al trabajar, cargando
debajo). VistaLigera habla igual que go_vivo_ui.VistaViva: PanelGo no nota la diferencia. Los pasos, la espera y el final los lleva el mismo Guion.

Barato: cada pieza se dibuja en una imagen y lo que se mueve en cada cuadro es la imagen (respirar, botar, hundirse). La imagen se rehace unas pocas veces por segundo, para que siga
viva lo que la piel anima sola (`e.t`): menos cuanto más le cueste. Solo se repinta lo que cambia de sitio. A 24 cuadros por segundo, y parada si no se ve.
"""
import math
import time

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPixmap, QRegion
from PySide6.QtWidgets import QWidget

import apariencias
import fondos_apariencia as F
import movimiento as mov
import qt_kit as ui
import vestido
from pieles.base import Estado

FPS = 24
SUAVE = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.SmoothPixmapTransform
AIRE = 0.24                                                # lo que las piezas grandes se salen de su cuadro, en partes de su lado


def de_animacion(clave):
    """La apariencia que lleva esa animación."""
    return next(a for a in apariencias.TODAS.values() if a.animacion == clave)


def _golpe(x, fuerza=1.0, rapido=8.0):
    """Un bote que se apaga: 1 en x = 0."""
    return fuerza * math.exp(-rapido * x) * math.cos(x * 20.0) if 0.0 <= x < 1.2 else 0.0


class VistaLigera(QWidget):
    rendida = Signal(str)                                   # (la misma API que VistaViva; esta no se rinde)
    en_final = Signal()

    def __init__(self, clave, padre, antes=None):
        """`antes`: lo que se estaba viendo (QPixmap); la vista entra fundiendo sobre ello."""
        super().__init__(padre)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        import pieles
        from go_vivo.motor import Guion
        self.clave, self.a = clave, de_animacion(clave)
        self.piel, self.m = pieles.piel(self.a.clave), F.MOTIVOS.get(self.a.motivo, F.Motivo)(self.a)
        self.guion = Guion([ui.tr('Listo')])
        self.hace, self.paso_go = 'reposo', ''
        self._antes, self._entra = antes, -1.0
        self._t0, self._quieta = time.perf_counter(), None    # el reloj, que se para con ella
        self._estampas, self._lienzo, self._pedido, self._piezas = {}, None, None, None
        self._e, self._sucio, self._foto, self._foto_t = None, QRegion(), None, 0.0
        self._encima, self._final_dicho, self._k, self._k_t = 0.0, False, -1, -9.0
        self._con_foto, self._desde = False, 0.0
        self.ms, self._hechas = 0.0, 0                      # lo que cuesta pintar un cuadro · estampas dibujadas en este
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)
        self._reloj.setInterval(1000 // FPS)
        self._reloj.timeout.connect(self._tic)
        self._mira = QTimer(self)
        self._mira.setInterval(300)
        self._mira.timeout.connect(self._politica)
        self._tic()

    # -- lo que cuenta PanelGo ------------------------------------------------------------------------------------------------------------
    def empezar(self):
        self.hace, self.paso_go, self._final_dicho, self._k = 'trabaja', '', False, -1
        self._con_foto, self._desde, self._foto = False, time.time(), None
        self.guion.empezar()
        self._politica()

    def paso(self, clave):
        self.paso_go = clave
        self.guion.paso(clave)
        if clave == 'voz' and not self._con_foto:           # GO desde el timeline de Resolve: el clip ya se conoce
            import go_vivo_ui
            desde = self._desde
            ui.correr_en_hilo(self, lambda: go_vivo_ui.foto_del_timeline(desde), lambda im, _e: self.foto(im) if ui.vivo(self) and self._desde == desde else None)
        self._politica()

    def avance(self, f):
        self.guion.avance(f)

    def terminar(self, ok):
        self.hace = 'final' if ok else 'error'
        self.guion.terminar(bool(ok))
        self._politica()

    def reposo(self):
        if self.hace != 'reposo':
            self.hace, self.paso_go = 'reposo', ''
            self.guion.reposo()
            self._politica()

    def foto(self, im):
        """(desde cualquier hilo) El fotograma del usuario."""
        if im is not None and not im.isNull():
            self._con_foto, self._foto = True, im.copy()

    def palabras(self, lista):
        if lista:
            self.guion.palabras = [str(x) for x in lista][:4]

    def encima(self, si):
        self.guion.encima = 1.0 if si else 0.0

    def heredar(self, ordenes, palabras, foto):
        """El motor se ha rendido en mitad de un GO: lo que ya había pasado no se cuenta otra vez, se sigue por donde iba."""
        for orden, datos in ordenes:
            if orden in ('paso', 'avance'):
                getattr(self.guion, orden)(*datos)
        self.palabras(palabras)
        self.foto(foto)
        for _ in range(80):
            self._t0 -= 0.1
            self._estado()

    def camino(self, w, h):
        """Dónde se pulsa."""
        c, r = QPainterPath(), self._sitio(w, h)
        c.addEllipse(r)
        return c

    def instantanea(self):
        return self.grab()

    def cerrar(self):
        self._mira.stop()
        self._reloj.stop()
        self.hide()
        self.deleteLater()

    # -- el ritmo -------------------------------------------------------------------------------------------------------------------------
    def _politica(self):
        import go_vivo_ui
        anda = self.isVisible() and not go_vivo_ui.tapada(self) and not mov.quieto()
        if anda != self._reloj.isActive():
            if anda:
                if self._quieta is not None:                # (sigue donde estaba)
                    self._t0 += time.perf_counter() - self._quieta
                    self._quieta = None
                self._reloj.start()
            else:
                self._quieta = time.perf_counter()
                self._reloj.stop()
        if not anda and self.isVisible() and mov.quieto():  # animaciones apagadas: un cuadro quieto por estado
            for _ in range(24):
                self._t0 -= 0.05
                self._estado()
            self._quieta = time.perf_counter()
            self._avisar_final()
            self.update()

    def showEvent(self, e):
        super().showEvent(e)
        self._mira.start()
        self._politica()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._mira.stop()
        self._politica()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._estampas.clear()
        self._piezas = None
        self._pedir_lienzo()

    def _estado(self):
        t = (self._quieta if self._quieta is not None else time.perf_counter()) - self._t0
        e = self._e = self.guion.estado(t)
        e['ligera'] = t
        if e['modo'] == 'trabaja' and e['k'] != self._k and e['clic'] > 0.5:
            self._k, self._k_t = e['k'], t
        self._encima = e['encima']
        return e

    def _avisar_final(self):
        if self._e['modo'] == 'final' and self.hace == 'final' and not self._final_dicho:
            self._final_dicho = True
            self.en_final.emit()

    def _tic(self):
        e = self._estado()
        self._avisar_final()
        if not self.isVisible():
            return
        if self._entra != 1.0:
            self.update()
            return
        ahora = self._ocupa(e)
        self.update(ahora.united(self._sucio))
        self._sucio = ahora
        self._adelantar(e)

    def _adelantar(self, e):
        """Una estampa por cuadro de las que van a hacer falta: que ni el clic, ni una palabra nueva ni el final esperen por ellas."""
        d, t = self._sitio().width(), e['ligera']
        self._hechas = 0
        if t < 1.0 or not d:
            return
        pal = [str(x) for x in e['palabras'] if str(x).strip()][:4]
        ancho = min(self.width() * 0.62, d * 1.7)
        cosas = [lambda: self._pedestal(t, d), lambda: self._rotulo('0%', d * 0.40, d * 1.02)]
        if e['modo'] == 'trabaja':
            cosas = [lambda: self._rotulo(f"{min(100, e['pct'] + 1)}%", d * 0.40, d * 1.02), lambda: self._rotulo('100%', d * 0.40, d * 1.02), lambda: self._marco(d)]
            cosas += [lambda x=x: self._rotulo(x, d * 0.17, d * 0.62) for x in pal if len(pal) > 1]
            cosas += [lambda x=x: self._rotulo(x, d * 0.17, ancho / (len(pal) - 1)) for x in pal[:-1]] + [lambda x=x: self._rotulo(x, d * 0.31, ancho) for x in pal[-1:]]
        for f in cosas:
            f()
            if self._hechas:
                break

    # -- medidas --------------------------------------------------------------------------------------------------------------------------
    def _sitio(self, w=None, h=None):
        """El cuadro del GO: mide lo mismo que el de las animaciones grandes (un círculo de radio 230 en un alto de 1080), algo mayor porque aquí es el único protagonista."""
        w, h = w or self.width(), h or self.height()
        d = min(h * 0.50, w * 0.42)
        return QRectF(w / 2 - d / 2, h / 2 - d * 0.52, d, d)

    def _ocupa(self, e):
        """Lo que puede haber cambiado desde el cuadro anterior."""
        r = self._sitio()
        d = r.width()
        q = QRegion(r.adjusted(-d * AIRE, -d * AIRE, d * AIRE, d * AIRE).toAlignedRect())
        if e['modo'] == 'trabaja':
            for _txt, c, _s, _g in self._voces(e, r, e['ligera']):
                q = q.united(QRectF(c.x() - d * 0.44, c.y() - d * 0.20, d * 0.88, d * 0.40).toAlignedRect())
        elif e['modo'] == 'final':
            q = q.united(QRectF(r.center().x() - d * 1.0, r.center().y() - d * 0.1, d * 2.0, d * 0.62).toAlignedRect())
        elif e['modo'] == 'error':                          # (la cifra que se cae)
            q = q.united(QRectF(r.x() - d * 0.2, r.y(), d * 1.4, self.height() - r.y()).toAlignedRect())
        if self._piezas:
            for z in self._piezas:
                q = q.united(z.caja)
        return q

    def _letra(self, px, txt=''):
        """La de los títulos de esta apariencia (aunque la ventana lleve otra puesta), o la de siempre si no tiene esos signos."""
        f = None
        if self.a.letra in vestido._LETRAS:
            archivo, nombre = vestido.letra_que_hay(self.a.letra)
            if nombre not in QFontDatabase.families():
                from sfx_rules import base_recursos
                QFontDatabase.addApplicationFont(str(base_recursos() / 'go_vivo' / archivo))
            f = QFont(nombre)
            f.setWeight(QFont.Weight(400 if self.a.letra in vestido._SOLO_GRANDE else 600 if nombre == 'Poppins' else 700))
            f.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)
            m = QFontMetricsF(f)
            if not all(m.inFontUcs4(ord(c)) for c in txt if not c.isspace()):
                f = None
        if f is None:
            f = ui.fuente(20, peso='extra')
        f.setPixelSize(max(8, int(px)))
        return f

    # -- las estampas: cada pieza de la piel en una imagen ----------------------------------------------------------------------------------
    def _estampa(self, clave, w, h, pinta, vive=False, aire=None):
        """QPixmap de w × h (más `aire` por cada lado) con lo que dibuje pinta(p, r). `vive`: se rehace de vez en cuando, según lo que cueste (nunca más del 6 % del tiempo)."""
        aire = AIRE * min(w, h) if aire is None else aire
        t = self._e['ligera']
        q = self._estampas.get(clave)
        if q is not None and (not vive or t < q[1] or self._hechas):            # (nunca dos en el mismo cuadro)
            return q[0], aire
        self._hechas += 1
        dpr, a = self.devicePixelRatioF(), time.perf_counter()
        pm = QPixmap(QSize(int((w + 2 * aire) * dpr) + 1, int((h + 2 * aire) * dpr) + 1))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHints(SUAVE)
        pinta(p, QRectF(aire, aire, w, h))
        p.end()
        if clave[0] == 'r' and clave[1].endswith('%'):      # (los % ya pasados no vuelven)
            for vieja in [k for k in self._estampas if k[0] == 'r' and k[1].endswith('%') and k[1] != '100%'][:-3]:
                del self._estampas[vieja]
        self._estampas[clave] = (pm, t + max(0.10, (time.perf_counter() - a) * 16.0))
        return pm, aire

    def _poner(self, p, estampa, centro, s=1.0, sy=None, op=1.0, giro=0.0):
        pm, _aire = estampa
        if s <= 0.01 or op <= 0.01:
            return
        w, h = pm.width() / pm.devicePixelRatio(), pm.height() / pm.devicePixelRatio()
        p.save()
        p.setOpacity(op)
        p.translate(centro)
        if giro:
            p.rotate(giro)
        if abs(s - 1) > 0.0015 or sy is not None:
            p.scale(s, s if sy is None else sy)
        p.drawPixmap(QPointF(-w / 2, -h / 2), pm)
        p.restore()

    def _rotulo(self, txt, px, ancho):
        """Una palabra o el %, con el título de la piel, sin pasar de `ancho`."""
        f = self._letra(px, txt)
        f.setPixelSize(max(8, int(px * min(1.0, ancho / max(1.0, QFontMetricsF(f).horizontalAdvance(txt))))))
        w, h = QFontMetricsF(f).horizontalAdvance(txt), f.pixelSize() * 1.1
        return self._estampa(('r', txt, f.pixelSize()), w, h, lambda p, r: self.piel.titulo(p, r, txt, f, Estado(t=0.0, nivel=0)), aire=f.pixelSize() * 0.45)

    # -- el fondo -------------------------------------------------------------------------------------------------------------------------
    def _pedir_lienzo(self):
        w, h, dpr = self.width(), self.height(), self.devicePixelRatioF()
        if w < 8 or h < 8:
            return
        clave = self._pedido = (w, h, dpr)
        ui.correr_en_hilo(self, lambda: F._componer(self.m, w, h, dpr, ''), lambda im, _e: self._tener_lienzo(clave, im))

    def _tener_lienzo(self, clave, im):
        if clave == self._pedido and im is not None:
            self._lienzo = QPixmap.fromImage(im)
            self._lienzo.setDevicePixelRatio(clave[2])
            self.update()

    def _poblar(self):
        """Las piezas flotantes del fondo, repartidas por lo que deja libre el GO, el menú y los botones de abajo."""
        w, h, r = self.width(), self.height(), self._sitio()
        d, esc = r.width(), min(1.25, h / 860.0)
        self._piezas = self.m.piezas(self.devicePixelRatioF())
        lleno = [(r.x() - d * 0.12, r.y() - d * 0.12, r.right() + d * 0.12, r.bottom() + d * 0.12), (w * 0.22, 0, w * 0.78, h * 0.11), (w * 0.2, h * 0.80, w * 0.8, h)]
        self._lleno = lleno
        for z, donde in zip(self._piezas, F.repartir(self._piezas, 'inicio', lleno, w, h, esc)):
            z.colocar(donde, -99.0)

    def _pintar_piezas(self, p, t, zona, fuera):
        """`fuera` 0..1: mientras trabaja se encogen hasta irse; con el final, vuelven."""
        w, h = self.width(), self.height()
        esc = min(1.25, h / 860.0)
        for z in self._piezas:
            e = z.estado(t, w, h, esc)
            e = e if z.fija else F.despejar(e, z, self._lleno, w, h)
            z.caja = z.rect(e)
            if zona.intersects(z.caja):
                z.pintar(p, e[:3] + (e[3] * (1 - fuera), e[4]))

    # -- pintar ---------------------------------------------------------------------------------------------------------------------------
    def paintEvent(self, ev):
        a, self._hechas = time.perf_counter(), 0
        p = QPainter(self)
        p.setRenderHints(SUAVE)
        if self._entra != 1.0:
            if self._entra < 0 and self._lienzo is not None:
                self._entra = 0.0
                self._entro = a
            self._entra = min(1.0, (a - self._entro) / 0.35) if self._entra >= 0 else -1.0
        if self._lienzo is None and self._antes is not None:                    # (el lienzo se está componiendo: sigue lo que había)
            p.drawPixmap(self.rect(), self._antes)
            p.end()
            return
        self._escena(p, ev.region())
        if self._antes is not None:
            if self._entra < 1.0:
                p.setOpacity(1.0 - mov.suave(self._entra))
                p.drawPixmap(self.rect(), self._antes)
            else:
                self._antes = None
        p.end()
        self.ms = (time.perf_counter() - a) * 1000.0

    def _escena(self, p, zona):
        e = self._e
        t = e['ligera']
        if self._lienzo is None:
            g, cs = QLinearGradient(0, 0, 0, self.height()), self.a.fondo_de('')
            for i, c in enumerate(cs):
                g.setColorAt(i / max(1, len(cs) - 1), QColor(c))
            p.fillRect(self.rect(), g)
        else:
            d = self._lienzo.devicePixelRatio()
            for q in zona:
                p.drawPixmap(QRectF(q), self._lienzo, QRectF(q.x() * d, q.y() * d, q.width() * d, q.height() * d))
        if self._piezas is None:
            self._poblar()
        fuera = 0.0 if e['modo'] == 'reposo' else 1 - mov.suave((e['fin'] - 0.5) / 0.6) if e['modo'] == 'final' else mov.suave(e['clic'] / 0.45)
        self._pintar_piezas(p, t, zona, fuera)
        r = self._sitio()
        if e['modo'] == 'reposo' or 0 <= e['clic'] < 0.13:
            self._reposo(p, e, r, t)
        elif e['modo'] == 'final':
            self._final(p, e, r, t)
        else:
            self._trabajo(p, e, r, t)
        u = e['clic'] / self.piel.DUR_GOLPE
        if 0 <= u < 1:                                      # el estallido del clic
            self.piel.golpe(p, r.center(), u, r.width() * 0.62, 3)

    def _reposo(self, p, e, r, t):
        d, clic = r.width(), e['clic']
        hunde = mov.lim(clic / 0.07) if clic >= 0 else 0.0
        en = round(self._encima * 2) / 2
        hu = round(hunde * 2) / 2
        f = self._letra(d * 0.39, 'GO')
        q = self._estampa(('cupula', en, hu), d, d, lambda l, z: self.piel.cupula(l, z, Estado(t=t, encima=en, pulsado=hu, nivel=0, tipo='primario'), ['GO'], f), vive=not hunde)
        s = 1 + 0.013 * math.sin(t * 2.1) + 0.045 * self._encima - 0.07 * hunde
        self._poner(p, q, r.center() + QPointF(0, d * 0.006 * math.sin(t * 2.1 + 0.6)), s, s * (1 - 0.03 * hunde))

    def _base(self, p, e, r, t, s=1.0, sy=None, op=1.0, giro=0.0):
        d = r.width()
        self._poner(p, self._pedestal(t, d, e['modo'] != 'error'), r.center(), s, sy, op, giro)

    def _pedestal(self, t, d, vive=False):
        return self._estampa(('pedestal',), d, d, lambda l, z: self.piel.pedestal(l, z, Estado(t=t, nivel=0)), vive=vive)

    def _apagado(self, t, d):
        def gris(p, r):
            pm, aire = self._pedestal(t, d)
            im = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            g = im.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            q = QPainter(g)
            q.fillRect(g.rect(), QColor(40, 40, 60, 70))
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            q.drawImage(QRectF(g.rect()), im, QRectF(im.rect()))
            q.end()
            p.drawImage(QRectF(r.x() - aire, r.y() - aire, g.width() / pm.devicePixelRatio(), g.height() / pm.devicePixelRatio()), g, QRectF(g.rect()))
        return self._estampa(('apagado',), d, d, gris)

    def _marco(self, d):
        """El fotograma del usuario con el marco de la piel; None si no hay."""
        foto = self._foto
        if foto is None:
            return None
        h = d * 1.10
        return self._estampa(('foto', foto.cacheKey()), h * 9 / 16, h, lambda l, z: self._retrato(l, z, foto))

    def _trabajo(self, p, e, r, t):
        d, c, er = r.width(), r.center(), e['error']
        mal = mov.suave(er / 0.5) if er >= 0 else 0.0
        nace = mov.bota((e['clic'] - 0.13) / 0.55)
        paso = _golpe(t - self._k_t, 0.055)
        tiembla = d * 0.03 * math.exp(-er * 7) * math.sin(er * 60) if er >= 0 else 0.0
        z = r.translated(tiembla, d * 0.02 * mal)
        self._base(p, e, z, t, (0.80 + 0.20 * nace) * (1 + paso) * (1 - 0.06 * mal), giro=-5 * mal)
        if mal > 0.01:                                      # se queda sin color
            self._poner(p, self._apagado(t, d), z.center(), 1 - 0.06 * mal, op=mal, giro=-5 * mal)
        c = z.center()
        # la cifra, que bota en cada paso; al fallar, se cae y queda la admiración
        if mal < 1:
            y = d * 2.6 * max(0.0, er - 0.08) ** 2 if er >= 0 else 0.0
            self._poner(p, self._rotulo(f"{e['pct']}%", d * 0.40, d * 1.02), c + QPointF(0, y), nace * (1 + 1.6 * paso + 0.02 * e['voz'] * e['trab']), op=1 - mal, giro=40 * mal)
        if er >= 0:
            self._poner(p, self._rotulo('!', d * 0.55, d), c, mov.bota((er - 0.18) / 0.5))
            return
        for txt, sitio, s, giro in self._voces(e, r, t):
            self._poner(p, self._rotulo(txt, d * 0.17, d * 0.62), sitio, s, giro=giro)
        # debajo, el dibujito del paso en curso y la barra de la piel
        entra = mov.sale((e['clic'] - 0.45) / 0.4)
        if entra > 0.02:
            import go_motions
            p.save()
            p.setOpacity(entra)
            q = QRectF(c.x() - d * 0.46, r.bottom() + d * 0.06, d * 0.92, d * 0.13)
            self.piel.cargando(p, q, Estado(t=t, nivel=0), e['prog'])
            u = t - self._k_t
            k = mov.bota(u / 0.5)
            w, h = d * 0.62 * k, d * 0.20 * k
            go_motions.pictograma(p, e['clave'], QRectF(c.x() - w / 2, r.y() - d * 0.155 - h / 2, w, h), max(0.0, u), QColor(self.a.sobre_fondo))
            p.restore()

    def _voces(self, e, r, t):
        """[(palabra, dónde, escala, giro)]: las del video van saliendo a un lado y a otro mientras la voz suena (cuando ya se saben)."""
        pal, sale = e['palabras'], []
        d, w, dura = r.width(), self.width(), 1.15
        lado = (w - d * 1.12) / 2
        if len(pal) < 2 or e['k'] < 1 or lado < d * 0.35:
            return sale
        for j in (0, 1):                                    # dos a la vez, desfasadas media vida
            n, u = divmod(t / dura + j * 0.5, 1.0)
            n = int(n)
            s = mov.bota(u / 0.35) * (1 - mov.suave((u - 0.78) / 0.22))
            x = r.x() - d * 0.40 if j == 0 else r.right() + d * 0.40
            y = r.y() + d * (0.24 + 0.50 * ((n * 0.618 + j * 0.37) % 1.0))
            sale.append((pal[(n * 2 + j) % len(pal)], QPointF(x, y), s, (-5 if j == 0 else 5) * (1 if n % 2 else -0.6)))
        return sale

    def _final(self, p, e, r, t):
        d, c, f = r.width(), r.center(), e['fin']
        self._base(p, e, r, t, 1 + _golpe(f, 0.09, 6.0) + 0.008 * math.sin(t * 1.7))
        if f < 0.22:                                        # el 100 % salta y deja sitio
            self._poner(p, self._rotulo('100%', d * 0.40, d * 1.02), c, (1 + 0.18 * math.sin(mov.lim(f / 0.1) * math.pi)) * (1 - mov.suave((f - 0.08) / 0.14)))
        foto = self._marco(d)
        if foto is not None:                                # el fotograma, de pie delante del GO, con el marco de la piel
            s = mov.bota((f - 0.14) / 0.6)
            self._poner(p, foto, c + QPointF(0, d * 0.10 * (1 - s) - d * 0.03), s, giro=-2.0 + 0.8 * math.sin(t * 1.1))
        # y encima, sus palabras: las primeras en una línea y la última, grande
        pal = [x for x in e['palabras'] if str(x).strip()][:4] or ['✓']
        y = c.y() + (d * 0.27 if foto is not None else 0.0)
        ancho = min(self.width() * 0.62, d * 1.7)
        if len(pal) > 1:
            grupo = [self._rotulo(x, d * 0.17, ancho / (len(pal) - 1)) for x in pal[:-1]]
            anchos = [q[0].width() / q[0].devicePixelRatio() - 2 * q[1] for q in grupo]
            hueco = d * 0.055
            x = c.x() - (sum(anchos) + hueco * (len(grupo) - 1)) / 2
            orden = list(range(len(grupo)))
            if any('\u0590' <= ch <= '\u08ff' for ch in ''.join(pal)):          # árabe y hebreo: la primera, a la derecha
                orden.reverse()
            for i in orden:
                self._poner(p, grupo[i], QPointF(x + anchos[i] / 2, y - d * 0.155), mov.bota((f - 0.45 - 0.15 * i) / 0.45))
                x += anchos[i] + hueco
            y += d * 0.045
        self._poner(p, self._rotulo(pal[-1], d * 0.31, ancho), QPointF(c.x(), y), mov.bota((f - 0.45 - 0.15 * (len(pal) - 1)) / 0.45), giro=-1.5)

    def _retrato(self, p, r, im):
        w, h = im.width(), im.height()
        k = max(r.width() / w, r.height() / h)
        aw, ah = r.width() / k, r.height() / k
        p.save()
        p.setClipPath(self.piel.recorte_video(r))
        p.drawImage(r, im, QRectF((w - aw) / 2, (h - ah) * 0.4, aw, ah))
        p.restore()
        self.piel.marco_video(p, r, Estado(t=0.0, elegido=0.0, nivel=0))


def imagen_de(vista):
    """Lo que enseña una vista, para fundir la siguiente sobre ella."""
    im = QImage(vista.size() * vista.devicePixelRatioF(), QImage.Format.Format_RGB32)
    im.setDevicePixelRatio(vista.devicePixelRatioF())
    im.fill(QColor(0, 0, 0))
    vista.render(im)
    return QPixmap.fromImage(im)
