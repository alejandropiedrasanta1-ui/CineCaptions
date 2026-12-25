# CineCaptions · By Cinema Productions
# 1_codigo/mejoras_ui.py — v6.14: «Mejoras» en Efectos: voz sin ruido, canción del video, cámara lenta y color por persona. Sus dibujos, lo que vale cada una y sus selectores.
"""
mejoras_ui.py  (v6.14)
----------------------
Las cuatro valen para todo el video, con la Edición PRO y con «Todo por ti»: van juntas en una tecla del muelle que se abre en cuatro (en las tres clásicas, un botón con su menú).
Qué hacen lo deciden voz_limpia.py, camara_lenta.py y quien_habla.py; aquí solo se eligen y se enseñan.

    OPCIONES[que]                  preferencia, nombre y [(valor, nombre, dibujo)]; `que`: 'voz' | 'cancion' | 'lenta' | 'color'
    actual(que)                    el valor en uso. De fábrica 'no'; la voz, con «Todo por ti» y sin haber elegido nada, 'auto' (lo mismo que hace todo_por_ti)
    dibujo(que)                    el dibujo que toca según ese valor
    falta(que)                     '' o por qué no se puede: en este equipo (se mira una vez, en un hilo: `mirar`) o con el estilo en uso
    puestas()                      cuántas no están en «No» · resumen(): lo que dice el lector de pantalla
    Selector(que, al_cambiar)      las opciones en un Mosaico y, debajo, su aviso o por qué no se puede
    Cuatro(padre, al_cambiar)      las cuatro tarjetas, que salen volando de su tecla, una detrás de otra
    menu(boton, al_cambiar)        lo mismo, en un menú
"""
import math

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QVBoxLayout, QWidget, QWidgetAction

import motions_opciones as mo
import movimiento as mov
import opciones_ui
import qt_kit as ui
from i18n import tr
from qt_kit import Etiqueta

OPCIONES = {
    'voz': ('pro_voz_limpia', 'Voz sin ruido', (('no', 'No', 'voz_sucia'), ('auto', 'Automático', 'voz_auto'), ('si', 'Siempre', 'voz_limpia'))),
    'cancion': ('pro_musica_video', 'Canción del video', (('no', 'No', 'cancion_no'), ('bajar', 'Bajar', 'cancion_bajar'), ('quitar', 'Quitar', 'cancion_quitar'))),
    'lenta': ('pro_camara_lenta', 'Cámara lenta', (('no', 'No', 'camara_normal'), ('auto', 'Automático', 'camara_lenta'))),
    'color': ('pro_color_persona', 'Color por persona', (('no', 'No', 'color_igual'), ('auto', 'Automático', 'color_persona'))),
}
AVISO = {'cancion': 'Si alguien canta, su voz se queda'}
VRAM_MINIMA_MB = 1500                    # (menos es la gráfica del procesador: un cuadro intermedio le cuesta más de lo que camara_lenta espera)
_FALTA = {}


# ======================================================================================================================== lo que vale
def _todo():
    try:
        import todo_por_ti
        return bool(todo_por_ti.activo())
    except Exception:
        return False


def actual(que):
    import ajustes_ui
    pref, _n, ops = OPCIONES[que]
    v = str(ajustes_ui.leer_prefs().get(pref) or ('auto' if que == 'voz' and _todo() else 'no'))
    return v if v in [k for k, _x, _d in ops] and not falta(que) else 'no'


def poner(que, valor):
    import ajustes_ui
    ajustes_ui.guardar_prefs({OPCIONES[que][0]: valor})


def dibujo(que, valor=None):
    v = valor or actual(que)
    return next(d for k, _n, d in OPCIONES[que][2] if k == v)


def falta(que):
    return _FALTA.get(que, '') or ('' if que != 'color' or _colorea() else 'Solo en los Estilos 2, 6, 7 y 8')


