# CineCaptions · By Cinema Productions
# 1_codigo/registro_ui.py — el aviso en la barra de título, el botón del registro con contador y la ventana Registro.
"""
registro_ui.py
--------------
  * SubtituloVivo   — ocupa el sitio del subtítulo de la barra de título de cada pantalla. Normalmente muestra la línea de apoyo;
                      cuando llega una nota, un aviso o un error (registro.py) el texto sube y entra el aviso con su icono,
                      un barrido de luz del color del nivel, y vuelve solo a la línea de apoyo. Un clic abre el Registro.
  * BotonRegistro   — el botón junto al «?»: un contador (rojo = errores, ámbar = avisos) que da un saltito al llegar uno nuevo.
  * DialogoRegistro — el historial completo: filtros, copiar el informe y enviarlo por WhatsApp a soporte (v5.69).
"""
import math
import re

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QFontMetricsF, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QFrame, QPlainTextEdit, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

import movimiento as mov
import qt_kit as ui
from qt_kit import Boton, Dialogo, Etiqueta, QColor, Segmentado, StringVar, caja_h, caja_v
import registro
from i18n import tr

COLOR_NIVEL = {'info': '#4589FF', 'ok': '#24D18F', 'aviso': '#F5B84B', 'error': '#FF6B6B'}
DURACION_MS = {'info': 5200, 'ok': 5200, 'aviso': 10000, 'error': 15000}
_SOLO_REGISTRO = {'emojis'}                      # orígenes de información que no salen en la línea de avisos (tareas internas de fondo)


def _quieto():
    try:
        import efectos_ui
        return bool(efectos_ui.reducir_animaciones())
    except Exception:
        return False


