# CineCaptions · By Cinema Productions
# 1_codigo/fichas_ui.py — v6.15: las palabras como fichas que saltan (en vez de un cuadro de texto «separadas por comas» con sus instrucciones).
"""
fichas_ui.py  (v6.15)
---------------------
Pedido (2026-12-25): «menos texto y más motions». «Mis palabras» pedía escribir una lista con comas y explicaba cómo.
Ahora cada palabra es una ficha: se escribe, Intro (o coma) y salta a su sitio; el aspa la
quita y las demás se corren. Pegar «a, b, c» pone tres.

    Fichas(lista, al_cambiar, sugerencia, separar)         .lista() · .poner(lista) · .anadir(texto) · .confirmar() (lo que quede a medio escribir entra)
    con_marco(fichas)                                      el hueco con barra de desplazamiento donde van

Todo lo pinta un solo widget: nada de un QWidget por ficha. Los muelles son los de la casa (qt_kit.motor_resortes); con «reducir animaciones» van directas.
"""
import math

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

import motions_opciones as mo
import movimiento as mov
import qt_kit as ui
import vestido
from i18n import tr

ALTO, SEP, ENTRADA, ASPA = 36.0, 8.0, 168, 22.0


def separar_comas(texto):
    vistas, salida = set(), []
    for t in str(texto or '').replace('\n', ',').replace(';', ',').split(','):
        t = ' '.join(t.split())
        if t and t.lower() not in vistas:
            vistas.add(t.lower())
            salida.append(t)
    return salida


class _Ficha:
    __slots__ = ('texto', 'x', 'y', 'w', 'tam', 'encima', 'sacude', 'fuera')

    def __init__(self, texto, x=0.0, y=0.0, w=60.0, tam=1.0):
        self.texto, self.w, self.fuera = texto, w, False
        self.x, self.y = ui.Resorte(x, 300.0, 30.0), ui.Resorte(y, 300.0, 30.0)
        self.tam, self.encima, self.sacude = ui.Resorte(tam, 420.0, 22.0), ui.Resorte(0.0, 380.0, 34.0), 0.0


