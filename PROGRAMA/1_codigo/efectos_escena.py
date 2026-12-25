# CineCaptions · By Cinema Productions
# 1_codigo/efectos_escena.py — v6.14: la página Efectos con la composición «Escenario»: el efecto en su pedestal, sus opciones flotando y las secciones en el muelle.
"""
efectos_escena.py  (v6.14)
--------------------------
El usuario eligió la propuesta C, «Escenario» (2026-12-24). Con una apariencia que tenga piel, la página Efectos es esta; con las tres de siempre, la de efectos_pagina. Lo
que se elige y se guarda no cambia (estilos_pro, pro_lateral_ui, intros_gancho, efectos_visuales): SeccionEscena hereda de SeccionEstilo y solo cambia cómo se toca.

    muelle      una tecla por sección (con un punto si GO la pone; al señalarla, la palabra gigante dice cuál es) · el carácter del sonido · la cúpula «Todo por ti»
    cartas      las opciones: tocarla la elige y vuela al pedestal (la intro, además, suena)
    izquierda   Activado en GO · Posición (la tira de tu vídeo y las marcas) · Ver otra vez (su aro es el avance del ejemplo)
    derecha     lo que se personaliza: colores, sonido, zoom, dónde, intensidad. Cada tecla abre su globo
Ritmo es una sección más: las pausas en las cartas y, sin la Edición PRO, el zoom alterno en su tecla.
"""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath
from PySide6.QtWidgets import QVBoxLayout, QWidget

import efectos_visuales as F
import estilos_pro as EST
import motions_opciones as mo
import movimiento as mov
import opciones_ui
import piel_ui
import qt_kit as ui
from efectos_pro_ui import SIN_POSICION, SeccionEstilo, SeccionEstilosPro, armar_paso
from escena_lienzo import PIEL, Escena, Ficha, Pieza, PiezaPalanca, PiezaTecla, PiezaTodo, Pose, cae, lim
from escenario_ui import Escenario, Globo
from i18n import tr
from pieles.base import Estado, ruta
from qt_kit import Boton, Etiqueta, StringVar

# la palabra gigante de cada sección (el título entero lo dice el lector de pantalla)
CORTO = {'gancho': 'Gancho', 'detras': 'Detrás', 'emoji': 'Emojis', 'pildora': 'Píldora', 'motions_completo': 'Motions', 'kit': 'Kit', 'escenas': 'Escenas', 'graficos': 'Gráficos',
         'broll': 'B-roll', 'ritmo': 'Ritmo', 'sonido': 'Sonido', 'mejoras': 'Mejoras', 'propuestas': 'A · B · C'}
SU_VISOR = ('detras',)              # su vista de posiciones trae el vídeo en grande: el panel, a todo el ancho
PAUSAS = (('no', 'No quitar'), ('suave', 'Pocas pausas'), ('normal', 'Normal'), ('fuerte', 'Todas'))


class _Nada:
    """Lo que la sección de siempre escribe y aquí no se enseña."""

    def __getattr__(self, _n):
        return lambda *a, **k: self

    def isHidden(self):
        return True


class _AlValor:
    """Donde SeccionEstilo.refrescar escribe el valor de un color, del sonido o del zoom: aquí, en su tecla."""

    def __init__(self, tecla, color):
        self.tecla, self.es_color = tecla, color

    def poner(self, valor, activo=None):
        t = self.tecla
        if self.es_color:
            if t.color != (valor or ''):
                t.color = valor or ''
                t.ensucia()
        else:
            t.poner_nombre(f'{t.titulo}: {valor}')