def _icono_nivel(p, nivel, cx, cy, r, color, alfa=1.0):
    """El circulito con ✓ / i / ! / ✕ de cada nivel."""
    c = QColor(color)
    fondo = QColor(c)
    fondo.setAlpha(int(56 * alfa))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(fondo)
    p.drawEllipse(QPointF(cx, cy), r, r)
    c.setAlpha(int(255 * alfa))
    p.setPen(QPen(c, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    k = r / 9.0
    if nivel == 'ok':
        p.drawPolyline([QPointF(cx - 3.6 * k, cy + 0.2 * k), QPointF(cx - 1.0 * k, cy + 2.8 * k), QPointF(cx + 3.8 * k, cy - 2.6 * k)])
    elif nivel == 'error':
        p.drawLine(QPointF(cx - 3 * k, cy - 3 * k), QPointF(cx + 3 * k, cy + 3 * k))
        p.drawLine(QPointF(cx + 3 * k, cy - 3 * k), QPointF(cx - 3 * k, cy + 3 * k))
    elif nivel == 'aviso':
        p.drawLine(QPointF(cx, cy - 4.2 * k), QPointF(cx, cy + 1.2 * k))
        p.drawPoint(QPointF(cx, cy + 4.0 * k))
    else:
        p.drawPoint(QPointF(cx, cy - 3.8 * k))
        p.drawLine(QPointF(cx, cy - 1.0 * k), QPointF(cx, cy + 4.0 * k))
    p.setPen(Qt.PenStyle.NoPen)


class SubtituloVivo(QWidget):
    """La línea de apoyo de la barra de título, que además avisa. Compatible con la etiqueta que reemplaza
    (configure(text=...), setText, text)."""
    clic = Signal()
    solo_errores = False                    # v6.15: la de Inicio, en todas las apariencias: solo lo que de verdad paró algo

    def __init__(self, texto='', tam=13, color='#8D9BB5', padre=None):
        super().__init__(padre)
        self._texto = str(texto)
        self._color = QColor(color)
        self.setFont(ui.fuente(tam))
        self.setMinimumHeight(30)
        self.setMinimumWidth(40)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._compacto = False          # ventana angosta: solo se ven los avisos
        self._entrada = None
        self._k = 0.0                   # 0 = línea de apoyo, 1 = aviso
        self._barrido = 1.0             # 0..1 del barrido de luz (1 = sin barrido)
        self._a_k = QVariantAnimation(self)
        self._a_k.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._a_k.valueChanged.connect(self._paso_k)
        self._a_b = QVariantAnimation(self)
        self._a_b.setDuration(900)
        self._a_b.setStartValue(0.0)
        self._a_b.setEndValue(1.0)
        self._a_b.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._a_b.valueChanged.connect(self._paso_b)
        self._t_fin = QTimer(self)
        self._t_fin.setSingleShot(True)
        self._t_fin.timeout.connect(self._ocultar)
        self._t_dicho = QTimer(self)
        self._t_dicho.setSingleShot(True)
        self._t_dicho.timeout.connect(lambda: self.setText(''))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        registro.registro().nueva.connect(self._nuevo)

    # -- compatibilidad con Etiqueta
    def configure(self, text=None, text_color=None, **_):
        if text is not None:
            self.setText(text)
        if text_color is not None:
            self._color = QColor(text_color)
            self.update()

    def setText(self, texto):
        self._texto = str(texto)
        self.update()

    def decir(self, texto, ms=8000):
        """Un texto que se lee un momento y se va solo."""
        self.setText(texto)
        self._t_dicho.start(ms)

    def text(self):
        return self._texto

    def poner_color(self, color):
        self._color = QColor(color)
        self.update()
    def poner_compacto(self, si):
        self._compacto = bool(si)
        self.update()

    # -- avisos
    def _nuevo(self, e):
        if e.nivel == 'aviso':                    # v5.5.7 (pedido del usuario): los avisos no se enseñan; solo información y errores
            return
        if (self.solo_errores or ui._vest.PIEL is not None) and (e.nivel != 'error' or e.origen == 'excepción sin atrapar'):      # v6.15: con apariencia (y siempre en
            return                                # Inicio), aquí solo lo que de verdad paró algo; lo técnico (que aparecía y se iba encima) queda en el Registro
        if e.nivel == 'info' and e.origen in _SOLO_REGISTRO:   # v5.99: las tareas internas de fondo, solo en el Registro (la línea de
            return                                # «Emojis animados: 601 listos de 1390…» tapaba Inicio al abrir)
        self._entrada = e
        self.setToolTip((e.mensaje + (f'\n{e.origen}' if e.origen else '') + '\n' + tr('Clic: abrir el registro')))
        self._animar_k(1.0, 280)
        if not _quieto():
            self._a_b.stop()
            self._a_b.start()
        self._t_fin.start(DURACION_MS.get(e.nivel, 5000))
        self.update()

    def _ocultar(self):
        self._animar_k(0.0, 420)

    def _animar_k(self, meta, ms):
        if _quieto():
            self._k = float(meta)
            self.update()
            return
        self._a_k.stop()
        self._a_k.setDuration(ms)
        self._a_k.setStartValue(self._k)
        self._a_k.setEndValue(float(meta))
        self._a_k.start()

    def _paso_k(self, v):
        self._k = float(v)
        self.update()

    def _paso_b(self, v):
        self._barrido = float(v)
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        # al llegar a una pantalla: si hay un aviso reciente, se ve
        import time
        datos = registro.registro().lista()
        if datos and time.time() - datos[-1].tiempo < 9.0 and self._k < 0.01:
            self._nuevo(datos[-1])

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clic.emit()
            abrir_registro(self.window())
            e.accept()
            return
        super().mousePressEvent(e)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(int(QFontMetricsF(self.font()).horizontalAdvance(self._texto)) + 8, 30)

    def _pintar_con_piel(self, p, W, H, fm, k, e):
        """v6.15: la línea de apoyo en la letra de la página, y un error en una pastilla llena y centrada: se lee sobre cualquier fondo."""
        centro = int(Qt.AlignmentFlag.AlignCenter)
        p.setFont(self.font())
        if k < 0.99 and self._texto and not self._compacto:
            c = ui.QColorReal(ui._vest.tinta(self, '#FFFFFF'))
            c.setAlphaF(1.0 - k)
            p.setPen(c)
            p.drawText(QRectF(2, -k * 12, W - 4, H), centro, fm.elidedText(self._texto, Qt.TextElideMode.ElideRight, W - 8))
        if k > 0.01 and e is not None:
            txt = fm.elidedText(e.mensaje.replace('\n', ' '), Qt.TextElideMode.ElideRight, W - 80)
            a, dy = min(W - 4, fm.horizontalAdvance(txt) + 56), (1.0 - k) * 10.0
            r = QRectF((W - a) / 2, 2 + dy, a, H - 4)
            p.setOpacity(k)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(ui.QColorReal('#C4103C'))
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
            p.setPen(QPen(ui.QColorReal('#FFFFFF'), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            x, y = r.left() + 19, r.center().y()
            p.drawLine(QPointF(x - 4, y - 4), QPointF(x + 4, y + 4))
            p.drawLine(QPointF(x + 4, y - 4), QPointF(x - 4, y + 4))
            p.drawText(r.adjusted(34, 0, -12, 0), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), txt)

    def paintEvent(self, _e):
        W, H = float(self.width()), float(self.height())
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        fm = QFontMetricsF(self.font())
        k = self._k
        e = self._entrada
        nivel = e.nivel if e else 'info'
        col = QColor(COLOR_NIVEL.get(nivel, '#4589FF'))
        if ui._vest.PIEL is not None:
            self._pintar_con_piel(p, W, H, fm, k, e)
            p.end()
            return
        # fondo del aviso
        if k > 0.01 and e is not None:
            fondo = QColor(col)
            fondo.setAlpha(int((34 if nivel == 'error' else 22) * k))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(fondo)
            p.drawRoundedRect(QRectF(0, 3, W, H - 6), 9, 9)
            borde = QColor(col)
            borde.setAlpha(int((120 if nivel == 'error' else 70) * k))
            p.setPen(QPen(borde, 1.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(0.5, 3.5, W - 1, H - 7), 9, 9)
            p.setPen(Qt.PenStyle.NoPen)
        # línea de apoyo: sube y se desvanece
        if k < 0.99 and not self._compacto:
            c = QColor(self._color)
            c.setAlpha(int(255 * (1.0 - k)))
            p.setPen(c)
            p.setFont(self.font())
            txt = fm.elidedText(self._texto, Qt.TextElideMode.ElideRight, W - 4)
            p.drawText(QRectF(2, -k * 12, W - 4, H), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), txt)
        # el aviso: entra desde abajo
        if k > 0.01 and e is not None:
            dy = (1.0 - k) * 12.0
            _icono_nivel(p, nivel, 20.0, H / 2 + dy, 8.5, col, k)
            hora = e.hora()
            ancho_hora = fm.horizontalAdvance(hora) + 14
            p.setFont(self.font())
            mt = QColor('#8D9BB5')
            mt.setAlpha(int(200 * k))
            p.setPen(mt)
            p.drawText(QRectF(W - ancho_hora - 8, dy, ancho_hora, H), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight), hora)
            tx = QColor('#FFFFFF' if nivel in ('error', 'aviso') else '#E0EBFB')
            tx.setAlpha(int(255 * k))
            p.setPen(tx)
            mensaje = e.mensaje.replace('\n', ' ')
            if e.veces > 1:
                mensaje += f'  (×{e.veces})'
            txt = fm.elidedText(mensaje, Qt.TextElideMode.ElideRight, W - 44 - ancho_hora - 10)
            p.drawText(QRectF(38, dy, W - 44 - ancho_hora, H), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), txt)
            # barrido de luz del color del nivel
            b = self._barrido
            if b < 1.0:
                x = -80 + (W + 160) * b
                haz = QLinearGradient(x - 70, 0, x + 70, 0)
                c0 = QColor(col)
                c0.setAlpha(0)
                c1 = QColor('#FFFFFF')
                c1.setAlpha(int(90 * math.sin(b * math.pi)))
                haz.setColorAt(0.0, c0)
                haz.setColorAt(0.5, c1)
                haz.setColorAt(1.0, c0)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(haz)
                p.drawRoundedRect(QRectF(0, 3, W, H - 6), 9, 9)
        p.end()


class BotonRegistro(QAbstractButton):
    """El botón del registro (junto al «?»): lista con contador; da un saltito cuando llega un aviso o un error."""
    def __init__(self, padre=None):
        super().__init__(padre)
        self.setFixedSize(34, 34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr('Registro de avisos y errores'))
        self._hover = 0.0
        self._salto = 0.0
        self._a_h = QVariantAnimation(self)
        self._a_h.setDuration(mov.ENCIMA)
        self._a_h.valueChanged.connect(self._paso_h)
        self._a_s = QVariantAnimation(self)
        self._a_s.setDuration(700)
        self._a_s.setStartValue(0.0)
        self._a_s.setEndValue(1.0)
        self._a_s.valueChanged.connect(self._paso_s)
        reg = registro.registro()
        reg.nueva.connect(self._nuevo)
        reg.cambio.connect(self.update)
        self.clicked.connect(lambda: abrir_registro(self.window()))

    def _paso_h(self, v):
        self._hover = float(v)
        self.update()

    def _paso_s(self, v):
        self._salto = float(v)
        self.update()

    def _nuevo(self, e):
        if e.nivel == 'error' and not _quieto():           # (v5.5.7: los avisos ya no se enseñan)
            self._a_s.stop()
            self._a_s.start()
        self.update()

    def enterEvent(self, e):
        self._a_h.stop()
        self._a_h.setStartValue(self._hover)
        self._a_h.setEndValue(1.0)
        self._a_h.start()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._a_h.stop()
        self._a_h.setStartValue(self._hover)
        self._a_h.setEndValue(0.0)
        self._a_h.start()
        super().leaveEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        avisos, errores = registro.registro().sin_leer()
        h = self._hover
        s = self._salto
        brinco = -4.0 * math.sin(s * math.pi) * (1.0 - s) if s < 1.0 else 0.0
        p.translate(0, brinco)
        borde = QColor(ui.mezclar('#1E2A42', '#4589FF', h * 0.8) if hasattr(ui, 'mezclar') else '#1E2A42')
        p.setPen(QPen(borde, 1.0))
        p.setBrush(QColor('#111D33' if h < 0.5 else '#14243F'))
        tinta = None
        if ui._vest.PIEL is not None:                              # (v6.14: otra pieza de la barra de arriba)
            tinta = ui._vest.PIEL.isla(p, ui._piel.hueco(QRectF(0, 0, 34, 34), 'isla'), ui._piel.estado(self, nivel=0, encima=self.underMouse(), pulsado=self.isDown()))
        else:
            p.drawRoundedRect(QRectF(0.5, 0.5, 33, 33), 10, 10)
        # icono: tres renglones de registro con su viñeta; se vuelven a escribir al pasar el cursor
        col = QColor('#B4C0D6' if h < 0.5 else '#FFFFFF') if tinta is None else ui.QColorReal(tinta.color)
        import opciones_ui
        p.save()
        p.translate(17, 17)
        opciones_ui.pintar_nav(p, self, 'registro', 19, col, '#111D33', self.underMouse(), self.isDown())      # v6.14: la lista se escribe otra vez
        p.restore()
        # insignia con el número
        if errores:                            # v5.5.7: la insignia solo cuenta ERRORES (los avisos ya no se enseñan en el Registro)
            n = errores
            c = QColor('#FF6B6B')
            esc = 1.0 + 0.35 * math.sin(s * math.pi) if s < 1.0 else 1.0
            p.setPen(QPen(QColor('#0A1224'), 1.6))
            p.setBrush(c)
            p.save()
            p.translate(27, 7)
            p.scale(esc, esc)
            p.drawEllipse(QPointF(0, 0), 6.5, 6.5)
            p.restore()
            p.setPen(QColor('#10131A'))
            p.setFont(ui.fuente(9, peso='negrita'))
            p.drawText(QRectF(20.5, 0.5, 13, 13), int(Qt.AlignmentFlag.AlignCenter), str(min(n, 99)))
        p.end()


_DIBUJOS = (('conexion', r'resolve|fusion|davinci|puente|premiere|timeline'), ('disco_lleno', r'espacio|no space|errno 28|disk full'), ('licencia', r'licencia|license'),
            ('sin_red', r'internet|timeout|timed out|getaddrinfo|urlopen|ssl|connection|red\b'), ('descargar', r'modelo|descarg|download|hugging'),
            ('sonando', r'\baudio|\bvoz\b|whisper|qwen|transcri'), ('archivo_mal', r'no such file|permission|errno 13|\barchivo|\bruta|\.mp4|\.mov'))


def dibujo_de(e):
    """El dibujo animado que cuenta de qué va una anotación (v6.15: en vez de cuatro párrafos)."""
    if e.nivel != 'error':
        return ''
    t = f'{e.origen} {e.mensaje}'.lower()
    return next((d for d, busca in _DIBUJOS if re.search(busca, t)), 'averia')


def _titulo_de(ayuda, dibujo):
    """v6.15: «Algo no salió como se esperaba» no decía nada: si no se reconoce el fallo, al menos de qué va (lo que ya cuenta su dibujo)."""
    if ayuda.titulo != tr('Algo no salió como se esperaba'):
        return ayuda.titulo
    return {'conexion': 'DaVinci Resolve', 'disco_lleno': tr('Falta espacio en el disco'), 'licencia': tr('Licencia'), 'sin_red': tr('Sin internet'),
            'descargar': tr('Descarga'), 'sonando': tr('Sonido'), 'archivo_mal': tr('Archivo')}.get(dibujo, ayuda.titulo)


class _Redondo(Boton):
    """Un botón que es solo su dibujo."""

    def __init__(self, dibujo, nombre, orden, lado=40):
        super().__init__('', orden, alto=lado, ancho=lado + 8, tam=12)
        import opciones_ui
        opciones_ui.en_boton(self, dibujo, 24)
        self.setAccessibleName(nombre)


class TarjetaEntrada(QFrame):
    """Un aviso o error del Registro. v6.15 (el usuario: «menos texto y más motions»): su dibujo, qué es y QUÉ HACER, en una línea; lo demás (qué pasó, todos los pasos, el detalle
    técnico) sale al pulsar «detalle» o la propia tarjeta."""
    LADO = 62

    def __init__(self, entrada, abierta, al_copiar, padre=None):
        super().__init__(padre)
        import opciones_ui
        import registro_ayuda
        a = self._ayuda = registro_ayuda.explicar(entrada)
        self._e, self._abierta, self._al_copiar, self._hover = entrada, False, al_copiar, False
        self._color = QColor(COLOR_NIVEL.get(entrada.nivel, '#4589FF'))
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        v = QVBoxLayout(self)
        v.setContentsMargins(18, 14, 16, 14)
        v.setSpacing(10)
        self._cab, hc = caja_h(espacio=16)
        dibujo = dibujo_de(entrada)
        if dibujo:
            hc.addWidget(opciones_ui.MotionOpcion(dibujo, self.LADO, viva=bool(abierta)).vigila(self), 0, Qt.AlignmentFlag.AlignVCenter)
        else:
            hc.addSpacing(26)
        textos, ct = caja_v(espacio=3)
        ct.addWidget(Etiqueta(_titulo_de(a, dibujo) + (f'  ×{entrada.veces}' if entrada.veces > 1 else ''), 17 if dibujo else 14, peso='negrita', color='#FFFFFF', envolver=True))
        linea = (a.pasos[0] if a.pasos else a.que) if dibujo else ''
        if not linea:
            linea = __import__('i18n').tr_libre(entrada.mensaje).replace('\n', ' ')
            linea = linea[:157] + '…' if len(linea) > 160 else linea
        if linea != a.titulo:
            ct.addWidget(Etiqueta(linea, 14 if dibujo else 13, color='#B4C0D6', envolver=True))
        hc.addWidget(textos, 1, Qt.AlignmentFlag.AlignVCenter)
        hc.addWidget(Etiqueta(entrada.hora()[:5], 12, color='#7F8DA8'), 0, Qt.AlignmentFlag.AlignVCenter)
        if dibujo:
            hc.addWidget(_Redondo('copiar', tr('Copiar este error'), lambda: self._al_copiar(self._e)), 0, Qt.AlignmentFlag.AlignVCenter)
            self._btn_det = _Redondo('detalle', tr('Ver detalle técnico'), self._alternar)
            hc.addWidget(self._btn_det, 0, Qt.AlignmentFlag.AlignVCenter)
        v.addWidget(self._cab)
        self._cuerpo = None

    def _armar_cuerpo(self):
        """(solo si se pide: casi nunca se abre)"""
        a, e = self._ayuda, self._e
        self._cuerpo, cb = caja_v(espacio=6)
        cb.setContentsMargins(self.LADO + 16, 0, 0, 0)
        if a.que:
            cb.addWidget(Etiqueta(a.que, 13, color='#DCE6F5', envolver=True, seleccionable=True))
        for i, paso in enumerate(a.pasos if len(a.pasos) > 1 else (), 1):
            cb.addWidget(Etiqueta(f'{i}.  {paso}', 13, color='#DCE6F5', envolver=True, seleccionable=True))
        det = QPlainTextEdit()
        det.setReadOnly(True)
        det.setPlainText((f'{e.origen}\n' if e.origen else '') + (e.detalle.strip() or e.mensaje))
        f = ui.fuente(11)
        f.setFamily('Consolas' if __import__('sys').platform == 'win32' else 'Menlo')   # Mac no tiene Consolas (Qt avisaba y tardaba 130 ms)
        det.setFont(f)
        det.setFixedHeight(130)
        det.setStyleSheet(ui.traducir_hoja('QPlainTextEdit { background-color: #070D1A; border: 1px solid #1E2A42; border-radius: 8px; padding: 6px; color: #B4C0D6; }'))
        cb.addWidget(det)
        self.layout().addWidget(self._cuerpo)

    def _alternar(self):
        self._abierta = not self._abierta
        if self._cuerpo is None:
            self._armar_cuerpo()
        self._cuerpo.setVisible(self._abierta)
        self.updateGeometry()
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and e.position().y() < self._cab.geometry().bottom() + 10:
            self._alternar()
            e.accept()
            return
        super().mousePressEvent(e)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c, info = self._color, self._e.nivel != 'error'
        if ui._vest.PIEL is not None:                              # (v6.14: una tarjeta de la piel)
            ui._piel.superficie(p, self.rect(), self, encima=self._hover)
        else:
            r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            fondo, borde = QColor(c), QColor(c)
            fondo.setAlpha(26 if self._abierta else (18 if self._hover else 10))
            borde.setAlpha(110 if self._abierta else 55)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#0E1628'))
            p.drawRoundedRect(r, 14, 14)
            p.setBrush(fondo)
            p.setPen(QPen(borde, 1.0))
            p.drawRoundedRect(r, 14, 14)
        if info:
            _icono_nivel(p, self._e.nivel, 30.0, self._cab.geometry().center().y() + 1.0, 11.0, c)
        p.end()


class DialogoRegistro(Dialogo):
    """El historial de avisos y errores, explicado: cada anotación dice qué pasó y qué hacer."""
    MAXIMO = 120

    def __init__(self, padre=None):
        super().__init__(padre, tr('Registro'), 900, 640, redimensionable=True, minimo=(680, 460))
        # v5.5.7 (pedido del usuario: «elimina avisos, deja solo información y error»): dos vistas, Errores (la primera) e Información; los avisos
        # no se enseñan (quedan en el archivo: «Abrir el archivo» / «Copiar informe»)
        self._nivel = 'error'
        capa = QVBoxLayout(self)
        capa.setContentsMargins(24, 20, 24, 18)
        capa.setSpacing(12)
        cab, cc = caja_h(espacio=12)
        col, ct = caja_v(espacio=2)
        ct.addWidget(Etiqueta(tr('Registro'), 22, peso='extra', color='#FFFFFF'))
        cc.addWidget(col, 1)
        self._opciones = [tr('Errores'), tr('Información')]
        self._var = StringVar(self._opciones[0])
        cc.addWidget(Segmentado(self._opciones, self._var, self._filtrar, alto=36, tam=14), 0, Qt.AlignmentFlag.AlignTop)
        capa.addWidget(cab)
        self._resumen = Etiqueta('', 13, peso='medio', color='#DCE6F5')
        self._resumen.hide()                                       # v6.15: cuántos hay ya se ve
        capa.addWidget(self._resumen)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setStyleSheet(ui.traducir_hoja('QScrollArea { background: transparent; border: none; } QScrollArea > QWidget > QWidget { background: transparent; }'))
        self._lista = QWidget()
        self._cl = QVBoxLayout(self._lista)
        self._cl.setContentsMargins(0, 0, 8, 0)
        self._cl.setSpacing(10)
        self._cl.addStretch(1)
        self._scroll.setWidget(self._lista)
        capa.addWidget(self._scroll, 1)
        pie, cp = caja_h(espacio=10)
        self._cuenta = Etiqueta('', 12, color='#8D9BB5')
        self._cuenta.hide()
        cp.addWidget(self._cuenta)
        cp.addStretch(1)
        import opciones_ui
        cp.addWidget(opciones_ui.en_boton(Boton(tr('Copiar informe'), self._copiar, alto=38, ancho=150, tam=13), 'copiar', 22))
        cp.addWidget(opciones_ui.en_boton(Boton(tr('Enviar informe'), self._enviar, alto=38, ancho=150, tam=13), 'enviar', 22))
        cp.addWidget(Boton(tr('Cerrar'), self.close, tipo='primario', alto=38, ancho=110, tam=13, negrita=True))
        capa.addWidget(pie)
        self._pendiente = QTimer(self)
        self._pendiente.setSingleShot(True)
        self._pendiente.timeout.connect(self._refrescar)
        registro.registro().nueva.connect(self._pedir_refresco)
        self._refrescar()
        registro.registro().marcar_leidas()

    def _pedir_refresco(self, *_):
        """Llega una anotación nueva con la ventana abierta: se repinta la lista (agrupando las ráfagas). Si la ventana ya se
        destruyó, se desengancha (una excepción aquí se anotaba a sí misma sin parar)."""
        try:
            self._pendiente.start(150)
        except RuntimeError:
            try:
                registro.registro().nueva.disconnect(self._pedir_refresco)
            except Exception:
                pass

    def _filtrar(self, _v=None):
        i = self._opciones.index(self._var.get()) if self._var.get() in self._opciones else 0
        self._nivel = ('error', 'info')[i]
        self._refrescar()

    def _datos(self):
        reg = registro.registro()
        if self._nivel == 'info':
            return [e for e in reg.lista() if e.nivel in ('info', 'ok')]
        return [e for e in reg.lista() if e.nivel == 'error']

    def _refrescar(self, *_):
        datos = list(reversed(self._datos()))
        while self._cl.count() > 1:
            it = self._cl.takeAt(0)
            if it.widget() is not None:
                it.widget().hide()                       # (se borra en el siguiente ciclo: oculta ya, para que no se vea debajo de la lista nueva)
                it.widget().deleteLater()
        todos = registro.registro().lista()
        n_err = sum(1 for e in todos if e.nivel == 'error')
        if n_err == 1:
            self._resumen.setText(tr('1 error'))
            self._resumen.poner_color('#FF8F8F')
        elif n_err:
            self._resumen.setText(tr('{n} errores', n=n_err))
            self._resumen.poner_color('#FF8F8F')
        else:
            self._resumen.setText('')
            self._resumen.poner_color('#24D18F')
        primero_error = True
        for e in datos[:self.MAXIMO]:
            abierta = primero_error and e.nivel == 'error'
            if e.nivel == 'error':
                primero_error = False
            self._cl.insertWidget(self._cl.count() - 1, TarjetaEntrada(e, abierta, self._copiar_una))
        if not datos:
            import opciones_ui
            vacio, cv = caja_v(espacio=10)
            cv.addWidget(opciones_ui.MotionOpcion('todo_bien' if self._nivel == 'error' else 'nav_registro', 330, viva=True), 0, Qt.AlignmentFlag.AlignHCenter)
            cv.addWidget(Etiqueta(tr('Sin errores.') if self._nivel == 'error' else tr('Sin información todavía.'), 34, peso='extra', color='#C6D2E6',
                                  alineacion=Qt.AlignmentFlag.AlignCenter))
            self._cl.insertStretch(0, 1)                           # v6.15: en el centro de la hoja, grande
            self._cl.insertWidget(1, vacio)
        extra = ' · ' + tr('mostrando las {n} más recientes', n=self.MAXIMO) if len(datos) > self.MAXIMO else ''
        self._cuenta.setText((tr('1 anotación') if len(datos) == 1 else tr('{n} anotaciones', n=len(datos))) + extra)   # (v5.83: decía «1 anotaciones»)
        registro.registro().marcar_leidas()

    def _copiar_una(self, e):
        # v5.64: por secciones (qué pasó, qué significa, qué hacer, detalle técnico, lo de justo antes, equipo, motores): registro.informe_de_error
        try:
            texto = registro.informe_de_error(e)
        except Exception:
            texto = e.linea() + ('\n' + e.detalle if e.detalle else '')
        ui.copiar_al_portapapeles(texto)

    def _copiar(self):
        # v5.11: además de lo que se ve en pantalla, el informe de soporte (entorno Windows/Mac, librerías, errores.log, fallo nativo): lo que se necesita
        # para diagnosticar sin pedir nada más. v5.64: ordenado (equipo, motores, lo de la pantalla con lo más reciente primero, logs)
        try:
            texto = registro.reporte_soporte(80, entradas=self._datos())
        except Exception:
            texto = '\n'.join(e.linea() for e in self._datos())
        ui.copiar_al_portapapeles(texto)

    def _enviar(self):
        """v5.69 (pedido del usuario, en lugar de «Abrir el archivo»): ver `enviar_informe`."""
        enviar_informe(self, self._datos())


def abrir_web(url, contexto=None):
    """Abre un enlace en el navegador desde un hilo (el de la interfaz no espera al sistema); si no se puede, aviso al Registro."""
    def abrir():
        import webbrowser
        return webbrowser.open(url)

    def fin(ok, err):
        if err is not None or not ok:
            registro.aviso(tr('No pude abrir {u} ({e}).', u=url, e=err or tr('sin navegador')), 'registro')
    ui.correr_en_hilo(contexto, abrir, fin)


def enviar_informe(contexto=None, entradas=None):
    """v5.69: copia el informe de soporte COMPLETO y abre WhatsApp de soporte con un resumen ya escrito (equipo y errores); el mensaje pide
    pegar debajo el informe copiado y el cliente solo pulsa enviar. Lo usan el Registro («Enviar informe») y Ajustes › Ayuda."""
    lista = registro.registro().lista()
    try:
        texto = registro.reporte_soporte(80, entradas=entradas if entradas is not None else lista)
    except Exception:
        texto = '\n'.join(e.linea() for e in lista)
    ui.copiar_al_portapapeles(texto)
    try:
        url = registro.enlace_whatsapp(registro.mensaje_whatsapp(lista))
    except Exception:
        url = registro.enlace_whatsapp(tr('Hola, te envío el informe de CineCaptions.'))

    def abrir():
        import webbrowser
        return webbrowser.open(url)

    def fin(ok, err):
        if err is not None or not ok:
            registro.aviso(tr('No pude abrir WhatsApp ({e}). El informe ya está copiado: mándalo a +502 3657 3658.',
                              e=err or tr('sin navegador')), 'registro')
    ui.correr_en_hilo(contexto, abrir, fin)


_ABIERTO = [None]


def abrir_registro(padre=None):
    """Abre (o trae al frente) la ventana Registro."""
    d = _ABIERTO[0]
    if d is not None and ui.vivo(d):
        d.traer()
        return d
    d = DialogoRegistro(padre)
    _ABIERTO[0] = d
    d.show()
    return d
