# CineCaptions · By Cinema Productions
# 1_codigo/titulo_vivo.py — v6.15: los títulos de las ventanas y de Ajustes con la letra gigante de la apariencia, y sus letras entran de una en una.
"""
titulo_vivo.py  (v6.15)
-----------------------
El usuario (2026-12-25): «MAS MOTIONS GRAFIC IMPACTANTES». Las páginas ya tenían su palabra gigante (escena_lienzo.PiezaTitulo) y su transición (momentos.py); las
ventanas sueltas y las pestañas de Ajustes, no: un rótulo liso y un fundido.

    Letras(texto, fuente, dpr)   la palabra dibujada UNA vez por la piel (PIEL.titulo); cada letra es una tajada de esa imagen (el contorno sigue siendo uno solo)
    vivir(etiqueta)              esa Etiqueta deja de pintarse y la pinta encima una capa: entra al abrirse la ventana y se releva sola si cambia su texto.
                                 La etiqueta sigue ahí: ocupa su sitio y la lee el lector de pantalla
"""
from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QPainter, QRegion
from PySide6.QtWidgets import QWidget

import movimiento as mov
import vestido

MINIMA = 24                                                 # (px) por debajo, el contorno de la piel se come la letra: se queda el rótulo liso
PASO, ENTRA, SALE = 0.030, 0.40, 0.15                       # (s) entre una letra y la siguiente; lo que tarda cada una en llegar y en irse
MODOS = ('cae', 'salta', 'estalla', 'abre')


def _atras(x, s=1.7):
    """Llega, se pasa y vuelve."""
    x = mov.lim(x) - 1.0
    return x * x * ((s + 1.0) * x + s) + 1.0


def modo_de(texto):
    """Cada ventana entra a su manera, y siempre a la misma."""
    return MODOS[sum(map(ord, texto)) % len(MODOS)]


