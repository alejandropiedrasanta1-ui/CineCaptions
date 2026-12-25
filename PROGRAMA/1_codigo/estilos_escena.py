# CineCaptions · By Cinema Productions
# 1_codigo/estilos_escena.py — v6.14: la página Estilo con la composición «Escenario»: el estilo en su pedestal, los vecinos a los lados y sus modos en el muelle.
"""
estilos_escena.py  (v6.14)
--------------------------
El usuario eligió la propuesta C, «Escenario» (2026-12-24). Con piel, el slider de Estilo es este; con las tres apariencias de siempre, estilos_slider.CarruselPacks. Hacia fuera
es lo mismo (poner_cartas, poner_elegida, poner_vista_pro, carta_central, ir_a_valor, las señales elegida · centrada · anadir · vista_pro): PlantillasWindow no nota el cambio.

    pedestal    el estilo que miras, con su vídeo y su nombre gigante; la chapa, si es el que usa GO. Tocarlo (o la cúpula) lo pone en uso
    a los lados los vecinos: se pasa con la rueda, arrastrando, con ← → o tocando uno; el del centro se hace carta y la carta, el del centro
    muelle      «Solo captions / Con PRO» (qué ejemplo se ve) · Modo PRO · Crea tu estilo · lo propio de un estilo tuyo (importar, borrar, su menú)

    pintar_info(pv, carta)      lo que hacía el panel de debajo del slider: enseña en el muelle lo de la carta que llegó al centro
"""
import time

from PySide6.QtCore import QPoint, QRectF, Qt, Signal

import estilos_slider as ES
import movimiento as mov
import piel_ui
import qt_kit as ui
import vestido
from escena_lienzo import PIEL, Ficha, Pieza, PiezaCarta, PiezaChapa, PiezaCupula, PiezaInterruptor, PiezaTecla, PiezaTexto, Pose, entre, lim, que_quepa, sale
from escenario_ui import Escenario
from i18n import tr
from qt_kit import QColorReal as QColor


class _Eje(Pieza):
    """La posición del carrusel (en cartas): un resorte que no se ve."""

    def __init__(self, escena):
        super().__init__(escena)
        self.visible, self.s, self.cogido = False, ui.Resorte(0.0, 190.0, 24.0), False

    def paso(self, dt):
        if self.cogido:
            return False
        if self.s.paso(dt) and not mov.quieto():
            self.escena._desliza()
            return True
        self.s.poner(self.s.objetivo)
        self.escena._desliza()
        return False

    def aparcar(self):
        self.cogido = False
        self.s.poner(self.s.objetivo)