def _colorea():
    """¿El estilo en uso puede llevar dos colores? (con «Todo por ti» lo elige la IA: puede tocarle uno de esos)"""
    if _todo():
        return True
    try:
        import edicion_pro
        import plantillas
        import quien_habla
        return plantillas.tema_base(edicion_pro._estilo_go(edicion_pro._prefs())) in quien_habla.ESTILOS
    except Exception:
        return False


def puestas():
    return sum(actual(q) != 'no' for q in OPCIONES)


def resumen():
    return '. '.join(f"{tr(n)}: {tr(falta(q) or next(x for k, x, _d in ops if k == actual(q)))}" for q, (_p, n, ops) in OPCIONES.items())


def _mira():
    """(en un hilo) {que: motivo}: sin su modelo, o la cámara lenta sin una tarjeta de verdad (de cualquier marca: el motor va por DirectML; en Mac, la de Apple)."""
    import camara_lenta
    import ficha_equipo
    import quien_habla
    import voz_limpia
    sale = {q: '' if m.modelo() is not None else 'Falta su modelo' for q, m in (('voz', voz_limpia), ('cancion', voz_limpia), ('lenta', camara_lenta), ('color', quien_habla))}
    if not sale['lenta'] and not any(g.get('fabricante') == 'Apple' or (g.get('vram_mb') or 0) >= VRAM_MINIMA_MB for g in ficha_equipo.de_esta_sesion().get('gpus') or []):
        sale['lenta'] = 'Necesita tarjeta gráfica'
    return sale


def mirar(quien, al_saber):
    """Una vez por sesión; `al_saber()` en el hilo de la interfaz, en cuanto se sabe."""
    if _FALTA:
        al_saber()
        return

    def fin(sale, error):
        if error is None:
            _FALTA.update(sale)
        al_saber()
    ui.correr_en_hilo(quien, _mira, fin)


# ======================================================================================================================== los dibujos (lienzo de 48 × 48, 0,0 en el centro)
_VUELTA = 2.0 * math.pi


def _voz(p, u, c, q, limpio, a=1.0):
    """La voz en nueve barras y, encima, el ruido que la ensucia. `limpio(x)`: cuánto ruido queda ahí (0 = nada). Todo da vueltas enteras en `c` segundos."""
    for j in range(-4, 5):
        x, forma = j * 4.9, math.exp(-(j / 2.9) ** 2) * (0.74 + 0.26 * math.cos(j * 2.1))
        h = 4.0 + 25.0 * forma * (0.80 + 0.20 * math.sin(_VUELTA * 2 * u / c + j * 0.9))
        s = limpio(x)
        mo._bc(p, x, 0, 3.3, h, q.c, a * s, 1.7)
        mo._bc(p, x, 0, 3.3 + 0.5 * (1 - s), h, q.a, a * (1 - s), 1.9)
    raya = []
    for i in range(33):
        x = -22.0 + i * 1.375
        s = limpio(x)
        y = (7.5 + 3.0 * math.sin(i * 1.7)) * (1 if i % 2 else -1) * (0.65 + 0.35 * math.sin(_VUELTA * (3 + i % 4) * u / c + i * 2.3)) * s
        raya.append((x, y, s))
    for (x0, y0, s0), (x1, y1, s1) in zip(raya, raya[1:]):
        if s0 + s1 > 0.05:
            mo._l(p, [(x0, y0), (x1, y1)], q.mal, 0.95 * a * min(1.0, s0 + s1), 1.5)
    for i in range(9):                                     # (motas: lo que chisporrotea por encima y por debajo)
        x, y = -20.0 + (i * 17.3) % 40.0, (13.0 + (i * 5.7) % 7.0) * (1 if i % 2 else -1)
        t = _VUELTA * (2 + i % 3) * u / c + i * 1.9
        mo._o(p, x + 1.4 * math.sin(t), y + 1.2 * math.cos(t * 1.0), 1.15, q.mal, a * limpio(x) * (0.55 + 0.45 * math.sin(t)))


