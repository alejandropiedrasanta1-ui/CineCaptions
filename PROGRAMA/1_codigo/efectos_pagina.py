# CineCaptions · By Cinema Productions
# 1_codigo/efectos_pagina.py — la página «Efectos» de las tres apariencias clásicas: las secciones de la Edición PRO y Ritmo.
"""
efectos_pagina.py  (v5.4.7 · v6.15)
-----------------------------------
crear() da la página que toca: con piel, la de efectos_escena; en las tres clásicas, PaginaEfectos: la tira de tu video arriba (TiraTiempo, una marca por
sección), a la izquierda lo que GO usará, en el centro el ejemplo en grande y a la derecha las opciones (efectos_pro_ui.SeccionEstilosPro). Ritmo —quitar pausas
y zoom alterno—, a todo el ancho, con sus tarjetas animadas (FilaCartas, que también usa efectos_escena).

Lo que se elige se guarda en las preferencias; lo leen edicion_pro y efectos_visuales al hacer GO.
v6.15: fuera lo que se armaba escondido desde la v5.21 (intro, transiciones, movimiento, iconos flotantes, «Más efectos» y el carrusel de motions) con sus cuatro
ventanas: nadie podía abrirlo y costaba tiempo y memoria cada vez que se abría la página.
"""
from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

import efectos_visuales as F
import qt_kit as ui
from qt_kit import Boton, Etiqueta, Tarjeta
from qt_kit import QColor
from i18n import tr

VERDE = ui.VERDE
TEXT_MUTED = ui.TEXT_MUTED


def _guardar(cambios):
    try:
        import ajustes_ui
        ajustes_ui.guardar_prefs(cambios)
    except Exception:
        pass