class Letras:
    def __init__(self, texto, fuente, dpr, cabe=0.0):
        """`cabe`: el ancho que hay. Cada piel separa las letras a su manera (y les pone contorno): se mide lo pintado, no lo que dice la fuente."""
        import escena_lienzo
        self.texto = texto
        for _vez in range(3):
            fm = QFontMetricsF(fuente)
            alto, px = fm.capHeight(), fuente.pixelSize()
            self.pm, w, h, self.x0, self.ancho = self._pinta(escena_lienzo, texto, fuente, fm, dpr)
            if not cabe or self.ancho <= cabe or px <= MINIMA or _vez == 2:
                break
            fuente = QFont(fuente)
            fuente.setPixelSize(max(MINIMA, int(px * cabe / self.ancho)))
        self.fuente, self.alto = fuente, alto
        self.caja = QRectF(-w / 2, -h / 2, w, h)            # (el origen: el centro de las mayúsculas)
        # por dónde se corta: el contorno de la piel (lo que le sobra a la primera letra, pintada sola) no cuenta; lo de en medio, repartido como la fuente
        una, todo = fm.tightBoundingRect(texto[:1]), fm.tightBoundingRect(texto)
        borde = min(self.ancho * 0.3, max(0.0, (self._pinta(escena_lienzo, texto[:1], fuente, fm, dpr, px * 2.0)[4] - una.width()) / 2)) if len(texto) > 1 else 0.0
        z = (self.ancho - 2 * borde) / max(1.0, todo.width())
        self.cortes = [self.x0 + borde + (fm.horizontalAdvance(texto[:i]) - todo.left()) * z for i in range(len(texto) + 1)]
        self.cortes[0], self.cortes[-1] = self.x0, self.x0 + self.ancho
        self.modo = modo_de(texto)
        self.paso = min(PASO, 0.34 / max(1, len(texto)))    # (una palabra larga no tarda más que una corta)

    @staticmethod
    def _pinta(lienzo, texto, fuente, fm, dpr, holgura=0.0):
        """(imagen, ancho y alto de su caja, dónde empieza lo pintado desde el centro, cuánto ocupa). `holgura`: sitio de sobra (una letra sola no cabe con su contorno
        en su propio ancho, y hay pieles que entonces la encogen)."""
        total, alto, px = fm.horizontalAdvance(texto), fm.capHeight(), fuente.pixelSize()
        lado, arriba = px * 0.34 + 6.0 + total * 0.16 + holgura, px * 0.46 + 8.0
        w, h = total + 2 * lado, alto + 2 * arriba
        r = QRectF(lado, arriba, total, alto).adjusted(-holgura, 0, holgura, 0)
        pm = lienzo.lamina(w, h, dpr, lambda p: vestido.PIEL.titulo(p, r, texto, fuente, _estado()))
        tinta = QRegion(pm.mask()).boundingRect()
        return pm, w, h, tinta.left() / dpr - w / 2, max(1.0, tinta.width() / dpr)

    def dura(self):
        return ENTRA + self.paso * max(0, len(self.texto) - 1)

    def _entra(self, t, i):
        u, n = mov.lim(t / ENTRA), len(self.texto)
        if u <= 0.0:
            return None
        k, a, px = _atras(u), 1.0 - u, self.fuente.pixelSize()
        lado = -1 if i % 2 else 1
        if self.modo == 'cae':                              # desde arriba, y se aplasta al tocar el suelo
            y = -px * 1.5 * mov.caida(u)
            s = 0.30 * mov.aplasta(u)
            return 0.0, y + px * 0.36 * s, 1.0 + s * 0.6, 1.0 - s, lado * 16 * a * a, mov.lim(u * 8)
        if self.modo == 'salta':                            # desde abajo, girando
            return 0.0, px * 1.3 * (1.0 - k), 1.0, 0.5 + 0.5 * k, lado * 46 * (1.0 - k), mov.lim(u * 6)
        if self.modo == 'estalla':                          # crece de golpe
            e = max(0.0, _atras(u, 3.0))
            return 0.0, 0.0, e, e, lado * 34 * a * a, mov.lim(u * 8)
        x = (self.cortes[i] + self.cortes[i + 1]) / 2       # abre: todas en el centro, y se reparten
        return (self.x0 + self.ancho / 2 - x) * (1.0 - k), 0.0, 0.4 + 0.6 * k, 0.4 + 0.6 * k, 0.0, mov.lim(u * 6)

    def _sale(self, t, i):
        u = mov.lim(t / SALE)
        return None if u >= 1.0 else (0.0, self.fuente.pixelSize() * 0.8 * u * u, 1.0, 1.0 - 0.5 * u, (-1 if i % 2 else 1) * 20 * u, 1.0 - u * u)

    def pintar(self, p, x, y, t=None, saliendo=False):
        """Centrada en (x, y). `t`: segundos desde que empezó a entrar (o a irse); None = quieta."""
        c, n = self.caja, len(self.texto)
        if t is None or (not saliendo and t >= self.dura()):
            p.drawPixmap(c.translated(x, y).topLeft(), self.pm)
            return
        f, o = self.pm.devicePixelRatio(), p.opacity()
        for i in range(n):
            s = self._sale(t - 0.010 * i, i) if saliendo else self._entra(t - self.paso * (abs(i - (n - 1) / 2) if self.modo == 'abre' else i), i)
            if s is None:
                continue
            a = c.left() if i == 0 else self.cortes[i]
            b = c.right() if i == n - 1 else self.cortes[i + 1]
            m, (dx, dy, ex, ey, giro, alfa) = (self.cortes[i] + self.cortes[i + 1]) / 2, s
            p.save()
            p.setOpacity(o * alfa)
            p.translate(x + m + dx, y + dy)
            p.rotate(giro)
            p.scale(ex, ey)
            p.drawPixmap(QRectF(a - m, c.top(), b - a, c.height()), self.pm, QRectF((a - c.left()) * f, 0, (b - a) * f, c.height() * f))
            p.restore()

    def acaba_de_irse(self, t):
        return t >= SALE + 0.010 * len(self.texto)


def _estado():
    from pieles.base import Estado
    return Estado(t=0.7)