def _pasada(p, u, ini, fin, q, a=1.0):
    """La barra que limpia, de izquierda a derecha: (x, limpio)."""
    k = mov.suave(mo._t(u, ini, fin))
    x = -26.0 + 52.0 * k
    if 0.0 < k < 1.0:
        mo._bc(p, x, 0, 7.5, 40, q.b, 0.24 * a, 3.6)
        mo._bc(p, x, 0, 2.6, 43, q.b, a, 1.3)
    return x


@mo._m('voz_sucia', 2.4, 0.5)
def _voz_sucia(p, u, q):
    """El vídeo se queda con su ruido."""
    _voz(p, u, 2.4, q, lambda _x: 1.0)


@mo._m('voz_limpia', 3.4, 0.92)
def _voz_limpia(p, u, q):
    """Una pasada y la onda sucia se queda limpia; al final el ruido vuelve a entrar, para poder repetirlo."""
    x = -26.0 + 52.0 * mov.suave(mo._t(u, 0.45, 1.35))
    vuelve = mov.suave(mo._t(u, 2.85, 3.35))
    _voz(p, u, 3.4, q, lambda v: max(vuelve, mo._t(v, x - 1.0, x + 3.0) if x < 25.9 else 0.0))
    _pasada(p, u, 0.45, 1.35, q)
    k = mo._t(u, 1.35, 1.75)
    if 0.0 < k < 1.0:
        mo._estrella(p, 17, -16, 6.5 * math.sin(math.pi * k), q.b, 1.0, 70 * k)


@mo._m('voz_auto', 4.2, 2.37)
def _voz_auto(p, u, q):
    """La IA escucha: con la voz limpia no hace nada; llega el ruido, se despierta y lo quita."""
    llega, x = mov.suave(mo._t(u, 0.85, 1.35)), -26.0 + 52.0 * mov.suave(mo._t(u, 1.95, 2.75))
    _voz(p, u, 4.2, q, lambda v: llega * (mo._t(v, x - 1.0, x + 3.0) if x < 25.9 else 0.0))
    _pasada(p, u, 1.95, 2.75, q)
    k = mov.bota(mo._t(u, 1.35, 1.75)) * (1.0 - mov.suave(mo._t(u, 3.35, 3.75)))
    mo._estrella(p, 16.5, -16.5, 3.2 + 4.6 * k, q.b, 0.55 + 0.45 * min(1.0, max(0.0, k)), 90 * mo._t(u, 1.35, 2.0) + 90 * mo._t(u, 3.35, 3.75))


def _brazo(p, g, q, a=1.0, mano=None):
    """El brazo derecho, girado `g` grados (0 = abajo; 1 = arriba)."""
    v = math.radians(66.0 - 128.0 * g)
    x, y = 1.6 + 16.0 * math.cos(v), 4.6 + 16.0 * math.sin(v)
    mo._l(p, [(1.6, 4.6), (x, y)], q.g, a, 5.0)
    mo._o(p, x, y, 3.3, mano or q.a, a)


def _cuadros(p, q, puestos, viva=-1.0):
    """La tira de abajo: dos cuadros de verdad en las puntas y, entre medias, los que se inventan. `puestos`: 0 a 5."""
    for i in range(7):
        x, real = -19.2 + i * 6.4, i in (0, 6)
        k = 1.0 if real else mov.bota(mo._t(puestos, i - 1, i - 0.2))
        if k > 0.02:
            mo._bc(p, x, 19.5, 5.0 * k, 6.4 * k, q.c if real else q.a, 1.0, 1.4)
    if viva >= 0:
        mo._bc(p, -19.2 + 38.4 * viva, 19.5, 1.6, 10.5, q.b, 1.0, 0.8)


def _quien(p, q):
    mo._persona(p, -5.5, 1.5, 0.98, q.g)


@mo._m('camara_normal', 2.0, 0.42)
def _camara_normal(p, u, q):
    """El gesto, a su velocidad: arriba y abajo en un momento, y entre un cuadro y otro no hay nada."""
    g = mov.suave(mo._t(u, 0.20, 0.46)) - mov.suave(mo._t(u, 1.05, 1.31))
    _quien(p, q)
    _brazo(p, g, q)
    _cuadros(p, q, 0.0, g)