# ====================================================================================== una tarjeta de efecto
class TarjetaEfecto(QWidget):
    """Una vista previa 9:16 (el mp4 del efecto sobre una foto, en bucle mientras se ve), su nombre y una línea. Tocarla la elige."""
    clic = Signal(str)
    ANCHO = 156
    ALTO_IMAGEN = int((ANCHO - 16) * 16 / 9)
    dibujo = None                            # v6.14: el de motions_opciones, en la que no pone nada

    def __init__(self, ident, nombre, detalle, previa=None, poster=None, ninguna=False, padre=None, ancho=None):
        super().__init__(padre)
        if ancho:                                 # v6.13: pocas opciones a todo el ancho (Ritmo): tarjetas más grandes
            self.ANCHO, self.ALTO_IMAGEN = int(ancho), int((ancho - 16) * 16 / 9)
        self.ident = ident
        self.nombre = nombre
        self.detalle = detalle
        self._ninguna = bool(ninguna)
        self._sel = False
        self._hover = False
        import vistas_slider
        self._poster = vistas_slider.imagen_de(poster) if poster else None     # (v5.83: ya decodificado en otros hilos al abrir el programa)
        self._reprod = None
        self._img_pintada = None                  # (v5.82) el cuadro del video que se pintó la última vez (refrescar_vista)
        if previa:
            import vistas_slider
            self._reprod = vistas_slider.Reproductor(previa)
        self.setFixedSize(self.ANCHO, self.ALTO_IMAGEN + (84 if detalle else 48))     # (sin detalle, sin su hueco)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)

    def poner_seleccionada(self, v):
        if bool(v) != self._sel:
            self._sel = bool(v)
            self.update()

    def poner_visible(self, visible):
        if self._reprod is not None:
            if visible:
                self._reprod.arrancar()
            else:
                self._reprod.parar()

    def refrescar_vista(self):
        """v5.82 (el usuario: «mejora la fluidez de todas las páginas»; medido a 2293×928 al 1,5: la página repintaba ENTERAS sus ~14
        tarjetas 25 veces por segundo —textos, marco y, debajo, la sección y el fondo animado— aunque el video no hubiera cambiado):
        en cada tic de la página solo se repinta la imagen, y solo si el video trae un cuadro nuevo."""
        img = self._reprod.imagen() if self._reprod is not None else None
        if img is not self._img_pintada:
            self.update(self._rect_imagen().toAlignedRect())

    def _rect_imagen(self):
        return QRectF(8, 8, self.ANCHO - 16, self.ALTO_IMAGEN)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clic.emit(self.ident)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        con_textos = _e.rect().bottom() >= self.ALTO_IMAGEN + 10        # (v5.82: solo la imagen al refrescar el video: sin maquetar textos)
        marco = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setBrush(QColor('#13203A' if (self._sel or self._hover) else '#0F1A30'))
        p.setPen(QPen(QColor(VERDE if self._sel else ('#2C4068' if self._hover else '#1E2A42')), 2.2 if self._sel else 1.0))
        p.drawRoundedRect(marco, 14, 14)
        rect = QRectF(8, 8, self.ANCHO - 16, self.ALTO_IMAGEN)
        camino = QPainterPath()
        camino.addRoundedRect(rect, 12, 12)
        p.save()
        p.setClipPath(camino)
        if self._ninguna:
            p.fillRect(rect, QColor('#0B1424'))
            if self.dibujo:                                                  # v6.14: el video tal cual (Ritmo «No quitar»: la aguja pasa también por los silencios)
                import opciones_ui
                k = min(rect.width(), rect.height()) * 0.78
                opciones_ui.pintar_en(p, self, self.dibujo, QRectF(rect.center().x() - k / 2, rect.center().y() - k / 2, k, k))
            else:
                p.setPen(QColor(TEXT_MUTED))
                p.setFont(ui.fuente(34))
                p.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), '∅')
        else:
            img = self._reprod.imagen() if self._reprod is not None else None
            self._img_pintada = img
            if img is None:
                img = self._poster
            if img is not None:
                p.drawImage(rect, img)
            else:
                p.fillRect(rect, QColor('#0B1424'))
        p.restore()
        if con_textos:
            p.setPen(QColor('#FFFFFF'))
            for _tam in (13, 12, 11, 10):                                     # el nombre se achica hasta caber («Fondo desenfocado», «Grano de película»)
                p.setFont(ui.fuente(_tam, True))
                if QFontMetricsF(p.font()).horizontalAdvance(self.nombre) <= self.width() - 26:
                    break
            p.drawText(QRectF(10, self.ALTO_IMAGEN + 14, self.width() - 20, 20), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self.nombre)
            p.setPen(QColor(TEXT_MUTED))
            p.setFont(ui.fuente(10))
            p.drawText(QRectF(10, self.ALTO_IMAGEN + 36, self.width() - 20, 40), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap), self.detalle)
        if self._sel:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(VERDE))
            p.drawEllipse(QRectF(self.ANCHO - 36, 14, 22, 22))
            p.setPen(QPen(QColor('#07140E'), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawLine(int(self.ANCHO - 30), 25, int(self.ANCHO - 26), 29)
            p.drawLine(int(self.ANCHO - 26), 29, int(self.ANCHO - 20), 21)
        p.end()


# ====================================================================================== una fila de tarjetas con ejemplo
class FilaCartas(QWidget):
    """Una fila de TarjetaEfecto (cada una con su ejemplo animado) de la que se elige UNA: «sin efecto» (∅) y cada variante. Es como la intro: se ve cómo queda antes de elegirlo.
    Las vistas previas son `previas/<tipo>_<clave>.mp4` (hacer_previas_efectos.py / hacer_previas_nuevas.py). `opciones` = [(clave, nombre, detalle[, ninguna])]; `al_elegir(clave)`."""

    def __init__(self, tipo, opciones, actual, al_elegir=None, padre=None, ancho=None):
        super().__init__(padre)
        self.tipo = tipo
        self._al_elegir = al_elegir
        self.tarjetas = []
        self._por_clave = {}
        capa = QHBoxLayout(self)
        capa.setContentsMargins(0, 0, 0, 0)
        capa.setSpacing(12)
        carpeta = F.carpeta_efectos() / 'previas'
        for op in opciones:
            clave, nombre, detalle = op[0], op[1], op[2]
            ninguna = bool(op[3]) if len(op) > 3 else clave in ('', 'no')
            previa = poster = None
            if not ninguna:
                m, j = carpeta / f'{tipo}_{clave}.mp4', carpeta / f'{tipo}_{clave}.jpg'
                previa = m if m.is_file() else None
                poster = j if j.is_file() else None
            c = TarjetaEfecto(clave, nombre, detalle, previa, poster, ninguna=ninguna, ancho=ancho)
            c.clic.connect(self._tocar)
            if ninguna and tipo == 'pausas':
                c.dibujo = 'ritmo_igual'
            capa.addWidget(c)
            self.tarjetas.append(c)
            self._por_clave[clave] = c
        capa.addStretch(1)
        self.poner(actual)

    def poner(self, clave):
        self._actual = clave if clave in self._por_clave else next(iter(self._por_clave))
        for k, c in self._por_clave.items():
            c.poner_seleccionada(k == self._actual)

    def valor(self):
        return self._actual

    def _tocar(self, clave):
        self.poner(clave)
        if self._al_elegir:
            self._al_elegir(clave)


# ====================================================================================== la página
def crear(padre=None, al_cambiar=None, por_partes=False):
    """La página Efectos: con piel (las apariencias nuevas), el Escenario; con las tres de siempre, la de columnas."""
    import vestido
    if vestido.PIEL is not None:
        from efectos_escena import PaginaEscena
        return PaginaEscena(padre, al_cambiar, por_partes)
    return PaginaEfectos(padre, al_cambiar, por_partes)


class PaginaEfectos(QWidget):
    TIC_MS = 40

    def __init__(self, padre=None, al_cambiar=None, por_partes=False):
        super().__init__(padre)
        self._al_cambiar = al_cambiar               # se llama tras cambiar el interruptor general (para que Inicio repinte su chip)
        self._tarjetas = []
        # v5.83 (el usuario: «utiliza todos los hilos y memoria para que CineCaptions sea fluido y rápido»): armarla costaba ~0,3 s de golpe en
        # el primer clic. Con por_partes=True quien la crea la termina a trozos de unos ms (armar_paso) entre cuadro y cuadro de Inicio y
        # completar() acaba lo que falte; sin por_partes, entera aquí, como siempre.
        self._pasos = self._armar()
        if not por_partes:
            self.completar()

    def armar_paso(self):
        """Un trozo del armado (unos ms); False cuando la página ya está entera."""
        from efectos_pro_ui import armar_paso
        return armar_paso(self)

    def completar(self):
        while self.armar_paso():
            pass

    def _armar(self):
        # v5.93 «Escenario» (el usuario eligió la propuesta A entre tres reales; antes, la de tres columnas con barra lateral): las secciones en
        # PESTAÑAS arriba; debajo, a la izquierda «GO usará», «Personaliza» y «Dónde va en tu video»; en el centro el ejemplo en GRANDE (el
        # protagonista) con «Ver otra vez» / «Usar …»; a la derecha todas las opciones en tarjetas verticales. La página no se desplaza: cada
        # columna, si no cabe. Ritmo ocupa todo el ancho. Piezas e iconos (Higgsfield): efectos_panel_ui.
        # v5.99 «Línea de tiempo» (el usuario eligió la A de tres propuestas nuevas): las pestañas pasan a ser la TIRA DE TU VIDEO, con el
        # icono de cada efecto donde va (TiraTiempo, lo mismo hacia fuera que la barra); debajo, las tres columnas más ceñidas y las
        # opciones como pósters con su nombre encima (5 + 4).
        from PySide6.QtWidgets import QStackedWidget
        from efectos_panel_ui import PanelVista, TiraTiempo
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(14)
        self._tira_pest = Tarjeta(self, espacio=0, margenes=(20, 10, 20, 8))
        self._barra = TiraTiempo()
        self._barra.elegida.connect(self._elegir_seccion)
        self._tira_pest.capa.addWidget(self._barra)
        raiz.addWidget(self._tira_pest)
        self._cuerpo = QStackedWidget(self)                   # (la página PRO en tres columnas · Ritmo a todo el ancho; sin hoja de estilo:
        # «background: transparent» sin selector se hereda a TODOS los hijos y dejaba sin fondo el botón verde «Usar …»)
        raiz.addWidget(self._cuerpo, 1)
        self._pag_pro = QWidget()
        hp = QHBoxLayout(self._pag_pro)
        hp.setContentsMargins(0, 0, 0, 0)
        hp.setSpacing(20)
        # v6.14 (el usuario: «agrega un botón en la barra lateral que diga todo por ti»): arriba de la columna izquierda. Puesto, no hay nada que
        # elegir: la escena que cuenta lo que hace la IA ocupa el sitio de las opciones
        import todo_ui
        self._lateral = QWidget()
        cl0 = QVBoxLayout(self._lateral)
        cl0.setContentsMargins(0, 0, 0, 0)
        cl0.setSpacing(14)
        self._b_todo = todo_ui.BotonTodo(self._cambio_todo)
        self._b_todo.setVisible(todo_ui.disponible())
        cl0.addWidget(self._b_todo)
        import opciones_ui
        import propuestas_motion                              # noqa: F401  (trae su dibujo)
        self._b_prop = opciones_ui.en_boton(Boton(tr('Tus tres propuestas'), self._ver_propuestas, alto=44, tam=14, negrita=True), 'tres_propuestas', 28)
        self._b_prop.hide()                                   # v6.14: sale si «Todo por ti» ya dejó las suyas para este video
        self._sesion = None
        cl0.addWidget(self._b_prop)
        self._izq = Tarjeta(self._pag_pro, espacio=0, margenes=(0, 0, 0, 0))
        self._pila_info = QStackedWidget()
        self._izq.capa.addWidget(self._pila_info)
        cl0.addWidget(self._izq, 1)
        self._resto_lateral = QWidget()                        # (con la escena puesta, el botón se queda arriba)
        self._resto_lateral.hide()
        cl0.addWidget(self._resto_lateral, 1)
        hp.addWidget(self._lateral)
        self._centro = QWidget()
        self._centro.setProperty('entra_con_tarjetas', True)   # v5.99: el ejemplo entra con las tarjetas (salía solo, antes que ellas)
        cc = QVBoxLayout(self._centro)
        cc.setContentsMargins(0, 0, 0, 0)
        self._vista = PanelVista()
        self._vista.usar.connect(self._usar_vista)
        self._vista.otra_vez.connect(self._otra_vez)
        cc.addWidget(self._vista)
        hp.addWidget(self._centro)
        self._der = Tarjeta(self._pag_pro, espacio=0, margenes=(0, 0, 0, 0))
        self._pila_opc = QStackedWidget()
        self._der.capa.addWidget(self._pila_opc)
        hp.addWidget(self._der, 1)
        self._escena_todo = todo_ui.EscenaTodo()
        self._escena_todo.hide()
        hp.addWidget(self._escena_todo, 1)
        self._cuerpo.addWidget(self._pag_pro)
        self._paginas_sec = {}                                 # clave → (columna izquierda, columna derecha)
        self._actual = None
        op = F.opciones_guardadas()
        yield
        # ---- v5.20: cada función de la PRO con sus 10 estilos y sus colores (efectos_pro_ui / estilos_pro)
        from efectos_pro_ui import SeccionEstilosPro
        self._estilos_pro = SeccionEstilosPro(self, por_partes=True, panel=True)   # (v5.83: hija desde ya y por partes)
        self._estilos_pro.hide()                       # (v5.93: guarda el estado de cada sección; sus dos columnas las coloca la página)
        while self._estilos_pro.armar_paso():
            yield
        self._estilos_pro.cambio.connect(self._pintar_barra)
        self._tarjetas.extend(self._estilos_pro.tarjetas)
        from efectos_panel_ui import MarcaSeccion
        for sec in self._estilos_pro.secciones:
            info = self._envolver(self._pila_info, sec.info, (22, 20, 22, 18))
            opc = self._envolver(self._pila_opc, sec.opciones, (20, 18, 20, 18))
            self._paginas_sec[sec.clave] = (info, opc)
            self._barra.agregar(MarcaSeccion(sec.clave, tr(sec.s['titulo']), sec.clave))
            sec.vista.connect(self._ver)
            sec.al_lugar = self._barra.poner_lugar         # (dónde va: lo calcula la sección al refrescarse)
            sec.refrescar()
        yield
        # ---- ritmo: quitar pausas (jump cuts) y zoom alterno
        t5 = self._tarjeta(tr('Ritmo: quitar pausas'), tr('Solo el video que sueltas en Inicio; tus timelines no se tocan.'))
        self._f_pausas = self._fila(t5.capa, 'pausas', '', '',
                                    [('no', tr('No quitar'), ''), ('suave', tr('Pocas pausas'), '', False),
                                     ('normal', tr('Normal'), '', False), ('fuerte', tr('Todas'), '', False)], op.get('fx_pausas'), 'fx_pausas', ancho=216)
        self._f_saltos = self._fila(t5.capa, 'saltos', tr('Zoom alterno en cada corte'), '',
                                    self._niveles(tr('Sin zoom'), tr('Todos los tramos igual.'), tr('Un acercamiento discreto.'), tr('Un acercamiento claro.'), tr('Un acercamiento grande.')), op.get('fx_zoom_saltos'), 'fx_zoom_saltos')
        t5.capa.addStretch(1)                            # v5.99: lo que sobra de alto, abajo (antes se repartía entre los textos: huecos enormes)
        self._env_ritmo = self._envolver(self._cuerpo, t5)   # v5.93: «Ritmo» con su marca, a todo el ancho
        try:
            ico_r = ui.icono_linea('ph.scissors', '#B9C5D8')
        except Exception:
            ico_r = None
        self._barra.agregar(MarcaSeccion('ritmo', tr('Ritmo: quitar pausas'), 'ritmo', icono_qt=ico_r))   # (su icono de Higgsfield; si falta, Phosphor)
        for c in self._f_pausas.tarjetas:                # (tras la fila, que ya guardó: la barra dice cuántas pausas quita)
            c.clic.connect(lambda _i: self._pintar_barra())
        self._reloj = QTimer(self)
        self._reloj.setTimerType(Qt.TimerType.PreciseTimer)   # (v5.82: el normal de Windows redondea a 15,6 ms: 40 → 47 ms, los videos a ~21/s)
        self._reloj.setInterval(self.TIC_MS)
        self._reloj.timeout.connect(self._tic)            # v5.5.7: solo mientras la página se ve (showEvent / hideEvent); antes corría siempre
        self._aplicar_pro()
        self._pintar_barra()
        primera = next(iter(self._barra.filas), None)
        if primera:
            self._seleccionar(primera)

    def showEvent(self, e):
        super().showEvent(e)
        if not self._reloj.isActive():
            self._reloj.start()
        try:                                             # v5.99: la tira enseña el video de Inicio (sus fotogramas, en un hilo)
            import posiciones_pro as POS
            self._barra.poner_video(POS.video_actual())
            import propuestas_ui
            propuestas_ui.buscar(self, POS.video_actual(), self._hay_propuestas)
        except Exception:
            pass

    def _hay_propuestas(self, s):
        self._sesion = s
        self._b_prop.setVisible(s is not None)

    def _ver_propuestas(self):
        if self._sesion is not None:
            import propuestas_ui
            propuestas_ui.abrir(self.window(), self._sesion)

    def hideEvent(self, e):
        super().hideEvent(e)
        self._reloj.stop()
        for c in self._tarjetas:
            c.poner_visible(False)
        self._vista.tic(False)

    def _aplicar_pro(self):
        """Con la Edición PRO activa (o «Visuales: no» en Inicio) los efectos clásicos no se aplican y no se enseñan; sin ella, se ven como siempre."""
        try:
            import edicion_pro
            pro = bool(edicion_pro.en_juego())                  # el interruptor (v5.57: también con el Tema 5 / 6)
        except Exception:
            pro = False
        pliega = pro or not F.activado()                        # F.activado(): el chip «Visuales» de Inicio
        for w in [self._f_saltos] + list(getattr(self._f_saltos, 'etiquetas', [])):     # el zoom alterno es un efecto visual: con la PRO (o «Visuales: no») no se aplica
            w.setVisible(not pliega)

    # -- v5.93 «Escenario»: pestañas + tres columnas
    def resizeEvent(self, e):
        super().resizeEvent(e)
        izq, centro = getattr(self, '_izq', None), getattr(self, '_centro', None)
        if izq is None or centro is None:
            return
        a = self.width()                                 # (la ventana puede ser estrecha: los lados ceden antes que las opciones)
        ai, ac = (440, 380) if a >= 2000 else (400, 330) if a >= 1650 else (340, 290) if a >= 1350 else (300, 250)
        if izq.width() != ai:
            izq.setFixedWidth(ai)
            self._lateral.setFixedWidth(ai)
        if centro.width() != ac:
            centro.setFixedWidth(ac)
        QTimer.singleShot(0, self._ajustar_rejillas)   # (tras colocar las columnas: el alto que tienen las opciones)

    def _ajustar_rejillas(self):
        """v5.99: las tarjetas de opciones crecen hasta llenar el alto de su columna (sin banda vacía abajo ni desplazar)."""
        der = getattr(self, '_der', None)
        estilos = getattr(self, '_estilos_pro', None)
        if der is None or estilos is None or not ui.vivo(der):
            return
        for sec in estilos.secciones:
            rej = getattr(sec, 'slider', None)
            if rej is None or not hasattr(rej, 'poner_alto_max'):
                continue
            try:
                from PySide6.QtCore import QPoint
                y = rej.mapTo(sec.opciones, QPoint(0, 0)).y()
            except Exception:
                y = 40
            rej.poner_alto_max(der.height() - 18 * 2 - y - 6)   # (los márgenes de la columna: 18 arriba y abajo)

    def _envolver(self, pila, w, margenes=(0, 0, 0, 0)):
        """Una columna con su barra de desplazamiento (solo si no cabe: la página entera ya no se desplaza)."""
        env = ui.Desplazable(pila, margenes=margenes, espacio=0, estirar_final=False)
        env.agregar(w, 1)
        pila.addWidget(env)
        return env

    def _pintar_todo(self):
        """«Todo por ti» puesto o no: la escena en lugar de las opciones."""
        si = self._b_todo.isVisibleTo(self._lateral) and self._b_todo.puesto()
        for w in (self._izq, self._centro, self._der):
            w.setVisible(not si)
        self._resto_lateral.setVisible(si)
        self._escena_todo.setVisible(si)
        if si:
            self._cuerpo.setCurrentWidget(self._pag_pro)
            self._vista.tic(False)

    def _cambio_todo(self, _si):
        self._pintar_todo()
        if self._al_cambiar:
            self._al_cambiar()

    def _elegir_seccion(self, clave):
        if self._b_todo.puesto():                    # v6.14: elegir una sección es llevarlo tú: «Todo por ti» se quita
            self._b_todo.click()
        self._seleccionar(clave)

    def _seleccionar(self, clave):
        """Abre la sección `clave`: sus dos columnas y, en el escenario, su opción en uso (Ritmo, a todo el ancho, sin escenario)."""
        self._actual = clave
        self._barra.marcar(clave)
        sec = self._estilos_pro.seccion(clave)
        cols = self._paginas_sec.get(clave)
        if sec is not None and cols is not None:
            self._cuerpo.setCurrentWidget(self._pag_pro)
            self._pila_info.setCurrentWidget(cols[0])
            self._pila_opc.setCurrentWidget(cols[1])
            cols[0].arriba()
            cols[1].arriba()
            QTimer.singleShot(0, self._ajustar_rejillas)
            sec._ver(sec.elegida())                      # → self._ver
        else:
            self._cuerpo.setCurrentWidget(self._env_ritmo)
            self._env_ritmo.arriba()
            self._vista.tic(False)
        self._pintar_todo()

    def _ver(self, clave, ident):
        if clave != self._actual:
            return
        sec = self._estilos_pro.seccion(clave)
        if sec is None:
            return
        nombre, mp4, jpg = sec.opcion(ident)
        self._vista.poner(ident, nombre, mp4, jpg, en_uso=ident == sec.elegida(), detalle=sec.detalle(ident))

    def _usar_vista(self, ident):
        sec = self._estilos_pro.seccion(self._actual)
        if sec is not None:
            sec._elegir(ident)
            self._vista.confirmar()                      # v5.93 (ronda 2): el aro y el check de confirmación sobre el ejemplo

    def _otra_vez(self, ident):
        self._vista.reiniciar()
        sec = self._estilos_pro.seccion(self._actual)
        if sec is not None and sec.clave == 'gancho':          # la intro, con su sonido (como al elegirla)
            sec._oir_gancho(ident)

    def _pintar_barra(self):
        """Cada pestaña: su punto verde si GO la pone (y su estado: «Violeta · Riser 1», «Apagado» o, en Ritmo, cuántas pausas quita)."""
        for sec in self._estilos_pro.secciones:
            f = self._barra.filas.get(sec.clave)
            if f is not None:
                f.poner(estado=sec.estado_corto, on=bool(sec._var_on.get()))
        f = self._barra.filas.get('ritmo')
        if f is not None:
            try:
                p = self._f_pausas.valor()
            except Exception:
                p = 'no'
            f.poner(estado={'suave': tr('Pocas pausas'), 'normal': tr('Normal'), 'fuerte': tr('Todas')}.get(p, tr('Apagado')),
                    on=p in ('suave', 'normal', 'fuerte'))

    # -- construcción
    def _tarjeta(self, titulo, descripcion):
        t = Tarjeta(espacio=12, margenes=(28, 24, 28, 22))     # (v5.93: la cabecera grande de la sección abierta, como las de la PRO)
        t.capa.addWidget(Etiqueta(titulo, 26, peso='extra', color='#FFFFFF'))
        t.capa.addWidget(Etiqueta(descripcion, 14, color=TEXT_MUTED, envolver=True))
        return t

    @staticmethod
    def _niveles(nombre_no, detalle_no, d_suave, d_normal, d_fuerte):
        return [('no', nombre_no, detalle_no), ('suave', tr('Suave'), d_suave, False), ('normal', tr('Normal'), d_normal, False), ('fuerte', tr('Fuerte'), d_fuerte, False)]

    def _fila(self, capa, tipo, titulo, ayuda, opciones, actual, pref, defecto='no', guardar=None, ancho=None):
        """Un ajuste con su ejemplo: título, una línea de ayuda y la fila de tarjetas animadas (una por opción). Lo que se toca se guarda en la preferencia `pref`."""
        etiquetas = [Etiqueta(titulo, 15, peso='medio', color='#E0EBFB')] if titulo else []
        if ayuda:
            etiquetas.append(Etiqueta(ayuda, 12, color=TEXT_MUTED, envolver=True))
        for e in etiquetas:
            capa.addWidget(e)
        validas = {o[0] for o in opciones}
        fila = FilaCartas(tipo, opciones, actual if actual in validas else defecto, guardar or (lambda k, p=pref: _guardar({p: k})), ancho=ancho)
        fila.etiquetas = etiquetas                         # (para esconder el ajuste entero: título, ayuda y tarjetas)
        capa.addWidget(fila)
        self._tarjetas.extend(fila.tarjetas)
        return fila

    # -- cambios
    def refrescar(self):
        """Al volver a la página se vuelve a leer todo: las opciones pueden haber cambiado en Inicio o al elegir un estilo."""
        try:
            op = F.opciones_guardadas()
            for fila, clave in ((self._f_saltos, 'fx_zoom_saltos'), (self._f_pausas, 'fx_pausas')):
                fila.poner(op.get(clave))
            self._estilos_pro.refrescar()
            self._aplicar_pro()
            self._pintar_barra()
            self._b_todo.refrescar()
            if self._actual:
                self._seleccionar(self._actual)
        except Exception:
            pass

    # -- las vistas previas solo se mueven mientras se ven
    def _tic(self):
        visible_pagina = self.isVisible()
        for c in self._tarjetas:
            v = visible_pagina and not c.visibleRegion().isEmpty()
            c.poner_visible(v)
            if v:
                getattr(c, 'refrescar_vista', c.update)()          # (v5.82: solo la imagen y solo con un cuadro nuevo)
        self._vista.tic(visible_pagina and self._cuerpo.currentWidget() is self._pag_pro)   # v5.93: el escenario (lo único que se mueve)
        if visible_pagina:
            self._barra.tic()                                       # (los iconos animados de la barra: la fila abierta y la de debajo del ratón)