class PiezaPase(PiezaCarta):
    """Un estilo del carrusel: a una carta o más del centro es una carta; entre medias, va siendo el vídeo del pedestal."""
    ALTO_NOMBRE = 62.0

    def __init__(self, escena, ficha, i, pulsar):
        super().__init__(escena, ficha, i, pulsar)
        self.d, self.semilla, self._foto, self.alfa = 9.0, i, None, 1.0

    def patron(self):
        """Su cara se dibuja una vez, al tamaño del vecino de al lado, y se estira a donde vaya (mientras se desliza cambia de tamaño en cada cuadro)."""
        k = self.escena.k
        return QRectF(-107 * k, -205 * k, 214 * k, 410 * k)

    def aire(self):
        return float(max(sale('carta', 220, 420), sale('marco_video', 300, 520))) + 6.0

    def senalar(self, si):
        super().senalar(si and abs(self.d) >= 0.99)

    def poner_d(self, d):
        self.d = d
        r, self.giro, self.alfa = self.escena.lugar(d)
        self.visible = self.alfa > 0.02
        if self.visible:
            self.r = r
            if self.v['encima'].objetivo < 0.5:
                self.escena.subir(self, 32 if abs(d) < 0.5 else 12 - min(3, int(abs(d) + 0.5)))

    def reposo(self):
        q = super().reposo()
        q.a = self.alfa
        return q

    def foto(self):
        v = self.escena.video
        k = (self.op.id, id(self.op), round(v.r.width()), round(v.r.height()), self.escena.devicePixelRatioF())
        if self._foto is None or self._foto[0] != k:
            self._foto = (k, v.foto(self.op))
        return self._foto[1]

    def dibuja(self, p, r, q):
        u = 1.0 - lim(abs(self.d))                         # 1: el protagonista
        c = self.patron()
        if u <= 0.001:
            p.save()
            p.scale(r.width() / c.width(), r.height() / c.height())
            super().dibuja(p, c, q)
            p.restore()
            return
        v, (pm, caja) = self.escena.video.r, self.escena.ultima(self) or self.foto()
        sx, sy = r.width() / v.width(), r.height() / v.height()
        p.drawPixmap(QRectF(caja.x() * sx, caja.y() * sy, caja.width() * sx, caja.height() * sy), pm, QRectF(pm.rect()))
        a = 1.0 - lim((u - 0.15) / 0.5)
        if a > 0.01:
            o = p.opacity()
            p.setOpacity(o * a)
            pm, caja = self.cara(c)
            sx, sy = r.width() / c.width(), r.height() / c.height()
            p.drawPixmap(QRectF(caja.x() * sx, caja.y() * sy, caja.width() * sx, caja.height() * sy), pm, QRectF(pm.rect()))
            p.setOpacity(o)

    def _letra(self, pie):
        return que_quepa(self.op.nombre, max(12, round(min(pie.height() * 0.56, 24 * self.escena.k))), pie.width() - 8)


class _Pulsa(Pieza):
    """El hueco del vídeo: tocarlo pone en uso ese estilo."""
    CAPA = 31

    def redonda(self):
        return False