class Fichas(QWidget):
    """Una lista de palabras editable. `al_cambiar()` después de cada cambio."""
    def __init__(self, lista=(), al_cambiar=None, sugerencia='', separar=None, padre=None):
        super().__init__(padre)
        self._al_cambiar, self._separar = al_cambiar, separar or separar_comas
        self.al_escribir = None                                               # (se llama con cada letra: a_medias() dice lo que va escrito)
        self._f = ui.fuente(14, peso='medio')
        self._fm = QFontMetricsF(self._f)
        self._fichas, self._senalada, self._alto = [], None, 0
        self._entrada = ui.Entrada(None, placeholder=str(sugerencia), alto=int(ALTO), tam=14, padre=self, ancho=ENTRADA)
        self._entrada.setAccessibleName(tr('Añadir palabras'))
        self._entrada.textEdited.connect(self._escribe)
        self._entrada.returnPressed.connect(self.confirmar)
        self._entrada.installEventFilter(self)
        self.setFocusProxy(self._entrada)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.poner(lista)

    # ---------------------------------------------------------------- lo que contiene
    def lista(self):
        return [f.texto for f in self._fichas if not f.fuera]

    def poner(self, lista):
        """Otra lista entera (otro idioma, las de fábrica): entran una detrás de otra."""
        self._fichas = [_Ficha(t, w=self._ancho(t)) for t in self._limpia(lista)]
        self._colocar(True)
        if self.isVisible() and not mov.quieto():
            for i, f in enumerate(self._fichas):
                f.tam.poner(-0.10 * min(i, 14))                              # (por debajo de cero espera su turno)
                f.tam.objetivo = 1.0
            ui.motor_resortes.pedir(self)
        self.update()

    def _limpia(self, lista):
        return [str(t) for t in lista or () if str(t).strip()]

    def _busca(self, texto):
        return next((f for f in self._fichas if not f.fuera and f.texto.lower() == texto.lower()), None)

    def anadir(self, texto):
        """Las palabras de `texto`, a sus fichas. La que ya estaba se sacude en vez de repetirse."""
        nuevas = 0
        for t in self._separar(texto):
            ya = self._busca(t)
            if ya is not None:
                ya.sacude = 1.0
                continue
            e = self._entrada.geometry()
            f = _Ficha(t, e.x(), e.y(), self._ancho(t), 0.55)
            f.tam.objetivo = 1.0
            self._fichas.append(f)
            nuevas += 1
        self._colocar()
        if nuevas and self._al_cambiar:
            self._al_cambiar()
        return nuevas

    def quitar(self, ficha):
        ficha.fuera, ficha.tam.objetivo = True, 0.0
        self._senalada = None
        self._colocar()
        if self._al_cambiar:
            self._al_cambiar()

    def confirmar(self):
        t = self._entrada.text()
        if t.strip():
            self._entrada.clear()
            self.anadir(t)

    def _escribe(self, t):
        if ',' in t or ';' in t:
            self.confirmar()
        if self.al_escribir:
            self.al_escribir()

    def a_medias(self):
        return self._entrada.text().strip()

    # ---------------------------------------------------------------- dónde va cada una
    def _ancho(self, texto):
        return min(self._fm.horizontalAdvance(texto), 260.0) + 16.0 + ASPA + 6.0

    def _colocar(self, ya=False):
        x, y, W = 2.0, 2.0, max(200.0, self.width() - 4.0)
        for f in self._fichas:
            if f.fuera:
                continue
            if x > 2.0 and x + f.w > W:
                x, y = 2.0, y + ALTO + SEP
            f.x.objetivo, f.y.objetivo = x, y
            x += f.w + SEP
        if x > 2.0 and x + ENTRADA > W:
            x, y = 2.0, y + ALTO + SEP
        self._entrada.move(int(x), int(y))
        self._reservar(int(y + ALTO + 4))
        if ya or mov.quieto() or not self.isVisible():
            for f in self._fichas:
                f.x.poner(f.x.objetivo), f.y.poner(f.y.objetivo), f.tam.poner(f.tam.objetivo)
            self._fichas = [f for f in self._fichas if not f.fuera]
        else:
            ui.motor_resortes.pedir(self)
        self.update()

    def _reservar(self, alto):
        if alto != self._alto:
            self._alto = alto
            self.setFixedHeight(alto)

    def paso_resorte(self, dt):
        sigue = False
        for f in list(self._fichas):
            vivo = [f.x.paso(dt), f.y.paso(dt), f.tam.paso(dt), f.encima.paso(dt)]
            if f.sacude > 0.0:
                f.sacude = max(0.0, f.sacude - dt / 0.45)
                vivo.append(True)
            if f.fuera and f.tam.x <= 0.05:
                self._fichas.remove(f)
            sigue = sigue or any(vivo)
        self.update()
        return sigue

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if e.size().width() != e.oldSize().width():
            self._colocar(True)

    # ---------------------------------------------------------------- el ratón y el teclado
    def _rect(self, f):
        return QRectF(f.x.x, f.y.x, f.w, ALTO)

    def _en(self, punto):
        return next((f for f in reversed(self._fichas) if not f.fuera and self._rect(f).contains(punto)), None)

    def _senala(self, f):
        if f is not self._senalada:
            for g in self._fichas:
                g.encima.objetivo = 1.0 if g is f else 0.0
            self._senalada = f
            if f is not None:
                self.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                self.unsetCursor()
            ui.motor_resortes.pedir(self)

    def mouseMoveEvent(self, e):
        self._senala(self._en(e.position()))

    def leaveEvent(self, e):
        self._senala(None)
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        f = self._en(e.position())
        if e.button() != Qt.MouseButton.LeftButton:
            return
        if f is None:
            self._entrada.setFocus()
        else:
            self.quitar(f)

    def eventFilter(self, obj, e):
        if obj is self._entrada and e.type() == QEvent.Type.KeyPress and e.key() == Qt.Key.Key_Backspace and not self._entrada.text():
            f = next((g for g in reversed(self._fichas) if not g.fuera), None)
            if f is not None:
                self.quitar(f)
                return True
        return super().eventFilter(obj, e)

    # ---------------------------------------------------------------- pintado
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        q, piel = mo.paleta(self), mo.piel()
        for i, f in enumerate(self._fichas):
            k = max(0.0, f.tam.x)
            if k <= 0.02:
                continue
            r = self._rect(f)
            p.save()
            p.translate(r.center() + QPointF(5.0 * math.sin(f.sacude * 22.0) * f.sacude, 0))
            p.scale(k, k)
            if f.fuera:
                p.setOpacity(min(1.0, k))
            r.moveCenter(QPointF(0, 0))
            tinta = self._cuerpo(p, r, f, i, q, piel)
            self._dentro(p, r, f, tinta, q)
            p.restore()
        p.end()

    def _cuerpo(self, p, r, f, i, q, piel):
        """La pastilla de la ficha; devuelve el color de lo que lleva encima."""
        v = max(0.0, min(1.0, f.encima.x))
        if piel is not None:
            return str(ui.QColorReal(ui._piel.superficie(p, r, self, n=2, encima=v, s=i + 1).color).name())
        p.setPen(QPen(mo._k(q.a, 0.55 + 0.45 * v), 1.4))
        p.setBrush(mo._k(q.a, 0.14 + 0.12 * v))
        rad = vestido.radio(ALTO / 2.0, ALTO)
        p.drawRoundedRect(r.adjusted(0.7, 0.7, -0.7, -0.7), rad, rad)
        return q.c

    def _dentro(self, p, r, f, tinta, q):
        x = r.x() + 14.0
        aspa = r.right() - ASPA / 2.0 - 7.0
        p.setFont(self._f)
        p.setPen(mo._k(tinta))
        hueco = QRectF(x, r.y(), aspa - ASPA / 2.0 - x + 2.0, r.height() - 1.0)
        p.drawText(hueco, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), self._fm.elidedText(f.texto, Qt.TextElideMode.ElideRight, hueco.width() + 1.0))
        mia = f is self._senalada
        lado = 3.6 + (1.0 if mia else 0.0)
        c = QPointF(aspa, r.center().y())
        if mia:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(mo._k(tinta, 0.16))
            p.drawEllipse(c, 9.5, 9.5)
        p.setPen(QPen(mo._k(tinta, 1.0 if mia else 0.55), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(c + QPointF(-lado, -lado), c + QPointF(lado, lado))
        p.drawLine(c + QPointF(-lado, lado), c + QPointF(lado, -lado))


def con_marco(fichas, minimo=120):
    """Las fichas en su hueco: si son muchas, se desplaza; la que se está escribiendo queda siempre a la vista."""
    area = ui.Desplazable(margenes=(0, 0, 0, 0))
    area.capa.insertWidget(0, fichas)
    area.setMinimumHeight(minimo)
    viejo = fichas._al_cambiar

    def cambio():
        if viejo:
            viejo()
        QTimer.singleShot(0, lambda: ui.vivo(area) and area.ensureWidgetVisible(fichas._entrada, 0, 6))
    fichas._al_cambiar = cambio
    return area
