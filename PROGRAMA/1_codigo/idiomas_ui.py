# CineCaptions · By Cinema Productions
# 1_codigo/idiomas_ui.py — v6.15: los idiomas de traducción, en tarjetas: un globo con sus letras y su nombre (antes, cien renglones «Albanés → Inglés»).
# Una tarjeta es un par de idiomas: al tocarla se bajan los dos sentidos que falten. La ventana: IdiomasTraduccionWindow (script principal).
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

import motions_opciones as mo
import movimiento as mov
import qt_kit as ui
from carteles import _sobre
from motions_opciones import _b, _k, _pol, _txt

LADO, HUECO = 116.0, 10.0


def agrupar(paquetes, nombre):
    """[{'clave', 'codigo', 'nombre', 'paquetes', 'instalado', 'faltan'}]: un par de idiomas por tarjeta; el inglés, que está en casi todos, no se nombra."""
    pares = {}
    for p in paquetes:
        pares.setdefault(tuple(sorted((str(p['from']), str(p['to'])))), []).append(p)
    salida = []
    for clave, ps in pares.items():
        otros = [c for c in clave if c != 'en'] or list(clave)
        salida.append({'clave': clave, 'codigo': otros[0][:2].upper(), 'nombre': ' · '.join(str(nombre(c)) for c in otros), 'paquetes': ps,
                       'faltan': [p for p in ps if not p['instalado']], 'instalado': any(p['instalado'] for p in ps)})
    salida.sort(key=lambda d: (not d['instalado'], d['nombre']))
    return salida