class EscenarioEstilos(Escenario):
    centrada = Signal(object)
    anadir = Signal()
    vista_pro = Signal(bool)
    GESTO_PX, GESTO_ANGULO, GESTO_PAUSA_S = ES.CarruselPacks.GESTO_PX, ES.CarruselPacks.GESTO_ANGULO, ES.CarruselPacks.GESTO_PAUSA_S
    desplazar_con_rueda = ES.CarruselPacks.desplazar_con_rueda                                       # (la misma cuenta: una carta por muesca o por gesto)

    def __init__(self, padre=None):
        super().__init__(padre)
        self._cartas, self._elegido, self._obj, self.modo_pro, self.al_mostrar = [], None, 0, True, None
        self._ult_rueda, self._gesto = 0.0, {'ult': 0.0, 'acum': 0.0, 'hecho': False}
        self._eje, self._ultima, self._pintor, self.pie, self._pro_al = _Eje(self), None, None, None, None
        self.pie_dice = lambda: False
        self.letrero.visible = False
        self.chapa = PiezaChapa(self)
        self.hueco = _Pulsa(self, tr('Usar'), self._usar)
        self.t_sin, self.t_pro = PiezaTexto(self, tr('Solo captions'), lambda: self._ver(False)), PiezaTexto(self, tr('Con PRO'), lambda: self._ver(True))
        self.s_pro = PiezaInterruptor(self, tr('Modo PRO'), lambda: self._pro_al and self._pro_al())
        self.t_crear = PiezaTecla(self, 'crea_estilo', tr('Crea tu estilo'), self.anadir.emit)
        self.t_importar = PiezaTecla(self, 'importar', tr('Importar un estilo'), lambda: self._al_importar())
        self.t_borrar = PiezaTecla(self, 'borrar', tr('Quitar'), lambda: self._al_borrar())
        self.t_menu = PiezaTecla(self, 'mas_herramientas', tr('Opciones'), lambda: self._al_menu())
        self._al_importar = self._al_borrar = self._al_menu = lambda: None
        self.muelle.teclas = [self.t_sin, self.t_pro, self.s_pro, self.t_crear, self.t_importar, self.t_borrar, self.t_menu]
        for z in (self.t_importar, self.t_borrar, self.t_menu):
            z.visible = False
        self.cupula = PiezaCupula(self, tr('Usar'), self._usar)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.colocar = self._en_su_sitio

    # -- lo mismo hacia fuera que CarruselPacks
    @property
    def _pos(self):
        return self._eje.s.x

    def poner_cartas(self, cartas, elegido=None, centrar=None):
        previa = self.carta_central().valor if self.carta_central() is not None else None
        self._cartas, self._elegido = list(cartas), elegido
        fs = ES.fotos()
        for i, c in enumerate(self._cartas):
            c.foto = i % max(1, len(fs))
        destino = centrar if centrar is not None else previa if previa is not None else elegido
        self._obj = next((k for k, c in enumerate(self._cartas) if c.valor == destino), 0)
        self._eje.s.poner(float(self._obj))
        for z in self.cartas:
            z.quitar()
        self.cartas = [PiezaPase(self, self._ficha(c), i, lambda k=i: self._ir_a(k)) for i, c in enumerate(self._cartas)]
        self._ultima = None
        self._asentar()
        c = self.carta_central()
        self.titulo.poner(self._nombre(c), False)
        self._pintar_uso(False)
        if self.tamano:
            self.recolocar()
        self._tabular()
        if c is not None:
            self.centrada.emit(c)

    def poner_elegida(self, valor):
        if valor != self._elegido:
            self._elegido = valor
            self._pintar_uso(True)
            c = self.carta_central()
            if self.isVisible() and c is not None and c.valor == valor:
                self.cupula.bota(-1.2)
                self.video.bota(0.45)
                self.pedestal.bota(-1.0)
                self.pedestal.fiesta(1.6)
                self.al_llegar()

    def poner_vista_pro(self, pro, animar=True):
        """Qué ejemplo se ve: con la Edición PRO o solo con los captions (si la carta trae los dos)."""
        if bool(pro) == self.modo_pro:
            return
        self.modo_pro = bool(pro)
        for z, c in zip(self.cartas, self._cartas):
            if c.video_sin or c.poster_sin:
                z.op = self._ficha(c)
                z._pm.clear()
                z._foto = None
        self.muelle.marcar(self.t_pro if self.modo_pro else self.t_sin)
        c = self.carta_central()
        if c is not None and self.cartas and not self._eje in self._moviendo:
            if animar and self.isVisible() and not mov.quieto() and (c.video_sin or c.poster_sin):
                self._relevo(self.cartas[self._obj].op)
            else:
                self.video.poner(self.cartas[self._obj].op)
        self.update()

    def carta_central(self):
        return self._cartas[self._obj] if 0 <= self._obj < len(self._cartas) else None

    def ir_a_valor(self, valor):
        k = next((k for k, c in enumerate(self._cartas) if c.valor == valor), None)
        if k is not None:
            self._ir_a(k)

    def _medidas(self):
        r = self.video.r
        return r.width(), r.height(), r.center().x(), r.center().y()

    def _transformar(self, _d, w, h, cx, cy):
        return QRectF(cx - w / 2, cy - h / 2, w, h), 1.0, 1.0

    # -- qué enseña cada carta
    @staticmethod
    def _nombre(c):
        return '' if c is None else tr('Crea tu estilo') if c.tipo == 'anadir' else c.titulo

    def _ficha(self, c):
        sin = not self.modo_pro
        if c.tipo == 'anadir':
            return Ficha(c.valor, self._nombre(c), pinta=self._pinta_crear)
        img = c.imagen_poster(sin=sin)
        mp4 = c.video_sin if sin and c.video_sin else c.video
        if img is None and not mp4:                        # (sin vídeo de ejemplo: la foto con sus captions, como siempre)
            return Ficha(c.valor, c.titulo, pinta=lambda p, r, t, c=c: self._pinta_captions(p, r, t, c))
        return Ficha(c.valor, c.titulo, imagen=img, mp4=mp4)

    @staticmethod
    def _pinta_crear(p, r, t):
        import carteles
        l = min(r.width(), r.height()) * 0.96
        p.fillRect(r, QColor(PIEL.panel2))
        carteles.cartel(p, 'crea_estilo', QRectF(r.center().x() - l / 2, r.center().y() - l * 0.62, l, l), carteles.quieto('crea_estilo') if t is None else t)

    def _pinta_captions(self, p, r, t, c):
        if self._pintor is None:
            self._pintor = ES.CarruselPacks(alto=300, flexible=True)
            vestido.OPACOS.discard(self._pintor)
            self._pintor._cartas = self._cartas
        q = self._pintor
        px = q._foto_px(c.foto, r.width() * 1.02, r.height() * 1.02)
        if px is not None:
            w, h = px.width() / px.devicePixelRatio(), px.height() / px.devicePixelRatio()
            p.drawPixmap(QRectF(r.center().x() - w / 2, r.center().y() - h / 2, w, h), px, QRectF(px.rect()))
        else:
            p.fillRect(r, QColor('#10192B'))
        if t is not None:
            q._t0_centro = time.perf_counter() - t
        q._dibujar_captions(p, c, r, t is not None)

    # -- dónde va una carta a `d` cartas del centro
    def lugar(self, d):
        """(rectángulo, giro, opacidad)"""
        v, k, ad, s = self.video.r, self.k, abs(d), 1 if d >= 0 else -1
        medio = self.width() / 2 / k
        x2 = max(526.0, min(664.0, medio - 154.0))
        o, y0 = v.center().x(), self.y(404.0)
        p = ((0.0, v.center().y(), v.width(), v.height(), 0.0), ((329.0 + (x2 - 526.0) * 0.62) * k, y0 - 15 * k, 214 * k, 410 * k, 4.0),
             (x2 * k, y0 + 19 * k, 196 * k, 374 * k, 8.0), ((x2 + 150) * k, y0 + 60 * k, 168 * k, 320 * k, 12.0))
        i = min(2, int(ad))
        u = min(1.0, ad - i)
        x, y, w, h, g = (entre(a, b, u) for a, b in zip(p[i], p[i + 1]))
        return QRectF(o + s * x - w / 2, y - h / 2, w, h), s * g, 1.0 - lim((ad - 2.0) / 0.7)

    def _en_su_sitio(self, W, H):
        self._colocar(W, H)
        r = self.video.r
        self.hueco.r = QRectF(r)
        d = max(38.0, 60 * self.k)
        self.chapa.r = QRectF(r.right() - d * 0.62, max(74.0, r.y() - d * 0.42), d, d)
        self.colocar_pie()

    def colocar_pie(self):
        """La hoja de lo que hay que saber de ese estilo (su nota, letras que faltan, un aviso): abajo a la izquierda, y solo si hay algo que decir."""
        p, m = self.pie, self.muelle.r
        if p is None or m.isEmpty():
            return
        hay = self.pie_dice()
        if hay:
            al_lado = m.left() - 48
            w = int(max(220, min(320, al_lado)))
            p.setFixedWidth(w)
            p.layout().activate()
            h = max(p.layout().heightForWidth(w) if p.layout().hasHeightForWidth() else 0, p.sizeHint().height() if not p.layout().hasHeightForWidth() else 0)
            y = m.bottom() - h if al_lado >= w else m.top() - 10 - h
            p.setGeometry(24, int(y), w, int(h))
            p.raise_()
        p.setVisible(hay)

    def _colocar_cartas(self, W, H):
        for i, z in enumerate(self.cartas):
            z.poner_d(i - self._pos)
        if self._eje not in self._moviendo and not self._eje.cogido:
            self._asentar()

    # -- moverse
    def _ir_a(self, k):
        if not self._cartas:
            return
        k = max(0, min(len(self._cartas) - 1, int(k)))
        if k != self._obj:
            self._obj = k
            c = self.carta_central()
            self.titulo.poner(self._nombre(c))
            self._pintar_uso(True)
            self.centrada.emit(c)
        self._eje.s.objetivo = float(k)
        self._arranca()

    def _arranca(self):
        """Empieza a deslizarse: el vídeo pasa a ser una carta más (con el cuadro en el que iba)."""
        v = self.video
        if v.visible and v.op is not None and not v.r.isEmpty():
            self._ultima = (v.op.id, v.foto(v.op, v._img))
            v.parar()
        v.visible = False
        v.ensucia()
        for i, z in enumerate(self.cartas):                # (ya en su sitio en el mismo cuadro en que el vídeo se quita)
            z.senalar(False)
            z.dx = z.dy = z.dg = 0.0
            z.poner_d(i - self._pos)
            z.ensucia()
        if mov.quieto() or not self.isVisible():
            self._eje.s.poner(self._eje.s.objetivo)
            self._desliza()
        elif not self._eje.cogido:
            self.mover(self._eje)

    def ultima(self, z):
        """El último cuadro del vídeo que estaba en el pedestal, si esa carta es la suya."""
        return self._ultima[1] if self._ultima is not None and self._ultima[0] == z.op.id else None

    def _desliza(self):
        for i, z in enumerate(self.cartas):
            z.poner_d(i - self._pos)
            z.ensucia()
        if not self._eje.cogido and abs(self._pos - self._obj) < 0.004 and self._eje.s.objetivo == self._pos:
            self._asentar()
            for z in self.cartas:
                z.colocada()
            self.pedestal.bota(-0.7)
            self.pedestal.fiesta(1.1)
            self.calentar()

    def _asentar(self):
        """Quieto: el del centro es el vídeo de verdad."""
        if not self.cartas:
            return
        self._ultima = None
        z = self.cartas[self._obj]
        z.visible = False
        self.video.poner(z.op)
        self.video.visible = True
        self.video.ensucia()

    def arrastrable(self):
        return len(self._cartas) > 1

    def empieza_arrastre(self):
        self._eje.cogido, self._p0, self._muestras = True, self._pos, []
        self._arranca()

    def arrastra(self, dx):
        x, ultimo = self._p0 - dx / (329.0 * self.k), len(self._cartas) - 1
        if x < 0:                                          # (pasado el borde, resistencia)
            x = -0.45 * (1.0 - 1.0 / (1.0 + 0.9 * -x))
        elif x > ultimo:
            x = ultimo + 0.45 * (1.0 - 1.0 / (1.0 + 0.9 * (x - ultimo)))
        self._eje.s.x = self._eje.s.objetivo = x
        t = time.perf_counter()
        self._muestras = [m for m in self._muestras if t - m[0] < 0.12] + [(t, x)]
        self._desliza()

    def suelta_arrastre(self):
        m, s = self._muestras, self._eje.s
        v = (m[-1][1] - m[0][1]) / (m[-1][0] - m[0][0]) if len(m) > 1 and m[-1][0] > m[0][0] else 0.0
        self._eje.cogido, s.v = False, v * 0.35
        k = max(0, min(len(self._cartas) - 1, round(s.x + v * 0.16)))
        s.objetivo = float(k)
        self._ir_a(k)
        self.mover(self._eje)

    def wheelEvent(self, e):
        self.desplazar_con_rueda(e)
        e.accept()

    def flecha(self, pieza, tecla):
        if isinstance(pieza, (PiezaPase, _Pulsa)):
            self._ir_a(self._obj + (1 if tecla in (Qt.Key.Key_Right, Qt.Key.Key_Down) else -1))
            self.hueco.toque.setFocus(Qt.FocusReason.OtherFocusReason)
        else:
            super().flecha(pieza, tecla)

    def keyPressEvent(self, e):
        k = {Qt.Key.Key_Left: self._obj - 1, Qt.Key.Key_Right: self._obj + 1, Qt.Key.Key_Home: 0, Qt.Key.Key_End: len(self._cartas) - 1}.get(e.key())
        if k is not None:
            self._ir_a(k)
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._usar()
        else:
            super().keyPressEvent(e)

    # -- usar, y qué ejemplo se ve
    def _usar(self):
        c = self.carta_central()
        if c is None:
            return
        if c.tipo == 'anadir':
            self.anadir.emit()
        elif c.valor == self._elegido:
            self.cupula.bota(-0.8)
        else:
            self.elegida.emit(c.valor)

    def _ver(self, pro):
        if pro != self.modo_pro:
            self.poner_vista_pro(pro)
            self.vista_pro.emit(pro)

    def _pintar_uso(self, animar=True):
        c = self.carta_central()
        en, crea = c is not None and c.valor == self._elegido, c is not None and c.tipo == 'anadir'
        self.chapa.poner(en and not crea, animar)
        self.cupula.poner_nombre(tr('Crear') if crea else tr('En uso') if en else tr('Usar'))
        self.cupula.meta('elegido', 1.0 if en and not crea else 0.0)
        self.hueco.poner_nombre(self.cupula.nombre + ' · ' + self._nombre(c) if c is not None else '')
        self.cupula.ensucia()

    # -- el muelle
    def poner_acciones(self, dos=True, pro=None, al_pro=None, importar=None, borrar=None, menu=None):
        """Lo que se puede hacer con la carta del centro. pro: True/False con su interruptor, o None si no lo lleva."""
        self._pro_al = al_pro
        self._al_importar, self._al_borrar, self._al_menu = importar or (lambda: None), borrar or (lambda: None), menu or (lambda: None)
        ver = {self.t_sin: dos, self.t_pro: dos, self.s_pro: pro is not None, self.t_crear: importar is None, self.t_importar: importar is not None, self.t_borrar: borrar is not None,
               self.t_menu: menu is not None}
        cambia = any(z.visible != bool(v) for z, v in ver.items())

        def hacer():
            for z, v in ver.items():
                z.visible = bool(v)
        self.s_pro.meta('elegido', 1.0 if pro else 0.0)
        if not cambia:
            return
        if self.isVisible() and self.tamano and not mov.quieto():
            self._mudar_muelle(hacer)
        else:
            hacer()
            if self.tamano:
                self.recolocar()
        self._tabular()

    def zonas_cartas(self, W, H):
        """Los sitios de los vecinos (con o sin carta: el fondo no se mueve al pasar de una a otra)."""
        a = [self.lugar(s * d)[0].adjusted(-14, -8, 14, 8) for s in (-1, 1) for d in (1.0, 2.0)]
        return a[0].united(a[1]), a[2].united(a[3])

    def zonas_ocupadas(self):
        p = self.pie
        return super().zonas_ocupadas() + ([p.geometry()] if p is not None and p.isVisible() else [])

    def _mudar_muelle(self, hacer):
        """El muelle se estira o se encoge, y sus teclas corren a su sitio."""
        mias = self.muelle.teclas + [self.cupula]
        antes = {z: z.pose() for z in mias if z.visible}
        a0 = self.muelle.r.width()
        hacer()
        self._colocar_muelle(float(self.width()), float(self.height()))
        for z in mias:
            z.colocada()
            if z.visible:
                q, c = antes.get(z), z.r.center()
                if q is None:
                    z.venir(Pose(c.x(), c.y() + 50 * self.k, 0.2, 0, 0.0), 0.05, 0.30)
                elif abs(q.x - c.x()) > 1:
                    z.venir(Pose(q.x, q.y, q.e, q.g), 0.0, 0.34)
        self.muelle.colocada()
        if a0 > 1 and abs(a0 - self.muelle.r.width()) > 2:
            self.muelle.bota(0.35 if self.muelle.r.width() > a0 else -0.35)
        self.muelle._pastilla(True)

    def _tabular(self):
        self.orden_tab([self.hueco], [z for z in self.cartas], self.muelle.teclas, [self.cupula])

    # -- al mostrarse
    def showEvent(self, e):
        if callable(self.al_mostrar):
            try:
                self.al_mostrar()
            except Exception:
                pass
        self._asentar()
        self.muelle.marcar(self.t_pro if self.modo_pro else self.t_sin)
        super().showEvent(e)
        self.calentar()

    def hideEvent(self, e):
        self._eje.aparcar()
        super().hideEvent(e)
        for i, z in enumerate(self.cartas):                # (si iba deslizándose, ya está donde iba)
            z.poner_d(i - self._pos)
        self._asentar()
        for z in self.cartas:
            z.colocada()
        self.video.parar()

    def calentar(self):
        """Lo que hará falta al pasar al de al lado: su nombre y su foto con marco."""
        cola = []
        for i in sorted(range(len(self.cartas)), key=lambda i: abs(i - self._obj)):
            cola.append(lambda x=self._nombre(self._cartas[i]): self.titulo.calentar(x))
            if abs(i - self._obj) < 3:
                cola.append(self.cartas[i].foto)
        self.por_calentar = cola