@mo._m('camara_lenta', 4.0, 2.30)
def _camara_lenta(p, u, q):
    """El mismo gesto se estira: por donde pasó de golpe van saliendo los cuadros de en medio, y el brazo sube por ellos."""
    lento = mo._t(u, 0.55, 2.75)
    g = mov.suave(lento) - mov.suave(mo._t(u, 3.35, 3.75))
    fuera = 1.0 - mov.suave(mo._t(u, 3.05, 3.45))
    _quien(p, q)
    for i in range(5):                                     # (la estela: cada cuadro inventado se queda donde se hizo)
        e = (i + 1) / 6.0
        _brazo(p, e, q, 0.42 * fuera * mo._t(g, e - 0.02, e + 0.10))
    _brazo(p, g, q)
    _cuadros(p, q, 5.0 * min(1.0, g * 1.18) * fuera if u < 3.45 else 0.0, g)


def _nota(p, x, y, k, c, a=1.0, giro=0.0):
    """Dos corcheas unidas."""
    if a > 0.01 and k > 0.05:
        with mo._en(p, x, y, k, giro):
            for dx, dy in ((-6.0, 7.0), (6.5, 4.6)):
                mo._o(p, dx, dy, 4.0, c, a)
                mo._bc(p, dx + 2.9, dy - 7.4, 2.4, 15.5, c, a, 1.0)
            mo._pol(p, [(-4.3, -9.4), (10.6, -12.2), (10.6, -7.0), (-4.3, -4.2)], c, a, 1.0)


def _delante(p, u, c, q, k=1.0):
    """Tu voz, delante: cinco barras gordas que hablan."""
    for j in range(-2, 3):
        h = (9.0 + 13.0 * math.exp(-(j / 1.5) ** 2)) * (0.72 + 0.28 * math.sin(_VUELTA * 3 * u / c + j * 1.3)) * k
        mo._bc(p, -7.0 + j * 6.4 * k, 9.5, 4.3 * k, h, q.a, 1.0, 2.1)


def _cancion(p, u, c, q, lejos, queda):
    """La nota se aleja hasta `lejos` (0 a 1) y se queda en `queda` de opaca; las rayas dicen que se va."""
    v = mov.suave(mo._t(u, 0.55, 1.35)) * (1.0 - mov.suave(mo._t(u, c - 0.65, c - 0.10)))
    bota = 1.6 * abs(math.sin(_VUELTA * 2 * u / c)) * (1.0 - v)
    x, y, k = 5.0 + 11.0 * v * lejos, -7.0 - 8.0 * v * lejos - bota, 1.12 - 0.72 * v * lejos
    if 0.05 < mo._t(u, 0.55, 1.35) < 0.95:
        for i in range(3):
            mo._l(p, [(x - 7 - 3 * i, y + 8 + 2.4 * i), (x - 10 - 3 * i, y + 10.4 + 2.4 * i)], q.b, 0.8 - 0.22 * i, 1.8)
    _nota(p, x, y, k, q.b, 1.0 - (1.0 - queda) * v, -10.0 * v * lejos)
    _delante(p, u, c, q, 0.84 + 0.20 * v)


@mo._m('cancion_no', 2.4, 0.3)
def _cancion_no(p, u, q):
    """La canción y la voz, a la vez."""
    _nota(p, 5.0, -7.0 - 1.8 * abs(math.sin(_VUELTA * 2 * u / 2.4)), 1.12, q.b)
    _delante(p, u, 2.4, q, 0.84)


@mo._m('cancion_bajar', 3.6, 2.0)
def _cancion_bajar(p, u, q):
    """La nota se va un poco atrás y ahí se queda, floja."""
    _cancion(p, u, 3.6, q, 0.72, 0.55)


@mo._m('cancion_quitar', 3.6, 1.12)
def _cancion_quitar(p, u, q):
    """La nota se va del todo: queda la voz."""
    _cancion(p, u, 3.6, q, 1.35, 0.0)