class TarjetasIdioma(QWidget):
    """La cuadrícula, pintada entera en un solo widget (son unas 50 tarjetas: con un widget por tarjeta la ventana tardaba en abrir)."""
    tocada = Signal(object)

    def __init__(self, padre=None):
        super().__init__(padre)
        self._datos, self._bajando, self._encima, self._u = [], set(), -1, 0.0
        self._res = {}                                                        # {clave: resorte del globo señalado}
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName('')

    def poner(self, datos, bajando=()):
        self._datos, self._bajando, self._encima = list(datos), set(bajando), -1
        self.setAccessibleDescription(', '.join(d['nombre'] for d in self._datos[:80]))
        self._medir()
        if self._bajando:
            ui.motor_resortes.pedir(self)
        self.update()

    def _cols(self):
        return max(2, int((self.width() + HUECO) // (LADO + HUECO)))

    def _medir(self):
        filas = -(-len(self._datos) // self._cols())
        alto = int(filas * (LADO + HUECO))
        if alto != self.height():
            self.setFixedHeight(max(1, alto))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._medir()

    def _rect(self, i):
        n = self._cols()
        w = (self.width() - HUECO * (n - 1)) / n
        return QRectF((i % n) * (w + HUECO), (i // n) * (LADO + HUECO), w, LADO)

    def _en(self, punto):
        n = self._cols()
        w = (self.width() + HUECO) / n
        i = int(punto.y() // (LADO + HUECO)) * n + min(n - 1, max(0, int(punto.x() // w)))
        return i if 0 <= i < len(self._datos) and self._rect(i).contains(punto) else -1

    def _senala(self, i):
        if i == self._encima:
            return
        self._encima = i
        for k, r in self._res.items():
            r.objetivo = 0.0
        if i >= 0:
            self._res.setdefault(self._datos[i]['clave'], ui.Resorte(0.0, 420.0, 15.0)).objetivo = 1.0
        if mov.quieto():
            for r in self._res.values():
                r.poner(r.objetivo)
        else:
            ui.motor_resortes.pedir(self)
        self.update()

    def paso_resorte(self, dt):
        self._u += dt
        vivas = {k: r.paso(dt) for k, r in self._res.items()}
        for k, viva in vivas.items():
            if not viva and self._res[k].objetivo == 0.0:
                del self._res[k]
        self.update()
        return any(vivas.values()) or bool(self._bajando and self.isVisible())

    def showEvent(self, e):
        super().showEvent(e)
        if self._bajando:
            ui.motor_resortes.pedir(self)

    def mouseMoveEvent(self, e):
        self._senala(self._en(e.position()))

    def leaveEvent(self, e):
        self._senala(-1)
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        i = self._en(e.position())
        if e.button() == Qt.MouseButton.LeftButton and i >= 0:
            self._toma(i)

    def _toma(self, i):
        d = self._datos[i]
        if d['faltan'] and d['clave'] not in self._bajando:
            import opciones_ui
            opciones_ui.golpe_en(self, self._rect(i).center(), 72, i)
            self.tocada.emit(d)

    def keyPressEvent(self, e):
        paso = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: -self._cols(), Qt.Key.Key_Down: self._cols()}.get(e.key())
        if paso and self._datos:
            self._senala(max(0, min(len(self._datos) - 1, self._encima + paso)))
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space) and self._encima >= 0:
            self._toma(self._encima)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        zona, vivos, f = QRectF(e.rect()), mo.paleta_cartel(False), ui.fuente(13, peso='medio')
        colores = (vivos.a, vivos.b, vivos.d)
        for i, d in enumerate(self._datos):
            r = self._rect(i)
            if not r.intersects(zona):
                continue
            res = self._res.get(d['clave'])
            k, baja = (res.x if res is not None else 0.0), d['clave'] in self._bajando
            tinta = ui.QColor('#FFFFFF')
            if ui._vest.PIEL is not None:
                tinta = ui.QColorReal(ui._piel.superficie(p, r, self, n=2, encima=max(0.0, min(1.0, k)), s=i + 1).color)
            else:
                p.setPen(QPen(ui.QColor('#2E5BCC' if k > 0.4 else '#1E2A42'), 1.0))
                p.setBrush(ui.QColor('#0E1628'))
                p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 14, 14)
            self._globo(p, QPointF(r.center().x(), r.top() + 46.0), d['codigo'], colores[i % 3], k, baja)
            p.setFont(f)
            p.setPen(tinta)
            p.drawText(QRectF(r.x() + 6, r.bottom() - 34, r.width() - 12, 20), int(Qt.AlignmentFlag.AlignCenter),
                       QFontMetricsF(f).elidedText(d['nombre'], Qt.TextElideMode.ElideRight, r.width() - 12))
            c = QPointF(r.right() - 17.0, r.top() + 17.0)
            if d['instalado'] and not baja:
                mo.insignia(p, c.x(), c.y(), 9.0)
            elif not baja:                                                    # la flecha que cae: está por bajar
                y = c.y() + 2.5 * max(0.0, k)
                p.setPen(QPen(_k(str(tinta.name()), 0.45 + 0.5 * max(0.0, min(1.0, k))), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawLine(QPointF(c.x(), y - 5), QPointF(c.x(), y + 3))
                p.drawPolyline([QPointF(c.x() - 3.6, y - 0.6), QPointF(c.x(), y + 3), QPointF(c.x() + 3.6, y - 0.6)])
        p.end()

    def _globo(self, p, c, codigo, color, k, baja):
        """El globo de diálogo con las letras del idioma: se hincha al señalarlo y, mientras baja, las letras son tres puntos que hablan."""
        p.save()
        p.translate(c.x(), c.y())
        p.scale(1.0 + 0.12 * k, 1.0 + 0.12 * k)
        p.rotate(-5.0 * k)
        _pol(p, [(-12, 12), (-2, 12), (-13, 23)], color, 1, 1.6)
        _b(p, -27, -19, 54, 36, color, 1, 11)
        tinta = _sobre(color)
        if baja:
            for j in (-1, 0, 1):
                y = -1.0 - 5.0 * max(0.0, math.sin(self._u * 6.5 - (j + 1) * 0.9))
                _b(p, j * 11.0 - 3.4, y - 3.4, 6.8, 6.8, tinta, 1, 3.4)
        else:
            _txt(p, codigo, 0, -1.2, 16, tinta)
        p.restore()