# ======================================================================================================================== una sección
class SeccionEscena(SeccionEstilo):
    """La lógica de una sección (qué está elegido, colores, sonido, zoom, posiciones), con teclas y globos."""

    def _armar(self, seccion, opcion):
        self.s, self.clave, self._hueco, self._pos, self._en_pos = seccion, seccion['clave'], None, None, False
        self.escena = self.parentWidget().escena
        self._panel, self._abierta = True, True
        self._cab = self._lbl_estado = self.slider = _Nada()
        self._var_on = ui.BooleanVar(False)
        self._cuerpo = QWidget(self)                       # (donde SeccionEstilo cuelga la tira de colores antes de que se la lleve su globo)
        self._capa_cuerpo, self._fila_colores = QVBoxLayout(self._cuerpo), QWidget()
        self._capa_cuerpo.addWidget(self._fila_colores)
        self._tira, self._muestras, self._v_hex = None, [], StringVar('')
        self._tira_s = self._tira_z = self._b_propio = _Nada()
        self._botones_s, self._botones_z, self._globos, self.cartas = {}, {}, {}, {}
        self._opciones = {'': (tr('Automático'), *EST.previa(self.clave, ''))}
        self._opciones.update({v['id']: (tr(v['nombre']), *EST.previa(self.clave, v['id'])) for v in seccion['variantes']})
        yield
        self.teclas, self.chips = [], {}
        for hueco, etiqueta in seccion['colores']:
            t = self._tecla(mo.HUECO.get((self.clave, hueco)) or mo.HUECO.get(hueco) or 'color_acento', tr(etiqueta), lambda _=0, h=hueco: self._abrir_globo(h))
            self.chips[hueco] = _AlValor(t, True)
        self._chip_sonido = self._chip_zoom = None
        if seccion.get('sonidos'):
            self._chip_sonido = _AlValor(self._tecla('sonido_intro', tr('Sonido'), lambda: self._abrir_globo('sonido')), False)
        if seccion.get('zooms'):
            self._chip_zoom = _AlValor(self._tecla('zoom', tr('Zoom'), lambda: self._abrir_globo('zoom')), False)
        self._ajustes, self._botones_aj, self._teclas_aj = [], [], []
        for pref, etiqueta, opciones in seccion.get('ajustes') or []:
            var = StringVar(tr(opciones[0][1]))
            self._ajustes.append((pref, opciones, var))
            self._teclas_aj.append(self._tecla('emojis', tr(etiqueta), lambda _=0, p=pref: self._abrir_globo(p)))
        self.refrescar()

    def _tecla(self, dibujo, titulo, pulsar):
        t = PiezaTecla(self.escena, dibujo, titulo, pulsar)
        t.titulo, t.visible = titulo, False
        t.colocada()
        self.teclas.append(t)
        return t

    def fichas(self):
        return [Ficha(i, n, jpg, mp4) for i, (n, mp4, jpg) in self._opciones.items()]

    # -- los globos: el control de siempre, dentro
    def _tecla_de(self, que):
        if que in self.chips:
            return self.chips[que].tecla
        if que in ('sonido', 'zoom'):
            return (self._chip_sonido if que == 'sonido' else self._chip_zoom).tecla
        return next(t for t, (p, _o, _v) in zip(self._teclas_aj, self._ajustes) if p == que)

    def _abrir_globo(self, que):
        g = self._globos.get(que)
        t = self._tecla_de(que)
        if g is None:
            g = self._globos[que] = Globo(self.escena, [Etiqueta(t.titulo, 16, peso='negrita', color='#FFFFFF'), self._dentro(que)], 316)
        if que in self.chips:                              # (la tira de colores es una para todos los huecos: se muda al globo que se abre)
            self._hueco = que
            self._v_hex.set(((EST.leer().get(self.clave) or {}).get('c') or {}).get(que, ''))
            g.layout().addWidget(self._asegurar_tira())
            self._tira.show()
            self._pintar_muestras()
        g.alternar(t)

    def _dentro(self, que):
        if que in self.chips:
            return self._asegurar_tira()
        if que in ('sonido', 'zoom'):
            import intros_gancho
            uno = [('', tr('El de la intro'))]
            if que == 'sonido':
                ops = uno + [(v['id'], tr(v['nombre'])) for v in self.s['variantes']] + [(intros_gancho.SIN_SONIDO, tr('Sin sonido'))]
                self._tira_s, self._botones_s = self._tira_opciones(ops, self._poner_sonido)
                self._b_propio = Boton(tr('Tu sonido…'), self._elegir_sonido_propio, tipo='fantasma', alto=30, tam=12)
                self._tira_s.layout().addWidget(self._b_propio)
                w = self._tira_s
            else:
                ops = uno + [(z, tr(n)) for z, n in intros_gancho.NOMBRES_ZOOM.items()] + [(intros_gancho.SIN_ZOOM, tr('Sin zoom'))]
                self._tira_z, self._botones_z = self._tira_opciones(ops, self._poner_zoom)
                w = self._tira_z
            w.show()
            self.refrescar()
            return w
        pref, opciones, var = next(a for a in self._ajustes if a[0] == que)

        def elegir(k):
            var.set(tr(dict(opciones)[k]))
            self._cambio_ajuste(pref, opciones, var)
            self._marcar_ajustes()
        m = opciones_ui.Mosaico([(k, tr(n), self._dibujo(pref, k)) for k, n in opciones], lado=46, tam=11.5, columnas=2 if len(opciones) == 4 else 0)
        m.elegida.connect(elegir)
        self._botones_aj.append((m, opciones, var))
        self._marcar_ajustes()
        return m

    @staticmethod
    def _dibujo(pref, k):
        return (mo.DONDE if 'donde' in pref else mo.FUERZA).get(k, 'emojis')

    def cerrar_globos(self):
        for g in self._globos.values():
            g.cerrar()

    def _cerrar_tira(self, refrescar=True):                # («Cerrar» de la tira de colores)
        self.cerrar_globos()

    # -- estado
    def _marcar_ajustes(self):
        super()._marcar_ajustes()
        for t, (pref, opciones, var) in zip(getattr(self, '_teclas_aj', ()), self._ajustes):       # la tecla enseña lo que está puesto
            k = next((k for k, n in opciones if tr(n) == str(var.get())), opciones[0][0])
            t.poner_nombre(f'{t.titulo}: {var.get()}')
            d = self._dibujo(pref, k)
            if t.latido.clave != d:
                t.latido.poner(d)

    def _refrescar_panel(self, d, nombre, extra_s, propios, on):
        """Dónde va: lo dibuja la tira de tu vídeo (en «Posición») y el número de marcas, en su tecla."""
        import posiciones_pro as POS
        from efectos_panel_ui import duracion_video
        try:
            ruta = POS.video_actual()
        except Exception:
            ruta = None
        self.marcas, tramos = 0, [(0.0, 1.0, '')] if self.clave == 'gancho' else []
        dur = duracion_video(ruta, self, self.refrescar) if ruta else None
        if ruta and self.clave != 'gancho':
            try:
                img = POS._imagen_rapida(ruta)
                m = (POS.leer_linea(ruta, img) if img else POS.leer(ruta)).get(self.clave) or {}
            except Exception:
                m = {}
            ts = list(m.get('ts') or [])
            self.marcas, tramos = len(ts), [(t, t + 1.2, '') for t in ts]
        self.lugar = (dur, tramos)
        al = getattr(self, 'al_lugar', None)
        if al is not None:
            al(self)

    # -- la «Posición» va en su panel (lo abre la página)
    def mostrar_posiciones(self, si):
        al = getattr(self, 'al_posicion', None)
        if al is not None:
            al(bool(si))

    def vista_posiciones(self):
        if self._pos is None and self.clave not in SIN_POSICION:
            import posiciones_pro as POS
            self._pos = POS.VistaPosiciones(self.clave)
            self._pos.listo.connect(self._listo_posiciones)
            self._pos.linea.marca_puesta.connect(self._encender_al_marcar)
            self._pos.cambio.connect(self.refrescar)
            self._pos.volver.connect(lambda: self.mostrar_posiciones(False))
        return self._pos

    def _ver(self, _ident):
        pass

    def _elegir(self, ident):
        EST.guardar_variante(self.clave, ident)
        self.refrescar()
        self.cambio.emit()
        if self.clave == 'gancho':
            self._oir_gancho(ident)