def _dos(p, u, q, uno, otro):
    """Dos personas que hablan por turnos; su frase sale debajo, en su color."""
    a = mov.suave(mo._t(u, 0.0, 0.18)) - mov.suave(mo._t(u, 1.55, 1.75))
    b = mov.suave(mo._t(u, 1.75, 1.95)) - mov.suave(mo._t(u, 3.35, 3.55))
    for x, v, c in ((-11.5, a, uno), (11.5, b, otro)):
        habla = v * (0.5 + 0.5 * math.sin(_VUELTA * 9 * u / 3.6))
        k = 0.80 + 0.12 * v
        mo._persona(p, x, -8.0 - 1.4 * habla, k, q.g, 0.50 + 0.50 * v)
        mo._bc(p, x, -11.0 - 1.4 * habla, 4.6, 1.2 + 3.4 * habla, c if v > 0.3 else q.p, 0.35 + 0.65 * v, 1.6)
    fuera = 1.0 - mov.suave(mo._t(u, 3.30, 3.55))
    for y, ini, c, ws in ((9.5, 0.12, uno, (13.0, 9.0, 11.0)), (17.6, 1.87, otro, (9.0, 14.0, 10.0))):
        x = -(sum(ws) + 2 * 2.6) / 2.0
        for i, w in enumerate(ws):
            e = mov.bota(mo._t(u, ini + 0.30 * i, ini + 0.30 * i + 0.28))
            mo._bc(p, x + w / 2.0, y, w * e, 5.0 * min(1.0, e), c, fuera, 2.0)
            x += w + 2.6


@mo._m('color_igual', 3.6, 2.75)
def _color_igual(p, u, q):
    """Hable quien hable, los captions son del mismo color."""
    _dos(p, u, q, q.c, q.c)


@mo._m('color_persona', 3.6, 2.75)
def _color_persona(p, u, q):
    """Cada una con el suyo."""
    _dos(p, u, q, q.a, q.b)


@mo._m('mejoras', 3.2, 1.35)
def _mejoras(p, u, q):
    """Una tecla que se abre en cuatro: la onda, la nota, los cuadros y las dos personas; cada una da un salto y se vuelven a juntar."""
    k = mov.bota(mo._t(u, 0.10, 0.62)) * (1.0 - mov.suave(mo._t(u, 2.70, 3.10)))
    for i, (sx, sy, c) in enumerate(((-1, -1, q.a), (1, -1, q.b), (-1, 1, q.d), (1, 1, q.a))):
        s = math.sin(math.pi * mo._t(u, 0.80 + 0.42 * i, 1.16 + 0.42 * i))
        with mo._en(p, sx * 10.6 * k, sy * 10.6 * k - 2.2 * s, 1.0 + 0.12 * s, 90.0 * (1.0 - k) * sx):
            mo._bc(p, 0, 0, 18.4, 18.4, c, 1.0, 5.0)
            t = q.o
            if i == 0:
                for j, h in ((-1, 5.0), (0, 10.0), (1, 5.0)):
                    mo._bc(p, j * 4.3, 0, 2.5, h, t, k, 1.2)
            elif i == 1:
                _nota(p, -0.6, 1.4, 0.52, t, k)
            elif i == 2:
                for j in (-1, 0, 1):
                    mo._bc(p, j * 4.6, 0, 3.3, 7.0 if j else 10.5, t, k, 1.0)
            else:
                for x in (-3.8, 3.8):
                    mo._persona(p, x, 1.2, 0.36, t, k)