# ======================================================================================================================== lo de la carta del centro
def montar(pv):
    """`pv` = PlantillasWindow recién armada: el slider ocupa la ventana entera; la barra de debajo ya no se ve, solo lo que avisa (letras que faltan, la nota)."""
    pv.barra_tema.hide()
    pv.info_w.setParent(pv.carrusel)
    pv.info_w.layout().setContentsMargins(18, 14, 18, 22)
    pv.info_w.layout().setSpacing(6)
    piel_ui.vestir(pv.info_w, 'dialogo')
    pv.info_nota.setMinimumWidth(0)
    pv.info_nota.setMaximumWidth(16777215)
    pv.info_nota.setAlignment(Qt.AlignmentFlag.AlignLeft)
    pv.info_w.layout().setAlignment(pv.info_nota, Qt.AlignmentFlag(0))
    pv.info_nota.setMinimumHeight(0)
    for w in (pv._cab, pv.nota_modo, pv.ocultos_lnk):       # (los avisos, con lo demás que avisa)
        pv.tarjeta.capa.removeWidget(w)
        oculto = w.isHidden()
        pv.info_w.layout().addWidget(w, 0, Qt.AlignmentFlag.AlignHCenter)
        w.setVisible(not oculto)
    pv.carrusel.pie = pv.info_w
    avisan = (pv.info_fuentes, pv.info_nota, pv._cab, pv.nota_modo, pv.ocultos_lnk)
    pv.carrusel.pie_dice = lambda: any(not w.isHidden() for w in avisan) or pv.info_extra.count() > 0
    pv.carrusel.colocar_pie()


