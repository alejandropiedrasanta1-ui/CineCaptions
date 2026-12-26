# CineCaptions · By Cinema Productions
# 1_codigo/notas_ui.py — v6.15: las novedades se VEN: cada una es su dibujo animado y un titular; el resto de la frase sale al tocarla. Lo usan las dos
# ventanas de notas de ajustes_ui (todas las versiones, y «Hay una versión nueva» / «Novedades»).
import re

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QVBoxLayout, QWidget

import motions_opciones as mo
import movimiento as mov
import opciones_ui
import qt_kit as ui

# (el dibujo se elige con la nota en español, que es como está escrita; gana la primera que encaja)
_MOTIVOS = tuple((clave, re.compile(busca, re.I)) for clave, busca in (
    ('sonido', r'^música'), ('descargar', r'instalador|descarg'), ('regalo', r'gratis|prueba de'), ('licencia', r'licencia'), ('actualizar', r'actualiz|versión nueva'),
    ('pro', r'todo por ti|edición pro|propuesta'), ('idioma', r'idioma|tradu|inglés'), ('tutoriales', r'tutorial|guía|asistente'), ('ayuda', r'\bayuda'),
    ('emojis', r'emoji|sticker|pegatina'), ('ritmo', r'rápid|tarda|segundos|fluid|a tirones'), ('asistencia', r'\bIA\b|modelo'),
    ('motions_completo', r'animaci|motion|gráfico|dibujo'), ('sonido', r'sonid|audio|\bvoz|música|canción|ruido'), ('conexion', r'resolve|premiere|puente'),
    ('ortografia', r'corrector|ortograf|acento|signos'), ('zoom', r'zoom|cámara|encuadre'), ('cortar', r'\bcort|silencio|pausa|planos?\b'),
    ('apariencia', r'apariencia|interfaz|pantalla|ventana|menú|botón'), ('estilo', r'estilo|fuente|color|letra'), ('solo_captions', r'caption|subtítulo|palabra|frase'),
    ('carpeta', r'carpeta|proyecto|guard|archivo'), ('averia', r'fallo|error|corregid|arregl')))


def motivo(linea):
    return next((clave for clave, busca in _MOTIVOS if busca.search(str(linea))), 'todo_bien')


def partes(linea):
    """(titular, detalle): hasta los dos puntos; si no hay, la primera frase."""
    l = str(linea or '').replace('**', '').strip()
    m = re.search(r'\s?[:：](?!\d)', l)
    if m and 0 < m.start() <= 72:
        titular, detalle = l[:m.start()], l[m.end():].strip()
        return titular, detalle[:1].upper() + detalle[1:]
    m = re.search(r'\.\s+(?=\S)|。(?=.)', l)
    titular, detalle = (l[:m.start()], l[m.end():].strip()) if m else (l, '')
    return titular.rstrip('.。'), detalle