# ======================================================================================================================== el selector
class Selector(QWidget):
    """Lo que abre su tecla en el Escenario."""

    def __init__(self, que, al_cambiar=None, padre=None, lado=58, tam=12.5):
        super().__init__(padre)
        self.que, self._al = que, al_cambiar
        c = QVBoxLayout(self)
        c.setContentsMargins(0, 0, 0, 0)
        c.setSpacing(16)                                   # (la elegida asoma un poco por debajo de su hueco)
        self.ops = opciones_ui.Mosaico([(k, tr(n), d) for k, n, d in OPCIONES[que][2]], actual(que), lado=lado, tam=tam)
        self.ops.setAccessibleName(tr(OPCIONES[que][1]))
        self.ops.elegida.connect(self._elige)
        c.addWidget(self.ops)
        self.motivo = Etiqueta('', 12.5, peso='medio')
        c.addWidget(self.motivo)
        self.refrescar()

    def refrescar(self):
        no = falta(self.que)
        m = _FALTA.get(self.que, '')                      # (v6.15: solo si falta algo que se puede arreglar; lo demás se ve apagado)
        self.ops.setEnabled(not no)
        self.ops.poner(actual(self.que), False)
        self.ops.setAccessibleDescription(tr(m) if m else '')
        self.motivo.setText(tr(m) if m else '')
        self.motivo.setVisible(bool(m))
        self.setFixedHeight(self.ops.height() + (16 + self.motivo.sizeHint().height() if m else 0))      # (con el globo cerrado, Qt no vuelve a medir)

    def _elige(self, k):
        poner(self.que, k)
        if self._al is not None:
            self._al(k)


def Cuatro(padre, al_cambiar):
    """El globo de la tecla «Mejoras»: cuatro tarjetas en dos filas. Cada una sale de la tecla por su cuenta (escenario_ui.Globo, con sus fotos una detrás de otra)."""
    import piel_ui
    from escenario_ui import Globo
    from PySide6.QtWidgets import QGridLayout
    cuerpo = QWidget()
    cuerpo.setProperty('panel', True)                      # (el globo no pone otra tarjeta debajo: aquí ya hay cuatro)
    g = QGridLayout(cuerpo)
    g.setContentsMargins(0, 0, 0, 0)
    g.setSpacing(14)
    tarjetas, selectores = [], []
    for i, (que, (_pref, nombre, _ops)) in enumerate(OPCIONES.items()):
        t = QWidget()
        c = QVBoxLayout(t)
        c.setContentsMargins(20, 16, 20, 20)
        c.setSpacing(10)
        c.addWidget(Etiqueta(tr(nombre), 15, peso='negrita', color='#FFFFFF'))
        sel = Selector(que, lambda _k: al_cambiar(), lado=54)
        c.addWidget(sel)
        c.addStretch(1)
        piel_ui.vestir(t, 'dialogo')
        g.addWidget(t, i // 2, i % 2)
        tarjetas.append(t)
        selectores.append(sel)
    g.setColumnStretch(0, 1)
    g.setColumnStretch(1, 1)
    globo = Globo(padre, [cuerpo], 676)
    globo.trozos, globo.selectores = tarjetas, selectores
    return globo


def menu(boton, al_cambiar):
    """Primero cuál de las cuatro (con lo que vale ahora); al elegirla, sus opciones en el mismo sitio."""
    m = ui.Menu(boton)
    for que, (_pref, nombre, ops) in OPCIONES.items():
        ahora = next(n for k, n, _d in ops if k == actual(que))
        opciones_ui.agregar(m, dibujo(que), f'{tr(nombre)}:  {tr(ahora)}', lambda q=que: ui.despues(0, lambda: _menu_de(boton, q, al_cambiar), boton))
    m.mostrar(boton.mapToGlobal(QPoint(0, boton.height() + 6)), ancla=boton)


def _menu_de(boton, que, al_cambiar):
    m, no = ui.Menu(boton), falta(que)

    def elegir(k):
        poner(que, k)
        al_cambiar()
    for k, n, d in OPCIONES[que][2]:
        a = opciones_ui.agregar(m, d, tr(n), lambda k=k: elegir(k), elegida=k == actual(que))
        a.setEnabled(not no)
    if no or que in AVISO:
        nota, a = Etiqueta(tr(no or AVISO[que]), 12.5, color='#C6D2E6'), QWidgetAction(m)      # (un renglón de texto: apagado como opción apenas se leía)
        nota.setContentsMargins(16, 6, 16, 8)
        a.setDefaultWidget(nota)
        a.setText(nota.text())
        m.addAction(a)
    m.mostrar(boton.mapToGlobal(QPoint(0, boton.height() + 6)))