def pintar_info(pv, carta):
    import plantillas
    c, fabrica = pv.carrusel, carta.pack is not None and plantillas.es_de_fabrica(carta.pack.nombre)
    crea = carta.tipo == 'anadir'
    pro = None
    if fabrica:
        try:
            import edicion_pro
            pro = bool(edicion_pro.activado(getattr(carta, 'valor', None)))
        except Exception:
            pro = False
    solo = plantillas.SOLO_TEMAS and fabrica
    acciones, menu = ([], None) if solo else (list(carta.acciones), carta.menu)
    borrar = next((fn for icono, _g, _a, fn in acciones if icono == 'ph.trash-bold'), None)

    def abrir_menu():
        t = c.t_menu.toque
        m = ui.Menu(pv)
        import opciones_ui
        for texto, fn, *dibujo in menu:
            opciones_ui.agregar(m, dibujo[0] if dibujo else None, texto, fn)
        m.mostrar(t.mapToGlobal(QPoint(0, 0)), ancla=t)
    c.poner_acciones(dos=bool(getattr(carta, 'video_sin', None) and getattr(carta, 'video', None)), pro=pro, al_pro=pv._alternar_pro, importar=pv._importar_estilo if crea else None,
                     borrar=borrar, menu=abrir_menu if menu else None)
    c.colocar_pie()