class FilaNota(QAbstractButton):
    """Una novedad: su dibujo y su titular. Si hay más que contar, el signo + de la derecha se gira y la frase sale debajo."""
    LADO = 46

    def __init__(self, linea, dibujo, semilla=0, padre=None):
        super().__init__(padre)
        self._titular, self._detalle = partes(linea)
        self._dibujo, self._semilla, self._abierta = dibujo, semilla, False
        self._res = ui.Resorte(0.0, 360.0, 30.0)
        self.setAccessibleName(self._titular)
        self.setAccessibleDescription(self._detalle)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if self._detalle:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.clicked.connect(self._alternar)
        self._ft, self._fd = ui.fuente(16, peso='negrita'), ui.fuente(13)
        self._latido = opciones_ui.latido_de(self, dibujo)
        self._medir()

    def _alternar(self):
        self._abierta = not self._abierta
        self._res.objetivo = 1.0 if self._abierta else 0.0
        if mov.quieto():
            self._res.poner(self._res.objetivo)
            self._medir()
        else:
            ui.motor_resortes.pedir(self)

    def paso_resorte(self, dt):
        sigue = self._res.paso(dt)
        self._medir()
        return sigue

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if e.size().width() != e.oldSize().width():
            self._medir()

    def _ancho(self):
        return max(120.0, self.width() - 18.0 - self.LADO - 16.0 - 48.0)

    def _medir(self):
        w, modo = self._ancho(), int(Qt.TextFlag.TextWordWrap)
        self._ht = QFontMetricsF(self._ft).boundingRect(QRectF(0, 0, w, 900), modo, self._titular).height()
        self._hd = QFontMetricsF(self._fd).boundingRect(QRectF(0, 0, w, 900), modo, self._detalle).height() if self._detalle else 0.0
        alto = round(max(self.LADO + 20.0, self._ht + 34.0) + (self._hd + 6.0) * max(0.0, min(1.0, self._res.x)))
        if alto != self.height():
            self.setFixedHeight(alto)
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        r, h, k = QRectF(self.rect()), self.underMouse() and bool(self._detalle), max(0.0, min(1.0, self._res.x))
        tinta, tono = ui.QColor('#FFFFFF'), mo.paleta(self)
        if ui._vest.PIEL is not None:
            tinta = ui.QColorReal(ui._piel.superficie(p, r, self, n=2, encima=1.0 if h else 0.0, s=self._semilla).color)
            tono = mo.segun_tinta(tinta)
            tono = tono if tono.uno else mo.paleta_cartel(False)
        else:
            p.setPen(QPen(ui.QColor('#2E5BCC' if h else '#1E2A42'), 1.0))
            p.setBrush(ui.QColor('#0E1628'))
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 14, 14)
        cabeza = max(self.LADO + 20.0, self._ht + 34.0)
        opciones_ui.pintar_en(p, self, self._dibujo, QRectF(18, (cabeza - self.LADO) / 2.0, self.LADO, self.LADO), tono)
        x, w = 18.0 + self.LADO + 16.0, self._ancho()
        p.setFont(self._ft)
        p.setPen(tinta)
        p.drawText(QRectF(x, (cabeza - self._ht) / 2.0, w, self._ht + 2), int(Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignLeft), self._titular)
        if self._detalle:
            if k > 0.02:
                p.save()
                p.setClipRect(r.adjusted(0, 0, 0, -8))
                p.setFont(self._fd)
                p.setPen(mo._k(str(tinta.name()), 0.86 * k))
                p.drawText(QRectF(x, (cabeza + self._ht) / 2.0 + 5.0, w, self._hd + 2), int(Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignLeft), self._detalle)
                p.restore()
            p.translate(r.right() - 30.0, cabeza / 2.0)
            p.rotate(135.0 * self._res.x)
            p.setPen(QPen(mo._k(str(tinta.name()), 0.9 if h or self._abierta else 0.55), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(-5.5, 0), QPointF(5.5, 0))
            p.drawLine(QPointF(0, -5.5), QPointF(0, 5.5))
        p.end()


def filas(lineas, traducir):
    """Las novedades de una versión, cada una con un dibujo distinto de la de al lado."""
    caja = QWidget()
    v = QVBoxLayout(caja)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(8)
    antes = None
    for i, linea in enumerate(lineas):
        clave = motivo(linea)
        clave = clave if clave != antes else next(c for c in ('todo_bien', 'favorito') if c != antes)
        v.addWidget(FilaNota(traducir(linea), clave, i + 1))
        antes = clave
    return caja


def portada(version, alto=150):
    """La caja que se abre y, al lado, el número de la versión, gigante."""
    fila, cf = ui.caja_h(espacio=18)
    cf.addStretch(1)
    cf.addWidget(opciones_ui.Cartel('novedades', 260, alto, viva=True, vacia=False), 0, Qt.AlignmentFlag.AlignVCenter)
    if version:
        cf.addWidget(ui.Etiqueta(str(version), 72, peso='extra', color='#FFFFFF'), 0, Qt.AlignmentFlag.AlignVCenter)
    cf.addStretch(1)
    return fila