class TituloVivo(QWidget):
    """La capa que pinta el título de una Etiqueta. No estorba al ratón."""

    def __init__(self, etiqueta, sitio):
        super().__init__(sitio)
        self.et, self._l, self._antes = etiqueta, None, None
        self._t = self._t_antes = 0.0
        self._quieta, self._clave, self.lisa = True, None, False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setProperty('fondo_de_pagina', True)
        w = etiqueta
        while w is not None and w is not sitio:             # (si se mueve la fila que la lleva, se mueve con ella)
            w.installEventFilter(self)
            w = w.parentWidget()
        self._colocar()
        self.setVisible(etiqueta.isVisibleTo(sitio))

    # -- la etiqueta manda: su sitio, su letra, su texto y si se ve
    def eventFilter(self, o, ev):
        t = ev.type()
        if t == QEvent.Type.Paint:
            if o is not self.et:
                return False
            self._mirar()
            return not self.lisa
        if t in (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.FontChange):
            self._colocar()
        elif t in (QEvent.Type.ShowToParent, QEvent.Type.HideToParent):
            self.setVisible(self.et.isVisibleTo(self.parentWidget()))
            self._colocar()
        return False

    def _colocar(self):
        px, sitio = self.et.font().pixelSize(), self.parentWidget()
        r = self.et.rect().translated(self.et.mapTo(sitio, QPoint(0, 0)))
        g = r.adjusted(-round(px * 0.6), -round(px * 1.6), round(px * 0.6), round(px * 0.9)).intersected(sitio.rect())
        if g != self.geometry():
            self.setGeometry(g)
        self._r = QRectF(r.translated(-g.topLeft()))
        self.raise_()
        self.update()

    def _mirar(self):
        """¿Ha cambiado el texto o la letra? La palabra de antes se va y entra la nueva; si solo cambió el tamaño, se vuelve a dibujar sin moverse."""
        clave = self.et.text(), self.et.font().toString(), round(self.devicePixelRatioF(), 2), self.et.width()
        if clave == self._clave:
            return
        otra, viva = self._clave is None or clave[0] != self._clave[0], self._clave is not None
        antes, self._clave = self._l, clave
        ancho = QFontMetricsF(self.et.font()).horizontalAdvance(clave[0])
        lisa = '\n' in clave[0] or (self.et.wordWrap() and ancho > self.et.width()) or self.et.font().pixelSize() < MINIMA
        if lisa != self.lisa:                               # (en varias líneas, la etiqueta se pinta sola, como siempre)
            self.lisa = lisa
            self.et.update()
        self._l = Letras(clave[0], self.et.font(), clave[2], self._sitio_libre()) if clave[0] and not lisa else None
        if otra and self.isVisible() and not mov.quieto():
            self._antes, self._t_antes = (antes if viva else None), 0.0
            self.entrar(0.16 if viva else 0.10)
        self.update()

    def entrar(self, espera=0.0):
        import opciones_ui
        self._t, self._quieta = -espera, False
        opciones_ui.reloj().pedir(self)

    def paso(self, dt):
        """(del reloj compartido de opciones_ui)"""
        if not self.isVisible():
            self._quieta, self._antes = True, None
            return False
        self._t += min(dt, 0.034)                           # (un tirón al armar la ventana no se come la entrada)
        self._t_antes += min(dt, 0.034)
        if self._antes is not None and self._antes.acaba_de_irse(self._t_antes):
            self._antes = None
        if self._l is None or self._t >= self._l.dura():
            self._quieta = True
        self.update()
        return not self._quieta or self._antes is not None

    def _sitio_libre(self):
        """Lo ancha que puede ser: su hueco y, si tiene la fila para ella sola, hasta el margen de la ventana."""
        return max(60.0, self._r.width() + self.et.font().pixelSize() * 0.25)

    def _centro(self, letras):
        """Dónde va el centro de la palabra: la alineación de la etiqueta, y sus mayúsculas centradas a su alto."""
        r, al, px = self._r, self.et.alignment(), letras.fuente.pixelSize()
        if al & Qt.AlignmentFlag.AlignHCenter:
            x = r.center().x() - letras.x0 - letras.ancho / 2
        elif al & Qt.AlignmentFlag.AlignRight:
            x = r.right() + px * 0.12 - letras.x0 - letras.ancho
        else:
            x = r.left() - px * 0.12 - letras.x0
        return QPointF(x, r.center().y() + 1.0)

    def paintEvent(self, _e):
        self._mirar()
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing)
        if self._antes is not None:
            c = self._centro(self._antes)
            self._antes.pintar(p, c.x(), c.y(), self._t_antes, True)
        if self._l is not None:
            c = self._centro(self._l)
            self._l.pintar(p, c.x(), c.y(), None if self._quieta else self._t)
        p.end()


def vivir(etiqueta, sitio=None):
    """El título de esa ventana, con la letra gigante de la apariencia. Sin piel, en pequeño o partido en varias líneas, se queda como estaba.
    `sitio`: el widget que lleva la capa (sin él, la ventana)."""
    if vestido.PIEL is None or etiqueta.font().pixelSize() < MINIMA or getattr(etiqueta, '_vivo', None) is not None:
        return None
    etiqueta._vivo = TituloVivo(etiqueta, sitio or etiqueta.window())
    return etiqueta._vivo