class SeccionesEscena(SeccionEstilosPro):
    FABRICA = SeccionEscena

    def __init__(self, escena, padre, **k):
        self.escena = escena
        super().__init__(padre, panel=True, **k)


# ======================================================================================================================== «Posición»: la tira de tu vídeo y sus marcas
class PanelPosicion(QWidget):
    """Al lado del pedestal: dónde va cada efecto en tu vídeo (TiraTiempo) y, debajo, las marcas del que está abierto."""

    def __init__(self, padre, cerrar):
        super().__init__(padre)
        self.setProperty('panel', True)
        piel_ui.vestir(self, 'dialogo')
        self.capa = QVBoxLayout(self)
        self.capa.setContentsMargins(16, 16, 16, 26)
        self.capa.setSpacing(12)
        from efectos_panel_ui import TiraTiempo
        self.tira = TiraTiempo()
        self.tira.IZQ = 138
        self.capa.addWidget(self.tira)
        self.vista = None
        self.env = ui.Desplazable(self, margenes=(0, 0, 0, 0), espacio=0, estirar_final=False)      # (si la ventana es baja, la vista se desplaza)
        self.env.hide()
        self.capa.addWidget(self.env, 1)
        self.b_listo = Boton(tr('Listo'), cerrar, tipo='primario', alto=34, tam=13)      # (las marcas traen el suyo; el gancho y el ritmo solo enseñan la tira)
        self.capa.addWidget(self.b_listo, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.hide()

    def poner(self, vista):
        if self.vista is not vista:
            if self.vista is not None:
                self.vista.hide()
                self.vista.setParent(None)
            self.vista = vista
            if vista is not None:
                self.env.agregar(vista, 1)
        self.b_listo.setVisible(vista is None)
        self.env.setVisible(vista is not None)
        if vista is not None:
            vista.show()
            vista.abrir()

    def sitio(self, caja):
        """Sin marcas que poner, solo lo que ocupa la tira."""
        r = caja.toRect()
        if self.vista is None:
            r.setHeight(min(r.height(), 250))
        return r


# ======================================================================================================================== «Todo por ti»: los carteles
class PiezaCarteles(Pieza):
    """La escena de «Todo por ti» (todo_ui) en mitad del escenario: se abre en círculo desde la cúpula y se recoge en ella."""
    CAPA = 46

    def __init__(self, escena):
        super().__init__(escena)
        self.visible, self._t, self._u = False, 0.0, ui.Resorte(0.0, 90.0, 19.0)

    def poner(self, si):
        import todo_ui
        if si:
            self._t = 0.0 if not self.visible else self._t
        self.visible = self.visible or si
        self._u.objetivo = 1.0 if si else 0.0
        self._ciclo = todo_ui.BEAT * len(todo_ui.PALABRAS)
        if mov.quieto() or not self.escena.isVisible():
            self._u.poner(self._u.objetivo)
            self.visible = si
        else:
            self.escena.mover(self)
        self.colocada()

    def aire(self):
        return 2.0

    def aparcar(self):
        super().aparcar()
        self._u.poner(self._u.objetivo)
        self.visible = self._u.x > 0.5

    def paso(self, dt):
        s = self._u.paso(dt)
        if not s and self._u.objetivo < 0.5:
            self.visible = False
        super().paso(dt)
        return s

    def tic(self, dt):
        if self.visible and not mov.quieto():
            self._t = (self._t + dt) % self._ciclo
            self.escena.sucio(self.zona)

    def dibuja(self, p, r, q):
        import math

        import todo_ui
        u = lim(self._u.x)
        p.save()
        s = ruta(r, max(10.0, PIEL.RADIO * 1.4))
        if u < 0.995:
            o = self.escena.cupula.r.center() - self.r.center()
            d = u * (math.hypot(r.width(), r.height()) + 20)
            c = QPainterPath()
            c.addEllipse(QPointF(o), d, d)
            s = s.intersected(c)
        p.setClipPath(s, Qt.ClipOperation.IntersectClip)
        todo_ui.EscenaTodo._pintar(p, r, self._t, todo_ui.Colores())
        p.restore()


# ======================================================================================================================== el escenario de Efectos
class EscenarioEfectos(Escenario):
    def __init__(self, padre):
        super().__init__(padre)
        self.panel_ancho = False
        self.panel, self.con_panel, self.con_todo, self.estrecho, self.al_estrechar = None, False, False, False, None
        self.carteles = PiezaCarteles(self)
        self.repetir, self.palabras = None, []
        self.colocar = self._todo_en_su_sitio

    def _todo_en_su_sitio(self, W, H):
        k = self.k
        ancho = W / k
        antes, self.estrecho = self.estrecho, ancho < 1240 or W < 1180 or self.panel_ancho      # (sin sitio para el pedestal y el panel a la vez; «detrás de ti» trae su propio visor)
        if antes != self.estrecho and self.al_estrechar is not None:
            self.al_estrechar()
        self.sitio = ((680 - ancho / 2 + 312) if self.con_panel and not self.estrecho else 680.0, 404.0, 564.0)
        self._colocar(W, H)
        arriba, abajo = max(88.0, 100 * k), self.muelle.r.top() - 16 * k
        x = 30 * k if self.estrecho else self.pedestal.r.right() + 14 * k
        self.caja_panel = QRectF(x, arriba, W - 30 * k - x, abajo - arriba)
        pie = min(abajo + 2 * k, self.cupula.r.top() + 30 * k) if self.cupula is not None and not self.cupula.r.isEmpty() else abajo      # (la cúpula, montada en el borde: sin tapar la palabra)
        self.carteles.r = QRectF(40 * k, arriba, W - 80 * k, pie - arriba)
        if self.panel is not None:
            self.panel.setGeometry(self.panel.sitio(self.caja_panel))

    def calentar(self):
        self.por_calentar = [lambda x=x: self.titulo.calentar(x) for x in self.palabras]

    def showEvent(self, e):
        super().showEvent(e)
        self.calentar()

    def en_reposo(self, dt):
        if self.con_todo:
            self.carteles.tic(dt)
            return
        super().en_reposo(dt)
        t = self.repetir
        if t is not None and t.visible and self._tic % 3 == 0:
            a = round(self.video.avance() * 40) / 40.0
            if t.avance != a:
                t.avance = a
                self.sucio(t.zona)

    def zonas_ocupadas(self):
        if self.con_todo:
            return [x.r.toAlignedRect() for x in (self.carteles, self.muelle, self.cupula)]
        return super().zonas_ocupadas() + ([self.caja_panel.toAlignedRect()] if self.con_panel else [])


# ======================================================================================================================== la página
class PaginaEscena(QWidget):
    """Lo mismo hacia fuera que efectos_pagina.PaginaEfectos: armar_paso, completar, refrescar."""

    def __init__(self, padre=None, al_cambiar=None, por_partes=False):
        super().__init__(padre)
        self._al_cambiar, self._actual, self._teclas = al_cambiar, None, {}
        self._pasos = self._armar()
        if not por_partes:
            self.completar()

    def armar_paso(self):
        return armar_paso(self)

    def completar(self):
        while self.armar_paso():
            pass

    def _armar(self):
        c = QVBoxLayout(self)
        c.setContentsMargins(0, 0, 0, 0)
        self.escena = e = EscenarioEfectos(self)
        c.addWidget(e)
        e.elegida.connect(self._elegida)
        e.al_estrechar = self._ver_piezas
        yield
        self._sw = PiezaPalanca(e, tr('Activado en GO'), self._palanca)
        self._b_pos = PiezaTecla(e, 'posicion', tr('Posición'), self._posicion)
        self._b_otra = e.repetir = PiezaTecla(e, 'ver_otra_vez', tr('Ver otra vez'), self._otra_vez)
        e.izquierda = [self._sw, self._b_pos, self._b_otra]
        yield
        self._estilos_pro = SeccionesEscena(e, self, por_partes=True)
        self._estilos_pro.hide()
        while self._estilos_pro.armar_paso():
            yield
        self._estilos_pro.cambio.connect(self._cambio)
        self._zoom = PiezaTecla(e, 'zoom', tr('Zoom alterno en cada corte'), self._abrir_zoom)
        self._zoom.visible = False
        for sec in self._estilos_pro.secciones:
            self._tecla_seccion(sec.clave, tr(sec.s['titulo']))
            sec.al_lugar, sec.al_posicion = self._lugar, self._posiciones
        self._tecla_seccion('ritmo', tr('Ritmo: quitar pausas'))
        import sonido_caracter_ui as SC                     # el carácter del sonido: vale para todo el vídeo, así que va aparte de las secciones y siempre a la vista
        self._t_sonido = PiezaTecla(e, SC.DIBUJO[SC.actual()], tr('Carácter del sonido'), self._abrir_sonido)
        self._t_sonido.aparte = True
        self._anuncia(self._t_sonido, 'sonido')
        e.palabras.append(tr(CORTO['sonido']))
        e.muelle.teclas.append(self._t_sonido)
        import mejoras_ui as MJ                             # la voz sin ruido y la cámara lenta: también para todo el vídeo, y también con «Todo por ti»
        self._t_mejoras = PiezaTecla(e, 'mejoras', tr('Mejoras'), self._abrir_mejoras)
        self._anuncia(self._t_mejoras, 'mejoras')
        e.palabras.append(tr(CORTO['mejoras']))
        e.muelle.teclas.append(self._t_mejoras)
        import propuestas_motion                            # noqa: F401  (trae su dibujo)
        self._t_prop = PiezaTecla(e, 'tres_propuestas', tr('Tus tres propuestas'), self._ver_propuestas)      # las que ya hay guardadas de este vídeo
        self._t_prop.visible, self._t_prop.insignia, self._sesion = False, '3', None
        self._anuncia(self._t_prop, 'propuestas')
        e.palabras.append(tr(CORTO['propuestas']))
        e.muelle.teclas.append(self._t_prop)
        yield
        import todo_ui
        if todo_ui.disponible():
            e.cupula = PiezaTodo(e, self._cambio_todo)
        self._espera = ui.QTimer(self)                      # (señalar una sección un momento: la palabra gigante dice cuál es)
        self._espera.setSingleShot(True)
        self._espera.setInterval(150)
        self._espera.timeout.connect(self._asoma)
        self._pintar_muelle()
        self._pintar_mejoras()
        MJ.mirar(self, self._pintar_mejoras)
        primera = next(iter(self._teclas), None)
        if primera:
            self._seleccionar(primera, False)
        self._pintar_todo(False)
        for z in e.piezas:
            z.colocada()

    def _tecla_seccion(self, clave, titulo):
        t = PiezaTecla(self.escena, mo.SECCION.get(clave, 'estilo'), titulo, lambda: self._elegir_seccion(clave), marcable=True)
        self._anuncia(t, clave)
        self._teclas[clave] = t
        self.escena.palabras.append(tr(CORTO.get(clave, clave)))
        self.escena.muelle.teclas.append(t)

    def _anuncia(self, t, clave):
        """Al señalar esa tecla, la palabra gigante dice cuál es."""
        antes = t.senalar

        def senalar(si):
            antes(si)
            self._bajo = clave if si else None
            self._espera.start()
        t.senalar = senalar

    def _buscar_propuestas(self):
        import posiciones_pro as POS
        import propuestas_ui
        propuestas_ui.buscar(self, POS.video_actual(), self._hay_propuestas)

    def _hay_propuestas(self, s):
        e, t, self._sesion = self.escena, self._t_prop, s
        if t.visible == (s is not None):
            return
        t.visible = s is not None
        if e.tamano:
            e.recolocar()
            if t.visible and e.isVisible():
                c = t.r.center()
                t.venir(Pose(c.x(), c.y() + 90 * e.k, 0.1, 40, 0.0), 0.1, 0.42)

    def _ver_propuestas(self):
        if self._sesion is not None:
            import propuestas_ui
            propuestas_ui.abrir(self.window(), self._sesion)

    def showEvent(self, e):
        super().showEvent(e)
        if self._pasos is None:
            self._buscar_propuestas()

    def _abrir_sonido(self):
        if self._g_sonido is None:
            import sonido_caracter_ui as SC
            self._sonido = SC.SelectorCaracter(lambda k: self._t_sonido.latido.poner(SC.DIBUJO[k]))
            self._g_sonido = Globo(self.escena, [Etiqueta(tr('Carácter del sonido'), 16, peso='negrita', color='#FFFFFF'), self._sonido], 320, self._sonido.callar)
        self._sonido.refrescar()
        self._g_sonido.alternar(self._t_sonido)
        if self._g_sonido.abierto():
            self._sonido.preparar()

    def _abrir_mejoras(self):
        if self._g_mejoras is None:
            import mejoras_ui as MJ
            self._g_mejoras = MJ.Cuatro(self.escena, self._pintar_mejoras)
        for sel in self._g_mejoras.selectores:
            sel.refrescar()
        self._g_mejoras.alternar(self._t_mejoras)

    def _pintar_mejoras(self):
        """En su tecla, cuántas de las cuatro va a usar GO."""
        import mejoras_ui as MJ
        t, n = self._t_mejoras, MJ.puestas()
        t.insignia, t.apagada = str(n) if n else '', not n
        t.toque.setAccessibleDescription(MJ.resumen())
        t.ensucia()

    _bajo = _g_zoom = _g_sonido = _g_mejoras = None

    def _asoma(self):
        c = self._bajo or self._actual
        if c and not self.escena.con_todo and not self.escena.con_panel:
            self.escena.titulo.poner(tr(CORTO.get(c, c)))

    # -- elegir
    def seccion(self, clave=None):
        return self._estilos_pro.seccion(clave or self._actual)

    def _elegir_seccion(self, clave):
        cup = self.escena.cupula
        if cup is not None and cup.puesto():               # elegir una sección es llevarlo tú: «Todo por ti» se quita
            cup._cambia()
        self._espera.stop()
        self._seleccionar(clave)

    def _fichas_ritmo(self):
        base = F.carpeta_efectos() / 'previas'
        return [Ficha(k, tr(n), *((base / f'pausas_{k}.jpg', base / f'pausas_{k}.mp4') if k != 'no' else (None, None)), dibujo='ritmo_igual' if k == 'no' else '') for k, n in PAUSAS]

    def _seleccionar(self, clave, animar=True):
        e, cambia, sec = self.escena, clave != self._actual, self.seccion(clave)
        if self._actual and cambia and self.seccion() is not None:
            self.seccion().cerrar_globos()
        self._actual = clave
        e.muelle.marcar(self._teclas.get(clave))
        elegida = sec.elegida() if sec is not None else self._pausas()
        if e.con_panel and e.panel_ancho != (clave in SU_VISOR):
            e.panel_ancho = clave in SU_VISOR
            e.mudar(lambda: None, 0.42)
        if cambia:
            nuevas = sec.teclas if sec is not None else [self._zoom]
            for t in e.derecha:
                if t not in nuevas:
                    t.visible = False
                    t.colocada()
            e.derecha = list(nuevas)
        ver_zoom = sec is None and self._con_zoom()
        for t in e.derecha:
            t.visible = sec is not None or ver_zoom
        self._sw.visible = sec is not None
        self._b_pos.visible = True
        if e.tamano and cambia:
            e.colocar(float(e.width()), float(e.height()))
        for i, t in enumerate(e.izquierda + e.derecha):
            t.colocada()
            if cambia and animar and t.visible and e.isVisible():
                c = t.r.center()
                t.venir(Pose(c.x() + (-40 if t in e.izquierda else 40) * e.k * -1, c.y(), 0.1, 0, 0.0), 0.20 + 0.03 * (i % 4), 0.26)
        if cambia:
            e.poner_fichas(sec.fichas() if sec is not None else self._fichas_ritmo(), elegida, animar)
            e.titulo.poner(tr(CORTO.get(clave, clave)), animar)
        elif e._elegida != elegida:                        # (cambió desde fuera: la recomendación de un estilo)
            e.elegir(elegida, avisar=False)
        self._pintar_seccion()
        self._ver_piezas()
        if e.con_panel:
            self._llenar_panel()

    def _elegida(self, ident):
        sec = self.seccion()
        if sec is not None:
            sec._elegir(ident)
        else:
            from efectos_pagina import _guardar
            _guardar({'fx_pausas': ident})
            self._ritmo = ident
            self._cambio()

    _ritmo = None

    def _pausas(self):
        v = self._ritmo or F.opciones_guardadas().get('fx_pausas')
        return v if v in dict(PAUSAS) else 'no'

    # -- las teclas de la izquierda
    def _palanca(self):
        sec = self.seccion()
        if sec is not None:
            sec._var_on.set(not sec._var_on.get())
            sec._cambio_on()

    def _otra_vez(self):
        self.escena.video.otra_vez()
        sec = self.seccion()
        if sec is not None and sec.clave == 'gancho':
            sec._oir_gancho(sec.elegida())

    def _con_zoom(self):
        """El zoom alterno es un efecto visual: con la Edición PRO (o «Visuales: no») no se aplica, y no se enseña."""
        try:
            import edicion_pro
            return not edicion_pro.en_juego() and F.activado()
        except Exception:
            return F.activado()

    def _abrir_zoom(self):
        if self._g_zoom is None:
            from efectos_pagina import FilaCartas, _guardar
            self._f_saltos = FilaCartas('saltos', [('no', tr('Sin zoom'), '', True), ('suave', tr('Suave'), '', False), ('normal', tr('Normal'), '', False), ('fuerte', tr('Fuerte'), '', False)],
                                        F.opciones_guardadas().get('fx_zoom_saltos'), lambda k: _guardar({'fx_zoom_saltos': k}), ancho=126)
            self._g_zoom = Globo(self.escena, [Etiqueta(tr('Zoom alterno en cada corte'), 16, peso='negrita', color='#FFFFFF'), self._f_saltos], 588)
        self._f_saltos.poner(F.opciones_guardadas().get('fx_zoom_saltos'))
        self._g_zoom.alternar(self._zoom)
        opciones_ui.reloj().pedir(self)

    def paso(self, _dt):
        """Los ejemplos del zoom alterno, solo con su globo abierto; y la tira de «Posición», con su panel."""
        g, p = self._g_zoom, self.escena.panel
        va = g is not None and g.isVisible()
        for c in self._f_saltos.tarjetas if g is not None else ():
            c.poner_visible(va)
            if va:
                c.refrescar_vista()
        if p is not None and p.isVisible():
            p.tira.tic()
            va = True
        return va or (g is not None and g.abierto())

    # -- «Posición»
    def _posicion(self):
        self._posiciones(not self.escena.con_panel)

    def _posiciones(self, si):
        e = self.escena
        if si == e.con_panel or e.con_todo:
            return
        if si and e.panel is None:
            e.panel = PanelPosicion(e, lambda: self._posiciones(False))
            from efectos_panel_ui import MarcaSeccion
            for c, t in self._teclas.items():
                e.panel.tira.agregar(MarcaSeccion(c, t.nombre, c))
            e.panel.tira.elegida.connect(self._elegir_seccion)
            self._pintar_muelle()
            for sec in self._estilos_pro.secciones:
                self._lugar(sec)
        self._b_pos.meta('elegido', 1.0 if si else 0.0)

        def hacer():
            e.con_panel, e.con_cartas, e.panel_ancho = si, not si, si and self._actual in SU_VISOR
            if e.cupula is not None:
                e.cupula.visible = not si
        e._recoger(e.cartas) if si else None
        e.mudar(hacer, 0.46)
        self._ver_piezas()
        if si:
            self._llenar_panel()
            self._entra_panel()
        else:
            e.panel.hide()
            e.panel.poner(None)
            e._abanico(0.10)
            if e.cupula is not None:
                c = e.cupula.r.center()
                e.cupula.venir(Pose(c.x(), c.y(), 0.0, -25, 1.0), 0.12, 0.36)
            self._asoma()

    def _ver_piezas(self):
        """Lo que se esconde mientras el panel o los carteles ocupan el escenario."""
        e = self.escena
        if self._pasos is not None:                        # (aún a medio armar)
            return
        tapa = e.con_todo or (e.con_panel and e.estrecho)
        sec = self.seccion()
        for z in (e.pedestal, e.video, e.titulo, e.letrero):
            z.ver(not tapa)
        for z in e.izquierda:
            z.ver(not e.con_todo and not (tapa and z is not self._b_pos) and (sec is not None or z is not self._sw))
        for z in e.derecha:
            z.ver(not tapa and (sec is not None or self._con_zoom()))

    def _entra_panel(self):
        """Entra desde la derecha, frenando."""
        p, e = self.escena.panel, self.escena
        p.show()
        p.raise_()
        opciones_ui.reloj().pedir(self)
        if mov.quieto() or not e.isVisible():
            return
        meta, n = p.sitio(e.caja_panel), [0]

        def sube():
            n[0] += 1
            u = min(1.0, n[0] / 16.0)
            if p.isVisible():
                p.move(meta.x() + round((1 - mov.sale(u)) * meta.width() * 0.55), meta.y())
                if u < 1.0:
                    ui.despues(16, sube, p)
        sube()

    def _llenar_panel(self):
        e, sec = self.escena, self.seccion()
        t = e.panel.tira
        t.marcar(self._actual)
        try:
            import posiciones_pro as POS
            t.poner_video(POS.video_actual())
        except Exception:
            pass
        e.panel.poner(sec.vista_posiciones() if sec is not None else None)
        e.panel.setGeometry(e.panel.sitio(e.caja_panel))

    def _lugar(self, sec):
        """Dónde va esa sección: en la tira y, si es la abierta, en la tecla «Posición»."""
        p = self.escena.panel
        if p is not None and sec.clave in p.tira.filas:
            p.tira.poner_lugar(sec.clave, *sec.lugar)
        if sec.clave == self._actual:
            self._pintar_seccion()

    # -- «Todo por ti»
    def _cambio_todo(self, _si):
        self._pintar_todo()
        self._pintar_mejoras()                             # (con «Todo por ti», la voz pasa a Automático si nadie la eligió)
        if self._al_cambiar:
            self._al_cambiar()

    def _pintar_todo(self, animar=True):
        e = self.escena
        si = e.cupula is not None and e.cupula.puesto()
        if si == e.con_todo:
            return
        if si and e.con_panel:
            self._posiciones(False)
        e.con_todo = si
        e.con_cartas = not si
        if self.seccion() is not None:
            self.seccion().cerrar_globos()
        e.muelle.marcar(None if si else self._teclas.get(self._actual))
        for t in self._teclas.values():
            t.apagada = si or not self._encendida.get(t, False)
            t.ensucia()
        e.carteles.poner(si)
        if si:
            e._recoger(e.cartas)
            e.video.parar()
            c = e.cupula.r.center()
            for t in e.izquierda + e.derecha:              # (las teclas se las traga la cúpula)
                if t.visible and animar:
                    t.irse(Pose(c.x(), c.y(), 0.2, 0, 0.0), 0.0, 0.16)
            ui.despues(260 if animar and e.isVisible() and not mov.quieto() else 0, self._ver_piezas, self)
        else:
            self._ver_piezas()
            e._abanico(0.12)
            e.titulo.estampar(0.10)

    # -- pintar
    _encendida = {}

    def _pintar_muelle(self):
        """En cada tecla, su punto si GO la pone."""
        filas = self.escena.panel.tira.filas if self.escena.panel is not None else {}
        self._encendida = {}
        for c, t in self._teclas.items():
            sec = self.seccion(c)
            on = bool(sec._var_on.get()) if sec is not None else self._pausas() != 'no'
            estado = sec.estado_corto if sec is not None else tr(dict(PAUSAS)[self._pausas()]) if on else tr('Apagado')
            self._encendida[t] = on
            t.punto, t.apagada = on, not on
            t.toque.setAccessibleDescription(estado)
            t.ensucia()
            if c in filas:
                filas[c].poner(estado=estado, on=on)

    def _pintar_seccion(self):
        """La palanca, la luz del pedestal y las marcas de la sección abierta."""
        sec, e = self.seccion(), self.escena
        on = bool(sec._var_on.get()) if sec is not None else True
        self._sw.meta('elegido', 1.0 if on else 0.0)
        e.pedestal.luz(1.0 if on else 0.0)
        n = getattr(sec, 'marcas', 0) if sec is not None else 0
        ins = str(n) if n else ''
        if self._b_pos.insignia != ins:
            self._b_pos.insignia = ins
            self._b_pos.ensucia()

    def _cambio(self):
        self._pintar_muelle()
        self._pintar_seccion()

    def refrescar(self):
        """Al volver a la página: las opciones pueden haber cambiado desde Inicio, desde Estilo o al elegir un estilo."""
        self.completar()
        self._ritmo = None
        import sonido_caracter_ui as SC
        if self._t_sonido.latido.clave != SC.DIBUJO[SC.actual()]:
            self._t_sonido.latido.clave = SC.DIBUJO[SC.actual()]
            self._t_sonido.latido.quieta()
        self._estilos_pro.refrescar()
        self._pintar_muelle()
        self._pintar_mejoras()
        if self.escena.cupula is not None:
            self.escena.cupula.refrescar()
        self._pintar_todo(False)
        if self._actual:
            self._seleccionar(self._actual, False)

    def zona_guia(self):
        """Lo que señala la guía (coordenadas de la ventana)."""
        r = self.escena.pedestal.r.toAlignedRect()
        return r.translated(self.escena.mapTo(self.window(), r.topLeft()) - r.topLeft())

    def hideEvent(self, e):
        super().hideEvent(e)
        if self._actual and self.seccion() is not None:
            self.seccion().cerrar_globos()
        for g in (self._g_zoom, self._g_sonido, self._g_mejoras):
            if g is not None:
                g.cerrar()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape and self.escena.con_panel:
            self._posiciones(False)
            return
        super().keyPressEvent(e)
